"""Download the Eurostat responses behind the European sections of the aluminium note.

Network, no key or account. The site build never runs it. Responses are saved as received in a cache folder
OUTSIDE the repository; pull_eu_records.py then turns them into the small tables in data/. Usage, from the
repository root:

    python aluminium-chain/fetch_eu_trade.py --cache <folder>

Writes <folder>/comext/*.json (Comext DS-045409: monthly EU-27 imports of unwrought aluminium by origin and by
member state, 2019-01 to 2026-09; annual imports by member state and origin, and EU-27 imports and exports by
partner, 2019 to 2025, for bauxite, alumina, unwrought metal, scrap and semi-finished products) and
<folder>/eurostat/nrg_pc_205.json (electricity prices for non-household consumers). One request at a time, with
a pause; a response already held is not asked for again. Requests are logged in <folder>/comext/requests.log.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

COMEXT = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
NRG = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_205"
MS = ["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
      "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"]
UNWROUGHT = ["76011000", "76011010", "76011090", "76012020", "76012030", "76012040", "76012080"]
SCRAP = ["76020011", "76020019", "76020090"]
OTHER = ["26060000", "28182000"]
SEMIS = ["7604", "7605", "7606", "7607", "7608"]
MONTHS = [f"{y}-{m:02d}" for y in range(2019, 2027) for m in range(1, 13) if (y, m) <= (2026, 9)]
YEARS = [str(y) for y in range(2019, 2026)]
IND = ["QUANTITY_IN_100KG", "VALUE_IN_EUROS"]


def get(folder, name, api, params, pause=1.5):
    path = folder / f"{name}.json"
    if path.exists():
        return
    url = f"{api}?{urlencode(params, doseq=True)}"
    t0 = time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=180) as r:
            body = r.read()
        json.loads(body)
        path.write_bytes(body)
        result = "ok"
    except Exception as e:      # logged and skipped; a later run asks again
        body, result = b"", f"error {e}"
    with (folder / "requests.log").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "name": name, "url": url, "bytes": len(body),
                            "result": result, "seconds": round(time.time() - t0, 1)}) + "\n")
    print(name, result)
    time.sleep(pause)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    cache = Path(ap.parse_args().cache)
    cx = cache / "comext"
    cx.mkdir(parents=True, exist_ok=True)
    base = {"format": "JSON", "lang": "EN", "indicators": IND}
    for code in UNWROUGHT:
        get(cx, f"m_eu_imp_{code}", COMEXT, {**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "product": code, "time": MONTHS})
        get(cx, f"m_ms_imp_{code}", COMEXT, {**base, "freq": "M", "reporter": MS, "flow": "1", "product": code,
                                             "partner": "EXT_EU27_2020", "time": MONTHS})
    for code in UNWROUGHT + SCRAP + OTHER + SEMIS:
        get(cx, f"a_ms_imp_{code}", COMEXT, {**base, "freq": "A", "reporter": MS, "flow": "1", "product": code, "time": YEARS})
        get(cx, f"a_eu_{code}", COMEXT, {**base, "freq": "A", "reporter": "EU27_2020", "flow": ["1", "2"], "product": code, "time": YEARS})
    for code in SCRAP:
        get(cx, f"a_ms_exp_{code}", COMEXT, {**base, "freq": "A", "reporter": MS, "flow": "2", "product": code,
                                             "partner": "EXT_EU27_2020", "time": YEARS})
    es = cache / "eurostat"
    es.mkdir(parents=True, exist_ok=True)
    get(es, "nrg_pc_205", NRG, {"format": "JSON", "lang": "EN", "geo": ["EU27_2020", "DE", "FR", "ES", "NL", "GR", "RO", "SK", "SI", "SE", "IT", "NO"],
                                "tax": ["X_TAX", "X_VAT"], "currency": "EUR", "unit": "KWH", "sinceTimePeriod": "2019-S1"})


if __name__ == "__main__":
    main()
