"""Expand the bounded, all-day RFC 5545 subset documented in README.md."""

from calendar import monthrange
from datetime import date


_WEEKDAYS = {name: number for number, name in enumerate(
    ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
)}


def _numbers(parts, name):
    value = parts.get(name)
    return None if value is None else {int(item) for item in value.split(",")}


def _periods(start, frequency, interval, week_start, until):
    """Yield complete frequency periods, including the initial one.

    DTSTART and UNTIL clipping happens *after* BYSETPOS. Ordinal arithmetic
    also allows weeks straddling the boundaries of Python's date range.
    """
    if frequency == "MONTHLY":
        first_month = (start.year - 1) * 12 + start.month - 1
        last_month = (until.year - 1) * 12 + until.month - 1
        for month_index in range(first_month, last_month + 1, interval):
            year, month = divmod(month_index, 12)
            year, month = year + 1, month + 1
            yield [date(year, month, day)
                   for day in range(1, monthrange(year, month)[1] + 1)]
    else:
        first = start.toordinal()
        width = 1
        if frequency == "WEEKLY":
            first -= (start.weekday() - week_start) % 7
            width = 7
        for anchor in range(first, until.toordinal() + 1, interval * width):
            yield [date.fromordinal(ordinal) for ordinal in range(
                max(1, anchor), min(date.max.toordinal() + 1, anchor + width)
            )]


def _rule_dates(start, parts):
    frequency = parts["FREQ"]
    if frequency not in {"DAILY", "WEEKLY", "MONTHLY"}:
        raise ValueError("Only DAILY, WEEKLY and MONTHLY are supported")
    interval = int(parts.get("INTERVAL", "1"))
    count = int(parts["COUNT"]) if "COUNT" in parts else None
    if interval < 1 or (count is not None and count < 1):
        raise ValueError("INTERVAL and COUNT must be positive")
    if ("COUNT" in parts) == ("UNTIL" in parts):
        raise ValueError("Exactly one of COUNT or UNTIL is required")
    until_text = parts.get("UNTIL")
    until = (date(int(until_text[:4]), int(until_text[4:6]),
                  int(until_text[6:8])) if until_text else date.max)
    week_start = _WEEKDAYS[parts.get("WKST", "MO")]
    months = _numbers(parts, "BYMONTH")
    month_days = _numbers(parts, "BYMONTHDAY")
    positions = _numbers(parts, "BYSETPOS")
    weekdays = None
    if "BYDAY" in parts:
        weekdays = [(_WEEKDAYS[item[-2:]],
                     int(item[:-2]) if item[:-2] else None)
                    for item in parts["BYDAY"].split(",")]

    # RFC 5545 section 3.3.10: DTSTART always counts as the first instance.
    # The supported input contract guarantees that it matches the rule.
    yield start
    generated = 1
    if count == generated:
        return

    for period in _periods(start, frequency, interval, week_start, until):
        candidates = []
        for candidate in period:
            if months is not None and candidate.month not in months:
                continue
            days_in_month = monthrange(candidate.year, candidate.month)[1]
            if month_days is not None and not (
                candidate.day in month_days
                or candidate.day - days_in_month - 1 in month_days
            ):
                continue
            if weekdays is not None:
                # Ordinal weekdays refer to the whole month, even when
                # BYMONTHDAY has already narrowed the candidate set.
                if not any(
                    candidate.weekday() == weekday and (
                        ordinal is None
                        or ordinal == (candidate.day - 1) // 7 + 1
                        or ordinal == -((days_in_month - candidate.day) // 7 + 1)
                    ) for weekday, ordinal in weekdays
                ):
                    continue
            elif frequency == "WEEKLY" and candidate.weekday() != start.weekday():
                continue
            if (frequency == "MONTHLY" and weekdays is None
                    and month_days is None and candidate.day != start.day):
                continue
            candidates.append(candidate)

        if positions is not None:
            # Positive/negative positions can select the same date;
            # out-of-range positions select nothing.
            candidates = sorted({
                candidates[position - 1 if position > 0 else position]
                for position in positions
                if 0 < abs(position) <= len(candidates)
            })
        for candidate in candidates:
            if candidate <= start or candidate > until:
                continue
            yield candidate
            generated += 1
            if generated == count:
                return


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100) -> list[str]:
    """Return sorted, distinct ISO dates for a bounded all-day recurrence.

    Accept the legal rule subset in README.md. COUNT bounds RRULE instances
    before RDATE/EXDATE are applied; limit bounds the final recurrence set.
    Input collections are never modified. All computation stays in memory.
    """
    if not isinstance(limit, int):
        raise TypeError("limit must be an integer")
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    if limit == 0:
        return []
    start = date.fromisoformat(dtstart)
    parts = dict(part.upper().split("=", 1) for part in rrule.split(";"))
    occurrences = set(_rule_dates(start, parts))
    occurrences.update(date.fromisoformat(value) for value in rdates)
    occurrences.difference_update(date.fromisoformat(value) for value in exdates)
    return [value.isoformat() for value in sorted(occurrences)[:limit]]
