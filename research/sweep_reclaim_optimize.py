"""Grid search for the sweep-and-reclaim rules, scored on neighborhoods of settings instead of single best points.

Usage: python research/sweep_reclaim_optimize.py DATA_DIR [--verify YEAR]
Without --verify it searches 2025-2026 and prints the choice, plus a choose-on-2025, check-on-2026 run.
--verify YEAR scores the frozen CHOICES on a year that the search never used.
"""
import argparse
import itertools
from multiprocessing import Pool

import numpy as np
import pandas as pd

import sweep_reclaim_backtest as sr

PADS = [2, 5, 10, 15]             # stop distance beyond the sweep, points
TARGETS = [0.75, 1.0, 1.5, 2.0]   # take everything off at this multiple of the risk
MAX_RISKS = [30, 60, 100]         # skip wider stops, points
LOSSES = [1, 2, 3]                # stop for the day after this many losses
WINDOWS = {"all day": (576, 900), "to 11:00": (576, 660), "10:00 to 13:00": (600, 780), "from 12:00": (720, 900)}
ENTRIES = [(e, t) for e in ("all levels", "levels+pullback") for t in ("off", "vwap", "1h", "both")] + [("pullback", "off")]
MIN_PER_WEEK = 4                  # the strategy has to trade often
MULTIPLE = 1.0


def replay_multiple(b, s, at, entry, risk, target, lows, market):
    """Like sr.replay, but the whole position leaves at MULTIPLE times the risk."""
    m, o, h, l, c = b
    stop, goal = entry - s * risk, entry + s * risk * MULTIPLE
    filled, fill_at = market, at + 2
    px_in = entry + s * sr.SLIP if market else entry
    for i in range(np.searchsorted(m, at + 3), len(m)):
        worst, best = (l[i], h[i]) if s > 0 else (h[i], l[i])
        fresh = False
        if not filled:
            if s * (worst - entry) <= -sr.TICK:
                filled = fresh = True
                fill_at = m[i]
            elif m[i] >= at + 3 + sr.ORDER_MINUTES or s * (best - entry - s * risk) >= 0 or m[i] >= sr.FLAT:
                return None
            else:
                continue
        if s * (worst - stop) <= 0:
            px = o[i] if not fresh and s * (o[i] - stop) < 0 else stop
            return fill_at, m[i], m[i], "stop", False, s * (px - px_in) - sr.SLIP
        if not fresh and s * (best - goal) >= sr.TICK:
            return fill_at, m[i], m[i], "target", False, s * (goal - px_in)
        if m[i] >= sr.FLAT:
            return fill_at, m[i], m[i], "time", False, s * (c[i] - px_in) - sr.SLIP
    return None


def build(args):
    global MULTIPLE
    data_dir, pad, MULTIPLE = args
    sr.STOP_PAD, sr.MAX_RISK, sr.replay = pad, max(MAX_RISKS), replay_multiple
    t, days = sr.build(data_dir)
    return (pad, args[2]), t, days


def choose_trades(t, entries, trend, max_risk, window, losses):
    lo, hi = WINDOWS[window]
    k = t.kind.isin(sr.SETS[entries]) & (t.risk <= max_risk) & (t["at"] >= lo) & (t["at"] < hi)
    if trend in ("vwap", "both"):
        k &= t.vwap_side
    if trend in ("1h", "both"):
        k &= t.trend_1h
    return sr.sequence(t[k], "pts", losses)


def search_one(args):
    (pad, mult), t, days = args
    rows = []
    for (e, tr), mr, w, ml in itertools.product(ENTRIES, MAX_RISKS, WINDOWS, LOSSES):
        x = choose_trades(t, e, tr, mr, w, ml)
        for y in (2025, 2026):
            r = x.R[x.day.dt.year == y]
            rows.append((pad, mult, e, tr, mr, w, ml, y, len(r) / (days.year == y).sum() * 5, r.mean(),
                         r.mean() / r.std() * len(r) ** .5 if len(r) > 2 else np.nan))
    return pd.DataFrame(rows, columns=["pad", "mult", "entries", "trend", "max_risk", "window", "losses", "year",
                                       "per_week", "avgR", "t"])


KEYS = ["pad", "mult", "entries", "trend", "max_risk", "window", "losses"]


def score(g, years):
    """Mean t-statistic of a setting and of every setting one step away in stop, target, max risk or loss limit."""
    x = g[g.year.isin(years)].groupby(KEYS, sort=False).agg(per_week=("per_week", "mean"), avgR=("avgR", "mean"),
                                                             t=("t", "mean")).reset_index()
    look = {tuple(r[:7]): r[-1] for r in x.itertuples(index=False)}
    axes = {0: PADS, 1: TARGETS, 4: MAX_RISKS, 6: LOSSES}
    out = []
    for key in look:
        near = [look[key]]
        for ax, vals in axes.items():
            i = vals.index(key[ax])
            near += [look[key[:ax] + (vals[j],) + key[ax + 1:]] for j in (i - 1, i + 1) if 0 <= j < len(vals)]
        out.append(np.mean(near))
    x["near_t"] = out
    return x[x.per_week >= MIN_PER_WEEK].sort_values("near_t", ascending=False)


def detail(cache, row):
    t, days = cache[(row.pad, row.mult)]
    return choose_trades(t, row.entries, row.trend, row.max_risk, row.window, row.losses), days


# Frozen after the 2025-2026 search, before the verification year was loaded.
CHOICES = [(15, 1.0, "levels+pullback", "vwap", 100, "10:00 to 13:00", 1),   # main choice
           (15, 1.5, "levels+pullback", "vwap", 100, "10:00 to 13:00", 1),
           (15, 2.0, "levels+pullback", "1h", 100, "10:00 to 13:00", 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--verify", type=int)
    a = ap.parse_args()
    pd.set_option("display.width", 220)
    grid = [(a.data_dir, p, m) for p, m in itertools.product(PADS, TARGETS)]
    if a.verify:
        grid = sorted({(a.data_dir, c[0], c[1]) for c in CHOICES})
    with Pool() as pool:
        built = pool.map(build, grid, chunksize=1)
        cache = {k: (t, d) for k, t, d in built}
        if not a.verify:
            g = pd.concat(pool.map(search_one, built, chunksize=1))
    if a.verify:
        rows, evals = [], []
        for c in CHOICES:
            x, days = detail(cache, pd.Series(c, index=KEYS))
            for y in sorted({a.verify, 2025, 2026}):
                yd = days[days.year == y]
                xy = x[x.day.dt.year == y]
                rows.append(dict(choice=c, year=y, **sr.stats(xy, yd)))
                if y == a.verify:
                    evals += [dict(choice=c, **sr.evaluate(xy, yd, p, usd, "pts_1R")) for p in ("growth", "pro")
                              for usd in (150, 300, 500)]
        sr.show("Frozen choices by year", rows)
        sr.show(f"50K evaluations started in {a.verify}", evals)
        return
    n = len(g) // 2
    both = score(g, [2025, 2026])
    pos = g.pivot_table(index=KEYS, columns="year", values="avgR")
    print(f"{n} settings tried; {(pos > 0).all(axis=1).sum()} positive after costs in both years; "
          f"{len(both)} trade at least {MIN_PER_WEEK} times a week")
    print("\nTop settings on 2025-2026, by neighborhood\n", both.head(15).round(3).to_string(index=False))
    first = score(g, [2025])
    print("\nTop settings on 2025, with their 2026 result")
    later = g[g.year == 2026].set_index(KEYS)
    top = first.head(20).copy()
    top["avgR_2026"] = [later.loc[tuple(r[:7]), "avgR"] for r in top.itertuples(index=False)]
    print(top.round(3).to_string(index=False))
    print("mean 2026 result of the top 20:", round(top.avgR_2026.mean(), 3))
    rows = []
    for r in both.head(3).itertuples():
        x, days = detail(cache, r)
        rows += [dict(setting=tuple(r[1:8]), year=y, **sr.stats(x[x.day.dt.year == y], days[days.year == y]))
                 for y in (2025, 2026)]
    sr.show("Best three in detail", rows)


if __name__ == "__main__":
    main()
