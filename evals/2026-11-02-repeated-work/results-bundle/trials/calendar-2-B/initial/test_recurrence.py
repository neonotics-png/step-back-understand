"""Local regression tests; RFC examples are adapted to DATE values."""

import unittest
from itertools import permutations

from recurrence import expand


class RecurrenceTests(unittest.TestCase):
    def check(self, start, rule, expected, **kwargs):
        self.assertEqual(expand(start, rule, **kwargs), expected.split())

    def test_daily_defaults_and_interval(self):
        self.check("2024-02-28", "FREQ=DAILY;COUNT=3",
                   "2024-02-28 2024-02-29 2024-03-01")
        self.check("2024-12-30", "FREQ=DAILY;COUNT=3;INTERVAL=2",
                   "2024-12-30 2025-01-01 2025-01-03")

    def test_until_is_inclusive_and_need_not_match(self):
        for until in ("20240105", "20240106"):
            with self.subTest(until=until):
                self.check("2024-01-01", "FREQ=DAILY;INTERVAL=2;UNTIL=" + until,
                           "2024-01-01 2024-01-03 2024-01-05")

    def test_count_counts_matches_not_daily_periods(self):
        self.check("2024-01-01", "FREQ=DAILY;COUNT=3;BYDAY=MO",
                   "2024-01-01 2024-01-08 2024-01-15")
        self.check("2024-02-29", "FREQ=DAILY;COUNT=3;BYMONTH=2;BYMONTHDAY=29",
                   "2024-02-29 2028-02-29 2032-02-29")

    def test_daily_filters_intersect(self):
        self.check("2024-01-01",
                   "FREQ=DAILY;COUNT=4;BYMONTH=1,2;BYMONTHDAY=1,-1;BYDAY=MO,WE,TH",
                   "2024-01-01 2024-01-31 2024-02-01 2024-02-29")

    def test_daily_positions_are_per_day(self):
        self.check("2024-01-01", "FREQ=DAILY;COUNT=3;BYDAY=MO;BYSETPOS=1,-1,2",
                   "2024-01-01 2024-01-08 2024-01-15")

    def test_weekly_default_weekday(self):
        self.check("2024-12-31", "FREQ=WEEKLY;INTERVAL=2;COUNT=3",
                   "2024-12-31 2025-01-14 2025-01-28")

    def test_rfc_week_start_changes_interval_alignment(self):
        rule = "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU"
        self.check("1997-08-05", rule, "1997-08-05 1997-08-10 1997-08-19 1997-08-24")
        self.check("1997-08-05", rule + ";WKST=MO",
                   "1997-08-05 1997-08-10 1997-08-19 1997-08-24")
        self.check("1997-08-05", rule + ";WKST=SU",
                   "1997-08-05 1997-08-17 1997-08-19 1997-08-31")

    def test_rfc_weekly_expansion(self):
        self.check("1997-09-02", "FREQ=WEEKLY;INTERVAL=2;COUNT=8;WKST=SU;BYDAY=TU,TH",
                   "1997-09-02 1997-09-04 1997-09-16 1997-09-18 "
                   "1997-09-30 1997-10-02 1997-10-14 1997-10-16")

    def test_weekly_month_filter_on_each_date(self):
        self.check("2024-01-31", "FREQ=WEEKLY;COUNT=3;BYDAY=WE,TH;BYMONTH=1,3",
                   "2024-01-31 2024-03-06 2024-03-07")
        self.check("2024-02-01", "FREQ=WEEKLY;COUNT=2;BYMONTH=2;BYDAY=WE,TH;BYSETPOS=1",
                   "2024-02-01 2024-02-07")

    def test_weekly_positions_use_full_week_before_bounds(self):
        self.check("2024-01-09", "FREQ=WEEKLY;COUNT=3;BYDAY=MO,TU;BYSETPOS=2",
                   "2024-01-09 2024-01-16 2024-01-23")
        self.check("2024-01-05", "FREQ=WEEKLY;UNTIL=20240110;BYDAY=MO,FR;BYSETPOS=-1",
                   "2024-01-05")

    def test_monthly_default_skips_short_months(self):
        self.check("2024-01-31", "FREQ=MONTHLY;COUNT=6",
                   "2024-01-31 2024-03-31 2024-05-31 2024-07-31 2024-08-31 2024-10-31")
        self.check("2024-02-29", "FREQ=MONTHLY;COUNT=3;BYMONTH=2",
                   "2024-02-29 2028-02-29 2032-02-29")

    def test_rfc_monthly_invalid_dates_do_not_count(self):
        self.check("2007-01-15", "FREQ=MONTHLY;BYMONTHDAY=15,30;COUNT=5",
                   "2007-01-15 2007-01-30 2007-02-15 2007-03-15 2007-03-30")

    def test_rfc_monthly_ordinal_weekdays(self):
        self.check("1997-09-05", "FREQ=MONTHLY;COUNT=6;BYDAY=+1FR",
                   "1997-09-05 1997-10-03 1997-11-07 1997-12-05 1998-01-02 1998-02-06")
        self.check("1997-09-22", "FREQ=MONTHLY;COUNT=6;BYDAY=-2MO",
                   "1997-09-22 1997-10-20 1997-11-17 1997-12-22 1998-01-19 1998-02-16")
        self.check("1997-09-07", "FREQ=MONTHLY;INTERVAL=2;COUNT=6;BYDAY=1SU,-1SU",
                   "1997-09-07 1997-09-28 1997-11-02 1997-11-30 1998-01-04 1998-01-25")

    def test_monthly_fifth_weekday_skips_empty_months(self):
        self.check("2024-01-29", "FREQ=MONTHLY;COUNT=3;BYDAY=5MO",
                   "2024-01-29 2024-04-29 2024-07-29")

    def test_mixed_ordinal_and_nonordinal_weekdays(self):
        self.check("2024-01-01", "FREQ=MONTHLY;COUNT=6;BYDAY=MO,-1FR",
                   "2024-01-01 2024-01-08 2024-01-15 2024-01-22 2024-01-26 2024-01-29")

    def test_rfc_negative_month_days(self):
        self.check("1997-09-30", "FREQ=MONTHLY;COUNT=6;BYMONTHDAY=1,-1",
                   "1997-09-30 1997-10-01 1997-10-31 1997-11-01 1997-11-30 1997-12-01")
        self.check("1997-09-28", "FREQ=MONTHLY;COUNT=6;BYMONTHDAY=-3",
                   "1997-09-28 1997-10-29 1997-11-28 1997-12-29 1998-01-29 1998-02-26")

    def test_rfc_month_days_and_weekdays_intersect(self):
        self.check("1997-09-13", "FREQ=MONTHLY;COUNT=4;BYDAY=SA;BYMONTHDAY=7,8,9,10,11,12,13",
                   "1997-09-13 1997-10-11 1997-11-08 1997-12-13")

    def test_ordinal_is_relative_to_month_not_filtered_days(self):
        self.check("2024-01-08", "FREQ=MONTHLY;COUNT=3;BYDAY=2MO;BYMONTHDAY=8,9,10,11,12,13,14",
                   "2024-01-08 2024-02-12 2024-03-11")

    def test_rfc_large_month_interval(self):
        self.check("1997-09-10", "FREQ=MONTHLY;INTERVAL=18;COUNT=10;BYMONTHDAY=10,11,12,13,14,15",
                   "1997-09-10 1997-09-11 1997-09-12 1997-09-13 1997-09-14 1997-09-15 "
                   "1999-03-10 1999-03-11 1999-03-12 1999-03-13")

    def test_month_filter_preserves_interval_phase(self):
        self.check("2024-01-31", "FREQ=MONTHLY;INTERVAL=2;COUNT=3;BYMONTH=1,2,3",
                   "2024-01-31 2024-03-31 2025-01-31")

    def test_rfc_monthly_set_positions(self):
        self.check("1997-09-04", "FREQ=MONTHLY;COUNT=3;BYDAY=TU,WE,TH;BYSETPOS=3",
                   "1997-09-04 1997-10-07 1997-11-06")
        self.check("1997-09-29", "FREQ=MONTHLY;COUNT=4;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2",
                   "1997-09-29 1997-10-30 1997-11-27 1997-12-30")

    def test_monthly_positions_use_full_month_before_bounds(self):
        self.check("2024-01-17", "FREQ=MONTHLY;COUNT=3;BYMONTHDAY=1,17,31;BYSETPOS=2",
                   "2024-01-17 2024-02-17 2024-03-17")
        self.check("2024-01-29", "FREQ=MONTHLY;UNTIL=20240215;BYDAY=MO;BYSETPOS=-1",
                   "2024-01-29")

    def test_invalid_month_days_removed_before_set_positions(self):
        self.check("2024-01-31", "FREQ=MONTHLY;COUNT=4;BYMONTHDAY=30,31;BYSETPOS=-1",
                   "2024-01-31 2024-03-31 2024-04-30 2024-05-31")
        self.check("2024-01-31", "FREQ=MONTHLY;COUNT=4;BYMONTHDAY=1,30,31;BYSETPOS=3",
                   "2024-01-31 2024-03-31 2024-05-31 2024-07-31")

    def test_duplicate_candidates_and_positions_count_once(self):
        self.check("2024-01-31", "FREQ=MONTHLY;COUNT=4;BYMONTHDAY=31,-1,-1;BYSETPOS=1,-1,1",
                   "2024-01-31 2024-02-29 2024-03-31 2024-04-30")
        self.check("2024-01-01", "FREQ=MONTHLY;COUNT=3;BYDAY=MO,MO,1MO;BYSETPOS=1,2",
                   "2024-01-01 2024-01-08 2024-02-05")

    def test_rule_part_order(self):
        parts = ("FREQ=MONTHLY", "COUNT=3", "INTERVAL=2", "BYDAY=1MO", "BYMONTH=1,3,5")
        for ordered in permutations(parts):
            with self.subTest(rule=ordered):
                self.check("2024-01-01", ";".join(ordered), "2024-01-01 2024-03-04 2024-05-06")

    def test_union_exclusion_limit_order_and_input_preservation(self):
        rdates = ["2023-12-31", "2024-01-02", "2024-01-02", "2030-01-01"]
        exdates = ["2024-01-01", "2024-01-02", "2029-01-01"]
        original_rdates, original_exdates = list(rdates), list(exdates)
        self.check("2024-01-01", "FREQ=DAILY;COUNT=3",
                   "2023-12-31 2024-01-03 2030-01-01", rdates=rdates, exdates=exdates)
        self.check("2024-01-01", "FREQ=DAILY;COUNT=3",
                   "2023-12-31 2024-01-03", rdates=rdates, exdates=exdates, limit=2)
        self.assertEqual(rdates, original_rdates)
        self.assertEqual(exdates, original_exdates)

    def test_exclusions_do_not_refill_count(self):
        self.check("2024-01-01", "FREQ=DAILY;COUNT=3", "2024-01-03",
                   exdates=("2024-01-01", "2024-01-02"), limit=2)

    def test_exclusions_do_not_reduce_generation_to_output_limit(self):
        self.check("2024-01-01", "FREQ=DAILY;COUNT=5", "2024-01-03 2024-01-04",
                   exdates=("2024-01-01", "2024-01-02"), limit=2)

    def test_rdates_are_not_bounded_by_until(self):
        self.check("2024-01-01", "FREQ=DAILY;UNTIL=20240101",
                   "2023-01-01 2030-01-01", rdates=("2023-01-01", "2030-01-01"),
                   exdates=("2024-01-01",))

    def test_empty_result_and_zero_limit(self):
        self.check("2024-01-01", "FREQ=DAILY;COUNT=1", "", exdates=("2024-01-01",))
        self.check("2024-01-01", "FREQ=DAILY;COUNT=3", "", limit=0)

    def test_count_one_and_generator_inputs(self):
        self.check("2024-01-01", "FREQ=DAILY;COUNT=1", "2023-12-31",
                   rdates=iter(("2023-12-31", "2024-01-01")), exdates=iter(("2024-01-01",)))

    def test_default_limit_is_not_default_count(self):
        result = expand("2024-01-01", "FREQ=DAILY;UNTIL=20241231")
        self.assertEqual(len(result), 100)
        self.assertEqual(result[-1], "2024-04-09")
        self.assertEqual(len(expand("2024-01-01", "FREQ=DAILY;COUNT=150", limit=200)), 150)

    def test_gregorian_century_leap_rule(self):
        self.check("2096-02-29", "FREQ=MONTHLY;COUNT=2;BYMONTH=2", "2096-02-29 2104-02-29")

    def test_representable_date_boundaries(self):
        for frequency in ("DAILY", "WEEKLY", "MONTHLY"):
            with self.subTest(frequency=frequency):
                self.check("9999-12-31", "FREQ=" + frequency + ";UNTIL=99991231", "9999-12-31")
        self.check("0001-01-01", "FREQ=WEEKLY;WKST=SU;COUNT=2", "0001-01-01 0001-01-08")


if __name__ == "__main__":
    unittest.main()
