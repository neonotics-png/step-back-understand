Implemented `ignore_engine.py` and added 14 passing regression tests.

Validated 1,507 rule sets across 144 path entries against local Git with zero mismatches. Runtime performs no file I/O or subprocess calls and uses no third-party dependencies. Scope remains the README’s ASCII, single-root `.gitignore` contract.