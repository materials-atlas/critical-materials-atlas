"""Download Europe's own record for tantalum from Eurostat, and derive the small tables in data/.

Network, run by hand; the page builder never calls it. No key and no account are needed.

    python tantalum-chain/fetch_tantalum_eu.py --cache DIR            (download what is missing, then derive)
    python tantalum-chain/fetch_tantalum_eu.py --cache DIR --derive   (derive only, from the cache)

The cache folder holds the raw Eurostat answers and must be OUTSIDE the repository. The script asks:

* Comext, dataset DS-045409 (EU trade by CN8, reporter EU27_2020), for every line that holds tantalum as ore, compound,
  metal, article, scrap or capacitor, and for the goods that carry tantalum inside them:
    - EU-27 as one importer and exporter, every partner, annual 2019 to 2025, including the slag line 2620 99 20 and
      the confidential trade of headings 2615 and 8103 (codes 2615XXXX and 8103XXXX, "not elsewhere specified");
    - EU-27 imports of 2615 90 00 and 2620 99 20, 2010 to 2018;
    - EU-27 imports and exports, every partner, monthly from January 2019 to the latest month published (the lines
      of the chain only);
    - each of the 27 member states as importer and as exporter, every partner, annual 2019 to 2025 (the lines of the
      chain only);
    - each member state, imports, every partner, monthly from January 2023 (ore, unwrought metal and powder, scrap);
* PRODCOM, datasets DS-059358 (product list to 2024, read for 2019 to 2024) and DS-059367 (list from 2025): sold
  production of the tantalum products, for every reporting country, with Eurostat's flags.

It then writes, in tantalum-chain/data/, CSV and JSON tables with the columns importer, origin, kg, eur (never a
reporter and a partner column together). Eurostat data, reused under the Commission's reuse policy (CC BY 4.0).
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import datetime as dt
import json
from pathlib import Path
import threading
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
# the lines of the chain (validity dates per the Combined Nomenclature file: 8103 90 10 and 8103 90 90 ended on
# 31 December 2021 and were replaced by 8103 91 00, 8103 99 10 and 8103 99 90)
CHAIN = {
    "26159000": "ore", "81032000": "unwrought", "81033000": "scrap",
    "81039010": "bars_sheet_wire_old", "81039090": "articles_old",
    "81039100": "crucibles", "81039910": "bars_sheet_wire", "81039990": "articles",
    "85322100": "capacitors",
    "26209920": "slag_niobium_tantalum",
    # confidential trade of the two headings (ore and tantalum products), kept with the chain for monthly and member-state detail
    "2615XXXX": "heading_2615_not_specified", "8103XXXX": "heading_8103_not_specified",
}
# trade that a member state declares confidential is published under 'not elsewhere specified' codes (CN file:
# "Trade of subheading ..., not elsewhere specified"); asked for annual EU-27 so that hidden tonnage can be stated
HIDDEN = {
    "261590XX": "ore_not_specified",
    "810320XX": "unwrought_not_specified", "810330XX": "scrap_not_specified", "810399XX": "articles_not_specified",
    "853221XX": "capacitors_not_specified",
    "26209940": "slag_tin", "262099XX": "slag_not_specified",
}
# the ore line and the slag line before 2019 (EU-27 as one importer), to see when ore imports stopped
HISTORY = ("26159000", "26209920")
HIST_YEARS = [str(y) for y in range(2010, 2019)]
# lines in which a tantalum compound travels with other compounds (annual EU-27 only: to state their size)
BASKETS = {
    "28499050": "carbides_basket", "28419085": "oxometallic_salts_basket", "28419070": "oxometallic_salts_basket_2026",
    "28259085": "other_oxides_basket", "28269080": "complex_fluorides_basket",
}
# goods that carry tantalum inside them (annual EU-27 only)
EMBEDDED = {
    "85171300": "smartphones", "84713000": "portable_computers", "84715000": "processing_units",
    "82090020": "carbide_inserts", "82090080": "carbide_tips_other",
    "84111100": "turbojets_small", "84111210": "turbojets_25_44kn", "84111230": "turbojets_44_132kn",
    "84111280": "turbojets_over_132kn", "84119100": "turbojet_parts", "84119900": "gas_turbine_parts",
    "75022000": "nickel_alloys_unwrought", "75051200": "nickel_alloy_bars", "75062000": "nickel_alloy_sheet",
    "85423190": "processors_other",
}
MEMBER_MONTHLY = ("26159000", "81032000", "81033000")
PRODCOM = {  # dataset -> {code: product key}; codes and labels from the two datasets' code lists, read 16 Dec 2026
    "DS-059358": {"07291940": "ore", "20135180": "tantalates", "20136451": "carbides_basket",
                  "24453020": "unwrought", "24453021": "bars_sheet_wire", "24453022": "articles",
                  "24453023": "tantalum_and_articles", "27905220": "electrolytic_capacitors"},
    "DS-059367": {"07290940": "ore", "20135180": "tantalates", "20136451": "carbides_basket",
                  "24453020": "unwrought", "24453021": "bars_sheet_wire", "24453022": "articles",
                  "27905220": "electrolytic_capacitors"},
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
    for code in list(CHAIN) + list(BASKETS) + list(EMBEDDED) + list(HIDDEN):
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"),
                       "product": code, "indicators": TRADE_IND, "time": YEARS + ["2026"]}, doseq=True)
        reqs.append((f"comext/{code}_annual_eu.json", f"{API}{COMEXT}?{q}"))
    for code in HISTORY:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020", "flow": "1",
                       "product": code, "indicators": TRADE_IND[:2], "time": HIST_YEARS}, doseq=True)
        reqs.append((f"comext/{code}_annual_eu_history.json", f"{API}{COMEXT}?{q}"))
    for code in CHAIN:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": "EU27_2020", "flow": ("1", "2"),
                       "product": code, "indicators": TRADE_IND[:2], "time": months}, doseq=True)
        reqs.append((f"comext/{code}_monthly_eu.json", f"{API}{COMEXT}?{q}"))
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": MEMBERS, "flow": ("1", "2"),
                       "product": code, "indicators": TRADE_IND[:2], "time": YEARS}, doseq=True)
        reqs.append((f"comext/{code}_annual_members.json", f"{API}{COMEXT}?{q}"))
    # the capacitor line timed out when asked for all member states at once: asked one member state at a time
    for rep in MEMBERS:
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": rep, "flow": ("1", "2"),
                       "product": "85322100", "indicators": TRADE_IND[:2], "time": YEARS}, doseq=True)
        reqs.append((f"comext/85322100_annual_{rep}.json", f"{API}{COMEXT}?{q}"))
    # monthly by member state: asked one member state at a time (all at once is refused as too large, HTTP 413)
    for code in MEMBER_MONTHLY:
        for rep in MEMBERS:
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "M", "reporter": rep, "flow": "1",
                           "product": code, "indicators": TRADE_IND[:2], "time": ep_months}, doseq=True)
            reqs.append((f"comext/{code}_monthly_{rep}.json", f"{API}{COMEXT}?{q}"))
    for ds, codes in PRODCOM.items():
        for code in codes:
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_IND,
                           "time": PRODCOM_YEARS[ds]}, doseq=True)
            reqs.append((f"prodcom/{ds}_{code}.json", f"{API}{ds}?{q}"))
    return reqs


def download(cache, last_month, workers):
    log, lock = cache / "requests.log", threading.Lock()

    def one(item):
        name, url = item
        target = cache / name
        if target.exists():
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        rec = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url}
        for attempt in range(3):
            try:
                with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=600) as r:
                    body = r.read()
                d = json.loads(body)
                if isinstance(d, dict) and "value" in d:
                    target.write_bytes(body)
                    rec.update(result="ok", updated=d.get("updated"), cells=len(d["value"]))
                else:
                    rec.update(result="no data set", problem=body[:300].decode("utf-8", "replace"))
                break
            except (HTTPError, URLError, TimeoutError, OSError, ValueError) as e:
                rec.update(result="failed", problem=str(e)[:300])
                time.sleep(5 * (attempt + 1))
        with lock:
            with log.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(rec) + "\n")
            print(rec["result"], name, rec.get("cells", ""), flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, plan(last_month)))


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
            "Congo, Democratic Republic of": "DR Congo", "Congo, Democratic Republic of the": "DR Congo",
            "Tanzania, United Republic of": "Tanzania", "Lao People's Democratic Republic": "Laos",
            "Iran, Islamic Republic of": "Iran", "Moldova, Republic of": "Moldova",
            "Hong Kong": "Hong Kong", "Türkiye": "Türkiye"}.get(base, base)


def keep_partner(p, label=""):
    """Extra-EU partners only: the extra-EU total and single countries outside the EU (codes not specified
    within intra-Union trade are left out)."""
    if "intra" in (label or "").lower():
        return False
    return p == "EXT_EU27_2020" or (len(p) == 2 and p not in MEMBERS and p not in ("XI",))


def to_kg(ind, v):
    return round(v * 100) if ind == "QUANTITY_IN_100KG" else v


def write_csv(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote data/" + name, len(rows), "rows")


def gather(path, key_of, extra_only=True):
    """Sum the cells of one answer into {key: {kg, eur, su, name}}; key_of(record) gives the key without the partner."""
    recs, labels, upd = cells(path)
    out = {}
    for r in recs:
        label = labels["partner"].get(r["partner"], "")
        if extra_only and not keep_partner(r["partner"], label):
            continue
        slot = out.setdefault(key_of(r) + (r["partner"],), {"kg": 0, "eur": 0, "su": None, "name": origin_name(r["partner"], label)})
        if r["indicators"] == "VALUE_IN_EUROS":
            slot["eur"] = round(r["value"])
        elif r["indicators"] == "QUANTITY_IN_100KG":
            slot["kg"] = to_kg(r["indicators"], r["value"])
        else:
            slot["su"] = r["value"]
    return out, upd


def derive(cache):
    DATA.mkdir(exist_ok=True)
    updated = set()
    flow = {"1": "import", "2": "export"}
    # 1. EU-27 annual, by origin (imports) and destination (exports); every line
    rows = []
    for code in list(CHAIN) + list(BASKETS) + list(EMBEDDED) + list(HIDDEN):
        path = cache / "comext" / f"{code}_annual_eu.json"
        if not path.exists():
            continue
        got, upd = gather(path, lambda r: (r["product"], r["time"], flow[r["flow"]]))
        updated.add(upd)
        rows += [[c, y, f, n["name"], n["kg"], n["eur"], "" if n["su"] is None else n["su"]]
                 for (c, y, f, p), n in sorted(got.items()) if n["kg"] or n["eur"]]
    write_csv("eu_annual.csv", ["cn8", "year", "flow", "origin", "kg", "eur", "supplementary_units"], rows)
    # 1b. EU-27 imports before 2019, ore and slag lines
    rows = []
    for code in HISTORY:
        path = cache / "comext" / f"{code}_annual_eu_history.json"
        if not path.exists():
            continue
        got, upd = gather(path, lambda r: (r["product"], r["time"]))
        rows += [[c, y, n["name"], n["kg"], n["eur"]] for (c, y, p), n in sorted(got.items()) if n["kg"] or n["eur"]]
    write_csv("eu_imports_history.csv", ["cn8", "year", "origin", "kg", "eur"], rows)
    # 2. EU-27 monthly by origin or destination; lines of the chain
    rows = []
    for code in CHAIN:
        path = cache / "comext" / f"{code}_monthly_eu.json"
        if not path.exists():
            continue
        got, upd = gather(path, lambda r: (r["product"], r["time"], flow[r["flow"]]))
        updated.add(upd)
        rows += [[c, m, f, n["name"], n["kg"], n["eur"]] for (c, m, f, p), n in sorted(got.items()) if n["kg"] or n["eur"]]
    write_csv("eu_monthly.csv", ["cn8", "month", "flow", "origin", "kg", "eur"], rows)
    # 3. member states, annual: imports from and exports to outside the EU, and trade between member states
    ext, intra = [], []
    paths = [cache / "comext" / f"{code}_annual_members.json" for code in CHAIN]
    if not (cache / "comext" / "85322100_annual_members.json").exists():
        paths += [cache / "comext" / f"85322100_annual_{rep}.json" for rep in MEMBERS]
    for path in paths:
        if not path.exists():
            continue
        got, upd = gather(path, lambda r: (r["product"], r["time"], flow[r["flow"]], r["reporter"]), extra_only=False)
        for (c, y, f, rep, p), n in sorted(got.items()):
            if not (n["kg"] or n["eur"]):
                continue
            if p in MEMBERS:
                if f == "import" and p != rep:
                    intra.append([c, y, MEMBER_NAMES[rep], MEMBER_NAMES[p], n["kg"], n["eur"]])
            elif p == "EXT_EU27_2020" or (len(p) == 2 and p != "XI" and p.isalpha() and not p.startswith("Q")):
                ext.append([c, y, f, MEMBER_NAMES[rep], n["name"], n["kg"], n["eur"]])
    write_csv("eu_members_annual.csv", ["cn8", "year", "flow", "member_state", "origin", "kg", "eur"], ext)
    write_csv("eu_intra_trade.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], intra)
    # 4. member states, monthly imports from outside the EU; ore, unwrought metal and powder, scrap
    rows = []
    for path in [cache / "comext" / f"{code}_monthly_{rep}.json" for code in MEMBER_MONTHLY for rep in MEMBERS]:
        if not path.exists():
            continue
        got, upd = gather(path, lambda r: (r["product"], r["time"], r["reporter"]))
        rows += [[c, m, MEMBER_NAMES[rep], n["name"], n["kg"], n["eur"]] for (c, m, rep, p), n in sorted(got.items()) if n["kg"] or n["eur"]]
    write_csv("eu_members_monthly.csv", ["cn8", "month", "importer", "origin", "kg", "eur"], rows)
    # 5. PRODCOM sold production
    prod = {"source": "Eurostat PRODCOM, DS-059358 (2019-2024) and DS-059367 (2025), sold production", "products": {}}
    for ds, codes in PRODCOM.items():
        for code, key in codes.items():
            path = cache / "prodcom" / f"{ds}_{code}.json"
            if not path.exists():
                continue
            recs, labels, upd = cells(path)
            updated.add("prodcom " + (upd or ""))
            label = labels["product"].get(code, code)
            for r in recs:
                c = r["decl"] if "decl" in r else r.get("reporter")
                entry = prod["products"].setdefault(key, {"codes": {}, "years": {}})
                entry["codes"][f"{ds} {code}"] = label
                cell = entry["years"].setdefault(r["time"], {}).setdefault(c, {})
                cell[r["indicators"]] = r["value"]
    (DATA / "prodcom.json").write_text(json.dumps(prod, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote data/prodcom.json")
    meta = {"comext_dataset": COMEXT, "eurostat_updated": sorted(u for u in updated if u),
            "derived": dt.date.today().isoformat(),
            "lines": {**CHAIN, **BASKETS, **EMBEDDED, **HIDDEN}}
    (DATA / "eurostat_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", required=True, help="folder outside the repository for the raw answers")
    ap.add_argument("--last-month", default="2026-10", help="last month asked for (YYYY-MM)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--derive", action="store_true", help="derive only, no network")
    a = ap.parse_args()
    cache = Path(a.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    if not a.derive:
        download(cache, a.last_month, a.workers)
    derive(cache)


if __name__ == "__main__":
    main()
