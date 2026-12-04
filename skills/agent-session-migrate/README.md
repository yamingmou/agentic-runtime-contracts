# agent-session-migrate

**中文** ｜ [English](README.en.md)

> 把一个 Agent 会话的**真历史**导出成**中间格式**，并验证完整性。

## 这是什么

一个 Skill —— 让 Agent 能回答：**"这个会话能搬到另一个产品去继续吗？"**

| 步骤 | 做什么 |
|---|---|
| **1. 导出** | 只搬 **user + assistant 文本**（⛔ 不搬工具调用/思考过程/模型身份） |
| **2. 验证** | 检查条数 / 非空 / 顺序 / 与源逐条比对 |

## 快速开始

```bash
cd skills/agent-session-migrate

# 先跑仓库自带的脱敏样例
python3 scripts/migrate.py export ../../examples/sample-session.jsonl -o /tmp/demo.jsonl
python3 scripts/migrate.py verify /tmp/demo.jsonl --source ../../examples/sample-session.jsonl

# 导出你自己的会话
python3 scripts/migrate.py export /tmp/your-session.jsonl -o /tmp/carry.jsonl
python3 scripts/migrate.py verify /tmp/carry.jsonl --source /tmp/your-session.jsonl
```

## 中间格式

```jsonl
{"role": "user", "text": "用户说了什么"}
{"role": "assistant", "text": "助手答了什么"}
```

**每行一条，顺序与原会话一致。**

## 退出码

| 码 | 含义 |
|---|---|
| **0** | 通过 |
| **1** | 失败（条数不对 / 空文本 / 首条不是 user 等） |
| **2** | 格式不支持 |
| **64** | ⚠️ **参数用法错** |

## 字段探测契约（**适配你自己的格式要看这个**）

脚本按下面的规则认"真历史"：

| 事件类型 | 取文本 |
|---|---|
| `user/message` | `data.content` 里 `type=="text"` 的块 |
| `assistant/message` | `data.message.content` 里 `type=="text"` 的块 |

⚠️ **排除规则**：**事件类型带 `/` 的合成事件**（如 `internal/unfolded-checkpoint`、`team/message`、`tool/call`）**即便有 `role=user` 也不搬** —— 它们不是真历史。

⭐ **你的产品格式不同 ⇒ 要改这两处**（`event_role()` / `extract()`），**或者提 issue 要参数化**。

## 依赖

**Python 3.10+**，仅标准库。

## 边界（诚实说明）

| # | 边界 |
|---|---|
| **1** | ⛔ **不搬工具调用/思考过程** —— 明确告知用户"这些搬不过去，也不该搬" |
| **2** | ⛔ **不改源会话** —— 源永远保留 |
| **3** | ⛔ **不伪造** —— 不给历史补"看起来合理"的工具调用 |
| **4** | ⚠️ **本 Skill 只做"导出 + 验证"两步** —— "写目标产品"和"目标产品逐条核对"**需要人/目标产品做**（各产品 schema 不同） |

## 相关

- [SKILL.md](SKILL.md) —— Skill 主文件
- 仓库根：[README](../../README.md) · [STANDARD](../../STANDARD.md)

## License

MIT
