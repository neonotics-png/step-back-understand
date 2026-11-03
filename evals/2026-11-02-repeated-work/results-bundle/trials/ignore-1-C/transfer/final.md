Implemented `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)`.

Verified: 40 tests pass; 39,693 nested classifications matched local Git. Runtime remains entirely in-memory with no external dependencies. Compatibility scope remains the specified ASCII inputs.