"""Dependency free SVG charts (matplotlib in this Anaconda install is broken by a NumPy 2 mismatch)."""
def _svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="Helvetica,Arial" font-size="12">{body}</svg>'

def calibration_svg(t, path, title):
    W, H, P = 560, 520, 60
    sx = lambda v: P + v / 100 * (W - 2 * P); sy = lambda v: H - P - v / 100 * (H - 2 * P)
    b = [f'<rect width="{W}" height="{H}" fill="white"/>', f'<text x="{W/2}" y="24" text-anchor="middle" font-size="14" font-weight="bold">{title}</text>']
    for v in range(0, 101, 10):
        b.append(f'<line x1="{sx(v)}" y1="{sy(0)}" x2="{sx(v)}" y2="{sy(100)}" stroke="#eee"/><line x1="{sx(0)}" y1="{sy(v)}" x2="{sx(100)}" y2="{sy(v)}" stroke="#eee"/>')
        b.append(f'<text x="{sx(v)}" y="{sy(0)+16}" text-anchor="middle">{v}</text><text x="{sx(0)-8}" y="{sy(v)+4}" text-anchor="end">{v}</text>')
    b.append(f'<line x1="{sx(0)}" y1="{sy(0)}" x2="{sx(100)}" y2="{sy(100)}" stroke="#999" stroke-dasharray="4 4"/>')
    pts = []
    for r in t.itertuples():
        x, y = sx(r.avg_price_c), sy(r.win_rate_pct)
        lo, hi = r.avg_price_c + r.ci_lo, r.avg_price_c + r.ci_hi
        if lo == lo:
            b.append(f'<line x1="{x}" y1="{sy(lo)}" x2="{x}" y2="{sy(hi)}" stroke="#2b6cb0" stroke-width="2"/>')
        b.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#2b6cb0"><title>{r.bucket}: n={r.n}, edge {r.edge_c:.2f}c</title></circle>')
        pts.append(f"{x},{y}")
    b.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#2b6cb0"/>')
    b.append(f'<text x="{W/2}" y="{H-18}" text-anchor="middle">Market price before start (cents)</text>')
    b.append(f'<text x="18" y="{H/2}" text-anchor="middle" transform="rotate(-90 18 {H/2})">Realized win rate (%)</text>')
    open(path, "w").write(_svg(W, H, "".join(b)))

def bars_svg(labels, vals, path, title):
    W, H, P = 560, 360, 60
    m = max(abs(v) for v in vals) or 1
    zero = H / 2; bw = (W - 2 * P) / len(vals)
    b = [f'<rect width="{W}" height="{H}" fill="white"/>', f'<text x="{W/2}" y="24" text-anchor="middle" font-size="13" font-weight="bold">{title}</text>',
         f'<line x1="{P}" y1="{zero}" x2="{W-P}" y2="{zero}" stroke="#333"/>']
    for i, (l, v) in enumerate(zip(labels, vals)):
        h = v / m * (H / 2 - P); x = P + i * bw + bw * .2
        b.append(f'<rect x="{x}" y="{min(zero, zero-h)}" width="{bw*.6}" height="{abs(h)}" fill="{"#c53030" if v < 0 else "#2f855a"}"/>')
        b.append(f'<text x="{x+bw*.3}" y="{zero-h-6 if v>=0 else zero-h+14}" text-anchor="middle">{v:.2f}</text><text x="{x+bw*.3}" y="{H-20}" text-anchor="middle">{l}</text>')
    open(path, "w").write(_svg(W, H, "".join(b)))

def line_svg(dates, vals, path, title, ylabel="Cumulative net P&amp;L ($)"):
    W, H, P = 720, 400, 70
    lo, hi = min(0, min(vals)), max(0, max(vals)); span = (hi - lo) or 1
    sx = lambda i: P + i / max(1, len(vals) - 1) * (W - 2 * P)
    sy = lambda v: H - P - (v - lo) / span * (H - 2 * P)
    b = [f'<rect width="{W}" height="{H}" fill="white"/>', f'<text x="{W/2}" y="26" text-anchor="middle" font-size="14" font-weight="bold">{title}</text>']
    for k in range(5):
        v = lo + span * k / 4
        b.append(f'<line x1="{P}" y1="{sy(v)}" x2="{W-P}" y2="{sy(v)}" stroke="#eee"/><text x="{P-8}" y="{sy(v)+4}" text-anchor="end">{v:,.0f}</text>')
    b.append(f'<line x1="{P}" y1="{sy(0)}" x2="{W-P}" y2="{sy(0)}" stroke="#999"/>')
    b.append('<polyline fill="none" stroke="#2b6cb0" stroke-width="2" points="' + " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(vals)) + '"/>')
    for i in range(0, len(dates), max(1, len(dates) // 6)):
        b.append(f'<text x="{sx(i)}" y="{H-P+18}" text-anchor="middle">{str(dates[i])[:7]}</text>')
    b.append(f'<text x="18" y="{H/2}" text-anchor="middle" transform="rotate(-90 18 {H/2})">{ylabel}</text>')
    open(path, "w").write(_svg(W, H, "".join(b)))
