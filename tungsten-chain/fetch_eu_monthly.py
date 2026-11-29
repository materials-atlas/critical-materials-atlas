"""EU27 monthly imports of eight tungsten customs lines (CN8), by partner, from Eurostat Comext.

BACI ends in 2024, before China's export control of 4 February 2025. The EU's own import record runs to the latest
month Eurostat has published. This script asks the Eurostat statistics API (dataset DS-045409, EU trade by CN8) for
imports into the EU27 from every partner, in kilograms and euros, from January 2022, and writes
out/tungsten_eu_monthly.json: for each line, the months, and for every non-EU partner and the extra-EU total a
series of kilograms and euros. Trade between member states is not kept.

Network fetcher. The page builder does not call it and needs no network. Eurostat data, reused under the
Commission's reuse policy (CC BY 4.0). Run from the repository root:
    python tungsten-chain/fetch_eu_monthly.py [--raw DIR]      (DIR keeps the API's raw answers)
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "tungsten_eu_monthly.json")
BASE = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
SINCE = "2022-01"
LINES = {
    "26110000": "ore", "28418000": "tungstates", "28259040": "oxides", "28499030": "carbides",
    "72028000": "ferrotungsten", "81011000": "powder", "81019400": "unwrought", "82090020": "inserts",
}
EU27 = {"AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"}


def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except Exception:                       # noqa: BLE001  retry, then fail loudly
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))


def decode(raw):
    """JSON-stat answer -> ({(partner, month): value}, partner labels, product label, last update)."""
    d = json.loads(raw)
    dims, sizes = d["id"], d["size"]
    keys = []
    for k in dims:
        index = d["dimension"][k]["category"]["index"]
        keys.append(sorted(index, key=index.get))
    out = {}
    for flat, val in d["value"].items():
        n, coords = int(flat), []
        for s in reversed(sizes):
            coords.append(n % s)
            n //= s
        rec = {k: keys[i][c] for i, (k, c) in enumerate(zip(dims, coords[::-1]))}
        out[(rec["partner"], rec["time"])] = val
    return (out, d["dimension"]["partner"]["category"].get("label", {}),
            d["dimension"]["product"]["category"]["label"], d.get("updated"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", help="directory to keep the raw API answers in")
    args = ap.parse_args()
    result = {"source": "Eurostat Comext, DS-045409 (EU trade since 1988 by HS2-4-6 and CN8), imports of the EU27",
              "url": BASE, "unit": {"kg": "kilograms", "eur": "euros"}, "since": SINCE, "lines": {}}
    for code, key in LINES.items():
        got = {}
        for ind in ("QUANTITY_IN_100KG", "VALUE_IN_EUROS"):
            url = f"{BASE}?format=JSON&lang=en&freq=M&reporter=EU&product={code}&flow=1&indicators={ind}&sinceTimePeriod={SINCE}"
            raw = get(url)
            if args.raw:
                os.makedirs(args.raw, exist_ok=True)
                with open(os.path.join(args.raw, f"eu_imports_{code}_{ind}.json"), "wb") as fh:
                    fh.write(raw)
            got[ind] = decode(raw)
            time.sleep(1)
        q, plabels, prod, updated = got["QUANTITY_IN_100KG"]
        v = got["VALUE_IN_EUROS"][0]
        months = sorted({m for (_, m) in q} | {m for (_, m) in v})
        partners = sorted({p for (p, _) in q} | {p for (p, _) in v})
        partners = [p for p in partners if p == "EXT_EU" or (len(p) == 2 and p not in EU27)]
        series = {}
        for p in partners:
            kg = [round(q.get((p, m), 0.0) * 100.0, 1) for m in months]
            eur = [round(v.get((p, m), 0.0), 1) for m in months]
            if any(kg) or any(eur):
                series[p] = {"name": plabels.get(p, p), "kg": kg, "eur": eur}
        result["lines"][key] = {"cn8": code, "label": prod.get(code, code), "eurostat_updated": updated,
                                "months": months, "partners": series}
        print(code, key, prod.get(code), len(series), "partners", months[0], months[-1], flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("wrote", os.path.relpath(OUT, HERE))


if __name__ == "__main__":
    main()
