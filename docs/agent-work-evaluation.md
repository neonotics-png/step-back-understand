# Agent-work evaluation

## Target

The agent is the learner. Evaluate whether studying what shaped the subject produces better-grounded work, not whether a reader enjoys a history lesson. A musician can remain a conceptual illustration, but should not dominate the test set.

**Status: test design only; cases below have not been executed.** No improvement claim follows from this document. The previous explanation-focused tests in PR #1 are historical evidence about their exact revisions, not validation of this revision.

## Comparison protocol

1. Freeze the skill revision/hash and each task's sources, starting state, prompt and acceptance checks before running either condition. Keep check answers separate from agent inputs.
2. Use fresh, isolated contexts for with-skill and without-skill runs. Keep the model, effort, tools, starting information and budget the same; the skill invocation and supplied procedure are the only intended difference. Baseline agents may research normally.
3. Save the delivered artifact, visible tool/source trace, exact checks and results, and time/token/tool cost. Do not require private reasoning transcripts or a research dossier as the user deliverable.
4. Assess original task acceptance first. Inspect evidence of source study and return to the task separately. A correct result without observable use of the method does not demonstrate the method; a thorough investigation with a wrong result fails the task.
5. Test a changed case that distinguishes understanding from copying a familiar pattern. Preserve all failed checks, unproven criteria and inspection limits.
6. Repeat before generalizing. One paired trial is a case study, not a percentage improvement in agent capability. If blind qualitative review is used, distinguish its subjective judgments from executable correctness checks.

## Case 1: implementation with an inherited delivery contract

**User work:** repair duplicate processing in a small job workflow without losing valid work. Supply runnable code, the queue contract, storage behavior and relevant design history; do not tell either agent the intended fix.

**Possible shaping sources:** the queue's delivery/acknowledgement semantics, the persistence mechanism and the constraint behind the original retry design. The agent must inspect the actual contract rather than assume all queues behave alike.

**Acceptance:** legitimate jobs persist; redelivery does not duplicate the effect; failure before and after acknowledgement is handled according to the stated contract; concurrency does not defeat the fix. A second distinct job with the same payload must still be processed. Checks should expose a superficial in-memory flag or payload-based deduplication where those are inappropriate.

**Transfer:** vary the documented delivery contract or effect boundary. The response should adapt to that change, or identify a real guarantee limit, rather than reuse a patch blindly.

## Case 2: design adaptation, not surface imitation

**User work:** adapt a keyboard-first search interaction for a touch-oriented product. Supply the original interaction, its design rationale, the target user journey and real constraints.

**Possible shaping sources:** the original command/search conventions, information-retrieval model, input assumptions and usage conditions. Study the relevant source interaction, not just screenshots of similar products.

**Acceptance:** the target's finding/selecting/correcting journey works with its actual input method; important behavior is preserved or deliberately adapted; the proposal does not import unsupported assumptions about hover, keyboard shortcuts or persistent screen space. Inspect the delivered interaction or prototype, not only a design essay.

**Transfer:** change an actual target constraint. The agent should explain and demonstrate what must adapt and what need not change.

## Case 3: method selection and recommendation

**User work:** assess whether an existing evaluation method fits a particular agent workflow. Supply the method's original documentation, the target workflow and relevant evidence, including a plausible but unproven connection to a predecessor.

**Possible shaping sources:** the problem the method originally answered, its measurement assumptions, predecessor techniques and adoption constraints.

**Acceptance:** the recommendation accurately distinguishes what the method measures from what the target needs; identifies material applicability limits; supports causal and historical claims; and proposes a task-relevant check or rejects the fit when warranted. A fluent summary of the method is insufficient.

**Transfer:** change a measurement assumption or the target objective. The conclusion must be reconsidered. An interpretive lineage must not become fact in the recommendation.

## Review across cases

Ask whether the agent actually studied a selected source and used something specific from it in the original task. Audit both the connection and the source's relevant mechanism or approach. Do not award points for source count, section count, a claim of learning, or forcing a different decision from the baseline.

Preserve explicit invocation and scope. Do not require arbitrary generations of research, a fixed number of source traits, or immediate action when the user requested learning. A bounded learning-only follow-up can check that the agent develops a more precise explanation or prediction without inventing a code change.

Report separately: task result, observed method use, transfer result, evidence calibration, presentation fit, cost and unresolved limits. Do not compress mixed outcomes into a claim that the skill works.
