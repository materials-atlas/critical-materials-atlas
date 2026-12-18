"""Download Europe's own record for tin from Eurostat, and derive the small tables in data/.

Network, run by hand; the page builder never calls it. No key and no account are needed.

    python tin-chain/fetch_tin_eu.py --cache DIR            (download what is missing, then derive)
    python tin-chain/fetch_tin_eu.py --cache DIR --derive   (derive only, from the cache)

The cache folder holds the raw Eurostat answers and must be OUTSIDE the repository. The script asks:

* Comext, dataset DS-045409 (EU trade by CN8), for every tin line and for the lines that carry tin inside other
  goods (solder rods and pastes, tinplate, bronze, cans, lead-acid batteries, printed circuits, photovoltaic modules):
    - EU-27 as one importer and exporter, every partner, annual 2019 to 2025;
    - EU-27 imports, every partner, monthly from January 2019 to the latest month published (tin lines only);
    - each of the 27 member states as importer, every partner, annual 2019 to 2025 (tin lines only);
    - each member state as exporter, every partner, annual 2019 to 2025 (ore, unwrought tin, alloys, scrap);
    - each member state, imports of unwrought tin from the main origins and from outside the EU, monthly from
      January 2023 (the Indonesian licence stop of early 2024 and the Bisie stop of March 2025);
* PRODCOM, datasets DS-059358 (product list to 2024, read for 2019 to 2024) and DS-059367 (list from 2025): sold
  production of the tin products, for every reporting country, with Eurostat's flags.

It then writes, in tin-chain/data/, CSV and JSON tables with the columns importer, origin, kg, eur (never the two
column names the publication guard refuses). Eurostat data, reused under the Commission's reuse policy (CC BY 4.0).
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
ALWAYS = ("China", "Indonesia", "Bolivia", "Peru", "Malaysia", "Brazil", "United Kingdom")
# the tin lines (all valid in 2019 to 2026, per the Combined Nomenclature file)
TIN = {
    "26090000": "ore", "26209940": "residues", "80011000": "unwrought", "80012000": "alloys", "80020000": "scrap",
    "80030000": "bars_wire", "80070010": "plates", "80070080": "articles", "28273910": "chlorides",
}
# lines that carry tin inside other goods
EMBEDDED = {
    "83113000": "solder_rods", "38101000": "solder_pastes",
    "72101100": "tinned_thick", "72101220": "tinplate_wide", "72101280": "tinned_thin_other",
    "72121010": "tinplate_narrow", "72121090": "tinned_narrow_other",
    "72107010": "varnished_tinplate_eccs_wide", "72124020": "varnished_tinplate_eccs_narrow",
    "74032200": "bronze_unwrought", "74093100": "bronze_strip_coils", "74093900": "bronze_strip_other",
    "73102111": "cans_food", "73102119": "cans_drink", "73102191": "cans_thin", "73102199": "cans_thick",
    "85071020": "leadacid_starter_liquid", "85071080": "leadacid_starter_other",
    "85072020": "leadacid_other_liquid", "85072080": "leadacid_other_nonliquid",
    "85340011": "pcb_multilayer", "85340019": "pcb_other", "85340090": "pcb_passive",
    "85414300": "pv_modules",
}
MONTHLY = ("26090000", "80011000", "80012000", "80020000", "80030000", "26209940")
EPISODE = ("80011000",)
EPISODE_PARTNERS = ("ID", "BO", "PE", "CN", "MY", "BR", "CD", "RW", "TH", "GB", "EXT_EU27_2020")
EXPORT_MEMBERS = ("26090000", "80011000", "80012000", "80020000")   # who in the EU ships these out of the Union
INTRA = ("26090000", "80011000", "80012000", "80020000", "26209940")
PRODCOM = {  # dataset -> {code: product key}; codes and labels from the two datasets' code lists, read 16 Dec 2026
    "DS-059358": {"07291530": "ore", "20121996": "oxides", "20133133": "chlorides", "24105110": "tinplate_eccs_old",
                  "24105111": "tinplate_eccs", "24322070": "tinplate_narrow", "24431330": "unwrought",
                  "24431350": "alloys", "24432400": "bars_wire", "25931550": "solder_rods",
                  "25992960": "articles", "25992963": "plates_foil_powder", "25992967": "articles_other"},
    "DS-059367": {"07290530": "ore", "20121310": "oxides", "20133133": "chlorides", "24105111": "tinplate_eccs",
                  "24322070": "tinplate_narrow", "24431330": "unwrought", "24431350": "alloys",
                  "24432400": "bars_wire", "25931550": "solder_rods", "25992960": "articles"},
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
    for code in list(TIN) + list(EMBEDDED):
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"),
                       "product": code, "indicators": TRADE_IND, "time": YEARS}, doseq=True)
        reqs.append((f"comext/{code}_annual_eu.json", f"{API}{COMEXT}?{q}"))
    for code in MONTHLY:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": "EU27_2020", "flow": "1",
                       "product": code, "indicators": TRADE_IND[:2], "time": months}, doseq=True)
        reqs.append((f"comext/{code}_monthly_eu.json", f"{API}{COMEXT}?{q}"))
    for code in TIN:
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
            "Congo, Democratic Republic of": "DR Congo", "Congo, The Democratic Republic Of The": "DR Congo",
            "Lao People's Democratic Republic": "Laos", "Tanzania, United Republic of": "Tanzania",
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
    flow and member state), and every origin in ALWAYS; fold the rest into "Other origins" per group, so sums
    still hold."""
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
        if (tot[g] and r[-2] / tot[g] >= share) or r[origin_col] in ALWAYS:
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


def collect(path, key_fn):
    """Read one Comext answer into {key: {kg, eur, su, name}}; key_fn gets the record and the labels and returns
    a key whose last element is the partner code, or None to skip the record."""
    recs, labels, upd = cells(path)
    out = {}
    for r in recs:
        key = key_fn(r, labels)
        if key is None:
            continue
        slot = out.setdefault(key, {"kg": 0, "eur": 0, "su": None,
                                    "name": origin_name(r["partner"], labels["partner"].get(r["partner"]))})
        if r["indicators"] == "VALUE_IN_EUROS":
            slot["eur"] = round(r["value"])
        elif r["indicators"] == "QUANTITY_IN_100KG":
            slot["kg"] = to_kg(r["indicators"], r["value"])
        else:
            slot["su"] = r["value"]
    return out, upd


def extra(r, labels):
    return keep_partner(r["partner"], labels["partner"].get(r["partner"], ""))


def derive(cache, prodcom_only=False):
    DATA.mkdir(exist_ok=True)
    if prodcom_only:
        derive_prodcom(cache)
        return
    lines = {**TIN, **EMBEDDED}
    updated = set()
    # 1. EU-27 annual, by origin (imports) and destination (exports)
    rows, su_lines, su_rows = [], {}, []
    for code in lines:
        got, upd = collect(cache / "comext" / f"{code}_annual_eu.json",
                           lambda r, lab: (r["time"], "import" if r["flow"] == "1" else "export", r["partner"])
                           if extra(r, lab) else None)
        updated.add(upd)
        for (y, f, p), n in sorted(got.items()):
            if n["su"] is not None:
                su_lines[code] = su_lines.get(code, 0) + 1
                if p == "EXT_EU27_2020":
                    su_rows.append([code, y, f, n["su"]])
            if n["kg"] or n["eur"]:
                rows.append([code, y, f, n["name"], n["kg"], n["eur"]])
    write_csv("eu_annual.csv", ["cn8", "year", "flow", "origin", "kg", "eur"], fold_small(rows, (0, 1, 2), 3))
    write_csv("eu_supplementary_units.csv", ["cn8", "year", "flow", "extra_eu_supplementary_quantity"], su_rows)
    # 2. EU-27 monthly imports by origin
    rows = []
    for code in MONTHLY:
        got, upd = collect(cache / "comext" / f"{code}_monthly_eu.json",
                           lambda r, lab: (r["time"], r["partner"]) if extra(r, lab) else None)
        updated.add(upd)
        rows += [[code, m, n["name"], n["kg"], n["eur"]] for (m, p), n in sorted(got.items()) if n["kg"] or n["eur"]]
    write_csv("eu_monthly.csv", ["cn8", "month", "origin", "kg", "eur"], fold_small(rows, (0, 1), 2, share=0.10))
    # 3. member states, annual, imports from outside the EU by origin; and trade between member states
    rows, intra = [], []
    for code in TIN:
        path = cache / "comext" / f"{code}_annual_members.json"
        got, upd = collect(path, lambda r, lab: (r["time"], r["reporter"], r["partner"]) if extra(r, lab) else None)
        rows += [[code, y, MEMBER_NAMES[i], n["name"], n["kg"], n["eur"]]
                 for (y, i, p), n in sorted(got.items()) if n["kg"] or n["eur"]]
        if code in INTRA:
            got, upd = collect(path, lambda r, lab: (r["time"], r["reporter"], r["partner"])
                               if r["partner"] in MEMBERS and r["partner"] != r["reporter"] else None)
            intra += [[code, y, MEMBER_NAMES[i], MEMBER_NAMES[p], n["kg"], n["eur"]]
                      for (y, i, p), n in sorted(got.items()) if n["kg"] >= 1000]
    write_csv("eu_members_annual.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], fold_small(rows, (0, 1, 2), 3))
    write_csv("eu_intra_trade.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], intra)
    # 3b. member states, annual, exports to outside the EU by destination
    rows = []
    for code in EXPORT_MEMBERS:
        got, upd = collect(cache / "comext" / f"{code}_annual_members_exports.json",
                           lambda r, lab: (r["time"], r["reporter"], r["partner"]) if extra(r, lab) else None)
        rows += [[code, y, MEMBER_NAMES[i], n["name"], n["kg"], n["eur"]]
                 for (y, i, p), n in sorted(got.items()) if n["kg"] or n["eur"]]
    write_csv("eu_members_exports.csv", ["cn8", "year", "exporter", "destination", "kg", "eur"], fold_small(rows, (0, 1, 2), 3))
    # 4. member states, monthly, unwrought tin from selected origins
    rows = []
    for code in EPISODE:
        got, upd = collect(cache / "comext" / f"{code}_monthly_members.json",
                           lambda r, lab: (r["time"], r["reporter"], r["partner"]))
        rows += [[code, m, MEMBER_NAMES[i], n["name"], n["kg"], n["eur"]]
                 for (m, i, p), n in sorted(got.items()) if n["kg"] or n["eur"]]
    write_csv("eu_members_monthly.csv", ["cn8", "month", "importer", "origin", "kg", "eur"], rows)
    prod_updated = derive_prodcom(cache)
    meta = {"comext_dataset": COMEXT, "comext_updated": sorted(u for u in updated if u),
            "prodcom_updated": prod_updated, "derived": dt.date.today().isoformat(),
            "lines_with_supplementary_unit": su_lines, "lines": {c: k for c, k in lines.items()}}
    (DATA / "eurostat_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")


def derive_prodcom(cache):
    """PRODCOM sold production of the tin products, every reporting country, with Eurostat's flags."""
    prod = {"source": "Eurostat PRODCOM, DS-059358 (2019-2024) and DS-059367 (2025), sold production", "products": {}}
    prod_updated = set()
    for ds, codes in PRODCOM.items():
        for code, key in codes.items():
            path = cache / "prodcom" / f"{ds}_{code}.json"
            if not path.exists():
                continue
            recs, labels, upd = cells(path)
            prod_updated.add(upd)
            label = labels["product"].get(code, code)
            for r in recs:
                c = r["decl"] if "decl" in r else r.get("reporter")
                entry = prod["products"].setdefault(key, {"codes": {}, "years": {}})
                entry["codes"][f"{ds} {code}"] = label
                cell = entry["years"].setdefault(r["time"], {}).setdefault(c, {})
                cell[r["indicators"]] = r["value"]
    prod["updated"] = sorted(u for u in prod_updated if u)
    (DATA / "prodcom.json").write_text(json.dumps(prod, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote data/prodcom.json")
    return prod["updated"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", required=True, help="folder outside the repository for the raw answers")
    ap.add_argument("--last-month", default="2026-10", help="last month asked for (YYYY-MM)")
    ap.add_argument("--pause", type=float, default=1.5)
    ap.add_argument("--derive", action="store_true", help="derive only, no network")
    ap.add_argument("--prodcom-only", action="store_true",
                    help="PRODCOM only (on 16 December 2026 EU trade came from the bulk files: fetch_comext_bulk_tin.py)")
    a = ap.parse_args()
    cache = Path(a.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    if not a.derive:
        download(cache, a.last_month, a.pause)
    derive(cache, a.prodcom_only)


if __name__ == "__main__":
    main()
