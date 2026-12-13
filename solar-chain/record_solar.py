"""Build the solar photovoltaics study and its record from data files in this folder.

Reads   evidence_inputs.json             figures and quotations transcribed from the sources
        data/eu_trade_annual.csv         EU-27 extra-EU trade by CN8 line and year (Eurostat Comext)
        data/eu_imports_monthly.csv      EU-27 extra-EU imports by line and month, total and China
        data/member_state_flows.csv      member-state imports and exports: extra-EU, intra-EU, China
        data/installed_capacity_eurostat.csv   installed solar capacity, EU-27 and Germany
        data/prodcom_selected.csv        EU sold production of modules, cells, polysilicon, inverters
        data/plant_register.csv          plants by stage, with status, capacity, output and source
        data/aggregate_inventories.csv   inventories and surveys as transcribed (cross-check)
        data/episode_timeline.csv        dated records of the 2022 to 2026 episode (cross-check)
        data/parameters.csv              technical parameters as practised, with sources
        filed_2026-11-24.html.in            the text filed on 24 November 2026, unchanged
        data/filed_2026-11-24_inputs.json and solar_flow.py   the model of that text
        out/solar_trade.json             world trade by value (BACI), unchanged
        article.html.in                  the page text
Writes  out/solar_chain.json and solar-chain.html

Nothing here downloads. Every sum, share and ratio on the page is computed below, and the build stops
with a plain message when a sentence of the page would no longer match the numbers.
"""
from __future__ import annotations

import csv
import json
import math
import re
from html import escape
from pathlib import Path
from string import Template

from solar_flow import INPUTS as FILED_INPUTS, evaluate as filed_evaluate, evaluate_followup as filed_followup

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "out" / "solar_chain.json"
TRADE = HERE / "out" / "solar_trade.json"
ARTICLE = HERE / "solar-chain.html"
TEMPLATE = HERE / "article.html.in"
FILED = HERE / "filed_2026-11-24.html.in"
INPUTS = HERE / "evidence_inputs.json"

REVISION = "2026-12-13"
REVISION_TEXT = "13 December 2026"
TITLE = "What limits solar module manufacturing?"
DECK = ("EU customs record about 4.5 million tonnes of imported solar modules a year, 99% of the 2025 "
        "mass of Chinese origin, and no watts. This review sets the customs lines, by stage, member state and origin, "
        "beside the European plants that run, what they produced, and the record of the price episode of "
        "2023 to 2026.")
YEARS = ("2022", "2023", "2024", "2025")
EU = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
         "DK": "Denmark", "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece",
         "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg",
         "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
         "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia", "CN": "China", "US": "United States",
         "GB": "United Kingdom", "UA": "Ukraine", "CH": "Switzerland", "TR": "Türkiye", "VN": "Viet Nam",
         "JP": "Japan", "SG": "Singapore", "MY": "Malaysia", "NO": "Norway", "KR": "South Korea", "TW": "Taiwan"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif;font-size:12px"
NAVY, TEAL, AMBER, GREY, INK, MUTED = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#5b6670"
BANNED = ("dominat", "stranglehold", "weaponis", "weaponiz", "the world's", "the world’s", " crisis")
SHORT = {"fraunhofer_report": "Fraunhofer ISE", "nsr_italy": "IEA PVPS Italy 2025", "nsr_france": "IEA PVPS France 2025",
         "nsr_spain": "IEA PVPS Spain 2023", "nsr_sweden": "IEA PVPS Sweden 2025", "nsr_austria": "IEA PVPS Austria 2024",
         "nsr_belgium": "IEA PVPS Belgium 2024", "nsr_switzerland": "IEA PVPS Switzerland 2024",
         "pvps_trends_2026": "IEA PVPS Trends 2026", "wacker": "Wacker AR 2025", "eurofound_203365": "Eurofound",
         "pvmag_2025_06_02": "pv magazine, 2 June 2025", "pvmag_2024_02_23": "pv magazine, 23 February 2024",
         "pvmag_2024_01_17": "pv magazine, 17 January 2024", "glass_ad_repeal": "Regulation 2026/2314",
         "iea_commentary": "IEA, 29 July 2026", "comext": "Eurostat Comext", "pvxchange": "pvXchange",
         "bernreuter": "Bernreuter Research", "pvmag_2024_02_06": "pv magazine, 6 February 2024",
         "spe_statement": "SolarPower Europe", "henan_rebate": "Henan provincial government, 10 January 2026",
         "chinadaily_rebate": "China Daily, 10 January 2026", "etp_cost": "IEA, ETP 2026", "prodcom": "Eurostat PRODCOM",
         "pvps": "IEA PVPS Trends 2024, Figures 4.2 to 4.5", "policy": "IEA, State of Energy Policy 2026, p. 52",
         "glass_cvd_repeal": "Regulation 2026/2310", "infolink": "InfoLink", "smm": "SMM", "esmc": "ESMC"}
FILE_TO_SOURCE = (("fraunhofer", "fraunhofer_report"), ("nsr_italy", "nsr_italy"), ("nsr_france", "nsr_france"),
                  ("nsr_spain", "nsr_spain"), ("nsr_sweden", "nsr_sweden"), ("nsr_austria", "nsr_austria"),
                  ("nsr_belgium", "nsr_belgium"), ("nsr_switzerland", "nsr_switzerland"),
                  ("iea_pvps_trends_2026", "pvps_trends_2026"), ("wacker", "wacker"),
                  ("eurofound_203365", "eurofound_203365"), ("pvmag_2025-06-02", "pvmag_2025_06_02"),
                  ("pvmagazine_2024-02-23", "pvmag_2024_02_23"), ("pvmagazine_2024-01-17", "pvmag_2024_01_17"),
                  ("eurlex_2026-2314", "glass_ad_repeal"), ("iea_commentary", "iea_commentary"),
                  ("member_state_intra_extra", "comext"))
STAGE_ORDER = ("polysilicon", "ingot", "wafer", "integrated", "cell", "module", "solar glass")


# ---------------------------------------------------------------- reading

def read_csv(name):
    with open(DATA / name, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def num(text):
    return float(text) if text not in ("", None, "nan") else None


def annual_table(rows):
    out = {}
    for r in rows:
        out[(r["product"], r["flow"], r["year"])] = {
            "t": float(r["tonnes"]), "eur": float(r["eur"]), "eur_kg": num(r["eur_per_kg"]),
            "cn_mass": num(r["cn_share_mass_pct"]), "cn_value": num(r["cn_share_value_pct"]),
            "su": num(r["su"]), "top_value": parse_top(r["top3_by_value"]), "top_mass": parse_top(r["top3_by_mass"])}
    return out


def parse_top(text):
    out = []
    for part in (text or "").split(";"):
        part = part.strip()
        if part:
            code, share = part.split()
            out.append((code, float(share.rstrip("%"))))
    return out


def monthly_table(rows):
    out = {}
    for r in rows:
        out.setdefault(r["product"], {})[r["month"]] = {
            "t": float(r["tonnes"]), "eur": float(r["eur"]), "eur_kg": num(r["eur_per_kg"]),
            "cn_t": float(r["cn_tonnes"]), "cn_eur": float(r["cn_eur"]), "su": num(r["su"])}
    return out


# ---------------------------------------------------------------- formatting

def f0(x):
    return f"{x:,.0f}"


def f1(x):
    return f"{x:,.1f}"


def f2(x):
    return f"{x:,.2f}"


def pct(x, digits=1):
    return f"{x:.{digits}f}%"


def month_name(ym):
    y, m = ym.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>'


def rows_html(rows, numeric_from=1):
    out = []
    for row in rows:
        head, *cells = row
        tds = "".join(f'<td class="n">{c}</td>' if i + 1 >= numeric_from else f"<td>{c}</td>"
                      for i, c in enumerate(cells))
        out.append(f'<tr><th scope="row">{head}</th>{tds}</tr>')
    return "\n".join(out)


# ---------------------------------------------------------------- the Modelled conversions

def w_per_kg(eff, areal_mass):
    """Module watts per kilogram: efficiency x 1000 W/m2 / module mass per m2."""
    return eff * 1000 / areal_mass


def module_gw(tonnes, eff, areal_mass):
    return tonnes * 1000 * w_per_kg(eff, areal_mass) / 1e9


def wafer_g_per_w(thickness_um, cell_eff, density=2.329):
    """Grams of wafer per watt of cell: thickness x density / (efficiency x 1000 W/m2)."""
    grams_per_m2 = thickness_um * 1e-4 * density * 1e4
    return grams_per_m2 / (cell_eff * 1000)


def wafer_gw(tonnes, thickness_um, cell_eff, density=2.329):
    return tonnes * 1e6 / wafer_g_per_w(thickness_um, cell_eff, density) / 1e9


# ---------------------------------------------------------------- evaluation

def evaluate(inputs):
    A = annual_table(read_csv("eu_trade_annual.csv"))
    M = monthly_table(read_csv("eu_imports_monthly.csv"))
    flows = read_csv("member_state_flows.csv")
    fac = inputs["factors"]
    R = {"annual": {}, "checks": []}

    def need(cond, message):
        R["checks"].append(message)
        if not cond:
            raise SystemExit("solar study: the page no longer matches the data: " + message)

    # 1. annual lines
    for code in ("85414300", "85414200", "28046100", "38180010"):
        for y in YEARS:
            need((code, "import", y) in A, f"annual imports of {code} in {y} are missing")
    mod = {y: A[("85414300", "import", y)] for y in YEARS}
    modx = {y: A[("85414300", "export", y)] for y in YEARS}
    cell = {y: A[("85414200", "import", y)] for y in YEARS}
    poly = {y: A[("28046100", "import", y)] for y in YEARS}
    polyx = {y: A[("28046100", "export", y)] for y in YEARS}
    wafer_old = {y: A[("38180010", "import", y)] for y in YEARS}

    # monthly sums must reconcile with the annual extract
    for code in ("85414300", "85414200", "28046100"):
        for y in YEARS:
            months = [v for k, v in M[code].items() if k.startswith(y)]
            need(len(months) == 12, f"{code} {y} does not have twelve months")
            total = sum(v["t"] for v in months)
            need(abs(total / A[(code, "import", y)]["t"] - 1) < 0.005,
                 f"monthly and annual Comext extracts disagree for {code} in {y}")

    eurkg_fall = 100 * (1 - mod["2025"]["eur_kg"] / mod["2022"]["eur_kg"])
    mass_band = max(abs(mod[y]["t"] / mod["2022"]["t"] - 1) for y in YEARS) * 100
    need(round(mod["2025"]["cn_mass"]) == 99, "the deck says 99% of the 2025 module mass is of Chinese origin")
    need(4.0e6 < sum(mod[y]["t"] for y in YEARS) / 4 < 5.0e6, "the deck says about 4.5 million tonnes a year")
    need(mass_band < 10, "module import mass no longer stays within 10% of its 2022 level")
    need(cell["2025"]["t"] < cell["2022"]["t"] / 5, "bare-cell imports no longer fell by more than four fifths")
    need(mod["2025"]["eur"] < mod["2022"]["eur"] / 2, "module import value no longer fell by more than half")

    # polysilicon: net exporter, grade gap
    need(all(polyx[y]["t"] > poly[y]["t"] for y in YEARS), "the EU no longer exports more polysilicon than it imports in every year")
    need(all(modx[y]["t"] < mod[y]["t"] / 10 for y in YEARS), "module exports are no longer a small fraction of imports")
    poly_exp_fall = 100 * (1 - polyx["2025"]["t"] / polyx["2022"]["t"])
    us_value_25 = dict(poly["2025"]["top_value"]).get("US")
    need(us_value_25 is not None, "the United States is no longer among the top origins of polysilicon by value")
    grade = {}
    for y in ("2024", "2025"):
        ms = [v for k, v in M["28046100"].items() if k.startswith(y)]
        t, e = sum(v["t"] for v in ms), sum(v["eur"] for v in ms)
        ct, ce = sum(v["cn_t"] for v in ms), sum(v["cn_eur"] for v in ms)
        grade[y] = {"cn_eur_kg": ce / ct / 1000, "rest_eur_kg": (e - ce) / (t - ct) / 1000, "cn_t": ct, "t": t}
    need(grade["2025"]["rest_eur_kg"] > 10 * grade["2025"]["cn_eur_kg"],
         "the unit value of non-Chinese polysilicon is no longer ten times the Chinese one")
    pv_spot = inputs["prices"]["polysilicon_usd_kg"]
    need(grade["2025"]["cn_eur_kg"] < pv_spot["jan_2025"],
         "China-origin polysilicon is no longer declared below the 2025 Chinese spot price")

    # wafers: the 2026 line
    w26 = M["38180011"]
    need(sorted(w26) == [f"2026-{m:02d}" for m in range(1, 10)], "the PV-wafer months are not January to September 2026")
    waf_t = sum(v["t"] for v in w26.values())
    waf_eur = sum(v["eur"] for v in w26.values())
    waf_cn = sum(v["cn_t"] for v in w26.values())
    other26 = M["38180019"]
    oth_t = sum(v["t"] for v in other26.values())
    oth_eur = sum(v["eur"] for v in other26.values())
    by_ms = {}
    for r in flows:
        if r["product"] == "38180011" and r["flow"] == "import":
            by_ms[r["member_state"]] = by_ms.get(r["member_state"], 0) + float(r["extra_tonnes"])
    need(abs(sum(by_ms.values()) / waf_t - 1) < 0.01, "member-state PV-wafer imports do not add up to the EU total")
    waf_it = by_ms.get("IT", 0)
    need(waf_it / waf_t > 0.9, "Italy no longer takes more than 90% of PV-wafer imports")
    th, ce = fac["wafer_thickness_um"], fac["cell_efficiency"]
    waf_gw = wafer_gw(waf_t, th["central"], ce["central"])
    waf_range = sorted([wafer_gw(waf_t, th["low"], ce["central"]), wafer_gw(waf_t, th["high"], ce["central"]),
                        wafer_gw(waf_t, th["central"], ce["low"])])
    annual = 12 / 9
    need(waf_gw * annual < fac["assumed_wafer_lane_gw_per_year"] / 5,
         "Modelled PV-wafer imports are no longer below a fifth of the assumed 8.5 GW a year")
    waf_it_gw = wafer_gw(waf_it, th["central"], ce["central"])

    # inverters, glass
    inv = {c: A[(c, "import", "2025")] for c in ("85044085", "85044086")}
    mppt = M["85044084"]
    mppt_items = sum(v["su"] or 0 for v in mppt.values())
    mppt_t = sum(v["t"] for v in mppt.values())
    mppt_eur = sum(v["eur"] for v in mppt.values())
    mppt_cn = 100 * sum(v["cn_t"] for v in mppt.values()) / mppt_t
    glass = A[("70071980", "import", "2025")]
    glass_tr = dict(glass["top_mass"]).get("TR")

    # 2. member states, modules 2025
    ms_imp = {r["member_state"]: r for r in flows if r["product"] == "85414300" and r["flow"] == "import" and r["period"] == "2025"}
    ms_exp = {r["member_state"]: r for r in flows if r["product"] == "85414300" and r["flow"] == "export" and r["period"] == "2025"}
    extra_sum = sum(float(r["extra_tonnes"]) for r in ms_imp.values())
    need(abs(extra_sum / mod["2025"]["t"] - 1) < 0.01, "member-state module imports do not add up to the EU-27 total")
    ranked = sorted(ms_imp, key=lambda k: -float(ms_imp[k]["extra_tonnes"]))
    nl = ms_imp["NL"]
    nl_share = 100 * float(nl["extra_tonnes"]) / extra_sum
    nl_dispatch = float(ms_exp["NL"]["intra_tonnes"])
    need(ranked[0] == "NL", "the Netherlands is no longer the first entry point for modules")
    poly_ms = {r["member_state"]: float(r["cn_tonnes"]) for r in flows
               if r["product"] == "28046100" and r["flow"] == "import" and r["period"] == "2025"}
    poly_ms_rank = sorted(poly_ms, key=lambda k: -poly_ms[k])
    cell_ms = {r["member_state"]: float(r["extra_tonnes"]) for r in flows
               if r["product"] == "85414200" and r["flow"] == "import" and r["period"] == "2025"}
    cell_ms_rank = sorted(cell_ms, key=lambda k: -cell_ms[k])

    # 3. Modelled watts
    eff, mass = fac["module_efficiency"], fac["module_areal_mass_kg_m2"]
    gw = {}
    for y in YEARS:
        net = mod[y]["t"] - modx[y]["t"]
        cases = {"central": module_gw(net, eff["central"], mass["central"]),
                 "eff_low": module_gw(net, eff["low"], mass["central"]),
                 "eff_high": module_gw(net, eff["high"], mass["central"]),
                 "mass_high": module_gw(net, eff["central"], mass["high"])}
        gw[y] = {"net_t": net, **cases, "low": min(cases.values()), "high": max(cases.values())}
    inst_rows = read_csv("installed_capacity_eurostat.csv")
    eurostat = {r["year"]: float(r["net_addition_mw"]) / 1000 for r in inst_rows if r["geo"] == "EU27_2020"}
    de = {r["year"]: float(r["net_addition_mw"]) / 1000 for r in inst_rows if r["geo"] == "DE"}
    need(de["2022"] < 0.5 * de["2023"], "the German 2022 series break is no longer in the Eurostat data")
    spe = inputs["installations_gw"]["spe_via_fraunhofer"]
    pvps = inputs["installations_gw"]["pvps"]
    inst = {"2023": (eurostat["2023"], "Eurostat, AC and DC mixed"), "2024": (spe["2024"], "SolarPower Europe"),
            "2025": (spe["2025"], "SolarPower Europe")}
    surplus_25 = (gw["2025"]["low"] - pvps["2025"], gw["2025"]["high"] - spe["2025"])
    need(surplus_25[0] > 0, "the Modelled 2025 net imports no longer exceed installations at the low end")
    wkg = w_per_kg(eff["central"], mass["central"])
    sep26 = M["85414300"]["2026-09"]["eur_kg"]
    mod_eur_w = sep26 / wkg
    pvx = inputs["prices"]["pvxchange_nov_2026"]["mainstream"]
    need(abs(mod_eur_w / pvx - 1) < 0.25, "the customs EUR per watt no longer sits within 25% of the pvXchange price")
    cell_eur_w = cell["2025"]["eur_kg"] * wafer_g_per_w(th["central"], ce["central"]) / 1000
    si = fac["silicon_g_per_w"]
    si_kt = {k: gw["2025"][k] * si["central"] for k in ("central", "low", "high")}
    si_kt["si_high"] = gw["2025"]["central"] * si["high"]

    # 4. plants and output
    inv_ = inputs["inventory"]["stages"]
    agg = read_csv("aggregate_inventories.csv")
    agg_text = " | ".join(r["value"] for r in agg)
    for stage, v in inv_.items():
        for key in ("nominal", "operating", "idle"):
            if v[key]:
                need(f"{v[key]:.1f}" in agg_text, f"the inventory figure {stage} {key} is not in the transcription")
    need(inv_["ingots"]["operating"] == 0 and inv_["wafers"]["operating"] == 0, "the inventory now lists ingot or wafer production")
    iea = inputs["iea_europe"]["gw"]
    eu_iea_ratio = 100 * inv_["modules"]["nominal"] / iea["modules"]
    out_rows = inputs["output"]
    italy3 = next(o for o in out_rows if o["geo"].startswith("Italy, 3SUN"))
    util_3sun = 100 * italy3["output_mw"] / italy3["capacity_mw"]
    it_mod = next(o for o in out_rows if o["geo"] == "Italy" and o["stage"] == "modules")
    es_mod = next(o for o in out_rows if o["geo"] == "Spain" and o["stage"] == "modules")
    util_it_mod = 100 * it_mod["output_mw"] / it_mod["capacity_mw"]
    util_es_mod = 100 * es_mod["output_mw"] / es_mod["capacity_mw"]
    params = read_csv("parameters.csv")
    need(any("6.7%" in r["value"] for r in params), "the Italian utilisation in parameters.csv has changed")
    register = read_csv("plant_register.csv")
    need(any(r["operator"].startswith("3SUN") and "200 cells" in r["output"] for r in register),
         "the register no longer carries the 3SUN output")
    prod = read_csv("prodcom_selected.csv")
    P = {(r["dataset"], r["product"], r["geo"], r["year"]): r for r in prod}
    pm = P[("DS-059367", "26112230", "EU27_2020", "2025")]
    pc = P[("DS-059367", "26112210", "EU27_2020", "2025")]
    pi = P[("DS-059367", "26112230", "IT", "2025")]
    pinv = P[("DS-059367", "27115032", "EU27_2020", "2025")]
    ppoly = P[("DS-059367", "20132160", "EU27_2020", "2025")]
    need(pm["pqntflag"] == ":R" and pm["pqntbase"] == pm["prodqnt"], "PRODCOM module pieces are no longer rounded to a base as large as the value")

    # 5. episode
    mm = M["85414300"]
    peak_m = max(mm, key=lambda k: mm[k]["eur_kg"])
    low_m = min(mm, key=lambda k: mm[k]["eur_kg"])
    last_m = max(mm)
    need(low_m > peak_m and last_m > low_m, "the module unit value no longer fell from a peak and then rose")
    jan26 = mm["2026-01"]["eur_kg"]
    rise_26 = 100 * (mm[last_m]["eur_kg"] / jan26 - 1)
    js25 = sum(mm[f"2025-{m:02d}"]["t"] for m in range(1, 10))
    js26 = sum(mm[f"2026-{m:02d}"]["t"] for m in range(1, 10))
    stocks = inputs["stocks"]
    esmc = next(s for s in stocks if s["source"] == "esmc")
    smm_start = next(s for s in stocks if s["date"] == "start of 2024")
    ratio_lo, ratio_hi = esmc["low"] / smm_start["low"], esmc["high"] / smm_start["high"]
    need(2.5 <= ratio_lo and ratio_hi <= 3.5, "the early-2024 stock estimates no longer differ by a factor of about three")
    stock_min = min(s["low"] for s in stocks)
    stock_max = max(s["high"] for s in stocks)
    timeline = " ".join(r["event_or_quote"] for r in read_csv("episode_timeline.csv"))
    for q in ("40 gigawatts", "70-85 GW", "approximately 33 GW", "April 1, 2026", "14 December 2027", "30 December 2025"):
        need(q in timeline, f"the episode transcription no longer contains '{q}'")

    R.update({
        "mod": mod, "modx": modx, "cell": cell, "poly": poly, "polyx": polyx, "wafer_old": wafer_old,
        "eurkg_fall": eurkg_fall, "mass_band": mass_band, "poly_exp_fall": poly_exp_fall, "us_value_25": us_value_25,
        "grade": grade, "waf": {"t": waf_t, "eur": waf_eur, "cn_t": waf_cn, "it_t": waf_it, "gw_9m": waf_gw,
                                "gw_9m_range": waf_range, "gw_year": waf_gw * annual,
                                "gw_year_range": [x * annual for x in (waf_range[0], waf_range[-1])],
                                "it_gw_9m": waf_it_gw, "other_t": oth_t, "other_eur": oth_eur,
                                "g_per_w": wafer_g_per_w(th["central"], ce["central"]), "by_member_state": by_ms},
        "inv": inv, "mppt": {"items": mppt_items, "t": mppt_t, "eur": mppt_eur, "cn_mass": mppt_cn},
        "glass": glass, "glass_tr": glass_tr,
        "ms": {"imp": ms_imp, "exp": ms_exp, "ranked": ranked, "extra_sum": extra_sum, "nl_share": nl_share,
               "nl_dispatch": nl_dispatch, "poly_cn": poly_ms, "poly_rank": poly_ms_rank, "cell": cell_ms,
               "cell_rank": cell_ms_rank},
        "gw": gw, "eurostat": eurostat, "de": de, "inst": inst, "surplus_25": surplus_25, "wkg": wkg,
        "mod_eur_w": mod_eur_w, "sep26": sep26, "cell_eur_w": cell_eur_w, "si_kt": si_kt,
        "eu_iea_ratio": eu_iea_ratio, "util_3sun": util_3sun, "util_it_mod": util_it_mod, "util_es_mod": util_es_mod,
        "prodcom": {"modules": pm, "cells": pc, "italy": pi, "inverters": pinv, "poly": ppoly},
        "episode": {"peak_m": peak_m, "low_m": low_m, "last_m": last_m, "rise_26": rise_26, "jan26": jan26,
                    "js25": js25, "js26": js26, "stock_min": stock_min, "stock_max": stock_max,
                    "ratio": [ratio_lo, ratio_hi]},
        "monthly_modules": mm, "_monthly_all": M,
    })
    return R


# ---------------------------------------------------------------- charts

def chart_monthly(mm):
    months = sorted(mm)
    W, left, right = 720, 58, 64
    n = len(months)
    step = (W - left - right) / n
    top_h, bot_h, gap = 150, 120, 34
    y_top0, y_bot0 = 18, 18 + top_h + gap
    vmax, tmax = 6.0, 600.0
    s = [f'<svg viewBox="0 0 {W} {y_bot0 + bot_h + 34}" role="img" aria-label="EU-27 imports of solar modules from '
         f'outside the EU by month, January 2022 to September 2026: value per kilogram and mass" style="{FONT}">']
    # axes and grid
    for v in (0, 2, 4, 6):
        y = y_top0 + top_h - v / vmax * top_h
        s.append(f'<line x1="{left}" y1="{y:.1f}" x2="{W - right}" y2="{y:.1f}" stroke="#e3e7e9"/>')
        s.append(f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end" fill="{MUTED}">{v}</text>')
    for v in (0, 200, 400, 600):
        y = y_bot0 + bot_h - v / tmax * bot_h
        s.append(f'<line x1="{left}" y1="{y:.1f}" x2="{W - right}" y2="{y:.1f}" stroke="#e3e7e9"/>')
        s.append(f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end" fill="{MUTED}">{v}</text>')
    s.append(f'<text x="{left}" y="{y_top0 - 6}" fill="{INK}">Declared value, EUR per kilogram</text>')
    s.append(f'<text x="{left}" y="{y_bot0 - 6}" fill="{INK}">Mass, thousand tonnes</text>')
    pts = []
    for i, m in enumerate(months):
        x = left + (i + 0.5) * step
        v, t = mm[m]["eur_kg"], mm[m]["t"]
        pts.append((x, y_top0 + top_h - v / vmax * top_h, m, v))
        h = t / 1000 / tmax * bot_h
        colour = NAVY if m >= "2026-04" else GREY
        s.append(f'<rect x="{x - step * 0.4:.1f}" y="{y_bot0 + bot_h - h:.1f}" width="{step * 0.8:.1f}" height="{h:.1f}" '
                 f'fill="{colour}"><title>{month_name(m)}: {f0(t)} t</title></rect>')
        if m.endswith("-01"):
            s.append(f'<text x="{x:.1f}" y="{y_bot0 + bot_h + 16}" text-anchor="middle" fill="{MUTED}">{m[:4]}</text>')
    s.append('<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (
        TEAL, " ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in pts)))
    peak = max(pts, key=lambda p: p[3])
    low = min(pts, key=lambda p: p[3])
    last = pts[-1]
    for x, y, m, v in pts:
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.4" fill="{TEAL}"><title>{month_name(m)}: EUR {v:.2f} per kg</title></circle>')
    for (x, y, m, v), dy, anchor in ((peak, -8, "middle"), (low, 16, "middle"), (last, -8, "start")):
        dx = 6 if anchor == "start" else 0
        s.append(f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" fill="{INK}">{v:.2f}</text>')
    tmax_m = max(months, key=lambda k: mm[k]["t"])
    i = months.index(tmax_m)
    x = left + (i + 0.5) * step
    s.append(f'<text x="{x:.1f}" y="{y_bot0 + bot_h - mm[tmax_m]["t"] / 1000 / tmax * bot_h - 4:.1f}" text-anchor="middle" '
             f'fill="{INK}">{f0(mm[tmax_m]["t"] / 1000)}</text>')
    lx = left + months.index("2026-04") * step
    s.append(f'<line x1="{lx:.1f}" y1="{y_top0}" x2="{lx:.1f}" y2="{y_bot0 + bot_h}" stroke="{AMBER}" stroke-dasharray="3 3">'
             f'<title>1 April 2026: China cancels the export VAT rebate on photovoltaic products</title></line>')
    s.append(f'<text x="{lx - 4:.1f}" y="{y_top0 + 12}" text-anchor="end" fill="{AMBER}">1 April 2026</text>')
    s.append("</svg>")
    return "".join(s)


def chart_watts(R):
    years = ("2023", "2024", "2025")
    W, left, scale_max = 640, 150, 100.0
    bar_w = W - left - 80
    s = [f'<svg viewBox="0 0 {W} {len(years) * 64 + 26}" role="img" aria-label="Modelled EU-27 net imports of solar '
         f'modules in gigawatts against installations, 2023 to 2025" style="{FONT}">']
    y = 10
    for yr in years:
        g = R["gw"][yr]
        inst, label = R["inst"][yr]
        s.append(f'<text x="{left - 10}" y="{y + 13}" text-anchor="end" fill="{INK}">{yr} net imports</text>')
        w = g["central"] / scale_max * bar_w
        s.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="18" rx="3" fill="{TEAL}"><title>{yr}: Modelled net '
                 f'imports {f1(g["central"])} GW</title></rect>')
        x1, x2 = left + g["low"] / scale_max * bar_w, left + g["high"] / scale_max * bar_w
        s.append(f'<line x1="{x1:.1f}" y1="{y + 9}" x2="{x2:.1f}" y2="{y + 9}" stroke="{AMBER}" stroke-width="2">'
                 f'<title>{yr}: {f1(g["low"])} to {f1(g["high"])} GW when one factor is changed</title></line>')
        s.append(f'<text x="{x2 + 6:.1f}" y="{y + 13}" fill="{INK}">{f1(g["central"])} GW (Modelled)</text>')
        y += 24
        s.append(f'<text x="{left - 10}" y="{y + 13}" text-anchor="end" fill="{INK}">installed</text>')
        w = inst / scale_max * bar_w
        s.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="18" rx="3" fill="{NAVY}"><title>{yr}: installed '
                 f'{f1(inst)} GW ({escape(label)})</title></rect>')
        s.append(f'<text x="{left + w + 6:.1f}" y="{y + 13}" fill="{INK}">{f1(inst)} GW</text>')
        y += 40
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- tables

def stage_table(R):
    rows = []

    def add(label, year, d, period=None):
        rows.append((label, period or year, f0(d["t"]), f1(d["eur"] / 1e6), f2(d["eur"] / d["t"] / 1000),
                     pct(d["cn_mass"]), pct(d["cn_value"])))
    for y in YEARS:
        add("Modules, 8541 43 00", y, R["mod"][y])
    for y in YEARS:
        add("Cells, 8541 42 00", y, R["cell"][y])
    for y in YEARS:
        add("Polysilicon, all grades, 2804 61 00", y, R["poly"][y])
    for y in YEARS:
        add("Doped silicon, solar and semiconductor, 3818 00 10", y, R["wafer_old"][y])
    w = R["waf"]
    for label, key in (("PV wafers, 3818 00 11", "38180011"), ("Other doped silicon, 3818 00 19", "38180019")):
        ms = R["_monthly_all"][key].values()
        d = {"t": sum(v["t"] for v in ms), "eur": sum(v["eur"] for v in ms)}
        d["cn_mass"] = 100 * sum(v["cn_t"] for v in ms) / d["t"]
        d["cn_value"] = 100 * sum(v["cn_eur"] for v in ms) / d["eur"]
        add(label, "2026", d, "Jan to Sep 2026")
    return "\n".join(f'<tr><th scope="row">{a}</th><td>{b}</td>' + "".join(f'<td class="n">{c}</td>' for c in rest) + "</tr>"
                     for a, b, *rest in rows)


def export_table(R):
    out = []
    for y in YEARS:
        mx, px = R["modx"][y], R["polyx"][y]
        dest = "; ".join(f"{NAMES.get(c, c)} {pct(s)}" for c, s in mx["top_mass"])
        out.append(f'<tr><th scope="row">{y}</th><td class="n">{f0(mx["t"])}</td><td>{dest}</td>'
                   f'<td class="n">{f0(px["t"])}</td><td class="n">{f0(R["poly"][y]["t"])}</td><td class="n">{pct(px["cn_mass"])}</td></tr>')
    return "\n".join(out)


def member_table(R):
    ms = R["ms"]
    rows = []
    shown = ms["ranked"][:10]
    rest = [k for k in ms["ranked"] if k not in shown]

    def vals(keys):
        ext = sum(float(ms["imp"][k]["extra_tonnes"]) for k in keys)
        cn = sum(float(ms["imp"][k]["cn_tonnes"]) for k in keys)
        arr = sum(float(ms["imp"][k]["intra_tonnes"]) for k in keys)
        dis = sum(float(ms["exp"][k]["intra_tonnes"]) for k in keys if k in ms["exp"])
        return ext, cn, arr, dis
    for k in shown:
        ext, cn, arr, dis = vals([k])
        rows.append((NAMES[k], f0(ext), pct(100 * ext / ms["extra_sum"]), pct(100 * cn / ext), f0(arr), f0(dis)))
    ext, cn, arr, dis = vals(rest)
    rows.append((f"Other {len(rest)} member states", f0(ext), pct(100 * ext / ms["extra_sum"]), pct(100 * cn / ext), f0(arr), f0(dis)))
    ext, cn, arr, dis = vals(ms["ranked"])
    rows.append(("All 27, sum of national declarations", f0(ext), "100%", pct(100 * cn / ext), f0(arr), f0(dis)))
    return rows_html(rows)


def lines_table(inputs):
    return "\n".join(f'<tr><th scope="row">{escape(l["code"][:4])} {escape(l["code"][4:6])} {escape(l["code"][6:])}</th>'
                     f'<td>{escape(l["text"])}</td><td>{escape(l["valid"])}</td><td>{escape(l["unit"])}</td>'
                     f'<td>{escape(l["holds"])}</td></tr>' for l in inputs["lines"])


def watts_table(R):
    out = []
    for y in YEARS:
        g = R["gw"][y]
        if y == "2022":
            inst = "not comparable (Eurostat series break for Germany)"
            diff = "—"
        else:
            v, label = R["inst"][y]
            inst = f"{f1(v)} ({escape(label)})"
            diff = f"{f1(g['central'] - v)}"
        out.append(f'<tr><th scope="row">{y}</th><td class="n">{f0(g["net_t"])}</td><td class="n">{f1(g["central"])}</td>'
                   f'<td class="n">{f1(g["low"])} to {f1(g["high"])}</td><td>{inst}</td><td class="n">{diff}</td></tr>')
    return "\n".join(out)


def oat_table(R, fac):
    g = R["gw"]["2025"]
    eff, mass = fac["module_efficiency"], fac["module_areal_mass_kg_m2"]
    rows = [("Central: efficiency " + pct(100 * eff["central"]) + f", {mass['central']} kg/m²", f1(g["central"]), f0(R["si_kt"]["central"])),
            (f"Efficiency {pct(100 * eff['low'], 0)} (older modules)", f1(g["eff_low"]), f0(g["eff_low"] * fac["silicon_g_per_w"]["central"])),
            (f"Efficiency {pct(100 * eff['high'])} (Q4 2025 to Q3 2026)", f1(g["eff_high"]), f0(g["eff_high"] * fac["silicon_g_per_w"]["central"])),
            (f"Module mass {mass['high']} kg/m² (glass-glass)", f1(g["mass_high"]), f0(g["mass_high"] * fac["silicon_g_per_w"]["central"])),
            (f"Silicon {fac['silicon_g_per_w']['high']} g/W (the 2024 value)", f1(g["central"]), f0(R["si_kt"]["si_high"]))]
    return rows_html(rows)


def wafer_table(R, fac):
    w = R["waf"]
    th, ce = fac["wafer_thickness_um"], fac["cell_efficiency"]
    rows = [(f"Central: {th['central']} µm, cell efficiency {pct(100 * ce['central'])}", f2(w["gw_9m"]), f2(w["gw_9m"] * 12 / 9)),
            (f"{th['low']} µm (heterojunction)", f2(wafer_gw(w["t"], th["low"], ce["central"])), f2(wafer_gw(w["t"], th["low"], ce["central"]) * 12 / 9)),
            (f"{th['high']} µm (p-type average)", f2(wafer_gw(w["t"], th["high"], ce["central"])), f2(wafer_gw(w["t"], th["high"], ce["central"]) * 12 / 9)),
            (f"Cell efficiency {pct(100 * ce['low'])}", f2(wafer_gw(w["t"], th["central"], ce["low"])), f2(wafer_gw(w["t"], th["central"], ce["low"]) * 12 / 9))]
    return rows_html(rows)


def inventory_table(inputs):
    names = {"polysilicon": "Polysilicon", "ingots": "Ingots", "wafers": "Wafers", "cells": "Cells", "modules": "Modules"}
    out = []
    for k, v in inputs["inventory"]["stages"].items():
        cells = [v[c] for c in ("nominal", "operating", "idle", "closed_2024_25", "announced", "potential_2030")]
        iea = inputs["iea_europe"]["gw"].get(k)
        out.append((names[k], *[("—" if c is None else f"{c:g}") for c in cells], "not given" if iea is None else f"{iea:g}"))
    return rows_html(out)


def output_table(inputs, sources):
    out = []
    for o in inputs["output"]:
        ratio = "—"
        if o["output_mw"] is not None and o["capacity_mw"]:
            ratio = pct(100 * o["output_mw"] / o["capacity_mw"])
        out.append((escape(o["geo"]), str(o["year"]), escape(o["stage"]),
                    "not published" if o["output_mw"] is None else f"{o['output_mw']:,g}",
                    "not published" if o["capacity_mw"] is None else f"{o['capacity_mw']:,g}", ratio,
                    link(sources, o["source"], SHORT.get(o["source"])) + " · " + escape(o["class"])))
    return "\n".join(f'<tr><th scope="row">{a}</th><td>{b}</td><td>{c}</td><td class="n">{d}</td><td class="n">{e}</td>'
                     f'<td class="n">{f}</td><td>{g}</td></tr>' for a, b, c, d, e, f, g in out)


def stage_rank(stage):
    for i, key in enumerate(STAGE_ORDER):
        if stage.startswith(key):
            return i
    return len(STAGE_ORDER)


def register_table(sources):
    rows = [r for r in read_csv("plant_register.csv")
            if r["eu27"] == "Y" and not r["stage"].startswith("module (names only)")]
    rows.sort(key=lambda r: (stage_rank(r["stage"]), r["country"], r["operator"]))
    out = []
    for r in rows:
        keys = []
        for frag, key in FILE_TO_SOURCE:
            if frag in r["source_file"] and key not in keys:
                keys.append(key)
        src = ", ".join(link(sources, k, SHORT[k]) for k in keys)
        cap = " ".join(x for x in (r["nameplate"], r["nameplate_unit"]) if x)
        cap = cap.replace("not in saved sources", "not found")
        if cap and r["nameplate_as_of"] and r["nameplate_unit"]:
            cap += f" ({r['nameplate_as_of']})"
        unit = "" if r["output_unit"] == "EUR" else r["output_unit"]
        output = " ".join(x for x in (r["output"], unit) if x)
        if output and r["output_year"]:
            output += f" ({r['output_year']})"
        status = r["status"] + (f", {r['status_date']}" if r["status_date"] else "")
        inputs_ = r["feedstock_origin"].replace(" - ", "; ")
        site = escape(r["operator"]) + (", " + escape(r["site"]) if r["site"] else "")
        out.append(f'<tr><th scope="row">{site}</th><td>{escape(r["stage"])}</td><td>{escape(r["country"])}</td>'
                   f'<td>{escape(status)}</td><td>{escape(cap) or "—"}</td><td>{escape(output) or "not published"}</td>'
                   f'<td>{escape(inputs_) or "not stated"}</td><td>{src} · {escape(r["source_class"])}</td></tr>')
    return "\n".join(out), len(rows)


def params_table(sources):
    keep = {"specific silicon consumption": "pvps_trends_2026", "wafer thickness": "pvps_trends_2026",
            "module efficiency (shipment-weighted top-10)": "fraunhofer_report", "module areal mass": "fraunhofer_report",
            "world module utilisation": "pvps_trends_2026", "China polysilicon operating rate": "pvps_trends_2026",
            "EU plant utilisation (only measured case)": "nsr_italy", "world polysilicon split solar vs total": "pvps_trends_2026",
            "line yields wafer->cell->module and CTM": None}
    labels = {"EU plant utilisation (only measured case)": "EU plant utilisation, the one measured case (3SUN, Italy)",
              "line yields wafer->cell->module and CTM": "Line yields, wafer to cell to module, and cell-to-module ratio",
              "module efficiency (shipment-weighted top-10)": "Module efficiency, shipment-weighted",
              "world polysilicon split solar vs total": "World polysilicon output, solar and all grades"}
    out = []
    for r in read_csv("parameters.csv"):
        if r["parameter"] not in keep:
            continue
        key = keep[r["parameter"]]
        src = link(sources, key, SHORT[key]) if key else "ITRPV 2026 holds survey values; not obtained"
        value = r["value"].replace("NOT FOUND", "not found").replace(" um", " µm")
        unit = r["unit"].replace("um", "µm").replace("kg/m2", "kg/m²")
        if unit == "%" or unit in value:
            unit = ""
        label = labels.get(r["parameter"], r["parameter"])
        label = label[0].upper() + label[1:]
        when = ", ".join(x for x in (r["year"], r["geography"]) if x) or "—"
        out.append(f'<tr><th scope="row">{escape(label)}</th>'
                   f'<td>{escape(value)} {escape(unit)}</td><td>{escape(when)}</td>'
                   f'<td>{escape(r["class"])}</td><td>{src}</td></tr>')
    return "\n".join(out)


def stocks_table(inputs, sources):
    return "\n".join(f'<tr><th scope="row">{escape(s["date"])}</th><td>{escape(s["estimate"])}</td><td>{escape(s["who"])}</td>'
                     f'<td>{link(sources, s["source"], sources[s["source"]]["vintage"])}</td></tr>' for s in inputs["stocks"])


def measures_table(inputs, sources):
    def nice(d):
        parts = d.split("-")
        if len(parts) == 3:
            return f"{int(parts[2])} {MONTHS[int(parts[1]) - 1]} {parts[0]}"
        return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}"
    return "\n".join(f'<tr><th scope="row">{nice(m["date"])}</th><td>{escape(m["what"])}</td><td>{escape(m["class"])}</td>'
                     f'<td>{link(sources, m["source"], "text")}</td></tr>' for m in inputs["measures"])


def share_rows(inputs):
    p = inputs["concentration"]["production_2023"]["stage_shares_pct"]
    c = inputs["concentration"]["capacity_2024"]["stage_shares_pct"]
    return rows_html([(k.capitalize(), f"{p[k]:g}%", f"{c[k]:g}%") for k in ("polysilicon", "wafers", "cells", "modules")])


def trade_rows(trade):
    year = trade["years"][-1]
    out = []
    for code, info in trade["codes"].items():
        item = trade["years_data"][str(year)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "—"
        amount = f'${item["world_usd"] / 1e9:,.1f} billion' if item["world_usd"] else "—"
        out.append(f'<tr data-trade-code="{escape(code)}"><th scope="row">{escape(info["title"])} ({escape(code)})</th>'
                   f'<td>{escape(amount)}</td><td>{escape(lead)}</td><td>{escape(info["boundary"])}</td></tr>')
    return "\n".join(out), year


# ---------------------------------------------------------------- render

def render(inputs, R, trade):
    S = inputs["sources"]
    fac = inputs["factors"]
    mod, cell, poly, polyx, w = R["mod"], R["cell"], R["poly"], R["polyx"], R["waf"]
    ms = R["ms"]
    g25 = R["gw"]["2025"]
    ep = R["episode"]
    inv = inputs["inventory"]["stages"]
    q = inputs["quotes"]
    pc = R["prodcom"]
    register, n_register = register_table(S)
    trows, tyear = trade_rows(trade)
    filed = FILED.read_text(encoding="utf-8")
    nl = ms["imp"]["NL"]
    V = {
        "title": escape(TITLE), "deck": escape(DECK), "version": REVISION, "version_text": REVISION_TEXT,
        # findings
        "mod_imp_25_mt": f2(mod["2025"]["t"] / 1e6), "mod_eur_25": f2(mod["2025"]["eur"] / 1e9),
        "mod_imp_22_mt": f2(mod["2022"]["t"] / 1e6), "mod_eur_22": f1(mod["2022"]["eur"] / 1e9),
        "mod_eurkg_22": f2(mod["2022"]["eur_kg"]), "mod_eurkg_25": f2(mod["2025"]["eur_kg"]),
        "mod_eurkg_fall": f"{R['eurkg_fall']:.0f}", "mod_mass_band": f"{math.ceil(R['mass_band'] * 10) / 10:.1f}",
        "mod_cn_25": pct(mod["2025"]["cn_mass"]), "mod_cn_22": pct(mod["2022"]["cn_mass"]),
        "mod_cnv_25": pct(mod["2025"]["cn_value"]),
        "cell_22": f0(cell["2022"]["t"]), "cell_25": f0(cell["2025"]["t"]), "cell_cn_25": pct(cell["2025"]["cn_mass"]),
        "gw25": f1(g25["central"]), "gw25_lo": f1(g25["low"]), "gw25_hi": f1(g25["high"]),
        "inst_spe_25": f1(inputs["installations_gw"]["spe_via_fraunhofer"]["2025"]),
        "inst_pvps_25": f1(inputs["installations_gw"]["pvps"]["2025"]),
        "waf_t": f0(w["t"]), "waf_cn": f0(w["cn_t"]), "waf_it": f0(w["it_t"]), "waf_eur_m": f1(w["eur"] / 1e6),
        "waf_eurkg": f1(w["eur"] / w["t"] / 1000), "oth_eurkg": f0(w["other_eur"] / w["other_t"] / 1000),
        "waf_gw_9m": f2(w["gw_9m"]), "waf_gw_9m_lo": f2(w["gw_9m_range"][0]), "waf_gw_9m_hi": f2(w["gw_9m_range"][-1]),
        "waf_gw_yr": f1(w["gw_year"]), "waf_gw_yr_lo": f1(w["gw_year_range"][0]), "waf_gw_yr_hi": f1(w["gw_year_range"][1]),
        "waf_it_gw": f2(w["it_gw_9m"]), "waf_gpw": f2(w["g_per_w"]), "wafer_lane": f"{fac['assumed_wafer_lane_gw_per_year']:g}",
        "poly_exp_25": f0(polyx["2025"]["t"]), "poly_exp_22": f0(polyx["2022"]["t"]), "poly_imp_25": f0(poly["2025"]["t"]),
        "poly_exp_fall": f"{R['poly_exp_fall']:.0f}", "poly_exp_cn_22": pct(polyx["2022"]["cn_mass"]),
        "poly_exp_cn_25": pct(polyx["2025"]["cn_mass"]), "poly_imp_cn_mass_25": pct(poly["2025"]["cn_mass"]),
        "poly_imp_cn_val_25": pct(poly["2025"]["cn_value"]), "poly_us_val_25": pct(R["us_value_25"]),
        "poly_cn_eurkg": f2(R["grade"]["2025"]["cn_eur_kg"]), "poly_rest_eurkg": f2(R["grade"]["2025"]["rest_eur_kg"]),
        "poly_cn_eurkg_24": f2(R["grade"]["2024"]["cn_eur_kg"]), "poly_rest_eurkg_24": f2(R["grade"]["2024"]["rest_eur_kg"]),
        "inv_mod_nom": f"{inv['modules']['nominal']:g}", "inv_mod_op": f"{inv['modules']['operating']:g}",
        "inv_mod_idle": f"{inv['modules']['idle']:g}", "inv_mod_closed": f"{inv['modules']['closed_2024_25']:g}",
        "inv_cell_nom": f"{inv['cells']['nominal']:g}", "inv_cell_op": f"{inv['cells']['operating']:g}",
        "inv_cell_idle": f"{inv['cells']['idle']:g}", "inv_poly": f"{inv['polysilicon']['operating']:g}",
        "inv_ingot_closed": f"{inv['ingots']['closed_2024_25']:g}",
        "util_3sun": pct(R["util_3sun"]), "util_it_mod": pct(R["util_it_mod"]), "util_es_mod": pct(R["util_es_mod"]), "eu_iea_ratio": f"{R['eu_iea_ratio']:.0f}",
        "uv_peak": f2(R["monthly_modules"][ep["peak_m"]]["eur_kg"]), "uv_peak_m": month_name(ep["peak_m"]),
        "uv_low": f2(R["monthly_modules"][ep["low_m"]]["eur_kg"]), "uv_low_m": month_name(ep["low_m"]),
        "uv_last": f2(R["monthly_modules"][ep["last_m"]]["eur_kg"]), "uv_last_m": month_name(ep["last_m"]),
        "uv_jan26": f2(ep["jan26"]),
        "wold_lo": f0(min(R["wafer_old"][y]["eur_kg"] for y in YEARS)), "wold_hi": f0(max(R["wafer_old"][y]["eur_kg"] for y in YEARS)), "uv_rise_26": f"{ep['rise_26']:.0f}",
        "js25": f0(ep["js25"]), "js26": f0(ep["js26"]),
        "js_change": (f"{abs(100 * (ep['js26'] / ep['js25'] - 1)):.1f}% " + ("less" if ep["js26"] < ep["js25"] else "more")),
        "stock_min": f"{ep['stock_min']:g}", "stock_max": f"{ep['stock_max']:g}",
        # tables and charts
        "stage_rows": stage_table(R), "export_rows": export_table(R), "member_rows": member_table(R),
        "lines_rows": lines_table(inputs), "watts_rows": watts_table(R), "oat_rows": oat_table(R, fac),
        "wafer_rows": wafer_table(R, fac), "inventory_rows": inventory_table(inputs),
        "output_rows": output_table(inputs, S), "register_rows": register, "n_register": str(n_register),
        "params_rows": params_table(S), "stocks_rows": stocks_table(inputs, S), "measures_rows": measures_table(inputs, S),
        "share_rows": share_rows(inputs), "trade_rows": trows, "trade_year": str(tyear),
        "chart_monthly": chart_monthly(R["monthly_modules"]), "chart_watts": chart_watts(R),
        "filed": filed,
        # member states
        "nl_t": f0(float(nl["extra_tonnes"])), "nl_share": pct(ms["nl_share"]), "nl_dispatch": f0(ms["nl_dispatch"]),
        "nl_dispatch_share": f"{100 * ms['nl_dispatch'] / float(nl['extra_tonnes']):.0f}",
        "second_ms": NAMES[ms["ranked"][1]], "second_t": f0(float(ms["imp"][ms["ranked"][1]]["extra_tonnes"])),
        "poly_ms1": NAMES[ms["poly_rank"][0]], "poly_ms1_the": the(NAMES[ms["poly_rank"][0]]), "poly_ms1_t": f0(ms["poly_cn"][ms["poly_rank"][0]]),
        "poly_ms2": NAMES[ms["poly_rank"][1]], "poly_ms2_t": f0(ms["poly_cn"][ms["poly_rank"][1]]),
        "cell_ms": "; ".join(f"{NAMES[k]} {f0(ms['cell'][k])} t" for k in ms["cell_rank"][:5]),
        # other lines
        "inv_small_eur": f2(R["inv"]["85044085"]["eur"] / 1e9), "inv_small_cnv": pct(R["inv"]["85044085"]["cn_value"]),
        "inv_small_cnm": pct(R["inv"]["85044085"]["cn_mass"]), "inv_big_eur": f2(R["inv"]["85044086"]["eur"] / 1e9),
        "inv_big_cnv": pct(R["inv"]["85044086"]["cn_value"]), "inv_big_cnm": pct(R["inv"]["85044086"]["cn_mass"]),
        "mppt_items": f2(R["mppt"]["items"] / 1e6), "mppt_t": f0(R["mppt"]["t"]), "mppt_eur": f2(R["mppt"]["eur"] / 1e9),
        "mppt_cn": pct(R["mppt"]["cn_mass"]),
        "glass_t": f0(R["glass"]["t"]), "glass_m2": f1(R["glass"]["su"] / 1e6), "glass_cn": pct(R["glass"]["cn_mass"]),
        "glass_tr": pct(R["glass_tr"]),
        "nov24_cell_t": f0(R_month(R, "85414200", "2024-11")["t"]), "nov24_cell_eurkg": f1(R_month(R, "85414200", "2024-11")["eur_kg"]),
        # watts
        "wkg": f1(R["wkg"]), "eff_c": pct(100 * fac["module_efficiency"]["central"]), "mass_c": f"{fac['module_areal_mass_kg_m2']['central']:g}",
        "sep26": f2(R["sep26"]), "mod_eur_w": f"{R['mod_eur_w']:.3f}", "pvx": f"{inputs['prices']['pvxchange_nov_2026']['mainstream']:.3f}",
        "cell_eurkg_25": f1(cell["2025"]["eur_kg"]), "cell_eur_w": f"{R['cell_eur_w']:.3f}",
        "infolink_cell": f"{inputs['prices']['infolink_topcon_cell_usd_w']:.3f}",
        "surplus_lo": f1(R["surplus_25"][0]), "surplus_hi": f1(R["surplus_25"][1]),
        "si_c": f0(R["si_kt"]["central"]), "si_lo": f0(R["si_kt"]["low"]), "si_hi": f0(R["si_kt"]["high"]),
        "si_g": f"{fac['silicon_g_per_w']['central']:g}", "de_2022": f2(R["de"]["2022"]), "de_2023": f1(R["de"]["2023"]),
        "eurostat_2024": f1(R["eurostat"]["2024"]),
        # production
        "pm_q": f1(float(pc["modules"]["prodqnt"]) / 1e6), "pm_qbase": f1(float(pc["modules"]["pqntbase"]) / 1e6),
        "pm_v": f0(float(pc["modules"]["prodval_eur"]) / 1e6), "pm_vbase": f0(float(pc["modules"]["pvalbase"]) / 1e6),
        "pc_q": f2(float(pc["cells"]["prodqnt"]) / 1e6), "pc_v": f0(float(pc["cells"]["prodval_eur"]) / 1e6),
        "pi_q": f0(float(pc["italy"]["prodqnt"])), "pinv_q": f2(float(pc["inverters"]["prodqnt"]) / 1e6),
        "pinv_v": f1(float(pc["inverters"]["prodval_eur"]) / 1e9),
        "ppoly_q": f0(float(pc["poly"]["prodqnt"]) / 1e6), "ppoly_base": f0(float(pc["poly"]["pqntbase"]) / 1e6),
        # quotes (exact)
        **{f"q_{k}": escape(v["text"]) for k, v in q.items()},
        "q_inv1": escape(inputs["inventory"]["quotes"][0]), "q_inv2": escape(inputs["inventory"]["quotes"][1]),
        "q_inv3": escape(inputs["inventory"]["quotes"][2]), "q_iea": escape(inputs["iea_europe"]["quote"]),
        "q_pvps_eu": escape(inputs["iea_europe"]["pvps_quote"]), "q_iea_inv": escape(inputs["iea_europe"]["inverter_quote"]),
        "q_si": escape(fac["silicon_g_per_w"]["quote"]),
        "iea_mod": f"{inputs['iea_europe']['gw']['modules']:g}", "iea_cells": f"{inputs['iea_europe']['gw']['cells']:g}",
        "iea_wafers": f"{inputs['iea_europe']['gw']['wafers']:g}", "iea_poly": f"{inputs['iea_europe']['gw']['polysilicon']:g}",
        "iea_inv": f"{inputs['iea_europe']['gw']['inverters']:g}",
        "pvx_mainstream_rise": f"{inputs['prices']['pvxchange_nov_2026']['mainstream_since_jan_pct']:g}",
        "esmc_ratio_lo": f"{R['episode']['ratio'][0]:.1f}", "esmc_ratio_hi": f"{R['episode']['ratio'][1]:.1f}",
        "cost_saving": escape(inputs["cost_case"]["modeled_saving_pct"]),
        "references": "\n".join(f'<li>{link(S, k)} · {escape(v["vintage"])}</li>' for k, v in S.items()),
    }
    for k in list(S):
        V[f"s_{k}"] = link(S, k, SHORT.get(k))
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(V)


def the(name):
    return "the " + name if name in ("Netherlands", "United States", "United Kingdom") else name


def R_month(R, code, month):
    return R["_monthly_all"][code][month]


def check_page(html):
    main = html.split('<section class="filed"')[0]
    body = main.split("<article>")[1]
    lowered = body.lower()
    for word in BANNED:
        if word in lowered:
            raise SystemExit(f"solar page: the text contains '{word.strip()}'")
    if re.search(r"\$[A-Za-z_{]", body):
        raise SystemExit("solar page: an unfilled placeholder or a dollar sign is left in the text")
    prose = [p for p in body.split("<p") if "—" in p.split("</p>")[0]]
    if prose:
        raise SystemExit("solar page: a long dash is used in running text")
    for word in (" mine ", " mined "):
        if word in lowered:
            raise SystemExit("solar page: a sentence uses 'mine'; reword it")


def build():
    inputs = json.loads(INPUTS.read_text(encoding="utf-8"))
    trade = json.loads(TRADE.read_text(encoding="utf-8"))
    R = evaluate(inputs)
    html = render(inputs, R, trade)
    check_page(html)
    filed_inputs = json.loads(FILED_INPUTS.read_text(encoding="utf-8"))
    filed_results = filed_evaluate(filed_inputs)
    for needle in ("24 November 2026", "Calculated ceiling", "8.5 GW-equivalent"):
        if needle not in FILED.read_text(encoding="utf-8"):
            raise SystemExit(f"solar page: the filed text of 24 November 2026 no longer contains '{needle}'")
    if filed_results["closed_route"]["upper_bound_gw_per_year"] != 1.5:
        raise SystemExit("solar page: the filed model no longer reproduces its 1.5 GW ceiling")
    record = {
        "version": REVISION, "title": "Solar-PV chain", "h1": TITLE, "deck": DECK, "published": True,
        "chokepoint": inputs["chokepoint"],
        "sources": inputs["sources"],
        "results": {
            "modules": {y: R["mod"][y] for y in YEARS}, "module_exports": {y: R["modx"][y] for y in YEARS},
            "cells": {y: R["cell"][y] for y in YEARS}, "polysilicon_imports": {y: R["poly"][y] for y in YEARS},
            "polysilicon_exports": {y: R["polyx"][y] for y in YEARS}, "polysilicon_unit_values": R["grade"],
            "pv_wafers_2026_jan_sep": R["waf"],
            "member_states_modules_2025": {k: R["ms"]["imp"][k] for k in R["ms"]["ranked"]},
            "modelled_module_gw": {"status": "Modelled", "factors": inputs["factors"], "by_year": R["gw"],
                                   "silicon_in_2025_net_imports_kt": R["si_kt"]},
            "episode": R["episode"], "checks_passed": R["checks"],
        },
        "filed_2026_11_24": {"status": "Superseded on 13 December 2026; kept as filed in filed_2026-11-24.html.in",
                             "inputs": "data/filed_2026-11-24_inputs.json", "flow_results": filed_results,
                             "review_addendum": filed_followup(filed_inputs)},
    }
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(html, encoding="utf-8", newline="\n")
    return record


if __name__ == "__main__":
    build()
