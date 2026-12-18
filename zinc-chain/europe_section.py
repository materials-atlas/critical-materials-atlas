"""European sections of the zinc note: EU imports and exports by stage, the zinc inside the concentrate, the EU's
smelters and mines, the record of 2021 to 2026, zinc inside imported goods, the finest customs split, the three
layers and the cross-check with the EU reference sources.

Imported by record_zinc.py; reads only files in data/ (written by pull_eu_zinc.py, or transcribed by hand:
europe_inputs.json, sourcing_links.json, customs_lines.json). No network access. Running this file alone does
nothing.
"""
from __future__ import annotations

from collections import defaultdict
import csv
from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
FRAGMENT = HERE / "europe.html.in"
YEAR, BASE, PART = "2025", "2019", "2026"
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
NUM = ' class="n"'
NAMES = {"AE": "United Arab Emirates", "AR": "Argentina", "AT": "Austria", "AU": "Australia", "BA": "Bosnia and Herzegovina",
         "BD": "Bangladesh", "BE": "Belgium", "BF": "Burkina Faso", "BG": "Bulgaria", "BO": "Bolivia", "BR": "Brazil",
         "BY": "Belarus", "CA": "Canada", "CH": "Switzerland", "CL": "Chile", "CN": "China", "CY": "Cyprus", "CZ": "Czechia",
         "DE": "Germany", "DK": "Denmark", "EE": "Estonia", "EG": "Egypt", "ES": "Spain", "FI": "Finland", "FR": "France",
         "GB": "United Kingdom", "GR": "Greece", "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IL": "Israel",
         "IN": "India", "IR": "Iran", "IT": "Italy", "JP": "Japan", "KR": "South Korea", "KZ": "Kazakhstan", "LT": "Lithuania",
         "LU": "Luxembourg", "LV": "Latvia", "MA": "Morocco", "MK": "North Macedonia", "MT": "Malta", "MX": "Mexico",
         "MY": "Malaysia", "NA": "Namibia", "NL": "Netherlands", "NO": "Norway", "OM": "Oman", "PE": "Peru", "PL": "Poland",
         "PT": "Portugal", "QV": "unspecified countries", "QZ": "countries not specified (commercial reasons)",
         "RO": "Romania", "RU": "Russia", "SA": "Saudi Arabia", "SE": "Sweden", "SG": "Singapore", "SI": "Slovenia",
         "SK": "Slovakia", "TH": "Thailand", "TN": "Tunisia", "TR": "Turkey", "TW": "Taiwan", "TZ": "Tanzania",
         "UA": "Ukraine", "US": "United States", "VN": "Viet Nam", "ZA": "South Africa", "other": "other origins"}
GROUPS = [  # (group, label, CN lines)
    ("concentrate", "Zinc ores and concentrates", "2608 00 00"),
    ("metal", "Unwrought zinc, not alloyed", "7901 11 00, 7901 12 10/30/90"),
    ("alloys", "Unwrought zinc alloys", "7901 20 00"),
    ("zinc_ash_residues", "Slag, ash and residues containing mainly zinc", "2620 19 00"),
    ("hard_zinc_spelter", "Hard zinc spelter", "2620 11 00"),
    ("oxide", "Zinc oxide and peroxide", "2817 00 00"),
    ("scrap", "Zinc waste and scrap", "7902 00 00"),
    ("dust", "Zinc dust", "7903 10 00"),
    ("articles", "Other articles of zinc", "7907 00 00"),
]
HOT_DIP = {"72104900": "Flat, 600 mm or wider, non-alloy, hot-dip zinc (not corrugated)", "72104100": "Same, corrugated",
           "72123000": "Flat, under 600 mm, non-alloy, otherwise coated with zinc",
           "72259200": "Flat, 600 mm or wider, alloy steel, otherwise coated with zinc",
           "72269930": "Flat, under 600 mm, alloy steel, otherwise coated with zinc"}
NO_FACTOR = [  # goods that carry zinc and for which no sourced factor was found
    (["72103000", "72122000", "72259100", "72269910"], "Steel flat products electrolytically coated with zinc",
     "coating masses of electrolytic grades not opened"),
    (["72106100"], "Steel flat products coated with aluminium-zinc alloys", "alloy composition of the coating not opened"),
    (["72172010", "72172030", "72172050", "72172090"], "Zinc-coated steel wire", "wire coating classes not opened"),
    (["73063041", "73063072"], "Zinc-coated welded steel tubes", "tube coating masses not opened"),
    (["74032100", "74072110", "74072190", "74082100", "74092100", "74092900", "74112110", "74112190"],
     "Brass (copper-zinc alloys), unwrought and wrought", "zinc content of brass grades: source refused (HTTP 401)"),
    (["40111000", "40112010", "40112090"], "New tyres for cars, buses and lorries",
     "open source lumps zinc oxide with sulphur and accelerators (8.7% of car tyre mass, 7.2% of truck tyre mass)"),
    (["850610", "850660"], "Alkaline manganese and zinc-air primary cells", "whole-cell zinc share not found in open sources"),
    (["8703", "870380"], "Passenger cars (all drives)", "zinc per car not found in open sources"),
]


def rows(name):
    with open(DATA / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def nm(code):
    return NAMES.get(code, code)


def nmp(code):
    """A country name inside a sentence."""
    return {"US": "the United States", "NL": "the Netherlands"}.get(code, nm(code))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pcts(x):
    """A share as printed: one decimal under 10%, 'under 0.1%' when positive and tiny, '0%' when nil."""
    if x == 0:
        return "0%"
    if x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if x < 0.1 else pct(x)


def kt(kg, places=0):
    return f"{kg / 1e6:,.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>' + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table(label, caption, head, body, wide=None):
    style = f' style="min-width:{wide}rem"' if wide else ""
    th = "".join(f'<th scope="col"{NUM if i else ""}>{escape(h)}</th>' for i, h in enumerate(head))
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}">\n<table{style}>\n'
            f"<caption>{caption}</caption>\n<thead><tr>{th}</tr></thead>\n<tbody>\n" + "\n".join(body) + "\n</tbody>\n</table>\n</div>")


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="2" fill="{fill}"><title>{escape(title)}</title></rect>'


class Trade:
    """EU-27 trade with countries outside the EU, by year, group and partner."""

    def __init__(self):
        self.imp, self.imp_eur, self.exp, self.exp_eur = (defaultdict(float) for _ in range(4))
        self.by_origin, self.by_origin_eur = defaultdict(float), defaultdict(float)
        self.months = {}
        for r in rows("eu_imports_annual.csv"):
            k = (r["year"], r["group"])
            self.imp[k] += float(r["kg"])
            self.imp_eur[k] += float(r["eur"])
            self.by_origin[k + (r["origin"],)] += float(r["kg"])
            self.by_origin_eur[k + (r["origin"],)] += float(r["eur"])
            self.months[r["year"]] = int(r["months"])
        self.exp_by = defaultdict(float)
        for r in rows("eu_exports_annual.csv"):
            k = (r["year"], r["group"])
            self.exp[k] += float(r["kg"])
            self.exp_by[k + (r["destination"],)] += float(r["kg"])
            self.exp_eur[k] += float(r["eur"])
        self.importer = defaultdict(float)
        for r in rows("eu_imports_by_importer.csv"):
            self.importer[(r["year"], r["group"], r["importer"])] += float(r["kg"])
        self.intra = defaultdict(float)
        for r in rows("eu_intra_arrivals.csv"):
            self.intra[(r["year"], r["group"], r["importer"], r["dispatched_from"])] += float(r["kg"])
        self.proc = defaultdict(float)
        for r in rows("eu_imports_procedure.csv"):
            self.proc[(r["year"], r["group"], r["procedure"])] += float(r["kg"])
        self.mon_o, self.mon_i = defaultdict(float), defaultdict(float)
        self.mon_eur = defaultdict(float)
        for r in rows("eu_monthly_by_origin.csv"):
            self.mon_o[(r["period"], r["group"], r["origin"])] += float(r["kg"])
            self.mon_eur[(r["period"], r["group"])] += float(r["eur"])
        for r in rows("eu_monthly_by_importer.csv"):
            self.mon_i[(r["period"], r["group"], r["importer"])] += float(r["kg"])
        self.goods = {}
        for r in rows("eu_goods_annual.csv"):
            self.goods[(r["year"], r["line"], r["origin"])] = (float(r["kg"]), float(r["eur"]), float(r["units"]))

    def share(self, year, group, origin):
        t = self.imp[(year, group)]
        return self.by_origin[(year, group, origin)] / t if t else 0.0

    def ranked(self, year, group, n=5):
        t = self.imp[(year, group)]
        items = sorted(((v, o) for (y, g, o), v in self.by_origin.items() if y == year and g == group), reverse=True)
        return [(o, v / t, v) for v, o in items[:n]]

    def importers(self, year, group, n=6):
        t = sum(v for (y, g, i), v in self.importer.items() if y == year and g == group)
        items = sorted(((v, i) for (y, g, i), v in self.importer.items() if y == year and g == group), reverse=True)
        return [(i, v / t) for v, i in items[:n]], t

    def monthly(self, group, importer=None):
        src = self.mon_i if importer else self.mon_o
        out = defaultdict(float)
        for (p, g, x), v in src.items():
            if g == group and (importer is None or x == importer):
                out[p] += v
        return dict(sorted(out.items()))


def usgs_totals(ei):
    """EU-27 smelter output by year from the USGS country tables (sum of every series printed)."""
    u = ei["usgs_smelter"]
    years = u["years"]
    tot = [0] * len(years)
    by_country = {}
    for c, rec in u["rows"].items():
        vals = [sum(s[i] for s in rec["series"].values()) for i in range(len(years))]
        by_country[c] = vals
        tot = [a + b for a, b in zip(tot, vals)]
    m = ei["usgs_mine"]
    mine = [sum(r["values"][i] for r in m["rows"].values()) for i in range(len(m["years"]))]
    return years, by_country, tot, mine


def prodcom(ei):
    out = defaultdict(dict)
    for r in rows("prodcom.csv"):
        if r["measure"] != "sold" or not r["qty"]:
            continue
        try:
            out[(r["code"], r["country"])][r["year"]] = (float(r["qty"]), float(r["eur"]) if r["eur"] else None, r["qty_flag"])
        except ValueError:
            continue
    return out


def coating_share(g_m2, mm, density):
    """Zinc as a share of the mass of coated sheet: coating mass over steel mass plus coating mass, per square metre."""
    m = g_m2 / 1000
    return m / (mm * density / 1000 + m)


def names(link_):
    """A link names a seller, an owner or an origin when the seller is named or the relation is an origin statement.
    A seller recorded as 'none named (...)' with a description is not named."""
    return not link_["seller"].startswith("none named") or link_["relation"] == "origin statement"


def evaluate(ei, world):
    t = Trade()
    c, m = YEAR, PART
    res = {"months_part": t.months[PART], "groups": {}}
    for g, label, lines in GROUPS:
        res["groups"][g] = {
            "label": label, "lines": lines,
            "imp": {y: t.imp[(y, g)] for y in sorted({y for (y, gg) in t.imp if gg == g})},
            "exp": {y: t.exp[(y, g)] for y in sorted({y for (y, gg) in t.exp if gg == g})},
            "eur_kg": t.imp_eur[(c, g)] / t.imp[(c, g)] if t.imp[(c, g)] else None,
            "china": {y: t.share(y, g, "CN") for y in (BASE, "2022", c, m)},
            "top": t.ranked(c, g, 5), "top_part": t.ranked(m, g, 3)}
    G = res["groups"]
    conc, metal = G["concentrate"], G["metal"]

    # who declares the imports
    res["conc_importers"], _ = t.importers(c, "concentrate")
    res["metal_importers"], _ = t.importers(c, "metal")
    res["be_to_nl_fr"] = (t.intra[(c, "concentrate", "NL", "BE")], t.intra[(c, "concentrate", "FR", "BE")])
    res["intra_conc_total"] = sum(v for (y, g, i, p), v in t.intra.items() if y == c and g == "concentrate")
    res["intra_metal_total"] = sum(v for (y, g, i, p), v in t.intra.items() if y == c and g == "metal")
    ip = sum(v for (y, g, p), v in t.proc.items() if y == c and g == "concentrate" and p == "2")
    res["conc_inward_processing"] = ip / t.imp[(c, "concentrate")]

    # unit values by origin (grade signal)
    uv = []
    for o, sh, kg in conc["top"]:
        uv.append((o, sh, kg, t.by_origin_eur[(c, "concentrate", o)] / kg))
    res["conc_uv"] = uv
    res["conc_exp_no"] = t.exp_by[(c, "concentrate", "NO")] / t.exp[(c, "concentrate")]

    # content of the concentrate (Modelled)
    b = ei["boliden"]["grades_2025_pct"]
    lo, hi = min(b.values()) / 100, max(b.values()) / 100
    mid = (lo + hi) / 2
    net = t.imp[(c, "concentrate")] - t.exp[(c, "concentrate")]
    res["content"] = {"grade_low": lo, "grade_high": hi, "grade_mid": mid, "gross_imp": t.imp[(c, "concentrate")],
                      "gross_exp": t.exp[(c, "concentrate")], "net": net,
                      "imp_zn": {k: t.imp[(c, "concentrate")] * gr for k, gr in (("low", lo), ("mid", mid), ("high", hi))},
                      "net_zn": {k: net * gr for k, gr in (("low", lo), ("mid", mid), ("high", hi))}}

    # Europe's own output
    years, by_country, tot, mine = usgs_totals(ei)
    yi = {y: i for i, y in enumerate(years)}
    res["usgs"] = {"years": years, "by_country": by_country, "eu_total": tot, "eu_mine": mine,
                   "norway": ei["usgs_smelter"]["norway"]["series"]["primary"]}
    res["metal_balance"] = {}
    for y in years:
        ys = str(y)
        out_t = tot[yi[y]] * 1000          # kg
        res["metal_balance"][ys] = {"output": out_t, "imp": t.imp[(ys, "metal")], "exp": t.exp[(ys, "metal")],
                                    "apparent": out_t + t.imp[(ys, "metal")] - t.exp[(ys, "metal")]}
    pc = prodcom(ei)
    res["prodcom"] = {k: pc.get(k, {}) for k in [("24431230", "EU27_2020"), ("24431230", "IT"), ("24431230", "FI"),
                                                  ("24431230", "ES"), ("24431230", "PL"), ("24431250", "FI"),
                                                  ("24431250", "EU27_2020")]}

    # the record of 2021 to 2026
    nl = t.monthly("metal", "NL")
    eu_m = t.monthly("metal")
    res["episode"] = {
        "nl_2021_avg": sum(v for p, v in nl.items() if p.startswith("2021")) / 12,
        "nl_sep22": nl["202209"], "nl_oct22": nl["202210"],
        "eu_metal_2021": t.imp[("2021", "metal")], "eu_metal_2022": t.imp[("2022", "metal")],
        "in_2022": t.share("2022", "metal", "IN"), "kz_2022": t.share("2022", "metal", "KZ"),
        "in_2021": t.share("2021", "metal", "IN"), "kz_2021": t.share("2021", "metal", "KZ"),
        "eur_kg_2021": t.imp_eur[("2021", "metal")] / t.imp[("2021", "metal")],
        "eur_kg_2022": t.imp_eur[("2022", "metal")] / t.imp[("2022", "metal")],
        "exp_2021": t.exp[("2021", "metal")], "exp_2022": t.exp[("2022", "metal")], "exp_2024": t.exp[("2024", "metal")],
        "it_conc": {y: t.importer.get((y, "concentrate", "IT"), 0.0) for y in ("2021", "2022", "2023", "2024", "2025")},
        "de_conc": {y: t.importer.get((y, "concentrate", "DE"), 0.0) + sum(v for (yy, g, i, p), v in t.intra.items()
                                                                            if yy == y and g == "concentrate" and i == "DE")
                    for y in ("2022", "2023", "2024")},
        "monthly_eu": eu_m, "monthly_nl": nl,
        "monthly_eu_eur": {p: t.mon_eur[(p, "metal")] for p in eu_m},
    }

    # zinc inside imported goods (Modelled)
    co = ei["coating"]
    dens = co["steel_density_kg_m3"]
    g_ = co["g_m2"]
    scen = {"central": coating_share(g_["Z140"], 1.0, dens),
            "coat_low": coating_share(g_["Z100"], 1.0, dens), "coat_high": coating_share(g_["Z275"], 1.0, dens),
            "thick_low": coating_share(g_["Z140"], 2.0, dens), "thick_high": coating_share(g_["Z140"], 0.5, dens),
            "all_low": coating_share(g_["Z100"], 2.0, dens), "all_high": coating_share(g_["Z275"], 0.5, dens)}
    hot = {}
    for line in HOT_DIP:
        ex = t.goods.get((c, line, "extra"), (0, 0, 0))[0]
        cn = t.goods.get((c, line, "CN"), (0, 0, 0))[0]
        hot[line] = (ex, cn)
    hot_kg = sum(v[0] for v in hot.values())
    hot_cn = sum(v[1] for v in hot.values())
    hot_origin = defaultdict(float)
    res["inside"] = {"scen": scen, "lines": hot, "kg": hot_kg, "cn_kg": hot_cn,
                     "zn": {k: hot_kg * f for k, f in scen.items()}, "zn_cn": {k: hot_cn * f for k, f in scen.items()},
                     "gaps": [(label, why, sum(t.goods.get((c, ln, "extra"), (0, 0, 0))[0] for ln in lines),
                               sum(t.goods.get((c, ln, "CN"), (0, 0, 0))[0] for ln in lines),
                               sum(t.goods.get((c, ln, "extra"), (0, 0, 0))[2] for ln in lines if ln.startswith("87")),
                               lines) for lines, label, why in NO_FACTOR]}
    # leading origin of the hot-dip lines: from the CN-level goods file only China is kept; the leading origin of
    # 7210 49 comes from the monthly-free annual goods table, which holds extra-EU and China only, so it is not named
    res["inside"]["crs_consumption_2020"] = ei["crs_trade_cases"]["union_consumption_t"]["2020"] * 1000

    # three layers
    links = load("sourcing_links.json")["links"]
    res["links"] = links
    stage_links = defaultdict(list)
    for L in links:
        stage_links[L["stage"]].append(L)
    res["layer3"] = {s: {"links": len(v), "named": sum(1 for x in v if names(x)),
                         "china": sum(1 for x in v if x["china"]),
                         "silent": sum(1 for x in v if not names(x))}
                     for s, v in stage_links.items()}
    res["world"] = world

    # SCRREEN / RMIS cross-check figures computed here
    rm = ei["rmis"]
    res["xcheck"] = {"usgs_2021_total": tot[yi[2021]], "rmis_2021": rm["eu_refined_t"]["2021"],
                     "usgs_2021_mine": mine[yi[2021]], "rmis_2021_mine": rm["eu_mined_t"]["2021"]}
    avg_net = sum(t.imp[(y, "concentrate")] - t.exp[(y, "concentrate")] for y in ("2019", "2020")) / 2
    res["xcheck"]["net_conc_1920"] = avg_net
    res["xcheck"]["net_conc_1920_zn"] = {k: avg_net * gr for k, gr in (("low", lo), ("mid", mid), ("high", hi))}
    mine_1920 = sum(mine[yi[y]] for y in (2020,)) * 1000  # USGS tables open from 2020; 2019 not in the 2024 chapters
    res["xcheck"]["mine_2020"] = mine_1920
    res["xcheck"]["ir_extraction_mid"] = res["xcheck"]["net_conc_1920_zn"]["mid"] / (res["xcheck"]["net_conc_1920_zn"]["mid"] + mine_1920)
    res["xcheck"]["ir_extraction_low"] = res["xcheck"]["net_conc_1920_zn"]["low"] / (res["xcheck"]["net_conc_1920_zn"]["low"] + mine_1920)
    res["xcheck"]["ir_extraction_high"] = res["xcheck"]["net_conc_1920_zn"]["high"] / (res["xcheck"]["net_conc_1920_zn"]["high"] + mine_1920)
    bf = ei["boliden"]["zinc_feed_2025_kt"]
    res["xcheck"]["boliden_secondary"] = (bf["external_secondary"] + bf["internal_secondary"]) / sum(bf.values())
    res["xcheck"]["boliden_internal"] = bf["internal_primary"] / sum(bf.values())
    res["xcheck"]["net_metal"] = {y: t.imp[(y, "metal")] - t.exp[(y, "metal")] for y in ("2019", "2020", "2021", "2022", "2023", "2024", "2025")}
    return res, t


def checks(res, ei):
    G = res["groups"]
    conc, metal = G["concentrate"], G["metal"]
    ep = res["episode"]
    ins = res["inside"]
    out = [
        (conc["china"][YEAR] < 0.001 and metal["china"][YEAR] < 0.001 and G["alloys"]["china"][YEAR] < 0.005
         and G["oxide"]["china"][YEAR] < 0.005, "China is no longer a negligible origin of EU concentrate, metal, alloys or oxide"),
        ([o for o, *_ in conc["top"][:4]] == ["PE", "MX", "US", "BO"], "the four leading origins of EU concentrate in 2025 have changed"),
        ([o for o, *_ in metal["top"][:2]] == ["PE", "NO"], "Peru and Norway are no longer the two leading origins of EU zinc metal"),
        (metal["exp"][YEAR] > 2 * metal["imp"][YEAR], "EU exports of zinc metal are no longer more than twice its imports in 2025"),
        (all(metal["exp"][y] > metal["imp"][y] for y in ("2019", "2020", "2021", "2023", "2024", "2025"))
         and metal["imp"]["2022"] > metal["exp"]["2022"], "the years in which the EU was a net exporter of zinc metal have changed"),
        (ep["eu_metal_2022"] > 1.9 * ep["eu_metal_2021"], "EU zinc metal imports no longer roughly doubled from 2021 to 2022"),
        (ep["in_2022"] > 0.25 and ep["kz_2022"] > 0.12 and ep["in_2021"] < 0.01, "India and Kazakhstan no longer read as new 2022 suppliers"),
        (ep["nl_sep22"] > 4 * ep["nl_2021_avg"] and ep["nl_oct22"] > 4 * ep["nl_2021_avg"], "Dutch imports in September and October 2022 no longer exceed four times the 2021 monthly average"),
        (res["usgs"]["eu_total"][1] > res["usgs"]["eu_total"][3], "EU smelter output no longer fell from 2021 to 2023"),
        (abs(res["xcheck"]["usgs_2021_total"] / res["xcheck"]["rmis_2021"] - 1) < 0.01, "USGS and RMIS no longer agree on 2021 EU refined output within 1%"),
        (abs(res["xcheck"]["usgs_2021_mine"] / res["xcheck"]["rmis_2021_mine"] - 1) < 0.02, "USGS and RMIS no longer agree on 2021 EU mine output within 2%"),
        (res["conc_importers"][0][0] == "BE" and res["be_to_nl_fr"][0] > 3e8 and res["be_to_nl_fr"][1] > 2e8, "Belgium no longer declares the largest share of concentrate forwarded to the Netherlands and France"),
        (res["conc_exp_no"] > 0.75, "Norway no longer takes most EU concentrate exports"),
        (res["conc_inward_processing"] < 0.01, "inward processing of concentrate is no longer negligible"),
        (G["zinc_ash_residues"]["top"][0][0] == "TR" and G["zinc_ash_residues"]["imp"][YEAR] > 5 * G["zinc_ash_residues"]["imp"]["2021"],
         "Turkey or the rise of zinc residue imports no longer read as stated"),
        (0.10 < ins["cn_kg"] / ins["kg"] < 0.25, "China's share of the hot-dip coated steel lines has left the range the text states"),
        (ins["zn"]["central"] < metal["imp"][YEAR], "the modelled zinc inside coated steel is no longer below zinc metal imports"),
        (ins["zn"]["all_high"] > metal["imp"][YEAR] * 0.5, "the high case of zinc inside coated steel no longer reads as stated"),
        (round(100 * res["xcheck"]["ir_extraction_high"]) == 56 and res["xcheck"]["ir_extraction_low"] > 0.45,
         "the modelled extraction-stage reliance no longer ends at SCRREEN's 56%"),
        (round(res["content"]["grade_low"], 3) == 0.454 and round(res["content"]["grade_high"], 3) == 0.559, "the company-reported grade range has changed"),
    ]
    for ok, msg in out:
        if not ok:
            raise SystemExit("zinc page (European sections) no longer matches the data: " + msg)


# ---------------------------------------------------------------- charts

def chart_origins(res):
    """EU imports of concentrate and of zinc metal in 2025, by declared origin, five largest each."""
    left, plot, h, step = 120, 300, 14, 19
    y, body = 4, []
    for g, colour in (("concentrate", TEAL), ("metal", NAVY)):
        rec = res["groups"][g]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(rec["label"])}, {YEAR}: {kt(rec["imp"][YEAR])} thousand tonnes</text>')
        y += 24
        for o, sh, kg in rec["top"]:
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(nm(o))}</text>')
            w = sh * plot
            body.append(bar(left, y, w, h, colour, f"{nm(o)}: {pcts(sh)} of EU imports of {rec['label'].lower()} by mass, {YEAR}"))
            body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}">{pcts(sh)}</text>')
            y += step
        sh = rec["china"][YEAR]
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">China</text>')
        body.append(bar(left, y, sh * plot, h, AMBER, f"China: {pcts(sh)} of EU imports of {rec['label'].lower()} by mass, {YEAR}"))
        body.append(f'<text x="{left + 8}" y="{y + 11}" fill="{INK}">{pcts(sh)}</text>')
        y += step + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="EU imports of zinc concentrate and zinc metal by origin, {YEAR}" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_monthly(res):
    """Monthly EU imports of unwrought zinc (not alloyed) from outside the EU, 2019 to the latest month, with the Netherlands apart."""
    eu, nl = res["episode"]["monthly_eu"], res["episode"]["monthly_nl"]
    periods = list(eu)
    W, H, left, top, bottom = 560, 220, 44, 12, 34
    pw = W - left - 8
    vmax = 70e6
    bw = pw / len(periods)
    body = []
    for v in (0, 20e6, 40e6, 60e6):
        yy = top + (H - top - bottom) * (1 - v / vmax)
        body.append(f'<line x1="{left}" x2="{W - 8}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{RULE}"/>')
        body.append(f'<text x="{left - 6}" y="{yy + 4:.1f}" fill="{INK}" text-anchor="end">{int(v / 1e6)}</text>')
    for i, p in enumerate(periods):
        x = left + i * bw
        e, n = eu[p], nl.get(p, 0.0)
        he = (H - top - bottom) * e / vmax
        hn = (H - top - bottom) * n / vmax
        base = H - bottom
        body.append(f'<rect x="{x:.1f}" y="{base - he:.1f}" width="{max(bw - 1, 1):.1f}" height="{he:.1f}" fill="{GREY}"><title>{p[:4]}-{p[4:]}: EU {e / 1e6:.1f} thousand tonnes</title></rect>')
        body.append(f'<rect x="{x:.1f}" y="{base - hn:.1f}" width="{max(bw - 1, 1):.1f}" height="{hn:.1f}" fill="{NAVY}"><title>{p[:4]}-{p[4:]}: declared in the Netherlands {n / 1e6:.1f} thousand tonnes</title></rect>')
        if p.endswith("01"):
            body.append(f'<text x="{x:.1f}" y="{H - bottom + 14}" fill="{INK}">{p[:4]}</text>')
    for p, label in (("202209", "Budel care and maintenance"),):
        i = periods.index(p)
        x = left + i * bw + bw / 2
        body.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{H - bottom}" stroke="{AMBER}" stroke-dasharray="3 2"/>')
        body.append(f'<text x="{x + 4:.1f}" y="{top + 10}" fill="{INK}">{escape(label)}, 1 September 2022</text>')
    body.append(f'<text x="4" y="{H - 4}" fill="{INK}">Thousand tonnes a month. Grey: EU-27 total; navy: declared in the Netherlands.</text>')
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Monthly EU imports of unwrought zinc from outside the EU" style="{FONT};font-size:11.5px">'
            + "".join(body) + "</svg>")


def chart_inside(res):
    """Zinc metal imported as such against zinc inside imported hot-dip coated steel (Modelled), 2025."""
    ins, metal = res["inside"], res["groups"]["metal"]
    items = [("Zinc metal imported (7901 11, 7901 12), mass of the metal", metal["imp"][YEAR], None, NAVY),
             ("Zinc inside hot-dip coated steel imports, Modelled central case", ins["zn"]["central"], (ins["zn"]["all_low"], ins["zn"]["all_high"]), TEAL),
             ("of which in coated steel declared as of Chinese origin", ins["zn_cn"]["central"], (ins["zn_cn"]["all_low"], ins["zn_cn"]["all_high"]), AMBER)]
    left, plot, h, y = 6, 360, 16, 4
    vmax = 300e6
    body = []
    for label, v, rng, col in items:
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(label)}</text>')
        y += 15
        w = plot * v / vmax
        body.append(bar(left, y, w, h, col, f"{label}: {kt(v)} thousand tonnes of zinc"))
        txt = f"{kt(v)}"
        if rng:
            x0, x1 = left + plot * rng[0] / vmax, left + plot * rng[1] / vmax
            body.append(f'<line x1="{x0:.1f}" x2="{x1:.1f}" y1="{y + h / 2}" y2="{y + h / 2}" stroke="{INK}" stroke-width="1.2"><title>range {kt(rng[0])} to {kt(rng[1])}</title></line>')
            txt += f" (range {kt(rng[0])} to {kt(rng[1])})"
            w = max(w, plot * rng[1] / vmax)
        body.append(f'<text x="{left + w + 6:.1f}" y="{y + 12}" fill="{INK}" font-weight="600">{escape(txt)}</text>')
        y += h + 14
    return (f'<svg viewBox="0 0 640 {y}" role="img" aria-label="Zinc metal imported against zinc inside coated steel, {YEAR}" style="{FONT};font-size:12px">'
            + "".join(body) + "</svg>")


# ---------------------------------------------------------------- render

def fall_sentence(us, yi):
    """Which countries' smelter output fell from 2021 to 2023 (by more than 5%), and which held within 5%."""
    fell, held = [], []
    for c_, vals in us["by_country"].items():
        a, b = vals[yi[2021]], vals[yi[2023]]
        (fell if b < 0.95 * a else held).append((b - a, c_, a, b))
    fell.sort()
    if [c_ for _, c_, *_ in fell] != ["Germany", "Belgium", "France", "Italy", "Poland"]:
        raise SystemExit("zinc page: the countries whose smelter output fell from 2021 to 2023 have changed")
    parts = [f"{c_} ({a / 1000:,.0f} to {b / 1000:,.{1 if 0 < b < 1000 else 0}f} thousand tonnes)" for _, c_, a, b in fell]
    hl = [("the Netherlands" if c_ == "Netherlands" else c_) for c_ in sorted(c_ for _d, c_, _a, _b in held)]
    return ("From 2021 to 2023 the fall sits in " + ", ".join(parts[:-1]) + " and " + parts[-1]
            + "; output in " + ", ".join(hl[:-1]) + " and " + hl[-1]
            + " moved by less than 5%, and the Dutch estimate fell to 150 thousand tonnes in 2024, the year Budel stood idle from the second half of January to mid-May."
            + " Belgium, the Netherlands, France and Italy are USGS estimates in some or all years.")


def link(src, key, label=None):
    s = src[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>'


def render(res, ei, world_values):
    src, q = ei["sources"], ei["quotes"]
    G = res["groups"]
    conc, metal = G["concentrate"], G["metal"]
    ep, ins, ct, us, xc = res["episode"], res["inside"], res["content"], res["usgs"], res["xcheck"]
    years = us["years"]
    yi = {y: i for i, y in enumerate(years)}

    def Q(k):
        return escape(q[k]["text"], quote=False)

    # trade table by stage
    trade_rows = []
    for g, label, lines in GROUPS:
        r = G[g]
        top = "; ".join(f"{nm(o)} {pcts(s)}" for o, s, _ in r["top"][:3])
        trade_rows.append("<tr>" + f'<th scope="row">{escape(label)} <span class="note">({escape(lines)})</span></th>'
                          + f'<td class="n">{kt(r["imp"][BASE], 1)}</td><td class="n">{kt(r["imp"][YEAR], 1)}</td>'
                          + f'<td class="n">{kt(r["exp"].get(YEAR, 0), 1)}</td>'
                          + f'<td class="n">{r["eur_kg"]:.2f}</td><td class="n">{pcts(r["china"][YEAR])}</td><td>{escape(top)}</td></tr>')
    trade_table = table("EU imports and exports by stage", f"Question: in what form does zinc enter and leave the EU, and from where? EU-27 trade with countries outside the EU, {BASE} and {YEAR}, thousand tonnes of declared net mass of the goods (for concentrate and residues the mass of the material, not of the zinc in it); value per kilogram of imports in euros; China's share and the three leading origins of {YEAR} imports by mass. Eurostat Comext, bulk files of 14 December 2026.",
                        ["Stage (CN lines)", f"Imports {BASE}", f"Imports {YEAR}", f"Exports {YEAR}", "EUR per kg", "China, share of imports", "Leading origins, share of imports"], trade_rows, wide=48)

    # member states
    def imp_list(lst):
        return ", ".join(f"{nmp(i)} {pcts(s)}" for i, s in lst)

    # unit values by origin
    uv_rows = [row(nm(o), [kt(kg, 0), pcts(sh), f"{u:.2f}"]) for o, sh, kg, u in res["conc_uv"]]
    uv_table = table("Concentrate imports by origin with value per kilogram", f"Question: does the value per kilogram hint at different grades by origin? EU-27 imports of zinc ores and concentrates (CN 2608 00 00) from the five leading origins, {YEAR}: thousand tonnes of declared mass, share of the EU's imports by mass, and euros per kilogram. Value per kilogram is a grade signal only: it also moves with silver and lead content, with the treatment terms and with timing.",
                     ["Origin", "Thousand tonnes", "Share of EU imports", "EUR per kg"], uv_rows)

    # conversion table
    conv_rows = [
        "<tr>" + f'<th scope="row">1. Declared mass of concentrate imported, {YEAR}</th><td class="n">{kt(ct["gross_imp"])} kt</td><td>Eurostat Comext (official statistic)</td><td>Mass of the goods as declared; may include moisture, which no source opened states</td></tr>',
        "<tr>" + f'<th scope="row">2. Less declared mass exported, {YEAR}</th><td class="n">{kt(ct["gross_exp"])} kt</td><td>Eurostat Comext (official statistic)</td><td>Concentrate sold outside the EU; {pct(res["conc_exp_no"])} of it to Norway</td></tr>',
        "<tr>" + f'<th scope="row">3. Zinc grade of concentrate</th><td class="n">{pct(ct["grade_low"], 1)} to {pct(ct["grade_high"], 1)}</td><td>{link(src, "boliden_ar2025", "Boliden, 2025")} (company statement)</td><td>Range of the five Boliden mines in 2025; no record gives the grade of imports by origin</td></tr>',
        "<tr>" + f'<th scope="row">4. Zinc in imports = 1 × 3</th><td class="n">{kt(ct["imp_zn"]["low"])} to {kt(ct["imp_zn"]["high"])} kt (central {kt(ct["imp_zn"]["mid"])})</td><td>Modelled</td><td>Central case: the middle of the range, {pct(ct["grade_mid"], 1)}</td></tr>',
        "<tr>" + f'<th scope="row">5. Zinc in net imports = (1 − 2) × 3</th><td class="n">{kt(ct["net_zn"]["low"])} to {kt(ct["net_zn"]["high"])} kt (central {kt(ct["net_zn"]["mid"])})</td><td>Modelled</td><td>Treats the declared mass as dry: if it holds moisture, content is lower by that share</td></tr>',
    ]
    conv_table = table("From declared mass to zinc content", "Question: how much zinc does the EU's concentrate trade carry? Conversion steps, each with its source and class. kt = thousand tonnes.",
                       ["Step", "Value", "Source and class", "What it assumes"], conv_rows, wide=46)

    # USGS smelter table
    sm_rows = []
    for c_, vals in sorted(us["by_country"].items(), key=lambda kv: -kv[1][-1]):
        rec = ei["usgs_smelter"]["rows"][c_]
        est = rec.get("estimated") or bool(rec.get("estimated_years"))
        sm_rows.append(row(c_ + (" (e)" if est else ""), [f"{v / 1000:,.0f}" for v in vals]))
    sm_rows.append(row("EU-27, sum of the rows", [f"{v / 1000:,.0f}" for v in us["eu_total"]]))
    sm_rows.append(row("Norway (EEA, outside the EU)", [f"{v / 1000:,.0f}" for v in us["norway"]]))
    sm_table = table("EU zinc smelter output by country", "Question: how much zinc metal do the EU's own smelters make, and where did output fall? Smelter output by country, thousand tonnes, gross weight, primary and secondary where USGS prints both, 2020 to 2024. (e): USGS estimate in one or more years. USGS Minerals Yearbook 2024, country chapters (official statistic).",
                     ["Country"] + [str(y) for y in years], sm_rows)

    # plant register
    pl_rows = []
    for p in ei["plants"]:
        cap = f'{p["capacity_t"] / 1000:,.0f} kt' + (" (e)" if p.get("capacity_estimated") else "") if p.get("capacity_t") else "not in the documents opened"
        if p.get("capacity_note"):
            cap += f'; {p["capacity_note"]}'
        if p.get("output"):
            out = "; ".join(f"{k}: {v:,} {p.get('output_unit', '')}".replace(".0 ", " ") for k, v in p["output"].items())
        else:
            out = p.get("output_note", "not published")
        srcs = "; ".join(link(src, s, src[s]["title"].split(",")[0] + (" " + src[s]["title"].split(",")[1].strip() if s.startswith("usgs") else "")) for s in p["sources"])
        pl_rows.append("<tr>" + f'<th scope="row">{escape(p["operator"])}</th><td>{escape(p["place"])}, {escape(p["country"])}</td><td>{escape(p["stage"])}</td>'
                       f'<td>{escape(p["status"])}</td><td>{escape(cap)}</td><td>{escape(out)}</td><td>{escape(p["inputs"])}</td><td>{srcs}</td></tr>')
    pl_table = table("Register of zinc smelters and recyclers", "Question: which plants make zinc in the EU (and at Odda in Norway), what can they make, what did they make, and what do they run on? Capacity is what a plant can make (USGS facilities tables or the company); output is what it made (company or USGS country table). kt = thousand tonnes.",
                     ["Operator", "Place", "Stage", "Status", "Capacity", "Output", "Inputs", "Sources"], pl_rows, wide=60)

    # mine table
    mine_rows = [row(c_, [f"{v / 1000:,.0f}" for v in r["values"]]) for c_, r in sorted(ei["usgs_mine"]["rows"].items(), key=lambda kv: -kv[1]["values"][-1])]
    mine_rows.append(row("EU-27, sum of the rows", [f"{v / 1000:,.0f}" for v in us["eu_mine"]]))
    mine_table = table("EU zinc mine output by country", "Question: how much of the smelters' zinc can EU mines supply? Zinc content of mine output by country, thousand tonnes, 2020 to 2024. USGS Minerals Yearbook 2024 (official statistic; Spain 2024 and Bulgaria are USGS estimates).",
                       ["Country"] + [str(y) for y in years], mine_rows)

    # balance table
    bal_rows = []
    for y in years:
        b = res["metal_balance"][str(y)]
        bal_rows.append(row(str(y), [kt(b["output"]), kt(b["imp"]), kt(b["exp"]), kt(b["apparent"]), pct(b["imp"] / b["apparent"])]))
    bal_table = table("EU zinc metal balance", "Question: does the EU make the zinc metal it uses? Smelter output (USGS, gross weight), imports and exports of unwrought zinc not alloyed (Comext, declared mass), and their sum: output plus imports minus exports, thousand tonnes. Zinc alloys and stocks are left out. The last column is imports as a share of that sum.",
                      ["Year", "EU smelter output", "Imports", "Exports", "Output + imports − exports", "Imports, share of the sum"], bal_rows)

    # PRODCOM
    pc = res["prodcom"]
    def pcv(key, y):
        v = pc[key].get(y)
        return f"{v[0] / 1e6:,.1f}" + (f" ({v[2].strip(':')})" if v and v[2] else "") if v else "not published"
    pc_rows = [row("EU-27", [pcv(("24431230", "EU27_2020"), y) for y in ("2021", "2022", "2023", "2024", "2025")]),
               row("Italy", [pcv(("24431230", "IT"), y) for y in ("2021", "2022", "2023", "2024", "2025")]),
               row("Finland", [pcv(("24431230", "FI"), y) for y in ("2021", "2022", "2023", "2024", "2025")]),
               row("Spain", [pcv(("24431230", "ES"), y) for y in ("2021", "2022", "2023", "2024", "2025")]),
               row("Poland", [pcv(("24431230", "PL"), y) for y in ("2021", "2022", "2023", "2024", "2025")])]
    pc_table = table("PRODCOM sold production of unwrought zinc", "Question: does the EU's production statistic agree with the smelter tables? PRODCOM 24.43.12.30, unwrought zinc not alloyed, sold production, thousand tonnes; E = Eurostat estimate. Belgium, France, Germany, the Netherlands and Bulgaria are confidential and inside the EU total only.",
                     ["Reporter", "2021", "2022", "2023", "2024", "2025"], pc_rows)

    # statements table
    st_keys = ["n2021", "n2021b", "n2022a", "n2022b", "n2022c", "n2023", "n2024a", "n2024b", "n2026a", "n2026b", "n2026c"]
    st_rows = []
    for k in st_keys:
        s = q[k]
        st_rows.append("<tr>" + f'<th scope="row">{escape(s["date"])}</th><td>Nyrstar</td><td>“{Q(k)}”</td><td>{link(src, s["source"], "release")}</td></tr>')
    st_rows.insert(8, "<tr>" + '<th scope="row">2026 (report for 2025)</th><td>Glencore</td><td>“' + Q("glencore_2025") + '”</td><td>' + link(src, "glencore_fy2025", "report") + "</td></tr>")
    st_table = table("Dated statements on EU zinc smelters", "Question: what did operators say, and when, about stopping and restarting EU zinc smelters? Company statements, quoted exactly. Dates are those of the release.",
                     ["Date", "Company", "Statement", "Source"], st_rows, wide=44)

    # inside goods table
    sc = ins["scen"]
    in_rows = [row(f"{HOT_DIP[ln]} (CN {ln[:4]} {ln[4:6]} {ln[6:]})", [kt(ex, 1), pcts(cn / ex if ex else 0)]) for ln, (ex, cn) in ins["lines"].items()]
    in_rows.append(row("All hot-dip zinc-coated lines", [kt(ins["kg"], 1), pcts(ins["cn_kg"] / ins["kg"])]))
    in_table = table("Imports of hot-dip zinc-coated steel", f"Question: how much zinc-coated steel does the EU import, and how much of it from China? EU-27 imports from outside the EU, {YEAR}, thousand tonnes of declared mass of coated steel (steel and coating together), and China's share by mass.",
                     ["Customs line", "Thousand tonnes", "China, share"], in_rows, wide=40)
    fac_rows = [
        "<tr>" + f'<th scope="row">Coating mass, central</th><td class="n">140 g/m² (Z140)</td><td>{link(src, "tk_coating", "thyssenkrupp")}, {link(src, "am_hdg", "ArcelorMittal")} (company statement)</td><td>Minimum of both sides together under EN 10346; designations offered run from Z100 to Z600</td></tr>',
        "<tr>" + f'<th scope="row">Coating mass, one at a time</th><td class="n">100 and 275 g/m²</td><td>same</td><td>Z100 and Z275</td></tr>',
        "<tr>" + f'<th scope="row">Sheet thickness, central</th><td class="n">1.0 mm</td><td>Assumption</td><td>No record gives the thickness of imports; catalogue sheet runs from 0.30 to about 3 mm ({link(src, "am_hdg", "ArcelorMittal")})</td></tr>',
        "<tr>" + f'<th scope="row">Sheet thickness, one at a time</th><td class="n">0.5 and 2.0 mm</td><td>Assumption</td><td>Within the catalogue range</td></tr>',
        "<tr>" + f'<th scope="row">Density of steel</th><td class="n">7,850 kg/m³</td><td>Physical constant</td><td></td></tr>',
        "<tr>" + f'<th scope="row">Zinc share of coated sheet mass</th><td class="n">{pct(sc["central"], 2)} (one at a time {pct(sc["thick_low"], 2)} to {pct(sc["thick_high"], 2)})</td><td>Modelled</td><td>coating ÷ (steel + coating) per square metre; all low {pct(sc["all_low"], 2)}, all high {pct(sc["all_high"], 2)}</td></tr>',
    ]
    fac_table = table("Conversion steps for zinc inside coated steel", "Question: how much zinc does a tonne of hot-dip coated sheet carry? Each step with its source and class.",
                      ["Step", "Value", "Source and class", "Note"], fac_rows, wide=44)
    gap_rows = []
    for label, why, kg, cn, units, lines in ins["gaps"]:
        extra = f"; {units / 1e6:.2f} million vehicles" if units else ""
        gap_rows.append("<tr>" + f'<th scope="row">{escape(label)}</th><td>{escape(", ".join(lines))}</td><td class="n">{kt(kg, 0)}{escape(extra)}</td><td class="n">{pcts(cn / kg if kg else 0)}</td><td>{escape(why)}</td></tr>')
    gap_table = table("Zinc-bearing goods without a sourced factor", f"Question: which zinc-bearing imports are left out of the estimate, and how large are they? EU-27 imports from outside the EU, {YEAR}, thousand tonnes of declared mass of the goods, China's share by mass, and why no zinc content is estimated.",
                      ["Goods", "CN lines", "Thousand tonnes", "China, share", "Why no estimate"], gap_rows, wide=50)

    # customs lines
    cl = load("customs_lines.json")
    cl_rows = []
    for r in cl["lines"]:
        cl_rows.append("<tr>" + f'<th scope="row">{escape(r["hs6"])}</th>' + "".join(f"<td>{escape(r[k])}</td>" for k in ("cn8", "taric", "us", "jp", "cn", "mixes")) + "</tr>")
    cl_table = table("Customs lines at their finest split", "Question: what does each customs line really hold, and does any national schedule split it further? Legal texts as opened on 16 December 2026: EU Combined Nomenclature and TARIC, US import schedule 2026, Japan's tariff of 3 December 2026, China's national lines (commercial mirror).",
                     ["HS6", "EU CN8 (legal text)", "TARIC 10", "US HTS 10", "Japan 9", "China 10", "What the finest line still mixes"], cl_rows, wide=70)

    # three layers
    w = res["world"]
    L = res["layer3"]

    def l3(stage):
        x = L.get(stage, {"links": 0, "named": 0, "china": 0, "silent": 0})
        return f'{x["links"]} links; {x["named"]} name a seller, owner or origin; {x["china"]} name China; {x["silent"]} state none'
    hot_share = ins["cn_kg"] / ins["kg"]
    tl = [
        ("Concentrate", "CN 2608 00 00", f'China {w["cn_mine"]} of mine output, 2024 (USGS, zinc content)',
         f'China {pcts(conc["china"][YEAR])}; Peru {pcts(res["groups"]["concentrate"]["top"][0][1])} (mass, {YEAR})', l3("concentrate"),
         "Boliden's smelters run mostly on its own mines (579 of 920 kt of zinc feed in 2025); ZGH owns a mine in Montenegro; Asturiana takes Glencore and third-party concentrate"),
        ("Zinc metal", "CN 7901 11 00, 7901 12", f'China {w["cn_sm"]} of smelter output, 2022 (USGS); 49% of refined output, 2023 (ILZSG)',
         f'China {pcts(metal["china"][YEAR])}; Peru {pcts(metal["top"][0][1])}, Norway {pcts(metal["top"][1][1])} (mass, {YEAR})', l3("zinc metal"),
         "EU smelters are owned by Glencore, Trafigura (Nyrstar), Boliden and Stalprodukt (ZGH); no document opened names a Chinese owner"),
        ("Secondary feed", "CN 2620 19 00 and Waelz oxide", "no world share in the documents opened",
         f'China {pcts(G["zinc_ash_residues"]["china"][YEAR])}; Turkey {pcts(G["zinc_ash_residues"]["top"][0][1])} (mass, {YEAR})', l3("secondary feed"),
         "Befesa sells Waelz oxide to zinc smelters without naming them; Nyrstar and ZGH name no suppliers of fume and dust"),
        ("Zinc in hot-dip coated steel", "CN 7210 49 00 and four other lines", "no world share in the documents opened",
         f'China {pcts(hot_share)} of the coated steel mass ({YEAR}); zinc inside it Modelled', l3("coated steel"),
         "Regulators found China held 22.7% of the Union's free market for corrosion resistant steel in 2015 to 2016, before duties; Turkey 9.3% and Russia 3.5% in 2020"),
    ]
    tl_rows = ["<tr>" + f'<th scope="row">{escape(a)}</th><td>{escape(b)}</td><td>{escape(c_)}</td><td>{escape(d)}</td><td>{escape(e)}</td><td>{escape(f)}</td></tr>' for a, b, c_, d, e, f in tl]
    tl_table = table("Three layers by stage", "Question: is concentration of world production also a dependence of EU buyers? For each stage: (1) share of world production, with stage, year and unit; (2) share of EU-27 imports from outside the EU by declared origin and mass; (3) documented sourcing links of buyers with plants in the EU or the EEA (data/sourcing_links.json), counted, and what they show.",
                     ["Stage", "Customs line", "1. World production", "2. EU imports", "3. Documented links", "What the links show"], tl_rows, wide=62)
    res["three_layers_rows"] = tl

    # sourcing links table
    lk_rows = []
    for x in res["links"]:
        quote = escape(x["quote"]) if x["quote"] else "(statistics, see the trade tables)"
        tr = f' <span class="note">[{escape(x["translation"])}]</span>' if x.get("translation") else ""
        lk_rows.append("<tr>" + f'<th scope="row">{escape(x["buyer"])}</th><td>{escape(x["seller"])} ({escape(x["seller_country"])})</td><td>{escape(x["relation"])}</td><td>{escape(x["period"])}</td><td>{escape(x["share"])}</td><td>“{quote}”{tr}</td><td>{escape(x["class"])}</td></tr>')
    lk_table = table("Documented sourcing links", "Question: what do documents say about who supplies, owns or feeds the EU's zinc plants? One row per statement; quotations exact; translations made for this note.",
                     ["Buyer or plant", "Seller, origin or owner", "Relation", "Period", "Volume or share", "Words of the source", "Class"], lk_rows, wide=72)

    # cross-check
    rm, scr = ei["rmis"], ei["scrreen"]
    nm_ = xc["net_metal"]
    xr = [
        ("EU refined zinc output", f'RMIS: {rm["eu_refined_t"]["2021"] / 1e6:.2f} Mt in 2021 (refined, primary and secondary)', f'USGS country tables summed: {xc["usgs_2021_total"] / 1e6:.2f} Mt in 2021', "Agree within 1%"),
        ("EU mine output, zinc content", f'RMIS: {rm["eu_mined_t"]["2021"] / 1e6:.2f} Mt in 2021', f'USGS country tables summed: {xc["usgs_2021_mine"] / 1e6:.2f} Mt in 2021; {us["eu_mine"][-1] / 1e6:.2f} Mt in 2024', "Agree within 1%; RMIS stops at 2021, and output fell afterwards in Ireland and Portugal (USGS)"),
        ("Import reliance, processing stage", "SCRREEN and RMIS: 0% (2016 to 2020)", f'EU a net exporter of zinc metal in every year 2019 to 2025 except 2022, when net imports were {kt(nm_["2022"])} thousand tonnes', "Agree except 2022: the single year changes the record, not the average"),
        ("Import reliance, extraction stage", f'SCRREEN: {scr["extraction"]["import_reliance_table_pct"]}% in its table and {scr["extraction"]["import_reliance_text_pct"]}% in its text; RMIS {rm["eu_import_reliance_pct"]["extraction"]}% (2016 to 2020)',
         f'Modelled: net concentrate imports 2019 to 2020 at {pct(ct["grade_low"], 1)} to {pct(ct["grade_high"], 1)} zinc against 2020 EU mine output: {pct(xc["ir_extraction_low"])} to {pct(xc["ir_extraction_high"])}', "SCRREEN's two figures differ from each other; the modelled range ends at the table's 56% and lies below the text's 71.5%. Period (2019 to 2020 against 2016 to 2020), grade and the treatment of exports differ"),
        ("EU consumption, processing stage", f'SCRREEN: {scr["processing"]["eu_consumption_t"] / 1e6:.2f} Mt a year (2016 to 2020)', f'Smelter output plus metal imports minus metal exports: {kt(res["metal_balance"]["2020"]["apparent"])} kt in 2020', f'{pct(1 - res["metal_balance"]["2020"]["apparent"] / 1e3 / scr["processing"]["eu_consumption_t"])} lower; SCRREEN covers 2016 to 2020 and all of heading 7901, alloys included'),
        ("China's share of world output", f'SCRREEN: {scr["extraction"]["china_world_pct"]}% of mine output, {scr["processing"]["china_world_pct"]}% of processing (2016 to 2020); RMIS {rm["china_share_world_refined_pct"]}% of refined', f'USGS: {w["cn_mine"]} of mine output (2024), {w["cn_sm"]} of smelter output (2022)', "Differ by year and by source (World Mining Data against USGS)"),
        ("Recycling", f'RMIS: end-of-life recycling input rate {rm["eol_rir_pct"]}% ({rm["eol_rir_scope"]}); recycling input rate {rm["rir_eu_pct"]}% ({rm["rir_eu_scope"]}). SCRREEN: “{Q("scrreen_secondary")}”',
         f'Boliden: secondary material {pct(xc["boliden_secondary"])} of its zinc smelter feed in 2025 (company statement); Befesa sold {q["befesa_wox"]["text"].split("stable at ")[1].split(" tonnes")[0]} tonnes of Waelz oxide', "Consistent: a smelter's secondary share and an economy's recycling input rate measure different things"),
        ("Uses", f'SCRREEN and RMIS: galvanising {rm["uses_pct"]["Galvanising"]}%, zinc alloys {rm["uses_pct"]["Zn alloys"]}%, brass and bronze {rm["uses_pct"]["Brass & bronze"]}% (world, ILZSG). “{Q("scrreen_no_eu_uses")}”', "No EU end-use record found", "Agree: no EU figure exists in the sources opened"),
        ("Critical status", f'RMIS: critical raw material in 2023: {rm["crm_2023"]}', "European Commission 2023: supply risk 0.2 against a threshold of 1.0 (see below)", "Agree"),
    ]
    xr_rows = ["<tr>" + f'<th scope="row">{escape(a)}</th><td>{b}</td><td>{escape(c_)}</td><td>{escape(d)}</td></tr>' for a, b, c_, d in xr]
    xr_table = table("Cross-check with SCRREEN and RMIS", "Question: do the EU's two reference sources agree with the records used here? Each comparable figure, with its year and basis.",
                     ["Figure", "SCRREEN or RMIS", "This note", "Verdict and why"], xr_rows, wide=60)

    v = {
        "trade_table": trade_table, "uv_table": uv_table, "conv_table": conv_table, "sm_table": sm_table, "pl_table": pl_table,
        "mine_table": mine_table, "bal_table": bal_table, "pc_table": pc_table, "st_table": st_table, "in_table": in_table,
        "fac_table": fac_table, "gap_table": gap_table, "cl_table": cl_table, "tl_table": tl_table, "lk_table": lk_table,
        "xr_table": xr_table, "chart_origins": chart_origins(res), "chart_monthly": chart_monthly(res), "chart_inside": chart_inside(res),
        "year": YEAR, "base": BASE, "part_months": res["months_part"],
        "conc_imp": kt(conc["imp"][YEAR]), "conc_imp_base": kt(conc["imp"][BASE]), "conc_exp": kt(conc["exp"][YEAR]),
        "conc_cn": pcts(conc["china"][YEAR]),
        "conc_o1": nmp(conc["top"][0][0]), "conc_s1": pcts(conc["top"][0][1]), "conc_o2": nmp(conc["top"][1][0]), "conc_s2": pcts(conc["top"][1][1]),
        "conc_o3": nmp(conc["top"][2][0]), "conc_s3": pcts(conc["top"][2][1]), "conc_o4": nmp(conc["top"][3][0]), "conc_s4": pcts(conc["top"][3][1]),
        "metal_imp": kt(metal["imp"][YEAR]), "metal_exp": kt(metal["exp"][YEAR]), "metal_cn": pcts(metal["china"][YEAR]),
        "metal_o1": nm(metal["top"][0][0]), "metal_s1": pcts(metal["top"][0][1]), "metal_o2": nm(metal["top"][1][0]), "metal_s2": pcts(metal["top"][1][1]),
        "alloy_cn": pcts(G["alloys"]["china"][YEAR]), "oxide_cn": pcts(G["oxide"]["china"][YEAR]),
        "alloy_no": pcts(G["alloys"]["top"][0][1]), "res_tr": pcts(G["zinc_ash_residues"]["top"][0][1]),
        "res_imp": kt(G["zinc_ash_residues"]["imp"][YEAR]), "res_imp21": kt(G["zinc_ash_residues"]["imp"]["2021"]),
        "art_cn": pcts(G["articles"]["china"][YEAR]), "art_imp": kt(G["articles"]["imp"][YEAR], 1),
        "conc_imp_part": kt(conc["imp"][PART]), "metal_imp_part": kt(metal["imp"][PART]),
        "conc_importers": imp_list(res["conc_importers"][:4]), "metal_importers": imp_list(res["metal_importers"][:3]),
        "be_nl": kt(res["be_to_nl_fr"][0]), "be_fr": kt(res["be_to_nl_fr"][1]), "intra_conc": kt(res["intra_conc_total"]),
        "intra_metal": kt(res["intra_metal_total"]), "ip_share": pcts(res["conc_inward_processing"]),
        "g_lo": pct(ct["grade_low"], 1), "g_hi": pct(ct["grade_high"], 1), "g_mid": pct(ct["grade_mid"], 1),
        "zn_imp_lo": kt(ct["imp_zn"]["low"]), "zn_imp_hi": kt(ct["imp_zn"]["high"]), "zn_imp_mid": kt(ct["imp_zn"]["mid"]),
        "zn_net_lo": kt(ct["net_zn"]["low"]), "zn_net_hi": kt(ct["net_zn"]["high"]), "zn_net_mid": kt(ct["net_zn"]["mid"]),
        "uv_hi_o": nm(max(res["conc_uv"], key=lambda r: r[3])[0]), "uv_hi": f'{max(r[3] for r in res["conc_uv"]):.2f}',
        "uv_lo_o": nm(min(res["conc_uv"], key=lambda r: r[3])[0]), "uv_lo": f'{min(r[3] for r in res["conc_uv"]):.2f}',
        "eu_sm21": f'{us["eu_total"][yi[2021]] / 1e6:.2f}', "eu_sm22": f'{us["eu_total"][yi[2022]] / 1e6:.2f}',
        "eu_sm23": f'{us["eu_total"][yi[2023]] / 1e6:.2f}', "eu_sm24": f'{us["eu_total"][yi[2024]] / 1e6:.2f}',
        "eu_mine24": f'{us["eu_mine"][yi[2024]] / 1000:,.0f}', "eu_mine21": f'{us["eu_mine"][yi[2021]] / 1000:,.0f}',
        "fall_sentence": fall_sentence(us, yi),
        "it_pc25": kt(pc[("24431230", "IT")]["2025"][0], 1),
        "it_uv25": f'{pc[("24431230", "IT")]["2025"][1] / pc[("24431230", "IT")]["2025"][0]:.2f}',
        "es_uv25": f'{pc[("24431230", "ES")]["2025"][1] / pc[("24431230", "ES")]["2025"][0]:.2f}',
        "no_24": f'{us["norway"][yi[2024]] / 1000:,.0f}',
        "ie21": f'{ei["usgs_mine"]["rows"]["Ireland"]["values"][yi[2021]] / 1000:,.0f}',
        "ie24": f'{ei["usgs_mine"]["rows"]["Ireland"]["values"][yi[2024]] / 1000:,.0f}',
        "de23": f'{us["by_country"]["Germany"][yi[2023]]:,.0f}',
        "imp_share_24": pct(res["metal_balance"]["2024"]["imp"] / res["metal_balance"]["2024"]["apparent"]),
        "imp_share_22": pct(res["metal_balance"]["2022"]["imp"] / res["metal_balance"]["2022"]["apparent"]),
        "nl_avg21": f'{ep["nl_2021_avg"] / 1e6:.1f}', "nl_sep22": f'{ep["nl_sep22"] / 1e6:.1f}', "nl_oct22": f'{ep["nl_oct22"] / 1e6:.1f}',
        "m21": kt(ep["eu_metal_2021"]), "m22": kt(ep["eu_metal_2022"]), "in22": pcts(ep["in_2022"]), "kz22": pcts(ep["kz_2022"]),
        "in21": pcts(ep["in_2021"]), "kz21": pcts(ep["kz_2021"]),
        "uv21": f'{ep["eur_kg_2021"]:.2f}', "uv22": f'{ep["eur_kg_2022"]:.2f}', "x21": kt(ep["exp_2021"]), "x22": kt(ep["exp_2022"]), "x24": kt(ep["exp_2024"]),
        "it_c21": kt(ep["it_conc"]["2021"]), "it_c23": kt(ep["it_conc"]["2023"]), "it_c25": kt(ep["it_conc"]["2025"]),
        "hot_kt": kt(ins["kg"]), "hot_cn": pcts(ins["cn_kg"] / ins["kg"]), "zn_in": kt(ins["zn"]["central"]),
        "zn_in_lo": kt(ins["zn"]["all_low"]), "zn_in_hi": kt(ins["zn"]["all_high"]),
        "zn_in_c_lo": kt(min(ins["zn"]["coat_low"], ins["zn"]["thick_low"])), "zn_in_c_hi": kt(max(ins["zn"]["coat_high"], ins["zn"]["thick_high"])),
        "zn_in_cn": kt(ins["zn_cn"]["central"]), "zn_in_cn_lo": kt(ins["zn_cn"]["all_low"]), "zn_in_cn_hi": kt(ins["zn_cn"]["all_high"]),
        "f_c": pct(ins["scen"]["central"], 2), "crs_cons": f'{ins["crs_consumption_2020"] / 1e9:.1f}',
        "zn_crs": kt(ins["crs_consumption_2020"] * ins["scen"]["central"]),
        "bol_int": pct(xc["boliden_internal"]), "exp_no": pct(res["conc_exp_no"]), "n_links": len(res["links"]),
        "n_named": sum(1 for x in res["links"] if names(x)),
        "n_china": sum(1 for x in res["links"] if x["china"]),
        "n_silent": sum(1 for x in res["links"] if not names(x)),
    }
    v.update({"q_" + k: Q(k) for k in q})
    v.update({"l_" + k: link(src, k) for k in src})
    v.update(world_values)
    return Template(FRAGMENT.read_text(encoding="utf-8")).substitute(v), v


def three_layers_block(res):
    G, ins, w = res["groups"], res["inside"], res["world"]
    return {
        "definitions": {
            "layer1": "share of world production of the stage held by China, with stage, year, unit and source",
            "layer2": "share of EU-27 imports from outside the EU, by declared origin and declared mass, under the customs line that holds the good",
            "layer3": "documented sourcing links of buyers with plants in the EU or the European Economic Area (data/sourcing_links.json), counted",
        },
        "rows": [
            {"stage": a, "line": b, "layer1": c, "layer2": d, "layer3": e, "what": f} for a, b, c, d, e, f in res["three_layers_rows"]],
        "china_share_eu_imports_2025": {g: G[g]["china"][YEAR] for g in ("concentrate", "metal", "alloys", "oxide", "zinc_ash_residues")},
        "china_share_hot_dip_coated_steel_2025": ins["cn_kg"] / ins["kg"],
    }
