# agent-session-migrate

[中文](README.md) ｜ **English**

> Export the **real history** of an agent session into a neutral interchange format, then verify it.

## What it is

Two commands: `export` and `verify`.

| Direction | What it does |
|---|---|
| **export** | Extracts user messages and assistant text into `{"role","text"}` JSON Lines |
| **verify** | Checks count, non-empty text, order — and with `--source`, compares record by record against the original |

## What is intentionally not migrated

Tool calls, reasoning traces, system events and model identity. **They have no counterpart in the target product**; forcing them would make the new session untrustworthy.

## Try it

```bash
cd skills/agent-session-migrate
python3 scripts/migrate.py export ../../examples/sample-session.jsonl -o /tmp/demo.jsonl
python3 scripts/migrate.py verify /tmp/demo.jsonl --source ../../examples/sample-session.jsonl
```

## Boundaries

- It produces the **interchange format**; writing into a specific target product is up to you (every product has its own schema).
- Final acceptance ("the target product accepts it and it can keep running") **must be done against the target product**. This skill only guarantees that the history is complete and ordered.

## License

MIT
