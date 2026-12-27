"""Sweep-and-reclaim backtest on NQ: signals on 3-minute candles, fills replayed on 1-minute bars.

Usage: python research/sweep_reclaim_backtest.py DATA_DIR [--check]
DATA_DIR holds Tradovate market_history responses (JSON, barSize 1 and 3) for NQ and ES contracts.
Research only: nothing here places orders. The rules are described in sweep_reclaim_results.md.
"""
import argparse
import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd

TICK = 0.25
STOP_PAD = 5.0        # points beyond the sweep's extreme
MAX_RISK = 60.0       # points
ORDER_MINUTES = 30    # life of the retest order
FIRST, LAST = 576, 900   # signal candles that start from 9:36 to 14:57 New York time
FLAT = 959            # exit at the close of the 15:59 bar
MAX_LOSSES = 2        # per day
COMMISSION = 0.75     # points per contract, round trip ($1.50 on MNQ)
SLIP = TICK           # on market and stop fills; limit fills need a trade through the price
CHOOSE, HOLDOUT = 2025, 2026


def load(data_dir, root, size):
    frames = []
    for f in glob.glob(str(Path(data_dir) / "*")):
        try:
            j = json.load(open(f))
        except (ValueError, IsADirectoryError):
            continue
        if isinstance(j, dict) and j.get("barSize") == size and j["symbol"].startswith(root) and j["bars"]:
            frames.append(pd.DataFrame(j["bars"]).assign(symbol=j["symbol"]))
    if not frames:
        return None
    d = pd.concat(frames).drop_duplicates(["symbol", "timestamp"])
    t = pd.to_datetime(d.timestamp, utc=True).dt.tz_convert("America/New_York")
    d["t"], d["m"] = t, t.dt.hour * 60 + t.dt.minute
    # The trading day starts at 18:00 New York time.
    d["day"] = (t.dt.tz_localize(None) + pd.Timedelta(hours=6)).dt.normalize()
    d["vol"] = d.upVolume + d.downVolume
    if size == 3:   # overlapping contracts on one day: keep the busier one
        v = d.groupby(["day", "symbol"]).vol.sum().reset_index().sort_values("vol")
        d = d.merge(v.drop_duplicates("day", keep="last")[["day", "symbol"]], on=["day", "symbol"])
    return d.sort_values("t").reset_index(drop=True)


def add_trend_columns(nq):
    """Back-adjust contract rolls, then attach the last completed 1-hour close and its 20-period average."""
    adj, off, prev = np.zeros(len(nq)), 0.0, None
    for sym, g in nq.groupby("symbol", sort=False):
        if prev is not None:
            off += prev - g.open.iloc[0]
        adj[g.index] = off
        prev = g.close.iloc[-1]
    nq["adj"] = adj
    hour = nq.t.dt.floor("h")
    h = (nq.close + nq.adj).groupby(hour).last()
    known = pd.DataFrame({"hc": h.shift(1), "hema": h.ewm(span=20, adjust=False).mean().shift(1)})
    nq["h1"] = (known.hc - known.hema).reindex(hour).to_numpy()
    nq["ema3"] = (nq.close + nq.adj).ewm(span=20, adjust=False).mean() - nq.adj
    return nq


def replay(b, s, at, entry, risk, target, lows, market):
    """Play one trade on 1-minute bars b. Ties inside a bar go to the stop.

    Returns fill time, end time, time of the first exit, last exit type, whether 1R was reached, and the rest's points.
    """
    m, o, h, l, c = b
    stop, t1 = entry - s * risk, entry + s * risk
    filled, half, be, i1, first = market, False, False, None, None
    fill_at = at + 2 if market else None
    if market:
        entry_px = entry + s * SLIP
    else:
        entry_px = entry
    for i in range(np.searchsorted(m, at + 3), len(m)):
        worst, best = (l[i], h[i]) if s > 0 else (h[i], l[i])
        fresh = False
        if not filled:
            if s * (worst - entry) <= -TICK:
                filled = fresh = True
                fill_at = m[i]
            elif m[i] >= at + 3 + ORDER_MINUTES or s * (best - t1) >= 0 or m[i] >= FLAT:
                return None
            else:
                continue
        if s * (worst - stop) <= 0:
            px = o[i] if not fresh and s * (o[i] - stop) < 0 else stop
            return fill_at, m[i], first or m[i], "stop", half, s * (px - entry_px) - SLIP
        if not half and not fresh and s * (best - t1) >= TICK:
            half, i1, first = True, m[i] // 3, m[i]
        if half and s * (best - target) >= TICK:
            return fill_at, m[i], first or m[i], "target", half, s * (target - entry_px)
        if m[i] >= FLAT:
            return fill_at, m[i], first or m[i], "time", half, s * (c[i] - entry_px) - SLIP
        # Break-even: a 3-minute swing beyond entry that forms after the first exit.
        if half and not be and m[i] % 3 == 2 and m[i] // 3 - 1 > i1:
            k = m[i] // 3
            if k in lows[s] and k - 1 in lows[s] and k - 2 in lows[s]:
                x, y, z = lows[s][k - 2], lows[s][k - 1], lows[s][k]
                if y < x and y < z and y > s * entry:
                    be, stop = True, entry
    return None


def day_signals(day, g, b, prev, trend, es):
    """All setups of one day with their replayed outcome and what was known when the signal candle closed."""
    g = g.reset_index(drop=True)
    m = g.m.to_numpy()
    o, h, l, c, vol = (g[k].to_numpy() for k in ["open", "high", "low", "close", "vol"])
    pre, asia = (m >= 180) & (m < 570), (m >= 1080) | (m < 180)
    vwap = (((g.high + g.low + g.close) / 3 * g.vol).cumsum() / g.vol.cumsum()).to_numpy()
    rth = np.flatnonzero((m >= 570) & (m < 960))
    lows = {1: dict(zip(m[rth] // 3, l[rth])), -1: dict(zip(m[rth] // 3, -h[rth]))}
    day_open, rth_open = o[0], o[rth[0]]
    levels = {"preopen": (l[pre].min(), h[pre].max())}
    if asia.sum() > 100:
        levels["asia"] = (l[asia].min(), h[asia].max())
    if prev:
        levels["prior_day"] = (prev["low"], prev["high"])
    onlo, onhi = l[:rth[0]].min(), h[:rth[0]].max()
    out = []

    def emit(kind, s, i, entry, ext, target, start, market=False):
        risk = abs(entry - ext) + STOP_PAD
        if target is None:
            target = entry + s * 2 * risk
        if not FIRST <= m[i] < LAST or risk > MAX_RISK or s * (target - entry) <= risk:
            return
        r = replay(b, s, m[i], entry, risk, target, lows, market)
        if r is None:
            return
        base = vol[max(0, start - 10):start].mean()
        f = dict(
            trend_1h=s * g.h1[i] > 0, trend_day=s * trend > 0 if trend else None,
            trend_overnight=s * (rth_open - day_open) > 0, vwap_side=s * (c[i] - vwap[i]) > 0,
            prior_close=s * (c[i] - prev["close"]) > 0 if prev else None,
            vwap_near=abs(entry - vwap[i]) <= 0.001 * entry,
            volume_spike=vol[start:i + 1].max() >= 1.5 * base and i - start < 3,
            overnight_level=entry == (onlo if s > 0 else onhi) if kind == "preopen" else None,
            prior_day_level=None, es_divergence=None)
        if prev:
            pd_level = prev["low"] if s > 0 else prev["high"]
            f["prior_day_level"] = s * (pd_level - ext) > 0 and s * (c[i] - pd_level) > 0
        if es is not None and kind == "preopen" and m[i] in es[2]:
            f["es_divergence"] = es[3][m[i]] >= es[1] if s > 0 else es[2][m[i]] <= es[0]
        fill, end, end_1r, how, half, rest = r
        first = risk - (SLIP if market else 0) if half else rest
        out.append(dict(day=day, kind=kind, side=s, at=m[i], fill=fill, end=end, end_1R=end_1r, exit=how, hit1=half,
                        entry=entry, risk=risk, pts=(first + rest) / 2 - COMMISSION,
                        pts_1R=first - COMMISSION, **f))

    for kind, (lo, hi) in levels.items():
        sweep = {1: None, -1: None}
        for i in rth:
            for s in (1, -1):
                lvl, worst = (lo, l[i]) if s > 0 else (hi, h[i])
                if s * (worst - lvl) >= 0:
                    sweep[s] = None
                    continue
                ext, start = sweep[s] or (worst, i)
                sweep[s] = (min(ext, worst) if s > 0 else max(ext, worst), start)
                if s * (c[i] - lvl) > 0:
                    emit(kind, s, i, lvl, sweep[s][0], hi if s > 0 else lo, start)
                    sweep[s] = None
    # Pullback: closes beyond the 20-candle average, then a close back over it, with VWAP and 1-hour trend.
    ema, ext, start = g.ema3.to_numpy(), None, None
    side = None
    for i in rth:
        now = 1 if c[i] >= ema[i] else -1
        if side is not None and now != side:
            e = min(ext, l[i]) if now > 0 else max(ext, h[i])
            if now * (c[i] - vwap[i]) > 0 and now * g.h1[i] > 0:
                emit("pullback", now, i, c[i], e, None, start, market=True)
            side = None
        if side is None:
            side, ext, start = now, (l[i] if now < 0 else h[i]), i
        ext = min(ext, l[i]) if now < 0 else max(ext, h[i])
    return out


def build(data_dir):
    nq3 = add_trend_columns(load(data_dir, "NQ", 3))
    nq1 = load(data_dir, "NQ", 1)
    es3 = load(data_dir, "ES", 3)
    ones = {k: g for k, g in nq1[(nq1.m >= 570) & (nq1.m < 960)].groupby(["day", "symbol"])}
    es_days = {}
    if es3 is not None:
        for day, e in es3.groupby("day"):
            p, r = e[(e.m >= 180) & (e.m < 570)], e[(e.m >= 570) & (e.m < 960)]
            if len(p) > 100 and len(r) > 100:
                es_days[day] = (p.high.max(), p.low.min(), dict(zip(r.m, r.high.cummax())),
                                dict(zip(r.m, r.low.cummin())))
    prev, trend, level, ema, rows, days = None, None, 0.0, None, [], []
    for day, g in nq3.groupby("day"):
        rth = g[(g.m >= 570) & (g.m < 960)]
        if len(rth) < 125 or ((g.m >= 180) & (g.m < 570)).sum() < 120:   # holidays and half days
            continue
        sym = g.symbol.iloc[0]
        same = prev is not None and prev["sym"] == sym
        b = ones.get((day, sym))
        if b is not None and len(b) >= 380:
            days.append(day)
            rows += day_signals(day, g, [b[k].to_numpy() for k in ["m", "open", "high", "low", "close"]],
                                prev if same else None, trend, es_days.get(day))
        close = rth.close.iloc[-1]
        level += close - (prev["close"] if same else rth.open.iloc[0])
        ema = level if ema is None else ema + (level - ema) * 2 / 21
        trend = level - ema
        prev = dict(sym=sym, close=close, high=rth.high.max(), low=rth.low.min())
    t = pd.DataFrame(rows)
    t["R"], t["R_1R"] = t.pts / t.risk, t.pts_1R / t.risk
    return t, pd.DatetimeIndex(days)


def sequence(t, col="pts", max_losses=MAX_LOSSES):
    """One position at a time, and no new trade after the daily loss limit."""
    keep, day, busy, losses = [], None, -1, 0
    for r in t.sort_values(["day", "at", "fill"]).itertuples():
        if r.day != day:
            day, busy, losses = r.day, -1, 0
        if r.at + 2 < busy or losses >= max_losses:
            continue
        keep.append(r.Index)
        busy = r.end_1R if col == "pts_1R" else r.end
        losses += getattr(r, col) < 0
    return t.loc[keep]


def stats(t, days, col="pts"):
    n = len(t)
    if n < 10:
        return dict(n=n)
    p, R = t[col], t[col] / t.risk
    eq = p.cumsum()
    daily = p.groupby(t.day).sum()
    w = p > 0
    return dict(n=n, per_week=round(n / len(days) * 5, 1), win=round(100 * w.mean(), 1),
                hit1R=round(100 * t.hit1.mean(), 1), avgR=round(R.mean(), 3),
                t=round(R.mean() / (R.std() / n ** .5), 2), avg_pts=round(p.mean(), 2),
                total=round(eq.iloc[-1]), max_dd=round((eq.cummax().clip(lower=0) - eq).max()),
                worst_day=round(daily.min()), pf=round(p[w].sum() / -p[~w].sum(), 2))


def evaluate(t, days, plan, risk_usd, col="pts"):
    """Start a $50K evaluation on every trading day and run it to a pass, a breach or the end of the data.

    Open losses are checked at each trade's full stop, because the limits apply to equity at any moment.
    """
    dd, daily_limit, consistency = {"growth": (2000, None, .4), "pro": (3000, 1000, .5)}[plan]
    c = (risk_usd / (t.risk * 2)).astype(int).clip(upper=50)   # MNQ is $2 a point; 5 minis = 50 micros
    if col == "pts":
        c = c // 2 * 2                                        # two equal halves
    x = pd.DataFrame(dict(day=t.day, usd=t[col] * 2 * c, stop=(t.risk + SLIP + COMMISSION) * 2 * c, hit=t.hit1))
    by_day = {d: list(zip(g.usd, g.stop, g.hit)) for d, g in x[c > 0].groupby("day")}
    res, length = [], []
    for k in range(len(days)):
        bal = peak = 0.0
        best, verdict = 0.0, "open"
        for j in range(k, len(days)):
            floor = min(0.0, peak - dd)
            start = bal
            for usd, stop, hit in by_day.get(days[j], []):
                low = bal + min(usd, 0 if hit else -stop if usd < 0 else 0)
                if low <= floor or (daily_limit and low <= start - daily_limit):
                    verdict = "fail"
                    break
                bal += usd
            if verdict == "fail":
                break
            peak, best = max(peak, bal), max(best, bal - start)
            if bal >= 3000 and best <= consistency * bal:
                verdict = "pass"
                break
        res.append(verdict)
        length.append(j - k + 1)
    res, length = np.array(res), np.array(length)
    done = res != "open"
    return dict(plan=plan, risk=risk_usd, passed=round(100 * (res == "pass").mean()),
                failed=round(100 * (res == "fail").mean()), unfinished=round(100 * (~done).mean()),
                pass_of_finished=round(100 * (res[done] == "pass").mean()) if done.any() else None,
                median_days_to_pass=np.median(length[res == "pass"]) if (res == "pass").any() else None)


FILTERS = ["prior_close", "trend_day", "trend_1h", "trend_overnight", "vwap_side", "vwap_near", "volume_spike",
           "overnight_level", "prior_day_level", "es_divergence"]
TRENDS = ["trend_1h", "trend_day", "trend_overnight", "vwap_side"]
SETS = {"preopen": ["preopen"], "all levels": ["preopen", "asia", "prior_day"], "pullback": ["pullback"],
        "levels+pullback": ["preopen", "asia", "prior_day", "pullback"]}


def show(title, rows):
    print("\n" + title)
    print(pd.DataFrame(rows).to_string(index=False))


def report(t, days, title):
    print(f"\n===== {title}: {len(days)} days =====")
    p = t[t.kind == "preopen"]
    x = sequence(p)
    show("Plain setup", [dict(set=k, **stats(v, days)) for k, v in
                         [("all", x), ("long", x[x.side > 0]), ("short", x[x.side < 0])]]
         + [dict(set="all out at 1R", **stats(sequence(p, "pts_1R"), days, "pts_1R"))])
    rows = []
    for k in FILTERS:
        rows.append(dict(filter=k, **stats(sequence(p[p[k] == True]), days)))        # noqa: E712
        rows.append(dict(filter="  without it", **stats(sequence(p[p[k] == False]), days)))   # noqa: E712
    show("Each confluence alone", rows)
    rows = []
    for name, kinds in SETS.items():
        q = t[t.kind.isin(kinds)]
        for tr in [None] + TRENDS:
            z = q if tr is None else q[q[tr] == True]                                # noqa: E712
            for col, ex in (("pts", "half at 1R"), ("pts_1R", "all at 1R")):
                rows.append(dict(entries=name, trend=tr or "none", exit=ex, **stats(sequence(z, col), days, col)))
    show("More entries, with and without a trend filter", rows)


# Fixed after looking at 2025 only, then checked once on 2026.
PICKS = [("plain rules", "preopen", [], "pts"),
         ("plain + volume spike", "preopen", ["volume_spike"], "pts"),
         ("all levels, 1-hour trend", "all levels", ["trend_1h"], "pts"),
         ("all levels, VWAP trend, out at 1R", "all levels", ["vwap_side"], "pts_1R"),
         ("pullback, out at 1R", "pullback", [], "pts_1R"),
         ("levels + pullback, VWAP trend, out at 1R", "levels+pullback", ["vwap_side"], "pts_1R")]


def pick(t, kinds, filters, col):
    t = t[t.kind.isin(SETS[kinds])]
    for f in filters:
        t = t[t[f] == True]   # noqa: E712
    return sequence(t, col)


def check(t, days):
    rows = []
    for name, kinds, filters, col in PICKS:
        for y in (CHOOSE, HOLDOUT):
            x = pick(t[t.day.dt.year == y], kinds, filters, col)
            rows.append(dict(rules=name, year=y, **stats(x, days[days.year == y], col)))
    show("Picked on 2025, checked on 2026", rows)
    rows = []
    for name, kinds, filters, col in PICKS:
        x = pick(t, kinds, filters, col)
        for plan in ("growth", "pro"):
            for usd in (150, 300, 500):
                rows.append(dict(rules=name, **evaluate(x, days, plan, usd, col)))
    # Reference: the most active version's trades, with a fair coin deciding +1R or -1R and no costs.
    coin = pick(t, "levels+pullback", ["vwap_side"], "pts_1R").copy()
    rng = np.random.default_rng(1)
    coin["hit1"] = rng.random(len(coin)) < .5
    coin["pts_1R"] = np.where(coin.hit1, coin.risk, -coin.risk)
    for plan in ("growth", "pro"):
        for usd in (150, 300, 500):
            rows.append(dict(rules="coin flip, no costs", **evaluate(coin, days, plan, usd, "pts_1R")))
    show("50K evaluations started on every trading day, 2025-2026", rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--check", action="store_true", help="also check the picked versions on the held-back year")
    a = ap.parse_args()
    t, days = build(a.data_dir)
    days = days[days.year >= CHOOSE]
    t = t[t.day.dt.year >= CHOOSE]
    report(t[t.day.dt.year == CHOOSE], days[days.year == CHOOSE], str(CHOOSE))
    if a.check:
        check(t, days)


if __name__ == "__main__":
    main()
