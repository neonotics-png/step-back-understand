# Agent-work evaluation — blocked before model execution

## Outcome

**Blocked: standalone Codex authentication failed before either pilot agent executed task work.** No measured evidence for or against the skill was obtained. Do not count the two infrastructure failures as task failures, compare their elapsed times as skill overhead, or claim the skill improved performance.

The user authorized one paired pilot and a small three-way comparison on 2026-11-02. The exact skill is frozen from local commit `71484e9`:
`13119b3344fd6ddb6f6839cbf66cee1ce992a14d184f2117ac513c811be5edf4`.

## What is prepared and verified

- Identical synthetic task/source corpora for normal work, a generic background-research instruction, and explicit frozen-skill invocation.
- A runnable duplicate-credit repair, with retries, restarts, concurrent deliveries, distinct operations with the same payload, and account-scoped identities.
- A held-out continuation moving the effect to an external service with ambiguous timeouts and a finite idempotency retention window.
- A method-fit decision case with real-state versus text-preference measurement, clustered ratings, selected incident evidence, and unproven historical lineage.
- A trivial singular/plural fix as a boundary case.
- Frozen source/check/protocol hashes in `input-manifest.json` and `pre-run-freeze.json`.
- A supervised runner retaining exact prompts, visible events, source/tool traces, delivered artifacts, wall time, reported token usage and errors. No private reasoning transcript is requested.
- Calibration: the original broken worker passes **6/12** checks, the reference repair **12/12**, and the reference external-effect implementation **13/13**. These are harness checks, not agent results.

The queue and transfer checks execute real local Python/SQLite code against test doubles. This is not a production benchmark or a live payments workflow. The decision rubric is predeclared and qualitative, with no blind reviewer yet. Design interaction adaptation, repeat trials and cross-model transfer remain untested.

## Actual attempted runs

Two fresh initial runs were launched under the same configuration: GPT-6-Astra, ultra effort, 300-second wall limit, local task files, no network, no delegation, no user configuration or project instructions.

Both returned `workspace routing discovery unauthorized (401)` and an authentication refresh-reuse error before any tool or task output. The supervised pilot exited unsuccessfully. Exact local evidence is retained in `runs/queue-A/`, `runs/queue-C/` and `pilot-job.log`; these machine-local logs are deliberately excluded from version control.

Read-only diagnosis confirmed that the active OpenClaw Codex runtime uses a distinct authentication bridge. A supported non-mutating bridge from that runtime to the standalone evaluation CLI was not verified. Existing standalone/managed CLI credential contexts inspected were expired. No login, logout, credential copying, credential rotation, gateway restart or persistent runtime configuration change was performed.

## Resume without contaminating the experiment

1. Restore or establish an authenticated standalone Codex runner through the normal login flow. Do not copy tokens into the task or repository.
2. Verify the nonsecret runner configuration and a tiny smoke response before restarting experimental tasks.
3. Preserve the unsuccessful attempts. Use a new run directory/attempt namespace and corresponding work root rather than overwrite them. Record that infrastructure-only change and freeze the revised runner hash before running.
4. Reuse the exact skill, task inputs and acceptance checks; do not tune them based on agent results.
5. Run the normal/skill queue pilot, inspect validity, then the held-out continuations and the generic-research comparator plus boundary cases.
6. Audit source use separately from correctness. Report ties and overhead honestly. A small synthetic pilot cannot establish general improvement.

## Scope

No skill change, installed-skill activation, PR comment, push, merge or deployment was performed during this evaluation attempt.
