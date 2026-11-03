# Step Back Understand

**To understand a thing, study the things that made it what it is.**

An explicitly invoked skill for **the agent's understanding during its work**. Inspect the thing, learn the mechanisms, predecessors, ideas and conditions that shaped it, then return to the task with a better-grounded understanding.

The idea comes from learning a musician through the artists and traditions that shaped them. Music is an analogy, not the primary workload. The same move can help an agent understand a codebase, design, product, method or decision. It is not simply researching more about the original subject, and it is not a requirement to write an influence report for the user.

## The loop

1. Inspect the thing you are working on and anchor the question.
2. Identify what made it this way.
3. Learn those shaping sources themselves, not merely their names or connections.
4. Trace further back where it improves understanding.
5. Return to the original thing and use that understanding in the requested work.

Depth stays flexible. Deeper understanding can be the outcome without an immediate practical payoff. Evidence matters: composition, documented influence, interpretation and unknown relationships are different claims, and uncertainty must survive the return to the task.

## Install

Clone this repository:

```sh
git clone https://github.com/neonotics-png/step-back-understand.git
```

Copy the included [`step-back-understand`](./step-back-understand) directory into your agent's skill directory. Discovery paths differ by runtime. The portable entry point is [`SKILL.md`](./step-back-understand/SKILL.md).

## Invoke

Invoke the skill by name or explicitly ask the agent to use this method. It does not activate automatically on unfamiliar work.

```text
Use step-back-understand while fixing this duplicate-job bug. Understand
what shaped the workflow, including the relevant queue and storage behavior,
then make and verify the fix. Keep the final response focused on the result.
```

```text
Use step-back-understand before adapting this search interface for our app.
Study the interaction patterns and constraints behind it, then design for
our users rather than copying its surface.
```

```text
Use step-back-understand to assess whether this evaluation method fits our
agent workflow. Learn the problem it was designed for and the foundations
it relies on before recommending how, or whether, to use it.
```

These are illustrative prompts, not completed demonstrations. The agent should return the requested work, with relevant evidence and uncertainty. A separate lesson for the user is optional. Learning means better-grounded task understanding, not model retraining or automatic durable memory.

## Which step back?

- **Step Back Understand:** study what shaped a subject, even when nothing has gone wrong.
- **[Step Back Protocol](https://github.com/neonotics-png/step-back-protocol):** use `step-back-evaluate` to reframe stalled work and repeated failed approaches.

This skill stands alone; the recovery skill is not a dependency.

## Status and evaluation

Agent-learning revision in development. **This revision has not been behavior-tested on agent work.** Source inspection is not proof that it improves agent performance.

[The evaluation plan](./docs/agent-work-evaluation.md) defines task-centered comparisons: correctness, justified decisions, transfer to a changed case, evidence calibration and research cost. Earlier explanation-focused experiments in [PR #1](https://github.com/neonotics-png/step-back-understand/pull/1) do not establish those outcomes for this revision.

Publishing or cloning the repository does not activate the skill in a runtime.
