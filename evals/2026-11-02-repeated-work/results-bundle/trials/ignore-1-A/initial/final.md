Implemented `ignored()` with ordered negation, parent-directory exclusions, escaping, character classes, and Git-style wildcards.

Verified 12 local tests and 599 rule sets against Git for both files and directories, with no mismatches.

Runtime uses no imports or I/O. Input documents remain unchanged. Scope follows the README’s ASCII, single-root contract.