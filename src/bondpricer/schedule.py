"""Coupon schedule generated backward from maturity (no business-day adjustment)."""
import calendar
from datetime import date

FREQUENCIES = (1, 2, 4, 12)


def _last_day(year, month):
    return calendar.monthrange(year, month)[1]


def add_months(d, months, eom=False):
    """Shift d by `months` (may be negative). eom=True pins to month end."""
    idx = d.year * 12 + (d.month - 1) + months
    year, month = divmod(idx, 12)
    month += 1
    last = _last_day(year, month)
    day = last if eom else min(d.day, last)
    return date(year, month, day)


def coupon_date(maturity, freq, k):
    """M_k = maturity minus k*(12/freq) months; month-end maturities stay month-end."""
    eom = maturity.day == _last_day(maturity.year, maturity.month)
    return add_months(maturity, -k * (12 // freq), eom)


def coupon_dates(maturity, freq, count):
    """The last `count` coupon dates, ascending, the final one being maturity."""
    return [coupon_date(maturity, freq, k) for k in range(count - 1, -1, -1)]


def prev_next(maturity, freq, settlement):
    """Return (P, N, n): previous coupon date (<= S), next (> S), coupons remaining after S."""
    if settlement >= maturity:
        raise ValueError("settlement must be before maturity")
    step = 12 // freq
    months = (maturity.year - settlement.year) * 12 + maturity.month - settlement.month
    k = max(0, months // step - 1)  # never past the answer; walk forward
    while coupon_date(maturity, freq, k) > settlement:
        k += 1
    return coupon_date(maturity, freq, k), coupon_date(maturity, freq, k - 1), k
