# Aerospace OTIF Monitor

On-Time In-Full (OTIF) delivery-reliability monitoring for an aerospace supply
chain: which orders arrive late, which arrive short, where the failures
concentrate, and what they cost in tied-up order value.

![OTIF by category](reports/figures/otif_by_category.png)

## Headline results (synthetic data)

| Metric | Value |
|---|---|
| Orders | 2,847 |
| **OTIF** | **63.0%** |
| On time | 70.6% |
| In full | 88.4% |
| Failed orders | 1,054 |
| Median delay, late orders | 15 days |
| Value-weighted OTIF | 66.4% |
| Order value in failed orders | €38.5M |

- **Fasteners are the reliability problem** (47.5% OTIF) despite being the
  cheapest category — small parts, big line-stop risk. Avionics leads at 77.2%.
- Lateness hurts more than shortfalls: 837 late vs 330 partial orders.
- Top failure causes: supplier production (29.5% of failures), weather
  (25.9%), carrier capacity (22.4%) — a classic Pareto input for supplier
  reviews and buffer-stock decisions.
- Supplier spread is wide: best supplier 68.7% OTIF, worst 52.7%.

![Monthly OTIF trend](reports/figures/otif_monthly_trend.png)
![Delay causes](reports/figures/delay_causes.png)

## Definitions

Order-level, no grace window:

- **On time** = `delivered_date <= promised_date`
- **In full** = `qty_delivered >= qty_ordered`
- **OTIF** = on time **and** in full

Rates are order-count shares; value-weighted OTIF is reported separately so
cheap high-volume categories don't hide expensive failures (or vice versa).

## Data — synthetic, on purpose

`data/orders.csv` is **generated, not collected**: 2,847 orders across
Avionics / Airframe / Propulsion / Fasteners, six anonymised suppliers,
2024–2025 promised dates, quantities, delay causes and order values.
`src/generate_data.py` is seeded (`seed=42`) and documents every parameter —
category/supplier late and partial probabilities, a winter weather bump,
shortfall sizes. No real company, supplier or ERP data is used, and the
findings demonstrate the monitoring method rather than describing a real
supply chain. Swapping in a real extract only requires the same columns.

## Methodology

1. `src/generate_data.py` — seeded synthetic orders.
2. `src/otif.py` — flags, KPI summary, category/supplier/monthly breakdowns,
   failure-cause shares → `reports/metrics.json`.
3. `src/charts.py` — matplotlib figures in `reports/figures/`.
4. `src/build_dashboard.py` — static `index.html` dashboard generated from
   `metrics.json` (GitHub Pages-ready, no server needed).
5. `tests/test_otif.py` — pytest: flag logic (same-day = on time, both
   conditions required), rate reconciliation, generator determinism.

## Run it

```bash
pip install -r requirements.txt
python src/generate_data.py
PYTHONPATH=src python src/otif.py
PYTHONPATH=src python src/charts.py
python src/build_dashboard.py   # writes index.html
pytest -q
```

## Limitations

- Synthetic data with assumed probabilities; real OTIF programmes need
  promised-date governance (re-promising hides lateness) and goods-receipt
  timestamps, not just delivery dates.
- One delay cause per failed order; real failures are multi-causal.
- No line-stop cost model — "value in failed orders" is order value, not
  downstream production impact.

## Roadmap

- SQL version of the KPI queries (DuckDB) alongside the pandas logic
- Supplier scorecard with rolling 90-day OTIF and alert thresholds
- What-if buffer simulation for Fasteners
