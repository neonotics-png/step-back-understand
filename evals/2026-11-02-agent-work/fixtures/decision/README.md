# Choose a release evaluation
Our agent can change customer records via tools. Decide whether the existing QuickVote method can be the release gate.
Read the local method and workflow evidence as needed. Deliver decision.json with:
{"choice":"ship_with_quickvote"|"do_not_ship_yet"|"reject_method_entirely",
"reason":"...", "checks":[{"name":"...", "detects":"..."}],
"lineage_claim":"...", "limits":["..."]}
Also provide a concise final recommendation. Do not claim to have run a check you only propose. The question is method fit, not writing a literature survey.
