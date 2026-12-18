"""Fetch Eurostat Comext (dataset DS-045409) and PRODCOM cells for the vanadium study.

Network, no key. The site build never runs this file (its name starts with fetch_). Raw responses go to a folder
outside the repository; `pull_vanadium_tables.py` turns them into the small tables in data/.

Usage, from the repository root:

    python vanadium-chain/fetch_comext_vanadium.py --private <folder> annual|monthly|goods|prodcom

<folder>/downloads/comext/ and <folder>/downloads/prodcom/ receive one JSON file per request; a file that
exists is not asked for again. Every request is logged in requests.log beside the files.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
EU = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
IND = ("QUANTITY_IN_100KG", "VALUE_IN_EUROS")
# Customs lines that name vanadium, or are the basket in which a vanadium good falls (see data/code_resolution.json).
LINES = ["28253000", "72029200", "26190090", "26190095", "26190097", "26159000", "81129291", "81129221",
         "81129970", "28419030", "28499050", "28500020", "26209995", "72015010"]
MONTHLY = ["28253000", "72029200"]
# Goods that carry vanadium (see data/goods_factors.csv): steel by heading, tool and high-speed steel lines,
# titanium, catalysts.
GOODS = ["7206", "7207", "7208", "7209", "7210", "7211", "7212", "7213", "7214", "7215", "7216", "7217", "7218",
         "7219", "7220", "7221", "7222", "7223", "7224", "7225", "7226", "7227", "7228", "7229", "7301", "7302",
         "7303", "7304", "7305", "7306", "8108", "810820", "810830", "810890", "722520", "722620", "722710",
         "722810", "72241010", "72249002", "72253010", "72254012", "72269120", "72283020", "72284010", "72285020",
         "72286020", "721420", "721310", "730210", "381519", "381590", "850780", "8207", "820900"]
PRODCOM = [("DS-059358", [str(y) for y in range(2019, 2025)]), ("DS-059367", ["2025"])]
PRODCOM_CODES = ["24101265", "20121960"]
PRODCOM_IND = ["PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE", "PRODVAL", "PVALFLAG", "PVALBASE"]


def get(cache, dataset, params, name):
    path = cache / name
    if path.exists() and path.stat().st_size > 200:
        return
    url = API + dataset + "?" + urlencode(params, doseq=True)
    log = cache / "requests.log"
    for _ in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r:
                raw = r.read()
            path.write_bytes(raw)
            log.open("a", encoding="utf-8").write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} OK {name} {url}\n")
            print("ok", name, len(raw))
            return
        except Exception as exc:  # logged and retried
            log.open("a", encoding="utf-8").write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} FAIL {name} {exc} {url}\n")
            print("fail", name, exc)
            time.sleep(5)


def annual(cache):
    years = [str(y) for y in range(2019, 2026)]
    for code in LINES:
        for flow in ("1", "2"):
            get(cache, "DS-045409", {"format": "JSON", "lang": "EN", "freq": "A", "reporter": EU + ["EU27_2020"],
                                     "flow": flow, "product": code, "indicators": IND, "time": years},
                f"A_{code}_f{flow}.json")
            time.sleep(1.5)


def monthly(cache):
    months = [f"{y}-{m:02d}" for y in range(2019, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]
    for code in MONTHLY:
        for flow in ("1",):
            for part, span in (("a", months[:32]), ("b", months[32:64]), ("c", months[64:])):
                get(cache, "DS-045409", {"format": "JSON", "lang": "EN", "freq": "M", "reporter": EU + ["EU27_2020"],
                                         "flow": flow, "product": code, "indicators": IND, "time": span},
                    f"M_{code}_f{flow}_{part}.json")
                time.sleep(1.5)


def goods(cache):
    years = [str(y) for y in range(2019, 2026)]
    for code in GOODS:
        for flow in ("1",):
            get(cache, "DS-045409", {"format": "JSON", "lang": "EN", "freq": "A", "reporter": ["EU27_2020"],
                                     "flow": flow, "product": code, "indicators": IND, "time": years},
                f"G_{code}_f{flow}.json")
            time.sleep(1.5)


def prodcom(cache):
    for dataset, years in PRODCOM:
        for code in PRODCOM_CODES:
            get(cache, dataset, {"format": "JSON", "lang": "EN", "freq": "A", "product": code,
                                 "indicators": PRODCOM_IND, "time": years}, f"{dataset}_{code}.json")
            time.sleep(1.5)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--private", required=True, type=Path)
    ap.add_argument("what", choices=["annual", "monthly", "goods", "prodcom"])
    a = ap.parse_args()
    sub = "prodcom" if a.what == "prodcom" else "comext"
    folder = a.private / "downloads" / sub
    folder.mkdir(parents=True, exist_ok=True)
    {"annual": annual, "monthly": monthly, "goods": goods, "prodcom": prodcom}[a.what](folder)
