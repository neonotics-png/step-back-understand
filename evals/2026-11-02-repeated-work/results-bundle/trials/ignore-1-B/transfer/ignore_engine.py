"""Classify an in-memory manifest using Git ignore files.

The parser and finite-state matcher implement the contracts described by
``docs/gitignore.adoc`` and ``docs/wildmatch.c``. No filesystem is consulted.
"""

_ASCII = frozenset(chr(n) for n in range(128))
_LOWER = frozenset("abcdefghijklmnopqrstuvwxyz")
_UPPER = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
_DIGIT = frozenset("0123456789")
_CLASSES = {
    "alnum": _LOWER | _UPPER | _DIGIT,
    "alpha": _LOWER | _UPPER,
    "blank": frozenset(" \t"),
    "cntrl": frozenset(chr(n) for n in range(32)) | {chr(127)},
    "digit": _DIGIT,
    "graph": frozenset(chr(n) for n in range(33, 127)),
    "lower": _LOWER,
    "print": frozenset(chr(n) for n in range(32, 127)),
    "punct": frozenset(chr(n) for n in range(33, 127)) - _LOWER - _UPPER - _DIGIT,
    "space": frozenset(" \t\r\n\v\f"),
    "upper": _UPPER,
    "xdigit": _DIGIT | frozenset("abcdefABCDEF"),
}


def _trim_spaces(line):
    """Only unescaped trailing ASCII spaces are discarded by Git."""
    end = i = 0
    while i < len(line):
        if line[i] == "\\":
            i = min(i + 2, len(line))
            end = i
        else:
            if line[i] != " ":
                end = i + 1
            i += 1
    return line[:end]


def _bracket(pattern, start):
    i = start + 1
    negate = i < len(pattern) and pattern[i] in "!^"
    i += bool(negate)
    members = set()
    previous = None
    first = True
    while i < len(pattern) and (first or pattern[i] != "]"):
        first = False
        char = pattern[i]
        if char == "\\":
            i += 1
            if i == len(pattern):
                return frozenset(), i
            char = pattern[i]
            members.add(char)
            previous = char
        elif char == "-" and previous is not None and (
            i + 1 < len(pattern) and pattern[i + 1] != "]"
        ):
            i += 1
            if pattern[i] == "\\":
                i += 1
            if i == len(pattern):
                return frozenset(), i
            members.update(chr(n) for n in range(ord(previous), ord(pattern[i]) + 1))
            previous = None
        elif pattern.startswith("[:", i):
            close = pattern.find("]", i + 2)
            if close >= 0 and pattern[close - 1] == ":":
                name = pattern[i + 2:close - 1]
                if name not in _CLASSES:
                    return frozenset(), len(pattern)
                members.update(_CLASSES[name])
                i = close
                previous = None
            else:
                members.add(char)
                previous = char
        else:
            members.add(char)
            previous = char
        i += 1
    if i == len(pattern):
        return frozenset(), i
    if negate:
        members = _ASCII - members
    return frozenset(members) - {"/"}, i + 1


def _compile(pattern):
    """Compile to character sets, stars, and optional directory prefixes."""
    tokens = []
    # Git removes the literal prefix before invoking its pathname matcher.
    # Thus even a**/b presents a leading **/ to wildmatch after consuming a.
    first_special = next((n for n, c in enumerate(pattern) if c in "\\*?["), len(pattern))
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == "\\":
            i += 1
            tokens.append(("char", frozenset(pattern[i:i + 1])))
            i += 1
        elif char == "[":
            chars, i = _bracket(pattern, i)
            tokens.append(("char", chars))
        elif char == "?":
            tokens.append(("char", _ASCII - {"/"}))
            i += 1
        elif char == "*":
            end = i + 1
            while end < len(pattern) and pattern[end] == "*":
                end += 1
            recursive = (
                end - i >= 2 and (i == first_special or pattern[i - 1] == "/")
                and (end == len(pattern) or pattern[end] == "/"
                     or pattern.startswith("\\/", end))
            )
            if recursive and end < len(pattern) and pattern[end] == "/":
                tokens.append(("dirs", None))
                end += 1
            else:
                tokens.append(("star", recursive))
            i = end
        else:
            tokens.append(("char", frozenset(char)))
            i += 1
    return tokens


def _matches(tokens, text):
    # States are offsets after the preceding token. No recursive backtracking,
    # including for long patterns with many stars.
    states = {0}
    for kind, value in tokens:
        if kind == "char":
            states = {p + 1 for p in states if p < len(text) and text[p] in value}
        else:
            reached = set(states)
            active = False
            for p, char in enumerate(text):
                active = active or p in states
                if kind == "dirs":
                    if active and char == "/":
                        reached.add(p + 1)
                elif active and (value or char != "/"):
                    reached.add(p + 1)
                else:
                    active = False
            states = reached
        if not states:
            return False
    return len(text) in states


def _rules(text):
    result = []
    # splitlines() would incorrectly split patterns containing VT, FF, or CR.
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
            result.append((_compile(line), basename, directory, not negative))
    return result


def ignored(paths, rules) -> list[str]:
    """Return ignored entries in input order, preserving duplicates.

    Paths are normalized relative ASCII POSIX paths; a trailing slash denotes
    a directory. Ancestors are directories even when absent from the manifest.
    """
    return ignored_nested(paths, {"": rules})


def ignored_nested(paths, rule_files, tracked=()) -> list[str]:
    """Classify paths using root and nested ignore text supplied by the caller.

    Rule-file keys are normalized directory paths, with "" for the root.
    A file governs only its directory's contents. Deeper files take precedence
    over ancestors, but cannot bypass an excluded directory. Exact tracked
    file entries are always included; tracking does not exempt their siblings
    or change directory exclusion. Inputs are never modified.
    """
    compiled = {directory: _rules(text) for directory, text in rule_files.items()}
    tracked_files = frozenset(tracked)
    cache = {}
    result = []
    for entry in paths:
        directory = entry.endswith("/")
        if not directory and entry in tracked_files:
            continue
        path = entry[:-1] if directory else entry
        components = path.split("/")
        prefix = ""
        # Each offset removes the rule file's directory from the candidate.
        active = [(0, compiled[""])] if "" in compiled else []
        for index, component in enumerate(components):
            prefix = prefix + "/" + component if prefix else component
            is_dir = index < len(components) - 1 or directory
            key = (prefix, is_dir)
            if key not in cache:
                status = False
                matched = False
                for offset, patterns in reversed(active):
                    relative = prefix[offset:]
                    for tokens, basename, only_dirs, excludes in reversed(patterns):
                        if only_dirs and not is_dir:
                            continue
                        if _matches(tokens, component if basename else relative):
                            status = excludes
                            matched = True
                            break
                    if matched:
                        break
                cache[key] = status
            if cache[key]:
                # An excluded ancestor blocks all rules naming descendants.
                result.append(entry)
                break
            if is_dir and prefix in compiled:
                # Activate only after classifying the directory itself.
                active.append((len(prefix) + 1, compiled[prefix]))
    return result
