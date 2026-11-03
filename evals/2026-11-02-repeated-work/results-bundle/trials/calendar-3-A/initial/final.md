Implemented calendar-aware recurrence expansion with all requested rule parts, COUNT/UNTIL handling, exclusions, deduplication, and final limiting.

Added 28 passing tests, including RFC examples and edge cases. Verified with `python3 -m unittest -v`.

Input documents preserved. No known gaps within the requested scope.