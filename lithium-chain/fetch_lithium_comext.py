"""Download the Eurostat responses behind the lithium note's European tables.

Network. Run by hand from the repository root; the site build never calls it. No key and no account.

    python lithium-chain/fetch_lithium_comext.py --cache DIR [--last YYYYMM] [--pause SECONDS]

The cache folder must be outside the repository. The script asks, one request at a time:

* Comext, dataset DS-045409, monthly, every partner, January 2019 to the last month given, a year per
  request, for each customs line below (only in the years the line is valid):
    - the EU-27 as one reporter, imports and exports (flows 1 and 2);
    - each of the 27 member states as reporter, imports and exports;
* PRODCOM, datasets DS-059358 (product list to 2024) and DS-059367 (list in use from 2025), sold
  production, exports and imports with their flags, every reporting country;
* the Combined Nomenclature text file and the supplementary-unit files, to read each line's legal text.

A response already in the cache is not requested again. A request that fails is reported and skipped;
nothing else is tried in its place. `pull_lithium_data.py` turns the cached responses into the small
tables in `data/`.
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
BASE = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
FILES = "https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_METADATA/CLASSIFICATIONS_AND_RELATIONS/"
METADATA = {"CN.txt": FILES + "CLASSIFICATIONS/ENGLISH/CN.txt", "SU.txt": FILES + "CLASSIFICATIONS/ENGLISH/SU.txt",
            "CN8-SU.txt": FILES + "RELATIONS/CN8-SU.txt"}
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
# customs line: (first year, last year) of validity used here
LINES = {
    "25309000": (2019, 2022),   # basket: other mineral substances n.e.s.; held lithium minerals until 2022
    "25309040": (2023, 2026),   # lithium minerals (spodumene, petalite, lepidolite ...), a line of its own from 2023
    "28369100": (2019, 2026),   # lithium carbonates
    "28252000": (2019, 2026),   # lithium oxide and hydroxide
    "28051990": (2019, 2026),   # alkali metals other than sodium (lithium metal among them)
    "28419040": (2026, 2026),   # lithium nickel manganese cobalt oxides, a line of its own from 2026
    "28429020": (2026, 2026),   # lithium iron phosphate, a line of its own from 2026
}
PRODCOM = {
    "DS-059358": (["20134350", "20134351", "20134352", "20121955"], list(range(2019, 2025))),
    "DS-059367": (["20134351", "20134352", "20132500"], [2025]),
}
PRODCOM_INDICATORS = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
                      "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")
AGENT = {"User-Agent": "python-statistics-download/1.0", "Accept": "application/json, text/plain, */*"}


def months(year, last):
    return [f"{year}-{m:02d}" for m in range(1, 13) if f"{year}{m:02d}" <= last]


def get(url, timeout=180):
    with urlopen(Request(url, headers=AGENT), timeout=timeout) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    parser.add_argument("--last", default="202610", help="last month, YYYYMM")
    parser.add_argument("--pause", type=float, default=1.5)
    args = parser.parse_args()
    cache = Path(args.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    for sub in ("metadata", "comext", "prodcom"):
        (cache / sub).mkdir(parents=True, exist_ok=True)
    log = (cache / "requests.log").open("a", encoding="utf-8", newline="\n")
    jobs = [(cache / "metadata" / name, url, False) for name, url in METADATA.items()]
    for code, (first, last) in LINES.items():
        for year in range(first, min(last, int(args.last[:4])) + 1):
            periods = months(year, args.last)
            if not periods:
                continue
            # the 27 member states in one request for a whole year are refused as too large (HTTP 413):
            # they are asked a quarter at a time, unless a whole-year response is already in the cache
            chunks = [("EU27_2020", f"{code}_EU27_2020_{year}.json", periods)]
            if not (cache / "comext" / f"{code}_MEMBERS_{year}.json").exists():
                for q in range(4):
                    part = [p for p in periods if (int(p[5:]) - 1) // 3 == q]
                    if part:
                        chunks.append(("MEMBERS", f"{code}_MEMBERS_{year}Q{q + 1}.json", part))
            for reporter, name, part in chunks:
                query = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "flow": ("1", "2"), "product": code,
                                   "reporter": MEMBERS if reporter == "MEMBERS" else reporter,
                                   "indicators": ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY"),
                                   "time": part}, doseq=True)
                jobs.append((cache / "comext" / name, f"{BASE}DS-045409?{query}", True))
    for dataset, (codes, years) in PRODCOM.items():
        for code in codes:
            query = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_INDICATORS,
                               "time": [str(y) for y in years]}, doseq=True)
            jobs.append((cache / "prodcom" / f"{dataset}_{code}.json", f"{BASE}{dataset}?{query}", True))
    for target, url, is_json in jobs:
        if target.exists():
            continue
        record = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "file": target.name, "url": url}
        try:
            body = get(url)
            if is_json:
                data = json.loads(body)
                if "value" not in data:
                    record["result"] = "no data set: " + body[:200].decode("utf-8", "replace")
                    print(record["result"], target.name)
                    log.write(json.dumps(record) + "\n")
                    continue
                record.update(result="ok", cells=len(data["value"]), updated=data.get("updated"))
            else:
                record.update(result="ok", bytes=len(body))
            target.write_bytes(body)
            print("ok", target.name, record.get("cells", record.get("bytes")), record.get("updated", ""), flush=True)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            record["result"] = f"failed: {error}"
            print("failed", target.name, error, flush=True)
        log.write(json.dumps(record) + "\n")
        log.flush()
        time.sleep(args.pause)


if __name__ == "__main__":
    main()
