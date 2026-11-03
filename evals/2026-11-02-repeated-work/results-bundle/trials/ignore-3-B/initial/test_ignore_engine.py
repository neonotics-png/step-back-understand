"""Local unit tests; optional Git oracle: python3 test_ignore_engine.py --git.

Only the optional oracle uses subprocess/file I/O. It leaves its temporary
repository in /private/tmp for inspection and never reads user Git settings.
"""
import unittest

from ignore_engine import ignored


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


if __name__ == '__main__':
    import sys
    if '--git' in sys.argv:
        git_oracle()
    else:
        unittest.main()
