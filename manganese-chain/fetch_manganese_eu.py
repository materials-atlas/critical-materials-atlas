"""Download Europe's own record for manganese from Eurostat, and derive the small tables in data/.

Network, run by hand; the page builder never calls it. No key and no account are needed.

    python manganese-chain/fetch_manganese_eu.py --cache DIR            (download what is missing, then derive)
    python manganese-chain/fetch_manganese_eu.py --cache DIR --derive   (derive only, from the cache)

The cache folder holds the raw Eurostat answers and must be OUTSIDE the repository. The script asks:

* Comext, dataset DS-045409 (EU trade by CN8, reporter EU27_2020), for every manganese line:
    - EU-27 as one importer and exporter, every partner, annual 2019 to 2025;
    - EU-27 imports, every partner, monthly from January 2019 to the latest month published;
    - each of the 27 member states as importer, every partner, annual 2019 to 2025;
  and, for the goods that carry manganese inside them (steel by heading, stainless steel, pig iron, aluminium,
  cathode material, lithium-ion batteries, manganese dioxide cells, welding consumables, articles of steel,
  machinery and vehicles), EU-27 imports and exports, every partner, annual 2019 to 2025;
* PRODCOM, datasets DS-059358 (product list to 2024) and DS-059367 (list from 2025): sold production of manganese
  ore, ferromanganese, silicomanganese, manganese oxides and manganese metal, every reporting country, with
  Eurostat's flags.

It writes, in manganese-chain/data/, CSV and JSON tables with the columns importer, origin, kg, eur (never a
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
TRADE_IND = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")
YEARS = [str(y) for y in range(2019, 2026)]
# the manganese lines of the Combined Nomenclature (all valid without change from 2009 at the latest to 2026)
DIRECT = {
    "26020000": "ore", "72021120": "femn_hc_fines", "72021180": "femn_hc", "72021900": "femn_refined",
    "72023000": "simn", "81110011": "metal_unwrought", "81110019": "metal_scrap", "81110090": "metal_articles",
    "28201000": "dioxide", "28209010": "oxide_77", "28209090": "oxide_other", "28332980": "sulphates_basket",
    "28416100": "permanganate_k", "28416900": "manganates_other",
}
# goods that carry manganese inside them (HS4 headings, HS6 subheadings or CN8 lines, and three chapters for size)
GOODS = ["7201", "7206", "7207", "7208", "7209", "7210", "7211", "7212", "7213", "7214", "7215", "7216", "7217",
         "7218", "7219", "7220", "7221", "7222", "7223", "7224", "7225", "7226", "7227", "7228", "7229",
         "7301", "7302", "7303", "7304", "7305", "7306", "73", "7601", "760110", "760120", "7604", "7606",
         "7607", "76", "28419040", "850760", "850610", "850650", "8311", "84", "85", "87"]
# lines with a monthly series only (new lines), January 2025 to the latest month
MONTHLY_EXTRA = {"28419040": "nmc_cathode"}
PRODCOM = {
    "DS-059358": ["07291915", "24101210", "24101220", "24101225", "24101245", "20121210", "20121220", "20121230",
                  "24453085", "24453086", "24453087"],
    "DS-059367": ["07290915", "24101210", "24101220", "24101225", "24101245", "20121210", "20121220", "20121230",
                  "24453085", "24453086", "24453087"],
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
    for code in list(DIRECT) + GOODS:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"),
                       "product": code, "indicators": TRADE_IND, "time": YEARS}, doseq=True)
        reqs.append((f"comext/{code}_annual_eu.json", f"{API}{COMEXT}?{q}"))
    for code in DIRECT:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": "EU27_2020", "flow": "1",
                       "product": code, "indicators": TRADE_IND, "time": months}, doseq=True)
        reqs.append((f"comext/{code}_monthly_eu.json", f"{API}{COMEXT}?{q}"))
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": MEMBERS, "flow": "1",
                       "product": code, "indicators": TRADE_IND, "time": YEARS}, doseq=True)
        reqs.append((f"comext/{code}_annual_members.json", f"{API}{COMEXT}?{q}"))
    for code in MONTHLY_EXTRA:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": "EU27_2020", "flow": "1",
                       "product": code, "indicators": TRADE_IND, "time": month_list("2025-01", last_month)}, doseq=True)
        reqs.append((f"comext/{code}_monthly_eu.json", f"{API}{COMEXT}?{q}"))
    for ds, codes in PRODCOM.items():
        for code in codes:
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_IND,
                           "time": PRODCOM_YEARS[ds]}, doseq=True)
            reqs.append((f"prodcom/{ds}_{code}.json", f"{API}{ds}?{q}"))
    return reqs


def download(cache, last_month, pause, tries=3):
    log = cache / "requests.log"
    for name, url in plan(last_month):
        target = cache / name
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        rec = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url}
        for attempt in range(tries):
            try:
                with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
                    body = r.read()
                d = json.loads(body)
                if isinstance(d, dict) and "value" in d:
                    target.write_bytes(body)
                    rec.update(result="ok", updated=d.get("updated"), cells=len(d["value"]), attempt=attempt + 1)
                else:
                    rec.update(result="no data set", problem=body[:300].decode("utf-8", "replace"))
                break
            except (HTTPError, URLError, TimeoutError, OSError, ValueError) as e:
                rec.update(result="failed", problem=str(e)[:300], attempt=attempt + 1)
                time.sleep(20)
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
    if (label or "").startswith("Countries and territories not specified"):
        return "Not specified (confidential)"
    base = (label or code).split(" (")[0].strip()
    return {"Korea, Republic of": "South Korea", "Russian Federation": "Russia", "Viet Nam": "Vietnam",
            "Taiwan, Province of China": "Taiwan", "Bolivia, Plurinational State of": "Bolivia",
            "Tanzania, United Republic of": "Tanzania", "Congo, Democratic Republic of": "DR Congo",
            "Iran, Islamic Republic of": "Iran"}.get(base, base)


def keep_partner(p, label=""):
    """Extra-EU partners only: the extra-EU total and single countries outside the EU."""
    if "intra" in (label or "").lower():
        return False
    return p == "EXT_EU27_2020" or (len(p) == 2 and p not in MEMBERS and p not in ("XI",))


def to_kg(ind, v):
    return round(v * 100) if ind == "QUANTITY_IN_100KG" else v


def collect(path, group):
    """Sum kg and eur per group key. `group(rec, labels)` returns the key or None to skip."""
    recs, labels, upd = cells(path)
    acc = {}
    for r in recs:
        if not keep_partner(r["partner"], labels["partner"].get(r["partner"], "")):
            continue
        k = group(r, labels)
        if k is None:
            continue
        a = acc.setdefault(k, [0, 0])
        if r["indicators"] == "QUANTITY_IN_100KG":
            a[0] += to_kg(r["indicators"], r["value"])
        else:
            a[1] += round(r["value"])
    return acc, upd


def fold(acc, origin_pos, share, always=("China",)):
    """Fold origins below `share` of a group's mass into 'Other origins'; the extra-EU total is kept."""
    tot, out, other = {}, {}, {}
    for k, (kg, eur) in acc.items():
        if k[origin_pos] != "Extra-EU total":
            g = k[:origin_pos] + k[origin_pos + 1:]
            tot[g] = tot.get(g, 0) + kg
    for k, (kg, eur) in acc.items():
        g = k[:origin_pos] + k[origin_pos + 1:]
        o = k[origin_pos]
        if o == "Extra-EU total" or o in always or (tot.get(g) and kg / tot[g] >= share):
            out[k] = [kg, eur]
        else:
            kk = k[:origin_pos] + ("Other origins",) + k[origin_pos + 1:]
            a = other.setdefault(kk, [0, 0])
            a[0] += kg
            a[1] += eur
    out.update(other)
    return out


def write_csv(name, header, acc):
    rows = sorted(list(k) + v for k, v in acc.items())
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote data/" + name, len(rows), "rows")


def derive(cache):
    DATA.mkdir(exist_ok=True)
    updated = {}
    flowname = {"1": "imports", "2": "exports"}

    imports, exports = {}, {}
    for code in DIRECT:
        def g(r, labels, code=code):
            return (code, r["time"], r["flow"], origin_name(r["partner"], labels["partner"].get(r["partner"])))
        acc, upd = collect(cache / "comext" / f"{code}_annual_eu.json", g)
        updated[f"comext annual {code}"] = upd
        for (c, y, f, o), v in acc.items():
            (imports if f == "1" else exports)[(c, y, o)] = v
    write_csv("eu_imports_by_origin.csv", ["cn8", "year", "origin", "kg", "eur"], imports)
    write_csv("eu_exports_by_destination.csv", ["cn8", "year", "destination", "kg", "eur"], fold(exports, 2, 0.02, ()))

    members = {}
    for code in DIRECT:
        def g(r, labels, code=code):
            o = origin_name(r["partner"], labels["partner"].get(r["partner"]))
            return (code, r["time"], MEMBER_NAMES[r["reporter"]], o)
        acc, upd = collect(cache / "comext" / f"{code}_annual_members.json", g)
        updated[f"comext members {code}"] = upd
        members.update(fold(acc, 3, 0.02))
    write_csv("eu_imports_by_member_state.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], members)

    monthly, last = {}, ""
    for code in list(DIRECT) + list(MONTHLY_EXTRA):
        def g(r, labels, code=code):
            return (code, r["time"], origin_name(r["partner"], labels["partner"].get(r["partner"])))
        acc, upd = collect(cache / "comext" / f"{code}_monthly_eu.json", g)
        updated[f"comext monthly {code}"] = upd
        # fold on the whole window, per line
        tot = {}
        for (c, m, o), (kg, eur) in acc.items():
            if o != "Extra-EU total":
                tot[o] = tot.get(o, 0) + kg
            last = max(last, m)
        whole = sum(tot.values()) or 1
        for (c, m, o), v in acc.items():
            oo = o if (o == "Extra-EU total" or o == "China" or tot.get(o, 0) / whole >= 0.01) else "Other origins"
            a = monthly.setdefault((c, m, oo), [0, 0])
            a[0] += v[0]
            a[1] += v[1]
    write_csv("eu_imports_monthly.csv", ["cn8", "month", "origin", "kg", "eur"], monthly)

    goods = {}
    for code in GOODS:
        def g(r, labels, code=code):
            return (code, r["time"], flowname[r["flow"]], origin_name(r["partner"], labels["partner"].get(r["partner"])))
        acc, upd = collect(cache / "comext" / f"{code}_annual_eu.json", g)
        updated[f"comext goods {code}"] = upd
        goods.update(fold(acc, 3, 0.03))
    write_csv("eu_goods_trade.csv", ["code", "year", "flow", "origin", "kg", "eur"], goods)

    prod = {"note": ("Eurostat PRODCOM sold production. Flags are Eurostat's: C confidential, E estimate, R rounded "
                     "with the rounding base given, U low reliability."), "products": {}}
    for ds, codes in PRODCOM.items():
        for code in codes:
            path = cache / "prodcom" / f"{ds}_{code}.json"
            if not path.exists():
                continue
            recs, labels, upd = cells(path)
            updated[f"prodcom {ds} {code}"] = upd
            label = labels.get("product", {}).get(code, code)
            p = prod["products"].setdefault(code + "@" + ds, {"code": code, "dataset": ds, "label": label, "rows": {}})
            for r in recs:
                rep = r.get("reporter") or r.get("decl")
                key = f"{r['time']}|{rep}"
                p["rows"].setdefault(key, {})[r["indicators"]] = r["value"]
    (DATA / "prodcom_manganese.json").write_text(json.dumps(prod, indent=1, ensure_ascii=False) + "\n",
                                                  encoding="utf-8", newline="\n")
    print("wrote data/prodcom_manganese.json")

    meta = {"dataset": COMEXT, "reporter": "EU27_2020", "latest_month": last,
            "updates": sorted({u for u in updated.values() if u}), "by_request": updated,
            "derived": dt.date.today().isoformat()}
    (DATA / "eurostat_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("latest month", last, "updates", meta["updates"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True, help="folder OUTSIDE the repository for the raw Eurostat answers")
    ap.add_argument("--derive", action="store_true", help="derive only, from the cache")
    ap.add_argument("--last-month", default="2026-11")
    ap.add_argument("--pause", type=float, default=1.0)
    a = ap.parse_args()
    cache = Path(a.cache)
    if HERE.parent in cache.resolve().parents or cache.resolve() == HERE.parent:
        raise SystemExit("the cache folder must be outside the repository")
    cache.mkdir(parents=True, exist_ok=True)
    if not a.derive:
        download(cache, a.last_month, a.pause)
    derive(cache)


if __name__ == "__main__":
    main()
