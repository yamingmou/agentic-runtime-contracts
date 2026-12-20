# Agentic Runtime Contracts · Five Runtime Proposals (v0.8)

[中文](STANDARD.md) ｜ **English**

> **Agentic OS can run now. But "what makes it trustworthy after it runs" — nobody has systematically written that down.**

**Version**: v0.8 (proposal) · **Data as of**: 2026-12-05 (session running continuously for **three-plus months**) · **License**: MIT
> ⚠️ **Data updates with the repo** — "uptime" and "incident density" are computed as of this document's update date; they are not frozen.

---

## One line: why us (**read this first**)

> **Scale**: **1,365 DSH sessions** (**44 main** + **1,321 subagent**) plus **66 WorkBuddy sessions** (**cross-platform**).<br>
> **Span**: the longest session covers **108.6 days** (2026-08-18 → 2026-12-05); **60 sessions span ≥30 days, 25 span ≥60 days, 7 span ≥90 days**.<br>
> **Cross-platform (WorkBuddy, 66 sessions)**: longest **106.9 days** (2026-08-20 → 2026-12-05); **7 span ≥30 days, 6 span ≥60 days, 4 span ≥90 days**.<br>
> All five contracts come from **first-hand incident records across this whole session cluster** — **not a single-session sample**.

---

## Who we are: sedimented history, not architecture design

> **This is the most fundamental difference between this document and most "standards proposals".**

| Conventional architecture / design camp | Us |
|---|---|
| Starts from **"how it should be"** | Starts from **"what broke, and how we fixed it"** |
| **Architecture diagrams / design docs** | **Incident records / fix records** |
| **Benchmarks / controlled experiments** | **Uptime / continuous observation** |
| **Standard clauses** | **Experience checklist** |
| **Standards seat** | **Proposal seat** |

> **We did not derive these five from an architecture design; we "lived them out" over three-plus months of running.**<br>
> ⇒ **So the "validation" in this document is history, not benchmarking** — **"did it happen again afterwards" is more convincing than "sampling pass rate".**

---

## Three things we cannot do (**read this before the five**)

| # | What we cannot do | See |
|---|---|---|
| **1** | **We cannot make logs "immutable"** — append-only can still be rewritten; all we can promise is "tampering will be detected" | §3.2, note under 3.2 |
| **2** | **Of the 46 issues found in September, how many were new vs. pre-existing — we did not split that out** | §7.2 note |
| **3** | **We only claim "checkable", not "recomputable"** — negative assertions cannot be recomputed | §7.3 |

> **Admit what we cannot do first, then say what we can** — that is how to read this document.

---

## 1. The five contracts (**we keep our own words — and say so**)

> ⚠️ **These five words are our language, not a map onto industry-standard terms.**<br>
> Industry readers may try to map them to `syslog` / `auditd` / `HA` — **those mappings are not accurate**, and we do not pretend they are.

| # | Our word | One line | Our mechanism (maps onto OS concepts) |
|---|---|---|---|
| **1** | **Discipline** | **Bind validation to the object, not to the door** | Boundary + detectable violations (≈ SELinux AVC / seccomp records) |
| **2** | **Log** | **Never "cannot be changed" — only "changes will be found"** | append-only + write validation + tamper detection (≈ journal checksum / hash chain) |
| **3** | **Continuity** | **After the move, the target product must accept it — that's what "moved" means** | state exportable + equivalent after migration (≈ disk format upgrade / forward compat) |
| **4** | **Recovery** | **Fail outright rather than silently half-succeed** | crash consistency + history intact (≈ fsck / WAL replay) |
| **5** | **Audit** | **Verifying yourself does not count as verification** | results independently recomputable (≈ reproducible tests / regression baseline) |

---

## Boundary statement: what we are not (**read after the five**)

> **We are not a standards body; this is the proposal seat, not the standards seat.**<br>
>
> - This is a **"lessons-from-the-trenches report + sedimented experience"**, not a mandatory spec, and we do not claim universality.<br>
> - Each of the five contracts **maps to an incident we actually hit**; **each comes with "what happened after"** (running results, not benchmarks).<br>
> - The posture is **"report how we survived"**, not **"teach others how to live"**.<br>
> - If it's useful, take it; if you disagree, we welcome the challenge.

---

## 2. Discipline

### 2.1 Definition
The runtime must have **explicit boundaries**: who can do what, how far, and what happens on violation.<br>
**A boundary is not an "allow list"; it is "violations are detectable".**

### 2.2 Criteria (MUST + minimal decidable check)
| # | MUST | Minimal decidable check |
|---|---|---|
| **1** | Every capability has an explicit boundary | List capabilities, mark each "allowed / not allowed" |
| **2** | **Bind the boundary to the "object", not the "entry point"** | For the same object, check **all write paths** validate (one that doesn't ⇒ fail) |
| **3** | Violation attempts are recorded | "violation rejected" is findable in the log |
| **4** | **Capability-probe failure must "degrade + visibly warn", not throw and block** | Simulate host capability missing ⇒ should degrade and warn, ⛔ not fail to start |
| **4b** | ⭐ **Counter-example must go red** | Construct a violating call ⇒ **must be rejected and logged**; if not ⇒ the criterion does not hold |
| **5** | **Default off + allowlist** (not listed ⇒ no action, no session read, zero I/O) | Check default config: with no allowlist, is it **really zero I/O** |
| **6** | ⭐ **Intra-log ordering (seq + time)**; a non-monotonic sequence **must carry a cause classification + confidence + decision rule** | ⛔ Reporting "it went backwards" is not enough |
| **6a** | **Seq non-monotonicity** causes: `old-cursor-replay` / `concurrent-writer` / `format-mix` | Classified by kind |
| **6b** | ⭐ **Time non-monotonicity** causes: `clock-skew` and those in 6a<br>⚠️ **Evidence level: constructed samples only, no real incidents** | **Same shape as 6a** (not forbidden, but a cause is required) |

> **Criterion 4 comes from our own measured lesson**: **"fail-loud is an infrastructure obligation, but in a plugin ecosystem it is an incident source"** — two third-party plugins failed to start the whole environment after a host upgrade because of fail-loud behavior.

### 2.3 Counter-examples
| # | Counter-example | Why it fails |
|---|---|---|
| **1** | Document says "do not cross the boundary" | **Self-discipline ≠ boundary** |
| **2** | Validate at only one entry point | **A boundary effective at one entry point is no boundary** |
| **3** | Permissions configured but no log | **Cannot find out when it breaks** |
| **4** | Probe failure blocks startup | **One plugin's problem takes down the environment** |

### 2.4 Incident (incident → fix → reusable)
> **Incident**: the same session log had **two entry points** — the read path enforced event-shape validation (validation function had 3 call sites repo-wide, all on the read side), while **the write path validated nothing** (the only check was "can it be JSON-serialized"). A caller misspelled one field name (`ts` instead of `time`), **the write succeeded with zero errors**, and the session became **permanently unopenable**. Public-package test: **7 variants, 6 bricked**.<br>
> **Fix**: **bind the boundary to the object, not the entry point** — put validation in the "object layer" shared by all write paths.<br>
> **Reusable**: **"list every write path and confirm each validates"** — one that doesn't, and the boundary does not exist.

### 2.5 What happened after (**result, not benchmark**)
| Item | Result |
|---|---|
| **Fix date** | 2026-09 (public-package fix) |
| **Since** | **Running through 2026-12-05 (three-plus months)** |
| **Same class of incident** | **"write with zero errors destroys session" has not recurred** (**per our records**; ⚠️ **not independently recomputable by a third party**) |

---

## 3. Log

### ⭐ 3.5 System-injected messages must be able to identify themselves

> **Observed (2026-12-20)**: an injected card was written as `user/message` with `role=user` and **`source.kind="user"`** — indistinguishable from a real user message. The only way to recognise it was a text prefix (`[hotzone-card:`), so hiding it in the UI depends on string matching.

| # | MUST | Minimal check |
|---|---|---|
| **A** | ⭐ **A system-injected message MUST carry a distinguishable `source.kind`** (e.g. `"system-injection"` / `"hotzone"`) — ⛔ **never reuse `"user"`** | Read the event: `source.kind` is not `"user"` |
| **B** | `role` may stay `user` (it still counts in the model's prompt) | — |
| **C** | ⭐ **The presentation layer hides by `source.kind`, not by a text prefix** | Change the prefix ⇒ still hidden |
| **D** | **Injected content MUST be auditable** (logged; at least `{cardId, turnRange, sha16}`) | Find that injection by id |

> ⚠️ **Basis**: "a system message is not something the user said" — **recognising identity by string content hides identity in the content; the contract wants it in `source`**.



### 3.1 Definition
The runtime must have an **append-only record of facts**: what happened, who did it, and the result.<br>
**The log is the fact layer; it does not judge.**

### 3.2 Criteria (MUST + minimal decidable check)
| # | MUST | Minimal decidable check |
|---|---|---|
| **1** | append-only (append only, no in-place edit) | Check for any "in-place modify" write path |
| **2** | **Changes will be found** (tamper-evident) | **Modify one record — is it detected** (hash chain / checksum) |
| **3** | Addressable | Every record has a stable anchor (`seq` / timestamp / hash) |
| **4** | Write validation (pre-write shape check) | A shape check exists on the write path |
| **5** | Exportable | Others can get the complete record |
| **6** | **seq strictly monotonic**; if not, provide a **cause classification** (old-cursor-replay / concurrent-writer / format-mix + confidence + decision rule) | ⛔ Reporting only "seq gap" is not enough; the cause is required |
| **7** | **Dual reading before write** (in-memory lastSeq ↔ file-tail lastSeq) | Mismatch ⇒ **refuse write** |
| **7b** | ⭐ **Counter-example must go red** | Deliberately corrupt one record ⇒ **must be detected**; if not ⇒ the criterion does not hold |
| ⭐ **8** | ⭐ **Three-point acceptance chain**: **`write-side ⊆ checker ⊆ read-side`** (**a chain, not equality**) | **Chain checker**: any broken link ⇒ red. **Anything that can be written must be readable** |
| ⭐ **9** | ⭐ **Criteria must live in every enforcement point**: each criterion must be installed at **all three (write / checker / read)**; ⛔ **installed at only one ⇒ the criterion does not hold** | **Criterion × enforcement-point coverage matrix**: **any empty cell = red** |
| ⭐ **10** | ⭐ **If write-admission "corrects" the input, it MUST return the corrected events and require callers to write those back** (⛔ never verify-only and hide the correction) | **Criterion**: the checker returns `{ ok, events }`; callers write back `events`; writing back the raw input ⇒ the criterion does not hold |

### 3.3 Counter-examples
| # | Counter-example | Why it fails |
|---|---|---|
| **1** | Claiming "immutable" with no detection mechanism | ⭐ **Immutability is impossible; only tamper evidence is achievable** |
| **2** | Recording results but not process | **Not reproducible** |
| **3** | No shape validation; you find out after corruption | **Once corrupted, permanently corrupted** |

### 3.4 Incident (incident → fix → reusable)
> **Incident**: a log field was misused — "uncached portion" was treated as "total input", making **the hit rate exceed 100%**, and the whole round's cost judgment was wrong.<br>
> **Fix**: **write the field semantics into the docs** ("total = cache-read + uncached"), and **every reading states its basis**.<br>
> **Reusable**: **"any number that is cited must state its basis"** — any cited number must state its basis (denominator / window / sampling).

### 3.5 What happened after (**result**)
| Item | Result |
|---|---|
| **Basis discipline** | **Since 2026-11, all water-level / cost readings must state `W + maxTokens + denominator`** |
| **Same class of incident** | **"uncached counted as total input" has not recurred** |

---

## 4. Continuity

### 4.1 Definition
The runtime's **session / task state** must be **migratable across versions and products**, and after migration it must be **real history**.

### 4.2 Criteria (MUST + minimal decidable check)
| # | MUST | Minimal decidable check |
|---|---|---|
| **1** | State is exportable | Exportable and independently parseable |
| **2** | **After migration it is real history** | The target product **opens it as its own session**, not an imported attachment |
| **3** | Migration is verifiable | **Source and target match record by record** (count + content) |
| **4** | Do not promise what cannot be promised | Events with no counterpart ⇒ **explicitly not migrated** |
| **4b** | ⭐ **Counter-example must go red** | Construct a "migrated but cannot run" fork ⇒ **criterion must report red** |
| **5** | **Format carries a version** | The exported file has `formatVersion`; **no version ⇒ not migratable** |
| **6** | **Order preserved** | After migration, records are in the original order; out of order ⇒ fail |
| **7** | **The "not migrated" list is explicit** | Explicit list of what is not migrated (tool calls / reasoning / model identity), communicated to the user |

### 4.3 Counter-examples
| # | Counter-example | Why it fails |
|---|---|---|
| **1** | Export as "chat history" | **That's a snapshot, not state** |
| **2** | Force-fitting tool calls | **No counterpart in the target ⇒ the new session is untrustworthy** |
| **3** | Manual fixing required after migration | **Not continuity** |

### 4.4 Incident (incident → fix → reusable)
> **Incident**: a forked session **could see history but could not run** — only the shell was moved; the execution body became an orphan, and the product did not recognize the derivative ⇒ fork failed.<br>
> **Fix**: **criterion = "product claims it + it can keep running"** (not "can see history"); **do not migrate model identity**.<br>
> **Reusable**: **"acceptance of a migration is that it can keep running, not that you can see it"**.

### 4.5 What happened after (**result**)
| Item | Result |
|---|---|
| **Cross-product migration** | **Implemented** (`session-tape`, open source, PyPI) |
| **Real-machine verification** | **Cross-product continuation as a normal session verified** (verified on real machines) |
| **Same class of incident** | **"shell-only" has not recurred** (after the criterion became "can keep running") |

---

## 5. Recovery

### 5.1 Definition
The runtime must recover from **failure / corruption / misoperation**, with **history intact after recovery**.

### 5.2 Criteria (MUST + minimal decidable check)
| # | MUST | Minimal decidable check |
|---|---|---|
| **1** | Failure is detectable | Integrity check (seq contiguous / no duplicates / no disorder) |
| **2** | Recoverable | Session unopenable ⇒ **can be repaired, not only rebuilt** |
| **3** | Recovery is verifiable | Structure intact + history not lost after recovery (sampling returns to the original text) |
| **4** | **A recovery action must declare its "scope + reversibility"** | **Display-layer recovery (reversible) vs. model-facing recovery (rewrites data)** — ⛔ no single "recover" button |
| **5** | **Fail outright rather than silently half-succeed** | A failed recovery must **raise explicitly** |
| **6** | Derivable | Fork from a point **without destroying the original record** |
| **7** | **Repeatable** (undo→recover→undo→recover) | Each round **creates a new record; history only grows** |
| **8** | **Idempotent** (repeat recovery writes nothing; repeat undo is explicitly rejected) | Do it twice; the second must **write nothing / explicitly reject** |
| **8b** | ⭐ **Counter-example must go red** | Construct a "silent half-success" recovery ⇒ **must report red** |

> **Criterion 4 comes from our own measurement**: **"recovery cannot have just one button"** — display-layer recovery is reversible; model-facing recovery rewrites data, so a standard should require declaring the scope.

### 5.3 Counter-examples
| # | Counter-example | Why it fails |
|---|---|---|
| **1** | Rebuild on error | **That's "start over", not "recover"** |
| **2** | History lost after recovery | **Recovered an empty shell** |
| **3** | ⭐ Silent half-success | **Most dangerous** — you think it's fixed, it isn't |
| **4** | Only one "recover" button | ⭐ **The user does not know whether data will be rewritten** |

### 5.4 Incident (incident → fix → reusable)
> **Incident**: **concurrent fork sequence-number collision** — two branches took the same derived sequence number / the same new id, and **the later write silently overwrote the earlier**.<br>
> **Fix**: **two UNIQUE constraints on the derivation ledger** + **post-write self-check, roll back on failure** (measured: after injection, verify FAIL ⇒ automatic rollback, **live session undamaged**).<br>
> **Reusable**: **"a repair action is the highest-risk write operation"** — ① take a snapshot before changing ② self-check after writing ③ author ≠ verifier.

### 5.5 What happened after (**result**)
| Item | Result |
|---|---|
| **Collision incident** | 2026-11-02, once (history compression on a live session) |
| **Since** | **No session seq collision through 2026-12-05** (about 30 days after 11-02; a separate measurement found 38 days with 0 occurrences; different windows — the window takes precedence) |
| **Incident concentration** | **Concentrated in September; no longer concentrated after** (qualitative; not a statistical conclusion) |

---

## 6. Audit

### 6.1 Definition
The runtime's **behavior and results** must be **independently reviewable**: not "I tested it and it's fine", but "someone else, with the same basis, computes the same number".

### 6.2 Criteria (MUST + minimal decidable check)
| # | MUST | Minimal decidable check |
|---|---|---|
| **1** | **Numbers are recomputable** | **Provide sha + basis + sampling**; others can compute the same value |
| **2** | Criteria are falsifiable | Explicit counter-examples |
| **3** | **Author ≠ reviewer** | Independent reviewer (different model / different member) |
| **4** | Failures are also recorded | ⛔ No silent dropping |
| **5** | **Version number is a contract, not a label** | **Same number ⇒ same object, mechanically verifiable**; changing only docs / only package content must be detectable |
| **6** | **One object, one number (ID1)** | The same thing has exactly one number |
| **7** | ⭐ **The verdict must state its own boundary** | **When it says green, say what was checked and what was not**; ⛔ **not only in `--help`** (readers read the verdict, not the help) |
| **7** | **Number is verifiable (ID2)** (declared version ↔ runtime identity digest ↔ artifact recomputation agree) | Disagreement ⇒ **red** |
| **8** | **Three release gates** (tree / package / **commit message**), each with a **counter-control that must go red** | Run all three; any counter-control not red ⇒ **the gate is empty** |
| **8b** | ⭐ **Counter-example must go red + recomputable** | **Any of the three (sha / basis / sampling) missing ⇒ criterion fails**; **this document's "three-plus months" does not satisfy "sampling" ⇒ already downgraded to "checkable"** |

> **Criterion 5 comes from our own measurement**: **"version number is a contract, not a label"** — same number must be the same object; changing content without changing the number must be detectable.

### 6.3 Counter-examples
| # | Counter-example | Why it fails |
|---|---|---|
| **1** | "I tested it" with no stated basis | **Not recomputable** |
| **2** | Ship on self-test green | **Author ≠ reviewer** |
| **3** | Report only successes | **Selective reporting = untrustworthy** |
| **4** | Version number is just a label | ⭐ **Same number, different object; nobody can verify** |

### 6.4 Incident (incident → fix → reusable)
> **Incident**: **three forms of false green** — ① self-tests green but real machine red; ② denominator tampering (counting failures as successes); ③ error messages pointing at the wrong fix.<br>
> **Fix**: **"can a third party recompute it"** as the sole criterion + **multi-role review** (skeptic / novice user / maintainer / cross-checker).<br>
> **Reusable**: **"verifying yourself does not count as verification"** — must be a non-author, ideally a different model.

### 6.4b ⭐ A real "green but cannot open" incident (**why criterion 7 exists**)

> **Incident**: a checking tool (57 rules + drift detection + 8/8 behavior probes) reported **"✔ no violations → ✅ PASS (structural green)"** for a log file;
> **the actual runtime read-back raised `SessionPersistenceCorruptionError` — the session could never be opened again**.
>
> **Three forms, one consequence**:
> | Form | Name | Harm |
> |---|---|---|
> | **①** | **False green** (0 violations but bricked) | Makes people trust a file that cannot be opened; **worst use: as a backup acceptance criterion** |
> | **②** | **Severity mismatch** (caught but graded warning) | Caught, but the semantics say "maybe"; the reality is "cannot open" |
> | **③** | **Acceptance-set mismatch** (write accepts / tool accepts / read rejects) | The common cause of the two above |
>
> ⭐ **Core insight**: **recomputable ≠ correct.**
> **A criterion can be recomputed, can be all green, and still measure something different from what the user cares about.**
>
> ⇒ ⭐ **Hence criterion 7: the boundary of a green must live in the verdict itself** — the tool's `--help` did state the boundary, but `check` ended with "✅ PASS".
> ⇒ **A boundary written in help is not written.**

### 6.5 What happened after (**result**)
| Item | Result |
|---|---|
| **Independent review** | **Routine** (multi-role) |
| **Real problems caught** | **Multiple times** (self-tests green but independent review caught real problems is now routine) |
| **Same class of incident** | **"ship on self-test green" has not recurred** (non-author review required before release) |

---

## 7. Our "result": three-plus months of continuous observation (**not a benchmark**)

> **This is the most persuasive part of the document — not "sampling pass rate", but "running history".**

### 7.1 Uptime

> **The session has run continuously from 2026-08-30 to 2026-12-05 (three-plus months)**<br>
> ⚠️ **Data updates with this document** (recomputed with the new cutoff next time)

### 7.1b The path that went to zero

| Path | Before | After |
|---|---|---|
| **write validation** (one wrong field name → unopenable session; **46 findings in September**) | concentrated in Sep | **since the 2026-09 fix, not observed** |
| **session seq collision** | **multiple** in Sep; **once (2026-11-02)** | **none after 11-02** |
> **The session has run continuously from 2026-08-30 to 2026-12-05 (three-plus months)**<br>
> ⚠️ **Data updates with this document** (recomputed with the new cutoff next time)

### 7.2 Incident concentration (**monthly, per our records**)
| Incident type | Sep | Oct | Nov | Dec (through 12-05) |
|---|---|---|---|---|
| **Session unopenable / load failure** | **46** | **2** | **3** | **3** |
| **Session seq collision** | multiple | **0** | **1 (11-02)** | **none after** |

> ⚠️ **Basis (important)**:<br>
> | Item | Basis |
> |---|---|
> | **"three-plus months"** | **2026-08-30 → 2026-12-05** (both ends inclusive) |
> | **"N" in the incident table** | ⚠️ **= number of message files that mention the incident** (`grep -l`, per month by filename), **not incident count** — **changes if the keyword or dedup rule changes** |
> | **"not observed after"** | ⚠️ **the fix date is only known to month granularity** (2026-09) ⇒ **we do not write "N days without recurrence"** |
> | **"incident concentration"** | ⚠️ **qualitative, no denominator** — **by day / by message volume the conclusion changes** (so not a statistical conclusion) |
> | **Raw records** | **not published with this document** — but **a redacted excerpt can be provided on request** (partial records at the time, identifying details removed); **records are retained** |

> ⚠️ **Honest disclosure**:<br>
> ① **"46 in September" is "46 found in a concentrated audit period", not "46 occurrences"** — September was also the most audit-active month, **including pre-existing issues**; **this table cannot distinguish "newly introduced" from "pre-existing discovered"**.<br>
> ② **What's really strong is not "how many days" but "a high-exposure path going to zero"** — **the same path (write validation / seq collision) went from concentrated in September to zero after October, and the root causes differ** (Nov–Dec "unopenable" was plugin bug / gateway, **not the same path**).<br>
> ③ **"Session unopenable" still occurred in Nov–Dec, but for different reasons** — **not our seq collision**.<br>
> ⇒ **We do not claim "zero incidents"; we claim "specific incidents with known root causes do not recur".**

### 7.2b First-hand readings (redacted)

| Item | Reading |
|---|---|
| **Recurrence after the fix** | **0 in a 38-day window** (within the observation window; untested is marked untested) |
| **Injection rollback** | **1 occurrence, zero damage** (verify FAIL ⇒ automatic rollback to the snapshot) |
| **Position assertion (n-1)** | **all compliant** |
| **Counter-examples** | **3/3 must go red** (all verified) |

### 7.3 ⚠️ First, be clear: this is "checkable", not "recomputable"
> ⚠️ **"Not observed again" is a negative assertion** — **negative assertions cannot be recomputed; they can only be checked**.<br>
> ⇒ **We do not claim "recomputable"; we only claim "checkable"** (**a redacted excerpt can be provided to check whether a given month had such incidents**).<br>
> ⇒ **This is also why the basis in §7.2 must be pinned down** (counting unit / denominator / window / dedup rule).

### 7.4 How we "validate" (consistent with history)
| Conventional benchmark | Our way |
|---|---|
| Sample N times, recurrence rate X% | **Run continuously for N days; incidents stop occurring** |
| Control group | **Before/after fix history comparison** |
| Confidence interval | ⚠️ **We have no confidence interval** (uptime is an observation window, not statistical confidence) |

---

## 7.5 Where the machine-checkable rules come from (**open-source implementations**)

> Several of the machine-checkable rules above **have implementations in our open-source repos** — go read the code:

| Contract | Rule | Open-source implementation |
|---|---|---|
| **Discipline** | Default off + allowlist (not listed ⇒ zero I/O) · three hard pre-write checks | [`dsh-retrace`](https://github.com/yamingmou/dsh-retrace) (private capabilities off by default; alerts persisted) |
| **Log** | seq strictly monotonic + cause classification · dual reading before write | [`dsh-log-contract`](https://github.com/yamingmou/dsh-log-contract) (pre-write validation + offline checkup) |
| **Recovery** | Repeatable · recovery-scope layering · idempotent | [`dsh-retrace`](https://github.com/yamingmou/dsh-retrace) (repeatable cases + idempotency) |
| **Audit** | One object one number (ID1) · number verifiable (ID2) · package content digest (ID6) · three release gates | [`dsh-log-contract`](https://github.com/yamingmou/dsh-log-contract) (runtime digest + three gates) |
| **Continuity** | After migration "product claims it + can keep running" | [`session-tape`](https://github.com/yamingmou/session-tape) (cross-product session migration, PyPI) |
| **Recovery / derivation** | Fork from a point without destroying the original record | [`session-fork-core`](https://github.com/yamingmou/session-fork-core) (session forking) |

> ⚠️ **Honest note**: **these repos are by the same team, which is not the same as "independent third-party verification"** —<br>
> they are **reference implementations**, not **external endorsement**. **You can run them and judge for yourself.**

---

## 8. How the five relate

```
        Discipline
             │  boundary
             ▼
         Log  ──────►  Audit
             │  fact        │  judgment
             ▼              ▲
       Continuity           │
             │  portable    │
             ▼              │
        Recovery ───────────┘
             │  recoverable
             ▼
        (back to running)
```

- **Discipline** is the **precondition** — without a boundary, the rest is empty
- **Log** is the **foundation** — the fact layer, input to Audit
- **Continuity** is the **guarantee** — portable, so you are not locked into one product
- **Recovery** is the **safety net** — recoverable when it breaks
- **Audit** is the **calibration** — whether the judgment is right

> ⚠️ **Log vs. Audit overlap but are not merged in this version** — **their failure modes differ** (Log breaks = cannot record; Audit breaks = wrong judgment).


---

## 9. How this relates to existing work (sources read · **external framing**)

> ⚠️ **Every row in this section has been read from the source.**
> ⭐ **Framing rule**: state **where we stand, what we can do, and what we are** — ⛔ **no internal self-assessment** (no "our differentiation weakens", no "we still have room").

| Existing | What it actually covers (verified) | ⭐ Where we stand · what we can do · what we are |
|---|---|---|
| **IETF Agent Audit Trail** (`draft-sharif-agent-audit-trail-11`, 2026-11-21) | ⭐ **All three present**: ① pre-execution recording ② SHA-256 hash chain (JCS + SHA-256) ③ verifier MUST chain check | ⭐ **Same layer: what a log must record.**<br>**It defines the protocol and format; we provide executable checkers and criteria** — turning "the log must be compliant" into "a command you can run, plus counter-examples".<br>**We are**: an **implementation-level checking layer** above the protocol, reusable across hosts |
| **Microsoft hosted agent contract** (2026-11-13) | ⚠️ **The durable checkpoint is EXECUTION-layer**: "your handler either safely reruns or resumes from a durable checkpoint" — **it is about not re-running the handler**.<br>⭐ **Session history is explicitly NOT platform-managed** — the capability page states **"no platform-managed chat history; you manage state in your own code"** | ⭐ **Different layer: they handle execution-layer handler retry; we handle session-layer history integrity.**<br>**What we can do**: give session-level criteria for consistency, traceability and recovery **when the platform does not manage session history**.<br>**We are**: a session-layer contract **independent of whether the platform offers a checkpoint** |
| **Cloud vendors' Durable Agent** | ⭐ **Session-level branching already ships**: **AWS AgentCore Memory offers fork** (`fork_conversation`); Azure Durable offers persistence + recovery | ⭐ **Their product implementation vs our contract layer.**<br>**They branch inside a product; we give cross-product, verifiable session semantics** (can a branch move, does identity survive).<br>**We are**: **vendor-neutral** criteria and checkers, not bound to any SDK |
| **Agentic OS research** (arXiv:2606.21129 *AgenticOS*) | ⭐ **Has runtime behavior baselines** + audit-log hash chains; **checkpoint / recover / durable not covered** | ⭐ **Different focus: architecture, scheduling and behavior baselines vs "what happens when a session breaks".**<br>**What we can do**: executable criteria and counter-examples for revert, recovery and audit.<br>**We are**: an **experience-based proposal for the session layer of a runtime** (five contracts + checkers), not an architecture study |

> ⚠️ **Correction log (our citations were checked twice)**: ① IETF — we once wrote "it only covers log format"; wrong, the draft already includes pre-execution recording / hash chain / verifier. ② Microsoft — ⚠️ **our earlier "correction" was wrong**; the original quote is correct (chat history is not platform-managed; the durable checkpoint is execution-layer). The earlier "correction" is withdrawn.
> ⭐ **These two checks are themselves the Audit contract applied to this document.**


## 9.5 ⭐ Coverage declaration (**which part of the object each contract covers**)

> ⭐ **Criterion**: an object has a full lifecycle (before write / after write / before migrate / after migrate); a contract must say which parts it covers. An empty cell means **this contract is not responsible for that part**.

| Contract | Object | Before write | After write | Before migrate | After migrate |
|---|---|---|---|---|---|
| **Discipline** | one write | ✅ boundary | — | — | — |
| **Log** | one write / one file | ✅ write admission | ✅ detectable / auditable | ⚠️ declared | — |
| **Continuity** | one substrate | — | — | ✅ portable | ✅ lossless verified |
| **Recovery** | one session | — | ✅ recoverable | — | ✅ intact |
| **Audit** | all three | — | ✅ recomputable | ✅ recomputable | ✅ recomputable |
| ⛔ **Context management** | a span of conversation context | — | — | — | — |

> ⛔ **Not covered by this version: context management** (runtime implementation capabilities such as context compaction).
> ⇒ ⭐ **The five contracts do not include context** — **that is a boundary, not an omission.**

---

## 10. Honest boundaries

| # | Boundary |
|---|---|
| **1** | **This is a v0.8 proposal** — definitions and criteria will iterate |
| **2** | **We are not a standards body** — this is an experience proposal, not a mandatory spec |
| **3** | ⚠️ **Not covered in this version**: **concurrency consistency** (collision is a concurrency bug; only detection is mentioned under Recovery) · **performance / cost** · **log rotation / retention** · **upgrade compatibility (ABI / format versioning)** |
| **4** | ⚠️ **Reference implementations bind to our specific products** — but **the contracts themselves are implementation-independent** |
| **5** | **Numbers carry a cutoff date** (three-plus months = as of 2026-12-05) — **updates with the repo** |
| **6** | ⚠️ **"Incident concentration" is qualitative, no denominator** — **different denominators yield different conclusions** (per-day / per-message-volume), **so it is not a statistical conclusion** |

---

_License: MIT · This is not a standards proposal — it's a list of pits we fell into._
