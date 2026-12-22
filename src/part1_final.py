"""Part 1 final: design sample (games before Sep 1, 2026) as the primary result, full sample and
alternative price definitions as robustness checks, day clustered bootstrap. Outputs in outputs/part1/."""
import sys, json, os, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, "src")
from calibration import calib_slope, scores, fee, BINS

OUT = "outputs/part1"; os.makedirs(OUT, exist_ok=True)
DESIGN_END = pd.Timestamp("2026-09-01", tz="UTC")
RNG = np.random.default_rng(11); B = 2000

def load():
    m = pd.read_parquet("data/markets.parquet").merge(pd.read_parquet("data/milestones.parquet"), on="event_ticker")
    s = pd.DataFrame([json.loads(l) for l in open("data/raw/snapshots.jsonl")])
    d = m.merge(s, on="ticker"); d["won"] = (d.result == "yes").astype(int)
    d["day"] = d.start_date.dt.tz_convert("America/New_York").dt.date
    return d

def view(d, snap="0h", price="mid"):
    b, a, age, last = d.get(f"bid_{snap}"), d.get(f"ask_{snap}"), d.get(f"age_min_{snap}"), d.get(f"last_{snap}")
    x = d.assign(bid=b, ask=a, age=age, last=last, vol24=d.get(f"vol24_{snap}"))
    x = x[x.bid.notna() & x.ask.notna() & (x.bid > 0) & (x.ask < 1) & (x.ask > x.bid) & (x.age <= 60)].copy()
    x["mid"] = (x.bid + x.ask) / 2
    x["p"] = x["mid"] if price == "mid" else x["last"]
    x = x[x.p.notna() & (x.p > 0) & (x.p < 1)]
    x["spread"] = x.ask - x.bid
    return x

def cluster_ci(x):
    """Bootstrap the edge by resampling whole game days (games on one day are not independent)."""
    if len(x) < 20: return (np.nan, np.nan)
    g = x.groupby("day").agg(s=("e", "sum"), n=("e", "size"))
    s, n = g.s.to_numpy(), g.n.to_numpy()
    idx = RNG.integers(0, len(g), (B, len(g)))
    est = s[idx].sum(1) / n[idx].sum(1) * 100
    return tuple(np.percentile(est, [2.5, 97.5]))

def table(x):
    x = x.assign(e=x.won - x.p, bucket=pd.cut(x.p, BINS))
    rows = []
    for b, g in x.groupby("bucket", observed=True):
        lo, hi = cluster_ci(g)
        se = g.e.std(ddof=1) / np.sqrt(len(g))
        rows.append({"bucket": f"{b.left*100:.0f} to {b.right*100:.0f}c", "n": len(g), "avg_price_c": g.p.mean() * 100,
                     "win_rate_pct": g.won.mean() * 100, "edge_c": g.e.mean() * 100, "ci_lo_c": lo, "ci_hi_c": hi,
                     "t": g.e.mean() / se if se > 0 else np.nan, "spread_c": g.spread.mean() * 100,
                     "net_yes_c": (g.won - g.ask - fee(g.ask)).mean() * 100,
                     "net_no_c": ((1 - g.won) - (1 - g.bid) - fee(1 - g.bid)).mean() * 100})
    return pd.DataFrame(rows)

def summary(x, label):
    br, ll = scores(x.assign(mid=x.p)); (a, b), (sa, sb) = calib_slope(x.assign(mid=x.p))
    t = table(x); top = t.iloc[-1]; low = t.iloc[1]
    return {"check": label, "games": len(x), "brier": br, "log_loss": ll, "slope": b, "slope_lo": b - 1.96 * sb, "slope_hi": b + 1.96 * sb,
            "fav_95_100_edge_c": top.edge_c, "fav_ci": f"{top.ci_lo_c:.2f} to {top.ci_hi_c:.2f}",
            "long_5_10_edge_c": low.edge_c, "long_ci": f"{low.ci_lo_c:.2f} to {low.ci_hi_c:.2f}"}

def main():
    d = load()
    design = d[d.start_date < DESIGN_END]
    X = view(design)
    T = table(X); T.to_csv(f"{OUT}/calibration_design.csv", index=False)
    table(view(d)).to_csv(f"{OUT}/calibration_full.csv", index=False)
    R = pd.DataFrame([summary(X, "Primary: before Sep 2026, mid, 5 min before start"),
                      summary(view(d), "Full sample through Dec 14, 2026"),
                      summary(view(design, price="last"), "Last trade price instead of mid"),
                      summary(view(design, snap="1h"), "1 hour before start"),
                      summary(view(design, snap="6h"), "6 hours before start"),
                      summary(view(design, snap="24h"), "24 hours before start")])
    R.to_csv(f"{OUT}/robustness.csv", index=False)
    S = []
    for sp, g in X.groupby("sport"):
        (a, b), (sa, sb) = calib_slope(g.assign(mid=g.p)); tt = table(g)
        S.append({"sport": sp, "games": len(g), "slope": b, "slope_se": sb, "brier": scores(g.assign(mid=g.p))[0],
                  "edge_under_30c": ((g.won - g.p)[g.p < .3]).mean() * 100, "edge_over_70c": ((g.won - g.p)[g.p > .7]).mean() * 100,
                  "spread_c": g.spread.mean() * 100})
    S = pd.DataFrame(S); S.to_csv(f"{OUT}/by_sport_design.csv", index=False)
    TT = pd.DataFrame([{"snapshot": k, "spread_c": view(design, snap=k).spread.mean() * 100, "games": len(view(design, snap=k))} for k in ["24h", "6h", "1h", "0h"]])
    TT.to_csv(f"{OUT}/spread_by_time.csv", index=False)

    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(6.5, 6.5))
    ax.plot([0, 100], [0, 100], ls="--", c="#999", lw=1, label="Perfect calibration")
    ax.errorbar(T.avg_price_c, T.avg_price_c + T.edge_c, yerr=[T.edge_c - T.ci_lo_c, T.ci_hi_c - T.edge_c], fmt="o-", c="#2b6cb0", capsize=3, label="Kalshi, 95% CI (day clustered)")
    ax.set(xlabel="Price 5 minutes before start (cents)", ylabel="Realized win rate (%)", xlim=(0, 100), ylim=(0, 100),
           title=f"Kalshi game prices are calibrated\n{len(X):,} games, Apr 2025 to Aug 2026, slope {R.slope[0]:.3f}")
    ax.legend(loc="upper left", frameon=False); fig.tight_layout(); fig.savefig(f"{OUT}/calibration_curve.png", dpi=200); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    xs = np.arange(len(T)); col = ["#2f855a" if v > 0 else "#c53030" for v in T.edge_c]
    ax.bar(xs, T.edge_c, color=col); ax.errorbar(xs, T.edge_c, yerr=[T.edge_c - T.ci_lo_c, T.ci_hi_c - T.edge_c], fmt="none", c="#333", capsize=3)
    ax.axhline(0, c="#333", lw=.8); ax.set_xticks(xs, T.bucket, rotation=45, ha="right")
    ax.set(ylabel="Win rate minus price (cents per contract)", title="Edge by price bucket, before costs")
    fig.tight_layout(); fig.savefig(f"{OUT}/edge_by_bucket.png", dpi=200); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    w = .38; xs = np.arange(len(S))
    ax.bar(xs - w/2, S.edge_under_30c, w, label="Contracts under 30c", color="#c53030")
    ax.bar(xs + w/2, S.edge_over_70c, w, label="Contracts over 70c", color="#2b6cb0")
    ax.axhline(0, c="#333", lw=.8); ax.set_xticks(xs, S.sport); ax.legend(frameon=False)
    ax.set(ylabel="Edge (cents per contract)", title="Longshot and favorite edge by sport")
    fig.tight_layout(); fig.savefig(f"{OUT}/edge_by_sport.png", dpi=200); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(TT.snapshot, TT.spread_c, color="#2b6cb0"); ax.set(ylabel="Average bid ask spread (cents)", xlabel="Time before start", title="Spreads tighten as the game approaches")
    fig.tight_layout(); fig.savefig(f"{OUT}/spread_by_time.png", dpi=200); plt.close(fig)

    pd.set_option("display.width", 250)
    print(R.round(3).to_string(index=False)); print(); print(T.round(2).to_string(index=False)); print(); print(S.round(3).to_string(index=False)); print(TT.round(2).to_string(index=False))

if __name__ == "__main__":
    main()
