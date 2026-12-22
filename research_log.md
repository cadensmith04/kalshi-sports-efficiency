# Research log

One entry per test, written before running it. Never delete an entry.

| # | Date | Hypothesis | Data and sample | Test | Result | Decision |
|---|------|------------|-----------------|------|--------|----------|
| 1 | Dec 14 | Kalshi API gives enough pregame price history to measure calibration | 40 settled NBA games, hourly candles | Pull and inspect | Works; 1 cent spreads pregame; tip time inferred as expected expiration minus 3h | Proceed to full pull |
| 2 | Dec 14 | Kalshi milestone start_date is the true scheduled start | All pulled games | Compare one hour price range before vs after start_date | Median 1c before, 25c after | Use start_date as tip time |
| 3 | Dec 14 | Pregame prices are miscalibrated in the favorite longshot direction | All games, one random side, 5 min before start | Bucket edge with bootstrap CIs; logistic slope b; Brier | Pending full pull | |
| 4 | Dec 14 | Any mispricing shrinks with liquidity and closer to start | Same, split by 24h volume tercile and snapshot time | Same as 3 within each split | Pending | |
| 5 | Dec 14 | Mispricing survives spread and taker fee | Same | Net edge buying YES at ask or NO at 1 minus bid, plus fee | Pending | |
| 6 | Dec 14 | Results of tests 3 to 5 | 16,866 games | As planned | Slope 0.993 (CI 0.953 to 1.033); only tails deviate: 95c+ favorites +2.2c (t 6.1), 5 to 10c longshots -2.8c (t -2.8); net of ask and fee +0.55c and +1.22c | Part 2 tests tail rules only; about 60 cells examined so far |
| 7 | Dec 20 | Part 2 setup (fixed before any backtest run) | Dev: games starting Apr 2025 to Aug 31 2026. Holdout: Sep 1 2026 onward, run once | Walk forward by month, expanding training window, min 3 training months | | Holdout untouched until final run |
| 8 | Dec 20 | Tail rules earn positive net P&L out of sample | Candidate rules: buy YES when ask >= H, H in {0.90, 0.93, 0.95}; buy NO (pay 1 minus bid) when bid <= L, L in {0.05, 0.08, 0.10}. 6 candidates | Each month, trade only candidates whose training net edge per contract (after ask and fee) is > 0 with t > 1 | | |
| 9 | Dec 20 | Sizing | Quarter Kelly from training win rate of the candidate's bucket; cap 2% of bankroll per position; cap contracts at 1% of 24h pregame volume; Kalshi taker fee per order ceil(0.07 x C x P x (1 minus P)) | Bankrolls $1k, $10k, $100k; slippage +0, +1, +2 cents | | Trials counted for deflated Sharpe: 6 rules x 3 slippage = 18 |
| 10 | Dec 20 | Tradeability filter (set before running) | All candidates | Skip games with a pregame spread over 5 cents or quotes older than 60 minutes | | |
| 11 | Dec 20 | Dev run of tests 8 to 9 | Jul 2025 to Aug 2026, 315 trades | As logged | $10k, no slippage: -$5 net (break even), Sharpe 0.0, max DD 6.3%; +1c slippage: -$492. $100k: +$2,583 (Sharpe 1.0) but deflated Sharpe prob 0.31. YES 0.93/0.95 rules positive, YES 0.90 and NO 0.05 negative | Holdout not yet run. No rule changes after seeing dev results, to keep the holdout clean |
| 12 | Dec 22 | Holdout overlap check | Part 1 recomputed on games before Sep 1 2026 (12,066) | Same as test 3 | Same tails: slope 0.988; 95c+ +2.5c (t 7.2); 5 to 10c -3.8c (t -3.4) | Sep to Dec 14 relabeled partially seen test; add forward test on games from Dec 15 onward, pulled only after rules are frozen at Gate 1 |
| 13 | Dec 22 | Part 1 final on design sample (before Sep 2026) | 12,066 games | Day clustered bootstrap; last trade, 1h, 6h, 24h checks | Slope 0.988 (0.939 to 1.036); 95c+ +2.47c (CI 1.67 to 2.91); 5 to 10c -3.79c (CI -5.85 to -1.49); holds under all checks | Part 1 final, outputs/part1_memo.md |
| 14 | Dec 22 | Rule freeze | Rules exactly as tests 8 to 10: 6 tail candidates, monthly walk forward, quarter Kelly, 2% cap, 1% of 24h volume, spread <= 5c, Kalshi taker fee per order. Spec fixed on Dec 22 | Frozen before the partially seen test runs and before any game from Dec 15 onward is downloaded. All results reviewed together at the end | | Trials for deflated Sharpe: 18 |
