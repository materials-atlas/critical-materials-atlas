"""Download the Eurostat PRODCOM responses behind the European sections of the zinc note.

Network, no key or account. The site build never runs it. Responses are saved as received in a folder OUTSIDE the
repository; pull_eu_zinc.py then turns them into the small tables in data/. Usage, from the repository root:

    python zinc-chain/fetch_prodcom_zinc.py RAW_FOLDER/eurostat

Writes RAW_FOLDER/prodcom/*.json: PRODCOM DS-059358 (to 2024) and DS-059367 (from 2025), sold production, exports
and imports, every reporting country; DS-059368, total production, 2025. One request at a time, with a pause; a
response already held is not asked for again. Requests are logged in RAW_FOLDER/prodcom_requests.log.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
PRODCOM = {"DS-059358": (["07291520", "24431230", "24431250", "24432200", "24432300", "20121130", "24105120",
                          "24105130", "25611130"], [str(y) for y in range(2019, 2025)]),
           "DS-059367": (["07290520", "24431230", "24431250", "24432200", "24432300", "20121130", "24105120",
                          "24105130", "25510110"], ["2025"]),
           "DS-059368": (["07290520", "24431230", "24431250", "20121130", "24105130"], ["2025"])}
TOTAL_IND = ["APRODQNT", "QNTUNIT", "APQNTFLAG", "APQNTBASE"]          # DS-059368, total production (2025 on)
SOLD_IND = ["PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
            "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT"]


def get(folder, name, url):
    path = folder / "prodcom" / f"{name}.json"
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=150) as r:
            body = r.read()
        d = json.loads(body)
        if not (isinstance(d, dict) and "value" in d and "dimension" in d):
            raise ValueError("no data set in the response: " + body[:200].decode("utf-8", "replace"))
        path.write_bytes(body)
        result = "ok"
    except Exception as e:      # logged and skipped; a later run asks again
        body, result = b"", f"error {e}"
    with (folder / "prodcom_requests.log").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "name": name, "url": url, "bytes": len(body),
                            "result": result, "seconds": round(time.time() - t0, 1)}) + "\n")
    print(name, result, flush=True)
    time.sleep(1.5)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    folder = Path(sys.argv[1]).resolve()
    if Path(__file__).resolve().parent.parent in [folder, *folder.parents]:
        raise SystemExit("The raw folder must be outside the repository.")
    for ds, (codes, years) in PRODCOM.items():
        for code in codes:
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code,
                           "indicators": TOTAL_IND if ds == "DS-059368" else SOLD_IND, "time": years}, doseq=True)
            get(folder, f"{ds}_{code}", f"{API}{ds}?{q}")


if __name__ == "__main__":
    main()
