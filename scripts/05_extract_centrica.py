"""Pull bad-debt and receivables lines out of the Centrica annual report PDFs.

A fast pypdf pass first finds the pages that mention bad debt, impairment of receivables
or billed receivables. pdfplumber then reads only those pages, which keeps the run time
sensible on 400-page reports. Each matching line is saved with its page number. The output is a candidate list
that is checked by hand when the final dataset is built, so every figure used later
can be traced to a report and page.
"""
import csv
import re
import sys

import pdfplumber
from pypdf import PdfReader

from common import RAW, ROOT

KEYWORDS = re.compile(r"bad debt|doubtful debt|impairment of (trade )?receivables|billed receivables|expected credit loss", re.I)
OUT = ROOT / "data" / "interim"


def candidate_pages(pdf_path):
    """Zero-based indexes of pages whose raw text mentions any keyword."""
    reader = PdfReader(pdf_path)
    hits = []
    for idx, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        if KEYWORDS.search(text):
            hits.append(idx)
    return hits


def scan(pdf_path):
    rows = []
    pages = candidate_pages(pdf_path)
    with pdfplumber.open(pdf_path) as pdf:
        for idx in pages:
            text = pdf.pages[idx].extract_text() or ""
            for line in text.splitlines():
                if KEYWORDS.search(line):
                    rows.append((idx + 1, line.strip()))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    targets = sorted((RAW / "centrica").glob("*.pdf"))
    if len(sys.argv) > 1:
        targets = [t for t in targets if any(a in t.name for a in sys.argv[1:])]
    for pdf_path in targets:
        rows = scan(pdf_path)
        target = OUT / f"{pdf_path.stem}_bad_debt_lines.csv"
        with target.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["source_file", "page", "line"])
            for page_no, line in rows:
                writer.writerow([pdf_path.name, page_no, line])
        print(pdf_path.name, len(rows), "matching lines")


if __name__ == "__main__":
    main()
