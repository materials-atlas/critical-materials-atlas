"""Turn saved Eurostat responses into the small data files the EV study builder reads.

Reads files outside the repository (the download cache), so the site build never runs it.

    python ev-chain/pull_ev_records.py --cache DIR

DIR holds the raw responses written by `fetch_ev_records.py`: `comext/<code>_*.json` (Comext DS-045409)
and `eurostat/carpda_eu_members.json` (road_eqr_carpda). The PRODCOM and export figures are copied
from the shared layer `europe-own/data/ev-chain.json`, which is read and never written.

Writes (in ev-chain/data/):
  comext_ev.json       monthly cells by member state (China and all extra-EU origins), monthly EU-27
                       totals, monthly EU-27 cells by declared origin (battery-electric line), and
                       annual EU-27 imports by declared origin
  registrations.json   new passenger-car registrations by type of motor energy, EU-27 and members
  prodcom_ev.json      EU sold production of electric and plug-in vehicles, and extra-EU exports
Every number is copied or summed; nothing is estimated here.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SHARED = HERE.parent / "europe-own" / "data" / "ev-chain.json"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
LINES = {
    "87038010": "battery-electric, new",
    "87038090": "battery-electric, used",
    "87036010": "petrol plug-in hybrid, new",
    "87036090": "petrol plug-in hybrid, used",
    "87037000": "diesel plug-in hybrid, new and used",
    "87034010": "petrol hybrid not plugged in, new",
    "87034090": "petrol hybrid not plugged in, used",
    "87035000": "diesel hybrid not plugged in, new and used",
    "87071010": "bodies for the industrial assembly of passenger cars",
}
MEMBER_LINES = ("87038010", "87036010", "87034010", "87071010")
ORIGIN_LINES = ("87038010",)
MONTHS = [f"{y}-{m:02d}" for y in range(2022, 2027) for m in range(1, 13) if not (y == 2026 and m > 9)]
YEARS = [str(y) for y in range(2017, 2026)]
IND = ("SUPPLEMENTARY_QUANTITY", "QUANTITY_IN_100KG", "VALUE_IN_EUROS")


def jsonstat(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    ids, sizes = data["id"], data["size"]
    labels = [{i: c for c, i in data["dimension"][d]["category"]["index"].items()} for d in ids]
    cells = {}
    for pos, value in data["value"].items():
        idx, coord = int(pos), []
        for size, lab in zip(reversed(sizes), reversed(labels)):
            idx, off = divmod(idx, size)
            coord.append(lab[off])
        row = dict(zip(ids, reversed(coord)))
        cells[tuple(row[d] for d in ids if d not in ("indicators",))] = cells.get(
            tuple(row[d] for d in ids if d not in ("indicators",)), {})
        cells[tuple(row[d] for d in ids if d not in ("indicators",))][row.get("indicators")] = value
    return data, cells


def triple(cell):
    """[units, kg, euros] from one Comext cell; mass is published in 100 kg."""
    if not cell:
        return None
    su = cell.get("SUPPLEMENTARY_QUANTITY") or 0
    kg = round((cell.get("QUANTITY_IN_100KG") or 0) * 100)
    eur = cell.get("VALUE_IN_EUROS") or 0
    return [int(su), int(kg), int(eur)]


def key_index(data):
    return [d for d in data["id"] if d != "indicators"]


def comext(cache):
    folder = cache / "comext"
    updated = set()
    member_monthly, eu_monthly, annual_origin, ytd_origin, origin_monthly = {}, {}, {}, {}, {}
    labels = {}
    for code in LINES:
        files = [folder / f"{code}_monthly_members_cn_ext.json"]
        if (folder / f"{code}_monthly2022_members_cn_ext.json").exists():
            files.append(folder / f"{code}_monthly2022_members_cn_ext.json")
        if code in MEMBER_LINES:
            block = {}
            for path in files:
                data, cells = jsonstat(path)
                updated.add(data["updated"])
                dims = key_index(data)
                for key, cell in cells.items():
                    row = dict(zip(dims, key))
                    partner = "CN" if row["partner"] == "CN" else "EXT"
                    series = block.setdefault(row["reporter"], {}).setdefault(partner, [None] * len(MONTHS))
                    series[MONTHS.index(row["time"])] = triple(cell)
            member_monthly[code] = dict(sorted(block.items()))
        # EU-27 monthly, China and all extra-EU origins
        block = {"CN": [None] * len(MONTHS), "EXT": [None] * len(MONTHS)}
        for name in (f"{code}_monthly_eu_allpartners.json", f"{code}_monthly2022_eu_allpartners.json"):
            if not (folder / name).exists():
                continue
            data, cells = jsonstat(folder / name)
            updated.add(data["updated"])
            dims = key_index(data)
            labels.update(data["dimension"]["partner"]["category"]["label"])
            ytd = {}
            for key, cell in cells.items():
                row = dict(zip(dims, key))
                if row["partner"] in ("CN", "EXT_EU27_2020"):
                    block["CN" if row["partner"] == "CN" else "EXT"][MONTHS.index(row["time"])] = triple(cell)
                if code in ORIGIN_LINES and len(row["partner"]) == 2 and row["partner"] not in MEMBERS:
                    series = origin_monthly.setdefault(code, {}).setdefault(row["partner"], [None] * len(MONTHS))
                    series[MONTHS.index(row["time"])] = triple(cell)
                if (row["time"].startswith("2026-") and len(row["partner"]) == 2
                        and row["partner"] not in MEMBERS):
                    slot = ytd.setdefault(row["partner"], [0, 0, 0])
                    for i, v in enumerate(triple(cell)):
                        slot[i] += v
            if ytd:
                ytd_origin[code] = {k: v for k, v in sorted(ytd.items(), key=lambda kv: -kv[1][0]) if v[0] or v[2]}
        eu_monthly[code] = block
        # EU-27 annual by declared origin (extra-EU partners only)
        data, cells = jsonstat(folder / f"{code}_annual_eu_allpartners.json")
        updated.add(data["updated"])
        dims = key_index(data)
        years = {}
        for key, cell in cells.items():
            row = dict(zip(dims, key))
            partner = row["partner"]
            if partner == "EXT_EU27_2020" or (len(partner) == 2 and partner not in MEMBERS):
                years.setdefault(row["time"], {})[partner] = triple(cell)
        annual_origin[code] = {y: dict(sorted(v.items(), key=lambda kv: -(kv[1][0] if kv[1] else 0)))
                               for y, v in sorted(years.items())}
    used = set()
    for blocks in annual_origin.values():
        for year in blocks.values():
            used.update(year)
    for block in ytd_origin.values():
        used.update(block)
    if len(updated) != 1:
        raise SystemExit(f"Comext responses come from different releases: {sorted(updated)}")
    return {
        "dataset": "Eurostat Comext DS-045409 (EU trade since 1988 by HS2-4-6 and CN8)",
        "updated": updated.pop(),
        "retrieved": "2026-12-13",
        "flow": "imports",
        "cell": "[units (supplementary quantity), net mass in kg, statistical value in euros]",
        "partners": "CN = declared origin China; EXT = all origins outside the EU-27 (EXT_EU27_2020)",
        "lines": LINES,
        "months": MONTHS,
        "member_monthly": member_monthly,
        "eu_monthly": eu_monthly,
        "annual_origin": annual_origin,
        "origin_monthly": origin_monthly,
        "jan_sep_2026_origin": ytd_origin,
        "origin_names": {k: labels[k] for k in sorted(used) if k in labels},
    }


def registrations(cache):
    data, cells = jsonstat(cache / "eurostat" / "carpda_eu_members.json")
    dims = key_index(data)
    out = {}
    for key, value in cells.items():
        row = dict(zip(dims, key))
        if row["geo"] != "EU27_2020" and row["geo"] not in MEMBERS:
            continue
        out.setdefault(row["mot_nrg"], {}).setdefault(row["geo"], {})[row["time"]] = value[None]
    return {
        "dataset": "Eurostat road_eqr_carpda, new passenger cars by type of motor energy",
        "updated": data["updated"],
        "retrieved": "2026-12-13",
        "unit": "number of newly registered passenger cars",
        "energy_labels": {k: data["dimension"]["mot_nrg"]["category"]["label"][k] for k in out},
        "rows": out,
    }


def prodcom():
    shared = json.loads(SHARED.read_text(encoding="utf-8"))
    keep = {}
    for product in shared["products"]:
        if product["key"] not in ("bev", "phev"):
            continue
        keep[product["key"]] = {
            "name": product["name"],
            "production": product["production"],
            "exports": product["exports"]["years"],
            "export_destinations": product["exports"]["destinations"],
        }
    return {
        "source": "Shared layer europe-own/data/ev-chain.json (Eurostat PRODCOM DS-059358 to 2024, DS-059367 for 2025; "
                  "Comext exports)",
        "sources": shared["sources"]["production"],
        "flags": shared["definitions"]["production_flags"],
        "products": keep,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    cache = Path(parser.parse_args().cache).resolve()
    if HERE.parent in cache.parents:
        raise SystemExit("The cache must be outside the repository.")
    DATA.mkdir(exist_ok=True)
    for name, record in (("comext_ev.json", comext(cache)), ("registrations.json", registrations(cache)),
                         ("prodcom_ev.json", prodcom())):
        text = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        (DATA / name).write_text(text + "\n", encoding="utf-8", newline="\n")
        print("Wrote", name, len(text), "bytes")


if __name__ == "__main__":
    main()
