"""Exploratory sport by sport analysis (NOT used to set or change any rule). Design sample, day clustered CIs."""
import sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, "src")
from part1_final import load, view, cluster_ci, DESIGN_END
from calibration import calib_slope

OUT = "outputs/explore"; import os; os.makedirs(OUT, exist_ok=True)
d = load(); X = view(d[d.start_date < DESIGN_END]).assign(e=lambda x: x.won - x.p)
COARSE = [0, .2, .4, .6, .8, 1]
rows = []
for sp, g in X.groupby("sport"):
    (a, b), (sa, sb) = calib_slope(g.assign(mid=g.p))
    for lab, sub in [("under 20c", g[g.p < .2]), ("20 to 80c", g[(g.p >= .2) & (g.p <= .8)]), ("over 80c", g[g.p > .8])]:
        lo, hi = cluster_ci(sub)
        rows.append({"sport": sp, "games": len(g), "slope": b, "slope_lo": b - 1.96 * sb, "slope_hi": b + 1.96 * sb,
                     "zone": lab, "n": len(sub), "edge_c": sub.e.mean() * 100 if len(sub) else np.nan, "ci_lo": lo, "ci_hi": hi,
                     "spread_c": g.spread.mean() * 100, "median_vol24": g.vol24.median()})
R = pd.DataFrame(rows); R.to_csv(f"{OUT}/sport_zones.csv", index=False)
S = R.drop_duplicates("sport")[["sport", "games", "slope", "slope_lo", "slope_hi", "spread_c", "median_vol24"]]
S.to_csv(f"{OUT}/sport_summary.csv", index=False)
pd.set_option("display.width", 220); print(S.round(3).to_string(index=False)); print(R[["sport", "zone", "n", "edge_c", "ci_lo", "ci_hi"]].round(2).to_string(index=False))

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(7, 4))
ax.errorbar(S.slope, range(len(S)), xerr=[S.slope - S.slope_lo, S.slope_hi - S.slope], fmt="o", c="#2b6cb0", capsize=4)
ax.axvline(1, ls="--", c="#999"); ax.set_yticks(range(len(S)), [f"{s} (n={n:,})" for s, n in zip(S.sport, S.games)])
ax.set(xlabel="Calibration slope (1.0 = perfect), 95% CI", title="Calibration by sport (exploratory)")
fig.tight_layout(); fig.savefig(f"{OUT}/slope_by_sport.png", dpi=200); plt.close(fig)

fig, axs = plt.subplots(1, 5, figsize=(14, 4), sharey=True)
for ax, (sp, g) in zip(axs, X.groupby("sport")):
    g = g.assign(bk=pd.cut(g.p, COARSE)); t = g.groupby("bk", observed=True).agg(p=("p", "mean"), w=("won", "mean"), n=("won", "size"))
    ax.plot([0, 100], [0, 100], ls="--", c="#999", lw=1); ax.plot(t.p * 100, t.w * 100, "o-", c="#2b6cb0")
    ax.set(title=f"{sp}\nn={len(g):,}", xlim=(0, 100), ylim=(0, 100), xlabel="Price (c)")
axs[0].set_ylabel("Win rate (%)"); fig.suptitle("Price vs win rate by sport, 5 minutes before start (exploratory)")
fig.tight_layout(); fig.savefig(f"{OUT}/calibration_by_sport.png", dpi=200); plt.close(fig)
