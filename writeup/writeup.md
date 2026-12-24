---
title: "Are sports prediction markets efficient? A dollar measured backtest"
subtitle: "Calibration, favorite longshot bias, and a walk forward test on Kalshi game contracts"
author: "Caden Smith"
date: "December 2026"
---

## Summary

I tested whether Kalshi's pregame prices for NBA, NFL, college football, men's college basketball and MLB games are efficient, and measured every result in cents per contract and dollars net of fees.

* **Prices are calibrated.** Across 12,066 games in the design sample, the logistic calibration slope is 0.988 (95% CI 0.939 to 1.036), where 1.0 is perfect.
* **The tails are not.** Favorites priced at 95c or more win 2.5c per contract more often than their price implies (CI +1.7 to +2.9). Longshots priced 5c to 10c win 3.8c less often (CI −5.9 to −1.5). This is the favorite longshot bias seen in sportsbooks and racetracks.
* **After costs, the edge is about one cent.** Buying favorites at the ask and paying Kalshi's taker fee leaves +0.8c per contract.
* **A walk forward backtest of six frozen tail rules** roughly broke even in development (−$5 on $10,000, 315 positions), made +$428 in a partially seen fall period (Sharpe 2.1, deflated Sharpe probability 0.56), and lost $40 on 14 positions in an unseen forward week. One cent of worse execution removes the edge entirely.

**Conclusion:** Kalshi's pregame sports prices are efficient within trading costs. The favorite longshot bias is real and statistically strong, but it is worth about a cent per contract, which is not enough to survive realistic execution at scale.

![Headline: cumulative net P&L of the frozen tail rules, $10,000 bankroll, net of the ask and Kalshi fees.](headline_pnl.png)

## 1. Question and why it matters

A prediction market contract pays $1 if an event happens and $0 if not, so its price is the market's probability. If the market is efficient, a contract priced at 70c should win about 70% of the time, and no simple rule should earn money after costs.

Sports game markets are a clean laboratory for this. Outcomes settle fast, there are thousands of independent events a year, and the fee schedule is public. Kalshi is also an exchange rather than a sportsbook: prices come from traders on both sides, not a bookmaker who sets a margin. That makes it a useful test of whether exchange pricing removes the classic favorite longshot bias.

I framed the work as two questions:

1. **Part 1:** Are prices calibrated, and where do they miss, measured in cents per contract?
2. **Part 2:** Can those misses be captured after the spread and fees, out of sample?

## 2. Data

All data comes from Kalshi's public API with no key and no paid sources.

| Item | Source | Coverage |
|---|---|---|
| Settled game markets | `/markets?status=settled`, `/historical/markets` | 16,949 games, Apr 2025 to Dec 2026 |
| Scheduled start times | `/milestones` | 99.7% of games |
| Prices | Minute candlesticks, 24h before to 1h after start | Best bid, best ask, last trade, volume |

**Start time check.** The median one hour price range is 1c in the hour before the scheduled start and 25c in the hour after, so snapshots taken before the listed start are genuinely pregame.

**One side per game.** Each game has two mirror contracts (team A wins, team B wins). Using both would double count every game, so I use one randomly chosen side per game (seed 42).

**Snapshot.** The primary price is the bid ask midpoint 5 minutes before the start. Quotes older than 60 minutes are dropped. All game markets trade in 1 cent ticks.

**Samples.**

* **Design sample:** 12,066 games starting before Sep 1, 2026. All rules were chosen here.
* **Partially seen test:** Sep 1 to Dec 14, 2026. My first Part 1 pass included these games, so I do not treat this period as unseen (see Section 6).
* **Forward test:** Dec 15 to 21, 2026, 416 games that I did not download or look at until after the rules were frozen. These games were played before the freeze, so this is an unseen test rather than a live one.

## 3. Part 1: calibration

**Method.** For each price bucket I compare the average price with the realized win rate. The edge is win rate minus price, in cents per contract. Confidence intervals come from a bootstrap clustered by game day, because games on the same day share news and traders. I also fit a logistic recalibration of outcome on the log odds of price; a slope below 1 means prices are too extreme, and above 1 means favorites are underpriced and longshots overpriced. Brier score is 0.203.

![Price versus realized win rate, design sample, with day clustered 95% intervals.](calibration_curve.png){width=42%}

The curve sits on the diagonal. Between 10c and 95c, no bucket misses by more than 2.7c and most miss by under 2c. The misses that matter are at the ends.

| Bucket | Games | Avg price | Win rate | Edge | 95% CI |
|---|---|---|---|---|---|
| 5 to 10c longshots | 295 | 7.5c | 3.7% | −3.8c | −5.9 to −1.5 |
| 95 to 100c favorites | 292 | 97.2c | 99.7% | +2.5c | +1.7 to +2.9 |

![Edge by price bucket before costs, with day clustered 95% intervals.](edge_by_bucket.png){width=62%}

**Net of costs.** A trader cannot buy at the midpoint. Buying YES at the ask or NO at one minus the bid, and paying Kalshi's taker fee of ceil(0.07 × C × P × (1 − P)) per order, leaves:

* Buy YES on 95c+ favorites: **+0.82c per contract**
* Buy NO against 5 to 10c longshots: **+2.17c per contract**
* Every other bucket is negative on both sides.

**Robustness.** The tail pattern holds under every definition I tried.

| Check | Slope | 95c+ edge | 5 to 10c edge |
|---|---|---|---|
| Primary (design sample, mid, 5 min before) | 0.988 | +2.47c | −3.79c |
| Full sample through Dec 14 | 0.993 | +2.15c | −2.81c |
| Last trade instead of mid | 0.985 | +1.76c | −3.64c |
| 1 hour before start | 0.986 | +2.49c | −3.72c |
| 6 hours before start | 0.989 | +2.21c | −3.77c |
| 24 hours before start | 1.024 | +2.47c | −2.67c |

**Timing and liquidity.** Calibration is the same at every snapshot, but spreads average 6.3c a day before the start and 1.2c in the final hour. Prices are accurate early, but expensive to trade until close to the start.

**Multiple testing.** I looked at roughly 60 bucket by sport cells. The two tail results survive that (t = 7.2 and −3.4). The 60 to 70c bucket (−2.7c, t −2.1) does not, and I treat it as noise.

## 4. Part 2: can the tail gap be traded?

**Rules.** Six candidates, all fixed before any backtest ran: buy YES when the ask is at least 90c, 93c or 95c; buy NO when the bid is at most 5c, 8c or 10c.

**Walk forward selection.** Each month, a rule trades only if its net edge over all earlier months (after the ask and fee) is positive with t above 1 and at least 30 observations, using at least 3 months of training data. The traded month is never in the training window; unit tests check this, and also check that same day outcomes cannot affect same day positions.

**Execution and sizing.**

* Fill at the ask (no midpoint fills), Kalshi taker fee per order.
* Skip games with a spread over 5c or a stale quote.
* Quarter Kelly from the training win rate, capped at 2% of bankroll per position and at 1% of the game's 24 hour volume.
* Bankrolls of $1,000, $10,000 and $100,000; slippage of 0, 1 and 2 cents.

**Results at $10,000, net of the ask and fees.**

| Period | Positions | Net P&L | Per $1k risked | Sharpe | Max DD | 1c worse fills |
|---|---|---|---|---|---|---|
| Development (Jul 2025 to Aug 2026) | 315 | −$5 | −$0.13 | 0.0 | 6.3% | −$492 |
| Partially seen (Sep 1 to Dec 14 2026) | 293 | +$428 | +$16.6 | 2.1 | 2.3% | no positions |
| Forward (Dec 15 to 21 2026) | 14 | −$40 | −$51 | n/a | 0.8% | no positions |

**Reading the results.**

* **Development** was flat. The 93c and 95c favorite rules earned money; the 5c longshot rule lost and was switched off by the walk forward filter.
* **The fall period** looked strong, but its deflated Sharpe probability is 0.56 after counting all 18 tested variants (6 rules × 3 slippage levels). That is not significant.
* **The forward week** had 14 positions, all college basketball favorites: 13 won and 1 lost. That is too small a sample to judge either way.
* **Slippage kills it.** With 1 or 2 cents of worse fills, no rule passes its training test and the system stops trading. The edge is about one cent wide, matching Part 1's net estimates.

**Capacity.** Almost all positions are college basketball and college football favorites, the thinnest markets (median 24 hour volume of about $13,000 in college basketball versus $576,000 in the NFL). Returns shrink as capital grows: in the fall period, ROI on capital was 7.3% at $1,000, 4.3% at $10,000 and 1.8% at $100,000, because the 1% volume cap binds. Each extra dollar of capital earns less, so this is a small capacity effect, not a scalable strategy.

## 5. By sport (exploratory)

This section was run after the rules were frozen and was not used to choose any rule. Intervals are wide and the results should be read as hypotheses.

| Sport | Games | Calibration slope (95% CI) | Median 24h volume |
|---|---|---|---|
| College basketball | 5,005 | 1.00 (0.94 to 1.07) | $13k |
| MLB | 4,265 | 0.86 (0.70 to 1.02) | $54k |
| NBA | 1,445 | 1.00 (0.87 to 1.12) | $317k |
| College football | 977 | 1.02 (0.88 to 1.16) | $86k |
| NFL | 374 | 0.87 (0.59 to 1.15) | $576k |

![Calibration slope by sport with 95% intervals (exploratory).](slope_by_sport.png){width=50%}

Every interval includes 1.0. MLB and NFL point slightly below 1 (prices a little too extreme), but MLB prices rarely reach the tails and the NFL sample is small. The tradeable tail sits almost entirely in college basketball, where liquidity is lowest. That pattern fits a simple story: the bias survives where there is too little capital to arbitrage it.

## 6. What I caught along the way

* **A leaky test set.** My first holdout (Sep to Dec 2026) overlapped the data I used in the first Part 1 pass, which shaped the rule family. I reran Part 1 on pre Sep data only, confirmed the same tail pattern and the same rules, relabeled that period "partially seen", and added a forward test on games I had not looked at until after the freeze.
* **Two engine bugs.** While running the forward test I found that (a) the daily P&L series dropped positions dated on the Eastern time day before a UTC window start, and (b) a window starting mid month also traded that month's earlier games. I fixed both and added tests. Rerunning left the development and fall results unchanged; only the forward numbers were corrected, to 14 positions and −$40.
* **A research log.** Every hypothesis was written down before its test ran, including the rule freeze. The deflated Sharpe counts all 18 variants.

## 7. Limitations

* About 20 months of data. The two tail buckets hold about 600 games together.
* The fee is modeled per contract and rounded up, which overstates it for larger orders. That makes results slightly conservative.
* Fills at the displayed ask assume the quoted size was available; the 1% volume cap is the guard against that.
* The forward test is one week. It extends through January.

## 8. Next steps

* Extend the forward test through January 2027, when it becomes a fully live test.
* Compare Kalshi prices with sportsbook closing lines (exchange versus dealer pricing), starting with free NBA data.
* Test whether the tail edge grows near the start, when spreads are tightest.

**Reproducibility.** Code, tests and the research log are in the repository. `src/pull_*.py` rebuild the dataset from Kalshi's public API, `src/part1_final.py` produces Part 1, `src/backtest.py dev|holdout|forward` produces Part 2, and `pytest` runs the fee, sizing and no lookahead tests.
