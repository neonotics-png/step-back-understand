import unittest
from types import MappingProxyType

from ignore_engine import ignored, ignored_nested


class NestedIgnoreTests(unittest.TestCase):
    def test_original_api_equivalence(self):
        paths = ['a/', 'a/x.tmp', 'a/keep.tmp', 'x.tmp', 'x.tmp', 'b/x']
        for rules in ['', '*.tmp\n!keep.tmp', 'a/\n!a/x.tmp', '/*\n!/a\na/**']:
            with self.subTest(rules=rules):
                self.assertEqual(ignored(paths, rules), ignored_nested(paths, {'': rules}))

    def test_lower_files_override_ancestors(self):
        paths = ['x.tmp', 'src/x.tmp', 'src/keep.tmp', 'src/deep/x.tmp', 'src/deep/keep.tmp']
        rules = {'': '*.tmp', 'src': '!*.tmp\nx.tmp', 'src/deep': '!x.tmp\nkeep.tmp'}
        self.assertEqual(ignored_nested(paths, rules), [paths[i] for i in (0, 1, 4)])
        self.assertEqual(ignored_nested(paths, dict(reversed(list(rules.items())))), [paths[i] for i in (0, 1, 4)])

    def test_only_ancestor_files_apply(self):
        paths = ['x', 'src/x', 'src/deep/x', 'src2/x', 'other/x', 'src']
        self.assertEqual(ignored_nested(paths, {'src': 'x'}), ['src/x', 'src/deep/x'])
        self.assertEqual(ignored_nested(paths, {'missing': '*', 'src/deep': '*'}), ['src/deep/x'])

    def test_local_anchors_and_middle_slashes(self):
        paths = ['out', 'src/out', 'src/deep/out', 'src/a/b', 'src/deep/a/b', 'a/b']
        self.assertEqual(ignored_nested(paths, {'src': '/out\na/b'}), ['src/out', 'src/a/b'])
        self.assertEqual(ignored_nested(paths, {'src': 'out'}), ['src/out', 'src/deep/out'])

    def test_own_rule_file_does_not_affect_directory(self):
        paths = ['src/', 'src/x', 'src/src/', 'src/src/x']
        self.assertEqual(ignored_nested(paths, {'src': '*'}), paths[1:])
        self.assertEqual(ignored_nested(paths, {'src': '/src/'}), paths[2:])
        self.assertEqual(ignored_nested(paths, {'': 'src/', 'src': '!src/\n!*'}), paths)

    def test_excluded_parent_blocks_nested_rules(self):
        paths = ['a/', 'a/x', 'a/b/', 'a/b/x', 'a/b/keep']
        self.assertEqual(ignored_nested(paths, {'': 'a/', 'a': '!*', 'a/b': '!keep'}), paths)
        rules = {'': 'a/*', 'a': '!b/', 'a/b': '*\n!keep'}
        self.assertEqual(ignored_nested(paths, rules), ['a/x', 'a/b/x'])

    def test_reopening_requires_rule_above_excluded_directory(self):
        paths = ['src/', 'src/cache/', 'src/cache/keep', 'src/cache/drop']
        blocked = {'': 'src/**', 'src/cache': '!keep'}
        self.assertEqual(ignored_nested(paths, blocked), paths[1:])
        opened = dict(blocked, src='!cache/')
        self.assertEqual(ignored_nested(paths, opened), ['src/cache/drop'])

    def test_tracked_files_are_exact_exemptions(self):
        paths = ['out/', 'out/keep', 'out/drop', 'out/keep', 'other/keep', 'keep']
        tracked = ['out/keep', 'keep']
        self.assertEqual(ignored_nested(paths, {'': '*'}, tracked), ['out/', 'out/drop', 'other/keep'])
        # A tracked file does not change directory classification or exempt namesakes.
        self.assertEqual(ignored_nested(['keep', 'keep/', 'keep/x'], {'': '*'}, ['keep']), ['keep/', 'keep/x'])

    def test_empty_mapping_and_missing_root(self):
        paths = ['x', 'a/', 'a/x', 'a/b/x']
        self.assertEqual(ignored_nested(paths, {}, ['x']), [])
        self.assertEqual(ignored_nested(paths, {'a': '/x'}), ['a/x'])
        self.assertEqual(ignored_nested([], {'': '*'}), [])

    def test_inputs_order_and_duplicates_preserved(self):
        paths = ['src/x', 'src/keep', 'src/x', 'other/x']
        mapping = {'src': '*\n!keep'}
        tracked = ['other/x']
        self.assertEqual(ignored_nested(paths, MappingProxyType(mapping), tracked), ['src/x', 'src/x'])
        self.assertEqual(paths, ['src/x', 'src/keep', 'src/x', 'other/x'])
        self.assertEqual(mapping, {'src': '*\n!keep'})
        self.assertEqual(tracked, ['other/x'])
        self.assertEqual(ignored_nested(tuple(reversed(paths)), mapping), ['src/x', 'src/x'])

    def test_nested_wildcards_escaping_and_classes(self):
        paths = ['src/a1', 'src/deep/a1', 'src/#keep', 'src/x.tmp', 'other/a1']
        rules = {'': '*.tmp', 'src': '**/a[[:digit:]]\n\\#keep\n!*.tmp'}
        self.assertEqual(ignored_nested(paths, rules), paths[:3])

    def test_cache_does_not_cross_calls_or_file_types(self):
        paths = ['a/x', 'a/', 'a', 'a/x']
        self.assertEqual(ignored_nested(paths, {'': 'a/'}), ['a/x', 'a/', 'a/x'])
        self.assertEqual(ignored_nested(paths, {'a': '!x'}), [])
        self.assertEqual(ignored_nested(paths, {'a': 'x'}, ['a/x']), [])

    def test_deep_implicit_hierarchy(self):
        parent = '/'.join(['a'] * 1050)
        path = parent + '/keep'
        rules = {'': '**/keep', parent: '!/keep'}
        self.assertEqual(ignored_nested([path, path], rules), [])


if __name__ == '__main__':
    unittest.main()
