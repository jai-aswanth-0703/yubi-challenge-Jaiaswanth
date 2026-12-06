"""Throughput and latency benchmark. Generates bonds deterministically, prices them, prints measured numbers."""
import os
import platform
import random
import sys
import time
from datetime import date, timedelta
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import bondpricer  # noqa: E402,F401  (sets Decimal precision)
from bondpricer.pricing import Bond, full_analytics  # noqa: E402
from bondpricer.solver import yield_from_clean_price  # noqa: E402

N = 3000
SEED = 12345


def cpu_name():
    try:
        with open("/proc/cpuinfo") as fh:
            for line in fh:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return os.environ.get("PROCESSOR_IDENTIFIER") or platform.processor() or "unknown"


def make_bonds(n):
    rng = random.Random(SEED)
    out = []
    for _ in range(n):
        settle = date(2026, 1, 1) + timedelta(days=rng.randrange(0, 365))
        mat = settle + timedelta(days=rng.randrange(400, 365 * 30))
        bond = Bond(Decimal(100), Decimal(rng.randrange(0, 1200)) / 10000, rng.choice((1, 2, 4, 12)),
                    mat, rng.choice(("30/360", "ACT/365F", "ACT/360", "ACT/ACT")))
        out.append((bond, settle, Decimal(rng.randrange(100, 1500)) / 10000))
    return out


def pct(sorted_ns, p):
    return sorted_ns[min(len(sorted_ns) - 1, int(p / 100 * len(sorted_ns)))] / 1000.0


def run(label, fn, items):
    lat = []
    t0 = time.perf_counter_ns()
    for it in items:
        s = time.perf_counter_ns()
        fn(*it)
        lat.append(time.perf_counter_ns() - s)
    total = (time.perf_counter_ns() - t0) / 1e9
    lat.sort()
    print(f"{label:<34} {len(items) / total:>10.0f} bonds/s   p50 {pct(lat, 50):>9.1f} us   "
          f"p95 {pct(lat, 95):>9.1f} us   p99 {pct(lat, 99):>9.1f} us")


def main():
    bonds = make_bonds(N)
    print(f"Python {platform.python_version()} ({platform.python_implementation()}) | {platform.platform()}")
    print(f"CPU: {cpu_name()} | logical cores: {os.cpu_count()} | single process, single thread")
    print(f"{N} generated bonds (seed {SEED}), maturities 1-30y, all frequencies and day counts")
    run("price from yield (full analytics)", lambda b, s, y: full_analytics(b, s, y), bonds)
    from bondpricer.pricing import clean_price
    priced = [(b, s, clean_price(b, s, y)) for b, s, y in bonds]
    run("yield from price (bisection + analytics)", lambda b, s, p: full_analytics(b, s, yield_from_clean_price(b, s, p)), priced)


if __name__ == "__main__":
    main()
