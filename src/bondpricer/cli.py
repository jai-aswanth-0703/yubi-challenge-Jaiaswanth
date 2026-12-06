"""python -m bondpricer.cli --input bonds.csv --output priced.csv"""
import argparse
import os
import sys

from .batch import InputFileError, process_file


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bondpricer", description="Price a CSV of bonds (Decimal, deterministic).")
    ap.add_argument("--input", required=True, help="input CSV")
    ap.add_argument("--output", required=True, help="output CSV")
    args = ap.parse_args(argv)
    out_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(out_dir, exist_ok=True)
    try:
        results = process_file(args.input, args.output)
    except FileNotFoundError:
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 2
    except InputFileError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    bad = [r for r in results if r["status"] != "ok"]
    print(f"priced {len(results) - len(bad)} of {len(results)} rows -> {args.output}")
    for r in bad:
        print(f"  row {r['bond_id'] or '?'}: {r['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
