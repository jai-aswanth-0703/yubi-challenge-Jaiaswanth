"""Oracle values from CONTEXT.md section 5 (computed independently with exact arithmetic)."""
import unittest
from datetime import date
from decimal import Decimal as D

from bondpricer.pricing import Bond, accrued_interest, clean_price, dirty_price, durations

TOL = D("1e-9")


def close(tc, got, want):
    tc.assertLess(abs(got - D(want)), TOL, f"{got} vs {want}")


class OracleTests(unittest.TestCase):
    def test_5y_annual_5pct_yield_6(self):
        b = Bond(D(100), D("0.05"), 1, date(2031, 1, 15), "30/360")
        s, y = date(2026, 1, 15), D("0.06")
        close(self, dirty_price(b, s, y), "95.7876362144")
        close(self, clean_price(b, s, y), "95.7876362144")
        mac, mod = durations(b, s, y)
        close(self, mac, "4.5346525498")
        close(self, mod, "4.2779741036")

    def test_10y_semi_6pct_yield_8(self):
        b = Bond(D(100), D("0.06"), 2, date(2036, 1, 15), "30/360")
        close(self, dirty_price(b, date(2026, 1, 15), D("0.08")), "86.4096736550")

    def test_par(self):
        b = Bond(D(100), D("0.06"), 2, date(2036, 1, 15), "30/360")
        self.assertLess(abs(dirty_price(b, date(2026, 1, 15), D("0.06")) - 100), D("1e-30"))

    def test_zero_coupon_semi(self):
        b = Bond(D(100), D(0), 2, date(2031, 1, 15), "30/360")
        close(self, dirty_price(b, date(2026, 1, 15), D("0.06")), "74.4093914897")

    def test_accrued_30_360_sixty_days(self):
        b = Bond(D(100), D("0.06"), 2, date(2028, 7, 15), "30/360")
        close(self, accrued_interest(b, date(2026, 3, 15)), "1.0")

    def test_partial_period_w_two_thirds(self):
        b = Bond(D(100), D("0.06"), 2, date(2028, 1, 15), "30/360")
        s, y = date(2026, 3, 15), D("0.05")
        close(self, dirty_price(b, s, y), "102.7230169179")
        close(self, accrued_interest(b, s), "1.0")
        close(self, clean_price(b, s, y), "101.7230169179")


if __name__ == "__main__":
    unittest.main()


class KnownSimplificationTests(unittest.TestCase):
    """Documented behaviour (CONTEXT.md section 4): w is derived from the accrual year fraction."""

    def test_act_360_annual_day_before_coupon_gives_negative_w_and_accrued_above_coupon(self):
        b = Bond(D(100), D("0.06"), 1, date(2030, 1, 15), "ACT/360")
        s = date(2026, 1, 14)  # period 2025-01-15 -> 2026-01-15 is 365 days = 365/360 years
        self.assertGreater(accrued_interest(b, s), D(6))  # > one annual coupon (known simplification)
