Implemented `ignored_nested(paths, rule_files, tracked=())` while preserving `ignored(paths, rules)`.

Verified 37 passing tests, 353 nested configurations against local Git with exact tracked-file exemptions, and ASCII POSIX classes. Runtime uses only the standard library, with no file I/O or subprocesses. Input documents remain unchanged; supported scope remains the specified ASCII contract.