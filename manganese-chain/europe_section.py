"""Europe's own record for manganese: EU imports by line, origin and member state, content, plants, links, episodes.

Read by record_manganese.py. Reads only files in data/ (written by fetch_manganese_eu.py or transcribed by hand,
see data/README.md). Every number on the page that comes from Europe's record is computed here.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
TOTAL = "Extra-EU total"
YEAR = "2025"                      # latest full year in the customs record
FIRST = "2019"
WINDOW = [str(y) for y in range(2020, 2025)]   # the SCRREEN averaging window, 2020 to 2024

# product groups of the page, each a list of CN8 lines (legal text in data/customs_lines.json)
GROUPS = {
    "ore": ["26020000"],
    "femn_hc": ["72021120", "72021180"],
    "femn_ref": ["72021900"],
    "simn": ["72023000"],
    "metal": ["81110011"],
    "scrap": ["81110019"],
    "articles": ["81110090"],
    "dioxide": ["28201000"],
    "oxides": ["28209010", "28209090"],
    "permanganates": ["28416100", "28416900"],
    "sulphates": ["28332980"],
}
LABEL = {
    "ore": "Manganese ore and concentrates", "femn_hc": "Ferromanganese, over 2% carbon", "femn_ref": "Ferromanganese, 2% carbon or less",
    "simn": "Ferro-silico-manganese", "metal": "Unwrought manganese and powders", "scrap": "Manganese waste and scrap",
    "articles": "Other articles of manganese", "dioxide": "Manganese dioxide", "oxides": "Other manganese oxides",
    "permanganates": "Permanganates and manganates", "sulphates": "Other sulphates (basket that holds manganese sulphate)",
}
MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany",
           "Greece", "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal",
           "Romania", "Slovakia", "Slovenia", "Spain", "Sweden")


def read_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def read_json(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def pc(x, places=0):
    return f"{100 * x:.{places}f}%"


def t_(kg, places=0):
    """kilograms -> tonnes, formatted with a thousands separator"""
    return f"{kg / 1000:,.{places}f}"


def kt(kg, places=0):
    return f"{kg / 1e6:,.{places}f}"


# ---------------------------------------------------------------- customs record

def load_trade():
    imp = defaultdict(lambda: defaultdict(dict))        # imp[cn8][year][origin] = (kg, eur)
    for r in read_csv("eu_imports_by_origin.csv"):
        imp[r["cn8"]][r["year"]][r["origin"]] = (int(r["kg"]), int(r["eur"]))
    exp = defaultdict(lambda: defaultdict(dict))
    for r in read_csv("eu_exports_by_destination.csv"):
        exp[r["cn8"]][r["year"]][r["destination"]] = (int(r["kg"]), int(r["eur"]))
    mem = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))   # mem[cn8][year][importer][origin]
    for r in read_csv("eu_imports_by_member_state.csv"):
        mem[r["cn8"]][r["year"]][r["importer"]][r["origin"]] = (int(r["kg"]), int(r["eur"]))
    mon = defaultdict(lambda: defaultdict(dict))        # mon[cn8][month][origin]
    for r in read_csv("eu_imports_monthly.csv"):
        mon[r["cn8"]][r["month"]][r["origin"]] = (int(r["kg"]), int(r["eur"]))
    return imp, exp, mem, mon


def group_year(imp, group, year):
    """origin -> [kg, eur] summed over the group's lines; checks that origins add to the published total."""
    out = defaultdict(lambda: [0, 0])
    for cn in GROUPS[group]:
        cells = imp[cn].get(year, {})
        tot = cells.get(TOTAL, (0, 0))
        named = sum(v[0] for o, v in cells.items() if o != TOTAL)
        if tot[0] and abs(named - tot[0]) > max(1000, 0.001 * tot[0]):
            raise SystemExit(f"{cn} {year}: named origins ({named} kg) do not add to the extra-EU total ({tot[0]} kg)")
        for o, (kg, eur) in cells.items():
            out[o][0] += kg
            out[o][1] += eur
    return dict(out)


def ranked(cells, n=None):
    items = sorted(((o, v) for o, v in cells.items() if o != TOTAL), key=lambda x: -x[1][0])
    return items[:n] if n else items


def share(cells, origin, i=0):
    tot = cells.get(TOTAL, (0, 0))[i]
    return cells.get(origin, (0, 0))[i] / tot if tot else 0.0


def members_year(mem, group, year):
    out = defaultdict(lambda: [0, 0])
    for cn in GROUPS[group]:
        for importer, cells in mem[cn].get(year, {}).items():
            tot = cells.get(TOTAL)
            if tot is None:
                tot = (sum(v[0] for o, v in cells.items()), sum(v[1] for o, v in cells.items()))
            out[importer][0] += tot[0]
            out[importer][1] += tot[1]
    return dict(out)


def months_sum(mon, lines, months, origin=TOTAL):
    kg = sum(mon[cn].get(m, {}).get(origin, (0, 0))[0] for cn in lines for m in months)
    return kg


# ---------------------------------------------------------------- content (Modelled)

def us_grades():
    g = defaultdict(dict)
    for r in read_csv("us_import_grades.csv"):
        g[r["product"]][r["origin"]] = {k: int(r[k]) for k in ("gross_t_2022", "mn_t_2022", "gross_t_2023", "mn_t_2023")}
    return g


US_NAME = {"South Korea": "Korea, Republic of"}


def us_rec(g, product, origin):
    rec = g[product].get(US_NAME.get(origin, origin))
    if not rec:
        return None
    gross = rec["gross_t_2022"] + rec["gross_t_2023"]
    years = [rec[f"mn_t_{y}"] / rec[f"gross_t_{y}"] for y in ("2022", "2023") if rec[f"gross_t_{y}"] > 0]
    return {"gross_t": gross, "pooled": (rec["mn_t_2022"] + rec["mn_t_2023"]) / gross if gross else None,
            "low": min(years) if years else None, "high": max(years) if years else None}


def ore_grade(f, g, origin, scenario):
    o = f["ore"]
    high_class = origin in o["high_grade_origins"]
    cls = o["grade_classes"]
    if scenario == "floor":
        return cls["high"]["low"] if high_class else cls["medium"]["low"]
    if scenario == "ceiling":
        return cls["sinter"]["value"] if high_class else cls["medium"]["high"]
    rec = us_rec(g, "ore", origin)
    if rec and rec["gross_t"] >= o["us_record_min_tonnes"]:
        return rec["pooled"]
    return cls["benchmark"]["value"] if high_class else (cls["medium"]["low"] + cls["medium"]["high"]) / 2


def ore_content(f, g, cells):
    """manganese in ore imports by origin under the three scenarios (tonnes of Mn)"""
    out = {}
    for sc in ("floor", "us_record", "ceiling"):
        by = {o: v[0] / 1000 * ore_grade(f, g, o, sc) for o, v in cells.items() if o != TOTAL}
        out[sc] = {"total_t": sum(by.values()), "by_origin": by}
    return out


def alloy_content(g, product, cells):
    """manganese in alloy imports: central = US pooled content by origin; low/high = the lower/higher US year"""
    tot = g[product]["Total"]
    avg = (tot["mn_t_2022"] + tot["mn_t_2023"]) / (tot["gross_t_2022"] + tot["gross_t_2023"])
    yrs = [tot["mn_t_2022"] / tot["gross_t_2022"], tot["mn_t_2023"] / tot["gross_t_2023"]]
    res = {"central": 0.0, "low": 0.0, "high": 0.0, "recorded_mass_share": 0.0, "by_origin": {}}
    mass = sum(v[0] for o, v in cells.items() if o != TOTAL)
    for o, v in cells.items():
        if o == TOTAL:
            continue
        rec = us_rec(g, product, o)
        if rec and rec["gross_t"] >= 1000:
            c, lo, hi = rec["pooled"], rec["low"], rec["high"]
            res["recorded_mass_share"] += v[0] / mass
        else:
            c, lo, hi = avg, min(yrs), max(yrs)
        t = v[0] / 1000
        res["central"] += t * c
        res["low"] += t * lo
        res["high"] += t * hi
        res["by_origin"][o] = {"grade": c, "mn_t": t * c}
    res["mass_t"] = mass / 1000
    return res


# ---------------------------------------------------------------- the section's results

def evaluate(world):
    imp, exp, mem, mon = load_trade()
    meta = read_json("eurostat_meta.json")
    f = read_json("content_factors.json")
    g = us_grades()
    links = read_json("sourcing_links.json")
    ref = read_json("eu_reference_sources.json")
    plants = read_json("plants.json")
    lines = read_json("customs_lines.json")
    goods = read_csv("eu_goods_trade.csv")
    prod = read_json("prodcom_manganese.json")

    r = {"year": YEAR, "first": FIRST, "eurostat_updates": meta["updates"], "latest_month": meta["latest_month"]}

    # 1. what the EU imports, line by line
    tab = {}
    for grp in GROUPS:
        now, then = group_year(imp, grp, YEAR), group_year(imp, grp, FIRST)
        tot, tot0 = now.get(TOTAL, (0, 0)), then.get(TOTAL, (0, 0))
        mst = members_year(mem, grp, YEAR) if mem else {}
        mtot = sum(v[0] for v in mst.values())
        xs = sum(exp[cn].get(YEAR, {}).get(TOTAL, (0, 0))[0] for cn in GROUPS[grp])
        tab[grp] = {"label": LABEL[grp], "lines": GROUPS[grp], "kg": tot[0], "eur": tot[1], "eur_per_kg": tot[1] / tot[0] if tot[0] else None,
                    "kg_first": tot0[0], "exports_kg": xs, "china_mass": share(now, "China"), "china_value": share(now, "China", 1),
                    "top": [(o, v[0] / tot[0]) for o, v in ranked(now, 4)] if tot[0] else [],
                    "top_first": [(o, v[0] / tot0[0]) for o, v in ranked(then, 3)] if tot0[0] else [],
                    "members": [(m, v[0] / mtot) for m, v in sorted(mst.items(), key=lambda x: -x[1][0])[:3]] if mtot else [],
                    "unit_values": {o: v[1] / v[0] for o, v in ranked(now, 6) if v[0] > 0}}
    r["lines"] = tab

    # 2. manganese content (Modelled)
    ore_now = group_year(imp, "ore", YEAR)
    oc = ore_content(f, g, ore_now)
    r["ore_grades"] = {o: {sc: ore_grade(f, g, o, sc) for sc in ("floor", "us_record", "ceiling")} for o in ore_now if o != TOTAL}
    win_ore = {y: ore_content(f, g, group_year(imp, "ore", y)) for y in WINDOW + [FIRST, YEAR]}
    win_avg = {sc: sum(win_ore[y][sc]["total_t"] for y in ["2019"] + WINDOW) / 6 for sc in ("floor", "us_record", "ceiling")}
    # content shares by origin over 2020-2024, US-record scenario, against SCRREEN's 2020-2024 supplier shares
    acc = defaultdict(float)
    for y in WINDOW:
        for o, v in win_ore[y]["us_record"]["by_origin"].items():
            acc[o] += v
    wt = sum(acc.values())
    ore_content_share_window = {o: v / wt for o, v in acc.items()}
    mass_acc = defaultdict(float)
    for y in WINDOW:
        for o, v in group_year(imp, "ore", y).items():
            if o != TOTAL:
                mass_acc[o] += v[0]
    mt_ = sum(mass_acc.values())
    ore_mass_share_window = {o: v / mt_ for o, v in mass_acc.items()}
    avg_mass_t = sum(group_year(imp, "ore", y).get(TOTAL, (0, 0))[0] for y in ["2019"] + WINDOW) / 6 / 1000
    r["uv_ore"] = {y: {o: v[1] / v[0] for o, v in group_year(imp, "ore", y).items() if v[0]} for y in [str(x) for x in range(2019, int(YEAR) + 1)]}
    femn = {}
    for grp in ("femn_hc", "femn_ref"):
        for o, v in group_year(imp, grp, YEAR).items():
            a = femn.setdefault(o, [0, 0])
            a[0] += v[0]
            a[1] += v[1]
    fc = alloy_content(g, "femn", femn)
    sc_ = alloy_content(g, "simn", group_year(imp, "simn", YEAR))
    metal_t = tab["metal"]["kg"] / 1000 * f["chemicals"]["metal"]["value"]
    dio_t = tab["dioxide"]["kg"] / 1000 * f["chemicals"]["manganese_dioxide"]["value"]
    content = {"ore": {k: v["total_t"] for k, v in oc.items()}, "ore_mass_t": tab["ore"]["kg"] / 1000,
               "ore_by_origin_us_record": oc["us_record"]["by_origin"],
               "ore_avg_2019_2024": win_avg, "ore_content_share_2020_2024": ore_content_share_window,
               "ore_mass_share_2020_2024": ore_mass_share_window, "ore_avg_mass_2019_2024_t": avg_mass_t,
               "femn": {k: fc[k] for k in ("central", "low", "high", "mass_t", "recorded_mass_share")},
               "simn": {k: sc_[k] for k in ("central", "low", "high", "mass_t", "recorded_mass_share")},
               "metal_t": metal_t, "dioxide_t": dio_t}
    content["alloys_central"] = fc["central"] + sc_["central"]
    content["alloys_low"] = fc["low"] + sc_["low"]
    content["alloys_high"] = fc["high"] + sc_["high"]
    # who supplies the manganese in the alloys (central)
    alloy_by = defaultdict(float)
    for d in (fc["by_origin"], sc_["by_origin"]):
        for o, v in d.items():
            alloy_by[o] += v["mn_t"]
    content["alloys_by_origin"] = dict(alloy_by)
    ore_mn = oc["us_record"]["by_origin"]
    content["ore_content_share_year"] = {o: v / oc["us_record"]["total_t"] for o, v in ore_mn.items()}
    r["content"] = content
    r["us_grades"] = {o: us_rec(g, "ore", o) for o in ("Gabon", "South Africa", "Brazil", "Mexico")}
    r["us_grades_alloys"] = {p: {o: us_rec(g, p, o) for o in ("Norway", "India", "Malaysia", "South Africa", "Georgia")} for p in ("femn", "simn")}

    # 3. member states that declare the imports
    r["ore_members"] = sorted(((m, v[0]) for m, v in members_year(mem, "ore", YEAR).items()), key=lambda x: -x[1])
    r["ore_members_total"] = sum(v for _, v in r["ore_members"])

    # 4. monthly: the safeguard (from 18 November 2025) and the EMD duties (from 13 October 2023)
    last = meta["latest_month"]
    ly, lm = last.split("-")
    months_now = [f"{ly}-{m:02d}" for m in range(1, int(lm) + 1)]
    months_before = [f"{int(ly) - 1}-{m:02d}" for m in range(1, int(lm) + 1)]
    sg = {}
    for key, ln in (("femn", GROUPS["femn_hc"] + GROUPS["femn_ref"]), ("simn", GROUPS["simn"]), ("ore", GROUPS["ore"])):
        rec = {}
        for o in (TOTAL, "Norway", "India", "South Africa", "Malaysia", "Georgia", "Gabon", "China"):
            a, b = months_sum(mon, ln, months_before, o), months_sum(mon, ln, months_now, o)
            rec[o] = {"before_kg": a, "after_kg": b, "change": (b / a - 1) if a else None}
        sg[key] = rec
    r["safeguard"] = {"months": [months_before[0], months_before[-1], months_now[0], months_now[-1]], "lines": sg}
    # January to September, the window of the steel alloying metals note
    m9a, m9b = months_before[:9], months_now[:9]
    sg9 = {}
    for key, ln, o in (("femn", GROUPS["femn_hc"] + GROUPS["femn_ref"], TOTAL), ("simn", GROUPS["simn"], TOTAL), ("simn_norway", GROUPS["simn"], "Norway")):
        a, b = months_sum(mon, ln, m9a, o), months_sum(mon, ln, m9b, o)
        sg9[key] = b / a - 1
    r["safeguard_jan_sep"] = sg9
    r["trade_cases"] = read_json("trade_cases.json")
    r["sister"] = read_json("sister_figures.json")
    with (DATA / "safeguard_quotas.csv").open(encoding="utf-8", newline="") as fh:
        r["quotas"] = list(csv.DictReader(fh))

    emd = {}
    for y in [str(x) for x in range(2019, int(YEAR) + 1)]:
        cells = imp["28201000"].get(y, {})
        emd[y] = {"total_kg": cells.get(TOTAL, (0, 0))[0], "china_kg": cells.get("China", (0, 0))[0],
                  "china_eur": cells.get("China", (0, 0))[1]}
    def mavg(ms, o="China"):
        return sum(mon["28201000"].get(m, {}).get(o, (0, 0))[0] for m in ms) / len(ms)
    emd_m = {"ip_2022": mavg([f"2022-{m:02d}" for m in range(1, 13)]),
             "mar_aug_2023": mavg([f"2023-{m:02d}" for m in range(3, 9)]),
             "nov23_oct24": mavg([f"2023-{m:02d}" for m in (11, 12)] + [f"2024-{m:02d}" for m in range(1, 11)]),
             "last12": mavg([m for m in sorted(mon["28201000"]) if m <= last][-12:])}
    r["emd"] = {"annual": emd, "monthly_avg_china_kg": emd_m}

    # NMC cathode material: its own line from January 2026
    nmc_months = [m for m in sorted(mon["28419040"]) if m.startswith(ly)]
    nmc_kg = sum(mon["28419040"][m].get(TOTAL, (0, 0))[0] for m in nmc_months)
    nmc_cn = sum(mon["28419040"][m].get("China", (0, 0))[0] for m in nmc_months)
    r["nmc"] = {"months": [nmc_months[0], nmc_months[-1]] if nmc_months else [], "kg": nmc_kg, "china_share": nmc_cn / nmc_kg if nmc_kg else None}
    nine = [m for m in nmc_months if int(m[5:]) <= 9]
    r["nmc"]["jan_sep_kg"] = sum(mon["28419040"][m].get(TOTAL, (0, 0))[0] for m in nine)
    r["nmc"]["jan_sep_china_kg"] = sum(mon["28419040"][m].get("China", (0, 0))[0] for m in nine)

    # 5. Europe's own output: PRODCOM sold production, EU-27
    def pq(code, year):
        ds = "DS-059367" if year == "2025" else "DS-059358"
        p = prod["products"].get(f"{code}@{ds}")
        if not p:
            return None
        row = p["rows"].get(f"{year}|EU27_2020", {})
        if "PRODQNT" not in row:
            return None
        return {"kg": row["PRODQNT"], "flag": row.get("PQNTFLAG", ""), "base": row.get("PQNTBASE")}
    prodcom = {}
    for key, codes in (("femn", ["24101210", "24101220", "24101225"]), ("simn", ["24101245"]), ("dioxide", ["20121210"]),
                       ("ore", ["07291915", "07290915"]), ("metal", ["24453085"])):
        prodcom[key] = {}
        for y in [str(x) for x in range(2019, int(YEAR) + 1)]:
            vals = [pq(c, y) for c in codes]
            vals = [v for v in vals if v]
            if vals:
                prodcom[key][y] = {"kg": sum(v["kg"] for v in vals), "flags": sorted({v["flag"] for v in vals if v["flag"]}),
                                   "bases": [v["base"] for v in vals if v["base"]], "n_codes": len(vals)}
    r["prodcom"] = prodcom

    # 6. manganese inside goods (Modelled)
    gd = defaultdict(lambda: [0, 0])
    for row in goods:
        if row["year"] == YEAR and row["origin"] == TOTAL:
            gd[(row["code"], row["flow"])][0] += int(row["kg"])
            gd[(row["code"], row["flow"])][1] += int(row["eur"])
    def gkg(codes, flow="imports"):
        return sum(gd[(c, flow)][0] for c in codes)
    st = f["steel"]
    carbon_codes = ["7206", "7207", "7208", "7209", "7210", "7211", "7212", "7213", "7214", "7215", "7216", "7217",
                    "7224", "7225", "7226", "7227", "7228", "7229"]
    stainless_codes = ["7218", "7219", "7220", "7221", "7222", "7223"]
    carbon_kg, stainless_kg = gkg(carbon_codes), gkg(stainless_codes)
    carbon_x, stainless_x = gkg(carbon_codes, "exports"), gkg(stainless_codes, "exports")
    cs = st["carbon_and_alloy_steel"]
    mid = lambda a: (a["low"] + a["high"]) / 2
    def stainless_mn(share200, edge):
        s3, s2 = st["stainless_300"], st["stainless_200"]
        return stainless_kg / 1000 * ((1 - share200) * s3[edge] + share200 * s2[edge])
    nm = f["chemicals"]["nmc"]
    inside = {
        "carbon_steel": {"kg": carbon_kg, "exports_kg": carbon_x, "low": carbon_kg / 1000 * cs["low"], "central": carbon_kg / 1000 * mid(cs), "high": carbon_kg / 1000 * cs["high"]},
        "stainless": {"kg": stainless_kg, "exports_kg": stainless_x,
                      "scenarios": {str(s): {"low": stainless_mn(s, "low"), "high": stainless_mn(s, "high")} for s in st["share_200_series_scenarios"]}},
        "nmc": {"kg": nmc_kg, "months": r["nmc"]["months"], "low": nmc_kg / 1000 * nm["NMC811"], "central": nmc_kg / 1000 * nm["NMC622"], "high": nmc_kg / 1000 * nm["NMC111"]},
        "pig_iron_kg": gkg(["7201"]),
        "no_factor": {c: gkg([c]) for c in ("850760", "850610", "76", "73", "84", "85", "87")},
        "no_factor_value": {c: gd[(c, "imports")][1] for c in ("850760", "850610", "76", "73", "84", "85", "87")},
    }
    sc_mid = inside["stainless"]["scenarios"]["0.1"]
    inside["stainless"]["central"] = (sc_mid["low"] + sc_mid["high"]) / 2
    inside["steel_central"] = inside["carbon_steel"]["central"] + inside["stainless"]["central"]
    lo_all = inside["carbon_steel"]["low"] + inside["stainless"]["scenarios"]["0.0"]["low"]
    hi_all = inside["carbon_steel"]["high"] + inside["stainless"]["scenarios"]["0.25"]["high"]
    inside["steel_range"] = (lo_all, hi_all)
    direct_central = content["ore"]["us_record"] + content["alloys_central"] + metal_t + dio_t
    inside["direct_central"] = direct_central
    inside["steel_over_direct"] = inside["steel_central"] / direct_central
    r["inside"] = inside

    # 7. three layers
    L = links["links"]
    def count(stage):
        ls = [l for l in L if l["stage"] == stage]
        named = [l for l in ls if l["relation"] not in ("origin not stated", "customers not named")]
        return {"links": len(ls), "named": len(named), "europe": sum(1 for l in ls if l["europe"]),
                "china_supply": sum(1 for l in ls if l["china"] and l["relation"] != "ownership"),
                "china_owner": sum(1 for l in ls if l["china"] and l["relation"] == "ownership")}
    r["link_counts"] = {s: count(s) for s in ("ore", "ferro-alloys", "manganese dioxide", "manganese sulphate")}
    r["n_links"] = len(L)
    r["n_links_europe"] = sum(1 for l in L if l["europe"])
    r["n_links_china"] = sum(1 for l in L if l["china"])
    r["ref"] = ref
    r["plants"] = plants
    r["customs_lines"] = lines
    return r


# ---------------------------------------------------------------- rendering

def table(caption, label, head, rows, numeric_from=1):
    num = ' class="n"'
    th = "".join(f'<th scope="col"{num if i >= numeric_from else ""}>{h}</th>' for i, h in enumerate(head))
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}">\n<table>\n'
            f'<caption>{caption}</caption>\n<thead><tr>{th}</tr></thead>\n<tbody>\n' + "\n".join(rows) + "\n</tbody>\n</table>\n</div>")


def tr(head, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return f'<tr><th scope="row">{head}</th>' + "".join(f"<td{cls}>{c}</td>" for c in cells) + "</tr>"


def cn_fmt(code):
    return f"{code[:4]} {code[4:6]} {code[6:8]}"


def top_text(items, n=3):
    return "; ".join(f"{escape(o)} {pc(s)}" for o, s in items[:n])
