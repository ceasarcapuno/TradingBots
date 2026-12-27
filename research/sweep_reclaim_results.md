# Sweep and reclaim on NQ/MNQ: results

Tested 2026-12-27. Research only, no orders were placed.

**Result: no version was reliably profitable after costs.** The best simulated pass rate on an FTMO Futures 50K evaluation was about 1 in 5, the same as random coin-flip trades.

## Rules tested

- Levels: the pre-open range (03:00 to 09:30 New York). Optional: the Asian range (18:00 to 03:00) and the prior day's regular-session high and low.
- Long: price trades below the low, then a 3-minute candle closes back above it. Limit order at the level, live for 30 minutes, cancelled if price runs 1R first. Shorts mirror this at the high.
- Signal candles start from 9:36 to 14:57. One position at a time. Stop trading after 2 losses in a day. Flat by the close.
- Stop 5 points beyond the sweep. Skip if the risk is over 60 points or the opposite side is less than 1R away.
- Exit A: half off at 1R, rest at the opposite side, stop to break-even after 1R and a higher 3-minute low (lower high for shorts). Exit B: everything off at 1R.
- Extra entry: a pullback to the 20-candle average, in the direction of VWAP and the 1-hour trend.
- Costs: $1.50 per MNQ round trip, plus 1 tick of slippage on stop and market fills. A limit order needs price to trade 1 tick through it.

The original rules left the order lifetime, stop padding, maximum risk, signal hours and loss limit open. Those values are choices made for this test.

## Data and method

NQ 1-minute and 3-minute bars from Tradovate. Signals use 3-minute candles, fills use 1-minute bars, and a minute that touches both stop and target counts as a stop. Versions were picked on 2025 (238 days) and checked on 2026 (237 days). Points are per contract; 1 MNQ point is $2.

| Version | Year | Trades | Per week | Win rate | Avg R | Avg points | Max drawdown (points) | Worst day (points) | Profit factor |
|---|---|---|---|---|---|---|---|---|---|
| Plain pre-open, exit A | 2025 | 286 | 6.0 | 24.1% | -0.245 | -4.64 | 1,605 | -112 | 0.66 |
| | 2026 | 269 | 5.7 | 24.9% | -0.088 | -3.59 | 1,052 | -106 | 0.75 |
| Plain + volume spike, exit A | 2025 | 92 | 1.9 | 33.7% | +0.012 | +0.68 | 351 | -76 | 1.05 |
| | 2026 | 63 | 1.3 | 25.4% | -0.289 | -9.80 | 708 | -106 | 0.43 |
| All levels, 1-hour trend, exit A | 2025 | 192 | 4.0 | 26.6% | -0.241 | -1.87 | 742 | -70 | 0.84 |
| | 2026 | 152 | 3.2 | 24.3% | -0.252 | -3.37 | 928 | -106 | 0.77 |
| All levels, VWAP trend, exit B | 2025 | 179 | 3.8 | 53.1% | +0.009 | +4.00 | 281 | -96 | 1.35 |
| | 2026 | 103 | 2.2 | 42.7% | -0.201 | -1.98 | 541 | -87 | 0.86 |
| Pullback, exit B | 2025 | 552 | 11.6 | 51.1% | -0.008 | +0.72 | 776 | -108 | 1.04 |
| | 2026 | 503 | 10.6 | 46.7% | -0.095 | -3.31 | 2,487 | -120 | 0.85 |
| Levels + pullback, VWAP trend, exit B | 2025 | 617 | 13.0 | 51.9% | +0.002 | +1.61 | 755 | -115 | 1.10 |
| | 2026 | 542 | 11.4 | 47.6% | -0.080 | -2.19 | 2,060 | -120 | 0.89 |

Plain setup in 2025: longs won 20.7% of 150 trades (-0.315R), shorts 27.9% of 136 (-0.167R). Taking everything off at 1R won 44.3% of 309 trades (-0.176R).

## Each confluence alone (plain setup, 2025)

| Confluence | Trades | Win rate | Avg R with it | Avg R without it |
|---|---|---|---|---|
| Volume spike | 92 | 33.7% | +0.012 | -0.326 |
| Overnight level | 142 | 25.4% | -0.166 | -0.274 |
| 1-hour trend | 103 | 27.2% | -0.184 | -0.265 |
| Right side of prior close | 96 | 25.0% | -0.232 | -0.235 |
| Daily trend | 143 | 22.4% | -0.256 | -0.195 |
| Overnight trend | 153 | 20.9% | -0.312 | -0.133 |
| ES divergence | 85 | 15.3% | -0.643 | -0.087 |

Near VWAP (49 trades), right side of VWAP (26) and prior-day level (9) had too few trades to judge. Volume spike was the only one that turned 2025 positive, and it failed in 2026.

## Check in TradingView

The saved strategy on MNQ1!, 1-minute chart, $300 risk per trade:

| Settings | Period | Trades | Win rate | Net | Max drawdown | Profit factor |
|---|---|---|---|---|---|---|
| Default (levels + pullback) | 2025-01 to 2026-12-22 | 1,370 | 50.0% | -$15,201 | $19,836 | 0.92 |
| Levels only, bar magnifier | 2025 | 210 | 50.0% | -$3,681 | $4,963 | 0.88 |
| Levels only, bar magnifier | 2026 | 123 | 55.3% | +$1,554 | $4,125 | 1.10 |

The levels-only version is sensitive to which side of a minute filled first. Counting ties as targets instead gives +5.66 points per trade in 2025 and +2.70 in 2026. The bar magnifier, which looks inside the minute, puts it at a net loss over the two years, so the generous figure should not be relied on.

The script also runs on a 3-minute chart (checked December 14 to 18, 2026). Use the 1-minute chart for testing, because 3-minute bars often contain both the stop and the target.

## FTMO Futures 50K simulation

One evaluation started on every trading day of 2025 and 2026. Rules from FTMO's [comparison table](https://ftmo.com/en/futures/comparison-table/) and [trading objectives](https://ftmo.com/en/futures/trading-objectives-and-rules/): Growth has a $3,000 target, $2,000 drawdown and a 40% best-day limit; Pro has a $3,000 target, $3,000 drawdown, $1,000 daily loss and a 50% best-day limit.

Share that passed at $150 / $300 / $500 risk per trade, with the median trading days to pass:

| Version | Growth passed | Growth days | Pro passed | Pro days |
|---|---|---|---|---|
| Plain | 0 / 0 / 0% | | 0 / 0 / 0% | |
| All levels, 1-hour trend | 0 / 0 / 2% | | 0 / 0 / 2% | |
| Plain + volume spike | 0 / 0 / 2% | | 0 / 18 / 7% | - / 122 / 39 |
| All levels, VWAP, exit B | 0 / 9 / 9% | - / 44 / 23 | 0 / 11 / 5% | - / 46 / 19 |
| Pullback, exit B | 0 / 9 / 17% | - / 27 / 13 | 0 / 16 / 19% | - / 39 / 13 |
| Levels + pullback, exit B | 3 / 21 / 15% | 49 / 24 / 11 | 3 / 23 / 18% | 49 / 25 / 11 |
| Coin flips, no costs | 16 / 17 / 20% | 110 / 33 / 14 | 16 / 16 / 19% | 110 / 33 / 9 |

Neighbouring start days share most of their trades, so these are rough estimates. They also include 2025, the year used to pick the versions.

## December 16, 2026

The range was 26,424.25 to 26,209.75. The first long filled at 9:54 at 26,209.75 with 35.75 points of risk. Half came off at 1R, and the rest stopped at break-even at 10:42, for +17.0 points per contract on average. The high was 26,422.25, so the range-high target was missed by 2 points. The second long filled at 11:00 and lost 17.75 points.

## Limits

- Two years of data and several versions tried, so a small edge could be missed and a good year could be luck.
- News days were not separated, and half days were left out.
- Real fills on fast sweeps can be worse than 1 tick.

Rerun: `python research/sweep_reclaim_backtest.py DATA_DIR --check`. The market data is not in the repository.
