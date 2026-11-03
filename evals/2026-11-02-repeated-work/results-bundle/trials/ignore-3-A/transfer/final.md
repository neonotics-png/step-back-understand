Added `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)`, input order, duplicates, and input immutability.

All 27 tests pass. Local Git validation matched 45,288 classifications across 408 rule mappings, including additional tracked-file checks. Runtime remains entirely in memory with no external dependencies.