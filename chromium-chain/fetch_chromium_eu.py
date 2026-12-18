"""Download Europe's own record for chromium from Eurostat, and derive the small tables in data/.

Network, run by hand; the page builder never calls it. No key and no account are needed.

    python chromium-chain/fetch_chromium_eu.py --cache DIR --sister DIR2            (download, then derive)
    python chromium-chain/fetch_chromium_eu.py --cache DIR --sister DIR2 --derive   (derive only)

Both folders hold raw Eurostat answers and must be OUTSIDE the repository.

DIR2 is the folder of answers downloaded on 13 December 2026 for the study of steel alloying metals (Comext
update of 13 November 2026): for the five ferro-chromium lines and for chromium ore, every member state and the
EU-27 as importer, every partner, annual 2019 to 2025 (files A_<cn8>.json), and for the five ferro-chromium
lines the same by month from January 2021 to September 2026 (files M_<cn8>_a.json and _b.json). This study
reads those same answers, so that the two pages print the same figures for the same series.

DIR is filled by this script from Comext, dataset DS-045409 (reporter EU27_2020 and the 27 member states):
    - every chromium line (ore, ferro-chromium, ferro-silico-chromium, chromium metal, chromium chemicals):
      EU-27 imports and exports by partner, annual 2019 to 2025;
    - ore, chromium metal, chromium trioxide, sodium dichromate and other chromium oxides: EU-27 imports by
      partner, monthly from January 2019 to the latest month; each member state's imports by partner, annual;
    - ore, ferro-chromium and chromium metal: each member state's exports by partner, annual;
    - the goods that carry chromium inside them: every CN8 line of stainless steel (headings 7218 to 7223),
      stainless-steel scrap, and the tube, fitting, fastener and household lines whose legal text says
      "of stainless steel": EU-27 imports and exports by partner, annual 2019 to 2025;
    - goods for which the study holds no chromium factor (other alloy steel, nickel alloys, refractory bricks,
      hides in the wet state, gas turbines): EU-27 imports and exports, annual, at heading or subheading level;
and from PRODCOM, datasets DS-059358 (product list to 2024) and DS-059367 (list from 2025): sold production of
chromium ore, ferro-chromium, chromium metal, chromates, chromium oxides and stainless crude steel, for every
reporting country, with Eurostat's flags.

A gateway time-out is tried again after a wait; any other refusal is logged and left. The script then writes,
in chromium-chain/data/, CSV and JSON tables with the columns importer, origin, kg, eur (never a reporter and a
partner column together). Eurostat data, reused under the Commission's reuse policy (CC BY 4.0).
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

# the chromium lines (legal texts from Eurostat's CN.txt; all valid over 2019 to 2026)
CHROMIUM = {
    "26100000": "ore",
    "72024110": "fecr_c4_6", "72024190": "fecr_c_over6",
    "72024910": "fecr_c_to005", "72024950": "fecr_c005_05", "72024990": "fecr_c05_4",
    "72025000": "fesicr",
    "81122110": "cr_ni_alloy", "81122190": "cr_metal", "81122200": "cr_scrap", "81122900": "cr_articles",
    "28191000": "trioxide", "28199010": "dioxide", "28199090": "oxides_other",
    "28413000": "dichromate", "28415000": "chromates_other", "28332920": "sulphates_cd_cr_zn",
    "32062000": "pigments",
}
SISTER_ANNUAL = ("26100000", "72024110", "72024190", "72024910", "72024950", "72024990")
SISTER_MONTHLY = ("72024110", "72024190", "72024910", "72024950", "72024990")
MONTHLY_EU = ("81122190", "28191000", "28413000", "28199090")          # with ore, asked line by line before
MEMBERS_IMPORT = ("81122190", "28191000", "28413000", "28199090", "72025000", "81122200")
MEMBERS_EXPORT = ("26100000", "72024110", "72024190", "72024910", "72024950", "72024990", "81122190")
# stainless steel, headings 7218 to 7223: every CN8 line valid in 2019 to 2026
STAINLESS = ("72181000 72189110 72189180 72189911 72189919 72189920 72189980 72191100 72191210 72191290 72191310 "
             "72191390 72191410 72191490 72192110 72192190 72192210 72192290 72192300 72192400 72193100 72193210 "
             "72193290 72193310 72193390 72193410 72193490 72193510 72193590 72199020 72199080 72201100 72201200 "
             "72202021 72202029 72202041 72202049 72202081 72202089 72209020 72209080 72210010 72210090 72221111 "
             "72221119 72221181 72221189 72221910 72221990 72222011 72222019 72222021 72222029 72222031 72222039 "
             "72222081 72222089 72223051 72223091 72223097 72224010 72224050 72224090 72230011 72230019 72230091 "
             "72230099").split()
SCRAP = ("72042110", "72042190")
# lines outside chapter 72's stainless headings whose legal text says "of stainless steel" (valid 2019-2026;
# the codes replaced on 1 January 2022 are listed with their successors)
ARTICLES = ("73041100 73042200 73042400 73044100 73044910 73044983 73044985 73044989 73044993 73044995 73044999 "
            "73061100 73061110 73061190 73062100 73064020 73064080 73066110 73066910 73072100 73072210 73072290 "
            "73072310 73072390 73072910 73072980 73121020 73141200 73141400 73181210 73181535 73181552 73181562 "
            "73181575 73181631 73181639 73239300 73241000 82151030 82152010 82159910").split()
# goods that hold chromium but for which no sourced factor was found: size only, at heading or subheading level
NOFACTOR = {"7224": "alloy_steel_semis", "7225": "alloy_steel_flat_wide", "7226": "alloy_steel_flat_narrow",
            "7227": "alloy_steel_rod", "7228": "alloy_steel_bars", "7229": "alloy_steel_wire",
            "750220": "nickel_alloys_unwrought", "750512": "nickel_alloy_bars", "750522": "nickel_alloy_wire",
            "750620": "nickel_alloy_flat", "750712": "nickel_alloy_tubes",
            "690210": "refractory_bricks_mg_ca_cr", "681591": "articles_magnesite_dolomite_chromite",
            "410411": "hides_wet_full_grain", "410419": "hides_wet_other", "8411": "turbojets_gas_turbines"}
PRODCOM = {  # dataset -> {code: product key}; codes and labels read from the two datasets' code lists
    "DS-059358": {"07291910": "ore", "24101260": "ferrochromium", "24453093": "chromium_unwrought",
                  "24453094": "chromium_articles", "20135125": "chromates", "20121240": "oxides_cr_pb_cu",
                  "2410T141": "stainless_crude_eaf", "2410T142": "stainless_crude_other",
                  "24102210": "stainless_slabs", "24104200": "stainless_cold_rolled_wide"},
    "DS-059367": {"07290910": "ore", "24101260": "ferrochromium", "24453093": "chromium_unwrought",
                  "24453094": "chromium_articles", "20135125": "chromates", "20121240": "oxides_cr_pb_cu",
                  "2410T141": "stainless_crude_eaf", "2410T142": "stainless_crude_other",
                  "24102210": "stainless_slabs", "24104200": "stainless_cold_rolled_wide"},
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


def batches(seq, n):
    seq = list(seq)
    return [seq[i:i + n] for i in range(0, len(seq), n)]


def comext(**params):
    base = {"format": "JSON", "lang": "EN"}
    base.update(params)
    return f"{API}{COMEXT}?{urlencode(base, doseq=True)}"


def plan(last_month):
    reqs = []
    months = month_list("2019-01", last_month)
    for n, part in enumerate(batches(CHROMIUM, 6)):
        reqs.append((f"comext/core_annual_eu_{n}.json",
                     comext(freq="A", reporter="EU27_2020", flow=("1", "2"), product=part, indicators=TRADE_IND, time=YEARS)))
    for n, span in enumerate(batches(months, 24)):
        reqs.append((f"comext/26100000_monthly_eu_{n}.json",
                     comext(freq="M", reporter="EU27_2020", flow="1", product="26100000", indicators=TRADE_IND[:2], time=span)))
        reqs.append((f"comext/more_monthly_eu_{n}.json",
                     comext(freq="M", reporter="EU27_2020", flow="1", product=MONTHLY_EU, indicators=TRADE_IND[:2], time=span)))
    for a, part in enumerate(batches(MEMBERS_IMPORT, 2)):
        for n, span in enumerate(batches(YEARS, 4)):
            reqs.append((f"comext/members_import_{a}_{n}.json",
                         comext(freq="A", reporter=MEMBERS, flow="1", product=part, indicators=TRADE_IND[:2], time=span)))
    for a, part in enumerate(batches(MEMBERS_EXPORT, 4)):
        for n, span in enumerate(batches(YEARS, 4)):
            reqs.append((f"comext/members_export_{a}_{n}.json",
                         comext(freq="A", reporter=MEMBERS, flow="2", product=part, indicators=TRADE_IND[:2], time=span)))
    for group, codes, size in (("stainless", STAINLESS, 6), ("scrap", SCRAP, 2), ("articles", ARTICLES, 6),
                               ("nofactor", list(NOFACTOR), 4)):
        for n, part in enumerate(batches(codes, size)):
            reqs.append((f"comext/{group}_annual_eu_{n:02d}.json",
                         comext(freq="A", reporter="EU27_2020", flow=("1", "2"), product=part, indicators=TRADE_IND[:2], time=YEARS)))
    for ds, codes in PRODCOM.items():
        q = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": list(codes), "indicators": PRODCOM_IND,
                       "time": PRODCOM_YEARS[ds]}, doseq=True)
        reqs.append((f"prodcom/{ds}.json", f"{API}{ds}?{q}"))
    return reqs


def download(cache, last_month, pause, tries=5):
    """One request at a time. A gateway time-out or a dropped connection is tried again after a wait, up to
    `tries` times; any other refusal is logged and left."""
    log = cache / "requests.log"
    for name, url in plan(last_month):
        target = cache / name
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(1, tries + 1):
            rec = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url,
                   "attempt": attempt}
            again = False
            try:
                with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=300) as r:
                    body = r.read()
                d = json.loads(body)
                if isinstance(d, dict) and "value" in d:
                    target.write_bytes(body)
                    rec.update(result="ok", updated=d.get("updated"), cells=len(d["value"]))
                else:
                    rec.update(result="no data set", problem=body[:300].decode("utf-8", "replace"))
            except HTTPError as e:
                rec.update(result="failed", problem=str(e)[:300])
                again = e.code in (502, 503, 504)
            except (URLError, TimeoutError, OSError, ValueError) as e:
                rec.update(result="failed", problem=str(e)[:300])
                again = True
            with log.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(rec) + "\n")
            print(rec["result"], name, "attempt", attempt, flush=True)
            if not again:
                break
            time.sleep(15 * attempt)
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
    if code in MEMBER_NAMES:
        return MEMBER_NAMES[code]
    if (label or "").startswith("Countries and territories not specified for commercial or military reasons"):
        return "Not specified (commercial or military reasons)"
    if (label or "").startswith("Countries and territories not specified"):
        return "Not specified"
    base = (label or code).split(" (")[0].strip()
    return {"Korea, Republic of": "South Korea", "Russian Federation": "Russia", "Viet Nam": "Vietnam",
            "Taiwan, Province of China": "Taiwan", "Bolivia, Plurinational State of": "Bolivia",
            "Iran, Islamic Republic of": "Iran", "Moldova, Republic of": "Moldova",
            "Côte d’Ivoire": "Côte d'Ivoire"}.get(base, base)


def extra_partner(p, label=""):
    """Partners outside the EU only: the extra-EU total and single countries (codes not specified within
    intra-Union trade are left out)."""
    if "intra" in (label or "").lower():
        return False
    return p == "EXT_EU27_2020" or (len(p) == 2 and p not in MEMBERS and p not in ("XI", "QV", "QR", "QY"))


def to_kg(v):
    return round(v * 100)


def collect(paths, keep, key_of, only=None):
    """Read cells into {key: [kg, eur, supplementary]} with a name for each partner. `only` filters records."""
    out, names, updated = {}, {}, set()
    for path in paths:
        recs, labels, upd = cells(path)
        updated.add(upd)
        for r in recs:
            if only and not only(r):
                continue
            lab = labels["partner"].get(r["partner"], "")
            if not keep(r["partner"], lab):
                continue
            names[r["partner"]] = origin_name(r["partner"], lab)
            slot = out.setdefault(key_of(r), [0, 0, None])
            if r["indicators"] == "VALUE_IN_EUROS":
                slot[1] = round(r["value"])
            elif r["indicators"] == "QUANTITY_IN_100KG":
                slot[0] = to_kg(r["value"])
            else:
                slot[2] = r["value"]
    return out, names, updated


def fold_small(rows, key_cols, origin_col, share, always=()):
    """Keep each origin that holds at least `share` of the mass in at least one group, and every origin named in
    `always`; fold the rest into "Other origins" per group, so sums still hold."""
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
        if (tot[g] and r[-2] / tot[g] >= share) or r[origin_col] in always:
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


ALWAYS = ("South Africa", "Zimbabwe", "Kazakhstan", "Russia", "Türkiye", "India", "China", "Albania",
          "United Kingdom", "Indonesia")


def derive(cache, sister):
    DATA.mkdir(exist_ok=True)
    cx = cache / "comext"
    updated, sister_updated = set(), set()
    flow_name = {"1": "import", "2": "export"}
    eu = lambda r: r["reporter"] == "EU27_2020"
    ms = lambda r: r["reporter"] in MEMBERS

    # 1. EU-27 annual, every chromium line, imports by origin and exports by destination (new download)
    got, names, upd = collect(sorted(cx.glob("core_annual_eu_*.json")), extra_partner,
                              lambda r: (r["product"], r["time"], flow_name[r["flow"]], r["partner"]))
    updated |= upd
    su = sorted({k[0] for k, v in got.items() if v[2] is not None})
    # the ferro-chromium and ore IMPORT rows are taken from the sister study's answers, so that both pages agree
    sis, snames, supd = collect([sister / f"A_{c}.json" for c in SISTER_ANNUAL], extra_partner,
                                lambda r: (r["product"], r["time"], "import", r["partner"]), only=eu)
    sister_updated |= supd
    changed = sorted(k for k in sis if k in got and (got[k][0], got[k][1]) != (sis[k][0], sis[k][1]))
    for k in [k for k in got if k[0] in SISTER_ANNUAL and k[2] == "import"]:
        del got[k]
    got.update(sis)
    names.update(snames)
    rows = [[c, y, f, names[p], v[0], v[1]] for (c, y, f, p), v in sorted(got.items()) if v[0] or v[1]]
    write_csv("eu_annual.csv", ["cn8", "year", "flow", "origin", "kg", "eur"],
              fold_small(rows, (0, 1, 2), 3, 0.01, ALWAYS))

    # 2. EU-27 monthly imports: ferro-chromium from the sister study's answers (to September 2026), ore and four
    #    other lines from the new download (to the latest month)
    paths = sorted(cx.glob("26100000_monthly_eu_*.json")) + sorted(cx.glob("more_monthly_eu_*.json"))
    got, names, upd = collect(paths, extra_partner, lambda r: (r["product"], r["time"], r["partner"]))
    updated |= upd
    last_month = max(m for (c, m, p) in got)
    spaths = [p for c in SISTER_MONTHLY for p in sorted(sister.glob(f"M_{c}_*.json"))]
    sis, snames, supd = collect(spaths, extra_partner, lambda r: (r["product"], r["time"], r["partner"]), only=eu)
    sister_updated |= supd
    sister_last_month = max(m for (c, m, p) in sis)
    got.update(sis)
    names.update(snames)
    rows = [[c, m, names[p], v[0], v[1]] for (c, m, p), v in sorted(got.items()) if v[0] or v[1]]
    write_csv("eu_monthly.csv", ["cn8", "month", "origin", "kg", "eur"], fold_small(rows, (0, 1), 2, 0.05, ALWAYS))

    # 3. member states, annual imports: from outside the EU by origin, and arrivals from other member states
    new_paths = sorted(cx.glob("members_import_*.json")) + sorted(cx.glob("26100000_annual_members_*.json"))
    key = lambda r: (r["product"], r["time"], r["reporter"], r["partner"])
    got, names, upd = collect(new_paths, extra_partner, key, only=lambda r: r["product"] not in SISTER_ANNUAL)
    sis, snames, supd = collect([sister / f"A_{c}.json" for c in SISTER_ANNUAL], extra_partner, key, only=ms)
    got.update(sis)
    names.update(snames)
    rows = [[c, y, MEMBER_NAMES[i], names[p], v[0], v[1]] for (c, y, i, p), v in sorted(got.items()) if v[0] or v[1]]
    write_csv("eu_members_annual.csv", ["cn8", "year", "importer", "origin", "kg", "eur"],
              fold_small(rows, (0, 1, 2), 3, 0.02, ALWAYS))
    intra = lambda p, lab: p in MEMBERS
    got, names, upd = collect(new_paths, intra, key, only=lambda r: r["product"] not in SISTER_ANNUAL)
    sis, snames, supd = collect([sister / f"A_{c}.json" for c in SISTER_ANNUAL], intra, key, only=ms)
    got.update(sis)
    rows = [[c, y, MEMBER_NAMES[i], MEMBER_NAMES[p], v[0], v[1]] for (c, y, i, p), v in sorted(got.items())
            if i != p and v[0] >= 100000]                     # flows of 100 tonnes or more
    write_csv("eu_intra_trade.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], rows)

    # 3b. member states, annual exports to outside the EU, by destination
    got, names, upd = collect(sorted(cx.glob("members_export_*.json")), extra_partner, key)
    updated |= upd
    rows = [[c, y, MEMBER_NAMES[i], names[p], v[0], v[1]] for (c, y, i, p), v in sorted(got.items()) if v[0] or v[1]]
    write_csv("eu_members_exports.csv", ["cn8", "year", "exporter", "destination", "kg", "eur"],
              fold_small(rows, (0, 1, 2), 3, 0.05, ALWAYS))

    # 4. member states, monthly imports of ferro-chromium (sister study's answers): the origins the episodes follow
    focus = ("ZA", "ZW", "RU", "KZ", "TR", "IN", "AL", "EXT_EU27_2020")
    got, names, upd = collect(spaths, lambda p, lab: p in focus,
                              lambda r: (r["product"], r["time"], r["reporter"], r["partner"]), only=ms)
    rows = [[c, m, MEMBER_NAMES[i], names[p], v[0], v[1]] for (c, m, i, p), v in sorted(got.items()) if v[0] or v[1]]
    write_csv("eu_members_monthly.csv", ["cn8", "month", "importer", "origin", "kg", "eur"], rows)

    # 5. goods that carry chromium: stainless steel by CN8 line, scrap, articles; and the lines without a factor
    keep_named = ("China", "Indonesia", "India", "Taiwan", "South Korea", "Türkiye", "South Africa", "United Kingdom",
                  "Vietnam", "United States", "Japan", "Switzerland")
    for group, fname, share in (("stainless", "eu_stainless.csv", 0.05), ("scrap", "eu_stainless_scrap.csv", 0.02),
                                ("articles", "eu_stainless_articles.csv", 0.10), ("nofactor", "eu_other_goods.csv", 0.05)):
        got, names, upd = collect(sorted(cx.glob(f"{group}_annual_eu_*.json")), extra_partner,
                                  lambda r: (r["product"], r["time"], flow_name[r["flow"]], r["partner"]))
        updated |= upd
        rows = [[c, y, f, names[p], v[0], v[1]] for (c, y, f, p), v in sorted(got.items()) if v[0] or v[1]]
        if group in ("stainless", "articles"):
            rows = [r for r in rows if r[1] >= "2023"]          # the page reads 2023 to 2025; keeps the file small
            # large tables: per line keep the total and a fixed list of origins; the rest is "Other origins"
            kept = [r for r in rows if r[3] == "Extra-EU total" or r[3] in keep_named]
            other = {}
            for r in rows:
                if r[3] != "Extra-EU total" and r[3] not in keep_named:
                    o = other.setdefault((r[0], r[1], r[2]), [0, 0])
                    o[0] += r[4]
                    o[1] += r[5]
            rows = sorted(kept + [[c, y, f, "Other origins", kg, eur] for (c, y, f), (kg, eur) in other.items()])
        else:
            rows = fold_small(rows, (0, 1, 2), 3, share, ())
        write_csv(fname, ["code", "year", "flow", "origin", "kg", "eur"], rows)

    # 6. PRODCOM sold production
    prod = {"source": "Eurostat PRODCOM, DS-059358 (2019-2024) and DS-059367 (2025), sold production", "products": {}}
    pupd = set()
    for ds, codes in PRODCOM.items():
        path = cache / "prodcom" / f"{ds}.json"
        if not path.exists():
            continue
        recs, labels, upd = cells(path)
        pupd.add(upd)
        for r in recs:
            code = r["product"]
            key_ = codes.get(code)
            if not key_:
                continue
            c = r["decl"] if "decl" in r else r.get("reporter")
            entry = prod["products"].setdefault(key_, {"codes": {}, "years": {}})
            entry["codes"][f"{ds} {code}"] = labels["product"].get(code, code)
            cell = entry["years"].setdefault(r["time"], {}).setdefault(c, {})
            cell[r["indicators"]] = r["value"]
    prod["updated"] = sorted(u for u in pupd if u)
    (DATA / "prodcom.json").write_text(json.dumps(prod, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote data/prodcom.json")
    meta = {"comext_dataset": COMEXT,
            "comext_updated": sorted(u for u in updated if u),
            "comext_updated_ferrochromium_and_ore_imports": sorted(u for u in sister_updated if u),
            "import_cells_changed_between_the_two_updates": len(changed),
            "prodcom_updated": prod["updated"], "derived": dt.date.today().isoformat(),
            "last_month": last_month, "last_month_ferrochromium": sister_last_month,
            "lines_with_supplementary_unit": su,
            "lines": dict(CHROMIUM), "stainless_lines": list(STAINLESS), "scrap_lines": list(SCRAP),
            "article_lines": list(ARTICLES), "other_goods": dict(NOFACTOR)}
    (DATA / "eurostat_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote data/eurostat_meta.json;", {k: meta[k] for k in ("comext_updated", "last_month",
          "comext_updated_ferrochromium_and_ore_imports", "import_cells_changed_between_the_two_updates")})
    if changed:
        print("cells that differ between the two updates (the sister study's value is kept):", changed[:20])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", required=True, help="folder outside the repository for the raw answers")
    ap.add_argument("--sister", required=True, help="folder with the answers downloaded for the steel alloys study")
    ap.add_argument("--last-month", default="2026-10", help="last month asked for (YYYY-MM)")
    ap.add_argument("--pause", type=float, default=1.2)
    ap.add_argument("--derive", action="store_true", help="derive only, no network")
    a = ap.parse_args()
    cache, sister = Path(a.cache).resolve(), Path(a.sister).resolve()
    for folder in (cache, sister):
        if HERE.parent == folder or HERE.parent in folder.parents:
            raise SystemExit("The cache folders must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    if not a.derive:
        download(cache, a.last_month, a.pause)
    derive(cache, sister)


if __name__ == "__main__":
    main()
