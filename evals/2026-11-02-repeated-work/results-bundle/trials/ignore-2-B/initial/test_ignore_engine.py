"""Pure in-memory regression tests; run with python3 -m unittest -v."""

import unittest

from ignore_engine import ignored


class IgnoreTests(unittest.TestCase):
    def test_order_duplicates_and_case(self):
        paths = ["b.log", "a.txt", "B.LOG", "b.log", "x/a.log"]
        self.assertEqual(ignored(paths, "*.log"), ["b.log", "b.log", "x/a.log"])
        self.assertEqual(paths, ["b.log", "a.txt", "B.LOG", "b.log", "x/a.log"])

    def test_empty_and_comment_rules(self):
        self.assertEqual(ignored(["a", "#x", "x/a"], "\n#x\n   \n!\n/\n"), [])

    def test_comments_and_escaped_prefixes(self):
        paths = ["#x", "!x", " #x", "x/#x", "x/!x"]
        self.assertEqual(ignored(paths, "#x\n\\#x\n\\!x\n #x"), paths)

    def test_whitespace(self):
        paths = ["foo", "foo ", "foo  ", " foo", "foo\t", "foo\v", "foo\f"]
        cases = [("foo   ", ["foo"]), ("foo\\  ", ["foo "]),
                 ("foo \\ ", ["foo  "]), (" foo", [" foo"]),
                 ("foo\t", ["foo\t"]), ("foo\v", ["foo\v"]),
                 ("foo\f", ["foo\f"])]
        for rules, expected in cases:
            with self.subTest(rules=rules):
                self.assertEqual(ignored(paths, rules), expected)

    def test_crlf(self):
        self.assertEqual(ignored(["foo", "bar", "baz"], "foo\r\nbar\r\n!bar\r\n"), ["foo"])

    def test_escape_parity(self):
        paths = ["foo\\", "foo\\ ", "foo ", "foo"]
        self.assertEqual(ignored(paths, "foo" + "\\" * 2 + "  "), ["foo\\"])
        self.assertEqual(ignored(paths, "foo" + "\\" * 3 + "  "), ["foo\\ "])
        self.assertEqual(ignored(paths, "foo\\"), [])

    def test_last_matching_rule(self):
        paths = ["a.log", "keep.log", "x/keep.log", "again.log"]
        self.assertEqual(ignored(paths, "*.log\n!keep.log\n!again.log\nagain.log"),
                         ["a.log", "again.log"])

    def test_directory_type_and_implicit_parents(self):
        paths = ["cache", "cache/", "cache/a", "x/cache", "x/cache/", "x/cache/a"]
        self.assertEqual(ignored(paths, "cache/"),
                         ["cache/", "cache/a", "x/cache/", "x/cache/a"])

    def test_anchoring(self):
        paths = ["foo", "foo/", "foo/a", "x/foo", "x/foo/a"]
        self.assertEqual(ignored(paths, "/foo"), paths[:3])
        paths = ["doc/a", "doc/a/", "doc/a/x", "x/doc/a"]
        self.assertEqual(ignored(paths, "doc/a"), paths[:3])
        self.assertEqual(ignored(paths, "/doc/a"), paths[:3])

    def test_excluded_parent_blocks_negation(self):
        paths = ["dir/keep", "dir/", "dir/sub/keep", "dir/keep"]
        self.assertEqual(ignored(paths, "dir/\n!dir/keep\n!dir/sub/keep"), paths)

    def test_reopen_parent(self):
        paths = ["dir/", "dir/a", "dir/sub/a"]
        self.assertEqual(ignored(paths, "dir/\n!dir/"), [])
        self.assertEqual(ignored(paths, "dir/\n!dir/\ndir/*\n!dir/sub/"), ["dir/a"])

    def test_reopen_immediate_child(self):
        paths = ["dir/", "dir/a", "dir/keep", "dir/sub/keep"]
        self.assertEqual(ignored(paths, "dir/*\n!dir/keep\n!dir/sub/keep"),
                         ["dir/a", "dir/sub/keep"])

    def test_documented_allowlist(self):
        paths = ["a", "foo/", "foo/a", "foo/bar/", "foo/bar/x", "x/foo/bar"]
        self.assertEqual(ignored(paths, "/*\n!/foo\n/foo/*\n!/foo/bar"),
                         ["a", "foo/a", "x/foo/bar"])

    def test_component_wildcards(self):
        paths = ["a/b", "a/xy", "a/x/b", "a/.x", "x/a/b"]
        self.assertEqual(ignored(paths, "a/?"), ["a/b", "a/x/b"])
        self.assertEqual(ignored(paths, "a/*\n!a/x"), ["a/b", "a/xy", "a/.x"])
        self.assertEqual(ignored([".env", ".dir/a"], "*"), [".env", ".dir/a"])

    def test_recursive_stars(self):
        paths = ["a/b", "a/x/b", "a/x/y/b", "a/xb", "x/a/b"]
        self.assertEqual(ignored(paths, "a/**/b"), paths[:3])
        self.assertEqual(ignored(paths, "a/***/b"), paths[:3])
        self.assertEqual(ignored(["foo", "xfoo", "x/foo", "foo/a"], "**/foo"),
                         ["foo", "x/foo", "foo/a"])
        self.assertEqual(ignored(["abc/", "abc/a", "abc/x/a", "x/abc/a"], "abc/**"),
                         ["abc/a", "abc/x/a"])

    def test_noncomponent_star_runs(self):
        paths = ["a/xb", "a/x/b", "a/b", "a/xyb"]
        self.assertEqual(ignored(paths, "a/**b"), ["a/xb", "a/b", "a/xyb"])

    def test_escaped_slashes(self):
        self.assertEqual(ignored(["foo", "x/foo", "a/x/foo"], r"**\/foo"),
                         ["x/foo", "a/x/foo"])
        self.assertEqual(ignored(["a/b", "a/x/b"], r"a\/**/b"), ["a/b", "a/x/b"])

    def test_literal_wildcards(self):
        paths = ["a*", "ab", "a?", "a[", "a\\"]
        self.assertEqual(ignored(paths, "a\\*\na\\?\na\\[\na\\\\"),
                         ["a*", "a?", "a[", "a\\"])

    def test_bracket_sets(self):
        paths = ["a", "b", "c", "-", "]", "A", "0"]
        cases = [("[a-b-c]", ["a", "b", "c", "-"]),
                 ("[]a]", ["a", "]"]), ("[A-Z]", ["A"]),
                 ("[!a-c]", ["-", "]", "A", "0"]),
                 ("[^a-c]", ["-", "]", "A", "0"]),
                 (r"[a\-c]", ["a", "c", "-"])]
        for rules, expected in cases:
            with self.subTest(rules=rules):
                self.assertEqual(ignored(paths, rules), expected)
        self.assertEqual(ignored(["a/b", "axb"], "a[/x]b"), ["axb"])

    def test_posix_classes(self):
        paths = [chr(i) for i in range(1, 128) if chr(i) not in "/."]
        predicates = {
            "alnum": lambda c: c.isalnum(), "alpha": lambda c: c.isalpha(),
            "blank": lambda c: c in " \t", "cntrl": lambda c: ord(c) < 32 or ord(c) == 127,
            "digit": lambda c: "0" <= c <= "9", "graph": lambda c: 33 <= ord(c) <= 126,
            "lower": lambda c: "a" <= c <= "z", "print": lambda c: 32 <= ord(c) <= 126,
            "punct": lambda c: 33 <= ord(c) <= 126 and not c.isalnum(),
            "space": lambda c: c in " \t\r\n\v\f", "upper": lambda c: "A" <= c <= "Z",
            "xdigit": lambda c: c in "0123456789abcdefABCDEF",
        }
        for name, predicate in predicates.items():
            with self.subTest(name=name):
                self.assertEqual(ignored(paths, "[[:" + name + ":]]"),
                                 [p for p in paths if predicate(p)])

    def test_deep_paths_do_not_require_recursion(self):
        path = "d/" * 1200 + "keep"
        self.assertEqual(ignored([path], "d/\n!keep"), [path])

    def test_repeated_stars_without_exponential_backtracking(self):
        path = "a" * 120 + "c"
        self.assertEqual(ignored([path], "*a" * 60 + "b"), [])


if __name__ == "__main__":
    unittest.main()
