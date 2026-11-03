# STEP-BACK EVALUATION

Actual problem:
- Produce valid, discriminating checks for the requested repeated evaluation.

Is current work directly resolving it?
- Partially. Oracle execution is useful, but sequential filesystem construction hid later contradictions.

Root issue or symptom/tool/path fight?
- The root issue is missing validation of the virtual filesystem model before materialization. Individual filename fixes were symptom treatment.

Simplest path to move the real bottleneck:
- Separate scenario definition from execution; validate every file/directory assignment and implicit parent first. Preserve failed calibration artifacts.

Chosen next branch:
- different layer of attack

What stops now:
- No more oracle runs discovering one path conflict at a time. Full-tree validation must pass first; no agent has seen any fixture or score.
