"""Expand the bounded, all-day RFC 5545 subset documented in README.md."""

from calendar import monthrange
from datetime import date
from heapq import merge


_WEEKDAYS = {
    name: number
    for number, name in enumerate(("MO", "TU", "WE", "TH", "FR", "SA", "SU"))
}


def _integer_part(options, name):
    value = options.get(name)
    return {int(item) for item in value.split(",")} if value is not None else None


def _periods(start, frequency, interval, week_start, end):
    """Yield whole frequency periods; bounds are applied after BYSETPOS."""
    if frequency == "MONTHLY":
        month_index = (start.year - 1) * 12 + start.month - 1
        end_index = (end.year - 1) * 12 + end.month - 1
        while month_index <= end_index:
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
        elif frequency != "DAILY":
            raise ValueError("Supported frequencies are DAILY, WEEKLY and MONTHLY")
        while first <= end.toordinal():
            yield [date.fromordinal(day) for day in range(
                max(1, first), min(date.max.toordinal(), first + width - 1) + 1
            )]
            first += width * interval


def _matches_byday(day, specifications, month_length):
    for ordinal, weekday in specifications:
        if day.weekday() != weekday:
            continue
        if ordinal == 0:
            return True
        if ordinal > 0 and (day.day - 1) // 7 + 1 == ordinal:
            return True
        if ordinal < 0 and -((month_length - day.day) // 7 + 1) == ordinal:
            return True
    return False


def _rule_dates(start, options):
    frequency = options["FREQ"]
    interval = int(options.get("INTERVAL", "1"))
    count = int(options["COUNT"]) if "COUNT" in options else None
    until = options.get("UNTIL")
    end = (date(int(until[:4]), int(until[4:6]), int(until[6:]))
           if until else date.max)
    week_start = _WEEKDAYS[options.get("WKST", "MO")]
    months = _integer_part(options, "BYMONTH")
    month_days = _integer_part(options, "BYMONTHDAY")
    positions = _integer_part(options, "BYSETPOS")
    byday = None
    if "BYDAY" in options:
        byday = [
            (int(value[:-2]) if value[:-2] else 0, _WEEKDAYS[value[-2:]])
            for value in options["BYDAY"].split(",")
        ]

    # Missing day selectors inherit DTSTART, rather than expanding every day.
    if frequency == "WEEKLY" and byday is None:
        byday = [(0, start.weekday())]
    if frequency == "MONTHLY" and month_days is None and byday is None:
        month_days = {start.day}

    generated = 0
    for period in _periods(start, frequency, interval, week_start, end):
        candidates = []
        for day in period:
            if months is not None and day.month not in months:
                continue
            month_length = monthrange(day.year, day.month)[1]
            if (month_days is not None and day.day not in month_days
                    and day.day - month_length - 1 not in month_days):
                continue
            if byday is not None and not _matches_byday(day, byday, month_length):
                continue
            candidates.append(day)

        # Candidates are chronological and unique, including overlapping BY parts.
        # Select positions before clipping the initial/final partial period.
        if positions is not None:
            size = len(candidates)
            candidates = sorted({candidates[position - 1 if position > 0 else position]
                                 for position in positions if 0 < abs(position) <= size})
        for day in candidates:
            if day < start or day > end:
                continue
            generated += 1
            yield day
            if count is not None and generated >= count:
                return


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100):
    """Return a sorted, distinct recurrence set, excluding EXDATE before limiting.

    Inputs follow the legal, bounded DATE-only subset in README.md. COUNT
    counts RRULE instances (including DTSTART), independently of additions,
    exclusions and the output limit. Input collections are never modified.
    """
    if limit == 0:
        return []
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    start = date.fromisoformat(dtstart)
    options = dict(part.split("=", 1) for part in rrule.upper().split(";"))
    additions = {start} | {date.fromisoformat(value) for value in rdates}
    exclusions = {date.fromisoformat(value) for value in exdates}
    result = []
    previous = None
    # Merging lazily avoids expanding a long rule when only a prefix is needed.
    for day in merge(sorted(additions), _rule_dates(start, options)):
        if day != previous and day not in exclusions:
            result.append(day.isoformat())
            if len(result) == limit:
                break
        previous = day
    return result
