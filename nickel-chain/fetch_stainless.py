"""Download the Eurostat records behind the stainless-steel section of the nickel study, and derive its small tables.

Network (download step) and files outside the repository (both steps): the site build never runs it.
No key and no account are needed. Usage, from the repository root:

    python nickel-chain/fetch_stainless.py download --cache <folder outside the repository>
    python nickel-chain/fetch_stainless.py derive --cache <same folder>

download takes Eurostat's Comext bulk files (one 7z archive a month, and one a year under month 52) from the
dissemination file service, for 2019 to the latest month published. From each it keeps the rows of every CN8 line of
stainless steel valid in any year from 2019 (headings 7218 to 7223; stainless tubes, pipes and fittings of headings
7304, 7306 and 7307; stainless steel waste and scrap, 7204 21) and of a few alloying-metal lines used as prices, writes
them to a small CSV in the cache and deletes the archive. It also fetches Eurostat's CN code list and the ECB's monthly
euro reference rate for the US dollar. A file already in the cache is not fetched again; every file is logged with its
size and SHA-256 in bulk_log.jsonl. The archive reader needs the package py7zr.

The bulk files record each member state's trade. The EU-27 figure is the sum over the 27 member states of trade with
partners outside the EU-27. The files record the United Kingdom as a member state until January 2020: for 2019 and
January 2020 the trade of the 27 with the United Kingdom is recorded as trade inside the EU and is added here, so that
every year is on the EU-27 basis that Eurostat's database publishes as EU27_2020.

derive reads the cached rows and writes the tables listed in data/README.md.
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
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
CN_FILE = ("https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_METADATA/"
           "CLASSIFICATIONS_AND_RELATIONS/CLASSIFICATIONS/ENGLISH/CN.txt")
ECB_USD = "https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.A?format=csvdata&startPeriod=2019-01"
USER_AGENT = "python-statistics-download/1.0"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
YEARS = [str(y) for y in range(2019, 2026)]
FIRST_MONTH, LAST_MONTH = "2019-01", "2026-11"
TRADE_INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")
STAINLESS_HEADINGS = ("7218", "7219", "7220", "7221", "7222", "7223")
MEMBER_NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "CZ": "Czechia",
                "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece",
                "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg",
                "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia",
                "SI": "Slovenia", "ES": "Spain", "SE": "Sweden"}
SHORT = {"Korea, Republic of": "South Korea", "Russian Federation": "Russia", "Moldova, Republic of": "Moldova",
         "Iran, Islamic Republic of": "Iran", "Venezuela, Bolivarian Republic of": "Venezuela",
         "Tanzania, United Republic of": "Tanzania", "Congo, Democratic Republic of": "DR Congo"}


def months():
    y, m = (int(p) for p in FIRST_MONTH.split("-"))
    out = []
    while f"{y}-{m:02d}" <= LAST_MONTH:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def cn_rows(cn_path):
    """Rows of Eurostat's CN.txt: (code, first year valid, last year valid, text)."""
    out = []
    for row in cn_path.read_text(encoding="utf-8", errors="replace").splitlines():
        p = row.split("\t")
        if len(p) >= 4 and len(p[0]) == 8 and p[0].isdigit():
            out.append((p[0], int(p[1][-4:]), int(p[2][-4:]), " ".join(p[3].split())))
    return out


def is_stainless_line(code, text):
    if code[:4] in STAINLESS_HEADINGS or code[:6] == "720421":
        return True
    low = text.lower()
    refusals = ("other than stainless", "excl. stainless", "excl. products of stainless", "or stainless", "or of stainless")
    return code[:4] in ("7304", "7306", "7307") and "stainless" in low and not any(x in low for x in refusals)


def stainless_lines(cn_path):
    """CN8 lines of stainless steel valid in any year from 2019: code -> (first year, last year, text)."""
    return {c: (a, min(b, 2026), t) for c, a, b, t in cn_rows(cn_path) if b >= 2019 and is_stainless_line(c, t)}


def nickel_class(code, text):
    """The nickel class a line's legal text states: ge_2.5, lt_2.5, ni_28_31, scrap_ge_8, scrap_lt_8 or not_stated."""
    t = text.replace(" ", "")
    if code[:6] == "720421":
        return "scrap_ge_8" if code == "72042110" else "scrap_lt_8"
    if t.startswith("Wireofstainlesssteel,incoils,containingbyweight28%to31%nickel"):
        return "ni_28_31"
    if ">=2,5%" in t and "nickel" in t:
        return "ge_2.5"
    if "<2,5%" in t and "nickel" in t:
        return "lt_2.5"
    return "not_stated"


def product_form(code):
    """A product form for each line, from its heading and subheading."""
    h, s = code[:4], code[:6]
    if h == "7204":
        return "waste and scrap"
    if h == "7218":
        return "ingots and semi-finished"
    if h == "7219":
        if s in ("721911", "721912", "721913", "721914"):
            return "hot-rolled coil, wide"
        if s in ("721921", "721922", "721923", "721924"):
            return "hot-rolled plate and sheet, wide"
        if s in ("721931", "721932", "721933", "721934", "721935"):
            return "cold-rolled flat, wide"
        return "other flat, wide"
    if h == "7220":
        if s in ("722011", "722012"):
            return "hot-rolled flat, narrow"
        if s == "722020":
            return "cold-rolled flat, narrow"
        return "other flat, narrow"
    if h == "7221":
        return "wire rod"
    if h == "7222":
        return "bars and sections"
    if h == "7223":
        return "wire"
    if h in ("7304", "7306"):
        return "tubes and pipes"
    if h == "7307":
        return "tube and pipe fittings"
    return "other"


BULK = "https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_DATA/PRODUCTS/full_v2_{period}.7z"
PRICE_LINES = ("75021000", "72026000", "72024110", "72024190", "72024910", "72024950", "72024990", "72027000", "72021120",
               "72021180", "81110011")
KEEP = ("REPORTER", "PARTNER", "TRADE_TYPE", "PRODUCT_NC", "FLOW", "STAT_PROCEDURE", "PERIOD", "VALUE_EUR", "QUANTITY_KG")


def periods():
    return [f"{y}52" for y in YEARS] + [m.replace("-", "") for m in months()]


def fetch(url, path, timeout=900):
    with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout) as r, path.open("wb") as f:
        while True:
            block = r.read(1 << 20)
            if not block:
                break
            f.write(block)


def download(cache, pause, only=None):
    import hashlib
    import shutil
    import py7zr
    (cache / "metadata").mkdir(parents=True, exist_ok=True)
    (cache / "rows").mkdir(exist_ok=True)
    for name, url in (("metadata/CN.txt", CN_FILE), ("metadata/ecb_usd_monthly.csv", ECB_USD)):
        if not (cache / name).exists():
            fetch(url, cache / name)
    codes = set(stainless_lines(cache / "metadata" / "CN.txt")) | set(PRICE_LINES)
    log = (cache / "bulk_log.jsonl").open("a", encoding="utf-8")
    for period in periods():
        if only and period not in only:
            continue
        out = cache / "rows" / f"{period}.csv"
        if out.exists():
            continue
        tmp = cache / f"tmp_{period}"
        archive = cache / f"full_v2_{period}.7z"
        entry = {"period": period, "url": BULK.format(period=period), "at": dt.datetime.now().isoformat(timespec="seconds")}
        try:
            fetch(entry["url"], archive)
            h = hashlib.sha256()
            with archive.open("rb") as f:
                for block in iter(lambda: f.read(1 << 20), b""):
                    h.update(block)
            entry["bytes"], entry["sha256"] = archive.stat().st_size, h.hexdigest()
            with py7zr.SevenZipFile(archive) as z:
                z.extractall(tmp)
            kept = 0
            part = out.with_suffix(".part")
            with part.open("w", encoding="utf-8", newline="\n") as w:
                wr = csv.writer(w, lineterminator="\n")
                wr.writerow(KEEP)
                for dat in tmp.glob("*.dat"):
                    with dat.open(encoding="utf-8", errors="replace") as f:
                        head = f.readline().rstrip("\n").split(",")
                        idx = [head.index(k) for k in KEEP]
                        ip = head.index("PRODUCT_NC")
                        for line in f:
                            p = line.rstrip("\n").split(",")
                            if p[ip] in codes:
                                wr.writerow([p[i] for i in idx])
                                kept += 1
            part.replace(out)
            entry["rows_kept"], entry["status"] = kept, "ok"
        except Exception as e:      # a failed file is logged and tried again on the next run
            entry["status"] = f"failed: {e}"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            if archive.exists():
                archive.unlink()
        log.write(json.dumps(entry) + "\n")
        log.flush()
        print(entry["status"], period, entry.get("rows_kept"), flush=True)
        time.sleep(pause)


NOT_SPECIFIED = {"QP": "Not specified", "QS": "Not specified", "QU": "Not specified", "QW": "Not specified",
                 "QX": "Not specified (commercial or military reasons)",
                 "QZ": "Not specified (commercial or military reasons)"}
INTRA_ONLY = {"XI", "QR", "QV", "QY"}      # Northern Ireland from 2021, and the intra-EU "not specified" codes
NAMES = {"GB": "United Kingdom", "XU": "United Kingdom", "VN": "Viet Nam", "HK": "Hong Kong", "TR": "Türkiye",
         "KR": "South Korea", "RU": "Russia", "MD": "Moldova", "IR": "Iran", "TW": "Taiwan", "BA": "Bosnia and Herzegovina",
         "MK": "North Macedonia", "US": "United States", "AE": "United Arab Emirates", "CN": "China", "XS": "Serbia",
         "XK": "Kosovo", "XM": "Montenegro", "TZ": "Tanzania", "CD": "DR Congo", "VE": "Venezuela", "SY": "Syria",
         "LA": "Laos", "BO": "Bolivia", "KP": "North Korea", "FM": "Micronesia"}


def form_group(code):
    """Three groups for the monthly table: cold-rolled flat, hot-rolled flat, other."""
    f = product_form(code)
    if f.startswith("cold-rolled flat"):
        return "cold-rolled flat"
    if f.startswith("hot-rolled"):
        return "hot-rolled flat"
    return "other"


def partner_names(path):
    """ISO alpha-2 partner code -> the name in force today, from Eurostat's PARTNERS_ISO.txt."""
    out = {}
    for row in path.read_text(encoding="utf-8", errors="replace").splitlines():
        p = row.split("\t")
        if len(p) >= 4 and p[2].strip().endswith("2500"):
            out[p[0].strip()] = " ".join(p[3].split())
    out.update(NAMES)
    out.update(NOT_SPECIFIED)
    return out


def write_csv(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows([[round(x) if isinstance(x, Decimal) else x for x in r] for r in rows])
    print(f"wrote data/{name}: {len(rows)} rows")


def lump(table, group, share):
    """Origins (last key part) under `share` of their group's total over the window are summed as Other origins."""
    tot, by_origin = defaultdict(int), defaultdict(int)
    for k, (kg, _) in table.items():
        tot[group(k)] += kg
        by_origin[(group(k), k[-1])] += kg
    keep = {gk for gk, kg in by_origin.items() if tot[gk[0]] and kg >= Decimal(str(share)) * tot[gk[0]]}
    out = defaultdict(lambda: [0, 0])
    for k, (kg, eur) in table.items():
        o = k[-1] if (group(k), k[-1]) in keep else "Other origins"
        out[k[:-1] + (o,)][0] += kg
        out[k[:-1] + (o,)][1] += eur
    return out


def with_totals(table, n_key):
    """Add an Extra-EU total row for each key without its origin."""
    out = dict(table)
    tot = defaultdict(lambda: [0, 0])
    for k, (kg, eur) in table.items():
        tot[k[:n_key]][0] += kg
        tot[k[:n_key]][1] += eur
    for k, v in tot.items():
        out[k + ("Extra-EU total",)] = v
    return out


def paired_lines(lines):
    """Each line at 2.5% nickel or more -> the line under 2.5% for the same product and size (same subheading)."""
    pairs = {}
    for c, (_, _, t) in lines.items():
        if nickel_class(c, t) != "ge_2.5":
            continue
        cand = [d for d, (_, _, t2) in lines.items() if d[:6] == c[:6] and nickel_class(d, t2) == "lt_2.5"]
        if len(cand) > 1:
            cand = [d for d in cand if d[:7] == c[:7]]
        if len(cand) == 1:
            pairs[c] = cand[0]
    return pairs


def derive(cache):
    """Write the stainless-steel tables of data/README.md from the cached rows."""
    lines = stainless_lines(cache / "metadata" / "CN.txt")
    names = partner_names(cache / "metadata" / "PARTNERS_ISO.txt")
    pairs = paired_lines(lines)
    lt_of = {d: c for c, d in pairs.items()}
    members = set(MEMBERS)
    have = sorted(p.stem for p in (cache / "rows").glob("*.csv"))
    years = [p[:4] for p in have if p.endswith("52")]
    month_files = [p for p in have if not p.endswith("52")]
    annual = defaultdict(lambda: [0, 0])      # (year, months, flow, class, form, origin)
    by_line = defaultdict(lambda: [0, 0])     # (year, months, flow, cn8)
    by_member = defaultdict(lambda: [0, 0])   # (year, class, importer, origin)
    quarterly = defaultdict(lambda: [0, 0, 0, 0])   # (quarter, line >= 2.5%, origin) -> kg, eur, kg of pair, eur of pair
    prices = defaultdict(lambda: [0, 0])      # (month, cn8)

    def rows(period):
        with (cache / "rows" / f"{period}.csv").open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["REPORTER"] not in members or r["PARTNER"] in members or r["PARTNER"] in INTRA_ONLY:
                    continue
                yield r, Decimal(r["QUANTITY_KG"] or 0), Decimal(r["VALUE_EUR"] or 0)

    def add_annual(y, months, r, kg, eur):
        c = r["PRODUCT_NC"]
        flow = "imports" if r["FLOW"] == "1" else "exports"
        cls, form, o = nickel_class(c, lines[c][2]), product_form(c), names.get(r["PARTNER"], r["PARTNER"])
        for key, table in (((y, months, flow, cls, form, o), annual), ((y, months, flow, c), by_line)):
            table[key][0] += kg
            table[key][1] += eur
        return flow, cls, o

    for y in years:
        for r, kg, eur in rows(y + "52"):
            if r["PRODUCT_NC"] not in lines:
                continue
            flow, cls, o = add_annual(int(y), 12, r, kg, eur)
            if flow == "imports" and r["PRODUCT_NC"][:4] in STAINLESS_HEADINGS:
                by_member[(int(y), cls, MEMBER_NAMES[r["REPORTER"]], o)][0] += kg
                by_member[(int(y), cls, MEMBER_NAMES[r["REPORTER"]], o)][1] += eur
    partial = [p for p in month_files if p[:4] not in years]
    last_year = partial[0][:4] if partial else None
    for period in month_files:
        m = f"{period[:4]}-{period[4:]}"
        q = f"{period[:4]}-Q{(int(period[4:]) - 1) // 3 + 1}"
        for r, kg, eur in rows(period):
            c = r["PRODUCT_NC"]
            if period in partial and c in lines:
                add_annual(int(last_year), len(partial), r, kg, eur)
            if r["FLOW"] != "1":
                continue
            if c in PRICE_LINES:
                prices[(m, c)][0] += kg
                prices[(m, c)][1] += eur
            elif c in pairs or c in lt_of:
                o = names.get(r["PARTNER"], r["PARTNER"])
                k = (q, c if c in pairs else lt_of[c], o)
                i = 0 if c in pairs else 2
                quarterly[k][i] += kg
                quarterly[k][i + 1] += eur

    DATA.mkdir(exist_ok=True)
    write_csv("stainless_lines.csv", ["cn8", "first_year", "last_year", "nickel_class", "form", "paired_line", "text"],
              [[c, a, b, nickel_class(c, t), product_form(c), pairs.get(c, lt_of.get(c, "")), t] for c, (a, b, t) in sorted(lines.items())])
    a = lump({k: x for k, x in annual.items() if k[2] == "imports"}, lambda k: (k[2], k[3]), 0.005)
    a.update(lump({k: x for k, x in annual.items() if k[2] == "exports"}, lambda k: (k[2], k[3]), 0.03))
    a = with_totals(a, 5)
    order = lambda kv: (kv[0][:-1], kv[0][-1] != "Extra-EU total", -kv[1][0], kv[0][-1])
    write_csv("eu_stainless_annual.csv", ["year", "months", "flow", "nickel_class", "form", "origin", "kg", "eur"],
              [[*k, v[0], v[1]] for k, v in sorted(a.items(), key=order) if v[0] or v[1]])
    write_csv("eu_stainless_lines_annual.csv", ["year", "months", "flow", "cn8", "kg", "eur"],
              [[*k, v[0], v[1]] for k, v in sorted(by_line.items()) if v[0] or v[1]])
    bm = lump(by_member, lambda k: (k[1],), 0.02)
    write_csv("eu_stainless_by_member_state.csv", ["year", "nickel_class", "importer", "origin", "kg", "eur"],
              [[*k, v[0], v[1]] for k, v in sorted(bm.items(), key=order) if v[0] or v[1]])
    # paired lines: origins under 1% of the paired tonnage over the window are summed as Other origins
    tot = sum(v[0] + v[2] for v in quarterly.values())
    by_o = defaultdict(int)
    for k, v in quarterly.items():
        by_o[k[2]] += v[0] + v[2]
    qq = defaultdict(lambda: [0, 0, 0, 0])
    for (q, c, o), v in quarterly.items():
        key = (q, c, o if by_o[o] >= Decimal("0.01") * tot else "Other origins")
        for i in range(4):
            qq[key][i] += v[i]
    write_csv("eu_stainless_paired_quarterly.csv", ["quarter", "cn8_ge", "cn8_lt", "origin", "kg_ge", "eur_ge", "kg_lt", "eur_lt"],
              [[q, c, pairs[c], o, *v] for (q, c, o), v in sorted(qq.items()) if any(v)])
    fx = []
    with (cache / "metadata" / "ecb_usd_monthly.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fx.append([r["TIME_PERIOD"], r["OBS_VALUE"]])
    write_csv("ecb_usd_per_eur_monthly.csv", ["month", "usd_per_eur"], fx)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("download", "derive"))
    ap.add_argument("--cache", required=True, type=Path)
    ap.add_argument("--pause", type=float, default=1.0)
    ap.add_argument("--only", default="", help="comma-separated periods (YYYYMM, or YYYY52 for a year) to fetch")
    a = ap.parse_args()
    cache = a.cache.resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    if a.step == "download":
        download(cache, a.pause, set(a.only.split(",")) if a.only else None)
    else:
        derive(cache)
