"""Small client for Kalshi's public market data API (no key needed)."""
import os, time, threading, requests

BASE = "https://api.elections.kalshi.com/trade-api/v2"
SPORTS = {"NBA": "KXNBAGAME", "NFL": "KXNFLGAME", "NCAAF": "KXNCAAFGAME",
          "NCAAMB": "KXNCAAMBGAME", "MLB": "KXMLBGAME"}
_s = requests.Session()
_RPS = float(os.environ.get("KALSHI_RPS", 8))   # global request rate cap across threads
_lock, _next = threading.Lock(), [0.0]

def _throttle():
    with _lock:
        now = time.monotonic()
        wait = _next[0] - now
        _next[0] = max(now, _next[0]) + 1.0 / _RPS
    if wait > 0:
        time.sleep(wait)


def get(path, **params):
    for i in range(7):
        _throttle()
        try:
            r = _s.get(BASE + path, params=params, timeout=60)
        except requests.RequestException:
            time.sleep(2 ** i); continue
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(0.5 * (i + 1)); continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"failed after retries: {path} {params}")

def paged(path, key, **params):
    cur = ""
    while True:
        r = get(path, cursor=cur, **params)
        yield from r.get(key, [])
        cur = r.get("cursor")
        if not cur or not r.get(key):
            return

def num(x):
    try:
        return None if x in (None, "") else float(x)
    except (TypeError, ValueError):
        return None

def pick(d, *names):
    """Live endpoints use *_dollars/*_fp names; historical ones use bare names."""
    for n in names:
        if d.get(n) is not None:
            return d[n]
    return None
