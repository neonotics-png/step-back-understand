"""Pure in-memory regression tests. Run: python3 -B -m unittest -v."""
import unittest

from ignore_engine import ignored


class IgnoreTests(unittest.TestCase):
    def test_order_duplicates_and_case(self):
        paths = ['a.log', 'A.LOG', 'a.log', 'x/a.log', 'keep']
        self.assertEqual(ignored(paths, '*.log'), ['a.log', 'a.log', 'x/a.log'])
        self.assertEqual(paths, ['a.log', 'A.LOG', 'a.log', 'x/a.log', 'keep'])

    def test_comments_blank_and_literal_markers(self):
        paths = ['#comment', '#literal', '!literal', ' #leading', 'plain']
        self.assertEqual(ignored(paths, '#comment\n\n  \n\\#literal\n\\!literal\n #leading\n!'),
                         ['#literal', '!literal', ' #leading'])

    def test_spaces_escapes_and_crlf(self):
        paths = ['foo', 'foo ', 'foo  ', ' foo', 'foo\t', 'foo\\']
        self.assertEqual(ignored(paths, 'foo  \r\n foo\r\nfoo\t\r\n'),
                         ['foo', ' foo', 'foo\t'])
        self.assertEqual(ignored(paths, 'foo\\  '), ['foo '])
        self.assertEqual(ignored(paths, 'foo\\\\ '), ['foo\\'])
        self.assertEqual(ignored(['a\vb', 'a\fb', 'a\rb'], 'a\vb\na\fb\na\rb'),
                         ['a\vb', 'a\fb', 'a\rb'])

    def test_literal_wildcards(self):
        paths = ['*', '?', '[x]', 'abc', 'a\\b', 'a/b']
        self.assertEqual(ignored(paths, '\\*\n\\?\n\\[x]'), ['*', '?', '[x]'])
        self.assertEqual(ignored(paths, 'a\\\\b'), ['a\\b'])
        self.assertEqual(ignored(['a\\'], 'a\\'), [])

    def test_basename_and_anchor(self):
        paths = ['foo', 'x/foo', 'foo/a', 'x/foo/a', 'xfoo']
        self.assertEqual(ignored(paths, 'foo'), paths[:-1])
        self.assertEqual(ignored(paths, '/foo'), ['foo', 'foo/a'])
        paths = ['a/b', 'x/a/b', 'a/b/c']
        self.assertEqual(ignored(paths, 'a/b'), ['a/b', 'a/b/c'])
        self.assertEqual(ignored(paths, '/a/b'), ['a/b', 'a/b/c'])

    def test_directory_types(self):
        self.assertEqual(ignored(['foo', 'foo/', 'x/foo', 'x/foo/', 'foo/a'], 'foo/'),
                         ['foo/', 'x/foo/', 'foo/a'])
        self.assertEqual(ignored(['foo', 'foo/', 'x/foo/'], '/foo/'), ['foo/'])

    def test_last_match_and_implicit_ancestors(self):
        paths = ['a.log', 'keep.log', 'x/keep.log', 'x/a.log']
        self.assertEqual(ignored(paths, '*.log\n!keep.log\n/x/keep.log'),
                         ['a.log', 'x/keep.log', 'x/a.log'])
        self.assertEqual(ignored(['build/keep'], 'build/\n!build/keep'), ['build/keep'])
        self.assertEqual(ignored(['build/keep'], 'build/\n!build/\n!build/keep'), [])

    def test_reinclude_children_only_after_parent(self):
        paths = ['foo/', 'foo/keep', 'foo/drop', 'foo/sub/keep']
        self.assertEqual(ignored(paths, 'foo/*\n!foo/keep\n!foo/sub/keep'),
                         ['foo/drop', 'foo/sub/keep'])
        self.assertEqual(ignored(paths, 'foo/*\n!foo/sub/\n!foo/keep'), ['foo/drop'])

    def test_documented_selective_tree(self):
        paths = ['foo/', 'foo/bar/', 'foo/bar/a', 'foo/other', 'else/', 'else/a']
        rules = '/*\n!/foo\n/foo/*\n!/foo/bar'
        self.assertEqual(ignored(paths, rules), ['foo/other', 'else/', 'else/a'])

    def test_stars_question_and_dot(self):
        paths = ['a/x', 'a/xy', 'a/.x', 'a/sub/x', 'b/x']
        self.assertEqual(ignored(paths, 'a/?'), ['a/x'])
        self.assertEqual(ignored(paths, 'a/*'), paths[:-1])
        self.assertEqual(ignored(['.hidden', 'x/.hidden'], '*'), ['.hidden', 'x/.hidden'])
        self.assertEqual(ignored(['a/x/b', 'a/x/y/b'], 'a/*/b'), ['a/x/b'])

    def test_recursive_stars(self):
        paths = ['b', 'a/b', 'a/x/b', 'a/x/y/b', 'a/b/c', 'x/a/b']
        self.assertEqual(ignored(paths, '**/b'), paths)
        self.assertEqual(ignored(paths, 'a/**/b'), paths[1:5])
        self.assertEqual(ignored(paths, 'a/***/b'), paths[1:5])
        self.assertEqual(ignored(['a/', 'a/x', 'a/x/y'], 'a/**'), ['a/x', 'a/x/y'])
        self.assertEqual(ignored(['ab', 'a/x/b', 'a/x/y/b'], 'a**/b'),
                         ['ab', 'a/x/b', 'a/x/y/b'])
        self.assertEqual(ignored(['ab', 'a/x/b'], 'a**b'), ['ab'])
        self.assertEqual(ignored(['b', 'a/b'], '**\\/b'), ['a/b'])

    def test_brackets_ranges_and_negation(self):
        paths = ['a', 'b', 'c', 'd', 'A', ']', '-', 'x/a']
        self.assertEqual(ignored(paths, '[a-c]'), ['a', 'b', 'c', 'x/a'])
        self.assertEqual(ignored(paths, '[!a-c]'), ['d', 'A', ']', '-', 'x/a'])
        self.assertEqual(ignored(paths, '[^a-c]'), ['d', 'A', ']', '-', 'x/a'])
        self.assertEqual(ignored(paths, '[]a-]'), ['a', ']', '-', 'x/a'])
        self.assertEqual(ignored(paths, '[a-c-e]'), ['a', 'b', 'c', '-', 'x/a'])
        self.assertEqual(ignored([']'], '[\\]]'), [']'])
        self.assertEqual(ignored(['a/x/b'], 'a[/x]b'), [])

    def test_posix_classes(self):
        cases = {
            'alnum': ('aQ7', '- \t'), 'alpha': ('aQ', '7- '),
            'blank': (' \t', '\n\v'), 'cntrl': ('\t\v\x7f', 'a '),
            'digit': ('07', 'aQ'), 'graph': ('a7!:', ' \t'),
            'lower': ('az', 'AZ7'), 'print': ('a !:', '\t\x7f'),
            'punct': ('!?_:', 'a7 '), 'space': (' \t\n\r', '\v\fQ'),
            'upper': ('AZ', 'az7'), 'xdigit': ('aF09', 'gG'),
        }
        for name, (yes, no) in cases.items():
            with self.subTest(name=name):
                paths = ['p' + c for c in yes + no]
                self.assertEqual(ignored(paths, 'p[[:' + name + ':]]'),
                                 ['p' + c for c in yes])
        self.assertEqual(ignored(['a', '7', '_'], '[![:alpha:]_]'), ['7'])

    def test_deep_paths_and_long_wildcards(self):
        path = '/'.join(['d'] * 1100 + ['leaf'])
        self.assertEqual(ignored([path], 'leaf'), [path])
        self.assertEqual(ignored(['a' * 200 + 'c'], '*a' * 100 + 'b'), [])


if __name__ == '__main__':
    unittest.main()
