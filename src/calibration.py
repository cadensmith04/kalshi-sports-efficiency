"""Part 1: calibration and favorite longshot bias across settled Kalshi game markets.
Reads data/markets.parquet, data/milestones.parquet, data/raw/snapshots.jsonl. Writes outputs/."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "src")
from charts import calibration_svg, bars_svg

RNG = np.random.default_rng(7)
SNAPS = ["24h", "6h", "1h", "0h"]
MAX_QUOTE_AGE_MIN = 60      # drop snapshots whose last candle is older than this
B = 2000                    # bootstrap draws

def fee(p):                 # Kalshi standard taker fee per contract, rounded up to the cent (per 1 lot)
    return np.ceil(0.07 * p * (1 - p) * 100 - 1e-9) / 100

def load():
    m = pd.read_parquet("data/markets.parquet").merge(pd.read_parquet("data/milestones.parquet"), on="event_ticker")
    s = pd.DataFrame([json.loads(l) for l in open("data/raw/snapshots.jsonl")])
    d = m.merge(s, on="ticker")
    d["won"] = (d.result == "yes").astype(int)
    d["home"] = np.where(d.team_id == d.home_team_id, "home", np.where(d.team_id == d.away_team_id, "away", "unknown"))
    rows = []
    for k in SNAPS:
        x = d[["ticker", "event_ticker", "sport", "won", "home", "start_date", "volume", "source"]].copy()
        x["snap"] = k
        x["bid"], x["ask"], x["age"], x["vol24"] = d.get(f"bid_{k}"), d.get(f"ask_{k}"), d.get(f"age_min_{k}"), d.get(f"vol24_{k}")
        rows.append(x)
    L = pd.concat(rows, ignore_index=True)
    n0 = len(L)
    L = L[L.bid.notna() & L.ask.notna() & (L.bid > 0) & (L.ask < 1) & (L.ask > L.bid) & (L.age <= MAX_QUOTE_AGE_MIN)].copy()
    L["mid"] = (L.bid + L.ask) / 2
    L["spread"] = L.ask - L.bid
    print(f"{d.event_ticker.nunique()} games; {len(L)}/{n0} snapshot rows pass quote filters")
    return d, L

def boot_ci(won, price):
    n = len(won)
    if n < 20: return (np.nan, np.nan)
    idx = RNG.integers(0, n, (B, n))
    e = (won[idx] - price[idx]).mean(1) * 100
    return tuple(np.percentile(e, [2.5, 97.5]))

BINS = [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1]

def table(x):
    x = x.copy(); x["bucket"] = pd.cut(x.mid, BINS)
    out = []
    for b, g in x.groupby("bucket", observed=True):
        w, p = g.won.to_numpy(), g.mid.to_numpy()
        lo, hi = boot_ci(w, p)
        edge = (w - p).mean() * 100
        se = (w - p).std(ddof=1) / np.sqrt(len(g)) * 100 if len(g) > 1 else np.nan
        # net of costs: buy YES at ask + fee, or buy NO at (1 - bid) + fee; report the better side
        yes_net = (w - g.ask - fee(g.ask)).mean() * 100
        no_net = ((1 - w) - (1 - g.bid) - fee(1 - g.bid)).mean() * 100
        out.append({"bucket": str(b), "n": len(g), "avg_price_c": p.mean() * 100, "win_rate_pct": w.mean() * 100,
                    "edge_c": edge, "ci_lo": lo, "ci_hi": hi, "t": edge / se if se else np.nan,
                    "avg_spread_c": g.spread.mean() * 100, "net_yes_c": yes_net, "net_no_c": no_net})
    return pd.DataFrame(out)

def scores(x):
    p = x.mid.clip(.001, .999); w = x.won
    brier = ((p - w) ** 2).mean()
    ll = -(w * np.log(p) + (1 - w) * np.log(1 - p)).mean()
    return brier, ll

def calib_slope(x):
    """Logistic recalibration: logit P(win) = a + b * logit(price). b > 1 means favorites underpriced (FLB)."""
    p = x.mid.clip(.01, .99).to_numpy(); w = x.won.to_numpy()
    X = np.column_stack([np.ones_like(p), np.log(p / (1 - p))])
    beta = np.zeros(2)
    for _ in range(50):
        mu = 1 / (1 + np.exp(-X @ beta)); W = mu * (1 - mu)
        H = X.T @ (X * W[:, None]); g = X.T @ (w - mu)
        step = np.linalg.solve(H, g); beta += step
        if np.abs(step).max() < 1e-8: break
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    return beta, se

def main():
    d, L = load()
    lines = []
    def say(s=""): lines.append(s); print(s)
    main_snap = L[L.snap == "0h"]
    say(f"# Part 1 results (auto generated)\n\nGames: {d.event_ticker.nunique()}  |  snapshot rows used: {len(L)}  |  primary snapshot: 5 minutes before scheduled start\n")
    say("## Overall calibration by snapshot time\n")
    say("| snapshot | n | Brier | log loss | slope b | b 95% CI | intercept a |\n|---|---|---|---|---|---|---|")
    for k in SNAPS:
        x = L[L.snap == k]
        if len(x) < 50: continue
        br, ll = scores(x); (a, b), (sa, sb) = calib_slope(x)
        say(f"| {k} | {len(x)} | {br:.4f} | {ll:.4f} | {b:.3f} | {b-1.96*sb:.3f} to {b+1.96*sb:.3f} | {a:.3f} |")
    say("\nSlope b above 1 means prices are too compressed toward 50 cents (favorites underpriced, longshots overpriced).\n")

    t = table(main_snap); t.to_csv("outputs/calibration_0h_all.csv", index=False)
    say("## Edge by price bucket, all sports, 5 min before start (cents per contract)\n")
    say(t.round(2).to_markdown(index=False))
    calibration_svg(t, "outputs/calibration_0h_all.svg", "Kalshi game markets: price vs win rate (5 min before start)")

    say("\n## By sport (5 min before start)\n")
    rows = []
    for sp, x in main_snap.groupby("sport"):
        br, ll = scores(x); (a, b), (sa, sb) = calib_slope(x)
        tt = table(x); tt.to_csv(f"outputs/calibration_0h_{sp}.csv", index=False)
        lo = x[x.mid < .3]; hi = x[x.mid > .7]
        rows.append({"sport": sp, "n": len(x), "brier": br, "slope_b": b, "b_se": sb,
                     "longshot_edge_c(<30c)": (lo.won - lo.mid).mean() * 100,
                     "favorite_edge_c(>70c)": (hi.won - hi.mid).mean() * 100,
                     "avg_spread_c": x.spread.mean() * 100})
    S = pd.DataFrame(rows); S.to_csv("outputs/by_sport.csv", index=False); say(S.round(3).to_markdown(index=False))
    bars_svg(S.sport.tolist(), S["longshot_edge_c(<30c)"].tolist(), "outputs/longshot_edge_by_sport.svg",
             "Edge on contracts priced under 30c, cents per contract (negative = overpriced)")

    say("\n## By time to start (all sports)\n")
    say(pd.DataFrame([{"snapshot": k, "n": len(x), "longshot_edge_c(<30c)": (x[x.mid < .3].won - x[x.mid < .3].mid).mean() * 100,
                       "favorite_edge_c(>70c)": (x[x.mid > .7].won - x[x.mid > .7].mid).mean() * 100,
                       "avg_spread_c": x.spread.mean() * 100} for k, x in L.groupby("snap")]).round(3).to_markdown(index=False))

    say("\n## By liquidity tercile (24h volume before start, ranked within sport)\n")
    x = main_snap.copy()
    x["vol_tercile"] = x.groupby("sport").vol24.transform(lambda v: pd.qcut(v.rank(method="first"), 3, labels=["low", "mid", "high"]))
    say(pd.DataFrame([{"tercile": k, "n": len(g), "slope_b": calib_slope(g)[0][1],
                       "longshot_edge_c(<30c)": (g[g.mid < .3].won - g[g.mid < .3].mid).mean() * 100,
                       "avg_spread_c": g.spread.mean() * 100} for k, g in x.groupby("vol_tercile", observed=True)]).round(3).to_markdown(index=False))

    say("\n## Home vs away (5 min before start)\n")
    say(pd.DataFrame([{"side": k, "n": len(g), "avg_price_c": g.mid.mean() * 100, "win_rate_pct": g.won.mean() * 100,
                       "edge_c": (g.won - g.mid).mean() * 100} for k, g in main_snap.groupby("home")]).round(2).to_markdown(index=False))
    open("outputs/part1_results.md", "w").write("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
