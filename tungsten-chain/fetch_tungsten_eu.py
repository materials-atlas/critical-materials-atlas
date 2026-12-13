"""Download Europe's own record for tungsten from Eurostat, and derive the small tables in data/.

Network, run by hand; the page builder never calls it. No key and no account are needed.

    python tungsten-chain/fetch_tungsten_eu.py --cache DIR            (download what is missing, then derive)
    python tungsten-chain/fetch_tungsten_eu.py --cache DIR --derive   (derive only, from the cache)

The cache folder holds the raw Eurostat answers and must be OUTSIDE the repository. The script asks:

* Comext, dataset DS-045409 (EU trade by CN8), for every tungsten line and for the tool and steel lines that carry
  tungsten inside other goods:
    - EU-27 as one importer and exporter, every partner, annual 2019 to 2025;
    - EU-27 imports, every partner, monthly from January 2019 to the latest month published;
    - each of the 27 member states as importer, every partner, annual 2019 to 2025 (tungsten lines only);
    - each member state, imports from China, Vietnam, the United States and outside the EU, monthly from January
      2023 (the lines of the 2025 episode);
* PRODCOM, datasets DS-059358 (product list to 2024, read for 2019 to 2024) and DS-059367 (list from 2025): sold
  production of the tungsten products, for every reporting country, with Eurostat's flags.

It then writes, in tungsten-chain/data/, CSV and JSON tables with the columns importer, origin, kg, eur (never a
reporter and a partner column together). Eurostat data, reused under the Commission's reuse policy (CC BY 4.0).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
COMEXT = "DS-045409"
AGENT = "python-statistics-download/1.0"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
MEMBER_NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "CZ": "Czechia",
                "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece",
                "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg",
                "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia",
                "SI": "Slovenia", "ES": "Spain", "SE": "Sweden"}
TRADE_IND = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")
YEARS = [str(y) for y in range(2019, 2026)]
# the tungsten lines (all valid from 2007 at the latest to today, per the Combined Nomenclature file)
TUNGSTEN = {
    "26110000": "ore", "28418000": "tungstates", "28259040": "oxides", "28499030": "carbide",
    "72028000": "ferrotungsten", "81011000": "powder", "81019400": "unwrought", "81019600": "wire",
    "81019700": "scrap", "81019910": "bars_plates", "81019990": "articles",
    "82090020": "inserts", "82090080": "tips_other",
}
# lines that carry tungsten inside other goods: interchangeable tools with working parts of sintered metal carbide
# or cermets, and high-speed steel bars and rods
EMBEDDED = {
    "82071300": "rock_tools", "82075050": "drills_carbide", "82077010": "milling_carbide", "82078011": "turning_carbide",
    "82079071": "other_tools_carbide", "72281020": "hss_hot", "72281050": "hss_forged", "72281090": "hss_cold",
}
EPISODE = ("28418000", "28259040", "28499030", "81011000", "81019400", "72028000", "26110000", "81019700")
EPISODE_PARTNERS = ("CN", "VN", "US", "EXT_EU27_2020")
EXPORT_MEMBERS = ("26110000", "81019700", "82090020")   # who in the EU exports ore, scrap and inserts
PRODCOM = {  # dataset -> {code: product key}; codes and labels from the two datasets' code lists, read 13 Dec 2026
    "DS-059358": {"07291920": "ore", "20121981": "oxides", "20135115": "tungstates", "20136430": "carbide",
                  "24101250": "ferrotungsten", "24453014": "powder_unwrought", "24453015": "wrought",
                  "25736067": "inserts", "25736090": "tips_other"},
    "DS-059367": {"07290920": "ore", "20121309": "oxides", "20135115": "tungstates", "20136430": "carbide",
                  "24101250": "ferrotungsten", "24453014": "powder_unwrought", "24453015": "wrought",
                  "25636050": "inserts", "25636060": "tips_other"},
}
PRODCOM_YEARS = {"DS-059358": [str(y) for y in range(2019, 2025)], "DS-059367": ["2025"]}
PRODCOM_IND = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
               "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")


def month_list(first, last):
    y, m = (int(x) for x in first.split("-"))
    out = []
    while f"{y}-{m:02d}" <= last:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def plan(last_month):
    reqs = []
    months = month_list("2019-01", last_month)
    ep_months = month_list("2023-01", last_month)
    for code in list(TUNGSTEN) + list(EMBEDDED):
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"),
                       "product": code, "indicators": TRADE_IND, "time": YEARS}, doseq=True)
        reqs.append((f"comext/{code}_annual_eu.json", f"{API}{COMEXT}?{q}"))
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": "EU27_2020", "flow": "1",
                       "product": code, "indicators": TRADE_IND[:2], "time": months}, doseq=True)
        reqs.append((f"comext/{code}_monthly_eu.json", f"{API}{COMEXT}?{q}"))
    for code in TUNGSTEN:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": MEMBERS, "flow": "1",
                       "product": code, "indicators": TRADE_IND[:2], "time": YEARS}, doseq=True)
        reqs.append((f"comext/{code}_annual_members.json", f"{API}{COMEXT}?{q}"))
    for code in EXPORT_MEMBERS:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": MEMBERS, "flow": "2",
                       "product": code, "indicators": TRADE_IND[:2], "time": YEARS}, doseq=True)
        reqs.append((f"comext/{code}_annual_members_exports.json", f"{API}{COMEXT}?{q}"))
    for code in EPISODE:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": MEMBERS, "partner": EPISODE_PARTNERS,
                       "flow": "1", "product": code, "indicators": TRADE_IND[:2], "time": ep_months}, doseq=True)
        reqs.append((f"comext/{code}_monthly_members.json", f"{API}{COMEXT}?{q}"))
    for ds, codes in PRODCOM.items():
        for code in codes:
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_IND,
                           "time": PRODCOM_YEARS[ds]}, doseq=True)
            reqs.append((f"prodcom/{ds}_{code}.json", f"{API}{ds}?{q}"))
    return reqs


def download(cache, last_month, pause):
    log = cache / "requests.log"
    for name, url in plan(last_month):
        target = cache / name
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        rec = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url}
        try:
            with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=300) as r:
                body = r.read()
            d = json.loads(body)
            if isinstance(d, dict) and "value" in d:
                target.write_bytes(body)
                rec.update(result="ok", updated=d.get("updated"), cells=len(d["value"]))
            else:
                rec.update(result="no data set", problem=body[:300].decode("utf-8", "replace"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as e:
            rec.update(result="failed", problem=str(e)[:300])
        with log.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(rec["result"], name, flush=True)
        time.sleep(pause)


def cells(path):
    """JSON-stat answer -> list of dicts, one per published cell, plus labels and the update date."""
    d = json.loads(path.read_text(encoding="utf-8"))
    dims, sizes = d["id"], d["size"]
    keys = []
    for k in dims:
        index = d["dimension"][k]["category"]["index"]
        keys.append(sorted(index, key=index.get))
    out = []
    for flat, val in d["value"].items():
        n, coords = int(flat), []
        for s in reversed(sizes):
            coords.append(n % s)
            n //= s
        coords = coords[::-1]
        rec = {k: keys[i][c] for i, (k, c) in enumerate(zip(dims, coords))}
        rec["value"] = val
        out.append(rec)
    labels = {k: d["dimension"][k]["category"].get("label", {}) for k in dims}
    return out, labels, d.get("updated")


def origin_name(code, label):
    if code == "EXT_EU27_2020":
        return "Extra-EU total"
    base = (label or code).split(" (")[0].strip()
    return {"Korea, Republic of": "South Korea", "Russian Federation": "Russia", "Viet Nam": "Vietnam",
            "Taiwan, Province of China": "Taiwan", "Bolivia, Plurinational State of": "Bolivia",
            "Hong Kong": "Hong Kong", "Türkiye": "Türkiye"}.get(base, base)


def keep_partner(p, label=""):
    """Extra-EU partners only: the extra-EU total and single countries outside the EU (codes not specified
    within intra-Union trade are left out)."""
    if "intra" in (label or "").lower():
        return False
    return p == "EXT_EU27_2020" or (len(p) == 2 and p not in MEMBERS and p not in ("XI",))


def to_kg(ind, v):
    return round(v * 100) if ind == "QUANTITY_IN_100KG" else v


def fold_small(rows, key_cols, origin_col, share=0.02):
    """Keep each origin that holds at least `share` of the mass in at least one group (a line in one period,
    flow and member state), and every origin named China, Vietnam or the United States; fold the rest into
    "Other origins" per group, so sums still hold."""
    tot = {}
    for r in rows:
        if r[origin_col] != "Extra-EU total":
            g = tuple(r[i] for i in key_cols)
            tot[g] = tot.get(g, 0) + r[-2]
    keep = set()
    for r in rows:
        if r[origin_col] == "Extra-EU total":
            continue
        g = tuple(r[i] for i in key_cols)
        if (tot[g] and r[-2] / tot[g] >= share) or r[origin_col] in ("China", "Vietnam", "United States"):
            keep.add((r[0], r[origin_col]))
    out, other = [], {}
    for r in rows:
        if r[origin_col] == "Extra-EU total" or (r[0], r[origin_col]) in keep:
            out.append(r)
        else:
            k = tuple(r[i] for i in key_cols)
            o = other.setdefault(k, [0, 0])
            o[0] += r[-2]
            o[1] += r[-1]
    for k, (kg, eur) in other.items():
        row = list(k)
        row.insert(origin_col, "Other origins")
        out.append(row + [kg, eur])
    return sorted(out)


def write_csv(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote data/" + name, len(rows), "rows")


def derive(cache):
    DATA.mkdir(exist_ok=True)
    lines = {**TUNGSTEN, **EMBEDDED}
    updated = set()
    # 1. EU-27 annual, by origin (imports) and destination (exports)
    annual = {}
    for code in lines:
        recs, labels, upd = cells(cache / "comext" / f"{code}_annual_eu.json")
        updated.add(upd)
        for r in recs:
            if not keep_partner(r["partner"], labels["partner"].get(r["partner"], "")):
                continue
            key = (code, r["time"], "import" if r["flow"] == "1" else "export", r["partner"])
            slot = annual.setdefault(key, {"kg": 0, "eur": 0, "su": None, "name": origin_name(r["partner"], labels["partner"].get(r["partner"]))})
            if r["indicators"] == "VALUE_IN_EUROS":
                slot["eur"] = round(r["value"])
            elif r["indicators"] == "QUANTITY_IN_100KG":
                slot["kg"] = to_kg(r["indicators"], r["value"])
            else:
                slot["su"] = r["value"]
    if any(n["su"] is not None for n in annual.values()):
        raise SystemExit("a tungsten line now carries a supplementary unit: add it to the tables")
    rows = [[c, y, f, n["name"], n["kg"], n["eur"]] for (c, y, f, p), n in sorted(annual.items()) if n["kg"] or n["eur"]]
    write_csv("eu_annual.csv", ["cn8", "year", "flow", "origin", "kg", "eur"], fold_small(rows, (0, 1, 2), 3))
    # 2. EU-27 monthly imports by origin
    monthly = {}
    for code in lines:
        recs, labels, upd = cells(cache / "comext" / f"{code}_monthly_eu.json")
        for r in recs:
            if not keep_partner(r["partner"], labels["partner"].get(r["partner"], "")):
                continue
            key = (code, r["time"], r["partner"])
            slot = monthly.setdefault(key, {"kg": 0, "eur": 0, "name": origin_name(r["partner"], labels["partner"].get(r["partner"]))})
            if r["indicators"] == "VALUE_IN_EUROS":
                slot["eur"] = round(r["value"])
            else:
                slot["kg"] = to_kg(r["indicators"], r["value"])
    rows = [[c, m, n["name"], n["kg"], n["eur"]] for (c, m, p), n in sorted(monthly.items()) if n["kg"] or n["eur"]]
    write_csv("eu_monthly.csv", ["cn8", "month", "origin", "kg", "eur"], fold_small(rows, (0, 1), 2, share=0.10))
    # 3. member states, annual, imports from outside the EU by origin
    members = {}
    for code in TUNGSTEN:
        recs, labels, upd = cells(cache / "comext" / f"{code}_annual_members.json")
        for r in recs:
            if not keep_partner(r["partner"], labels["partner"].get(r["partner"], "")):
                continue
            key = (code, r["time"], r["reporter"], r["partner"])
            slot = members.setdefault(key, {"kg": 0, "eur": 0, "name": origin_name(r["partner"], labels["partner"].get(r["partner"]))})
            if r["indicators"] == "VALUE_IN_EUROS":
                slot["eur"] = round(r["value"])
            else:
                slot["kg"] = to_kg(r["indicators"], r["value"])
    rows = [[c, y, MEMBER_NAMES[i], n["name"], n["kg"], n["eur"]] for (c, y, i, p), n in sorted(members.items()) if n["kg"] or n["eur"]]
    write_csv("eu_members_annual.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], fold_small(rows, (0, 1, 2), 3))
    # 3a. trade between member states for ore, tungstates and scrap (who ships to whom inside the EU)
    intra = []
    for code in ("26110000", "28418000", "81019700"):
        recs, labels, upd = cells(cache / "comext" / f"{code}_annual_members.json")
        cell = {}
        for r in recs:
            if r["partner"] in MEMBERS and r["partner"] != r["reporter"]:
                slot = cell.setdefault((code, r["time"], MEMBER_NAMES[r["reporter"]], MEMBER_NAMES[r["partner"]]), [0, 0])
                if r["indicators"] == "VALUE_IN_EUROS":
                    slot[1] = round(r["value"])
                else:
                    slot[0] = to_kg(r["indicators"], r["value"])
        intra += [list(k) + v for k, v in sorted(cell.items()) if v[0] >= 1000]
    write_csv("eu_intra_trade.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], intra)
    # 3b. member states, annual, exports to outside the EU by destination
    exp = {}
    for code in EXPORT_MEMBERS:
        recs, labels, upd = cells(cache / "comext" / f"{code}_annual_members_exports.json")
        for r in recs:
            if not keep_partner(r["partner"], labels["partner"].get(r["partner"], "")):
                continue
            key = (code, r["time"], r["reporter"], r["partner"])
            slot = exp.setdefault(key, {"kg": 0, "eur": 0, "name": origin_name(r["partner"], labels["partner"].get(r["partner"]))})
            if r["indicators"] == "VALUE_IN_EUROS":
                slot["eur"] = round(r["value"])
            else:
                slot["kg"] = to_kg(r["indicators"], r["value"])
    rows = [[c, y, MEMBER_NAMES[i], n["name"], n["kg"], n["eur"]] for (c, y, i, p), n in sorted(exp.items()) if n["kg"] or n["eur"]]
    write_csv("eu_members_exports.csv", ["cn8", "year", "exporter", "destination", "kg", "eur"], fold_small(rows, (0, 1, 2), 3))
    # 4. member states, monthly, selected origins
    mm = {}
    for code in EPISODE:
        recs, labels, upd = cells(cache / "comext" / f"{code}_monthly_members.json")
        for r in recs:
            key = (code, r["time"], r["reporter"], r["partner"])
            slot = mm.setdefault(key, {"kg": 0, "eur": 0, "name": origin_name(r["partner"], labels["partner"].get(r["partner"]))})
            if r["indicators"] == "VALUE_IN_EUROS":
                slot["eur"] = round(r["value"])
            else:
                slot["kg"] = to_kg(r["indicators"], r["value"])
    rows = [[c, m, MEMBER_NAMES[i], n["name"], n["kg"], n["eur"]] for (c, m, i, p), n in sorted(mm.items()) if n["kg"] or n["eur"]]
    write_csv("eu_members_monthly.csv", ["cn8", "month", "importer", "origin", "kg", "eur"], rows)
    # 5. PRODCOM sold production
    prod = {"source": "Eurostat PRODCOM, DS-059358 (2019-2024) and DS-059367 (2025), sold production", "products": {}}
    for ds, codes in PRODCOM.items():
        for code, key in codes.items():
            path = cache / "prodcom" / f"{ds}_{code}.json"
            if not path.exists():
                continue
            recs, labels, upd = cells(path)
            updated.add(upd)
            label = labels["product"].get(code, code)
            for r in recs:
                c = r["decl"] if "decl" in r else r.get("reporter")
                entry = prod["products"].setdefault(key, {"codes": {}, "years": {}})
                entry["codes"][f"{ds} {code}"] = label
                cell = entry["years"].setdefault(r["time"], {}).setdefault(c, {})
                cell[r["indicators"]] = r["value"]
    prod["updated"] = sorted(u for u in updated if u)
    (DATA / "prodcom.json").write_text(json.dumps(prod, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote data/prodcom.json")
    meta = {"comext_dataset": COMEXT, "eurostat_updated": sorted(u for u in updated if u),
            "derived": dt.date.today().isoformat(),
            "lines": {c: k for c, k in lines.items()}}
    (DATA / "eurostat_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", required=True, help="folder outside the repository for the raw answers")
    ap.add_argument("--last-month", default="2026-10", help="last month asked for (YYYY-MM)")
    ap.add_argument("--pause", type=float, default=1.5)
    ap.add_argument("--derive", action="store_true", help="derive only, no network")
    a = ap.parse_args()
    cache = Path(a.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    if not a.derive:
        download(cache, a.last_month, a.pause)
    derive(cache)


if __name__ == "__main__":
    main()
