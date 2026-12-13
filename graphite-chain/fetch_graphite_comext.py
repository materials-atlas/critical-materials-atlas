"""Download the Eurostat responses behind the graphite note's European tables.

Network. Run by hand; the site build never calls it. No key and no account are needed.

    python graphite-chain/fetch_graphite_comext.py --cache DIR [--pause SECONDS]

The cache folder must be OUTSIDE the repository. One request at a time, with a pause between requests. A response
already in the cache is not requested again. Every request is logged to `requests.log` in the cache (one JSON object
per line); a request that is refused or fails is logged and skipped, and nothing is tried in its place.

Requests (Comext dataset DS-045409, CN8; PRODCOM datasets DS-059358 and DS-059367):

* `M_<line>_<first month>`  EU-27 imports from every partner, by month, January 2019 to the latest month;
* `S_<line>_<first month>`  each member state's imports from China and from outside the EU, by month;
* `A_<line>`                EU-27 imports and exports, every partner, by year 2019 to 2025;
* `AS_<line>`               each member state's imports and exports, every partner, by year 2019 to 2025;
* `P_<dataset>_<code>`      PRODCOM sold production, exports and imports, every reporting country, by year.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
USER_AGENT = "python-statistics-download/1.0"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
IND = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")
PRODCOM_IND = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE", "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")
LAST_MONTH = "2026-11"   # months not yet published are simply absent from the responses

# CN8 line -> (first month valid, last month valid), from the Combined Nomenclature validity dates
LINES = {
    "25041000": ("2019-01", "2026-12"),   # natural graphite in powder or in flakes
    "25049000": ("2019-01", "2026-12"),   # natural graphite, other
    "38011000": ("2019-01", "2025-12"),   # artificial graphite (split on 1 January 2026)
    "38011010": ("2026-01", "2026-12"),   # artificial graphite powders, ash 0.05% or less
    "38011090": ("2026-01", "2026-12"),   # artificial graphite, other
    "38012010": ("2019-01", "2026-12"),   # colloidal graphite in oil; semi-colloidal graphite
    "38012090": ("2019-01", "2026-12"),   # colloidal graphite, other
    "38013000": ("2019-01", "2026-12"),   # carbonaceous pastes for electrodes
    "38019000": ("2019-01", "2026-12"),   # preparations based on graphite or carbon, semi-manufactures
    "85451100": ("2019-01", "2026-12"),   # electrodes for electric furnaces
    "85451900": ("2019-01", "2026-12"),   # other electrodes of graphite or carbon
    "68151090": ("2019-01", "2021-12"),   # articles of graphite or carbon, non-electrical (to 2021)
    "68151900": ("2022-01", "2026-12"),   # articles of graphite or carbon, non-electrical (from 2022)
}
MEMBER_MONTHLY = ("25041000", "38011000", "38011010", "38011090", "85451100")
MEMBER_ANNUAL = ("25041000", "25049000", "38011000", "85451100")
PRODCOM = (("DS-059358", "08992910"), ("DS-059367", "08992310"), ("DS-059358", "23991400"), ("DS-059367", "23991400"),
           ("DS-059358", "27901330"), ("DS-059367", "27901330"), ("DS-059358", "27901350"), ("DS-059367", "27901350"),
           ("DS-059358", "27901370"), ("DS-059367", "27901370"))
PRODCOM_YEARS = {"DS-059358": [str(y) for y in range(2019, 2025)], "DS-059367": [str(y) for y in range(2019, 2026)]}


def months(first, last):
    y, m = (int(x) for x in first.split("-"))
    out = []
    while f"{y}-{m:02d}" <= last:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def window(code):
    first, last = LINES[code]
    return [p for p in months(first, last) if p <= LAST_MONTH]


def plan():
    reqs = []
    for code in LINES:
        ts = window(code)
        for i in range(0, len(ts), 24):
            chunk = ts[i:i + 24]
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": "EU27_2020", "flow": "1",
                           "product": code, "indicators": IND, "time": chunk}, doseq=True)
            reqs.append((f"M_{code}_{chunk[0]}.json", API + "DS-045409?" + q))
        years = sorted({p[:4] for p in ts if p[:4] <= "2025"})
        if years:
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"),
                           "product": code, "indicators": IND, "time": years}, doseq=True)
            reqs.append((f"A_{code}.json", API + "DS-045409?" + q))
    for code in MEMBER_MONTHLY:
        ts = window(code)
        for i in range(0, len(ts), 24):
            chunk = ts[i:i + 24]
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": MEMBERS, "partner": ("CN", "EXT_EU27_2020"),
                           "flow": "1", "product": code, "indicators": IND, "time": chunk}, doseq=True)
            reqs.append((f"S_{code}_{chunk[0]}.json", API + "DS-045409?" + q))
    for code in MEMBER_ANNUAL:
        years = sorted({p[:4] for p in window(code) if p[:4] <= "2025"})
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": MEMBERS, "flow": ("1", "2"),
                       "product": code, "indicators": IND, "time": years}, doseq=True)
        reqs.append((f"AS_{code}.json", API + "DS-045409?" + q))
    for dataset, code in PRODCOM:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_IND,
                       "time": PRODCOM_YEARS[dataset]}, doseq=True)
        reqs.append((f"P_{dataset}_{code}.json", API + dataset + "?" + q))
    return reqs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--cache", required=True, help="cache folder outside the repository")
    parser.add_argument("--pause", type=float, default=1.5)
    args = parser.parse_args(argv)
    cache = Path(args.cache).resolve()
    if Path(__file__).resolve().parent.parent in cache.parents:
        raise SystemExit("the cache folder must be outside the repository")
    cache.mkdir(parents=True, exist_ok=True)
    log = cache / "requests.log"
    made = 0
    for name, url in plan():
        target = cache / name
        if target.exists():
            continue
        if made:
            time.sleep(args.pause)
        made += 1
        rec = {"file": name, "url": url, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
        try:
            with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=180) as r:
                body = r.read()
            d = json.loads(body)
            if isinstance(d, dict) and "value" in d and "dimension" in d:
                target.write_bytes(body)
                rec.update(result="ok", cells=len(d["value"]), updated=d.get("updated"))
            else:
                rec.update(result="no dataset", head=body[:300].decode("utf-8", "replace"))
        except HTTPError as e:
            rec.update(result=f"HTTP {e.code}", head=e.read()[:300].decode("utf-8", "replace"))
        except (URLError, OSError, ValueError) as e:
            rec.update(result="failed", head=str(e)[:300])
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(name, rec["result"], rec.get("cells", ""), flush=True)
    print("done, requests made:", made)


if __name__ == "__main__":
    sys.exit(main())
