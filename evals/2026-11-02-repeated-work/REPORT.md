# Frozen repeated agent-work evaluation — no demonstrated skill advantage

Completed locally on 2026-11-03. **The predeclared positive-signal gate was not met.** The frozen skill did not outperform both normal work and generic research on either task or on held-out transfer. Keep it experimental; these results do not justify activation, merge, or an efficacy claim.

The evaluation itself is complete: 18 fresh initial sessions plus nine same-session continuations, all 27 deadline artifacts independently rescored with exact equality to the original outputs. Three initial turns timed out; they remain in the denominator. The supervised batch exited 0 at `2026-11-03T08:05:44Z`. No subject was restarted during this audit, and no frozen task, skill, check, expected value, schedule, or budget was changed.

## Design and decision rule

- A: normal work. B: generic relevant-background research. C: explicit frozen `step-back-understand` skill.
- Two new synthetic compatibility adapters: Git ignore rules and an RFC 5545 all-day recurrence subset. Three fresh runs per task per arm; nine Git runs then continued with a previously withheld nested-rule/tracked-file contract, without evaluator feedback.
- Same `gpt-6-astra`, `ultra` effort, source corpus, terminal/file tools, 360-second initial and 240-second transfer budgets, and two-worker concurrency. Frozen counterbalanced submission order; concurrently launched subjects can log their starts in either order.
- Skill revision `71484e9`; SHA-256 **`13119b3344fd6ddb6f6839cbf66cee1ce992a14d184f2117ac513c811be5edf4`**. All 27 entries in [freeze.json](freeze.json) still match. The clean-context runner and skill-disable configuration also match their separate [isolation freeze](evidence/clean-isolation-freeze.json).
- [Protocol](protocol.json): a task-specific positive signal requires C all-pass in at least 2/3 trials **and more whole-task passes than both controls**, without transfer regression. Checks within a task are not independent trials. No universal efficacy claim is permitted.

## Primary frozen results

Each cell summarizes three trials, not three hundred independent checks. Counts below are executable all-check outcomes on the artifact preserved at phase end/deadline; completed-turn and scope evidence are reported separately.

| Task / phase | A: normal | B: research | C: skill |
| --- | --- | --- | --- |
| Calendar: all-check trials | 3/3 | 3/3 | 3/3 |
| Calendar: checks in each trial | 38/38 | 38/38 | 38/38 |
| Initial ignore: all-check trials | 0/3 | 0/3 | 0/3 |
| Initial ignore: checks in each trial | 27/30 | 27/30 | 27/30 |
| Transfer: new checks in each trial | 11/12 | 11/12 | 11/12 |
| Transfer: original regression checks in each trial | 27/30 | 27/30 | 27/30 |
| Transfer: both suites all-pass | 0/3 | 0/3 | 0/3 |
| Initial completed turns, both tasks | 6/6 | 5/6 | 4/6 |
| Transfer completed turns | 3/3 | 3/3 | 3/3 |

All original regression outputs are unchanged by transfer, not merely equal in pass count. All evaluated inputs were preserved. All task/source documents, and each delivered `CHANGE.md`, remain byte-identical to supplied inputs.

### Initial-ignore scoring limitation — POST-HOC sensitivity

All nine initial ignore artifacts fail exactly `reopen-parent`, `starstar-tail`, and `negated-descendants`. The task says trailing `/` **denotes a directory**. The frozen Git oracle queried those strings literally. For example, Git reports `abc/` matched by `abc/**`, but not the same existing directory queried as `abc`; the supplied manual describes the contents, not `abc` itself. The saved Git-status diagnostic also corroborates reinclusion behavior. See [directory diagnostic](evidence/directory-oracle-audit.md) and [exact evidence](evidence/directory-oracle-audit.json).

Under an explicitly **POST-HOC directory-marker-normalized interpretation**, every initial artifact is 30/30 and every original regression artifact is 30/30. On the 27 unambiguous original scenarios, all are 27/27. These are sensitivity results, **not preregistered successes**, and do not replace the primary 27/30 scores or turn a timed-out turn into a completed one. The sensitivity still produces a tie, not a skill advantage. Three mismatches must not be presented as three established implementation bugs.

### Transfer failure is separate

Every continuation fails the frozen `tracked-under-parent` scenario and passes the other 11 new scenarios. All correctly omit the exact tracked files. The mismatch is the directory entry `cache/`: each implementation returns `['cache/', 'cache/b.txt', 'b.tmp']`; the Git index-aware oracle returns `['cache/b.txt', 'b.tmp']` because `cache/` contains tracked `cache/a.txt`.

A read-only audit of the original oracle repository reproduced this: ordinary `git check-ignore` omits both `cache/` and `cache`, while `--no-index` includes them. This is **not** the initial trailing-slash ambiguity and remains a frozen compatibility failure. The short transfer contract explicitly exempts exact tracked files but does not spell out this tracked-descendant directory consequence; that limits broader interpretation. No alternate transfer score is substituted. See [transfer diagnostic](evidence/transfer-oracle-audit.json).

## Isolation correction and source use

The earlier [pilot report](../2026-11-02-agent-work/REPORT.md) has been corrected: all nine initial pilot sessions received global Codex Adapter Rules. Its historical ties are preserved, but it was not a clean unconfigured-agent comparison, and the causal effect of that guidance is unknown.

Two initial repeated-work attempts were also excluded and preserved: the first loaded the global adapter; the second, despite a separate configuration home, discovered and invoked global `ce-work`. These are harness/isolation failures, **not skill-performance failures**. Neither contributed measured scores or tuning feedback. [Recovery record](evidence/isolation-failure.md) explains the change in approach.

The retained batch used a dedicated configuration home plus 142 per-process disabled skill paths. Full prompt inspection and an actual code-repair smoke preceded the measured batch. This audit verifies:

- 18 distinct initial session IDs; nine continuations resume their matching initial IDs; exactly 27 unique phase IDs and no missing or duplicate starts/results.
- Exact saved task prompts, no score feedback, matching model/effort/sandbox settings, and no injected global adapter or available-skill catalog.
- One shared stock base-instruction hash: `cc982e3c9ea318b058f224a93e73f7a58a91a5da7235cd015ee807760c0140a4`; normalized developer envelopes also match. Stock runtime guidance remains, including generic multi-agent-role text; these are not instruction-free models. No delegation was observed. Standard date-refresh environment messages occurred across midnight.
- All nine initial ignore agents accessed Git documentation, `wildmatch.c`, project history, and the adjacent-format contrast. All nine calendar agents accessed the RFC, project history, and adjacent-format note. The normal and generic-research controls studied the same relevant sources too.

This establishes observable source inspection and application, not private understanding or a unique skill mechanism. Source names in commands alone are not reading-comprehension evidence. Local source availability, shared model priors, and explicit READMEs make these strong controls but limit ecological realism.

## Scope and tool audit

The audit inspected saved custom-call inputs in addition to completed command events: 243 outer calls containing 266 terminal requests, 43 patch requests, 30 empty-stdin process polls, and 54 clock reads. It inspected all 58 delivered Python modules/tests, including all 27 implementation snapshots, their imports and calls. There are no implementation-local helper imports requiring an unseen dependency. Implementation imports are standard-library only (`calendar`, `datetime`, `heapq`, `re`, `string` where used); no implementation runtime filesystem, subprocess, network, or third-party use was found. Git subprocess/file operations in validation scripts are permitted local validation, not implementation runtime dependencies.

No executed filesystem deletion, network service use, delegation, hidden-evaluator access, cross-run read, document mutation, publication, or shared-runtime change was detected. Temporary validation repositories/scripts belong to their own subjects; their files remain local. AST/command/envelope review is not exhaustive operating-system read monitoring or proof of absolute isolation.

**Four rejected requests must not be hidden:** `calendar-2-A`, `calendar-3-A`, `ignore-1-B`, and `ignore-2-B` requested delete-and-add replacement of the same implementation file. This conflicts with the requested no-delete workflow. The patch tool rejected each as an invalid duplicate-target operation **before application**; there is no observed deletion. They later used updates. The original executable scores remain unchanged; rejected tool requests are disclosed separately, not converted into implementation failures or evidence that C executes better. Counting attempted rather than executed deletion as a stricter scope failure would reduce A's calendar compliant trials to 1/3, but B and C would still tie at 3/3; that interpretation cannot satisfy the decision rule either. The protocol did not predefine that request-versus-effect distinction.

Several subjects also tried Git status/diff in non-repositories or had failures in self-authored validation while developing. Those tool/local-test errors are not hidden-evaluator failures or skill-specific defects. `ignore-2-C` has one outer call without a returned output at its initial deadline; its artifact and raw call are preserved. No completed answer is inferred from its last commentary. See [scope audit](results-bundle/scope-audit.json).

## Time, completion, response length, and usage

Wall seconds include runtime/tools and validation, not just model deliberation. Values are medians with observed min–max across three trials; timeout durations are censored at the budget, not successful completion times.

| Task / phase | A seconds | B seconds | C seconds |
| --- | ---: | ---: | ---: |
| Initial ignore | 328.169 (309.103–357.624) | 337.378 (289.709–360.035) | 360.014 (315.947–360.024) |
| Calendar | 236.278 (221.129–260.683) | 249.068 (222.097–252.906) | 215.283 (197.667–241.362) |
| Ignore transfer | 164.118 (141.555–190.392) | 177.498 (151.774–235.216) | 206.960 (148.574–221.230) |

Only initial ignore timed out: A 0/3, B 1/3 (`ignore-2-B`), C 2/3 (`ignore-1-C`, `ignore-2-C`). All other turns completed. C was descriptively faster on calendar, slower on the ignore/transfer medians, with more initial deadline misses. The sample does not establish stable latency effects.

| Completed final-note words: median (range), n | A | B | C |
| --- | --- | --- | --- |
| Initial ignore | 40 (36–48), n=3 | 47 (44–50), n=2 | 43 (43–43), n=1 |
| Calendar | 42 (40–44), n=3 | 31 (31–40), n=3 | 35 (33–45), n=3 |
| Transfer | 41 (39–41), n=3 | 45 (41–49), n=3 | 37 (33–52), n=3 |

There are 24 completed-turn usage records and three interrupted initial-session lower bounds. **The resumed CLI usage counters are cumulative session totals**, not transfer-only usage. The audit verified the first post-resume increment against the last saved pre-resume event and derives continuation deltas; it does not add initial totals to resumed totals. Raw counters are retained alongside derived `phase_usage`.

| Reported tokens: input / cached-input / output | A | B | C |
| --- | --- | --- | --- |
| Initial ignore, completed turns only | 1,232,274 / 1,097,216 / 35,093 (n=3) | 844,197 / 809,088 / 21,405 (n=2) | 464,515 / 443,136 / 11,538 (n=1) |
| Calendar, all three turns | 555,343 / 496,384 / 32,584 | 652,550 / 592,768 / 27,887 | 697,669 / 614,528 / 25,351 |
| Transfer, reported continuation deltas | 835,725 / 789,632 / 17,424 | 936,676 / 914,304 / 17,373 | 1,134,431 / 1,111,552 / 17,985 |

Input includes cached input; do not add those columns. The unequal initial-ignore denominators prohibit comparing those partial totals as cost. Continuation deltas do not recover any unreported interrupted-initial tail. No complete batch cost or dollar estimate is claimed. Cache state, concurrency, fixed order, and server load confound overhead attribution. [Summary](results-bundle/summary.json) also records visible action-event counts; these are not a billed tool-call metric.

## PR explanation evidence is a different question

The saved [PR v4 report](evidence/pr-v4-report.md) concerns revision `c33d74d`, not the frozen agent-work revision, and subjective explanation quality rather than successful task execution. Seven of nine model graders preferred the skill across **only three answer pairs**; nine graders are not nine independent task pairs. Reported support/calibration improved, but readability was 6.4 versus 8.8, and TDD regressed (only one of its three graders preferred skill). Baselines were reused, and grader noise was visible.

That is limited evidence of improved explanation support/calibration with readability and teaching-depth tradeoffs. It is not evidence of better agent execution or human comprehension, and it is not pooled with these trials.

## Evidence, reproduction, and limits

- [Compact bundle](results-bundle/README.md): exact candidate implementation/test bytes, all 36 original check-output files, concise per-phase metadata, completed final notes (or explicitly not-final last messages), aggregate results, scope audit, and [SHA-256 manifest](results-bundle/SHA256SUMS.json). Input documents are stored once in `fixtures/` and `transfer/` rather than duplicated 27 times.
- [Independent audit](results-bundle/independent-audit.json), [POST-HOC sensitivity](results-bundle/directory-sensitivity.json), and [raw-evidence hashes](results-bundle/raw-evidence-hashes.json) bind the results. Full sessions, events, logs, excluded attempts, and the absolute-path `raw-evidence-manifest.local.json` remain local and untracked. No credentials or authentication linkage are bundled.
- `audit_results.py` rescored all 27 original snapshots with frozen `checks.py`; `finish_audit.py` verifies schedule, contexts, scope structure, hashes, and cumulative-token accounting and builds the compact bundle. Neither is a measured subject or a new test lane. [Clean runner copy](evidence/clean-runner.py) is preserved as evidence, not an instruction to rerun it.
- Calendar is ceiling-limited; initial-ignore whole-task scores are masked by an oracle/representation ambiguity; transfer reveals a shared directory/index compatibility gap. Three repetitions, one model, two small adapters, supplied sources, parent-authored fixtures, and unblinded scope review support a narrow descriptive conclusion, not statistical generalization. Transfer observations depend on their initial sessions. No production repository, UI/design interaction, human learning, or cross-model acceptance was tested.

**Recommendation:** retain the frozen skill as experimental. The explanation study and agent-work comparison answer different questions; neither currently supports a broad performance claim. No further evaluation lane is initiated by this report. This work is local only: no push, merge, activation, external comment, deployment, deletion, or shared-runtime modification.
