"""Download the Eurostat Comext responses behind the defence note's gallium, germanium and antimony tables.

Network. Run by hand from the repository root; the site build never calls it. No key and no account.

    python defence-chain/fetch_defence_comext.py --cache DIR

The cache folder must be outside the repository. For each customs line below the script asks Comext
(dataset DS-045409) for monthly imports, every partner, from January 2022 to the last month given:
once for the EU-27 as one importer, and once for each of the 27 member states (gallium and germanium
only). Requests are made one at a time, a year per request, and a response already in the cache is not
requested again. A request that fails is reported and skipped; nothing else is tried in its place.
`pull_defence_tables.py` turns the cached responses into the small tables in `data/`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
LINES = {
    "81129289": "Unwrought gallium; gallium powders",
    "81129295": "Unwrought germanium; germanium powders",
    "28258000": "Antimony oxides",
    "28309011": "Sulphides of calcium, of antimony or of iron",
    "81101000": "Unwrought antimony; antimony powders",
    "26171000": "Antimony ores and concentrates",
}
BY_MEMBER = ("81129289", "81129295")


def months(year, last):
    out = [f"{year}{m:02d}" for m in range(1, 13)]
    return [m for m in out if m <= last]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    parser.add_argument("--last", default="202609", help="last month, YYYYMM")
    parser.add_argument("--pause", type=float, default=1.5)
    args = parser.parse_args()
    cache = Path(args.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    jobs = []
    for code in LINES:
        for year in range(2022, int(args.last[:4]) + 1):
            jobs.append((code, "EU27_2020", year))
            if code in BY_MEMBER:
                jobs.append((code, "MEMBERS", year))
    for code, reporter, year in jobs:
        target = cache / f"{code}_{reporter}_{year}.json"
        if target.exists():
            continue
        periods = [f"{m[:4]}-{m[4:]}" for m in months(year, args.last)]
        query = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "flow": "1", "product": code,
                           "reporter": MEMBERS if reporter == "MEMBERS" else reporter,
                           "indicators": ("VALUE_IN_EUROS", "QUANTITY_IN_100KG"), "time": periods}, doseq=True)
        url = f"{API}?{query}"
        try:
            with urlopen(Request(url, headers={"User-Agent": "python-statistics-download/1.0"}), timeout=180) as r:
                body = r.read()
            data = json.loads(body)
            if "value" not in data:
                print("no data set:", code, reporter, year, body[:200])
                continue
            target.write_bytes(body)
            print("ok", code, reporter, year, len(data["value"]), "cells", data.get("updated"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            print("failed", code, reporter, year, error)
        time.sleep(args.pause)


if __name__ == "__main__":
    main()
