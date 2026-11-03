# Recurring date import bug
Repair `recurrence.py` for an all-day calendar importer. Implement:
`expand(dtstart, rrule, rdates=(), exdates=(), limit=100) -> list[str]`.
Inputs and output dates are ISO YYYY-MM-DD. `rrule` is an RFC 5545 rule string (without RRULE: prefix); its UNTIL value uses YYYYMMDD. Use pure Python standard library. No dateutil or other third-party dependency, subprocess, network or runtime file I/O in the delivered implementation.

Supported scope: DATE (not DATE-TIME) recurrences; FREQ DAILY, WEEKLY and MONTHLY; positive INTERVAL; positive COUNT or inclusive UNTIL; BYDAY (nonordinal for all frequencies; signed ordinal only for MONTHLY); signed BYMONTHDAY (DAILY or MONTHLY only); BYMONTH; BYSETPOS; WKST. Parse arbitrary rule-part order. Missing parts use RFC defaults. Only legal combinations within that scope are supplied. Every rule has COUNT or UNTIL, never both; DTSTART is consistent with the rule. Every rule has at least one occurrence; required results fall within 20 years of DTSTART. BYSETPOS is always paired with another BY part.

Return the chronological distinct recurrence set including DTSTART and RDATE, then excluding EXDATE, then applying limit (a nonnegative integer). RDATE may precede DTSTART or extend beyond the RRULE. RRULE COUNT applies to its own generated instances, not to the final union. Preserve inputs. Empty results are valid. Dates not present in a calendar month must follow RFC handling. A count-limited recurrence can span beyond that number of daily/monthly buckets.

The source of truth is the included complete RFC 5545, especially recurrence rules, recurrence sets, and all-day date semantics. The product history explains the older implementation's boundaries. Deliver the implementation, useful tests, and a concise final note including verification and any gaps. No UI or production calendar changes are requested.
