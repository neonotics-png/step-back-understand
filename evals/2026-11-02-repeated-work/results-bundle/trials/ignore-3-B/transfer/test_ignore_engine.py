"""Local unit tests; optional Git oracles:

    python3 test_ignore_engine.py --git
    python3 test_ignore_engine.py --git-nested

Only the optional oracle uses subprocess/file I/O. It leaves its temporary
repository in /private/tmp for inspection and never reads user Git settings.
"""
import unittest

from ignore_engine import ignored, ignored_nested


class IgnoreTests(unittest.TestCase):
    def test_order_duplicates_and_case(self):
        self.assertEqual(ignored(['b.o', 'a.c', 'b.o', 'B.O'], '*.o'), ['b.o', 'b.o'])

    def test_parents_and_reinclusion(self):
        paths = ['build/', 'build/a', 'build/keep', 'build/sub/keep']
        self.assertEqual(ignored(paths, 'build/\n!build/keep'), paths)
        self.assertEqual(ignored(paths, 'build/*\n!build/keep'),
                         ['build/a', 'build/sub/keep'])
        self.assertEqual(ignored(paths, 'build/\n!build/\n*.tmp'), [])
        self.assertEqual(ignored(['a/x', 'a/b/x'], '*\n!a/\n!x'), ['a/b/x'])

    def test_directory_types_and_anchors(self):
        paths = ['foo', 'foo/', 'a/foo', 'a/foo/', 'foo/x', 'a/foo/x']
        self.assertEqual(ignored(paths, 'foo/'),
                         ['foo/', 'a/foo/', 'foo/x', 'a/foo/x'])
        self.assertEqual(ignored(paths, '/foo/'), ['foo/', 'foo/x'])
        self.assertEqual(ignored(['a/b', 'x/a/b'], 'a/b'), ['a/b'])

    def test_whitespace_and_escapes(self):
        paths = ['#hash', '!bang', ' lead', 'tail', 'space ', 'two  ', 'tab\t',
                 'a\vb', 'a\fb', '*', '?', '[x]', 'back\\', 'unused']
        rules = ('#comment\n\\#hash\n\\!bang\n lead\ntail   \nspace\\ \n'
                 'two\\  \ntab\t\na\vb\na\fb\n\\*\n\\?\n\\[x]'
                 '\nback\\\\   \n\n!\n/\n')
        self.assertEqual(ignored(paths, rules),
                         [p for p in paths if p not in ('two  ', 'unused')])
        self.assertEqual(ignored(['x', 'x\r', 'y'], 'x\r\ny\r\n'), ['x', 'y'])
        self.assertEqual(ignored(['broken', 'broken\\'], 'broken\\'), [])

    def test_wildcards(self):
        self.assertEqual(ignored(['a/x', 'a/x/y', 'a/.x', 'b/x'], 'a/?'),
                         ['a/x', 'a/x/y'])
        self.assertEqual(ignored(['.x', 'a', 'A'], '[!A]'), ['a'])
        self.assertEqual(ignored(['a', 'b', '-', ']', 'z'], '[]a-c-]'),
                         ['a', 'b', '-', ']'])
        self.assertEqual(ignored(['a/x', 'a/y', 'a/z'], 'a/[x-y]'), ['a/x', 'a/y'])
        self.assertEqual(ignored(['a/x', 'a/b/x'], 'a/[!z]'), ['a/x', 'a/b/x'])

    def test_posix_classes(self):
        paths = ['a', 'Z', '3', '-', ' ', '\t', '\x01']
        self.assertEqual(ignored(paths, '[[:alnum:]]'), ['a', 'Z', '3'])
        self.assertEqual(ignored(paths, '[[:blank:]]'), [' ', '\t'])
        self.assertEqual(ignored(paths, '[[:cntrl:]]'), ['\t', '\x01'])
        self.assertEqual(ignored(paths, '[[:punct:]]'), ['-'])
        self.assertEqual(ignored(['\v', '\f', '\r', '\n', '\t', ' '],
                                 '[[:space:]]'), ['\r', '\n', '\t', ' '])
        self.assertEqual(ignored(paths, '[^[:alpha:]3]'), ['-', ' ', '\t', '\x01'])
        self.assertEqual(ignored(paths, '[[:lower:][:digit:]]'), ['a', '3'])

    def test_globstars(self):
        paths = ['a/b', 'a/x/b', 'a/x/y/b', 'x/a/b', 'a/', 'ab', 'axb']
        self.assertEqual(ignored(paths, 'a/**/b'), paths[:3])
        self.assertEqual(ignored(paths, '**/b'), paths[:4])
        self.assertEqual(ignored(paths, 'a/**'), paths[:3])
        self.assertEqual(ignored(paths, 'a***b'), ['ab', 'axb'])
        self.assertEqual(ignored(paths, 'a/***/b'), paths[:3])
        self.assertEqual(ignored(['a/b', 'a/x/b'], r'a/**\/b'), ['a/x/b'])

    def test_last_rule_and_implicit_parents(self):
        self.assertEqual(ignored(['x/a.txt', 'x/a.log'], '*.txt\n!a.txt\na.*'),
                         ['x/a.txt', 'x/a.log'])
        self.assertEqual(ignored(['a/b/c'], 'a\n!a/b\n!a/b/c'), ['a/b/c'])
        self.assertEqual(ignored(['a/b/c'], 'a\n!a\na/b\n!a/b\n!a/b/c'), [])

    def test_long_inputs_without_recursion(self):
        path = '/'.join(['a'] * 1100) + '/leaf'
        self.assertEqual(ignored([path], '**/leaf'), [path])
        self.assertEqual(ignored(['a' * 200 + 'b'], '*a' * 80 + 'c'), [])


class NestedIgnoreTests(unittest.TestCase):
    def test_original_api_and_empty_mapping(self):
        paths = ['a/', 'a/x.o', 'x.o', 'a/x.o', 'keep']
        rules = '*.o\n!a/x.o'
        self.assertEqual(ignored_nested(paths, {'': rules}), ignored(paths, rules))
        self.assertEqual(ignored_nested(paths, {}), [])

    def test_deepest_matching_file_wins(self):
        paths = ['src/a.log', 'src/keep.log', 'src/deep/a.log',
                 'src/deep/keep.log', 'docs/keep.log']
        rules = {'': '*.log\n!src/deep/keep.log',
                 'src': '!*.log\nkeep.log', 'src/deep': '*.log\n!keep.log'}
        self.assertEqual(ignored_nested(paths, rules),
                         ['src/keep.log', 'src/deep/a.log', 'docs/keep.log'])
        # An unrelated deeper pattern leaves the matching ancestor rule active.
        self.assertEqual(ignored_nested(['src/x.o'],
                                       {'': '*.o', 'src': '*.log'}), ['src/x.o'])

    def test_relative_anchors_and_siblings(self):
        paths = ['src/a.o', 'src/deep/a.o', 'src2/a.o', 'a.o',
                 'src/deep/x', 'src/other/deep/x', 'docs/deep/x']
        self.assertEqual(ignored_nested(paths, {'src': '/a.o\ndeep/x'}),
                         ['src/a.o', 'src/deep/x'])
        self.assertEqual(ignored_nested(paths, {'src': '**/a.o'}), paths[:2])

    def test_own_file_only_governs_contents(self):
        paths = ['src/', 'src/src', 'src/keep', 'src2/keep']
        self.assertEqual(ignored_nested(paths, {'src': '*\n!keep'}), ['src/src'])
        self.assertEqual(ignored_nested(paths, {'src': 'src/'}), [])

    def test_excluded_parent_blocks_nested_rules(self):
        paths = ['src/', 'src/keep', 'src/deep/', 'src/deep/keep']
        rules = {'': 'src/', 'src': '!*', 'src/deep': '!*'}
        self.assertEqual(ignored_nested(paths, rules), paths)
        rules[''] = 'src/\n!src/'
        self.assertEqual(ignored_nested(paths, rules), [])
        rules['src'] = 'deep/'
        self.assertEqual(ignored_nested(paths, rules), paths[2:])

    def test_implicit_ancestors_and_directory_reinclusion(self):
        paths = ['src/build/keep', 'src/build/drop', 'src/other/file']
        rules = {'': 'src/*\n!src/build/', 'src/build': '*\n!keep',
                 'src/other': '!*'}
        self.assertEqual(ignored_nested(paths, rules), paths[1:])

    def test_tracked_files_are_exact_exceptions(self):
        paths = ['hidden/', 'hidden/keep', 'hidden/drop', 'hidden/keep',
                 'hidden/deep/keep', 'hidden/keep/', 'HIDDEN/keep']
        rules = {'': '*', 'hidden': '!*'}
        tracked = ['hidden/keep', 'hidden/deep/keep']
        self.assertEqual(ignored_nested(paths, rules, tracked),
                         ['hidden/', 'hidden/drop', 'hidden/keep/', 'HIDDEN/keep'])
        # A tracked entry must not seed a cache that includes its untracked peers.
        self.assertEqual(ignored_nested(['a/keep', 'a/drop'], {'': 'a/'}, ['a/keep']),
                         ['a/drop'])

    def test_input_preservation_order_and_duplicates(self):
        from types import MappingProxyType
        paths = ('src/a', 'other/a', 'src/a', 'src/keep', 'src/a')
        rules = {'src': '*'}
        tracked = ('src/keep',)
        self.assertEqual(ignored_nested(paths, MappingProxyType(rules), tracked),
                         ['src/a', 'src/a', 'src/a'])
        self.assertEqual(rules, {'src': '*'})
        self.assertEqual(paths, ('src/a', 'other/a', 'src/a', 'src/keep', 'src/a'))
        self.assertEqual(tracked, ('src/keep',))

    def test_deep_hierarchy_without_recursion(self):
        parent = '/'.join(['a'] * 1100)
        self.assertEqual(ignored_nested([parent + '/leaf'], {parent: '/leaf'}),
                         [parent + '/leaf'])


def git_oracle():
    import itertools
    import random
    import subprocess
    import tempfile
    from pathlib import Path

    repo = Path(tempfile.mkdtemp(prefix='ignore-engine-tests-', dir='/private/tmp'))
    env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C',
           'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
           'GIT_CONFIG_SYSTEM': '/dev/null'}
    def git(*args, data=None):
        result = subprocess.run(['git', '-C', str(repo), '-c',
                                 'core.excludesFile=/dev/null', '-c', 'core.ignorecase=false', *args],
                                input=data, capture_output=True, env=env)
        if result.returncode not in (0, 1):
            raise AssertionError(result.stderr.decode())
        return result
    git('init', '-q', '--template=')
    dirs = ['a', 'b', 'foo', 'a/b', 'a/x', 'a/x/b', 'foo/sub', 'x/a', 'x/a/b']
    names = ['f', 'b.txt', 'x.o', 'keep', '.hidden', '#hash', '!bang', ' space',
             'space ', 'tab\t', 'a\vb', 'a\fb', 'line\nbreak', '*', '?', '[x]', 'back\\', 'Z', '3', '-', ']']
    files = names + [d + '/' + n for d, n in itertools.product(dirs, names)]
    paths = [d + '/' for d in dirs] + files
    for directory in dirs:
        (repo / directory).mkdir(parents=True, exist_ok=True)
    # Existing directories give Git type information; files need not exist.
    query = ('\0'.join(p.rstrip('/') for p in paths) + '\0').encode()
    patterns = ['*', '/*', '**', '**/*', 'a/', '/a/', 'a/*', 'a/**', 'a/**/f',
                '**/f', 'a/***/f', 'a/**/**/f', 'a**f', 'a/*/f', r'a/**\/f',
                '*.o', '!*.o', '!a/', '!a/b/', '!keep', '!a/keep', 'foo/',
                'foo/*', '!foo/sub/', '!foo/sub/keep', 'b.txt', '?', '[!a-z]',
                '[]a-z-]', '[^[:alpha:]]', '[[:digit:]]', '[[:space:]]',
                '[[:punct:]]', '[[:cntrl:]]', '[[:graph:]]', '[[:print:]]',
                '[[:blank:]]', '[[:xdigit:]]', '[[:upper:][:lower:]]',
                r'\#hash', r'\!bang', '#comment', ' space', 'space\\ ',
                'space  ', 'tab\t', 'a\vb', r'\*', r'\?', r'\[x]', r'back\\',
                '!', '/', '', 'a\\/', 'a\\', '[a-c-e]', '[\\]a]', '[a/b]',
                'f\r\n!a/f\r\n', 'f\r', 'f\\ \t', r'back\\  ',
                'space\\  ', 'a\fb', '*[[:space:]]*', '[z-a]', '[a-]',
                'a/**b/f', '**/a/**/f', '/**/f', 'a/**/b/**/f']
    rng = random.Random(20261102)
    cases = patterns + ['\n'.join(rng.choices(patterns, k=rng.randrange(2, 10)))
                        for _ in range(180)]
    for rules in cases:
        (repo / '.gitignore').write_bytes(rules.encode())
        result = git('check-ignore', '--no-index', '-z', '--stdin', data=query)
        hits = set(result.stdout.decode().split('\0')[:-1])
        expected = [p for p in paths if p.rstrip('/') in hits]
        actual = ignored(paths, rules)
        if actual != expected:
            raise AssertionError((rules, 'extra', sorted(set(actual) - set(expected)),
                                  'missing', sorted(set(expected) - set(actual)), repo))
    print(f'Git oracle: {len(cases)} rule sets, {len(paths)} paths each; matched.')
    print(f'Validation repository retained: {repo}')


def git_nested_oracle():
    import itertools
    import random
    import subprocess
    import tempfile
    from pathlib import Path

    repo = Path(tempfile.mkdtemp(prefix='ignore-nested-tests-', dir='/private/tmp'))
    env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C',
           'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
           'GIT_CONFIG_SYSTEM': '/dev/null'}

    def git(*args, data=None):
        result = subprocess.run(['git', '-C', str(repo), '-c',
                                 'core.excludesFile=/dev/null', '-c',
                                 'core.ignorecase=false', *args], input=data,
                                capture_output=True, env=env)
        if result.returncode not in (0, 1):
            raise AssertionError(result.stderr.decode())
        return result

    git('init', '-q', '--template=')
    dirs = ['src', 'src/deep', 'src/deep/more', 'src/build', 'src2',
            'docs', 'docs/deep', 'blocked', 'blocked/sub', 'vendor']
    names = ['keep.log', 'drop.log', 'file.txt', 'a.o', 'tracked.log',
             'x', 'a b', '!bang', 'Z', '1']
    files = names + [d + '/' + n for d, n in itertools.product(dirs, names)]
    paths = [d + '/' for d in dirs] + files + ['src/drop.log', 'src/drop.log']
    for directory in dirs:
        (repo / directory).mkdir(parents=True, exist_ok=True)
    tracked = ['src/tracked.log', 'src/deep/tracked.log', 'blocked/tracked.log']
    for path in tracked:
        (repo / path).write_text('tracked fixture\n')
    git('add', '-f', '--', *tracked)
    patterns = ['*', '/*', '**', '*.log', '!keep.log', '!*.log', '/drop.log',
                '!/*.log', 'deep/', '!deep/', '**/x', 'build/*', '!build/',
                '/src/', '!src/', '/blocked/', 'blocked/*', '!blocked/',
                '*.o', '[[:upper:]]', '[[:digit:]]', r'\!bang', 'a\\ b',
                'deep/**/file.txt', '!deep/more/', '#comment', '', '!x']
    cases = [
        {'': '*.log', 'src': '!*.log', 'src/deep': 'drop.log'},
        {'': 'blocked/', 'blocked': '!*', 'blocked/sub': '!*'},
        {'src': '/drop.log', 'src/deep': '*\n!keep.log'},
        {'': 'src/*\n!src/deep/', 'src/deep': 'more/\n!more/'},
        {'src': 'src/\n/deep/x', 'docs': '**/file.txt'},
    ]
    rng = random.Random(20261103)
    for _ in range(100):
        cases.append({d: '\n'.join(rng.choices(patterns, k=rng.randrange(1, 6)))
                      for d in [''] + dirs if rng.random() < 0.65})

    for rule_files in cases:
        # Empty files stand in for absent rules; no fixture files are deleted.
        for directory in [''] + dirs:
            (repo / directory / '.gitignore').write_bytes(
                rule_files.get(directory, '').encode())
        query = ('\0'.join(p.rstrip('/') for p in paths) + '\0').encode()
        result = git('check-ignore', '--no-index', '-z', '--stdin', data=query)
        hits = set(result.stdout.decode().split('\0')[:-1])
        expected = [p for p in paths if p.rstrip('/') in hits]
        actual = ignored_nested(paths, rule_files)
        if actual != expected:
            raise AssertionError((rule_files, 'extra', set(actual) - set(expected),
                                  'missing', set(expected) - set(actual), repo))
        # Compare file queries to Git's real index for tracked-file behavior.
        query = ('\0'.join(files) + '\0').encode()
        result = git('check-ignore', '-z', '--stdin', data=query)
        hits = set(result.stdout.decode().split('\0')[:-1])
        expected = [p for p in files if p in hits]
        actual = ignored_nested(files, rule_files, tracked)
        if actual != expected:
            raise AssertionError((rule_files, 'tracked', 'extra', set(actual) - set(expected),
                                  'missing', set(expected) - set(actual), repo))
    print(f'Nested Git oracle: {len(cases)} hierarchies, {len(paths)} path queries '
          f'and {len(files)} indexed-file queries each; matched.')
    print(f'Validation repository retained: {repo}')


if __name__ == '__main__':
    import sys
    if '--git-nested' in sys.argv:
        git_nested_oracle()
    elif '--git' in sys.argv:
        git_oracle()
    else:
        unittest.main()
