"""Copy the parts of the shared Europe data layer that this page uses into data/europe_own_extract.json.

Reads europe-own/data/fibre-optics-chain.json (read-only; that file is built elsewhere) and writes a
smaller copy here, so that the page builder reads only files in this folder. Run by hand from the
repository root:

    python fibre-optics-chain/pull_europe_own.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "europe-own" / "data" / "fibre-optics-chain.json"
OUT = HERE / "data" / "europe_own_extract.json"
KEEP = ("optical_fibre", "cables", "germanium", "germanium_oxides", "glass_rods")


def main():
    shared = json.loads(SHARED.read_text(encoding="utf-8"))
    products = {}
    for p in shared["products"]:
        if p["key"] not in KEEP:
            continue
        products[p["key"]] = {
            "name": p["name"],
            "lines": [{k: line[k] for k in ("code", "text", "verdict", "valid_from") if k in line} | {"note": line.get("of") or line.get("note")}
                      for line in p["lines"]],
            "imports_by_year": {y: {k: v[k] for k in ("kg", "eur")} for y, v in p["imports"]["years"].items()},
            "origins": [{"origin": o["origin"], "name": o["name"], "kg": o["kg"], "eur": o["eur"]} for o in p["imports"]["origins"]],
            "exports_by_year": {y: {k: v[k] for k in ("kg", "eur")} for y, v in p["exports"]["years"].items()},
            "members_2025": [{"importer": m["importer"], "name": m["name"], "kg": m["kg"], "eur": m["eur"]} for m in p["members"]["rows"]],
            "production": p["production"],
        }
    out = {"copied_from": "europe-own/data/fibre-optics-chain.json", "sources": shared["sources"],
           "definitions": shared["definitions"], "no_line": shared["no_line"], "products": products}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT.name)


if __name__ == "__main__":
    main()
