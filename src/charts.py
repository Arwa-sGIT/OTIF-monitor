import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from otif import add_flags, summarise

DARK, ACCENT, RED = "#0b1220", "#38bdf8", "#f87171"
plt.rcParams.update({"figure.facecolor": DARK, "axes.facecolor": DARK, "text.color": "white",
                     "axes.labelcolor": "white", "xtick.color": "white", "ytick.color": "white",
                     "axes.edgecolor": "#334155", "font.size": 10})


def main():
    df = add_flags(pd.read_csv("data/orders.csv"))
    m = summarise(df)

    cat = pd.DataFrame(m["by_category"]).sort_values("otif_pct")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh(cat["category"], cat["otif_pct"], color=ACCENT)
    ax.set_xlabel("OTIF %"); ax.set_title("OTIF by category (synthetic data)")
    for i, v in enumerate(cat["otif_pct"]): ax.text(v + 1, i, f"{v:.1f}%", va="center")
    ax.set_xlim(0, 100); fig.tight_layout(); fig.savefig("reports/figures/otif_by_category.png", dpi=160); plt.close(fig)

    mon = pd.DataFrame(m["monthly"])
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(mon["month"], mon["otif_pct"], color=ACCENT, marker="o", ms=3)
    ax.axhline(m["otif_pct"], color=RED, ls="--", label=f"Overall {m['otif_pct']:.1f}%")
    ax.set_ylabel("OTIF %"); ax.set_title("Monthly OTIF trend"); ax.legend(facecolor=DARK)
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right"); fig.tight_layout()
    fig.savefig("reports/figures/otif_monthly_trend.png", dpi=160); plt.close(fig)

    causes = pd.Series(m["delay_causes_pct_of_failures"]).sort_values()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh(causes.index, causes.values, color=RED)
    ax.set_xlabel("% of failed orders"); ax.set_title("Delay / shortfall causes (Pareto input)")
    fig.tight_layout(); fig.savefig("reports/figures/delay_causes.png", dpi=160); plt.close(fig)
    print("Wrote 3 figures to reports/figures/")


if __name__ == "__main__":
    main()
