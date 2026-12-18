"""Download the Eurostat Comext and PRODCOM responses behind the magnesium note's European tables.

Network. Run by hand from the repository root; the site build never calls it. No key and no account.

    python magnesium-chain/fetch_magnesium_comext.py --cache DIR [--last 202610]

The cache folder must be outside the repository. For each customs line below the script asks Comext
(dataset DS-045409, reporter EU27_2020 or the 27 member states):

* `annual_eu`        EU-27 as one reporter, every partner, imports and exports, 2019 to 2025;
* `annual_members`   each member state, partners outside the EU as one and China, imports and exports,
                     2019 to 2025;
* `monthly_eu`       EU-27 imports, every partner, January 2019 to the last month (lines of heading 8104);
* `monthly_members`  each member state's imports from outside the EU as one and from China, one request per
                     year, January 2019 to the last month (the three primary metal lines only).

Passenger cars (heading 8703) are asked for at four digits with the supplementary quantity (number of
cars is published only at eight digits), EU-27 imports from outside the EU, 2019 to 2025, and the 26 car
lines at eight digits by partner for 2025 with the number of cars; eight headings of goods
that carry magnesium (aluminium structures, cans, cable, other aluminium articles, vehicle parts, cycle parts,
computers, telephones) for 2025, from outside the EU and from China. PRODCOM (DS-059358 for 2019 to 2024, DS-059367
for 2025) is asked for the three magnesium product codes, every reporting country. Requests are made three
at a time; a response already in the cache is not requested again. A request that fails is reported and
skipped. `pull_magnesium_tables.py` turns the cached responses into the small tables in `data/`.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
LINES = {
    "81041100": "Unwrought magnesium, containing >= 99,8% by weight of magnesium",
    "81041900": "Unwrought magnesium, containing < 99,8% by weight of magnesium",
    "81042000": "Magnesium waste and scrap",
    "81043000": "Raspings, turnings and granules of magnesium, graded according to size; powders of magnesium",
    "81049000": "Magnesium and articles thereof, n.e.s.",
    "25191000": "Natural magnesium carbonate (magnesite)",
    "25199010": "Magnesium oxide, whether or not pure (excl. calcined natural magnesium carbonate)",
    "25199030": "Dead-burned (sintered) magnesia",
    "25199090": "Fused magnesia",
}
MONTHLY_MEMBERS = ("81041100", "81041900", "81043000")
# goods that carry magnesium and have no sourced content factor, or carry it inside aluminium: import size only
# passenger cars: the CN8 lines of heading 8703 valid in 2025, without snow vehicles and golf cars (8703 10);
# the number of cars (supplementary quantity) is published at eight digits only
CARS = ("87032110", "87032190", "87032210", "87032290", "87032311", "87032319", "87032390", "87032410", "87032490",
        "87033110", "87033190", "87033211", "87033219", "87033290", "87033311", "87033319", "87033390", "87034010",
        "87034090", "87035000", "87036010", "87036090", "87037000", "87038010", "87038090", "87039000")
GOODS = ("7610", "7612", "7614", "7616", "8708", "8714", "8471", "8517")
YEARS = range(2019, 2026)
INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")
PRODCOM = {"DS-059358": (["24453024", "24453026", "24453028"], [str(y) for y in range(2019, 2025)]),
           "DS-059367": (["24453024", "24453026", "24453028"], ["2025"])}
PRODCOM_INDICATORS = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
                      "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")


def months(year, last):
    return [f"{year}-{m:02d}" for m in range(1, 13) if f"{year}{m:02d}" <= last]


def jobs(last):
    out = []
    for code in LINES:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": INDICATORS}
        out.append((f"{code}_annual_eu.json", API + "DS-045409?" + urlencode(
            {**base, "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"), "time": [str(y) for y in YEARS]}, doseq=True)))
        out.append((f"{code}_annual_members.json", API + "DS-045409?" + urlencode(
            {**base, "freq": "A", "reporter": MEMBERS, "flow": ("1", "2"), "partner": ("EXT_EU27_2020", "CN"),
             "time": [str(y) for y in YEARS]}, doseq=True)))
        if code.startswith("8104"):
            periods = [m for year in range(2019, int(last[:4]) + 1) for m in months(year, last)]
            out.append((f"{code}_monthly_eu.json", API + "DS-045409?" + urlencode(
                {**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "time": periods}, doseq=True)))
            if code in MONTHLY_MEMBERS:
                for year in range(2019, int(last[:4]) + 1):
                    out.append((f"{code}_monthly_members_{year}.json", API + "DS-045409?" + urlencode(
                        {**base, "freq": "M", "reporter": MEMBERS, "flow": "1", "partner": ("EXT_EU27_2020", "CN"),
                         "time": months(year, last)}, doseq=True)))
    out.append(("8703_annual_eu.json", API + "DS-045409?" + urlencode(
        {"format": "JSON", "lang": "EN", "product": "8703", "freq": "A", "reporter": "EU27_2020", "flow": "1",
         "partner": "EXT_EU27_2020", "indicators": ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY"),
         "time": [str(y) for y in YEARS]}, doseq=True)))
    out.append(("cars_cn8_2025.json", API + "DS-045409?" + urlencode(
        {"format": "JSON", "lang": "EN", "product": CARS, "freq": "A", "reporter": "EU27_2020", "flow": "1",
         "indicators": ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY"), "time": "2025"}, doseq=True)))
    out.append(("goods_hs4_2025.json", API + "DS-045409?" + urlencode(
        {"format": "JSON", "lang": "EN", "product": GOODS, "freq": "A", "reporter": "EU27_2020", "flow": "1",
         "partner": ("EXT_EU27_2020", "CN"), "indicators": INDICATORS, "time": "2025"}, doseq=True)))
    for dataset, (codes, years) in PRODCOM.items():
        for code in codes:
            out.append((f"{dataset}_{code}.json", API + dataset + "?" + urlencode(
                {"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_INDICATORS,
                 "time": years}, doseq=True)))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    parser.add_argument("--last", default="202610", help="last month, YYYYMM")
    parser.add_argument("--pause", type=float, default=1.0)
    args = parser.parse_args()
    cache = Path(args.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    log = cache / "requests.log"
    todo = [(name, url) for name, url in jobs(args.last) if not (cache / name).exists()]

    def one(job):
        name, url = job
        target = cache / name
        try:
            with urlopen(Request(url, headers={"User-Agent": "python-statistics-download/1.0"}), timeout=900) as r:
                body = r.read()
            data = json.loads(body)
            if "value" not in data:
                print("no data set:", name, body[:200])
                return
            note = f"{len(data['value'])} cells, updated {data.get('updated')}"
            target.write_bytes(body)
            print("ok", name, note, flush=True)
            with log.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps({"file": name, "url": url, "note": note,
                                         "time": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            print("failed", name, error, flush=True)
        time.sleep(args.pause)

    # three requests at a time: the service answers large queries slowly
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(one, todo))


if __name__ == "__main__":
    main()
