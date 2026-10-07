"""Download Centrica annual reports (2018 to 2025) and the 2026 interim results.

URLs were taken from Centrica's investor relations pages (see DATA_LOG.csv for the
page each file is linked from and the access date).
"""
from common import RAW, fetch, log_file

IR = "https://www.centrica.com/investors/results-reports-and-presentations/"
BASE = "https://www.centrica.com"

REPORTS = [
    # (file name, description, path, page it is linked from)
    ("annual_report_2018.pdf", "Centrica Annual Report 2018", "/media/mcom2jpj/annual_report_2018.pdf", IR + "results-reports-and-presentations/2019/"),
    ("annual_report_2019.pdf", "Centrica Annual Report and Accounts 2019", "/media/dopfimm4/annual-report-and-accounts-2019.pdf", IR + "results-reports-and-presentations/2020/"),
    ("annual_report_2020.pdf", "Centrica Annual Report 2020", "/media/ouooob4p/centrica-ar2020.pdf", IR + "results-reports-and-presentations/2021/"),
    ("annual_report_2021.pdf", "Centrica Annual Report 2021", "/media/vupbqrvg/centrica-annual-report-2021.pdf", IR + "results-reports-and-presentations/2022/"),
    ("annual_report_2022.pdf", "Centrica Annual Report and Accounts 2022", "/media/lj2nlycx/centrica-annual-report-and-accounts-2022.pdf", IR + "results-reports-and-presentations/2023/"),
    ("annual_report_2023.pdf", "Centrica Annual Report 2023", "/media/op3lyz33/centrica-annual-report-2023.pdf", IR + "results-reports-and-presentations/2024/"),
    ("annual_report_2024.pdf", "Centrica Annual Report and Accounts 2024", "/media/2pjoazw0/annual-report-and-accounts-2024-untagged.pdf", IR + "results-reports-and-presentations/2025/"),
    ("annual_report_2025.pdf", "Centrica Annual Report and Accounts 2025", "/media/ckfb0qxj/annual-report-and-accounts-2025-untagged.pdf", "https://www.centrica.com/investors/annual-report-2025/"),
    ("interim_results_2026.pdf", "Centrica 2026 Interim Results announcement", "/media/5ynb1icj/centrica-plc-2026-interim-results-announcement.pdf", IR),
]


def main():
    out = RAW / "centrica"
    out.mkdir(parents=True, exist_ok=True)
    for name, desc, path, page in REPORTS:
        url = BASE + path
        target = out / name
        target.write_bytes(fetch(url).content)
        log_file(target, desc, "Centrica plc", url, f"Linked from {page}")
        print("saved", name, round(target.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
