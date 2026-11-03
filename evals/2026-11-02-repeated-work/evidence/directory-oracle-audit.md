# Post-freeze directory-reference diagnostic

The first clean normal and skill artifacts both passed 27/30 frozen ignore scenarios and disagreed only on `reopen-parent`, `starstar-tail`, and `negated-descendants`.

Direct Git inspection reproduced the frozen result when querying the original trailing-slash strings. But the task says the slash *denotes a directory*. Querying the same existing directories with the marker stripped changes those three results. In particular, `abc/**` does not ignore `abc` itself, though `git check-ignore abc/` reports a match; the supplied Git manual says it matches everything inside. `git status --ignored --untracked-files=all` also shows the re-included children as untracked rather than ignored.

This is an ambiguity between the adapter's declared representation and literal Git query behavior, not evidence of three independent agent bugs. It affects all arms equally but can mask real differences in whole-task pass counts.

Frozen cases, checks, skill, budgets and schedule remain byte-identical. All original scores are retained. A marker-normalized diagnostic may be shown explicitly as post-hoc sensitivity analysis; it cannot satisfy the predeclared primary gate or retroactively validate this part of the experiment. Calendar and the twelve new nested-ignore scenarios are unaffected by this particular discrepancy. Transfer still retains the original regression suite, including the flagged cases.

Evidence: directory-oracle-audit.json records both exact expected outputs and existing oracle repository paths. No diagnostic feedback is supplied to any subject.
