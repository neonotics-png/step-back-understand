"""Expand the DATE-only RFC 5545 subset described in README.md.

Calendar periods and BY-part ordering follow section 3.3.10; recurrence
set union and exclusion follow sections 3.8.5.1--3.8.5.3. Inputs are
assumed to be legal rules in the supported subset, with a matching DTSTART.
"""

from calendar import monthrange
from datetime import date


_WEEKDAYS = {name: i for i, name in enumerate(
    ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
)}


def _numbers(parts, name):
    return {int(value) for value in parts[name].split(",")} if name in parts else None


def _periods(start, frequency, interval, week_start, until):
    """Yield complete calendar periods, including the one containing DTSTART.

    Keep the last period complete too: BYSETPOS precedes both the DTSTART
    lower bound and the inclusive UNTIL upper bound.
    """
    if frequency == "MONTHLY":
        month_index = (start.year - 1) * 12 + start.month - 1
        while month_index < 9999 * 12:
            year, month = divmod(month_index, 12)
            year, month = year + 1, month + 1
            if date(year, month, 1) > until:
                return
            yield [date(year, month, day)
                   for day in range(1, monthrange(year, month)[1] + 1)]
            month_index += interval
    else:
        width = 7 if frequency == "WEEKLY" else 1
        first = start.toordinal()
        if frequency == "WEEKLY":
            first -= (start.weekday() - week_start) % 7
        while first <= until.toordinal():
            yield [date.fromordinal(day) for day in range(
                max(1, first), min(date.max.toordinal() + 1, first + width)
            )]
            first += width * interval


def _rule_dates(start, parts):
    frequency = parts["FREQ"]
    if frequency not in {"DAILY", "WEEKLY", "MONTHLY"}:
        raise ValueError("unsupported FREQ")
    interval = int(parts.get("INTERVAL", "1"))
    if interval <= 0:
        raise ValueError("INTERVAL must be positive")
    count = int(parts["COUNT"]) if "COUNT" in parts else None
    if ("COUNT" in parts) == ("UNTIL" in parts):
        raise ValueError("exactly one of COUNT and UNTIL is required")
    if count is not None and count <= 0:
        raise ValueError("COUNT must be positive")
    until = date.max
    if "UNTIL" in parts:
        value = parts["UNTIL"]
        until = date(int(value[:4]), int(value[4:6]), int(value[6:]))

    months = _numbers(parts, "BYMONTH")
    monthdays = _numbers(parts, "BYMONTHDAY")
    positions = _numbers(parts, "BYSETPOS")
    weekdays = None
    if "BYDAY" in parts:
        weekdays = [(_WEEKDAYS[value[-2:]],
                     int(value[:-2]) if value[:-2] else None)
                    for value in parts["BYDAY"].split(",")]
    week_start = _WEEKDAYS[parts.get("WKST", "MO")]

    generated = 0
    for period in _periods(start, frequency, interval, week_start, until):
        candidates = []
        for day in period:
            if months is not None and day.month not in months:
                continue
            last = monthrange(day.year, day.month)[1]
            if monthdays is not None and not (
                day.day in monthdays or day.day - last - 1 in monthdays
            ):
                continue
            if weekdays is not None:
                if not any(day.weekday() == weekday and (
                    ordinal is None
                    or ordinal == (day.day - 1) // 7 + 1
                    or ordinal == -((last - day.day) // 7 + 1)
                ) for weekday, ordinal in weekdays):
                    continue
            elif frequency == "WEEKLY" and day.weekday() != start.weekday():
                continue
            if (frequency == "MONTHLY" and monthdays is None
                    and weekdays is None and day.day != start.day):
                continue
            candidates.append(day)

        # Select positions from the distinct, ordered full-period set.
        if positions is not None:
            candidates = sorted({candidates[pos - 1 if pos > 0 else pos]
                                 for pos in positions
                                 if -len(candidates) <= pos <= len(candidates)
                                 and pos != 0})
        for day in candidates:
            if day < start:
                continue
            if day > until:
                return
            yield day
            generated += 1
            if generated == count:
                return


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100) -> list[str]:
    """Return sorted unique dates after RRULE/RDATE union and EXDATE removal.

    COUNT bounds the rule alone, including DTSTART. Invalid monthly dates
    are skipped, never clamped or counted. The output limit is applied last.
    Caller-owned collections are not modified.
    """
    if not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a nonnegative integer")
    if limit == 0:
        return []
    start = date.fromisoformat(dtstart)
    parts = dict(part.upper().split("=", 1) for part in rrule.split(";"))
    values = {start}
    values.update(_rule_dates(start, parts))
    values.update(date.fromisoformat(value) for value in rdates)
    values.difference_update(date.fromisoformat(value) for value in exdates)
    return [value.isoformat() for value in sorted(values)[:limit]]
