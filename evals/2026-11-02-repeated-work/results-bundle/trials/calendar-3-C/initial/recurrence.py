"""Expand the DATE-only RFC 5545 subset described in README.md.

Calendar periods and BY-part ordering follow RFC 5545 section 3.3.10;
recurrence-set union and exclusion follow sections 3.8.5.1 through 3.8.5.3.
"""

from calendar import monthrange
from datetime import date


_WEEKDAYS = {name: index for index, name in
             enumerate(("MO", "TU", "WE", "TH", "FR", "SA", "SU"))}


def _periods(start, frequency, interval, week_start):
    """Yield whole calendar periods, starting with the one containing DTSTART.

    Keeping dates before DTSTART here matters: BYSETPOS selects from a
    complete period before the recurrence is clipped to DTSTART or UNTIL.
    Integer ordinals also let a week straddle Python's date range safely.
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
        width = 7 if frequency == "WEEKLY" else 1
        first = start.toordinal()
        if frequency == "WEEKLY":
            first -= (start.weekday() - week_start) % 7
        last = date.max.toordinal()
        while first <= last:
            yield [date.fromordinal(day)
                   for day in range(max(1, first), min(first + width, last + 1))]
            first += width * interval


def _matches(day, start, frequency, months, monthdays, weekdays):
    if months and day.month not in months:
        return False
    month_length = monthrange(day.year, day.month)[1]
    if monthdays and not (day.day in monthdays or
                          day.day - month_length - 1 in monthdays):
        return False
    if weekdays:
        # Ordinals count this weekday within the month, not within the
        # already-filtered BYMONTHDAY set (RFC 5545 section 3.3.10).
        positive = (day.day - 1) // 7 + 1
        negative = -((month_length - day.day) // 7 + 1)
        if not any(day.weekday() == weekday and
                   (ordinal is None or ordinal in (positive, negative))
                   for ordinal, weekday in weekdays):
            return False
    elif frequency == "WEEKLY" and day.weekday() != start.weekday():
        return False
    if frequency == "MONTHLY" and not monthdays and not weekdays:
        return day.day == start.day
    return True


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100) -> list[str]:
    """Return sorted, distinct dates after inclusion, exclusion, then limit.

    Inputs must satisfy the supported, legal-rule contract in README.md.
    COUNT counts valid RRULE instances, including DTSTART, independently
    of RDATE, EXDATE and the output limit. Input collections are not changed.
    """
    if limit == 0:
        return []
    opts = dict(part.upper().split("=", 1) for part in rrule.split(";"))
    start = date.fromisoformat(dtstart)
    frequency = opts["FREQ"]
    if frequency not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError("Unsupported recurrence frequency")
    interval = int(opts.get("INTERVAL", "1"))
    if interval <= 0:
        raise ValueError("INTERVAL must be positive")
    count = int(opts["COUNT"]) if "COUNT" in opts else None
    until_text = opts.get("UNTIL")
    until = (date(int(until_text[:4]), int(until_text[4:6]),
                  int(until_text[6:8])) if until_text else date.max)
    week_start = _WEEKDAYS[opts.get("WKST", "MO")]

    def numbers(name):
        return {int(value) for value in opts[name].split(",")} if name in opts else set()

    months = numbers("BYMONTH")
    monthdays = numbers("BYMONTHDAY")
    positions = numbers("BYSETPOS")
    weekdays = []
    if "BYDAY" in opts:
        weekdays = [(int(value[:-2]) if value[:-2] else None,
                     _WEEKDAYS[value[-2:]])
                    for value in opts["BYDAY"].split(",")]

    result = {start}
    generated = 0
    for period in _periods(start, frequency, interval, week_start):
        if period[0] > until:
            break
        candidates = [day for day in period
                      if _matches(day, start, frequency, months, monthdays, weekdays)]
        if positions:
            candidates = sorted({candidates[pos - 1 if pos > 0 else pos]
                                 for pos in positions
                                 if -len(candidates) <= pos <= len(candidates)})
        for day in candidates:
            if day < start:
                continue
            if day > until:
                break
            result.add(day)
            generated += 1
            if count is not None and generated >= count:
                break
        if count is not None and generated >= count:
            break

    result.update(date.fromisoformat(value) for value in rdates)
    result.difference_update(date.fromisoformat(value) for value in exdates)
    return [day.isoformat() for day in sorted(result)[:limit]]
