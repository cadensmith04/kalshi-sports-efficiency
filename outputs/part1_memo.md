# Part 1 memo: are Kalshi sports game prices calibrated?

Final, Dec 22, 2026. Sources: `outputs/part1/*.csv`, produced by `src/part1_final.py`.

## Data
Settled Kalshi game markets for NBA, NFL, college football, men's college basketball and MLB. One randomly chosen side per game. Price is the bid/ask midpoint 5 minutes before the scheduled start, from minute candles; quotes older than 60 minutes are dropped.

* **Design sample (primary):** 12,066 games starting Apr 2025 to Aug 31, 2026. The Part 2 rules come from this sample.
* **Full sample (robustness):** 16,275 games through Dec 14, 2026. Sep to Dec 14 was seen in the first Part 1 pass, so it is not used as an unseen test.

## Headline
Prices are calibrated. The logistic calibration slope is 0.988 (95% CI 0.939 to 1.036), and 1.0 is perfect. Brier score 0.203. Between 10 and 95 cents, no price bucket misses its win rate by more than 2.7 cents, and most miss by under 2.

## The tails (the favorite longshot pattern)
| Bucket | Games | Price | Win rate | Edge | 95% CI (day clustered) |
|---|---|---|---|---|---|
| 5 to 10c longshots | 295 | 7.5c | 3.7% | -3.8c | -5.9 to -1.5 |
| 95 to 100c favorites | 292 | 97.2c | 99.7% | +2.5c | +1.7 to +2.9 |

Longshots are overpriced and heavy favorites are underpriced, by about 2 to 4 cents per contract.

## Net of costs
Buying at the ask and paying Kalshi's taker fee (rounded up per contract, which is conservative):
* Buy YES on 95c+ favorites: **+0.82c per contract**.
* Buy NO against 5 to 10c longshots: **+2.17c per contract**.
* Every other bucket is negative on both sides.

## Robustness
| Check | Slope | 95c+ edge | 5 to 10c edge |
|---|---|---|---|
| Primary (design sample, mid, 5 min before) | 0.988 | +2.47c | -3.79c |
| Full sample through Dec 14 | 0.993 | +2.15c | -2.81c |
| Last trade price instead of mid | 0.985 | +1.76c | -3.64c |
| 1 hour before start | 0.986 | +2.49c | -3.72c |
| 6 hours before start | 0.989 | +2.21c | -3.77c |
| 24 hours before start | 1.024 | +2.47c | -2.67c |

The tail pattern holds under every definition. Clustering the bootstrap by game day (games on the same day share news and bettors) leaves both tail intervals clear of zero.

## By sport (design sample)
NBA (slope 1.00), college basketball (1.00) and college football (1.02) are calibrated. MLB (0.86) and NFL (0.87) show slopes below 1, meaning their prices are slightly too extreme. NFL has only 374 games, and MLB prices rarely reach the tails, so neither result is precise.

## Timing and liquidity
Spreads average 6.3 cents a day before the start and 1.2 cents in the final hour. Calibration is the same at every snapshot, so prices are accurate early on but expensive to trade until the final hours.

## Caveats
* About 20 months of data. The tails hold about 600 games together.
* About 60 bucket by sport cells were examined. The tail results survive that (t = 7.2 and 3.4), but single sport cells with |t| near 2 do not.
* The fee is modeled per single contract, which overstates it for larger orders.

## Takeaway
Kalshi's pregame sports prices are efficient within trading costs everywhere except the extreme tails. There, a small favorite longshot bias leaves about 1 to 2 cents per contract after fees. Part 2 tests whether that survives realistic trading.
