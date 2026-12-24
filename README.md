# Are sports prediction markets efficient? A dollar measured backtest

Market efficiency research on Kalshi's sports game contracts (NBA, NFL, college football, men's college basketball, MLB), using only historical public data from Kalshi's API.

**Part 1:** calibration and favorite longshot bias, measured in cents per contract, by sport, time to start, and liquidity.
**Part 2:** walk forward backtest of rules built on those mispricings, net of Kalshi's published fees, with fractional Kelly sizing.

## Results in one paragraph
Prices are calibrated (logistic slope 0.988, 95% CI 0.939 to 1.036, 12,066 games). The exception is the extreme tails: 95c+ favorites win 2.5c per contract more than priced, and 5 to 10c longshots 3.8c less. After the ask and Kalshi's fee that is worth about 1c per contract. A walk forward backtest of six frozen tail rules made −$5 in development, +$428 in a partially seen fall period and −$40 in an unseen forward week on a $10,000 bankroll, and one cent of worse execution removes the edge. Conclusion: efficient within trading costs.

Full writeup: [writeup/writeup.pdf](writeup/writeup.pdf). Memos: [Part 1](outputs/part1_memo.md), [Part 2](outputs/part2_memo.md).

![Headline P&L](writeup/headline_pnl.png)

## Data
| Item | Source | Coverage |
|---|---|---|
| Settled game markets | `/markets?status=settled`, `/historical/markets` | 33,898 markets, 16,949 games, Apr 2025 to Dec 2026 |
| Scheduled start times | `/milestones` | 99.7% of games |
| Prices | minute candlesticks, 24h before to 1h after start | one randomly chosen side per game |

Start time check: the median one hour price range is 1 cent in the hour before the scheduled start and 25 cents in the hour after, so the snapshots are pregame.

## Method (Part 1)
- Snapshots at 24h, 6h, 1h and 5 minutes before start: best bid, best ask, mid, 24h volume. Quotes older than 60 minutes are dropped.
- Calibration by price bucket: edge = realized win rate minus price, in cents per contract, with bootstrap 95% intervals.
- Logistic recalibration slope: slope above 1 means favorites are underpriced and longshots overpriced.
- Brier score and log loss.
- Net of costs: buy YES at the ask or NO at one minus the bid, plus Kalshi's taker fee, ceil(0.07 x P x (1 - P)) per contract.

## Run it
```
python3 src/pull_markets.py      # settled markets, about 2 minutes
python3 src/pull_milestones.py   # start times, about 1 minute
python3 src/pull_snapshots.py    # minute candles, about 60 minutes, resumable
python3 src/part1_final.py       # Part 1 tables and charts in outputs/part1/
python3 src/backtest.py dev      # Part 2 walk forward backtest (also: holdout, forward)
python3 src/headline_chart.py    # headline P&L chart
python3 -m pytest                # fee, sizing and no lookahead tests
```

## Layout
```
src/kalshi.py            API client: retries, global rate limit, live vs historical field names
src/pull_markets.py      settled game markets
src/pull_milestones.py   scheduled start times
src/pull_snapshots.py    minute candle snapshots, one side per game
src/calibration.py       first Part 1 pass
src/part1_final.py       Part 1 final: design sample, day clustered bootstrap, robustness
src/backtest.py          Part 2 walk forward backtest
src/metrics.py           fees, Kelly sizing, Sharpe, deflated Sharpe, drawdown
src/sport_explore.py     exploratory sport by sport analysis
src/headline_chart.py    headline P&L chart
src/charts.py            SVG charts
tests/                   unit tests (fees, sizing, no lookahead)
writeup/                 writeup source and PDF
outputs/                 results tables and charts
research_log.md          every test, written before it is run
```
