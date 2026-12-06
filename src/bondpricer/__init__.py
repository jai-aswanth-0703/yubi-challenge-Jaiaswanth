"""Deterministic Decimal bond pricing engine (standard library only)."""
from decimal import getcontext

getcontext().prec = 40  # >= 28 as required; never round intermediates
