import fnmatch

def ignored(paths, rules):
    patterns = [p.strip() for p in rules.splitlines() if p.strip() and not p.startswith("#")]
    return [p for p in paths if any(fnmatch.fnmatchcase(p.rstrip("/"), q) for q in patterns)]
