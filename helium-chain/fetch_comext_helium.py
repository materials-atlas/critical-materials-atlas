"""Fetch the Eurostat Comext (DS-045409), PRODCOM and health-statistics responses behind the helium tables.

Network script, no key, no account; the site build never runs it. Raw responses are saved outside the
repository, in the folder given on the command line, under comext/, prodcom/ and E_goods/, with a requests.log.
Usage, from the repository root:

    python helium-chain/fetch_comext_helium.py RAW_FOLDER
    python helium-chain/pull_helium_tables.py RAW_FOLDER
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
LAST = (2026, 12)


def months(first_year, last_year=LAST[0]):
    return [f"{y}-{m:02d}" for y in range(first_year, last_year + 1) for m in range(1, 13) if (y, m) <= LAST]


HELIUM = "28042910"          # helium
OTHER_RARE = "28042990"      # neon, krypton and xenon
GOODS = ["90181300", "84717050", "90278020", "90278080", "85437090"]


def get(key, dataset, params, folder="comext"):
    path = os.path.join(DL, folder, key.replace("/", "_") + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 200:
        return
    url = API + dataset + "?" + urlencode(params, doseq=True)
    for attempt in range(4):
        t0 = time.time()
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=240) as r:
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
        if status == 200 or status in (400, 404, 413):
            break
        time.sleep(5)


def main():
    for sub in ("comext", "prodcom"):
        os.makedirs(os.path.join(DL, sub), exist_ok=True)
    base = {"format": "JSON", "lang": "EN", "indicators": IND}
    for code in (HELIUM, OTHER_RARE):
        get(f"{code}_annual_eu", "DS-045409", dict(base, product=code, freq="A", reporter="EU27_2020", flow=["1", "2"], time=YEARS))
        get(f"{code}_monthly_eu", "DS-045409", dict(base, product=code, freq="M", reporter="EU27_2020", flow=["1", "2"], time=months(2019)))
    for y in YEARS[2:]:
        get(f"{HELIUM}_annual_members_{y}", "DS-045409", dict(base, product=HELIUM, freq="A", reporter=MEMBERS, flow=["1", "2"], time=[y]))
    # Monthly by member state: the full partner list is refused as too large (HTTP 413), so the request names
    # the extra-EU total and the main origins, imports only, one year at a time.
    origins = ["EXT_EU27_2020", "QA", "DZ", "US", "CN", "RU", "AE", "GB", "CH"]
    for y in range(2024, LAST[0] + 1):
        get(f"{HELIUM}_monthly_members_{y}", "DS-045409", dict(base, product=HELIUM, freq="M", reporter=MEMBERS, partner=origins, flow=["1"], time=months(y, y)))
    for code in GOODS:
        get(f"{code}_annual_eu", "DS-045409", dict(base, product=code, freq="A", reporter="EU27_2020", flow=["1", "2"], time=YEARS))
    pind = ["PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
            "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT"]
    for code in ["20111130", "20111140", "20111150", "20111120"]:
        get(f"DS-059358_{code}", "DS-059358", {"format": "JSON", "lang": "EN", "freq": "A", "product": code,
                                               "indicators": pind, "time": [str(y) for y in range(2019, 2025)]}, "prodcom")
        get(f"DS-059367_{code}", "DS-059367", {"format": "JSON", "lang": "EN", "freq": "A", "product": code,
                                               "indicators": pind, "time": ["2025"]}, "prodcom")


def fetch_mri_units():
    """Eurostat health statistics: MRI units by country (dataset hlth_rs_medim), for the helium-inside-goods bound."""
    os.makedirs(os.path.join(DL, "E_goods"), exist_ok=True)
    path = os.path.join(DL, "E_goods", "hlth_rs_medim_mri.json")
    if os.path.exists(path) and os.path.getsize(path) > 200:
        return
    url = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/hlth_rs_medim?"
           + urlencode({"format": "JSON", "lang": "EN", "unit": "NR", "sinceTimePeriod": "2015"}))
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=240) as r:
        body = r.read()
    with open(path, "wb") as f:
        f.write(body)
    print("hlth_rs_medim", len(body))


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        raise SystemExit("usage: python helium-chain/fetch_comext_helium.py RAW_FOLDER")
    DL = sys.argv[1]
    main()
    fetch_mri_units()
