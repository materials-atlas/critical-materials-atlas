"""Turn the cached Eurostat responses into the small tables the magnesium builder reads.

Reads the cache written by fetch_magnesium_comext.py (outside the repository); writes to data/. No network.

    python magnesium-chain/pull_magnesium_tables.py --cache DIR

Writes:
* data/eu_trade_annual.csv   year, line, flow, country, kg, eur: EU-27 imports by origin and exports by
                             destination, every partner and the EXT_EU27_2020 total, 2019 to 2025;
* data/eu_trade_members.csv  year, line, flow, member, counterpart, kg, eur: each member state's trade with
                             partners outside the EU (EXT_EU27_2020) and with China (CN), 2019 to 2025;
* data/eu_monthly.csv        month, line, origin, kg, eur: EU-27 imports by origin, lines of heading 8104,
                             January 2019 to the last month;
* data/members_monthly.csv   month, line, importer, origin, kg, eur: member states' imports from outside the
                             EU and from China, the three primary metal lines;
* data/prodcom.json          sold production, exports and imports of the three PRODCOM codes, with flags and
                             rounding bases, for the EU-27 and every member state that reports a figure;
* data/goods_2025.json       EU-27 imports in 2025 of passenger cars (heading 8703 by mass and value from outside
                             the EU, 2019 to 2025; the 26 car lines at eight digits by origin in 2025, with the
                             number of cars) and of eight headings
                             of goods that carry magnesium, from outside the EU and from China;
* data/pull_versions.json    the update stamp of each dataset read.
Masses are net mass in kilograms (Comext QUANTITY_IN_100KG times 100); values are nominal euros.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
LINES = ("81041100", "81041900", "81042000", "81043000", "81049000", "25191000", "25199010", "25199030", "25199090")
FLOW = {"1": "import", "2": "export"}


def cells(path):
    """Yield (labels dict, value) for every cell of a JSON-stat response."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    ids, sizes = d["id"], d["size"]
    cats = [sorted(d["dimension"][k]["category"]["index"].items(), key=lambda kv: kv[1]) for k in ids]
    for n, combo in enumerate(itertools.product(*cats)):
        v = d["value"].get(str(n))
        if v is None:
            continue
        yield {k: c[0] for k, c in zip(ids, combo)}, v


def stamp(path):
    return json.loads(Path(path).read_text(encoding="utf-8")).get("updated")


def gather(path, keys):
    """Sum the two indicators into rows keyed by the given dimensions."""
    out = {}
    for lab, v in cells(path):
        key = tuple(lab[k] for k in keys)
        rec = out.setdefault(key, {"kg": 0.0, "eur": 0.0})
        if lab["indicators"] == "QUANTITY_IN_100KG":
            rec["kg"] += v * 100
        elif lab["indicators"] == "VALUE_IN_EUROS":
            rec["eur"] += v
        elif lab["indicators"] == "SUPPLEMENTARY_QUANTITY":
            rec["units"] = rec.get("units", 0.0) + v
    return out


def write_csv(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def kg(x):
    return int(round(x))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    cache = Path(ap.parse_args().cache)
    DATA.mkdir(exist_ok=True)
    versions = {}

    rows = []
    for code in LINES:
        p = cache / f"{code}_annual_eu.json"
        versions[p.name] = stamp(p)
        for (t, partner, flow), r in sorted(gather(p, ("time", "partner", "flow")).items()):
            if partner in ("WORLD", "EXT_EU27_2020", "INT_EU27_2020") or len(partner) == 2:
                rows.append((t, code, FLOW[flow], partner, kg(r["kg"]), kg(r["eur"])))
    write_csv("eu_trade_annual.csv", ("year", "line", "flow", "country", "kg", "eur"), rows)

    rows = []
    for code in LINES:
        p = cache / f"{code}_annual_members.json"
        versions[p.name] = stamp(p)
        for (t, rep, partner, flow), r in sorted(gather(p, ("time", "reporter", "partner", "flow")).items()):
            rows.append((t, code, FLOW[flow], rep, partner, kg(r["kg"]), kg(r["eur"])))
    write_csv("eu_trade_members.csv", ("year", "line", "flow", "member", "counterpart", "kg", "eur"), rows)

    rows = []
    for code in LINES[:5]:
        p = cache / f"{code}_monthly_eu.json"
        versions[p.name] = stamp(p)
        for (t, partner), r in sorted(gather(p, ("time", "partner")).items()):
            if partner in ("EXT_EU27_2020", "INT_EU27_2020") or len(partner) == 2:
                rows.append((t, code, partner, kg(r["kg"]), kg(r["eur"])))
    write_csv("eu_monthly.csv", ("month", "line", "origin", "kg", "eur"), rows)

    rows = []
    for code in ("81041100", "81041900", "81043000"):
        for p in sorted(cache.glob(f"{code}_monthly_members_*.json")):
            versions[p.name] = stamp(p)
            for (t, rep, partner), r in sorted(gather(p, ("time", "reporter", "partner")).items()):
                rows.append((t, code, rep, partner, kg(r["kg"]), kg(r["eur"])))
    write_csv("members_monthly.csv", ("month", "line", "importer", "origin", "kg", "eur"), rows)

    prodcom = {"dataset": "Eurostat PRODCOM DS-059358 (2019 to 2024) and DS-059367 (2025)", "unit": "kg and euro",
               "codes": {}}
    for ds in ("DS-059358", "DS-059367"):
        for p in sorted(cache.glob(f"{ds}_*.json")):
            versions[p.name] = stamp(p)
            d = json.loads(p.read_text(encoding="utf-8"))
            code = next(iter(d["dimension"]["product"]["category"]["index"]))
            label = d["dimension"]["product"]["category"]["label"][code]
            rec = prodcom["codes"].setdefault(code, {"label": label, "data": {}})
            for lab, v in cells(p):
                if lab["reporter"] in ("EU15", "EU28"):
                    continue
                rec["data"].setdefault(lab["reporter"], {}).setdefault(lab["time"], {})[lab["indicators"]] = v
    (DATA / "prodcom.json").write_text(json.dumps(prodcom, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    goods = {"note": "EU-27 imports in 2025; kg net mass, euro, cars in number (supplementary quantity)."}
    p = cache / "8703_annual_eu.json"
    versions[p.name] = stamp(p)
    goods["cars_from_outside_eu"] = {t: {"units": kg(r.get("units", 0)), "kg": kg(r["kg"]), "eur": kg(r["eur"])}
                                     for (t,), r in sorted(gather(p, ("time",)).items())}
    p = cache / "cars_cn8_2025.json"
    if p.exists():
        versions[p.name] = stamp(p)
        goods["cars_2025_by_origin"] = {partner: {"units": kg(r.get("units", 0)), "kg": kg(r["kg"]), "eur": kg(r["eur"])}
                                        for (partner,), r in sorted(gather(p, ("partner",)).items())
                                        if partner in ("EXT_EU27_2020", "WORLD") or len(partner) == 2}
    p = cache / "goods_hs4_2025.json"
    if p.exists():
        versions[p.name] = stamp(p)
        goods["headings_2025"] = {}
        for (prod, partner), r in sorted(gather(p, ("product", "partner")).items()):
            goods["headings_2025"].setdefault(prod, {})[partner] = {"kg": kg(r["kg"]), "eur": kg(r["eur"])}
    (DATA / "goods_2025.json").write_text(json.dumps(goods, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (DATA / "pull_versions.json").write_text(json.dumps(versions, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print("wrote", ", ".join(sorted(x.name for x in DATA.glob("*") if x.suffix in (".csv", ".json"))))


if __name__ == "__main__":
    main()
