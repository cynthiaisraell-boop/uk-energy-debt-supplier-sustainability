"""British Gas case (RQ2): extract Centrica's receivables-note figures and compare with the market.

Centrica's annual reports from 2020 onwards contain, in the financial instruments note,
the same two disclosures every year:

  - a "Billed trade receivables" table: gross billed receivables, provision and
    provision coverage (provision / gross), Group level, at 31 December;
  - a sentence giving credit losses on downstream energy receivables (British Gas
    Energy and Centrica Business Solutions; from 2025 the Retail segment) and their
    share of the related supply revenue.

Both are read from the PDF text with regular expressions, so every figure keeps its
report and page. The current-year figure is taken from each year's report. 2019 is
taken from the comparative column of the 2020 report, the first report that uses
this table (it excludes Direct Energy, which was sold in 2021). Comparatives in later
reports are kept as a check on restatements. The 2026 interim report gives June 2026.

The 2018 and 2019 reports do not contain these disclosures, so the case covers
2019-2025 plus the first half of 2026.

The receivables disclosures are Group-level (UK downstream energy), not British Gas
alone. British Gas Energy is the largest part: it held GBP 2,768m of the GBP 3,270m
Group billed receivables at end-2024 (2024 report, p. 213).

Market comparison: Ofgem's quarterly bad debt charge (script 08) summed by calendar
year, and the debt stock at the end of each year.

Writes data/processed/british_gas_case.csv and results/tables/british_gas_case.md.
"""
import re

import pandas as pd
from pypdf import PdfReader

from common import RAW, ROOT

PDFS = sorted((RAW / "centrica").glob("*.pdf"))
MARKET = ROOT / "data" / "processed" / "quarterly_dataset.csv"
OUT_DATA = ROOT / "data" / "processed" / "british_gas_case.csv"
OUT_MD = ROOT / "results" / "tables" / "british_gas_case.md"

NUM = r"([\d,]+)"
TABLE = re.compile(
    r"Billed trade receivables (?:31 December|30 June) (\d{4}) £m 31 December (\d{4}) £m(?: \(ii\))? "
    r"(?:Gross billed receivables|Trade receivables)(?: \(i\))? " + NUM + " " + NUM +
    r" Provision \(" + NUM + r"\) \(" + NUM + r"\)")
COVERAGE = re.compile(r"Provision coverage (\d+) (\d+)")
LOSSES = re.compile(
    r"Credit losses in respect of these assets amounted to £" + NUM + r" million \((\d{4}): £" + NUM +
    r" million\)\. This represents ([\d.]+)% \(\d{4}: ([\d.]+)%\) of total "
    r"(UK downstream energy supply|Retail) revenue")


def num(s):
    return float(s.replace(",", ""))


def scan(pdf):
    """Return the receivables table and credit-loss sentence found in one report."""
    reader = PdfReader(pdf)
    found = {}
    for i, page in enumerate(reader.pages):
        text = re.sub(r"\s+", " ", page.extract_text() or "")
        m = TABLE.search(text)
        if m and "table" not in found:
            cov = COVERAGE.search(text, m.end())
            found["table"] = {"page": i + 1, "year": int(m.group(1)), "prior_year": int(m.group(2)),
                              "gross": num(m.group(3)), "gross_prior": num(m.group(4)),
                              "provision": num(m.group(5)), "provision_prior": num(m.group(6)),
                              "coverage": float(cov.group(1)), "coverage_prior": float(cov.group(2))}
        m = LOSSES.search(text)
        if m and "losses" not in found:
            found["losses"] = {"page": i + 1, "losses": num(m.group(1)), "losses_prior": num(m.group(3)),
                               "share": float(m.group(4)), "share_prior": float(m.group(5)),
                               "revenue_basis": m.group(6)}
    return found


def main():
    rows, checks = [], []
    for pdf in PDFS:
        f = scan(pdf)
        if "table" not in f:
            print(f"{pdf.name}: no billed receivables table (expected for 2018 and 2019)")
            continue
        t, l = f["table"], f["losses"]
        period = f"H1 {t['year']}" if "interim" in pdf.name else str(t["year"])
        rows.append({"period": period, "gross_billed_gbp_m": t["gross"], "provision_gbp_m": t["provision"],
                     "coverage_pct": t["coverage"], "credit_losses_gbp_m": l["losses"],
                     "credit_losses_pct_revenue": l["share"], "revenue_basis": l["revenue_basis"],
                     "source": f"{pdf.name}, pp. {t['page']} and {l['page']}"})
        if t["year"] == 2020:  # 2019 comes from the 2020 report's comparatives
            rows.append({"period": "2019", "gross_billed_gbp_m": t["gross_prior"],
                         "provision_gbp_m": t["provision_prior"], "coverage_pct": t["coverage_prior"],
                         "credit_losses_gbp_m": l["losses_prior"], "credit_losses_pct_revenue": l["share_prior"],
                         "revenue_basis": l["revenue_basis"],
                         "source": f"{pdf.name} (2019 comparative, excludes Direct Energy), "
                                   f"pp. {t['page']} and {l['page']}"})
        checks.append({"report": pdf.name, "prior_year": t["prior_year"], "gross_prior": t["gross_prior"],
                       "provision_prior": t["provision_prior"], "coverage_prior": t["coverage_prior"],
                       "losses_prior": l["losses_prior"], "share_prior": l["share_prior"]})

    bg = pd.DataFrame(rows).sort_values("period", key=lambda s: s.str.replace("H1 ", "") + s.str[:2])
    bg = bg.set_index("period")
    # Coverage recomputed from gross and provision, to check the printed percentage.
    bg["coverage_check_pct"] = (100 * bg["provision_gbp_m"] / bg["gross_billed_gbp_m"]).round(1)

    # Restatements: compare each year's figure with the comparative in the next report.
    restated = []
    for c in checks:
        y = str(c["prior_year"])
        if y in bg.index and not c["report"].startswith("annual_report_2020"):
            pairs = [("gross_billed_gbp_m", "gross_prior"), ("provision_gbp_m", "provision_prior")]
            # The interim report compares credit losses with H1 2025, not the full year.
            if "interim" not in c["report"]:
                pairs += [("credit_losses_gbp_m", "losses_prior"), ("credit_losses_pct_revenue", "share_prior")]
            for col, key in pairs:
                if abs(bg.loc[y, col] - c[key]) > 1e-9:
                    restated.append(f"{y} {col}: {bg.loc[y, col]:g} as first published, "
                                    f"{c[key]:g} in {c['report']}")

    # Market: Ofgem bad debt charge by calendar year and debt stock at year end.
    m = pd.read_csv(MARKET)
    m["year"] = m["quarter"].str[:4]
    full = m.groupby("year").filter(lambda g: len(g) == 4)
    annual = full.groupby("year").agg(market_bdc_gbp_m=("bdc_gbp_m", "sum"),
                                      market_debt_end_gbp_bn=("debt_total_gbp_bn", "last"))
    h1 = m[m["quarter"].isin(["2026Q1", "2026Q2"])]
    annual.loc["H1 2026"] = [h1["bdc_gbp_m"].sum(), h1["debt_total_gbp_bn"].iloc[-1]]
    bg = bg.join(annual)
    base = "2019"
    bg["centrica_losses_index"] = (100 * bg["credit_losses_gbp_m"] / bg.loc[base, "credit_losses_gbp_m"]).round(0)
    bg["market_bdc_index"] = (100 * bg["market_bdc_gbp_m"] / bg.loc[base, "market_bdc_gbp_m"]).round(0)
    bg.loc["H1 2026", ["centrica_losses_index", "market_bdc_index"]] = None
    bg["centrica_losses_to_market_bdc"] = (bg["credit_losses_gbp_m"] / bg["market_bdc_gbp_m"]).round(2)

    OUT_DATA.parent.mkdir(parents=True, exist_ok=True)
    bg.round(2).to_csv(OUT_DATA)
    cols = ["gross_billed_gbp_m", "provision_gbp_m", "coverage_pct", "credit_losses_gbp_m",
            "credit_losses_pct_revenue", "market_bdc_gbp_m", "market_debt_end_gbp_bn",
            "centrica_losses_index", "market_bdc_index", "centrica_losses_to_market_bdc"]
    text = ["# British Gas case", "", bg[cols].round(2).to_markdown(), "",
            "Restatements found in later reports:", ""] + [f"- {r}" for r in restated or ["none"]] + [
            "", "Sources:", ""] + [f"- {p}: {s}" for p, s in bg["source"].items()]
    OUT_MD.write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main()
