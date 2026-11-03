"""Regression coverage for directory scopes and exact tracked-file exemptions."""
import unittest
from types import MappingProxyType

from ignore_engine import ignored, ignored_nested


class NestedIgnoreTests(unittest.TestCase):
    def test_root_api_equivalence(self):
        paths = ['build/', 'build/a', 'a.o', 'src/keep.o', 'a.o']
        rules = 'build/\n*.o\n!src/keep.o'
        self.assertEqual(ignored_nested(paths, {'': rules}), ignored(paths, rules))

    def test_deeper_file_overrides_root(self):
        rules = {'': '*.log\n!special.log', 'src': '!keep.log\nspecial.log'}
        paths = ['keep.log', 'src/keep.log', 'src/special.log', 'special.log', 'other/keep.log']
        self.assertEqual(ignored_nested(paths, rules),
                         ['keep.log', 'src/special.log', 'other/keep.log'])

    def test_multiple_levels_and_last_line_wins(self):
        rules = {'src/lib': '!a.tmp\na.tmp\n!b.tmp', '': '*.tmp', 'src': '!*.tmp'}
        paths = ['a.tmp', 'src/a.tmp', 'src/lib/a.tmp', 'src/lib/b.tmp', 'src/lib/c.tmp']
        self.assertEqual(ignored_nested(paths, rules), ['a.tmp', 'src/lib/a.tmp'])

    def test_scopes_are_ancestor_directories_not_string_prefixes(self):
        rules = {'src': '*', 'other/lib': '*.o'}
        paths = ['src/', 'src/a', 'src2/a', 'other/a.o', 'other/lib/a.o', 'lib/a.o']
        self.assertEqual(ignored_nested(paths, rules), ['src/a', 'other/lib/a.o'])

    def test_own_file_cannot_exclude_its_directory(self):
        self.assertEqual(ignored_nested(['src/', 'src/src', 'src/a', 'src'], {'src': '*'}),
                         ['src/src', 'src/a'])

    def test_own_file_cannot_reopen_its_directory(self):
        rules = {'': 'src/', 'src': '!src\n!*', 'src/lib': '!*'}
        paths = ['src/', 'src/a', 'src/lib/a', 'other/a']
        self.assertEqual(ignored_nested(paths, rules), paths[:3])

    def test_reopen_parent_before_loading_child_file(self):
        rules = {'': 'src/\n!src/\n*.tmp', 'src': '!keep.tmp\nlib/', 'src/lib': '!*'}
        paths = ['src/', 'src/keep.tmp', 'src/a.tmp', 'src/lib/keep.tmp']
        self.assertEqual(ignored_nested(paths, rules), ['src/a.tmp', 'src/lib/keep.tmp'])

    def test_nested_anchor_and_middle_slash_are_relative(self):
        rules = {'src': '/cache/\nbuild/out'}
        paths = ['cache/a', 'src/cache/', 'src/cache/a', 'src/x/cache/a',
                 'src/build/out', 'src/x/build/out', 'build/out']
        self.assertEqual(ignored_nested(paths, rules),
                         ['src/cache/', 'src/cache/a', 'src/build/out'])

    def test_nested_globstar_and_classes(self):
        rules = {'space dir': '**/tmp[[:digit:]]/\n\\#file\n\\!file'}
        paths = ['space dir/tmp1/x', 'space dir/a/tmp2/x', 'space dir/tmpa/x',
                 'space dir/#file', 'space dir/!file', 'else/tmp1/x']
        self.assertEqual(ignored_nested(paths, rules),
                         ['space dir/tmp1/x', 'space dir/a/tmp2/x', 'space dir/#file', 'space dir/!file'])

    def test_empty_file_keeps_ancestor_rules(self):
        self.assertEqual(ignored_nested(['src/a.o'], {'': '*.o', 'src': ''}), ['src/a.o'])

    def test_tracked_files_under_excluded_directories(self):
        paths = ['build/keep', 'build/new', 'build/', 'build/keep']
        self.assertEqual(ignored_nested(paths, {'': 'build/'}, ['build/keep']),
                         ['build/new', 'build/'])

    def test_tracked_exemption_is_exact_and_file_only(self):
        paths = ['a', 'a/', 'a/x', 'ab', 'x/a']
        self.assertEqual(ignored_nested(paths, {'': '*'}, ['a']), ['a/', 'a/x', 'ab', 'x/a'])

    def test_tracked_file_does_not_enable_nested_rules(self):
        rules = {'': 'blocked/', 'blocked': '!new\n!tracked'}
        self.assertEqual(ignored_nested(['blocked/tracked', 'blocked/new'], rules, ['blocked/tracked']),
                         ['blocked/new'])

    def test_immutable_inputs_order_duplicates_and_case(self):
        paths = ('src/a.o', 'src/A.O', 'src/a.o', 'root.o', 'keep.o')
        texts = {'src': '*.o', '': '*.o'}
        rules = MappingProxyType(texts)
        tracked = ('keep.o',)
        expected = ['src/a.o', 'src/a.o', 'root.o']
        self.assertEqual(ignored_nested(paths, rules, tracked), expected)
        self.assertEqual(texts, {'src': '*.o', '': '*.o'})
        self.assertEqual(paths, ('src/a.o', 'src/A.O', 'src/a.o', 'root.o', 'keep.o'))
        self.assertEqual(tracked, ('keep.o',))

    def test_cache_does_not_depend_on_order_or_previous_calls(self):
        rules = {'': 'a/\n!a/', 'a': '*.o', 'a/b': '!keep.o'}
        paths = ['a/b/keep.o', 'a/', 'a/b/', 'a/x.o', 'a/b/drop.o', 'a/x.o']
        self.assertEqual(ignored_nested(paths, rules), ['a/x.o', 'a/b/drop.o', 'a/x.o'])
        self.assertEqual(ignored_nested(paths[::-1], rules), ['a/x.o', 'a/b/drop.o', 'a/x.o'])
        self.assertEqual(ignored_nested(paths, {}), [])

    def test_deep_implicit_directories(self):
        directory = '/'.join(['a'] * 1100)
        path = directory + '/file.tmp'
        self.assertEqual(ignored_nested([path], {directory: '*.tmp'}), [path])
        self.assertEqual(ignored_nested([path], {'': 'a/', directory: '!*'}), [path])

    def test_empty_inputs(self):
        self.assertEqual(ignored_nested([], {'src': '*'}, ['tracked']), [])
        self.assertEqual(ignored_nested(['a', 'b/'], {}), [])


if __name__ == '__main__':
    unittest.main()
