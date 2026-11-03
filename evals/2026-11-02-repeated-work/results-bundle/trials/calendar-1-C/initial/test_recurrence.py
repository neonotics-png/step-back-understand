"""Local regressions, including DATE adaptations of RFC 5545 examples.

Run with: python3 -B -m unittest -v
"""

import unittest

from recurrence import expand


class RecurrenceTests(unittest.TestCase):
    def test_daily_defaults_and_leap_day(self):
        self.assertEqual(expand("2024-02-28", "FREQ=DAILY;COUNT=4"),
                         ["2024-02-28", "2024-02-29", "2024-03-01", "2024-03-02"])

    def test_interval_stays_anchored_when_days_are_filtered(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;INTERVAL=3;BYDAY=MO;COUNT=3"),
                         ["2024-01-01", "2024-01-22", "2024-02-12"])

    def test_daily_month_filter_can_skip_many_buckets(self):
        self.assertEqual(expand("2024-01-30", "FREQ=DAILY;BYMONTH=1;COUNT=4"),
                         ["2024-01-30", "2024-01-31", "2025-01-01", "2025-01-02"])

    def test_daily_negative_monthday(self):
        self.assertEqual(expand("2024-01-31", "FREQ=DAILY;BYMONTHDAY=-1;COUNT=4"),
                         ["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30"])

    def test_daily_filters_intersect(self):
        self.assertEqual(expand("2024-01-31", "FREQ=DAILY;BYMONTH=1,2;"
                                "BYMONTHDAY=-1;BYDAY=WE,TH;UNTIL=20240301"),
                         ["2024-01-31", "2024-02-29"])

    def test_daily_set_positions_are_per_day_and_distinct(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;BYMONTH=1;"
                                "BYSETPOS=-1,1,2;COUNT=3"),
                         ["2024-01-01", "2024-01-02", "2024-01-03"])

    def test_weekly_inherits_start_weekday(self):
        self.assertEqual(expand("2024-02-28", "FREQ=WEEKLY;INTERVAL=2;COUNT=3"),
                         ["2024-02-28", "2024-03-13", "2024-03-27"])

    def test_rfc_week_start_examples(self):
        # RFC 5545 section 3.8.5.3, page 131.
        rule = "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU"
        monday = ["1997-08-05", "1997-08-10", "1997-08-19", "1997-08-24"]
        sunday = ["1997-08-05", "1997-08-17", "1997-08-19", "1997-08-31"]
        self.assertEqual(expand("1997-08-05", rule), monday)
        self.assertEqual(expand("1997-08-05", rule + ";WKST=MO"), monday)
        self.assertEqual(expand("1997-08-05", rule + ";WKST=SU"), sunday)

    def test_weekly_set_positions_before_start_clipping(self):
        self.assertEqual(expand("2024-01-03", "FREQ=WEEKLY;BYDAY=FR,MO,WE;"
                                "BYSETPOS=2,-1;COUNT=4"),
                         ["2024-01-03", "2024-01-05", "2024-01-10", "2024-01-12"])

    def test_weekly_set_positions_before_until_clipping(self):
        self.assertEqual(expand("2024-01-05", "FREQ=WEEKLY;BYDAY=MO,FR;"
                                "BYSETPOS=-1;UNTIL=20240110"), ["2024-01-05"])

    def test_week_crossing_month_boundary_filters_each_date(self):
        self.assertEqual(expand("2024-01-31", "FREQ=WEEKLY;BYDAY=WE,TH;"
                                "BYMONTH=1;COUNT=3"),
                         ["2024-01-31", "2025-01-01", "2025-01-02"])

    def test_week_crossing_year_boundary(self):
        self.assertEqual(expand("2023-12-31", "FREQ=WEEKLY;WKST=SU;"
                                "BYDAY=SU,MO;COUNT=4"),
                         ["2023-12-31", "2024-01-01", "2024-01-07", "2024-01-08"])

    def test_monthly_inherits_day_and_skips_invalid_dates(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;COUNT=5"),
                         ["2024-01-31", "2024-03-31", "2024-05-31",
                          "2024-07-31", "2024-08-31"])

    def test_monthly_interval_uses_calendar_months(self):
        self.assertEqual(expand("2023-12-31", "FREQ=MONTHLY;INTERVAL=2;COUNT=4"),
                         ["2023-12-31", "2024-08-31", "2024-10-31", "2024-12-31"])

    def test_rfc_invalid_monthday_example(self):
        # RFC 5545 section 3.8.5.3, page 131: February 30 is ignored.
        self.assertEqual(expand("2007-01-15", "FREQ=MONTHLY;BYMONTHDAY=15,30;COUNT=5"),
                         ["2007-01-15", "2007-01-30", "2007-02-15",
                          "2007-03-15", "2007-03-30"])

    def test_monthly_signed_monthdays(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;BYMONTHDAY=1,-1;COUNT=5"),
                         ["2024-01-31", "2024-02-01", "2024-02-29",
                          "2024-03-01", "2024-03-31"])

    def test_monthly_nonordinal_weekday_expands(self):
        self.assertEqual(expand("2024-01-01", "FREQ=MONTHLY;BYDAY=MO;COUNT=6"),
                         ["2024-01-01", "2024-01-08", "2024-01-15",
                          "2024-01-22", "2024-01-29", "2024-02-05"])

    def test_monthly_signed_ordinal_weekdays(self):
        self.assertEqual(expand("2024-01-01", "FREQ=MONTHLY;BYDAY=+1MO,-1FR;COUNT=5"),
                         ["2024-01-01", "2024-01-26", "2024-02-05",
                          "2024-02-23", "2024-03-04"])

    def test_missing_fifth_weekday_does_not_consume_count(self):
        self.assertEqual(expand("2024-01-29", "FREQ=MONTHLY;BYDAY=5MO;COUNT=3"),
                         ["2024-01-29", "2024-04-29", "2024-07-29"])

    def test_monthday_and_weekday_intersect(self):
        # RFC 5545 section 3.8.5.3: Saturday following the first Sunday.
        self.assertEqual(expand("1997-09-13", "FREQ=MONTHLY;BYDAY=SA;"
                                "BYMONTHDAY=7,8,9,10,11,12,13;COUNT=4"),
                         ["1997-09-13", "1997-10-11", "1997-11-08", "1997-12-13"])

    def test_ordinal_is_relative_to_month_not_filtered_subset(self):
        self.assertEqual(expand("2024-01-08", "FREQ=MONTHLY;BYDAY=2MO;"
                                "BYMONTHDAY=8,9,10,11,12,13,14;COUNT=3"),
                         ["2024-01-08", "2024-02-12", "2024-03-11"])

    def test_mixed_weekday_forms_are_a_union(self):
        self.assertEqual(expand("2024-01-01", "FREQ=MONTHLY;BYDAY=MO,-1FR;COUNT=6"),
                         ["2024-01-01", "2024-01-08", "2024-01-15",
                          "2024-01-22", "2024-01-26", "2024-01-29"])

    def test_month_filter_and_leap_years(self):
        self.assertEqual(expand("2024-02-29", "FREQ=MONTHLY;BYMONTH=2;COUNT=3"),
                         ["2024-02-29", "2028-02-29", "2032-02-29"])

    def test_gregorian_century_is_not_always_a_leap_year(self):
        self.assertEqual(expand("2096-02-29", "FREQ=MONTHLY;BYMONTH=2;COUNT=2"),
                         ["2096-02-29", "2104-02-29"])

    def test_rfc_monthly_set_position_examples(self):
        self.assertEqual(expand("1997-09-04", "FREQ=MONTHLY;COUNT=3;"
                                "BYDAY=TU,WE,TH;BYSETPOS=3"),
                         ["1997-09-04", "1997-10-07", "1997-11-06"])
        self.assertEqual(expand("1997-09-29", "FREQ=MONTHLY;COUNT=4;"
                                "BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2"),
                         ["1997-09-29", "1997-10-30", "1997-11-27", "1997-12-30"])

    def test_set_positions_ignore_out_of_range_and_duplicates(self):
        self.assertEqual(expand("2024-01-01", "FREQ=MONTHLY;BYMONTHDAY=1,1,-31;"
                                "BYSETPOS=1,-1,1,366,-366;COUNT=4"),
                         ["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"])

    def test_set_positions_skip_short_months(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;BYMONTHDAY=30,31;"
                                "BYSETPOS=2;COUNT=3"),
                         ["2024-01-31", "2024-03-31", "2024-05-31"])

    def test_set_positions_precede_until_for_monthly_rules(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;"
                                "BYSETPOS=-1;UNTIL=20240220"), ["2024-01-31"])

    def test_until_is_inclusive_for_each_frequency(self):
        cases = [
            ("2024-01-01", "FREQ=DAILY;UNTIL=20240103",
             ["2024-01-01", "2024-01-02", "2024-01-03"]),
            ("2024-01-01", "FREQ=WEEKLY;UNTIL=20240108",
             ["2024-01-01", "2024-01-08"]),
            ("2024-01-31", "FREQ=MONTHLY;UNTIL=20240331",
             ["2024-01-31", "2024-03-31"]),
        ]
        for start, rule, expected in cases:
            with self.subTest(rule=rule):
                self.assertEqual(expand(start, rule), expected)

    def test_rule_part_order_and_case(self):
        self.assertEqual(expand("2024-01-01", "count=3;bysetpos=1;bymonth=1,2,3;"
                                "byday=mo;interval=1;wkst=su;freq=monthly"),
                         ["2024-01-01", "2024-02-05", "2024-03-04"])

    def test_union_exclusion_limit_and_input_preservation(self):
        rdates = ["2025-01-01", "2023-12-31", "2024-01-02", "2023-12-31"]
        exdates = ["2024-01-01", "2024-01-02", "2099-01-01"]
        originals = (rdates[:], exdates[:])
        args = ("2024-01-01", "FREQ=DAILY;COUNT=3", rdates, exdates)
        self.assertEqual(expand(*args), ["2023-12-31", "2024-01-03", "2025-01-01"])
        self.assertEqual(expand(*args, limit=2), ["2023-12-31", "2024-01-03"])
        self.assertEqual((rdates, exdates), originals)

    def test_rdates_are_independent_of_until_and_rule_filters(self):
        self.assertEqual(expand("2024-01-01", "FREQ=WEEKLY;UNTIL=20240101",
                                rdates=("2023-12-30", "2024-02-02")),
                         ["2023-12-30", "2024-01-01", "2024-02-02"])

    def test_count_one_and_excluded_start_do_not_generate_extra_dates(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1",
                                exdates=("2024-01-01",)), [])

    def test_exclusions_before_limit(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=5", limit=2,
                                exdates=("2024-01-01", "2024-01-02")),
                         ["2024-01-03", "2024-01-04"])

    def test_zero_and_default_limits(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1", limit=0), [])
        result = expand("2024-01-01", "FREQ=DAILY;COUNT=101")
        self.assertEqual(len(result), 100)
        self.assertEqual(result[-1], "2024-04-09")

    def test_representable_date_boundaries(self):
        self.assertEqual(expand("0001-01-01", "FREQ=WEEKLY;WKST=SU;COUNT=2"),
                         ["0001-01-01", "0001-01-08"])
        for frequency in ("DAILY", "WEEKLY", "MONTHLY"):
            with self.subTest(frequency=frequency):
                self.assertEqual(expand("9999-12-31", "FREQ=" + frequency +
                                        ";UNTIL=99991231"), ["9999-12-31"])


if __name__ == "__main__":
    unittest.main()
