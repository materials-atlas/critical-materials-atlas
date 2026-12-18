"""Build the static molybdenum study and its evidence JSON.

Inputs: evidence_inputs.json (world source tables and quotations, checked 29 Nov 2026), data/europe_inputs.json
(European reference figures, trade cases, content factors, checked 16 Dec 2026), the tables in data/ (EU trade from
Eurostat, PRODCOM, the plant register, the customs split and the documented sourcing links), article.html.in,
out/molybdenum_tonnage.json (trade by weight, each market's suppliers and named countries' trade, written by
extract_trade.py), out/molybdenum_trade.json (trade by value, written by extract_baci.py) and, read only, the
published steel alloying metals study (../steel-alloys-chain/out/steel_chain.json), whose ferromolybdenum figures
this page repeats and must agree with, and, read only, the steel study's data/ (ferromolybdenum imports and stainless
trade, the same Eurostat series) and content_inputs.json (ferromolybdenum content by origin). No network access. Run from the repository root:
    python molybdenum-chain/record_molybdenum.py
"""
from __future__ import annotations

from html import escape
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
EU_INPUTS = HERE / "data" / "europe_inputs.json"
TEMPLATE = HERE / "article.html.in"
TONNAGE = HERE / "out" / "molybdenum_tonnage.json"
TRADE = HERE / "out" / "molybdenum_trade.json"
STEEL = HERE.parent / "steel-alloys-chain" / "out" / "steel_chain.json"
OUT = HERE / "out" / "molybdenum_chain.json"
ARTICLE = HERE / "molybdenum-chain.html"

TITLE = "The EU imports its molybdenum from the Americas; China supplied under 1% in 2025 (content estimated), except unwrought metal"
QUESTION = ("Where does the European Union's molybdenum come from, at each stage of the chain, and how much of it is Chinese?")
LB_T = 453.59237 / 1000          # tonnes per thousand lb; a million lb is 453.6 tonnes
PRODUCTS = ("concentrate", "roasted", "ferromolybdenum", "oxides", "molybdates", "powder", "unwrought", "scrap")
MARKET_PRODUCTS = ("concentrate", "roasted", "ferromolybdenum", "oxides", "unwrought", "powder")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 500                       # a market importing fewer tonnes than this is marked in the table
NAVY, TEAL, AMBER, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    if x is None:
        return "—"
    if 0 < x < 0.01 and places == 0:
        return "under 1%"
    return f"{100 * x:.{places}f}%"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")



# ---------------------------------------------------------------------------------------------------------------
# European data
# ---------------------------------------------------------------------------------------------------------------
DATA = HERE / "data"
STEEL_DIR = HERE.parent / "steel-alloys-chain"
YEAR, FIRST = "2025", "2019"
YEARS = [str(y) for y in range(2019, 2026)]
MONTH_NAMES = {1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June", 7: "July", 8: "August", 9: "September", 10: "October", 11: "November", 12: "December"}
NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven"}
YEAR_RE = re.compile("(?:19|20)[0-9][0-9]")
LINES = {
    "26139000": ("Unroasted concentrate", "concentrate"),
    "26131000": ("Roasted concentrate (technical oxide)", "roasted"),
    "72027000": ("Ferromolybdenum", "ferromolybdenum"),
    "28257000": ("Oxides and hydroxides", "chemicals"),
    "28417000": ("Molybdates", "chemicals"),
    "81021000": ("Powder", "metal"),
    "81029400": ("Unwrought metal", "metal"),
    "81029500": ("Bars, rods, sheet, strip and foil", "metal"),
    "81029600": ("Wire", "metal"),
    "81029900": ("Other articles", "metal"),
    "81029700": ("Waste and scrap", "scrap"),
}
STAGES = {"concentrate": "Concentrate", "roasted": "Roasted concentrate (technical oxide)", "ferromolybdenum": "Ferromolybdenum",
          "chemicals": "Chemicals (oxides, molybdates)", "metal": "Metal and wire", "scrap": "Scrap"}
CONTENT_STAGES = ("concentrate", "roasted", "ferromolybdenum", "chemicals", "metal")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rows(path):
    return list(csv.DictReader(Path(path).open(encoding="utf-8")))


def content_factors(eu_in):
    """Molybdenum content of each line as a (low, high) pair: the stated grade scenarios."""
    c = eu_in["content"]
    us = c["us_imports_2023"]
    us22 = c["us_imports_2022"]
    conc_lo = min(us22["unroasted_mo_t"] / us22["unroasted_gross_t"], us["unroasted_mo_t"] / us["unroasted_gross_t"])
    roast_hi = max(us22["roasted_mo_t"] / us22["roasted_gross_t"], us["roasted_mo_t"] / us["roasted_gross_t"])
    mos2 = c["mo_in_mos2"]["value"]
    lo_m, hi_m = c["molybdenite_in_concentrate"]["range"]
    f = {
        "26139000": (conc_lo, hi_m * mos2),
        "26131000": (c["roasted_minimum"]["value"], roast_hi),
        "28257000": (c["roasted_minimum"]["value"], c["mo_in_moo3"]["value"]),
        "28417000": (c["mo_in_sodium_molybdate_dihydrate"]["value"], c["mo_in_ammonium_dimolybdate"]["value"]),
    }
    for code in ("81021000", "81029400", "81029500", "81029600", "81029900"):
        f[code] = (c["metal_minimum"]["value"], 1.0)
    steel = load(STEEL_DIR / "content_inputs.json")["codes"]["720270"]
    femo = {o: (v["content"], v["content"]) for o, v in steel["origins"].items()}
    femo_other = tuple(steel["other_origins"])
    steps = [
        ("Unroasted concentrate (2613 90 00)", "US imports in 2022: 13,700 t of molybdenum in 28,800 t gross, the lower of the two years USGS prints (2023: 14,800 t in 30,100 t, 49.2%)", f["26139000"][0], "official statistic (US customs, USGS)"),
        ("Unroasted concentrate (2613 90 00)", f"{lo_m:.0%} to {hi_m:.0%} molybdenite (SCRREEN) x {mos2:.2%} molybdenum in MoS2", hi_m * mos2, "official study x chemistry"),
        ("Roasted concentrate (2613 10 00)", "minimum grade of technical oxide (SCRREEN, citing industry)", f["26131000"][0], "official study"),
        ("Roasted concentrate (2613 10 00)", "US imports in 2023: 1,400 t of molybdenum in 2,220 t gross, the higher of the two years USGS prints (2022: 2,000 t in 3,240 t, 61.7%)", f["26131000"][1], "official statistic (US customs, USGS)"),
        ("Ferromolybdenum (7202 70 00)", "US imports by origin, 2024 or latest year with 500 t (steel alloying metals study): Chile, South Korea, United Kingdom; other origins the range of these", None, "official statistic (US customs)"),
        ("Oxides and hydroxides (2825 70 00)", "technical oxide minimum to pure MoO3 by formula", None, "official study; chemistry"),
        ("Molybdates (2841 70 00)", "sodium molybdate dihydrate to ammonium dimolybdate, by formula", None, "chemistry"),
        ("Powder, unwrought, mill products, wire, articles (8102)", "97% (threshold used in China's powder control and the EU's wire measures) to 100%", None, "assumption"),
        ("Waste and scrap (8102 97 00)", "not converted: grade not recorded", None, "not estimated"),
    ]
    return f, femo, femo_other, steps


def evaluate_europe(eu_in, world):
    factors, femo, femo_other, steps = content_factors(eu_in)

    def factor(code, origin):
        if code == "72027000":
            return femo.get(origin, femo_other)
        return factors.get(code)

    trade = defaultdict(dict)                     # (cn8, year, flow) -> {country: (kg, eur)}
    for r in rows(DATA / "eu_trade_annual.csv"):
        trade[(r["cn8"], r["year"], r["flow"])][r["country"]] = (int(r["kg"]), int(r["eur"]))
    members = defaultdict(dict)
    for r in rows(DATA / "eu_imports_by_member_state.csv"):
        members[(r["cn8"], r["year"], r["importer"])][r["origin"]] = (int(r["kg"]), int(r["eur"]))

    def tot(code, year, flow="imports"):
        return trade[(code, year, flow)].get("Extra-EU total", (0, 0))

    # same series as the steel study: ferromolybdenum imports must be identical
    steel_rows = [r for r in rows(STEEL_DIR / "data" / "eu_imports_by_origin.csv") if r["cn8"] == "72027000"]
    for r in steel_rows:
        if trade[("72027000", r["year"], "imports")].get(r["origin"], (None,))[0] != int(r["kg"]):
            raise SystemExit("ferromolybdenum imports no longer equal the steel alloying metals study's series")

    lines = {}
    for code, (label, stage) in LINES.items():
        imp = trade[(code, YEAR, "imports")]
        t_kg, t_eur = tot(code, YEAR)
        x_kg, x_eur = tot(code, YEAR, "exports")
        origins = sorted(((k, v) for k, v in imp.items() if k != "Extra-EU total" and v[0] > 0), key=lambda kv: -kv[1][0])
        if sum(v[0] for _, v in origins) != t_kg:
            raise SystemExit(f"{code}: named origins do not add to the extra-EU total in {YEAR}")
        cn = imp.get("China", (0, 0))
        series = {y: tot(code, y)[0] for y in YEARS}
        cn_series = {y: trade[(code, y, "imports")].get("China", (0, 0))[0] for y in YEARS}
        mem = sorted(((m, d.get("Extra-EU total", (0, 0))[0]) for (c, y, m), d in members.items() if c == code and y == YEAR),
                     key=lambda kv: -kv[1])
        mem_tot = sum(v for _, v in mem)
        if code != "72027000" and abs(mem_tot - t_kg) > max(0.002 * t_kg, 1000):
            raise SystemExit(f"{code}: member-state imports do not add to the EU total in {YEAR}")
        rec = {"label": label, "stage": stage, "kg": t_kg, "eur": t_eur, "exports_kg": x_kg, "exports_eur": x_eur,
               "eur_per_kg": t_eur / t_kg if t_kg else None,
               "top": [(o, v[0] / t_kg, v[1] / t_eur if t_eur else 0) for o, v in origins[:5]],
               "china_mass": cn[0] / t_kg if t_kg else 0, "china_value": cn[1] / t_eur if t_eur else 0, "china_kg": cn[0],
               "series_kg": series, "china_series_kg": cn_series,
               "members": [(m, v / mem_tot) for m, v in mem[:3] if mem_tot],
               "uv_by_origin": [(o, v[1] / v[0]) for o, v in origins if v[0] >= 0.05 * t_kg]}
        if stage in CONTENT_STAGES:
            lo = sum(v[0] * factor(code, o)[0] for o, v in origins)
            hi = sum(v[0] * factor(code, o)[1] for o, v in origins)
            exp = trade[(code, YEAR, "exports")]
            xlo = sum(v[0] * factor(code, o)[0] for o, v in exp.items() if o != "Extra-EU total")
            xhi = sum(v[0] * factor(code, o)[1] for o, v in exp.items() if o != "Extra-EU total")
            cnlo, cnhi = cn[0] * factor(code, "China")[0], cn[0] * factor(code, "China")[1]
            rec.update({"mo_kg": (lo, hi), "mo_exports_kg": (xlo, xhi), "mo_china_kg": (cnlo, cnhi)})
        lines[code] = rec

    stages = {}
    for st in CONTENT_STAGES:
        codes = [c for c, (_, s) in LINES.items() if s == st]
        lo = sum(lines[c]["mo_kg"][0] for c in codes)
        hi = sum(lines[c]["mo_kg"][1] for c in codes)
        xlo = sum(lines[c]["mo_exports_kg"][0] for c in codes)
        xhi = sum(lines[c]["mo_exports_kg"][1] for c in codes)
        cn = sum(sum(lines[c]["mo_china_kg"]) / 2 for c in codes)
        stages[st] = {"codes": codes, "mo_kg": (lo, hi), "mo_exports_kg": (xlo, xhi), "china_mid_kg": cn,
                      "kg": sum(lines[c]["kg"] for c in codes), "exports_kg": sum(lines[c]["exports_kg"] for c in codes)}
    imp_lo = sum(s["mo_kg"][0] for s in stages.values())
    imp_hi = sum(s["mo_kg"][1] for s in stages.values())
    exp_lo = sum(s["mo_exports_kg"][0] for s in stages.values())
    exp_hi = sum(s["mo_exports_kg"][1] for s in stages.values())
    china_mid = sum(s["china_mid_kg"] for s in stages.values())
    content = {"imports": (imp_lo, imp_hi), "exports": (exp_lo, exp_hi), "net": (imp_lo - exp_hi, imp_hi - exp_lo), "net_same_scenario": (imp_lo - exp_lo, imp_hi - exp_hi),
               "china_share_mid": china_mid / ((imp_lo + imp_hi) / 2), "china_mid_kg": china_mid,
               "factors": {k: list(v) for k, v in factors.items()}, "femo_measured": {k: v[0] for k, v in femo.items()},
               "femo_other": list(femo_other), "steps": steps}

    # concentrate origins over time (the EU's mine-stage suppliers)
    conc_years = {}
    for y in YEARS:
        imp = trade[("26139000", y, "imports")]
        t = imp["Extra-EU total"][0]
        conc_years[y] = {o: v[0] / t for o, v in imp.items() if o != "Extra-EU total"}
    conc_names = ["United States", "Chile", "Peru", "Canada", "Mexico", "Armenia", "Kazakhstan", "China"]

    # member states and their own origins, concentrate and ferromolybdenum, YEAR
    def member_origins(code, importer, n=4):
        d = members[(code, YEAR, importer)]
        t = d["Extra-EU total"][0]
        return t, [(o, v[0] / t) for o, v in sorted(d.items(), key=lambda kv: -kv[1][0]) if o != "Extra-EU total"][:n]

    nl_conc = member_origins("26139000", "Netherlands")
    be_conc = member_origins("26139000", "Belgium")
    nl_femo = member_origins("72027000", "Netherlands")
    be_femo = member_origins("72027000", "Belgium")
    nl_roast = member_origins("26131000", "Netherlands")

    # monthly: powder and unwrought metal from China, and the export control of February 2025
    monthly = defaultdict(int)
    for r in rows(DATA / "eu_monthly_imports.csv"):
        if r["importer"] == "EU-27":
            monthly[(r["cn8"], r["month"], r["origin"])] += int(r["kg"])
    months = sorted({m for (_, m, _) in monthly})
    last_month = months[-1]

    def window(code, origin, a, b):
        return sum(v for (c, m, o), v in monthly.items() if c == code and o == origin and a <= m <= b)
    control = {}
    for code in ("81021000", "81029400"):
        control[code] = {
            "before": (window(code, "China", "2024-03", "2025-02"), window(code, "Extra-EU total", "2024-03", "2025-02")),
            "after": (window(code, "China", "2025-03", "2026-02"), window(code, "Extra-EU total", "2025-03", "2026-02")),
            "max_month_china_kg": max((v for (c, m, o), v in monthly.items() if c == code and o == "China" and m >= "2024-01"), default=0)}
    first_month = months[0]

    # outward processing between Belgium and Brazil
    proc = defaultdict(int)
    for r in rows(DATA / "eu_processing_trade.csv"):
        if r["member_state"] == "Belgium" and r["country"] == "Brazil" and r["procedure"] == "outward processing":
            proc[(r["cn8"], r["year"], r["flow"])] += int(r["kg"])
    be_br = {y: {"roasted_out_kg": proc.get(("26131000", y, "exports"), 0), "femo_back_kg": proc.get(("72027000", y, "imports"), 0)}
             for y in sorted({k[1] for k in proc})}

    # PRODCOM
    pc = load(DATA / "prodcom.json")["products"]
    prodcom = {}
    for code, e in pc.items():
        prodcom[code] = {"label": e["label"], "years": {y: {"kg": (v["eu27"] or {}).get("kg"), "flag": (v["eu27"] or {}).get("kg_flag"),
                                                             "base": (v["eu27"] or {}).get("kg_base"), "published": v["published"],
                                                             "confidential": v["confidential"]} for y, v in e["years"].items()}}

    # molybdenum inside imported goods (Modelled)
    g = eu_in["inside_goods"]
    new_mo = g["imoa_new_mo_2025_t"]
    base = g["stainless_share_of_first_use_2025"] * new_mo / g["world_stainless_melt_2025_t"]
    low_share = g["stainless_share_scrreen"] * new_mo / g["world_stainless_melt_2025_t"]
    with_recycled = base / (1 - g["recycled_share_stainless_2013"])
    ss = defaultdict(lambda: [0, 0])
    ss_origin = defaultdict(int)
    for r in rows(STEEL_DIR / "data" / "eu_stainless_trade.csv"):
        if r["year"] == YEAR and r["origin"] == "Extra-EU total":
            ss[r["flow"]][0] += int(r["kg"])
        if r["year"] == YEAR and r["flow"] == "imports" and r["origin"] != "Extra-EU total":
            ss_origin[r["origin"]] += int(r["kg"])
    goods = defaultdict(lambda: defaultdict(int))
    for r in rows(DATA / "eu_goods_trade.csv"):
        if r["year"] == YEAR:
            goods[r["group"]][r["flow"]] += int(r["kg"])
    hs_lo, hs_hi = g["high_speed_range"]
    tubes = goods["stainless tubes and pipes"]
    hss = goods["high-speed steel"]
    inside = {
        "stainless_factor": {"central": base, "low_share": low_share, "with_recycled": with_recycled},
        "stainless_imports_kg": ss["imports"][0], "stainless_exports_kg": ss["exports"][0],
        "stainless_mo_kg": {"central": ss["imports"][0] * base, "low": ss["imports"][0] * low_share, "high": ss["imports"][0] * with_recycled},
        "stainless_exports_mo_kg": {"central": ss["exports"][0] * base, "low": ss["exports"][0] * low_share, "high": ss["exports"][0] * with_recycled},
        "tubes_imports_kg": tubes["imports"], "tubes_mo_kg": {"central": tubes["imports"] * base, "low": tubes["imports"] * low_share, "high": tubes["imports"] * with_recycled},
        "hss_imports_kg": hss["imports"], "hss_exports_kg": hss["exports"], "hss_mo_kg": (hss["imports"] * hs_lo, hss["imports"] * hs_hi),
        "gaps": [(grp, goods[grp]["imports"], goods[grp]["exports"]) for grp in
                 ("other alloy steel (excluding stainless, high-speed and electrical steel)", "nickel alloys",
                  "supported catalysts n.e.s. and catalytic preparations", "slag, ash and residues containing metals n.e.s.")],
        "stainless_top_origins": sorted(((o, v / ss["imports"][0]) for o, v in ss_origin.items()), key=lambda kv: -kv[1])[:5],
    }
    inside["modelled_total_kg"] = (inside["stainless_mo_kg"]["low"] + inside["tubes_mo_kg"]["low"] + inside["hss_mo_kg"][0],
                                   inside["stainless_mo_kg"]["high"] + inside["tubes_mo_kg"]["high"] + inside["hss_mo_kg"][1])
    inside["share_of_direct"] = (inside["modelled_total_kg"][0] / content["imports"][1], inside["modelled_total_kg"][1] / content["imports"][0])
    inside["implied_316_share"] = (low_share / 0.03, base / 0.02, with_recycled / 0.02)

    # documented sourcing links
    sl = load(DATA / "sourcing_links.json")
    links = sl["links"]
    for l in links:
        sv = l.get("share_value")
        if sv and "share" in sv:
            d = members[(sv["cn8"], sv["year"], sv["importer"])]
            t = d["Extra-EU total"][0]
            os_ = sv["origin"] if isinstance(sv["origin"], list) else [sv["origin"]]
            got = sum(d.get(o, (0, 0))[0] for o in os_) / t
            if abs(got - sv["share"]) > 0.001:
                raise SystemExit(f"sourcing link {l['id']}: the stated share no longer matches the trade data")
        if sv and "kg" in sv and proc.get((sv["cn8"], sv["year"], sv["flow"]), 0) != sv["kg"]:
            raise SystemExit(f"sourcing link {l['id']}: the outward-processing tonnage no longer matches")
    stage_of = {"concentrate": "concentrate", "roasted concentrate (technical oxide)": "roasted", "ferromolybdenum": "ferromolybdenum",
                "chemicals": "chemicals", "metal and wire": "metal"}
    by_stage = defaultdict(list)
    for l in links:
        by_stage[stage_of[l["stage"]]].append(l)
    link_stats = {}
    for st, ls in by_stage.items():
        eu_ls = [l for l in ls if l["europe"]]
        link_stats[st] = {"links": len(eu_ls), "named": sum(1 for l in eu_ls if l["relation"] != "origin not stated"),
                          "china_supply": sum(1 for l in eu_ls if l["china"] and l["relation"] != "ownership"),
                          "china_owner": sum(1 for l in eu_ls if l["china"] and l["relation"] == "ownership"),
                          "classes": sorted({l["class"] for l in eu_ls})}
    china_links = [l for l in links if l["china"]]
    latest_china_year = max(max(int(y) for y in YEAR_RE.findall(l["period"])) for l in china_links)
    link_summary = {"total": len(links), "europe": sum(1 for l in links if l["europe"]), "china": len(china_links),
                    "china_classes": sorted({l["class"] for l in china_links}), "latest_china_period_year": latest_china_year,
                    "classes": defaultdict(int)}
    for l in links:
        link_summary["classes"][l["class"]] += 1
    link_summary["classes"] = dict(link_summary["classes"])

    # three layers, stage by stage
    m24 = world["mine"]["2024"]
    rm = eu_in["rmis"]
    unw = world["trade_by_weight"]["unwrought"]
    metal_codes = stages["metal"]["codes"]
    metal_kg = sum(lines[c]["kg"] for c in metal_codes)
    metal_cn_kg = sum(lines[c]["china_kg"] for c in metal_codes)
    chem_kg = sum(lines[c]["kg"] for c in stages["chemicals"]["codes"])
    chem_cn = sum(lines[c]["china_kg"] for c in stages["chemicals"]["codes"])
    comp = eu_in["companies"]
    layers = [
        {"stage": "Concentrate", "line": "CN 2613 90 00",
         "layer1": {"country": "China", "share": m24["ranked"][0][2], "year": 2024, "basis": "tonnes of molybdenum content mined, world total", "class": "official statistic (estimate)", "source": "USGS Mineral Commodity Summaries 2026"},
         "layer2": {"leading_origin": lines["26139000"]["top"][0][0], "leading_share_mass": lines["26139000"]["top"][0][1], "china_share_mass": lines["26139000"]["china_mass"],
                    "year": int(YEAR), "basis": "EU-27 imports from outside the EU, net mass of product, declared origin", "class": "official statistic"},
         "layer3": link_stats.get("concentrate")},
        {"stage": "Roasted concentrate (technical oxide)", "line": "CN 2613 10 00",
         "layer1": {"country": "not published by country", "share": None, "year": 2025,
                    "basis": "no statistic of roasting output by country was found; one processor, Molymet, states capacity of 207 million lb a year against world consumption of about 648 million lb",
                    "molymet_capacity_over_consumption": comp["molymet_capacity_mlb"] / comp["molymet_world_consumption_mlb"], "class": "company statement"},
         "layer2": {"leading_origin": lines["26131000"]["top"][0][0], "leading_share_mass": lines["26131000"]["top"][0][1], "china_share_mass": lines["26131000"]["china_mass"],
                    "year": int(YEAR), "basis": "EU-27 imports from outside the EU, net mass of product", "class": "official statistic"},
         "layer3": link_stats.get("roasted")},
        {"stage": "Ferromolybdenum", "line": "CN 7202 70 00",
         "layer1": {"country": "China", "share": rm["femo_shares_2021"]["China"], "year": 2021, "basis": "tonnes of ferromolybdenum produced, gross weight, world total", "class": "official compilation (RMIS, from World Mining Data)", "source": "JRC RMIS"},
         "layer2": {"leading_origin": lines["72027000"]["top"][0][0], "leading_share_mass": lines["72027000"]["top"][0][1], "china_share_mass": lines["72027000"]["china_mass"],
                    "year": int(YEAR), "basis": "EU-27 imports from outside the EU, net mass of product (same series as the steel alloying metals study)", "class": "official statistic"},
         "layer3": link_stats.get("ferromolybdenum")},
        {"stage": "Chemicals (oxides, molybdates)", "line": "CN 2825 70 00, 2841 70 00",
         "layer1": {"country": "not published by country", "share": None, "year": None, "basis": "no world statistic of molybdenum chemical output by country was found", "class": "data wall"},
         "layer2": {"leading_origin": lines["28257000"]["top"][0][0], "leading_share_mass": lines["28257000"]["top"][0][1], "china_share_mass": chem_cn / chem_kg,
                    "year": int(YEAR), "basis": "EU-27 imports from outside the EU, net mass; leading origin for oxides, China for both lines", "class": "official statistic"},
         "layer3": link_stats.get("chemicals")},
        {"stage": "Metal and wire", "line": "CN 8102 10, 94, 95, 96, 99",
         "layer1": {"country": "China", "share": unw["china_export_share"], "year": world["trade_year"], "basis": "share of world exports of unwrought metal by weight (no output statistic found); EU wire case: Chinese wire capacity about 3,500 t a year", "class": "official statistic (trade) and party statement to a regulator"},
         "layer2": {"leading_origin": "China (unwrought metal)", "leading_share_mass": lines["81029400"]["china_mass"], "china_share_mass": metal_cn_kg / metal_kg,
                    "year": int(YEAR), "basis": "EU-27 imports from outside the EU, net mass; China's share of unwrought metal and of the five metal lines together", "class": "official statistic"},
         "layer3": link_stats.get("metal")},
    ]

    # the EU's reference sources, compared with this page
    sc = eu_in["scrreen"]
    c1920 = {o: (conc_years["2019"].get(o, 0) + conc_years["2020"].get(o, 0)) / 2 for o in ("United States", "Chile", "Peru", "Canada")}
    net_conc_1920 = []
    for y in ("2019", "2020"):
        i_ = tot("26139000", y)[0]
        x_ = tot("26139000", y, "exports")[0]
        net_conc_1920.append(((i_ - x_) * factors["26139000"][0], (i_ - x_) * factors["26139000"][1]))
    net_conc_mo = (sum(a for a, _ in net_conc_1920) / 2, sum(b for _, b in net_conc_1920) / 2)
    stage2_codes = ["26131000", "72027000", "28257000", "81021000", "81029400"]

    def value_shares(year):
        agg = defaultdict(int)
        for c in stage2_codes:
            for o, v in trade[(c, year, "imports")].items():
                agg[o] += v[1]
        t = agg.pop("Extra-EU total")
        return {o: v / t for o, v in agg.items()}
    st2_25 = value_shares(YEAR)
    st2_1920 = {o: (value_shares("2019").get(o, 0) + value_shares("2020").get(o, 0)) / 2 for o in ("Chile", "United Kingdom", "South Korea", "United States")}
    r_tm = rm["trade_2613_10_imports_kt"]
    roast_value = {y: tot("26131000", y) for y in ("2024", "2025")}
    crosscheck = {
        "conc_sources_1920": c1920, "conc_sources_2025": {o: conc_years[YEAR].get(o, 0) for o in ("United States", "Chile", "Peru", "Canada")},
        "net_conc_mo_1920_kg": net_conc_mo, "stage2_value_2025": {o: st2_25.get(o, 0) for o in ("Chile", "United Kingdom", "South Korea", "United States")},
        "stage2_value_1920": st2_1920, "roasted_2024_2025": {y: {"kg": v[0], "eur": v[1], "rmis_kt": r_tm[y], "rmis_meur": rm["trade_2613_10_imports_meur"][y]} for y, v in roast_value.items()},
        "powder_imports_2021_kg": tot("81021000", "2021")[0],
        "femo_eu_2021_t": sum(rm["femo_eu_2021_t"].values()),
        "femo_eu_2021_share": sum(rm["femo_eu_2021_t"].values()) / rm["femo_world_2021_t"],
        "prodcom_femo_2021_kg": prodcom["24101275"]["years"]["2021"]["kg"],
    }

    rx = defaultdict(int)
    for r in rows(DATA / "eu_exports_by_member_state.csv"):
        if r["cn8"] == "26131000" and r["year"] == YEAR:
            rx[r["exporter"]] += int(r["kg"])
    roasted_x_benl = (rx["Belgium"] + rx["Netherlands"]) / sum(rx.values())
    if abs(sum(rx.values()) - lines["26131000"]["exports_kg"]) > max(1000, 0.002 * lines["26131000"]["exports_kg"]) or roasted_x_benl < 0.8:
        raise SystemExit("molybdenum page text no longer matches the European data: Belgium and the Netherlands no longer declare most roasted-concentrate exports")
    europe = {"year": int(YEAR), "first_year": int(FIRST), "lines": lines, "stages": stages, "content": content, "roasted_exports_be_nl": roasted_x_benl,
              "conc_years": conc_years, "conc_names": conc_names,
              "member_origins": {"nl_conc": nl_conc, "be_conc": be_conc, "nl_femo": nl_femo, "be_femo": be_femo, "nl_roast": nl_roast},
              "control": control, "months": [first_month, last_month], "be_br": be_br, "prodcom": prodcom, "inside": inside,
              "links": link_summary, "link_stats": link_stats, "layers": layers, "crosscheck": crosscheck,
              "versions": load(DATA / "pull_versions.json")}
    checks(europe, eu_in, world)
    return europe, sl


def checks(e, eu_in, world):
    L, S, C = e["lines"], e["stages"], e["content"]
    ok = [
        (all(L[c]["china_mass"] < 0.01 for c in ("26139000", "26131000", "72027000", "28257000")),
         "China's share of EU imports of concentrate, roasted concentrate, ferromolybdenum or oxides has reached 1%"),
        (L["81029400"]["china_mass"] > 0.9, "China no longer supplies more than 90% of EU imports of unwrought metal"),
        ([o for o, *_ in L["26139000"]["top"][:2]] == ["United States", "Chile"], "the two leading origins of EU concentrate imports have changed"),
        (L["26139000"]["series_kg"]["2019"] and e["conc_years"]["2019"]["United States"] > 0.55 > e["conc_years"][YEAR]["United States"] > 0.3,
         "the United States' share of EU concentrate imports no longer fell from over 55% in 2019 to between 30% and 55%"),
        (sum(s for m, s in L["26139000"]["members"][:2]) > 0.99 and L["26139000"]["members"][0][0] == "Netherlands",
         "the Netherlands and Belgium no longer take over 99% of EU concentrate imports"),
        (C["china_share_mid"] < 0.01, "China's share of the molybdenum content of EU imports is no longer under 1%"),
        (0.45 * C["imports"][1] < C["net"][0], "net imports no longer exceed 45% of gross imports in content"),
        (L["72027000"]["top"][0][0] == "South Korea" and L["72027000"]["top"][1][0] == "United Kingdom",
         "South Korea and the United Kingdom are no longer the two leading origins of EU ferromolybdenum imports"),
        (L["26131000"]["exports_kg"] > 0.8 * L["26131000"]["kg"], "EU exports of roasted concentrate are no longer close to its imports"),
        (e["inside"]["share_of_direct"][1] < 0.2, "the modelled molybdenum inside stainless and high-speed steel is no longer under a fifth of direct imports"),
        (e["control"]["81021000"]["max_month_china_kg"] < 5000, "monthly powder imports from China have exceeded 5 tonnes"),
        (e["links"]["latest_china_period_year"] <= 2021, "a link naming a Chinese supplier now covers a period after 2021"),
        (all(v["roasted_out_kg"] > 0 and v["femo_back_kg"] > 0 for y, v in e["be_br"].items() if y in ("2023", "2024", "2025")),
         "the Belgium-Brazil outward-processing flows are no longer recorded in both directions in 2023 to 2025"),
        (e["layers"][2]["layer1"]["share"] > 0.8, "China's share of world ferromolybdenum output in RMIS is no longer above 80%"),
        (all(e["conc_years"][YEAR].get(o, 0) > e["conc_years"][FIRST].get(o, 0) for o in ("Chile", "Armenia", "Kazakhstan")),
         "Chile, Armenia and Kazakhstan no longer all hold larger shares of EU concentrate imports than in 2019"),
        (S["roasted"]["mo_exports_kg"][0] > 0.5 * C["exports"][1], "roasted concentrate is no longer most of the molybdenum the EU exports"),
        (S["metal"]["china_mid_kg"] > 0.9 * C["china_mid_kg"], "the metal lines no longer carry almost all of China's share of EU imports"),
        ([o for o, *_ in L["72027000"]["top"][:4]] == ["South Korea", "United Kingdom", "Brazil", "Armenia"],
         "the four leading origins of EU ferromolybdenum imports have changed"),
        (e["links"]["china_classes"] == ["regulator's finding"], "a link naming China is no longer a regulator's finding"),
        (abs(eu_in["rmis"]["byproduct_split_2021"]["copper"] - world["byproduct"]["modelled_world_byproduct_share_2024"][0]) < 0.05,
         "the reference sources' 60% by-product share is no longer at the low end of the modelled range"),
        (e["be_br"][YEAR]["femo_back_kg"] > 0.5 * dict((o, s) for o, s, _ in L["72027000"]["top"])["Brazil"] * L["72027000"]["kg"],
         "most of Brazil's ferromolybdenum is no longer declared under outward processing"),
        (dict(L["72027000"]["uv_by_origin"])["Brazil"] < 0.5 * L["72027000"]["eur_per_kg"], "Brazil's ferromolybdenum unit value is no longer below half the average"),
        (all(0.85 <= u / L["26139000"]["eur_per_kg"] <= 1.15 for _, u in L["26139000"]["uv_by_origin"]),
         "the unit values of the main concentrate origins are no longer within 15% of the average"),
        (e["prodcom"]["07291925"]["years"]["2024"]["kg"] < eu_in["companies"]["molymet_ghent_roasting_mlb"] * 1e6 / eu_in["companies"]["lb_per_t"] * 1000 / 2,
         "PRODCOM roasted concentrate is no longer far below the Ghent roaster's capacity"),
        (e["crosscheck"]["powder_imports_2021_kg"] == 101169, "EU powder imports in 2021 no longer equal the factsheet's figure read as kilograms"),
    ]
    for good, message in ok:
        if not good:
            raise SystemExit("molybdenum page text no longer matches the European data: " + message)


# ---------------------------------------------------------------------------------------------------------------
# World data (as reviewed on 29 November 2026)
# ---------------------------------------------------------------------------------------------------------------
def evaluate(inputs):
    mp = inputs["mine_production"]
    mine = {}
    for year in ("2024", "2025"):
        table = mp[year]
        rows, world = table["rows"], table["world"]
        if abs(sum(rows.values()) / world - 1) > 0.01:
            raise SystemExit(f"molybdenum {year}: the country rows do not add to the published world total")
        ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
        mine[year] = {"world": world, "ranked": [(k, rows[k], rows[k] / world) for k in ranked],
                      "top_five_share": sum(rows[k] for k in ranked[:5]) / world,
                      "byproduct_only_t": world - rows["China"] - rows["United States"],
                      "byproduct_only_share": (world - rows["China"] - rows["United States"]) / world}
    m24 = mp["2024"]["rows"]
    w24 = mp["2024"]["world"]
    first = inputs["first_estimate_of_2024"]

    # Modelled: world by-product share in 2024 under two stated assumptions (see the page)
    bp = inputs["byproduct"]
    us_bp = bp["us_split_2019"]["byproduct"]
    low = (mine["2024"]["byproduct_only_t"] + us_bp * m24["United States"]) / w24
    high = low + 0.5 * m24["China"] / w24
    imoa_world_2024_t = sum(inputs["industry_estimates"]["imoa_chart_readings_million_lb"]["production"]["2024"].values()) * LB_T * 1000
    low_on_imoa_total = (mine["2024"]["byproduct_only_t"] + us_bp * m24["United States"]) / imoa_world_2024_t
    byproduct = {"only_byproduct_countries_share_2024": mine["2024"]["byproduct_only_share"],
                 "only_byproduct_countries_t_2024": mine["2024"]["byproduct_only_t"],
                 "americas_share_of_byproduct_only_countries": sum(m24[c] for c in ("Peru", "Chile", "Mexico", "Canada")) / mine["2024"]["byproduct_only_t"],
                 "modelled_world_byproduct_share_2024": [low, high],
                 "modelled_lower_end_on_industry_total_2024": low_on_imoa_total,
                 "assumptions": "US split of 2019 (70% by-product) applied to 2024; China's by-product output between none and half of its total"}

    ie = inputs["industry_estimates"]
    rd = ie["imoa_chart_readings_million_lb"]
    imoa = {}
    for year in ("2024", "2025"):
        prod, use = rd["production"][year], rd["use"][year]
        imoa[year] = {"world_t": sum(prod.values()) * LB_T * 1000, "china_t": prod["China"] * LB_T * 1000,
                      "china_share": prod["China"] / sum(prod.values()),
                      "use_world_t": sum(use.values()) * LB_T * 1000, "use_china_t": use["China"] * LB_T * 1000,
                      "use_china_share": use["China"] / sum(use.values())}
    an = ie["antaike_via_cmoc_2025"]
    antaike = {"china_share": an["china_output_kt"] / an["world_output_kt"], "china_use_share": an["china_consumption_kt"] / an["world_consumption_kt"]}
    fu = ie["first_use_2025"]
    uses = {"steels": fu["Engineering steels"] + fu["Stainless steels"] + fu["Tool steels"],
            "steels_and_foundries": fu["Engineering steels"] + fu["Stainless steels"] + fu["Tool steels"] + fu["Foundries"]}
    china_gap_t = [imoa["2024"]["china_t"] - m24["China"], imoa["2025"]["china_t"] - mp["2025"]["rows"]["China"],
                   an["china_output_kt"] * 1000 - mp["2025"]["rows"]["China"]]
    wmd = ie["wmd2026"]
    if abs(wmd["china_t"] / wmd["world_t"] * 100 - wmd["china_share_printed_pct"]) > 0.01 or not (m24["China"] < wmd["china_t"] < imoa["2024"]["china_t"]):
        raise SystemExit("molybdenum page text no longer matches the data: World Mining Data no longer lies between USGS and the industry figure for 2024")

    # trade by weight
    tn = load(TONNAGE)
    year, base = str(tn["years"][-1]), str(tn["years"][0])
    trade = {}
    for key in PRODUCTS:
        now = tn["by_year"][year][key]
        world, imp = now["world"], now["importers"]
        leader = now["world_leader"]
        cn_x = next((t["share"] for t in world["top"] if t["name"] == "China"), None)
        cn_m = next((t["share"] for t in imp["top"] if t["name"] == "China"), None)
        named = tn["named_countries"][year]["China"][key]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
            top = rec["top"][0] if rec["top"] else None
            markets[market] = {"tonnes": rec["tonnes"], "from_world_leader": None if own else rec["share_from_world_leader"],
                               "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                               "suppliers": [(t["name"], t["share"]) for t in rec["top"]]}
        trade[key] = {"label": tn["products"][key]["label"], "stage": tn["products"][key]["stage"], "codes": tn["products"][key]["codes"],
                      "world_tonnes": world["tonnes"], "leader": leader, "leader_share": world["top"][0]["share"],
                      "top_exporters": [(t["name"], t["share"]) for t in world["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in imp["top"]],
                      "china_export_share": named["exports_t"] / world["tonnes"], "china_import_share": named["imports_t"] / world["tonnes"],
                      "china_exports_t": named["exports_t"], "china_imports_t": named["imports_t"], "markets": markets}
        if cn_x is not None and abs(cn_x - trade[key]["china_export_share"]) > 0.001:
            raise SystemExit(f"{key}: China's export share differs between the two blocks of the tonnage file")
    nc, ncb = tn["named_countries"][year], tn["named_countries"][base]
    sup = tn["suppliers_of_named_importers"]["countries"]

    def share_of(rec, name):
        return next((t["share"] for t in rec["top"] if t["name"] == name), 0.0)

    flows = {
        "china_conc_imports_t": {base: ncb["China"]["concentrate"]["imports_t"], year: nc["China"]["concentrate"]["imports_t"]},
        "china_conc_from": [(t["name"], t["share"]) for t in sup["China"]["concentrate"]["top"]],
        "chile_conc_imports_t": nc["Chile"]["concentrate"]["imports_t"], "chile_conc_from_peru": share_of(sup["Chile"]["concentrate"], "Peru"),
        "chile_share_of_conc_imports": nc["Chile"]["concentrate"]["imports_t"] / trade["concentrate"]["world_tonnes"],
        "korea_conc_imports_t": nc["South Korea"]["concentrate"]["imports_t"], "korea_roasted_imports_t": nc["South Korea"]["roasted"]["imports_t"],
        "korea_femo_exports_t": nc["South Korea"]["ferromolybdenum"]["exports_t"],
        "korea_roasted_from": [(t["name"], t["share"]) for t in sup["South Korea"]["roasted"]["top"]],
        "nl_conc_imports_t": nc["Netherlands"]["concentrate"]["imports_t"], "nl_conc_from_us": share_of(sup["Netherlands"]["concentrate"], "United States"),
        "nl_roasted_exports_t": nc["Netherlands"]["roasted"]["exports_t"],
        "uk_roasted_imports_t": nc["United Kingdom"]["roasted"]["imports_t"], "uk_roasted_from_us": share_of(sup["United Kingdom"]["roasted"], "United States"),
        "uk_femo_exports_t": nc["United Kingdom"]["ferromolybdenum"]["exports_t"],
        "belgium_conc_imports_t": nc["Belgium"]["concentrate"]["imports_t"], "belgium_femo_exports_t": nc["Belgium"]["ferromolybdenum"]["exports_t"],
    }
    # the molybdenum content of US imports of unroasted concentrate in 2023, applied to Australia's recorded exports
    c23 = inputs["processing"]["us_imports_2023_content"]
    unroasted_content = c23["unroasted_mo_t"] / c23["unroasted_gross_t"]
    aus_x = next(t["tonnes"] for t in tn["by_year"][year]["concentrate"]["world"]["top"] if t["name"] == "Australia")
    flows["australia_conc_exports_t"] = aus_x
    flows["australia_mo_in_exports_over_mine"] = aus_x * unroasted_content / m24["Australia"]
    flows["unroasted_content_us_2023"] = unroasted_content
    flows["roasted_content_us_2023"] = c23["roasted_mo_t"] / c23["roasted_gross_t"]

    # the published steel study: its ferromolybdenum figures must be the same as this page's
    steel = load(STEEL)["results"]
    sf = steel["trade_by_weight"]["ferromolybdenum"]
    fm = trade["ferromolybdenum"]
    if (sf["leader"], round(sf["leader_share"], 4), sf["world_tonnes"]) != (fm["leader"], round(fm["leader_share"], 4), fm["world_tonnes"]):
        raise SystemExit("ferromolybdenum trade no longer matches the steel alloying metals study")
    if abs(steel["mine_2024"]["molybdenum"]["leader_share"] - m24["China"] / w24) > 1e-9:
        raise SystemExit("China's 2024 mine share no longer matches the steel alloying metals study")
    sc = steel["contained_metal_2024"]["ferromolybdenum"]
    steel_contained = {"contained_t": sc["contained_t"], "contained_over_mine_output": sc["contained_over_mine_output"],
                       "leader_contained_share": sc["exporters"][0]["contained_share"], "measured_share": sc["share_of_tonnage_with_measured_content"]}

    # ferromolybdenum exporters among the eight largest that mined under 1,000 tonnes in 2024 (none, for countries USGS does not list)
    femo_nonmining = [(n, s) for n, s in trade["ferromolybdenum"]["top_exporters"] if m24.get(n, 0) < 1000]
    flows["femo_nonmining_top8"] = femo_nonmining
    flows["femo_nonmining_top8_share"] = sum(s for _, s in femo_nonmining)
    cn24 = m24["China"] / w24
    tr, cc, ro, un, pw = trade["ferromolybdenum"], trade["concentrate"], trade["roasted"], trade["unwrought"], trade["powder"]
    checks = [
        (mine["2024"]["ranked"][0][0] == "China" and 0.385 <= cn24 < 0.395, "China's share of 2024 mine output is no longer 39%"),
        (first["China"] / first["world"] > cn24, "the first USGS estimate of China's 2024 output is no longer higher than the revised one"),
        (0.475 <= mine["2024"]["byproduct_only_share"] < 0.485, "the share of countries with by-product output only is no longer 48%"),
        (0.5 < low < high, "the modelled by-product share no longer starts above one half"),
        (byproduct["americas_share_of_byproduct_only_countries"] > 0.5, "most by-product-only output is no longer in the Americas"),
        (low_on_imoa_total >= 0.495, "on the industry total the lower end of the by-product range has fallen below one half"),
        (mine["2025"]["top_five_share"] > 0.895, "the five largest producers no longer hold 90% of the 2025 estimate"),
        (imoa["2024"]["china_share"] - cn24 > 0.04 and antaike["china_share"] - mp["2025"]["rows"]["China"] / mp["2025"]["world"] > 0.04,
         "the industry figures for China are no longer clearly higher than the USGS ones"),
        (min(china_gap_t) > m24["Mexico"], "the gap between the estimates of China's output is no longer larger than Mexico's output"),
        (abs(sum(rd["use"]["2025"].values()) / ie["imoa_use_2025_printed"]["million_lb"] - 1) < 0.015,
         "the chart readings no longer reproduce the association's printed total for 2025 use"),
        (all(imoa[y]["use_china_t"] > imoa[y]["china_t"] for y in ("2024", "2025")) and an["china_consumption_kt"] > an["china_output_kt"],
         "China no longer uses more molybdenum than it produces on the industry figures"),
        (abs(sum(fu.values()) - 1) < 0.005, "the first-use shares do not add to 100%"),
        (cc["leader"] == "Peru" and cc["top_importers"][0][0] == "China" and 0.255 <= cc["china_import_share"] < 0.265,
         "Peru no longer leads concentrate exports, or China's 26% of concentrate imports has changed"),
        (flows["china_conc_imports_t"][year] > 3 * flows["china_conc_imports_t"][base], "China's concentrate imports no longer rose more than threefold"),
        (cc["china_export_share"] < 0.01 and tr["china_export_share"] < 0.05 and ro["china_export_share"] < 0.1,
         "China's export shares of concentrate, roasted concentrate or ferromolybdenum have risen past the page's wording"),
        (tr["leader"] == "South Korea" and 0.275 <= tr["leader_share"] < 0.285 and m24["South Korea"] / w24 < 0.005,
         "South Korea's 28% of ferromolybdenum exports, or its small mine output, has changed"),
        (ro["leader"] == "Chile" and [n for n, _ in ro["top_exporters"][:3]] == ["Chile", "United States", "Netherlands"],
         "the three leading exporters of roasted concentrate have changed"),
        (flows["chile_conc_from_peru"] > 0.8 and flows["nl_conc_from_us"] > 0.7 and flows["uk_roasted_from_us"] > 0.8,
         "the supplier shares quoted for Chile, the Netherlands or the United Kingdom have changed"),
        (un["leader"] == "China" and un["leader_share"] > 0.6 and un["markets"]["Japan"]["from_world_leader"] > 0.95
         and un["markets"]["India"]["from_world_leader"] > 0.95, "China's lead in unwrought molybdenum metal has changed"),
        (pw["leader"] == "Germany" and pw["top_exporters"][1][0] == "China" and pw["markets"]["United States"]["largest_supplier"] == "China"
         and pw["markets"]["United States"]["largest_supplier_share"] > 0.8, "the molybdenum powder reading has changed"),
        (len(femo_nonmining) == 6 and len(trade["ferromolybdenum"]["top_exporters"]) == 8 and flows["femo_nonmining_top8_share"] > 0.5,
         "six of the eight largest ferromolybdenum exporters no longer mine little or none"),
        (flows["australia_mo_in_exports_over_mine"] > 3, "Australia's recorded concentrate exports no longer exceed three times its mine output in content"),
        (tr["markets"]["United States"]["largest_supplier"] == "Chile" and cc["markets"]["United States"]["largest_supplier"] == "Peru"
         and ro["markets"]["Japan"]["largest_supplier"] == "Chile" and tr["markets"]["India"]["largest_supplier"] == "Thailand",
         "the largest suppliers named for the United States, Japan or India have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("molybdenum page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "byproduct": byproduct, "industry": {"imoa": imoa, "antaike": antaike},
            "china_estimate_gap_t": china_gap_t, "first_use": uses, "trade_by_weight": trade, "flows": flows, "steel_contained_ferromolybdenum": steel_contained}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_china(r):
    """China's share at each stage, 2024: output and use (navy), exports (teal), imports (amber)."""
    t, imoa = r["trade_by_weight"], r["industry"]["imoa"]["2024"]
    items = [("Mine output, USGS", r["mine"]["2024"]["ranked"][0][2], NAVY),
             ("Output, association chart", imoa["china_share"], NAVY),
             ("Use, association chart", imoa["use_china_share"], NAVY),
             ("Exports: concentrate", t["concentrate"]["china_export_share"], TEAL),
             ("Exports: roasted concentrate", t["roasted"]["china_export_share"], TEAL),
             ("Exports: ferromolybdenum", t["ferromolybdenum"]["china_export_share"], TEAL),
             ("Exports: oxides", t["oxides"]["china_export_share"], TEAL),
             ("Exports: powder", t["powder"]["china_export_share"], TEAL),
             ("Exports: unwrought metal", t["unwrought"]["china_export_share"], TEAL),
             ("Imports: concentrate", t["concentrate"]["china_import_share"], AMBER),
             ("Imports: ferromolybdenum", t["ferromolybdenum"]["china_import_share"], AMBER)]
    left, plot, bar, step = 190, 280, 14, 21
    body, y = [], 8
    for label, v, colour in items:
        w = max(v * plot, 1.0)
        rr = min(3, w / 2)
        d = f"M{left} {y}h{w - rr:.1f}a{rr} {rr} 0 0 1 {rr} {rr}v{bar - 2 * rr:.1f}a{rr} {rr} 0 0 1 -{rr} {rr}h-{w - rr:.1f}z"
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    f'<path d="{d}" fill="{colour}"><title>{escape(label)}: China {pct(v)}, 2024</title></path>'
                    f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{escape(pct(v))}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share of molybdenum output, use, exports and imports, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="4" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render_world(inputs, r):
    src = inputs["sources"]
    mp, bp, ie, pr, us, ex, un, usa = (inputs[k] for k in ("mine_production", "byproduct", "industry_estimates", "processing", "uses",
                                                          "export_control", "uses", "united_states"))
    mine, t, fl, imoa, an = r["mine"], r["trade_by_weight"], r["flows"], r["industry"]["imoa"], ie["antaike_via_cmoc_2025"]
    y, b = r["trade_year"], r["base_year"]

    def q(text):
        return escape(text, quote=False)

    def kt(v):
        return f"{v / 1000:,.0f}"

    m24, m25 = mp["2024"]["rows"], mp["2025"]["rows"]
    mine_rows = [row(c, [f"{v:,}", pct(s), f"{m25[c]:,}"]) for c, v, s in mine["2024"]["ranked"] if v >= 1000]
    small = [c for c, v, s in mine["2024"]["ranked"] if v < 1000]
    first = inputs["first_estimate_of_2024"]
    est = [("USGS, 2026 edition", "2024", m24["China"], mp["2024"]["world"], m24["China"] / mp["2024"]["world"], False),
           ("USGS, 2025 edition (first estimate)", "2024", first["China"], first["world"], first["China"] / first["world"], False),
           ("Industry association, read from its chart", "2024", imoa["2024"]["china_t"], imoa["2024"]["world_t"], imoa["2024"]["china_share"], True),
           ("World Mining Data 2026 (Austria, Federal Ministry of Finance); reported figure, national statistics", "2024",
            inputs["industry_estimates"]["wmd2026"]["china_t"], inputs["industry_estimates"]["wmd2026"]["world_t"],
            inputs["industry_estimates"]["wmd2026"]["china_t"] / inputs["industry_estimates"]["wmd2026"]["world_t"], False),
           ("USGS, 2026 edition (estimate)", "2025", m25["China"], mp["2025"]["world"], m25["China"] / mp["2025"]["world"], False),
           ("Industry association, read from its chart", "2025", imoa["2025"]["china_t"], imoa["2025"]["world_t"], imoa["2025"]["china_share"], True),
           ("Chinese consultancy, quoted in a company report", "2025", an["china_output_kt"] * 1000, an["world_output_kt"] * 1000,
            r["industry"]["antaike"]["china_share"], True)]
    est_rows = [row(s, [yr, f"about {round(c, -3):,.0f}" if approx else f"{c:,.0f}", f"about {round(w, -3):,.0f}" if approx else f"{w:,.0f}",
                        ("about " if approx else "") + pct(sh)]) for s, yr, c, w, sh, approx in est]

    def cell(p, market):
        m = p["markets"][market]
        if m["largest_supplier"] is None:
            return "none recorded"
        text = "own exporter" if m["from_world_leader"] is None else pct(m["from_world_leader"])
        if m["largest_supplier"] != p["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        if m["tonnes"] < SMALL:
            text += " †"
        return text

    product_rows = [row(t[k]["label"], [kt(t[k]["world_tonnes"]) if t[k]["world_tonnes"] >= 10000 else f'{t[k]["world_tonnes"] / 1000:,.1f}',
                                        f'{t[k]["top_exporters"][0][0]} {pct(t[k]["top_exporters"][0][1])}',
                                        f'{t[k]["top_exporters"][1][0]} {pct(t[k]["top_exporters"][1][1])}',
                                        pct(t[k]["china_export_share"]), pct(t[k]["china_import_share"])]) for k in PRODUCTS]
    market_rows = [row(t[k]["label"], [f'{t[k]["leader"]} {pct(t[k]["leader_share"])}'] + [cell(t[k], m) for m in MARKETS]) for k in MARKET_PRODUCTS]
    fu = ie["first_use_2025"]
    use_rows = [row(k, [pct(v)]) for k, v in sorted(fu.items(), key=lambda kv: -kv[1])]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"].replace("Rep. of Korea", "South Korea")} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    def span(pair, f):
        a, c = f(pair[0]), f(pair[1])
        return a if a == c else f"{a} to {c}"

    cc, ro, fm, ox, mb, pw, unw = (t[k] for k in ("concentrate", "roasted", "ferromolybdenum", "oxides", "molybdates", "powder", "unwrought"))
    kr_from = dict(fl["korea_roasted_from"])
    nl_rank = [n for n, _ in ro["top_exporters"]].index("Netherlands") + 1
    sc = r["steel_contained_ferromolybdenum"]
    am = next(s for n, s in fm["top_exporters"] if n == "Armenia")
    uk = next(s for n, s in fm["top_exporters"] if n == "United Kingdom")
    values = {
        "title": escape(TITLE), "trade_year": y, "base_year": b,
        "mine_rows": "\n".join(mine_rows), "small_producers": escape(", ".join(small)), "est_rows": "\n".join(est_rows),
        "product_rows": "\n".join(product_rows), "market_rows": "\n".join(market_rows), "use_rows": "\n".join(use_rows),
        "chart_china": chart_china(r), "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "q_roasted_grade": q(pr["roasted_grade"]), "q_to_femo": q(pr["to_ferromolybdenum"]), "q_femo_grade": q(pr["ferromolybdenum_grade"]),
        "q_to_chem": q(pr["to_chemicals"]), "q_rhenium": q(pr["rhenium"]), "q_marketed": q(pr["marketed"]), "q_us_roasting": q(pr["us_roasting"]),
        "q_nl": q(pr["netherlands"]), "q_mox_use": q(pr["mox_use_us_2019"]),
        "femo_nonmining": pct(fl["femo_nonmining_top8_share"]), "bp_low_imoa": pct(r["byproduct"]["modelled_lower_end_on_industry_total_2024"]), "q_armenia": q(pr["armenia_2019"]),
        "cn_mine": pct(mine["2024"]["ranked"][0][2]), "world_2024": f'{mp["2024"]["world"]:,}', "world_2025": f'{mp["2025"]["world"]:,}',
        "cn_2024_t": f'{m24["China"]:,}', "cn_2025_t": f'{m25["China"]:,}', "first_cn": f'{first["China"]:,}', "first_world": f'{first["world"]:,}',
        "top5_2025": pct(mine["2025"]["top_five_share"]), "q_top5": q(mp["top_five_2025_quote"]), "q_revision": q(mp["revision_note"]),
        "imoa_cn_2024_kt": kt(imoa["2024"]["china_t"]), "imoa_world_2024_kt": kt(imoa["2024"]["world_t"]), "imoa_cn_share_2024": pct(imoa["2024"]["china_share"]),
        "imoa_cn_share_2025": pct(imoa["2025"]["china_share"]), "an_cn_kt": an["china_output_kt"], "an_world_kt": an["world_output_kt"],
        "an_cn_share": pct(r["industry"]["antaike"]["china_share"]), "gap_imoa24": kt(r["china_estimate_gap_t"][0]), "gap_imoa25": kt(r["china_estimate_gap_t"][1]), "gap_an25": kt(r["china_estimate_gap_t"][2]),
        "wmd_cn": f'{inputs["industry_estimates"]["wmd2026"]["china_t"]:,}', "wmd_w": f'{inputs["industry_estimates"]["wmd2026"]["world_t"]:,}',
        "wmd_cn_s": f'{inputs["industry_estimates"]["wmd2026"]["china_share_printed_pct"]:.1f}%',
        "wmd_gap": f'{inputs["industry_estimates"]["wmd2026"]["china_t"] - m24["China"]:,}', "s_wmd2026": link(inputs["sources"], "wmd2026", "World Mining Data 2026"),
        "mx_t": f'{m24["Mexico"]:,}', "q_cn_incons": q(bp["china_inconsistent_2019"]), "q_imoa_basis": q(ie["imoa_basis"]), "q_imoa_use_basis": q(ie["imoa_use_basis"]),
        "q_classes": q(bp["usgs_classes"]), "q_coproduct": q(bp["imoa_coproduct"]), "q_byproduct": q(bp["usgs_2026"]),
        "bp_only": pct(r["byproduct"]["only_byproduct_countries_share_2024"]), "bp_only_t": f'{r["byproduct"]["only_byproduct_countries_t_2024"]:,}',
        "bp_americas": pct(r["byproduct"]["americas_share_of_byproduct_only_countries"]),
        "q_us_mines": q(bp["us_mines_2025"]), "us_bp": pct(bp["us_split_2019"]["byproduct"]), "q_china_primary": q(bp["china_2019"]),
        "q_cmoc_primary": q(bp["cmoc_primary"]), "q_cmoc_capacity": q(bp["cmoc_capacity"]), "q_chile": q(bp["chile_2019"]), "q_resources": q(bp["resources_2026"]),
        "cmoc_t": f'{bp["cmoc_output_t"]["2025"]:,}',
        "bp_low": pct(r["byproduct"]["modelled_world_byproduct_share_2024"][0]), "bp_high": pct(r["byproduct"]["modelled_world_byproduct_share_2024"][1]),
        "conc_t": kt(cc["world_tonnes"]), "conc_lead": pct(cc["leader_share"]), "cn_conc_imp": pct(cc["china_import_share"]),
        "cn_conc_x": pct(cc["china_export_share"]), "cn_roast_x": pct(ro["china_export_share"]), "cn_femo_x": pct(fm["china_export_share"]),
        "cn_unw_x": pct(unw["china_export_share"]), "unw_t": f'{unw["world_tonnes"]:,}',
        "cl_conc_imp": pct(fl["chile_share_of_conc_imports"]), "cl_conc_imp_t": f'{fl["chile_conc_imports_t"]:,}', "cl_from_pe": pct(fl["chile_conc_from_peru"]),
        "roast_lead": pct(ro["leader_share"]), "roast_us": pct(ro["top_exporters"][1][1]), "nl_roast": pct(ro["top_exporters"][2][1]),
        "nl_rank": {1: "first", 2: "second", 3: "third"}[nl_rank], "nl_conc_imp_t": f'{fl["nl_conc_imports_t"]:,}', "nl_from_us": pct(fl["nl_conc_from_us"]),
        "be_conc_imp_t": f'{fl["belgium_conc_imports_t"]:,}', "be_femo_x_t": f'{fl["belgium_femo_exports_t"]:,}',
        "kr_mine_t": f'{m24["South Korea"]:,}', "femo_lead": pct(fm["leader_share"]), "kr_femo_x_t": f'{fl["korea_femo_exports_t"]:,}',
        "kr_conc_imp_t": f'{fl["korea_conc_imports_t"]:,}', "kr_roast_imp_t": f'{fl["korea_roasted_imports_t"]:,}',
        "kr_roast_mx": pct(kr_from["Mexico"]), "kr_roast_cn": pct(kr_from["China"]), "kr_roast_cl": pct(kr_from["Chile"]),
        "uk_femo": pct(uk), "uk_roast_imp_t": f'{fl["uk_roasted_imports_t"]:,}', "uk_from_us": pct(fl["uk_roasted_from_us"]), "am_femo": pct(am),
        "femo_t": kt(fm["world_tonnes"]), "kr_cont": span(sc["leader_contained_share"], pct), "femo_cont": span(sc["contained_t"], kt),
        "femo_cont_mine": span(sc["contained_over_mine_output"], pct),
        "ox_lead": pct(ox["leader_share"]), "mb_lead": pct(mb["leader_share"]),
        "us_conc_pe": pct(cc["markets"]["United States"]["largest_supplier_share"]), "us_roast_mx": pct(ro["markets"]["United States"]["largest_supplier_share"]),
        "us_femo_cl": pct(fm["markets"]["United States"]["largest_supplier_share"]), "us_femo_kr": pct(fm["markets"]["United States"]["from_world_leader"]),
        "us_is_femo_cl": pct(usa["import_sources_2021_2024"]["ferromolybdenum"]["Chile"]), "us_is_conc_pe": pct(usa["import_sources_2021_2024"]["ore_and_concentrates"]["Peru"]),
        "eu_femo_kr": pct(fm["markets"]["European Union"]["from_world_leader"]),
        "eu_femo_uk": pct(dict(fm["markets"]["European Union"]["suppliers"])["United Kingdom"]),
        "eu_conc_us": pct(cc["markets"]["European Union"]["largest_supplier_share"]),
        "jp_roast_t": f'{ro["markets"]["Japan"]["tonnes"]:,}', "jp_roast_cl": pct(ro["markets"]["Japan"]["from_world_leader"]),
        "in_femo_th": pct(fm["markets"]["India"]["largest_supplier_share"]), "in_roast_cl": pct(ro["markets"]["India"]["from_world_leader"]),
        "cn_conc_pe": pct(cc["markets"]["China"]["from_world_leader"]), "cn_femo_kr": pct(fm["markets"]["China"]["from_world_leader"]),
        "cn_femo_imp_t": f'{fm["china_imports_t"]:,}',
        "jp_unw": pct(unw["markets"]["Japan"]["from_world_leader"]), "in_unw": pct(unw["markets"]["India"]["from_world_leader"]),
        "us_unw": pct(unw["markets"]["United States"]["from_world_leader"]), "eu_unw": pct(unw["markets"]["European Union"]["from_world_leader"]),
        "imoa_cn_use_2024": pct(imoa["2024"]["use_china_share"]), "imoa_cn_use_2025": pct(imoa["2025"]["use_china_share"]),
        "an_cn_use": pct(r["industry"]["antaike"]["china_use_share"]), "an_cn_use_kt": an["china_consumption_kt"],
        "cn_conc_imp_base": f'{fl["china_conc_imports_t"][str(b)]:,}', "cn_conc_imp_now": f'{fl["china_conc_imports_t"][str(y)]:,}',
        "cn_conc_from": escape(", ".join(f"{n} {pct(s)}" for n, s in fl["china_conc_from"][:4])),
        "q_diverted": q(an["diverted"]),
        "ctrl_item": q(ex["item_in_english"]), "q_usgs_ctrl": q(ex["usgs"]),
        "pw_t": f'{pw["world_tonnes"]:,}', "pw_de": pct(pw["leader_share"]), "pw_cn": pct(pw["china_export_share"]),
        "us_pw_cn": pct(pw["markets"]["United States"]["largest_supplier_share"]), "us_pw_t": f'{pw["markets"]["United States"]["tonnes"]:,}',
        "jp_pw_cn": pct(dict(pw["markets"]["Japan"]["suppliers"])["China"]), "jp_pw_t": f'{pw["markets"]["Japan"]["tonnes"]:,}',
        "steels": pct(r["first_use"]["steels"]), "steels_foundries": pct(r["first_use"]["steels_and_foundries"]), "foundries": pct(fu["Foundries"]),
        "chem": pct(fu["Chemicals"]), "mo_met": pct(fu["Mo-metals"]), "ni_alloys": pct(fu["Nickel alloys"]),
        "use_t": f'{ie["imoa_use_2025_printed"]["tonnes"]:,}', "ss_lo": f'{un["type_316L_mo_pct"][0]:.1f}', "ss_hi": f'{un["type_316L_mo_pct"][1]:.1f}',
        "q_hds": q(us["hds"]), "q_cat_share": q(us["catalyst_share_of_chemicals"]), "q_cat_us": q(us["catalysts_us_2019"]), "q_uses": q(us["usgs_uses"]),
        "q_sub": q(us["substitute"]), "q_rec": q(us["recycling_us"]),
        "unroasted_content": pct(fl["unroasted_content_us_2023"]), "roasted_content": pct(fl["roasted_content_us_2023"]),
        "aus_x_t": f'{round(fl["australia_conc_exports_t"], -2):,.0f}', "aus_mine_t": f'{m24["Australia"]:,}',
        "aus_ratio": f'{fl["australia_mo_in_exports_over_mine"]:.0f}',
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs_molybdenum": "USGS, molybdenum, 2026 edition", "mcs2025_molybdenum": "USGS, molybdenum, 2025 edition",
              "myb2019": "USGS Minerals Yearbook 2019, molybdenum", "myb2023": "USGS Minerals Yearbook 2023, molybdenum tables",
              "imoa_processing": "International Molybdenum Association, processing", "imoa_mining": "International Molybdenum Association, mining",
              "imoa_market": "International Molybdenum Association, market information", "cmoc_ar": "CMOC, 2025 Annual Report",
              "cmoc_esg": "CMOC, 2025 ESG Report", "mofcom": "Ministry of Commerce of China, Announcement 2025 No. 10",
              "cliffs_316": "Cleveland-Cliffs, 316L data bulletin", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return values




# ---------------------------------------------------------------------------------------------------------------
# European sections
# ---------------------------------------------------------------------------------------------------------------
def tonnes(kg, places=0):
    if kg is None:
        return "—"
    t = kg / 1000
    if places == 0 and 0 < t < 1:
        return "under 1"
    return f"{t:,.{places}f}"


def trange(pair, step=100):
    lo, hi = (round(v / 1000 / step) * step for v in pair)
    return f"{lo:,.0f} to {hi:,.0f}" if lo != hi else f"{lo:,.0f}"


def share(x, places=0):
    if x is None:
        return "—"
    if x == 0:
        return "0%"
    if 0 < x < 0.001:
        return "under 0.1%"
    if 0 < x < 0.01 and places == 0:
        return f"{100 * x:.1f}%"
    return f"{100 * x:.{places}f}%"


def wrap(label, table):
    return f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}">\n{table}\n</div>'


def chart_layers(e):
    """China's share of world production (navy) and of EU imports (teal), stage by stage."""
    left, plot, bar, gap, step = 230, 250, 12, 3, 40
    body, y = [], 8
    for row_ in e["layers"]:
        l1, l2 = row_["layer1"]["share"], row_["layer2"]["china_share_mass"]
        stage = row_["stage"].replace(" (technical oxide)", "").replace(" (oxides, molybdates)", "")
        body.append(f'<text x="{left - 8}" y="{y + 16}" fill="{INK}" text-anchor="end">{escape(stage)}</text>')
        for k, (v, colour, what) in enumerate(((l1, NAVY, "world production or, for metal, world exports"), (l2, TEAL, f"EU imports by mass, {e['year']}"))):
            yy = y + k * (bar + gap)
            if v is None:
                body.append(f'<text x="{left + 4}" y="{yy + 10}" fill="{INK}" font-style="italic">no world statistic by country</text>')
                continue
            w = max(v * plot, 1.0)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(stage)}: China {share(v)} of {what}</title></rect>'
                        f'<text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{escape(share(v))}</text>')
        y += step
    legend = (f'<rect x="{left}" y="{y + 2}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{y + 11}" fill="{INK}">world production (metal: world exports)</text>'
              f'<rect x="{left}" y="{y + 18}" width="10" height="10" fill="{TEAL}"/><text x="{left + 14}" y="{y + 27}" fill="{INK}">EU imports from outside the EU, by mass, {e["year"]}</text>')
    return (f'<svg viewBox="0 0 540 {y + 34}" role="img" aria-label="China\'s share of world production and of EU imports, by stage" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="4" y2="{y}" stroke="{RULE}"/>' + "".join(body) + legend + "</svg>")


def render_europe(e, eu_in, sl, world, inputs):
    L, S, C, I = e["lines"], e["stages"], e["content"], e["inside"]
    y = str(e["year"])
    v = {}
    # imports by line
    line_rows = []
    for code, rec in L.items():
        cn8 = f"{code[:4]} {code[4:6]} {code[6:]}"
        lead = f'{rec["top"][0][0]} {share(rec["top"][0][1])}' if rec["top"] else "none"
        mo = trange(rec["mo_kg"], 10 if max(rec["mo_kg"]) < 2e6 else 100) if "mo_kg" in rec else "not estimated"
        line_rows.append(row(f'{rec["label"]} ({cn8})', [tonnes(rec["kg"]), tonnes(rec["exports_kg"]), mo, lead, share(rec["china_mass"], 1), share(rec["china_value"], 1)]))
    v["e_line_rows"] = "\n".join(line_rows)
    v["e_imp_mo"] = trange(C["imports"], 1000)
    v["e_exp_mo"] = trange(C["exports"], 1000)
    v["e_net_mo"] = trange(C["net"], 1000)
    v["e_net_same_mo"] = trange(C["net_same_scenario"], 1000)
    v["e_cn_content"] = share(C["china_share_mid"], 1)
    v["e_cn_content_t"] = f'{round(C["china_mid_kg"] / 1000, -1):,.0f}'
    # stages
    stage_rows = []
    for st, rec in S.items():
        stage_rows.append(row(STAGES[st], [tonnes(rec["kg"]), trange(rec["mo_kg"], 100), tonnes(rec["exports_kg"]), trange(rec["mo_exports_kg"], 100), share(rec["china_mid_kg"] / (sum(rec["mo_kg"]) / 2), 1)]))
    v["e_stage_rows"] = "\n".join(stage_rows)
    cc, ro, fm, ox, mb = (L[c] for c in ("26139000", "26131000", "72027000", "28257000", "28417000"))
    unw, pw, wi, sc = L["81029400"], L["81021000"], L["81029600"], L["81029700"]
    v.update({
        "e_year": y, "e_first": str(e["first_year"]),
        "e_conc_t": tonnes(cc["kg"]), "e_conc_us": share(dict((o, s) for o, s, _ in cc["top"])["United States"]),
        "e_conc_cl": share(dict((o, s) for o, s, _ in cc["top"])["Chile"]), "e_conc_lead3": escape(", ".join(f"{o} {share(s)}" for o, s, _ in cc["top"][2:5])),
        "e_conc_us_first": share(e["conc_years"]["2019"]["United States"]), "e_conc_cn": share(cc["china_mass"], 1),
        "e_conc_nl": share(dict(cc["members"])["Netherlands"]), "e_conc_be": share(dict(cc["members"])["Belgium"]),
        "e_roast_t": tonnes(ro["kg"]), "e_roast_x_t": tonnes(ro["exports_kg"]), "e_roast_lead": escape(", ".join(f"{o} {share(s)}" for o, s, _ in ro["top"][:4])),
        "e_roast_cn": share(ro["china_mass"], 1),
        "e_femo_t": tonnes(fm["kg"]), "e_femo_lead": escape(", ".join(f"{o} {share(s)}" for o, s, _ in fm["top"][:5])), "e_roast_x_benl": share(e["roasted_exports_be_nl"]), "e_femo_cn": share(fm["china_mass"], 1),
        "e_femo_x_t": tonnes(fm["exports_kg"]),
        "e_ox_t": tonnes(ox["kg"]), "e_ox_cl": share(ox["top"][0][1]), "e_ox_cn": share(ox["china_mass"], 1), "e_mb_cn": share(mb["china_mass"], 1),
        "e_unw_t": tonnes(unw["kg"]), "e_cn_unw": share(unw["china_mass"]), "e_unw_first_t": tonnes(unw["series_kg"]["2023"]),
        "e_pw_t": tonnes(pw["kg"]), "e_pw_us": share(pw["top"][0][1]), "e_pw_cn": share(pw["china_mass"]),
        "e_wire_t": tonnes(wi["kg"]), "e_wire_cn": share(wi["china_mass"]), "e_scrap_t": tonnes(sc["kg"]), "e_scrap_cn": share(sc["china_mass"]),
        "e_metal_cn": share(e["layers"][4]["layer2"]["china_share_mass"]),
    })
    # concentrate origins by year
    names = e["conc_names"]
    conc_rows = [row(n, [share(e["conc_years"][yy].get(n, 0)) for yy in sorted(e["conc_years"])]) for n in names]
    conc_rows.append(row("Imports, tonnes of product", [tonnes(L["26139000"]["series_kg"][yy]) for yy in sorted(e["conc_years"])]))
    v["e_conc_rows"] = "\n".join(conc_rows)
    v["e_conc_years_head"] = "".join(f'<th scope="col" class="n">{yy}</th>' for yy in sorted(e["conc_years"]))
    mo = e["member_origins"]

    def olist(pair):
        return escape(", ".join(f"{o} {share(s)}" for o, s in pair[1]))
    v.update({"e_nl_conc": olist(mo["nl_conc"]), "e_be_conc": olist(mo["be_conc"]), "e_nl_femo": olist(mo["nl_femo"]), "e_be_femo": olist(mo["be_femo"]),
              "e_nl_roast": olist(mo["nl_roast"]), "e_nl_conc_t": tonnes(mo["nl_conc"][0]), "e_be_conc_t": tonnes(mo["be_conc"][0]),
              "e_femo_nl": share(dict(fm["members"])["Netherlands"])})
    # unit values by origin, a grade signal
    uv_rows = []
    for code in ("26139000", "26131000", "72027000"):
        rec = L[code]
        for o, uv in rec["uv_by_origin"]:
            s = next(s for oo, s, _ in rec["top"] if oo == o) if any(oo == o for oo, *_ in rec["top"]) else None
            uv_rows.append(row(f'{rec["label"]}: {o}', [share(s) if s is not None else "—", f"{uv:.2f}", f'{uv / rec["eur_per_kg"]:.2f}']))
        uv_rows.append(row(f'{rec["label"]}: all origins', ["100%", f'{rec["eur_per_kg"]:.2f}', "1.00"]))
    v["e_uv_rows"] = "\n".join(uv_rows)
    # customs lines, finest split
    cl = load(DATA / "customs_lines.json")
    cust_rows = []
    for ln in cl["lines"]:
        cells = [ln["cn_text"], "; ".join(ln["taric"]), "; ".join(f'{u["code"]} ({u["units"]})' for u in ln["us"]),
                 "; ".join(j["code"] for j in ln["japan"]), "; ".join(c["code"] for c in ln["china"]), ln["mixes"]]
        cust_rows.append(row(ln["cn8"], cells, numeric=False))
    v["e_customs_rows"] = "\n".join(cust_rows)
    v["e_customs_note"] = escape(cl["steel_lines"])
    v["e_ckg_lines"] = NUMBER_WORDS[sum(1 for ln in cl["lines"] if any("CKG" in u["units"] for u in ln["us"]))]
    # conversion steps
    step_rows = []
    f = C["factors"]
    fixed = {"Ferromolybdenum (7202 70 00)": "Chile " + share(C["femo_measured"]["Chile"], 1) + ", South Korea " + share(C["femo_measured"]["South Korea"], 1)
             + ", United Kingdom " + share(C["femo_measured"]["United Kingdom"], 1) + "; others " + share(C["femo_other"][0], 1) + " to " + share(C["femo_other"][1], 1),
             "Oxides and hydroxides (2825 70 00)": share(f["28257000"][0], 1) + " to " + share(f["28257000"][1], 1),
             "Molybdates (2841 70 00)": share(f["28417000"][0], 1) + " to " + share(f["28417000"][1], 1),
             "Powder, unwrought, mill products, wire, articles (8102)": "97% to 100%", "Waste and scrap (8102 97 00)": "—"}
    for label, how, val, cls in C["steps"]:
        step_rows.append(row(label, [how, share(val, 1) if val is not None else fixed[label], cls], numeric=False))
    v["e_step_rows"] = "\n".join(step_rows)
    v["e_conc_lo"], v["e_conc_hi"] = share(f["26139000"][0], 1), share(f["26139000"][1], 1)
    v["e_roast_lo"], v["e_roast_hi"] = share(f["26131000"][0], 1), share(f["26131000"][1], 1)
    # plants
    plant_rows = []
    for p in rows(DATA / "plants.csv"):
        plant_rows.append(row(f'{p["operator"]}, {p["place"]} ({p["member_state"]})',
                              [p["stage"], p["products"], p["status"], (p["capacity"] + (f' ({p["capacity_basis"]})' if p["capacity_basis"] else "")),
                               p["output"] + (f' ({p["output_basis"]})' if p["output_basis"] else ""), p["feed"]], numeric=False))
    v["e_plant_rows"] = "\n".join(plant_rows)
    pc_rows = []
    years_pc = sorted({yy for p in e["prodcom"].values() for yy in p["years"]})
    for code, p in e["prodcom"].items():
        cells = []
        for yy in years_pc:
            d = p["years"].get(yy)
            if not d or d["kg"] is None:
                cells.append("not published")
                continue
            t = tonnes(d["kg"]) if d["kg"] else "0"
            if d["flag"] == ":R":
                base = ""
                if d["base"]:
                    base = ", base " + (tonnes(d["base"]) if d["base"] >= 1000 else f'{d["base"] / 1000:.1f}')
                t = f"{t} (rounded{base})"
            elif d["flag"] == ":E":
                t = f"{t} (estimate)"
            cells.append(t)
        last = p["years"].get("2024", {})
        cells.append(", ".join(last.get("confidential", [])) or "none")
        label = p["label"] + (" (a basket that includes manganese salts)" if code == "20135120" else "")
        pc_rows.append(row(f"{label} ({code})", cells))
    v["e_prodcom_rows"] = "\n".join(pc_rows)
    v["e_prodcom_head"] = "".join(f'<th scope="col" class="n">{yy}</th>' for yy in years_pc)
    pcf = e["prodcom"]["24101275"]["years"]
    v["e_pc_femo_2021"] = tonnes(pcf["2021"]["kg"])
    v["e_pc_roast_2024"] = tonnes(e["prodcom"]["07291925"]["years"]["2024"]["kg"])
    comp = eu_in["companies"]
    rm = eu_in["rmis"]
    v.update({"e_ghent_t": f'{round(comp["molymet_ghent_roasting_mlb"] * 1e6 / comp["lb_per_t"], -2):,.0f}',
              "e_molymet_cap_share": share(comp["molymet_capacity_mlb"] / comp["molymet_world_consumption_mlb"]),
              "e_molymet_sales": f'{comp["molymet_sales_mlb"]["2025"]:.1f}', "e_molymet_sales_t": f'{round(comp["molymet_sales_mlb"]["2025"] * 1e6 / comp["lb_per_t"], -2):,.0f}',
              "e_rmis_femo_at": f'{rm["femo_eu_2021_t"]["Austria"]:,}', "e_rmis_femo_be": f'{rm["femo_eu_2021_t"]["Belgium"]:,}',
              "e_rmis_femo_world": f'{rm["femo_world_2021_t"]:,}', "e_rmis_femo_cn": share(rm["femo_shares_2021"]["China"], 1),
              "e_rmis_femo_eu": share(rm["femo_shares_2021"]["EU"], 1), "e_fcx_mo": comp["fcx_mo_production_mlb"]["2025"],
              "e_outo_t": f'{round(comp["outokumpu_offtake_mlb"] * 1e6 / comp["lb_per_t"], -2):,.0f}',
              "e_plansee_stake": share(comp["plansee_stake_nov_2026"]), "e_plansee_limitada": share(comp["molymet_plansee_limitada_share_2025"], 2),
              "e_plansee_limitada_26": share(comp["molymet_plansee_limitada_share_sep_2026"], 2)})
    if abs(comp["molymet_plansee_limitada_share_sep_2026"] - comp["plansee_stake_nov_2026"]) > 0.005:
        raise SystemExit("molybdenum page text no longer matches the European data: Plansee's stated stake no longer equals Plansee Limitada's registered holding")
    # three layers
    layer_rows = []
    for lr in e["layers"]:
        l1, l2, l3 = lr["layer1"], lr["layer2"], lr["layer3"] or {"links": 0, "named": 0, "china_supply": 0, "china_owner": 0, "classes": []}
        c1 = (f'{l1["country"]} {share(l1["share"])} ({l1["year"]}; {l1["basis"]}; {l1["class"]})' if l1["share"] is not None
              else f'{l1["basis"]} ({l1["class"]})')
        c2 = f'{l2["leading_origin"]} {share(l2["leading_share_mass"])}; China {share(l2["china_share_mass"], 1)} ({l2["year"]}; {l2["basis"]})'
        if lr["stage"] == "Metal and wire":
            c2 = (f'China {share(l2["leading_share_mass"])} of unwrought metal and {share(l2["china_share_mass"], 1)} of the five metal lines together '
                  f'({l2["year"]}; EU-27 imports from outside the EU, net mass)')
        c3 = (f'{l3["links"]} links, {l3["named"]} naming a seller, origin or owner; {l3["china_supply"]} naming a Chinese supplier or origin, '
              f'{l3["china_owner"]} a Chinese owner ({"; ".join(l3["classes"]) or "no link found"})')
        layer_rows.append(row(f'{lr["stage"]} ({lr["line"]})', [c1, c2, c3], numeric=False))
    v["e_layer_rows"] = "\n".join(layer_rows)
    v["e_chart_layers"] = chart_layers(e)
    ls = e["links"]
    v.update({"e_links": ls["total"], "e_links_eu": ls["europe"], "e_links_cn": ls["china"],
              "e_links_classes": escape("; ".join(f"{k} {n}" for k, n in sorted(ls["classes"].items(), key=lambda kv: -kv[1])))})
    pick = ["plansee-molymet-supply", "freeport-own-concentrate", "molymet-ghent-ownership", "molymet-group-mines", "plansee-molymet-stake",
            "outokumpu-greenland-offtake", "femo-1999-2000-china", "femo-2005-china-none", "wire-2015-users-union", "wire-2021-china-share", "trade-be-br-outward"]
    byid = {l["id"]: l for l in sl["links"]}
    link_rows = []
    for i in pick:
        l = byid[i]
        said = l["quote"] if l["quote"] != "not applicable" else "(customs record)"
        src = sl["sources"][l["source"]]
        link_rows.append(row(f'{l["buyer"]} ({l["buyer_country"]})',
                             [f'{l["seller"]} ({l["seller_country"]})', l["relation"], l["period"], l["share"], said,
                              f'{l["class"]}; {src["title"]}, {l["locator"]}'], numeric=False))
    v["e_link_rows"] = "\n".join(link_rows)
    # the ferromolybdenum episode, from the trade cases
    tc = eu_in["trade_cases"]
    case_rows = [row(k, [f'{tc["femo_consumption_mo_t"][k]:,}', f'{tc["femo_china_imports_t"][k]:,}', share(tc["femo_china_share"][k], 1)])
                 for k in tc["femo_consumption_mo_t"]]
    v["e_case_rows"] = "\n".join(case_rows)
    femo_rows = [row(yy, [tonnes(fm["series_kg"][yy]), tonnes(fm["china_series_kg"][yy], 1), share(fm["china_series_kg"][yy] / fm["series_kg"][yy], 1)]) for yy in YEARS]
    v["e_femo_rows"] = "\n".join(femo_rows)
    v.update({"e_tc_duty": share(tc["femo_duty_2002"], 1), "e_tc_cartel": share(tc["femo_cartel_share"]), "e_tc_cn2001": tc["femo_china_2001_kt"],
              "e_tc_oth_lo": tc["femo_others_kt"][0], "e_tc_oth_hi": tc["femo_others_kt"][1],
              "e_tc_p0": tc["femo_price_eur_kg"]["IP 1999-2000"], "e_tc_p1": tc["femo_price_eur_kg"]["2005"], "e_tc_p2": tc["femo_price_eur_kg"]["2006"],
              "e_q_roasting": q(tc["femo_roasting_statement"]), "e_tc_share06": share(tc["femo_community_share_2006"]),
              "e_tc_rip": tc["femo_rip_china_t"], "e_tc_post": f'{tc["femo_post_suspension_china_t"]:,}', "e_q_policy": q(tc["femo_policy_statement"]),
              "e_q_cost": q(tc["femo_users_cost_statement"]), "e_tc_wire_duty": share(tc["wire_duty_2010"], 1),
              "e_tc_wire_c0": tc["wire_consumption_t"]["2005"], "e_tc_wire_c1": tc["wire_consumption_t"]["IP 2008-2009"],
              "e_tc_wire_cn0": tc["wire_china_t"]["2005"], "e_tc_wire_cn1": tc["wire_china_t"]["IP 2008-2009"],
              "e_tc_wire_lo": f'{tc["wire_2022_consumption_kg"][0] // 1000:,}', "e_tc_wire_hi": f'{tc["wire_2022_consumption_kg"][1] // 1000:,}',
              "e_q_wire_cap": q(tc["wire_2022_capacity_statement"]), "e_q_wire_use": q(tc["wire_use_statement"])})
    # February 2025 control in EU records
    ctl = e["control"]
    v.update({"e_pw_cn_before": tonnes(ctl["81021000"]["before"][0], 1), "e_pw_before": tonnes(ctl["81021000"]["before"][1]),
              "e_pw_cn_after": tonnes(ctl["81021000"]["after"][0], 1), "e_pw_after": tonnes(ctl["81021000"]["after"][1]),
              "e_pw_cn_max": tonnes(ctl["81021000"]["max_month_china_kg"], 1),
              "e_unw_cn_before": tonnes(ctl["81029400"]["before"][0]), "e_unw_before": tonnes(ctl["81029400"]["before"][1]),
              "e_unw_cn_after": tonnes(ctl["81029400"]["after"][0]), "e_unw_after": tonnes(ctl["81029400"]["after"][1]),
              "e_month_first": e["months"][0], "e_month_last": e["months"][1]})
    bebr_rows = [row(yy if yy != e["months"][1][:4] else f'{yy} (to {MONTH_NAMES[int(e["months"][1][5:])]})', [tonnes(d["roasted_out_kg"]), tonnes(d["femo_back_kg"])]) for yy, d in e["be_br"].items()]
    v["e_bebr_rows"] = "\n".join(bebr_rows)
    v["e_bebr_share"] = share(e["be_br"][y]["femo_back_kg"] / fm["kg"])
    # inside goods
    g = eu_in["inside_goods"]
    sf = I["stainless_factor"]
    inside_rows = [
        row("Stainless steel, headings 7218 to 7223", [tonnes(I["stainless_imports_kg"]), f'{100 * sf["central"]:.3f}% (range {100 * sf["low_share"]:.3f}% to {100 * sf["with_recycled"]:.3f}%)',
                                                      f'{tonnes(I["stainless_mo_kg"]["central"])} ({tonnes(I["stainless_mo_kg"]["low"])} to {tonnes(I["stainless_mo_kg"]["high"])})',
                                                      "Modelled: new molybdenum used in stainless (industry association, 2025) over world stainless melt output (worldstainless, 2025); range: SCRREEN's 23% share; 39% recycled share (2013)"]),
        row("Stainless tubes and pipes (7304, 7306)", [tonnes(I["tubes_imports_kg"]), "the same factor", f'{tonnes(I["tubes_mo_kg"]["central"])} ({tonnes(I["tubes_mo_kg"]["low"])} to {tonnes(I["tubes_mo_kg"]["high"])})', "Modelled, as above"]),
        row("High-speed steel (eight CN lines)", [tonnes(I["hss_imports_kg"]), "5% to 10%", f'{tonnes(I["hss_mo_kg"][0])} to {tonnes(I["hss_mo_kg"][1])}', "Modelled: SCRREEN range for high-speed tool steels; tungsten grades would lower it"]),
    ]
    for grp, ik, xk in I["gaps"]:
        inside_rows.append(row(grp[0].upper() + grp[1:], [tonnes(ik), "no sourced factor", "not estimated", f"no factor found; EU exports {tonnes(xk)} t"]))
    v["e_inside_rows"] = "\n".join(inside_rows)
    v["e_gap_mt"] = f'{sum(ik for _, ik, _ in I["gaps"]) / 1e9:.1f}'
    v["e_ss_kg_t"] = f'{1000 * sf["central"]:.1f}'
    v["e_femo_cn_max"] = share(max(fm["china_series_kg"][yy] / fm["series_kg"][yy] for yy in YEARS), 1)
    v["e_br_uv_ratio"] = f'{dict(fm["uv_by_origin"])["Brazil"] / fm["eur_per_kg"]:.2f} times'
    v.update({"e_in_lo": tonnes(I["modelled_total_kg"][0]), "e_in_hi": tonnes(I["modelled_total_kg"][1]),
              "e_in_share_lo": share(I["share_of_direct"][0]), "e_in_share_hi": share(I["share_of_direct"][1]),
              "e_ss_t": tonnes(I["stainless_imports_kg"]), "e_ss_x_t": tonnes(I["stainless_exports_kg"]),
              "e_ss_mo_x": tonnes(I["stainless_exports_mo_kg"]["central"]),
              "e_ss_origins": escape(", ".join(f"{o} {share(s)}" for o, s in I["stainless_top_origins"])),
              "e_ss_central_pct": f'{100 * sf["central"]:.2f}', "e_316_lo": share(I["implied_316_share"][0]), "e_316_mid": share(I["implied_316_share"][1]), "e_316_hi": share(I["implied_316_share"][2]),
              "e_q_316": q(g["type_316_statement"]), "e_q_hss": q(g["high_speed_statement"]), "e_q_ni": q(g["nickel_alloy_statement"]),
              "e_q_recycled": q(g["recycled_statement"]), "e_q_ss_share": q(g["stainless_share_scrreen_statement"])})
    # reference sources, compared
    x = e["crosscheck"]
    scr = eu_in["scrreen"]
    m24 = world["mine"]["2024"]

    def sh(d):
        return ", ".join(f"{k} {share(s)}" for k, s in d.items())
    ref_rows = [
        row("World mine output, China's share", [f'38% (2016 to 2020 average)', f'41% (2022); 38.3% in the country table', f'{share(m24["ranked"][0][2])} (USGS, 2024)', "Agree within the years' differences."]),
        row("By-product share of world mine output", ["about 60% ('by-product of copper smelting')", "60% copper, 40% molybdenum (2021)", f'Modelled {share(world["byproduct"]["modelled_world_byproduct_share_2024"][0])} to {share(world["byproduct"]["modelled_world_byproduct_share_2024"][1])} (2024)', "The reference figure sits at the low end of the page's range; the page's range rests on a 2019 US split."]),
        row("EU sources of concentrate (extraction stage)", [sh(scr["eu_suppliers"]) + " (2016 to 2020)", sh(rm["eu_sourcing_stage1"]) + " (period not stated)",
                                                            f'2019 to 2020: {sh(x["conc_sources_1920"])}; {y}: {sh(x["conc_sources_2025"])}', "Agree for 2019 to 2020; by 2025 the US share had fallen and Chile's risen."]),
        row("EU sources at the processing stage", ["not given by country", sh(rm["eu_sourcing_stage2"]) + " (period and basis not stated)",
                                                   f'by value, five lines: 2019 to 2020 {sh(x["stage2_value_1920"])}; {y}: {sh(x["stage2_value_2025"])}', "Same leaders; RMIS states no period or basis, so the figures cannot be matched exactly."]),
        row("Import reliance", ["96% extraction, 92.3% processing (2016 to 2020)", "100%", "no EU mine output; roasting and conversion in the EU run on imported concentrate", "Agree that all mined molybdenum is imported."]),
        row("EU consumption", [f'{scr["eu_consumption_extraction_t"]:,} t at the extraction stage (2016 to 2020); about 60,000 t (IMOA, 2017 to 2021)', "53,000 t of ores and concentrates, about 61,000 t with ferromolybdenum (2017 profile)",
                               f'net imports of unroasted concentrate, 2019 to 2020, {trange(x["net_conc_mo_1920_kg"], 1000)} t of molybdenum (Modelled content)', "Differ: the factsheet's 9,018 t does not state its content factor or production figure and is not reproduced; IMOA's 60,000 t is all forms."]),
        row("End-of-life recycling input rate", [scr["recycling_statement"].replace("The recycling rate in EU is estimated at 30% (Eurostat, 2021).", "30% (EU, citing Eurostat 2021)"), f'9% (JRC estimate, world, reference year 2011); 11% (UNEP basis); 30% in the 2017 profile', "the steel alloying metals note prints 30% (2023 study)", "Differ: the JRC's newer 9% is a world estimate on 2011 data; the 30% is the older EU figure."]),
        row("Uses", ["engineering steel 39% to 40%, stainless 24%, chemicals 11% to 13%, foundries 8%, tool steel 8%, Mo metal 5%, nickel alloys 3% (EU, 2015)", "engineering steels 38%, stainless 25%, chemicals 13%, tool steels 8%, foundries 8%",
                     "industry association, world first use 2025: engineering 38%, stainless 26%, chemicals 13%, foundries 8%, tool 6%, Mo metal 6%, nickel alloys 3%", "Agree within two points."]),
        row("Ferromolybdenum producers in the EU", [q(scr["femo_statement"]), f'Austria {rm["femo_eu_2021_t"]["Austria"]:,} t and Belgium {rm["femo_eu_2021_t"]["Belgium"]:,} t (2021, gross weight); EU {share(rm["femo_shares_2021"]["EU"], 1)} of world output',
                                                    f'Molymet states a ferromolybdenum plant at Ghent; PRODCOM EU-27 sold production {tonnes(x["prodcom_femo_2021_kg"])} t (2021, rounded)', "Differ: the factsheet omits Belgium and its '4,000 kt' is a unit slip for about 4,000 t."]),
        row("EU imports of roasted concentrate (2613 10)", ["—", f'{rm["trade_2613_10_imports_kt"]["2024"]} kt, EUR {rm["trade_2613_10_imports_meur"]["2024"]} million (2024); {rm["trade_2613_10_imports_kt"]["2025"]} kt, EUR {rm["trade_2613_10_imports_meur"]["2025"]} million (2025)',
                                                            f'{x["roasted_2024_2025"]["2024"]["kg"] / 1e6:.2f} kt and EUR {x["roasted_2024_2025"]["2024"]["eur"] / 1e6:,.2f} million (2024); {x["roasted_2024_2025"]["2025"]["kg"] / 1e6:.2f} kt and EUR {x["roasted_2024_2025"]["2025"]["eur"] / 1e6:,.2f} million (2025)', "Agree for 2024; for 2025 they differ slightly, and RMIS does not state which Eurostat update it uses."]),
        row("Lines covered", ["2613 10, 2613 90, 2825 70 at the extraction and trade stage", "trade module lists 2613 10, 2825 70, 2841 70 and 8102 lines; not 2613 90 or 7202 70", "all eleven lines, with 2613 90 and 7202 70", "RMIS's trade module leaves out the two largest lines by mass."]),
        row("Critical raw material", ["—", "not a critical raw material in 2023", "—", "—"]),
    ]
    v["e_ref_rows"] = "\n".join(ref_rows)
    v["e_pw_2021"] = tonnes(x["powder_imports_2021_kg"])
    v["e_unw_cn_2024"] = share(unw["china_series_kg"]["2024"] / unw["series_kg"]["2024"])
    v["e_unw_cn_2024_baci"] = share(world["trade_by_weight"]["unwrought"]["markets"]["European Union"]["from_world_leader"])
    vers = e["versions"]
    v["e_bulk_first"] = vers["bulk_months"][0][:4] + "-" + vers["bulk_months"][0][4:]
    v["e_bulk_last"] = vers["bulk_months"][1][:4] + "-" + vers["bulk_months"][1][4:]
    return v


def q(text):
    return escape(text, quote=False)


def deck(r, e):
    return (f"The EU mines no molybdenum and imports it mostly as concentrate from the United States and Chile. "
            f"China, which mined {pct(r['mine']['2024']['ranked'][0][2])} of world output in 2024 (USGS), supplied "
            f"about {share(e['content']['china_share_mid'], 1)} of the molybdenum contained in the EU's {e['year']} imports of molybdenum products (content estimated, scrap left out), "
            f"but {share(e['lines']['81029400']['china_mass'])} of a small trade in unwrought metal.")


def build():
    inputs = load(INPUTS)
    eu_in = load(EU_INPUTS)
    results = evaluate(inputs)
    e, sl = evaluate_europe(eu_in, results)
    values = render_world(inputs, results)
    values.update(render_europe(e, eu_in, sl, results, inputs))
    values["deck"] = escape(deck(results, e))
    values["date"] = eu_in["version"]
    values["date_text"] = "16 December 2026"
    eu_src = eu_in["sources"]
    values["references"] += "\n" + "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in eu_src.values())
    for key, s in sl["sources"].items():
        if s["url"] not in values["references"]:
            values["references"] += f'\n    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["date"])}</li>'
    labels = {"scrreen": "SCRREEN factsheet, molybdenum (2023)", "rmis": "JRC Raw Materials Information System, molybdenum",
              "comext": "Eurostat Comext", "prodcom": "Eurostat PRODCOM", "molymet_ar_2025": "Molymet, Integrated Annual Report 2025",
              "fcx_10k_2025": "Freeport-McMoRan, Form 10-K 2025", "worldstainless": "worldstainless, 2025 melt shop production",
              "eu_femo_cases": "EU ferromolybdenum anti-dumping acts, 2001 to 2008", "eu_wire_cases": "EU molybdenum wire anti-dumping acts, 2010 to 2022",
              "taric": "TARIC consultation", "plansee_group": "Plansee Group", "cmf_molymet": "CMF Chile, Molymet register of the twelve largest shareholders"}
    values.update({"s_" + k: link(eu_src, k, v) for k, v in labels.items()})
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    if "$" in page.replace("$$", ""):
        leftover = sorted(set(re.findall(r"\$[a-z_][a-z0-9_]*", page)))
        if leftover:
            raise SystemExit("unfilled placeholders on the page: " + ", ".join(leftover))
    m, t, imoa = results["mine"], results["trade_by_weight"], results["industry"]["imoa"]
    lo, hi = results["byproduct"]["modelled_world_byproduct_share_2024"]
    data = {
        "title": "Molybdenum chain", "h1": TITLE, "deck": deck(results, e), "published": True, "version": eu_in["version"],
        "question": QUESTION,
        "chokepoint": {
            "product": "Alloy and stainless steels · refinery catalysts", "stage": "Mining (copper by-product and primary mines)", "mechanism": "byproduct",
            "physics": (f"On USGS figures more than half of mine output is a by-product of copper mines, mostly in the Americas (modelled {pct(lo)} to {pct(hi)}, 2024). "
                        "China, the largest producer, mines mostly primary deposits and is the largest importer of concentrate; traded roasted "
                        "concentrate and ferromolybdenum come mostly from other countries"),
            "holder": "China",
            "share": (f'{pct(m["2024"]["ranked"][0][2])} of mine output (2024, USGS); about {pct(imoa["2024"]["china_share"])} of output on industry association figures; '
                      f'{pct(t["concentrate"]["china_import_share"])} of traded concentrate imported and {pct(t["unwrought"]["china_export_share"])} of '
                      f'unwrought metal exported (2024, by weight)'),
            "control": "—", "conf": "estimate",
        },
        "three_layers": {
            "definitions": {
                "layer1": "share of world production of the stage held by China (or the leading country), with stage, year, unit and denominator; where no production statistic by country exists, what was found instead",
                "layer2": "EU-27 imports from outside the EU under the customs line of the stage, by declared origin, net mass of product; leading origin and China's share",
                "layer3": "documented sourcing links of buyers with plants in the EU (data/sourcing_links.json): links recorded, links naming a seller, origin or owner, links naming a Chinese supplier or origin, links naming a Chinese owner, classes of evidence"},
            "rows": e["layers"], "links_file": "data/sourcing_links.json", "links": e["links"]["total"], "links_buyers_in_europe": e["links"]["europe"],
            "links_naming_china": e["links"]["china"], "latest_period_naming_a_chinese_supplier": e["links"]["latest_china_period_year"],
        },
        "related": [{"href": "../steel-alloys-chain/steel-alloys-chain", "label": "Steel alloying metals"},
                    {"href": "../copper-chain/copper-chain", "label": "Copper chain"},
                    {"href": "../rhenium-chain/rhenium-chain", "label": "Rhenium chain"},
                    {"href": "../sulfur-chain/sulfur-chain", "label": "Sulfur chain"}],
        "sources": {**inputs["sources"], **eu_src},
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "europe_inputs": {k: eu_in[k] for k in eu_in if k not in ("sources", "version", "note")},
        "results": results,
        "europe": {k: v for k, v in e.items() if k not in ("versions",)},
        "data_versions": e["versions"],
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=list) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote molybdenum_chain.json and molybdenum-chain.html: China %s of world mine output (2024); %s of the EU's imported molybdenum (%s, Modelled content); "
          "%s of EU unwrought-metal imports" % (pct(m["2024"]["ranked"][0][2]), share(e["content"]["china_share_mid"], 1), e["year"], share(e["lines"]["81029400"]["china_mass"])))


if __name__ == "__main__":
    build()
