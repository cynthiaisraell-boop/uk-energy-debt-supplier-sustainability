"""Count usable observations for each series and for the planned regression sample.

This is a feasibility check only. It loads the raw files, aligns them on calendar
quarters and reports first date, last date and number of observations. No models are
estimated here.
"""
import pandas as pd

from common import RAW, ROOT

OUT = ROOT / "data" / "interim"


def quarter_from_label(label):
    """'Q3 2018' -> Period('2018Q3')."""
    q, y = label.strip().split()
    return pd.Period(f"{y}{q}", freq="Q")


def quarter_from_range(label):
    """'Oct - Dec 2018' -> Period('2018Q4'), using the final month of the range."""
    months = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
              "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
    end = label.split("-")[1].split()
    return pd.Period(year=int(end[1]), month=months[end[0]], freq="M").asfreq("Q")


def load_ofgem_debt():
    df = pd.read_csv(RAW / "ofgem_debt_arrears" / "total_debt_and_arrears.csv")
    df.columns = ["quarter", "total_debt_gbp_bn", "total_arrears_gbp_bn", "total_debt_and_arrears_gbp_bn"]
    df = df.assign(quarter=df["quarter"].map(quarter_from_label))
    return df.set_index("quarter")


def load_ofgem_costs():
    path = next((RAW / "ofgem_debt_related_costs").glob("*.xlsx"))
    df = pd.read_excel(path, sheet_name="data")
    df.columns = ["quarter", "bad_debt_charge_gbp_m", "debt_admin_gbp_m", "total_costs_gbp_m", "total_costs_12m_avg_gbp_m"]
    df = df.assign(quarter=df["quarter"].map(quarter_from_range))
    return df.set_index("quarter")


def describe(name, series):
    s = series.dropna()
    return {"series": name, "first": str(s.index.min()), "last": str(s.index.max()), "n_obs": len(s)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    debt = load_ofgem_debt()
    costs = load_ofgem_costs()

    rows = [
        describe("Ofgem total debt and arrears (GBP bn)", debt["total_debt_and_arrears_gbp_bn"]),
        describe("Ofgem total arrears (GBP bn)", debt["total_arrears_gbp_bn"]),
        describe("Ofgem bad debt charge (GBP m)", costs["bad_debt_charge_gbp_m"]),
        describe("Ofgem debt administration costs (GBP m)", costs["debt_admin_gbp_m"]),
        describe("Ofgem total debt-related costs (GBP m)", costs["total_costs_gbp_m"]),
    ]

    joined = debt.join(costs, how="inner").dropna(subset=["total_debt_and_arrears_gbp_bn", "bad_debt_charge_gbp_m"])
    rows.append(describe("H3 sample: debt stock matched to debt-related costs", joined["bad_debt_charge_gbp_m"]))

    # first differences lose one observation each
    rows.append({"series": "H3 sample after first-differencing", "first": str(joined.index[1]),
                 "last": str(joined.index[-1]), "n_obs": len(joined) - 1})

    result = pd.DataFrame(rows)
    result.to_csv(OUT / "sample_sizes.csv", index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
