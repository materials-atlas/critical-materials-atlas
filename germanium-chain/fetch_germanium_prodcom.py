"""Derive the EU sold-production table of the germanium note from Eurostat PRODCOM.

Network, run by hand; the site build never calls it. No key and no account are needed.
Usage, from the repository root:

    python germanium-chain/fetch_germanium_prodcom.py --cache DIRECTORY

DIRECTORY must be outside the repository; each response is saved there as received. Datasets DS-059358
(product list to 2024) and DS-059367 (list in use from 2025); codes 24.45.30.79 (unwrought germanium;
germanium powders) and 24.45.30.73 (unwrought gallium; gallium powders), the second only to compare the
German figures published under both. Writes `data/eu_prodcom.json`: every published cell with its
Eurostat flag (C confidential, E estimate, R rounded, U unreliable) and rounding base.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
IND = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE")
YEARS = {"DS-059358": [str(y) for y in range(2019, 2025)], "DS-059367": ["2025"]}
CODES = {"24453079": "Unwrought germanium; germanium powders", "24453073": "Unwrought gallium; gallium powders"}


def response(cache, dataset, code):
    path = cache / f"{dataset}_{code}.json"
    if not path.exists():
        query = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": IND,
                           "time": YEARS[dataset]}, doseq=True)
        with urlopen(Request(f"{API}{dataset}?{query}", headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r:
            path.write_bytes(r.read())
        time.sleep(2)
    return json.loads(path.read_text(encoding="utf-8"))


def cells(d):
    ids, sizes = d["id"], d["size"]
    labels = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
    out = {}
    for pos, v in d["value"].items():
        idx, coords = int(pos), []
        for size, lab in reversed(list(zip(sizes, labels))):
            idx, off = divmod(idx, size)
            coords.append(lab[off])
        row = dict(zip(ids, reversed(coords)))
        out.setdefault((row["reporter"], row["time"]), {})[row["indicators"]] = v
    return out


def main():
    if "--cache" not in sys.argv:
        raise SystemExit("usage: fetch_germanium_prodcom.py --cache DIRECTORY (outside the repository)")
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("the cache folder must be outside the repository")
    cache.mkdir(parents=True, exist_ok=True)
    rows, updated = [], set()
    for dataset in YEARS:
        for code in CODES:
            d = response(cache, dataset, code)
            updated.add(d.get("updated"))
            for (country, year), v in sorted(cells(d).items(), key=lambda kv: (kv[0][1], kv[0][0])):
                if country == "EU28":
                    continue
                flags = (v.get("PQNTFLAG") or "") + (v.get("PVALFLAG") or "")
                if not (v.get("PRODQNT") or v.get("PRODVAL") or flags):
                    continue
                rows.append({"dataset": dataset, "code": code, "year": year, "country": country,
                             "kg": v.get("PRODQNT"), "kg_flag": (v.get("PQNTFLAG") or "").strip(":") or None,
                             "kg_rounding_base": v.get("PQNTBASE"), "eur": v.get("PRODVAL"),
                             "eur_flag": (v.get("PVALFLAG") or "").strip(":") or None, "eur_rounding_base": v.get("PVALBASE")})
    out = {"dataset": "Eurostat PRODCOM, sold production (DS-059358 to 2024, DS-059367 for 2025)",
           "updated": sorted(u for u in updated if u), "codes": CODES,
           "flags": {"C": "confidential", "E": "estimate", "R": "rounded by Eurostat to the rounding base", "U": "unreliable"},
           "rows": rows}
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data" / "eu_prodcom.json").write_text(json.dumps(out, indent=0, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("wrote data/eu_prodcom.json:", len(rows), "cells; updated", out["updated"])


if __name__ == "__main__":
    main()
