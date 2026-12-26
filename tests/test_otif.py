import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pandas as pd
from otif import add_flags, summarise
from generate_data import generate


def sample():
    return pd.DataFrame({
        "order_id": ["A", "B", "C", "D"],
        "category": ["Avionics"] * 4, "supplier": ["Supplier A"] * 4,
        "promised_date": ["2024-01-10"] * 4,
        "delivered_date": ["2024-01-10", "2024-01-11", "2024-01-09", "2024-01-12"],
        "qty_ordered": [10, 10, 10, 10], "qty_delivered": [10, 10, 8, 5],
        "delay_cause": ["None", "Weather", "Supplier production", "Customs"],
        "order_value_eur": [100.0, 100.0, 100.0, 100.0],
    })


def test_flags():
    df = add_flags(sample())
    assert df["on_time"].tolist() == [True, False, True, False]   # same-day = on time
    assert df["in_full"].tolist() == [True, True, False, False]
    assert df["otif"].tolist() == [True, False, False, False]     # both required


def test_rates_reconcile():
    m = summarise(sample())
    assert m["orders"] == 4 and m["otif_pct"] == 25.0
    assert m["on_time_pct"] == 50.0 and m["in_full_pct"] == 50.0
    assert m["failed_orders"] == 3 and m["late_orders"] == 2 and m["partial_orders"] == 2
    assert m["value_at_risk_eur"] == 300.0


def test_generated_data_is_deterministic_and_sane():
    a, b = generate(n=500), generate(n=500)
    pd.testing.assert_frame_equal(a, b)
    assert set(a["category"]) == {"Avionics", "Airframe", "Propulsion", "Fasteners"}
    assert (a["qty_delivered"] <= a["qty_ordered"]).all()
    m = summarise(a)
    assert 0 < m["otif_pct"] < m["on_time_pct"] <= 100
    assert sum(c["orders"] for c in m["by_category"]) == 500
