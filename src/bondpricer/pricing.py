"""Bond pricing in Decimal only. Rounding happens at output (batch.py), never here."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .daycount import DAY_COUNTS, year_fraction
from .schedule import FREQUENCIES, prev_next

ONE = Decimal(1)


class PricingError(ValueError):
    """Invalid bond / settlement / yield."""


@dataclass(frozen=True)
class Bond:
    face: Decimal
    coupon_rate: Decimal  # annual, as a fraction (0.05 = 5%)
    frequency: int
    maturity: date
    day_count: str

    def __post_init__(self):
        if self.face <= 0:
            raise PricingError("face must be positive")
        if self.coupon_rate < 0:
            raise PricingError("coupon must not be negative")
        if self.frequency not in FREQUENCIES:
            raise PricingError(f"frequency must be one of {FREQUENCIES}")
        if self.day_count not in DAY_COUNTS:
            raise PricingError(f"unknown day count {self.day_count!r}; use one of {DAY_COUNTS}")


def _accrual(bond, settlement):
    """Return (yf, w, n): accrual year fraction, fraction of period remaining, coupons left."""
    if settlement >= bond.maturity:
        raise PricingError("settlement must be before maturity")
    p, n_date, n = prev_next(bond.maturity, bond.frequency, settlement)
    yf = year_fraction(p, settlement, bond.day_count, (p, n_date, bond.frequency))
    w = ONE - bond.frequency * yf
    return yf, w, n


def accrued_interest(bond, settlement):
    yf, _, _ = _accrual(bond, settlement)
    return bond.face * bond.coupon_rate * yf


def _pv_terms(bond, settlement, y):
    """Yield (t_k, pv_k) with t_k = (w + k)/f for each remaining cash flow."""
    f = bond.frequency
    base = ONE + y / f
    if base <= 0:
        raise PricingError("yield must be greater than -100% * frequency")
    _, w, n = _accrual(bond, settlement)
    coupon = bond.face * bond.coupon_rate / f
    factor = base ** w
    out = []
    for k in range(n):
        cf = coupon + (bond.face if k == n - 1 else 0)
        out.append(((w + k) / f, cf / factor))
        factor *= base
    return out


def dirty_price(bond, settlement, y):
    return sum(pv for _, pv in _pv_terms(bond, settlement, y))


def clean_price(bond, settlement, y):
    return dirty_price(bond, settlement, y) - accrued_interest(bond, settlement)


def durations(bond, settlement, y):
    """(Macaulay, modified) duration in years."""
    terms = _pv_terms(bond, settlement, y)
    dirty = sum(pv for _, pv in terms)
    mac = sum(t * pv for t, pv in terms) / dirty
    return mac, mac / (ONE + y / bond.frequency)


def full_analytics(bond, settlement, y):
    """All outputs from one pass over the cash flows."""
    terms = _pv_terms(bond, settlement, y)
    dirty = sum(pv for _, pv in terms)
    ai = accrued_interest(bond, settlement)
    mac = sum(t * pv for t, pv in terms) / dirty
    return {
        "accrued": ai,
        "dirty": dirty,
        "clean": dirty - ai,
        "macaulay": mac,
        "modified": mac / (ONE + y / bond.frequency),
    }
