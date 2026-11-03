"""Local regression tests; RFC examples are adapted to DATE-only values."""

import unittest

from recurrence import expand


class RecurrenceTests(unittest.TestCase):
    def test_daily_defaults_interval_and_part_order(self):
        self.assertEqual(expand("2024-02-28", "COUNT=3;FREQ=DAILY"),
                         ["2024-02-28", "2024-02-29", "2024-03-01"])
        self.assertEqual(expand("2024-12-30", "INTERVAL=2;COUNT=3;FREQ=DAILY"),
                         ["2024-12-30", "2025-01-01", "2025-01-03"])

    def test_until_inclusive_and_not_on_pattern(self):
        for until in ("20240105", "20240106"):
            with self.subTest(until=until):
                self.assertEqual(expand("2024-01-01",
                                        "FREQ=DAILY;INTERVAL=2;UNTIL=" + until),
                                 ["2024-01-01", "2024-01-03", "2024-01-05"])

    def test_daily_filters_do_not_consume_count(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=3;BYDAY=MO"),
                         ["2024-01-01", "2024-01-08", "2024-01-15"])
        self.assertEqual(expand("2024-01-31",
                                "FREQ=DAILY;COUNT=3;BYMONTHDAY=-1;BYMONTH=1,3"),
                         ["2024-01-31", "2024-03-31", "2025-01-31"])

    def test_daily_positions_select_from_each_day(self):
        self.assertEqual(expand("2024-01-01",
                                "FREQ=DAILY;COUNT=3;BYDAY=MO;BYSETPOS=1,-1,2"),
                         ["2024-01-01", "2024-01-08", "2024-01-15"])

    def test_weekly_defaults(self):
        self.assertEqual(expand("2024-12-25", "FREQ=WEEKLY;INTERVAL=2;COUNT=3"),
                         ["2024-12-25", "2025-01-08", "2025-01-22"])

    def test_rfc_week_start_example(self):
        rule = "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU"
        self.assertEqual(expand("1997-08-05", rule),
                         ["1997-08-05", "1997-08-10", "1997-08-19", "1997-08-24"])
        self.assertEqual(expand("1997-08-05", rule + ";WKST=SU"),
                         ["1997-08-05", "1997-08-17", "1997-08-19", "1997-08-31"])

    def test_weekly_month_filter_checks_each_date(self):
        self.assertEqual(expand("2024-01-31",
                                "FREQ=WEEKLY;COUNT=4;BYDAY=WE,TH;BYMONTH=1"),
                         ["2024-01-31", "2025-01-01", "2025-01-02", "2025-01-08"])
        self.assertEqual(expand("2024-01-31",
                                "FREQ=WEEKLY;COUNT=2;BYMONTH=1;BYDAY=WE,TH;BYSETPOS=-1"),
                         ["2024-01-31", "2025-01-02"])

    def test_weekly_positions_before_start_clipping(self):
        self.assertEqual(expand("2024-01-02",
                                "FREQ=WEEKLY;COUNT=3;BYDAY=MO,TU,WE;BYSETPOS=1,2"),
                         ["2024-01-02", "2024-01-08", "2024-01-09"])

    def test_monthly_default_skips_invalid_dates(self):
        self.assertEqual(expand("2024-01-31", "FREQ=MONTHLY;COUNT=5"),
                         ["2024-01-31", "2024-03-31", "2024-05-31",
                          "2024-07-31", "2024-08-31"])
        self.assertEqual(expand("2024-02-29", "FREQ=MONTHLY;INTERVAL=12;COUNT=3"),
                         ["2024-02-29", "2028-02-29", "2032-02-29"])
        self.assertEqual(expand("2096-02-29", "FREQ=MONTHLY;INTERVAL=12;COUNT=2"),
                         ["2096-02-29", "2104-02-29"])

    def test_rfc_invalid_monthday_example(self):
        self.assertEqual(expand("2007-01-15",
                                "FREQ=MONTHLY;BYMONTHDAY=15,30;COUNT=5"),
                         ["2007-01-15", "2007-01-30", "2007-02-15",
                          "2007-03-15", "2007-03-30"])

    def test_rfc_signed_monthdays(self):
        self.assertEqual(expand("1997-09-30",
                                "FREQ=MONTHLY;COUNT=6;BYMONTHDAY=1,-1"),
                         ["1997-09-30", "1997-10-01", "1997-10-31",
                          "1997-11-01", "1997-11-30", "1997-12-01"])
        self.assertEqual(expand("2024-01-01",
                                "FREQ=MONTHLY;COUNT=3;BYMONTHDAY=-31"),
                         ["2024-01-01", "2024-03-01", "2024-05-01"])

    def test_rfc_monthly_ordinals(self):
        self.assertEqual(expand("1997-09-07",
                                "FREQ=MONTHLY;INTERVAL=2;COUNT=6;BYDAY=+1SU,-1SU"),
                         ["1997-09-07", "1997-09-28", "1997-11-02",
                          "1997-11-30", "1998-01-04", "1998-01-25"])
        self.assertEqual(expand("1997-09-22", "FREQ=MONTHLY;COUNT=3;BYDAY=-2MO"),
                         ["1997-09-22", "1997-10-20", "1997-11-17"])

    def test_fifth_weekday_skips_months(self):
        self.assertEqual(expand("2024-01-29", "FREQ=MONTHLY;COUNT=3;BYDAY=5MO"),
                         ["2024-01-29", "2024-04-29", "2024-07-29"])

    def test_monthday_and_weekday_intersect(self):
        self.assertEqual(expand("2024-01-01",
                                "FREQ=MONTHLY;COUNT=3;BYMONTHDAY=1,2,3,4,5,6,7;BYDAY=MO"),
                         ["2024-01-01", "2024-02-05", "2024-03-04"])
        self.assertEqual(expand("2024-01-29",
                                "FREQ=MONTHLY;COUNT=3;BYMONTHDAY=29,30,31;BYDAY=-1MO"),
                         ["2024-01-29", "2024-04-29", "2024-07-29"])

    def test_rfc_setpos_example(self):
        self.assertEqual(expand("1997-09-04",
                                "FREQ=MONTHLY;COUNT=3;BYDAY=TU,WE,TH;BYSETPOS=3"),
                         ["1997-09-04", "1997-10-07", "1997-11-06"])
        self.assertEqual(expand("1997-09-29",
                                "FREQ=MONTHLY;COUNT=3;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2"),
                         ["1997-09-29", "1997-10-30", "1997-11-27"])

    def test_positions_use_complete_month_before_bounds(self):
        self.assertEqual(expand("2024-01-02",
                                "FREQ=MONTHLY;COUNT=4;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=1,2"),
                         ["2024-01-02", "2024-02-01", "2024-02-02", "2024-03-01"])
        self.assertEqual(expand("2024-01-31",
                                "FREQ=MONTHLY;UNTIL=20240215;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1"),
                         ["2024-01-31"])

    def test_duplicate_candidates_and_positions_do_not_consume_count(self):
        self.assertEqual(expand("2024-01-01",
                                "FREQ=MONTHLY;COUNT=3;BYMONTHDAY=1,-31;BYSETPOS=1,-1,1"),
                         ["2024-01-01", "2024-02-01", "2024-03-01"])
        self.assertEqual(expand("2024-01-01", "FREQ=MONTHLY;COUNT=3;BYDAY=MO,1MO,MO"),
                         ["2024-01-01", "2024-01-08", "2024-01-15"])

    def test_month_filter_and_large_interval(self):
        self.assertEqual(expand("2024-01-31",
                                "FREQ=MONTHLY;COUNT=3;INTERVAL=2;BYMONTH=1,7"),
                         ["2024-01-31", "2024-07-31", "2025-01-31"])
        self.assertEqual(expand("1997-09-10",
                                "FREQ=MONTHLY;INTERVAL=18;COUNT=4;BYMONTHDAY=10,11"),
                         ["1997-09-10", "1997-09-11", "1999-03-10", "1999-03-11"])

    def test_recurrence_set_order_count_and_input_preservation(self):
        rdates = ["2023-12-01", "2024-01-02", "2024-01-02", "2025-01-01"]
        exdates = ["2024-01-01", "2024-01-02"]
        original = (rdates[:], exdates[:])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=3", rdates, exdates),
                         ["2023-12-01", "2024-01-03", "2025-01-01"])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=3", rdates, exdates, 2),
                         ["2023-12-01", "2024-01-03"])
        self.assertEqual((rdates, exdates), original)

    def test_limit_after_exclusions_and_empty_results(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=5",
                                exdates=["2024-01-01", "2024-01-02"], limit=2),
                         ["2024-01-03", "2024-01-04"])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1",
                                rdates=["2024-01-01"], exdates=["2024-01-01"]), [])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1", limit=0), [])

    def test_default_limit_does_not_become_rule_count(self):
        self.assertEqual(len(expand("2024-01-01", "FREQ=DAILY;COUNT=120")), 100)
        self.assertEqual(len(expand("2024-01-01", "FREQ=DAILY;UNTIL=20240501", limit=200)), 122)

    def test_equivalent_daily_and_monthly_date_filters(self):
        # An independent recurrence representation checks leap years and
        # intersections across several years, without reusing private helpers.
        for filters in ("BYMONTHDAY=-1", "BYDAY=MO,FR", "BYMONTH=2;BYMONTHDAY=1,-1",
                        "BYDAY=MO;BYMONTHDAY=1,2,3,4,5,6,7"):
            start = "2024-02-01" if "BYMONTH=2" in filters else (
                "2024-01-31" if filters == "BYMONTHDAY=-1" else "2024-01-01")
            with self.subTest(filters=filters):
                suffix = ";UNTIL=20261231;" + filters
                self.assertEqual(expand(start, "FREQ=DAILY" + suffix, limit=2000),
                                 expand(start, "FREQ=MONTHLY" + suffix, limit=2000))


if __name__ == "__main__":
    unittest.main()
