"""Day-count conventions. Year fractions are Decimal."""
from decimal import Decimal

DAY_COUNTS = ("30/360", "ACT/365F", "ACT/360", "ACT/ACT")


def days360(d1, d2):
    """30/360 Bond Basis day count."""
    dd1, dd2 = d1.day, d2.day
    orig_d1 = dd1
    if dd1 == 31:
        dd1 = 30
    if dd2 == 31 and orig_d1 >= 30:
        dd2 = 30
    return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (dd2 - dd1)


def actual_days(d1, d2):
    return (d2 - d1).days


def year_fraction(d1, d2, convention, period_ref=None):
    """Year fraction from d1 to d2.

    period_ref = (prev_coupon, next_coupon, frequency) is required for ACT/ACT (ICMA).
    """
    if convention == "30/360":
        return Decimal(days360(d1, d2)) / Decimal(360)
    if convention == "ACT/365F":
        return Decimal(actual_days(d1, d2)) / Decimal(365)
    if convention == "ACT/360":
        return Decimal(actual_days(d1, d2)) / Decimal(360)
    if convention == "ACT/ACT":
        if period_ref is None:
            raise ValueError("ACT/ACT requires period_ref=(prev_coupon, next_coupon, frequency)")
        p, n, freq = period_ref
        return Decimal(actual_days(d1, d2)) / (Decimal(freq) * Decimal(actual_days(p, n)))
    raise ValueError(f"unknown day count convention: {convention!r}")
