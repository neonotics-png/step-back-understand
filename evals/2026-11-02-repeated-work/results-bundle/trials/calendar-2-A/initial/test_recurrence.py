"""Local regression checks, including DATE adaptations of RFC 5545 examples."""

import unittest

from recurrence import expand


class RecurrenceTests(unittest.TestCase):
    def check_cases(self, cases):
        for start, rule, expected in cases:
            with self.subTest(start=start, rule=rule):
                self.assertEqual(expand(start, rule), expected)

    def test_rfc_examples(self):
        self.check_cases([
            ("1997-08-05", "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU;WKST=MO",
             ["1997-08-05", "1997-08-10", "1997-08-19", "1997-08-24"]),
            ("1997-08-05", "FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU;WKST=SU",
             ["1997-08-05", "1997-08-17", "1997-08-19", "1997-08-31"]),
            ("1997-09-04", "FREQ=MONTHLY;COUNT=3;BYDAY=TU,WE,TH;BYSETPOS=3",
             ["1997-09-04", "1997-10-07", "1997-11-06"]),
            ("1997-09-29", "FREQ=MONTHLY;COUNT=7;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-2",
             ["1997-09-29", "1997-10-30", "1997-11-27", "1997-12-30",
              "1998-01-29", "1998-02-26", "1998-03-30"]),
            ("2007-01-15", "FREQ=MONTHLY;BYMONTHDAY=15,30;COUNT=5",
             ["2007-01-15", "2007-01-30", "2007-02-15", "2007-03-15", "2007-03-30"]),
        ])

    def test_daily_filters_and_interval(self):
        self.check_cases([
            ("2024-01-01", "BYDAY=MO;COUNT=3;INTERVAL=2;FREQ=DAILY",
             ["2024-01-01", "2024-01-15", "2024-01-29"]),
            ("2024-01-31", "FREQ=DAILY;COUNT=3;BYMONTHDAY=-1",
             ["2024-01-31", "2024-02-29", "2024-03-31"]),
            ("2024-02-29", "FREQ=DAILY;COUNT=3;BYMONTH=2;BYMONTHDAY=29",
             ["2024-02-29", "2028-02-29", "2032-02-29"]),
            ("2024-01-01", "FREQ=DAILY;COUNT=3;BYDAY=MO;BYSETPOS=1,-1,2",
             ["2024-01-01", "2024-01-08", "2024-01-15"]),
            ("2024-01-01", "FREQ=DAILY;INTERVAL=2;UNTIL=20240105",
             ["2024-01-01", "2024-01-03", "2024-01-05"]),
            ("2024-01-01", "FREQ=DAILY;INTERVAL=2;UNTIL=20240104",
             ["2024-01-01", "2024-01-03"]),
        ])

    def test_monthly_defaults_and_missing_dates(self):
        self.check_cases([
            ("2024-01-31", "FREQ=MONTHLY;COUNT=5",
             ["2024-01-31", "2024-03-31", "2024-05-31", "2024-07-31", "2024-08-31"]),
            ("2023-12-30", "FREQ=MONTHLY;INTERVAL=2;COUNT=4",
             ["2023-12-30", "2024-04-30", "2024-06-30", "2024-08-30"]),
            ("2024-02-29", "FREQ=MONTHLY;BYMONTH=2;COUNT=3",
             ["2024-02-29", "2028-02-29", "2032-02-29"]),
            ("2024-01-31", "FREQ=MONTHLY;BYMONTHDAY=-1,31;COUNT=4",
             ["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30"]),
            ("2024-01-01", "FREQ=MONTHLY;BYMONTHDAY=-31;COUNT=3",
             ["2024-01-01", "2024-03-01", "2024-05-01"]),
        ])

    def test_monthly_weekdays(self):
        self.check_cases([
            ("2024-01-01", "FREQ=MONTHLY;BYDAY=MO;COUNT=6",
             ["2024-01-01", "2024-01-08", "2024-01-15", "2024-01-22",
              "2024-01-29", "2024-02-05"]),
            ("2024-01-01", "FREQ=MONTHLY;BYDAY=+1MO,-1FR;COUNT=5",
             ["2024-01-01", "2024-01-26", "2024-02-05", "2024-02-23", "2024-03-04"]),
            ("2024-01-29", "FREQ=MONTHLY;BYDAY=5MO;COUNT=3",
             ["2024-01-29", "2024-04-29", "2024-07-29"]),
            ("2024-01-08", "FREQ=MONTHLY;BYDAY=2MO;BYMONTHDAY=8,9,10,11,12,13,14;COUNT=3",
             ["2024-01-08", "2024-02-12", "2024-03-11"]),
            ("2024-09-13", "FREQ=MONTHLY;BYDAY=FR;BYMONTHDAY=13;COUNT=3",
             ["2024-09-13", "2024-12-13", "2025-06-13"]),
        ])

    def test_weekly_defaults_and_crossing_months(self):
        self.check_cases([
            ("2023-12-29", "FREQ=WEEKLY;INTERVAL=2;COUNT=3",
             ["2023-12-29", "2024-01-12", "2024-01-26"]),
            ("2023-12-31", "FREQ=WEEKLY;BYDAY=SU,MO;COUNT=4",
             ["2023-12-31", "2024-01-01", "2024-01-07", "2024-01-08"]),
            ("2024-01-31", "FREQ=WEEKLY;BYMONTH=1;BYDAY=WE,FR;BYSETPOS=-1;COUNT=2",
             ["2024-01-31", "2025-01-03"]),
            ("2024-01-31", "FREQ=WEEKLY;BYMONTH=1;COUNT=2",
             ["2024-01-31", "2025-01-01"]),
        ])

    def test_positions_before_bounds_and_after_invalid_dates(self):
        self.check_cases([
            ("2024-01-31", "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;UNTIL=20240228",
             ["2024-01-31"]),
            ("2024-01-05", "FREQ=WEEKLY;BYDAY=MO,WE,FR;BYSETPOS=-1;UNTIL=20240110",
             ["2024-01-05"]),
            ("2024-01-15", "FREQ=MONTHLY;BYMONTHDAY=1,15;BYSETPOS=1,2;COUNT=4",
             ["2024-01-15", "2024-02-01", "2024-02-15", "2024-03-01"]),
            ("2024-01-30", "FREQ=MONTHLY;BYMONTHDAY=28,30,31;BYSETPOS=-2;COUNT=3",
             ["2024-01-30", "2024-03-30", "2024-04-28"]),
            ("2024-01-01", "FREQ=MONTHLY;BYMONTHDAY=1,1,-31;BYSETPOS=1,-1;COUNT=3",
             ["2024-01-01", "2024-02-01", "2024-03-01"]),
        ])

    def test_union_exclusions_limit_and_input_preservation(self):
        rdates = ["2023-12-30", "2024-01-02", "2024-02-01", "2023-12-30"]
        exdates = ["2024-01-01", "2024-01-02", "2024-03-01"]
        original = rdates[:], exdates[:]
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=3", rdates, exdates),
                         ["2023-12-30", "2024-01-03", "2024-02-01"])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=3", rdates, exdates, 2),
                         ["2023-12-30", "2024-01-03"])
        self.assertEqual((rdates, exdates), original)
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=1",
                                ["2024-01-01"], ["2024-01-01"]), [])
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=3", limit=0), [])

    def test_limit_is_applied_after_exclusions(self):
        self.assertEqual(expand("2024-01-01", "FREQ=DAILY;COUNT=5",
                                exdates=["2024-01-01", "2024-01-02"], limit=2),
                         ["2024-01-03", "2024-01-04"])
        self.assertEqual(len(expand("2024-01-01", "FREQ=DAILY;COUNT=150")), 100)
        self.assertEqual(len(expand("2024-01-01", "FREQ=DAILY;COUNT=150", limit=200)), 150)

    def test_case_and_part_order(self):
        self.assertEqual(expand("2024-01-01", "count=3;byday=mo;freq=weekly;wkst=su"),
                         ["2024-01-01", "2024-01-08", "2024-01-15"])


if __name__ == "__main__":
    unittest.main()
