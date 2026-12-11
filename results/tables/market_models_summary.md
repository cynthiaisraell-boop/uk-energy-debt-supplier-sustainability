# Market model results

## Bounds test (Equation 3.2, plain OLS statistics)

| regressor   |   lags |   nobs | sample        |     F |   F_5pc_lower |   F_5pc_upper | decision_F_5pc   |   t_phi |   t_5pc_lower |   t_5pc_upper | decision_t_5pc   | decision_F_10pc   |
|:------------|-------:|-------:|:--------------|------:|--------------:|--------------:|:-----------------|--------:|--------------:|--------------:|:-----------------|:------------------|
| dDebt       |      1 |     30 | 2019Q1-2026Q2 | 2.335 |         4.863 |         5.602 | no cointegration |  -1.845 |        -2.735 |        -3.071 | no cointegration | no cointegration  |
| dDebt       |      2 |     29 | 2019Q2-2026Q2 | 1.88  |         4.827 |         5.816 | no cointegration |  -1.766 |        -2.754 |        -3.143 | no cointegration | no cointegration  |
| dArr        |      1 |     30 | 2019Q1-2026Q2 | 2.927 |         4.863 |         5.602 | no cointegration |  -2.316 |        -2.735 |        -3.071 | no cointegration | no cointegration  |

Critical values simulated for this regression (50,000 replications, seed 20261209).

## Engle-Granger check

| regressor   |   nobs |   adf_resid |     p |   static_beta |
|:------------|-------:|------------:|------:|--------------:|
| dDebt       |     31 |      -4.506 | 0.001 |         1.196 |
| dArr        |     31 |      -3.956 | 0.008 |         1.281 |

**Main route: Route 2.**

## H1
- Route 2 (Eq 3.3), n = 30: beta on d2Debt = 0.437 (HAC se 0.119, p = 0.001); R2 = 0.674 (quarter dummies alone, same sample: R2 = 0.526)
- Route 1 (Eq 3.2), n = 30: phi = -0.363 (HAC se 0.123, p = 0.007); lambda = 0.382 (HAC se 0.208, p = 0.079); omega = 0.574 (HAC se 0.112, p = 0.000); long-run beta = 1.053 (se 0.259)

## H2
- Eq 3.5, n = 29, 7 parameters: theta = -0.002 (HAC se 0.005, p = 0.688); delta = 2.144 (HAC se 1.134, p = 0.072)
- Eq 3.4, n = 30, 9 parameters: theta = -0.011 (HAC se 0.007, p = 0.098); long-run theta = -0.0283
- Reduced published-only check, n = 16 (2022Q3-2026Q2), 4 parameters, 12 residual df: theta = -0.008 (HAC se 0.005, p = 0.144)
- (Full Eq 3.5 on the published sample would have n = 16, 7 parameters, 9 residual df; not used.)
- Allowance mean used for centring: GBP 35.03

## Robustness (Route 2, coefficient on debt growth)

| check                           |   nobs |   coef |   se_hac |     p | sign   |
|:--------------------------------|-------:|-------:|---------:|------:|:-------|
| Baseline                        |     30 |  0.437 |    0.119 | 0.001 | +      |
| Arrears instead of total debt   |     30 |  0.384 |    0.157 | 0.022 | +      |
| Extra lag of debt growth        |     29 |  0.388 |    0.12  | 0.004 | +      |
| Step dummy from 2023Q1          |     30 |  0.434 |    0.12  | 0.001 | +      |
| Control: unemployment (change)  |     30 |  0.438 |    0.108 | 0     | +      |
| Control: CPI inflation (change) |     30 |  0.441 |    0.117 | 0.001 | +      |
| Control: cap level (change)     |     30 |  0.439 |    0.124 | 0.002 | +      |
| Control: Energy Price Guarantee |     30 |  0.426 |    0.122 | 0.002 | +      |
| COVID-19 dummies 2020Q2, 2020Q3 |     30 |  0.424 |    0.122 | 0.002 | +      |

## Diagnostics (p-values: Breusch-Godfrey 4 lags, Jarque-Bera, Breusch-Pagan)

| model                                       |   nobs |   params |   df_resid |    r2 |   adj_r2 |   bg4_p |   jb_p |   bp_p |
|:--------------------------------------------|-------:|---------:|-----------:|------:|---------:|--------:|-------:|-------:|
| Eq 3.2 Route 1                              |     30 |        7 |         23 | 0.729 |    0.658 |   0.771 |  0.271 |  0.477 |
| Eq 3.3 Route 2                              |     30 |        5 |         25 | 0.674 |    0.622 |   0.414 |  0.154 |  0.232 |
| Eq 3.4                                      |     30 |        9 |         21 | 0.781 |    0.698 |   0.34  |  0.659 |  0.352 |
| Eq 3.5                                      |     29 |        7 |         22 | 0.689 |    0.605 |   0.497 |  0.159 |  0.464 |
| Reduced published-only check                |     16 |        4 |         12 | 0.115 |   -0.106 |   0.277 |  0.364 |  0.806 |
| Robustness: Baseline                        |     30 |        5 |         25 | 0.674 |    0.622 |   0.414 |  0.154 |  0.232 |
| Robustness: Arrears instead of total debt   |     30 |        5 |         25 | 0.6   |    0.537 |   0.17  |  0.377 |  0.215 |
| Robustness: Extra lag of debt growth        |     29 |        6 |         23 | 0.684 |    0.616 |   0.499 |  0.204 |  0.228 |
| Robustness: Step dummy from 2023Q1          |     30 |        6 |         24 | 0.676 |    0.609 |   0.371 |  0.178 |  0.426 |
| Robustness: Control: unemployment (change)  |     30 |        6 |         24 | 0.691 |    0.627 |   0.498 |  0.216 |  0.109 |
| Robustness: Control: CPI inflation (change) |     30 |        6 |         24 | 0.675 |    0.608 |   0.302 |  0.183 |  0.223 |
| Robustness: Control: cap level (change)     |     30 |        6 |         24 | 0.679 |    0.612 |   0.28  |  0.255 |  0.085 |
| Robustness: Control: Energy Price Guarantee |     30 |        6 |         24 | 0.686 |    0.62  |   0.213 |  0.199 |  0.187 |
| Robustness: COVID-19 dummies 2020Q2, 2020Q3 |     30 |        7 |         23 | 0.68  |    0.597 |   0.525 |  0.236 |  0.212 |

