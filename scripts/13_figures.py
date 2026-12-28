"""Figures for Chapter 4 and the poster.

  results/figures/fig4_1_market_series.png     bad debt charge (top) and debt stock (bottom)
  results/figures/fig4_2_british_gas_index.png Centrica credit losses vs market charge, 2019 = 100

Poster versions go to results/figures/poster/ as PDF and SVG (vector, text converted to
outlines) and PNG at 300 dpi. They are drawn at true print size: 305 mm (12 in) wide, with
text of 24 pt or more and thicker lines, so they can be placed on an A0 poster at 100%
without scaling. Scaling them up further keeps them sharp, because they are vector files.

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
POSTER = OUT / "poster"
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#222222", "#666666", "#e5e5e5"

BASE = {
    "font.family": "Arial", "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
    "pdf.fonttype": 42, "svg.fonttype": "path",
}

# Sizes for each medium. The dissertation values are the ones used for the submitted figures.
DISSERTATION = dict(width=6.3, h_market=5.2, h_bg=3.0, font=9, title=9.5, legend=8.5, note=8,
                    lw=2, ms_market=3.5, ms_bg=4, grid=0.6, axis=0.8, tick=3.5, legend_below=False)
POSTER_SIZE = dict(width=12, h_market=10.5, h_bg=6.2, font=26, title=28, legend=24, note=24,
                   lw=5, ms_market=9, ms_bg=11, grid=1.4, axis=2, tick=8, legend_below=True)


def style(s):
    return {**BASE, "font.size": s["font"], "grid.linewidth": s["grid"], "axes.linewidth": s["axis"],
            "xtick.major.width": s["axis"], "ytick.major.width": s["axis"],
            "xtick.major.size": s["tick"], "ytick.major.size": s["tick"]}


def legend(ax, s, loc="upper left"):
    ax.legend(loc=loc, frameon=False, fontsize=s["legend"], handlelength=3, labelcolor=INK)


def fig_market(s):
    d = pd.read_csv(ROOT / "data" / "processed" / "quarterly_dataset.csv")
    x = range(len(d))
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(s["width"], s["h_market"]), sharex=True,
                                 gridspec_kw={"hspace": 0.25})
    a1.plot(x, d["bdc_gbp_m"], color=BLUE, lw=s["lw"], marker="o", ms=s["ms_market"])
    a1.set_ylabel("£m per quarter")
    a1.set_title("A. Industry bad debt charge", loc="left", fontsize=s["title"], color=INK, fontweight="bold")
    a1.set_ylim(0, None)
    a2.plot(x, d["debt_total_gbp_bn"], color=BLUE, lw=s["lw"], label="Total debt and arrears (solid)")
    a2.plot(x, d["arrears_gbp_bn"], color=ORANGE, lw=s["lw"], ls="--", label="Arrears only (dashed)")
    legend(a2, s)
    a2.set_ylabel("£bn, end of quarter")
    a2.set_title("B. Domestic debt and arrears (over 91 days)", loc="left", fontsize=s["title"], color=INK,
                 fontweight="bold")
    a2.set_ylim(0, None)
    ticks = [i for i, q in enumerate(d["quarter"]) if q.endswith("Q1")]
    a2.set_xticks(ticks, [d["quarter"][i][:4] for i in ticks])
    for ax in (a1, a2):
        ax.axvspan(d.index[d["quarter"] == "2022Q4"][0] - 0.5, d.index[d["quarter"] == "2023Q2"][0] + 0.5,
                   color="#f2f2f2", zorder=0)
    a1.text(d.index[d["quarter"] == "2022Q4"][0] - 0.3, a1.get_ylim()[1] * 0.97, "EPG", color=MUTED,
            fontsize=s["note"], va="top")
    a2.set_xlim(-0.5, len(d) - 0.5)
    return fig


def fig_british_gas(s):
    b = pd.read_csv(ROOT / "data" / "processed" / "british_gas_case.csv", index_col="period")
    b = b.drop(index="H1 2026")
    x = [int(p) for p in b.index]
    fig, ax = plt.subplots(figsize=(s["width"], s["h_bg"]))
    ax.plot(x, b["centrica_losses_index"], color=BLUE, lw=s["lw"], marker="o", ms=s["ms_bg"],
            label="Centrica credit losses, downstream energy (solid, circles)")
    ax.plot(x, b["market_bdc_index"], color=ORANGE, lw=s["lw"], ls="--", marker="s", ms=s["ms_bg"],
            label="Market bad debt charge, Ofgem (dashed, squares)")
    if s["legend_below"]:
        # At poster text size the legend would cover the 2023 peak, so it goes under the chart.
        ax.legend(loc="upper left", bbox_to_anchor=(0, -0.16), frameon=False, fontsize=s["legend"],
                  handlelength=3, labelcolor=INK)
    else:
        legend(ax, s)
    ax.set_ylabel("Index, 2019 = 100")
    ax.set_ylim(0, 650)
    ax.set_xlim(x[0] - 0.3, x[-1] + 0.3)
    ax.set_xticks(x)
    return fig


FIGURES = {"fig4_1_market_series": fig_market, "fig4_2_british_gas_index": fig_british_gas}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    POSTER.mkdir(exist_ok=True)
    for name, draw in FIGURES.items():
        with plt.rc_context(style(DISSERTATION)):
            fig = draw(DISSERTATION)
            fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight")
            plt.close(fig)
        with plt.rc_context(style(POSTER_SIZE)):
            fig = draw(POSTER_SIZE)
            for ext in ("pdf", "svg"):
                fig.savefig(POSTER / f"{name}.{ext}", bbox_inches="tight")
            fig.savefig(POSTER / f"{name}.png", dpi=300, bbox_inches="tight")
            plt.close(fig)
    print("figures written to", OUT, "and", POSTER)


if __name__ == "__main__":
    main()
