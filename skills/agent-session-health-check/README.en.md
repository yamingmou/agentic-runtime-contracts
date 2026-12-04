# agent-session-health-check

[中文](README.md) ｜ **English**

> **Read-only** health check for an agent session: structural integrity, context water level, seq anchoring.

## What it is

A read-only checker that answers one question: **is this agent session still healthy?**

| Check | What it answers |
|---|---|
| **Structure** | Is the event sequence contiguous, duplicate-free and in order? |
| **Water level** | How much of the context window is in use, and how much headroom is left before the next request? |
| **Anchoring** | Do seq numbers resolve consistently within the file? |

## How it differs from "it seems fine"

- **Refuses to guess** — when the format is unknown it says so and exits 3 rather than reporting a green.
- **No write path** — the script opens the session read-only.
- **Explicit exit codes** — 0 healthy, 1 critical, 2 danger, 3 broken/unsupported, 64 usage error.

## Try it

```bash
cd skills/agent-session-health-check
python3 scripts/check.py ../../examples/sample-session.jsonl
```

## Boundaries

- It checks **one file**; it does not connect to a live runtime.
- Anchoring verification here is **seq-to-line consistency within one file**, not "summary to original text". The latter needs a summary or pointer source.
- Unknown formats are reported, not guessed.

## License

MIT
