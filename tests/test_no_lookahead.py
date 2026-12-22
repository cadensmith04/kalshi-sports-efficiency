import numpy as np, pandas as pd
import backtest as bt

def synth(seed=0, months=8, per_month=400):
    rng = np.random.default_rng(seed)
    rows = []
    start = pd.Timestamp("2025-01-01", tz="UTC")
    for m in range(months):
        for i in range(per_month):
            t = start + pd.DateOffset(months=m) + pd.Timedelta(hours=int(rng.integers(0, 24 * 27)))
            mid = rng.choice([0.03, 0.07, 0.5, 0.92, 0.94, 0.97])
            rows.append({"ticker": f"T{m}_{i}", "sport": "X", "start_date": t, "bid": round(mid - 0.005, 3),
                         "ask": round(mid + 0.005, 3), "won": int(rng.random() < min(0.995, mid + 0.02)), "vol24": 1e6})
    d = pd.DataFrame(rows).sort_values("start_date")
    d["day"] = d.start_date.dt.tz_convert("America/New_York").dt.date
    d["month"] = d.start_date.dt.strftime("%Y-%m")
    return d

def test_training_never_sees_traded_month():
    d = synth()
    tr1, act1 = bt.run(d, "2025-04-01", "2025-09-01", 10_000, 0.0)
    # scramble every outcome in the final month: rules active in that month must not change
    d2 = d.copy(); last = d2.month.max()
    d2.loc[d2.month == last, "won"] = 1 - d2.loc[d2.month == last, "won"]
    tr2, act2 = bt.run(d2, "2025-04-01", "2025-09-01", 10_000, 0.0)
    assert act1.equals(act2)

def test_same_day_outcomes_do_not_change_same_day_positions():
    d = synth(1)
    tr1, _ = bt.run(d, "2025-04-01", "2025-09-01", 10_000, 0.0)
    last_day = d.day.max()
    d2 = d.copy(); d2.loc[d2.day == last_day, "won"] = 1 - d2.loc[d2.day == last_day, "won"]
    tr2, _ = bt.run(d2, "2025-04-01", "2025-09-01", 10_000, 0.0)
    a = tr1[tr1.day == last_day][["ticker", "contracts", "price"]].reset_index(drop=True)
    b = tr2[tr2.day == last_day][["ticker", "contracts", "price"]].reset_index(drop=True)
    assert len(a) > 0 and a.equals(b)

def test_daily_keeps_every_trade_day():
    import pandas as pd, datetime as dt
    tr = pd.DataFrame({"day": [dt.date(2026, 12, 14), dt.date(2026, 12, 16)], "pnl": [5.0, -2.0]})
    assert bt.daily(tr, "2026-12-15", "2026-12-20").sum() == 3.0

def test_window_starting_mid_month_trades_only_inside_window():
    d = synth(2)
    tr, _ = bt.run(d, "2025-06-15", "2025-07-10", 10_000, 0.0)
    inside = set(d[(d.start_date >= pd.Timestamp("2025-06-15", tz="UTC")) & (d.start_date < pd.Timestamp("2025-07-10", tz="UTC"))].ticker)
    assert len(tr) > 0 and set(tr.ticker) <= inside
