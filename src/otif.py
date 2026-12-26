"""OTIF (On Time In Full) calculation.

Definitions (order level):
  on_time = delivered_date <= promised_date
  in_full = qty_delivered >= qty_ordered
  otif    = on_time AND in_full
Rates are order-count shares. Value-weighted OTIF is reported separately.
"""
import json
import pandas as pd


def add_flags(df):
    df = df.copy()
    df["promised_date"] = pd.to_datetime(df["promised_date"])
    df["delivered_date"] = pd.to_datetime(df["delivered_date"])
    df["on_time"] = df["delivered_date"] <= df["promised_date"]
    df["in_full"] = df["qty_delivered"] >= df["qty_ordered"]
    df["otif"] = df["on_time"] & df["in_full"]
    df["delay_days"] = (df["delivered_date"] - df["promised_date"]).dt.days
    df["shortfall_qty"] = (df["qty_ordered"] - df["qty_delivered"]).clip(lower=0)
    return df


def _rate(s):
    return round(float(s.mean()) * 100, 2) if len(s) else 0.0


def summarise(df):
    df = add_flags(df)
    failed = df[~df["otif"]]
    late = df[~df["on_time"]]
    by_cat = df.groupby("category").agg(
        orders=("order_id", "count"), otif_pct=("otif", _rate),
        on_time_pct=("on_time", _rate), in_full_pct=("in_full", _rate)).reset_index()
    by_sup = df.groupby("supplier").agg(
        orders=("order_id", "count"), otif_pct=("otif", _rate)).reset_index().sort_values("otif_pct")
    causes = (failed[failed["delay_cause"] != "None"]["delay_cause"]
              .value_counts(normalize=True).mul(100).round(2))
    monthly = df.set_index("promised_date").resample("ME").agg(
        orders=("order_id", "count"), otif_pct=("otif", _rate)).reset_index()
    monthly["month"] = monthly["promised_date"].dt.strftime("%Y-%m")
    return {
        "orders": int(len(df)),
        "otif_pct": _rate(df["otif"]),
        "on_time_pct": _rate(df["on_time"]),
        "in_full_pct": _rate(df["in_full"]),
        "late_orders": int((~df["on_time"]).sum()),
        "partial_orders": int((~df["in_full"]).sum()),
        "failed_orders": int((~df["otif"]).sum()),
        "median_delay_days_late": float(late["delay_days"].median()) if len(late) else 0.0,
        "value_weighted_otif_pct": round(float(df.loc[df["otif"], "order_value_eur"].sum()
                                               / df["order_value_eur"].sum()) * 100, 2),
        "value_at_risk_eur": round(float(failed["order_value_eur"].sum()), 2),
        "by_category": by_cat.to_dict("records"),
        "by_supplier": by_sup.to_dict("records"),
        "delay_causes_pct_of_failures": causes.to_dict(),
        "monthly": monthly[["month", "orders", "otif_pct"]].to_dict("records"),
    }


if __name__ == "__main__":
    metrics = summarise(pd.read_csv("data/orders.csv"))
    with open("reports/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    print(json.dumps({k: v for k, v in metrics.items()
                      if k not in ("by_category", "by_supplier", "monthly")}, indent=2))
