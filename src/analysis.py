"""Supply Chain Delivery Reliability Monitor — DataCo analysis pipeline.

Honest scope: DataCo has scheduled vs actual shipping days and Delivery
Status, but no quantity-delivered field, so true OTIF (on-time AND in-full)
cannot be computed. This measures on-time delivery reliability only.
"""
import json, sqlite3
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "DataCoSupplyChainDataset.csv"
RENAME = {
    "Days for shipping (real)": "actual_days",
    "Days for shipment (scheduled)": "scheduled_days",
    "Delivery Status": "delivery_status",
    "Late_delivery_risk": "late_risk",
    "Category Name": "category",
    "Customer Segment": "segment",
    "Market": "market",
    "order date (DateOrders)": "order_date",
    "Order Id": "order_id",
    "Order Item Id": "order_item_id",
    "Order Item Quantity": "quantity",
    "Sales": "sales",
    "Order Profit Per Order": "profit",
    "Order Region": "region",
    "Order Status": "order_status",
    "Product Name": "product",
    "Shipping Mode": "shipping_mode",
}
KEEP = list(RENAME.values())

def load(path=RAW):
    df = pd.read_csv(path, encoding="latin1", low_memory=False)
    raw_rows, raw_cols = df.shape
    df = df.rename(columns=RENAME)[KEEP].copy()
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["delay_days"] = df["actual_days"] - df["scheduled_days"]
    df["is_canceled"] = df["delivery_status"].eq("Shipping canceled")
    df["is_late"] = df["delivery_status"].eq("Late delivery")
    # Cross-check status against day arithmetic (data-quality check)
    df["late_by_days"] = df["delay_days"] > 0
    return df, raw_rows, raw_cols

def rate_table(df, col):
    g = df.groupby(col).agg(lines=("order_item_id","size"), late=("is_late","sum"),
        sales=("sales","sum"), late_sales=("sales", lambda s: s[df.loc[s.index,"is_late"]].sum()),
        avg_actual=("actual_days","mean"), avg_scheduled=("scheduled_days","mean"),
        avg_delay=("delay_days","mean"))
    g["late_rate_pct"] = (100*g["late"]/g["lines"]).round(2)
    return g.reset_index().round(2)

def main():
    df, raw_rows, raw_cols = load()
    active = df[~df["is_canceled"]].copy()  # reliability denominator
    late = active[active["is_late"]]
    # Promise realignment: promise = median actual per mode (rounded up)
    promise = active.groupby("shipping_mode")["actual_days"].median().apply(np.ceil).astype(int)
    active["realigned_scheduled"] = active["shipping_mode"].map(promise)
    realigned_late = active["actual_days"] > active["realigned_scheduled"]
    # p90 promise variant
    p90 = active.groupby("shipping_mode")["actual_days"].quantile(0.9).apply(np.ceil).astype(int)
    p90_late = active["actual_days"] > active["shipping_mode"].map(p90)

    by_mode = rate_table(active, "shipping_mode").sort_values("late_rate_pct", ascending=False)
    by_market = rate_table(active, "market").sort_values("late_rate_pct", ascending=False)
    by_cat = rate_table(active, "category").sort_values("late_rate_pct", ascending=False)
    monthly = (active.assign(month=active["order_date"].dt.to_period("M").astype(str))
               .groupby("month").agg(lines=("order_item_id","size"), late=("is_late","sum")).reset_index())
    monthly["late_rate_pct"] = (100*monthly["late"]/monthly["lines"]).round(2)
    delay_dist = late["delay_days"].value_counts().sort_index()
    mismatch = int((active["is_late"] != active["late_by_days"]).sum())

    metrics = {
        "dataset": {"rows": int(raw_rows), "columns": int(raw_cols),
                    "orders": int(df["order_id"].nunique()),
                    "date_min": str(df["order_date"].min().date()),
                    "date_max": str(df["order_date"].max().date()),
                    "canceled_lines": int(df["is_canceled"].sum()),
                    "active_lines": int(len(active)),
                    "status_vs_days_mismatches_active": mismatch},
        "headline": {
            "late_lines": int(len(late)),
            "late_rate_active_pct": round(100*len(late)/len(active), 2),
            "late_rate_all_pct": round(100*df["is_late"].mean(), 2),
            "on_time_or_early_active_pct": round(100*(1-len(late)/len(active)), 2),
            "avg_actual_days": round(active["actual_days"].mean(), 2),
            "avg_scheduled_days": round(active["scheduled_days"].mean(), 2),
            "avg_delay_days_all_active": round(active["delay_days"].mean(), 2),
            "median_delay_late": float(late["delay_days"].median()),
            "p90_delay_late": float(late["delay_days"].quantile(0.9)),
            "sales_total_active": round(active["sales"].sum(), 2),
            "sales_in_late_lines": round(late["sales"].sum(), 2),
            "sales_in_late_pct": round(100*late["sales"].sum()/active["sales"].sum(), 2),
        },
        "by_shipping_mode": by_mode.to_dict("records"),
        "by_market": by_market.to_dict("records"),
        "by_category_top10": by_cat.head(10).to_dict("records"),
        "delay_distribution_late": {str(int(k)): int(v) for k, v in delay_dist.items()},
        "promise_realignment": {
            "median_promise_by_mode": {k: int(v) for k, v in promise.items()},
            "late_rate_after_median_promise_pct": round(100*realigned_late.mean(), 2),
            "p90_promise_by_mode": {k: int(v) for k, v in p90.items()},
            "late_rate_after_p90_promise_pct": round(100*p90_late.mean(), 2),
        },
        "monthly": monthly.to_dict("records"),
    }
    (ROOT/"reports").mkdir(parents=True, exist_ok=True)
    (ROOT/"reports"/"metrics.json").write_text(json.dumps(metrics, indent=2))
    by_mode.to_csv(ROOT/"reports"/"by_shipping_mode.csv", index=False)
    by_market.to_csv(ROOT/"reports"/"by_market.csv", index=False)
    by_cat.to_csv(ROOT/"reports"/"by_category.csv", index=False)
    monthly.to_csv(ROOT/"reports"/"monthly_late_rate.csv", index=False)

    # --- SQL layer (SQLite): load cleaned subset, run sql/queries.sql ---
    db = ROOT/"reports"/"dataco.db"
    if db.exists(): db.unlink()
    con = sqlite3.connect(db)
    active.assign(order_date=active["order_date"].astype(str)).to_sql("order_lines", con, index=False)
    sql_text = (ROOT/"sql"/"queries.sql").read_text()
    results = {}
    for chunk in sql_text.split("-- @name:")[1:]:
        name, query = chunk.strip().split("\n", 1)
        res = pd.read_sql_query(query.strip().rstrip(";"), con)
        res.to_csv(ROOT/"reports"/f"sql_{name.strip()}.csv", index=False)
        results[name.strip()] = len(res)
    con.close(); db.unlink()  # reproducible from CSV; don't ship 90MB db
    metrics["sql_queries_run"] = results
    (ROOT/"reports"/"metrics.json").write_text(json.dumps(metrics, indent=2))

    # --- Charts ---
    plt.rcParams.update({"figure.facecolor":"#0f172a","axes.facecolor":"#0f172a",
        "text.color":"#e2e8f0","axes.labelcolor":"#e2e8f0","xtick.color":"#cbd5e1",
        "ytick.color":"#cbd5e1","axes.edgecolor":"#334155"})
    fig, ax = plt.subplots(figsize=(8,4.5))
    ax.bar(by_mode["shipping_mode"], by_mode["late_rate_pct"], color="#38bdf8")
    ax.set_ylabel("Late lines (%)"); ax.set_title("Late rate by shipping mode (canceled excluded)")
    for i,v in enumerate(by_mode["late_rate_pct"]): ax.text(i, v+1, f"{v:.1f}%", ha="center")
    fig.tight_layout(); fig.savefig(ROOT/"reports"/"figures"/"late_by_mode.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8,4.5))
    ax.plot(monthly["month"], monthly["late_rate_pct"], color="#f59e0b", marker="o", ms=3)
    ax.set_ylabel("Late lines (%)"); ax.set_title("Monthly late rate")
    plt.setp(ax.get_xticklabels(), rotation=60, ha="right", fontsize=7)
    fig.tight_layout(); fig.savefig(ROOT/"reports"/"figures"/"monthly_late_rate.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8,4.5))
    ax.bar([str(int(k)) for k in delay_dist.index], delay_dist.values, color="#a78bfa")
    ax.set_xlabel("Delay (actual − scheduled days)"); ax.set_ylabel("Late lines")
    ax.set_title("How late are late lines?")
    fig.tight_layout(); fig.savefig(ROOT/"reports"/"figures"/"delay_distribution.png", dpi=150); plt.close(fig)

    print(json.dumps(metrics["headline"], indent=2))
    print("promise:", metrics["promise_realignment"])
    print("sql:", results)
    return metrics

if __name__ == "__main__":
    main()
