#!/usr/bin/env python3
"""agent-session-health-check · 只读体检脚本

用法:
    python3 check.py <session-file> [--window 1048576] [--max-tokens 65536] [--sample 10]

检查 5 项（对应 SKILL.md 判据）:
  1 结构完整性 : seq 从 0 连续 / 无重复 / 无乱序          -> ✅ / 🔴
  2 占用率       : 最后一次 usage(cacheRead+input) -> 占用率% / 余量 -> ✅ / ⚠️ / 🔴
  3 seq 定位一致性: 抽 N 条(默认10) 按 seq 定位            -> ✅ / 🔴
  4 总体判定   : 健康 / 临界 / 危险 / 结构损坏             -> 四档
  5 退出码     : 0=健康 1=临界 2=危险 3=结构损坏(含格式不支持)

边界:
  - 只读: 不修改任何文件。
  - 只用标准库(json / sys / argparse / os)。
  - 容错: 非 JSON Lines / 无 seq 字段 => 报"格式不支持"退出 3, 不崩。
  - 找不到 usage => 如实报"无读数", 不估算(判为临界, 理由=无读数)。
  - 只报数据与档位, 是否治理由人决定。
"""
import argparse
import json
import os
import sys

EXIT_HEALTHY = 0
EXIT_CRITICAL = 1
EXIT_DANGER = 2
EXIT_BROKEN = 3  # 结构损坏 / 格式不支持 / 文件不可读

CRITICAL_HEADROOM = 50_000   # SKILL: 余量 < 50,000 => 临界
DANGER_HEADROOM = 10_000     # SKILL: 余量 < 10,000 => 危险
CRITICAL_LEVEL_PCT = 90.0    # SKILL: 占用率 > 90%   => 临界


def fail(msg):
    print(f"[x] 格式不支持: {msg}", file=sys.stderr)
    print("[4] 总体判定: 格式不支持(无法体检)")
    print(f"[5] 退出码: {EXIT_BROKEN}")
    sys.exit(EXIT_BROKEN)


def load_events(path):
    """读 JSON Lines -> 事件列表。非 JSON 行 => fail(退出3, 不崩)。"""
    if not os.path.isfile(path):
        fail(f"文件不存在或不可读: {path}")
    events = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError as exc:
        fail(f"读取失败: {exc}")
    non_empty = [(i, ln) for i, ln in enumerate(lines, 1) if ln.strip()]
    if not non_empty:
        fail("文件为空")
    for idx, (lineno, raw) in enumerate(non_empty):
        try:
            obj = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            # 容错: 允许最后一行不完整(疑似截断写入), 其余行不合法 => 格式不支持
            if idx == len(non_empty) - 1:
                print(f"[!] 警告: 第 {lineno} 行(末行)不是合法 JSON, 视为截断写入, 已忽略",
                      file=sys.stderr)
                continue
            fail(f"第 {lineno} 行不是合法 JSON (本工具只支持 JSON Lines)")
        if not isinstance(obj, dict):
            fail(f"第 {lineno} 行不是 JSON 对象 (本工具只支持 JSON Lines)")
        events.append((lineno, obj))
    if not events:
        fail("没有任何可用的 JSON 事件")
    return events


def collect_seqs(events):
    """返回 (seq列表[(seq,lineno)], 无seq事件数)。"""
    seqs, no_seq = [], 0
    for lineno, ev in events:
        s = ev.get("seq")
        if isinstance(s, int) and not isinstance(s, bool):
            seqs.append((s, lineno))
        else:
            no_seq += 1
    if not seqs:
        fail("事件里没有整数 seq 字段 (本工具要求事件含 seq)")
    return seqs, no_seq


def check_structure(seqs, start=0):
    """检查1: seq 从 start 连续 / 无重复 / 无乱序。

    start 可由 --seq-start 指定（有些产品 seq 从 1 开始）。
    """
    values = [s for s, _ in seqs]
    n = len(values)
    seen = set()
    dup = 0
    disorder = 0
    prev = None
    for s in values:
        if s in seen:
            dup += 1
        seen.add(s)
        if prev is not None and s <= prev:
            disorder += 1
        prev = s
    expected_max = max(values)
    missing = expected_max + 1 - start - len(seen)  # 按起始值算缺口
    ok = (dup == 0 and disorder == 0 and missing == 0 and values[0] == start)
    detail = (f"seq {min(values)}..{expected_max} · 共 {n} 条带seq事件 · "
              f"重复 {dup} · 乱序 {disorder} · 缺口 {missing} · 起始 {values[0]}(期望 {start})")
    return ok, detail


def iter_usages(events):
    """按文件顺序产出所有 usage dict(深度查找, 产品无关)。"""

    def walk(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "usage" and isinstance(v, dict):
                    yield v
                else:
                    yield from walk(v)
        elif isinstance(obj, list):
            for item in obj:
                yield from walk(item)

    for _, ev in events:
        yield from walk(ev)


def prompt_tokens(usage):
    """真 prompt = cacheReadTokens + inputTokens。

    ⚠️ 关键语义（审计要求 2026-12-09）：
      - **两个键都不存在 / 不是数字 ⇒ 返回 None（"无读数"）**，⛔ **不默认 0**
      - 只有一个键存在 ⇒ 另一个按 0 计（这是真实的部分读数）
      - 空 dict（`{}`）或未识别的键名 ⇒ **None**，不得判成"占用率 0% ⇒ 健康"
    """
    if not isinstance(usage, dict) or not usage:
        return None
    has_cr = isinstance(usage.get("cacheReadTokens"), (int, float))
    has_in = isinstance(usage.get("inputTokens"), (int, float))
    if not has_cr and not has_in:
        return None            # 空 / 未识别 ⇒ 无读数
    cr = usage["cacheReadTokens"] if has_cr else 0
    inp = usage["inputTokens"] if has_in else 0
    return cr + inp


def check_water(events, window, max_tokens):
    """检查2: 占用率% / 余量 / 历史峰值。"""
    last = None      # (prompt, lineno)
    peak = None
    count = 0
    for lineno, ev in events:
        for usage in iter_usages([("x", ev)]):
            p = prompt_tokens(usage)
            if p is None:
                continue
            count += 1
            last = (p, lineno)
            if peak is None or p > peak:
                peak = p
    if last is None:
        return None, "无读数(文件里找不到 usage 字段, 不估算)"
    prompt, lineno = last
    level_pct = prompt / window * 100.0
    headroom = window - max_tokens - prompt
    if headroom < DANGER_HEADROOM:
        mark = "🔴"
    elif headroom < CRITICAL_HEADROOM or level_pct > CRITICAL_LEVEL_PCT:
        mark = "⚠️"
    else:
        mark = "✅"
    detail = (f"最后usage@行{lineno}: 真prompt={int(prompt)} "
              f"(cacheRead+input) · 占用率={level_pct:.2f}% · 余量={int(headroom)} tokens · "
              f"历史峰值={int(peak)} · 共 {count} 条usage")
    status = {"✅": "ok", "⚠️": "critical", "🔴": "danger"}[mark]
    return (status, mark, detail, level_pct, headroom, prompt, peak), detail


def check_trace(seqs, sample_n):
    """检查3: seq 定位一致性(在**同一文件内**建索引再查回)。

    ⚠️ 诚实说明：这不是"从摘要/指针回原文"—— 那需要摘要源或指针源，本脚本只有会话文件。
    这里只能验证"seq → 行号"映射自洽（重复 seq 是否被正确登记）。
    真正的"可追溯"（回原文）需要配合摘要/指针源，见 SKILL.md 的边界说明。
    """
    index = {}
    for s, lineno in seqs:
        index.setdefault(s, lineno)  # 重复 seq 只登记首次
    values = [s for s, _ in seqs]
    n = len(values)
    k = min(sample_n, n)
    # 确定性等距抽样(不用 random, 结果可复现)
    picks = sorted({values[i * (n - 1) // max(k - 1, 1)] if k > 1 else values[0]
                    for i in range(k)})
    misses = [s for s in picks if s not in index]
    ok = not misses
    detail = (f"抽 {len(picks)} 条(等距·确定性) · 按seq定位成功 {len(picks) - len(misses)} 条"
              + (f" · 失败 {misses}" if misses else ""))
    return ok, detail


def verdict(struct_ok, trace_ok, water):
    """检查4: 四档判定 -> (档位, 退出码, 理由)。"""
    if not struct_ok:
        return "结构损坏", EXIT_BROKEN, "seq 重复/缺口/乱序/未从0开始 => 先修结构"
    if water is None:
        return "临界", EXIT_CRITICAL, "无读数(找不到 usage) => 无法确认健康, 不估算"
    status, _, _, level_pct, headroom, _, _ = water
    if headroom < DANGER_HEADROOM:
        return "危险", EXIT_DANGER, f"余量 {int(headroom)} < {DANGER_HEADROOM} => 下一条请求可能撞墙"
    if not trace_ok:
        return "临界", EXIT_CRITICAL, "历史断链(抽样回不到原文) => 按SKILL不算健康"
    reasons = []
    if headroom < CRITICAL_HEADROOM:
        reasons.append(f"余量 {int(headroom)} < {CRITICAL_HEADROOM}")
    if level_pct > CRITICAL_LEVEL_PCT:
        reasons.append(f"占用率 {level_pct:.2f}% > {CRITICAL_LEVEL_PCT}%")
    if reasons:
        return "临界", EXIT_CRITICAL, " 或 ".join(reasons)
    return "健康", EXIT_HEALTHY, f"余量 {int(headroom)} ≥ {CRITICAL_HEADROOM} 且 结构完整 且 seq定位自洽"


class _P(argparse.ArgumentParser):
    """参数错误 => exit 64（区分于数据判定 0/1/2/3）。"""
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write(f"{self.prog}: 参数错误: {message}\n")
        sys.stderr.write("提示：用法错误退出码=64（数据判定：0健康 1临界 2危险 3结构损坏）\n")
        sys.exit(64)


def main():
    ap = _P(
        description="只读体检一个会话日志(JSON Lines + seq)。退出码: 0健康 1临界 2危险 3结构损坏/格式不支持。")
    ap.add_argument("session_file", help="会话日志文件(JSON Lines, 每行含 seq)")
    ap.add_argument("--window", type=float, default=1_048_576, help="窗口大小 W (tokens), 默认 1048576")
    ap.add_argument("--max-tokens", type=float, default=65_536, help="该会话配置的 maxTokens, 默认 65536")
    ap.add_argument("--sample", type=int, default=10, help="抽样条数, 默认 10")
    ap.add_argument("--seq-start", type=int, default=0, help="seq 起始值（有些产品从 1 开始），默认 0")
    args = ap.parse_args()

    if args.window is None or args.window <= 0:
        print("参数错误：--window 必须 > 0（单位 tokens）", file=sys.stderr)
        sys.exit(64)
    if args.max_tokens is None or args.max_tokens < 0:
        print("参数错误：--max-tokens 不能为负", file=sys.stderr)
        sys.exit(64)

    print("== agent-session-health-check (只读) ==")
    print(f"文件: {args.session_file}")
    print(f"配置: window={int(args.window)} maxTokens={int(args.max_tokens)} sample={args.sample}")

    events = load_events(args.session_file)
    seqs, no_seq = collect_seqs(events)

    # 检查1 结构完整性
    struct_ok, struct_detail = check_structure(seqs, start=args.seq_start)
    print(f"[1] 结构完整性: {'✅' if struct_ok else '🔴'} {struct_detail}")
    if not struct_ok:
        print("[2] 占用率: ⏭️  跳过(结构损坏 => 后续占用率无意义, 按SKILL停止)")
        print("[3] seq 定位一致性: ⏭️  跳过(结构损坏)")
        name, code, why = "结构损坏", EXIT_BROKEN, "先修结构"
        print(f"[4] 总体判定: {name} — {why}")
        print(f"[5] 退出码: {code}")
        sys.exit(code)

    # 检查2 占用率
    water, water_detail = check_water(events, args.window, args.max_tokens)
    if water is None:
        print(f"[2] 占用率: ⚠️  {water_detail}")
    else:
        status, mark, detail = water[0], water[1], water[2]
        print(f"[2] 占用率: {mark} {detail}")

    # 检查3 seq 定位一致性
    trace_ok, trace_detail = check_trace(seqs, max(args.sample, 1))
    print(f"[3] seq 定位一致性: {'✅' if trace_ok else '🔴'} {trace_detail}")
    if trace_ok:
        print("    ⚠️ 注意：这是**同一文件内的 seq→行号**自洽检查，不是\"从摘要回原文\"")
        print("    真正的可追溯需配合摘要/指针源（见 SKILL.md 边界）")

    # 检查4 总体判定 + 检查5 退出码
    name, code, why = verdict(struct_ok, trace_ok, water)
    print(f"[4] 总体判定: {name} — {why}")
    print(f"[5] 退出码: {code}")
    sys.exit(code)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BrokenPipeError:
        sys.exit(EXIT_BROKEN)
    except Exception as exc:  # 容错优先: 兜底也不崩, 明确报错
        print(f"[x] 内部错误(不崩, 按格式不支持处理): {type(exc).__name__}: {exc}",
              file=sys.stderr)
        print("[4] 总体判定: 格式不支持(无法体检)")
        print(f"[5] 退出码: {EXIT_BROKEN}")
        sys.exit(EXIT_BROKEN)
