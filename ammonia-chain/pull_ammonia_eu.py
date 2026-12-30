"""Derive the small trade and production tables of the ammonia study from the raw Eurostat answers.

Reads a folder written by fetch_ammonia_eu.py (outside the repository); writes, in ammonia-chain/data/:
    eu_trade_annual.csv    code, flow, year, country, kg, eur, kg_n        EU-27 trade with every partner, annual
    eu_monthly.csv         code, month, country, kg, eur                  EU-27 imports by partner, monthly (and the
                                                                          lines of Regulation (EU) 2025/1227 from
                                                                          Russia and Belarus)
    eu_members_annual.csv  code, year, importer, origin, kg, eur          each member state's imports by origin
    eu_prodcom.csv         code, label, year, indicator, value            EU-27 production (PRODCOM)
    eurostat_meta.json     the update stamp of each answer

    python ammonia-chain/pull_ammonia_eu.py RAW_FOLDER

`country` is the partner as Eurostat codes it (two letters; EXT_EU27_2020 for all countries outside the EU,
INT_EU27_2020 for member states together). kg is net mass; kg_n is the supplementary quantity (kilograms of
nitrogen) where the line has one. Run by hand; the builder reads only the tables.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"


def cells(d):
    """yield (coordinates, value) from a JSON-stat answer"""
    dims, size = d["id"], d["size"]
    cat = {k: {i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in dims}
    strides, s = [], 1
    for n in reversed(size):
        strides.insert(0, s)
        s *= n
    for key, v in d["value"].items():
        k = int(key)
        yield {dim: cat[dim][(k // st) % n] for dim, st, n in zip(dims, strides, size)}, v


def main(raw):
    raw = Path(raw).resolve()
    if HERE.parent in [raw, *raw.parents]:
        raise SystemExit("the raw folder must be outside the repository")
    DATA.mkdir(exist_ok=True)
    meta, annual, monthly, members, prodcom, labels = {}, {}, {}, {}, {}, {}
    for f in sorted(raw.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        meta[f.name] = d.get("updated")
        if f.name.startswith("prodcom_"):
            lab = d["dimension"]["product"]["category"]["label"]
            labels.update(lab)
            for c, v in cells(d):
                if c.get("decl") not in (None, "EU27_2020", "2027") and c.get("decl"):
                    pass
                prodcom[(c["product"], c.get("decl", c.get("reporter", "")), c["time"], c["indicators"])] = v
            continue
        for c, v in cells(d):
            flow = {"1": "imports", "2": "exports"}[c["flow"]]
            ind = {"VALUE_IN_EUROS": "eur", "QUANTITY_IN_100KG": "kg", "SUPPLEMENTARY_QUANTITY": "kg_n"}[c["indicators"]]
            if ind == "kg":
                v = v * 100
            if f.name.startswith("lines_annual") or f.name.startswith("goods_annual"):
                annual.setdefault((c["product"], flow, c["time"], c["partner"]), {})[ind] = v
            elif f.name.startswith("key_monthly") or f.name.startswith("tariff_monthly"):
                monthly.setdefault((c["product"], c["time"], c["partner"]), {})[ind] = v
            elif f.name.startswith("members_annual"):
                members.setdefault((c["product"], c["time"], c["reporter"], c["partner"]), {})[ind] = v

    def write(name, header, rows):
        with (DATA / name).open("w", encoding="utf-8", newline="\n") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)

    num = lambda x: "" if x is None else (int(round(x)) if abs(x - round(x)) < 1e-9 else round(x, 1))
    write("eu_trade_annual.csv", ["code", "flow", "year", "country", "kg", "eur", "kg_n"],
          [[k[0], k[1], k[2], k[3], num(v.get("kg")), num(v.get("eur")), num(v.get("kg_n"))] for k, v in sorted(annual.items())])
    write("eu_monthly.csv", ["code", "month", "country", "kg", "eur"],
          [[k[0], k[1], k[2], num(v.get("kg")), num(v.get("eur"))] for k, v in sorted(monthly.items())])
    write("eu_members_annual.csv", ["code", "year", "importer", "origin", "kg", "eur"],
          [[k[0], k[1], k[2], k[3], num(v.get("kg")), num(v.get("eur"))] for k, v in sorted(members.items())
           if k[3] != k[2]])
    write("eu_prodcom.csv", ["code", "label", "area", "year", "indicator", "value"],
          [[k[0], labels.get(k[0], ""), k[1], k[2], k[3], v] for k, v in sorted(prodcom.items()) if k[1] in ("EU27_2020", "")])
    upd = sorted({v for v in meta.values() if v})
    (DATA / "eurostat_meta.json").write_text(json.dumps({"updates": upd, "files": meta}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("annual", len(annual), "monthly", len(monthly), "members", len(members), "prodcom", len(prodcom), "updates", upd)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
