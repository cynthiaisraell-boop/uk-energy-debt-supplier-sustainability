# Customer energy debt and supplier financial sustainability in the UK energy market

Data collection repository for the BUSI1783 Business Analytics research proposal (Assessment 1).
The project looks at how customer energy debt relates to supplier debt-related costs across the
GB market, with British Gas (Centrica) as a descriptive case study.

This repository holds the raw data, the scripts that fetch it, a short feasibility check, and
the scripts that build the quarterly analysis dataset and test each series for unit roots.

## What is in the repository

| Path | Contents |
|---|---|
| `scripts/` | Python scripts that download and read every source, run in numbered order |
| `data/raw/` | Every file exactly as downloaded, never edited by hand |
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
```

Scripts 01 to 05 download data and need an internet connection. Scripts 06 to 09 only
read the stored raw files, so anyone can rerun them offline.

| Script | Output |
|---|---|
| `07_map_cap_periods.py` | `data/interim/cap_periods.csv` (cap allowance components by cap period) and `data/interim/cap_quarters.csv` (each calendar quarter mapped to its cap period) |
| `08_build_quarterly_dataset.py` | `data/processed/quarterly_dataset.csv` (31 quarters, 2018Q4 to 2026Q2) and `data/processed/variable_dictionary.csv` |
| `09_unit_root_tests.py` | `results/tables/unit_root_tests.csv` and `results/tables/unit_root_summary.md` (ADF and KPSS on every continuous variable, levels and first differences) |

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
- Until June 2025 the price cap workbook does not show the debt-related cost allowance as its
  own line, because debt costs sat inside the operating cost allowance. A separate line starts
  in July 2025. The temporary £28 debt allowance (April 2024 to June 2025) comes from Ofgem's
  November 2026 decision, para 1.8.
- Centrica reports annually and at the half year, so British Gas figures give at most 8 annual
  observations for 2018 to 2025. They are used descriptively, not in a regression.
- The Ofgem price cap passes efficient debt costs through to customer bills, so cap-related
  controls are needed in any model.

## Licence and attribution

Source data belongs to Ofgem, ONS and Centrica plc and is reproduced here for academic study.
Ofgem and ONS data are published under the Open Government Licence v3.0.
