"""Step 2: minute candles around tip for ONE randomly chosen market per game -> price snapshots.
Resumable: results append to data/raw/snapshots.jsonl. Run: python3 src/pull_snapshots.py"""
import sys, json, os, threading
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, "src")
from kalshi import get, num, pick

OUT = "data/raw/snapshots.jsonl"
SNAPS = {"24h": 24 * 60, "6h": 6 * 60, "1h": 60, "0h": 5}   # minutes before scheduled start
m = pd.read_parquet("data/markets.parquet").merge(pd.read_parquet("data/milestones.parquet"), on="event_ticker", how="inner")
m = m[m.result.isin(["yes", "no"])]
rng = np.random.default_rng(42)
m["r"] = rng.random(len(m))
games = m.sort_values("r").groupby("event_ticker").head(1)          # one side per game, randomized
done = set()
if os.path.exists(OUT):
    done = {json.loads(l)["ticker"] for l in open(OUT)}
done_events = {t.rsplit("-", 1)[0] for t in done}
# MIN_START (e.g. 2026-12-15) restricts to new games; events already pulled keep their original side
MIN_START = os.environ.get("MIN_START")
if MIN_START:
    games = games[games.start_date >= pd.Timestamp(MIN_START, tz="UTC")]
todo = games[~games.ticker.isin(done) & ~games.event_ticker.isin(done_events)]
print(f"{len(games)} games, {len(done)} done, {len(todo)} to pull", flush=True)
lock = threading.Lock()

def one(r):
    start = int(r.start_date.timestamp())
    lo, hi = start - 24 * 3600 - 600, start + 3600
    path = (f"/series/{r.series}/markets/{r.ticker}/candlesticks" if r.source == "live"
            else f"/historical/markets/{r.ticker}/candlesticks")
    c = get(path, start_ts=lo, end_ts=hi, period_interval=1).get("candlesticks", [])
    rec = {"ticker": r.ticker, "n_candles": len(c)}
    pre = [k for k in c if k["end_period_ts"] <= start]
    for name, mins in SNAPS.items():
        t = start - mins * 60
        k = [x for x in c if x["end_period_ts"] <= t]
        if not k:
            continue
        last = k[-1]
        bid = num(pick(last["yes_bid"], "close_dollars", "close"))
        ask = num(pick(last["yes_ask"], "close_dollars", "close"))
        trade = num(pick(last["price"], "close_dollars", "close", "previous_dollars", "previous"))
        rec.update({f"bid_{name}": bid, f"ask_{name}": ask, f"last_{name}": trade,
                    f"age_min_{name}": (t - last["end_period_ts"]) / 60,
                    f"vol24_{name}": sum(num(pick(x, "volume_fp", "volume")) or 0 for x in k)})
    # tip check: price range in the hour after scheduled start vs the hour before
    def rng_(ks):
        p = [num(pick(x["price"], "close_dollars", "close")) for x in ks]
        p = [v for v in p if v is not None]
        return (max(p) - min(p)) if p else None
    rec["range_pre60"] = rng_([k for k in pre if k["end_period_ts"] > start - 3600])
    rec["range_post60"] = rng_([k for k in c if k["end_period_ts"] > start])
    return rec

n = 0
with open(OUT, "a") as f, ThreadPoolExecutor(int(os.environ.get("THREADS", 16))) as ex:
    futs = [ex.submit(one, r) for r in todo.itertuples()]
    for fu in as_completed(futs):
        try:
            rec = fu.result()
        except Exception as e:
            print("ERR", e, flush=True); continue
        with lock:
            f.write(json.dumps(rec) + "\n"); n += 1
            f.flush()
            if n % 500 == 0:
                print(n, "pulled", flush=True)
print("done", n, flush=True)
