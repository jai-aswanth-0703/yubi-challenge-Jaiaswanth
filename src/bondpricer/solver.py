"""Yield from clean price by bisection on the dirty price."""
from decimal import Decimal

from .pricing import PricingError, accrued_interest, dirty_price

LO = Decimal("-0.5")
HI = Decimal(10)
TOL = Decimal("1e-12")
MAX_ITER = 200


class SolverError(PricingError):
    pass


def yield_from_clean_price(bond, settlement, clean, lo=LO, hi=HI, tol=TOL):
    """Dirty(y) is strictly decreasing in y (y > -f), so bisection is safe and cannot diverge."""
    if clean <= 0:
        raise SolverError("clean price must be positive")
    target = clean + accrued_interest(bond, settlement)
    d_lo, d_hi = dirty_price(bond, settlement, lo), dirty_price(bond, settlement, hi)
    if target > d_lo:
        raise SolverError(f"price too high: needs yield below {lo} (dirty {target} > {d_lo})")
    if target < d_hi:
        raise SolverError(f"price too low: needs yield above {hi} (dirty {target} < {d_hi})")
    for _ in range(MAX_ITER):
        mid = (lo + hi) / 2
        if dirty_price(bond, settlement, mid) > target:
            lo = mid  # price too high -> yield must be higher
        else:
            hi = mid
        if hi - lo < tol:
            return (lo + hi) / 2
    raise SolverError("bisection did not converge")
