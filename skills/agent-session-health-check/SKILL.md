---
name: "agent-session-health-check"
description: "体检一个 Agent 会话（对话）的健康状态：上下文占用率与余量、结构完整性（seq 连续/无重复）、历史可追溯性、日志契约。当用户报告会话变慢、上下文丢了、会话打不开、迁移后异常，或需要判断一个长会话还能不能继续用时使用。只读，不修改任何会话。"
version: "0.1.0"
author: "agentic-runtime-contracts"
contributor: "agentic-runtime-contracts"
platform: "linux"
os_support: ["Anolis OS 23", "Linux", "macOS"]
hardware: ["x86_64", "aarch64"]
tags: ["Agent 运行时", "会话健康", "上下文占用率", "可追溯", "日志契约"]
suggested_sig: "os-ops"
contributor_type: "community"
---

# Agent 会话还健康吗？做一次只读体检

## 输入和环境

- **一个会话的日志文件**（或它的路径），以及它所属的窗口大小 `W`（例如 1,048,576 tokens）与该会话配置的 `maxTokens`（例如 65,536）。
- 会话日志通常是 **append-only 的事件流**（每行一个事件，含 `seq`、`type`、`data`）。不同产品格式不同，但**只要有 `seq` 和事件类型就能体检**。
- 只读。**不要改任何文件。**

## 执行步骤

1. **确认会话文件与配置**：让操作者给出会话文件路径、窗口 `W`、`maxTokens`。如果只给会话 id，先定位文件（通常在 `~/.<product>/sessions/` 下）。

2. **结构完整性**（最重要，先做）：
   - 读全部事件，收集 `seq`。
   - 检查：**是否从 0 连续、有无重复、有无乱序**。
   - 判据：`无重复 且 无缺口 且 无乱序` ⇒ 结构完整；**任一不满足 ⇒ 直接判"结构损坏"并停止**（后续占用率无意义）。

3. **上下文占用率**（用产品自带的 usage 字段，不自己估算）：
   - 找**最后一次主请求**的 usage：`真 prompt（总）= cacheReadTokens + inputTokens`（注意：`inputTokens` 可能是"未缓存部分"，不是总输入）。
   - 算 **占用率** = 真 prompt / W；**余量** = W − maxTokens − 真 prompt。
   - 注意：**usage 历史不会随治理改写** ⇒ 同时看**历史峰值**和**最后主请求**两个数。

4. **历史可追溯性**（抽样）：
   - 随机抽 20–30 条历史记录，每条检查：能否从"摘要/指针"回到**原文**（按 `seq` 或时间戳）。
   - 判据：**抽样能回原文 ⇒ 可追溯**；回不去 ⇒ 判"历史断链"。

5. **日志契约**（如果有）：
   - 检查写入是否有**写前校验**、是否有**离线体检**机制；没有 ⇒ 列为"日志不可信风险"。


## ⭐ 怎么跑（命令 + 输出）

```bash
# ⚠️ 命令在【本 Skill 目录】下执行（scripts/ 是相对路径）
cd skills/agent-session-health-check

# ⭐ 1a. 先跑仓库自带的【健康】样例（应 exit 0）
python3 scripts/check.py ../../examples/sample-session.jsonl

# ⭐ 1b. 再跑 4 个【坏样本】（证明"坏会话会被抓到"，不是只会跑绿）
python3 scripts/check.py ../../examples/bad-seq-duplicate.jsonl   # 应 exit 3（seq 重复）
python3 scripts/check.py ../../examples/bad-seq-gap.jsonl         # 应 exit 3（seq 缺口）
python3 scripts/check.py ../../examples/bad-water-critical.jsonl  # 应 exit 2（余量 -36960，危险）
python3 scripts/check.py ../../examples/bad-not-jsonl.txt         # 应 exit 3（格式不支持）

# 1. 准备：把你自己的会话导出成 JSON Lines（每行一个事件，含 seq）
#    不同产品格式不同 —— 只要每行是 {"seq": N, ...} 就能体检
zstd -dc session.v4.jsonl.zstd > /tmp/session.jsonl    # 若源是压缩的

# 2. 体检
python3 scripts/check.py /tmp/session.jsonl \
    --window 1048576 --max-tokens 65536

# 3. 若该产品的 seq 从 1 开始（不是从 0）
python3 scripts/check.py /tmp/session.jsonl --seq-start 1
```

### 退出码（**重要：用法错和数据判定分开**）
| 退出码 | 含义 |
|---|---|
| **0** | 健康 |
| **1** | 临界（余量 < 50k 或 占用率 > 90%） |
| **2** | 危险（余量 < 10k，下一条可能撞墙） |
| **3** | 结构损坏 / 格式不支持 |
| **64** | ⚠️ **参数用法错**（不是数据问题） |

### 输出样例（真实数据）
```
== agent-session-health-check (只读) ==
[1] 结构完整性: ✅ seq 0..61173 · 61174 条 · 重复 0 · 乱序 0 · 缺口 0 · 起始 0
[2] 占用率: ✅ 真prompt=508723 (cacheRead+input) · 占用率=48.52% · 余量=474317 · 峰值=981546
[3] seq 定位一致性: ✅ 抽 10 条 · 按seq定位成功 10 条
    ⚠️ 注意：这是同一文件内的 seq→行号自洽检查，不是"从摘要回原文"
[4] 总体判定: 健康
[5] 退出码: 0
```

### ⚠️ 一个诚实边界（**别误会第 [3] 项**）
> **`[3]` 只验证"seq → 行号"在同一个文件内自洽** —— **它不能证明"从摘要/指针能回到原文"**（那需要摘要源或指针源，本脚本只有会话文件）。
> 真正的"可追溯"要做到：**拿摘要里的 `@seq` 锚 → 回本文件按 seq 定位 → 取出原文**。本脚本做的是后半段，**前半段需要你自己的摘要/指针体系**。

## 输出与边界

按四档汇报，每档都给**读数**：

| 档 | 判据 |
|---|---|
| **结构损坏** | seq 重复/缺口/乱序 ⇒ **立即停止，先修结构** |
| **水分危险** | 余量 < 10,000 tokens ⇒ **下一条请求就可能撞墙** |
| **临界** | 余量 < 50,000 tokens，或 占用率 > 90% |
| **健康** | 余量 ≥ 50,000 且 结构完整 且 可追溯 |

**边界（务必写明）**：
- **只读** —— 不改会话、不压缩、不迁移。
- **不做判断**：本技能只报"体检数据 + 档位"，**是否治理由人决定**。
- **不同产品格式不同**：本技能给的是**检查思路**，不是某个产品的专用脚本；找不到 usage 字段时，**如实报"无读数"**，不要估。
- **峰值 ≠ 当前**：历史峰值高只说明"曾经危险"，不代表现在危险；必须两个数都报。
