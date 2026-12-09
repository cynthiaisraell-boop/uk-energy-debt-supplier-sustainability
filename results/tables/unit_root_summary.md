# Unit root tests

Sample: 2018Q4 to 2026Q2 (31 quarters). 5% level. ADF lags by AIC, maximum 4. KPSS lags 4.

| variable | level (c) | level (c + trend) | first difference | second difference | Zivot-Andrews p, level (1, 2 lags) | order |
|---|---|---|---|---|---|---|
| bdc_gbp_m | non-stationary | inconclusive | inconclusive | stationary | 0.006, 0.263 | I(2) by ADF/KPSS |
| bdc_gbp_m_sa | non-stationary | inconclusive | stationary | stationary | 0.257, 0.478 | I(1) |
| debt_admin_gbp_m | non-stationary | inconclusive | stationary | stationary | 0.839, 0.900 | I(1) |
| debt_total_gbp_bn | non-stationary | non-stationary | inconclusive | stationary | 0.903, 0.042 | I(2) by ADF/KPSS |
| arrears_gbp_bn | non-stationary | non-stationary | inconclusive | stationary | 0.664, 0.009 | I(2) by ADF/KPSS |
| arrangement_debt_gbp_bn | non-stationary | non-stationary | stationary | stationary | 0.998, 0.997 | I(1) |
| debt_change_gbp_m | non-stationary | inconclusive | stationary | stationary | 0.000, 0.054 | I(1) |
| arrears_change_gbp_m | inconclusive | inconclusive | stationary | stationary | 0.000, 0.386 | I(1) |
| debt_allowance_gbp | non-stationary | stationary | stationary | stationary | 0.176, 0.307 | I(1) |
| cap_dual_fuel_gbp | inconclusive | inconclusive | stationary | stationary | 0.173, 0.617 | I(1) |
| cpi_annual_rate_pct | inconclusive | inconclusive | stationary | stationary | 0.600, 0.001 | I(1) |
| unemployment_rate_pct | inconclusive | inconclusive | stationary | stationary | 0.726, 0.509 | I(1) |
| gdp_qoq_growth_pct | stationary | stationary | stationary | stationary | 0.000, 0.045 | I(0) |

The raw bad debt charge (bdc_gbp_m) is distorted by seasonality; use bdc_gbp_m_sa.

Full statistics: `unit_root_tests.csv`. A KPSS p-value marked `<` or `>` is the
edge of the statsmodels table (0.01 or 0.10), not an exact value.
