# Part 2 memo: can the tail gap be traded?

Dec 22, 2026. Sources: outputs/part2_results_{dev,holdout,forward}.csv, produced by src/backtest.py with rules frozen in research_log entry 14.

## Design
Six tail rules (buy YES when the ask is at least 90, 93 or 95 cents; buy NO when the bid is at most 5, 8 or 10 cents). Each month, a rule trades only if its net edge in all earlier months, after the ask and Kalshi's fee, is positive with t above 1. Fills at the ask; Kalshi taker fee per order; skip spreads over 5 cents; quarter Kelly, at most 2% of bankroll per position and 1% of the game's 24 hour volume.

## Results ($10,000 bankroll, net of ask and fees)
| Period | Trades | Net P&L | Per $1,000 risked | Sharpe | Max drawdown | With 1c worse fills |
|---|---|---|---|---|---|---|
| Development, Jul 2025 to Aug 2026 | 315 | -$5 | -$0.13 | 0.0 | 6.3% | -$492 |
| Partially seen, Sep 1 to Dec 14 2026 | 293 | +$428 | +$16.6 | 2.1 | 2.3% | no trades |
| Forward, Dec 15 to 21 2026 | 14 | -$40 | -$51 | n/a | 0.8% | no trades |

Deflated Sharpe probability in the partially seen period: 0.56 (18 variants counted). Not significant.

## Reading
* The edge is about one cent per contract, which matches Part 1's net estimates. One cent of worse execution removes it: with 1 or 2 cents of slippage no rule passes its training test, so the system does not trade.
* Rules that worked: buying 93c and 95c favorites in development; buying 90c and 93c favorites in the fall. Betting against 5c longshots lost in development and was never active afterwards.
* Almost all trades are college basketball favorites, the thinnest market, so capacity is small. At $100k the volume cap binds and P&L does not scale.
* The forward test (14 trades) is far too small to judge. It extends through January in Release 2.

## Honesty notes
* Sep to Dec 14 overlaps Part 1's original sample; it is labeled partially seen. Part 1 on pre Sep data alone gives the same tail pattern.
* Two engine bugs (time zone edge day, mid month window start) were found while running the forward test, fixed, and covered by tests before the reported numbers were produced.

## Conclusion
Kalshi's pregame sports prices are efficient within trading costs. A favorite longshot bias at the extremes is real but worth about a cent per contract, not enough to survive realistic execution at scale.
