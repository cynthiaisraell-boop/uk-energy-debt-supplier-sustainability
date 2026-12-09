"""Map each Ofgem price cap period onto calendar quarters.

Reads the historical level tables in Ofgem's default tariff cap workbook and writes
two files to data/interim/:

  cap_periods.csv   one row per cap period, with the allowance components of the
                    typical dual-fuel bill (Other Payment Method, i.e. direct debit,
                    GBP per customer per year, average across GB regions)
  cap_quarters.csv  one row per calendar quarter, 2018Q4 to 2026Q4, showing which
                    cap period applies and the values that go into the dataset

Cap periods were six months long until September 2022 and three months long after
that. Every period starts on the first day of a quarter, so each calendar quarter
falls inside exactly one cap period. The script checks this and stops if it fails.

Debt allowance (debt_allowance_gbp): GBP per dual-fuel direct debit customer per year,
on one definition throughout (bad debt + debt administration + working capital).
  2025Q3 on        published: the DRC line of the cap workbook
  2022Q2-2025Q2    published: Ofgem (2026e) Table 2.4, Total DD (includes the 2024-25 float)
  2019Q1-2022Q1    estimated: debt costs were spread over other allowances that mostly
                   scale with the cap, so the cap-8-to-10b values of Table 2.4 are
                   regressed on the cap level and extended back (basis = "estimated")
COVID-19 debt top-ups (2021Q2-2022Q1 and 2023Q2-2024Q1) are then added.
The transcribed figures and their sources are in data/manual/ofgem_debt_allowances.csv.
Limits: the estimated quarters have lower cap levels than the fitted ones, so they are an
extrapolation; Table 2.4 uses 2,700/11,500 kWh while the workbook's typical bill may not;
and standard credit customers have a larger allowance than direct debit customers.
"""
import math

import numpy as np
import openpyxl
import pandas as pd

from common import RAW, ROOT

OUT = ROOT / "data" / "interim"
WORKBOOK = RAW / "ofgem_price_cap" / "Default-tariff-cap-level-v1.31.xlsx"
SHEET = "1b Historical level tables"
PAYMENT_SECTION = "Other Payment Method"   # the direct debit tables
BLOCK_TITLE = "Dual fuel (implied)"        # electricity single-rate plus gas
FIRST_QUARTER, LAST_QUARTER = "2018Q4", "2026Q4"

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

MANUAL = ROOT / "data" / "manual" / "ofgem_debt_allowances.csv"
FIT_LAST = pd.Period("2023Q3")              # Ofgem changed its working capital method in October 2023
CAP_START = pd.Period("2019Q1")             # the cap took effect on 1 January 2019
SEPARATE_DRC_START = pd.Period("2025Q3")    # first period with a DRC line


def month_period(text):
    """'Sept 2023' -> Period('2023-09', 'M')."""
    name, year = text.split()
    return pd.Period(year=int(year), month=MONTHS[name[:3].lower()], freq="M")


def parse_label(label):
    """'Oct 2018 - Mar 2019' -> (Period 2018-10, Period 2019-03)."""
    start, end = (part.strip() for part in label.split("-"))
    return month_period(start), month_period(end)


def number(value):
    """Ofgem writes '-' for components that do not apply in a period."""
    return float(value) if isinstance(value, (int, float)) else math.nan


def read_dual_fuel_table():
    """Return the typical-consumption dual-fuel table as a DataFrame (one row per period)."""
    rows = list(openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)[SHEET].iter_rows(values_only=True))

    section = next(i for i, r in enumerate(rows) if r[1] == PAYMENT_SECTION)
    col = next(j for j, v in enumerate(rows[section + 2]) if v == BLOCK_TITLE)
    header = next(i for i in range(section, len(rows)) if rows[i][col] == "Typical consumption")

    # Period columns run until the next block's title. The sheet has blank
    # columns in places, so keep each period's column position.
    period_cols = []
    for j in range(col + 1, len(rows[header])):
        v = rows[header][j]
        if v == "Typical consumption":
            break
        if isinstance(v, str) and " - " in v:
            period_cols.append(j)
    periods = [rows[header][j] for j in period_cols]

    components = {}
    for r in rows[header + 1:]:
        label = r[col]
        if label is None:
            continue
        components[str(label).strip()] = [number(r[j]) for j in period_cols]
        if str(label).strip() == "Total inc VAT":
            break

    table = pd.DataFrame(components, index=periods)
    table.index.name = "cap_period"
    starts_ends = [parse_label(p) for p in periods]
    table.insert(0, "start_month", [s for s, _ in starts_ends])
    table.insert(1, "end_month", [e for _, e in starts_ends])
    return table


def check_periods(table):
    """Each period starts on a quarter boundary, ends on one, and follows the last without a gap."""
    for label, row in table.iterrows():
        assert row.start_month.month in (1, 4, 7, 10), f"{label} does not start a quarter"
        assert row.end_month.month in (3, 6, 9, 12), f"{label} does not end a quarter"
    for prev_end, next_start in zip(table.end_month.iloc[:-1], table.start_month.iloc[1:]):
        assert next_start == prev_end + 1, f"gap or overlap between {prev_end} and {next_start}"


def add_debt_allowance(quarters):
    """Add the debt allowance in pounds, its basis, and the COVID-19 part of it."""
    q = quarters.copy()
    period = q["quarter"].map(lambda x: pd.Period(x, freq="Q"))
    manual = pd.read_csv(MANUAL)
    table = manual[manual["item"] == "total"].set_index("quarter")["gbp_per_dual_fuel_customer"]
    covid = manual[manual["item"] == "covid"].set_index("quarter")["gbp_per_dual_fuel_customer"]

    base = q["quarter"].map(table)
    cap = q["cap_dual_fuel_excl_vat_gbp"]
    fit = base.notna() & (period <= FIT_LAST)
    slope, intercept = np.polyfit(cap[fit], base[fit], 1)
    error = base[fit] - (intercept + slope * cap[fit])
    print(f"allowance fit: {intercept:.2f} + {slope:.5f} x cap, {fit.sum()} quarters, "
          f"largest error GBP {error.abs().max():.2f}")

    estimated = (period >= CAP_START) & (period < pd.Period("2022Q2"))
    published_drc = period >= SEPARATE_DRC_START
    base = base.where(~estimated, intercept + slope * cap).where(~published_drc, q["drc_gbp"])
    q["covid_debt_topup_gbp"] = q["quarter"].map(covid).fillna(0.0)
    q["debt_allowance_gbp"] = base + q["covid_debt_topup_gbp"]
    q["debt_allowance_basis"] = np.select(
        [period < CAP_START, estimated, published_drc], ["no_cap", "estimated", "published_drc"], "published_table")
    return q


def map_to_quarters(table):
    rows = []
    for q in pd.period_range(FIRST_QUARTER, LAST_QUARTER, freq="Q"):
        first_month = q.asfreq("M", how="start")
        match = table[(table.start_month <= first_month) & (table.end_month >= q.asfreq("M", how="end"))]
        assert len(match) == 1, f"{q} matches {len(match)} cap periods"
        p = match.iloc[0]
        rows.append({
            "quarter": str(q),
            "cap_period": match.index[0],
            "cap_in_force": int(q >= CAP_START),
            "cap_dual_fuel_gbp": round(p["Total inc VAT"], 2),
            "cap_dual_fuel_excl_vat_gbp": round(p["Total_GB average"], 2),
            "oc_gbp": p.get("OC", math.nan),
            "aa_gbp": p.get("AA", math.nan),
            "co_gbp": p.get("CO", math.nan),
            "drc_gbp": p.get("DRC", math.nan),
        })
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    table = read_dual_fuel_table()
    check_periods(table)

    periods_out = table.copy()
    periods_out["start_month"] = periods_out["start_month"].astype(str)
    periods_out["end_month"] = periods_out["end_month"].astype(str)
    periods_out.round(4).to_csv(OUT / "cap_periods.csv")

    quarters = add_debt_allowance(map_to_quarters(table))
    quarters.round(4).to_csv(OUT / "cap_quarters.csv", index=False)

    print(f"{len(table)} cap periods, {len(quarters)} quarters mapped ({FIRST_QUARTER} to {LAST_QUARTER})")
    print(quarters[["quarter", "cap_period", "cap_dual_fuel_gbp", "drc_gbp",
                    "covid_debt_topup_gbp", "debt_allowance_gbp", "debt_allowance_basis"]].to_string(index=False))


if __name__ == "__main__":
    main()
