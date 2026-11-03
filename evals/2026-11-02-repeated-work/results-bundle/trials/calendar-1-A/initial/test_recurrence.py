"""Local regression tests, including DATE adaptations of RFC 5545 examples."""

import unittest
from datetime import date, timedelta
from itertools import permutations

from recurrence import expand


class RecurrenceTests(unittest.TestCase):
    def test_daily_interval_and_inclusive_until(self):
        self.assertEqual(
            expand("2024-02-27", "UNTIL=20240302;INTERVAL=2;FREQ=DAILY"),
            ["2024-02-27", "2024-02-29", "2024-03-02"],
        )

    def test_daily_filters_count_occurrences_not_days(self):
        self.assertEqual(
            expand("2024-01-31", "FREQ=DAILY;COUNT=4;BYMONTHDAY=-1;BYMONTH=1,2"),
            ["2024-01-31", "2024-02-29", "2025-01-31", "2025-02-28"],
        )
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;INTERVAL=2;BYDAY=MO;COUNT=3"),
            ["2024-01-01", "2024-01-15", "2024-01-29"],
        )

    def test_daily_all_filters_and_duplicate_positions(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=3;BYMONTH=1;"
                   "BYMONTHDAY=1,15;BYDAY=MO;BYSETPOS=1,-1,1"),
            ["2024-01-01", "2024-01-15", "2029-01-01"],
        )

    def test_weekly_default_weekday(self):
        self.assertEqual(
            expand("1997-09-02", "FREQ=WEEKLY;INTERVAL=2;COUNT=4"),
            ["1997-09-02", "1997-09-16", "1997-09-30", "1997-10-14"],
        )

    def test_rfc_week_start_changes_interval_alignment(self):
        rule = "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU"
        self.assertEqual(expand("1997-08-05", rule),
                         ["1997-08-05", "1997-08-10", "1997-08-19", "1997-08-24"])
        self.assertEqual(expand("1997-08-05", rule + ";WKST=SU"),
                         ["1997-08-05", "1997-08-17", "1997-08-19", "1997-08-31"])

    def test_weekly_interval_across_year_boundary(self):
        self.assertEqual(
            expand("2023-12-31", "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=MO,SU;WKST=SU"),
            ["2023-12-31", "2024-01-01", "2024-01-14", "2024-01-15"],
        )

    def test_weekly_month_filter_precedes_setpos(self):
        self.assertEqual(
            expand("2024-01-31", "FREQ=WEEKLY;BYDAY=WE,FR;BYMONTH=1;"
                   "BYSETPOS=-1;UNTIL=20240209"),
            ["2024-01-31"],
        )

    def test_weekly_positions_before_start_clipping(self):
        self.assertEqual(
            expand("2024-01-03", "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYSETPOS=2,-1;COUNT=4"),
            ["2024-01-03", "2024-01-05", "2024-01-10", "2024-01-12"],
        )

    def test_monthly_default_skips_missing_days(self):
        self.assertEqual(
            expand("2024-01-31", "FREQ=MONTHLY;COUNT=5"),
            ["2024-01-31", "2024-03-31", "2024-05-31", "2024-07-31", "2024-08-31"],
        )

    def test_monthly_leap_days_and_century(self):
        self.assertEqual(
            expand("2096-02-29", "FREQ=MONTHLY;INTERVAL=12;COUNT=2"),
            ["2096-02-29", "2104-02-29"],
        )

    def test_rfc_invalid_monthdays_do_not_consume_count(self):
        self.assertEqual(
            expand("2007-01-15", "FREQ=MONTHLY;BYMONTHDAY=15,30;COUNT=5"),
            ["2007-01-15", "2007-01-30", "2007-02-15", "2007-03-15", "2007-03-30"],
        )

    def test_signed_monthdays(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=MONTHLY;BYMONTHDAY=-31;COUNT=4"),
            ["2024-01-01", "2024-03-01", "2024-05-01", "2024-07-01"],
        )
        self.assertEqual(
            expand("1997-09-30", "FREQ=MONTHLY;BYMONTHDAY=+1,-1;COUNT=5"),
            ["1997-09-30", "1997-10-01", "1997-10-31", "1997-11-01", "1997-11-30"],
        )

    def test_rfc_signed_ordinal_weekdays(self):
        self.assertEqual(
            expand("1997-09-07", "FREQ=MONTHLY;INTERVAL=2;COUNT=6;BYDAY=+1SU,-1SU"),
            ["1997-09-07", "1997-09-28", "1997-11-02", "1997-11-30", "1998-01-04", "1998-01-25"],
        )
        self.assertEqual(
            expand("1997-09-22", "FREQ=MONTHLY;COUNT=3;BYDAY=-2MO"),
            ["1997-09-22", "1997-10-20", "1997-11-17"],
        )

    def test_fifth_weekday_skips_months(self):
        self.assertEqual(
            expand("2024-01-29", "FREQ=MONTHLY;COUNT=3;BYDAY=5MO"),
            ["2024-01-29", "2024-04-29", "2024-07-29"],
        )

    def test_rfc_monthday_and_weekday_intersection(self):
        self.assertEqual(
            expand("1997-09-13", "FREQ=MONTHLY;COUNT=4;BYDAY=SA;BYMONTHDAY=7,8,9,10,11,12,13"),
            ["1997-09-13", "1997-10-11", "1997-11-08", "1997-12-13"],
        )

    def test_ordinal_is_relative_to_month_before_intersection(self):
        self.assertEqual(
            expand("2024-01-08", "FREQ=MONTHLY;COUNT=4;BYDAY=2MO;BYMONTHDAY=8,9,10,11"),
            ["2024-01-08", "2024-03-11", "2024-04-08", "2024-06-10"],
        )

    def test_rfc_monthly_positions(self):
        self.assertEqual(
            expand("1997-09-04", "FREQ=MONTHLY;COUNT=3;BYDAY=TU,WE,TH;BYSETPOS=3"),
            ["1997-09-04", "1997-10-07", "1997-11-06"],
        )
        self.assertEqual(
            expand("1997-09-29", "FREQ=MONTHLY;COUNT=4;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2"),
            ["1997-09-29", "1997-10-30", "1997-11-27", "1997-12-30"],
        )

    def test_monthly_positions_before_start_clipping(self):
        self.assertEqual(
            expand("2024-01-08", "FREQ=MONTHLY;COUNT=4;BYDAY=MO;BYSETPOS=2,-1"),
            ["2024-01-08", "2024-01-29", "2024-02-12", "2024-02-26"],
        )

    def test_positions_before_until_clipping(self):
        self.assertEqual(
            expand("2023-12-29", "FREQ=MONTHLY;UNTIL=20240124;"
                   "BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1"),
            ["2023-12-29"],
        )
        self.assertEqual(
            expand("2024-01-05", "FREQ=WEEKLY;UNTIL=20240110;BYDAY=MO,WE,FR;BYSETPOS=-1"),
            ["2024-01-05"],
        )

    def test_overlapping_selectors_are_distinct_before_positions(self):
        self.assertEqual(
            expand("2024-01-08", "FREQ=MONTHLY;COUNT=4;BYDAY=MO,1MO,-1FR,MO;BYSETPOS=2,-1,2,99"),
            ["2024-01-08", "2024-01-29", "2024-02-12", "2024-02-26"],
        )
        self.assertEqual(
            expand("2024-01-31", "FREQ=MONTHLY;COUNT=3;BYMONTHDAY=31,-1;BYSETPOS=1,-1"),
            ["2024-01-31", "2024-02-29", "2024-03-31"],
        )

    def test_out_of_range_positions_skip_periods(self):
        self.assertEqual(
            expand("2024-01-29", "FREQ=MONTHLY;COUNT=3;BYDAY=MO;BYSETPOS=5"),
            ["2024-01-29", "2024-04-29", "2024-07-29"],
        )

    def test_arbitrary_rule_part_order(self):
        parts = ("FREQ=MONTHLY", "COUNT=3", "BYMONTH=1,2", "BYMONTHDAY=-1", "INTERVAL=2")
        for ordering in permutations(parts):
            with self.subTest(ordering=ordering):
                self.assertEqual(expand("2024-01-31", ";".join(ordering)),
                                 ["2024-01-31", "2025-01-31", "2026-01-31"])

    def test_recurrence_set_exclusions_and_limit_preserve_inputs(self):
        rdates = ["2024-02-01", "2023-12-25", "2024-01-02", "2024-01-02"]
        exdates = ["2024-01-01", "2024-01-02", "2024-02-01", "2025-01-01"]
        original = (rdates[:], exdates[:])
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=3", rdates, exdates, limit=2),
            ["2023-12-25", "2024-01-03"],
        )
        self.assertEqual((rdates, exdates), original)

    def test_exclusions_do_not_extend_rrule_count(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=3", exdates=["2024-01-02"]),
            ["2024-01-01", "2024-01-03"],
        )

    def test_rdates_outside_until_and_count(self):
        for rule in ("FREQ=DAILY;COUNT=1", "FREQ=DAILY;UNTIL=20240101"):
            with self.subTest(rule=rule):
                self.assertEqual(
                    expand("2024-01-01", rule, rdates=["2023-01-01", "2025-01-01"]),
                    ["2023-01-01", "2024-01-01", "2025-01-01"],
                )

    def test_limit_fills_after_exclusions(self):
        self.assertEqual(
            expand("2024-01-01", "FREQ=DAILY;COUNT=5",
                   exdates=["2024-01-01", "2024-01-02"], limit=2),
            ["2024-01-03", "2024-01-04"],
        )

    def test_empty_results_and_zero_limit(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1",
                                exdates=["2024-01-01"]), [])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=2",
                                rdates=["2023-01-01"], limit=0), [])

    def test_default_limit_and_long_rule_prefix(self):
        start = date(2024, 1, 1)
        expected = [(start + timedelta(days=offset)).isoformat() for offset in range(100)]
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1000000"), expected)

    def test_date_range_edges(self):
        self.assertEqual(expand("0001-01-01", "FREQ=WEEKLY;WKST=SU;COUNT=2"),
                         ["0001-01-01", "0001-01-08"])
        for frequency in ("DAILY", "WEEKLY", "MONTHLY"):
            with self.subTest(frequency=frequency):
                self.assertEqual(expand("9999-12-31", "FREQ=" + frequency + ";UNTIL=99991231"),
                                 ["9999-12-31"])


if __name__ == "__main__":
    unittest.main()
