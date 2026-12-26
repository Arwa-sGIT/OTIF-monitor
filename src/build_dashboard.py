"""Generate index.html (static, GitHub Pages-ready) from reports/metrics.json."""
import json

with open("reports/metrics.json") as f:
    m = json.load(f)

cat_rows = "".join(
    f"<tr><td>{c['category']}</td><td>{c['orders']}</td><td>{c['otif_pct']:.1f}%</td>"
    f"<td>{c['on_time_pct']:.1f}%</td><td>{c['in_full_pct']:.1f}%</td></tr>"
    for c in sorted(m["by_category"], key=lambda x: -x["otif_pct"]))
cause_rows = "".join(f"<li>{k}: {v:.1f}%</li>" for k, v in m["delay_causes_pct_of_failures"].items())

html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Aerospace OTIF Monitor</title>
<style>body{{background:#0b1220;color:#e2e8f0;font-family:system-ui,sans-serif;margin:0;padding:2rem}}
h1{{color:#38bdf8;letter-spacing:.05em}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1rem}}
.card{{background:#111c30;border:1px solid #1e3a5f;border-radius:12px;padding:1.2rem}}
.big{{font-size:2.2rem;font-weight:700;color:#38bdf8}} table{{border-collapse:collapse;width:100%}}
td,th{{padding:.5rem;border-bottom:1px solid #1e3a5f;text-align:left}} img{{max-width:100%;border-radius:12px}}
.note{{color:#94a3b8}}</style></head><body>
<h1>AEROSPACE OTIF INTELLIGENCE</h1>
<p class="note">On-Time In-Full performance monitor &middot; synthetic dataset, seeded &amp; reproducible &middot; {m['orders']:,} orders</p>
<div class="grid">
<div class="card"><div class="big">{m['otif_pct']:.1f}%</div>OTIF</div>
<div class="card"><div class="big">{m['on_time_pct']:.1f}%</div>On time</div>
<div class="card"><div class="big">{m['in_full_pct']:.1f}%</div>In full</div>
<div class="card"><div class="big">{m['failed_orders']:,}</div>Failed orders</div>
<div class="card"><div class="big">{m['median_delay_days_late']:.0f}d</div>Median delay (late orders)</div>
<div class="card"><div class="big">&euro;{m['value_at_risk_eur']/1e6:.1f}M</div>Order value in failed orders</div>
</div>
<h2>By category</h2><table><tr><th>Category</th><th>Orders</th><th>OTIF</th><th>On time</th><th>In full</th></tr>{cat_rows}</table>
<h2>Failure causes</h2><ul>{cause_rows}</ul>
<h2>Charts</h2>
<img src="reports/figures/otif_by_category.png" alt="OTIF by category">
<img src="reports/figures/otif_monthly_trend.png" alt="Monthly OTIF trend">
<img src="reports/figures/delay_causes.png" alt="Delay causes">
<p class="note">Method: on-time = delivered &le; promised; in-full = qty delivered &ge; qty ordered; OTIF = both.
Data is synthetic (see README) — figures demonstrate the monitoring method, not a real company.</p>
</body></html>"""

with open("index.html", "w") as f:
    f.write(html)
print("Wrote index.html")
