"""Market model: bounds test, Route 1 (error correction), Route 2 (differences), H2 and robustness.

Reads data/processed/quarterly_dataset.csv (script 08) and writes to results/tables/:

  bounds_test.csv          F and t statistics with simulated small-sample critical values
  engle_granger.csv        residual-based cointegration check
  models_h1.csv            Route 1 (Equation 3.2) and Route 2 (Equation 3.3)
  models_h2.csv            Equations 3.4 and 3.5, and the reduced published-only check
  robustness.csv           one change at a time to the main model
  diagnostics.csv          residual tests for every model
  market_models_summary.md short readable summary

Notation (Chapter 3):
  BDC    bad debt charge, GBP m per quarter (raw series; quarter dummies in every model)
  dDebt  change in total debt and arrears on the previous quarter, GBP m
  Allow  debt allowance, GBP per dual-fuel direct debit customer per year

  (3.2) dBDC_t = a + phi*BDC_{t-1} + lambda*dDebt_{t-1} + omega*d2Debt_t + Q1-Q3 + u_t
  (3.3) dBDC_t = a + beta*d2Debt_t + Q1-Q3 + e_t
  (3.4) (3.2) + delta*Allow_t + theta*(dDebt x Allow)_t
  (3.5) (3.3) + delta*dAllow_t + theta*d(dDebt x Allow)_t

The allowance enters both H2 equations in the quarter it applies to. Ofgem fixes it
before each cap period starts, so it is known at the start of the quarter. In (3.4)
the allowance terms have the timing of an ARDL with order 0 in those variables, whose
error-correction form puts them at t; (3.5) is the first difference of the same
static equation, so the timing matches.

Allow is centred on its sample mean inside the interaction, so beta (or the long-run
effect in Route 1) is the association at the average allowance.

Bounds test critical values. Pesaran, Shin and Smith (2001) tabulate asymptotic values,
which are too small for 30 observations (Narayan, 2005). This script simulates the
lower (I(0)) and upper (I(1)) bounds for the exact regression used here: the same
sample size, a constant, three quarter dummies and one regressor (k = 1). 50,000
replications, fixed seed.

Inference. Once the route is chosen, coefficient tests use Newey-West standard errors
with 3 lags. The bounds statistics themselves use ordinary OLS, as their critical
values assume.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, het_breuschpagan
from statsmodels.tsa.adfvalues import mackinnonp
from statsmodels.tsa.stattools import adfuller

from common import ROOT

DATA = ROOT / "data" / "processed" / "quarterly_dataset.csv"
OUT = ROOT / "results" / "tables"
# use_t: p-values from the t distribution with the residual df, not the normal approximation.
HAC = {"cov_type": "HAC", "cov_kwds": {"maxlags": 3}, "use_t": True}
NSIM = 50_000
SEED = 20261209
QD = ["Q1", "Q2", "Q3"]


# ----------------------------------------------------------------------------- data
def load():
    df = pd.read_csv(DATA, index_col="quarter")
    d = pd.DataFrame(index=df.index)
    d["BDC"] = df["bdc_gbp_m"]
    d["dBDC"] = d["BDC"].diff()
    d["dDebt"] = df["debt_change_gbp_m"]
    d["d2Debt"] = d["dDebt"].diff()
    d["dArr"] = df["arrears_change_gbp_m"]
    d["d2Arr"] = d["dArr"].diff()
    d["Allow"] = df["debt_allowance_gbp"]
    d["basis"] = df["debt_allowance_basis"]
    d["dAllow"] = d["Allow"].diff()
    d["Allow_c"] = d["Allow"] - d["Allow"].mean()
    d["inter"] = d["dDebt"] * d["Allow_c"]
    d["d_inter"] = d["inter"].diff()
    for q in (1, 2, 3):
        d[f"Q{q}"] = (df["quarter_of_year"] == q).astype(float)
    # Bad debt charge with full-sample quarter means removed (used only in the reduced check).
    qm = df.groupby("quarter_of_year")["bdc_gbp_m"].transform("mean")
    d["BDC_sa"] = df["bdc_gbp_m"] - qm + df["bdc_gbp_m"].mean()
    d["dBDC_sa"] = d["BDC_sa"].diff()
    # Controls, differenced because they are I(1) (Table 3.2).
    d["dUnemp"] = df["unemployment_rate_pct"].diff()
    d["dCPI"] = df["cpi_annual_rate_pct"].diff()
    d["dCap"] = df["cap_dual_fuel_gbp"].diff()
    d["EPG"] = df["epg_binding"].astype(float)
    d["dEPG"] = d["EPG"].diff()
    d["Step2023"] = (d.index >= "2023Q1").astype(float)
    d["COVID_2020Q2"] = (d.index == "2020Q2").astype(float)
    d["COVID_2020Q3"] = (d.index == "2020Q3").astype(float)
    return d


def ols(d, y, xs, cov=HAC):
    frame = d[[y] + xs].dropna()
    res = sm.OLS(frame[y], sm.add_constant(frame[xs])).fit(**cov)
    return res, frame


# ----------------------------------------------------------------------- bounds test
def bounds_stats(res, level_terms):
    """F for all lagged level terms = 0 and t on the lagged dependent variable (plain OLS)."""
    restriction = " = 0, ".join(level_terms) + " = 0"
    f = float(np.squeeze(res.f_test(restriction).fvalue))
    t = float(res.tvalues[level_terms[0]])
    return f, t


def simulate_bounds(n, extra_lags=0, nsim=NSIM, seed=SEED):
    """Critical values for F and t in dy_t = a + phi*y_{t-1} + lam*x_{t-1} + om*dx_t + Q1-Q3.

    Under the null y is a random walk unrelated to x. Lower bound: x is I(0).
    Upper bound: x is I(1). extra_lags adds dy_{t-1} and dx_{t-1}, matching the two-lag
    robustness model.
    """
    rng = np.random.default_rng(seed)
    burn = 50
    total = n + burn + 2
    quarters = np.arange(total) % 4
    Q = np.column_stack([(quarters == q).astype(float) for q in (0, 1, 2)])
    out = {}
    for bound, integrated in (("I(0)", False), ("I(1)", True)):
        fs, ts = np.empty(nsim), np.empty(nsim)
        for i in range(nsim):
            y = np.cumsum(rng.standard_normal(total))
            e = rng.standard_normal(total)
            x = np.cumsum(e) if integrated else e
            dy, dx = np.diff(y), np.diff(x)
            # align: row t uses y_{t-1}, x_{t-1}, dx_t (and dy_{t-1}, dx_{t-1})
            t0 = burn + 1
            rows = slice(t0, t0 + n)
            Y = dy[rows.start - 1:rows.stop - 1]
            cols = [np.ones(n), y[rows.start - 1:rows.stop - 1], x[rows.start - 1:rows.stop - 1],
                    dx[rows.start - 1:rows.stop - 1], *Q[rows.start:rows.stop].T]
            if extra_lags:
                cols += [dy[rows.start - 2:rows.stop - 2], dx[rows.start - 2:rows.stop - 2]]
            X = np.column_stack(cols)
            beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
            resid = Y - X @ beta
            dof = n - X.shape[1]
            s2 = resid @ resid / dof
            xtx_inv = np.linalg.inv(X.T @ X)
            R = np.zeros((2, X.shape[1]))
            R[0, 1] = R[1, 2] = 1
            rb = R @ beta
            fs[i] = rb @ np.linalg.solve(R @ xtx_inv @ R.T * s2, rb) / 2
            ts[i] = beta[1] / np.sqrt(s2 * xtx_inv[1, 1])
        out[bound] = (fs, ts)
    rows = []
    for level in (0.10, 0.05, 0.01):
        rows.append({
            "significance": level,
            "F_lower_I0": np.quantile(out["I(0)"][0], 1 - level),
            "F_upper_I1": np.quantile(out["I(1)"][0], 1 - level),
            "t_lower_I0": np.quantile(out["I(0)"][1], level),
            "t_upper_I1": np.quantile(out["I(1)"][1], level),
        })
    return pd.DataFrame(rows)


def decide(stat, lower, upper, side):
    if side == "F":
        return "cointegrated" if stat > upper else ("no cointegration" if stat < lower else "inconclusive")
    return "cointegrated" if stat < upper else ("no cointegration" if stat > lower else "inconclusive")


def bounds_test(d, debt="dDebt", d2="d2Debt", lags=1):
    d = d.copy()
    d["BDC_l1"] = d["BDC"].shift(1)
    d["X_l1"] = d[debt].shift(1)
    xs = ["BDC_l1", "X_l1", d2] + QD
    if lags == 2:
        d["dBDC_l1"] = d["dBDC"].shift(1)
        d["d2_l1"] = d[d2].shift(1)
        xs += ["dBDC_l1", "d2_l1"]
    res, frame = ols(d, "dBDC", xs, cov={})
    f, t = bounds_stats(res, ["BDC_l1", "X_l1"])
    cv = simulate_bounds(len(frame), extra_lags=1 if lags == 2 else 0)
    five = cv[cv.significance == 0.05].iloc[0]
    ten = cv[cv.significance == 0.10].iloc[0]
    return {
        "regressor": debt, "lags": lags, "nobs": int(res.nobs),
        "sample": f"{frame.index[0]}-{frame.index[-1]}",
        "F": f, "t_phi": t,
        "F_5pc_lower": five.F_lower_I0, "F_5pc_upper": five.F_upper_I1,
        "t_5pc_lower": five.t_lower_I0, "t_5pc_upper": five.t_upper_I1,
        "F_10pc_lower": ten.F_lower_I0, "F_10pc_upper": ten.F_upper_I1,
        "decision_F_5pc": decide(f, five.F_lower_I0, five.F_upper_I1, "F"),
        "decision_t_5pc": decide(t, five.t_lower_I0, five.t_upper_I1, "t"),
        "decision_F_10pc": decide(f, ten.F_lower_I0, ten.F_upper_I1, "F"),
    }, cv


def engle_granger(d, debt="dDebt"):
    res, frame = ols(d, "BDC", [debt] + QD, cov={})
    stat, *_ = adfuller(res.resid, maxlag=4, regression="n", autolag="AIC")
    # Residual-based test: MacKinnon (2010) p-value for two variables, constant included.
    return {"regressor": debt, "nobs": int(res.nobs), "adf_resid": stat,
            "p": mackinnonp(stat, regression="c", N=2), "static_beta": res.params[debt]}


# --------------------------------------------------------------------------- models
def tidy(res, model, keep=None):
    """Coefficients with HAC standard errors. p-values and 95% intervals both use the t
    distribution with the model's residual df."""
    tcrit = stats.t.ppf(0.975, res.df_resid)
    rows = []
    for name in res.params.index:
        if keep and name not in keep:
            continue
        b, se = res.params[name], res.bse[name]
        rows.append({"model": model, "term": name, "coef": b, "se_hac": se,
                     "t": res.tvalues[name], "p": res.pvalues[name], "df_resid": int(res.df_resid),
                     "ci95_low": b - tcrit * se, "ci95_high": b + tcrit * se})
    return rows


def diagnostics(res, model):
    ols_res = sm.OLS(res.model.endog, res.model.exog).fit()
    bg_lm, bg_p, _, _ = acorr_breusch_godfrey(ols_res, nlags=4)
    jb_stat, jb_p = stats.jarque_bera(ols_res.resid)
    bp_lm, bp_p, _, _ = het_breuschpagan(ols_res.resid, ols_res.model.exog)
    return {"model": model, "nobs": int(res.nobs), "params": int(res.df_model + 1),
            "df_resid": int(res.df_resid), "r2": ols_res.rsquared, "adj_r2": ols_res.rsquared_adj,
            "bg4_p": bg_p, "jb_p": jb_p, "bp_p": bp_p}


def long_run(res, phi="BDC_l1", lam="X_l1"):
    """Long-run effect -lambda/phi with a delta-method HAC standard error."""
    p, l = res.params[phi], res.params[lam]
    beta = -l / p
    grad = np.zeros(len(res.params))
    names = list(res.params.index)
    grad[names.index(phi)] = l / p ** 2
    grad[names.index(lam)] = -1 / p
    se = float(np.sqrt(grad @ res.cov_params().values @ grad))
    return beta, se


def route1(d, debt="dDebt", d2="d2Debt", extra=()):
    d = d.copy()
    d["BDC_l1"], d["X_l1"] = d["BDC"].shift(1), d[debt].shift(1)
    return ols(d, "dBDC", ["BDC_l1", "X_l1", d2] + QD + list(extra))


def route2(d, d2="d2Debt", extra=(), y="dBDC", seasonal=True):
    return ols(d, y, [d2] + (QD if seasonal else []) + list(extra))


# ----------------------------------------------------------------------------- main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = load()
    summary = ["# Market model results", ""]

    # 1. Bounds test (main: total debt, one lag) and checks.
    bt_rows, cv_main = [], None
    for debt, d2, lags in (("dDebt", "d2Debt", 1), ("dDebt", "d2Debt", 2), ("dArr", "d2Arr", 1)):
        row, cv = bounds_test(d, debt, d2, lags)
        bt_rows.append(row)
        if (debt, lags) == ("dDebt", 1):
            cv_main = cv
    bt = pd.DataFrame(bt_rows)
    bt.round(4).to_csv(OUT / "bounds_test.csv", index=False)
    cv_main.round(3).to_csv(OUT / "bounds_critical_values.csv", index=False)
    eg = pd.DataFrame([engle_granger(d, "dDebt"), engle_granger(d, "dArr")])
    eg.round(4).to_csv(OUT / "engle_granger.csv", index=False)

    main_bt = bt.iloc[0]
    cointegrated = main_bt.decision_F_5pc == "cointegrated" and main_bt.decision_t_5pc == "cointegrated"
    main_route = "Route 1" if cointegrated else "Route 2"

    # 2. H1 models.
    coef_rows, diag_rows = [], []
    r1, f1 = route1(d)
    r2, f2 = route2(d)
    lr, lr_se = long_run(r1)
    coef_rows += tidy(r1, "Eq 3.2 Route 1")
    coef_rows.append({"model": "Eq 3.2 Route 1", "term": "long-run beta = -lambda/phi", "coef": lr,
                      "se_hac": lr_se, "t": lr / lr_se, "p": 2 * stats.t.sf(abs(lr / lr_se), r1.df_resid)})
    coef_rows += tidy(r2, "Eq 3.3 Route 2")
    # Same sample as Route 2, quarter dummies only: how much the seasonal pattern explains alone.
    r_qd, _ = ols(d.loc[f2.index], "dBDC", QD)
    fit = pd.DataFrame([
        {"model": "Eq 3.3 Route 2", "nobs": int(r2.nobs), "r2": r2.rsquared, "adj_r2": r2.rsquared_adj},
        {"model": "Quarter dummies only (Route 2 sample)", "nobs": int(r_qd.nobs),
         "r2": r_qd.rsquared, "adj_r2": r_qd.rsquared_adj},
        {"model": "Eq 3.2 Route 1", "nobs": int(r1.nobs), "r2": r1.rsquared, "adj_r2": r1.rsquared_adj},
    ])
    fit.round(4).to_csv(OUT / "model_fit.csv", index=False)
    diag_rows += [diagnostics(r1, "Eq 3.2 Route 1"), diagnostics(r2, "Eq 3.3 Route 2")]
    pd.DataFrame(coef_rows).round(4).to_csv(OUT / "models_h1.csv", index=False)

    # 3. H2 models.
    h2_rows = []
    dd = d.copy()
    dd["BDC_l1"], dd["X_l1"] = dd["BDC"].shift(1), dd["dDebt"].shift(1)
    r34, f34 = ols(dd, "dBDC", ["BDC_l1", "X_l1", "d2Debt", "Allow", "inter"] + QD)
    r35, f35 = ols(d, "dBDC", ["d2Debt", "dAllow", "d_inter"] + QD)
    h2_rows += tidy(r34, "Eq 3.4 Route 1 + allowance") + tidy(r35, "Eq 3.5 Route 2 + allowance")
    diag_rows += [diagnostics(r34, "Eq 3.4"), diagnostics(r35, "Eq 3.5")]
    th_lr = -r34.params["inter"] / r34.params["BDC_l1"]

    # Reduced published-only check: published allowance in t and t-1, seasonally adjusted
    # charge (quarter means from the full sample), no quarter dummies: 4 parameters.
    pub = d["basis"].str.startswith("published")
    dp = d[pub & pub.shift(1, fill_value=False)].copy()
    r_pub, f_pub = ols(dp, "dBDC_sa", ["d2Debt", "dAllow", "d_inter"])
    h2_rows += tidy(r_pub, "Reduced check, published allowance only")
    diag_rows.append(diagnostics(r_pub, "Reduced published-only check"))
    pd.DataFrame(h2_rows).round(4).to_csv(OUT / "models_h2.csv", index=False)

    # Full Eq 3.5 on the published sample, to show why it is not used.
    r35_pub, _ = ols(dp, "dBDC", ["d2Debt", "dAllow", "d_inter"] + QD)

    # 4. Robustness: one change at a time to the main H1 model.
    rob = []
    base = route1 if main_route == "Route 1" else route2
    key = "X_l1" if main_route == "Route 1" else "d2Debt"
    d_rb = d.copy()
    d_rb["d2Debt_l1"] = d_rb["d2Debt"].shift(1)
    d_rb["dDebt_l2"] = d_rb["dDebt"].shift(2)
    checks = [
        ("Baseline", {}),
        ("Arrears instead of total debt", {"debt": "dArr", "d2": "d2Arr"}),
        ("Extra lag of debt growth", {"extra": ["d2Debt_l1"] if main_route == "Route 2" else ["dDebt_l2"]}),
        ("Step dummy from 2023Q1", {"extra": ["Step2023"]}),
        ("Control: unemployment (change)", {"extra": ["dUnemp"]}),
        ("Control: CPI inflation (change)", {"extra": ["dCPI"]}),
        ("Control: cap level (change)", {"extra": ["dCap"]}),
        ("Control: Energy Price Guarantee", {"extra": ["dEPG"] if main_route == "Route 2" else ["EPG"]}),
        ("COVID-19 dummies 2020Q2, 2020Q3", {"extra": ["COVID_2020Q2", "COVID_2020Q3"]}),
    ]
    for label, kw in checks:
        if main_route == "Route 1":
            res, frame = route1(d_rb, kw.get("debt", "dDebt"), kw.get("d2", "d2Debt"), kw.get("extra", ()))
            b, se = long_run(res)
            p = 2 * stats.t.sf(abs(b / se), res.df_resid)
        else:
            res, frame = route2(d_rb, kw.get("d2", "d2Debt"), kw.get("extra", ()))
            term = kw.get("d2", "d2Debt")
            b, se, p = res.params[term], res.bse[term], res.pvalues[term]
        rob.append({"check": label, "nobs": int(res.nobs), "coef": b, "se_hac": se, "p": p,
                    "sign": "+" if b > 0 else "-"})
        diag_rows.append(diagnostics(res, f"Robustness: {label}"))
    rob = pd.DataFrame(rob)
    rob.round(4).to_csv(OUT / "robustness.csv", index=False)
    pd.DataFrame(diag_rows).round(4).to_csv(OUT / "diagnostics.csv", index=False)

    # 5. Summary.
    def line(res, term):
        return f"{res.params[term]:.3f} (HAC se {res.bse[term]:.3f}, p = {res.pvalues[term]:.3f})"

    summary += [
        "## Bounds test (Equation 3.2, plain OLS statistics)", "",
        bt[["regressor", "lags", "nobs", "sample", "F", "F_5pc_lower", "F_5pc_upper", "decision_F_5pc",
            "t_phi", "t_5pc_lower", "t_5pc_upper", "decision_t_5pc", "decision_F_10pc"]]
        .round(3).to_markdown(index=False), "",
        f"Critical values simulated for this regression ({NSIM:,} replications, seed {SEED}).", "",
        "## Engle-Granger check", "", eg.round(3).to_markdown(index=False), "",
        f"**Main route: {main_route}.**", "",
        "## H1",
        f"- Route 2 (Eq 3.3), n = {int(r2.nobs)}: beta on d2Debt = {line(r2, 'd2Debt')}; R2 = {r2.rsquared:.3f} "
        f"(quarter dummies alone, same sample: R2 = {r_qd.rsquared:.3f})",
        f"- Route 1 (Eq 3.2), n = {int(r1.nobs)}: phi = {line(r1, 'BDC_l1')}; lambda = {line(r1, 'X_l1')}; "
        f"omega = {line(r1, 'd2Debt')}; long-run beta = {lr:.3f} (se {lr_se:.3f})",
        "",
        "## H2",
        f"- Eq 3.5, n = {int(r35.nobs)}, {int(r35.df_model + 1)} parameters: theta = {line(r35, 'd_inter')}; "
        f"delta = {line(r35, 'dAllow')}",
        f"- Eq 3.4, n = {int(r34.nobs)}, {int(r34.df_model + 1)} parameters: theta = {line(r34, 'inter')}; "
        f"long-run theta = {th_lr:.4f}",
        f"- Reduced published-only check, n = {int(r_pub.nobs)} ({f_pub.index[0]}-{f_pub.index[-1]}), "
        f"{int(r_pub.df_model + 1)} parameters, {int(r_pub.df_resid)} residual df: theta = {line(r_pub, 'd_inter')}",
        f"- (Full Eq 3.5 on the published sample would have n = {int(r35_pub.nobs)}, "
        f"{int(r35_pub.df_model + 1)} parameters, {int(r35_pub.df_resid)} residual df; not used.)",
        f"- Allowance mean used for centring: GBP {d['Allow'].mean():.2f}",
        "",
        "## Robustness (" + main_route + ", coefficient on debt growth)", "",
        rob.round(3).to_markdown(index=False), "",
        "## Diagnostics (p-values: Breusch-Godfrey 4 lags, Jarque-Bera, Breusch-Pagan)", "",
        pd.DataFrame(diag_rows).round(3).to_markdown(index=False), "",
    ]
    (OUT / "market_models_summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
