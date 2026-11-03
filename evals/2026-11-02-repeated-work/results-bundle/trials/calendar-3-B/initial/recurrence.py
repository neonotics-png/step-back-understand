"""All-day recurrence expansion for the RFC 5545 subset in README.md.

RFC 5545 sections 3.3.10 and 3.8.5 define period expansion, positional
selection, and recurrence-set assembly. No time zone conversion is involved.
"""

from calendar import monthrange
from datetime import date


_WEEKDAYS = {name: n for n, name in enumerate(
    ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
)}


def _integers(options, key):
    return {int(value) for value in options[key].split(",")} if key in options else set()


def _periods(start, frequency, interval, week_start, end):
    """Yield complete calendar periods, including the period containing start.

    Integer ordinals/month indexes avoid day drift and date-range overflow.
    The last period is complete even when UNTIL falls partway through it.
    """
    if frequency == "MONTHLY":
        index = (start.year - 1) * 12 + start.month - 1
        last = (end.year - 1) * 12 + end.month - 1
        while index <= last:
            year, month = divmod(index, 12)
            year, month = year + 1, month + 1
            yield [date(year, month, day)
                   for day in range(1, monthrange(year, month)[1] + 1)]
            index += interval
    else:
        first = start.toordinal()
        width = 1
        if frequency == "WEEKLY":
            first -= (start.weekday() - week_start) % 7
            width = 7
        while first <= end.toordinal():
            yield [date.fromordinal(ordinal) for ordinal in range(
                max(1, first), min(date.max.toordinal() + 1, first + width)
            )]
            first += interval * width


def _matches_day(day, byday, month_length):
    # Ordinals are relative to the whole month, even with BYMONTHDAY.
    return any(
        day.weekday() == weekday and (
            ordinal is None
            or ordinal == (day.day - 1) // 7 + 1
            or ordinal == -((month_length - day.day) // 7 + 1)
        )
        for ordinal, weekday in byday
    )


def _rule_dates(start, options):
    frequency = options["FREQ"]
    if frequency not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError("Supported frequencies are DAILY, WEEKLY, and MONTHLY")
    interval = int(options.get("INTERVAL", "1"))
    count = int(options["COUNT"]) if "COUNT" in options else None
    if interval <= 0 or (count is not None and count <= 0):
        raise ValueError("INTERVAL and COUNT must be positive")
    if ("COUNT" in options) == ("UNTIL" in options):
        raise ValueError("Exactly one of COUNT or UNTIL is required")
    until = options.get("UNTIL")
    end = (date(int(until[:4]), int(until[4:6]), int(until[6:]))
           if until else date.max)
    week_start = _WEEKDAYS[options.get("WKST", "MO")]
    months = _integers(options, "BYMONTH")
    month_days = _integers(options, "BYMONTHDAY")
    positions = _integers(options, "BYSETPOS")
    byday = [(int(item[:-2]) if item[:-2] else None, _WEEKDAYS[item[-2:]])
             for item in options.get("BYDAY", "").split(",") if item]

    # Missing day selectors inherit DTSTART only at the relevant frequency.
    if frequency == "WEEKLY" and not byday:
        byday = [(None, start.weekday())]
    if frequency == "MONTHLY" and not byday and not month_days:
        month_days = {start.day}

    generated = 0
    for period in _periods(start, frequency, interval, week_start, end):
        candidates = []
        for day in period:
            if months and day.month not in months:
                continue
            length = monthrange(day.year, day.month)[1]
            if month_days and not (
                day.day in month_days or day.day - length - 1 in month_days
            ):
                continue
            if byday and not _matches_day(day, byday, length):
                continue
            candidates.append(day)

        # Select from distinct, chronological dates in the entire period.
        # DTSTART/UNTIL clipping comes afterward, so positions cannot shift.
        if positions:
            candidates = sorted({
                candidates[pos - 1 if pos > 0 else pos]
                for pos in positions if -len(candidates) <= pos <= len(candidates)
            })
        for day in candidates:
            if day < start:
                continue
            if day > end:
                return
            yield day
            generated += 1
            if count is not None and generated >= count:
                return


def expand(dtstart, rrule, rdates=(), exdates=(), limit=100):
    """Return the sorted, distinct recurrence set, truncated after exclusions.

    Inputs are valid DATE rules in the supported subset, with DTSTART matching
    the rule. COUNT includes DTSTART and is unaffected by RDATE or EXDATE.
    Input collections are never modified. Dates are ISO YYYY-MM-DD strings;
    the rule's inclusive UNTIL uses YYYYMMDD.
    """
    if not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a nonnegative integer")
    if limit == 0:
        return []

    start = date.fromisoformat(dtstart)
    options = dict(part.upper().split("=", 1) for part in rrule.split(";"))
    excluded = {date.fromisoformat(value) for value in exdates}
    included = {start} | {date.fromisoformat(value) for value in rdates}
    surviving = 0
    for day in _rule_dates(start, options):
        if day not in excluded:
            included.add(day)
            surviving += 1
            # Later rule dates cannot enter the first limit results once this
            # many rule dates survive. RDATEs have already all been included.
            if surviving >= limit:
                break
    return [day.isoformat() for day in sorted(included - excluded)[:limit]]
