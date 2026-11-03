"""Pure in-memory regression tests: python3 -B -m unittest -v."""
import unittest

from ignore_engine import ignored, ignored_nested


class IgnoreTests(unittest.TestCase):
    def test_order_duplicates_and_case(self):
        self.assertEqual(ignored(['b.o', 'A.O', 'a.o', 'b.o'], '*.o'),
                         ['b.o', 'a.o', 'b.o'])

    def test_comments_blank_and_escaped_prefixes(self):
        paths = ['#comment', '#literal', '!literal', ' #space', 'plain']
        self.assertEqual(ignored(paths, '#comment\n\n   \n\\#literal\n\\!literal\n #space'),
                         ['#literal', '!literal', ' #space'])

    def test_spaces_tabs_and_line_endings(self):
        paths = ['foo', 'foo ', 'bar ', 'bar  ', ' tab\t', 'a\v', 'b\f', 'c\r']
        rules = 'foo   \r\nbar\\  \n tab\t\na\v\nb\f\nc\r\r\n'
        self.assertEqual(ignored(paths, rules),
                         ['foo', 'bar ', ' tab\t', 'a\v', 'b\f', 'c\r'])

    def test_backslash_parity_before_spaces(self):
        paths = ['a', 'a ', 'a\\', 'a\\ ', 'a\\  ']
        self.assertEqual(ignored(paths, 'a\\\\ '), ['a\\'])
        self.assertEqual(ignored(paths, 'a\\\\\\ '), ['a\\ '])

    def test_last_matching_rule(self):
        paths = ['one.tmp', 'keep.tmp', 'also.tmp', 'other']
        self.assertEqual(ignored(paths, '*.tmp\n!keep.tmp\n!also.tmp\nalso.tmp'),
                         ['one.tmp', 'also.tmp'])

    def test_basename_and_root_anchoring(self):
        paths = ['doc', 'x/doc', 'doc/a', 'x/doc/a']
        self.assertEqual(ignored(paths, 'doc'), paths)
        self.assertEqual(ignored(paths, '/doc'), ['doc', 'doc/a'])
        self.assertEqual(ignored(paths, 'doc/a'), ['doc/a'])

    def test_files_and_directories_are_distinct(self):
        paths = ['cache', 'cache/', 'cache/x', 'a/cache', 'a/cache/', 'a/cache/x']
        self.assertEqual(ignored(paths, 'cache/'),
                         ['cache/', 'cache/x', 'a/cache/', 'a/cache/x'])

    def test_excluded_implicit_parent_blocks_negation(self):
        self.assertEqual(ignored(['out/keep', 'out/deep/keep'], 'out/\n!out/**'),
                         ['out/keep', 'out/deep/keep'])
        self.assertEqual(ignored(['out/keep'], 'out/*\n!out/keep'), [])

    def test_reopen_every_parent(self):
        paths = ['out/', 'out/sub/', 'out/sub/keep', 'out/sub/drop']
        rules = 'out/\n!out/\nout/*\n!out/sub/\nout/sub/*\n!out/sub/keep'
        self.assertEqual(ignored(paths, rules), ['out/sub/drop'])

    def test_star_does_not_directly_cross_slash(self):
        paths = ['a/', 'a/x', 'a/x/', 'a/x/y']
        self.assertEqual(ignored(paths, 'a/*\n!a/x/'), ['a/x'])
        self.assertEqual(ignored(paths, 'a/*'), ['a/x', 'a/x/', 'a/x/y'])

    def test_question_and_dotfiles(self):
        self.assertEqual(ignored(['.x', 'ab', 'a/b', 'abc'], '??'), ['.x', 'ab'])
        self.assertEqual(ignored(['.hidden', 'a/.hidden'], '*'), ['.hidden', 'a/.hidden'])

    def test_globstar(self):
        paths = ['b', 'a/b', 'a/x/b', 'a/x/y/b', 'x/a/b', 'a/']
        self.assertEqual(ignored(paths, 'a/**/b'), ['a/b', 'a/x/b', 'a/x/y/b'])
        self.assertEqual(ignored(paths, '**/b'), paths[:-1])
        self.assertEqual(ignored(paths, 'a/**'), ['a/b', 'a/x/b', 'a/x/y/b'])
        self.assertEqual(ignored(paths, 'a/***/b'), ['a/b', 'a/x/b', 'a/x/y/b'])

    def test_non_boundary_star_runs(self):
        paths = ['a/xyb', 'a/x/y/b', 'a/x/b']
        self.assertEqual(ignored(paths, 'a/**b'), ['a/xyb'])
        # Verified against Git: its literal-prefix optimization makes the
        # first wildcard run the beginning of the wildmatch remainder.
        self.assertEqual(ignored(['a/b', 'a/x/b', 'ab/x/b'], 'a**/b'),
                         ['a/b', 'a/x/b', 'ab/x/b'])

    def test_escaped_slash_after_globstar(self):
        paths = ['a/b', 'a/x/b', 'a/x/y/b']
        self.assertEqual(ignored(paths, r'a/**\/b'), paths[1:])

    def test_literal_metacharacters(self):
        paths = ['a*', 'ab', 'a?', '[a]', 'a\\', '!x', '#x']
        self.assertEqual(ignored(paths, '\\!x\n\\#x\na\\*\na\\?\n\\[a]'),
                         ['a*', 'a?', '[a]', '!x', '#x'])
        self.assertEqual(ignored(paths, 'a\\'), [])

    def test_brackets(self):
        paths = ['a', 'b', 'c', '-', ']', 'Z', 'a/b']
        self.assertEqual(ignored(paths, '[a-b-c]'), ['a', 'b', 'c', '-', 'a/b'])
        self.assertEqual(ignored(paths, '[]a]'), ['a', ']', 'a/b'])
        self.assertEqual(ignored(paths, '[!a-c]'), ['-', ']', 'Z'])
        self.assertEqual(ignored(paths, '[^a-c]'), ['-', ']', 'Z'])
        self.assertEqual(ignored([']', '-', 'a'], r'[\]\-]'), [']', '-'])

    def test_all_posix_classes(self):
        samples = ['a', 'Z', '5', ' ', '\t', '\n', '\x7f', '!', 'f']
        expected = {
            'alnum': ['a', 'Z', '5', 'f'], 'alpha': ['a', 'Z', 'f'],
            'blank': [' ', '\t'], 'cntrl': ['\t', '\n', '\x7f'],
            'digit': ['5'], 'graph': ['a', 'Z', '5', '!', 'f'],
            'lower': ['a', 'f'], 'print': ['a', 'Z', '5', ' ', '!', 'f'],
            'punct': ['!'], 'space': [' ', '\t', '\n'],
            'upper': ['Z'], 'xdigit': ['a', '5', 'f'],
        }
        for name, result in expected.items():
            with self.subTest(name=name):
                self.assertEqual(ignored(samples, '[[:' + name + ':]]'), result)
        self.assertEqual(ignored(['a/5', 'a/x'], 'a/[![:digit:]]'), ['a/x'])

    def test_empty_inputs(self):
        self.assertEqual(ignored([], '*'), [])
        self.assertEqual(ignored(['a', 'a/'], ''), [])
        self.assertEqual(ignored(['a'], '!\n/\n#comment\n '), [])


class NestedIgnoreTests(unittest.TestCase):
    def test_root_api_equivalence(self):
        paths = ['a.tmp', 'src/a.tmp', 'src/keep.tmp', 'build/', 'build/x']
        rules = '*.tmp\n!keep.tmp\nbuild/'
        self.assertEqual(ignored_nested(paths, {'': rules}), ignored(paths, rules))

    def test_deeper_rules_override_root_in_both_directions(self):
        paths = ['a.tmp', 'src/a.tmp', 'src/keep.tmp', 'src/sub/a.tmp', 'other/a.tmp']
        rules = {'': '*.tmp\n!keep.tmp', 'src': '!*.tmp\nkeep.tmp'}
        self.assertEqual(ignored_nested(paths, rules),
                         ['a.tmp', 'src/keep.tmp', 'other/a.tmp'])

    def test_anchoring_is_relative_to_each_rule_file(self):
        paths = ['a', 'src/a', 'src/sub/a', 'src/sub/b', 'src/sub/deep/b']
        rules = {'src': '/a\nsub/b'}
        self.assertEqual(ignored_nested(paths, rules), ['src/a', 'src/sub/b'])

    def test_only_ancestor_files_apply(self):
        paths = ['a.tmp', 'src/a.tmp', 'src2/a.tmp', 'other/src/a.tmp', 'src/sub/a.tmp']
        self.assertEqual(ignored_nested(paths, {'src': '*.tmp', 'unrelated': '*'}),
                         ['src/a.tmp', 'src/sub/a.tmp'])

    def test_own_file_governs_contents_not_directory(self):
        paths = ['src/', 'src/a', 'src/sub/', 'src/sub/a']
        self.assertEqual(ignored_nested(paths, {'src': '*'}), paths[1:])

    def test_excluded_directory_blocks_nested_negations(self):
        paths = ['src/', 'src/keep', 'src/sub/keep']
        rules = {'': 'src/', 'src': '!**', 'src/sub': '!**'}
        self.assertEqual(ignored_nested(paths, rules), paths)

    def test_own_file_cannot_reopen_its_directory(self):
        paths = ['src/cache/', 'src/cache/keep']
        rules = {'src': 'cache/', 'src/cache': '!cache/\n!**'}
        self.assertEqual(ignored_nested(paths, rules), paths)

    def test_ancestor_can_reopen_directory_for_deeper_file(self):
        paths = ['src/cache/', 'src/cache/keep', 'src/cache/drop', 'src/other/a']
        rules = {'': 'src/*', 'src': '!cache/', 'src/cache': '*\n!keep'}
        self.assertEqual(ignored_nested(paths, rules), ['src/cache/drop', 'src/other/a'])

    def test_blank_child_file_keeps_parent_rules(self):
        paths = ['src/x.tmp', 'src/sub/x.tmp', 'src/sub/x.txt']
        self.assertEqual(ignored_nested(paths, {'': '*.tmp', 'src': '', 'src/sub': '#comment'}),
                         paths[:2])

    def test_tracked_files_override_excluded_ancestors(self):
        paths = ['src/', 'src/keep', 'src/drop', 'src/keep', 'other/keep']
        rules = {'': 'src/\nkeep', 'src': '!drop'}
        self.assertEqual(ignored_nested(paths, rules, tracked=['src/keep']),
                         ['src/', 'src/drop', 'other/keep'])

    def test_tracked_is_exact_and_only_for_files(self):
        paths = ['keep', 'keep/', 'keep/child', 'x/keep', 'Keep']
        self.assertEqual(ignored_nested(paths, {'': '*'}, tracked=['keep']), paths[1:])

    def test_cache_order_and_duplicates(self):
        paths = ['src/deep/drop', 'src/', 'src/deep/', 'src/deep/keep', 'src/deep/drop']
        rules = {'src': '*.tmp', 'src/deep': '*\n!keep'}
        expected = ['src/deep/drop', 'src/deep/drop']
        self.assertEqual(ignored_nested(paths, rules), expected)
        self.assertEqual(ignored_nested(list(reversed(paths)), rules), list(reversed(expected)))

    def test_inputs_are_not_mutated(self):
        paths = ['a.tmp', 'src/a.tmp', 'src/a.tmp']
        rules = {'src': '!*.tmp', '': '*.tmp'}
        tracked = ['a.tmp']
        originals = (paths[:], rules.copy(), tracked[:])
        self.assertEqual(ignored_nested(paths, rules, tracked), [])
        self.assertEqual((paths, rules, tracked), originals)

    def test_no_root_file_and_empty_mapping(self):
        self.assertEqual(ignored_nested(['src/a', 'a'], {}), [])
        self.assertEqual(ignored_nested(['src/a', 'a'], {'src': '/a'}), ['src/a'])


if __name__ == '__main__':
    unittest.main()
