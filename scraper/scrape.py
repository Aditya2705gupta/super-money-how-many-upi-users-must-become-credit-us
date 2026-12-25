"""Scrape monthly UPI app volumes (from NPCI's app data, as reported by MediaNama and Inc42) into data/live/.

NPCI's own statistics pages are disallowed by robots.txt, so we read the news reports RESEARCH.md cites.
They are prose, so we parse the two sentence shapes they use:
  "<App> processed 403.96 million transactions [worth ₹21,192 Cr] ..."   -> the report month
  "... from 418.74 million in October" / "Its volume ... from 265.07 million in November 2025" -> earlier months
Output: data/live/upi_app_volume.csv, one row per (app, month). No personal data.
Run: .venv/bin/python scraper/scrape.py
"""
import csv
import re
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup

try:
    from scraper import polite
except ImportError:  # run as a script
    import polite

OUT = Path(__file__).resolve().parent.parent / "data" / "live"

# (url, report month). The MediaNama articles are one monthly series; Inc42 adds rupee value and the UPI total.
SOURCES = [
    ("https://www.medianama.com/2026/12/223-phonepe-google-pay-upi-share-november-2026/", "2026-11"),
    ("https://inc42.com/buzz/navi-gains-upi-market-share-in-november-google-pay-and-paytm-slip/", "2026-11"),
    ("https://www.medianama.com/2026/11/223-phonepe-google-pay-upi-share-october-2026/", "2026-10"),
    ("https://www.medianama.com/2026/10/223-phonepe-google-pay-upi-share-sept-2026/", "2026-09"),
]

MONTHS = {m: i for i, m in enumerate(
    "january february march april may june july august september october november december".split(), 1)}
MONTHS.update({m[:3]: i for m, i in list(MONTHS.items())} | {"sept": 9})
UNIT_MN = {"billion": 1000, "bn": 1000, "million": 1, "mn": 1}
APP = r"(super\.money|[A-Z][\w.]*(?: [A-Z][\w.]*)*)"
NUM = r"([\d.,]+) ?(billion|million|Bn|Mn)"
PROCESSED = re.compile(
    APP + r" (?:processed|handled) " + NUM + r" (?:Unified Payments Interface \(UPI\) |UPI )?transactions"
    r"(?: (?:worth|valued at) ₹([\d.,]+) ?(Lakh Cr|Cr))?")
FROM = re.compile(r"from " + NUM + r" in ([A-Z][a-z]+)\.?(?: (\d{4}))?")


def save(name: str, rows: list[dict]) -> Path:
    """Write rows to data/live/<name>.csv with a fetched_at column."""
    if not rows:
        raise SystemExit(f"{name}: no rows scraped; the page may have changed")
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path = OUT / f"{name}.csv"
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[*rows[0].keys(), "fetched_at"])
        w.writeheader()
        w.writerows({**r, "fetched_at": stamp} for r in rows)
    return path


def to_mn(num: str, unit: str) -> float:
    return round(float(num.replace(",", "")) * UNIT_MN[unit.lower()], 2)


def earlier_month(report: str, name: str, year: str | None) -> str | None:
    """'October' in a 2026-11 report -> 2026-10; a month after the report month without a year -> last year."""
    m = MONTHS.get(name.lower())
    if not m:
        return None
    ry, rm = map(int, report.split("-"))
    y = int(year) if year else (ry if m <= rm else ry - 1)
    return f"{y}-{m:02d}"


def value_cr(hit: re.Match):
    if not hit.group(4):
        return ""
    return round(float(hit.group(4).replace(",", "")) * (100000 if hit.group(5) == "Lakh Cr" else 1), 1)


def parse(text: str, report: str, url: str) -> list[dict]:
    rows, app, prev = [], None, ""
    for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z]|super\.money)", text):
        hit = PROCESSED.search(sent)
        if hit:
            app = re.sub(r"^(While|Overall|And|But) ", "", hit.group(1))
            if app == "It":  # "WhatsApp was ... It processed 216 million": the subject of the sentence before
                named = re.match(APP, prev)
                app = named.group(1) if named else None
            app = "UPI total" if app == "UPI" else app
        elif not sent.startswith("Its "):
            app = None  # an "Its ... from X" sentence only belongs to the app named just before it
        prev = sent
        if hit and not app:
            continue
        if hit:
            rows.append({"app": app, "month": report, "txn_mn": to_mn(hit.group(2), hit.group(3)),
                         "value_cr": value_cr(hit), "kind": "reported", "source": url})
        if app:
            for f in FROM.finditer(sent):
                month = earlier_month(report, f.group(3), f.group(4))
                if month:
                    rows.append({"app": app, "month": month, "txn_mn": to_mn(f.group(1), f.group(2)),
                                 "value_cr": "", "kind": "comparison", "source": url})
    return rows


def main() -> None:
    rows = []
    for url, report in SOURCES:
        soup = BeautifulSoup(polite.get(url).content, "html.parser")  # bytes: let bs4 read the charset
        body = soup.find("article") or soup
        got = [r for p in body.find_all(["p", "li"])
               for r in parse(re.sub(r"\s+", " ", p.get_text(" ", strip=True)), report, url)]
        print(f"{url}: {len(got)} figures")
        rows += got
    # One row per (app, month): prefer the month's own report over a later article's comparison figure.
    best: dict[tuple, dict] = {}
    for r in rows:
        k = (r["app"], r["month"])
        old = best.get(k)
        if old is None or (old["kind"] == "comparison" and r["kind"] == "reported") or (not old["value_cr"] and r["value_cr"] and r["kind"] == old["kind"]):
            best[k] = {**r, "value_cr": r["value_cr"] or (old or {}).get("value_cr", "")}
    out = sorted(best.values(), key=lambda r: (r["app"].lower(), r["month"]))
    assert any(r["app"] == "super.money" and r["month"] == "2026-11" for r in out), "super.money Nov 2026 missing"
    print(save("upi_app_volume", out), len(out), "rows")


if __name__ == "__main__":
    main()
