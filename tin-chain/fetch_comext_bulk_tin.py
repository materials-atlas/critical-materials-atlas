"""Fetch Eurostat's monthly Comext bulk files, keep only the lines of the tin study, and derive the tables in data/.

Network script, no key, no account; the site build never runs it. Each monthly file of the bulk download
(comext/COMEXT_DATA/PRODUCTS/full_v2_YYYYMM.7z, about 30 to 45 MB) holds every product; this script downloads one
month at a time into the folder given on the command line (which must be outside the repository), keeps the rows of
the tin lines and of the lines that carry tin inside other goods, writes them to comext_bulk/tin_YYYYMM.csv and
deletes the archive. Used on 16 December 2026 because the dissemination API (dataset DS-045409) answered HTTP 504 to
all but the smallest questions on the day of a data update. The bulk rows carry what the API does not: the
statistical procedure (normal imports against inward processing). Months already written are skipped. Needs py7zr.

    python tin-chain/fetch_comext_bulk_tin.py RAW_FOLDER [FIRST_YYYYMM] [LAST_YYYYMM]
    python tin-chain/fetch_comext_bulk_tin.py --derive RAW_FOLDER

The derive step reads the monthly CSVs and writes, in tin-chain/data/, the EU-27 tables (columns importer, origin,
kg, eur; never the two column names the publication guard refuses). Rules:
* the EU-27 is the 27 member states of 2020; a member state's imports from outside the EU are the rows with
  TRADE_TYPE "E"; the bulk files record the United Kingdom as a member state until January 2020, so its rows of
  2019 and January 2020 (TRADE_TYPE "I", partner GB) are added to imports from outside the EU, and the United
  Kingdom as a reporter is left out;
* trade between member states is read from the importing member state's arrivals (TRADE_TYPE "I", flow 1);
* statistical procedure: 1 normal, 2 inward processing, 3 outward processing, 9 not recorded;
* partner names are Eurostat's labels, read from a saved answer of the dissemination API in the same folder.
Eurostat data, reused under the Commission's reuse policy (CC BY 4.0).
"""
import csv
import datetime as dt
import json
import os
import shutil
import sys
import time
from urllib.request import Request, urlopen

URL = "https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_DATA/PRODUCTS/full_v2_{ym}.7z"
TIN = {
    "26090000": "ore", "26209940": "residues", "80011000": "unwrought", "80012000": "alloys", "80020000": "scrap",
    "80030000": "bars_wire", "80070010": "plates", "80070080": "articles", "28273910": "chlorides",
}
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
CODES = set(TIN) | set(EMBEDDED)
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
MEMBER_NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "CZ": "Czechia",
                "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece",
                "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg",
                "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia",
                "SI": "Slovenia", "ES": "Spain", "SE": "Sweden"}
PROC = {"1": "normal", "2": "inward_processing", "3": "outward_processing", "9": "not_recorded"}
ALWAYS = {"CN", "ID", "BO", "PE", "MY", "BR", "GB", "TH", "CD", "RW", "US", "VN"}
EPISODE_ORIGINS = ("ID", "BO", "PE", "CN", "MY", "BR", "TH", "GB", "SG", "VN", "US")
MONTHLY = ("26090000", "80011000", "80012000", "80020000", "80030000", "26209940")
ITEMS = {"STAT_PROCEDURE"}


def months(first, last):
    y, m = int(first[:4]), int(first[4:])
    out = []
    while f"{y}{m:02d}" <= last:
        out.append(f"{y}{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def log(folder, **row):
    row["time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(os.path.join(folder, "comext_bulk", "requests.log"), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(row, flush=True)


def one(folder, ym):
    import py7zr
    out = os.path.join(folder, "comext_bulk", f"tin_{ym}.csv")
    if os.path.exists(out) and os.path.getsize(out) > 50:
        return
    tmp = os.path.join(folder, "comext_bulk", "tmp_" + ym)
    os.makedirs(tmp, exist_ok=True)
    arc = os.path.join(tmp, f"full_v2_{ym}.7z")
    url = URL.format(ym=ym)
    t0 = time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=600) as r, open(arc, "wb") as f:
            modified = r.headers.get("Last-Modified")
            shutil.copyfileobj(r, f, 1 << 20)
        size = os.path.getsize(arc)
        with py7zr.SevenZipFile(arc) as z:
            z.extractall(tmp)
        header, rows = None, []
        for name in os.listdir(tmp):
            if not name.lower().endswith((".dat", ".csv")):
                continue
            with open(os.path.join(tmp, name), encoding="utf-8", newline="") as f:
                lines = csv.reader(f)
                header = next(lines)
                k = header.index("PRODUCT_NC")
                rows += [row for row in lines if row[k] in CODES]
        if header is None:
            raise RuntimeError("no data file in the archive: " + ", ".join(os.listdir(tmp)))
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        log(folder, key="bulk_" + ym, url=url, http=200, bytes=size, last_modified=modified, rows_kept=len(rows),
            seconds=round(time.time() - t0, 1), result="ok")
    except Exception as e:  # noqa: BLE001
        log(folder, key="bulk_" + ym, url=url, http=getattr(e, "code", None), result=repr(e)[:200],
            seconds=round(time.time() - t0, 1))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- derive

def partner_names(folder):
    """Eurostat's partner labels, from any saved answer of the dissemination API (all partners)."""
    for root, _dirs, files in os.walk(folder):
        for name in sorted(files):
            if name.endswith(".json") and "annual_eu" in name:
                d = json.load(open(os.path.join(root, name), encoding="utf-8"))
                lab = d["dimension"]["partner"]["category"].get("label", {})
                if len(lab) > 200:
                    fix = {"Korea, Republic of": "South Korea", "Russian Federation": "Russia", "Viet Nam": "Vietnam",
                           "Taiwan, Province of China": "Taiwan", "Bolivia, Plurinational State of": "Bolivia",
                           "Congo, The Democratic Republic Of The": "DR Congo",
                           "Congo, Democratic Republic of": "DR Congo", "Lao People's Democratic Republic": "Laos",
                           "Tanzania, United Republic of": "Tanzania", "Myanmar/Burma": "Myanmar"}
                    out = {}
                    for code, text in lab.items():
                        base = text.split(" (")[0].strip()
                        out[code] = fix.get(base, base)
                    return out
    raise SystemExit("no saved API answer with partner labels in " + folder)


def read_rows(folder):
    """Yield (ym, row) for every kept row of every monthly file, in month order."""
    bulk = os.path.join(folder, "comext_bulk")
    files = sorted(f for f in os.listdir(bulk) if f.startswith("tin_") and f.endswith(".csv"))
    for f in files:
        ym = f[4:10]
        with open(os.path.join(bulk, f), encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                yield ym, r


def is_extra(r, ym):
    if r["REPORTER"] not in MEMBERS or r["PARTNER"] in MEMBERS:
        return False
    if r["TRADE_TYPE"] == "E":
        return True
    return r["PARTNER"] == "GB" and ym <= "202001"


def period_of(ym, last):
    """Calendar years in full; the latest year, if incomplete, as 'YYYY-01..MM'."""
    y = ym[:4]
    if y == last[:4] and last[4:] != "12":
        return f"{y}-01..{last[4:]}"
    return y


def fold(rows, group_idx, origin_idx, share, names_keep):
    """Keep each origin holding at least `share` of mass in one group, or listed; fold the rest per group."""
    tot = {}
    for r in rows:
        if r[origin_idx] != "Extra-EU total":
            g = tuple(r[i] for i in group_idx)
            tot[g] = tot.get(g, 0) + r[-2]
    keep = set()
    for r in rows:
        if r[origin_idx] == "Extra-EU total":
            continue
        g = tuple(r[i] for i in group_idx)
        if (tot[g] and r[-2] / tot[g] >= share) or r[origin_idx] in names_keep:
            keep.add((r[0], r[origin_idx]))
    out, other = [], {}
    for r in rows:
        if r[origin_idx] == "Extra-EU total" or (r[0], r[origin_idx]) in keep:
            out.append(r)
        else:
            k = tuple(r[i] for i in group_idx)
            o = other.setdefault(k, [0, 0])
            o[0] += r[-2]
            o[1] += r[-1]
    for k, (kg, eur) in other.items():
        row = list(k)
        row.insert(origin_idx, "Other origins")
        out.append(row + [kg, eur])
    return sorted(out, key=lambda r: [str(x) for x in r[:-2]])


def write_csv(data, name, header, rows):
    with open(os.path.join(data, name), "w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote data/" + name, len(rows), "rows")


def derive(folder):
    here = os.path.dirname(os.path.abspath(__file__))
    data = os.path.join(here, "data")
    os.makedirs(data, exist_ok=True)
    names = partner_names(folder)
    names["GB"] = "United Kingdom"
    keep_names = {names.get(c, c) for c in ALWAYS}
    all_months = sorted({f[4:10] for f in os.listdir(os.path.join(folder, "comext_bulk"))
                         if f.startswith("tin_") and f.endswith(".csv")})
    last = all_months[-1]
    expect = months(all_months[0], last)
    missing = sorted(set(expect) - set(all_months))
    if missing:
        raise SystemExit("monthly files missing: " + ", ".join(missing))
    annual, monthly, members, member_exp, intra, proc, ep = {}, {}, {}, {}, {}, {}, {}
    su = {}
    for ym, r in read_rows(folder):
        code, flow = r["PRODUCT_NC"], r["FLOW"]
        kg, eur = float(r["QUANTITY_KG"] or 0), float(r["VALUE_EUR"] or 0)
        per = period_of(ym, last)
        if is_extra(r, ym):
            p = r["PARTNER"]
            fl = "import" if flow == "1" else "export"
            for key in ((code, per, fl, p), (code, per, fl, "EXT")):
                a = annual.setdefault(key, [0, 0])
                a[0] += kg
                a[1] += eur
            if flow == "1" and r["SUPPL_UNIT"] not in ("", "NO_SU") and r["QUANTITY_SUPPL_UNIT"]:
                s = su.setdefault((code, per, r["SUPPL_UNIT"]), 0)
                su[(code, per, r["SUPPL_UNIT"])] = s + float(r["QUANTITY_SUPPL_UNIT"])
            if code in TIN:
                if flow == "1":
                    for key in ((code, per, r["REPORTER"], p), (code, per, r["REPORTER"], "EXT")):
                        a = members.setdefault(key, [0, 0])
                        a[0] += kg
                        a[1] += eur
                    pr = PROC.get(r["STAT_PROCEDURE"], r["STAT_PROCEDURE"])
                    a = proc.setdefault((code, per, r["REPORTER"], pr), [0, 0])
                    a[0] += kg
                    a[1] += eur
                else:
                    for key in ((code, per, r["REPORTER"], p), (code, per, r["REPORTER"], "EXT")):
                        a = member_exp.setdefault(key, [0, 0])
                        a[0] += kg
                        a[1] += eur
            if code in MONTHLY and flow == "1":
                for key in ((code, ym, p), (code, ym, "EXT")):
                    a = monthly.setdefault(key, [0, 0])
                    a[0] += kg
                    a[1] += eur
            if code == "80011000" and flow == "1" and ym >= "202301":
                o = p if p in EPISODE_ORIGINS else "OTHER"
                for key in ((ym, r["REPORTER"], o), (ym, r["REPORTER"], "EXT")):
                    a = ep.setdefault(key, [0, 0])
                    a[0] += kg
                    a[1] += eur
        elif (r["TRADE_TYPE"] == "I" and flow == "1" and code in TIN and r["REPORTER"] in MEMBERS
              and r["PARTNER"] in MEMBERS):
            a = intra.setdefault((code, per, r["REPORTER"], r["PARTNER"]), [0, 0])
            a[0] += kg
            a[1] += eur

    def nm(p):
        return "Extra-EU total" if p == "EXT" else names.get(p, p)

    rows = [[c, per, fl, nm(p), round(v[0]), round(v[1])] for (c, per, fl, p), v in annual.items() if v[0] or v[1]]
    write_csv(data, "eu_annual.csv", ["cn8", "period", "flow", "origin", "kg", "eur"],
              fold(rows, (0, 1, 2), 3, 0.02, keep_names))
    rows = [[c, m[:4] + "-" + m[4:], nm(p), round(v[0]), round(v[1])] for (c, m, p), v in monthly.items() if v[0] or v[1]]
    write_csv(data, "eu_monthly.csv", ["cn8", "month", "origin", "kg", "eur"], fold(rows, (0, 1), 2, 0.10, keep_names))
    rows = [[c, per, MEMBER_NAMES[i], nm(p), round(v[0]), round(v[1])] for (c, per, i, p), v in members.items() if v[0] or v[1]]
    write_csv(data, "eu_members_annual.csv", ["cn8", "period", "importer", "origin", "kg", "eur"],
              fold(rows, (0, 1, 2), 3, 0.05, keep_names))
    rows = [[c, per, MEMBER_NAMES[i], nm(p), round(v[0]), round(v[1])] for (c, per, i, p), v in member_exp.items() if v[0] or v[1]]
    write_csv(data, "eu_members_exports.csv", ["cn8", "period", "exporter", "destination", "kg", "eur"],
              fold(rows, (0, 1, 2), 3, 0.05, keep_names))
    rows = [[c, per, MEMBER_NAMES[i], MEMBER_NAMES[p], round(v[0]), round(v[1])] for (c, per, i, p), v in intra.items()
            if v[0] >= 1000]
    write_csv(data, "eu_intra_trade.csv", ["cn8", "period", "importer", "origin", "kg", "eur"], sorted(rows))
    rows = [[c, per, MEMBER_NAMES[i], pr, round(v[0]), round(v[1])] for (c, per, i, pr), v in proc.items() if v[0] or v[1]]
    write_csv(data, "eu_procedure.csv", ["cn8", "period", "importer", "procedure", "kg", "eur"], sorted(rows))
    rows = [["80011000", m[:4] + "-" + m[4:], MEMBER_NAMES[i], "Extra-EU total" if o == "EXT" else
             ("Other origins" if o == "OTHER" else names.get(o, o)), round(v[0]), round(v[1])]
            for (m, i, o), v in ep.items() if round(v[0]) or round(v[1])]
    write_csv(data, "eu_members_monthly.csv", ["cn8", "month", "importer", "origin", "kg", "eur"], sorted(rows))
    rows = [[c, per, u, round(v, 1)] for (c, per, u), v in sorted(su.items())]
    write_csv(data, "eu_supplementary_units.csv", ["cn8", "period", "unit", "extra_eu_import_quantity"], rows)
    meta = {"source": "Eurostat Comext, bulk monthly files full_v2_YYYYMM.7z (the files behind dataset DS-045409), "
                      "downloaded 16 December 2026, the day of Eurostat's monthly update",
            "months": [all_months[0], last], "derived": dt.date.today().isoformat(),
            "eu": "EU-27 (2020); United Kingdom added to imports from outside the EU for 2019 and January 2020",
            "procedure_codes": PROC, "lines": {**TIN, **EMBEDDED}}
    with open(os.path.join(data, "comext_meta.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(meta, indent=1) + "\n")


def main(folder, first="201901", last=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.abspath(folder).startswith(here + os.sep):
        raise SystemExit("The raw folder must be outside the repository.")
    os.makedirs(os.path.join(folder, "comext_bulk"), exist_ok=True)
    last = last or time.strftime("%Y%m")
    for ym in reversed(months(first, last)):
        one(folder, ym)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--derive":
        derive(sys.argv[2])
    else:
        main(*sys.argv[1:4])
