"""CSV rows -> priced rows. A bad row reports its own error and never stops the batch."""
import csv
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from .daycount import DAY_COUNTS
from .pricing import Bond, PricingError, full_analytics
from .schedule import FREQUENCIES
from .solver import yield_from_clean_price

INPUT_COLUMNS = ["bond_id", "face", "coupon_pct", "frequency", "maturity_date", "settlement_date", "day_count"]
RESULT_COLUMNS = ["accrued", "clean_price", "dirty_price", "yield_pct", "macaulay_duration", "modified_duration", "status"]
OUTPUT_COLUMNS = INPUT_COLUMNS + RESULT_COLUMNS
REQUIRED_HEADERS = INPUT_COLUMNS

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HUNDRED = Decimal(100)


class RowError(ValueError):
    pass


def _dec(row, name):
    raw = (row.get(name) or "").strip()
    if raw == "":
        raise RowError(f"{name} is missing")
    try:
        v = Decimal(raw)
    except InvalidOperation:
        raise RowError(f"{name} is not a number: {raw!r}") from None
    if not v.is_finite():
        raise RowError(f"{name} must be finite: {raw!r}")
    return v


def _date(row, name):
    raw = (row.get(name) or "").strip()
    if not _DATE_RE.match(raw):
        raise RowError(f"{name} is not an ISO date (YYYY-MM-DD): {raw!r}")
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise RowError(f"{name} is not a valid date: {raw!r}") from None


def _q(value, places):
    q = Decimal(1).scaleb(-places)
    return format(value.quantize(q, rounding=ROUND_HALF_UP), "f")


def price_row(row):
    """Return the dict of result columns for one input row; raises RowError/PricingError."""
    face = _dec(row, "face")
    if face <= 0:
        raise RowError("face must be positive")
    coupon = _dec(row, "coupon_pct")
    if coupon < 0:
        raise RowError("coupon_pct must not be negative")
    freq_raw = (row.get("frequency") or "").strip()
    if freq_raw not in {str(f) for f in FREQUENCIES}:
        raise RowError(f"frequency must be one of {FREQUENCIES}, got {freq_raw!r}")
    maturity, settlement = _date(row, "maturity_date"), _date(row, "settlement_date")
    if settlement >= maturity:
        raise RowError("settlement_date must be before maturity_date")
    dc = (row.get("day_count") or "").strip()
    if dc not in DAY_COUNTS:
        raise RowError(f"unknown day_count {dc!r}; use one of {', '.join(DAY_COUNTS)}")
    y_raw = (row.get("yield_pct") or "").strip()
    p_raw = (row.get("clean_price") or "").strip()
    if y_raw and p_raw:
        raise RowError("give exactly one of yield_pct or clean_price, not both")
    if not y_raw and not p_raw:
        raise RowError("give exactly one of yield_pct or clean_price")

    bond = Bond(face, coupon / HUNDRED, int(freq_raw), maturity, dc)
    if y_raw:
        y = _dec(row, "yield_pct") / HUNDRED
    else:
        price = _dec(row, "clean_price")
        y = yield_from_clean_price(bond, settlement, price)
    out = full_analytics(bond, settlement, y)
    return {
        "accrued": _q(out["accrued"], 6),
        "clean_price": _q(out["clean"], 6),
        "dirty_price": _q(out["dirty"], 6),
        "yield_pct": _q(y * HUNDRED, 8),
        "macaulay_duration": _q(out["macaulay"], 6),
        "modified_duration": _q(out["modified"], 6),
        "status": "ok",
    }


def process_rows(rows):
    results = []
    for row in rows:
        base = {c: (row.get(c) or "").strip() for c in INPUT_COLUMNS}
        try:
            res = price_row(row)
        except (RowError, PricingError) as e:
            res = {c: "" for c in RESULT_COLUMNS}
            res["status"] = f"error: {e}"
        except Exception as e:  # never let one row crash the batch
            res = {c: "" for c in RESULT_COLUMNS}
            res["status"] = f"error: unexpected {type(e).__name__}: {e}"
        base.update(res)
        results.append(base)
    return results


class InputFileError(Exception):
    pass


def process_file(in_path, out_path):
    """Read CSV, write priced CSV. Returns the list of result rows."""
    with open(in_path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            write_rows(out_path, [])
            raise InputFileError("input file is empty")
        headers = {h.strip() for h in reader.fieldnames if h}
        missing = [h for h in REQUIRED_HEADERS if h not in headers]
        if missing or not ({"yield_pct", "clean_price"} & headers):
            write_rows(out_path, [])
            raise InputFileError(f"missing column(s): {', '.join(missing) or 'yield_pct / clean_price'}")
        rows = [{(k or "").strip(): v for k, v in r.items()} for r in reader]
    results = process_rows(rows)
    write_rows(out_path, results)
    return results


def write_rows(out_path, results):
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=OUTPUT_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(results)
