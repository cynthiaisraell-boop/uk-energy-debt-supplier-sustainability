"""Download macroeconomic control series from the ONS time series generator.

Each series is requested as CSV from the public ONS endpoint. A short pause
between calls and a retry loop keep us inside the site's rate limit.
"""
import time

from common import RAW, fetch, log_file

BASE = "https://www.ons.gov.uk/generator?format=csv&uri=/{}"

# (file stem, series description, ONS path)
SERIES = [
    ("cpi_index_d7bt", "CPI index, all items, 2015=100 (monthly)",
     "economy/inflationandpriceindices/timeseries/d7bt/mm23"),
    ("cpi_annual_rate_d7g7", "CPI annual rate, all items, % (monthly)",
     "economy/inflationandpriceindices/timeseries/d7g7/mm23"),
    ("unemployment_rate_mgsx", "Unemployment rate, 16+, seasonally adjusted, % (monthly, 3-month rolling)",
     "employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/mgsx/lms"),
    ("gdp_qoq_growth_ihyq", "GDP quarter-on-quarter growth, CVM SA, %",
     "economy/grossdomesticproductgdp/timeseries/ihyq/qna"),
    ("gdp_level_ybha", "GDP at market prices, CVM SA, GBP million (quarterly)",
     "economy/grossdomesticproductgdp/timeseries/ybha/qna"),
]


def get_with_retry(url, tries=5, wait=20):
    for attempt in range(tries):
        resp = fetch(url)
        text = resp.content.decode("utf-8", errors="replace")
        if text.lstrip().startswith('"Title"'):
            return resp.content
        print(f"  rate limited or unexpected reply (attempt {attempt + 1}), waiting {wait}s")
        time.sleep(wait)
    raise RuntimeError(f"could not fetch {url}")


def main():
    out = RAW / "ons"
    out.mkdir(parents=True, exist_ok=True)
    for stem, desc, path in SERIES:
        url = BASE.format(path)
        content = get_with_retry(url)
        target = out / f"{stem}.csv"
        target.write_bytes(content)
        log_file(target, desc, "Office for National Statistics", url)
        print("saved", target.name)
        time.sleep(5)


if __name__ == "__main__":
    main()
