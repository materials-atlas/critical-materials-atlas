"""Refresh the study's Eurostat records: Comext trade for seven CN8 lines, end-of-life vehicles and
new passenger cars by type of motor energy. Downloads from Eurostat, so the site build never calls it.
No key or account is needed. Run from the repository root:

    python pgm-catalyst-chain/fetch_eu_records.py

Writes, in pgm-catalyst-chain/data/:
  eu_trade_by_origin.json    EU-27 extra-EU imports and exports by declared origin or destination, per year
  eu_trade_by_member.json    each member state's extra-EU imports (and exports) per line and year, with its
                             five largest partners by mass
  palladium_monthly.csv      month, flow, origin, grams, eur: EU-27 imports of palladium (71102100) by origin
  palladium_russia_by_member.csv  month, importer, grams, eur: member states' imports of Russian-origin palladium
  eu_end_of_life_vehicles.csv     year, area, vehicles, catalysts_recycled_t
  eu_new_cars.csv                 year, area, powertrain, cars
"""
from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
COMEXT = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
STAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{}?format=JSON&lang=EN"
EU = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
INTRA = {"QR", "QV", "QY"}
IND = ("QUANTITY_IN_100KG", "VALUE_IN_EUROS", "SUPPLEMENTARY_QUANTITY")
LINES = {
    "71101100": "Platinum, unwrought or in powder form",
    "71102100": "Palladium, unwrought or in powder form",
    "71103100": "Rhodium, unwrought or in powder form",
    "71151000": "Catalysts in the form of wire cloth or grill, of platinum",
    "38151200": "Supported catalysts with precious metal or a precious-metal compound as the active substance",
    "84213200": "Catalytic converters or particulate filters, whether or not combined, for purifying or filtering exhaust gases from internal combustion engines",
    "71129200": "Waste and scrap of platinum, including metal clad with platinum and other waste containing platinum or platinum compounds, of a kind used principally for the recovery of precious metal",
}
METALS = ("71101100", "71102100", "71103100")
YEARS = [str(y) for y in range(2015, 2026)]
MONTHS = [f"{y}-{m:02d}" for y in range(2019, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-09"]


def get(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r:
        return json.load(r)


def cells(d):
    ids, sizes = d["id"], d["size"]
    inv = [{i: k for k, i in d["dimension"][dim]["category"]["index"].items()} for dim in ids]
    for pos, val in d["value"].items():
        p, coords = int(pos), []
        for size, lab in reversed(list(zip(sizes, inv))):
            p, off = divmod(p, size)
            coords.append(lab[off])
        yield dict(zip(ids, reversed(coords))), val


def comext(freq, reporters, flows, products, times, partners=()):
    q = {"format": "JSON", "lang": "EN", "freq": freq, "reporter": reporters, "flow": flows, "product": products,
         "indicators": IND, "time": times}
    if partners:
        q["partner"] = partners
    d = get(f"{COMEXT}?{urlencode(q, doseq=True)}")
    out = {}
    for c, v in cells(d):
        k = (c["reporter"], c["flow"], c["product"], c["partner"], c["time"])
        r = out.setdefault(k, {"kg": 0, "eur": 0, "g": None})
        if c["indicators"] == "QUANTITY_IN_100KG":
            r["kg"] = int(Decimal(str(v)) * 100)
        elif c["indicators"] == "VALUE_IN_EUROS":
            r["eur"] = int(v)
        else:
            r["g"] = int(v)
    return out, d["dimension"]["partner"]["category"]["label"], d["updated"]


def single(code):
    return len(code) == 2 and code not in EU and code not in INTRA


def main():
    DATA.mkdir(exist_ok=True)
    labels, updated = {}, set()
    by_origin = {"source": "Eurostat Comext DS-045409", "units": {"kg": "net mass, kilograms", "eur": "statistical value, euros",
                 "g": "supplementary unit (grams of metal) where the line has one"}, "lines": {}}
    for code in LINES:
        years = YEARS if code in METALS else YEARS[4:]
        cellmap, lab, upd = comext("A", ["EU27_2020"], ["1", "2"], [code], years)
        labels.update(lab)
        updated.add(upd)
        line = {"title": LINES[code], "flows": {}}
        for flow, name in (("1", "imports"), ("2", "exports")):
            per = {}
            for y in years:
                tot = cellmap.get(("EU27_2020", flow, code, "EXT_EU27_2020", y))
                if not tot:
                    continue
                parts = {p: v for (r, f, c, p, t), v in cellmap.items() if f == flow and t == y and single(p)}
                per[y] = {"total": tot, "partners": dict(sorted(parts.items(), key=lambda kv: -kv[1]["kg"]))}
            line["flows"][name] = per
        by_origin["lines"][code] = line
    by_origin["partner_names"] = {k: labels[k] for k in sorted({p for l in by_origin["lines"].values()
                                  for f in l["flows"].values() for y in f.values() for p in y["partners"]})}
    by_origin["updated"] = sorted(updated)
    (DATA / "eu_trade_by_origin.json").write_text(json.dumps(by_origin, indent=1, ensure_ascii=False) + "\n",
                                                  encoding="utf-8", newline="\n")

    by_member = {"source": "Eurostat Comext DS-045409", "basis": "each member state's trade with countries outside the EU",
                 "lines": {}}
    for code in LINES:
        flows = ["1"] if code in METALS else ["1", "2"]
        years = YEARS[4:]
        rec = {}
        for flow in flows:
            cellmap, lab, upd = comext("A", EU, [flow], [code], years)
            labels.update(lab)
            name = "imports" if flow == "1" else "exports"
            per = {}
            for y in years:
                rows = {}
                for m in EU:
                    tot = cellmap.get((m, flow, code, "EXT_EU27_2020", y))
                    if not tot or not (tot["kg"] or tot["eur"]):
                        continue
                    parts = sorted(((p, v) for (r, f, c, p, t), v in cellmap.items() if r == m and t == y and single(p)),
                                   key=lambda kv: -kv[1]["kg"])
                    rows[m] = {"extra_eu": tot, "partners": dict(parts[:5])}
                per[y] = dict(sorted(rows.items(), key=lambda kv: -kv[1]["extra_eu"]["kg"]))
            rec[name] = per
        by_member["lines"][code] = {"title": LINES[code], "flows": rec}
    by_member["partner_names"] = {k: labels[k] for k in sorted(labels) if single(k)}
    (DATA / "eu_trade_by_member.json").write_text(json.dumps(by_member, indent=1, ensure_ascii=False) + "\n",
                                                  encoding="utf-8", newline="\n")

    cellmap, lab, upd = comext("M", ["EU27_2020"], ["1"], ["71102100"], MONTHS)
    with open(DATA / "palladium_monthly.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["month", "origin", "grams", "eur"])
        for (r, f, c, p, t), v in sorted(cellmap.items(), key=lambda kv: (kv[0][4], kv[0][3])):
            if p == "EXT_EU27_2020" or single(p):
                w.writerow([t, "all_extra_eu" if p == "EXT_EU27_2020" else p, v["g"] if v["g"] is not None else "", v["eur"]])
    cellmap, lab, upd = comext("M", EU, ["1"], ["71102100"], MONTHS, partners=["RU"])
    with open(DATA / "palladium_russia_by_member.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["month", "importer", "grams", "eur"])
        for (r, f, c, p, t), v in sorted(cellmap.items(), key=lambda kv: (kv[0][4], kv[0][0])):
            w.writerow([t, r, v["g"] if v["g"] is not None else "", v["eur"]])

    elv = get(STAT.format("env_waselvt"))
    det = get(STAT.format("env_waselv"))
    rows = {}
    for c, v in cells(elv):
        if c["wst_oper"] == "GEN" and c["unit"] == "NR":
            rows.setdefault((c["time"], c["geo"]), {})["vehicles"] = int(v)
    for c, v in cells(det):
        if c["wst_oper"] == "RCY" and c["waste"] == "W1608":
            rows.setdefault((c["time"], c["geo"]), {})["catalysts_recycled_t"] = int(v)
    with open(DATA / "eu_end_of_life_vehicles.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["year", "area", "vehicles", "catalysts_recycled_t"])
        for (y, g), r in sorted(rows.items()):
            w.writerow([y, g, r.get("vehicles", ""), r.get("catalysts_recycled_t", "")])
    cars = get(STAT.format("road_eqr_carpda"))
    with open(DATA / "eu_new_cars.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["year", "area", "powertrain", "cars"])
        for c, v in sorted(cells(cars), key=lambda cv: (cv[0]["time"], cv[0]["geo"], cv[0]["mot_nrg"])):
            if c["geo"] == "EU27_2020":
                w.writerow([c["time"], c["geo"], c["mot_nrg"], int(v)])
    meta = {"comext_updated": sorted(updated | {upd}), "env_waselvt": elv["updated"], "env_waselv": det["updated"],
            "road_eqr_carpda": cars["updated"]}
    (DATA / "eurostat_vintage.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote", ", ".join(sorted(p.name for p in DATA.glob("*") if p.suffix in (".json", ".csv"))))


if __name__ == "__main__":
    main()
