# Problem 1 – High-Precision Bond Pricing

**Candidate Name:** Jaiaswanth T
**Institution & Roll Identifier:** VIT Chennai | 23BCE1140
**GitHub Repository Link:** https://github.com/jai-aswanth-0703/yubi-challenge-Jaiaswanth
**Target Commit Hash:** 45b3f85e67de8a9e64cf96ebaeae3584bf56333d

## 1. Problem Definition
Build a deterministic, high-throughput bond pricer: term-sheet conventions, day-count fractions, cash-flow schedules, price and yield, and price sensitivity. The brief gives no input/output format, so the CSV format here is our own design. "Price elasticity of demand" is undefined in the brief; our interpretation is modified duration, the percentage price change per unit yield change.

## 2. Solution Approach with usecase
A desk analyst has a CSV of bonds, each with a yield or a clean price.
1. Put the rows in a CSV.
2. Run `docker build -t bondpricer . && docker run --rm bondpricer`.
3. Each row is validated, its coupon schedule is built backward from maturity, and it is priced.
4. If a price was given, the yield is solved.
5. Output: accrued, clean, dirty, yield, Macaulay and modified duration. A bad row reports its own error; the rest are still priced.

Trade-off: bisection is slower than Newton but cannot diverge and has a guaranteed bracket, which matters more than speed for correctness.

## 3. User Interface Design
CLI plus CSV: `python -m bondpricer.cli --input in.csv --output out.csv`. No GUI, by design.

## 4. System Architecture & Technical Approach
Standard library only; modules `daycount`, `schedule`, `pricing`, `solver`, `batch`, `cli`.
- Coupon dates = maturity – k×(12/f) months, computed from maturity each time (no drift); month-end maturities stay month-end.
- Accrued = F×c×yf(S,P); w = 1 – f×yf(P,S), so w = 1 on a coupon date.
- Dirty = Σ CF_k/(1+y/f)^(w+k); clean = dirty – accrued; Macaulay = Σ((w+k)/f×PV_CF_k)/dirty; modified = Macaulay/(1+y/f).
- Day counts: 30/360 Bond Basis, ACT/365F, ACT/360, ACT/ACT (ICMA).

Decimal (40 digits, rounded only on output) because binary floats cannot represent rates exactly and make round-trip and byte-identical checks fragile. Bisection on [−50%, 100%] because dirty price is strictly decreasing in yield.

## 5. Invariants, Concurrency & Edge Conditions
43 tests, all passing:
- Six independent reference prices (par, zero-coupon, partial period w = 2/3).
- Price strictly decreasing in yield; clean + accrued = dirty; accrued = 0 on a coupon date.
- Price⇔yield within 1e-9 and yield⇔price within 1e-10 over a grid of conventions, frequencies, coupons and yields (0%–30%).
- Modified duration equals finite-difference –(dP/dy)/P to 1e-6.
- Schedules: increasing, ends at maturity, 12/f spacing, month-end, 29 Feb, settlement on a coupon date, one day before maturity.
- Bad input (bad date, unknown day count, both or neither of yield/price, settlement ≥ maturity, bad frequency, zero/negative face, non-numeric, empty file) never crashes the batch.
- Out-of-bracket price gives a clear error; output is byte-identical across runs; no float in the pricing path (test-enforced).

Single-threaded, no shared state, so no concurrency hazards.

## 6. Empirical Benchmarks & Performance Metrics
`bench/bench_pricing.py`, run inside the Docker image: Python 3.12.7, WSL2 container on Windows 11, AMD Ryzen 7 7435HS, 16 logical cores, 12.1 GB RAM visible. Baseline data: 3000 generated bonds (seed 12345), 1–30y maturities, all frequencies and day counts, random settlement, coupons 0–12%, yields 1–15%. Single process, one run.
- Price from yield: 6,801 bonds/s; p50 112 μs, p95 381 μs, p99 452 μs.
- Yield from price: 185 bonds/s; p50 4.2 ms, p95 13.8 ms, p99 16.1 ms.
Numbers vary by machine and run.

## 7. Trade-Off Analysis & Scalability Limits
Trade-off: exactness and determinism (Decimal) over raw speed. At 10x, the bottleneck is non-integer Decimal exponentiation plus about 45 pricing passes per solve. Proposed (not implemented or measured): Newton/secant with bisection fallback, cached schedules per maturity and frequency, reused cash-flow structure, a process pool.
Out of scope: business-day/holiday adjustment, stub periods, floating-rate or callable bonds, ex-coupon periods, 30/360 February rules, market data feeds. Known simplification: for ACT/360 and ACT/365F, w comes from the accrual year fraction, so just before a coupon w can be slightly negative and accrued can exceed one coupon; documented and tested.

## 8. AI Assistance Audit Log
Tool: Claude Code (Claude Sonnet 5.5). Flawed output: its first schedule test had self-comparing assertions (`x.day == x.day`) and an always-true line, so the suite was green while testing nothing. Found by re-reading the passing run; replaced with real month-end checks and an explicit expected list, and a week accrued-interest bound was tightened. Details in `docs/AI_LOG.md`.
