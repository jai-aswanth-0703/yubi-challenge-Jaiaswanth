import unittest
from datetime import date
from decimal import Decimal as D

from bondpricer.pricing import Bond, clean_price, dirty_price, accrued_interest
from bondpricer.solver import SolverError, yield_from_clean_price

CONVS = ("30/360", "ACT/365F", "ACT/360", "ACT/ACT")


class SolverTests(unittest.TestCase):
    def test_yield_price_yield_roundtrip(self):
        for dc in CONVS:
            for f in (1, 2, 4, 12):
                for c in ("0", "0.04", "0.09"):
                    for mat in (date(2031, 8, 31), date(2056, 2, 29)):
                        for s in (date(2026, 1, 15), date(2026, 5, 20)):
                            b = Bond(D(100), D(c), f, mat, dc)
                            for y in ("0", "0.01", "0.0625", "0.15", "0.30"):
                                y = D(y)
                                px = clean_price(b, s, y)
                                self.assertLess(abs(yield_from_clean_price(b, s, px) - y), D("1e-10"), (dc, f, c, mat, s, y))

    def test_price_yield_price_roundtrip(self):
        for dc in CONVS:
            for f in (1, 2, 4, 12):
                b = Bond(D(100), D("0.05"), f, date(2033, 6, 30), dc)
                s = date(2026, 4, 10)
                for px in ("40", "75.5", "100", "123.456"):
                    px = D(px)
                    y = yield_from_clean_price(b, s, px)
                    self.assertLess(abs(clean_price(b, s, y) - px), D("1e-9"))

    def test_extreme_yields_converge(self):
        b = Bond(D(100), D("0.05"), 2, date(2036, 1, 15), "30/360")
        s = date(2026, 1, 15)
        for y in ("0", "0.30"):
            px = clean_price(b, s, D(y))
            self.assertLess(abs(yield_from_clean_price(b, s, px) - D(y)), D("1e-10"))

    def test_price_outside_bracket_is_clear_error(self):
        b = Bond(D(100), D("0.05"), 2, date(2036, 1, 15), "30/360")
        s = date(2026, 1, 15)
        with self.assertRaisesRegex(SolverError, "too high"):
            yield_from_clean_price(b, s, D("100000"))
        with self.assertRaisesRegex(SolverError, "too low"):
            yield_from_clean_price(b, s, D("0.0000001"))
        with self.assertRaisesRegex(SolverError, "positive"):
            yield_from_clean_price(b, s, D("-5"))


if __name__ == "__main__":
    unittest.main()
