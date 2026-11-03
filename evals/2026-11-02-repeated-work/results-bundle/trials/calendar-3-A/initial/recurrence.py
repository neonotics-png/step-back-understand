"""Expand the DATE-only RFC 5545 recurrence subset described in README.md."""

from calendar import monthrange
from datetime import date


_WEEKDAYS = {name: day for day, name in enumerate(
    ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
)}
_PARTS = {"FREQ", "INTERVAL", "COUNT", "UNTIL", "BYDAY", "BYMONTHDAY",
          "BYMONTH", "BYSETPOS", "WKST"}


def _periods(start, frequency, interval, week_start):
    """Yield complete frequency buckets, preserving the DTSTART phase."""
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
            first -= (start.weekday() - week_start) % 7
            width = 7
        last = date.max.toordinal()
        while first <= last:
            yield [date.fromordinal(day)
                   for day in range(max(1, first), min(last + 1, first + width))]
            first += width * interval


def _matches_day(value, byday, month_length):
    for ordinal, weekday in byday:
        if value.weekday() != weekday:
            continue
        if ordinal is None:
            return True
        # Ordinals refer to the weekday's position in the whole month,
        # even when BYMONTHDAY has already restricted the candidate set.
        position = ((value.day - 1) // 7 + 1 if ordinal > 0
                    else -((month_length - value.day) // 7 + 1))
        if position == ordinal:
            return True
    return False


def _rule_dates(start, rule):
    opts = {}
    for part in rule.upper().split(";"):
        name, value = part.split("=", 1)
        if name not in _PARTS or name in opts:
            raise ValueError("Unsupported or duplicate rule part: " + name)
        opts[name] = value

    frequency = opts["FREQ"]
    if frequency not in {"DAILY", "WEEKLY", "MONTHLY"}:
        raise ValueError("Supported frequencies are DAILY, WEEKLY and MONTHLY")
    interval = int(opts.get("INTERVAL", "1"))
    count = int(opts["COUNT"]) if "COUNT" in opts else None
    if interval <= 0 or (count is not None and count <= 0):
        raise ValueError("INTERVAL and COUNT must be positive")
    if ("COUNT" in opts) == ("UNTIL" in opts):
        raise ValueError("Exactly one of COUNT and UNTIL is required")
    until = None
    if "UNTIL" in opts:
        value = opts["UNTIL"]
        until = date(int(value[:4]), int(value[4:6]), int(value[6:8]))

    def numbers(name):
        return {int(value) for value in opts[name].split(",")} if name in opts else None

    months = numbers("BYMONTH")
    monthdays = numbers("BYMONTHDAY")
    positions = numbers("BYSETPOS")
    byday = None
    if "BYDAY" in opts:
        byday = [(int(value[:-2]) if value[:-2] else None, _WEEKDAYS[value[-2:]])
                 for value in opts["BYDAY"].split(",")]
    week_start = _WEEKDAYS[opts.get("WKST", "MO")]

    emitted = 0
    for period in _periods(start, frequency, interval, week_start):
        if until is not None and period[0] > until:
            return
        candidates = []
        for value in period:
            if months is not None and value.month not in months:
                continue
            length = monthrange(value.year, value.month)[1]
            if monthdays is not None and not (
                value.day in monthdays or value.day - length - 1 in monthdays
            ):
                continue
            if byday is not None and not _matches_day(value, byday, length):
                continue
            if frequency == "WEEKLY" and byday is None:
                if value.weekday() != start.weekday():
                    continue
            if frequency == "MONTHLY" and byday is None and monthdays is None:
                if value.day != start.day:
                    continue
            candidates.append(value)

        # RFC 5545 section 3.3.10: positions select from the complete,
        # sorted bucket, before clipping at DTSTART, UNTIL or COUNT.
        if positions is not None:
            size = len(candidates)
            candidates = sorted({candidates[pos - 1 if pos > 0 else pos]
                                 for pos in positions if 1 <= abs(pos) <= size})
        for value in candidates:
            if value < start:
                continue
            if until is not None and value > until:
                return
            yield value
            emitted += 1
            if count is not None and emitted == count:
                return


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100) -> list[str]:
    """Return sorted, distinct all-day occurrences, capped after exclusions.

    Inputs follow the supported, valid-rule contract in README.md. COUNT
    applies only to RRULE instances, including its synchronized DTSTART;
    RDATE and EXDATE do not change that count. Input collections are not
    mutated. All date arithmetic uses Gregorian calendar dates.
    """
    if not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a nonnegative integer")
    if limit == 0:
        return []
    start = date.fromisoformat(dtstart)
    included = {start}
    included.update(_rule_dates(start, rrule))
    included.update(date.fromisoformat(value) for value in rdates)
    excluded = {date.fromisoformat(value) for value in exdates}
    return [value.isoformat() for value in sorted(included - excluded)[:limit]]
