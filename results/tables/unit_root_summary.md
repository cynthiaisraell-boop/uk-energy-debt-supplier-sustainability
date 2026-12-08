# Unit root tests

Sample: 2018Q4 to 2026Q2 (31 quarters). 5% level. ADF lags by AIC, maximum 4. KPSS lags automatic.

| variable | level (c) | level (c + trend) | first difference | second difference | Zivot-Andrews, level | order |
|---|---|---|---|---|---|---|
| bdc_gbp_m | non-stationary | inconclusive | non-stationary | inconclusive | p = 0.263, break 2022Q3 | unclear |
| bdc_gbp_m_sa | non-stationary | inconclusive | stationary | stationary | p = 0.478, break 2022Q3 | I(1) |
| debt_admin_gbp_m | non-stationary | inconclusive | stationary | stationary | p = 0.900, break 2022Q4 | I(1) |
| debt_total_gbp_bn | non-stationary | non-stationary | non-stationary | stationary | p = 0.042, break 2023Q1 | I(2) by ADF/KPSS; stationary around a break (ZA) |
| arrears_gbp_bn | non-stationary | non-stationary | non-stationary | stationary | p = 0.009, break 2023Q1 | I(2) by ADF/KPSS; stationary around a break (ZA) |
| arrangement_debt_gbp_bn | non-stationary | non-stationary | stationary | stationary | p = 0.997, break 2024Q4 | I(1) |
| cap_dual_fuel_gbp | inconclusive | inconclusive | stationary | inconclusive | p = 0.617, break 2022Q1 | I(1) |
| cpi_annual_rate_pct | inconclusive | inconclusive | stationary | stationary | p = 0.001, break 2021Q1 | I(1); stationary around a break (ZA) |
| unemployment_rate_pct | inconclusive | inconclusive | stationary | stationary | p = 0.509, break 2021Q4 | I(1) |
| gdp_qoq_growth_pct | stationary | inconclusive | stationary | stationary | p = 0.045, break 2020Q3 | I(0) |

Full statistics: `unit_root_tests.csv`. A KPSS p-value marked `<` or `>` is the
edge of the statsmodels table (0.01 or 0.10), not an exact value.
