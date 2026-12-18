"""Download the Eurostat responses behind the European sections of the molybdenum note.

Network, no key or account. The site build never runs it. Responses are saved as received in a cache folder
OUTSIDE the repository; pull_eu_molybdenum.py then turns them into the small tables in data/. Usage, from the
repository root:

    python molybdenum-chain/fetch_eu_molybdenum.py --cache <folder>

Writes <folder>/comext/*.json (Comext DS-045409): annual 2019 to 2025, CN8: EU-27 imports and exports by partner,
imports by member state and origin, and exports to outside the EU by member state, for the eleven molybdenum lines;
and <folder>/prodcom/*.json (PRODCOM DS-059358 to 2024, DS-059367 for 2025: sold production, every reporting
country). Monthly trade, trade by customs procedure and the goods that carry molybdenum inside them come from the
monthly bulk files (fetch_comext_bulk_molybdenum.py). One request at a time, with a pause; a response already held
is not asked for again. Requests are logged in <folder>/requests.log. The API answered with gateway time-outs for
part of 16 December 2026; a later run asks again for what is missing.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
COMEXT = API + "DS-045409"
MS = ["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
      "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"]
LINES = ["26131000", "26139000", "72027000", "28257000", "28417000", "81021000", "81029400", "81029500",
         "81029600", "81029700", "81029900"]
YEARS = [str(y) for y in range(2019, 2026)]
IND = ["QUANTITY_IN_100KG", "VALUE_IN_EUROS"]
PRODCOM_CODES = ["07291925", "07291926", "20121973", "20135120", "24101275", "24453017"]
PRODCOM = {"DS-059358": [str(y) for y in range(2019, 2025)], "DS-059367": ["2025"]}
PRODCOM_IND = ["PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE"]


def get(cache, folder, name, url, pause):
    path = cache / folder / f"{name}.json"
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r:
            body = r.read()
        d = json.loads(body)
        if not (isinstance(d, dict) and "value" in d and "dimension" in d):
            raise ValueError("no data set in the response: " + body[:200].decode("utf-8", "replace"))
        path.write_bytes(body)
        result = "ok"
    except Exception as e:      # logged and skipped; a later run asks again
        body, result = b"", f"error {e}"
    with (cache / "requests.log").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "name": f"{folder}/{name}", "url": url,
                            "bytes": len(body), "result": result, "seconds": round(time.time() - t0, 1)}) + "\n")
    print(folder, name, result, flush=True)
    time.sleep(pause)


def q(base, **kw):
    return urlencode({**base, **kw}, doseq=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--pause", type=float, default=1.5)
    args = ap.parse_args()
    cache = Path(args.cache).resolve()
    if Path(__file__).resolve().parent.parent in [cache, *cache.parents]:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    base = {"format": "JSON", "lang": "EN", "indicators": IND}
    for code in LINES:
        get(cache, "comext", f"a_eu_{code}", f"{COMEXT}?{q(base, freq='A', reporter='EU27_2020', flow=['1', '2'], product=code, time=YEARS)}", args.pause)
        get(cache, "comext", f"a_ms_imp_{code}", f"{COMEXT}?{q(base, freq='A', reporter=MS, flow='1', product=code, time=YEARS)}", args.pause)
        get(cache, "comext", f"a_ms_exp_{code}", f"{COMEXT}?{q(base, freq='A', reporter=MS, flow='2', product=code, partner='EXT_EU27_2020', time=YEARS)}", args.pause)
    for ds, years in PRODCOM.items():
        for code in PRODCOM_CODES:
            get(cache, "prodcom", f"{ds}_{code}", f"{API}{ds}?{q({'format': 'JSON', 'lang': 'EN'}, freq='A', product=code, indicators=PRODCOM_IND, time=years)}", args.pause)


if __name__ == "__main__":
    main()
