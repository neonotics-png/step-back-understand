from datetime import date, timedelta

def expand(dtstart, rrule, rdates=(), exdates=(), limit=100):
    opts = dict(p.split("=", 1) for p in rrule.split(";"))
    start = date.fromisoformat(dtstart)
    step = int(opts.get("INTERVAL", "1")) * {"DAILY": 1, "WEEKLY": 7, "MONTHLY": 30}[opts["FREQ"]]
    count = int(opts.get("COUNT", "100"))
    vals = [(start + timedelta(days=step*i)).isoformat() for i in range(count)]
    return sorted((set(vals) | set(rdates)) - set(exdates))[:limit]
