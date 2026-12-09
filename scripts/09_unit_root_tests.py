"""ADF and KPSS unit root tests on every continuous variable, in levels and first differences.

Reads data/processed/quarterly_dataset.csv (script 08) and writes:

  results/tables/unit_root_tests.csv   every test statistic and p-value
  results/tables/unit_root_summary.md  one line per variable with the conclusion

The two tests have opposite null hypotheses, so they are read together:
  ADF   H0: the series has a unit root (non-stationary)
  KPSS  H0: the series is stationary

Rule at the 5% level, applied to each form of a series:
  stationary       ADF rejects and KPSS does not reject
  non-stationary   ADF does not reject and KPSS rejects
  inconclusive     the two tests disagree

Order of integration:
  I(0)       levels are stationary
  I(1)       levels are not stationary and first differences are stationary
  unclear    anything else (report it and judge it in the text)

Choices, stated so they can be defended:
  - ADF lag length chosen by AIC with at most 4 lags (one year of quarters);
    with 31 observations a longer search leaves too few degrees of freedom.
  - Levels are tested with a constant ("c") as the main test and with a constant
    and trend ("ct") as a check, because debt has a clear upward trend.
  - The bad debt charge is seasonal. It is also tested after removing quarter
    means (bdc_gbp_m_sa), because seasonality can distort both tests.
  - Dummy variables (cap_in_force, epg_binding) are not tested: unit root tests
    do not apply to 0/1 indicators. drc_gbp has only four observations in the
    sample and is not tested either.
  - With n = 30 or 31 both tests have low power. Treat borderline results with care.

Two extra checks, because the first run showed the debt series still non-stationary
after one difference:
  - Second differences are tested, to see whether a series behaves as I(2).
  - Zivot-Andrews test (H0: unit root; alternative: stationary with one break in
    the intercept at an unknown date). It is run with 1 and 2 lags and both
    p-values are reported, because with 31 observations the result can depend on the
    lag length. A break is only accepted if the lag lengths agree.

KPSS uses 4 lags. The automatic rule chose up to 29 lags on 30 observations, which
makes the statistic meaningless.

debt_change_gbp_m is the regressor in the model, so its own order is tested. If the
debt stock is I(2), its change is I(1).
"""
import warnings

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.stattools import adfuller, kpss, zivot_andrews

# adfuller's return type changes in a later statsmodels release; this script only
# reads the first four values, which work either way.
warnings.filterwarnings("ignore", message="adfuller currently returns", category=FutureWarning)

from common import ROOT

DATA = ROOT / "data" / "processed" / "quarterly_dataset.csv"
OUT = ROOT / "results" / "tables"
ALPHA = 0.05
MAX_LAG = 4
KPSS_LAGS = 4
ZA_LAGS = (1, 2)

VARIABLES = [
    "bdc_gbp_m", "bdc_gbp_m_sa", "debt_admin_gbp_m",
    "debt_total_gbp_bn", "arrears_gbp_bn", "arrangement_debt_gbp_bn",
    "debt_change_gbp_m", "arrears_change_gbp_m", "debt_allowance_gbp",
    "cap_dual_fuel_gbp", "cpi_annual_rate_pct", "unemployment_rate_pct", "gdp_qoq_growth_pct",
]


def adf(series, regression):
    stat, p, lags, nobs, *_ = adfuller(series, maxlag=MAX_LAG, regression=regression, autolag="AIC")
    return {"adf_stat": stat, "adf_p": p, "adf_lags": lags, "nobs": nobs}


def kpss_test(series, regression):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", InterpolationWarning)
        stat, p, lags, _ = kpss(series, regression=regression, nlags=KPSS_LAGS)
    # statsmodels only tabulates p between 0.01 and 0.10; outside that it returns the bound.
    bound = ""
    if any(issubclass(w.category, InterpolationWarning) for w in caught):
        bound = "<" if p <= 0.01 else ">"
    return {"kpss_stat": stat, "kpss_p": p, "kpss_p_bound": bound, "kpss_lags": lags}


def za_test(series):
    """Zivot-Andrews (break in the intercept) at each lag length in ZA_LAGS."""
    out = {}
    for lags in ZA_LAGS:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                _, p, _, _, idx = zivot_andrews(series.values, maxlag=lags, regression="c", autolag=None)
            out[f"za_p_lag{lags}"], out[f"za_break_lag{lags}"] = p, series.index[idx]
        except (ValueError, np.linalg.LinAlgError):
            out[f"za_p_lag{lags}"], out[f"za_break_lag{lags}"] = np.nan, ""
    return out


def verdict(adf_p, kpss_p):
    adf_rejects, kpss_rejects = adf_p < ALPHA, kpss_p < ALPHA
    if adf_rejects and not kpss_rejects:
        return "stationary"
    if not adf_rejects and kpss_rejects:
        return "non-stationary"
    return "inconclusive"


def run_tests(df):
    rows = []
    for var in VARIABLES:
        s = df[var].dropna()
        forms = [("level", "c", s), ("level", "ct", s),
                 ("first difference", "c", s.diff().dropna()),
                 ("second difference", "c", s.diff().diff().dropna())]
        for form, reg, x in forms:
            row = {"variable": var, "form": form, "deterministics": reg}
            row.update(adf(x, reg))
            row.update(kpss_test(x, reg))
            row["verdict"] = verdict(row["adf_p"], row["kpss_p"])
            if reg == "c" and form in ("level", "first difference"):
                row.update(za_test(x))
            rows.append(row)
    return pd.DataFrame(rows)


def order_of_integration(results):
    out = []
    for var, g in results.groupby("variable", sort=False):
        level_row = g[(g.form == "level") & (g.deterministics == "c")].iloc[0]
        level = level_row["verdict"]
        level_trend = g[(g.form == "level") & (g.deterministics == "ct")].iloc[0]["verdict"]
        diff = g[g.form == "first difference"].iloc[0]["verdict"]
        diff2 = g[g.form == "second difference"].iloc[0]["verdict"]
        if level == "stationary":
            order = "I(0)"
        elif diff == "stationary":
            order = "I(1)"
        elif diff2 == "stationary":
            order = "I(2) by ADF/KPSS"
        else:
            order = "unclear"
        za = ", ".join(f"{level_row[f'za_p_lag{k}']:.3f}" for k in ZA_LAGS)
        out.append({"variable": var, "level (c)": level, "level (c + trend)": level_trend,
                    "first difference": diff, "second difference": diff2,
                    "Zivot-Andrews p, level (1, 2 lags)": za, "order": order})
    return pd.DataFrame(out)


def to_markdown(table):
    lines = ["| " + " | ".join(table.columns) + " |", "|" + "---|" * len(table.columns)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in table.itertuples(index=False)]
    return "\n".join(lines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA, index_col="quarter")

    # Remove quarter-of-year means from the bad debt charge, keeping the overall mean.
    seasonal_mean = df.groupby("quarter_of_year")["bdc_gbp_m"].transform("mean")
    df["bdc_gbp_m_sa"] = df["bdc_gbp_m"] - seasonal_mean + df["bdc_gbp_m"].mean()

    results = run_tests(df)
    results.round(4).to_csv(OUT / "unit_root_tests.csv", index=False)

    summary = order_of_integration(results)
    text = [
        "# Unit root tests",
        "",
        f"Sample: {df.index[0]} to {df.index[-1]} ({len(df)} quarters). 5% level. "
        f"ADF lags by AIC, maximum {MAX_LAG}. KPSS lags {KPSS_LAGS}.",
        "",
        to_markdown(summary),
        "",
        "The raw bad debt charge (bdc_gbp_m) is distorted by seasonality; use bdc_gbp_m_sa.",
        "",
        "Full statistics: `unit_root_tests.csv`. A KPSS p-value marked `<` or `>` is the",
        "edge of the statsmodels table (0.01 or 0.10), not an exact value.",
    ]
    (OUT / "unit_root_summary.md").write_text("\n".join(text) + "\n", encoding="utf-8")

    with pd.option_context("display.width", 200):
        print(summary.to_string(index=False))
        print()
        print(results[["variable", "form", "deterministics", "adf_stat", "adf_p", "adf_lags",
                       "kpss_stat", "kpss_p", "kpss_p_bound", "verdict"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
