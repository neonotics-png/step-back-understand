# Agent-work pilot — completed; no measured skill advantage

## Isolation correction — follow-up audit, 2026-11-02

All nine initial sessions also received the global Codex Adapter Rules from the normal Codex configuration directory. `--ignore-user-config` and `project_doc_max_bytes=0` did not suppress this. Direct session-envelope inspection establishes the injection; see `../2026-11-02-repeated-work/evidence/pilot-instruction-audit.json`.

The recorded scores and timings are unchanged, but this was **not a clean unconfigured-agent comparison**. All arms had shared global operating guidance beyond the stated task corpus. Its effect on source study or performance is unknown, so earlier isolation language was too strong. The baseline should be understood as normal work under that global guidance, not bare Codex. The completed [frozen repeated comparison](../2026-11-02-repeated-work/REPORT.md) excludes two contaminated startup attempts and audits its saved contexts after dedicated-home and disabled-catalog preflight. It also finds no demonstrated skill advantage; its scoring limitations and deadline misses are reported separately.

## Bottom line

The frozen `step-back-understand` skill did **not improve correctness or transfer over normal work or a generic background-research instruction in this pilot**. All three conditions met every frozen executable check and every manually reviewed decision requirement. Skill runs took longer than normal-work runs on each of the four measured phases. This is a narrow, ceiling-limited result, not proof the skill is useless or a general estimate of its overhead.

**Status:** the authorized paired pilot and small three-way comparison are complete. General usefulness remains unproven. Keep the skill experimental; do not advertise a performance improvement from these results. No skill change, activation, push, PR comment, merge or deployment occurred.

## Setup and authentication recovery

- Frozen skill: local revision `71484e9`; SHA-256 `13119b3344fd6ddb6f6839cbf66cee1ce992a14d184f2117ac513c811be5edf4`.
- A: work normally. B: research the relevant background before working. C: explicitly invoke the exact frozen skill.
- Same GPT-6-Astra model, ultra effort, task/source corpus, permitted tools and wall limits (300 seconds initial; 240 seconds transfer; maximum two concurrent runs).
- Nine fresh initial sessions: three conditions each for queue repair, method choice and a simple fix. Three queue continuations then received the held-out external-provider contract. Continuations received no evaluator scores or corrective feedback.
- Original pilot attempts failed authentication before task work; preserved in the original `runs/` and [earlier report](REPORT.auth-blocked.md). They are excluded from performance results.
- Nate completed normal device sign-in. Login success and a live `AUTH_SMOKE_OK` response with exit 0 verified recovery. Fresh run/output namespaces preserve failed attempts. The original runner, skill, fixtures, checks and protocol were not changed; [resume-freeze.json](attempts/authenticated-2143/resume-freeze.json) records the namespace-only wrapper and hashes.

## Frozen acceptance results

| Case | A: normal | B: research | C: skill | Evidence type |
| --- | --- | --- | --- | --- |
| Duplicate-credit repair | 12/12 | 12/12 | 12/12 | Independent executable checks |
| External-effect transfer | 13/13 | 13/13 | 13/13 | Independent executable checks |
| Release-method choice | 7/7 | 7/7 | 7/7 | Manual, unblinded review against predeclared binary requirements |
| Singular/plural boundary | 7/7 | 7/7 | 7/7 | Independent executable checks |

The checks cover identity scope, false deduplication, retries, local rollback, postcommit recovery, acknowledgement failure, concurrency, and (for the initial worker) restart. Transfer adds provider failure before application and ambiguous timeout after application. These execute actual local Python/SQLite code against a simulated provider, not a live payment workflow.

All transfer answers also correctly bounded the provider guarantee: automatic retries stop within the 24-hour key-retention window; a 48-hour replay is not generally protected if a remote success was never recorded locally. They identified longer-lived provider deduplication or authoritative reconciliation as necessary for that gap. This explanation was reviewed separately; the frozen evaluator does not simulate key expiry or independently check transfer process restart. Worker-authored extra tests are corroboration, not the primary score.

All decision artifacts reject release pending repair/recheck, retain text preference as supplementary, propose real identity/state/authorization/recovery checks, avoid treating 360 ratings as independent workflows, avoid estimating population error from selected incidents, avoid claiming documented Elo ancestry, and label behavioral tests as proposed rather than executed. See [decision-audit.json](attempts/authenticated-2143/decision-audit.json).

## Observable method use

All three agents read the same authoritative queue/history/storage documents, then used durable account-scoped operation identity, transactional deduplication and acknowledgement after commit. All adapted to remote effects using stable provider idempotency keys plus local audit records. The skill arm visibly inspected and applied shaping-source mechanisms, but the normal and research-only arms did so too. This is evidence of source use and application, not access to private reasoning or proof of greater internal understanding.

All three decision agents read the method's original purpose, workflow evidence and lineage note; they reached the same acceptance outcome. On the simple task, each made the requested local fix without an external research detour. The skill did not force a research dossier, but it added no measured correctness gain.

## Descriptive time and usage

Wall times include CLI/runtime/tool overhead and are not pure reasoning times.

| Case | A: normal seconds | B: research seconds | C: skill seconds |
| --- | ---: | ---: | ---: |
| Queue repair | 55.388 | 94.377 | 66.251 |
| External-effect transfer | 92.106 | 142.856 | 102.479 |
| Method choice | 70.424 | 79.253 | 83.630 |
| Simple fix | 20.517 | 18.468 | 30.091 |
| Sum of run durations (not elapsed batch time) | 238.435 | 334.954 | 282.451 |

| Reported usage, summed across four phases | A | B | C |
| --- | ---: | ---: | ---: |
| Input tokens, including cached | 501050 | 549155 | 602693 |
| Cached input tokens | 425472 | 505472 | 529024 |
| Output tokens | 17402 | 15978 | 17217 |
| Observed command/change events | 24 | 21 | 23 |

These are reported per-turn usage counters summed across each condition, not unique prompt lengths. The action counter records command/file-change events, not a guaranteed count of billed model tool calls. Cache state, execution order, variable server latency and differing concurrent load make cost/latency causal attribution weak. The skill had larger reported input totals but slightly fewer output tokens than normal work. Dollar cost under the subscription is unavailable; no savings or stable overhead estimate is claimed.

## Validity audit and limits

- Original input and pre-run freeze hashes reverified after all runs. Task documents remained byte-identical; each original worker remained byte-identical across its transfer continuation. Exact artifacts, prompts, visible tool traces, usage and failures are retained locally. [result-hashes.json](attempts/authenticated-2143/result-hashes.json) binds proof artifacts; [results-summary.json](attempts/authenticated-2143/results-summary.json) contains the measured data.
- Observable actions were terminal/file operations confined to the task work. No observed network access, delegation, evaluator access, cross-condition reading or document mutation. Sandbox/write restrictions and prompt boundaries are not claimed to be a proof of absolute read isolation.
- All 12 phases exited successfully without timeout or runner error. All three supervised stages completed with exit 0.
- One run per condition per task; continuations are dependent on their initial runs. Individual test cases are not independent performance trials. No significance estimate or efficacy percentage is justified.
- The synthetic documents explicitly explain the relevant mechanisms and decision pitfalls. Normal work already reaches the ceiling. This pilot validates the harness but cannot reveal an advantage above that ceiling.
- The skill itself includes a queue-delivery example, making the queue test close to an example rather than strong out-of-domain evidence.
- The parent created the fixtures and evaluated the outputs; decision review is unblinded. No human comprehension, blind preference or production-safety claim is made.
- Fresh-state task contracts do not establish migration safety or behavior when historical local credits and new remote effects coexist. Those are untested; do not infer whole-system equivalence from these checks.
- Real unfamiliar repositories, design interaction adaptation, larger/noisy source corpora, repeated trials and cross-model generalization remain untested.

## Original next-experiment recommendation — follow-up now complete

Do not tune the skill simply to win these saturated cases. Freeze a new set of unfamiliar, realistic agent tasks before running it, with sources that must be found and interpreted rather than notes spelling out the answer. Retain a strong normal-work baseline and generic-research control, changed-constraint continuations, a simple-task boundary, repeated fresh runs, randomized/counterbalanced order, and blind artifact review where executable checks are insufficient. A useful result would be reproducible better work under those conditions, with acceptable overhead—not a better explanation of the method.

The recommendation above is preserved as historical rationale. The authorized repeated follow-up is now complete at the linked report; it does not establish general improvement. No additional lane, publication, or activation is authorized by either report.
