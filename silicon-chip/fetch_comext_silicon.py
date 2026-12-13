"""Fetch the Eurostat Comext (DS-045409) and PRODCOM responses behind the silicon-to-chip tables.

Network script, no key, no account; the site build never runs it. Raw responses are saved outside the
repository, in the folder given on the command line, under comext/ and prodcom/, with a requests.log.
Usage, from the repository root:

    python silicon-chip/fetch_comext_silicon.py RAW_FOLDER
    python silicon-chip/pull_comext_tables.py RAW_FOLDER
"""
import json
import os
import time
from urllib.parse import urlencode
from urllib.request import urlopen, Request

DL = None
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
IND = ["VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY"]
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
YEARS = [str(y) for y in range(2017, 2026)]
MONTHS = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13) if (y, m) <= (2026, 9)]
MONTHS_2026 = [f"2026-{m:02d}" for m in range(1, 10)]

CORE = ["28046900", "28046100", "38180010", "38180090"]
INPUTS = ["28042990", "81129289", "81129295", "28111100", "28129000", "28256000"]


def get(key, dataset, params, folder="comext"):
    path = os.path.join(DL, folder, key.replace("/", "_") + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return
    url = API + dataset + "?" + urlencode(params, doseq=True)
    t0 = time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=180) as r:
            body = r.read()
        status, result = 200, "ok"
        with open(path, "wb") as f:
            f.write(body)
    except Exception as e:  # noqa: BLE001
        status, result, body = getattr(e, "code", None), repr(e)[:200], b""
    with open(os.path.join(DL, "requests.log"), "a", encoding="utf-8") as log:
        log.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "key": key, "url": url,
                              "http": status, "bytes": len(body), "result": result,
                              "seconds": round(time.time() - t0, 2)}) + "\n")
    print(key, status, len(body))
    time.sleep(1)


def main():
    for sub in ("comext", "prodcom"):
        os.makedirs(os.path.join(DL, sub), exist_ok=True)
    for code in CORE + INPUTS:
        get(f"{code}_annual_eu", "DS-045409", {"format": "JSON", "lang": "EN", "product": code, "indicators": IND,
                                               "freq": "A", "reporter": "EU27_2020", "flow": ["1", "2"], "time": YEARS})
    for code in CORE + ["28042990", "81129289", "81129295"]:
        get(f"{code}_annual_members", "DS-045409", {"format": "JSON", "lang": "EN", "product": code, "indicators": IND,
                                                    "freq": "A", "reporter": MEMBERS, "flow": "1", "time": YEARS})
    for code in CORE + INPUTS + ["38180011", "38180019"]:
        months = MONTHS if code not in ("38180011", "38180019") else MONTHS_2026
        get(f"{code}_monthly_eu", "DS-045409", {"format": "JSON", "lang": "EN", "product": code, "indicators": IND,
                                                "freq": "M", "reporter": "EU27_2020", "flow": ["1", "2"], "time": months})
    for code in ["38180011", "38180019"]:
        get(f"{code}_2026_members", "DS-045409", {"format": "JSON", "lang": "EN", "product": code, "indicators": IND,
                                                  "freq": "M", "reporter": MEMBERS, "flow": "1", "time": MONTHS_2026})
    get("8542_annual_eu", "DS-045409", {"format": "JSON", "lang": "EN", "product": "8542", "indicators": IND[:2],
                                        "freq": "A", "reporter": "EU27_2020", "flow": "1", "time": ["2024", "2025"]})
    pind = ["PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
            "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT"]
    for code in ["20132170", "20132160", "20595300"]:
        get(f"DS-059358_{code}", "DS-059358", {"format": "JSON", "lang": "EN", "freq": "A", "product": code,
                                               "indicators": pind, "time": [str(y) for y in range(2019, 2025)]}, "prodcom")
    for code in ["20132170", "20132160", "20595310", "20595320"]:
        get(f"DS-059367_{code}", "DS-059367", {"format": "JSON", "lang": "EN", "freq": "A", "product": code,
                                               "indicators": pind, "time": ["2025"]}, "prodcom")


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        raise SystemExit("usage: python silicon-chip/fetch_comext_silicon.py RAW_FOLDER")
    DL = sys.argv[1]
    main()
