"""Download the Eurostat Comext and PRODCOM responses behind the antimony note's European tables.

Network. Run by hand from the repository root; the site build never calls it. No key and no account.

    python antimony-chain/fetch_antimony_comext.py --cache DIR [--last 202609]

The cache folder must be outside the repository. For each customs line below the script asks Comext
(dataset DS-045409):

* `annual_eu`       EU-27 as one reporter, every partner, imports and exports, 2019 to 2025;
* `annual_members`  each of the 27 member states, every partner, imports and exports, 2019 to 2025;
* `monthly_eu`      EU-27 imports, every partner, one request per year, January 2019 to the last month;
* `monthly_members` each member state's imports, every partner, January 2023 to the last month
                    (unwrought metal and oxides only).

and PRODCOM (DS-059358 for 2019 to 2024, DS-059367 for 2025) for the antimony product codes, every
reporting country, and the Comext classification file CN.txt. Requests are made one at a time; a
response already in the cache is not requested again. A request that fails is reported and skipped;
nothing else is tried in its place. `pull_antimony_tables.py` turns the cached responses into the
small tables in `data/`.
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
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
CN_FILE = ("https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_METADATA/"
           "CLASSIFICATIONS_AND_RELATIONS/CLASSIFICATIONS/ENGLISH/CN.txt")
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
LINES = {
    "26171000": "Antimony ores and concentrates",
    "28258000": "Antimony oxides",
    "81101000": "Unwrought antimony; antimony powders",
    "81102000": "Antimony waste and scrap",
    "81109000": "Articles of antimony, n.e.s.",
    "28309011": "Sulphides of calcium, of antimony or of iron",
    "26209100": "Slag, ash and residues, containing antimony, beryllium, cadmium, chromium or their mixtures",
    "78019100": "Unwrought lead, containing by weight antimony as the principal other element",
}
MONTHLY_MEMBERS = ("81101000", "28258000")
YEARS = range(2019, 2026)
INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")
PRODCOM = {"DS-059358": (["20121975", "24453045", "07291945"], [str(y) for y in range(2019, 2025)]),
           "DS-059367": (["20121307", "24453045", "07290945"], ["2025"])}
PRODCOM_INDICATORS = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
                      "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")


def months(first_year, last):
    out = []
    for year in range(first_year, int(last[:4]) + 1):
        out += [f"{year}-{m:02d}" for m in range(1, 13) if f"{year}{m:02d}" <= last]
    return out


def jobs(last):
    out = [("CN.txt", CN_FILE)]
    for code in LINES:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": INDICATORS}
        out.append((f"{code}_annual_eu.json", API + "DS-045409?" + urlencode(
            {**base, "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"), "time": [str(y) for y in YEARS]}, doseq=True)))
        out.append((f"{code}_annual_members.json", API + "DS-045409?" + urlencode(
            {**base, "freq": "A", "reporter": MEMBERS, "flow": ("1", "2"), "time": [str(y) for y in YEARS]}, doseq=True)))
        for year in range(2019, int(last[:4]) + 1):
            periods = [m for m in months(year, last) if m.startswith(str(year))]
            out.append((f"{code}_monthly_eu_{year}.json", API + "DS-045409?" + urlencode(
                {**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "time": periods}, doseq=True)))
            if code in MONTHLY_MEMBERS and year >= 2023:
                out.append((f"{code}_monthly_members_{year}.json", API + "DS-045409?" + urlencode(
                    {**base, "freq": "M", "reporter": MEMBERS, "flow": "1", "time": periods}, doseq=True)))
    for dataset, (codes, years) in PRODCOM.items():
        for code in codes:
            out.append((f"{dataset}_{code}.json", API + dataset + "?" + urlencode(
                {"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_INDICATORS,
                 "time": years}, doseq=True)))
    return out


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
    log = cache / "requests.log"
    for name, url in jobs(args.last):
        target = cache / name
        if target.exists():
            continue
        try:
            with urlopen(Request(url, headers={"User-Agent": "python-statistics-download/1.0"}), timeout=240) as r:
                body = r.read()
            if name.endswith(".json"):
                data = json.loads(body)
                if "value" not in data:
                    print("no data set:", name, body[:200])
                    continue
                note = f"{len(data['value'])} cells, updated {data.get('updated')}"
            else:
                note = f"{len(body)} bytes"
            target.write_bytes(body)
            print("ok", name, note)
            with log.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps({"file": name, "url": url, "note": note, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            print("failed", name, error)
        time.sleep(args.pause)


if __name__ == "__main__":
    main()
