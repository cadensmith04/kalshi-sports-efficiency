"""Tearsheet metrics for Part 2. Input: per position P&L in dollars, with dates, and capital at risk."""
import numpy as np, pandas as pd
from scipy.stats import norm, skew, kurtosis

def max_drawdown(equity):
    peak = np.maximum.accumulate(equity)
    return float(((equity - peak) / peak).min())

def deflated_sharpe(sr, n_obs, n_trials, sr_trials_var, sk=0.0, ku=3.0):
    """Bailey and Lopez de Prado (2014). sr is per period (not annualized).
    Returns probability the true Sharpe exceeds the best Sharpe expected from n_trials of pure noise."""
    if n_trials <= 1:
        sr0 = 0.0
    else:
        g = 0.5772156649
        sr0 = np.sqrt(sr_trials_var) * ((1 - g) * norm.ppf(1 - 1 / n_trials) + g * norm.ppf(1 - 1 / (n_trials * np.e)))
    den = np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)
    return float(norm.cdf((sr - sr0) * np.sqrt(n_obs - 1) / den))

def tearsheet(daily_pnl: pd.Series, capital: float, risked_total: float, n_trials=1, sr_trials_var=0.0):
    """daily_pnl: dollars per calendar day (index = date). capital: starting bankroll."""
    r = daily_pnl / capital
    eq = capital + daily_pnl.cumsum()
    sr = r.mean() / r.std(ddof=1) if r.std() > 0 else np.nan
    down = r[r < 0].std(ddof=1)
    mdd = max_drawdown(np.r_[capital, eq.to_numpy()])
    ann = 365
    out = {
        "net_pnl_$": daily_pnl.sum(),
        "pnl_per_$1000_risked": daily_pnl.sum() / risked_total * 1000 if risked_total else np.nan,
        "roi_on_capital": daily_pnl.sum() / capital,
        "sharpe_ann": sr * np.sqrt(ann),
        "sortino_ann": r.mean() / down * np.sqrt(ann) if down and down > 0 else np.nan,
        "max_drawdown": mdd,
        "calmar": (r.mean() * ann) / abs(mdd) if mdd < 0 else np.nan,
        "hit_rate_days": (daily_pnl > 0).mean(),
        "t_stat_mean": r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 1 else np.nan,
        "deflated_sharpe_prob": deflated_sharpe(sr, len(r), n_trials, sr_trials_var, skew(r), kurtosis(r, fisher=False)),
        "n_days": len(r),
    }
    return pd.Series(out)

def kalshi_fee(price, contracts=1, rate=0.07):
    """Taker fee in dollars for one order, rounded up to the next cent."""
    return np.ceil(rate * contracts * price * (1 - price) * 100 - 1e-9) / 100

def kelly_fraction(p_win, price):
    """Full Kelly stake as a fraction of bankroll for a $1 binary contract bought at `price`."""
    b = (1 - price) / price
    return max(0.0, (p_win * b - (1 - p_win)) / b)
