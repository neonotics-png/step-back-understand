"""Nested-rule regression tests; run with python3 -m unittest -v."""
import unittest
from types import MappingProxyType

from ignore_engine import ignored, ignored_nested


class NestedIgnoreTests(unittest.TestCase):
    def test_root_api_equivalence(self):
        paths = ['a/', 'a/x.tmp', 'a/keep.tmp', 'x.tmp', 'x.tmp', '.hidden',
                 'z/a/', 'z/a/x.tmp', 'a', '#literal']
        for rules in ['', '*', '*.tmp\n!keep.tmp', 'a/\n!a/x.tmp',
                      '/a/*\n!/a/keep.tmp', '**/a/**', '\\#literal']:
            with self.subTest(rules=rules):
                self.assertEqual(ignored_nested(paths, {'': rules}), ignored(paths, rules))

    def test_deeper_rules_override_and_unmatched_rules_fall_back(self):
        rules = {'': '*.tmp\n*.log\n!important.tmp\n*.tmp',
                 'src': '!*.tmp\nlocal\n*.log\n!keep.log',
                 'src/lib': '*.tmp\n!keep.tmp'}
        paths = ['a.tmp', 'src/a.tmp', 'src/important.tmp', 'src/local',
                 'src/no.log', 'src/keep.log', 'src/lib/a.tmp',
                 'src/lib/keep.tmp', 'src/lib/local', 'other/keep.log']
        self.assertEqual(ignored_nested(paths, rules),
                         ['a.tmp', 'src/local', 'src/no.log', 'src/lib/a.tmp',
                          'src/lib/local', 'other/keep.log'])

    def test_nested_anchoring_and_relative_slashes(self):
        rules = {'src': '/build/\nx/y\n*.tmp'}
        paths = ['src/build', 'src/build/', 'src/build/a', 'src/deep/build/a',
                 'src/x/y', 'src/deep/x/y', 'x/y', 'src/deep/a.tmp',
                 'a.tmp', 'other/a.tmp', 'src2/a.tmp']
        self.assertEqual(ignored_nested(paths, rules),
                         ['src/build/', 'src/build/a', 'src/x/y', 'src/deep/a.tmp'])

    def test_only_ancestors_apply(self):
        rules = {'src': '*', 'other/sub': '*', 'src2': '!*.tmp'}
        paths = ['src/', 'src/file', 'src2/file', 'srcish/file',
                 'other/', 'other/sub/', 'other/sub/file', 'file']
        self.assertEqual(ignored_nested(paths, rules), ['src/file', 'other/sub/file'])

    def test_own_file_cannot_ignore_its_directory(self):
        self.assertEqual(ignored_nested(['a/', 'a/a/', 'a/a/file'], {'a': 'a/'}),
                         ['a/a/', 'a/a/file'])
        self.assertEqual(ignored_nested(['a/', 'a/file'], {'a': '*'}), ['a/file'])

    def test_excluded_directory_blocks_its_own_negations(self):
        rules = {'': 'blocked/', 'blocked': '!blocked/\n!*',
                 'blocked/deep': '!keep'}
        paths = ['blocked/', 'blocked/keep', 'blocked/deep/keep', 'free/keep']
        self.assertEqual(ignored_nested(paths, rules), paths[:3])

    def test_nested_exclusion_blocks_deeper_rules(self):
        rules = {'': '*.tmp', 'src': 'private/\n!public.tmp',
                 'src/private': '!*.tmp', 'src/private/deep': '!*'}
        paths = ['src/private/', 'src/private/a.tmp', 'src/private/deep/a',
                 'src/public.tmp', 'src/other.tmp']
        self.assertEqual(ignored_nested(paths, rules), paths[:3] + ['src/other.tmp'])

    def test_reopened_directory_allows_nested_rules(self):
        rules = {'': 'src/\n!src/\n*.tmp', 'src': '!*.tmp\nprivate/',
                 'src/lib': '*.tmp\n!keep.tmp'}
        paths = ['src/', 'src/a.tmp', 'src/private/a', 'src/lib/a.tmp', 'src/lib/keep.tmp']
        self.assertEqual(ignored_nested(paths, rules), ['src/private/a', 'src/lib/a.tmp'])

    def test_empty_missing_root_and_implicit_directories(self):
        paths = ['a/b/', 'a/b/file', 'a/b/c/file', 'a/file', 'b/file']
        self.assertEqual(ignored_nested(paths, {}), [])
        self.assertEqual(ignored_nested(paths, {'a/b': 'file'}),
                         ['a/b/file', 'a/b/c/file'])
        self.assertEqual(ignored_nested(paths, {'': 'file', 'a/b': ''}), paths[1:])

    def test_tracked_files_are_exact_and_do_not_open_ancestors(self):
        rules = {'': 'cache/\n*.tmp', 'cache': '!new.tmp'}
        paths = ['cache/', 'cache/old.tmp', 'cache/new.tmp', 'cache/deep/old.tmp',
                 'old.tmp', 'old.tmp/', 'else/old.tmp', 'cache/old.tmp']
        self.assertEqual(ignored_nested(paths, rules, ['cache/old.tmp', 'old.tmp']),
                         ['cache/', 'cache/new.tmp', 'cache/deep/old.tmp',
                          'old.tmp/', 'else/old.tmp'])

    def test_order_duplicates_inputs_and_mapping_order(self):
        paths = ['src/a.tmp', 'x.tmp', 'src/b.tmp', 'x.tmp', 'src/', 'src/a.tmp']
        tracked = ['src/b.tmp']
        data = {'src': '*.tmp', '': '!*.tmp'}
        paths_before, tracked_before, data_before = list(paths), list(tracked), dict(data)
        self.assertEqual(ignored_nested(paths, MappingProxyType(data), tracked),
                         ['src/a.tmp', 'src/a.tmp'])
        self.assertEqual((paths, tracked, data), (paths_before, tracked_before, data_before))
        self.assertEqual(ignored_nested(tuple(paths), dict(reversed(list(data.items()))), tuple(tracked)),
                         ['src/a.tmp', 'src/a.tmp'])

    def test_nested_wildcards_escaping_and_classes(self):
        rules = {'src': '**/cache/[[:digit:]]?.tmp\n\\#note\nspace\\ \n!**/cache/12.tmp'}
        paths = ['src/cache/10.tmp', 'src/deep/cache/11.tmp', 'src/cache/12.tmp',
                 'src/cache/a1.tmp', 'src/#note', 'src/space ', '#note', 'else/cache/10.tmp']
        self.assertEqual(ignored_nested(paths, rules),
                         ['src/cache/10.tmp', 'src/deep/cache/11.tmp', 'src/#note', 'src/space '])


if __name__ == '__main__':
    unittest.main()
