# Sweep and reclaim on NQ/MNQ: results

Tested 2026-12-27. Research only, no orders were placed.

**Result: no version was reliably profitable after costs.** The best simulated pass rate on an FTMO Futures 50K evaluation was about 1 in 5, close to random coin-flip trades. A search over 5,184 settings found a better-looking version, but it lost money on 2024, a year the search had not used. The script's defaults were left alone.

Corrected later the same day: "exit B" trades used to block new trades for too long in the Python test. The exit B rows below are the corrected ones. The conclusion did not change.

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
| All levels, VWAP trend, exit B | 2025 | 199 | 4.2 | 51.3% | -0.031 | +3.02 | 246 | -96 | 1.28 |
| | 2026 | 119 | 2.5 | 44.5% | -0.168 | -1.09 | 566 | -87 | 0.92 |
| Pullback, exit B | 2025 | 637 | 13.4 | 50.5% | -0.022 | +0.36 | 1,049 | -108 | 1.02 |
| | 2026 | 556 | 11.7 | 48.4% | -0.063 | -2.25 | 2,046 | -120 | 0.89 |
| Levels + pullback, VWAP trend, exit B | 2025 | 719 | 15.1 | 51.2% | -0.014 | +1.04 | 995 | -115 | 1.07 |
| | 2026 | 606 | 12.8 | 48.7% | -0.061 | -1.34 | 1,772 | -120 | 0.93 |

Plain setup in 2025: longs won 20.7% of 150 trades (-0.315R), shorts 27.9% of 136 (-0.167R). Taking everything off at 1R won 43.8% of 340 trades (-0.190R).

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

The levels-only version is sensitive to which side of a minute filled first. Counting ties as targets instead turned both years positive in the first run. The bar magnifier, which looks inside the minute, puts it at a net loss over the two years, so the generous figure should not be relied on.

The script also runs on a 3-minute chart (checked December 14 to 18, 2026). Use the 1-minute chart for testing, because 3-minute bars often contain both the stop and the target.

## FTMO Futures 50K simulation

One evaluation started on every trading day of 2025 and 2026. Rules from FTMO's [comparison table](https://ftmo.com/en/futures/comparison-table/) and [trading objectives](https://ftmo.com/en/futures/trading-objectives-and-rules/): Growth has a $3,000 target, $2,000 drawdown and a 40% best-day limit; Pro has a $3,000 target, $3,000 drawdown, $1,000 daily loss and a 50% best-day limit.

Share that passed at $150 / $300 / $500 risk per trade, with the median trading days to pass:

| Version | Growth passed | Growth days | Pro passed | Pro days |
|---|---|---|---|---|
| Plain | 0 / 0 / 0% | | 0 / 0 / 0% | |
| All levels, 1-hour trend | 0 / 0 / 2% | | 0 / 0 / 2% | |
| Plain + volume spike | 0 / 0 / 2% | | 0 / 18 / 7% | - / 122 / 39 |
| All levels, VWAP, exit B | 0 / 5 / 8% | - / 43 / 26 | 0 / 5 / 4% | - / 43 / 23 |
| Pullback, exit B | 0 / 11 / 20% | - / 20 / 14 | 0 / 14 / 22% | - / 26 / 13 |
| Levels + pullback, exit B | 3 / 17 / 17% | 49 / 21 / 12 | 3 / 21 / 17% | 49 / 23 / 11 |
| Coin flips, no costs | 19 / 19 / 18% | 100 / 27 / 10 | 19 / 13 / 14% | 100 / 26 / 8 |

Neighbouring start days share most of their trades, so these are rough estimates. They also include 2025, the year used to pick the versions.

## The 65% win rate on the chart

Default settings on MNQ1!, 1-minute chart, $300 risk per trade, run in TradingView:

| Period | Trades | Win rate | Net after commission | Commission | Max drawdown |
|---|---|---|---|---|---|
| Bars loaded on the chart, Nov 30 to Dec 24, 2026 | 46 | 65.2% | +$3,389 (6.8%) | $242 | $780 (1.5%) |
| 90 days, Sep 28 to Dec 24, 2026 | 151 | 55.0% | +$2,674 (5.3%) | $866 | $2,687 (5.2%) |

The 65.22% comes from the four weeks a 1-minute chart loads without deep backtesting. The three months before December were worse: the account was $1,258 down in late November. An FTMO Growth account started on September 28 would have failed on November 13, because the balance had peaked at +$1,235 on October 16 and then fell more than $2,000 to -$786. A Pro account would have survived but not reached the $3,000 target.

## Search for better settings

`research/sweep_reclaim_optimize.py` tried 5,184 combinations of stop distance (2, 5, 10, 15 points), target (0.75, 1, 1.5, 2 times the risk), maximum stop (30, 60, 100 points), time window, entries, trend filter and daily loss limit. Only 283 made money in both 2025 and 2026. Settings needed at least 4 trades a week, and were ranked by the average of their own score and their neighbors' scores.

The best group used a 15-point stop distance, a 100-point maximum stop, signals from 10:00 to 13:00 only, and one loss per day. Three settings were frozen (commit a0b5ad8) before any 2024 1-minute data was downloaded, then run once on 2024:

| Setting | Trades per week | 2025 | 2026 | 2024 (not used in the search) |
|---|---|---|---|---|
| Main choice: VWAP trend, target 1R | 6.6 | 54.7%, +771 | 54.9%, +1,046 | 49.2%, -326 |
| VWAP trend, target 1.5R | 5.9 | 45.5%, +1,107 | 44.2%, +935 | 42.0%, +63 |
| 1-hour trend, target 2R | 5.6 | 40.4%, +1,125 | 37.8%, +624 | 35.3%, -178 |

Figures are win rate and total points per contract after costs. At $300 risk, the main choice passed none of the FTMO evaluations started in 2024 (89% of Growth and 76% of Pro failed, the rest were unfinished at year end). The original defaults did worse in 2024: 642 trades, 45.3% wins, -2,008 points.

The new settings are less bad than the defaults in all three years, but over the three years the main choice averages +0.03R per trade, which chance alone can explain (t = 1.0). It is not proven enough to change the defaults or pay for an evaluation. The 2024 3-minute data had been used earlier for a rough test of the plain setup, but not for this search.

## December 16, 2026

The range was 26,424.25 to 26,209.75. The first long filled at 9:54 at 26,209.75 with 35.75 points of risk. Half came off at 1R, and the rest stopped at break-even at 10:42, for +17.0 points per contract on average. The high was 26,422.25, so the range-high target was missed by 2 points. The second long filled at 11:00 and lost 17.75 points.

## Limits

- Three years of data and several versions tried, so a small edge could be missed and a good year could be luck.
- News days were not separated, and half days were left out.
- Real fills on fast sweeps can be worse than 1 tick.

Rerun: `python research/sweep_reclaim_backtest.py DATA_DIR --check` and `python research/sweep_reclaim_optimize.py DATA_DIR [--verify 2024]`. The market data is not in the repository.
