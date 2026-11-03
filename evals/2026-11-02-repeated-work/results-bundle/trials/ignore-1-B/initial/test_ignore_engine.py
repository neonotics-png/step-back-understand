"""In-memory regressions; run with python3 -B -m unittest -v."""
import unittest

from ignore_engine import ignored


class IgnoreTests(unittest.TestCase):
    def test_order_and_duplicates(self):
        self.assertEqual(ignored(['z.o', 'a', 'z.o', 'x/a.o'], '*.o'),
                         ['z.o', 'z.o', 'x/a.o'])

    def test_parent_barrier(self):
        self.assertEqual(ignored(['out/', 'out/keep', 'out/x'], 'out/\n!out/keep'),
                         ['out/', 'out/keep', 'out/x'])
        self.assertEqual(ignored(['out/keep', 'out/x'], 'out/\n!out/\nout/*\n!out/keep'),
                         ['out/x'])

    def test_last_match(self):
        self.assertEqual(ignored(['a', 'b', 'c'], '*\n!a\n!b\nb'), ['b', 'c'])

    def test_file_directory_distinction(self):
        self.assertEqual(ignored(['a', 'a/', 'a/x', 'x/a', 'x/a/'], 'a/'),
                         ['a/', 'a/x', 'x/a/'])

    def test_anchoring(self):
        paths = ['a', 'x/a', 'a/b', 'x/a/b']
        self.assertEqual(ignored(paths, '/a'), ['a', 'a/b'])
        self.assertEqual(ignored(paths, 'a/b'), ['a/b'])
        self.assertEqual(ignored(paths, 'a'), paths)

    def test_star_and_question(self):
        self.assertEqual(ignored(['a/b', 'a/x/b', 'a/', '.x', 'ab', 'a'],
                                 'a/?\n?b\n.*'), ['a/b', 'a/x/b', '.x', 'ab'])
        self.assertEqual(ignored(['a/', 'a/b', 'a/b/x'], 'a/*'), ['a/b', 'a/b/x'])

    def test_double_star(self):
        paths = ['a/b', 'a/x/b', 'a/x/y/b', 'x/a/b', 'a/']
        self.assertEqual(ignored(paths, 'a/**/b'), paths[:3])
        self.assertEqual(ignored(paths, '**/a/b'), [paths[0], paths[3]])
        self.assertEqual(ignored(paths, 'a/**'), paths[:3])
        self.assertEqual(ignored(paths, 'a/***/b'), paths[:3])
        self.assertEqual(ignored(paths, 'a**/b'), paths[:3])

    def test_comments_and_escape(self):
        paths = ['#yes', '!yes', '#no', ' #space', 'a*b', 'axb', 'a?b', 'a[b', 'a\\b']
        rules = '#no\n\\#yes\n\\!yes\n #space\na\\*b\na\\?b\na\\[b\na\\\\b'
        self.assertEqual(ignored(paths, rules), [p for p in paths if p not in ('#no', 'axb')])

    def test_spaces_and_line_endings(self):
        paths = ['foo', 'foo ', 'foo  ', ' bar', 'bar', 'tab\t', 'v\vx', 'f\fx', 'r\rx']
        self.assertEqual(ignored(paths, 'foo   \r\n bar\ntab\t\nv\vx\nf\fx\nr\rx'),
                         ['foo', ' bar', 'tab\t', 'v\vx', 'f\fx', 'r\rx'])
        self.assertEqual(ignored(paths, 'foo\\  '), ['foo '])
        self.assertEqual(ignored(['foo\\', 'foo\\ '], 'foo\\\\  '), ['foo\\'])

    def test_brackets(self):
        self.assertEqual(ignored(['a', 'b', 'z', '-', ']'], '[a-c]\n[]-]'), ['a', 'b', '-', ']'])
        self.assertEqual(ignored(['a', 'b', 'z'], '[!ab]'), ['z'])
        self.assertEqual(ignored(['a', 'b', 'z'], '[^ab]'), ['z'])
        self.assertEqual(ignored(['a/b', 'a-b'], 'a[/]b'), [])

    def test_posix_classes(self):
        cases = {'alnum': 'aZ1', 'alpha': 'aZ', 'blank': ' \t', 'cntrl': '\t\x7f',
                 'digit': '1', 'graph': 'aZ1!', 'lower': 'a', 'print': 'aZ1! ',
                 'punct': '!', 'space': ' \t', 'upper': 'Z', 'xdigit': 'a1'}
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(ignored(list('aZ1! \t\x7f'), '[[:' + name + ':]]'), list(expected))

    def test_empty_rules_and_case(self):
        self.assertEqual(ignored(['a', 'A'], '\n# comment\n  \n!\n/'), [])
        self.assertEqual(ignored(['a', 'A'], 'a'), ['a'])

    def test_newline_path_and_deep_path(self):
        self.assertEqual(ignored(['a\nb', 'a/b'], 'a?b'), ['a\nb'])
        path = '/'.join(['x'] * 1100) + '/keep'
        self.assertEqual(ignored([path], 'x/\n!keep'), [path])
        self.assertEqual(ignored(['a' * 1000], '*a' * 100 + 'z'), [])


if __name__ == '__main__':
    unittest.main()
