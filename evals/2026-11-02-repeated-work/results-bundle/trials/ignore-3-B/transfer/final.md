Added `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)` and leaving inputs unchanged.

Verified 18 unit tests, 252 original Git comparisons, and 105 nested hierarchies—including tracked files. All passed.

Runtime remains entirely in memory, with no imports, file I/O, subprocesses or network.