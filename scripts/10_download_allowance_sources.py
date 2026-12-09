"""Download the Ofgem PDFs behind data/manual/ofgem_debt_allowances.csv and check every value.

The debt allowance for April 2022 to June 2025 and the COVID-19 top-ups are published
only in PDF tables and text, which cannot be parsed reliably. They were therefore typed
by hand into data/manual/ofgem_debt_allowances.csv, with the source of each value.

This script makes that manual step checkable:
  1. it downloads each source PDF into data/raw/ofgem_allowance_sources/ and records
     its URL, access date and SHA-256 checksum in DATA_LOG.csv;
  2. it extracts the text of each PDF and confirms that every value in the manual file
     appears in the PDF it is attributed to. The script stops if any value is missing.

The check confirms that each number is printed in its source. It cannot confirm that
the number was read from the right row or column; that was checked by eye against the
tables cited in the manual file (for example Ofgem 2026e, Table 2.4, "Total DD").
"""
import csv
import re
import sys
from pathlib import Path

from pypdf import PdfReader

from common import RAW, ROOT, fetch, log_file

MANUAL = ROOT / "data" / "manual" / "ofgem_debt_allowances.csv"
OUT = RAW / "ofgem_allowance_sources"

TITLES = {
    "2026-03": "Ofgem (2026e) Consultation: review of historical debt related costs, 25 March 2026",
    "2021/02": "Ofgem (2021a) Decision on the potential impact of COVID-19 on the default tariff cap",
    "2021-08": "Ofgem (2021b) Default tariff cap letter for 1 October 2021",
    "2023-02": "Ofgem (2023c) Decision on the true-up process for COVID-19 costs",
}


def local_name(url):
    return Path(url.split("?")[0]).name.replace("%20", "_")


def pdf_text(path):
    reader = PdfReader(path)
    text = " ".join((page.extract_text() or "") for page in reader.pages)
    return re.sub(r"\s+", " ", text)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with MANUAL.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    texts = {}
    for url in sorted({r["url"] for r in rows}):
        path = OUT / local_name(url)
        if not path.exists():
            path.write_bytes(fetch(url).content)
        title = next(v for k, v in TITLES.items() if k in url)
        log_file(path, title, "Ofgem", url,
                 note="Source of hand-typed values in data/manual/ofgem_debt_allowances.csv")
        texts[url] = pdf_text(path)
        print(f"{path.name}: {len(texts[url]):,} characters")

    missing = []
    for r in rows:
        value = f"{float(r['gbp_per_dual_fuel_customer']):.2f}"
        if not re.search(rf"(?<![\d.]){re.escape(value)}(?!\d)", texts[r["url"]]):
            missing.append((r["quarter"], r["item"], value, r["source"]))
    checked = len(rows) - len(missing)
    print(f"{checked} of {len(rows)} manual values found in their source PDF")
    if missing:
        for m in missing:
            print("NOT FOUND:", *m)
        sys.exit(1)


if __name__ == "__main__":
    main()
