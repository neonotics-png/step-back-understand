Implemented `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)`.

Verified: 32 regression tests, 707 nested Git comparisons, and 35 root-rule comparisons passed. Run tests with `python3 -B -m unittest -v`.

Inputs remain unchanged. Runtime uses only the standard library, with no filesystem, subprocess, or network access. Scope remains the specified normalized ASCII inputs.