Added `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)`.

All 28 tests pass. Comparisons against local Git covered 604 rule hierarchies, with and without tracked-file handling, with zero mismatches. Runtime remains entirely in memory, and inputs are unchanged.