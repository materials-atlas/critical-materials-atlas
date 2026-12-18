"""Europe's record for the chromium note: imports by customs line, origin and member state; chromium content by
stated grade scenarios; chromium inside imported goods; plants; documented sourcing links; trade cases; the 2025
South African episode in the monthly record; the customs lines; the EU reference sources.

Imported by record_chromium.py, which writes the page. Reads only files in this folder (data/, europe_inputs.json,
content_inputs.json, evidence_inputs.json). Every check raises SystemExit with a plain message when a sentence on
the page would no longer match the data. Run on its own it prints the main results and writes nothing.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
NICKEL = HERE.parent / "nickel-chain"   # the atlas's nickel study: its grade-mix scenarios for stainless steel
TOTAL = "Extra-EU total"
UNNAMED = (TOTAL, "Other origins", "Not specified", "Not specified (commercial or military reasons)")
YEAR = "2025"
TEAL, NAVY, AMBER, GREY, INK, RULE = "#0e7c74", "#15323a", "#b7791f", "#aab5ba", "#1a1f24", "#d5dcdf"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
HC = ("72024110", "72024190")
LC = ("72024910", "72024950", "72024990")
LINES = [  # (key, label, codes)
    ("ore", "Chromium ores and concentrates", ("26100000",)),
    ("fecr_hc", "Ferrochromium, more than 4% carbon", HC),
    ("fecr_lc", "Ferrochromium, 4% carbon or less", LC),
    ("fesicr", "Ferro-silico-chromium", ("72025000",)),
    ("cr_metal", "Chromium, unwrought, and powders (without chromium-nickel alloys)", ("81122190",)),
    ("dichromate", "Sodium dichromate", ("28413000",)),
    ("trioxide", "Chromium trioxide", ("28191000",)),
    ("oxides", "Other chromium oxides and hydroxides", ("28199090",)),
    ("sulphates", "Sulphates of cadmium, chromium or zinc (one line)", ("28332920",)),
]


class Fail(SystemExit):
    pass


def check(ok, message):
    if not ok:
        raise SystemExit("chromium (Europe): the page text no longer matches the data: " + message)


def read_csv(name):
    with (DATA / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load(name, folder=HERE):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def kt(kg, places=0):
    return f"{kg / 1e6:,.{places}f}"


def mtn(kg, places=2):
    return f"{kg / 1e9:,.{places}f}"


def date_text(iso):
    parts = iso[:10].split("-")
    months = "January February March April May June July August September October November December".split()
    if len(parts) == 3:
        return f"{int(parts[2])} {months[int(parts[1]) - 1]} {parts[0]}"
    return f"{months[int(parts[1]) - 1]} {parts[0]}"


def t(kg):
    return f"{kg / 1000:,.0f}"


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def a(src, key, label=None):
    s = src[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>'


def table(label, caption, head, rows, numeric_from=1):
    num = ' class="n"'
    th = "".join(f'<th scope="col"{num if i >= numeric_from else ""}>{escape(h)}</th>' for i, h in enumerate(head))
    body = []
    for r in rows:
        cells = [f'<th scope="row">{r[0]}</th>'] + [f'<td{num if i + 1 >= numeric_from else ""}>{c}</td>' for i, c in enumerate(r[1:])]
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}"><table>'
            f'<caption>{caption}</caption><thead><tr>{th}</tr></thead><tbody>' + "\n".join(body) + "</tbody></table></div>")


# ---------------------------------------------------------------------------------------------------------- data
def annual():
    """{(cn8, year, flow, origin): [kg, eur]} for EU-27 trade with countries outside the EU."""
    out = defaultdict(lambda: [0, 0])
    for r in read_csv("eu_annual.csv"):
        k = (r["cn8"], r["year"], r["flow"], r["origin"])
        out[k][0] += int(r["kg"])
        out[k][1] += int(r["eur"])
    return out


def by_origin(A, codes, year, flow="import"):
    tot, org = [0, 0], defaultdict(lambda: [0, 0])
    for (c, y, f, o), v in A.items():
        if c in codes and y == year and f == flow:
            if o == TOTAL:
                tot[0] += v[0]
                tot[1] += v[1]
            else:
                org[o][0] += v[0]
                org[o][1] += v[1]
    return tot, dict(org)


def ranked(org):
    return sorted(((o, v) for o, v in org.items() if o not in UNNAMED), key=lambda x: -x[1][0])


def members(codes, year, origin=TOTAL):
    out = defaultdict(int)
    for r in read_csv("eu_members_annual.csv"):
        if r["cn8"] in codes and r["year"] == year and r["origin"] == origin:
            out[r["importer"]] += int(r["kg"])
    return sorted(out.items(), key=lambda x: -x[1])


def quarterly(codes):
    q = defaultdict(lambda: [0, 0])
    for r in read_csv("eu_monthly.csv"):
        if r["cn8"] in codes:
            y, m = r["month"].split("-")
            k = (f"{y} Q{(int(m) - 1) // 3 + 1}", r["origin"])
            q[k][0] += int(r["kg"])
            q[k][1] += int(r["eur"])
    return q


def monthly_total(codes, origin=TOTAL):
    out = defaultdict(int)
    for r in read_csv("eu_monthly.csv"):
        if r["cn8"] in codes and r["origin"] == origin:
            out[r["month"]] += int(r["kg"])
    return out


# ------------------------------------------------------------------------------------------------------ evaluate
def evaluate():
    ei = load("europe_inputs.json")
    ev = load("evidence_inputs.json")
    content = load("content_inputs.json")
    meta = load("eurostat_meta.json", DATA)
    A = annual()
    f = ei["factors"]
    R = {"meta": meta}

    # 1. imports by line, 2019 and 2024 and 2025
    lines = {}
    for key, label, codes in LINES:
        rec = {"label": label, "codes": codes}
        for y in ("2019", "2024", YEAR):
            tot, org = by_origin(A, codes, y)
            xt, _ = by_origin(A, codes, y, "export")
            rec[y] = {"kg": tot[0], "eur": tot[1], "export_kg": xt[0], "top": ranked(org)[:3],
                      "eur_per_kg": tot[1] / tot[0] if tot[0] else 0}
            check(abs(sum(v[0] for v in org.values()) - tot[0]) <= 0.001 * tot[0] + 1000,
                  f"origins of {key} {y} no longer add to the EU total")
        lines[key] = rec
    R["lines"] = lines
    hc, lc, ore, metal, dic = (lines[k][YEAR] for k in ("fecr_hc", "fecr_lc", "ore", "cr_metal", "dichromate"))
    fecr_kg = hc["kg"] + lc["kg"]
    tot_fecr, org_fecr = by_origin(A, HC + LC, YEAR)
    sa_fecr = org_fecr["South Africa"][0] / tot_fecr[0]
    fecr_x = hc["export_kg"] + lc["export_kg"]
    R["fecr"] = {"kg": fecr_kg, "sa_share": sa_fecr, "export_kg": fecr_x,
                 "sa_share_value": org_fecr["South Africa"][1] / tot_fecr[1]}
    # sister study's published figures for the same series (steel-alloys-chain, Comext update of 13 November 2026)
    check(round(hc["kg"] / 1000) == 454628 and round(lc["kg"] / 1000) == 51982 and round(ore["kg"] / 1000) == 207384,
          "2025 ferrochromium or ore imports differ from the figures of the steel alloys study")
    check(hc["top"][0][0] == "South Africa" and 0.5 < hc["top"][0][1][0] / hc["kg"] < 0.6, "South Africa no longer leads high-carbon imports at 50% to 60%")
    check(metal["top"][0][0] == "China" and lines["cr_metal"]["2019"]["top"][0][0] == "Russia", "chromium metal: China no longer leads, or Russia did not lead in 2019")
    check(dic["top"][0][0] == "South Africa", "sodium dichromate: South Africa no longer leads")

    # 2. PRODCOM
    pc = load("prodcom.json", DATA)["products"]
    fc = pc["ferrochromium"]["years"]
    prod = {"fi": {y: fc[y]["FI"].get("PRODQNT") for y in fc if "FI" in fc[y]},
            "eu_2025": fc[YEAR]["EU27_2020"]["PRODQNT"], "eu_2025_flag": fc[YEAR]["EU27_2020"].get("PQNTFLAG"),
            "se_flag": fc[YEAR].get("SE", {}).get("PQNTFLAG"), "de_flag": fc[YEAR].get("DE", {}).get("PQNTFLAG")}
    check(prod["fi"]["2025"] == 394791000 and prod["fi"]["2024"] < 1e6 < prod["fi"]["2023"],
          "Finland's PRODCOM ferrochromium figures (2025 sale; the 2024 entry a thousandth of its neighbours) have changed")
    cr_un = pc["chromium_unwrought"]["years"]
    prod["cr_unwrought_eu"] = {y: cr_un[y]["EU27_2020"].get("PRODQNT") for y in ("2023", "2024", YEAR)}
    prod["cr_unwrought_fr_flag"] = cr_un[YEAR]["FR"].get("PQNTFLAG")
    R["prodcom"] = prod
    eu_fecr_prod = prod["eu_2025"]
    apparent = eu_fecr_prod + fecr_kg - fecr_x
    R["fecr_balance"] = {"production_kg": eu_fecr_prod, "apparent_kg": apparent,
                         "import_share": fecr_kg / apparent, "net_import_share": (fecr_kg - fecr_x) / apparent}
    check(0.3 < R["fecr_balance"]["net_import_share"] < 0.45, "net import share of ferrochromium has left 30% to 45%")

    # 3. chromium content (Modelled): high-carbon ferrochromium by origin, the steel alloys study's method
    cr41 = content["codes"]["720241"]["origins"]
    other_mid = sum(content["codes"]["720241"]["other_origins"]) / 2
    band = f["fecr_hc_bands"]
    _, org_hc = by_origin(A, HC, YEAR)
    rows, cen, lo, hi, measured = [], 0.0, 0.0, 0.0, 0
    for o, v in sorted(org_hc.items(), key=lambda x: -x[1][0]):
        rec = cr41.get({"Türkiye": "Turkey"}.get(o, o))
        c = rec["content"] if rec else other_mid
        b = band["charge_chrome"] if c < 0.58 else band["high_carbon"]
        tt = v[0] / 1000
        cen += tt * c
        lo += tt * b[0]
        hi += tt * b[1]
        measured += v[0] if rec else 0
        rows.append({"origin": o, "kg": v[0], "eur": v[1], "content": c, "measured": bool(rec), "band": b,
                     "eur_per_kg_cr": v[1] / v[0] / c if v[0] else 0})
    hc_cr = {"central_t": cen, "low_t": lo, "high_t": hi, "measured_share": measured / hc["kg"], "rows": rows}
    check(round(cen / 1000) == 248 and round(lo / 1000) == 222 and round(hi / 1000) == 271,
          "chromium in high-carbon ferrochromium no longer 248 (222 to 271) thousand tonnes, the steel alloys study's figure")
    # scenario: every tonne at one end of the association's two bands
    hc_cr["all_charge_chrome_t"] = [hc["kg"] / 1000 * x for x in band["charge_chrome"]]
    hc_cr["all_high_carbon_t"] = [hc["kg"] / 1000 * x for x in band["high_carbon"]]
    R["hc_cr"] = hc_cr
    sa_row = next(r for r in rows if r["origin"] == "South Africa")
    kz_row = next(r for r in rows if r["origin"] == "Kazakhstan")
    check(sa_row["eur"] / sa_row["kg"] < kz_row["eur"] / kz_row["kg"] and sa_row["content"] < kz_row["content"],
          "the unit value and US-measured content of South African alloy are no longer both below Kazakhstan's")
    R["grade_signal"] = {"sa_eur_kg": sa_row["eur"] / sa_row["kg"], "kz_eur_kg": kz_row["eur"] / kz_row["kg"],
                         "sa_eur_kg_cr": sa_row["eur_per_kg_cr"], "kz_eur_kg_cr": kz_row["eur_per_kg_cr"]}

    k = f["cr_in_cr2o3"]["value"]
    og = f["ore_cr2o3"]
    content_rows = {
        "ore": (ore["kg"], og["low"] * k, og["high"] * k, og["central"] * k),
        "fecr_hc": (hc["kg"], lo * 1000 / hc["kg"], hi * 1000 / hc["kg"], cen * 1000 / hc["kg"]),
        "fecr_lc": (lc["kg"], f["fecr_lc"]["low"], f["fecr_lc"]["high"], f["fecr_lc"]["central"]),
        "fesicr": (lines["fesicr"][YEAR]["kg"], f["fesicr"]["low"], f["fesicr"]["high"], None),
        "cr_metal": (metal["kg"], f["cr_metal"]["low"], f["cr_metal"]["high"], None),
        "dichromate": (dic["kg"], f["dichromate"]["low"], f["dichromate"]["high"], None),
        "trioxide": (lines["trioxide"][YEAR]["kg"], f["trioxide"]["low"], f["trioxide"]["high"], None),
        "oxides": (lines["oxides"][YEAR]["kg"], f["oxides"]["low"], f["oxides"]["high"], None),
    }
    mat = {}
    for key, (kg, flo, fhi, fce) in content_rows.items():
        mid = fce if fce is not None else (flo + fhi) / 2
        mat[key] = {"kg": kg, "low_t": kg / 1000 * flo, "high_t": kg / 1000 * fhi, "central_t": kg / 1000 * mid,
                    "factor": (flo, fhi, fce)}
    mat_tot = {x: sum(m[x] for m in mat.values()) for x in ("low_t", "high_t", "central_t")}
    R["material_cr"], R["material_cr_total"] = mat, mat_tot
    check(mat["fecr_hc"]["central_t"] > 0.6 * mat_tot["central_t"], "high-carbon ferrochromium no longer carries most imported chromium")
    # the same method on 2024, beside SCRREEN3's restatement of the same year
    hc24 = lines["fecr_hc"]["2024"]["kg"]
    _, org24 = by_origin(A, HC, "2024")
    c24 = sum(v[0] / 1000 * (cr41.get({"Türkiye": "Turkey"}.get(o, o), {}).get("content") or other_mid) for o, v in org24.items())
    R["hc_cr_2024_t"] = c24
    R["hc_kg_2024"] = hc24

    # 4. chromium inside goods (Modelled): nickel class of each line from its legal text
    ni = {x["code"]: x["nickel_class"] for x in load("stainless_lines.json", DATA)["lines"]}
    sf = f["stainless"]
    factor = {"nickel 2.5% or more": sf["ni_high"], "nickel under 2.5%": sf["ni_low"], "no nickel split": sf["no_split"],
              "nickel 8% or more": f["stainless_scrap"]["ni8"], "nickel under 8%": f["stainless_scrap"]["other"]}
    goods = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0.0]))
    origin_st = defaultdict(int)
    for fname, group in (("eu_stainless.csv", "steel"), ("eu_stainless_articles.csv", "articles"), ("eu_stainless_scrap.csv", "scrap")):
        for r in read_csv(fname):
            if r["year"] != YEAR:
                continue
            if r["origin"] != TOTAL:
                if group == "steel" and r["flow"] == "import":
                    origin_st[r["origin"]] += int(r["kg"])
                continue
            cls = ni[r["code"]]
            g = goods[(group, r["flow"])][cls]
            kg = int(r["kg"])
            g[0] += kg
            g[1] += kg / 1000 * factor[cls][0]
            g[2] += kg / 1000 * factor[cls][1]
    G = {}
    for (group, flow), d in goods.items():
        G[f"{group}_{flow}"] = {"kg": sum(v[0] for v in d.values()), "low_t": sum(v[1] for v in d.values()),
                                "high_t": sum(v[2] for v in d.values()),
                                "by_class": {c: {"kg": v[0], "low_t": v[1], "high_t": v[2]} for c, v in d.items()}}
    st_imp = G["steel_import"]
    # the steel alloys study read the Comext update of 13 November 2026 (2,051,163,564 kg); this study the update of
    # 16 December 2026: the two agree to the thousand tonnes printed on both pages
    check(round(st_imp["kg"] / 1e6) == 2051, "2025 stainless imports no longer round to the steel alloys study's 2,051 thousand tonnes")
    single = f["stainless_single"]
    G["single_factor_t"] = [st_imp["kg"] / 1000 * single[x] for x in ("minimum", "central", "high")]
    st_tot = sum(v for o, v in origin_st.items())
    G["steel_origins"] = sorted(((o, v / st_imp["kg"]) for o, v in origin_st.items() if o not in UNNAMED), key=lambda x: -x[1])[:6]
    check(abs(st_tot - st_imp["kg"]) < 0.002 * st_imp["kg"], "stainless origins no longer add to the total")
    check(G["steel_origins"][0][0] in ("Indonesia", "India"), "Indonesia or India no longer leads stainless imports")
    # Chromium inside imported stainless steel (headings 7218 to 7223) is not computed here: it is the atlas's nickel
    # study's figure, on that study's four grade-mix scenarios by origin (nickel-chain/data/grade_mix.json, results in
    # nickel-chain/out/nickel_chain.json), so that the two pages print the same numbers for the same imports. The
    # tonnage under them, by class of line, must be this page's own Eurostat tonnage.
    nk = load("nickel_chain.json", NICKEL / "out")["results"]["stainless"]
    gm = load("grade_mix.json", NICKEL / "data")
    nt = nk["tonnes"][YEAR]
    cls = st_imp["by_class"]
    for mine_kg, theirs_kg, what in ((cls["nickel 2.5% or more"]["kg"], nt["ge"] + nt["wire"], "lines at 2.5% nickel or more"),
                                     (cls["nickel under 2.5%"]["kg"], nt["lt"], "lines under 2.5% nickel"),
                                     (cls["no nickel split"]["kg"], nt["ns"], "lines with no nickel criterion")):
        check(abs(mine_kg - theirs_kg) <= 0.001 * theirs_kg, f"the nickel study's {YEAR} stainless tonnage in the {what} differs from this page's")
    scen = {s: nk["cr"][s][YEAR] for s in "ABCD"}
    st_imp["scenarios_t"] = {s: scen[s]["all"] / 1000 for s in "ABCD"}
    st_imp["scenario_class_t"] = {"nickel 2.5% or more": {s: (scen[s]["ge"] + scen[s]["wire"]) / 1000 for s in "ABCD"},
                                  "nickel under 2.5%": {s: scen[s]["lt"] / 1000 for s in "ABCD"},
                                  "no nickel split": {s: scen[s]["ns"] / 1000 for s in "ABCD"}}
    st_imp["band_low_t"], st_imp["band_high_t"] = st_imp["low_t"], st_imp["high_t"]
    st_imp["low_t"], st_imp["high_t"] = min(st_imp["scenarios_t"].values()), max(st_imp["scenarios_t"].values())
    st_imp["central_t"] = st_imp["scenarios_t"]["B"]
    st_imp["cr_oat_t"] = {k: [x / 1000 for x in v] if isinstance(v, list) else v / 1000 for k, v in nk["cr_oat"].items()}
    R["grade_mix"] = gm
    check(G["steel_import"]["low_t"] > mat["fecr_hc"]["low_t"], "chromium in imported stainless no longer exceeds the low case for ferrochromium")
    R["goods"] = G
    # goods with no sourced factor: size only
    nf = defaultdict(lambda: [0, 0])
    for r in read_csv("eu_other_goods.csv"):
        if r["year"] == YEAR and r["origin"] == TOTAL:
            nf[(r["code"], r["flow"])][0] += int(r["kg"])
            nf[(r["code"], r["flow"])][1] += int(r["eur"])
    R["nofactor"] = {k: v for k, v in nf.items()}

    # 5. plants, links, trade cases
    plants = read_csv("plants.csv")
    R["plants"] = plants
    links = load("sourcing_links.json", DATA)
    L = links["links"]
    eu_links = [x for x in L if x["europe"]]
    named = [x for x in eu_links if x["relation"] not in ("origin not stated", "customers not named")]
    R["links"] = {"all": len(L), "europe": len(eu_links), "europe_named": len(named),
                  "silent": len(eu_links) - len(named),
                  "china_supply": sum(1 for x in eu_links if x["china"] and x["relation"] != "ownership"),
                  "china_owner": sum(1 for x in L if x["china"] and x["relation"] == "ownership"),
                  "china_owner_places": sorted({x["buyer_country"] if x["seller_country"] == "China" else x["seller_country"]
                                                for x in L if x["china"] and x["relation"] == "ownership"}),
                  "by_stage": {s: sum(1 for x in eu_links if x["stage"] == s) for s in ("chromite ore", "ferrochromium", "chromium metal", "chromium chemicals", "stainless steel")}}
    check(R["links"]["all"] == 33 and R["links"]["china_owner"] >= 1 and R["links"]["china_supply"] == 0, "the count of sourcing links has changed")
    check(not any(x["china"] and x["relation"] == "ownership" for x in eu_links) and R["links"]["china_owner_places"] == ["Indonesia", "South Africa"],
          "a Chinese ownership link now concerns a plant in Europe, or the two places have changed")

    # 6. episode: quarterly high-carbon imports by origin, monthly around the end of 2025
    q = quarterly(HC)
    quarters = sorted({k[0] for k in q if k[0] >= "2024"})
    R["quarters"] = [{"q": qq, "kg": q[(qq, TOTAL)][0], "eur": q[(qq, TOTAL)][1],
                      "sa": q[(qq, "South Africa")][0], "sa_eur": q[(qq, "South Africa")][1],
                      "zw": q[(qq, "Zimbabwe")][0], "kz": q[(qq, "Kazakhstan")][0], "tr": q[(qq, "Türkiye")][0]} for qq in quarters]
    mt = monthly_total(HC)
    msa = monthly_total(HC, "South Africa")
    R["months"] = {m: (mt[m], msa[m]) for m in sorted(mt) if m >= "2025-07"}
    q25 = {x["q"]: x for x in R["quarters"]}
    check(max(R["quarters"], key=lambda x: x["kg"])["q"] == "2025 Q4" and q25["2026 Q1"]["kg"] < q25["2025 Q4"]["kg"] / 2,
          "the fourth quarter of 2025 is no longer the largest quarter, or the first quarter of 2026 no longer under half of it")
    sa24 = org24["South Africa"][0]
    sa25 = org_hc["South Africa"][0]
    R["sa_hc"] = {"2024": sa24, "2025": sa25, "change": sa25 / sa24 - 1,
                  "members_2024": members(HC, "2024", "South Africa")[:4], "members_2025": members(HC, YEAR, "South Africa")[:4]}
    check(sa25 > sa24, "EU imports of South African high-carbon ferrochromium no longer rose in 2025")
    R["ore_members"] = members(("26100000",), YEAR)[:4]
    R["hc_members"] = members(HC, YEAR)[:4]
    R["metal_members"] = members(("81122190",), YEAR)[:3]
    R["dic_members"] = members(("28413000",), YEAR)[:2]
    # Italy publishes nothing under the high-carbon lines (checked in the sister answers, recorded in europe_inputs.json)
    italy = [r for r in read_csv("eu_members_annual.csv") if r["importer"] == "Italy" and r["cn8"] in HC]
    check(not italy, "Italy now publishes imports under the high-carbon ferrochromium lines")
    R["italy"] = ei["italy_probe"]
    return R, ei, ev


# -------------------------------------------------------------------------------------------------------- charts
def chart_routes(R):
    """Chromium entering the EU in 2025 by route: central and range (Modelled)."""
    m, G = R["material_cr"], R["goods"]
    items = [("Ferrochromium, high-carbon", m["fecr_hc"]["low_t"], m["fecr_hc"]["central_t"], m["fecr_hc"]["high_t"]),
             ("Ferrochromium, low-carbon", m["fecr_lc"]["low_t"], m["fecr_lc"]["central_t"], m["fecr_lc"]["high_t"]),
             ("Chromium ore", m["ore"]["low_t"], m["ore"]["central_t"], m["ore"]["high_t"]),
             ("Metal and chemicals", sum(m[x]["low_t"] for x in ("cr_metal", "dichromate", "trioxide", "oxides", "fesicr")),
              None, sum(m[x]["high_t"] for x in ("cr_metal", "dichromate", "trioxide", "oxides", "fesicr"))),
             ("Inside stainless steel", G["steel_import"]["low_t"], G["steel_import"]["central_t"], G["steel_import"]["high_t"]),
             ("Inside stainless articles", G["articles_import"]["low_t"], None, G["articles_import"]["high_t"]),
             ("Inside stainless scrap", G["scrap_import"]["low_t"], None, G["scrap_import"]["high_t"])]
    left, width, bar, y = 190, 290, 14, 34
    top = max(x[3] for x in items) / 1000
    scale = width / (50 * (int(top / 50) + 1))
    body = [f'<text x="{left}" y="14" fill="{INK}">Thousand tonnes of chromium, 2025. Bar: low to high case; mark: central figure.</text>']
    for name, lo, ce, hi in items:
        x0, x1 = left + lo / 1000 * scale, left + hi / 1000 * scale
        colour = TEAL if name.startswith(("Ferro", "Chromium ore", "Metal")) else AMBER
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(name)}</text>'
                    f'<rect x="{x0:.1f}" y="{y}" width="{max(x1 - x0, 1.5):.1f}" height="{bar}" rx="3" fill="{colour}" opacity="0.85">'
                    f'<title>{escape(name)}: {lo / 1000:,.0f} to {hi / 1000:,.0f} thousand tonnes of chromium (Modelled)</title></rect>')
        if ce is not None:
            xc = left + ce / 1000 * scale
            body.append(f'<rect x="{xc - 1.5:.1f}" y="{y - 3}" width="3" height="{bar + 6}" fill="{NAVY}"><title>{escape(name)}: central {ce / 1000:,.0f} thousand tonnes</title></rect>')
        label = f"{lo / 1000:,.0f} to {hi / 1000:,.0f}" + (f" ({ce / 1000:,.0f})" if ce is not None else "")
        body.append(f'<text x="{x1 + 6:.1f}" y="{y + 11}" fill="{INK}">{label}</text>')
        y += bar + 12
    span = 50 * (int(top / 50) + 1)
    for tick in range(0, span + 1, 100):
        xt = left + tick * scale
        body.append(f'<line x1="{xt:.1f}" x2="{xt:.1f}" y1="24" y2="{y - 6}" stroke="{RULE}" stroke-dasharray="2 3"/>'
                    f'<text x="{xt:.1f}" y="{y + 8}" fill="{INK}" text-anchor="middle">{tick}</text>')
    return (f'<svg viewBox="0 0 600 {y + 14}" role="img" aria-label="Chromium entering the EU in 2025 by route, thousand tonnes, Modelled" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


# -------------------------------------------------------------------------------------------------------- render
def share_list(top, total, value_total=None):
    out = []
    for o, v in top:
        s = f"{escape(o)} {pct(v[0] / total)}"
        if value_total:
            s += f" ({pct(v[1] / value_total)} of value)"
        out.append(s)
    return ", ".join(out)


def render(R, ei, ev):
    src = dict(ev["sources"])
    src.update(ei["sources"])
    links = load("sourcing_links.json", DATA)
    lsrc = links["sources"]
    ref = load("eu_reference.json", DATA)
    cases = load("trade_cases.json", DATA)["cases"]
    cl = load("customs_lines.json", DATA)
    fac = ei["factors"]
    L, hc, lc, ore, metal, dic = R["lines"], R["lines"]["fecr_hc"][YEAR], R["lines"]["fecr_lc"][YEAR], R["lines"]["ore"][YEAR], R["lines"]["cr_metal"][YEAR], R["lines"]["dichromate"][YEAR]
    m, mt, G, hcr, fb, lk = R["material_cr"], R["material_cr_total"], R["goods"], R["hc_cr"], R["fecr_balance"], R["links"]
    upd = R["meta"]["comext_updated"][0][:10]
    upd_fc = R["meta"]["comext_updated_ferrochromium_and_ore_imports"][0][:10]
    st = ei["stainless_eu"]
    em = ei["eurofer_model_2023"]
    ok = ei["outokumpu"]
    kemi = ei["kemi"]
    v = {}
    out = []

    # question and answer -----------------------------------------------------------------------------------
    steel_lo, steel_hi = G["steel_import"]["low_t"], G["steel_import"]["high_t"]
    sa_fecr = R["fecr"]["sa_share"]
    out.append(f'''<section class="note" aria-label="Question and answer">
  <p><strong>Question.</strong> Where does the chromium that the EU's steel industry uses come from, and how far does it rest on a single supplier country?</p>
  <p><strong>Answer.</strong> In 2025 the EU-27 sold about {mtn(fb["production_kg"])} million tonnes of ferrochromium of its own making, most of it from Finland, where the alloy is smelted from Finnish ore, imported {mtn(R["fecr"]["kg"])} million tonnes from outside the EU, {pct(sa_fecr)} of it by mass from South Africa, and exported {mtn(R["fecr"]["export_kg"])} million (Eurostat). The imported alloy held an estimated {mt["central_t"] / 1000 - m["ore"]["central_t"] / 1000 - sum(m[x]["central_t"] for x in ("cr_metal", "dichromate", "trioxide", "oxides", "fesicr")) / 1000:,.0f} thousand tonnes of chromium, and somewhat more, about {G["steel_import"]["central_t"] / 1000:,.0f} thousand tonnes ({steel_lo / 1000:,.0f} to {steel_hi / 1000:,.0f} on the four grade-mix scenarios of the atlas's <a href="../nickel-chain/nickel-chain">nickel study</a>), arrived inside {mtn(G["steel_import"]["kg"])} million tonnes of imported stainless steel, mostly from Indonesia, India, Taiwan and South Korea (both Modelled). Scrap is a third source: on the Commission's material-flow study for 2020, old scrap alone met 30% of EU chromium demand, so the dependence on South African alloy is real but shared with Finland's own chain and with scrap; the documents found name a ferrochromium source only for the Finnish stainless producer, which makes its own.</p>
</section>''')
    fecr_imported_cr = m["fecr_hc"]["central_t"] + m["fecr_lc"]["central_t"]
    check(1.0 < steel_lo / fecr_imported_cr and steel_hi / fecr_imported_cr < 1.5, "chromium inside stainless steel is no longer 'somewhat more' than in imported ferrochromium")
    check(G["steel_origins"][0][0] in ("Indonesia", "India") and {o for o, _ in G["steel_origins"][:4]} == {"Indonesia", "India", "Taiwan", "South Korea"},
          "the four leading origins of stainless steel are no longer Indonesia, India, Taiwan and South Korea")

    # findings ------------------------------------------------------------------------------------------------
    gs = R["grade_signal"]
    sah = R["sa_hc"]
    out.append(f'''<h2>Findings</h2>
<ul>
  <li>EU-27 imports of ferrochromium from outside the EU were {t(R["fecr"]["kg"])} tonnes in {YEAR}: {t(hc["kg"])} tonnes with more than 4% carbon, {pct(hc["top"][0][1][0] / hc["kg"])} of it of South African origin by mass and {pct(hc["top"][0][1][1] / hc["eur"])} by value, and {t(lc["kg"])} tonnes of the low-carbon kinds. Exports were {t(R["fecr"]["export_kg"])} tonnes. <em>Official statistic (Eurostat).</em></li>
  <li>Sold production of ferrochromium in the EU was {t(fb["production_kg"])} tonnes in {YEAR}, {t(R["prodcom"]["fi"][YEAR])} of them in Finland; net imports were {pct(fb["net_import_share"])} of apparent use by mass. <em>Official statistic (PRODCOM); the share is a division.</em></li>
  <li>The {YEAR} high-carbon imports held about {hcr["central_t"] / 1000:,.0f} thousand tonnes of chromium ({hcr["low_t"] / 1000:,.0f} to {hcr["high_t"] / 1000:,.0f}). South African alloy cost {gs["sa_eur_kg"]:.2f} euros a kilogram against {gs["kz_eur_kg"]:.2f} for Kazakh alloy, a gap that mostly closes per kilogram of chromium ({gs["sa_eur_kg_cr"]:.2f} against {gs["kz_eur_kg_cr"]:.2f}). <em>Modelled; unit values are a grade signal, not a measurement of grade.</em></li>
  <li>Chromium inside imported stainless steel was {steel_lo / 1000:,.0f} to {steel_hi / 1000:,.0f} thousand tonnes in {YEAR}, {G["steel_import"]["central_t"] / 1000:,.0f} thousand on the producers' series records, on the four grade-mix scenarios by origin of the atlas's nickel study. <em>Modelled.</em></li>
  <li>China supplied {pct(metal["top"][0][1][0] / metal["kg"])} of the EU's {t(metal["kg"])} tonnes of chromium metal imports in {YEAR}; Russia supplied {pct(L["cr_metal"]["2019"]["top"][0][1][0] / L["cr_metal"]["2019"]["kg"])} in 2019. South Africa supplied {pct(dic["top"][0][1][0] / dic["kg"])} by mass of the EU-27's {t(dic["kg"])} tonnes of sodium dichromate imports from outside the EU in {YEAR}. <em>Official statistic (Eurostat).</em></li>
  <li>When South African smelting about halved in 2025, EU imports of South African high-carbon ferrochromium rose by {pct(sah["change"])}, from {t(sah["2024"])} to {t(sah["2025"])} tonnes, and peaked in the last quarter of the year. <em>Official statistic; the record does not show why.</em></li>
  <li>{lk["all"]} documented sourcing links were found, {lk["europe"]} of them for plants in Europe; {lk["silent"]} of those record that a buyer or seller names no counterpart. Aperam and Acerinox, which run melt shops in Belgium and Spain, name no ferrochromium supplier. <em>Company statements and regulators' findings.</em></li>
</ul>''')

    # three layers ---------------------------------------------------------------------------------------------
    mine24 = ev["mine_production"]
    ferro = ev["ferrochromium_production_usgs_t"]
    cap = ev["capacity_2023"]
    out.append('<h2>From concentration to dependence: three layers</h2>')
    out.append('<p>A country that holds most of the world output of a stage is not by that fact the supplier of a given buyer. The table sets three layers side by side for each stage: the share of world output, the share of the EU\'s imports, and what documents say about who supplies whom.</p>')
    tl_rows = []
    three = []

    def layer3(stage):
        xs = [x for x in links["links"] if x["stage"] == stage and x["europe"]]
        named_ = [x for x in xs if x["relation"] not in ("origin not stated", "customers not named")]
        return xs, named_
    stage_def = [
        ("Chromite ore", "chromite ore", "2610 00 00", "South Africa 46% of ore mined, 2024 (USGS, gross weight)", ore, "Kemi feeds Tornio in the same group; Turkish ore to the German low-carbon smelter in the same group; Kazakh and Albanian ore to Vargön in the same group"),
        ("Ferrochromium", "ferrochromium", "7202 41 and 7202 49", "China 49% of output, 2023 (USGS, gross); 58% in 2025 on the association's regional figures", None, "Outokumpu supplies its own melt shops (53% of the segment's 2025 sales by value were internal, a division of company figures); Aperam and Acerinox name no supplier"),
        ("Chromium metal", "chromium metal", "8112 21 90", "China 52% of capacity, 2023 (USGS)", metal, "the French maker names no supplier of its chromic oxide"),
        ("Chromium chemicals", "chromium chemicals", "2841 30 00", "China 48% of capacity, 2023 (USGS, chromium content)", dic, "none for plants in Europe; outside it, the South African chrome-chemicals business has been owned by a Chinese company since 10 January 2020, and the record does not name the exporter of the EU's imports"),
        ("Stainless steel", "stainless steel", "7218 to 7223", f"China {pct(st['china_kt']['2025'] / st['world_kt']['2025'])} of melt output, 2025 (worldstainless)", None, "regulators' findings: an Italian processor's Indonesian slabs hot-rolled in Türkiye; a Spanish trader buying from its Indian and Indonesian parents; a Taiwanese owner of an Italian melt shop"),
    ]
    for label, stage, line, l1, rec, l3 in stage_def:
        if stage == "ferrochromium":
            top = ranked(by_origin(annual_cache, HC + LC, YEAR)[1])[:2]
            l2 = f"{share_list(top, R['fecr']['kg'])} of {t(R['fecr']['kg'])} t; value share of South Africa {pct(R['fecr']['sa_share_value'])}"
        elif stage == "stainless steel":
            l2 = ", ".join(f"{escape(o)} {pct(s)}" for o, s in G["steel_origins"][:3]) + f" of {t(G['steel_import']['kg'])} t"
        else:
            l2 = f"{share_list(rec['top'][:2], rec['kg'], rec['eur'])} of {t(rec['kg'])} t"
        xs, nm = layer3(stage)
        tl_rows.append([escape(label), escape(line), escape(l1), l2 + f" ({YEAR})", f"{len(xs)} link{'' if len(xs) == 1 else 's'}, {len(nm)} naming a counterpart: {escape(l3)}"])
        three.append({"stage": label, "line": line, "layer1": l1, "layer2": l2, "layer3": {"links": len(xs), "named": len(nm), "what": l3}})
    R["three_layers"] = {"definitions": {"layer1": "share of world output of the stage, with year, unit and source",
                                         "layer2": "share of EU-27 imports from outside the EU by declared origin, by mass (value where given), under the customs line named",
                                         "layer3": "documented sourcing links for plants in the EU or the EEA (data/sourcing_links.json)"},
                         "rows": three}
    out.append(table("Three layers by stage", f"Each stage of the chain: share of world output (layer 1), share of EU-27 imports from outside the EU by mass, value in brackets where given (layer 2, {YEAR}, Eurostat), and the documented sourcing links for plants in Europe (layer 3). Which buyer depends on which supplier?",
                     ["Stage", "Customs line", "Layer 1: world output", "Layer 2: EU imports", "Layer 3: documented links"], tl_rows, numeric_from=99))
    out.append(f'<p>The layers do not line up. China holds the largest share of world ferrochromium output and exports almost none; the EU\'s imports of the alloy come from South Africa, Zimbabwe and Kazakhstan, and Finland supplies the largest single block of EU use from its own ore. For chromium metal the layers agree: China leads world capacity and, in 2025, the EU\'s imports. Of the {lk["europe"]} links found for plants in Europe, {lk["silent"]} are statements that a counterpart is not named, and none has a Chinese seller. Of all {lk["all"]} links, {lk["china_owner"]} record a Chinese owner, of plants in {" and ".join(lk["china_owner_places"])}. The sources are listed with each link in the <a href="data/sourcing_links.json">sourcing links file</a>.</p>')

    render_more(R, ei, ev, src, out)
    v["europe_html"] = "\n".join(out)
    return v, R


def render_more(R, ei, ev, src, out):
    links = load("sourcing_links.json", DATA)
    lsrc = links["sources"]
    ref = load("eu_reference.json", DATA)
    cases = {c["celex"]: c for c in load("trade_cases.json", DATA)["cases"]}
    cl = load("customs_lines.json", DATA)
    fac = ei["factors"]
    L = R["lines"]
    hc, lc, ore, metal, dic = (L[k][YEAR] for k in ("fecr_hc", "fecr_lc", "ore", "cr_metal", "dichromate"))
    m, mt, G, hcr, fb = R["material_cr"], R["material_cr_total"], R["goods"], R["hc_cr"], R["fecr_balance"]
    upd = date_text(R["meta"]["comext_updated"][0][:10])
    upd_fc = date_text(R["meta"]["comext_updated_ferrochromium_and_ore_imports"][0][:10])
    st, em, ok, kemi = ei["stainless_eu"], ei["eurofer_model_2023"], ei["outokumpu"], ei["kemi"]

    # imports line by line ----------------------------------------------------------------------------------------
    out.append("<h2>What the EU imports, line by line</h2>")
    out.append(f'<p>Eurostat records imports by Combined Nomenclature line, net mass and statistical value, by declared origin and by the member state that declares the import. Ferrochromium and ore imports below are read from the Comext update of {upd_fc} (the one the atlas\'s <a href="../steel-alloys-chain/steel-alloys-chain">study of steel alloying metals</a> uses, so that the two pages print the same figures); the other lines from the update of {upd}. Trade between member states is left out.</p>')
    rows = []
    for key, label, codes in LINES:
        rec = L[key][YEAR]
        rows.append([escape(label), " ".join(c[:4] + " " + c[4:6] + " " + c[6:] for c in codes), t(rec["kg"]), f"{rec['eur_per_kg']:.2f}",
                     share_list(rec["top"][:3], rec["kg"], rec["eur"]), t(rec["export_kg"])])
    out.append(table("EU imports of chromium products by line, 2025",
                     f"Which countries supply each chromium product the EU buys? EU-27 imports from outside the EU in {YEAR}: tonnes (net mass of the customs line, not chromium content), euros per kilogram, the three leading declared origins with their share of the line's mass and, in brackets, of its value, and exports to outside the EU. Eurostat Comext, DS-045409.",
                     ["Product", "CN8", "Imports, t", "EUR/kg", "Leading origins: share of mass (of value)", "Exports, t"], rows, numeric_from=2))
    out.append(f'<p>Most lines have one leading origin. South Africa leads ore, high-carbon ferrochromium and sodium dichromate; Türkiye low-carbon ferrochromium and chromium trioxide; Kazakhstan the other oxides and ferro-silico-chromium; China chromium metal and the mixed sulphate line, which also holds zinc and cadmium sulphates. Value shares fall below mass shares where an origin\'s alloy is cheaper per kilogram: South Africa had {pct(hc["top"][0][1][0] / hc["kg"])} of the high-carbon mass and {pct(hc["top"][0][1][1] / hc["eur"])} of its value. Its alloy also had the lowest chromium content of the large origins in US imports (see below), so the gap is consistent with a lower grade; the unit value itself is not a measurement of grade. In 2019 Russia supplied {pct(L["cr_metal"]["2019"]["top"][0][1][0] / L["cr_metal"]["2019"]["kg"])} of the chromium metal; China supplied {pct(metal["top"][0][1][0] / metal["kg"])} in {YEAR}. {a(src, "baci", "CEPII BACI")} is not used for the EU here.</p>')
    hm, om, mm, dm = R["hc_members"], R["ore_members"], R["metal_members"], R["dic_members"]
    tot_hc = hc["kg"]
    out.append(f'<p><strong>Member states.</strong> Imports are declared where goods enter, not where they are used. In {YEAR} the Netherlands declared {pct(hm[0][1] / tot_hc)} of high-carbon ferrochromium imports, Belgium {pct(hm[1][1] / tot_hc)} and Spain {pct(hm[2][1] / tot_hc)}; the Netherlands also declared {pct(om[0][1] / ore["kg"])} of ore and {pct(mm[0][1] / metal["kg"])} of chromium metal, and Germany {pct(dm[0][1] / dic["kg"])} of sodium dichromate. The plant register below shows melt shops in Belgium and Spain; the record does not show where alloy declared in the Netherlands was used.</p>')
    it = R["italy"]
    out.append(f'<p class="note"><strong>A gap in the EU record.</strong> Italy, which has stainless melt shops at Terni, Aosta and Bolzano in the register, publishes no figure under either high-carbon ferrochromium line in any year from 2019 to {YEAR}, as importer or as receiver from other member states. Its imports of all ferro-alloys under heading 7202 from South Africa were {it["heading_7202_t"]:,.0f} tonnes in {it["year"]}, while it declared {it["heading_7201_t"]:,.0f} tonnes of pig iron (heading 7201) from there. The reconciled world record, built partly from exporters\' declarations, puts {it["baci_hc_t_to_italy"]:,} tonnes of high-carbon ferrochromium into Italy in {it["year"]}, {it["baci_hc_t_south_africa_to_italy"]:,} of it from South Africa, and {it["baci_hc_t_to_eu"]:,} tonnes into the EU against {t(R["hc_kg_2024"])} in Eurostat\'s record. The records read here do not show which declarations are right. The EU totals on this page are Eurostat\'s and leave out whatever Italy does not publish. {a(src, "baci", "CEPII BACI V202601")}.</p>')

    # weight is not content ---------------------------------------------------------------------------------------
    out.append("<h2>Weight is not content</h2>")
    out.append('<p>The customs lines count the mass of the good: ore, alloy, chemical or steel. The chromium inside it is a fraction that differs by grade, and no EU line records it. The conversion below states every step, with its source and class, and gives a range wherever the grade is not known. All results in this section are <strong>Modelled</strong>.</p>')
    k = fac["cr_in_cr2o3"]["value"]
    og = fac["ore_cr2o3"]
    gmf = R["grade_mix"]["families"]
    conv = [
        ["Chromium in chromic oxide (Cr2O3)", f"{pct(k, 2)}", escape(fac["cr_in_cr2o3"]["basis"]), "arithmetic"],
        ["Chromic oxide in imported ore", f"{pct(og['low'])} to {pct(og['high'])}; central {pct(og['central'])}", escape(og["basis"]), "assumption (US agency); grade bands (US agency)"],
        ["Chromium in high-carbon ferrochromium, by origin", f"{pct(min(r['content'] for r in hcr['rows'] if r['measured']))} to {pct(max(r['content'] for r in hcr['rows'] if r['measured']))}", "contained over gross weight of US imports from each origin, 2024 or the nearest year from 2022 to 2025 with at least 1,000 tonnes (US Census Bureau); origins without a measurement take the middle of the measured range", "official statistic of another market, applied to EU imports: assumption"],
        ["Charge chrome and high-carbon ferrochromium bands", "45% to 56%; 60% to 70%", "industry association; an origin under 58% is read as charge chrome", "industry association statement"],
        ["Chromium in low-carbon ferrochromium", f"{pct(fac['fecr_lc']['low'])} to {pct(fac['fecr_lc']['high'])}; central {pct(fac['fecr_lc']['central'], 1)}", escape(fac["fecr_lc"]["basis"]), "official statement and statistic (US agency)"],
        ["Chromium in ferro-silico-chromium", f"{pct(fac['fesicr']['low'])} to {pct(fac['fesicr']['high'])}", escape(fac["fesicr"]["basis"]), "official statement (US agency)"],
        ["Chromium in chromium metal", f"{pct(fac['cr_metal']['low'])} to {pct(fac['cr_metal']['high'], 1)}", escape(fac["cr_metal"]["basis"]), "standard as summarised by US agency"],
        ["Chromium in the chemicals", "sodium dichromate 34.9% to 39.7%; trioxide 52.0%; other oxides 50.5% to 68.4%", "atomic masses; the lines do not say which hydrate or compound", "arithmetic"],
        ["Chromium in stainless steel (headings 7218 to 7223)", f"lines at 2.5% nickel or more: a grade mix by origin under four scenarios, at {gmf['300']['cr']['central']}% for the 300-series, {gmf['200']['cr']['central']}% for the 200-series and {gmf['duplex']['cr']['central']}% for duplex; lines under 2.5%: {gmf['under_2_5']['cr']['central']}%; wire with 28% to 31% nickel: {gmf['wire_28_31']['cr']['central']}%; lines with no nickel criterion: each origin's split between the two",
         "the atlas's nickel study (its data file grade_mix.json): typical analyses of Types 304, 201, 2205 and 430 on producers' data sheets; the mix by origin from the Chinese association's output shares, an Indian producer's sales, the world association's 2019 chart and a unit-value signal", "company specifications and industry records; the mix is an assumption, set out as four scenarios"],
        ["Chromium in stainless articles and scrap", "articles: 10.5% to 19.5%; scrap at 8% nickel or more: 16% to 19.5%; other scrap: 10.5% to 18%", escape(fac["stainless"]["basis"]), "European standard as published by an industry association; the nickel split is the customs line's legal text"],
    ]
    out.append(table("Conversion steps from mass to chromium", "How is the mass of each customs line turned into chromium? Each step, its factor, its source and its class of evidence.",
                     ["Step", "Factor", "Source", "Class"], conv, numeric_from=99))
    rows = []
    for r in hcr["rows"]:
        if r["origin"] in UNNAMED and r["origin"] != "Other origins":
            continue
        if r["kg"] < 1_000_000 and r["origin"] != "Other origins":
            continue
        rows.append([escape(r["origin"]), t(r["kg"]), f"{r['eur'] / r['kg']:.2f}", (pct(r["content"]) if r["measured"] else f"{pct(r['content'])} (middle of the measured range)"),
                     f"{pct(r['band'][0])} to {pct(r['band'][1])}", f"{r['kg'] / 1e6 * r['content']:,.1f}", f"{r['eur'] / r['kg'] / r['content']:.2f}"])
    rows.append(["<strong>All origins</strong>", f"<strong>{t(hc['kg'])}</strong>", f"{hc['eur_per_kg']:.2f}", "", "",
                 f"<strong>{hcr['central_t'] / 1000:,.0f}</strong> ({hcr['low_t'] / 1000:,.0f} to {hcr['high_t'] / 1000:,.0f})", ""])
    out.append(table("Chromium in high-carbon ferrochromium imports by origin, 2025",
                     f"How much chromium did the EU's high-carbon ferrochromium imports hold in {YEAR}, origin by origin? Net mass (Eurostat), unit value, chromium content measured in US imports from the same origin, the industry association's band for that kind of alloy, chromium at the measured content (thousand tonnes, Modelled), and euros per kilogram of chromium at that content. Origins under 1,000 tonnes are in the total only.",
                     ["Origin", "Imports, t", "EUR/kg of alloy", "Cr content in US imports", "Band", "Chromium, kt (Modelled)", "EUR/kg of chromium"], rows))
    out.append(f'<p><strong>Grade-mix scenarios.</strong> The central figure applies each origin\'s US-measured content; it is {hcr["central_t"] / 1000:,.0f} thousand tonnes, the figure the atlas\'s steel alloys study gives. Setting every origin at the low edge of its band gives {hcr["low_t"] / 1000:,.0f} thousand tonnes and at the high edge {hcr["high_t"] / 1000:,.0f}. Two outer scenarios bound the line itself: if all {t(hc["kg"])} tonnes were charge chrome, {hcr["all_charge_chrome_t"][0] / 1000:,.0f} to {hcr["all_charge_chrome_t"][1] / 1000:,.0f} thousand tonnes; if all were high-carbon ferrochromium proper, {hcr["all_high_carbon_t"][0] / 1000:,.0f} to {hcr["all_high_carbon_t"][1] / 1000:,.0f}. The US sample is small beside the EU flows and the grade an origin ships to the United States need not be the grade it ships to Europe. Unit values are a grade signal: per kilogram of alloy South African material was the cheapest of the large origins, per kilogram of chromium at the measured content it was close to the others.</p>')
    sc = ei["scrreen3_hc_2024"]
    sc_alloy = sc["chromium_kt"] / sc["factor"]
    out.append(f'<p>The same method gives {R["hc_cr_2024_t"] / 1000:,.0f} thousand tonnes of chromium for 2024, in {t(R["hc_kg_2024"])} tonnes of alloy. SCRREEN\'s 2025 factsheet gives {sc["chromium_kt"]:,.0f} thousand tonnes for that year with one factor of {pct(sc["factor"])}, which implies about {sc_alloy:,.0f} thousand tonnes of alloy; at {pct(sc["factor"])} the tonnage read here would hold {R["hc_kg_2024"] / 1e6 * sc["factor"]:,.0f} thousand. Most of the difference is therefore in the tonnage of alloy, not in the factor. The factsheet does not say which Comext update it read, and the records read here do not show why the two tonnages differ.</p>')
    out.append(f'<figure class="plot"><div class="plot-wrap">{chart_routes(R)}</div><figcaption>How much chromium entered the EU in {YEAR}, and by which route? Chromium content of imports from outside the EU, thousand tonnes, by route: the materials themselves (teal) and the stainless goods that carry it (amber). Modelled from Eurostat tonnages with the factors above; a mark shows the central figure where one is stated.</figcaption></figure>')
    out.append(f'<p>On these factors the materials themselves held {mt["low_t"] / 1000:,.0f} to {mt["high_t"] / 1000:,.0f} thousand tonnes of chromium in {YEAR}, about {mt["central_t"] / 1000:,.0f} on the central figures, {pct(m["fecr_hc"]["central_t"] / mt["central_t"])} of it in high-carbon ferrochromium. Ore, at {t(ore["kg"])} tonnes, held {m["ore"]["low_t"] / 1000:,.0f} to {m["ore"]["high_t"] / 1000:,.0f} thousand tonnes. The sulphate line ({t(L["sulphates"][YEAR]["kg"])} tonnes) is left out: it mixes three metals and no split was found.</p>')

    # inside goods -------------------------------------------------------------------------------------------------
    out.append("<h2>Chromium inside imported goods</h2>")
    gi = G["steel_import"]["by_class"]
    rows = []
    labels = {"nickel 2.5% or more": "Stainless steel, lines with 2.5% nickel or more", "nickel under 2.5%": "Stainless steel, lines under 2.5% nickel",
              "no nickel split": "Stainless steel, lines with no nickel split"}
    sct = G["steel_import"]["scenario_class_t"]

    def scen_cell(d):
        lo_, hi_ = min(d.values()), max(d.values())
        if hi_ - lo_ < 500:
            return f"{d['B'] / 1000:,.0f} in every scenario"
        return f"{d['B'] / 1000:,.0f} ({lo_ / 1000:,.0f} to {hi_ / 1000:,.0f})"
    labels["nickel 2.5% or more"] = "Stainless steel, lines with 2.5% nickel or more (with the wire of 28% to 31% nickel)"
    labels["no nickel split"] = "Stainless steel, lines with no nickel criterion"
    for cls in ("nickel 2.5% or more", "nickel under 2.5%", "no nickel split"):
        x = gi[cls]
        rows.append([labels[cls], t(x["kg"]), scen_cell(sct[cls])])
    rows.append(["Stainless steel, all lines of headings 7218 to 7223", t(G["steel_import"]["kg"]), scen_cell(G["steel_import"]["scenarios_t"])])
    for key, label in (("articles_import", "Articles whose line reads “of stainless steel” (tubes, fittings, fasteners, household and kitchen ware)"),
                       ("scrap_import", "Stainless steel waste and scrap")):
        x = G[key]
        rows.append([label, t(x["kg"]), f"{x['low_t'] / 1000:,.0f} to {x['high_t'] / 1000:,.0f}"])
    tot_lo = G["steel_import"]["low_t"] + G["articles_import"]["low_t"] + G["scrap_import"]["low_t"]
    tot_hi = G["steel_import"]["high_t"] + G["articles_import"]["high_t"] + G["scrap_import"]["high_t"]
    rows.append(["<strong>Total imports</strong>", t(G["steel_import"]["kg"] + G["articles_import"]["kg"] + G["scrap_import"]["kg"]), f"<strong>{tot_lo / 1000:,.0f} to {tot_hi / 1000:,.0f}</strong> (steel at the lowest and highest scenario)"])
    xlo = G["steel_export"]["low_t"] + G["articles_export"]["low_t"] + G["scrap_export"]["low_t"]
    xhi = G["steel_export"]["high_t"] + G["articles_export"]["high_t"] + G["scrap_export"]["high_t"]
    rows.append(["Exports of the same goods", t(G["steel_export"]["kg"] + G["articles_export"]["kg"] + G["scrap_export"]["kg"]), f"{xlo / 1000:,.0f} to {xhi / 1000:,.0f} (grade bands)"])
    out.append(table("Chromium inside imported stainless goods, 2025", f"How much chromium entered the EU inside stainless steel and stainless goods in {YEAR}? Imports from outside the EU in tonnes of goods (net mass, Eurostat) and chromium in thousand tonnes (Modelled). Stainless steel is on the four grade-mix scenarios of the atlas's nickel study: scenario B, the producers' series records, with the range across scenarios A to D in brackets. Articles, scrap and exports are on the grade bands of the conversion table, low to high.",
                     ["Good", "Imports, t", "Chromium, kt (Modelled)"], rows))
    sf = G["single_factor_t"]
    sts = G["steel_import"]["scenarios_t"]
    oat = G["steel_import"]["cr_oat_t"]
    out.append(f'<p>Imported stainless steel came mainly from {", ".join(f"{escape(o)} ({pct(s)})" for o, s in G["steel_origins"][:4])}, by mass. The scenarios for its chromium are those of the atlas\'s <a href="../nickel-chain/nickel-chain#misses">nickel study</a>, which sets the share of 300-series, 200-series and duplex in each origin\'s lines at 2.5% nickel or more: A, all 300-series; B, the producers\' series records; C, a grade signal read from the customs values; D, rich in 200-series and duplex. They give {sts["D"] / 1000:,.0f}, {sts["C"] / 1000:,.0f}, {sts["B"] / 1000:,.0f} and {sts["A"] / 1000:,.0f} thousand tonnes under D, C, B and A, about {pct(sts["B"] / G["steel_import"]["kg"] * 1000, 1)} of the steel\'s weight under B, of the same order as the chromium in the imported ferrochromium. The grade mix moves the figure little, because the families differ less in chromium than in nickel; moving one content at a time under B, the chromium of the lines under 2.5% nickel, between Type 409 and Type 439, moves it by {(oat["lt"][1] - oat["lt"][0]) / 1000:,.0f} thousand tonnes and the chromium of the 300-series by {(oat["300"][1] - oat["300"][0]) / 1000:,.0f} thousand. The steel alloys study applies one factor to all lines and gives {sf[0] / 1000:,.0f} thousand tonnes at the 10.5% minimum of the definition, {sf[1] / 1000:,.0f} at 16% and {sf[2] / 1000:,.0f} at 18%; {pct(gi["nickel 2.5% or more"]["kg"] / G["steel_import"]["kg"])} of the tonnage is in lines of 2.5% nickel or more, where the scenarios put no grade under 16% chromium, which is why the scenarios lie above the study\'s minimum case. Heat-resisting grades, with up to 26% chromium, are not in the scenarios. The articles are counted at their full net mass, which assumes they are wholly of stainless steel. On the grade bands of the conversion table, the EU\'s exports of the same goods would hold an estimated {xlo / 1000:,.0f} to {xhi / 1000:,.0f} thousand tonnes of chromium (Modelled).</p>')
    check(sts["D"] <= sts["C"] + 1000 and min(sts.values()) > sf[1] and max(sts.values()) < sf[2],
          "the nickel study's chromium scenarios no longer lie between the steel alloys study's 16% and 18% cases")
    nf = R["nofactor"]
    def nfkg(*codes):
        return sum(nf.get((c, "import"), [0, 0])[0] for c in codes)
    nfl = [("Other alloy steel, headings 7224 to 7229", nfkg("7224", "7225", "7226", "7227", "7228", "7229"), "datasheets give single grades (bearing steel 100Cr6 1.35% to 1.60% chromium, 42CrMo4 0.9% to 1.2%, tool steel D2 about 11%); none gives the mix in trade"),
           ("Nickel alloys, unwrought, bars, wire, plates and tubes", nfkg("750220", "750512", "750522", "750620", "750712"), "producers' datasheets range from 14% to 31% chromium by alloy; the traded mix is not known, and some nickel alloys hold no chromium"),
           ("Refractory bricks with magnesium, calcium or chromium", nfkg("690210"), "the line also holds chrome-free magnesia bricks; one EU reference document implies 11% to 13% chromium in magnesia-chrome brick and the industry association states over 33%"),
           ("Articles of magnesite, dolomite or chromite", nfkg("681591"), "no factor found"),
           ("Hides and skins in the wet state (including chrome-tanned wet blue)", nfkg("410411", "410419"), "the EU reference document on tanning gives chromium in dry leather residues (1% to 4% of dry matter), not in traded wet hides"),
           ("Turbojets and gas turbines", nfkg("8411"), "no chromium content per unit or per tonne found")]
    out.append(table("Goods carrying chromium with no sourced factor", f"Which goods bring chromium in that cannot be converted? EU-27 imports from outside the EU in {YEAR}, tonnes of goods (Eurostat), and what was found.",
                     ["Good", "Imports, t", "What was found"], [[escape(n), t(kg), escape(w)] for n, kg, w in nfl], numeric_from=1))
    out.append('<p>Alloy steel is the largest of these flows by mass, and the 2020 material-flow study puts alloy steel at 23% of the EU\'s first use of chromium; at the low single-digit chromium of common engineering grades its imports could carry tens of thousands of tonnes, but no source gives the average. Vehicles and machinery carry chromium in their stainless and alloy-steel parts; no published figure per car or per tonne of machinery was found.</p>')

    # plants -------------------------------------------------------------------------------------------------------
    out.append("<h2>Europe's own plants</h2>")
    n_gem = sum(1 for p in R["plants"] if p["output_t"].strip().isdigit() and p["output_basis"].startswith("GEM"))
    check(n_gem == 2, "the number of plant outputs taken from the Global Energy Monitor compilation has changed")
    out.append(f'<p>The register lists the plants found, with nameplate capacity and output kept in separate columns. Output is the operator\'s figure, an official one or, for {n_gem} melt shops, the compilation of Global Energy Monitor, and the class column says which; where none was found the cell says so. Stage 3 lists melt shops that make stainless steel; their capacity figures are dated and some include other special steels. EU melt-shop output of stainless steel was {st["melt_kt"]["2025"]:,} thousand tonnes in 2025 and {st["melt_kt"]["2024"]:,} in 2024 on the industry association\'s figures. {a(src, "worldstainless_2025", "worldstainless, 27 February 2026")}.</p>')
    stage_name = {"1": "Chromite mine", "2": "Ferrochromium", "3": "Stainless melt shop", "4": "Chromium metal", "5": "Chromium chemicals"}
    rows = []
    for p in R["plants"]:
        if p["operator"].startswith("all producers") or "not stated as stainless" in p["status"]:
            continue
        cap = f"{int(p['capacity_t']):,}" if p["capacity_t"].strip().isdigit() else "not published"
        if "shared" in p["capacity_basis"] and cap != "not published":
            cap += " (shared with other plants)"
        outp = f"{int(p['output_t']):,} ({p['output_year']})" if p["output_t"].strip().isdigit() else "not published"
        rows.append([f"{escape(p['operator'])}, {escape(p['place'])} ({escape(p['country'])}{'' if p['region'] == 'EU' else ', outside the EU'})",
                     stage_name.get(p["stage"][:1], escape(p["stage"])), escape(p["status"]), cap, outp, escape(p["class"])])
    out.append(table("Plant register", "Which plants in Europe mine chromite, smelt ferrochromium, melt stainless steel or make chromium metal and chemicals, and what do they produce? Capacity and output in tonnes a year of the plant's product (ore, alloy, steel, metal or chemicals), with the class of evidence. Neighbouring countries outside the EU are marked.",
                     ["Operator and place", "Stage", "Status", "Capacity, t", "Output, t (year)", "Class"], rows, numeric_from=3))
    pr = R["prodcom"]
    out.append(f'<p>Finland\'s Kemi mine is the only chromite mine operating in the EU. USGS puts its output at {kemi["usgs_ore_t"]["2024"]:,} tonnes of chromite ore in 2024 against {kemi["usgs_ore_t"]["2019"]:,} in 2019, and the Finnish mining authority recorded {kemi["tukes_2025"]["ore_t"]:,} tonnes of ore hoisted in 2025; the two series may not be on the same basis. Outokumpu states: “{escape(kemi["quote_feed"])}”, and that ferrochromium output was “{escape(ok["quote_output"])}”. In 2025 {pct(ok["ferrochrome_sales_meur_2025"]["internal"] / ok["ferrochrome_sales_meur_2025"]["total"])} of its ferrochrome segment\'s sales by value went to the group\'s own units (a division of its segment figures), and the company describes “{escape(ok["quote_reposition"])}”. {a(src, "usgs_finland_2024", "USGS, Finland, 2024")}. {a(src, "tukes_2025", "Tukes, mining statistics 2025")}. {a(src, "outokumpu_ar2025", "Outokumpu, Annual Report 2025")}.</p>')
    out.append(f'<p><strong>PRODCOM.</strong> Eurostat\'s sold production of ferrochromium in the EU was {t(pr["eu_2025"])} tonnes in {YEAR}, with Finland at {t(pr["fi"][YEAR])} tonnes and the Swedish and German figures confidential. Finland\'s entry for 2024 reads {pr["fi"]["2024"]:,} kilograms, a thousandth of the neighbouring years ({t(pr["fi"]["2023"])} tonnes in 2023), and is not used. Sold production of unwrought chromium was {t(pr["cr_unwrought_eu"][YEAR])} tonnes in {YEAR} on a rounded EU estimate, with France confidential. Eurostat publishes no figure for crude stainless steel under its two PRODCOM codes. Eurostat PRODCOM, DS-059358 and DS-059367.</p>')
    out.append(f'<p><strong>Scrap in the melt.</strong> By mass, most of what European melt shops charge is scrap. A university model published by the steel association has {em["stainless_scrap_kt"]:,} thousand tonnes of stainless scrap, new and old, entering EU melt shops in 2023 for {em["melt_kt"]:,} thousand tonnes of output, a ratio of {pct(em["stainless_scrap_kt"] / em["melt_kt"])} by mass (read from the model\'s charts). Outokumpu reports recycled content of {pct(ok["recycled_content"], 1)} for 2025, Aperam a scrap ratio of {pct(ei["scrap_ratios"]["aperam_europe"][0])} to {pct(ei["scrap_ratios"]["aperam_europe"][1])} for its European stainless on two bases, and Acerinox about {pct(ei["scrap_ratios"]["acerinox"])}. These are tonnage ratios; no producer publishes the share of its chromium units that comes from scrap, nor how much ferrochromium its melt shops consume. {a(src, "eurofer_model")}. {a(src, "aperam_csr2025", "Aperam, sustainability report 2025")}. {a(src, "acerinox_2025", "Acerinox, informe de gestión 2025")}.</p>')

    # sourcing links -----------------------------------------------------------------------------------------------
    out.append("<h2>Documented sourcing links</h2>")
    lk = R["links"]
    rows = []
    order = {"chromite ore": 0, "ferrochromium": 1, "chromium metal": 2, "chromium chemicals": 3, "stainless steel": 4}
    for x in sorted(links["links"], key=lambda x: (order[x["stage"]], not x["europe"])):
        s = lsrc[x["source"]]
        rows.append([escape(x["stage"]), escape(x["buyer"]), escape(x["seller"]) + f" ({escape(x['seller_country'])})", escape(x["relation"]), escape(x["period"]),
                     escape(x["share"]), f'<a href="{escape(s["url"], quote=True)}">{escape(x["class"])}</a>', "yes" if x["europe"] else "no"])
    out.append(table("Documented sourcing links", f"Who is documented as supplying, owning or controlling whom? {lk['all']} statements from company reports, announced contracts and EU trade-remedy findings, by stage. Each link names its source; quotations and locators are in the sourcing links file.",
                     ["Stage", "Buyer or plant", "Seller, origin or owner", "Relation", "Period", "Volume or share as stated", "Class (source)", "Plant in Europe"], rows, numeric_from=99))
    out.append(f'<p>The most specific links are the integrated ones, as the companies describe them in their reports: Outokumpu\'s Kemi mine supplies its Tornio smelter, which supplies its melt shops; Afarak\'s Turkish mining company supplies its German low-carbon smelter; and a Kazakh company of the group that owns Vargön in Sweden describes itself as Vargön\'s ore supplier. The same group\'s Albanian unit reports {61702:,} tonnes of ore exported to Sweden in 2025 without naming the buyer. The weakest are the large melt shops outside Finland: Aperam writes that its purchase commitments “consist of the major agreements for procuring nickel and chromium” and names no supplier, and Acerinox names ferrochromium among its key raw materials without a supplier. No link with a Chinese seller of chromium products to an EU plant was found; the two Chinese ownership links concern plants outside the EU.</p>')
    check(any(x["share"].startswith("61,702") or "61,702" in x["share"] for x in links["links"]), "the Albanian ore tonnage to Sweden has changed")

    # trade cases -------------------------------------------------------------------------------------------------
    out.append("<h2>What the EU's trade-remedy cases found</h2>")
    c508, c1483, c854, c825, c1267, c2351 = (cases[k] for k in ("32020R0508", "32021R1483", "32021R0854", "32023R0825", "32024R1267", "32025R2351"))
    cons = c1483["union_consumption_tonnes"]
    prodn = c1483["union_industry"]
    rows = [
        ["Hot-rolled stainless flat products, July 2018 to June 2019", f"{c508['union_consumption_tonnes']['overall']['IP']:,}", f"{c508['union_consumption_tonnes']['free market']['IP']:,} on the free market", "China 18.3%, Indonesia 9.1%, Taiwan 3.0% of free-market consumption", "Regulation (EU) 2020/508, recitals 257 to 272"],
        ["Cold-rolled stainless flat products, July 2019 to June 2020", f"{cons['RIP']:,}", f"Union production {prodn['production_tonnes']['RIP']:,}; capacity {prodn['capacity_tonnes']['RIP']:,}", "Taiwan 5.0%, South Korea 5.1%, India 3.4%, Indonesia 2.8%, China 0.4%", "Regulation (EU) 2021/1483, recitals 173 to 205"],
        ["Cold-rolled stainless flat products, same period, other case", f"{c854['union_consumption_tonnes']['IP']:,}", "", "India 3.4%, Indonesia 2.8%", "Regulation (EU) 2021/854, recital 91"],
    ]
    out.append(table("EU trade-remedy findings on stainless steel", "What did the Commission find about the EU's market for stainless steel in its trade cases? Union consumption in tonnes of steel, Union production or free-market consumption, and import shares, as printed.",
                     ["Case and period", "Union consumption, t", "Other figures, t", "Import shares", "Source"], rows, numeric_from=1))
    out.append('<p>The two cold-rolled cases count the same period slightly differently, because one counts goods imported for processing and the other does not. A 2024 circumvention case prints Union consumption “estimated at 400 000 tonnes”, an order of magnitude below the earlier cases, on the applicant\'s estimate; it is shown as printed and not used. The regulator described the EU route in 2021: “In the Union, SSCR is mainly manufactured by integrated producers transforming stainless steel scrap and alloying elements in SSCR after melting, hot rolling and cold rolling.” It found cost increases “driven by important raw material price increases, such as nickel and ferrochromium”, and in the 2020 case treated China\'s export tax and licensing on ferrochromium as a distortion. The 2025 EU safeguard on ferro-alloys covers silicon- and manganese-based alloys only; ferrochromium is outside it. Regulations (EU) 2021/1483 recital 30, 2021/854 recital 123, 2020/508 recital 347, 2024/1267 recital 78, 2025/2351 recital 14, read through publications.europa.eu.</p>')

    # episode -----------------------------------------------------------------------------------------------------
    out.append("<h2>The 2025 South African suspension in Europe's import record</h2>")
    sah = R["sa_hc"]
    out.append(f'<p>In the second quarter of 2025 the Glencore-Merafe venture suspended all of its operating smelters in South Africa, and the industry association\'s regional figures have South African and Zimbabwean output down 48% for the year (see the world record below). The EU\'s monthly record moved the other way. Imports of South African high-carbon ferrochromium rose from {t(sah["2024"])} tonnes in 2024 to {t(sah["2025"])} in {YEAR}, by {pct(sah["change"])}; the Netherlands declared {t(sah["members_2025"][0][1])} tonnes of them in {YEAR} against {t(sah["members_2024"][2][1])} in 2024. South Africa\'s share of the line stayed between 50% and 60% in every quarter of 2024 and 2025.</p>')
    rows = []
    for x in R["quarters"]:
        rows.append([x["q"], t(x["kg"]), pct(x["sa"] / x["kg"]), pct(x["zw"] / x["kg"]), pct(x["kz"] / x["kg"]), pct(x["tr"] / x["kg"]), f"{x['sa_eur'] / x['sa']:.2f}" if x["sa"] else ""])
    out.append(table("EU imports of high-carbon ferrochromium by quarter", f"Did EU imports of high-carbon ferrochromium fall when South African smelting was suspended? EU-27 imports from outside the EU by quarter, tonnes, shares of four origins by mass, and the unit value of South African alloy in euros per kilogram. Eurostat Comext (update of {upd_fc}), to {date_text(R['meta']['last_month_ferrochromium'])}.",
                     ["Quarter", "Imports, t", "South Africa", "Zimbabwe", "Kazakhstan", "Türkiye", "South Africa, EUR/kg"], rows))
    q = {x["q"]: x for x in R["quarters"]}
    mo = R["months"]
    cb = ei["cbam"]
    out.append(f'<p>The fourth quarter of 2025 was the largest in the series, {t(q["2025 Q4"]["kg"])} tonnes, with {t(mo["2025-12"][0])} tonnes in December alone. The two smallest came after it: the first quarter of 2026, {t(q["2026 Q1"]["kg"])} tonnes, when South Africa\'s share fell to {pct(q["2026 Q1"]["sa"] / q["2026 Q1"]["kg"])} and Türkiye\'s rose to {pct(q["2026 Q1"]["tr"] / q["2026 Q1"]["kg"])}, and the third quarter of 2026, {t(q["2026 Q3"]["kg"])} tonnes. The EU\'s carbon border adjustment mechanism covers chapter 72 with listed exceptions, “{escape(cb["annex_quote"])}” and others, so both ferrochromium headings are within it; its provisions on authorised declarants and their obligations “shall apply from 1 January 2026”. The record does not show whether the timing is connected. The unit value of South African alloy was {q["2024 Q1"]["sa_eur"] / q["2024 Q1"]["sa"]:.2f} euros a kilogram in the first quarter of 2024 and {q["2025 Q4"]["sa_eur"] / q["2025 Q4"]["sa"]:.2f} in the last quarter of 2025. {a(src, "cbam", "Regulation (EU) 2023/956, Annex I and Article 36")}.</p>')
    check({x["q"] for x in sorted(R["quarters"], key=lambda x: x["kg"])[:2]} == {"2026 Q1", "2026 Q3"}, "the first and third quarters of 2026 are no longer the two smallest in the series")
    check(0.5 <= min(x["sa"] / x["kg"] for x in R["quarters"] if x["q"] < "2026") and max(x["sa"] / x["kg"] for x in R["quarters"] if x["q"] < "2026") <= 0.6,
          "South Africa's quarterly share in 2024 and 2025 has left 50% to 60%")
    check(sah["members_2024"][2][0] == "Netherlands" and sah["members_2025"][0][0] == "Netherlands", "the Netherlands' place among importers of South African alloy has changed")

    # customs lines -----------------------------------------------------------------------------------------------
    out.append("<h2>What the customs lines hold</h2>")
    rows = []
    for x in cl["lines"]:
        rows.append([escape(x["product"]), escape(x["hs6"]), "<br>".join(escape(c) for c in x["cn8"]), escape(x["taric10"]), "<br>".join(escape(c) for c in x["us_hts10"]),
                     "<br>".join(escape(c) for c in x["japan9"]), "<br>".join(escape(c) for c in x["china10"]), escape(x["mixes"])])
    cs = cl["sources"]
    out.append(table("Customs lines from HS6 to national lines", "What does each customs line hold, and does any schedule split it further? The world code (HS6), the EU's eight-digit lines with their legal text, the EU's ten-digit TARIC codes, the US, Japanese and Chinese national lines, and what the finest line still mixes.",
                     ["Product", "HS6", "EU CN8", "EU TARIC10", "US HTS10", "Japan (9 digits)", "China (10 digits)", "What still mixes"], rows, numeric_from=99))
    out.append(f'<p>No schedule read splits high-carbon ferrochromium by chromium content. The EU\'s TARIC marks super-refined low-carbon alloy of more than 30% but not more than 90% chromium at ten digits, a split the published statistics do not carry. The US records the chromium content of ferrochromium imports as a second quantity, which is why the US measurements are the only grade record by origin. Stainless steel lines are split by form and, for {pct((G["steel_import"]["by_class"]["nickel 2.5% or more"]["kg"] + G["steel_import"]["by_class"]["nickel under 2.5%"]["kg"]) / G["steel_import"]["kg"])} of the {YEAR} import tonnage, at 2.5% nickel, which is what the grade-mix scenarios above rest on. Sources: {a(cs, "cn")}; {a(cs, "taric")}; {a(cs, "us")}; {a(cs, "japan")}; {a(cs, "china")}.</p>')

    # EU reference sources ----------------------------------------------------------------------------------------
    out.append("<h2>What the EU's reference sources say</h2>")
    page_val = {
        "status": "not used as a premise",
        "import_reliance_fecr": f"{pct(fb['net_import_share'])} by mass of alloy in {YEAR} (net imports over sold production plus net imports)",
        "import_reliance_ore": f"ore imports {t(ore['kg'])} t of ore in {YEAR} against Kemi's {kemi['tukes_2025']['ore_t']:,} t of ore hoisted",
        "sourcing_fecr": f"imports only: South Africa {pct(R['fecr']['sa_share'])} by mass in {YEAR}",
        "sourcing_ore": f"imports only: {share_list(ore['top'][:2], ore['kg'])} by mass in {YEAR}",
        "imports_cr": f"high-carbon ferrochromium {R['hc_cr_2024_t'] / 1000:,.0f} kt of chromium in 2024 and {hcr['central_t'] / 1000:,.0f} kt in {YEAR}, by origin",
        "fecr_output": f"PRODCOM sold production {t(fb['production_kg'])} t in {YEAR}; Tornio {ok['ferrochrome_t']['2025']:,} t (company)",
        "eol_rir": "the 30% of the 2020 study is used in the answer",
        "end_uses": "not computed here",
        "chemicals": "no sodium dichromate or chromic acid plant found in the EU; downstream chemicals in Germany and Italy in the register",
        "substitution": "as the sources",
    }
    rows = [[escape(r["figure"]), escape(page_val[r["key"]]), escape(r["scrreen"]), escape(r["commission"]), escape(r["rmis"]), escape(r["scope"])] for r in ref["rows"]]
    out.append(table("Cross-check against SCRREEN, the Commission's studies and RMIS", "Do this page's figures agree with the EU's reference sources for chromium? Each comparable figure on this page beside SCRREEN's factsheets, the Commission's criticality and material-flow studies, and the Joint Research Centre's information system, with what the scope differences are.",
                     ["Figure", "This page", "SCRREEN", "Commission studies", "RMIS", "Why they differ"], rows, numeric_from=99))
    rs = ref["sources"]
    out.append(f'<p>Where the sources and this page measure the same thing they agree in order of size. The differences are of scope. The reference sources count EU sourcing with Finnish output included and in chromium content, so Finland leads; this page\'s import shares leave domestic output out, so South Africa leads. Import reliance for ferrochromium is 39% in SCRREEN\'s 2025 factsheet for 2020 to 2024 and 42% in the 2023 criticality study for 2016 to 2020, against {pct(fb["net_import_share"])} by mass of alloy for {YEAR} here. The recycling input rate that the 2023 study and the atlas\'s steel alloys study give, 21%, comes from data for 2013; the Commission\'s update for 2020 gives 30%. SCRREEN lists chromium-chemicals capacity in Poland, Italy, Germany and Spain, which this page\'s register does not hold for sodium dichromate; the 2020 material-flow study writes that “the EU industry entirely relies on imports of chromium chemicals (26 kt in chromium content)”. What the reference sources hold that this page did not have: the EU\'s stocks of chromium in use, about 23.7 million tonnes in 2020, and the end-of-life collection rate, 83%. Sources: {a(rs, "scrreen3")}; {a(rs, "scrreen2")}; {a(rs, "crm2023")}; {a(rs, "crm2020fs")}; {a(rs, "msa2024")}; {a(rs, "msa2015")}; {a(rs, "rmis")}; {a(rs, "crma")}.</p>')
    out.append('<h2>The world record</h2>')
    out.append('<p>The rest of this note sets out the world chain as it was reviewed on 28 November 2026, with its corrections: who holds each stage, South African exports, ferrochromium output, where six large markets buy, the South African electricity record, export restrictions, stainless steel, the small chains and recycling. Its trade tables use the reconciled world record to 2024, which for the EU differs from Eurostat\'s, as set out above.</p>')


annual_cache = None


def run():
    global annual_cache
    annual_cache = annual()
    R, ei, ev = evaluate()
    v, R = render(R, ei, ev)
    return v, R


if __name__ == "__main__":
    v, R = run()
    print("Europe: ferrochromium imports %s t, chromium %0.f kt (Modelled); %d links" % (t(R["fecr"]["kg"]), R["hc_cr"]["central_t"] / 1000, R["links"]["all"]))
