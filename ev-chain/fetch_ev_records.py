"""Download the Eurostat responses behind the EV study into a cache folder outside the repository.

Network. Run by hand; the site build never calls it. No key and no account are needed.

    python ev-chain/fetch_ev_records.py --cache DIR

Saves, one request at a time:
  comext/<code>_monthly_eu_allpartners.json     EU-27 imports, every origin, monthly 2023-01 to 2026-09
  comext/<code>_monthly_members_cn_ext.json     each member state, China and all extra-EU, same months
  comext/<code>_annual_members_allpartners.json each member state, every origin, 2023-2025
  comext/<code>_annual_eu_allpartners.json      EU-27, every origin, 2017-2025
  comext/<code>_monthly2022_*.json              the same monthly cells for 2022 (two lines)
  eurostat/carpda_eu_members.json               road_eqr_carpda, new passenger cars by motor energy
Then run `pull_ev_records.py --cache DIR` to write the small files in ev-chain/data.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
COMEXT = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
CARPDA = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/road_eqr_carpda?format=JSON&lang=EN"
          "&freq=A&unit=NR&mot_nrg=TOTAL&mot_nrg=ELC&mot_nrg=ELC_PET_PI&mot_nrg=ELC_DIE_PI&mot_nrg=ELC_PET_HYB"
          "&mot_nrg=ELC_DIE_HYB&mot_nrg=ELC_PET_HYB_PI&mot_nrg=ELC_DIE_HYB_PI&mot_nrg=ELC_PI&sinceTimePeriod=2017")
USER_AGENT = "python-statistics-download/1.0"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
IND = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")
LINES = ("87038010", "87038090", "87036010", "87036090", "87037000", "87034010", "87034090", "87035000",
         "87071010")
MONTHS = [f"{y}-{m:02d}" for y in (2023, 2024, 2025, 2026) for m in range(1, 13) if not (y == 2026 and m > 9)]
MONTHS_2022 = [f"2022-{m:02d}" for m in range(1, 13)]


def plan():
    out = []
    for code in LINES:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": IND, "flow": "1"}
        out += [
            (f"comext/{code}_monthly_eu_allpartners.json", {**base, "freq": "M", "reporter": "EU27_2020", "time": MONTHS}),
            (f"comext/{code}_monthly_members_cn_ext.json",
             {**base, "freq": "M", "reporter": MEMBERS, "partner": ["CN", "EXT_EU27_2020"], "time": MONTHS}),
            (f"comext/{code}_annual_members_allpartners.json",
             {**base, "freq": "A", "reporter": MEMBERS, "time": ["2023", "2024", "2025"]}),
            (f"comext/{code}_annual_eu_allpartners.json",
             {**base, "freq": "A", "reporter": "EU27_2020", "time": [str(y) for y in range(2017, 2026)]}),
        ]
        if code in ("87038010", "87036010"):
            out += [
                (f"comext/{code}_monthly2022_members_cn_ext.json",
                 {**base, "freq": "M", "reporter": MEMBERS, "partner": ["CN", "EXT_EU27_2020"], "time": MONTHS_2022}),
                (f"comext/{code}_monthly2022_eu_allpartners.json",
                 {**base, "freq": "M", "reporter": "EU27_2020", "time": MONTHS_2022}),
            ]
    return [(name, f"{COMEXT}?{urlencode(query, doseq=True)}") for name, query in out] + [
        ("eurostat/carpda_eu_members.json", CARPDA)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    cache = Path(parser.parse_args().cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    for name, url in plan():
        target = cache / name
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        body = urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=240).read()
        data = json.loads(body)
        if "value" not in data:
            print("No data set returned for", name)
            continue
        target.write_bytes(body)
        print(name, data.get("updated"), len(data["value"]))
        time.sleep(1.5)


if __name__ == "__main__":
    main()
