"""Classify an in-memory path list using one root .gitignore.

The contracts come from docs/gitignore.adoc; docs/wildmatch.c clarifies
slash handling, star runs, escaping, and ASCII character classes. This
implementation uses iterative position sets rather than recursive globbing.
"""

_ASCII = frozenset(chr(n) for n in range(128))
_DIGITS = frozenset('0123456789')
_LOWER = frozenset('abcdefghijklmnopqrstuvwxyz')
_UPPER = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
_CLASSES = {
    'alnum': _LOWER | _UPPER | _DIGITS,
    'alpha': _LOWER | _UPPER,
    'blank': frozenset(' \t'),
    'cntrl': frozenset(chr(n) for n in range(32)) | {'\x7f'},
    'digit': _DIGITS,
    'graph': frozenset(chr(n) for n in range(33, 127)),
    'lower': _LOWER,
    'print': frozenset(chr(n) for n in range(32, 127)),
    'punct': frozenset(chr(n) for n in range(33, 127)) - _LOWER - _UPPER - _DIGITS,
    'space': frozenset(' \t\n\r\v\f'),
    'upper': _UPPER,
    'xdigit': _DIGITS | frozenset('abcdefABCDEF'),
}


def _bracket(pattern, start):
    """Read a Git bracket expression, including escaped range endpoints."""
    i = start + 1
    negate = i < len(pattern) and pattern[i] in '!^'
    if negate:
        i += 1
    chars = set()
    previous = None
    first = True
    while i < len(pattern):
        ch = pattern[i]
        if ch == ']' and not first:
            if negate:
                chars = _ASCII - chars
            return frozenset(chars - {'/'}), i + 1
        first = False
        if ch == '\\':
            i += 1
            if i == len(pattern):
                break
            ch = pattern[i]
            chars.add(ch)
            previous = ch
        elif ch == '-' and previous is not None and i + 1 < len(pattern) and pattern[i + 1] != ']':
            i += 1
            if pattern[i] == '\\':
                i += 1
            if i == len(pattern):
                break
            chars.update(chr(n) for n in range(ord(previous), ord(pattern[i]) + 1))
            previous = None
        elif ch == '[' and pattern[i:i + 2] == '[:':
            end = pattern.find(']', i + 2)
            if end >= 0 and pattern[end - 1] == ':':
                name = pattern[i + 2:end - 1]
                if name not in _CLASSES:
                    return frozenset(), len(pattern)
                chars.update(_CLASSES[name])
                i = end
                previous = None
            else:
                chars.add(ch)
                previous = ch
        else:
            chars.add(ch)
            previous = ch
        i += 1
    # Malformed expressions are outside the API contract; fail closed.
    return frozenset(), len(pattern)


def _compile(pattern):
    tokens = []
    # Git consumes a literal pathname prefix before calling wildmatch. Thus
    # a first wildcard run also sits at the start of the wildcard subject.
    prefix = 0
    while prefix < len(pattern) and pattern[prefix] not in "*?[\\":
        prefix += 1
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == '\\':
            i += 1
            if i == len(pattern):
                tokens.append(('chars', frozenset()))
                break
            tokens.append(('chars', frozenset({pattern[i]})))
        elif ch == '?':
            tokens.append(('chars', _ASCII - {'/'}))
        elif ch == '[':
            chars, i = _bracket(pattern, i)
            tokens.append(('chars', chars))
            continue
        elif ch == '*':
            end = i + 1
            while end < len(pattern) and pattern[end] == '*':
                end += 1
            boundary_before = i == prefix or i == 0 or pattern[i - 1] == '/'
            boundary_after = end == len(pattern) or pattern[end] == '/' or pattern[end:end + 2] == '\\/'
            recursive = end - i >= 2 and boundary_before and boundary_after
            if recursive and end < len(pattern) and pattern[end] == '/':
                tokens.append(('directories', None))
                end += 1
            else:
                tokens.append(('star', recursive))
            i = end
            continue
        else:
            tokens.append(('chars', frozenset({ch})))
        i += 1
    return tokens


def _matches(tokens, text):
    # Each position is a possible end of the prefix matched so far. Iteration
    # avoids recursion limits and exponential wildcard backtracking.
    positions = {0}
    for kind, value in tokens:
        if kind == 'chars':
            positions = {p + 1 for p in positions if p < len(text) and text[p] in value}
        elif kind == 'directories':
            first = min(positions)
            positions = positions | {p + 1 for p in range(first, len(text)) if text[p] == '/'}
        else:
            reached = set(positions)
            active = False
            for p, ch in enumerate(text):
                active = active or p in positions
                if ch == '/' and not value:
                    active = False
                if active:
                    reached.add(p + 1)
            positions = reached
        if not positions:
            return False
    return len(text) in positions


def _parse(rules):
    parsed = []
    # splitlines() would incorrectly treat tabs' companion ASCII control
    # characters as line delimiters. Git separates patterns at LF only.
    for line in rules.split('\n'):
        if line.endswith('\r'):
            line = line[:-1]
        if not line or line.startswith('#'):
            continue
        # Only unescaped trailing spaces are discarded; tabs are literal.
        i = 0
        keep = 0
        while i < len(line):
            if line[i] == '\\' and i + 1 < len(line):
                i += 2
                keep = i
            else:
                if line[i] != ' ':
                    keep = i + 1
                i += 1
        line = line[:keep]
        negative = line.startswith('!')
        if negative:
            line = line[1:]
        directory_only = line.endswith('/')
        if directory_only:
            line = line[:-1]
        basename = '/' not in line
        if line.startswith('/'):
            line = line[1:]
        if line:
            parsed.append((negative, directory_only, basename, _compile(line)))
    return parsed


def ignored(paths, rules) -> list[str]:
    """Return ignored entries, preserving input order and duplicates.

    Paths are normalized relative POSIX names; only a trailing slash marks
    a directory. Implicit ancestors are evaluated as directories before their
    descendants, so negation cannot reopen a child of an excluded directory.
    """
    patterns = _parse(rules)
    directory_cache = {}

    def excluded(path, is_directory):
        basename = path.rsplit('/', 1)[-1]
        for negative, directory_only, basename_only, tokens in reversed(patterns):
            if directory_only and not is_directory:
                continue
            if _matches(tokens, basename if basename_only else path):
                return not negative
        return False

    result = []
    for entry in paths:
        is_directory = entry.endswith('/')
        path = entry[:-1] if is_directory else entry
        blocked = False
        for i, ch in enumerate(path):
            if ch != '/':
                continue
            parent = path[:i]
            if parent not in directory_cache:
                directory_cache[parent] = excluded(parent, True)
            if directory_cache[parent]:
                blocked = True
                break
        if blocked or excluded(path, is_directory):
            result.append(entry)
    return result
