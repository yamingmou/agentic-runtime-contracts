#!/usr/bin/env python3
"""agent-session-migrate · 只读导出/校验脚本(中间格式 = JSON Lines)

用法:
    python3 migrate.py export <session-file> -o out.jsonl
    python3 migrate.py verify <out.jsonl> [--source <session-file>]

export(只搬"真历史"):
    搬  : user 消息文本 + assistant 最终回复文本 -> {"role":"user"|"assistant","text":"..."}
    不搬: 工具调用(tool-call) / 思考过程(reasoning) / 系统提示 / 模型身份 / 附件
          —— 这些每家产品都不一样, 硬凑会让新会话不可信(SKILL.md 明令不搬)。
    只读: 不修改源会话文件; 只写 -o 指定的输出。

verify(导出完整性):
    检查 条数 + 每条非空 + 顺序(首条为user、无相邻重复);
    给 --source 时, 重抽源并与输出逐条比对(条数/内容/顺序全对才通过)。

退出码: 0=成功 1=校验失败/导出为空 2=格式不支持/读不了源
只用标准库(json / sys / argparse / os)。容错优先: 格式不对报清楚, 不崩。
"""
import argparse
import json
import os
import sys

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_UNSUPPORTED = 2

ROLES = ("user", "assistant")


def die(msg, code=EXIT_UNSUPPORTED):
    print(f"[x] 格式不支持: {msg}", file=sys.stderr)
    sys.exit(code)


def read_jsonl(path, what):
    """读 JSON Lines -> [(lineno, obj)]。最后一行不完整容忍, 其余不合法 => 报错退出2。"""
    if not os.path.isfile(path):
        die(f"{what}不存在或不可读: {path}")
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError as exc:
        die(f"{what}读取失败: {exc}")
    rows, non_empty = [], [(i, ln) for i, ln in enumerate(lines, 1) if ln.strip()]
    if not non_empty:
        die(f"{what}为空: {path}")
    for idx, (lineno, raw) in enumerate(non_empty):
        try:
            obj = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            if idx == len(non_empty) - 1:
                print(f"[!] 警告: {what}第 {lineno} 行(末行)不是合法 JSON, 视为截断, 已忽略",
                      file=sys.stderr)
                continue
            die(f"{what}第 {lineno} 行不是合法 JSON (只支持 JSON Lines)")
        if not isinstance(obj, dict):
            die(f"{what}第 {lineno} 行不是 JSON 对象 (只支持 JSON Lines)")
        rows.append((lineno, obj))
    if not rows:
        die(f"{what}没有任何可用的 JSON 事件: {path}")
    return rows


def extract_text_blocks(content):
    """从 content 结构里只取文本。产品无关: 兼容 list[blocks] / str / {text}。"""
    out = []
    if isinstance(content, str):
        if content.strip():
            out.append(content)
    elif isinstance(content, dict):
        if content.get("type") == "text" and isinstance(content.get("text"), str):
            if content["text"].strip():
                out.append(content["text"])
        elif isinstance(content.get("text"), str) and not content.get("type"):
            if content["text"].strip():
                out.append(content["text"])
    elif isinstance(content, list):
        for block in content:
            if isinstance(block, dict):
                btype = block.get("type")
                # 只搬文本块; 明确跳过 reasoning(思考) / tool-call(工具) / 其它非文本
                if btype in (None, "text") and isinstance(block.get("text"), str):
                    if block["text"].strip():
                        out.append(block["text"])
            elif isinstance(block, str) and block.strip():
                out.append(block)
    return out


def event_role(ev):
    """判定事件角色(产品无关): 事件类型前缀 或 role 字段。返回 'user'/'assistant'/None。"""
    etype = ev.get("type")
    if isinstance(etype, str):
        for role in ROLES:
            if etype == role or etype.startswith(role + "/") or etype.startswith(role + "_"):
                return role
        # 带 "/" 的其它类型(如 internal/unfolded-checkpoint、team/message、tool/call)
        # 是合成/系统事件, 即便带 role=user 字段也不当"真历史"搬
        if "/" in etype:
            return None
    # role 字段兜底(用于无斜杠的通用类型, 如 {"type":"message","role":"user",...})
    if ev.get("role") in ROLES:
        return ev["role"]
    data = ev.get("data")
    if isinstance(data, dict):
        role = data.get("role")
        if role in ROLES:
            return role
        msg = data.get("message")
        if isinstance(msg, dict) and msg.get("role") in ROLES:
            return msg["role"]
    return None


def extract(ev, role):
    """取该事件的"真历史"文本; 没有可搬文本返回 ''。"""
    data = ev.get("data")
    if not isinstance(data, dict):
        return ""
    # user/message: data.content ; assistant/message: data.message.content
    if role == "user":
        if "content" in data:
            return "\n".join(extract_text_blocks(data["content"]))
        msg = data.get("message")
        if isinstance(msg, dict) and "content" in msg:
            return "\n".join(extract_text_blocks(msg["content"]))
        return ""
    msg = data.get("message")
    if isinstance(msg, dict) and "content" in msg:
        return "\n".join(extract_text_blocks(msg["content"]))
    if "content" in data:
        return "\n".join(extract_text_blocks(data["content"]))
    return ""


def _same_path(a, b):
    """判断两个路径是否指向同一个文件（含软链/别名）。

    ⚠️ 审计要求（2026-12-09）：**迁移写出前必须拒绝"目标 == 源"**，
       否则 `open(out_path, "w")` 会截断源文件 —— 一旦写到一半失败，源内容就没了。
    """
    try:
        return os.path.samefile(a, b)
    except OSError:
        # 目标可能还不存在 ⇒ 比 realpath（软链已解析）
        try:
            return os.path.realpath(a) == os.path.realpath(b)
        except Exception:
            return False


def do_export(src, out_path):
    # ⭐ 守卫：目标 == 源（含软链/别名）⇒ 拒绝，避免截断源文件
    if _same_path(src, out_path):
        die(f"拒绝: 输出路径与源是同一个文件（{src} == {out_path}）—— 写出会截断源；"
            f"请换一个不同的输出路径", EXIT_FAIL)
    rows = read_jsonl(src, "源会话")
    entries, skipped_empty, skipped_other = [], 0, 0
    for _, ev in rows:
        role = event_role(ev)
        if role is None:
            skipped_other += 1      # 系统/工具/思考/其它事件: 不搬
            continue
        text = extract(ev, role)
        if not text.strip():
            skipped_empty += 1       # 该角色事件但没有文本(如纯工具轮)
            continue
        entries.append({"role": role, "text": text})
    if not entries:
        print("[x] 导出为空: 源里没有可搬的 user/assistant 文本", file=sys.stderr)
        sys.exit(EXIT_FAIL)
    try:
        with open(out_path, "w", encoding="utf-8") as fh:
            for e in entries:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    except OSError as exc:
        die(f"输出写失败: {exc}", EXIT_FAIL)
    n_user = sum(1 for e in entries if e["role"] == "user")
    n_asst = len(entries) - n_user
    print("== export (只读源, 只写输出) ==")
    print(f"源: {src}")
    print(f"输出: {out_path}")
    print(f"导出: 共 {len(entries)} 条 = user {n_user} + assistant {n_asst}")
    print(f"不搬: 非 user/assistant 事件 {skipped_other} 条(工具调用/思考/系统提示/模型身份等, "
          f"SKILL.md 明令不搬) · 无文本跳过 {skipped_empty} 条")
    print("[0] 退出码: 0")
    sys.exit(EXIT_OK)


def do_verify(out_path, src=None):
    rows = read_jsonl(out_path, "导出文件")
    entries, bad_json, bad_role, empty, order_bad = [], 0, 0, 0, []
    for lineno, obj in rows:
        role, text = obj.get("role"), obj.get("text")
        if role not in ROLES:
            bad_role += 1
            continue
        if not isinstance(text, str) or not text.strip():
            empty += 1
            continue
        entries.append((role, text))
    n_user = sum(1 for r, _ in entries if r == "user")
    n_asst = len(entries) - n_user
    # 顺序检查(独立): 首条应为 user
    # ⚠️ "相邻完全重复"不是完整性判据 —— 真实对话里用户可能连续说两次"继续"、
    #    系统可能连续插入"消息已撤回"占位 ⇒ 只提示，不判失败（2026-12-03 修正）
    if not entries:
        order_bad.append("没有任何条目（空导出）—— 无法判定顺序")
    elif entries[0][0] != "user":
        order_bad.append(f"首条是 {entries[0][0]} 而非 user")
    dup_n = sum(1 for i in range(1, len(entries)) if entries[i] == entries[i - 1])
    ok_basic = (bad_role == 0 and empty == 0 and not order_bad and len(entries) == len(rows))

    src_note = ""
    src_ok = True
    if src:
        # 重抽源, 与输出逐条比对(条数/内容/顺序)
        srows = read_jsonl(src, "源会话")
        expect = []
        for _, ev in srows:
            role = event_role(ev)
            if role is None:
                continue
            text = extract(ev, role)
            if text.strip():
                expect.append((role, text))
        if len(expect) != len(entries):
            src_ok = False
            src_note = f"条数不一致: 源 {len(expect)} vs 输出 {len(entries)}"
        else:
            diff = [i for i, (a, b) in enumerate(zip(expect, entries), 1) if a != b]
            if diff:
                src_ok = False
                src_note = f"内容/顺序不一致, 首个差异在第 {diff[0]} 条"
            else:
                src_note = f"与源逐条比对一致(条数 {len(expect)}, 顺序全对)"

    print("== verify ==")
    print(f"文件: {out_path}")
    print(f"[1] 条数: {len(entries)} 条 (user {n_user} + assistant {n_asst})")
    print(f"[2] 每条非空: {'✅' if empty == 0 and bad_role == 0 else '🔴'} "
          f"空文本 {empty} 条 · 非法role {bad_role} 条")
    _dup = locals().get("dup_n", 0)
    print(f"[3] 顺序: {'✅' if not order_bad else '🔴'} " +
          ("首条=user" if (entries and not order_bad) else ("; ".join(order_bad[:3]) if order_bad else "空集")) +
          (f" · ⚠️ 相邻完全相同 {_dup} 对（源数据如此，非错误）" if _dup else ""))
    if src:
        print(f"[4] 源比对(--source): {'✅' if src_ok else '🔴'} {src_note}")
    ok = ok_basic and src_ok
    print(f"[5] 结论: {'通过' if ok else '失败'}")
    print(f"[0] 退出码: {0 if ok else 1}")
    sys.exit(EXIT_OK if ok else EXIT_FAIL)


def main():
    ap = argparse.ArgumentParser(
        description="会话迁移中间格式导出/校验。只搬 user+assistant 文本, 不搬工具调用/思考。")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_exp = sub.add_parser("export", help="导出真历史为 JSON Lines 中间格式")
    p_exp.add_argument("session_file", help="源会话日志(JSON Lines, 只读)")
    p_exp.add_argument("-o", "--out", required=True, help="输出 JSON Lines 路径")

    p_ver = sub.add_parser("verify", help="验证导出完整性(条数+非空+顺序)")
    p_ver.add_argument("out_file", help="export 产出的 JSON Lines")
    p_ver.add_argument("--source", help="可选: 源会话路径, 给了就与源逐条比对")

    args = ap.parse_args()
    if args.cmd == "export":
        do_export(args.session_file, args.out)
    else:
        do_verify(args.out_file, args.source)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BrokenPipeError:
        sys.exit(EXIT_UNSUPPORTED)
    except Exception as exc:  # 容错优先: 兜底不崩, 明确报错
        print(f"[x] 内部错误(不崩, 按格式不支持处理): {type(exc).__name__}: {exc}",
              file=sys.stderr)
        sys.exit(EXIT_UNSUPPORTED)
