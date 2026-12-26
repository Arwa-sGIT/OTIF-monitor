"""Seeded synthetic aerospace supply-chain orders.

Synthetic by design: no real company, supplier, or ERP data. Parameters are
chosen to create a realistic reliability problem (category/supplier effects,
seasonal weather delays, partial shipments), not to imitate a named firm.
"""
import numpy as np
import pandas as pd

SEED = 42
N_ORDERS = 2847
CATEGORIES = {
    # category: (share, late_prob, partial_prob, unit_value_eur)
    "Avionics":   (0.22, 0.14, 0.06, 2400),
    "Airframe":   (0.31, 0.24, 0.10, 1300),
    "Propulsion": (0.27, 0.33, 0.13, 3800),
    "Fasteners":  (0.20, 0.42, 0.21, 45),
}
SUPPLIERS = ["Supplier A", "Supplier B", "Supplier C", "Supplier D", "Supplier E", "Supplier F"]
SUPPLIER_LATE_BONUS = {"Supplier A": -0.06, "Supplier B": -0.02, "Supplier C": 0.0,
                       "Supplier D": 0.04, "Supplier E": 0.09, "Supplier F": 0.13}
DELAY_CAUSES = ["Weather", "Carrier capacity", "Supplier production", "Customs", "Quality rejection"]


def generate(n=N_ORDERS, seed=SEED):
    rng = np.random.default_rng(seed)
    cats = list(CATEGORIES)
    shares = np.array([CATEGORIES[c][0] for c in cats]); shares /= shares.sum()
    category = rng.choice(cats, size=n, p=shares)
    supplier = rng.choice(SUPPLIERS, size=n, p=[.22, .20, .18, .16, .13, .11])
    promised = pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 730, n), unit="D")

    late_p = np.array([CATEGORIES[c][1] for c in category]) + np.array([SUPPLIER_LATE_BONUS[s] for s in supplier])
    # winter weather bump
    late_p += np.where(promised.month.isin([12, 1, 2]), 0.05, 0.0)
    late = rng.random(n) < np.clip(late_p, 0.02, 0.85)
    delay_days = np.where(late, rng.integers(1, 29, n), -rng.integers(0, 4, n))
    delivered = promised + pd.to_timedelta(delay_days, unit="D")

    partial_p = np.array([CATEGORIES[c][2] for c in category])
    partial = rng.random(n) < partial_p
    qty_ordered = rng.integers(1, 41, n)
    shortfall = np.where(partial, np.maximum(1, (qty_ordered * rng.uniform(0.1, 0.6, n)).astype(int)), 0)
    qty_delivered = qty_ordered - shortfall

    cause = np.full(n, "None", dtype=object)
    failed = late | partial
    cause[failed] = rng.choice(DELAY_CAUSES, size=failed.sum(), p=[.27, .24, .29, .11, .09])
    unit_value = np.array([CATEGORIES[c][3] for c in category], dtype=float)
    order_value = qty_ordered * unit_value * rng.uniform(0.85, 1.15, n)

    return pd.DataFrame({
        "order_id": [f"ORD-{i:05d}" for i in range(1, n + 1)],
        "category": category, "supplier": supplier,
        "promised_date": promised.date, "delivered_date": delivered.date,
        "qty_ordered": qty_ordered, "qty_delivered": qty_delivered,
        "delay_cause": cause, "order_value_eur": np.round(order_value, 2),
    })


if __name__ == "__main__":
    df = generate()
    df.to_csv("data/orders.csv", index=False)
    print(f"Wrote data/orders.csv: {len(df)} orders (synthetic, seed={SEED})")
