import csv
import os
import tempfile
import unittest

from bondpricer.batch import InputFileError, OUTPUT_COLUMNS, process_file, process_rows
from bondpricer.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAMPLE = os.path.join(ROOT, "data", "sample", "bonds.csv")

GOOD = dict(bond_id="G", face="100", coupon_pct="5", frequency="2", maturity_date="2031-01-15",
            settlement_date="2026-01-15", day_count="30/360", yield_pct="6", clean_price="")


def bad(**over):
    r = dict(GOOD)
    r.update(over)
    return r


class BadInputTests(unittest.TestCase):
    CASES = {
        "bad date": bad(maturity_date="2031-02-30"),
        "non-iso date": bad(settlement_date="15/01/2026"),
        "unknown day count": bad(day_count="ACT/366"),
        "neither yield nor price": bad(yield_pct=""),
        "both yield and price": bad(clean_price="99"),
        "settlement == maturity": bad(settlement_date="2031-01-15"),
        "settlement > maturity": bad(settlement_date="2032-01-15"),
        "frequency 3": bad(frequency="3"),
        "frequency non-numeric": bad(frequency="semi"),
        "zero face": bad(face="0"),
        "negative face": bad(face="-100"),
        "non-numeric coupon": bad(coupon_pct="abc"),
        "NaN yield": bad(yield_pct="NaN"),
        "yield below -100%*f": bad(yield_pct="-250"),
        "price out of bracket": bad(yield_pct="", clean_price="100000"),
        "negative price": bad(yield_pct="", clean_price="-1"),
    }

    def test_each_bad_row_reports_own_error_and_good_rows_still_priced(self):
        names = list(self.CASES)
        rows = [GOOD] + [self.CASES[n] for n in names] + [GOOD]
        out = process_rows(rows)
        self.assertEqual(len(out), len(rows))
        self.assertEqual(out[0]["status"], "ok")
        self.assertEqual(out[-1]["status"], "ok")
        for name, res in zip(names, out[1:-1]):
            self.assertTrue(res["status"].startswith("error:"), f"{name}: {res['status']}")
            self.assertEqual(res["clean_price"], "", name)

    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as d:
            inp, outp = os.path.join(d, "in.csv"), os.path.join(d, "out.csv")
            open(inp, "w").close()
            with self.assertRaises(InputFileError):
                process_file(inp, outp)
            self.assertEqual(main(["--input", inp, "--output", outp]), 2)

    def test_missing_columns_and_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            inp, outp = os.path.join(d, "in.csv"), os.path.join(d, "out.csv")
            with open(inp, "w") as fh:
                fh.write("bond_id,face\nX,100\n")
            self.assertEqual(main(["--input", inp, "--output", outp]), 2)
            self.assertEqual(main(["--input", os.path.join(d, "nope.csv"), "--output", outp]), 2)

    def test_header_only_file_gives_header_only_output(self):
        with tempfile.TemporaryDirectory() as d:
            inp, outp = os.path.join(d, "in.csv"), os.path.join(d, "out.csv")
            with open(inp, "w") as fh:
                fh.write("bond_id,face,coupon_pct,frequency,maturity_date,settlement_date,day_count,yield_pct,clean_price\n")
            self.assertEqual(main(["--input", inp, "--output", outp]), 0)
            with open(outp) as fh:
                self.assertEqual(fh.read().strip().split(","), OUTPUT_COLUMNS)


class SampleAndDeterminism(unittest.TestCase):
    def test_sample_has_expected_ok_and_error_rows(self):
        with tempfile.TemporaryDirectory() as d:
            res = process_file(SAMPLE, os.path.join(d, "o.csv"))
        errs = [r for r in res if r["status"] != "ok"]
        self.assertEqual(len(errs), 3)
        self.assertGreaterEqual(len(res) - len(errs), 12)

    def test_output_is_byte_identical_across_runs(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.csv"), os.path.join(d, "b.csv")
            main(["--input", SAMPLE, "--output", a])
            main(["--input", SAMPLE, "--output", b])
            with open(a, "rb") as fa, open(b, "rb") as fb:
                self.assertEqual(fa.read(), fb.read())

    def test_output_columns(self):
        with tempfile.TemporaryDirectory() as d:
            o = os.path.join(d, "o.csv")
            main(["--input", SAMPLE, "--output", o])
            with open(o, newline="") as fh:
                self.assertEqual(csv.DictReader(fh).fieldnames, OUTPUT_COLUMNS)


if __name__ == "__main__":
    unittest.main()
