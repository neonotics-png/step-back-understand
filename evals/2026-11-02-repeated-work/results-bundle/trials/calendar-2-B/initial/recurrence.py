"""Expand the DATE-only RFC 5545 recurrence subset described in README.md."""

from calendar import monthrange
from datetime import date


_WEEKDAYS = {name: index for index, name in enumerate(
    ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
)}


def _periods(start, frequency, interval, week_start, until):
    """Yield complete frequency periods, starting with the one containing DTSTART.

    Do not truncate a period at DTSTART or UNTIL: BYSETPOS must see the
    whole period before those bounds are applied (RFC 5545 section 3.3.10).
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
        last = date.max.toordinal()
        while first <= until.toordinal():
            yield [date.fromordinal(ordinal)
                   for ordinal in range(max(1, first), min(first + width, last + 1))]
            first += width * interval


def _rule_dates(start, rrule):
    opts = dict(part.upper().split("=", 1) for part in rrule.split(";"))
    frequency = opts["FREQ"]
    if frequency not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError("Unsupported frequency: " + frequency)
    interval = int(opts.get("INTERVAL", "1"))
    count = int(opts["COUNT"]) if "COUNT" in opts else None
    if interval <= 0 or (count is not None and count <= 0):
        raise ValueError("INTERVAL and COUNT must be positive")
    if ("COUNT" in opts) == ("UNTIL" in opts):
        raise ValueError("Exactly one of COUNT and UNTIL is required")
    until = date.max
    if "UNTIL" in opts:
        value = opts["UNTIL"]
        until = date(int(value[:4]), int(value[4:6]), int(value[6:]))

    def numbers(name):
        return {int(value) for value in opts[name].split(",")} if name in opts else set()

    months = numbers("BYMONTH")
    month_days = numbers("BYMONTHDAY")
    positions = numbers("BYSETPOS")
    weekdays = []
    if "BYDAY" in opts:
        for value in opts["BYDAY"].split(","):
            ordinal = int(value[:-2]) if value[:-2] else None
            weekdays.append((ordinal, _WEEKDAYS[value[-2:]]))
    week_start = _WEEKDAYS[opts.get("WKST", "MO")]

    def matches(candidate):
        if months and candidate.month not in months:
            return False
        days_in_month = monthrange(candidate.year, candidate.month)[1]
        if month_days and not (
            candidate.day in month_days
            or candidate.day - days_in_month - 1 in month_days
        ):
            return False
        if weekdays:
            # Ordinals refer to the weekday's position in the calendar month,
            # even when BYMONTHDAY also limits the candidate set.
            if not any(
                candidate.weekday() == weekday and (
                    ordinal is None
                    or ordinal == (candidate.day - 1) // 7 + 1
                    or ordinal == -((days_in_month - candidate.day) // 7 + 1)
                )
                for ordinal, weekday in weekdays
            ):
                return False
        elif frequency == "WEEKLY" and candidate.weekday() != start.weekday():
            return False
        if frequency == "MONTHLY" and not weekdays and not month_days:
            return candidate.day == start.day
        return True

    generated = 0
    for period in _periods(start, frequency, interval, week_start, until):
        candidates = [candidate for candidate in period if matches(candidate)]
        if positions:
            # The input is already chronological and distinct. Multiple
            # positions may select the same date; it still counts only once.
            candidates = sorted({
                candidates[position - 1 if position > 0 else position]
                for position in positions
                if position and -len(candidates) <= position <= len(candidates)
            })
        for candidate in candidates:
            if candidate < start or candidate > until:
                continue
            yield candidate
            generated += 1
            if count is not None and generated == count:
                return


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100) -> list[str]:
    """Return sorted, distinct recurrence dates, after exclusions and limit.

    Inputs must be legal rules in the documented subset, with DTSTART
    consistent with RRULE. COUNT counts rule instances, including DTSTART,
    before RDATE/EXDATE are applied (RFC 5545 sections 3.3.10 and 3.8.5.3).
    Input collections are never modified.
    """
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    if limit == 0:
        return []
    start = date.fromisoformat(dtstart)
    dates = {start}
    dates.update(_rule_dates(start, rrule))
    dates.update(date.fromisoformat(value) for value in rdates)
    dates.difference_update(date.fromisoformat(value) for value in exdates)
    return [value.isoformat() for value in sorted(dates)[:limit]]
