"""Classify in-memory paths using root or nested .gitignore rules.

Matching uses a small wildcard automaton, rather than shell globbing. No
filesystem state is needed: each proper path prefix is a directory.
"""

_ASCII = frozenset(map(chr, range(1, 128)))
_LOWER = frozenset("abcdefghijklmnopqrstuvwxyz")
_UPPER = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
_DIGIT = frozenset("0123456789")
# Git's ASCII whitespace table excludes vertical tab and form feed.
_SPACE = frozenset(" \t\r\n")
_PRINT = frozenset(map(chr, range(32, 127)))
_CLASSES = {
    "alnum": _LOWER | _UPPER | _DIGIT,
    "alpha": _LOWER | _UPPER,
    "blank": frozenset(" \t"),
    "cntrl": _ASCII - _PRINT,
    "digit": _DIGIT,
    "graph": _PRINT - {" "},
    "lower": _LOWER,
    "print": _PRINT,
    "punct": _PRINT - _LOWER - _UPPER - _DIGIT - {" "},
    "space": _SPACE,
    "upper": _UPPER,
    "xdigit": _DIGIT | frozenset("abcdefABCDEF"),
}


def _trim_spaces(line):
    """Discard only unescaped trailing spaces (tabs are significant)."""
    keep = 0
    i = 0
    while i < len(line):
        if line[i] == "\\":
            i = min(i + 2, len(line))
            keep = i
        else:
            if line[i] != " ":
                keep = i + 1
            i += 1
    return line[:keep]


def _bracket(pattern, start):
    """Compile a bracket expression into an ASCII character set."""
    i = start + 1
    negate = i < len(pattern) and pattern[i] in "!^"
    if negate:
        i += 1
    members = set()
    previous = None
    first = True
    while i < len(pattern):
        char = pattern[i]
        if char == "]" and not first:
            return frozenset((_ASCII - members if negate else members) - {"/"}), i + 1
        first = False
        if char == "\\":
            i += 1
            if i == len(pattern):
                break
            char = pattern[i]
            members.add(char)
            previous = char
            i += 1
        elif char == "-" and previous is not None and i + 1 < len(pattern) and pattern[i + 1] != "]":
            i += 1
            if pattern[i] == "\\":
                i += 1
            if i == len(pattern):
                break
            members.update(map(chr, range(ord(previous), ord(pattern[i]) + 1)))
            previous = None
            i += 1
        elif pattern.startswith("[:", i):
            end = pattern.find("]", i + 2)
            if end >= 0 and pattern[end - 1] == ":":
                name = pattern[i + 2:end - 1]
                if name not in _CLASSES:
                    return frozenset(), len(pattern)
                members.update(_CLASSES[name])
                previous = None
                i = end + 1
            else:
                members.add(char)
                previous = char
                i += 1
        else:
            members.add(char)
            previous = char
            i += 1
    # Invalid expressions are outside the API contract; fail closed.
    return frozenset(), len(pattern)


def _compile(pattern):
    tokens = []
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == "\\":
            i += 1
            if i == len(pattern):
                tokens.append(("set", frozenset()))
                break
            tokens.append(("set", frozenset((pattern[i],))))
            i += 1
        elif char == "[":
            members, i = _bracket(pattern, i)
            tokens.append(("set", members))
        elif char == "?":
            tokens.append(("set", _ASCII - {"/"}))
            i += 1
        elif char == "*":
            end = i + 1
            while end < len(pattern) and pattern[end] == "*":
                end += 1
            globstar = (
                end - i >= 2
                and (i == 0 or pattern[i - 1] == "/")
                and (end == len(pattern) or pattern[end] == "/"
                     or pattern.startswith("\\/", end))
            )
            if globstar and end < len(pattern) and pattern[end] == "/":
                # Zero directories, or any prefix ending in a slash.
                tokens.append(("dirs", None))
                i = end + 1
            else:
                tokens.append(("star", globstar))
                i = end
        else:
            tokens.append(("set", frozenset((char,))))
            i += 1
    return tokens


def _matches(tokens, text):
    """Dynamic programming avoids recursion and exponential backtracking."""
    reachable = [True] + [False] * len(text)
    for kind, value in tokens:
        following = [False] * (len(text) + 1)
        if kind == "set":
            for j, char in enumerate(text, 1):
                following[j] = reachable[j - 1] and char in value
        elif kind == "star":
            following[0] = reachable[0]
            for j, char in enumerate(text, 1):
                following[j] = reachable[j] or (following[j - 1] and (value or char != "/"))
        else:  # A complete **/ component.
            seen = False
            for j in range(len(text) + 1):
                following[j] = reachable[j] or (seen and j > 0 and text[j - 1] == "/")
                seen = seen or reachable[j]
        reachable = following
        if not any(reachable):
            return False
    return reachable[-1]


def _rules(text):
    result = []
    # splitlines() would incorrectly split patterns containing ASCII controls.
    for line in text.split("\n"):
        if line.endswith("\r"):
            line = line[:-1]
        line = _trim_spaces(line)
        if not line or line.startswith("#"):
            continue
        negative = line.startswith("!")
        if negative:
            line = line[1:]
        directory = line.endswith("/")
        if directory:
            line = line[:-1]
        basename = "/" not in line
        if line.startswith("/"):
            line = line[1:]
        if line:
            result.append((negative, directory, basename, _compile(line)))
    return result


def ignored(paths, rules) -> list[str]:
    """Return entries ignored by one root .gitignore, preserving input order.

    A trailing slash marks a directory. Rules are case-sensitive and ordered;
    an ignored ancestor prevents all descendant negations from taking effect.
    """
    return ignored_nested(paths, {"": rules})


def ignored_nested(paths, rule_files, tracked=()) -> list[str]:
    """Return ignored entries using .gitignore text keyed by directory.

    The root key is "". Nested keys have no trailing slash. A rule file affects
    only descendants of its directory, and deeper files override shallower
    ones. Excluded directories block descendant rules. Exact tracked file
    paths are always included; they do not change their ancestors' status.
    Inputs are never mutated, and no filesystem or index is consulted.
    """
    patterns = {base: _rules(text) for base, text in rule_files.items()}
    tracked_files = frozenset(tracked)
    directory_cache = {}

    def directly_ignored(path, directory):
        basename = path.rsplit("/", 1)[-1]
        base = path.rpartition("/")[0]
        # Start at the parent, not the path itself: a directory's own rules
        # cannot exclude or re-include that directory. The first match in
        # this reverse hierarchy / reverse line order decides the result.
        while True:
            relative = path[len(base) + 1:] if base else path
            for negative, directory_only, basename_only, tokens in reversed(patterns.get(base, ())):
                if directory_only and not directory:
                    continue
                if _matches(tokens, basename if basename_only else relative):
                    return not negative
            if not base:
                break
            base = base.rpartition("/")[0]
        return False

    result = []
    for entry in paths:
        directory = entry.endswith("/")
        path = entry[:-1] if directory else entry
        if not directory and path in tracked_files:
            continue
        parts = path.split("/")
        blocked = False
        prefix = ""
        # Resolve ancestors from the root so negations cannot cross an
        # excluded directory. Cache directory states only, never file states.
        for part in parts[:-1]:
            prefix = prefix + "/" + part if prefix else part
            if prefix not in directory_cache:
                directory_cache[prefix] = directly_ignored(prefix, True)
            if directory_cache[prefix]:
                blocked = True
                break
        if not blocked:
            if directory:
                if path not in directory_cache:
                    directory_cache[path] = directly_ignored(path, True)
                blocked = directory_cache[path]
            else:
                blocked = directly_ignored(path, False)
        if blocked:
            result.append(entry)
    return result
