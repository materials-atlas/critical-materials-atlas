"""Download the Eurostat responses behind the gallium note's EU tables.

Network. Run by hand from the repository root; the site build never calls it. No key and no account.

    python gallium-chain/fetch_gallium_comext.py --cache DIR [--last YYYY-MM]

The cache folder must be outside the repository. The script asks, one request at a time with a pause:

* Comext (dataset DS-045409), CN 8112 92 89 "Unwrought gallium; gallium powders", monthly, every
  partner, January 2019 to the last month given: the EU-27 as one importer and exporter, and each of
  the 27 member states as importer (one request a year);
* Comext, annual 2019 to 2025, every partner: the EU-27 (imports and exports) and the member states
  (imports) for the gallium line and for three lines that hold gallium together with other goods:
  CN 8112 92 21 (waste and scrap of six minor metals), CN 3818 00 90 (doped compound wafers other than
  silicon) and CN 8505 11 10 (rare-earth permanent magnets); member states' exports of the gallium line;
* PRODCOM sold production, codes 24.45.30.73 (gallium) and 24.45.30.79 (germanium), every reporting
  country: dataset DS-059358 for 2019 to 2024 and DS-059367 for 2025.

A response already in the cache is not requested again. A request that fails is reported in
`requests.log` and skipped; nothing else is tried in its place. `pull_gallium_tables.py` turns the
cached responses into the small tables in `data/`.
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
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
TRADE = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")
GALLIUM = "81129289"
ANNUAL_LINES = ("81129289", "81129221", "38180090", "85051110")
ANNUAL_YEARS = [str(y) for y in range(2019, 2026)]
PRODCOM = {"DS-059358": [str(y) for y in range(2019, 2025)], "DS-059367": ["2025"]}
PRODCOM_CODES = ("24453073", "24453079")
PRODCOM_INDICATORS = ("PRODVAL", "PVALFLAG", "PRODQNT", "QNTUNIT", "PQNTFLAG", "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")


def months(year, last):
    return [f"{year}-{m:02d}" for m in range(1, 13) if f"{year}-{m:02d}" <= last]


def plan(last):
    jobs = []
    for year in range(2019, int(last[:4]) + 1):
        periods = months(year, last)
        base = {"format": "JSON", "lang": "EN", "freq": "M", "product": GALLIUM, "indicators": TRADE[:2], "time": periods}
        jobs.append((f"m_{GALLIUM}_EU_{year}.json", {**base, "reporter": "EU27_2020", "flow": ("1", "2")}))
        jobs.append((f"m_{GALLIUM}_MEMBERS_{year}.json", {**base, "reporter": MEMBERS, "flow": "1"}))
    for code in ANNUAL_LINES:
        base = {"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": TRADE, "time": ANNUAL_YEARS}
        jobs.append((f"a_{code}_EU.json", {**base, "reporter": "EU27_2020", "flow": ("1", "2")}))
        if code != "85051110":
            jobs.append((f"a_{code}_MEMBERS.json", {**base, "reporter": MEMBERS, "flow": "1"}))
    jobs.append((f"a_{GALLIUM}_MEMBERS_exports.json", {"format": "JSON", "lang": "EN", "freq": "A", "product": GALLIUM,
                                                        "indicators": TRADE[:2], "time": ANNUAL_YEARS, "reporter": MEMBERS, "flow": "2"}))
    out = [(name, f"{API}DS-045409?{urlencode(query, doseq=True)}") for name, query in jobs]
    for dataset, years in PRODCOM.items():
        for code in PRODCOM_CODES:
            query = {"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_INDICATORS, "time": years}
            out.append((f"p_{dataset}_{code}.json", f"{API}{dataset}?{urlencode(query, doseq=True)}"))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    parser.add_argument("--last", default="2026-09", help="last month, YYYY-MM")
    parser.add_argument("--pause", type=float, default=1.5)
    args = parser.parse_args()
    cache = Path(args.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    log = cache / "requests.log"
    for name, url in plan(args.last):
        target = cache / name
        if target.exists():
            continue
        record = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url}
        try:
            with urlopen(Request(url, headers={"User-Agent": "python-statistics-download/1.0"}), timeout=240) as r:
                body = r.read()
            data = json.loads(body)
            if "value" not in data:
                record["result"] = "no data set: " + body[:200].decode("utf-8", "replace")
            else:
                target.write_bytes(body)
                record.update(result="ok", cells=len(data["value"]), updated=data.get("updated"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            record["result"] = f"failed: {error}"
        print(record["file"], record["result"], record.get("cells", ""), flush=True)
        with log.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        time.sleep(args.pause)


if __name__ == "__main__":
    main()
