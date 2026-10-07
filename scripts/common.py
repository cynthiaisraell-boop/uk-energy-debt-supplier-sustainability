"""Shared helpers for the data collection scripts."""
import csv
import datetime as dt
import hashlib
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
LOG = ROOT / "DATA_LOG.csv"
HEADERS = {"User-Agent": "Mozilla/5.0 (academic research; BUSI1783 proposal)"}
LOG_FIELDS = ["file", "series", "source", "url", "access_date", "sha256", "note"]


def fetch(url, **kwargs):
    """GET a URL with a browser-like user agent and fail loudly on errors."""
    resp = requests.get(url, headers=HEADERS, timeout=60, **kwargs)
    resp.raise_for_status()
    return resp


def log_file(path, series, source, url, note=""):
    """Append one row to DATA_LOG.csv, replacing any earlier row for the same file."""
    path = Path(path)
    rel = path.relative_to(ROOT).as_posix()
    row = {
        "file": rel,
        "series": series,
        "source": source,
        "url": url,
        "access_date": dt.date.today().isoformat(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "note": note,
    }
    rows = []
    if LOG.exists():
        with LOG.open(newline="", encoding="utf-8") as fh:
            rows = [r for r in csv.DictReader(fh) if r["file"] != rel]
    rows.append(row)
    rows.sort(key=lambda r: r["file"])
    with LOG.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=LOG_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
