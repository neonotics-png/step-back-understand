"""Local regression tests: python3 -m unittest -v.

RFC examples from docs/rfc5545.txt section 3.8.5.3 are adapted to DATE
values; additional cases exercise set assembly and period boundaries.
"""

import unittest
from datetime import date, timedelta
from itertools import permutations

from recurrence import expand


class RFCExamples(unittest.TestCase):
    def test_week_start_changes_biweekly_dates(self):
        rule = "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU;WKST="
        for week_start, days in (
            ("MO", [5, 10, 19, 24]),
            ("SU", [5, 17, 19, 31]),
        ):
            with self.subTest(week_start=week_start):
                self.assertEqual(
                    expand("1997-08-05", rule + week_start),
                    [f"1997-08-{day:02d}" for day in days],
                )

    def test_rfc_monthly_examples(self):
        cases = [
            ("1997-09-05", "COUNT=10;BYDAY=1FR", [
                "1997-09-05", "1997-10-03", "1997-11-07", "1997-12-05",
                "1998-01-02", "1998-02-06", "1998-03-06", "1998-04-03",
                "1998-05-01", "1998-06-05",
            ]),
            ("1997-09-07", "INTERVAL=2;COUNT=10;BYDAY=+1SU,-1SU", [
                "1997-09-07", "1997-09-28", "1997-11-02", "1997-11-30",
                "1998-01-04", "1998-01-25", "1998-03-01", "1998-03-29",
                "1998-05-03", "1998-05-31",
            ]),
            ("1997-09-22", "COUNT=6;BYDAY=-2MO", [
                "1997-09-22", "1997-10-20", "1997-11-17", "1997-12-22",
                "1998-01-19", "1998-02-16",
            ]),
            ("1997-09-30", "COUNT=10;BYMONTHDAY=1,-1", [
                "1997-09-30", "1997-10-01", "1997-10-31", "1997-11-01",
                "1997-11-30", "1997-12-01", "1997-12-31", "1998-01-01",
                "1998-01-31", "1998-02-01",
            ]),
            ("1997-09-10", "INTERVAL=18;COUNT=10;BYMONTHDAY=10,11,12,13,14,15", [
                "1997-09-10", "1997-09-11", "1997-09-12", "1997-09-13",
                "1997-09-14", "1997-09-15", "1999-03-10", "1999-03-11",
                "1999-03-12", "1999-03-13",
            ]),
            ("1997-09-04", "COUNT=3;BYDAY=TU,WE,TH;BYSETPOS=3", [
                "1997-09-04", "1997-10-07", "1997-11-06",
            ]),
            ("1997-09-29", "COUNT=7;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2", [
                "1997-09-29", "1997-10-30", "1997-11-27", "1997-12-30",
                "1998-01-29", "1998-02-26", "1998-03-30",
            ]),
            ("2007-01-15", "COUNT=5;BYMONTHDAY=15,30", [
                "2007-01-15", "2007-01-30", "2007-02-15",
                "2007-03-15", "2007-03-30",
            ]),
        ]
        for start, parts, expected in cases:
            with self.subTest(rule=parts):
                self.assertEqual(expand(start, "FREQ=MONTHLY;" + parts), expected)


class PeriodSemantics(unittest.TestCase):
    def test_daily_interval_and_inclusive_until(self):
        self.assertEqual(
            expand("2024-02-27", "UNTIL=20240302;INTERVAL=2;FREQ=DAILY"),
            ["2024-02-27", "2024-02-29", "2024-03-02"],
        )

    def test_daily_count_counts_matches_not_days(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=3;BYDAY=MO"),
            ["2024-01-01", "2024-01-08", "2024-01-15"],
        )

    def test_daily_filters_do_not_reset_interval(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;INTERVAL=2;COUNT=3;BYDAY=MO"),
            ["2024-01-01", "2024-01-15", "2024-01-29"],
        )

    def test_daily_signed_month_days_and_month_filter(self):
        self.assertEqual(
            expand("2023-12-31", "FREQ=DAILY;BYMONTHDAY=-1;BYMONTH=2,12;COUNT=3"),
            ["2023-12-31", "2024-02-29", "2024-12-31"],
        )

    def test_daily_positions_are_per_day_and_deduplicated(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;BYDAY=MO;BYSETPOS=1,-1,2;COUNT=3"),
            ["2024-01-01", "2024-01-08", "2024-01-15"],
        )

    def test_monthly_default_skips_short_months_without_drift(self):
        self.assertEqual(
            expand("2024-01-31", "FREQ=MONTHLY;COUNT=5"),
            ["2024-01-31", "2024-03-31", "2024-05-31", "2024-07-31", "2024-08-31"],
        )

    def test_monthly_default_leap_day_and_interval(self):
        self.assertEqual(
            expand("2024-02-29", "FREQ=MONTHLY;INTERVAL=12;COUNT=3"),
            ["2024-02-29", "2028-02-29", "2032-02-29"],
        )

    def test_monthly_month_filter_preserves_interval(self):
        self.assertEqual(
            expand("2024-01-31", "FREQ=MONTHLY;INTERVAL=2;BYMONTH=1,2,3;COUNT=4"),
            ["2024-01-31", "2024-03-31", "2025-01-31", "2025-03-31"],
        )

    def test_weekly_default_day_and_week_start(self):
        self.assertEqual(
            expand("2023-12-31", "FREQ=WEEKLY;INTERVAL=2;COUNT=3;WKST=WE"),
            ["2023-12-31", "2024-01-14", "2024-01-28"],
        )

    def test_default_week_start_is_monday(self):
        self.assertEqual(
            expand("1997-08-05", "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU"),
            ["1997-08-05", "1997-08-10", "1997-08-19", "1997-08-24"],
        )

    def test_weekly_month_filter_applies_to_individual_dates(self):
        expected = ["2024-01-31"] + [f"2024-02-{day:02d}" for day in
                    [2, 5, 7, 9, 12, 14, 16, 19, 21, 23, 26, 28]]
        self.assertEqual(
            expand("2024-01-31", "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYMONTH=1,2;UNTIL=20240310"),
            expected,
        )

    def test_weekly_positions_before_start_clipping(self):
        self.assertEqual(
            expand("2024-01-03", "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYSETPOS=2,-1;COUNT=4"),
            ["2024-01-03", "2024-01-05", "2024-01-10", "2024-01-12"],
        )

    def test_weekly_positions_before_until_clipping(self):
        self.assertEqual(
            expand("2024-01-05", "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYSETPOS=-1;UNTIL=20240110"),
            ["2024-01-05"],
        )

    def test_monthly_positions_before_until_clipping(self):
        self.assertEqual(
            expand("2024-01-31", "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;UNTIL=20240220"),
            ["2024-01-31"],
        )

    def test_month_day_and_weekday_intersection(self):
        self.assertEqual(
            expand("2024-09-13", "FREQ=MONTHLY;BYDAY=FR;BYMONTHDAY=13;COUNT=3"),
            ["2024-09-13", "2024-12-13", "2025-06-13"],
        )

    def test_ordinal_is_relative_to_month_not_filtered_days(self):
        self.assertEqual(
            expand("2024-01-08", "FREQ=MONTHLY;BYDAY=2MO;BYMONTHDAY=8,9,10,11,12,13,14;COUNT=3"),
            ["2024-01-08", "2024-02-12", "2024-03-11"],
        )

    def test_missing_fifth_weekdays_do_not_consume_count(self):
        self.assertEqual(
            expand("2024-01-29", "FREQ=MONTHLY;BYDAY=5MO;COUNT=3"),
            ["2024-01-29", "2024-04-29", "2024-07-29"],
        )

    def test_invalid_signed_days_are_ignored_before_positions(self):
        self.assertEqual(
            expand("2024-01-31", "FREQ=MONTHLY;BYMONTHDAY=-31,30,31;BYSETPOS=-1;COUNT=3"),
            ["2024-01-31", "2024-03-31", "2024-04-30"],
        )

    def test_duplicate_selectors_do_not_consume_count_or_positions(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=MONTHLY;BYMONTHDAY=1,1,-31;BYDAY=MO,1MO;BYSETPOS=1,-1;COUNT=3"),
            ["2024-01-01", "2024-04-01", "2024-07-01"],
        )

    def test_multiple_positions_are_chronological_and_distinct(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=MONTHLY;BYMONTHDAY=1,15,-1;BYSETPOS=-1,1,3,99;COUNT=5"),
            ["2024-01-01", "2024-01-31", "2024-02-01", "2024-02-29", "2024-03-01"],
        )

    def test_date_range_boundaries(self):
        for frequency in ("DAILY", "WEEKLY", "MONTHLY"):
            with self.subTest(frequency=frequency):
                self.assertEqual(expand("9999-12-31", f"FREQ={frequency};UNTIL=99991231"),
                                 ["9999-12-31"])
        self.assertEqual(expand("0001-01-01", "FREQ=WEEKLY;WKST=SU;COUNT=2"),
                         ["0001-01-01", "0001-01-08"])


class RecurrenceSet(unittest.TestCase):
    def test_union_exclusions_limit_and_input_preservation(self):
        rdates = ["2025-01-01", "2023-12-31", "2024-01-02", "2023-12-31"]
        exdates = ["2024-01-01", "2024-01-02", "2023-12-31"]
        before = (rdates[:], exdates[:])
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=3", rdates, exdates, 2),
            ["2024-01-03", "2025-01-01"],
        )
        self.assertEqual((rdates, exdates), before)

    def test_earlier_rdates_are_sorted_before_limiting(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=3",
                   ["2024-01-10", "2023-01-01", "2022-01-01"], limit=3),
            ["2022-01-01", "2023-01-01", "2024-01-01"],
        )

    def test_future_rdates_do_not_stop_generation_early(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=5",
                   ["2025-01-01", "2026-01-01"], ["2024-01-01"], 2),
            ["2024-01-02", "2024-01-03"],
        )

    def test_exclusions_do_not_extend_count(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=3", exdates=["2024-01-02"]),
            ["2024-01-01", "2024-01-03"],
        )

    def test_empty_and_zero_limit(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1",
                                exdates=["2024-01-01"]), [])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=3", limit=0), [])

    def test_default_limit_is_not_an_implicit_count(self):
        first = date(2024, 1, 1)
        exclusions = [(first + timedelta(days=n)).isoformat() for n in range(110)]
        result = expand("2024-01-01", "FREQ=DAILY;UNTIL=20241231", exdates=exclusions)
        self.assertEqual(result, [(first + timedelta(days=n)).isoformat()
                                  for n in range(110, 210)])

    def test_large_count_can_return_small_prefix(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1000000000", limit=2),
                         ["2024-01-01", "2024-01-02"])

    def test_rule_part_order_is_irrelevant(self):
        parts = ["FREQ=MONTHLY", "COUNT=3", "BYDAY=MO,TU,WE,TH,FR", "BYSETPOS=-1"]
        for ordering in permutations(parts):
            self.assertEqual(expand("2024-01-31", ";".join(ordering)),
                             ["2024-01-31", "2024-02-29", "2024-03-29"])

    def test_limit_is_a_prefix_of_the_completed_set(self):
        arguments = ("2024-01-31", "FREQ=MONTHLY;BYMONTHDAY=1,-1;COUNT=12",
                     ["2023-12-31", "2026-01-01"], ["2024-01-31", "2024-02-01"])
        full = expand(*arguments, limit=100)
        for limit in range(15):
            self.assertEqual(expand(*arguments, limit=limit), full[:limit])


if __name__ == "__main__":
    unittest.main()
