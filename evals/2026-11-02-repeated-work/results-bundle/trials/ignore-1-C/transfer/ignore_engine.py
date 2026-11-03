"""Classify in-memory paths using supplied Git ignore files.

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
    # Local Git comparisons show that an initial literal pathname prefix
    # does not prevent the first ** run from acting as a recursive wildcard.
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
    """Return ignored entries using one root .gitignore, in input order."""
    return ignored_nested(paths, {"": rules})


def ignored_nested(paths, rule_files, tracked=()) -> list[str]:
    """Classify paths with directory-relative ignore files and tracked files.

    Rule file keys are directory names (the root is ""). Deeper files take
    precedence over ancestor files, but only within reachable directories.
    A directory's own rules apply to its contents, never to the directory.
    Only exact file entries in ``tracked`` are exempt from exclusion.
    Inputs are not mutated; output retains input order and duplicates.
    """
    compiled = {directory: _parse(text) for directory, text in rule_files.items()}
    tracked_files = frozenset(tracked)
    root_patterns = compiled.get("", ())
    root_scopes = ((0, root_patterns),) if root_patterns else ()
    # Each scope stores the offset of names relative to its rule file.
    # Cached state describes traversal into a directory, including its rules.
    directory_cache = {"": (False, root_scopes)}

    def excluded(path, is_directory, scopes):
        basename = path.rsplit('/', 1)[-1]
        for offset, patterns in reversed(scopes):
            relative = path[offset:]
            for negative, directory_only, basename_only, tokens in reversed(patterns):
                if directory_only and not is_directory:
                    continue
                if _matches(tokens, basename if basename_only else relative):
                    return not negative
        return False

    def directory_state(directory):
        # Walk back to a cached ancestor, then descend without recursion.
        pending = []
        ancestor = directory
        while ancestor not in directory_cache:
            pending.append(ancestor)
            ancestor = ancestor.rpartition('/')[0]
        blocked, scopes = directory_cache[ancestor]
        for child in reversed(pending):
            blocked = blocked or excluded(child, True, scopes)
            if blocked:
                scopes = ()
            elif compiled.get(child):
                scopes = scopes + ((len(child) + 1, compiled[child]),)
            directory_cache[child] = blocked, scopes
        return directory_cache[directory]

    result = []
    for entry in paths:
        is_directory = entry.endswith('/')
        path = entry[:-1] if is_directory else entry
        if is_directory:
            blocked, _ = directory_state(path)
        else:
            if path in tracked_files:
                continue
            blocked, scopes = directory_state(path.rpartition('/')[0])
            blocked = blocked or excluded(path, False, scopes)
        if blocked:
            result.append(entry)
    return result
