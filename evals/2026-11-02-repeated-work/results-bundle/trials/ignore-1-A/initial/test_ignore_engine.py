"""Run with python3 -m unittest -v test_ignore_engine (no Git required)."""
import unittest

from ignore_engine import ignored


class IgnoreTests(unittest.TestCase):
    def test_order_duplicates_and_case(self):
        paths = ['z.tmp', 'a', 'A.TMP', 'd/x.tmp', 'z.tmp']
        self.assertEqual(ignored(paths, '*.tmp'), ['z.tmp', 'd/x.tmp', 'z.tmp'])
        self.assertEqual(ignored(paths, ''), [])

    def test_comments_escaping_and_spaces(self):
        paths = ['#x', '!x', ' leading', 'leading', 'tail', 'tail ',
                 'two  ', 'tab\t', 'star*', 'question?', 'back\\', 'comment']
        rules = '#comment\n\\#x\n\\!x\n leading\ntail   \ntwo\\ \\ \ntab\t\nstar\\*\nquestion\\?\nback\\\\\n'
        self.assertEqual(ignored(paths, rules),
                         ['#x', '!x', ' leading', 'tail', 'two  ', 'tab\t',
                          'star*', 'question?', 'back\\'])
        self.assertEqual(ignored(['a', 'a ', 'a\\', 'a\\ '], 'a\\  \n'), ['a '])
        self.assertEqual(ignored(['a', 'a ', 'a\\', 'a\\ '], 'a\\\\  \n'), ['a\\'])

    def test_line_endings_and_control_characters(self):
        self.assertEqual(ignored(['a', 'b', 'c\vd', 'e\ff'],
                                 'a\r\nb\r\nc\vd\ne\ff'), ['a', 'b', 'c\vd', 'e\ff'])

    def test_directory_types_and_implicit_parents(self):
        paths = ['build', 'build/', 'build/x', 'x/build', 'x/build/', 'x/build/y']
        self.assertEqual(ignored(paths, 'build/'),
                         ['build/', 'build/x', 'x/build/', 'x/build/y'])
        self.assertEqual(ignored(paths, '/build/'), ['build/', 'build/x'])

    def test_last_match_and_excluded_ancestors(self):
        paths = ['cache/', 'cache/keep', 'cache/drop', 'keep']
        self.assertEqual(ignored(paths, 'cache/\n!cache/keep'), paths[:3])
        self.assertEqual(ignored(paths, 'cache/*\n!cache/keep'), ['cache/drop'])
        self.assertEqual(ignored(paths, 'cache/\n!cache/\ncache/*\n!cache/keep'), ['cache/drop'])
        self.assertEqual(ignored(['a', 'b'], '*\n!a\na\n!b'), ['a'])

    def test_documented_subtree_exception(self):
        paths = ['foo/', 'foo/bar/', 'foo/bar/a', 'foo/baz/a', 'other/a']
        self.assertEqual(ignored(paths, '/*\n!/foo\n/foo/*\n!/foo/bar'),
                         ['foo/baz/a', 'other/a'])

    def test_anchoring(self):
        paths = ['a.log', 'x/a.log', 'doc/frotz', 'x/doc/frotz', 'frotz']
        self.assertEqual(ignored(paths, '/a.log\ndoc/frotz'), ['a.log', 'doc/frotz'])
        self.assertEqual(ignored(paths, 'frotz'), paths[2:])

    def test_single_wildcards_and_dotfiles(self):
        paths = ['a/x', 'a/xy', 'a/.hidden', 'a/x/y', '.root']
        self.assertEqual(ignored(paths, 'a/?'), ['a/x', 'a/x/y'])
        self.assertEqual(ignored(paths, '*'), paths)
        self.assertEqual(ignored(['a/x/y', 'a/xy'], 'a/*y'), ['a/xy'])

    def test_globstar(self):
        paths = ['b', 'a/b', 'a/x/b', 'a/x/y/b', 'a/xb', 'x/a/b', 'a/']
        self.assertEqual(ignored(paths, 'a/**/b'), ['a/b', 'a/x/b', 'a/x/y/b'])
        self.assertEqual(ignored(paths, '**/b'), paths[:4] + ['x/a/b'])
        self.assertEqual(ignored(paths, 'a/**'), paths[1:5])
        self.assertEqual(ignored(paths, 'a/***/b'), paths[1:4])
        self.assertEqual(ignored(['ab/x', 'axxb/x', 'a/x/b/x'], 'a**b/x'),
                         ['ab/x', 'axxb/x'])
        self.assertEqual(ignored(['b', 'a/b'], '**\\/b'), ['a/b'])

    def test_bracket_expressions(self):
        paths = ['a', 'b', 'c', '-', ']', '?', '5', 'A', 'x/a']
        self.assertEqual(ignored(paths, '[a-b]'), ['a', 'b', 'x/a'])
        self.assertEqual(ignored(paths, '[]?]'), [']', '?'])
        self.assertEqual(ignored(paths, '[a\\-c]'), ['a', 'c', '-', 'x/a'])
        self.assertEqual(ignored(['a/x', 'a/5', 'a/b/x'], 'a/[!0-9]'), ['a/x', 'a/b/x'])
        self.assertEqual(ignored(['a', 'b', '5'], '[^ab]'), ['5'])

    def test_posix_classes(self):
        samples = ['a', 'Z', '5', ' ', '\t', '\x7f', '!', 'f', 'G']
        expected = {
            'alnum': ['a', 'Z', '5', 'f', 'G'], 'alpha': ['a', 'Z', 'f', 'G'],
            'blank': [' ', '\t'], 'cntrl': ['\t', '\x7f'], 'digit': ['5'],
            'graph': ['a', 'Z', '5', '!', 'f', 'G'], 'lower': ['a', 'f'],
            'print': ['a', 'Z', '5', ' ', '!', 'f', 'G'], 'punct': ['!'],
            'space': [' ', '\t'], 'upper': ['Z', 'G'], 'xdigit': ['a', '5', 'f'],
        }
        for name, matches in expected.items():
            with self.subTest(name=name):
                self.assertEqual(ignored(samples, '[[:' + name + ':]]'), matches)
        self.assertEqual(ignored(['x5', 'x-', 'xA'], 'x[[:digit:]\\-]'), ['x5', 'x-'])
        self.assertEqual(ignored(['x\v', 'x\f', 'x\t', 'x\n', 'x\r'],
                                 'x[[:space:]]'), ['x\t', 'x\n', 'x\r'])

    def test_deep_paths_and_repeated_stars(self):
        deep = '/'.join(['d'] * 1100) + '/leaf'
        self.assertEqual(ignored([deep], 'd/\n!leaf'), [deep])
        self.assertEqual(ignored(['a' * 150 + 'z'], '*a' * 80 + 'b'), [])


if __name__ == '__main__':
    unittest.main()
