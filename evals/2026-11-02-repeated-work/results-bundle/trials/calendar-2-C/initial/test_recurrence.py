"""Local regression tests, including DATE adaptations of RFC 5545 examples."""

import unittest
from itertools import permutations

from recurrence import expand


class RecurrenceTests(unittest.TestCase):
    def test_rfc_examples(self):
        # Section 3.8.5.3: retain the calendar dates from the timed examples.
        cases = [
            ("1997-09-02", "FREQ=WEEKLY;INTERVAL=2;COUNT=8;WKST=SU;BYDAY=TU,TH",
             "1997-09-02 1997-09-04 1997-09-16 1997-09-18 1997-09-30 "
             "1997-10-02 1997-10-14 1997-10-16"),
            ("1997-09-05", "FREQ=MONTHLY;COUNT=10;BYDAY=1FR",
             "1997-09-05 1997-10-03 1997-11-07 1997-12-05 1998-01-02 "
             "1998-02-06 1998-03-06 1998-04-03 1998-05-01 1998-06-05"),
            ("1997-09-07", "FREQ=MONTHLY;INTERVAL=2;COUNT=10;BYDAY=1SU,-1SU",
             "1997-09-07 1997-09-28 1997-11-02 1997-11-30 1998-01-04 "
             "1998-01-25 1998-03-01 1998-03-29 1998-05-03 1998-05-31"),
            ("1997-09-22", "FREQ=MONTHLY;COUNT=6;BYDAY=-2MO",
             "1997-09-22 1997-10-20 1997-11-17 1997-12-22 1998-01-19 1998-02-16"),
            ("1997-09-30", "FREQ=MONTHLY;COUNT=10;BYMONTHDAY=1,-1",
             "1997-09-30 1997-10-01 1997-10-31 1997-11-01 1997-11-30 "
             "1997-12-01 1997-12-31 1998-01-01 1998-01-31 1998-02-01"),
            ("1997-09-10", "FREQ=MONTHLY;INTERVAL=18;COUNT=10;BYMONTHDAY=10,11,12,13,14,15",
             "1997-09-10 1997-09-11 1997-09-12 1997-09-13 1997-09-14 "
             "1997-09-15 1999-03-10 1999-03-11 1999-03-12 1999-03-13"),
            ("1997-09-04", "FREQ=MONTHLY;COUNT=3;BYDAY=TU,WE,TH;BYSETPOS=3",
             "1997-09-04 1997-10-07 1997-11-06"),
            ("1997-09-29", "FREQ=MONTHLY;COUNT=7;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2",
             "1997-09-29 1997-10-30 1997-11-27 1997-12-30 1998-01-29 1998-02-26 1998-03-30"),
            ("2007-01-15", "FREQ=MONTHLY;BYMONTHDAY=15,30;COUNT=5",
             "2007-01-15 2007-01-30 2007-02-15 2007-03-15 2007-03-30"),
        ]
        for start, rule, expected in cases:
            with self.subTest(rule=rule):
                self.assertEqual(expand(start, rule), expected.split())

    def test_daily_defaults_and_inclusive_until(self):
        self.assertEqual(expand("2024-02-28", "FREQ=DAILY;UNTIL=20240301"),
                         ["2024-02-28", "2024-02-29", "2024-03-01"])
        self.assertEqual(expand("2024-02-28", "FREQ=DAILY;INTERVAL=2;COUNT=3"),
                         ["2024-02-28", "2024-03-01", "2024-03-03"])

    def test_weekly_default_day(self):
        self.assertEqual(expand("2023-12-31", "FREQ=WEEKLY;INTERVAL=2;COUNT=3"),
                         ["2023-12-31", "2024-01-14", "2024-01-28"])

    def test_week_start_changes_interval_groups(self):
        rule = "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU"
        self.assertEqual(expand("1997-08-05", rule),
                         ["1997-08-05", "1997-08-10", "1997-08-19", "1997-08-24"])
        self.assertEqual(expand("1997-08-05", rule + ";WKST=SU"),
                         ["1997-08-05", "1997-08-17", "1997-08-19", "1997-08-31"])

    def test_monthly_default_skips_short_months(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;COUNT=5"),
                         ["2024-01-31", "2024-03-31", "2024-05-31", "2024-07-31", "2024-08-31"])

    def test_leap_days_and_gregorian_century(self):
        self.assertEqual(expand("2096-02-29", "FREQ=MONTHLY;BYMONTH=2;COUNT=3"),
                         ["2096-02-29", "2104-02-29", "2108-02-29"])

    def test_daily_filters_do_not_consume_count(self):
        rule = "FREQ=DAILY;COUNT=4;BYMONTH=1,2,3;BYMONTHDAY=-1;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=1"
        self.assertEqual(expand("2024-01-31", rule),
                         ["2024-01-31", "2024-02-29", "2025-01-31", "2025-02-28"])

    def test_daily_interval_stays_anchored_when_filtered(self):
        rule = "FREQ=DAILY;INTERVAL=2;BYDAY=MO;COUNT=3"
        self.assertEqual(expand("2024-01-01", rule),
                         ["2024-01-01", "2024-01-15", "2024-01-29"])

    def test_monthday_weekday_intersection(self):
        rule = "FREQ=MONTHLY;BYMONTHDAY=13;BYDAY=FR;COUNT=4"
        self.assertEqual(expand("2023-01-13", rule),
                         ["2023-01-13", "2023-10-13", "2024-09-13", "2024-12-13"])

    def test_ordinal_weekdays_refer_to_month_before_intersection(self):
        rule = "FREQ=MONTHLY;BYDAY=+2MO;BYMONTHDAY=8,9,10,11,12,13,14;COUNT=3"
        self.assertEqual(expand("2024-01-08", rule),
                         ["2024-01-08", "2024-02-12", "2024-03-11"])

    def test_missing_fifth_weekday_skips_month(self):
        self.assertEqual(expand("2024-01-29", "FREQ=MONTHLY;BYDAY=5MO;COUNT=3"),
                         ["2024-01-29", "2024-04-29", "2024-07-29"])

    def test_monthly_setpos_uses_full_first_period(self):
        rule = "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=1,-1;COUNT=4"
        self.assertEqual(expand("2024-01-31", rule),
                         ["2024-01-31", "2024-02-01", "2024-02-29", "2024-03-01"])

    def test_until_does_not_shorten_setpos_period(self):
        rule = "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;UNTIL=20240315"
        self.assertEqual(expand("2024-01-31", rule), ["2024-01-31", "2024-02-29"])
        rule = "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYSETPOS=-1;UNTIL=20240110"
        self.assertEqual(expand("2024-01-05", rule), ["2024-01-05"])

    def test_weekly_setpos_uses_full_first_period(self):
        rule = "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYSETPOS=1,-1;COUNT=3"
        self.assertEqual(expand("2024-01-05", rule),
                         ["2024-01-05", "2024-01-08", "2024-01-12"])

    def test_weekly_month_filter_precedes_setpos(self):
        rule = "FREQ=WEEKLY;BYMONTH=1;BYDAY=MO,WE,FR;BYSETPOS=-1;UNTIL=20240210"
        self.assertEqual(expand("2024-01-31", rule), ["2024-01-31"])

    def test_setpos_ignores_invalid_dates_and_out_of_range_positions(self):
        rule = "FREQ=MONTHLY;BYMONTHDAY=29,30,31;BYSETPOS=-1,4;COUNT=4"
        self.assertEqual(expand("2024-01-31", rule),
                         ["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30"])

    def test_duplicate_candidates_and_positions_do_not_consume_count(self):
        rule = "FREQ=MONTHLY;BYMONTHDAY=1,1;BYDAY=MO,TU,WE,TH,FR,SA,SU,1MO;BYSETPOS=1,-1,1;COUNT=3"
        self.assertEqual(expand("2024-01-01", rule),
                         ["2024-01-01", "2024-02-01", "2024-03-01"])

    def test_negative_monthdays_and_month_filter(self):
        rule = "FREQ=MONTHLY;BYMONTHDAY=-31,-1;BYMONTH=1,2;COUNT=6"
        self.assertEqual(expand("2024-01-01", rule),
                         ["2024-01-01", "2024-01-31", "2024-02-29", "2025-01-01", "2025-01-31", "2025-02-28"])

    def test_arbitrary_part_order(self):
        parts = ["FREQ=MONTHLY", "COUNT=3", "BYDAY=MO,TU,WE,TH,FR", "BYSETPOS=-1"]
        for ordering in permutations(parts):
            with self.subTest(ordering=ordering):
                self.assertEqual(expand("2024-01-31", ";".join(ordering)),
                                 ["2024-01-31", "2024-02-29", "2024-03-29"])

    def test_union_exclusion_limit_and_input_preservation(self):
        rdates = ["2023-12-01", "2024-01-02", "2025-01-01", "2023-12-01"]
        exdates = ["2024-01-01", "2024-01-02", "2025-01-01"]
        original = (rdates[:], exdates[:])
        rule = "FREQ=DAILY;COUNT=4"
        self.assertEqual(expand("2024-01-01", rule, rdates, exdates, limit=2),
                         ["2023-12-01", "2024-01-03"])
        self.assertEqual((rdates, exdates), original)
        self.assertEqual(expand("2024-01-01", rule, rdates, exdates, limit=20),
                         ["2023-12-01", "2024-01-03", "2024-01-04"])

    def test_rdate_outside_rule_bounds(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;UNTIL=20240101",
                                ["2023-01-01", "2025-01-01"]),
                         ["2023-01-01", "2024-01-01", "2025-01-01"])

    def test_count_is_not_replenished_after_exclusions(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=2",
                                exdates=["2024-01-01", "2024-01-02"]), [])

    def test_zero_and_default_limits(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=2", limit=0), [])
        result = expand("2024-01-01", "FREQ=DAILY;COUNT=101")
        self.assertEqual(len(result), 100)
        self.assertEqual(result[-1], "2024-04-09")

    def test_date_range_boundaries(self):
        for frequency in ("DAILY", "WEEKLY", "MONTHLY"):
            with self.subTest(frequency=frequency):
                self.assertEqual(expand("9999-12-31", f"FREQ={frequency};UNTIL=99991231"),
                                 ["9999-12-31"])
                self.assertEqual(expand("0001-01-01", f"FREQ={frequency};COUNT=1;WKST=SU"),
                                 ["0001-01-01"])


if __name__ == "__main__":
    unittest.main()
