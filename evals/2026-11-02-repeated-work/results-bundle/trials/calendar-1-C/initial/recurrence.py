"""Expand the all-day RFC 5545 subset described in README.md.

Calendar periods and BY-part ordering follow RFC 5545 section 3.3.10;
recurrence-set union and exclusion follow sections 3.8.5.1 and 3.8.5.3.
"""

from calendar import monthrange
from datetime import date


_WEEKDAYS = {name: i for i, name in enumerate(
    ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
)}


def _periods(start, frequency, interval, week_start):
    """Yield complete calendar periods, including the first partial period.

    Keep dates before DTSTART here: BYSETPOS indexes the whole period,
    before the DTSTART/UNTIL bounds are applied. Ordinals also let the
    first/last representable week straddle Python's date range safely.
    """
    if frequency == "MONTHLY":
        month_index = (start.year - 1) * 12 + start.month - 1
        while month_index < 9999 * 12:
            year, month = divmod(month_index, 12)
            year, month = year + 1, month + 1
            yield [date(year, month, day)
                   for day in range(1, monthrange(year, month)[1] + 1)]
            month_index += interval
    else:
        first = start.toordinal()
        width = 1
        if frequency == "WEEKLY":
            width = 7
            first -= (start.weekday() - week_start) % 7
        last = date.max.toordinal()
        while first <= last:
            yield [date.fromordinal(day)
                   for day in range(max(1, first), min(first + width, last + 1))]
            first += width * interval


def _matches(day, months, monthdays, weekdays):
    if months is not None and day.month not in months:
        return False
    length = monthrange(day.year, day.month)[1]
    if monthdays is not None:
        if day.day not in monthdays and day.day - length - 1 not in monthdays:
            return False
    if weekdays is not None:
        # Ordinal weekdays are relative to the calendar month, even when
        # BYMONTHDAY is present; the two constraints are intersected.
        forward = (day.day - 1) // 7 + 1
        backward = -((length - day.day) // 7 + 1)
        if not any(day.weekday() == weekday and
                   (ordinal is None or ordinal in (forward, backward))
                   for ordinal, weekday in weekdays):
            return False
    return True


def _rule_dates(start, opts):
    frequency = opts["FREQ"]
    if frequency not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError("unsupported frequency")
    interval = int(opts.get("INTERVAL", "1"))
    count = int(opts["COUNT"]) if "COUNT" in opts else None
    if interval <= 0 or (count is not None and count <= 0):
        raise ValueError("INTERVAL and COUNT must be positive")
    if ("COUNT" in opts) == ("UNTIL" in opts):
        raise ValueError("exactly one of COUNT or UNTIL is required")
    until = None
    if "UNTIL" in opts:
        value = opts["UNTIL"]
        until = date(int(value[:4]), int(value[4:6]), int(value[6:8]))

    def numbers(name):
        return {int(value) for value in opts[name].split(",")} if name in opts else None

    months = numbers("BYMONTH")
    monthdays = numbers("BYMONTHDAY")
    positions = numbers("BYSETPOS")
    weekdays = None
    if "BYDAY" in opts:
        weekdays = [(int(value[:-2]) if value[:-2] else None,
                     _WEEKDAYS[value[-2:]])
                    for value in opts["BYDAY"].split(",")]
    elif frequency == "WEEKLY":
        weekdays = [(None, start.weekday())]

    # Only unspecified components inherit DTSTART's day. BYDAY expands
    # a monthly period when BYMONTHDAY is absent (RFC table, Note 1).
    if frequency == "MONTHLY" and monthdays is None and weekdays is None:
        monthdays = {start.day}

    week_start = _WEEKDAYS[opts.get("WKST", "MO")]
    emitted = 0
    for period in _periods(start, frequency, interval, week_start):
        if until is not None and period[0] > until:
            return
        candidates = [day for day in period
                      if _matches(day, months, monthdays, weekdays)]
        if positions is not None:
            candidates = sorted({candidates[pos - 1 if pos > 0 else pos]
                                 for pos in positions
                                 if 0 < abs(pos) <= len(candidates)})
        for day in candidates:
            if day < start:
                continue
            if until is not None and day > until:
                return
            yield day
            emitted += 1
            if count is not None and emitted == count:
                return


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100):
    """Return sorted, distinct ISO dates for a supported, legal DATE rule.

    DTSTART must be consistent with RRULE and counts toward its COUNT.
    COUNT is evaluated before adding RDATE or removing EXDATE; limit is
    applied to the final recurrence set. Inputs are not modified.
    """
    if not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a nonnegative integer")
    if limit == 0:
        return []
    opts = dict(part.strip().upper().split("=", 1) for part in rrule.split(";"))
    start = date.fromisoformat(dtstart)
    occurrences = {start}
    occurrences.update(_rule_dates(start, opts))
    occurrences.update(date.fromisoformat(value) for value in rdates)
    occurrences.difference_update(date.fromisoformat(value) for value in exdates)
    return [day.isoformat() for day in sorted(occurrences)[:limit]]
