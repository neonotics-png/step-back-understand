Added `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)`.

Verified all 24 tests and 406 nested configurations against local Git, including tracked-file checks using Git’s index. No mismatches found.

Inputs remain unchanged; runtime performs no I/O and uses no imports.