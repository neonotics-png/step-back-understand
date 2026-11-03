"""Classify a manifest using one root .gitignore, without filesystem access.

The rule contract comes from docs/gitignore.adoc.  The slash boundaries,
star runs and bracket syntax are checked against docs/wildmatch.c.  Matching
is implemented here by compiling patterns, then evaluating implicit parents.
"""

import re


_ASCII = frozenset(chr(i) for i in range(128))
_LOWER = frozenset('abcdefghijklmnopqrstuvwxyz')
_UPPER = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
_DIGIT = frozenset('0123456789')
_PRINT = frozenset(chr(i) for i in range(32, 127))
_GRAPH = _PRINT - {' '}
_CLASSES = {
    'alnum': _LOWER | _UPPER | _DIGIT,
    'alpha': _LOWER | _UPPER,
    'blank': frozenset(' \t'),
    'cntrl': frozenset(chr(i) for i in range(32)) | {'\x7f'},
    'digit': _DIGIT,
    'graph': _GRAPH,
    'lower': _LOWER,
    'print': _PRINT,
    'punct': _GRAPH - _LOWER - _UPPER - _DIGIT,
    'space': frozenset(' \t\n\r\v\f'),
    'upper': _UPPER,
    'xdigit': _DIGIT | frozenset('abcdefABCDEF'),
}


def _bracket(pattern, start):
    """Return a regex character set and the position after its closing ]."""
    i = start + 1
    negate = pattern[i:i + 1] in ('!', '^')
    if negate:
        i += 1
    chars = set()
    previous = None
    # A closing bracket in the first position is a literal member.
    first = True
    while i < len(pattern) and (first or pattern[i] != ']'):
        first = False
        char = pattern[i]
        if char == '\\':
            i += 1
            if i == len(pattern):
                return '(?!)', i
            char = pattern[i]
            chars.add(char)
            previous = char
        elif (char == '-' and previous is not None
              and i + 1 < len(pattern) and pattern[i + 1] != ']'):
            i += 1
            if pattern[i] == '\\':
                i += 1
            if i == len(pattern):
                return '(?!)', i
            chars.update(chr(n) for n in range(ord(previous), ord(pattern[i]) + 1))
            previous = None
        elif pattern.startswith('[:', i):
            end = pattern.find(':]', i + 2)
            if end != -1:
                name = pattern[i + 2:end]
                if name not in _CLASSES:
                    return '(?!)', len(pattern)
                chars.update(_CLASSES[name])
                previous = None
                i = end + 1
            else:
                chars.add(char)
                previous = char
        else:
            chars.add(char)
            previous = char
        i += 1
    if i == len(pattern):
        return '(?!)', i
    if negate:
        chars = set(_ASCII - chars)
    chars.discard('/')
    expression = '[' + ''.join(re.escape(c) for c in sorted(chars)) + ']' if chars else '(?!)'
    return expression, i + 1


def _compile(pattern):
    parts = []
    i = 0
    # Git checks a literal pathname prefix before calling wildmatch on
    # the remainder. That remainder's first star run is at its start.
    prefix_end = next((n for n, c in enumerate(pattern) if c in '\\*?['), len(pattern))
    while i < len(pattern):
        char = pattern[i]
        if char == '\\':
            i += 1
            if i == len(pattern):
                parts.append('(?!)')
                break
            parts.append(re.escape(pattern[i]))
        elif char == '?':
            parts.append('[^/]')
        elif char == '[':
            part, i = _bracket(pattern, i)
            parts.append(part)
            continue
        elif char == '*':
            end = i + 1
            while end < len(pattern) and pattern[end] == '*':
                end += 1
            # Git treats a run of two or more stars specially only at
            # component boundaries. An escaped following slash permits
            # crossing slashes, but does not permit omitting that slash.
            globstar = (end - i >= 2 and (i == prefix_end or pattern[i - 1] == '/')
                        and (end == len(pattern) or pattern[end] == '/'
                             or pattern.startswith('\\/', end)))
            if globstar and end < len(pattern) and pattern[end] == '/':
                parts.append('(?:.*/)?')
                end += 1
            else:
                parts.append('.*' if globstar else '[^/]*')
            i = end
            continue
        else:
            parts.append(re.escape(char))
        i += 1
    return re.compile(''.join(parts), re.DOTALL)


def _trim_spaces(line):
    end = len(line)
    while end and line[end - 1] == ' ':
        back = end - 2
        while back >= 0 and line[back] == '\\':
            back -= 1
        if (end - 2 - back) % 2:
            break
        end -= 1
    return line[:end]


def _rules(text):
    result = []
    # splitlines() would incorrectly treat tabs' ASCII relatives (VT, FF,
    # and record separators) as line endings inside a Git pattern.
    for line in text.split('\n'):
        if line.endswith('\r'):
            line = line[:-1]
        line = _trim_spaces(line)
        if not line or line.startswith('#'):
            continue
        negative = line.startswith('!')
        if negative:
            line = line[1:]
        directory_only = line.endswith('/')
        if directory_only:
            line = line[:-1]
        rooted = '/' in line
        if line.startswith('/'):
            line = line[1:]
        if line:
            result.append((_compile(line), rooted, directory_only, not negative))
    return result


def ignored(paths, rules):
    """Return ignored entries, preserving their original order and spelling.

    Paths are normalized relative POSIX paths; a final slash denotes a
    directory. Each implicit parent is evaluated as a directory, and an
    excluded parent prevents negations from re-including its descendants.
    """
    compiled = _rules(rules)
    directories = {}

    def matches(path, directory):
        basename = path.rsplit('/', 1)[-1]
        for regex, rooted, directory_only, excluded in reversed(compiled):
            if directory_only and not directory:
                continue
            if regex.fullmatch(path if rooted else basename) is not None:
                return excluded
        return False

    result = []
    for entry in paths:
        directory = entry.endswith('/')
        path = entry[:-1] if directory else entry
        components = path.split('/')
        parent = ''
        excluded = False
        for component in components[:-1]:
            parent = parent + '/' + component if parent else component
            if parent not in directories:
                directories[parent] = matches(parent, True)
            if directories[parent]:
                excluded = True
                break
        if not excluded:
            if directory:
                if path not in directories:
                    directories[path] = matches(path, True)
                excluded = directories[path]
            else:
                excluded = matches(path, False)
        if excluded:
            result.append(entry)
    return result
