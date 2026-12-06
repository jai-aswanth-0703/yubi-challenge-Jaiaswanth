# AI Assistance Audit Log

Tool: Claude Code (Claude Sonnet 5.5) in the Claude desktop app. It wrote the first draft of the code, tests and docs;
the spec (CONTEXT.md, PROMPTS.md) was supplied by the candidate. Entries below are only things that actually happened in this session.

## 1. Vacuous tests that could not fail (AI-written, caught on review, fixed)
- **What:** In `tests/unit/test_schedule.py` the first draft of `test_month_end_stays_month_end` contained
  `assertEqual(x.day, x.day)` (compares a value to itself) and an `assertEqual(ds, [...][0:0] or ds)` line that is always true.
  The suite was green (18 tests OK), but those assertions proved nothing about month-end behaviour.
- **How noticed:** re-reading the test file after the green run, not from a failure.
- **Fix:** replaced it with a real check that every date in month-end schedules (Feb-28, Jun-30, Aug-31 maturities, all frequencies)
  is the last day of its month, plus an explicit expected list for a 30 June maturity at semi-annual frequency.

## 2. Weak accrued-interest invariant (AI-written, caught on review, fixed)
- **What:** The first draft of the `0 <= accrued < coupon` test used a one-line conditional expression
  (`... + 1e-20 if coupon else 1`) whose precedence made the bound far looser than intended for coupon bonds, and a strict `<` would fail for zero-coupon bonds (0 < 0).
- **How noticed:** reading the draft after the full suite passed; the test was green for the wrong reason.
- **Fix:** `assertLessEqual(accrued, face * coupon / frequency)`, applied to 30/360 and ACT/ACT only.
  ACT/360 and ACT/365F can legitimately exceed one coupon under the documented `w = 1 - f*yf` simplification;
  a separate test (`KnownSimplificationTests`) pins that behaviour down instead of hiding it.

## 3. Design flag raised before coding (not a bug in code)
- During orientation the AI flagged that the spec's `w = 1 - f*yf` goes negative for ACT/360 with annual coupons the day before a coupon.
  The candidate approved "no clamp, document it". It was then verified by a test (see entry 2).

## Process notes
- Oracle tests from CONTEXT.md section 5 were written first and failed (module not found), then passed once `pricing.py` existed.
  The oracle values were not edited.
- Verification was done by running the real test suite, CLI, benchmark and the Docker image; nothing here is quoted from memory.
