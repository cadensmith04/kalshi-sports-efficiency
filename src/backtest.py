"""Part 2: walk forward backtest of the tail rules found in Part 1.
python3 src/backtest.py          -> development period (Jul 2025 to Aug 2026)
python3 src/backtest.py holdout  -> partially seen test (Sep 1 to Dec 14, 2026). Run ONCE.
python3 src/backtest.py forward  -> forward test (games from Dec 15, 2026). Run ONCE, after the rule freeze."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "src")
from metrics import tearsheet

DEV_START, HOLDOUT_START, FORWARD_START = "2025-07-01", "2026-09-01", "2026-12-15"
CANDIDATES = [("YES", .90), ("YES", .93), ("YES", .95), ("NO", .05), ("NO", .08), ("NO", .10)]
KELLY_MULT, MAX_POS, VOL_CAP, MIN_TRAIN_N, MIN_T = 0.25, 0.02, 0.01, 30, 1.0

def load():
    m = pd.read_parquet("data/markets.parquet").merge(pd.read_parquet("data/milestones.parquet"), on="event_ticker")
    s = pd.DataFrame([json.loads(l) for l in open("data/raw/snapshots.jsonl")])
    d = m.merge(s, on="ticker")
    d = d[d.bid_0h.notna() & d.ask_0h.notna() & (d.bid_0h > 0) & (d.ask_0h < 1) & (d.ask_0h > d.bid_0h)
          & (d.age_min_0h <= 60) & (d.ask_0h - d.bid_0h <= 0.05 + 1e-9)]
    d = d.assign(won=(d.result == "yes").astype(int), bid=d.bid_0h, ask=d.ask_0h, vol24=d.vol24_0h.fillna(0),
                 day=d.start_date.dt.tz_convert("America/New_York").dt.date, month=d.start_date.dt.strftime("%Y-%m"))
    return d[["ticker", "sport", "start_date", "day", "month", "bid", "ask", "won", "vol24"]].sort_values("start_date")

def fee_order(c, p):
    return np.ceil(0.07 * c * p * (1 - p) * 100 - 1e-9) / 100

def legs(d, side, thr, slip):
    """Price paid and payoff for taking `side` on games matching the candidate."""
    if side == "YES":
        x = d[d.ask >= thr]; price = (x.ask + slip).clip(upper=0.99); pay = x.won
    else:
        x = d[d.bid <= thr]; price = (1 - x.bid + slip).clip(upper=0.99); pay = 1 - x.won
    return x, price, pay

def train_stats(tr, slip):
    out = {}
    for side, thr in CANDIDATES:
        x, price, pay = legs(tr, side, thr, slip)
        if len(x) < MIN_TRAIN_N:
            continue
        net = pay - price - 0.07 * price * (1 - price)          # per contract, fee unrounded (large orders)
        t = net.mean() / (net.std(ddof=1) / np.sqrt(len(net))) if net.std() > 0 else 0
        out[(side, thr)] = {"n": len(x), "edge": net.mean(), "t": t, "p": pay.mean(), "active": net.mean() > 0 and t > MIN_T}
    return out

def run(d, start, end, bankroll0, slip):
    months = sorted(d[(d.start_date >= pd.Timestamp(start, tz="UTC")) & (d.start_date < pd.Timestamp(end, tz="UTC"))].month.unique())
    trades, active_log, bank = [], [], bankroll0
    for mo in months:
        tr = d[d.month < mo]
        if tr.month.nunique() < 3:
            continue
        st = train_stats(tr, slip)
        act = {k: v for k, v in st.items() if v["active"]}
        active_log.append({"month": mo, "active": ", ".join(f"{s} {t:.2f}" for s, t in act) or "none"})
        # trade only games inside the test window (a window can start or end mid month)
        te = d[(d.month == mo) & (d.start_date >= pd.Timestamp(start, tz="UTC")) & (d.start_date < pd.Timestamp(end, tz="UTC"))]
        for day, g in te.groupby("day"):
            day_pnl = 0.0
            for r in g.itertuples():
                best = None
                for (side, thr), v in act.items():
                    hit = (r.ask >= thr) if side == "YES" else (r.bid <= thr)
                    if hit and (best is None or v["t"] > best[2]["t"]):
                        best = (side, thr, v)
                if best is None:
                    continue
                side, thr, v = best
                price = min(0.99, (r.ask if side == "YES" else 1 - r.bid) + slip)
                pay = r.won if side == "YES" else 1 - r.won
                kelly = max(0.0, (v["p"] - price) / (1 - price))
                stake = min(KELLY_MULT * kelly, MAX_POS) * bank
                c = int(min(stake // price, VOL_CAP * r.vol24))
                if c < 1:
                    continue
                fee = fee_order(c, price)
                pnl = c * (pay - price) - fee
                day_pnl += pnl
                trades.append({"ticker": r.ticker, "sport": r.sport, "day": day, "side": side, "rule": f"{side} {thr:.2f}",
                               "price": price, "contracts": c, "risked": c * price, "fee": fee, "won": pay, "pnl": pnl})
            bank += day_pnl
    return pd.DataFrame(trades), pd.DataFrame(active_log)

def daily(trades, start, end):
    # Trades are dated in New York time while windows are set in UTC, so the first evening's games can
    # fall on the previous ET date. Cover every trade day so no P&L is dropped from the tearsheet.
    lo, hi = pd.Timestamp(start), pd.Timestamp(end) - pd.Timedelta(days=1)
    if not trades.empty:
        lo, hi = min(lo, pd.Timestamp(min(trades.day))), max(hi, pd.Timestamp(max(trades.day)))
    days = pd.date_range(lo, hi, freq="D").date
    if trades.empty:
        return pd.Series(0.0, index=days)
    return trades.groupby("day").pnl.sum().reindex(days, fill_value=0.0)

def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "dev"
    d = load()
    start, end = {"dev": (DEV_START, HOLDOUT_START), "holdout": (HOLDOUT_START, FORWARD_START),
                  "forward": (FORWARD_START, "2027-02-01")}[tag]
    last = min(pd.Timestamp(end, tz="UTC"), d.start_date.max() + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    rows, srs = [], []
    for bank in [1_000, 10_000, 100_000]:
        for slip in [0.0, 0.01, 0.02]:
            tr, act = run(d, start, last, bank, slip)
            dp = daily(tr, start, last)
            r = dp / bank
            srs.append(r.mean() / r.std(ddof=1) if r.std() > 0 else 0)
            rows.append((bank, slip, tr, act, dp))
    sr_var = float(np.var(srs[:3 * 3]))
    res = []
    for bank, slip, tr, act, dp in rows:
        ts = tearsheet(dp, bank, tr.risked.sum() if len(tr) else 0, n_trials=18, sr_trials_var=sr_var)
        res.append({"bankroll": bank, "slippage_c": slip * 100, "trades": len(tr),
                    "contracts": int(tr.contracts.sum()) if len(tr) else 0, "fees_$": tr.fee.sum() if len(tr) else 0, **ts.to_dict()})
        if bank == 10_000 and slip == 0:
            tr.to_csv(f"outputs/part2_trades_{tag}.csv", index=False); act.to_csv(f"outputs/part2_active_rules_{tag}.csv", index=False)
            dp.cumsum().to_csv(f"outputs/part2_equity_{tag}.csv", header=["cum_pnl"])
    R = pd.DataFrame(res); R.to_csv(f"outputs/part2_results_{tag}.csv", index=False)
    pd.set_option("display.width", 250)
    print(R.round(3).to_string(index=False))
    tr10 = rows[3][2]
    if len(tr10):
        print("\nby rule ($10k, no slippage):"); print(tr10.groupby("rule").agg(n=("pnl", "size"), win=("won", "mean"), avg_price=("price", "mean"), pnl=("pnl", "sum"), risked=("risked", "sum")).round(3).to_string())
        print("\nby sport:"); print(tr10.groupby("sport").agg(n=("pnl", "size"), pnl=("pnl", "sum")).round(2).to_string())
    print("\nactive rules by month:"); print(rows[3][3].to_string(index=False))

if __name__ == "__main__":
    main()
