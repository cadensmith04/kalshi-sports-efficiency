"""Headline chart: cumulative net P&L of the frozen tail rules, $10k bankroll, all three periods chained."""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PERIODS = [("dev", "Development (Jul 2025 to Aug 2026)", "#2b6cb0"),
           ("holdout", "Partially seen test (Sep 1 to Dec 14 2026)", "#dd6b20"),
           ("forward", "Forward test, unseen (Dec 15 to 21 2026)", "#2f855a")]

fig, ax = plt.subplots(figsize=(11, 5))
offset = 0.0
for tag, label, color in PERIODS:
    e = pd.read_csv(f"outputs/part2_equity_{tag}.csv", parse_dates=["day"])
    ax.plot(e.day, e.cum_pnl + offset, color=color, lw=2, label=label)
    offset += e.cum_pnl.iloc[-1]
ax.axhline(0, color="#999", lw=1)
ax.set_ylabel("Cumulative net P&L (\\$), \\$10k bankroll")
ax.set_title("Frozen tail rules, walk forward, net of the ask and Kalshi fees")
ax.legend(frameon=False, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
for p in ("outputs/part2_equity_all.png", "writeup/headline_pnl.png"):
    fig.savefig(p, dpi=200)
print("saved; chained end value", round(offset, 2))
