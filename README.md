# Bond Pricer: deterministic Decimal bond pricing engine

## Run it (one command)

```
docker build -t bondpricer . && docker run --rm bondpricer
```

This prices `data/sample/bonds.csv` and prints the result (also written to `out/priced.csv` inside the container).
Without Docker (Python 3.12, standard library only): `make run`, `make test`, `make bench`
(or `python -m unittest discover -s tests -t .`, `PYTHONPATH=src python -m bondpricer.cli --input data/sample/bonds.csv --output out/priced.csv`).

## Execution flow

```
CSV row -> batch.price_row (validate: dates, day count, frequency, face, exactly one of yield/price)
        -> schedule.prev_next (coupon dates backward from maturity; previous P, next N, coupons left n)
        -> daycount.year_fraction (accrual yf; w = 1 - f*yf)
        -> [clean price given] solver.yield_from_clean_price (bisection on dirty price)
        -> pricing.full_analytics (accrued, dirty, clean, Macaulay, modified; Decimal, no rounding)
        -> batch rounds at output only -> CSV row with status "ok" or "error: <reason>"
```

## Input / output format (our own; the brief does not define one)

Input CSV columns: `bond_id, face, coupon_pct, frequency, maturity_date, settlement_date, day_count` plus
**exactly one** of `yield_pct` or `clean_price` per row (leave the other empty). Dates are ISO `YYYY-MM-DD`.
`coupon_pct` and `yield_pct` are percentages (5 means 5%). `yield_pct` is an annual nominal yield compounded `frequency` times a year.

Output CSV adds: `accrued, clean_price, dirty_price, yield_pct, macaulay_duration, modified_duration, status`.
`status` is `ok` or `error: <reason>`; a bad row never stops the batch. Rounding happens only on output
(prices, accrued and durations to 6 dp, yield to 8 dp). Output is byte-identical across runs.

## Supported

- Fixed-rate bullet bonds and zero-coupon bonds (`coupon_pct = 0`), face > 0.
- Frequency 1, 2, 4, 12 per year. Schedule is built backward from maturity (month-end maturities stay month-end).
- Day counts: `30/360` (Bond Basis), `ACT/365F`, `ACT/360`, `ACT/ACT` (ICMA).
- Price from yield (dirty, accrued, clean), yield from clean price (bisection on [-50%, 1000%], tolerance 1e-12), Macaulay and modified duration.
- "Price elasticity of demand" is undefined in the brief. Our interpretation: modified duration, the % price change per unit yield change.

## Not supported (on purpose)

Business-day/holiday adjustment, stub (irregular) periods, floating-rate, callable or amortising bonds, ex-coupon periods,
the 30/360 February end-of-month rules, market-data feeds.

## Known simplifications

`w` (fraction of the current period remaining) is `1 - f * yf(P,S)`. For ACT/360 and ACT/365F the accrual year fraction can differ
from a "true" period fraction, so just before a coupon `w` can be slightly negative and accrued can exceed one coupon
(for example ACT/360 with annual coupons: the period is 365/360 years). This is tested and documented, not hidden.
The `0 <= accrued < coupon` invariant is therefore asserted for 30/360 and ACT/ACT only.

## Layout

`src/bondpricer/` (`daycount`, `schedule`, `pricing`, `solver`, `batch`, `cli`), `tests/unit`, `tests/invariants`, `bench/`, `data/sample/`, `docs/AI_LOG.md`.

## Sample output (real run of the command above, first rows)

```
priced 14 of 17 rows -> out/priced.csv
  row B14-bad-date: error: maturity_date is not a valid date: '2031-13-45'
  row B15-bad-both-inputs: error: give exactly one of yield_pct or clean_price, not both
  row B16-bad-daycount: error: unknown day_count 'ACT/366'; use one of 30/360, ACT/365F, ACT/360, ACT/ACT

bond_id,face,coupon_pct,frequency,maturity_date,settlement_date,day_count,accrued,clean_price,dirty_price,yield_pct,macaulay_duration,modified_duration,status
B01-5y-annual,100,5,1,2031-01-15,2026-01-15,30/360,0.000000,95.787636,95.787636,6.00000000,4.534653,4.277974,ok
B02-10y-semi,100,6,2,2036-01-15,2026-01-15,30/360,0.000000,86.409674,86.409674,8.00000000,7.454252,7.167550,ok
B05-partial-period,100,6,2,2028-01-15,2026-03-15,30/360,1.000000,101.723017,102.723017,5.00000000,1.748542,1.705895,ok
```

## Benchmark

`make bench` prints bonds per second and p50/p95/p99 latency plus CPU, Python and OS. Measured numbers are in SUBMISSION.md.
