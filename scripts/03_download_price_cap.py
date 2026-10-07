"""Download Ofgem's default tariff cap level workbook.

The workbook's '1b Historical level tables' sheet carries the cap broken into
allowance components (including DRC, the debt-related costs allowance and AA, the
additional allowances) for each cap period, which gives us the price cap controls.
"""
import re

from common import RAW, fetch, log_file

PAGE = ("https://www.ofgem.gov.uk/energy-regulation/domestic-and-non-domestic/"
        "energy-pricing-rules/energy-price-cap/energy-price-cap-default-tariff-levels")


def main():
    html = fetch(PAGE).content.decode("utf-8")
    link = re.search(r'href="(/sites/default/files/[^"]*Default-tariff-cap-level-v[^"]+\.xlsx)"', html).group(1)
    url = "https://www.ofgem.gov.uk" + link
    out = RAW / "ofgem_price_cap"
    out.mkdir(parents=True, exist_ok=True)
    target = out / link.rsplit("/", 1)[1]
    target.write_bytes(fetch(url).content)
    log_file(target, "Default tariff cap levels and allowance components, by cap period", "Ofgem", url,
             f"Linked from {PAGE}")
    print("saved", target.name)


if __name__ == "__main__":
    main()
