"""Download Ofgem debt and arrears indicators and the energy debt-related costs file.

The debt and arrears page renders its charts with Everviz. Each chart's raw data is
embedded as a CSV string in the chart's inject script, so we read that directly
instead of scraping images.
"""
import json
import re

from common import RAW, fetch, log_file

DEBT_PAGE = "https://www.ofgem.gov.uk/data/debt-and-arrears-indicators"
COSTS_PAGE = "https://www.ofgem.gov.uk/data/energy-debt-related-costs-data-october-2018-june-2026"
EVERVIZ = "https://app.everviz.com/inject/{}/"

# Charts needed for the proposal. Others on the page are saved too for completeness.
SLUGS = {
    "Total financial value of domestic customer debt and arrears (existing for more than 91 days)": "total_debt_and_arrears",
    "Number of accounts in arrears where there is no arrangement to repay the debt": "accounts_in_arrears",
    "Average debt level where there is no arrangement to repay the debt (arrears)": "average_arrears",
}


def slugify(title):
    if title in SLUGS:
        return SLUGS[title]
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:60]


def download_indicators():
    html = fetch(DEBT_PAGE).content.decode("utf-8")
    ids = re.findall(r'id="highcharts-([A-Za-z0-9_-]+)"', html)
    titles = [t.strip() for t in re.findall(r'<div class="text-fl-lg mb-fl-sm">\s*<span>(.*?)</span>', html, re.S)]
    assert len(ids) == len(titles), "chart ids and titles are out of step"
    out = RAW / "ofgem_debt_arrears"
    out.mkdir(parents=True, exist_ok=True)
    (out / "page_snapshot.html").write_bytes(html.encode("utf-8"))
    log_file(out / "page_snapshot.html", "Debt and arrears indicators page", "Ofgem", DEBT_PAGE, "HTML snapshot listing the charts")
    for chart_id, title in zip(ids, titles):
        script = fetch(EVERVIZ.format(chart_id)).content.decode("utf-8")
        start = script.index("var options = ") + len("var options = ")
        opts, _ = json.JSONDecoder().raw_decode(script[start:])
        csv_text = opts["data"]["csv"]
        caption = re.sub("<[^>]+>", "", opts.get("caption", {}).get("text", ""))
        path = out / f"{slugify(title)}.csv"
        path.write_text(csv_text, encoding="utf-8", newline="")
        log_file(path, title, "Ofgem (Everviz chart data)", EVERVIZ.format(chart_id), caption.strip())
        print("saved", path.name, len(csv_text.splitlines()) - 1, "rows")


def download_costs():
    html = fetch(COSTS_PAGE).content.decode("utf-8")
    link = re.search(r'href="(/sites/default/files/[^"]+\.xlsx)"', html).group(1)
    url = "https://www.ofgem.gov.uk" + link
    path = RAW / "ofgem_debt_related_costs" / link.rsplit("/", 1)[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fetch(url).content)
    log_file(path, "Energy debt-related costs data (Oct 2018 to Jun 2026)", "Ofgem", url, f"Linked from {COSTS_PAGE}")
    print("saved", path.name)


if __name__ == "__main__":
    download_indicators()
    download_costs()
