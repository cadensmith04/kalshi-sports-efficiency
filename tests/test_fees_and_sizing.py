import numpy as np
from metrics import kalshi_fee, kelly_fraction
from backtest import fee_order

def test_fee_formula_matches_kalshi():
    # fee = ceil(0.07 * C * P * (1 - P)) to the next cent
    assert kalshi_fee(0.50, 1) == 0.02          # 0.0175 rounds up
    assert kalshi_fee(0.50, 100) == 1.75
    assert kalshi_fee(0.97, 100) == 0.21         # 0.2037 rounds up
    assert fee_order(100, 0.50) == kalshi_fee(0.50, 100)

def test_fee_peaks_at_50c():
    p = np.linspace(0.01, 0.99, 99)
    f = 0.07 * p * (1 - p)
    assert abs(p[f.argmax()] - 0.5) < 1e-9

def test_kelly():
    assert abs(kelly_fraction(0.6, 0.5) - 0.2) < 1e-12
    assert kelly_fraction(0.4, 0.5) == 0.0      # no edge, no position

def test_sub_cent_prices_handled():
    # a 0.1 cent tick price (tapered_deci_cent style) must flow through fee and Kelly math unrounded
    assert kalshi_fee(0.975, 100) == 0.18           # 0.170625 rounds up to 0.18
    assert abs(kelly_fraction(0.99, 0.975) - (0.99 - 0.975) / (1 - 0.975)) < 1e-12
