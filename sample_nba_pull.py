"""Sample pull: settled Kalshi NBA game markets with hourly candlesticks.
Public endpoints only, no API key. Run: python3 sample_nba_pull.py
"""
import time, datetime as dt, requests, pandas as pd

B = "https://api.elections.kalshi.com/trade-api/v2"
N_EVENTS = 40
TIP_OFFSET_H = 3  # tip-off ~ expected_expiration_time minus 3h (checked against price path)

def get(path, **params):
    for i in range(4):
        r = requests.get(B + path, params=params, timeout=60)
        if r.status_code == 429:
            time.sleep(2 ** i); continue
        r.raise_for_status(); return r.json()
    raise RuntimeError(path)

def ts(s): return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
def f(x): return None if x in (None, "") else float(x)

# 1. settled markets (live endpoint covers settlements after the historical cutoff)
mkts, cur = [], ""
while len({m["event_ticker"] for m in mkts}) < N_EVENTS:
    r = get("/markets", series_ticker="KXNBAGAME", status="settled", limit=200, cursor=cur)
    mkts += r["markets"]; cur = r.get("cursor")
    if not cur: break
events = sorted({m["event_ticker"] for m in mkts})[-N_EVENTS:]
mkts = [m for m in mkts if m["event_ticker"] in events and m["result"] in ("yes", "no")]

rows, candles_all = [], []
for m in mkts:
    tip = ts(m["expected_expiration_time"]) - TIP_OFFSET_H * 3600
    c = get(f"/series/KXNBAGAME/markets/{m['ticker']}/candlesticks",
            start_ts=ts(m["open_time"]), end_ts=ts(m["close_time"]) + 3600, period_interval=60)["candlesticks"]
    for k in c:
        candles_all.append({"ticker": m["ticker"], "end_utc": dt.datetime.utcfromtimestamp(k["end_period_ts"]),
            "open": f(k["price"].get("open_dollars")), "high": f(k["price"].get("high_dollars")),
            "low": f(k["price"].get("low_dollars")), "close": f(k["price"].get("close_dollars")),
            "yes_bid": f(k["yes_bid"]["close_dollars"]), "yes_ask": f(k["yes_ask"]["close_dollars"]),
            "volume": f(k["volume_fp"]), "open_interest": f(k["open_interest_fp"])})
    pre = [k for k in c if k["end_period_ts"] <= tip]
    if not pre: continue
    last = pre[-1]; bid, ask = f(last["yes_bid"]["close_dollars"]), f(last["yes_ask"]["close_dollars"])
    pre_vol = sum(f(k["volume_fp"]) or 0 for k in pre)
    rows.append({"event": m["event_ticker"], "ticker": m["ticker"], "team": m["yes_sub_title"],
        "tip_utc_est": dt.datetime.utcfromtimestamp(tip), "pregame_bid": bid, "pregame_ask": ask,
        "pregame_mid": (bid + ask) / 2 if bid and ask else None, "spread_c": round((ask - bid) * 100) if bid and ask else None,
        "pregame_volume": round(pre_vol), "total_volume": round(f(m["volume_fp"])),
        "won": 1 if m["result"] == "yes" else 0})
    time.sleep(0.1)

df = pd.DataFrame(rows); cd = pd.DataFrame(candles_all)
df.to_csv("data/sample_nba_pregame.csv", index=False); cd.to_csv("data/sample_nba_candles.csv", index=False)
print(f"{df.event.nunique()} games, {len(df)} markets, {len(cd)} hourly candles")
print(df.head(10).to_string(index=False))
# illustrative calibration (tiny sample, not a result)
df["bucket"] = pd.cut(df.pregame_mid, [0, .2, .4, .6, .8, 1.0])
g = df.groupby("bucket", observed=True).agg(n=("won", "size"), avg_price=("pregame_mid", "mean"), win_rate=("won", "mean"))
g["edge_c_per_contract"] = (g.win_rate - g.avg_price) * 100
print(g.round(3).to_string())
