# Part 1 memo: are Kalshi sports game prices calibrated?

Draft, Dec 14, 2026. Data: 16,866 settled Kalshi game markets (NBA, NFL, college football, men's college basketball, MLB), April 2025 to December 2026, one randomly chosen side per game, minute candles. Primary price: bid/ask midpoint 5 minutes before the scheduled start.

## Headline
Pregame prices are well calibrated. Across 16,275 games the logistic recalibration slope is 0.993 (95% CI 0.953 to 1.033), which is statistically indistinguishable from perfect calibration. Most price buckets sit within 2 cents of realized win rates, which is inside the round trip cost of trading them (about 1.2 cents of spread plus up to 1.75 cents of taker fee).

## Where prices deviate
The only deviations that survive a reasonable bar are at the extremes, the classic favorite longshot pattern:
- Heavy favorites (95 to 100 cents) win 99.4% of the time against an average price of 97.2 cents: +2.2 cents per contract, t = 6.1, n = 489.
- Longshots at 5 to 10 cents win 4.7% against a 7.5 cent price: longshots overpriced by 2.8 cents, t = 2.8, n = 446.
- The middle of the distribution (20 to 80 cents) shows no consistent bias.

## Net of costs
Taking liquidity at the ask plus Kalshi's taker fee (rounded up per single contract), only two buckets stay positive: buying YES on 95 to 100 cent favorites (+0.55 cents per contract) and buying NO against 5 to 10 cent longshots (+1.22 cents). Both are small, and both are candidates for the Part 2 backtest, where fee rounding on larger orders (fee is about 0.2 cents per contract at 97 cents when not rounded per contract) and capacity decide whether anything is left.

## Breakdowns
- By sport: NBA, college football and college basketball all have slopes of about 1.00. MLB (0.90) and NFL (0.93) lean slightly the other way, but their extreme buckets are thin (MLB has 87 games under 30 cents) and the deviations are within what roughly 60 tested cells would produce by chance.
- By time to start: calibration is the same 24 hours, 6 hours, 1 hour and 5 minutes before start. Spreads tighten from about 5 cents a day out to about 1.2 cents in the final 6 hours.
- By liquidity: the least liquid third shows a slightly larger longshot gap (+1.5 cents) than the most liquid third (-0.1 cents); not significant.
- Home vs away: no home bias (home edge -0.1 cents).

## Caveats
- One side per game avoids double counting, but results for the other side are the mirror image.
- Multiple testing: about 60 bucket by sport cells were examined; isolated cells with |t| near 2 are expected by chance. Part 2 accounts for this with the deflated Sharpe ratio.
- Fees modeled at one contract per order (conservative). Maker orders and larger sizes change the cost picture.
- Coverage starts April 2025 for most sports; the NFL sample is one and a half seasons (580 games).

## Takeaway
Kalshi's sports exchange prices are efficient to within trading costs across the bulk of the distribution. The remaining inefficiency is a small favorite longshot bias at the extreme tails, worth a cent or two per contract before scale limits.
