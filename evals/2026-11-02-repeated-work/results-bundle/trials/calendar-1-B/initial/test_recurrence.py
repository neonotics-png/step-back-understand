"""Regression tests, including DATE adaptations of RFC 5545 §3.8.5.3."""

import unittest

from recurrence import expand


class RecurrenceTests(unittest.TestCase):
    def check(self, start, rule, expected, **kwargs):
        self.assertEqual(expand(start, rule, **kwargs), expected.split())

    def test_defaults_and_calendar_intervals(self):
        cases = [
            ("2024-02-28", "FREQ=DAILY;COUNT=3", "2024-02-28 2024-02-29 2024-03-01"),
            ("2023-12-27", "FREQ=WEEKLY;COUNT=3", "2023-12-27 2024-01-03 2024-01-10"),
            ("2024-01-31", "FREQ=MONTHLY;COUNT=4", "2024-01-31 2024-03-31 2024-05-31 2024-07-31"),
            ("2024-01-30", "FREQ=MONTHLY;COUNT=3", "2024-01-30 2024-03-30 2024-04-30"),
            ("2024-01-31", "FREQ=MONTHLY;INTERVAL=2;COUNT=5", "2024-01-31 2024-03-31 2024-05-31 2024-07-31 2025-01-31"),
            ("2024-12-30", "FREQ=DAILY;INTERVAL=2;COUNT=3", "2024-12-30 2025-01-01 2025-01-03"),
        ]
        for start, rule, expected in cases:
            with self.subTest(rule=rule, start=start):
                self.check(start, rule, expected)

    def test_rfc_week_start_examples(self):
        base = "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU"
        self.check("1997-08-05", base, "1997-08-05 1997-08-10 1997-08-19 1997-08-24")
        self.check("1997-08-05", base + ";WKST=MO", "1997-08-05 1997-08-10 1997-08-19 1997-08-24")
        self.check("1997-08-05", base + ";WKST=SU", "1997-08-05 1997-08-17 1997-08-19 1997-08-31")

    def test_rfc_weekly_expansion(self):
        self.check("1997-09-02", "FREQ=WEEKLY;INTERVAL=2;COUNT=8;WKST=SU;BYDAY=TU,TH",
                   "1997-09-02 1997-09-04 1997-09-16 1997-09-18 1997-09-30 1997-10-02 1997-10-14 1997-10-16")

    def test_rfc_monthly_ordinals(self):
        cases = [
            ("1997-09-05", "BYDAY=+1FR;UNTIL=19971224", "1997-09-05 1997-10-03 1997-11-07 1997-12-05"),
            ("1997-09-07", "BYDAY=1SU,-1SU;INTERVAL=2;COUNT=10", "1997-09-07 1997-09-28 1997-11-02 1997-11-30 1998-01-04 1998-01-25 1998-03-01 1998-03-29 1998-05-03 1998-05-31"),
            ("1997-09-22", "BYDAY=-2MO;COUNT=6", "1997-09-22 1997-10-20 1997-11-17 1997-12-22 1998-01-19 1998-02-16"),
            ("1997-09-28", "BYMONTHDAY=-3;COUNT=6", "1997-09-28 1997-10-29 1997-11-28 1997-12-29 1998-01-29 1998-02-26"),
        ]
        for start, parts, expected in cases:
            with self.subTest(parts=parts):
                self.check(start, "FREQ=MONTHLY;" + parts, expected)

    def test_rfc_invalid_dates_do_not_consume_count(self):
        self.check("2007-01-15", "FREQ=MONTHLY;BYMONTHDAY=15,30;COUNT=5",
                   "2007-01-15 2007-01-30 2007-02-15 2007-03-15 2007-03-30")

    def test_rfc_long_month_interval(self):
        self.check("1997-09-10", "FREQ=MONTHLY;INTERVAL=18;COUNT=10;BYMONTHDAY=10,11,12,13,14,15",
                   "1997-09-10 1997-09-11 1997-09-12 1997-09-13 1997-09-14 1997-09-15 1999-03-10 1999-03-11 1999-03-12 1999-03-13")

    def test_rfc_set_positions(self):
        self.check("1997-09-04", "FREQ=MONTHLY;COUNT=3;BYDAY=TU,WE,TH;BYSETPOS=3",
                   "1997-09-04 1997-10-07 1997-11-06")
        self.check("1997-09-29", "FREQ=MONTHLY;COUNT=7;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2",
                   "1997-09-29 1997-10-30 1997-11-27 1997-12-30 1998-01-29 1998-02-26 1998-03-30")

    def test_month_day_and_weekday_intersection(self):
        self.check("1997-09-13", "FREQ=MONTHLY;COUNT=5;BYDAY=SA;BYMONTHDAY=7,8,9,10,11,12,13",
                   "1997-09-13 1997-10-11 1997-11-08 1997-12-13 1998-01-10")
        self.check("2024-01-29", "FREQ=MONTHLY;COUNT=4;BYDAY=-1MO;BYMONTHDAY=29,30,31",
                   "2024-01-29 2024-04-29 2024-07-29 2024-09-30")

    def test_daily_filters_preserve_interval_phase(self):
        self.check("2024-01-05", "FREQ=DAILY;INTERVAL=2;BYDAY=MO,FR;COUNT=4",
                   "2024-01-05 2024-01-15 2024-01-19 2024-01-29")
        self.check("2024-01-31", "FREQ=DAILY;BYMONTHDAY=-1;COUNT=4",
                   "2024-01-31 2024-02-29 2024-03-31 2024-04-30")
        self.check("2024-01-01", "FREQ=DAILY;BYMONTHDAY=1;BYDAY=MO;BYMONTH=1,4;COUNT=3",
                   "2024-01-01 2024-04-01 2029-01-01")

    def test_sparse_counts_search_beyond_count_periods(self):
        for freq in ("DAILY", "MONTHLY"):
            with self.subTest(freq=freq):
                self.check("2020-02-29", "FREQ=" + freq + ";BYMONTH=2;BYMONTHDAY=29;COUNT=4",
                           "2020-02-29 2024-02-29 2028-02-29 2032-02-29")
        self.check("2024-01-29", "FREQ=MONTHLY;BYDAY=MO;BYSETPOS=5;COUNT=4",
                   "2024-01-29 2024-04-29 2024-07-29 2024-09-30")

    def test_month_filter_with_default_day(self):
        self.check("2024-01-31", "FREQ=MONTHLY;BYMONTH=1,2;COUNT=3",
                   "2024-01-31 2025-01-31 2026-01-31")

    def test_weekly_month_filter_crosses_year(self):
        self.check("2023-12-31", "FREQ=WEEKLY;BYDAY=SU,MO;BYMONTH=12;WKST=SU;COUNT=3",
                   "2023-12-31 2024-12-01 2024-12-02")
        self.check("2024-01-31", "FREQ=WEEKLY;BYMONTH=1;COUNT=2", "2024-01-31 2025-01-01")

    def test_weekly_setpos_uses_week_start_and_month_filter(self):
        self.check("2024-01-03", "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE,FR;BYSETPOS=-1;WKST=TH;COUNT=3",
                   "2024-01-03 2024-01-17 2024-01-31")
        self.check("2024-01-30", "FREQ=WEEKLY;BYDAY=TU,TH;BYMONTH=1;BYSETPOS=-1;COUNT=3",
                   "2024-01-30 2025-01-02 2025-01-09")

    def test_setpos_precedes_dtstart_and_until_clipping(self):
        # Selecting positions from only the post-DTSTART dates loses September 4.
        self.check("1997-09-04", "FREQ=MONTHLY;BYDAY=TU,WE,TH;BYSETPOS=3;COUNT=1", "1997-09-04")
        # February's last weekday is outside UNTIL; February 15 must not replace it.
        self.check("2024-01-31", "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;UNTIL=20240215", "2024-01-31")
        self.check("2024-01-05", "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYSETPOS=-1;UNTIL=20240110", "2024-01-05")

    def test_positions_and_candidates_are_distinct(self):
        self.check("2024-01-01", "FREQ=MONTHLY;BYMONTHDAY=1,1,-31;BYSETPOS=1,-1,1,366,-366;COUNT=3",
                   "2024-01-01 2024-02-01 2024-03-01")
        self.check("2024-01-01", "FREQ=DAILY;BYMONTH=1;BYSETPOS=1,-1,2;COUNT=3",
                   "2024-01-01 2024-01-02 2024-01-03")
        self.check("2024-01-01", "FREQ=MONTHLY;BYDAY=MO,1MO;COUNT=3",
                   "2024-01-01 2024-01-08 2024-01-15")

    def test_until_is_inclusive_and_rule_parts_are_unordered(self):
        self.check("2024-02-28", "UNTIL=20240301;INTERVAL=1;FREQ=DAILY", "2024-02-28 2024-02-29 2024-03-01")
        self.check("2024-02-28", "UNTIL=20240228;FREQ=MONTHLY", "2024-02-28")
        self.check("2024-02-28", "INTERVAL=2;UNTIL=20240302;FREQ=DAILY", "2024-02-28 2024-03-01")
        self.check("2024-02-28", "count=2;freq=daily", "2024-02-28 2024-02-29")

    def test_set_union_exclusion_and_limit_order(self):
        rdates = ["2025-01-01", "2023-12-31", "2024-01-02", "2023-12-31"]
        exdates = ["2024-01-01", "2024-01-02", "2024-01-04"]
        original_rdates, original_exdates = rdates[:], exdates[:]
        self.check("2024-01-01", "FREQ=DAILY;COUNT=4", "2023-12-31 2024-01-03",
                   rdates=rdates, exdates=exdates, limit=2)
        self.check("2024-01-01", "FREQ=DAILY;COUNT=4", "2023-12-31 2024-01-03 2025-01-01",
                   rdates=rdates, exdates=exdates)
        self.assertEqual(rdates, original_rdates)
        self.assertEqual(exdates, original_exdates)

    def test_limit_does_not_truncate_before_exclusions(self):
        self.check("2024-01-01", "FREQ=DAILY;COUNT=10", "2024-01-04 2024-01-05",
                   exdates=["2024-01-01", "2024-01-02", "2024-01-03"], limit=2)
        self.check("2024-01-01", "FREQ=DAILY;COUNT=10", "2024-01-01 2024-01-02",
                   rdates=["2030-01-01", "2030-01-02"], limit=2)

    def test_empty_results(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1", limit=0), [])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1",
                                rdates=["2024-01-01"], exdates=["2024-01-01"]), [])

    def test_iterable_inputs(self):
        self.check("2024-01-01", "FREQ=DAILY;COUNT=2", "2023-12-31 2024-01-02",
                   rdates=iter(["2023-12-31"]), exdates=iter(["2024-01-01"]))

    def test_representable_date_edges(self):
        self.check("0001-01-01", "FREQ=WEEKLY;WKST=SU;COUNT=2", "0001-01-01 0001-01-08")
        for freq in ("DAILY", "WEEKLY", "MONTHLY"):
            with self.subTest(freq=freq):
                self.check("9999-12-31", "FREQ=" + freq + ";UNTIL=99991231", "9999-12-31")


if __name__ == "__main__":
    unittest.main()
