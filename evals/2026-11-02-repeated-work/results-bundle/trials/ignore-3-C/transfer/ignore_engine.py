"""Classify an in-memory manifest using root or nested .gitignore texts.

The tree exclusion rule follows docs/gitignore.adoc. Wildcard details (notably
POSIX classes and component-boundary ** runs) follow docs/wildmatch.c.
Matching uses a bounded dynamic program, not shell globbing or filesystem state.
"""


_ASCII = frozenset(map(chr, range(128)))
_LOWER = frozenset('abcdefghijklmnopqrstuvwxyz')
_UPPER = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
_DIGIT = frozenset('0123456789')
_PRINT = frozenset(map(chr, range(32, 127)))
_CLASSES = {
    'alnum': _LOWER | _UPPER | _DIGIT,
    'alpha': _LOWER | _UPPER,
    'blank': frozenset(' \t'),
    'cntrl': frozenset(map(chr, range(32))) | frozenset('\x7f'),
    'digit': _DIGIT,
    'graph': _PRINT - frozenset(' '),
    'lower': _LOWER,
    'print': _PRINT,
    'punct': _PRINT - _LOWER - _UPPER - _DIGIT - frozenset(' '),
    # Git's sane-ctype whitespace table excludes vertical tab and form feed.
    'space': frozenset(' \t\n\r'),
    'upper': _UPPER,
    'xdigit': _DIGIT | frozenset('abcdefABCDEF'),
}


def _bracket(pattern, start):
    """Return a bracket's character set and the position after its closing ]."""
    i = start + 1
    negate = i < len(pattern) and pattern[i] in '!^'
    if negate:
        i += 1
    chars = set()
    previous = None
    first = True
    while i < len(pattern):
        char = pattern[i]
        if char == ']' and not first:
            if negate:
                chars = _ASCII - chars
            return frozenset(chars) - frozenset('/'), i + 1
        first = False
        if char == '\\':
            i += 1
            if i == len(pattern):
                break
            char = pattern[i]
            chars.add(char)
        elif char == '-' and previous is not None and i + 1 < len(pattern) and pattern[i + 1] != ']':
            i += 1
            char = pattern[i]
            if char == '\\':
                i += 1
                if i == len(pattern):
                    break
                char = pattern[i]
            chars.update(map(chr, range(ord(previous), ord(char) + 1)))
            char = None
        elif pattern.startswith('[:', i):
            end = pattern.find(']', i + 2)
            if end != -1 and pattern[end - 1] == ':':
                name = pattern[i + 2:end - 1]
                if name not in _CLASSES:
                    return frozenset(), len(pattern)
                chars.update(_CLASSES[name])
                i = end
                char = None
            else:
                chars.add(char)
        else:
            chars.add(char)
        previous = char
        i += 1
    # Malformed brackets are outside the API contract; never broaden them.
    return frozenset(), len(pattern)


def _compile(pattern):
    # Git's pathname matcher removes the literal prefix before wildmatch.
    # Thus the first wildcard is also a boundary for ** (e.g. a**/b).
    wildcard_start = next((j for j, c in enumerate(pattern) if c in '*?[\\'), 0)
    tokens = []
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == '\\':
            i += 1
            tokens.append(('char', frozenset(pattern[i:i + 1])))
        elif char == '?':
            tokens.append(('char', _ASCII - frozenset('/')))
        elif char == '[':
            chars, i = _bracket(pattern, i)
            tokens.append(('char', chars))
            continue
        elif char == '*':
            end = i + 1
            while end < len(pattern) and pattern[end] == '*':
                end += 1
            recursive = (
                end - i >= 2
                and (i == wildcard_start or pattern[i - 1] == '/')
                and (end == len(pattern) or pattern[end] == '/'
                     or pattern.startswith('\\/', end))
            )
            if recursive and end < len(pattern) and pattern[end] == '/':
                tokens.append(('dirs', None))
                end += 1
            else:
                tokens.append(('all' if recursive else 'star', None))
            i = end
            continue
        else:
            tokens.append(('char', frozenset(char)))
        i += 1
    return tokens


def _matches(tokens, text):
    # reachable[j] means the consumed tokens match text[:j]. Each row is
    # computed in linear time, including stars, so there is no backtracking.
    reachable = [True] + [False] * len(text)
    for kind, chars in tokens:
        following = [False] * (len(text) + 1)
        if kind == 'char':
            for j, char in enumerate(text, 1):
                following[j] = reachable[j - 1] and char in chars
        elif kind == 'dirs':
            following[0] = reachable[0]
            earlier = False
            for j, char in enumerate(text, 1):
                earlier = earlier or reachable[j - 1]
                following[j] = reachable[j] or (earlier and char == '/')
        else:
            following[0] = reachable[0]
            for j, char in enumerate(text, 1):
                following[j] = reachable[j] or (
                    following[j - 1] and (kind == 'all' or char != '/'))
        reachable = following
    return reachable[-1]


def _parse(rules):
    parsed = []
    # Only LF separates rules. Other ASCII whitespace can be a filename.
    for line in rules.split('\n'):
        if line.endswith('\r'):
            line = line[:-1]
        # Remember the last non-trimmable position, respecting escaped spaces.
        end = 0
        i = 0
        while i < len(line):
            if line[i] == '\\' and i + 1 < len(line):
                i += 2
                end = i
            else:
                if line[i] != ' ':
                    end = i + 1
                i += 1
        line = line[:end]
        if not line or line.startswith('#'):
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
            parsed.append((_compile(line), anchored, directory_only, negative))
    return parsed


def ignored(paths, rules) -> list[str]:
    """Return ignored input entries, preserving spelling, order and duplicates.

    Paths are normalized relative ASCII POSIX names; a trailing slash marks a
    directory. Parent directories need not occur in the input. No files are read.
    """
    return ignored_nested(paths, {'': rules})


def ignored_nested(paths, rule_files, tracked=()) -> list[str]:
    """Return ignored entries under a hierarchy of supplied .gitignore texts.

    ``rule_files`` maps relative directory names (root: ``''``) to rule text.
    A directory's rules apply only to its contents, and deeper files override
    ancestor files. Excluded directories stop traversal. Exact file names in
    ``tracked`` are always included, even beneath an excluded directory.
    Inputs are never modified and no filesystem or index is consulted.
    """
    parsed_files = {base: _parse(text) for base, text in rule_files.items()}
    tracked_files = frozenset(tracked)
    root_scopes = [('', parsed_files[''])] if parsed_files.get('') else []
    cache = {}

    def excluded(path, directory, scopes):
        key = (path, directory)
        if key not in cache:
            basename = path.rsplit('/', 1)[-1]
            # The nearest matching rule file wins; within it, the last rule
            # wins. Mapping insertion order has no role in precedence.
            for base, patterns in reversed(scopes):
                relative = path[len(base) + 1:] if base else path
                for tokens, anchored, directory_only, negative in reversed(patterns):
                    if directory_only and not directory:
                        continue
                    if _matches(tokens, relative if anchored else basename):
                        cache[key] = not negative
                        return cache[key]
            cache[key] = False
        return cache[key]

    result = []
    for original in paths:
        directory = original.endswith('/')
        path = original[:-1] if directory else original
        if not directory and path in tracked_files:
            continue
        # A directory's own rule file becomes active only after its ancestors
        # have allowed traversal into it (docs/gitignore.adoc, PATTERN FORMAT).
        scopes = root_scopes.copy()
        components = path.split('/')
        prefix = ''
        for i, component in enumerate(components):
            prefix = prefix + '/' + component if prefix else component
            if excluded(prefix, i < len(components) - 1 or directory, scopes):
                result.append(original)
                break
            if i < len(components) - 1 and parsed_files.get(prefix):
                scopes.append((prefix, parsed_files[prefix]))
    return result
