"""Local, filesystem-independent regression tests: python3 -B -m unittest -v."""
import unittest

from ignore_engine import ignored


class IgnoreTests(unittest.TestCase):
    def check(self, rules, paths, expected):
        self.assertEqual(ignored(paths, rules), expected)

    def test_order_duplicates_and_case(self):
        self.check('*.o', ['z.o', 'A.O', 'a.o', 'z.o'], ['z.o', 'a.o', 'z.o'])

    def test_comments_and_escaped_prefixes(self):
        self.check('#comment\n\n\\#hash\n\\!bang\n',
                   ['comment', '#comment', '#hash', '!bang', 'x/#hash'],
                   ['#hash', '!bang', 'x/#hash'])

    def test_spaces_and_tabs(self):
        self.check(' leading\ntrailing   \nkept\\ \ntab\t\n',
                   ['leading', ' leading', 'trailing', 'trailing ', 'kept', 'kept ', 'tab', 'tab\t'],
                   [' leading', 'trailing', 'kept ', 'tab\t'])

    def test_escaped_space_before_unescaped_spaces(self):
        self.check('a\\   \nb  \\ \nc\\\\  \n',
                   ['a', 'a ', 'a  ', 'b   ', 'c\\', 'c\\ '], ['a ', 'b   ', 'c\\'])

    def test_crlf_and_non_lf_control_characters(self):
        self.check('one\r\ntwo\vthree\nfour\ffive\n',
                   ['one', 'one\r', 'two', 'three', 'two\vthree', 'four\ffive'],
                   ['one', 'two\vthree', 'four\ffive'])

    def test_last_match_wins(self):
        self.check('*.log\n!keep.log\nkeep.log\n!dir/keep.log',
                   ['a.log', 'keep.log', 'dir/keep.log', 'other/keep.log'],
                   ['a.log', 'keep.log', 'other/keep.log'])

    def test_basename_and_root_anchoring(self):
        self.check('/root\nname', ['root', 'x/root', 'name', 'x/name', 'x/name/a'],
                   ['root', 'name', 'x/name', 'x/name/a'])

    def test_middle_slash_is_root_relative(self):
        self.check('doc/frotz', ['doc/frotz', 'doc/frotz/a', 'a/doc/frotz'],
                   ['doc/frotz', 'doc/frotz/a'])

    def test_directory_type_is_not_inferred_from_other_entries(self):
        self.check('cache/', ['cache', 'cache/', 'cache/a', 'x/cache', 'x/cache/'],
                   ['cache/', 'cache/a', 'x/cache/'])

    def test_implicit_parent_blocks_child_negation(self):
        self.check('build/\n!build/keep', ['build/keep', 'build/other', 'build/'],
                   ['build/keep', 'build/other', 'build/'])

    def test_reopen_parent_then_child(self):
        self.check('build/\n!build/\nbuild/*\n!build/keep',
                   ['build/', 'build/keep', 'build/other', 'build/sub/keep'],
                   ['build/other', 'build/sub/keep'])

    def test_documented_selective_subtree(self):
        self.check('/*\n!/foo\n/foo/*\n!/foo/bar',
                   ['a', 'a/b', 'foo/', 'foo/x', 'foo/bar/', 'foo/bar/deep/file'],
                   ['a', 'a/b', 'foo/x'])

    def test_single_star_does_not_cross_slashes(self):
        self.check('a/*/c', ['a/b/c', 'a/b/d/c', 'a/c'], ['a/b/c'])

    def test_excluded_subdirectory_propagates_star(self):
        self.check('foo/*\n!foo/bar/hello.c', ['foo/bar/hello.c', 'foo/test.json', 'foo/'],
                   ['foo/bar/hello.c', 'foo/test.json'])

    def test_question_and_dotfiles(self):
        self.check('?\n*.o', ['a', '.x', 'ab', '.o', 'x/.o'], ['a', '.o', 'x/.o'])

    def test_globstar_positions(self):
        self.check('a/**/b', ['a/b', 'a/x/b', 'a/x/y/b', 'a/xb', 'x/a/b'],
                   ['a/b', 'a/x/b', 'a/x/y/b'])
        self.check('**/foo/bar', ['foo/bar', 'x/foo/bar', 'x/y/foo/bar', 'foo/x/bar'],
                   ['foo/bar', 'x/foo/bar', 'x/y/foo/bar'])
        self.check('abc/**', ['abc/', 'abc/x', 'abc/x/y', 'x/abc/y'], ['abc/x', 'abc/x/y'])

    def test_star_runs_and_non_component_stars(self):
        self.check('a/***/b', ['a/b', 'a/x/y/b'], ['a/b', 'a/x/y/b'])
        self.check('a/?x**/b', ['a/xx/b', 'a/xxz/b', 'a/xx/y/b'], ['a/xx/b', 'a/xxz/b'])
        self.check('a**/b', ['ab', 'a/x/b', 'a/x/y/b'], ['ab', 'a/x/b', 'a/x/y/b'])

    def test_escaped_glob_characters(self):
        self.check('a\\*\nb\\?\nc\\[d\\]\nback\\\\slash\n',
                   ['a*', 'abc', 'b?', 'bc', 'c[d]', 'cd', 'back\\slash'],
                   ['a*', 'b?', 'c[d]', 'back\\slash'])

    def test_character_classes(self):
        self.check('[a-c][!0-9][^x]', ['abq', 'a1q', 'abx', 'dbq', 'a/q'], ['abq'])
        self.check('[]a-]', [']', 'a', '-', 'b'], [']', 'a', '-'])
        self.check('[a\\-c]', ['a', '-', 'b', 'c'], ['a', '-', 'c'])

    def test_posix_classes(self):
        self.check('[[:digit:]][[:upper:]][[:xdigit:]]',
                   ['1AF', '1Af', '1AG', '1aF', 'aAF'], ['1AF', '1Af'])
        self.check('[[:blank:]]', [' ', '\t', '\v', 'a'], [' ', '\t'])
        self.check('[[:punct:]]', ['!', '_', '-', 'a'], ['!', '_', '-'])

    def test_escaped_slash_and_trailing_backslash(self):
        self.check('a\\/b\ndangling\\', ['a/b', 'dangling', 'dangling\\'], ['a/b'])

    def test_deep_paths_and_long_patterns(self):
        deep = 'a/' * 1100 + 'end'
        self.check('**/end', [deep], [deep])
        self.check('?' * 1500, ['x' * 1500], ['x' * 1500])

    def test_empty_inputs_and_no_effect_rules(self):
        self.check('', ['a', 'dir/', 'dir/a'], [])
        self.check('!\n/\n# hi\n   ', ['a'], [])
        self.check('*', [], [])


if __name__ == '__main__':
    unittest.main()
