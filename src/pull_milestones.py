"""Step 1b: scheduled start times (tip-off) from Kalshi milestones, keyed by game event ticker."""
import sys, pandas as pd
sys.path.insert(0, "src")
from kalshi import paged, SPORTS

series = set(SPORTS.values())
rows = []
for m in paged("/milestones", "milestones", category="Sports", limit=500,
               minimum_start_date="2025-04-01T00:00:00Z"):
    for ev in set((m.get("primary_event_tickers") or []) + (m.get("related_event_tickers") or [])):
        if ev.split("-")[0] in series:
            d = m.get("details") or {}
            rows.append({"event_ticker": ev, "start_date": m.get("start_date"), "end_date": m.get("end_date"),
                         "league": d.get("league"), "season_type": d.get("season_type"),
                         "home_team_id": d.get("home_team_id"), "away_team_id": d.get("away_team_id")})
df = pd.DataFrame(rows)
df["start_date"] = pd.to_datetime(df.start_date, utc=True, format="ISO8601")
df["end_date"] = pd.to_datetime(df.end_date, utc=True, format="ISO8601", errors="coerce")
df = df.sort_values("start_date").drop_duplicates("event_ticker", keep="last")
df.to_parquet("data/milestones.parquet", index=False)
print(len(df), "game events with start times"); print(df.event_ticker.str.split("-").str[0].value_counts().to_string())
