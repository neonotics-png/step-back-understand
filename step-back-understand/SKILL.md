---
name: "step-back-understand"
description: "Use when explicitly invoked: learn what shaped the thing you are working on, then bring that understanding back to the task."
---

# Step Back Understand

To understand a thing, study the things that made it what it is.

**You, the agent, are the learner.** Use this method to build a better understanding of the thing you are working with, not automatically to teach the user its history. The musician analogy is the intuition: studying the artists, traditions and conditions behind a musician can change how you understand that musician. Apply the same move to code, designs, methods, products, organizations or other subjects in your work.

Run when invoked by name or when the user explicitly asks you to use this method. An unfamiliar task alone does not activate it. Learning here means grounding your working understanding in inspected material; it does not imply model retraining or persistent memory.

## 1. Anchor the work and the thing

Identify the user's actual request, the thing you need to understand, and the aspect in question. Inspect the thing itself: relevant code, an artifact, observed behavior, a work, a specification or another representative source.

Begin with a useful starting scope when one is apparent. Ask only if ambiguity would materially change the inquiry. Do not substitute a history lesson for a requested fix, design or decision.

**Done when:** you have a concrete subject and an open question, grounded in what you inspected. If there is an active task, keep its requested deliverable and acceptance criteria in view.

## 2. Find what made it this way

Identify a small set of candidate shaping sources with explanatory value:

- the mechanisms, dependencies and protocols it is built from;
- predecessor systems, designs, ideas or methods it inherits or reacts against;
- the problems, environments, constraints and decisions that formed it;
- relevant people, practices, works and experiences.

For each candidate, identify what it might explain about the subject. Treat user-supplied names and apparent similarities as leads, not proof. Follow actual shaping relationships; a generic first-principles essay, dependency inventory or list of famous predecessors is not this method.

**Done when:** you have a small working map of subject → shaping source → what that source may explain.

## 3. Learn the relevant sources themselves

Study the selected sources as subjects in their own right, far enough to understand their relevant mechanisms or characteristic approaches, the problems they address, their assumptions and limits. Use their actual material where available: source code, specifications, papers, original works, design records, interviews or credible analysis. Merely confirming that the subject uses or was influenced by a source does not constitute learning it.

For example, finding that a workflow uses a queue is only the start. Study the queue's actual delivery and acknowledgement behavior before reasoning about that workflow's retries. The relevant depth depends on what you are trying to understand, not a quota of facts per source.

Keep a traceable basis for important claims: inspected file locations, checked documents or URLs, and observations. Distinguish:

- **Documented influence:** evidence explicitly establishes the shaping relationship.
- **Composition/dependency:** the source is an observed part of the subject; this alone does not prove historical inspiration or the reason for a design choice.
- **Interpretive comparison:** a grounded analogy or inference, not established ancestry.
- **Unknown:** a relationship not established by the available evidence.

Check that evidence supports the specific claim, not merely the topic. Say when you rely on analysis rather than direct inspection. Do not claim to have run, listened to, watched or inspected something you have not.

**Done when:** you can explain something substantive about each source you rely on, and distinguish what the evidence connects to the subject from what remains a hypothesis.

## 4. Follow depth where it helps

When a source remains opaque, investigate what shaped that source. Keep returning to the original question to decide which branches deserve attention. There is no fixed generation count or mandatory mastery threshold.

Respect the user's scope and any research budget. Stop the current pass when the understanding is sufficient for the question, further branches are no longer informative, or evidence or scope limits are reached. Preserve consequential unknowns instead of filling them with plausible stories.

**Done when:** you can account for the meaningful connections, with the remaining limits bounded. Deeper understanding can be the result even when no immediate action changes.

## 5. Return with the understanding

Revisit the original thing. Identify how it uses, transforms, combines or rejects what you studied, and where its behavior differs from the sources. Connect this to concrete features you inspected. Do not assume that learning a predecessor establishes everything about its successor.

Use the richer understanding in the original work: refine the diagnosis, implementation, design, comparison, question or decision as appropriate. Where possible, check a concrete implication against the subject: a prediction, counterexample, code path, observed behavior or task-specific test. A correct decision to leave something unchanged can be a useful result; do not manufacture a change to justify the research.

**Done when:** you can identify what you now understand, recognize or can investigate more precisely about the original thing, and have returned to the requested task. Relevant checks, not the sophistication of the explanation, determine whether a task outcome is correct.

## Deliver what was requested

Deliver the fix, design, decision, explanation or other result the user asked for. Include the shaping-source insight where it helps them understand or assess that result. A research report, influence table, source profile or claim about what the user has learned is not mandatory.

Keep investigation depth separate from answer length. Retain concise source references and consequential findings in ordinary task notes when useful for verification or continuity; do not create a dossier by default. When the user asks for an explanation, teach the important connections once, in the form that best fits the question.

Uncertainty must survive application and summary. An interpretation cannot become an established fact in a conclusion, code comment, recommendation or implementation assumption. A broad documented influence does not establish a specific mechanism or causal history. Verify consequential assumptions before acting on them, or state the limit.

## Check the result

Check for substance, not a filled-out template:

- You inspected the original thing and learned relevant shaping sources, rather than just naming them.
- The return to the original is concrete and evidence-calibrated; it is not generic advice that could apply to anything.
- The requested work benefits from that understanding, or the learning question is more deeply answered without an invented practical payoff.
- The work still meets its original acceptance criteria. More reading, a longer explanation or confident self-report is not proof of improvement.

## Which step back?

Use this skill to deepen understanding, including when nothing has failed. Use `step-back-evaluate` (Step Back Protocol) to reframe stalled work and repeated failed approaches. If recovery reveals a gap in understanding what shaped the subject, this method can address it and return the findings to the recovery decision. Neither skill automatically invokes the other.
