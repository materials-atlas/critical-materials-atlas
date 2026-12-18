"""Download the Eurostat Comext and PRODCOM responses behind the fluorine note's European tables.

Network. Run by hand from the repository root; the site build never calls it. No key and no account.

    python fluorine-chain/fetch_fluorine_comext.py --cache DIR [--last 202610]

The cache folder must be outside the repository. For each customs line below the script asks Comext
(dataset DS-045409, reporter EU27_2020 or the member states):

* `annual_eu`       EU-27 as one reporter, every partner, imports and exports, 2019 to 2025
                    (lines created in 2022: from 2022);
* `annual_members`  each of the 27 member states, every partner, imports and exports (main lines);
* `monthly_eu`      EU-27 imports and exports, every partner, one request per year, January 2019 to
                    the last month (main lines; the other lines for the last year only);
* `monthly_members` imports of each member state, every partner, January 2021 to the last month
                    (acid-grade fluorspar only).

and PRODCOM (DS-059358 for 2019 to 2024, DS-059367 for 2025) for the fluorine product codes, every
reporting country. Requests are made one at a time; a response already in the cache is not requested
again. A request that fails is reported and skipped; nothing else is tried in its place.
`pull_fluorine_tables.py` turns the cached responses into the small tables in `data/`.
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
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
# main lines: annual by member state and monthly for the EU as well
MAIN = {
    "25292100": "Fluorspar, 97% calcium fluoride or less",
    "25292200": "Fluorspar, more than 97% calcium fluoride",
    "28111100": "Hydrogen fluoride (hydrofluoric acid)",
    "28261200": "Fluoride of aluminium",
    "28263000": "Sodium hexafluoroaluminate (synthetic cryolite)",
    "28269080": "Fluorosilicates, fluoroaluminates and other complex fluorine salts, other",
    "39046100": "Polytetrafluoroethylene, in primary forms",
    "39046980": "Fluoropolymers, other, in primary forms",
}
# other lines: EU-27 annual only
OTHER = {
    "28013010": "Fluorine",
    "28129000": "Halides and halide oxides of non-metals, other than chlorides",
    "28261910": "Fluorides of ammonium or of sodium",
    "28261990": "Fluorides, other",
    "28269010": "Dipotassium hexafluorozirconate",
    "39046910": "Poly(vinyl fluoride)",
    "39046920": "Fluoroelastomers FKM",
    "29037100": "Chlorodifluoromethane (HCFC-22)",
}
FROM_2022 = {
    "29034100": "Trifluoromethane (HFC-23)",
    "29034200": "Difluoromethane (HFC-32)",
    "29034300": "HFC-41, HFC-152, HFC-152a",
    "29034400": "HFC-125, HFC-143a, HFC-143",
    "29034500": "HFC-134a, HFC-134",
    "29034600": "HFC-227ea, HFC-236cb, HFC-236ea, HFC-236fa",
    "29034700": "HFC-245fa, HFC-245ca",
    "29034800": "HFC-365mfc, HFC-43-10mee",
    "29034910": "Other penta-, hexa- and heptafluoropropanes",
    "29034930": "Saturated perfluorinated derivatives",
    "29034990": "Other saturated fluorinated derivatives",
    "29035100": "HFO-1234yf, HFO-1234ze, HFO-1336mzz",
    "29035900": "Other unsaturated fluorinated derivatives",
    "38275100": "Mixtures containing HFC-23",
    "38275900": "Mixtures containing perfluorocarbons",
    "38276100": "HFC mixtures, 15% or more HFC-143a",
    "38276200": "HFC mixtures, 55% or more HFC-125",
    "38276300": "HFC mixtures, 40% or more HFC-125",
    "38276400": "HFC mixtures, 30% or more HFC-134a",
    "38276500": "HFC mixtures, 20% or more HFC-32 and 20% or more HFC-125",
    "38276800": "HFC mixtures, other, with substances of 2903.41 to 2903.48",
    "38276900": "HFC mixtures, other",
    "38279000": "Mixtures of halogenated derivatives of methane, ethane or propane, other",
}
MONTHLY_MEMBERS = ("25292200",)
INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")
PRODCOM = {"DS-059358": (["08911912", "20132473", "20133110", "20133115", "20133119", "20141910",
                          "20163060", "20595971", "20132237"], [str(y) for y in range(2019, 2025)]),
           "DS-059367": (["08910912", "20132473", "20133115", "20133119", "20141510", "20141520",
                          "20163060", "20595971", "20132237"], ["2025"])}
PRODCOM_INDICATORS = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
                      "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")


def months(year, last):
    return [f"{year}-{m:02d}" for m in range(1, 13) if f"{year}{m:02d}" <= last]


def jobs(last):
    out = []
    every = [(c, 2019) for c in MAIN] + [(c, 2019) for c in OTHER] + [(c, 2022) for c in FROM_2022]
    for code, first in every:
        years = [str(y) for y in range(first, 2026)]
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": INDICATORS}
        out.append((f"{code}_annual_eu.json", API + "DS-045409?" + urlencode(
            {**base, "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"), "time": years}, doseq=True)))
        if code in MAIN:
            out.append((f"{code}_annual_members.json", API + "DS-045409?" + urlencode(
                {**base, "freq": "A", "reporter": MEMBERS, "flow": ("1", "2"), "time": years}, doseq=True)))
    last_year = int(last[:4])
    for code in MAIN:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": INDICATORS}
        for year in range(2019, last_year + 1):
            out.append((f"{code}_monthly_eu_{year}.json", API + "DS-045409?" + urlencode(
                {**base, "freq": "M", "reporter": "EU27_2020", "flow": ("1", "2"), "time": months(year, last)},
                doseq=True)))
            if code in MONTHLY_MEMBERS and year >= 2021:
                out.append((f"{code}_monthly_members_{year}.json", API + "DS-045409?" + urlencode(
                    {**base, "freq": "M", "reporter": MEMBERS, "flow": "1", "time": months(year, last)},
                    doseq=True)))
    for code in list(FROM_2022) + list(OTHER):
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": INDICATORS}
        out.append((f"{code}_monthly_eu_{last_year}.json", API + "DS-045409?" + urlencode(
            {**base, "freq": "M", "reporter": "EU27_2020", "flow": ("1", "2"), "time": months(last_year, last)},
            doseq=True)))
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
    for name, url in jobs(args.last):
        target = cache / name
        if target.exists():
            continue
        try:
            with urlopen(Request(url, headers={"User-Agent": "python-statistics-download/1.0"}), timeout=240) as r:
                body = r.read()
            data = json.loads(body)
            if "value" not in data:
                print("no data set:", name, body[:200], flush=True)
                continue
            note = f"{len(data['value'])} cells, updated {data.get('updated')}"
            target.write_bytes(body)
            print("ok", name, note, flush=True)
            with log.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps({"file": name, "url": url, "note": note,
                                         "time": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            print("failed", name, error, flush=True)
        time.sleep(args.pause)


if __name__ == "__main__":
    main()
