# Agentic Runtime Contracts

[中文](README.md) ｜ **English**

> **Who it's for**: OS / systems engineers — you already use `fsck` / `journal` / `SELinux` / WAL. This repo just moves **our own baselines** onto a new object: the agent runtime (**we do NOT pretend these map to industry standard terms**).<br>
> **What you get**: five contracts + a checkable test for each + our real incidents (not platitudes).<br>
> **What to do now**: ① check your runtime against the five; ② use [`STANDARD.en.md`](STANDARD.en.md) as a checklist; ③ if you disagree, open an issue.

## What is this

**Five baselines for an agent runtime** — Discipline / Log / Continuity / Recovery / Audit.<br>
**Each one maps to an incident we actually hit**; each gives criteria, a counter-example, and "what happened after".

> In one line: **Agentic OS can run now. What nobody has systematically written down is what comes after it runs — can you tell when it breaks, can you trust the record, can it survive a product switch.**<br>
> This document is our **three-plus months** of answers. Five of them.

**Data as of**: 2026-12-05 (session running continuously for **three-plus months**) · **data updates with the repo**

---

## Why us

> **Scale**: **1,365 DSH sessions** (**44 main** + **1,321 subagent**) plus **66 WorkBuddy sessions** (**cross-platform**).<br>
> **Span**: the longest session covers **108.6 days** (2026-08-18 → 2026-12-05); **60 sessions span ≥30 days, 25 span ≥60 days, 7 span ≥90 days**.<br>
> **Cross-platform (WorkBuddy, 66 sessions)**: longest **106.9 days** (2026-08-20 → 2026-12-05); **7 span ≥30 days, 6 span ≥60 days, 4 span ≥90 days**.<br>
> All five contracts come from **first-hand incident records across this whole session cluster** — **not a single-session sample**.

---

## Three things we cannot do

| # | What we cannot do | See |
|---|---|---|
| **1** | **We cannot make logs "immutable"** — append-only can still be rewritten; all we can promise is "tampering will be detected" | [`STANDARD.en.md`](STANDARD.en.md) §3.2 note |
| **2** | **Of the 46 issues found in September, how many were new vs. pre-existing — we did not split that out** | [`STANDARD.en.md`](STANDARD.en.md) §7.2 note |
| **3** | **We only claim "checkable", not "reproducible"** — negative assertions cannot be recomputed | [`STANDARD.en.md`](STANDARD.en.md) §7.3 |

---

## We are "sedimented history", not "architecture design"

| Conventional architecture / design camp | Us |
|---|---|
| Starts from **"how it should be"** | Starts from **"what broke, and how we fixed it"** |
| **Architecture diagrams / design docs** | **Incident records / fix records** |
| **Benchmarks / controlled experiments** | **Uptime / continuous observation** |
| **Standard clauses** | **Experience checklist** |
| **Standards seat** | **Proposal seat** |

> **We did not derive these five from an architecture design. We "lived them out" over three-plus months of running.**

---

## Terms first

| Term | What it means here |
|---|---|
| **Agentic OS** | **A runtime that treats AI agents as first-class citizens** — it does not just run one model; it manages a set of sessions that act on their own (spin up containers, call tools, edit code, run tests). |
| **Agent runtime** | Same as above; used interchangeably. |
| **Session** | One continuous agent task context (what the user said, what the model replied, what the tools did). |

---

## The five contracts (detailed)

Presented with **two names: our word + something systems people can map onto**.

| # | Our word | Systems-readable rendering | One line |
|---|---|---|---|
| 1 | **Discipline** | **Boundary + violations are detectable** (≈ SELinux AVC / seccomp) | **Bind validation to the object, not to the door** |
| 2 | **Log** | **Tamper-evident event record** (≈ journal checksum / WAL / hash chain) | **Never say "cannot be changed"; say "changes will be found"** |
| 3 | **Continuity** | **State is portable (open format)** (≈ disk format upgrade / forward compat) | **After the move, the target product must accept it — that's what "moved" means** |
| 4 | **Recovery** | **Crash-consistent recovery (history preserved)** (≈ fsck / WAL replay) | **Fail outright rather than silently half-succeed** |
| 5 | **Audit** | **Reproducible verification** (≈ reproducible tests / regression baseline) | **Verifying yourself does not count as verification** |

> **Memory aid (three clusters)**: **access control (Discipline) · durability & consistency (Log/Recovery) · portability & verifiability (Continuity/Audit)**

---

## Boundary statement (**we are not a standards body**)

> **This is a "lessons-from-the-trenches" report, not a mandatory spec, and we do not claim universality.**<br>
>
> Each of the five contracts **maps to an incident we actually hit**; beyond that, we have no evidence and we do not speak.<br>
> The posture is **"report how we survived"**, not **"teach others how to live"**.<br>
> If it's useful, take it; if you disagree, we welcome the challenge.

---

## Evidence for each contract (**all first-hand**)

| Contract | The pit we fell into (first-hand) | After (result) |
|---|---|---|
| **Discipline** | **"A boundary that works at only one entry point is no boundary"** — read path validated, write path not; one wrong field name ⇒ **write succeeds with zero errors, session permanently unopenable** (public package test: 7 variants, 6 bricked) | **Since the 2026-09 fix, not observed through 2026-12-05** |
| **Log** | **"Immutable" is impossible; what's achievable is "tampering will be detected"** — three criteria: length / identity / content | **After the basis discipline became routine, "uncached counted as total input" has not recurred** |
| **Continuity** | **Forked sessions open but cannot run** — only the shell was moved, the execution body became an orphan ⇒ **the product does not recognize the derivative**; fix = L3 "product claims it + it can keep running" | **After the criterion became "can keep running", "shell-only" has not recurred** |
| **Recovery** | **Concurrent sequence-number collision silently overwrites** — the later write clobbers the earlier; fix = two UNIQUE constraints on the derivation ledger + post-write self-check, roll back on failure | **Since 2026-11-02, no session seq collision for 30 days** |
| **Audit** | **Three forms of false green** — self-tests green but real machine red / denominator tampering / error message pointing at the wrong fix | **After non-author review became routine, "ship on self-test green" has not recurred** |

> **Each incident's "incident → fix → reusable" three-part form is in [`STANDARD.en.md`](STANDARD.en.md).**

---

## Why we are the ones proposing this

| Where our material comes from | What it is not |
|---|---|
| **First-hand incidents + measurements** | **Not a spec "designed" from scratch** |
| **We only speak about what we have fixed ourselves** | **Not "teaching others how to live"** |
| **Every contract maps to a real incident** | **Not "how it should be" platitudes** |

> **A gap we observed** (not verified by a third party): current Agentic OS discussion concentrates on "how to run" (scheduling, sandboxing, toolchains); **the runtime baselines for "how to keep going after it runs"** are rarely discussed.

---

## Three-plus months of continuous observation (**not a benchmark**)

| Incident type | Sep | Oct | Nov | Dec (through 12-05) |
|---|---|---|---|---|
| **Session unopenable / load failure** | **46** | **2** | **3** | **3** |
| **Session seq collision** | multiple | **0** | **1 (11-02)** | **none after** |

> ⚠️ **Basis (important)**: "N" = **number of message files that mention the incident** (counted by filename per month), **not the number of incidents**.<br>
> September was the most audit-active month; **the 46 include pre-existing issues** (how many were new vs. pre-existing, we did not split out).

> ⚠️ **Honest disclosure**: "session unopenable" still occurred in Nov–Dec, but **for different reasons** (plugin bug / gateway), **not our seq collision**.<br>
> ⇒ **We do not claim "zero incidents"; we claim "specific incidents with known root causes do not recur".**<br>
> **"A path went from recurring to zero" is more convincing than "how many days it ran"** — because it is real continuous observation.<br>
> **Raw records are not published with this document** — **the numbers here cannot be independently recomputed by a third party** (a boundary we acknowledge).

---

## Want to try it right now? (reproducible entry point)

```bash
cd skills/agent-session-health-check
python3 scripts/check.py ../../examples/sample-session.jsonl
```
> **`examples/sample-session.jsonl`** is a **healthy sample** (16 lines, no real data at all).<br>
> **`examples/bad-*.jsonl` are 4 bad samples** — **proving "bad sessions are caught"**, not just green-run:<br>
> | Bad sample | Expected |
> |---|---|
> | `bad-seq-duplicate.jsonl` | **exit 3** (duplicate seq) |
> | `bad-seq-gap.jsonl` | **exit 3** (seq gap) |
> | `bad-water-critical.jsonl` | **exit 2** (headroom -36960, critical) |
> | `bad-not-jsonl.txt` | **exit 3** (unsupported format) |

---

## Contents

| Path | What |
|---|---|
| [`STANDARD.en.md`](STANDARD.en.md) | **Full definition of the five contracts** (two names + MUST criteria + counter-examples + three-part incidents + OS mapping) |
| [`skills/agent-session-health-check/`](skills/agent-session-health-check/) | **Skill**: agent session health check |
| [`skills/agent-session-migrate/`](skills/agent-session-migrate/) | **Skill**: agent session migration |
| [`docs/best-practice.md`](docs/best-practice.md) | **Best-practice article** (incident → fix → reusable) |

---

## Reference implementations (all on GitHub — go read the code)

| Contract | Open-source implementation |
|---|---|
| **Discipline / Recovery** | [`dsh-retrace`](https://github.com/yamingmou/dsh-retrace) — undo / edit-and-resend / checkpoints |
| **Log / Audit** | [`dsh-log-contract`](https://github.com/yamingmou/dsh-log-contract) — log contract guard (pre-write validation + offline checkup) |
| **Continuity** | [`session-tape`](https://github.com/yamingmou/session-tape) — cross-product session migration (PyPI) |
| **Recovery / derivation** | [`session-fork-core`](https://github.com/yamingmou/session-fork-core) — session forking |

> ⚠️ **These are reference implementations by the same team — not independent third-party endorsement.** Run them, judge for yourself.

---

## Relation to existing work (**sources read · external framing**)

> ⚠️ **Every row below has been read from the source.** Framing: state **where we stand, what we can do, and what we are** — ⛔ **no internal self-assessment**.

| Existing | What it covers (verified) | ⭐ Where we stand · what we can do · what we are |
|---|---|---|
| **IETF Agent Audit Trail** (`draft-sharif-agent-audit-trail-11`) | ⭐ **pre-execution recording + SHA-256 hash chaining + verifier flow** | ⭐ **Same layer: what a log must record.**<br>**It defines the protocol; we provide executable checkers and criteria** — turning "the log must be compliant" into "a command you can run, plus counter-examples".<br>**We are**: an **implementation-level checking layer** above the protocol |
| **Microsoft hosted agent contract** | ⚠️ **The durable checkpoint is EXECUTION-layer** (handler retry); ⭐ **session history is explicitly NOT platform-managed** — the capability page states **"no platform-managed chat history; you manage state in your own code"** | ⭐ **Different layer: they handle execution-layer retry; we handle session-layer history integrity.**<br>**What we can do**: session-level criteria for consistency, traceability and recovery **when the platform does not manage history**.<br>**We are**: a session-layer contract **independent of whether the platform offers a checkpoint** |
| **Cloud vendors' Durable Agent** | ⭐ **Session-level branching already ships**: **AWS AgentCore Memory offers fork** (`fork_conversation`); Azure Durable offers persistence + recovery | ⭐ **Their product implementation vs our contract layer.**<br>**They branch inside a product; we give cross-product, verifiable session semantics** (can a branch move, does identity survive).<br>**We are**: **vendor-neutral** criteria and checkers |
| **Agentic OS research** (arXiv:2606.21129) | ⭐ **Has runtime behavior baselines** + audit-log hash chains; **checkpoint / recover / durable not covered** | ⭐ **Different focus: architecture and scheduling vs "what happens when a session breaks".**<br>**What we can do**: executable criteria and counter-examples for revert, recovery and audit.<br>**We are**: an **experience-based proposal for the session layer**, not an architecture study |

> ⚠️ **Correction log (citations checked twice)**: ① IETF — we once wrote "it only covers the format"; wrong, the draft includes pre-execution recording / hash chain / verifier. ② Microsoft — ⚠️ our earlier "correction" was wrong; the original quote is correct, and the durable checkpoint is execution-layer. The earlier "correction" is withdrawn.
> ⭐ **These two checks are the Audit contract applied to this document.**

## Not covered in this version

| # | Not covered |
|---|---|
| **1** | **Concurrency consistency** (sequence collision is a concurrency bug; this version only mentions detection under Recovery) |
| **2** | **Performance / cost** |
| **3** | **Log rotation / retention** (append-only has no upper bound) |
| **4** | **Upgrade compatibility (ABI / format versioning)** |

---

## License

MIT

---

_This is not a standards proposal — it's a list of pits we fell into. If it's useful, take it._
