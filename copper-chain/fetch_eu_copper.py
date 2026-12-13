"""Download the Eurostat responses behind the European sections of the copper note.

Network, no key or account. The site build never runs it. Responses are saved as received in a cache folder
OUTSIDE the repository; pull_eu_copper.py then turns them into the small tables in data/. Usage, from the
repository root:

    python copper-chain/fetch_eu_copper.py --cache <folder>

Writes <folder>/comext/*.json (Comext DS-045409, CN8):
  - annual 2019 to 2025: EU-27 imports and exports by partner, and imports by member state and origin, for
    concentrate, mattes, unrefined copper and anodes, refined copper, copper alloys, master alloys, scrap, wire
    and foil; exports to outside the EU by member state;
  - monthly 2019-01 to 2026-09: EU-27 imports and exports by partner for the main forms; imports from outside
    the EU and from Russia by member state for refined copper and concentrate.
and <folder>/prodcom/*.json (PRODCOM DS-059358 to 2024 and DS-059367 from 2025: sold production, exports and
imports, every reporting country; DS-059368: total production, including output used by the producer, 2025). One request at a time, with a pause; a response already held is not asked
for again. Requests are logged in <folder>/requests.log.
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
LINES = ["26030000", "74010000", "74020000", "74031100", "74031200", "74031300", "74031900", "74032100",
         "74032200", "74032900", "74050000", "74040010", "74040091", "74040099", "74081100", "74081910",
         "74081990", "74101100"]
MONTHLY = ["26030000", "74020000", "74031100", "74040010", "74040091", "74040099", "74081100"]
BY_MEMBER_MONTHLY = ["26030000", "74031100", "74020000"]
MONTHS = [f"{y}-{m:02d}" for y in range(2019, 2027) for m in range(1, 13) if (y, m) <= (2026, 9)]
YEARS = [str(y) for y in range(2019, 2026)]
IND = ["QUANTITY_IN_100KG", "VALUE_IN_EUROS"]
PRODCOM = {"DS-059358": (["07291100", "24441100", "24441200", "24441330", "24441370", "24442330", "24442500"],
                         [str(y) for y in range(2019, 2025)]),
           "DS-059367": (["07290100", "24441100", "24441200", "24441330", "24441370", "24442330", "24442500"],
                         ["2025"]),
           "DS-059368": (["07290100", "24441200", "24441330", "24442330"], ["2025"])}
PRODCOM_TOTAL_IND = ["APRODQNT", "QNTUNIT", "APQNTFLAG", "APQNTBASE"]   # DS-059368, total production (2025 on)
PRODCOM_IND = ["PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
               "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT"]


def get(cache, folder, name, url, pause):
    path = cache / folder / f"{name}.json"
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=240) as r:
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
    for code in MONTHLY:
        get(cache, "comext", f"m_eu_{code}", f"{COMEXT}?{q(base, freq='M', reporter='EU27_2020', flow=['1', '2'], product=code, time=MONTHS)}", args.pause)
    for code in BY_MEMBER_MONTHLY:
        get(cache, "comext", f"m_ms_imp_{code}", f"{COMEXT}?{q(base, freq='M', reporter=MS, flow='1', product=code, partner=['EXT_EU27_2020', 'RU'], time=MONTHS)}", args.pause)
    for ds, (codes, years) in PRODCOM.items():
        for code in codes:
            get(cache, "prodcom", f"{ds}_{code}", f"{API}{ds}?{q({'format': 'JSON', 'lang': 'EN'}, freq='A', product=code, indicators=PRODCOM_TOTAL_IND if ds == "DS-059368" else PRODCOM_IND, time=years)}", args.pause)


if __name__ == "__main__":
    main()
