"""Classify in-memory paths using root or nested .gitignore rules.

Patterns and paths are ASCII. No filesystem state or global Git configuration
is used. Wildcards are evaluated with a small iterative automaton, so matching
has no recursive-depth or regular-expression backtracking limit.
"""

_ASCII = frozenset(chr(i) for i in range(128))
_NONSLASH = _ASCII - {'/'}
_DIGITS = frozenset('0123456789')
_LOWER = frozenset('abcdefghijklmnopqrstuvwxyz')
_UPPER = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
_ALPHA = _LOWER | _UPPER
_PRINT = frozenset(chr(i) for i in range(32, 127))
_GRAPH = _PRINT - {' '}
_CLASSES = {
    'alnum': _ALPHA | _DIGITS,
    'alpha': _ALPHA,
    'blank': frozenset(' \t'),
    'cntrl': frozenset(chr(i) for i in range(32)) | {'\x7f'},
    'digit': _DIGITS,
    'graph': _GRAPH,
    'lower': _LOWER,
    'print': _PRINT,
    'punct': _GRAPH - _ALPHA - _DIGITS,
    'space': frozenset(' \t\n\r\v\f'),
    'upper': _UPPER,
    'xdigit': _DIGITS | frozenset('abcdefABCDEF'),
}


def _trim_spaces(line):
    """Discard only unquoted trailing spaces (tabs are significant)."""
    end = i = 0
    while i < len(line):
        if line[i] == '\\':
            i = min(i + 2, len(line))
            end = i
        elif line[i] == ' ':
            i += 1
        else:
            i += 1
            end = i
    return line[:end]


def _bracket(pattern, i):
    """Read a bracket expression, returning its ASCII set and next offset."""
    i += 1
    negate = i < len(pattern) and pattern[i] in '!^'
    if negate:
        i += 1
    chars = set()
    previous = None
    first = True
    while i < len(pattern):
        c = pattern[i]
        if c == ']' and not first:
            return frozenset((_ASCII - chars if negate else chars) - {'/'}), i + 1
        first = False
        if c == '\\':
            i += 1
            if i == len(pattern):
                break
            c = pattern[i]
            chars.add(c)
        elif c == '-' and previous is not None and i + 1 < len(pattern) and pattern[i + 1] != ']':
            i += 1
            c = pattern[i]
            if c == '\\':
                i += 1
                if i == len(pattern):
                    break
                c = pattern[i]
            chars.update(chr(n) for n in range(ord(previous), ord(c) + 1))
            c = None
        elif c == '[' and pattern[i:i + 2] == '[:':
            end = pattern.find(']', i + 2)
            if end >= 0 and pattern[end - 1] == ':':
                name = pattern[i + 2:end - 1]
                if name not in _CLASSES:
                    return frozenset(), len(pattern)
                chars.update(_CLASSES[name])
                i = end
                c = None
            else:
                chars.add(c)
        else:
            chars.add(c)
        previous = c
        i += 1
    # Outside the supported well-formed input contract, fail closed to no match.
    return frozenset(), len(pattern)


def _compile(pattern):
    # Sets consume one character. Star tokens consume zero or more characters;
    # 'directories' also permits skipping the slash following a whole ** segment.
    tokens = []
    # Git checks the initial literal prefix before invoking wildmatch. Thus
    # a first wildcard run such as abc**/ also begins a wildmatch pattern.
    first_magic = next((i for i, c in enumerate(pattern) if c in '*?[\\'), len(pattern))
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if c == '\\':
            i += 1
            tokens.append(frozenset(pattern[i:i + 1]))
            i += 1
        elif c == '?':
            tokens.append(_NONSLASH)
            i += 1
        elif c == '[':
            token, i = _bracket(pattern, i)
            tokens.append(token)
        elif c == '*':
            end = i + 1
            while end < len(pattern) and pattern[end] == '*':
                end += 1
            whole = (end - i >= 2 and (i == first_magic or i == 0 or pattern[i - 1] == '/')
                     and (end == len(pattern) or pattern[end] == '/'
                          or pattern[end:end + 2] == '\\/'))
            if whole and end < len(pattern) and pattern[end] == '/':
                tokens.append('directories')
                end += 1
            else:
                tokens.append('all' if whole else 'star')
            i = end
        else:
            tokens.append(frozenset((c,)))
            i += 1
    return tokens


def _matches(tokens, text):
    # Each bit records a reachable position in text after the previous token.
    positions = [True] + [False] * len(text)
    for token in tokens:
        following = [False] * (len(text) + 1)
        if token == 'directories':
            reachable = False
            for i in range(len(text) + 1):
                following[i] = positions[i] or (reachable and i > 0 and text[i - 1] == '/')
                reachable = reachable or positions[i]
        elif token == 'all' or token == 'star':
            following[0] = positions[0]
            for i, c in enumerate(text):
                following[i + 1] = positions[i + 1] or (following[i] and (token == 'all' or c != '/'))
        else:
            for i, c in enumerate(text):
                following[i + 1] = positions[i] and c in token
        positions = following
    return positions[-1]


def _rules(rules):
    parsed = []
    # splitlines() would incorrectly split form feeds and other filename bytes.
    for line in rules.split('\n'):
        if line.endswith('\r'):
            line = line[:-1]
        if not line or line.startswith('#'):
            continue
        line = _trim_spaces(line)
        if not line:
            continue
        negative = line.startswith('!')
        if negative:
            line = line[1:]
        directory_only = line.endswith('/')
        if directory_only:
            line = line[:-1]
        anchored = '/' in line
        if line.startswith('/'):
            line = line[1:]
        if line:
            parsed.append((_compile(line), anchored, directory_only, not negative))
    return parsed


def ignored(paths, rules) -> list[str]:
    """Return ignored entries under one root .gitignore, preserving order.

    A trailing slash marks a directory. All ancestors are directories even when
    absent from paths. The last matching rule wins at each node, but an ignored
    ancestor prevents any descendant from being re-included.
    """
    return ignored_nested(paths, {'': rules})


def ignored_nested(paths, rule_files, tracked=()) -> list[str]:
    """Return ignored entries under an in-memory hierarchy of .gitignore files.

    rule_files maps directory names (the root is '') to rule text. Deeper
    ancestor files take precedence; each file governs only its directory's
    contents. An excluded directory blocks all rules inside it. Exact tracked
    files are always omitted from the result, without reopening their parents.
    Input sequences and mappings are never modified.
    """
    patterns = {directory: _rules(text) for directory, text in rule_files.items()}
    tracked_files = frozenset(tracked)
    cache = {}

    def directly_ignored(path, directory, scopes):
        basename = path.rsplit('/', 1)[-1]
        for offset, local_patterns in reversed(scopes):
            relative = path[offset:]
            for tokens, anchored, directory_only, exclude in reversed(local_patterns):
                if ((directory or not directory_only)
                        and _matches(tokens, relative if anchored else basename)):
                    return exclude
        return False

    result = []
    for original in paths:
        directory = original.endswith('/')
        path = original[:-1] if directory else original
        if not directory and path in tracked_files:
            continue
        key = (path, directory)
        if key not in cache:
            components = path.split('/')
            prefix = ''
            excluded = False
            scopes = [(0, patterns.get('', ()))]
            for i, component in enumerate(components):
                prefix = prefix + '/' + component if prefix else component
                is_directory = i < len(components) - 1 or directory
                node = (prefix, is_directory)
                if node not in cache:
                    cache[node] = directly_ignored(prefix, is_directory, scopes)
                if cache[node]:
                    excluded = True
                    break
                # Load a directory's file only after deciding whether the
                # directory is reachable; its rules first apply to the next node.
                if is_directory and prefix in patterns:
                    scopes.append((len(prefix) + 1, patterns[prefix]))
            cache[key] = excluded
        if cache[key]:
            result.append(original)
    return result
