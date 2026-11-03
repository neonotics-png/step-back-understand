# Isolation failure and recovery record

The first repeated-work batch was stopped after two initial sessions. Both visibly read the canonical workspace AGENTS.md and engineering standard outside the task. These attempts are excluded from evaluation results. The original runner, corpus, checks, source hashes, stopped task directories and logs remain preserved; no scored output was used to tune anything.

Mechanism: installed Codex 0.157.1 loads global Codex-home AGENTS.md independently of project_doc_max_bytes. `--ignore-user-config` only disables config.toml. Saved session envelopes directly contain the global adapter instructions. A guessed user_instructions override did not suppress them in prompt-debug. A per-process macOS read-denial profile suppressed them, but nested sandbox initialization prevented task tools from executing; smoke exit 0 did not satisfy artifact acceptance. That path was abandoned without changing shared settings or reducing sandbox requirements.

The replacement branch uses a dedicated Codex configuration root for this evaluation, with a local reference to the existing authenticated credential file outside the repository. No credentials are printed or committed. The standard workspace-write sandbox, denied tool network, no-delegation policy and original limits remain. A real write/read smoke plus instruction-envelope inspection must pass before trials restart. Root-only task inputs, frozen skill, checks and trial schedule remain unchanged.

Audit of the earlier pilot found the same global adapter injected in all nine initial sessions. Its executable scores remain historical observations, but it was not a clean unconfigured-agent comparison. Global source/proof guidance could have strengthened all baselines; that causal effect is unknown.

## Second contamination carrier

The first separate-home batch was also stopped after its first two sessions and before any scored completion. A baseline read `/Users/neonotics/.agents/skills/ce-work/SKILL.md`: global skills are discovered independently of the Codex configuration root. The trivial write smoke had not exercised that task-triggered behavior. Both contaminated batches are excluded. No task outputs were used to tune the skill, inputs or checks.

STEP-BACK EVALUATION

Actual problem:
- Isolate the entire model-visible host context, not merely AGENTS.md.

Is current work directly resolving it?
- Partially. The separate home removed global adapter injection but did not remove the independent user-skill catalog.

Root issue or symptom/tool/path fight?
- Root issue: incomplete preflight acceptance. A generic file-write smoke could pass despite task-specific skill activation.

Simplest path to move the real bottleneck:
- Explicitly disable all discovered skills with the supported per-process skills.config entries. Render and inspect the whole prompt for both instruction sources; exercise an actual code-repair smoke before measured runs.

Chosen next branch:
- different layer of attack

What stops now:
- No more measured trials based on authentication or a trivial write smoke alone. Full prompt-context absence and code-tool behavior must both pass.
