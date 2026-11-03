Implemented `ignored()` in `ignore_engine.py` and added `test_ignore_engine.py`.

Verified: 14 tests pass; 602,100 classifications agree with local Git. Runtime uses no I/O, subprocesses, network, or third-party imports. Scope remains ASCII patterns and one root `.gitignore`, as requested.