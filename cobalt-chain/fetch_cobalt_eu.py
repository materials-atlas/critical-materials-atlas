"""Download the Eurostat responses behind the cobalt study's European tables.

Network. Run by hand; the site build never calls it. No key and no account are needed.

    python cobalt-chain/fetch_cobalt_eu.py --cache DIR [--refresh] [--pause SECONDS]

The cache folder must be OUTSIDE the repository. The script asks, one request at a time:

* Comext, dataset DS-045409, for each customs line in LINES
    - `annual_eu`        EU-27 as one importer and exporter, every partner, 2019 to 2025;
    - `annual_members`   each member state as importer, every partner, 2019 to 2025;
    - `monthly_eu`       EU-27 imports, every partner, each month from January 2019 (one file a year);
    - `monthly_members`  member states as importers, every partner, each month from January 2023
                         (lines in MONTHLY_MEMBERS only);
* PRODCOM, datasets DS-059358 (product list to 2024) and DS-059367 (list from 2025), for the codes in
  PRODCOM: sold production, exports and imports with flags, every reporting country;
* the Combined Nomenclature text file.

A response already in the cache is not requested again unless --refresh is given. Every request is
logged in `requests.log`; a refused or empty response is logged and skipped, not retried.
`pull_cobalt_tables.py` turns the cached responses into the small tables in `data/`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
CN_FILE = ("https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_METADATA/"
           "CLASSIFICATIONS_AND_RELATIONS/CLASSIFICATIONS/ENGLISH/CN.txt")
USER_AGENT = "python-statistics-download/1.0"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
TRADE = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")
PRODCOM_INDICATORS = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
                      "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")
YEARS = [str(y) for y in range(2019, 2026)]
LAST_MONTH = "2026-09"
# CN8 line: first year it is valid in the window
LINES = {"26050000": 2019, "28220000": 2019, "81052000": 2019, "81053000": 2019, "81059000": 2019,
         "28332930": 2019, "28273930": 2019, "75011000": 2019, "75012000": 2019, "28419040": 2026}
MONTHLY_MEMBERS = ("81052000", "28220000", "81053000", "28332930")
PRODCOM = {"DS-059358": (["07291905", "20121930", "20133134", "20134162", "20134214", "20134396", "24453035",
                          "24453036", "24453027", "38322901", "24451210", "24451220"], [str(y) for y in range(2019, 2025)]),
           "DS-059367": (["07290905", "20121302", "20133134", "20134162", "20134214", "20134396", "24453035",
                          "24453036", "38212601", "24451210", "24451220"], ["2025"])}


def months(first_year, first_month_year=2019):
    out = []
    for year in range(max(first_year, first_month_year), int(LAST_MONTH[:4]) + 1):
        out.append([f"{year}-{m:02d}" for m in range(1, 13) if f"{year}-{m:02d}" <= LAST_MONTH])
    return out


def plan():
    todo = [("metadata/CN.txt", CN_FILE)]
    for code, first in LINES.items():
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": TRADE}
        years = [y for y in YEARS if int(y) >= first]
        if years:
            q = urlencode({**base, "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"), "time": years}, doseq=True)
            todo.append((f"comext/{code}_annual_eu.json", f"{API}DS-045409?{q}"))
            q = urlencode({**base, "freq": "A", "reporter": MEMBERS, "flow": "1", "time": years}, doseq=True)
            todo.append((f"comext/{code}_annual_members.json", f"{API}DS-045409?{q}"))
        for chunk in months(first):
            q = urlencode({**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "time": chunk}, doseq=True)
            todo.append((f"comext/{code}_monthly_eu_{chunk[0][:4]}.json", f"{API}DS-045409?{q}"))
        if code in MONTHLY_MEMBERS:
            for chunk in months(first, 2023):
                q = urlencode({**base, "freq": "M", "reporter": MEMBERS, "flow": "1", "time": chunk}, doseq=True)
                todo.append((f"comext/{code}_monthly_members_{chunk[0][:4]}.json", f"{API}DS-045409?{q}"))
    # Finland's imports from the DR Congo: every product line, by year (to see what is published below the total),
    # and the all-products total by month (the confidential remainder is counted only there)
    for year in YEARS:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": "FI", "partner": "CD", "flow": "1",
                       "time": year, "indicators": TRADE}, doseq=True)
        todo.append((f"comext/all_products_FI_from_CD_{year}.json", f"{API}DS-045409?{q}"))
    for chunk in months(2019):
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "product": "TOTAL", "reporter": MEMBERS + ["EU27_2020"],
                       "partner": "CD", "flow": "1", "time": chunk, "indicators": TRADE}, doseq=True)
        todo.append((f"comext/TOTAL_from_CD_monthly_{chunk[0][:4]}.json", f"{API}DS-045409?{q}"))
    for dataset, (codes, years) in PRODCOM.items():
        for code in codes:
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code,
                           "indicators": PRODCOM_INDICATORS, "time": years}, doseq=True)
            todo.append((f"prodcom/{dataset}_{code}.json", f"{API}{dataset}?{q}"))
    return todo


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--cache", required=True, help="cache folder outside the repository")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--pause", type=float, default=1.0)
    parser.add_argument("--timeout", type=float, default=180.0)
    args = parser.parse_args(argv)
    cache = Path(args.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    log = (cache / "requests.log").open("a", encoding="utf-8")
    made = 0
    for name, url in plan():
        target = cache / name
        if target.exists() and not args.refresh:
            continue
        if made:
            time.sleep(args.pause)
        made += 1
        record = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url}
        try:
            with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=args.timeout) as response:
                body = response.read()
            ok = len(body) > 0
            if name.endswith(".json"):
                data = json.loads(body)
                ok = isinstance(data, dict) and "value" in data and "dimension" in data
                record["updated"] = data.get("updated") if isinstance(data, dict) else None
            record["result"] = "ok" if ok else "not delivered: " + body[:200].decode("utf-8", "replace")
            if ok:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(body)
        except HTTPError as error:
            record["result"] = f"refused: HTTP {error.code} {error.read()[:200].decode('utf-8', 'replace')}"
        except (URLError, TimeoutError, OSError, ValueError) as error:
            record["result"] = f"failed: {error}"
        log.write(json.dumps(record) + "\n")
        log.flush()
        print(name, record["result"][:80])
    print(f"{made} requests made")


if __name__ == "__main__":
    main()
