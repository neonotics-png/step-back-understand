Implemented Git-compatible ignore matching in `ignore_engine.py`, including parent-directory barriers, negation, escaping, POSIX classes, and `**`.

Added 13 passing tests. Verified 21,843 classifications against local Git. Runtime uses no file I/O, subprocesses, network, or third-party imports. Input documents remain unchanged.

Scope remains one root ignore file with ASCII inputs, as requested.