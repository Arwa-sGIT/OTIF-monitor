import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
m = json.loads((ROOT/"reports"/"metrics.json").read_text())
h, d, p = m["headline"], m["dataset"], m["promise_realignment"]
rows = "".join(f"<tr><td>{r['shipping_mode']}</td><td>{r['lines']:,}</td><td>{r['late_rate_pct']:.1f}%</td><td>{r['avg_scheduled']:.1f}</td><td>{r['avg_actual']:.1f}</td></tr>" for r in m["by_shipping_mode"])
markets = "".join(f"<tr><td>{r['market']}</td><td>{r['lines']:,}</td><td>{r['late_rate_pct']:.1f}%</td></tr>" for r in m["by_market"])
html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Supply Chain Delivery Reliability Monitor</title>
<style>body{{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:2rem}}
h1{{color:#38bdf8}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem}}
.card{{background:#1e293b;border-radius:12px;padding:1rem}}.big{{font-size:2rem;font-weight:700;color:#f59e0b}}
table{{border-collapse:collapse;margin:1rem 0}}td,th{{border:1px solid #334155;padding:.5rem .8rem;text-align:left}}
img{{max-width:100%;border-radius:12px;margin:1rem 0}}a{{color:#38bdf8}}.note{{color:#94a3b8}}</style></head><body>
<h1>Supply Chain Delivery Reliability Monitor</h1>
<p>On-time delivery reliability on the DataCo Smart Supply Chain dataset
({d['rows']:,} order lines, {d['orders']:,} orders, {d['date_min']} to {d['date_max']}).
Canceled lines excluded from reliability rates. DataCo has no quantity-delivered
field, so this is <strong>on-time reliability, not true OTIF</strong> (on-time AND in-full).</p>
<div class="grid">
<div class="card"><div class="big">{h['late_rate_active_pct']:.1f}%</div>Late lines (active)</div>
<div class="card"><div class="big">{h['on_time_or_early_active_pct']:.1f}%</div>On time or early</div>
<div class="card"><div class="big">${h['sales_in_late_lines']/1e6:.1f}M</div>Sales in late lines ({h['sales_in_late_pct']:.1f}%)</div>
<div class="card"><div class="big">{p['late_rate_after_median_promise_pct']:.1f}%</div>Late rate after median-promise realignment (simulated)</div>
</div>
<h2>Late rate by shipping mode</h2>
<table><tr><th>Mode</th><th>Lines</th><th>Late</th><th>Promised days</th><th>Actual days</th></tr>{rows}</table>
<p>The promise, not the region, is the problem: First Class promises 1 day and
always takes 2; Second Class promises 2 and takes about 4 — the same as Standard Class.</p>
<img src="reports/figures/late_by_mode.png" alt="Late rate by shipping mode">
<h2>By market</h2><table><tr><th>Market</th><th>Lines</th><th>Late</th></tr>{markets}</table>
<img src="reports/figures/monthly_late_rate.png" alt="Monthly late rate">
<img src="reports/figures/delay_distribution.png" alt="Delay distribution">
<p class="note">Source: DataCo Smart Supply Chain (Kaggle / Mendeley Data, DOI 10.17632/8gx2fvg2k6.5).
Patterns (e.g. First Class always exactly 2 days) suggest a simulated dataset;
findings demonstrate analytical method, not a real company's performance.
Code: <a href="src/analysis.py">src/analysis.py</a> · SQL: <a href="sql/queries.sql">sql/queries.sql</a> ·
Metrics: <a href="reports/metrics.json">reports/metrics.json</a></p>
</body></html>"""
(ROOT/"index.html").write_text(html)
print("index.html written", len(html))
