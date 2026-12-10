"""Figures for Chapter 4.

  results/figures/fig4_1_market_series.png   bad debt charge (top) and debt stock (bottom)
  results/figures/fig4_2_british_gas_index.png Centrica credit losses vs market charge, 2019 = 100

Two measures with different units are drawn as two panels, never on twin axes.
Colours: blue #257de0 and orange #f47230 (validated for colour-vision deficiency).
The second series is also dashed, and each two-line panel has a legend showing
colour, dash and marker together, so the figures still read in greyscale.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common import ROOT

OUT = ROOT / "results" / "figures"
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#222222", "#666666", "#e5e5e5"

plt.rcParams.update({
    "font.family": "Arial", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
})


def legend(ax, loc="upper left"):
    ax.legend(loc=loc, frameon=False, fontsize=8.5, handlelength=3, labelcolor=INK)


def fig_market():
    d = pd.read_csv(ROOT / "data" / "processed" / "quarterly_dataset.csv")
    x = range(len(d))
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.3, 5.2), sharex=True, gridspec_kw={"hspace": 0.25})
    a1.plot(x, d["bdc_gbp_m"], color=BLUE, lw=2, marker="o", ms=3.5)
    a1.set_ylabel("£m per quarter")
    a1.set_title("A. Industry bad debt charge", loc="left", fontsize=9.5, color=INK, fontweight="bold")
    a1.set_ylim(0, None)
    a2.plot(x, d["debt_total_gbp_bn"], color=BLUE, lw=2, label="Total debt and arrears (solid)")
    a2.plot(x, d["arrears_gbp_bn"], color=ORANGE, lw=2, ls="--", label="Arrears only (dashed)")
    legend(a2)
    a2.set_ylabel("£bn, end of quarter")
    a2.set_title("B. Domestic debt and arrears (over 91 days)", loc="left", fontsize=9.5, color=INK,
                 fontweight="bold")
    a2.set_ylim(0, None)
    ticks = [i for i, q in enumerate(d["quarter"]) if q.endswith("Q1")]
    a2.set_xticks(ticks, [d["quarter"][i][:4] for i in ticks])
    for ax in (a1, a2):
        ax.axvspan(d.index[d["quarter"] == "2022Q4"][0] - 0.5, d.index[d["quarter"] == "2023Q2"][0] + 0.5,
                   color="#f2f2f2", zorder=0)
    a1.text(d.index[d["quarter"] == "2022Q4"][0] - 0.3, a1.get_ylim()[1] * 0.97, "EPG", color=MUTED,
            fontsize=8, va="top")
    a2.set_xlim(-0.5, len(d) - 0.5)
    fig.savefig(OUT / "fig4_1_market_series.png", dpi=200, bbox_inches="tight")


def fig_british_gas():
    b = pd.read_csv(ROOT / "data" / "processed" / "british_gas_case.csv", index_col="period")
    b = b.drop(index="H1 2026")
    x = [int(p) for p in b.index]
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    ax.plot(x, b["centrica_losses_index"], color=BLUE, lw=2, marker="o", ms=4,
            label="Centrica credit losses, downstream energy (solid, circles)")
    ax.plot(x, b["market_bdc_index"], color=ORANGE, lw=2, ls="--", marker="s", ms=4,
            label="Market bad debt charge, Ofgem (dashed, squares)")
    legend(ax)
    ax.set_ylabel("Index, 2019 = 100")
    ax.set_ylim(0, 650)
    ax.set_xlim(x[0] - 0.3, x[-1] + 0.3)
    ax.set_xticks(x)
    fig.savefig(OUT / "fig4_2_british_gas_index.png", dpi=200, bbox_inches="tight")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig_market()
    fig_british_gas()
    print("figures written to", OUT)


if __name__ == "__main__":
    main()
