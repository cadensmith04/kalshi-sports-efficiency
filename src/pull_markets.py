"""Step 1: every settled game market for the 5 sports, live + historical endpoints."""
import sys, pandas as pd
sys.path.insert(0, "src")
from kalshi import SPORTS, paged, num, pick

rows = []
for sport, series in SPORTS.items():
    n0 = len(rows)
    for src, path, extra in [("live", "/markets", {"status": "settled"}),
                             ("historical", "/historical/markets", {})]:
        for m in paged(path, "markets", series_ticker=series, limit=1000, **extra):
            rows.append({"sport": sport, "series": series, "source": src,
                "ticker": m["ticker"], "event_ticker": m["event_ticker"],
                "team": m.get("yes_sub_title"), "team_id": next(iter((m.get("custom_strike") or {}).values()), None), "title": m.get("title"),
                "result": m.get("result"), "status": m.get("status"),
                "open_time": m.get("open_time"), "close_time": m.get("close_time"),
                "expected_expiration_time": m.get("expected_expiration_time"),
                "occurrence_datetime": m.get("occurrence_datetime"),
                "settlement_value": num(pick(m, "settlement_value_dollars", "settlement_value")),
                "volume": num(pick(m, "volume_fp", "volume")),
                "open_interest": num(pick(m, "open_interest_fp", "open_interest"))})
    print(sport, len(rows) - n0, "markets", flush=True)

df = pd.DataFrame(rows).drop_duplicates("ticker")
for c in ["open_time", "close_time", "expected_expiration_time", "occurrence_datetime"]:
    df[c] = pd.to_datetime(df[c], utc=True, errors="coerce", format="ISO8601")
df.to_parquet("data/markets.parquet", index=False)
print(df.groupby(["sport", "source"]).size().to_string())
print(df.result.value_counts(dropna=False).to_string())
