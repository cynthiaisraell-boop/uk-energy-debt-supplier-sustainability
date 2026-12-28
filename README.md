# Customer energy debt and supplier financial sustainability in the UK energy market

Data collection repository for the BUSI1783 Business Analytics research proposal (Assessment 1).
The project looks at how customer energy debt relates to supplier debt-related costs across the
GB market, with British Gas (Centrica) as a descriptive case study.

This repository holds the raw data, the scripts that fetch it, a short feasibility check, and
the scripts that build the quarterly analysis dataset, test each series for unit roots,
estimate the market models and build the British Gas case.

## What is in the repository

| Path | Contents |
|---|---|
| `scripts/` | Python scripts that download and read every source, run in numbered order |
| `data/raw/` | Every file exactly as downloaded, never edited by hand |
| `data/manual/` | The one hand-typed file: debt allowance values copied from Ofgem PDF tables (see below) |
| `data/interim/` | Small outputs created by the scripts (sample sizes, candidate figures from PDFs) |
| `DATA_LOG.csv` | One row per raw file: series, source, URL, access date and SHA-256 checksum |
| `notebooks/01_data_feasibility.ipynb` | Loads the data and shows the observation counts used in the proposal |

## Data sources

| Series | Source | Frequency | Method |
|---|---|---|---|
| Total debt and arrears, accounts in arrears, average arrears | Ofgem debt and arrears indicators | Quarterly, Q3 2012 onward (total value from Q1 2018) | `01_download_ofgem.py` reads each chart's embedded CSV |
| Bad debt charge, debt administration costs | Ofgem energy debt-related costs data | Quarterly, Q4 2018 to Q2 2026 | `01_download_ofgem.py` downloads the Excel file |
| Default tariff cap levels and allowance components (including the debt-related costs allowance) | Ofgem energy price cap levels workbook | Per cap period | `03_download_price_cap.py` |
| CPI, unemployment rate, GDP | Office for National Statistics time series | Monthly and quarterly | `02_download_ons.py` calls the ONS CSV generator |
| British Gas and Centrica bad debt, receivables, retail revenue | Centrica annual reports 2018 to 2025 and 2026 interim results | Annual and half-yearly | `04_download_centrica.py` downloads, `05_extract_centrica.py` reads the PDFs with pdfplumber |

Kaggle and other aggregator platforms are not used.

## How to reproduce

```
pip install -r requirements.txt
python scripts/01_download_ofgem.py
python scripts/02_download_ons.py
python scripts/03_download_price_cap.py
python scripts/04_download_centrica.py
python scripts/05_extract_centrica.py
python scripts/06_check_sample_sizes.py
python scripts/07_map_cap_periods.py
python scripts/08_build_quarterly_dataset.py
python scripts/09_unit_root_tests.py
python scripts/10_download_allowance_sources.py
python scripts/11_market_models.py
python scripts/12_british_gas_case.py
python scripts/13_figures.py
```

Scripts 01 to 05 and 10 download data and need an internet connection. The other scripts
only read the stored files, so anyone can rerun them offline. Script 11 takes about two
minutes because it simulates the bounds-test critical values.

| Script | Output |
|---|---|
| `07_map_cap_periods.py` | `data/interim/cap_periods.csv` (cap allowance components by cap period) and `data/interim/cap_quarters.csv` (each calendar quarter mapped to its cap period) |
| `08_build_quarterly_dataset.py` | `data/processed/quarterly_dataset.csv` (31 quarters, 2018Q4 to 2026Q2) and `data/processed/variable_dictionary.csv` |
| `09_unit_root_tests.py` | `results/tables/unit_root_tests.csv` and `results/tables/unit_root_summary.md` (ADF and KPSS on every continuous variable, levels and first differences; the raw bad debt charge is also tested with quarter dummies, as in the models) |
| `10_download_allowance_sources.py` | Downloads the Ofgem PDFs behind `data/manual/ofgem_debt_allowances.csv` to `data/raw/ofgem_allowance_sources/`, logs their checksums and checks that every hand-typed value appears in its source |
| `11_market_models.py` | `results/tables/bounds_test.csv`, `bounds_critical_values.csv`, `engle_granger.csv`, `models_h1.csv`, `models_h2.csv`, `robustness.csv`, `diagnostics.csv` and `market_models_summary.md` |
| `12_british_gas_case.py` | `data/processed/british_gas_case.csv` and `results/tables/british_gas_case.md` (Centrica receivables-note figures with report and page, compared with the market) |
| `13_figures.py` | `results/figures/fig4_1_market_series.png` and `fig4_2_british_gas_index.png` (Chapter 4); poster versions at print size (305 mm wide, text 24 pt or more) in `results/figures/poster/` as PDF, SVG and 300 dpi PNG |

Each download script appends to `DATA_LOG.csv` with the date it was run, so the access date is
recorded automatically. The ONS script waits between requests because the site rate-limits
rapid calls.

## Things worth knowing about the data

- Ofgem's debt-related costs come from suppliers with at least 100,000 default tariff accounts and
  cover all of their customers, so British Gas is inside the Ofgem sample.
- The bad debt charge is a flow (change in provisions plus new write-offs), while total debt and
  arrears is a stock. Ofgem notes the two can move differently.
- Ofgem's total debt and arrears has two parts: arrears (no repayment arrangement, £3.76bn in
  2026Q2) and debt being repaid under an arrangement (£1.26bn). The dataset keeps both parts.
- The debt allowance series (GBP per dual-fuel direct debit customer) is published by Ofgem from
  2022Q2 and estimated for 2019Q1 to 2022Q1. Ofgem publishes the 2022Q2 to 2025Q2 values and the
  COVID-19 top-ups only in PDF tables, so they were typed by hand into
  `data/manual/ofgem_debt_allowances.csv`, with the source of each value. Script 10 stores those
  PDFs with checksums and confirms each value appears in its source. Script 07 explains the estimate.
- The Centrica figures used in the British Gas case are Group-level disclosures from the
  receivables note (billed receivables coverage and credit losses on downstream energy
  receivables). The 2018 and 2019 reports do not contain them, so the case covers 2019 to 2025.

## Licence and attribution

Source data belongs to Ofgem, ONS and Centrica plc and is reproduced here for academic study.
Ofgem and ONS data are published under the Open Government Licence v3.0.
