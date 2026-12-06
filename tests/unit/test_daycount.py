import unittest
from datetime import date
from decimal import Decimal

from bondpricer.daycount import days360, year_fraction


class DayCountTests(unittest.TestCase):
    def test_30_360_end_of_month(self):
        self.assertEqual(days360(date(2026, 1, 31), date(2026, 3, 31)), 60)

    def test_30_360_d1_is_30_and_d2_is_31(self):
        self.assertEqual(days360(date(2026, 1, 30), date(2026, 3, 31)), 60)

    def test_30_360_d1_below_30_keeps_d2_31(self):
        self.assertEqual(days360(date(2026, 1, 15), date(2026, 3, 31)), 76)

    def test_30_360_sixty_days(self):
        self.assertEqual(days360(date(2026, 1, 15), date(2026, 3, 15)), 60)

    def test_act_leap_february(self):
        d1, d2 = date(2024, 2, 1), date(2024, 3, 1)
        self.assertEqual((d2 - d1).days, 29)
        self.assertEqual(year_fraction(d1, d2, "ACT/365F"), Decimal(29) / Decimal(365))
        self.assertEqual(year_fraction(d1, d2, "ACT/360"), Decimal(29) / Decimal(360))

    def test_act_act_icma(self):
        p, n = date(2026, 1, 15), date(2026, 7, 15)  # 181 days
        s = date(2026, 3, 15)  # 59 days after p
        self.assertEqual(year_fraction(p, s, "ACT/ACT", (p, n, 2)), Decimal(59) / Decimal(2 * 181))

    def test_act_act_needs_period_ref(self):
        with self.assertRaises(ValueError):
            year_fraction(date(2026, 1, 1), date(2026, 2, 1), "ACT/ACT")

    def test_unknown_convention(self):
        with self.assertRaises(ValueError):
            year_fraction(date(2026, 1, 1), date(2026, 2, 1), "30E/360")

    def test_returns_decimal(self):
        self.assertIsInstance(year_fraction(date(2026, 1, 1), date(2026, 2, 1), "30/360"), Decimal)


if __name__ == "__main__":
    unittest.main()
