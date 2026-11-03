"""In-memory, case-sensitive ASCII matching for one root .gitignore.

The matching contracts are documented in docs/gitignore.adoc and wildmatch.c.
No filesystem state is needed, including for implicit parent directories.
"""

import string


_ASCII = frozenset(map(chr, range(128)))
_CLASSES = {
    "alnum": frozenset(string.ascii_letters + string.digits),
    "alpha": frozenset(string.ascii_letters),
    "blank": frozenset(" \t"),
    "cntrl": frozenset(map(chr, list(range(32)) + [127])),
    "digit": frozenset(string.digits),
    "graph": frozenset(map(chr, range(33, 127))),
    "lower": frozenset(string.ascii_lowercase),
    "print": frozenset(map(chr, range(32, 127))),
    "punct": frozenset(string.punctuation),
    "space": frozenset(" \t\n\r\v\f"),
    "upper": frozenset(string.ascii_uppercase),
    "xdigit": frozenset(string.hexdigits),
}


def _character_class(pattern, start):
    """Return the allowed ASCII characters and position after a bracket set."""
    i = start + 1
    negated = i < len(pattern) and pattern[i] in "!^"
    i += negated
    members = set()
    previous = None
    first = True
    while i < len(pattern):
        char = pattern[i]
        if char == "]" and not first:
            allowed = _ASCII.difference(members) if negated else members
            return frozenset(allowed).difference("/"), i + 1
        first = False
        if char == "\\":
            i += 1
            if i == len(pattern):
                break
            char = pattern[i]
            members.add(char)
            previous = char
        elif char == "-" and previous is not None and i + 1 < len(pattern) and pattern[i + 1] != "]":
            i += 1
            if pattern[i] == "\\":
                i += 1
            if i == len(pattern):
                break
            members.update(map(chr, range(ord(previous), ord(pattern[i]) + 1)))
            previous = None
        elif pattern.startswith("[:", i):
            end = pattern.find(":]", i + 2)
            if end != -1:
                name = pattern[i + 2:end]
                if name not in _CLASSES:
                    return frozenset(), len(pattern)
                members.update(_CLASSES[name])
                i = end + 1
                previous = None
            else:
                members.add(char)
                previous = char
        else:
            members.add(char)
            previous = char
        i += 1
    # Malformed bracket expressions are outside the input contract.
    return frozenset(), len(pattern)


def _compile(pattern):
    """Build a small nondeterministic automaton without regex backtracking."""
    tokens = []
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == "\\":
            i += 1
            if i == len(pattern):
                tokens.append(("set", frozenset()))
                break
            tokens.append(("literal", pattern[i]))
        elif char == "?":
            tokens.append(("set", _ASCII.difference("/")))
        elif char == "[":
            members, i = _character_class(pattern, i)
            tokens.append(("set", members))
            continue
        elif char == "*":
            end = i + 1
            while end < len(pattern) and pattern[end] == "*":
                end += 1
            recursive = (
                end - i >= 2
                and (i == 0 or pattern[i - 1] == "/")
                and (end == len(pattern) or pattern[end] == "/" or pattern.startswith("\\/", end))
            )
            # **/ can consume zero directories. An escaped slash is literal
            # and does not get the optional edge (as in Git wildmatch).
            optional_slash = recursive and end < len(pattern) and pattern[end] == "/"
            if optional_slash:
                tokens.append(("optional", 3))
            tokens.append(("star", recursive))
            i = end
            continue
        else:
            tokens.append(("literal", char))
        i += 1
    return tokens


def _matches(tokens, text):
    def closure(states):
        pending = list(states)
        while pending:
            pos = pending.pop()
            if pos < len(tokens) and tokens[pos][0] in ("star", "optional"):
                # Only the entry to **/ can skip it; after consuming any
                # characters its slash must be matched before exiting.
                targets = (pos + 1, pos + 3) if tokens[pos][0] == "optional" else (pos + 1,)
                for following in targets:
                    if following not in states:
                        states.add(following)
                        pending.append(following)
        return states

    states = closure({0})
    for char in text:
        following = set()
        for pos in states:
            if pos == len(tokens):
                continue
            kind, value = tokens[pos]
            if kind == "star":
                if value or char != "/":
                    following.add(pos)
            elif (kind == "literal" and char == value) or (kind == "set" and char in value):
                following.add(pos + 1)
        states = closure(following)
        if not states:
            return False
    return len(tokens) in states


def _trim_spaces(line):
    # Only unquoted trailing ASCII spaces are removed. A quoted space also
    # protects earlier spaces; tabs and other whitespace remain literal.
    end = 0
    i = 0
    while i < len(line):
        if line[i] == "\\" and i + 1 < len(line):
            i += 2
            end = i
        else:
            if line[i] != " ":
                end = i + 1
            i += 1
    return line[:end]


def _rules(text):
    result = []
    # splitlines() incorrectly splits patterns containing form feed, etc.
    for line in text.split("\n"):
        if line.endswith("\r"):
            line = line[:-1]
        if not line or line.startswith("#"):
            continue
        line = _trim_spaces(line)
        negative = line.startswith("!")
        if negative:
            line = line[1:]
        directory_only = line.endswith("/")
        if directory_only:
            line = line[:-1]
        basename_only = "/" not in line
        if line.startswith("/"):
            line = line[1:]
        if line:
            result.append((_compile(line), basename_only, directory_only, not negative))
    return result


def ignored(paths, rules):
    """Return ignored entries in input order, preserving duplicates.

    A trailing '/' marks a directory. All intermediate components are
    implicit directories. Negations cannot reopen children of ignored parents.
    """
    compiled = _rules(rules)
    directories = {"": False}

    def excluded(path, is_directory):
        basename = path.rsplit("/", 1)[-1]
        for tokens, basename_only, directory_only, outcome in reversed(compiled):
            if directory_only and not is_directory:
                continue
            if _matches(tokens, basename if basename_only else path):
                return outcome
        return False

    result = []
    for entry in paths:
        is_directory = entry.endswith("/")
        path = entry[:-1] if is_directory else entry
        components = path.split("/")
        parent = ""
        for component in components[:-1]:
            current = parent + "/" + component if parent else component
            if current not in directories:
                directories[current] = directories[parent] or excluded(current, True)
            parent = current
        outcome = directories[parent] or excluded(path, is_directory)
        if is_directory:
            directories[path] = outcome
        if outcome:
            result.append(entry)
    return result
