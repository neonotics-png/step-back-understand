"""In-memory checks for nested ignore files and exact tracked-file exemptions."""
import unittest
from types import MappingProxyType

from ignore_engine import ignored, ignored_nested


class NestedIgnoreTests(unittest.TestCase):
    def test_original_api_equivalence(self):
        paths = ['src/', 'a.tmp', 'src/a.tmp', 'src/keep.tmp', 'build/x', 'a.tmp']
        for rules in ('', '*.tmp\n!keep.tmp', 'build/\n!build/x', '/src/**\n!src/'):
            with self.subTest(rules=rules):
                self.assertEqual(ignored(paths, rules), ignored_nested(paths, {'': rules}))

    def test_child_precedence_and_sibling_scope(self):
        rules = {'': '*.tmp', 'src': '!keep.tmp\n*.log', 'other': '*'}
        paths = ['keep.tmp', 'src/keep.tmp', 'src/drop.tmp', 'src/a.log',
                 'outside/a.log', 'src2/keep.tmp', 'other/a']
        self.assertEqual(ignored_nested(paths, rules),
                         ['keep.tmp', 'src/drop.tmp', 'src/a.log', 'src2/keep.tmp', 'other/a'])

    def test_local_anchoring_and_middle_slash(self):
        rules = {'src': '/cache/\nfoo/bar\n**/temp'}
        paths = ['src/', 'cache/x', 'src/cache/', 'src/cache/x', 'src/deep/cache/x',
                 'src/foo/bar', 'src/deep/foo/bar', 'src/temp', 'src/deep/temp', 'temp']
        self.assertEqual(ignored_nested(paths, rules),
                         ['src/cache/', 'src/cache/x', 'src/foo/bar', 'src/temp', 'src/deep/temp'])

    def test_own_file_does_not_govern_directory(self):
        self.assertEqual(ignored_nested(['src/', 'src/src/', 'src/x'], {'src': 'src/'}),
                         ['src/src/'])
        self.assertEqual(ignored_nested(['src/', 'src/x'], {'src': '*'}), ['src/x'])

    def test_excluded_directory_cannot_load_rules(self):
        rules = {'': 'src/', 'src': '!*', 'src/deep': '!keep'}
        self.assertEqual(ignored_nested(['src/', 'src/keep', 'src/deep/keep'], rules),
                         ['src/', 'src/keep', 'src/deep/keep'])

    def test_reopened_directory_can_load_rules(self):
        rules = {'': '*\n!src/', 'src': '!keep\n!deep/', 'src/deep': '!leaf'}
        paths = ['src/', 'src/keep', 'src/drop', 'src/deep/', 'src/deep/leaf', 'src/deep/drop']
        self.assertEqual(ignored_nested(paths, rules), ['src/drop', 'src/deep/drop'])

    def test_deepest_match_wins_independent_of_mapping_order(self):
        rules = {'src/deep': '*.tmp\n!keep.tmp', '': '*.tmp', 'src': '!*.tmp'}
        paths = ['a.tmp', 'src/a.tmp', 'src/deep/a.tmp', 'src/deep/keep.tmp']
        expected = ['a.tmp', 'src/deep/a.tmp']
        self.assertEqual(ignored_nested(paths, rules), expected)
        self.assertEqual(ignored_nested(paths, dict(reversed(list(rules.items())))), expected)

    def test_nonmatching_child_rules_fall_back(self):
        rules = {'': '*.tmp', 'src': '*.log', 'src/deep': '# nothing\n'}
        self.assertEqual(ignored_nested(['src/deep/a.tmp', 'src/deep/a.log', 'src/deep/a.py'], rules),
                         ['src/deep/a.tmp', 'src/deep/a.log'])

    def test_tracked_exemption_is_exact_and_preserves_duplicates(self):
        rules = {'': 'build/\n*.tmp', 'build': '!*'}
        paths = ['build/a', 'build/', 'build/b', 'build/a', 'a.tmp', 'a.tmp/', 'build/b']
        self.assertEqual(ignored_nested(paths, rules, ['build/a', 'a.tmp']),
                         ['build/', 'build/b', 'a.tmp/', 'build/b'])

    def test_tracking_does_not_exempt_ancestors_or_siblings(self):
        self.assertEqual(ignored_nested(['out/', 'out/a', 'out/b'], {'': 'out/'}, ['out/a']),
                         ['out/', 'out/b'])
        self.assertEqual(ignored_nested(['a', 'a/', 'a/b'], {'': '*'}, ['a']), ['a/', 'a/b'])

    def test_inputs_are_not_modified(self):
        paths = ['src/a', 'src/b', 'src/b']
        tracked = ['src/a']
        files = {'src': '*'}
        self.assertEqual(ignored_nested(paths, MappingProxyType(files), tracked), ['src/b', 'src/b'])
        self.assertEqual(paths, ['src/a', 'src/b', 'src/b'])
        self.assertEqual(tracked, ['src/a'])
        self.assertEqual(files, {'src': '*'})
        self.assertEqual(ignored_nested(tuple(paths), files, tuple(tracked)), ['src/b', 'src/b'])

    def test_missing_root_and_unrelated_files(self):
        self.assertEqual(ignored_nested(['a', 'a/', 'b/x', 'a/x'], {'a': '*', 'unused': '*'}), ['a/x'])
        self.assertEqual(ignored_nested(['x'], {}, ['x']), [])
        self.assertEqual(ignored_nested([], {'': '*'}), [])

    def test_deep_paths_do_not_require_recursion(self):
        directory = '/'.join(['x'] * 1100)
        path = directory + '/leaf'
        self.assertEqual(ignored_nested([path], {directory: '*'}), [path])


if __name__ == '__main__':
    unittest.main()
