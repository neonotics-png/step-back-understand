import unittest

from ignore_engine import ignored


class IgnoreTests(unittest.TestCase):
    def test_order_duplicates_and_case(self):
        paths = ['b.tmp', 'a.TMP', 'a.tmp', 'b.tmp', 'keep']
        self.assertEqual(ignored(paths, '*.tmp'), ['b.tmp', 'a.tmp', 'b.tmp'])
        self.assertEqual(paths, ['b.tmp', 'a.TMP', 'a.tmp', 'b.tmp', 'keep'])
        self.assertEqual(ignored(paths, ''), [])

    def test_comments_and_escaped_prefixes(self):
        paths = ['comment', '#hash', '!bang', ' #literal', '#other']
        self.assertEqual(ignored(paths, '#comment\n\\#hash\n\\!bang\n #literal\n'), paths[1:4])

    def test_whitespace_and_line_endings(self):
        paths = ['name', 'name ', 'name  ', ' name', 'tab\t', 'form\ffeed', 'vert\vtab']
        rules = 'name  \r\n name\nname\\ \n\ntab\t\nform\ffeed\nvert\vtab'
        self.assertEqual(ignored(paths, rules), [p for p in paths if p != 'name  '])
        self.assertEqual(ignored(paths, ' \n  \n# blank'), [])
        self.assertEqual(ignored(['x\\', 'x '], 'x\\\\  '), ['x\\'])
        self.assertEqual(ignored(['x ', 'x  '], 'x\\  '), ['x '])

    def test_last_matching_rule_wins(self):
        paths = ['a.tmp', 'keep.tmp', 'other/a.tmp', 'other/keep.tmp']
        self.assertEqual(ignored(paths, '*.tmp\n!keep.tmp\na.tmp'), [paths[0], paths[2]])
        self.assertEqual(ignored(paths, '!*.tmp\n*.tmp'), paths)

    def test_directory_type_and_implicit_parents(self):
        paths = ['build', 'build/', 'build/x', 'other/build', 'other/build/', 'other/build/x']
        self.assertEqual(ignored(paths, 'build/'), [paths[i] for i in (1, 2, 4, 5)])
        self.assertEqual(ignored(paths, 'build'), paths)
        self.assertEqual(ignored(['a/b/c'], 'a/'), ['a/b/c'])

    def test_parent_exclusion_cannot_be_overridden_on_child(self):
        paths = ['out/', 'out/keep', 'out/other', 'out/nested/keep']
        self.assertEqual(ignored(paths, 'out/\n!out/keep'), paths)
        self.assertEqual(ignored(paths, 'out/\n!out/\nout/*\n!out/keep'), paths[2:])
        self.assertEqual(ignored(['a/b', 'a/', 'a/b'], 'a/\n!a/b'), ['a/b', 'a/', 'a/b'])

    def test_directory_reopening(self):
        paths = ['a/', 'a/b/', 'a/b/c', 'a/x', 'z']
        self.assertEqual(ignored(paths, '/*\n!/a\n/a/*\n!/a/b'), ['a/x', 'z'])

    def test_anchor_and_middle_slash(self):
        paths = ['x', 'a/x', 'a/b', 'z/a/b', 'a/b/child']
        self.assertEqual(ignored(paths, '/x'), ['x'])
        self.assertEqual(ignored(paths, 'a/b'), ['a/b', 'a/b/child'])
        self.assertEqual(ignored(paths, '/a/b'), ['a/b', 'a/b/child'])
        self.assertEqual(ignored(paths, 'x'), ['x', 'a/x'])

    def test_single_wildcards_do_not_cross_slashes(self):
        paths = ['a/b', 'a/.b', 'a/b/c', 'a/bb']
        # Reopen the intermediate directory to distinguish matching from inheritance.
        self.assertEqual(ignored(paths, 'a/?\n!a/b/'), ['a/b'])
        self.assertEqual(ignored(['a/b/c', 'a/bb/c'], 'a/*/c'), ['a/b/c', 'a/bb/c'])
        self.assertEqual(ignored(['.hidden', 'plain'], '*'), ['.hidden', 'plain'])

    def test_double_stars(self):
        paths = ['foo', 'x/foo', 'x/y/foo', 'a/b', 'a/x/b', 'a/x/y/b', 'a/', 'a/x']
        self.assertEqual(ignored(paths, '**/foo'), paths[:3])
        self.assertEqual(ignored(paths, 'a/**/b'), paths[3:6])
        self.assertEqual(ignored(paths, 'a/**'), paths[3:6] + ['a/x'])
        self.assertEqual(ignored(paths, 'a/***/b'), paths[3:6])
        self.assertEqual(ignored(['ab', 'ax/b', 'ax/y/b'], 'a**/b'), ['ab', 'ax/b', 'ax/y/b'])
        self.assertEqual(ignored(['a/xb', 'a/x/yb'], 'a/**b'), ['a/xb'])
        self.assertEqual(ignored(['a/b', 'a/x/b'], r'a/**\/b'), ['a/x/b'])

    def test_bracket_expressions(self):
        paths = ['a', 'b', 'z', 'A', '-', ']', '[', '?']
        self.assertEqual(ignored(paths, '[a-b]'), ['a', 'b'])
        self.assertEqual(ignored(paths, '[!a-b]'), paths[2:])
        self.assertEqual(ignored(paths, '[^a-b]'), paths[2:])
        self.assertEqual(ignored(paths, '[]a-]'), ['a', '-', ']'])
        self.assertEqual(ignored(paths, r'[a\-z]'), ['a', 'z', '-'])
        self.assertEqual(ignored(paths, '[a-b-c]'), ['a', 'b', '-'])
        self.assertEqual(ignored(['a/x', 'a/b/x'], 'a[[:punct:]]x'), [])

    def test_posix_classes(self):
        paths = [chr(i) for i in range(1, 128) if chr(i) not in '/.']
        predicates = {
            'alnum': lambda c: c.isalnum(),
            'alpha': lambda c: c.isalpha(),
            'blank': lambda c: c in ' \t',
            'cntrl': lambda c: ord(c) < 32 or ord(c) == 127,
            'digit': lambda c: c in '0123456789',
            'graph': lambda c: 33 <= ord(c) <= 126,
            'lower': lambda c: 'a' <= c <= 'z',
            'print': lambda c: 32 <= ord(c) <= 126,
            'punct': lambda c: 33 <= ord(c) <= 126 and not c.isalnum(),
            'space': lambda c: c in ' \t\n\r\v\f',
            'upper': lambda c: 'A' <= c <= 'Z',
            'xdigit': lambda c: c in '0123456789abcdefABCDEF',
        }
        for name, predicate in predicates.items():
            with self.subTest(name=name):
                self.assertEqual(ignored(paths, '[[:' + name + ':]]'), [c for c in paths if predicate(c)])
                self.assertEqual(ignored(paths, '[![:' + name + ':]]'), [c for c in paths if not predicate(c)])

    def test_escaped_wildcards_and_dangling_escape(self):
        paths = ['a*', 'a?', 'a[', 'a\\', 'ax']
        self.assertEqual(ignored(paths, 'a\\*\na\\?\na\\[\na\\\\'), paths[:4])
        self.assertEqual(ignored(paths, 'a\\'), [])

    def test_deep_paths_and_repeated_wildcards(self):
        path = 'a/' * 1100 + 'leaf'
        self.assertEqual(ignored([path], '**/leaf'), [path])
        self.assertEqual(ignored(['a' * 160 + 'c'], '*a' * 80 + 'b'), [])


if __name__ == '__main__':
    unittest.main()
