# Candle timing on NQ: results

Question: does a candle build its tail first and its body later (1-hour: after about 30 minutes, 15-minute: after about 7), and which minute is best for buying?

Data: `CME_MINI:NQ1!` on TradingView, full electronic session. 1-minute bars from 2023-12-28 to 2026-12-22 (17,588 one-hour and 70,372 fifteen-minute candles). 1-minute history does not go further back on this plan, so the 1-hour check on older data uses 5-minute bars from 2012-01-03 to 2023-12-26.

"Shuffled" is the comparison: the same candle's minute moves in random order. A real timing habit must beat it.

## How often the pattern happens

| | 1-hour, split at minute 30 | 15-minute, split at minute 7 |
|---|---|---|
| Candles after a green candle | 9,161 | 35,815 |
| First part flat or down, then closes green (all of these candles) | 12.4% | 12.3% |
| Same, green candles only | 24.0% (shuffled 25.2%) | 24.5% (shuffled 26.9%) |
| Second part bigger than the first, green candles only | 47.1% (shuffled 49.4%) | 47.8% (shuffled 52.0%) |
| Closes green when the first part was flat or down | 25% | 25% |

In green 15-minute candles after a green one, price was last at or below the open before minute 7 in 62% of cases (shuffled 58%).

## Buying at each minute after a green candle, sold one minute before the candle ends

Average in basis points (0.01%), before costs. Costs are about 0.33 bp per trade ($4.50 commission plus one tick each way, $14.50 in all).

| 1-hour minute | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 45 | 50 | 55 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Average | 0.54 | 0.41 | 0.29 | 0.20 | 0.10 | 0.05 | 0.15 | 0.13 | 0.05 | 0.04 | -0.12 | -0.13 |

15-minute candles: every minute from 0 to 13 averages between -0.03 and 0.06 bp, so none covers costs.

## Backtests, one contract

| Entry after a green candle | Period | Trades | Average per trade |
|---|---|---|---|
| 1-hour, at the open | 2023-12 to 2026-12 | 9,179 | +$6.95 after costs (total +$63,765, max drawdown $113,471) |
| 1-hour, body starts in minutes 30-55 | 2023-12 to 2026-12 | 3,294 | -$6.65 after costs |
| 15-minute, body starts in minutes 7-12 | 2023-12 to 2026-12 | 9,411 | -$21.17 after costs |
| 1-hour, at the open | 2012 to 2023-12 | 36,349 | +$0.78 before costs |
| 1-hour, at minute 30 | 2012 to 2023-12 | 35,170 | -$0.05 before costs |

"Body starts" means price was at or below the candle's open and closes back above it.

## Limits

- The 1-hour open entry is weak evidence: t = 2.0 as the best of 12 minutes tried, and it did not cover costs in 2012-2023. Holding one contract over the same three years made about $443,000.
- No session split was tested (New York hours versus overnight), and no stops.
- Prices are the continuous contract; exits are one minute before the candle ends.

## Files

- `pinescript/candle_timing_strategy.pine`: the strategy with settings for candle size, minutes, previous candle and trend.
- `research/candle_timing_stats.pine`: produced the pattern and per-minute numbers. Set "Emit from" to a time shortly before the end of the test period; the results appear as trade comments.
