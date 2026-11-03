"""Classify an in-memory path snapshot using one root Git ignore file.

Only ASCII, normalized relative POSIX paths are supported, as specified by the
public API. No filesystem state, Git configuration, or tracked-file index is used.
"""

_ASCII = frozenset(map(chr, range(128)))
_NONSLASH = _ASCII - {'/'}
_DIGITS = frozenset('0123456789')
_LOWER = frozenset('abcdefghijklmnopqrstuvwxyz')
_UPPER = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
_ALPHA = _LOWER | _UPPER
_GRAPH = frozenset(map(chr, range(33, 127)))
_CLASSES = {
    'alnum': _ALPHA | _DIGITS,
    'alpha': _ALPHA,
    'blank': frozenset(' \t'),
    'cntrl': frozenset(map(chr, range(32))) | {'\x7f'},
    'digit': _DIGITS,
    'graph': _GRAPH,
    'lower': _LOWER,
    'print': _GRAPH | {' '},
    'punct': _GRAPH - _ALPHA - _DIGITS,
    'space': frozenset(' \t\n\r\v\f'),
    'upper': _UPPER,
    'xdigit': _DIGITS | frozenset('abcdefABCDEF'),
}


def _bracket(pattern, start):
    """Return a character set and the offset after a bracket expression."""
    i = start + 1
    negate = i < len(pattern) and pattern[i] in '!^'
    if negate:
        i += 1
    members = set()
    previous = None
    # A closing bracket in the first position is a literal member.
    first = True
    while i < len(pattern):
        ch = pattern[i]
        if ch == ']' and not first:
            chars = _ASCII - members if negate else members
            return frozenset(chars) - {'/'}, i + 1
        first = False
        if ch == '\\':
            i += 1
            if i == len(pattern):
                break
            ch = pattern[i]
            members.add(ch)
        elif (ch == '-' and previous is not None and
              i + 1 < len(pattern) and pattern[i + 1] != ']'):
            i += 1
            ch = pattern[i]
            if ch == '\\':
                i += 1
                if i == len(pattern):
                    break
                ch = pattern[i]
            members.update(chr(n) for n in range(ord(previous), ord(ch) + 1))
            ch = None
        elif ch == '[' and pattern[i:i + 2] == '[:':
            end = pattern.find(']', i + 2)
            if end != -1 and pattern[end - 1] == ':':
                name = pattern[i + 2:end - 1]
                if name not in _CLASSES:
                    return frozenset(), len(pattern)
                members.update(_CLASSES[name])
                i = end
                ch = None
            else:
                members.add(ch)
        else:
            members.add(ch)
        previous = ch
        i += 1
    # Malformed expressions are outside the API contract; never match them.
    return frozenset(), len(pattern)


def _compile(pattern):
    """Compile to character, component-star, full-star and directory tokens."""
    tokens = []
    # Git removes the literal prefix before calling wildmatch for a path.
    # Thus the first wildcard can be at wildmatch's component boundary.
    prefix = next((i for i, ch in enumerate(pattern) if ch in '*?[\\'), len(pattern))
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == '\\':
            i += 1
            if i == len(pattern):
                tokens.append(('char', frozenset()))
                break
            tokens.append(('char', frozenset((pattern[i],))))
        elif ch == '?':
            tokens.append(('char', _NONSLASH))
        elif ch == '[':
            chars, i = _bracket(pattern, i)
            tokens.append(('char', chars))
            continue
        elif ch == '*':
            end = i + 1
            while end < len(pattern) and pattern[end] == '*':
                end += 1
            full = (end - i >= 2 and (i == prefix or pattern[i - 1] == '/')
                    and (end == len(pattern) or pattern[end] == '/'
                         or pattern[end:end + 2] == '\\/'))
            if full and end < len(pattern) and pattern[end] == '/':
                # **/ also matches zero directories. An escaped slash does
                # not have this shortcut in Git's wildmatch implementation.
                tokens.append(('dirs', None))
                end += 1
            else:
                tokens.append(('all' if full else 'star', None))
            i = end
            continue
        else:
            tokens.append(('char', frozenset((ch,))))
        i += 1
    return tokens


def _matches(tokens, text):
    """Use reachable offsets, avoiding recursion and exponential backtracking."""
    positions = {0}
    size = len(text)
    for kind, chars in tokens:
        if not positions:
            return False
        if kind == 'char':
            positions = {p + 1 for p in positions if p < size and text[p] in chars}
        elif kind == 'all':
            positions = set(range(min(positions), size + 1))
        elif kind == 'dirs':
            first = min(positions)
            positions = positions | {p + 1 for p in range(first, size)
                                     if text[p] == '/'}
        else:
            expanded = set()
            active = False
            for p in range(min(positions), size + 1):
                active = p in positions or active
                if active:
                    expanded.add(p)
                if p < size and text[p] == '/':
                    active = False
            positions = expanded
    return size in positions


def _trim_spaces(line):
    """Remove only unescaped trailing spaces (tabs are significant)."""
    last = 0
    i = 0
    while i < len(line):
        if line[i] == '\\' and i + 1 < len(line):
            i += 2
            last = i
        else:
            if line[i] != ' ':
                last = i + 1
            i += 1
    return line[:last]


def _rules(text):
    result = []
    # splitlines() would incorrectly split names containing tabs' companion
    # control characters such as vertical tab, form feed, and bare CR.
    for line in text.split('\n'):
        if line.endswith('\r'):
            line = line[:-1]
        line = _trim_spaces(line)
        if not line or line.startswith('#'):
            continue
        negative = line.startswith('!')
        if negative:
            line = line[1:]
        directory = line.endswith('/')
        if directory:
            line = line[:-1]
        anchored = '/' in line
        if line.startswith('/'):
            line = line[1:]
        if line:
            result.append((_compile(line), anchored, directory, not negative))
    return result


def ignored(paths, rules):
    """Return ignored input entries, preserving their spelling, order and repeats.

    A trailing slash marks a directory. Every ancestor is evaluated as a
    directory, even if absent from ``paths``. Last matching rule wins at each
    node; an excluded ancestor prevents any descendant from being re-included.
    """
    compiled = _rules(rules)
    cache = {}

    def excluded(path, directory):
        key = (path, directory)
        if key not in cache:
            basename = path.rsplit('/', 1)[-1]
            value = False
            for tokens, anchored, only_dir, exclude in reversed(compiled):
                if only_dir and not directory:
                    continue
                if _matches(tokens, path if anchored else basename):
                    value = exclude
                    break
            cache[key] = value
        return cache[key]

    result = []
    for entry in paths:
        directory = entry.endswith('/')
        path = entry[:-1] if directory else entry
        # Check ancestors first: negation cannot reopen an excluded parent.
        blocked = any(excluded(path[:i], True)
                      for i, ch in enumerate(path) if ch == '/')
        if blocked or excluded(path, directory):
            result.append(entry)
    return result
