"""Download the Eurostat responses behind the nickel study's European section, and derive its small tables.

Network (download step) and files outside the repository (both steps): the site build never runs it.
No key and no account are needed. Usage, from the repository root:

    python nickel-chain/fetch_nickel_europe.py download --cache <folder outside the repository>
    python nickel-chain/fetch_nickel_europe.py derive --cache <same folder>

download asks, one request at a time with a pause, for:
  * Comext DS-045409 (EU trade by CN8), for each nickel line below:
      - annual, EU-27 as one reporter, imports and exports, every partner, 2019 to 2025;
      - annual, each of the 27 member states as importer, every partner, 2019 to 2025;
      - monthly, EU-27 imports, every partner, January 2019 to the latest month published;
      - monthly, each member state as importer, every partner, for the metal, matte and intermediates lines;
  * PRODCOM DS-059358 (to 2024) and DS-059367 (2025): sold production of the nickel product codes.
A response already in the cache is not requested again. Every request is logged in requests.log.

derive reads the cached responses and writes the small CSV and JSON tables in nickel-chain/data/.
Columns use importer, origin, kg and eur (net mass in kilograms; statistical value in euros).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
USER_AGENT = "python-statistics-download/1.0"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
YEARS = [str(y) for y in range(2019, 2026)]
FIRST_MONTH, LAST_MONTH = "2019-01", "2026-10"
LINES = {  # CN8 line: key used on the page
    "26040000": "ore", "72026000": "ferronickel", "75011000": "matte", "75012000": "intermediates",
    "28332400": "sulphate", "28254000": "oxides", "75021000": "metal", "75022000": "alloy",
    "75040000": "powder", "75030010": "scrap_unalloyed", "75030090": "scrap_alloy",
}
MONTHLY_MEMBERS = ("75021000", "75011000", "75012000")
STAINLESS_YEARS = ["2023", "2024", "2025"]
CN_FILE = "https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_METADATA/CLASSIFICATIONS_AND_RELATIONS/CLASSIFICATIONS/ENGLISH/CN.txt"
PRODCOM = {  # dataset: codes
    "DS-059358": ["07291200", "24101240", "24451110", "24451120", "24451210", "24451220", "24452100", "20134161", "20121965",
                  "38322400"],
    "DS-059367": ["07290200", "24101240", "24451110", "24451120", "24451210", "24451220", "24452100", "20134161", "20121304",
                  "38212400"],
}
PRODCOM_YEARS = {"DS-059358": [str(y) for y in range(2019, 2025)], "DS-059367": ["2025"]}
PRODCOM_INDICATORS = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE")
TRADE_INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")
MEMBER_NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "CZ": "Czechia",
                "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece",
                "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg",
                "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia",
                "SI": "Slovenia", "ES": "Spain", "SE": "Sweden", "EU27_2020": "EU-27", "NO": "Norway", "IS": "Iceland"}
SHORT = {"Korea, Republic of": "South Korea", "Russian Federation": "Russia", "Taiwan": "Taiwan",
         "Moldova, Republic of": "Moldova", "Iran, Islamic Republic of": "Iran", "Côte d’Ivoire": "Côte d'Ivoire",
         "Venezuela, Bolivarian Republic of": "Venezuela", "Tanzania, United Republic of": "Tanzania",
         "Congo, Democratic Republic of": "DR Congo", "Viet Nam": "Viet Nam"}


def months():
    y, m = (int(p) for p in FIRST_MONTH.split("-"))
    out = []
    while f"{y}-{m:02d}" <= LAST_MONTH:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def plan():
    out = []
    for code in LINES:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": TRADE_INDICATORS}
        out.append((f"comext/{code}_annual_eu.json",
                    urlencode({**base, "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"), "time": YEARS}, doseq=True)))
        out.append((f"comext/{code}_annual_members.json",
                    urlencode({**base, "freq": "A", "reporter": MEMBERS, "flow": "1", "time": YEARS}, doseq=True)))
        out.append((f"comext/{code}_monthly_eu.json",
                    urlencode({**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "time": months()}, doseq=True)))
        if code in MONTHLY_MEMBERS:   # one request per year: a single request for all months is refused as too large
            for year in sorted({m[:4] for m in months()}):
                out.append((f"comext/{code}_monthly_members_{year}.json",
                            urlencode({**base, "freq": "M", "reporter": MEMBERS, "flow": "1",
                                       "time": [m for m in months() if m.startswith(year)]}, doseq=True)))
    out.append(("metadata/CN.txt", None, CN_FILE))
    for i, chunk in enumerate(stainless_chunks()):
        out.append((f"comext/stainless_{i}.json",
                    urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020", "flow": "1",
                               "product": chunk, "indicators": TRADE_INDICATORS, "time": STAINLESS_YEARS}, doseq=True)))
    for ds, codes in PRODCOM.items():
        for code in codes:
            q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_INDICATORS,
                           "time": PRODCOM_YEARS[ds]}, doseq=True)
            out.append((f"prodcom/{ds}_{code}.json", q, ds))
    return [(p[0], p[2] if p[1] is None else f"{API}{p[2] if len(p) == 3 else 'DS-045409'}?{p[1]}") for p in out]


def stainless_lines(cn_path=None):
    """CN8 lines of headings 7218 to 7223 (stainless steel) valid in 2025, with their texts, from Eurostat's CN.txt."""
    path = cn_path or CACHE_CN
    if path is None or not path.exists():
        return {}
    lines = {}
    for row in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = row.split("	")
        if len(parts) >= 4 and len(parts[0]) == 8 and parts[0][:4] in ("7218", "7219", "7220", "7221", "7222", "7223")                 and parts[0].isdigit() and parts[2][-4:] >= "2025" and parts[1][-4:] <= "2025":
            lines[parts[0]] = parts[3]
    return lines


def stainless_chunks():
    codes = sorted(stainless_lines())
    return [codes[i:i + 30] for i in range(0, len(codes), 30)]


CACHE_CN = None


def download(cache, pause):
    cache.mkdir(parents=True, exist_ok=True)
    log = (cache / "requests.log").open("a", encoding="utf-8")
    for name, url in plan():
        path = cache / name
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        entry = {"file": name, "url": url, "at": dt.datetime.now().isoformat(timespec="seconds")}
        try:
            with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=300) as r:
                body = r.read()
            if not name.endswith(".txt"):
                json.loads(body)
            path.write_bytes(body)
            entry["status"] = "ok"
            entry["bytes"] = len(body)
        except (HTTPError, URLError, TimeoutError, ValueError) as e:
            entry["status"] = f"failed: {e}"
        log.write(json.dumps(entry) + "\n")
        log.flush()
        print(entry["status"], name)
        time.sleep(pause)


def cells(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    sizes, ids = d["size"], d["id"]
    dims = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
    out = []
    for pos, val in d["value"].items():
        idx, coords = int(pos), []
        for size, lab in reversed(list(zip(sizes, dims))):
            idx, off = divmod(idx, size)
            coords.append(lab[off])
        out.append((dict(zip(ids, reversed(coords))), val))
    return out, d


def origin_name(code, label):
    if code in ("EXT_EU27_2020", "EXT"):
        return "Extra-EU total"
    if label.startswith("Countries and territories not specified for commercial or military reasons"):
        return "Not specified (commercial or military reasons)"
    if label.startswith("Countries and territories not specified"):
        return "Not specified"
    base = label.split(" (")[0].strip()
    return SHORT.get(base, base)


def trade_rows(path, extra_eu_only=True):
    """(reporter, partner name, product, flow, period) -> [kg, eur], extra-EU partners only."""
    cs, d = cells(path)
    labels = d["dimension"]["partner"]["category"]["label"]
    grid = defaultdict(lambda: [0, 0])
    for c, v in cs:
        partner = c["partner"]
        if partner in MEMBERS or partner.startswith("INT_") or partner.startswith("EU") or partner == "WORLD":
            continue   # trade between member states is left out
        if partner.startswith("EXT_") and partner != "EXT_EU27_2020":
            continue
        key = (c["reporter"], origin_name(partner, labels[partner]), c["product"], c["flow"], c["time"])
        if c["indicators"] == "QUANTITY_IN_100KG":
            grid[key][0] = int(Decimal(str(v)) * 100)
        else:
            grid[key][1] = int(v)
    return grid, d.get("updated")


def nickel_class(text):
    """The nickel class a stainless-steel line's legal text states: 'ge_2.5', 'lt_2.5', 'ni_28_31' or 'not_stated'."""
    t = text.replace(" ", "")
    if t.startswith("Wireofstainlesssteel,incoils,containingbyweight28%to31%nickel"):
        return "ni_28_31"
    if ">=2,5%" in t and "nickel" in t:
        return "ge_2.5"
    if "<2,5%" in t and "nickel" in t:
        return "lt_2.5"
    return "not_stated"


def write_csv(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote", name, len(rows), "rows")


def derive(cache):
    DATA.mkdir(exist_ok=True)
    stamps = set()
    annual, members, monthly, monthly_ms = [], [], [], []
    for code in LINES:
        grid, upd = trade_rows(cache / "comext" / f"{code}_annual_eu.json")
        stamps.add(upd)
        for (rep, origin, prod, flow, t), (kg, eur) in grid.items():
            if kg or eur:
                annual.append([prod, t, "imports" if flow == "1" else "exports", origin, kg, eur])
        grid, upd = trade_rows(cache / "comext" / f"{code}_annual_members.json")
        stamps.add(upd)
        for (rep, origin, prod, flow, t), (kg, eur) in grid.items():
            if (kg or eur) and origin != "Extra-EU total":
                members.append([prod, t, MEMBER_NAMES[rep], origin, kg, eur])
        grid, upd = trade_rows(cache / "comext" / f"{code}_monthly_eu.json")
        stamps.add(upd)
        for (rep, origin, prod, flow, t), (kg, eur) in grid.items():
            if kg or eur:
                monthly.append([prod, t, origin, kg, eur])
        if code in MONTHLY_MEMBERS:
            for path in sorted((cache / "comext").glob(f"{code}_monthly_members_*.json")):
                grid, upd = trade_rows(path)
                stamps.add(upd)
                for (rep, origin, prod, flow, t), (kg, eur) in grid.items():
                    if kg or eur:
                        monthly_ms.append([prod, t, MEMBER_NAMES[rep], origin, kg, eur])
    write_csv("eu_trade_annual.csv", ["cn8", "year", "flow", "origin", "kg", "eur"], sorted(annual))
    write_csv("eu_imports_by_member_state.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], sorted(members))
    # monthly: origins with at least 1% of a line's mass over the window kept by name, the rest summed as "Other origins"
    window = defaultdict(int)
    for prod, t, origin, kg, eur in monthly:
        window[(prod, origin)] += kg
    kept = {(p, o) for (p, o), kg in window.items() if o == "Extra-EU total" or kg >= 0.01 * window[(p, "Extra-EU total")]}
    lumped = defaultdict(lambda: [0, 0])
    for prod, t, origin, kg, eur in monthly:
        key = (prod, t, origin if (prod, origin) in kept else "Other origins")
        lumped[key][0] += kg
        lumped[key][1] += eur
    write_csv("eu_imports_monthly.csv", ["cn8", "month", "origin", "kg", "eur"], sorted([*k, *v] for k, v in lumped.items()))
    # the member-state monthly table stays with the downloads, outside the repository
    with (cache / "eu_imports_monthly_by_member_state.csv").open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cn8", "month", "importer", "origin", "kg", "eur"])
        w.writerows(sorted(monthly_ms))

    # stainless steel lines (headings 7218 to 7223) by the nickel class their legal text states
    texts = stainless_lines(cache / "metadata" / "CN.txt")
    st = []
    for path in sorted((cache / "comext").glob("stainless_*.json")):
        grid, upd = trade_rows(path)
        stamps.add(upd)
        for (rep, origin, prod, flow, t), (kg, eur) in grid.items():
            if kg or eur:
                st.append([prod, nickel_class(texts.get(prod, "")), t, origin, kg, eur])
    # From 16 December 2026 the stainless tables come from fetch_stainless.py (Comext bulk files, 2019 onwards); this
    # table of 2023 to 2025 stays with the downloads, outside the repository.
    with (cache / "eu_stainless_by_nickel_class.csv").open("w", encoding="utf-8", newline="
") as f:
        w = csv.writer(f, lineterminator="
")
        w.writerow(["cn8", "nickel_class", "year", "origin", "kg", "eur"])
        w.writerows(sorted(st))

    prod = {"note": "Eurostat PRODCOM sold production (PRODQNT, PRODVAL) with Eurostat's flags: C confidential, E estimate, "
                    "R rounded with the rounding base given (PQNTBASE, PVALBASE).", "datasets": {}, "codes": {}}
    for ds, codes in PRODCOM.items():
        for code in codes:
            cs, d = cells(cache / "prodcom" / f"{ds}_{code}.json")
            prod["datasets"][ds] = d.get("updated")
            label = d["dimension"]["product"]["category"]["label"][code]
            rec = prod["codes"].setdefault(f"{ds}:{code}", {"dataset": ds, "code": code, "label": label, "years": {}})
            grid = defaultdict(dict)
            for c, v in cs:
                grid[(c["reporter"], c["time"])][c["indicators"]] = v
            for (rep, year), ind in sorted(grid.items()):
                y = rec["years"].setdefault(year, {"eu27": None, "published": {}, "confidential": []})
                q, flag = ind.get("PRODQNT"), ind.get("PQNTFLAG")
                if rep == "EU27_2020":
                    y["eu27"] = {"quantity": q, "unit": ind.get("QNTUNIT"), "quantity_flag": flag, "quantity_base": ind.get("PQNTBASE"),
                                 "value_eur": ind.get("PRODVAL"), "value_flag": ind.get("PVALFLAG"), "value_base": ind.get("PVALBASE")}
                elif rep in MEMBER_NAMES:
                    if flag == ":C" or ind.get("PVALFLAG") == ":C":
                        y["confidential"].append(rep)
                    if q or ind.get("PRODVAL"):
                        y["published"][rep] = {"quantity": q, "quantity_flag": flag, "value_eur": ind.get("PRODVAL"),
                                               "value_flag": ind.get("PVALFLAG")}
    (DATA / "prodcom.json").write_text(json.dumps(prod, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("wrote prodcom.json", len(prod["codes"]), "codes; Comext stamps", sorted(s for s in stamps if s))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("download", "derive"))
    ap.add_argument("--cache", required=True, type=Path)
    ap.add_argument("--pause", type=float, default=1.0)
    a = ap.parse_args()
    cache = a.cache.resolve()
    CACHE_CN = cache / "metadata" / "CN.txt"
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    download(cache, a.pause) if a.step == "download" else derive(cache)
