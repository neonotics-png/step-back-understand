"""Local regression tests, including DATE adaptations of RFC 5545 examples."""

import unittest

from recurrence import expand


class RecurrenceTests(unittest.TestCase):
    def test_rfc_examples(self):
        # RFC 5545 section 3.8.5.3. Times are omitted for the DATE API.
        cases = [
            ("1997-09-02", "FREQ=WEEKLY;COUNT=10;WKST=SU;BYDAY=TU,TH",
             "1997-09-02 1997-09-04 1997-09-09 1997-09-11 1997-09-16 "
             "1997-09-18 1997-09-23 1997-09-25 1997-09-30 1997-10-02"),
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
            ("1997-09-28", "FREQ=MONTHLY;COUNT=6;BYMONTHDAY=-3",
             "1997-09-28 1997-10-29 1997-11-28 1997-12-29 1998-01-29 1998-02-26"),
            ("1997-09-02", "FREQ=MONTHLY;COUNT=10;BYMONTHDAY=2,15",
             "1997-09-02 1997-09-15 1997-10-02 1997-10-15 1997-11-02 "
             "1997-11-15 1997-12-02 1997-12-15 1998-01-02 1998-01-15"),
            ("1997-09-30", "FREQ=MONTHLY;COUNT=10;BYMONTHDAY=1,-1",
             "1997-09-30 1997-10-01 1997-10-31 1997-11-01 1997-11-30 "
             "1997-12-01 1997-12-31 1998-01-01 1998-01-31 1998-02-01"),
            ("1997-09-10", "FREQ=MONTHLY;INTERVAL=18;COUNT=10;BYMONTHDAY=10,11,12,13,14,15",
             "1997-09-10 1997-09-11 1997-09-12 1997-09-13 1997-09-14 "
             "1997-09-15 1999-03-10 1999-03-11 1999-03-12 1999-03-13"),
            ("1997-09-13", "FREQ=MONTHLY;COUNT=6;BYDAY=SA;BYMONTHDAY=7,8,9,10,11,12,13",
             "1997-09-13 1997-10-11 1997-11-08 1997-12-13 1998-01-10 1998-02-07"),
            ("1997-09-04", "FREQ=MONTHLY;COUNT=3;BYDAY=TU,WE,TH;BYSETPOS=3",
             "1997-09-04 1997-10-07 1997-11-06"),
            ("1997-09-29", "FREQ=MONTHLY;COUNT=6;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2",
             "1997-09-29 1997-10-30 1997-11-27 1997-12-30 1998-01-29 1998-02-26"),
            ("1997-08-05", "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU;WKST=MO",
             "1997-08-05 1997-08-10 1997-08-19 1997-08-24"),
            ("1997-08-05", "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU;WKST=SU",
             "1997-08-05 1997-08-17 1997-08-19 1997-08-31"),
            ("2007-01-15", "FREQ=MONTHLY;BYMONTHDAY=15,30;COUNT=5",
             "2007-01-15 2007-01-30 2007-02-15 2007-03-15 2007-03-30"),
        ]
        for start, rule, expected in cases:
            with self.subTest(rule=rule):
                self.assertEqual(expand(start, rule), expected.split())

    def test_daily_interval_and_filters_do_not_reset_phase(self):
        self.assertEqual(
            expand("2024-01-01", "BYDAY=MO,TU,WE,TH,FR;COUNT=5;INTERVAL=2;FREQ=DAILY"),
            ["2024-01-01", "2024-01-03", "2024-01-05", "2024-01-09", "2024-01-11"])

    def test_daily_signed_monthday(self):
        self.assertEqual(expand("2024-01-31", "FREQ=DAILY;COUNT=4;BYMONTHDAY=-1"),
                         ["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30"])

    def test_sparse_leap_day_rules(self):
        for frequency in ("DAILY", "MONTHLY"):
            with self.subTest(frequency=frequency):
                self.assertEqual(expand("2024-02-29", "FREQ=" + frequency +
                                        ";BYMONTH=2;BYMONTHDAY=29;COUNT=3"),
                                 ["2024-02-29", "2028-02-29", "2032-02-29"])

    def test_daily_all_filters_intersect(self):
        self.assertEqual(expand("2024-01-31", "FREQ=DAILY;BYMONTH=1,3;BYMONTHDAY=-1;"
                               "BYDAY=WE,FR;BYSETPOS=1,-1;UNTIL=20251231"),
                         ["2024-01-31", "2025-01-31"])

    def test_until_is_inclusive(self):
        for frequency in ("DAILY", "WEEKLY", "MONTHLY"):
            with self.subTest(frequency=frequency):
                self.assertEqual(expand("2024-02-29", "FREQ=" + frequency + ";UNTIL=20240229"),
                                 ["2024-02-29"])
        self.assertEqual(expand("2024-02-28", "FREQ=DAILY;UNTIL=20240301"),
                         ["2024-02-28", "2024-02-29", "2024-03-01"])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;INTERVAL=3;UNTIL=20240105"),
                         ["2024-01-01", "2024-01-04"])

    def test_weekly_defaults_across_year(self):
        self.assertEqual(expand("2024-12-31", "FREQ=WEEKLY;INTERVAL=2;COUNT=3"),
                         ["2024-12-31", "2025-01-14", "2025-01-28"])

    def test_nonstandard_week_start(self):
        self.assertEqual(expand("2024-01-02", "FREQ=WEEKLY;INTERVAL=2;COUNT=4;"
                               "WKST=WE;BYDAY=TU,TH"),
                         ["2024-01-02", "2024-01-11", "2024-01-16", "2024-01-25"])

    def test_weekly_month_filter_applies_to_each_date(self):
        self.assertEqual(expand("2024-02-02", "FREQ=WEEKLY;BYDAY=WE,FR;BYMONTH=2;"
                               "BYSETPOS=1;UNTIL=20240209"),
                         ["2024-02-02", "2024-02-07"])
        self.assertEqual(expand("2024-02-02", "FREQ=WEEKLY;BYMONTH=2;COUNT=5"),
                         ["2024-02-02", "2024-02-09", "2024-02-16", "2024-02-23", "2025-02-07"])

    def test_monthly_default_day_skips_short_months(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;COUNT=5"),
                         ["2024-01-31", "2024-03-31", "2024-05-31", "2024-07-31", "2024-08-31"])
        self.assertEqual(expand("2023-12-31", "FREQ=MONTHLY;INTERVAL=2;COUNT=3"),
                         ["2023-12-31", "2024-08-31", "2024-10-31"])

    def test_month_filter_keeps_default_monthday_and_interval(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;INTERVAL=2;BYMONTH=1,2,3;COUNT=4"),
                         ["2024-01-31", "2024-03-31", "2025-01-31", "2025-03-31"])

    def test_fifth_weekday_skips_empty_months(self):
        self.assertEqual(expand("2024-01-29", "FREQ=MONTHLY;BYDAY=+5MO;COUNT=4"),
                         ["2024-01-29", "2024-04-29", "2024-07-29", "2024-09-30"])
        self.assertEqual(expand("2024-01-01", "FREQ=MONTHLY;BYDAY=-5MO;COUNT=3"),
                         ["2024-01-01", "2024-04-01", "2024-07-01"])

    def test_ordinal_weekday_is_relative_to_month_before_intersection(self):
        self.assertEqual(expand("2024-01-08", "FREQ=MONTHLY;BYDAY=2MO;"
                               "BYMONTHDAY=8,9,10;COUNT=4"),
                         ["2024-01-08", "2024-04-08", "2024-06-10", "2024-07-08"])

    def test_mixed_weekday_ordinals_form_a_union(self):
        self.assertEqual(expand("2024-01-01", "FREQ=MONTHLY;BYDAY=+1MO,-1MO,WE;COUNT=8"),
                         ["2024-01-01", "2024-01-03", "2024-01-10", "2024-01-17",
                          "2024-01-24", "2024-01-29", "2024-01-31", "2024-02-05"])

    def test_setpos_uses_full_first_month_before_start(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;BYMONTHDAY=1,-1;"
                               "BYSETPOS=1,-1;COUNT=4"),
                         ["2024-01-31", "2024-02-01", "2024-02-29", "2024-03-01"])
        self.assertEqual(expand("1997-09-04", "FREQ=MONTHLY;BYDAY=TU,WE,TH;"
                               "BYSETPOS=3;COUNT=2"),
                         ["1997-09-04", "1997-10-07"])

    def test_setpos_uses_full_first_week_before_start(self):
        self.assertEqual(expand("2024-01-05", "FREQ=WEEKLY;BYDAY=MO,WE,FR;"
                               "BYSETPOS=1,-1;COUNT=4"),
                         ["2024-01-05", "2024-01-08", "2024-01-12", "2024-01-15"])

    def test_setpos_precedes_until(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;"
                               "BYSETPOS=-1;UNTIL=20240215"), ["2024-01-31"])
        self.assertEqual(expand("2024-01-05", "FREQ=WEEKLY;BYDAY=MO,WE,FR;"
                               "BYSETPOS=-1;UNTIL=20240110"), ["2024-01-05"])

    def test_setpos_skips_missing_positions(self):
        self.assertEqual(expand("2024-01-29", "FREQ=MONTHLY;BYDAY=MO;BYSETPOS=5,366,-366;COUNT=3"),
                         ["2024-01-29", "2024-04-29", "2024-07-29"])

    def test_duplicates_do_not_change_positions_or_count(self):
        self.assertEqual(expand("2024-01-01", "FREQ=MONTHLY;BYMONTHDAY=1,1,-31;"
                               "BYSETPOS=1,-1,1;COUNT=3"),
                         ["2024-01-01", "2024-02-01", "2024-03-01"])
        self.assertEqual(expand("2024-01-03", "FREQ=WEEKLY;BYDAY=MO,MO,WE;"
                               "BYSETPOS=2;COUNT=3"),
                         ["2024-01-03", "2024-01-10", "2024-01-17"])

    def test_rule_part_and_list_order(self):
        self.assertEqual(expand("2024-01-01", "COUNT=4;BYSETPOS=-1,1;BYMONTH=2,1;"
                               "BYDAY=FR,WE,MO;INTERVAL=1;WKST=SU;FREQ=MONTHLY"),
                         ["2024-01-01", "2024-01-31", "2024-02-02", "2024-02-28"])

    def test_case_insensitive_rule_tokens(self):
        self.assertEqual(expand("2024-01-01", "count=2;freq=weekly;byday=mo;wkst=su"),
                         ["2024-01-01", "2024-01-08"])

    def test_union_exclusion_limit_and_input_preservation(self):
        rdates = ["2025-01-01", "2023-12-31", "2024-01-02", "2023-12-31"]
        exdates = ["2024-01-01", "2024-01-02", "2024-02-01"]
        saved = rdates[:], exdates[:]
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=4", rdates, exdates, 3),
                         ["2023-12-31", "2024-01-03", "2024-01-04"])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=4", rdates, exdates),
                         ["2023-12-31", "2024-01-03", "2024-01-04", "2025-01-01"])
        self.assertEqual((rdates, exdates), saved)

    def test_excluded_instances_still_consume_count(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=2",
                                exdates=["2024-01-01"]), ["2024-01-02"])

    def test_rdate_outside_until_and_exdate_precedence(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;UNTIL=20240102",
                                rdates=["2023-01-01", "2025-01-01", "2024-01-01"],
                                exdates=["2024-01-01", "2025-01-01"]),
                         ["2023-01-01", "2024-01-02"])

    def test_empty_results_and_zero_limit(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1",
                                exdates=["2024-01-01"]), [])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=3", limit=0), [])

    def test_default_limit_and_exclusions_before_limit(self):
        result = expand("2024-01-01", "FREQ=DAILY;COUNT=105", exdates=["2024-01-01"])
        self.assertEqual(len(result), 100)
        self.assertEqual((result[0], result[-1]), ("2024-01-02", "2024-04-10"))

    def test_calendar_century_leap_rules(self):
        self.assertEqual(expand("2096-02-29", "FREQ=MONTHLY;BYMONTH=2;COUNT=2"),
                         ["2096-02-29", "2104-02-29"])

    def test_representable_date_boundaries(self):
        for frequency in ("DAILY", "WEEKLY", "MONTHLY"):
            with self.subTest(frequency=frequency):
                self.assertEqual(expand("9999-12-31", "FREQ=" + frequency + ";UNTIL=99991231"),
                                 ["9999-12-31"])
        self.assertEqual(expand("0001-01-01", "FREQ=WEEKLY;WKST=SU;COUNT=2"),
                         ["0001-01-01", "0001-01-08"])


if __name__ == "__main__":
    unittest.main()
