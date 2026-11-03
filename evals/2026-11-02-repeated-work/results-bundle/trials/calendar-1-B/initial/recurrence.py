"""The DATE recurrence subset specified in README, per RFC 5545 §3.3.10."""

from calendar import monthrange
from datetime import date


_WEEKDAYS = {name: index for index, name in enumerate(
    ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
)}


def _periods(start, frequency, interval, week_start, until):
    """Yield complete frequency periods; bounds apply after BYSETPOS."""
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
            # Integer period boundaries also handle weeks crossing date.min/max.
            yield [date.fromordinal(ordinal) for ordinal in range(
                max(1, first), min(date.max.toordinal(), first + width - 1) + 1
            )]
            first += width * interval


def _rule_dates(start, opts):
    frequency = opts["FREQ"]
    if frequency not in {"DAILY", "WEEKLY", "MONTHLY"}:
        raise ValueError("unsupported frequency")
    interval = int(opts.get("INTERVAL", "1"))
    count = int(opts["COUNT"]) if "COUNT" in opts else None
    if interval <= 0 or (count is not None and count <= 0):
        raise ValueError("INTERVAL and COUNT must be positive")
    if ("COUNT" in opts) == ("UNTIL" in opts):
        raise ValueError("exactly one of COUNT or UNTIL is required")
    until_text = opts.get("UNTIL")
    until = (date(int(until_text[:4]), int(until_text[4:6]),
                  int(until_text[6:8])) if until_text else date.max)
    week_start = _WEEKDAYS[opts.get("WKST", "MO")]

    def numbers(key):
        return {int(value) for value in opts[key].split(",")} if key in opts else None

    months = numbers("BYMONTH")
    month_days = numbers("BYMONTHDAY")
    positions = numbers("BYSETPOS")
    weekdays = None
    if "BYDAY" in opts:
        weekdays = [(_WEEKDAYS[value[-2:]], int(value[:-2]) if value[:-2] else None)
                    for value in opts["BYDAY"].split(",")]
    elif frequency == "WEEKLY":
        weekdays = [(start.weekday(), None)]

    def matches(day):
        if months is not None and day.month not in months:
            return False
        days_in_month = monthrange(day.year, day.month)[1]
        if month_days is not None and not (
            day.day in month_days or day.day - days_in_month - 1 in month_days
        ):
            return False
        if weekdays is not None and not any(
            day.weekday() == weekday and (
                ordinal is None
                or ordinal == (day.day - 1) // 7 + 1
                or ordinal == -((days_in_month - day.day) // 7 + 1)
            ) for weekday, ordinal in weekdays
        ):
            return False
        if frequency == "MONTHLY" and month_days is None and weekdays is None:
            return day.day == start.day
        return True

    generated = 0
    for period in _periods(start, frequency, interval, week_start, until):
        candidates = [day for day in period if matches(day)]
        if positions is not None:
            candidates = sorted({
                candidates[position - 1 if position > 0 else position]
                for position in positions
                if position != 0 and -len(candidates) <= position <= len(candidates)
            })
        for day in candidates:
            if day < start:
                continue
            if day > until:
                return
            generated += 1
            yield day
            if count is not None and generated >= count:
                return


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100):
    """Return sorted, distinct ISO dates for a legal rule in the supported subset.

    COUNT bounds RRULE instances before exclusions. RDATE is independent of
    those bounds, and EXDATE takes precedence over every inclusion (§3.8.5).
    Input collections are never modified.
    """
    if not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a nonnegative integer")
    if limit == 0:
        return []
    start = date.fromisoformat(dtstart)
    opts = dict(part.upper().split("=", 1) for part in rrule.split(";"))
    included = {start} | {date.fromisoformat(value) for value in rdates}
    excluded = {date.fromisoformat(value) for value in exdates}
    retained = 0
    for day in _rule_dates(start, opts):
        if day not in excluded:
            included.add(day)
            retained += 1
            # Later RRULE dates cannot enter the first limit survivors, even
            # after merging arbitrary RDATE values. Exclusions never refill COUNT.
            if retained >= limit:
                break
    return [day.isoformat() for day in sorted(included - excluded)[:limit]]
