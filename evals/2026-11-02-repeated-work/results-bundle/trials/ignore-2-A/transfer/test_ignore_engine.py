"""Pure in-memory regression tests; run with python3 -B -m unittest -v."""
import unittest

from ignore_engine import ignored, ignored_nested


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


class NestedIgnoreTests(unittest.TestCase):
    def test_root_api_equivalence(self):
        paths = ['a/', 'a/b', 'x.tmp', 'keep.tmp', 'x.tmp', 'z']
        for rules in ['', '*', '*.tmp\n!keep.tmp', 'a/\n!a/b', '/a/**']:
            with self.subTest(rules=rules):
                self.assertEqual(ignored_nested(paths, {'': rules}), ignored(paths, rules))
        self.assertEqual(ignored_nested(paths, {}), [])

    def test_nested_file_without_root(self):
        paths = ['src/', 'src/a.tmp', 'src/deep/a.tmp', 'a.tmp', 'other/a.tmp',
                 'src2/a.tmp']
        self.assertEqual(ignored_nested(paths, {'src': '*.tmp'}),
                         ['src/a.tmp', 'src/deep/a.tmp'])

    def test_own_file_does_not_apply_to_directory(self):
        paths = ['src/', 'src/src/', 'src/src/child', 'src/keep', 'other/src/']
        self.assertEqual(ignored_nested(paths, {'src': 'src/'}),
                         ['src/src/', 'src/src/child'])
        self.assertEqual(ignored_nested(['src/', 'src/keep'], {'src': '*'}),
                         ['src/keep'])

    def test_relative_anchors(self):
        paths = ['src/cache/x.bin', 'src/cache/deep/x.bin', 'src/deep/cache/x.bin',
                 'cache/x.bin', 'other/src/cache/x.bin']
        self.assertEqual(ignored_nested(paths, {'src': '/cache/*.bin'}), [paths[0]])
        self.assertEqual(ignored_nested(paths, {'src': 'cache/*.bin'}), [paths[0]])

    def test_nested_globstar_and_classes(self):
        paths = ['src/generated/x1.tmp', 'src/generated/a/b/x2.tmp',
                 'src/generated/xA.tmp', 'generated/x1.tmp', 'src/x1.tmp']
        rules = {'src': '/generated/**/x[[:digit:]].tmp'}
        self.assertEqual(ignored_nested(paths, rules), paths[:2])

    def test_deeper_precedence_and_last_line(self):
        paths = ['a.tmp', 'a.log', 'src/a.tmp', 'src/a.log', 'src/lib/a.tmp',
                 'src/lib/a.log', 'src/lib/keep.tmp']
        rules = {'src/lib': '*.tmp\n!*.log\n!keep.tmp',
                 'src': '!*.tmp\n*.log', '': '*.tmp'}
        self.assertEqual(ignored_nested(paths, rules),
                         ['a.tmp', 'src/a.log', 'src/lib/a.tmp'])
        self.assertEqual(ignored_nested(paths, dict(reversed(list(rules.items())))),
                         ignored_nested(paths, rules))

    def test_nonmatching_and_empty_files_fall_back(self):
        paths = ['src/a.tmp', 'src/lib/a.tmp', 'src/lib/other', 'a.tmp']
        rules = {'': '*.tmp', 'src': '', 'src/lib': '# comment\nunrelated'}
        self.assertEqual(ignored_nested(paths, rules), paths[:2] + [paths[3]])

    def test_excluded_parent_blocks_all_nested_files(self):
        paths = ['src/', 'src/a', 'src/deep/', 'src/deep/keep', 'other/a']
        rules = {'': 'src/', 'src': '!*/\n!*', 'src/deep': '!keep'}
        self.assertEqual(ignored_nested(paths, rules), paths[:4])
        self.assertEqual(ignored_nested(paths, rules, ['src/deep/keep']), paths[:3])

    def test_ancestor_file_can_reopen_child_directory(self):
        paths = ['src/', 'src/lib/', 'src/lib/keep', 'src/lib/drop', 'src/out/a']
        rules = {'': 'src/*', 'src': '!lib/', 'src/lib': '*\n!keep'}
        self.assertEqual(ignored_nested(paths, rules), ['src/lib/drop', 'src/out/a'])
        rules['src'] = ''
        self.assertEqual(ignored_nested(paths, rules), paths[1:])

    def test_tracked_files_are_exact_exemptions(self):
        paths = ['cache/', 'cache/keep', 'cache/drop', 'cache/keep', 'cache/keep/',
                 'cache/keep/child', 'keep.tmp', 'KEEP.tmp', 'src/keep.tmp']
        rules = {'': 'cache/\n*.tmp', 'cache': '!drop'}
        tracked = ['cache/keep', 'keep.tmp']
        self.assertEqual(ignored_nested(paths, rules, tracked),
                         ['cache/', 'cache/drop', 'cache/keep/', 'cache/keep/child',
                          'KEEP.tmp', 'src/keep.tmp'])

    def test_inputs_order_duplicates_and_directory_type(self):
        paths = ['src/item', 'src/item/', 'src/item/a', 'src/item', 'src/item/']
        rules = {'src': 'item/'}
        tracked = ['unrelated']
        before = (paths[:], rules.copy(), tracked[:])
        self.assertEqual(ignored_nested(paths, rules, tracked),
                         ['src/item/', 'src/item/a', 'src/item/'])
        self.assertEqual((paths, rules, tracked), before)
        self.assertEqual(ignored_nested(tuple(paths), rules, tuple(tracked)),
                         ['src/item/', 'src/item/a', 'src/item/'])

    def test_rules_do_not_leak_between_calls(self):
        paths = ['src/a', 'src/a']
        self.assertEqual(ignored_nested(paths, {'src': '*'}), paths)
        self.assertEqual(ignored_nested(paths, {}), [])
        self.assertEqual(ignored_nested(paths, {'src': '*'}, ['src/a']), [])
        self.assertEqual(ignored_nested(paths, {'src': '*'}), paths)


if __name__ == '__main__':
    unittest.main()
