"""Make the small tables in `defence-chain/data/` from downloaded responses and other Atlas files.

Reads files outside the study folder and outside the repository, so the site build never calls it.
Run by hand from the repository root after `fetch_defence_comext.py`:

    python defence-chain/pull_defence_tables.py --cache DIR

It reads
* the Comext responses cached by `fetch_defence_comext.py` (DIR, outside the repository);
* `europe-own/data/defence-chain.json` (the shared EU trade and PRODCOM layer, read only);
* `out/export_controls.json`, `out/mined_years.json`, `magnet-chain/out/comext_audit.json` and
  `magnet-chain/us_census_magnets.json` (read only), slices of which the builder used to read in place.

and writes, in `data/`, JSON files the builder reads and one CSV for download. No network access.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"
EU = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
NOT_ORIGINS = {"EXT_EA", "EXT_EA21", "EXT_EU", "EXT_EU27_2020", "EXT_EU28", "EU27_2020_INTRA", "INT_EU27_2020",
               "WORLD", "EA", "EU", "EU27_2020", "EU28", "EUROZONE"}
GA, GE = "81129289", "81129295"
SB = {"81101000": "metal", "26171000": "ore", "28258000": "oxide", "28309011": "sulphides"}
FIRST_YEAR, LAST_MONTH = 2022, "202609"
WINDOWS = {"earlier": ("202208", "202407"), "later": ("202504", "202509")}


def cells(path):
    """Yield (dimension values, value) from a JSON-stat response."""
    d = json.loads(path.read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    inverse = [{v: k for k, v in d["dimension"][i]["category"]["index"].items()} for i in ids]
    for key, value in d["value"].items():
        k, coords = int(key), []
        for s in reversed(size):
            coords.append(k % s)
            k //= s
        coords.reverse()
        yield {ids[j]: inverse[j][coords[j]] for j in range(len(ids))}, value


def records(cache, code, reporter):
    """{(reporter, partner, YYYYMM): {"kg":, "eur":}} for one line."""
    out = {}
    for year in range(FIRST_YEAR, int(LAST_MONTH[:4]) + 1):
        path = cache / f"{code}_{reporter}_{year}.json"
        if not path.exists():
            raise SystemExit(f"missing download {path.name}: run fetch_defence_comext.py first")
        for dims, value in cells(path):
            month = dims["time"].replace("-", "").replace("M", "")
            row = out.setdefault((dims["reporter"], dims["partner"], month), {"kg": 0.0, "eur": 0.0})
            if dims["indicators"] == "QUANTITY_IN_100KG":
                row["kg"] += value * 100
            elif dims["indicators"] == "VALUE_IN_EUROS":
                row["eur"] += value
    return out


def month_list():
    out = []
    for year in range(FIRST_YEAR, int(LAST_MONTH[:4]) + 1):
        out += [f"{year}{m:02d}" for m in range(1, 13) if f"{year}{m:02d}" <= LAST_MONTH]
    return out


def is_origin(partner):
    return partner not in NOT_ORIGINS and partner not in EU and not partner.startswith(("EXT", "INT"))


def ga_ge(cache):
    months = month_list()
    out, csv_rows = {}, []
    for code, name in ((GA, "gallium"), (GE, "germanium")):
        eu = records(cache, code, "EU27_2020")
        monthly = []
        for m in months:
            total = eu.get(("EU27_2020", "EXT_EU27_2020", m), {"kg": 0.0, "eur": 0.0})
            origins = {p: v for (r, p, mm), v in eu.items() if mm == m and is_origin(p) and (v["kg"] or v["eur"])}
            if abs(sum(v["kg"] for v in origins.values()) - total["kg"]) > 1:
                raise SystemExit(f"{name} {m}: origins do not add to the extra-EU total")
            monthly.append({"month": m, "kg": round(total["kg"]), "eur": round(total["eur"]),
                            "origins": {p: {"kg": round(v["kg"]), "eur": round(v["eur"])} for p, v in sorted(origins.items())}})
            for p, v in sorted(origins.items()):
                csv_rows.append((name, code, f"{m[:4]}-{m[4:]}", p, round(v["kg"]), round(v["eur"])))
        members = records(cache, code, "MEMBERS")
        by_member = {}
        for (r, p, m), v in members.items():
            if not is_origin(p):
                continue
            year = m[:4]
            row = by_member.setdefault(r, {}).setdefault(year, {"kg": 0.0, "eur": 0.0, "china_kg": 0.0, "origins": {}})
            row["kg"] += v["kg"]
            row["eur"] += v["eur"]
            if p == "CN":
                row["china_kg"] += v["kg"]
            row["origins"][p] = row["origins"].get(p, 0.0) + v["kg"]
        for r, years in by_member.items():
            for year, row in years.items():
                row.update(kg=round(row["kg"]), eur=round(row["eur"]), china_kg=round(row["china_kg"]),
                           origins={p: round(k) for p, k in sorted(row["origins"].items(), key=lambda x: -x[1]) if round(k)})
        out[name] = {"code": code, "monthly": monthly, "members": by_member}
    return out, csv_rows


def antimony_forms(cache):
    """Extra-EU imports by form: calendar years, and the two windows of the filed series (UK partners left out)."""
    out = {}
    for code, form in SB.items():
        eu = records(cache, code, "EU27_2020")
        years, windows = {}, {}
        for (r, p, m), v in eu.items():
            if p != "EXT_EU27_2020" and not is_origin(p):
                continue
            if p == "EXT_EU27_2020":
                y = years.setdefault(m[:4], {"kg": 0.0, "eur": 0.0, "china_kg": 0.0, "months": set()})
                y["kg"] += v["kg"]
                y["eur"] += v["eur"]
                y["months"].add(m)
            elif p == "CN":
                years.setdefault(m[:4], {"kg": 0.0, "eur": 0.0, "china_kg": 0.0, "months": set()})["china_kg"] += v["kg"]
        for name, (start, end) in WINDOWS.items():
            inside = [(p, m, v) for (r, p, m), v in eu.items() if start <= m <= end and is_origin(p) and p not in ("GB", "XI")]
            n = len({m for m in month_list() if start <= m <= end})
            windows[name] = {"start": start, "end": end, "months": n,
                             "tonnes_per_month": round(sum(v["kg"] for p, m, v in inside) / 1000 / n, 2),
                             "china_tonnes_per_month": round(sum(v["kg"] for p, m, v in inside if p == "CN") / 1000 / n, 2),
                             "eur_per_month": round(sum(v["eur"] for p, m, v in inside) / n)}
        out[form] = {"code": code, "years": {y: {"kg": round(v["kg"]), "eur": round(v["eur"]), "china_kg": round(v["china_kg"]),
                                                 "months": len(v["months"])} for y, v in sorted(years.items())},
                     "windows": windows}
    return out


def shared_slices():
    layer = json.loads((ROOT / "europe-own/data/defence-chain.json").read_text(encoding="utf-8"))
    keep = {}
    for p in layer["products"]:
        keep[p["key"]] = {
            "name": p["name"], "lines": [{"code": l["code"], "text": l["text"]} for l in p["lines"]],
            "imports": {y: {"kg": v["kg"], "eur": v["eur"]} for y, v in p["imports"]["years"].items()},
            "china_kg": {y: next((o["kg"].get(y) for o in p["imports"]["origins"] if o["origin"] == "CN"), 0) for y in p["imports"]["years"]},
            "exports": {y: {"kg": v["kg"], "eur": v["eur"]} for y, v in p["exports"]["years"].items()},
            "production": [{"code": q["code"], "dataset": q["dataset"], "label": q["label"], "unit": q["unit"],
                            "years": {y: {"eu27": v["eu27"], "members_published": v["members_published"],
                                          "members_confidential": v["members_confidential"]} for y, v in q["years"].items()}}
                           for q in p["production"]],
        }
    return {"source": "europe-own/data/defence-chain.json", "trade": layer["sources"]["trade"],
            "production_sources": layer["sources"]["production"], "products": keep}


def other_atlas_files():
    controls = json.loads((ROOT / "out/export_controls.json").read_text(encoding="utf-8"))
    c5 = [r for r in controls["results"] if r["control"] == "C5" and r["importer"] in ("EU", "US")]
    mined = json.loads((ROOT / "out/mined_years.json").read_text(encoding="utf-8"))
    comext = json.loads((ROOT / "magnet-chain/out/comext_audit.json").read_text(encoding="utf-8"))
    census = json.loads((ROOT / "magnet-chain/us_census_magnets.json").read_text(encoding="utf-8"))
    return {
        "export_controls_c5.json": {"source": "out/export_controls.json (filed export-controls analysis), control C5",
                                    "results": c5},
        "mined_years.json": {"source": "out/mined_years.json (Atlas BGS series)",
                             **{m: mined[m] for m in ("antimony", "tungsten")}},
        "magnet_comext_2024.json": {"source": "magnet-chain/out/comext_audit.json", "dataset": comext["dataset"],
                                    "product": comext["product"], "query": comext["annual"]["query"],
                                    "row_2024": comext["annual"]["rows"]["2024"]},
        "us_magnets_census.json": {"source": "magnet-chain/us_census_magnets.json (US Census Bureau, HS10 general imports)",
                                   "retrieved": census["retrieved"], "suffixes": census["suffixes"], "fields": census["fields"],
                                   "years": census["years"]},
    }


def write(name, obj):
    (DATA / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    cache = Path(parser.parse_args().cache).resolve()
    DATA.mkdir(exist_ok=True)
    gg, rows = ga_ge(cache)
    meta = {"source": "Eurostat Comext DS-045409, monthly, imports (flow 1)", "updated": "2026-11-13",
            "selection": "EU-27 imports from outside the EU (partner EXT_EU27_2020) and each member state's imports from "
                         "outside the EU; origins are the declared partner countries", "unit": "kg net mass; EUR statistical value",
            "last_month": LAST_MONTH}
    write("ga_ge_comext.json", {**meta, **gg})
    with (DATA / "ga_ge_monthly.csv").open("w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle, lineterminator="\n")
        w.writerow(("metal", "cn8", "month", "origin", "kg", "eur"))
        w.writerows(rows)
    write("antimony_forms.json", {**meta, "selection_windows": "extra-EU imports; United Kingdom and Northern Ireland "
                                  "partner codes left out, as in the filed series", "forms": antimony_forms(cache)})
    write("europe_own_slices.json", shared_slices())
    for name, obj in other_atlas_files().items():
        write(name, obj)
    print("wrote", sorted(p.name for p in DATA.iterdir()))


if __name__ == "__main__":
    main()
