# agent-session-health-check

**中文** ｜ [English](README.en.md)

> **只读**体检一个 Agent 会话：结构完整性、上下文占用率、seq 定位一致性。

## 这是什么

一个 Skill —— 让 Agent 能回答：**"这个会话还健康吗？还能继续用多久？"**

| 检查项 | 看什么 |
|---|---|
| **结构完整性** | seq 从 0 连续 / 无重复 / 无乱序 |
| **上下文占用率** | 真 prompt（`cacheReadTokens + inputTokens`）、占用率%、余量 |
| **seq 定位一致性** | 抽样按 seq 能否定位（**注意：不是"从摘要回原文"**） |
| **总体判定** | 健康 / 临界 / 危险 / 结构损坏 |

## 快速开始

```bash
cd skills/agent-session-health-check

# 先跑仓库自带的脱敏样例（应 exit 0）
python3 scripts/check.py ../../examples/sample-session.jsonl

# 再跑 4 个坏样本（证明"坏会话会被抓到"）
python3 scripts/check.py ../../examples/bad-seq-duplicate.jsonl   # 应 exit 3
python3 scripts/check.py ../../examples/bad-seq-gap.jsonl         # 应 exit 3
python3 scripts/check.py ../../examples/bad-water-critical.jsonl  # 应 exit 2
python3 scripts/check.py ../../examples/bad-not-jsonl.txt         # 应 exit 3

# 体检你自己的会话
python3 scripts/check.py /tmp/your-session.jsonl
```

## 退出码

| 码 | 含义 |
|---|---|
| **0** | 健康 |
| **1** | 临界（余量 < 50k 或占用率 > 90%） |
| **2** | 危险（余量 < 10k） |
| **3** | 结构损坏 / 格式不支持 |
| **64** | ⚠️ **参数用法错**（不是数据问题） |

## 输入格式

**JSON Lines** —— 每行一个事件，至少含 `seq` 字段：

```jsonl
{"type": "user/message", "seq": 0, "data": {...}}
{"type": "assistant/message", "seq": 1, "data": {"usage": {"cacheReadTokens": 1000, "inputTokens": 200}}}
```

> ⚠️ **不同产品的会话格式不同** —— 只要每行是 JSON 且含 `seq` 就能体检。**不需要完整事件结构。**

## 依赖

**Python 3.10+**，仅标准库。**无第三方依赖。**

## 边界（诚实说明）

| # | 边界 |
|---|---|
| **1** | **只读** —— 不修改会话、不压缩、不迁移 |
| **2** | **只报数据 + 档位**，**是否治理由人决定** |
| **3** | 第 3 项检查（seq 定位）**只验证同一文件内的自洽** —— **不能证明"从摘要回原文"**（那需要摘要源/指针源） |
| **4** | 找不到 usage 字段时**如实报"无读数"**，不估算 |

## 相关

- [SKILL.md](SKILL.md) —— Skill 主文件（Agent 读这个）
- 仓库根：[README](../../README.md) · [STANDARD](../../STANDARD.md)

## License

MIT
