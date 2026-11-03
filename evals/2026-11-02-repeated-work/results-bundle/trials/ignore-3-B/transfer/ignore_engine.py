"""Classify an in-memory manifest using root or nested .gitignore rules.

The parser and matcher follow docs/gitignore.adoc and the behavior described
by docs/wildmatch.c. Matching uses iterative dynamic programming, so wildcard
backtracking and Python's recursion limit do not constrain input depth.
"""


_ASCII = frozenset(map(chr, range(128)))
_DIGITS = frozenset('0123456789')
_LOWER = frozenset('abcdefghijklmnopqrstuvwxyz')
_UPPER = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
_POSIX = {
    'alnum': _DIGITS | _LOWER | _UPPER,
    'alpha': _LOWER | _UPPER,
    'blank': frozenset(' \t'),
    'cntrl': frozenset(map(chr, range(32))) | {'\x7f'},
    'digit': _DIGITS,
    'graph': frozenset(map(chr, range(33, 127))),
    'lower': _LOWER,
    'print': frozenset(map(chr, range(32, 127))),
    # Git's ASCII character table excludes vertical tab and form feed.
    'space': frozenset(' \t\n\r'),
    'upper': _UPPER,
    'xdigit': _DIGITS | frozenset('abcdefABCDEF'),
}
_POSIX['punct'] = _POSIX['graph'] - _POSIX['alnum']


def _character_class(pattern, start):
    """Return the accepted ASCII characters and the index after closing ]."""
    i = start + 1
    negative = pattern[i:i + 1] in ('!', '^')
    i += negative
    chars = set()
    previous = None
    first = True
    while i < len(pattern):
        char = pattern[i]
        if char == ']' and not first:
            return frozenset((_ASCII - chars if negative else chars) - {'/'}), i + 1
        first = False
        if char == '\\':
            i += 1
            if i == len(pattern):
                break
            char = pattern[i]
            chars.add(char)
            previous = char
        elif char == '-' and previous is not None and pattern[i + 1:i + 2] not in ('', ']'):
            i += 1
            if pattern[i] == '\\':
                i += 1
            if i == len(pattern):
                break
            chars.update(map(chr, range(ord(previous), ord(pattern[i]) + 1)))
            previous = None
        elif pattern.startswith('[:', i):
            end = pattern.find(':]', i + 2)
            if end < 0 or pattern[i + 2:end] not in _POSIX:
                return frozenset(), len(pattern)
            chars.update(_POSIX[pattern[i + 2:end]])
            previous = None
            i = end + 1
        else:
            chars.add(char)
            previous = char
        i += 1
    # Malformed brackets are outside the API contract; never broaden a match.
    return frozenset(), len(pattern)


def _compile(pattern):
    tokens = []
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == '\\':
            i += 1
            tokens.append(('chars', frozenset(pattern[i:i + 1])))
        elif char == '?':
            tokens.append(('chars', _ASCII - {'/'}))
        elif char == '[':
            chars, i = _character_class(pattern, i)
            tokens.append(('chars', chars))
            continue
        elif char == '*':
            end = i + 1
            while end < len(pattern) and pattern[end] == '*':
                end += 1
            whole_component = (
                end - i >= 2
                and (i == 0 or pattern[i - 1] == '/')
                and (end == len(pattern) or pattern[end] == '/'
                     or pattern.startswith('\\/', end))
            )
            if whole_component and pattern[end:end + 1] == '/':
                tokens.append(('dirs', None))
                end += 1
            else:
                tokens.append(('all' if whole_component else 'star', None))
            i = end
            continue
        else:
            tokens.append(('chars', frozenset((char,))))
        i += 1
    return tokens


def _matches(tokens, text):
    # Each entry records whether the prefix ending at that offset is reachable.
    reachable = [True] + [False] * len(text)
    for kind, chars in tokens:
        following = [False] * (len(text) + 1)
        if kind == 'chars':
            for i, char in enumerate(text):
                following[i + 1] = reachable[i] and char in chars
        elif kind == 'dirs':
            seen = False
            for i in range(len(text) + 1):
                following[i] = reachable[i] or (seen and text[i - 1] == '/')
                seen = seen or reachable[i]
        else:
            following[0] = reachable[0]
            for i, char in enumerate(text):
                following[i + 1] = reachable[i + 1] or (
                    following[i] and (kind == 'all' or char != '/')
                )
        reachable = following
        if not any(reachable):
            return False
    return reachable[-1]


def _trim_spaces(line):
    end = len(line)
    while end and line[end - 1] == ' ':
        slash = end - 2
        while slash >= 0 and line[slash] == '\\':
            slash -= 1
        if (end - 2 - slash) % 2:
            break
        end -= 1
    return line[:end]


def _parse(rules):
    parsed = []
    # splitlines() would incorrectly split literal formfeeds and vertical tabs.
    for line in rules.split('\n'):
        if line.endswith('\r'):
            line = line[:-1]
        if line.startswith('#'):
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
        basename_only = '/' not in line
        if line.startswith('/'):
            line = line[1:]
        if line:
            parsed.append((negative, directory_only, basename_only, _compile(line)))
    return parsed


def ignored(paths, rules) -> list[str]:
    """Return ignored entries, preserving order, spelling and duplicates.

    Paths are normalized relative ASCII POSIX paths; trailing '/' marks a
    directory. Ancestors are directories even when absent from the manifest.
    Only the supplied root rules apply, with the last matching rule winning.
    """
    return ignored_nested(paths, {'': rules})


def ignored_nested(paths, rule_files, tracked=()) -> list[str]:
    """Return ignored entries under the supplied hierarchy of rule files.

    rule_files maps directories (root is '') to their .gitignore text. Only
    strict ancestors' files apply, deepest first, with the last matching rule
    in each file winning. An excluded directory blocks traversal into its
    contents. Exact tracked file paths are always included, even inside an
    excluded directory; they do not change the classification of other paths.
    Inputs are only read, and all matching is performed in memory.
    """
    parsed_files = {directory: _parse(text) for directory, text in rule_files.items()}
    tracked_files = set(tracked)
    cache = {}

    def directly_ignored(path, directory, active):
        basename = path.rsplit('/', 1)[-1]
        for offset, parsed in reversed(active):
            relative = path[offset:]
            for negative, directory_only, basename_only, tokens in reversed(parsed):
                if directory_only and not directory:
                    continue
                if _matches(tokens, basename if basename_only else relative):
                    return not negative
        return False

    result = []
    for original in paths:
        directory = original.endswith('/')
        path = original[:-1] if directory else original
        if not directory and path in tracked_files:
            continue
        components = path.split('/')
        parent_ignored = False
        prefix = ''
        active = []
        for i, component in enumerate(components):
            # The parent's file governs this node. Its own file can only
            # become active on the next step, after this directory is included.
            if prefix in parsed_files:
                offset = len(prefix) + 1 if prefix else 0
                active.append((offset, parsed_files[prefix]))
            prefix = prefix + '/' + component if prefix else component
            is_directory = i < len(components) - 1 or directory
            key = (prefix, is_directory)
            if key not in cache:
                cache[key] = parent_ignored or directly_ignored(prefix, is_directory, active)
            parent_ignored = cache[key]
            if parent_ignored:
                break
        if parent_ignored:
            result.append(original)
    return result
