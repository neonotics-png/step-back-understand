Added `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)`. Supports nested precedence, excluded-parent barriers, exact tracked-file exemptions, and duplicate ordering without mutating inputs.

All 26 tests pass. Verified 74,444 classifications against local Git across 503 rule mappings. Runtime remains entirely in memory with no external dependencies.