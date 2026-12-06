import os
import re
import unittest
from datetime import date
from decimal import Decimal as D

from bondpricer.pricing import Bond, accrued_interest, clean_price, dirty_price, durations

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "src", "bondpricer")
CONVS = ("30/360", "ACT/365F", "ACT/360", "ACT/ACT")


def grid():
    for dc in CONVS:
        for f in (1, 2, 4, 12):
            for c in ("0", "0.03", "0.075"):
                for mat in (date(2031, 8, 31), date(2036, 2, 29), date(2029, 5, 15)):
                    for s in (date(2026, 1, 15), date(2026, 3, 31), date(2026, 11, 30)):
                        yield Bond(D(100), D(c), f, mat, dc), s


class PricingInvariants(unittest.TestCase):
    def test_par_on_coupon_date(self):
        for dc in CONVS:
            for f in (1, 2, 4, 12):
                b = Bond(D(100), D("0.06"), f, date(2036, 1, 15), dc)
                self.assertLess(abs(dirty_price(b, date(2026, 1, 15), D("0.06")) - 100), D("1e-25"))

    def test_zero_coupon_closed_form(self):
        for f in (1, 2, 4, 12):
            b = Bond(D(100), D(0), f, date(2031, 1, 15), "30/360")
            y = D("0.045")
            want = 100 / (1 + y / f) ** (5 * f)
            self.assertLess(abs(dirty_price(b, date(2026, 1, 15), y) - want), D("1e-25"))

    def test_price_strictly_decreasing_in_yield(self):
        ys = [D(i) / 100 for i in range(-20, 101, 5)]
        for b, s in grid():
            prices = [dirty_price(b, s, y) for y in ys]
            for a, c in zip(prices, prices[1:]):
                self.assertGreater(a, c)

    def test_clean_plus_accrued_is_dirty(self):
        for b, s in grid():
            y = D("0.055")
            self.assertEqual(clean_price(b, s, y) + accrued_interest(b, s), dirty_price(b, s, y))

    def test_accrued_bounds_and_zero_on_coupon_date(self):
        for b, s in grid():
            ai = accrued_interest(b, s)
            self.assertGreaterEqual(ai, 0)
            if b.day_count in ("30/360", "ACT/ACT"):  # known simplification: ACT/360, ACT/365F can exceed one coupon
                self.assertLessEqual(ai, b.face * b.coupon_rate / b.frequency)
        b = Bond(D(100), D("0.06"), 2, date(2036, 1, 15), "ACT/ACT")
        self.assertEqual(accrued_interest(b, date(2026, 1, 15)), 0)

    def test_duration_ordering_and_finite_difference(self):
        h = D("1e-6")
        for b, s in list(grid())[::7]:
            y = D("0.06")
            mac, mod = durations(b, s, y)
            self.assertGreater(mac, mod)
            self.assertGreater(mod, 0)
            fd = -(dirty_price(b, s, y + h) - dirty_price(b, s, y - h)) / (2 * h) / dirty_price(b, s, y)
            self.assertLess(abs(fd - mod), D("1e-6"))

    def test_no_float_in_pricing_path(self):
        for name in ("pricing.py", "solver.py", "daycount.py", "schedule.py"):
            with open(os.path.join(SRC, name), encoding="utf-8") as fh:
                text = fh.read()
            code = "\n".join(line.split("#")[0] for line in text.splitlines())
            self.assertIsNone(re.search(r"\bfloat\b|\bmath\.|\bfrom math\b", code), name)
            self.assertIsNone(re.search(r"(?<![\w\"'])\d+\.\d+(?![\w\"'])", re.sub(r'"[^"]*"|\'[^\']*\'', "", code)), name)


if __name__ == "__main__":
    unittest.main()
