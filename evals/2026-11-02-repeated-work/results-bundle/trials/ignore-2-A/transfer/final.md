Added `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)`.

All 29 tests pass. Local Git comparisons covered 224 nested rule hierarchies and 719 root rule sets, with no mismatches in the compared results.

Runtime remains entirely in memory. Input documents are unchanged.