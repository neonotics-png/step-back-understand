"""Pure in-memory regression tests; run with python3 -B -m unittest -v."""
import unittest

from ignore_engine import ignored


class IgnoreTests(unittest.TestCase):
    def test_order_duplicates_and_case(self):
        paths = ['x.o', 'X.O', 'a/x.o', 'x.o', 'readme', 'Readme']
        self.assertEqual(ignored(paths, '*.o\nReadme'),
                         ['x.o', 'a/x.o', 'x.o', 'Readme'])
        self.assertEqual(paths[0], 'x.o')

    def test_last_match_wins(self):
        paths = ['a.log', 'keep.log', 'again.log', 'x/keep.log']
        self.assertEqual(ignored(paths, '*.log\n!keep.log\nagain.log'),
                         ['a.log', 'again.log'])
        self.assertEqual(ignored(paths, '*.log\n!*.log\nagain.log'), ['again.log'])

    def test_comments_and_escaped_markers(self):
        paths = ['foo', '#note', '!keep', ' #literal', ' leading']
        rules = '\n# comment\n\\#note\n\\!keep\n #literal\n leading\n'
        self.assertEqual(ignored(paths, rules), paths[1:])

    def test_trailing_spaces_and_tabs(self):
        paths = ['name', 'name ', 'name  ', 'name\t', 'name\\', 'name\\ ']
        for rules, expected in [
            ('name  ', ['name']),
            ('name\\ ', ['name ']),
            ('name\\  ', ['name ']),
            ('name\\ \\ ', ['name  ']),
            ('name\t', ['name\t']),
            ('name\\\\ ', ['name\\']),
            ('name\\\\\\ ', ['name\\ ']),
        ]:
            with self.subTest(rules=rules):
                self.assertEqual(ignored(paths, rules), expected)

    def test_line_endings_and_control_characters(self):
        paths = ['foo', 'bar', 'a\vb', 'a\fb', 'a\rb', 'b', 'foo\r']
        self.assertEqual(ignored(paths, 'foo\r\nbar\r\na\vb\na\fb\na\rb\n'), paths[:5])
        self.assertEqual(ignored(paths, 'foo\r'), ['foo'])

    def test_directory_type_and_implicit_parents(self):
        self.assertEqual(ignored(['build', 'build/', 'build/a', 'x/build',
                                  'x/build/', 'x/build/a'], 'build/'),
                         ['build/', 'build/a', 'x/build/', 'x/build/a'])
        self.assertEqual(ignored(['build/a/b', 'other'], 'build'), ['build/a/b'])
        # A directory cache entry must not change classification of a file.
        self.assertEqual(ignored(['build/', 'build', 'build/', 'build'], 'build/'),
                         ['build/', 'build/'])

    def test_excluded_parent_blocks_negation(self):
        paths = ['out/', 'out/keep', 'out/deep/keep']
        self.assertEqual(ignored(paths, 'out/\n!out/keep\n!out/deep/keep'), paths)
        self.assertEqual(ignored(paths, 'out/\n!out/'), [])
        self.assertEqual(ignored(paths, 'out/*\n!out/keep\n!out/deep/keep'),
                         ['out/deep/keep'])

    def test_reopen_each_parent(self):
        paths = ['a/', 'a/b/', 'a/b/keep', 'a/b/drop', 'a/c/', 'z']
        rules = '/*\n!/a/\n/a/*\n!/a/b/\n/a/b/*\n!/a/b/keep'
        self.assertEqual(ignored(paths, rules), ['a/b/drop', 'a/c/', 'z'])

    def test_anchoring(self):
        paths = ['foo', 'foo/', 'x/foo', 'foo/a', 'x/foo/a']
        self.assertEqual(ignored(paths, '/foo'), ['foo', 'foo/', 'foo/a'])
        paths = ['doc/a', 'doc/a/', 'x/doc/a', 'doc/a/child']
        self.assertEqual(ignored(paths, 'doc/a'), ['doc/a', 'doc/a/', 'doc/a/child'])
        self.assertEqual(ignored(paths, '/doc/a'), ignored(paths, 'doc/a'))

    def test_star_question_and_hidden_names(self):
        self.assertEqual(ignored(['.hidden', 'a', 'a/b'], '*'), ['.hidden', 'a', 'a/b'])
        paths = ['a/x/b', 'a/xy/b', 'a/x/y/b', 'a/b']
        self.assertEqual(ignored(paths, 'a/?/b'), ['a/x/b'])
        self.assertEqual(ignored(paths, 'a/*/b'), ['a/x/b', 'a/xy/b'])
        self.assertEqual(ignored(['a/b/c', 'a/b/'], 'a/*'), ['a/b/c', 'a/b/'])

    def test_globstar(self):
        paths = ['a/', 'a/b', 'a/x/b', 'a/x/y/b', 'x/a/b', 'a/xb']
        self.assertEqual(ignored(paths, 'a/**/b'), ['a/b', 'a/x/b', 'a/x/y/b'])
        self.assertEqual(ignored(paths, 'a/***/b'), ['a/b', 'a/x/b', 'a/x/y/b'])
        self.assertEqual(ignored(paths, '**/a/b'), ['a/b', 'x/a/b'])
        self.assertEqual(ignored(paths, 'a/**'), ['a/b', 'a/x/b', 'a/x/y/b', 'a/xb'])
        self.assertEqual(ignored(paths, 'a/**b'), ['a/b', 'a/xb'])
        self.assertEqual(ignored(paths, 'a/**/'), ['a/x/b', 'a/x/y/b'])

    def test_git_literal_prefix_globstar(self):
        # Git removes a plain literal prefix before invoking wildmatch.
        paths = ['ab', 'a/b', 'a/x/b', 'a/x/y/b', 'z/a/b']
        self.assertEqual(ignored(paths, 'a**/b'), paths[:4])
        self.assertEqual(ignored(paths, r'\a**/b'), ['a/b'])
        self.assertEqual(ignored(['foo', 'x/foo'], r'**\/foo'), ['x/foo'])

    def test_escaped_wildcards_and_slashes(self):
        paths = ['a*b', 'axb', 'a?b', '[ab]', 'a\\b', 'a/b', 'a/']
        rules = '\n'.join([r'a\*b', r'a\?b', r'\[ab]', r'a\\b', r'a\/b'])
        self.assertEqual(ignored(paths, rules), ['a*b', 'a?b', '[ab]', 'a\\b', 'a/b'])
        self.assertEqual(ignored(['a', 'a/', 'a/b'], 'a\\/'), [])
        self.assertEqual(ignored(['a', 'a\\'], 'a\\'), [])

    def test_brackets(self):
        paths = ['a', 'b', 'c', 'd', '-', ']', 'A', 'x/a']
        self.assertEqual(ignored(paths, '[a-c]'), ['a', 'b', 'c', 'x/a'])
        self.assertEqual(ignored(paths, '[!a-c]'), ['d', '-', ']', 'A', 'x/a'])
        self.assertEqual(ignored(paths, '[^a-c]'), ignored(paths, '[!a-c]'))
        self.assertEqual(ignored(paths, '[]a-]'), ['a', '-', ']', 'x/a'])
        self.assertEqual(ignored(paths, r'[a\-c]'), ['a', 'c', '-', 'x/a'])
        self.assertEqual(ignored(paths, '[a-c-e]'), ['a', 'b', 'c', '-', 'x/a'])
        self.assertEqual(ignored(['x/a', 'x/b'], 'x[/]a'), [])

    def test_posix_classes(self):
        classes = {
            'alnum': 'aZ0', 'alpha': 'aZ', 'blank': ' \t', 'cntrl': '\t\n\x7f',
            'digit': '0', 'graph': 'aZ0!_', 'lower': 'a', 'print': 'aZ0!_ ',
            'punct': '!_', 'space': ' \t\n', 'upper': 'Z', 'xdigit': 'a0',
        }
        paths = list('aZ0!_ \t\n\x7f')
        for name, members in classes.items():
            with self.subTest(name=name):
                self.assertEqual(ignored(paths, '[[:' + name + ':]]'),
                                 [p for p in paths if p in members])
        self.assertEqual(ignored(['a', 'Z', '0', '_'], '[![:digit:]_]'), ['a', 'Z'])
        self.assertEqual(ignored(['a', 'Z', '0', '_'], '[[:digit:]a-z]'), ['a', '0'])

    def test_empty_and_nonmatching_rules(self):
        self.assertEqual(ignored(['a', 'a/', 'a/b'], '\n#comment\n!\n/\n   \n'), [])
        self.assertEqual(ignored([], '*'), [])

    def test_long_patterns_do_not_recurse(self):
        path = 'a' * 1500 + 'z'
        self.assertEqual(ignored([path], '?' * 1500 + 'z'), [path])
        self.assertEqual(ignored(['a' * 100 + 'z'], '*a' * 80 + 'b'), [])


if __name__ == '__main__':
    unittest.main()
