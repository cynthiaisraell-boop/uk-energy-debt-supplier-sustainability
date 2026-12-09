"""Build the quarterly analysis dataset, 2018Q4 to 2026Q2.

Joins the Ofgem debt series, the Ofgem bad debt charge, the cap mapping from
script 07 and the ONS controls on calendar quarters. Writes:

  data/processed/quarterly_dataset.csv     one row per quarter (31 rows)
  data/processed/variable_dictionary.csv   name, unit, source and definition of each column

Run 07_map_cap_periods.py first. The script stops if the sample is not the 31
quarters reported in sample_sizes.csv, or if a core series has a missing value.

Note on the debt measure. Ofgem's "Total Debt and Arrears" is the sum of two parts:
  arrears: customers who owe money and have no repayment arrangement
  debt:    customers repaying under an arrangement (including prepayment meters)
Ofgem's methodology note says the figure covers "customers repaying debt or arrears,
that had existed for more than 91 days". Both parts are kept so the model can use
the total or the arrears part alone.
"""
import pandas as pd

from common import RAW, ROOT

INTERIM = ROOT / "data" / "interim"
OUT = ROOT / "data" / "processed"
FIRST, LAST = pd.Period("2018Q4"), pd.Period("2026Q2")
EXPECTED_N = 31

# Energy Price Guarantee: from 1 October 2022 typical bills were held at GBP 2,500,
# below the Ofgem cap (GOV.UK, 2022). From 1 July 2023 the cap fell below the
# EPG level, so the EPG no longer set bills. Binding quarters: 2022Q4 to 2023Q2.
EPG_FIRST, EPG_LAST = pd.Period("2022Q4"), pd.Period("2023Q2")

MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
          "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}


def quarter_from_label(label):
    """'Q3 2018' -> Period('2018Q3')."""
    q, y = label.strip().split()
    return pd.Period(f"{y}{q}", freq="Q")


def quarter_from_range(label):
    """'Oct - Dec 2018' -> Period('2018Q4'), using the final month of the range."""
    end = label.split("-")[1].split()
    return pd.Period(year=int(end[1]), month=MONTHS[end[0]], freq="M").asfreq("Q")


def load_debt():
    df = pd.read_csv(RAW / "ofgem_debt_arrears" / "total_debt_and_arrears.csv")
    df.columns = ["quarter", "arrangement_debt_gbp_bn", "arrears_gbp_bn", "debt_total_gbp_bn"]
    df["quarter"] = df["quarter"].map(quarter_from_label)
    df = df.set_index("quarter")
    # The total should equal the two parts; Ofgem rounds, so allow 0.01bn.
    gap = (df.arrangement_debt_gbp_bn + df.arrears_gbp_bn - df.debt_total_gbp_bn).abs()
    assert (gap <= 0.011).all(), f"debt parts do not add up in {list(gap[gap > 0.011].index)}"
    # Changes are taken here, before the sample is cut, so 2018Q4 keeps its value.
    df["debt_change_gbp_m"] = df["debt_total_gbp_bn"].diff() * 1000
    df["arrears_change_gbp_m"] = df["arrears_gbp_bn"].diff() * 1000
    return df


def load_costs():
    path = next((RAW / "ofgem_debt_related_costs").glob("*.xlsx"))
    df = pd.read_excel(path, sheet_name="data", usecols=range(3))
    df.columns = ["quarter", "bdc_gbp_m", "debt_admin_gbp_m"]
    df = df.dropna(subset=["quarter"])
    df["quarter"] = df["quarter"].map(quarter_from_range)
    return df.set_index("quarter")


def load_ons(stem, name):
    """Read the quarterly rows ('2018 Q1') of an ONS time series CSV."""
    raw = pd.read_csv(RAW / "ons" / f"{stem}.csv", header=None, names=["label", "value"], dtype=str)
    q = raw[raw["label"].str.fullmatch(r"\d{4} Q[1-4]", na=False)].copy()
    q["quarter"] = q["label"].map(lambda s: pd.Period(s.replace(" ", ""), freq="Q"))
    return q.set_index("quarter")["value"].astype(float).rename(name)


def load_cap():
    path = INTERIM / "cap_quarters.csv"
    if not path.exists():
        raise SystemExit("Run scripts/07_map_cap_periods.py first.")
    cap = pd.read_csv(path)
    cap["quarter"] = cap["quarter"].map(lambda s: pd.Period(s, freq="Q"))
    keep = ["quarter", "cap_in_force", "cap_dual_fuel_gbp", "drc_gbp",
            "covid_debt_topup_gbp", "debt_allowance_gbp", "debt_allowance_basis"]
    return cap[keep].set_index("quarter")


DICTIONARY = [
    ("quarter", "calendar quarter", "", "Quarter the observation refers to."),
    ("bdc_gbp_m", "GBP m per quarter", "Ofgem energy debt-related costs data",
     "Bad debt charge: change in provisions plus debts newly written off (Ofgem definition). A flow. Suppliers with at least 100,000 default tariff accounts, all customers."),
    ("debt_admin_gbp_m", "GBP m per quarter", "Ofgem energy debt-related costs data",
     "Debt administration costs (legal, field visits, collection agencies and similar)."),
    ("debt_total_gbp_bn", "GBP bn, end of quarter", "Ofgem debt and arrears indicators",
     "Total debt and arrears: arrears_gbp_bn plus arrangement_debt_gbp_bn. A stock. Ofgem: customers repaying debt or arrears that had existed for more than 91 days."),
    ("arrears_gbp_bn", "GBP bn, end of quarter", "Ofgem debt and arrears indicators",
     "Arrears: customers who owe a debt but have no repayment arrangement in place."),
    ("debt_change_gbp_m", "GBP m per quarter", "Calculated",
     "Change in total debt and arrears on the previous quarter. From 2022Q1 Ofgem rounds the stock to GBP 10m, so changes carry a rounding error of up to GBP 10m."),
    ("arrears_change_gbp_m", "GBP m per quarter", "Calculated", "Change in arrears on the previous quarter."),
    ("arrangement_debt_gbp_bn", "GBP bn, end of quarter", "Ofgem debt and arrears indicators",
     "Debt being repaid under a formal arrangement, including prepayment meter customers repaying a debt."),
    ("cap_in_force", "0/1", "Domestic Gas and Electricity (Tariff Cap) Act 2018", "1 from 2019Q1, when the default tariff cap took effect."),
    ("cap_dual_fuel_gbp", "GBP per customer per year, incl. VAT", "Ofgem default tariff cap workbook, sheet 1b",
     "Indicative cap level, typical dual-fuel consumption, direct debit (Other Payment Method), GB average. 2018Q4 is Ofgem's notional pre-cap value."),
    ("drc_gbp", "GBP per customer per year, excl. VAT", "Ofgem default tariff cap workbook, sheet 1b",
     "Debt-related cost allowance, shown as its own line only from 2025Q3. Missing before that because debt costs sat inside the operating cost allowance."),
    ("covid_debt_topup_gbp", "GBP per dual-fuel customer per year", "Ofgem (2021a; 2021b; 2023c)",
     "COVID-19 debt float and true-up, included in debt_allowance_gbp."),
    ("debt_allowance_gbp", "GBP per dual-fuel direct debit customer per year", "Ofgem (2026d; 2026e); estimate",
     "Total debt-related allowance in the cap. Published from 2022Q2, estimated 2019Q1-2022Q1, missing in 2018Q4 (no cap)."),
    ("debt_allowance_basis", "category", "scripts/07_map_cap_periods.py",
     "no_cap, estimated, published_table or published_drc."),
    ("epg_binding", "0/1", "GOV.UK (2022); Ofgem cap levels",
     "1 in quarters when the Energy Price Guarantee set bills below the cap (2022Q4 to 2023Q2)."),
    ("cpi_annual_rate_pct", "%", "ONS series D7G7", "CPI annual inflation rate, quarterly value published by ONS."),
    ("unemployment_rate_pct", "%", "ONS series MGSX", "Unemployment rate, aged 16+, seasonally adjusted, quarterly value published by ONS."),
    ("gdp_qoq_growth_pct", "%", "ONS series IHYQ", "Real GDP growth on the previous quarter, chained volume, seasonally adjusted."),
    ("quarter_of_year", "1-4", "", "For quarter dummies. The bad debt charge is seasonal (Ofgem notes it moves with energy use)."),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    df = (load_costs()
          .join(load_debt(), how="inner")
          .join(load_cap(), how="left")
          .join(load_ons("cpi_annual_rate_d7g7", "cpi_annual_rate_pct"), how="left")
          .join(load_ons("unemployment_rate_mgsx", "unemployment_rate_pct"), how="left")
          .join(load_ons("gdp_qoq_growth_ihyq", "gdp_qoq_growth_pct"), how="left"))
    df = df.loc[FIRST:LAST].copy()
    df["epg_binding"] = [int(EPG_FIRST <= q <= EPG_LAST) for q in df.index]
    df["quarter_of_year"] = df.index.quarter

    columns = [name for name, *_ in DICTIONARY if name != "quarter"]
    df = df[columns]

    assert len(df) == EXPECTED_N, f"expected {EXPECTED_N} quarters, got {len(df)}"
    assert list(df.index) == list(pd.period_range(FIRST, LAST, freq="Q")), "quarters are not consecutive"
    # missing by design: drc_gbp before 2025Q3, debt_allowance_gbp before the cap began
    core = [c for c in columns if c not in ("drc_gbp", "debt_allowance_gbp")]
    missing = df[core].isna().sum()
    assert missing.sum() == 0, f"missing values:\n{missing[missing > 0]}"

    df.index = df.index.astype(str)
    df.index.name = "quarter"
    df.to_csv(OUT / "quarterly_dataset.csv", float_format="%.4f")
    pd.DataFrame(DICTIONARY, columns=["variable", "unit", "source", "definition"]).to_csv(
        OUT / "variable_dictionary.csv", index=False)

    print(f"quarterly_dataset.csv: {len(df)} quarters, {df.index[0]} to {df.index[-1]}, {df.shape[1]} variables")
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(df[["bdc_gbp_m", "debt_total_gbp_bn", "debt_change_gbp_m", "debt_allowance_gbp", "cap_dual_fuel_gbp",
                  "epg_binding", "cpi_annual_rate_pct", "unemployment_rate_pct", "gdp_qoq_growth_pct"]].round(2))


if __name__ == "__main__":
    main()
