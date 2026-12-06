import unittest
from datetime import date

from bondpricer.schedule import add_months, coupon_dates, prev_next


def month_index(d):
    return d.year * 12 + d.month


class ScheduleTests(unittest.TestCase):
    def test_structure_over_grid(self):
        for m in (date(2030, 6, 15), date(2030, 6, 30), date(2028, 2, 29), date(2031, 1, 31), date(2030, 3, 30)):
            for f in (1, 2, 4, 12):
                ds = coupon_dates(m, f, 20)
                self.assertEqual(ds[-1], m)
                for a, b in zip(ds, ds[1:]):
                    self.assertLess(a, b)
                    self.assertEqual(month_index(b) - month_index(a), 12 // f)

    def test_month_end_stays_month_end(self):
        import calendar
        for m in (date(2026, 2, 28), date(2026, 6, 30), date(2026, 8, 31)):
            for f in (1, 2, 4, 12):
                for d in coupon_dates(m, f, 24):
                    self.assertEqual(d.day, calendar.monthrange(d.year, d.month)[1])
        ds = coupon_dates(date(2026, 6, 30), 2, 4)
        self.assertEqual(ds, [date(2024, 12, 31), date(2025, 6, 30), date(2025, 12, 31), date(2026, 6, 30)])

    def test_leap_year_maturity(self):
        self.assertEqual(coupon_dates(date(2024, 2, 29), 2, 2), [date(2023, 8, 31), date(2024, 2, 29)])
        self.assertEqual(coupon_dates(date(2024, 2, 29), 1, 2), [date(2023, 2, 28), date(2024, 2, 29)])

    def test_day_clamped_when_not_month_end(self):
        self.assertEqual(coupon_dates(date(2026, 3, 30), 12, 2)[0], date(2026, 2, 28))

    def test_settlement_on_coupon_date(self):
        p, n, k = prev_next(date(2028, 7, 15), 2, date(2026, 1, 15))
        self.assertEqual((p, n, k), (date(2026, 1, 15), date(2026, 7, 15), 5))

    def test_settlement_mid_period(self):
        p, n, k = prev_next(date(2028, 7, 15), 2, date(2026, 3, 15))
        self.assertEqual((p, n, k), (date(2026, 1, 15), date(2026, 7, 15), 5))

    def test_one_day_before_maturity(self):
        p, n, k = prev_next(date(2028, 7, 15), 2, date(2028, 7, 14))
        self.assertEqual((p, n, k), (date(2028, 1, 15), date(2028, 7, 15), 1))

    def test_prev_next_brute_force(self):
        m = date(2030, 8, 31)
        for f in (1, 2, 4, 12):
            allds = coupon_dates(m, f, 12 * 8)
            s = date(2026, 1, 1)
            while s < m:
                p, n, k = prev_next(m, f, s)
                self.assertTrue(p <= s < n)
                self.assertEqual(k, len([d for d in allds if d > s]))
                s = date.fromordinal(s.toordinal() + 17)

    def test_settlement_not_before_maturity(self):
        with self.assertRaises(ValueError):
            prev_next(date(2026, 1, 1), 2, date(2026, 1, 1))


if __name__ == "__main__":
    unittest.main()
