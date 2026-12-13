"""Build the platinum-group metals study (page and evidence JSON) from files in this folder.

Inputs (no network access): evidence_inputs.json, article.html.in, filed_2026-11-25.html.in, data/*.json and
data/*.csv (written by fetch_eu_records.py or transcribed from the sources named in data/README.md),
out/pgm_trade.json (the frozen BACI extract) and the atlas's out/mined_years.json (BGS series).
Run from the repository root:  python pgm-catalyst-chain/record_pgm.py

The builder stops with a plain message when a sentence on the page would no longer match the numbers.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from html import escape
import re
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
FILED = HERE / "filed_2026-11-25.html.in"
TRADE = HERE / "out" / "pgm_trade.json"
MINED = ROOT / "out" / "mined_years.json"
OUT = HERE / "out" / "pgm_chain.json"
ARTICLE = HERE / "pgm-catalyst-chain.html"

TITLE = "Platinum, palladium and rhodium: supply by metal, Europe's refiners and the record since 2022"
DECK = ("South Africa supplies most platinum and rhodium, and Russia leads in palladium. This note adds what Europe "
        "imports, refines and recycles, the refiners' own figures, the producers' mine plans, and the record of Russian "
        "palladium and prices since 2022.")
DATE = "2026-12-13"
DATE_TEXT = "13 December 2026"
TONNES_PER_KOZ = 0.0311035
METALS = ("Platinum", "Palladium", "Rhodium")
REGIONS = ("South Africa", "Russia", "North America", "Zimbabwe", "Others")
EU = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())
NAMES = {"DE": "Germany", "IT": "Italy", "BE": "Belgium", "SE": "Sweden", "ES": "Spain", "NL": "Netherlands",
         "FR": "France", "PL": "Poland", "CZ": "Czechia", "HU": "Hungary", "AT": "Austria", "PT": "Portugal",
         "IE": "Ireland", "FI": "Finland", "SK": "Slovakia", "LU": "Luxembourg", "SI": "Slovenia"}
LINES = (("71101100", "Platinum, unwrought or powder", "metal"), ("71102100", "Palladium, unwrought or powder", "metal"),
         ("71103100", "Rhodium, unwrought or powder", "metal"), ("71151000", "Catalyst gauzes of platinum-group metals", "mass"),
         ("38151200", "Supported precious-metal catalysts", "mass"), ("84213200", "Catalytic converters and particulate filters", "mass"),
         ("71129200", "Waste and scrap of platinum-group metals", "mass"))
HOUSE = {"navy": "#15323a", "teal": "#0e7c74", "amber": "#b7791f", "grey": "#aab5ba", "text": "#1a1f24"}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rows_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def num(x, places=0):
    return f"{x:,.{places}f}"


def t(kg_or_koz, kind="kg", places=0):
    value = kg_or_koz / 1000 if kind == "kg" else kg_or_koz * TONNES_PER_KOZ
    return f"{value:,.{places}f}"


def koz_t(x, places=1):
    return f"{x * TONNES_PER_KOZ:,.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{c}</td>" for c in cells) + "</tr>")


def need(cond, message):
    if not cond:
        raise SystemExit("record_pgm: " + message)


def hhi_bounds(shares, other):
    base = sum((100 * s) ** 2 for s in shares)
    return round(base), round(base + (100 * other) ** 2)


# ----------------------------------------------------------------------------------------------- evaluation
def evaluate_core(inputs):
    """The 25 November 2026 calculations, kept: USGS shares, history, the Johnson Matthey 2025 balance,
    the palladium tonnage check and the BGS all-PGM series."""
    usgs = inputs["usgs_mcs2026"]
    world = usgs["world"]
    countries = usgs["countries"]
    named = {k: v for k, v in countries.items() if k != "Other countries"}
    reserve_sum = sum(v["reserves"] for v in named.values())
    shares = {name: {"pt_2024": v["pt_2024"] / world["pt_2024"], "pd_2024": v["pd_2024"] / world["pd_2024"],
                     "reserves": (v["reserves"] / reserve_sum) if v["reserves"] else None}
              for name, v in countries.items()}
    hhi = {m: hhi_bounds([shares[c][f"{m}_2024"] for c in named], shares["Other countries"][f"{m}_2024"])
           for m in ("pt", "pd")}
    history = [{"year": h["year"], "source": h["source"],
                "pt_sa": h["pt"]["South Africa"] / h["pt"]["world"], "pt_ru": h["pt"]["Russia"] / h["pt"]["world"],
                "pd_ru": h["pd"]["Russia"] / h["pd"]["world"], "pd_sa": h["pd"]["South Africa"] / h["pd"]["world"]}
               for h in inputs["usgs_history"]]
    jm = inputs["jm_2025"]["metals"]
    balance = {}
    for metal in METALS:
        m = jm[metal]
        primary, secondary, demand = sum(m["primary"].values()), sum(m["secondary"].values()), m["total_demand"]
        need(sum(m["demand"].values()) == demand, f"{metal}: demand sectors do not add to the published total")
        need(primary + secondary - demand == m["movement_in_stocks"], f"{metal}: supply minus demand is not the stock movement")
        balance[metal] = {
            "primary": primary, "secondary": secondary, "combined": primary + secondary, "demand": demand,
            "movement_in_stocks": m["movement_in_stocks"],
            "primary_share": {r: m["primary"][r] / primary for r in REGIONS},
            "secondary_share_of_supply": secondary / (primary + secondary),
            "automotive_share_of_secondary": m["secondary"]["Automotive"] / secondary,
            "automotive_share_of_demand": m["demand"]["Automotive"] / demand,
            "deficit_share_of_demand": -m["movement_in_stocks"] / demand,
        }
    trade = load(TRADE)
    series = {p["year"]: p for p in trade["series"]["711021"]}
    records = inputs["trade_checks"]["records"]
    flagged = sorted({r["year"] for r in records})
    clean = {y: series[y]["world_tonnes"] - sum(r["tonnes"] for r in records if r["year"] == y) for y in flagged}
    typical = [p["world_tonnes"] for y, p in series.items() if y not in flagged]
    tonnage = {"reported": {str(y): series[y]["world_tonnes"] for y in flagged},
               "without_flagged_records": {str(y): round(v, 1) for y, v in clean.items()},
               "other_years_range": [min(typical), max(typical)]}
    for y, v in clean.items():
        need(min(typical) * 0.8 <= v <= max(typical) * 1.2, f"palladium {y}: the flagged records no longer explain the outlier")
    bgs = load(MINED).get("platinum", {})

    def bgs_share(year, code):
        return next((x["v"] for x in bgs.get(str(year), []) if x["c"] == code), None)
    bgs_all = {str(y): {"South Africa": bgs_share(y, "ZA"), "Russia": bgs_share(y, "RU")} for y in (2000, 2024)}
    return {"reserve_sum_kg": reserve_sum, "usgs_shares_2024": shares, "hhi_2024": {"platinum": hhi["pt"], "palladium": hhi["pd"]},
            "history": history, "balance_2025": balance, "palladium_tonnage_check": tonnage, "bgs_all_pgm_shares": bgs_all}


def metal_or_mass(cell, kind):
    """Metal lines are measured in grams of metal (the supplementary unit) and shown in kilograms or tonnes of
    metal; other lines in net mass."""
    if kind == "metal":
        return (cell.get("g") or 0) / 1000.0
    return float(cell.get("kg") or 0)


def evaluate_trade(origin, member):
    out = {}
    for code, label, kind in LINES:
        line = origin["lines"][code]
        imp, exp = line["flows"]["imports"], line["flows"].get("exports", {})
        years = sorted(imp)
        rec = {"label": label, "kind": kind, "years": {}}
        for y in years:
            tot = imp[y]["total"]
            parts = imp[y]["partners"]
            q = metal_or_mass(tot, kind)
            lead_code, lead = max(parts.items(), key=lambda kv: metal_or_mass(kv[1], kind))
            psum = sum(metal_or_mass(v, kind) for v in parts.values())
            need(abs(psum - q) <= max(1.0, 0.001 * q), f"{code} {y}: origins do not add to the extra-EU total")
            e = exp.get(y, {}).get("total") or {}
            rec["years"][y] = {"imports": q, "imports_eur": tot["eur"], "imports_kg": tot["kg"],
                               "lead": lead_code, "lead_share": metal_or_mass(lead, kind) / q if q else 0,
                               "exports": metal_or_mass(e, kind) if e else None, "exports_eur": e.get("eur"),
                               "origins": {p: metal_or_mass(v, kind) for p, v in parts.items()},
                               "origins_eur": {p: v["eur"] for p, v in parts.items()}}
            if e:
                rec["years"][y]["exports_partners"] = {p: metal_or_mass(v, kind) for p, v in exp[y]["partners"].items()}
        mem = member["lines"][code]["flows"]
        rec["members"] = {}
        for flow, per in mem.items():
            rec["members"][flow] = {y: {m: {"q": metal_or_mass(v["extra_eu"], kind), "eur": v["extra_eu"]["eur"],
                                             "partners": {p: metal_or_mass(c, kind) for p, c in v["partners"].items()},
                                             "partners_eur": {p: c["eur"] for p, c in v["partners"].items()}}
                                         for m, v in rows.items()} for y, rows in per.items()}
        out[code] = rec
    return out


def evaluate_russia(trade, monthly_member, monthly_eu):
    pd = trade["71102100"]["years"]
    years = [str(y) for y in range(2019, 2026)]
    origin_rows = {}
    for y in years:
        o = pd[y]["origins"]
        tot = pd[y]["imports"]
        tr = o.get("TR", 0.0)
        origin_rows[y] = {"RU": o.get("RU", 0.0), "ZA": o.get("ZA", 0.0), "US": o.get("US", 0.0), "GB": o.get("GB", 0.0),
                          "CH": o.get("CH", 0.0), "TR": tr, "total": tot}
    # two Turkish-origin records of 2024 carry about five euro cents per gram: flagged, not used for shares
    tr_month = [r for r in monthly_eu if r["origin"] == "TR" and r["month"].startswith("2024")]
    tr_big = [r for r in tr_month if int(r["grams"] or 0) >= 1_000_000]
    need(len(tr_big) == 2, "the two flagged Turkish palladium records of 2024 are no longer two")
    tr_value_per_g = sum(int(r["eur"]) for r in tr_big) / sum(int(r["grams"]) for r in tr_big)
    need(tr_value_per_g < 0.1, "the flagged Turkish records no longer carry an implausible value per gram")
    tr_big_kg = sum(int(r["grams"]) for r in tr_big) / 1000
    total_2024_clean = origin_rows["2024"]["total"] - tr_big_kg
    shares = {}
    for y in years:
        base = total_2024_clean if y == "2024" else origin_rows[y]["total"]
        shares[y] = origin_rows[y]["RU"] / base
    by_member = defaultdict(lambda: defaultdict(float))
    months = defaultdict(dict)
    for r in monthly_member:
        g = int(r["grams"] or 0)
        by_member[r["importer"]][r["month"][:4]] += g / 1000
        months[r["importer"]][r["month"]] = g / 1000
    de = months["DE"]
    de_window = [m for m in sorted(de) if "2022-04" <= m <= "2024-12"]
    de_vals = [de[m] for m in de_window]
    de_flat = sum(1 for v in de_vals if abs(v - 480) < 5)
    de_2025 = sum(v for m, v in de.items() if m >= "2025-01")
    it_2025 = by_member["IT"].get("2025", 0)
    ru_2025 = origin_rows["2025"]["RU"]
    need(de_2025 == 0, "Germany now shows Russian-origin palladium after 2024: rewrite the sentence")
    need(abs(it_2025 - ru_2025) < 1, "Italy is no longer the only importer of Russian-origin palladium in 2025")
    it_2026 = sum(v for m, v in months["IT"].items() if m >= "2026-01")
    it_2026_months = sorted(m for m in months["IT"] if m >= "2026-01")
    return {"origin_rows": origin_rows, "ru_share": shares, "tr_flagged_kg": tr_big_kg, "tr_value_per_g": tr_value_per_g,
            "total_2024_clean": total_2024_clean, "by_member": {k: dict(v) for k, v in by_member.items()},
            "de_window_months": len(de_window), "de_months_at_480": de_flat, "de_window_min": min(de_vals),
            "de_window_max": max(de_vals), "de_march_2022": de.get("2022-03", 0), "it_2026": it_2026,
            "it_2026_last": it_2026_months[-1] if it_2026_months else None, "months": {k: dict(v) for k, v in months.items()}}


def evaluate_prices(prices):
    p = [{"ym": f'{int(r["year"])}-{int(r["month"]):02d}', "pd": float(r["palladium_usd_oz"]),
          "pt": float(r["platinum_usd_oz"]), "rh": float(r["rhodium_usd_oz"])} for r in prices]
    need(len(p) >= 100, "the monthly price series is shorter than expected")
    pd_peak = max(p, key=lambda r: r["pd"])
    rh_peak = max(p, key=lambda r: r["rh"])
    pd_low = min((r for r in p if r["ym"] > pd_peak["ym"]), key=lambda r: r["pd"])
    rh_low = min((r for r in p if r["ym"] > rh_peak["ym"]), key=lambda r: r["rh"])
    mar22 = next(r for r in p if r["ym"] == "2022-03")
    last = p[-1]
    pt_2017_2024 = [r["pt"] for r in p if r["ym"] <= "2024-12"]
    pt_peak = max(p, key=lambda r: r["pt"])
    need(pd_peak["ym"] < "2022-04" and pd_low["ym"] >= "2023-01", "the palladium peak and trough moved: rewrite the episode")
    need(pt_peak["ym"] >= "2025-06", "platinum's highest month is no longer after mid-2025")
    return {"series": p, "pd_peak": pd_peak, "pd_low": pd_low, "rh_peak": rh_peak, "rh_low": rh_low, "mar22": mar22,
            "last": last, "pt_range_to_2024": [min(pt_2017_2024), max(pt_2017_2024)], "pt_peak": pt_peak,
            "pd_fall": 1 - pd_low["pd"] / pd_peak["pd"], "rh_fall": 1 - rh_low["rh"] / rh_peak["rh"]}


def jm_series(hist):
    s = defaultdict(dict)
    for r in hist:
        s[(r["metal"], r["series"])][int(r["year"])] = float(r["koz"])
    return s


def evaluate_supply_plan(units, inputs, jms):
    """Modelled: mine supply 2025-2035 from the producers' plans. Units keep their base output to the end of their
    stated life; Sibanye-Stillwater's South African output follows its guidance to 2030 and then stays flat; every
    unit or remainder without a plan is held flat. The remainder of each region is Johnson Matthey's 2025 primary
    supply minus the named units, so 2025 equals Johnson Matthey's 2025 figure."""
    years = list(range(2025, 2036))
    reg_map = {"South Africa": "primary_south_africa", "Zimbabwe": "primary_zimbabwe", "North America": "primary_north_america",
               "Russia": "primary_russia", "Others": "primary_others"}
    jm_key = {"pt": "Platinum", "pd": "Palladium"}
    g = inputs["rebuild_2026_12_13"]["sibanye_guidance_6e_koz"]
    sib_rate = (1 - g["2030"] / g["2025"]) / 5

    def run(metal, case):
        per_unit = {}
        for u in units:
            base = float(u[f"{metal}_koz"])
            end = int(u["plan_end_year"])
            if case == "mimosa_extended" and u["unit"].startswith("Mimosa"):
                end = 2050
            vals = []
            for y in years:
                if u["plan_rule"] == "guidance to 2030 then flat":
                    steps = (y - 2025) if case == "sibanye_rate_continues" else min(y - 2025, 5)
                    v = base if case == "sibanye_flat" else base * (1 - sib_rate * steps)
                elif u["plan_rule"] == "half in the end year":
                    v = base if y < end else (base / 2 if y == end else 0.0)
                else:
                    v = base if y <= end else 0.0
                    if case == "impala_decline" and u["unit"].startswith("Impala Rustenburg"):
                        v = base * (1 - sib_rate * (y - 2025))
                vals.append(v)
            per_unit[u["unit"]] = {"region": u["region"], "values": vals}
        totals = {}
        for region, key in reg_map.items():
            jm2025 = jms[(jm_key[metal], key)][2025]
            named = sum(v["values"][0] for v in per_unit.values() if v["region"] == region)
            remainder = jm2025 - named
            factor = {"russia_minus_10": 0.9, "russia_plus_10": 1.1}.get(case, 1.0) if region == "Russia" else 1.0
            reg_vals = [sum(v["values"][i] for v in per_unit.values() if v["region"] == region) + remainder
                        for i in range(len(years))]
            if region == "Russia" and case.startswith("russia"):
                # Russia starts at its 2025 supply and reaches the case's level in 2035, linearly
                reg_vals = [jm2025 * (1 + (factor - 1) * (y - 2025) / 10) for y in years]
            totals[region] = {"values": reg_vals, "named_2025": named, "remainder": remainder}
        world = [sum(totals[r]["values"][i] for r in totals) for i in range(len(years))]
        return {"units": per_unit, "regions": totals, "world": world}

    cases = ["central", "sibanye_rate_continues", "sibanye_flat", "mimosa_extended", "russia_minus_10", "russia_plus_10",
             "impala_decline"]
    res = {m: {c: run(m, c) for c in cases} for m in ("pt", "pd")}
    for m in ("pt", "pd"):
        c = res[m]["central"]
        jm_total = sum(jms[(jm_key[m], k)][2025] for k in reg_map.values())
        need(abs(c["world"][0] - jm_total) < 0.5, f"{m}: the 2025 plan total no longer equals Johnson Matthey's 2025 supply")
        for region in ("South Africa", "Zimbabwe"):
            need(c["regions"][region]["remainder"] >= 0, f"{m}: named {region} units exceed the regional total")
    return {"years": years, "results": res, "sibanye_rate": sib_rate}


def evaluate_demand(inputs, jms):
    m = inputs["rebuild_2026_12_13"]["demand_model"]
    iea = inputs["rebuild_2026_12_13"]["iea"]["ev_share_of_car_sales"]
    base_auto = {metal: jms[(metal, "demand_automotive")][2025] for metal in METALS}

    def factor(year, bev=0.70, ev2035=0.50, loading=0.0):
        ev = {2025: iea["2025"], 2035: ev2035}
        if year == 2030:
            ev[2030] = iea["2026"] + (ev2035 - iea["2026"]) * (2030 - 2026) / (2035 - 2026)
        e0 = 1 - iea["2025"] * bev
        e1 = 1 - ev[year] * bev
        lf = 1 + loading * (year - 2025) / 10
        return e1 / e0 * lf

    central = {y: factor(y) for y in (2030, 2035)}
    cases = []
    for c in m["cases"]:
        kw = {}
        if "bev_share_of_evs" in c:
            kw["bev"] = c["bev_share_of_evs"]
        if "ev_share_2035" in c:
            kw["ev2035"] = c["ev_share_2035"]
        if "loading_change_2035" in c:
            kw["loading"] = c["loading_change_2035"]
        cases.append({"name": c["name"], "f2030": factor(2030, **kw), "f2035": factor(2035, **kw)})
    f35 = [central[2035]] + [c["f2035"] for c in cases]
    need(min(f35) < central[2035] < max(f35), "the central demand case is no longer inside the range")
    change = {metal: {y: base_auto[metal] * (central[y] - 1) for y in (2030, 2035)} for metal in METALS}
    rng = {metal: [base_auto[metal] * (min(f35) - 1), base_auto[metal] * (max(f35) - 1)] for metal in METALS}
    return {"base_auto_koz": base_auto, "central": central, "cases": cases, "change_koz": change, "range_2035_koz": rng,
            "f35_min": min(f35), "f35_max": max(f35)}


def evaluate_records(cars, elv, jms, prodcom):
    c = defaultdict(dict)
    for r in cars:
        c[int(r["year"])][r["powertrain"]] = int(r["cars"])
    car_rows = {}
    for y in range(2021, 2026):
        tot = c[y]["TOTAL"]
        car_rows[y] = {"total": tot, "bev": c[y].get("ELC", 0), "bev_share": c[y].get("ELC", 0) / tot,
                       "petrol_ex_hyb": c[y].get("PET_X_HYB"), "diesel_ex_hyb": c[y].get("DIE_X_HYB"),
                       "hev_petrol": c[y].get("ELC_PET_HYB"), "phev_petrol": c[y].get("ELC_PET_PI")}
    need(car_rows[2025]["bev_share"] > car_rows[2021]["bev_share"], "battery-electric share of EU new cars no longer rose")
    v = defaultdict(dict)
    for r in elv:
        if r["vehicles"]:
            v["vehicles"][(r["area"], int(r["year"]))] = int(r["vehicles"])
        if r["catalysts_recycled_t"]:
            v["cat"][(r["area"], int(r["year"]))] = int(r["catalysts_recycled_t"])
    yrs = list(range(2019, 2025))
    panel = sorted(a for a in EU | {"EL"} if a != "GR" and all((a, y) in v["cat"] for y in yrs))
    cat_panel = {y: sum(v["cat"][(a, y)] for a in panel) for y in yrs}
    elv_eu = {y: v["vehicles"].get(("EU27_2020", y)) for y in range(2015, 2025)}
    need(elv_eu[2023] < elv_eu[2019], "EU end-of-life vehicles no longer fell from 2019 to 2023")
    rec = {metal: {y: jms[(metal, "recycled_automotive")][y] for y in range(2015, 2027)} for metal in METALS}
    eu_auto = {metal: {y: jms[(metal, "demand_automotive_europe_gross")][y] for y in range(2015, 2026)}
               for metal in ("Platinum", "Palladium")}
    pc = prodcom["products"]
    return {"cars": car_rows, "cat_panel": cat_panel, "cat_panel_members": panel,
            "cat_by_member": {a: {y: v["cat"].get((a, y)) for y in yrs} for a in ("DE", "FR", "ES")},
            "elv_eu": elv_eu, "jm_auto_recycling": rec, "jm_europe_auto_gross": eu_auto,
            "prodcom": {k: pc[k]["years"] for k in pc}}


def evaluate(inputs, data):
    res = evaluate_core(inputs)
    jms = jm_series(data["jm_history"])
    for metal in METALS:
        b = inputs["jm_2025"]["metals"][metal]
        need(jms[(metal, "demand_automotive")][2025] == b["demand"]["Automotive"],
             f"{metal}: the Johnson Matthey history and the May 2026 tables disagree on 2025 automotive demand")
        need(jms[(metal, "movement_in_stocks")][2025] == b["movement_in_stocks"], f"{metal}: stock movement differs between files")
    res["trade"] = evaluate_trade(data["origin"], data["member"])
    res["russia"] = evaluate_russia(res["trade"], data["pd_russia"], data["pd_monthly"])
    res["prices"] = evaluate_prices(data["prices"])
    res["supply_plan"] = evaluate_supply_plan(data["units"], inputs, jms)
    res["demand_model"] = evaluate_demand(inputs, jms)
    res["records"] = evaluate_records(data["cars"], data["elv"], jms, data["prodcom"])
    res["jm"] = {f"{k[0]}|{k[1]}": v for k, v in jms.items()}
    return res


# ----------------------------------------------------------------------------------------------- charts
def bar_chart(title_id, title, groups, series, colours, unit, width=640):
    """Grouped horizontal-free vertical bars with values at bar ends; groups = labels on the x axis."""
    left, top, bottom = 44, 26, 34
    h = 220
    n = len(groups)
    gw = (width - left - 10) / n
    bw = min(22, (gw - 8) / len(series))
    vmax = max(max(s["values"]) for s in series) or 1
    parts = [f'<svg viewBox="0 0 {width} {h + top + bottom}" role="img" aria-labelledby="{title_id}">',
             f'<title id="{title_id}">{escape(title)}</title>']
    for i, gname in enumerate(groups):
        x0 = left + i * gw + (gw - bw * len(series)) / 2
        for j, s in enumerate(series):
            v = s["values"][i]
            bh = h * v / vmax
            x = x0 + j * bw
            y = top + h - bh
            label = f'{s["name"]}, {gname}: {v:,.1f} {unit}'
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw - 2:.1f}" height="{bh:.1f}" fill="{colours[j]}"><title>{escape(label)}</title></rect>')
            parts.append(f'<text x="{x + (bw - 2) / 2:.1f}" y="{y - 3:.1f}" font-size="9" text-anchor="middle" fill="{HOUSE["text"]}">{v:,.1f}</text>')
        parts.append(f'<text x="{left + i * gw + gw / 2:.1f}" y="{top + h + 16}" font-size="11" text-anchor="middle" fill="{HOUSE["text"]}">{escape(gname)}</text>')
    parts.append(f'<line x1="{left}" y1="{top + h}" x2="{width - 6}" y2="{top + h}" stroke="{HOUSE["grey"]}"/>')
    lx = left
    for j, s in enumerate(series):
        parts.append(f'<rect x="{lx}" y="6" width="10" height="10" fill="{colours[j]}"/><text x="{lx + 14}" y="15" font-size="11" fill="{HOUSE["text"]}">{escape(s["name"])}</text>')
        lx += 14 + 8 * len(s["name"]) + 16
    parts.append("</svg>")
    return "\n".join(parts)


def line_chart(title_id, title, labels, series, colours, unit, marks, width=680):
    left, top, bottom, right = 52, 24, 30, 12
    h = 230
    n = len(labels)
    vmax = max(max(s["values"]) for s in series) * 1.08
    def X(i):
        return left + (width - left - right) * i / (n - 1)
    def Y(v):
        return top + h - h * v / vmax
    parts = [f'<svg viewBox="0 0 {width} {h + top + bottom}" role="img" aria-labelledby="{title_id}">',
             f'<title id="{title_id}">{escape(title)}</title>']
    for k in range(0, int(vmax) + 1, 500):
        parts.append(f'<line x1="{left}" y1="{Y(k):.1f}" x2="{width - right}" y2="{Y(k):.1f}" stroke="#e3e7e8"/>'
                     f'<text x="{left - 4}" y="{Y(k) + 3:.1f}" font-size="9" text-anchor="end" fill="{HOUSE["text"]}">{k:,}</text>')
    for i, lab in enumerate(labels):
        if lab.endswith("-01"):
            parts.append(f'<text x="{X(i):.1f}" y="{top + h + 14}" font-size="9" text-anchor="middle" fill="{HOUSE["text"]}">{lab[:4]}</text>')
    for j, s in enumerate(series):
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(s["values"]))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{colours[j]}" stroke-width="1.8"><title>{escape(s["name"])}, {unit}, monthly average</title></polyline>')
        for i, v in enumerate(s["values"]):
            parts.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="1.6" fill="{colours[j]}"><title>{escape(s["name"])}, {labels[i]}: {v:,.0f} {unit}</title></circle>')
    for (j, i, text) in marks:
        v = series[j]["values"][i]
        parts.append(f'<text x="{X(i):.1f}" y="{Y(v) - 6:.1f}" font-size="10" text-anchor="middle" fill="{HOUSE["text"]}">{escape(text)}</text>')
    lx = left + 6
    for j, s in enumerate(series):
        parts.append(f'<rect x="{lx}" y="6" width="10" height="10" fill="{colours[j]}"/><text x="{lx + 14}" y="15" font-size="11" fill="{HOUSE["text"]}">{escape(s["name"])}</text>')
        lx += 14 + 7 * len(s["name"]) + 18
    parts.append("</svg>")
    return "\n".join(parts)


# ----------------------------------------------------------------------------------------------- rendering
def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>'


def name_of(code, names):
    if code in NAMES:
        return NAMES[code]
    n = names.get(code, code)
    n = re.sub(r"\s*\((incl\.|Russia\)|excl\.).*$", "", n)
    return {"Russian Federation": "Russia", "Türkiye": "Türkiye"}.get(n, n)


def quote_or_table(text):
    """A transcribed table cell is labelled as such; anything else is an exact quotation."""
    if text.startswith("table: "):
        return "Table: " + escape(text[7:])
    return "“" + escape(text) + "”"


def lower(x, places=1):
    """A change as words: '4.6% lower' or '2.0% higher'."""
    return f"{abs(100 * x):.{places}f}% " + ("lower" if x < 0 else "higher")


def render(inputs, res, data):
    src = inputs["sources"]
    reb = inputs["rebuild_2026_12_13"]
    usgs = inputs["usgs_mcs2026"]
    world = usgs["world"]
    sh = res["usgs_shares_2024"]
    bal = res["balance_2025"]
    tr = res["trade"]
    ru = res["russia"]
    pr = res["prices"]
    sp = res["supply_plan"]
    dm = res["demand_model"]
    rc = res["records"]
    pnames = data["origin"]["partner_names"]
    pnames.update(data["member"]["partner_names"])
    v = {}

    # --- kept: USGS mine table, history, balance, trade appendix
    usgs_rows = []
    for name, c in usgs["countries"].items():
        s = sh[name]
        usgs_rows.append(row(name, [t(c["pt_2024"], places=1), pct(s["pt_2024"], 1), t(c["pt_2025"], places=1),
                                    t(c["pd_2024"], places=1), pct(s["pd_2024"], 1), t(c["pd_2025"], places=1),
                                    t(c["reserves"]) if c["reserves"] else "not available",
                                    pct(s["reserves"], 1) if s["reserves"] else ""]))
    usgs_rows.append(row("World", [t(world["pt_2024"]), "", t(world["pt_2025"]), t(world["pd_2024"]), "", t(world["pd_2025"]),
                                   "more than " + t(world["reserves_at_least"]), ""]))
    hist = res["history"]
    history_rows = [row(h["year"], [pct(h["pt_sa"], 1), pct(h["pt_ru"], 1), pct(h["pd_ru"], 1), pct(h["pd_sa"], 1)])
                    .removesuffix("</tr>") + f'<td>{escape(src[h["source"]]["vintage"])}</td></tr>' for h in hist]

    def koz_row(label, getter):
        return row(label, [koz_t(getter(m)) for m in METALS])
    balance_rows = [
        koz_row("Primary supply (producer sales)", lambda m: bal[m]["primary"]),
        row("of which South Africa", [pct(bal[m]["primary_share"]["South Africa"], 1) for m in METALS]),
        row("of which Russia", [pct(bal[m]["primary_share"]["Russia"], 1) for m in METALS]),
        row("of which Zimbabwe", [pct(bal[m]["primary_share"]["Zimbabwe"], 1) for m in METALS]),
        row("of which North America", [pct(bal[m]["primary_share"]["North America"], 1) for m in METALS]),
        koz_row("Recycled supply (open market)", lambda m: bal[m]["secondary"]),
        row("Recycled share of supply", [pct(bal[m]["secondary_share_of_supply"], 1) for m in METALS]),
        koz_row("Demand", lambda m: bal[m]["demand"]),
        row("Automotive share of demand", [pct(bal[m]["automotive_share_of_demand"], 1) for m in METALS]),
        koz_row("Movement in stocks (negative = deficit)", lambda m: bal[m]["movement_in_stocks"]),
    ]
    trade = load(TRADE)
    year = trade["years"][-1]
    trade_rows = []
    for code, info in trade["codes"].items():
        item = trade["years_data"][str(year)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e9:,.1f} billion', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")
    tc = res["palladium_tonnage_check"]
    bgs = res["bgs_all_pgm_shares"]
    old = inputs["usgs_mcs2025_estimates_for_2024"]["world"]
    v.update({
        "title": escape(TITLE), "deck": escape(DECK), "date": DATE, "date_text": DATE_TEXT,
        "usgs_rows": "\n".join(usgs_rows), "history_rows": "\n".join(history_rows), "balance_rows": "\n".join(balance_rows),
        "reserve_sum": t(res["reserve_sum_kg"]),
        "hhi_pt": "{:,} to {:,}".format(*res["hhi_2024"]["platinum"]), "hhi_pd": "{:,} to {:,}".format(*res["hhi_2024"]["palladium"]),
        "rev_pd_old": t(old["pd"]), "rev_pd_new": t(world["pd_2024"]), "rev_pt_old": t(old["pt"]), "rev_pt_new": t(world["pt_2024"]),
        "usgs_pt_sa": pct(sh["South Africa"]["pt_2024"]), "usgs_pt_ru": pct(sh["Russia"]["pt_2024"]),
        "usgs_pd_ru": pct(sh["Russia"]["pd_2024"]), "usgs_pd_sa": pct(sh["South Africa"]["pd_2024"]),
        "pt_sa_min": pct(min(h["pt_sa"] for h in hist)), "pt_sa_max": pct(max(h["pt_sa"] for h in hist)),
        "pd_ru_first": pct(hist[0]["pd_ru"]), "pd_ru_last": pct(hist[-1]["pd_ru"]),
        "pd_sa_first": pct(hist[0]["pd_sa"]), "pd_sa_last": pct(hist[-1]["pd_sa"]),
        "pt_two": pct(hist[-1]["pt_sa"] + hist[-1]["pt_ru"]), "pd_two": pct(hist[-1]["pd_sa"] + hist[-1]["pd_ru"]),
        "history_sources": " ".join(link(src, h["source"], "USGS " + src[h["source"]]["vintage"].split()[-1]) + "." for h in hist),
        "bgs_summary": (f'South Africa {bgs["2000"]["South Africa"]}% and Russia {bgs["2000"]["Russia"]}% in 2000, '
                        f'and {bgs["2024"]["South Africa"]}% and {bgs["2024"]["Russia"]}% in 2024'),
        "pt_sa_share": pct(bal["Platinum"]["primary_share"]["South Africa"]), "rh_sa_share": pct(bal["Rhodium"]["primary_share"]["South Africa"]),
        "pd_sa_share": pct(bal["Palladium"]["primary_share"]["South Africa"]), "pd_ru_share": pct(bal["Palladium"]["primary_share"]["Russia"]),
        "pt_auto_share": pct(bal["Platinum"]["automotive_share_of_demand"]), "pd_auto_share": pct(bal["Palladium"]["automotive_share_of_demand"]),
        "rh_auto_share": pct(bal["Rhodium"]["automotive_share_of_demand"]),
        "pt_sec_share": pct(bal["Platinum"]["secondary_share_of_supply"]), "pd_sec_share": pct(bal["Palladium"]["secondary_share_of_supply"]),
        "rh_sec_share": pct(bal["Rhodium"]["secondary_share_of_supply"]),
        "pt_sec_auto": pct(bal["Platinum"]["automotive_share_of_secondary"]), "pd_sec_auto": pct(bal["Palladium"]["automotive_share_of_secondary"]),
        "pt_deficit_t": koz_t(-bal["Platinum"]["movement_in_stocks"]), "pd_deficit_t": koz_t(-bal["Palladium"]["movement_in_stocks"]),
        "rh_deficit_t": koz_t(-bal["Rhodium"]["movement_in_stocks"]),
        "trade_year": year, "trade_rows": "\n".join(trade_rows),
        "anomaly_2002": f'{tc["reported"]["2002"]:,.0f}', "anomaly_2009": f'{tc["reported"]["2009"]:,.0f}',
        "typical_low": f'{tc["other_years_range"][0]:,.0f}', "typical_high": f'{tc["other_years_range"][1]:,.0f}',
        "clean_2002": f'{tc["without_flagged_records"]["2002"]:,.0f}', "clean_2009": f'{tc["without_flagged_records"]["2009"]:,.0f}',
    })

    # --- links
    for key, label in {"jm": ("jm2026", "Johnson Matthey, PGM Market Report, May 2026"),
                       "mcs2026": ("mcs2026", "USGS, 2026 edition"), "mcs2025": ("mcs2025", "USGS, 2025 edition"),
                       "bgs": ("bgs", "British Geological Survey, World Mineral Statistics"),
                       "ipa_recycling": ("ipa_recycling", "International Platinum Group Metals Association"),
                       "wco_ch71": ("wco_ch71", "WCO, HS 2017, Chapter 71"), "wco_2022": ("wco_2022", "WCO, HS 2022 correlation table"),
                       "baci": ("baci", "CEPII BACI V202601"), "comext": ("comext", "Eurostat Comext"),
                       "elv": ("eurostat_elv", "Eurostat, end-of-life vehicles"), "cars": ("eurostat_cars", "Eurostat, new passenger cars by type of motor energy"),
                       "prodcom": ("prodcom", "Eurostat PRODCOM"), "usgs_mis": ("usgs_mis", "USGS Mineral Industry Surveys"),
                       "jm_history": ("jm_history", "Johnson Matthey, supply and demand history, May 2026"),
                       "jm2024": ("jm2024", "Johnson Matthey, May 2024"), "jm2025": ("jm2025", "Johnson Matthey, May 2025"),
                       "jm2026pdf": ("jm2026pdf", "Johnson Matthey, May 2026"), "jm_ar2026": ("jm_ar2026", "Johnson Matthey, Annual Report 2026"),
                       "valterra_iar": ("valterra_iar2025", "Valterra Platinum, Integrated Report 2025"),
                       "valterra_q4": ("valterra_q4", "Valterra Platinum, fourth-quarter production report 2025"),
                       "amplats_fy24": ("amplats_fy24", "Anglo American Platinum, Annual Results 2024"),
                       "implats_ir": ("implats_ir2025", "Implats, Integrated Report 2025"),
                       "implats_mrmr": ("implats_mrmr2026", "Implats, Mineral Resource and Mineral Reserve Statement 2026"),
                       "sibanye_rr": ("sibanye_rr2025", "Sibanye-Stillwater, Mineral Resources and Mineral Reserves 2025"),
                       "sibanye_ir": ("sibanye_ir2025", "Sibanye-Stillwater, Integrated Report 2025"),
                       "northam_air": ("northam_air2026", "Northam, Integrated Report 2026"),
                       "northam_11": ("northam_11yr", "Northam, eleven-year performance workbook"),
                       "umicore": ("umicore_fy2025", "Umicore, Full Year Results 2025"),
                       "wpic": ("wpic2026", "World Platinum Investment Council, June 2026"),
                       "lppm_lists": ("lppm_lists", "LPPM Good Delivery lists"), "lppm_2022": ("lppm_2022", "LPPM notice of 8 April 2022"),
                       "reuters": ("reuters_2022", "Reuters, 8 March 2022"), "uk_2022": ("uk_2022", "UK Government, 8 May 2022"),
                       "uk_list": ("uk_list", "UK product lists"), "us_init": ("us_init", "US Department of Commerce, initiation notice"),
                       "us_prelim_ad": ("us_prelim_ad", "preliminary dumping determination"),
                       "us_prelim_cvd": ("us_prelim_cvd", "preliminary subsidy determination"),
                       "us_final_ad": ("us_final_ad", "final dumping determination"), "iea": ("iea_gevo2026", "IEA, Global EV Outlook 2026"),
                       "valterra_ormr": ("valterra_ormr", "Valterra Platinum, Ore Reserves and Mineral Resources 2025")}.items():
        v[key] = link(src, *label) + "."

    # --- Europe's trade, 2025 and 2022
    def q_text(x, kind):
        return f"{x / 1000:,.1f}" if kind == "metal" else f"{x / 1000:,.0f}"
    eu_rows = []
    for code, label, kind in LINES:
        r = tr[code]["years"]
        y5, y2 = r["2025"], r.get("2022")
        net = y5["imports"] - (y5["exports"] or 0)
        eu_rows.append(row(f"{label} ({code[:4]} {code[4:6]} {code[6:]})", [
            q_text(y2["imports"], kind) if y2 else "", q_text(y5["imports"], kind), f'{y5["imports_eur"] / 1e6:,.0f}',
            f'{escape(name_of(y5["lead"], pnames))} {pct(y5["lead_share"])}', q_text(y5["exports"] or 0, kind),
            ("+" if net >= 0 else "−") + q_text(abs(net), kind)]))
    v["eu_trade_rows"] = "\n".join(eu_rows)

    # members table: who imports from outside the EU, 2025
    mem_rows = []
    for code, label, kind in LINES:
        rows_ = tr[code]["members"]["imports"]["2025"]
        tot = tr[code]["years"]["2025"]["imports"]
        top3 = [(m, mv) for m, mv in list(rows_.items())[:3] if mv["q"] >= 0.005 * tot]
        cells = []
        for m, mv in top3:
            lead = max(mv["partners"].items(), key=lambda kv: kv[1]) if mv["partners"] else (None, 0)
            cells.append(f'{escape(name_of(m, pnames))} {q_text(mv["q"], kind)} ({pct(mv["q"] / tot)}; '
                         f'{escape(name_of(lead[0], pnames)) if lead[0] else "no named origin"} {q_text(lead[1], kind)})')
        while len(cells) < 3:
            cells.append("")
        mem_rows.append(row(label, cells, numeric=False))
    v["member_rows"] = "\n".join(mem_rows)

    pt5, pd5, rh5 = (tr[c]["years"]["2025"] for c in ("71101100", "71102100", "71103100"))
    v.update({
        "pt_imp_2025": f'{pt5["imports"] / 1000:,.1f}', "pt_exp_2025": f'{pt5["exports"] / 1000:,.1f}',
        "pd_imp_2025": f'{pd5["imports"] / 1000:,.1f}', "pd_exp_2025": f'{pd5["exports"] / 1000:,.1f}',
        "rh_imp_2025": f'{rh5["imports"] / 1000:,.1f}', "rh_exp_2025": f'{rh5["exports"] / 1000:,.1f}',
    })
    need(pt5["exports"] > pt5["imports"] and rh5["exports"] > rh5["imports"] and pd5["imports"] > pd5["exports"],
         "the net-exporter sentence for platinum and rhodium (and net importer for palladium) no longer holds in 2025")
    pcd = rc["prodcom"]
    v.update({
        "pc_pd_2024": f'{pcd["palladium"]["2024"]["eu27"]["quantity"] / 1000:,.1f}',
        "pc_pt_2024": f'{pcd["platinum"]["2024"]["eu27"]["quantity"] / 1000:,.1f}',
        "pc_rh_2024": f'{pcd["rhodium"]["2024"]["eu27"]["quantity"] / 1000:,.1f}',
        "pc_conv_2024": f'{pcd["converters"]["2024"]["eu27"]["quantity"] / 1e6:,.1f}',
        "pc_conv_de_2024": f'{next(m["quantity"] for m in pcd["converters"]["2024"]["members_published"] if m["country"] == "DE") / 1e6:,.1f}',
        "pc_conv_2025": f'{pcd["converters"]["2025"]["eu27"]["quantity"] / 1e6:,.1f}',
        "pc_pd_it_2024": f'{next(m["quantity"] for m in pcd["palladium"]["2024"]["members_published"] if m["country"] == "IT") / 1000:,.1f}',
        "pc_pd_de_2024": f'{next(m["quantity"] for m in pcd["palladium"]["2024"]["members_published"] if m["country"] == "DE") / 1000:,.1f}',
    })
    need(pcd["palladium"]["2024"]["eu27"]["quantity_flag"] == ":E", "PRODCOM palladium 2024 is no longer flagged as an estimate")

    # converters, scrap, supported catalysts
    cv5, cv4 = tr["84213200"]["years"]["2025"], tr["84213200"]["years"]["2024"]
    de_cv = tr["84213200"]["members"]["imports"]
    v.update({
        "cv_imp_2025": f'{cv5["imports"] / 1000:,.0f}', "cv_za_share_2025": pct(cv5["origins"]["ZA"] / cv5["imports"], 1),
        "cv_za_share_2022": pct(tr["84213200"]["years"]["2022"]["origins"]["ZA"] / tr["84213200"]["years"]["2022"]["imports"], 1),
        "cv_exp_2025": f'{cv5["exports"] / 1000:,.0f}', "cv_net_exp_2025": f'{(cv5["exports"] - cv5["imports"]) / 1000:,.0f}',
        "cv_de_2024": f'{de_cv["2024"]["DE"]["q"] / 1000:,.0f}', "cv_de_za_2024": f'{de_cv["2024"]["DE"]["partners"]["ZA"] / 1000:,.0f}',
        "cv_de_2025": f'{de_cv["2025"]["DE"]["q"] / 1000:,.0f}', "cv_de_za_2025": f'{de_cv["2025"]["DE"]["partners"]["ZA"] / 1000:,.0f}',
        "cv_imp_2024": f'{cv4["imports"] / 1000:,.0f}', "cv_eur_kg_imp": f'{cv5["imports_eur"] / cv5["imports"]:,.0f}',
        "cv_mk_2025": f'{cv5["origins"]["MK"] / 1000:,.0f}',
    })
    cvx = sorted(cv5["exports_partners"].items(), key=lambda kv: -kv[1])[:4]
    v["cv_exp_dest"] = ", ".join(f"{escape(name_of(p, pnames))} {q / 1000:,.0f} t" for p, q in cvx)
    sc5 = tr["71129200"]["years"]["2025"]
    scm = tr["71129200"]["members"]["imports"]["2025"]
    se_eur_kg = scm["SE"]["partners_eur"]["US"] / scm["SE"]["partners"]["US"]
    be_eur_kg = scm["BE"]["eur"] / scm["BE"]["q"]
    need(se_eur_kg < 5 < be_eur_kg, "the unit-value contrast between Swedish and Belgian scrap imports no longer holds")
    v.update({
        "sc_imp_2025": f'{sc5["imports"] / 1000:,.0f}', "sc_exp_2025": f'{sc5["exports"] / 1000:,.0f}',
        "sc_be_2025": f'{scm["BE"]["q"] / 1000:,.0f}', "sc_be_za_2025": f'{scm["BE"]["partners"]["ZA"] / 1000:,.0f}',
        "sc_se_2025": f'{scm["SE"]["q"] / 1000:,.0f}', "sc_se_us_2025": f'{scm["SE"]["partners"]["US"] / 1000:,.0f}',
        "sc_se_eur_kg": f"{se_eur_kg:,.1f}", "sc_be_eur_kg": f"{be_eur_kg:,.0f}",
        "sc_de_2025": f'{scm["DE"]["q"] / 1000:,.1f}', "sc_de_eur_kg": f'{scm["DE"]["eur"] / scm["DE"]["q"]:,.0f}',
        "sc_za_share": pct(sc5["origins"]["ZA"] / sc5["imports"]), "sc_us_share": pct(sc5["origins"]["US"] / sc5["imports"]),
    })
    sk5 = tr["38151200"]["years"]["2025"]
    v.update({"sk_imp_2025": f'{sk5["imports"] / 1000:,.0f}', "sk_mk_share": pct(sk5["origins"]["MK"] / sk5["imports"]),
              "sk_eur_kg": f'{sk5["origins_eur"]["MK"] / sk5["origins"]["MK"]:,.0f}',
              "sk_de_mk_2025": f'{tr["38151200"]["members"]["imports"]["2025"]["DE"]["partners"]["MK"] / 1000:,.0f}'})

    # data issues in the metal lines: platinum kg against grams
    pt_issue = [y for y, r in tr["71101100"]["years"].items()
                if abs(r["imports_kg"] - r["imports"]) > 0.05 * r["imports"]]
    v["pt_kg_issue_years"] = ", ".join(pt_issue)
    need(pt_issue == ["2018", "2019", "2020"], "the years where platinum net mass and grams disagree have changed")

    # --- Russian palladium
    orows = ru["origin_rows"]
    pd_rows = []
    for code, nm in (("RU", "Russia"), ("ZA", "South Africa"), ("US", "United States"), ("GB", "United Kingdom"), ("CH", "Switzerland")):
        pd_rows.append(row(nm, [f'{orows[y][code] / 1000:,.1f}' for y in orows]))
    other = {y: orows[y]["total"] - sum(orows[y][c] for c in ("RU", "ZA", "US", "GB", "CH", "TR")) for y in orows}
    pd_rows.append(row("Other origins", [f"{other[y] / 1000:,.1f}" for y in orows]))
    pd_rows.append(row("Türkiye (two 2024 records flagged)", [f'{orows[y]["TR"] / 1000:,.1f}' for y in orows]))
    pd_rows.append(row("Total from outside the EU", [f'{orows[y]["total"] / 1000:,.1f}' for y in orows]))
    pd_rows.append(row("Russia's share (2024 without the flagged records)", [pct(ru["ru_share"][y], 1) for y in orows]))
    v["pd_origin_rows"] = "\n".join(pd_rows)
    v["pd_origin_head"] = "".join(f'<th scope="col" class="n">{y}</th>' for y in orows)
    bym = ru["by_member"]
    v.update({
        "ru_2019": f'{orows["2019"]["RU"] / 1000:,.1f}', "ru_2021": f'{orows["2021"]["RU"] / 1000:,.1f}',
        "ru_2025": f'{orows["2025"]["RU"] / 1000:,.1f}', "ru_share_2019": pct(ru["ru_share"]["2019"]),
        "ru_share_2021": pct(ru["ru_share"]["2021"]), "ru_share_2025": pct(ru["ru_share"]["2025"], 1),
        "za_2019": f'{orows["2019"]["ZA"] / 1000:,.1f}', "za_2025": f'{orows["2025"]["ZA"] / 1000:,.1f}',
        "tr_flag_t": f'{ru["tr_flagged_kg"] / 1000:,.1f}', "tr_cents": f'{100 * ru["tr_value_per_g"]:,.0f}',
        "de_ru_2019": f'{bym["DE"]["2019"] / 1000:,.1f}', "de_ru_2021": f'{bym["DE"]["2021"] / 1000:,.1f}',
        "de_ru_2024": f'{bym["DE"]["2024"] / 1000:,.1f}', "it_ru_2019": f'{bym["IT"]["2019"] / 1000:,.1f}',
        "it_ru_2025": f'{bym["IT"]["2025"] / 1000:,.1f}', "de_mar22": f'{ru["de_march_2022"]:,.0f}',
        "de_window_months": ru["de_window_months"], "de_months_480": ru["de_months_at_480"],
        "de_window_max": f'{ru["de_window_max"]:,.0f}', "it_2026": f'{ru["it_2026"] / 1000:,.1f}',
    })
    need(ru["de_months_at_480"] >= 25, "Germany's flat monthly Russian palladium imports no longer hold for most of 2022-2024")
    yrs = [str(y) for y in range(2019, 2026)]
    v["chart_russia"] = bar_chart("chart-ru", "Imports of Russian-origin palladium by Germany and Italy, tonnes of metal, 2019 to 2025",
                                  yrs, [{"name": "Germany", "values": [bym["DE"].get(y, 0) / 1000 for y in yrs]},
                                        {"name": "Italy", "values": [bym["IT"].get(y, 0) / 1000 for y in yrs]}],
                                  [HOUSE["navy"], HOUSE["teal"]], "t")

    # prices
    ps = pr["series"]
    marks = [(0, ps.index(pr["pd_peak"]), f'{pr["pd_peak"]["pd"]:,.0f}'), (0, ps.index(pr["pd_low"]), f'{pr["pd_low"]["pd"]:,.0f}'),
             (1, ps.index(pr["pt_peak"]), f'{pr["pt_peak"]["pt"]:,.0f}')]
    v["chart_prices"] = line_chart("chart-px", "Monthly average prices of palladium and platinum, US dollars per troy ounce, July 2017 to April 2026",
                                   [r["ym"] for r in ps], [{"name": "Palladium", "values": [r["pd"] for r in ps]},
                                                           {"name": "Platinum", "values": [r["pt"] for r in ps]}],
                                   [HOUSE["teal"], HOUSE["navy"]], "USD/oz", marks)

    def month_text(ym):
        y, m = ym.split("-")
        return ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December"][int(m) - 1] + " " + y
    v.update({
        "pd_peak": f'{pr["pd_peak"]["pd"]:,.0f}', "pd_peak_month": month_text(pr["pd_peak"]["ym"]),
        "pd_low": f'{pr["pd_low"]["pd"]:,.0f}', "pd_low_month": month_text(pr["pd_low"]["ym"]),
        "pd_fall": pct(pr["pd_fall"]), "rh_peak": f'{pr["rh_peak"]["rh"]:,.0f}', "rh_peak_month": month_text(pr["rh_peak"]["ym"]),
        "rh_low": f'{pr["rh_low"]["rh"]:,.0f}', "rh_low_month": month_text(pr["rh_low"]["ym"]), "rh_fall": pct(pr["rh_fall"]),
        "pd_mar22": f'{pr["mar22"]["pd"]:,.0f}', "pt_low_to_2024": f'{pr["pt_range_to_2024"][0]:,.0f}',
        "pt_high_to_2024": f'{pr["pt_range_to_2024"][1]:,.0f}', "pt_peak": f'{pr["pt_peak"]["pt"]:,.0f}',
        "pt_peak_month": month_text(pr["pt_peak"]["ym"]), "px_last_month": month_text(pr["last"]["ym"]),
        "pd_last": f'{pr["last"]["pd"]:,.0f}', "pt_last": f'{pr["last"]["pt"]:,.0f}', "rh_last": f'{pr["last"]["rh"]:,.0f}',
    })

    # episode chronology
    ep_rows = []
    for e in reb["episode"]:
        d = e["date"]
        dtext = d if len(d) == 7 else d
        ep_rows.append(f'<tr><th scope="row">{escape(dtext)}</th><td>{escape(e["actor"])}</td><td>{escape(e["event"])}</td>'
                       f'<td>“{escape(e["text"])}” {link(src, e["source"], src[e["source"]]["vintage"])}</td><td>{escape(e["class"])}</td></tr>')
    v["episode_rows"] = "\n".join(ep_rows)
    q = {x["text"][:40]: x for x in reb["jm_quotes"]}

    def jmq(start):
        x = next(val for k, val in q.items() if val["text"].startswith(start))
        return f'“{escape(x["text"])}” ({link(src, x["key"], src[x["key"]]["title"].split(",")[0] + ", " + src[x["key"]]["vintage"])}, {escape(x["page"])})'
    v.update({"q_restructuring": jmq("All the major South African"), "q_scrap_weak": jmq("Automotive scrap intakes"),
              "q_substitution": jmq("another modest increase"), "q_phev": jmq("At present, average loadings"),
              "q_stillwater": jmq("However, weak metal prices"), "q_good_delivery": jmq("Since Russian PGM"),
              "q_importers": jmq("Nevertheless, several countries"), "q_us_duties": jmq("Anti-dumping duties"),
              "q_recovery": jmq("Overall, we estimate"), "q_ice": jmq("Compared to 2022 estimates")})

    # substitution in the record (company estimates)
    J = res["jm"]
    v.update({
        "pt_auto_2020": koz_t(J["Platinum|demand_automotive"][2020]), "pt_auto_2024": koz_t(J["Platinum|demand_automotive"][2024]),
        "pd_auto_2019": koz_t(J["Palladium|demand_automotive"][2019]), "pd_auto_2025": koz_t(J["Palladium|demand_automotive"][2025]),
        "ru_pt_2021": koz_t(J["Platinum|primary_russia"][2021]), "ru_pt_2022": koz_t(J["Platinum|primary_russia"][2022]),
        "ru_pt_2023": koz_t(J["Platinum|primary_russia"][2023]),
        "ru_pd_2021": koz_t(J["Palladium|primary_russia"][2021]), "ru_pd_2022": koz_t(J["Palladium|primary_russia"][2022]),
        "ru_pd_2023": koz_t(J["Palladium|primary_russia"][2023]),
    })
    need(J["Platinum|demand_automotive"][2024] > J["Platinum|demand_automotive"][2020] and
         J["Palladium|demand_automotive"][2025] < J["Palladium|demand_automotive"][2019],
         "the record of rising platinum and falling palladium automotive use no longer holds")

    # --- refiners register
    reg = data["refiners"]
    reg_rows = []
    for r in reg:
        fig = "" if not r["value"] else f'{float(r["value"]):,.{1 if "." in r["value"] else 0}f} {escape(r["unit"])}' + (f' ({escape(r["year"])})' if r["year"] else "")
        reg_rows.append(f'<tr><th scope="row">{escape(r["operator"])}</th><td>{escape(r["plant"])}; {escape(r["country"])}</td>'
                        f'<td>{escape(r["stage"])}</td><td>{escape(r["status"])}</td><td>{escape(r["measure"])}{": " + fig if fig else ""}</td>'
                        f'<td>{quote_or_table(r["statement"])}</td><td>{escape(r["class"])}; {escape(r["source"])}, {escape(r["page"])}</td></tr>')
    v["refiner_rows"] = "\n".join(reg_rows)
    lp = reb["lppm_lists"]
    eu_countries = {"Germany", "Italy", "Belgium", "France", "Netherlands", "Spain", "Austria", "Poland"}
    by_c = defaultdict(list)
    for name, country in lp["palladium_good_delivery"]:
        by_c[country].append(name)
    v["lppm_pd_total"] = len(lp["palladium_good_delivery"])
    by_c = dict(by_c)
    v["lppm_pd_countries"] = ", ".join(f"{c} {len(n)}" for c, n in sorted(by_c.items(), key=lambda kv: (-len(kv[1]), kv[0])))
    v["lppm_pd_eu"] = sum(len(by_c.get(c, [])) for c in eu_countries)
    v["lppm_pd_eu_names"] = "; ".join(f'{c}, {", ".join(sorted(by_c[c]))}' for c in sorted(eu_countries) if c in by_c)
    all_lists = lp["palladium_good_delivery"] + lp["platinum_good_delivery"] + lp["rhodium_sponge"]
    need(not any(c == "Russia" for n, c in all_lists), "a Russian refiner is back on an LPPM list")
    rh_eu = sorted(n for n, c in lp["rhodium_sponge"] if c in eu_countries)
    v["lppm_rh_eu"] = "; ".join(rh_eu)
    v["lppm_rh_eu_n"] = len(rh_eu)
    need(not any("Umicore" in n for n, c in lp["palladium_good_delivery"] + lp["platinum_good_delivery"]),
         "Umicore is now on the platinum or palladium list")
    vt = {r["measure"]: r for r in reg if r["operator"] == "Valterra Platinum"}
    im = [r for r in reg if r["operator"] == "Impala Platinum"]
    v.update({"vt_incl_toll": f'{float(vt["output including toll refining"]["value"]) / 1000:,.1f}',
              "vt_excl_toll": f'{float(vt["output excluding toll refining"]["value"]):,.0f}',
              "vt_toll": f'{float(vt["toll refining"]["value"]):,.1f}',
              "im_impala": f'{float(im[0]["value"]) / 1000:,.2f}', "im_irs": f'{float(im[1]["value"]) / 1000:,.2f}'})
    vt_share = float(vt["output including toll refining"]["value"]) / (sum(bal[m]["primary"] for m in METALS))
    v["vt_vs_jm"] = pct(vt_share)

    # --- refinery capacity (USGS estimates, South Africa 2022)
    cap = [r for r in data["capacity"] if r["country"] == "South Africa" and r["stage"] == "refinery"]
    cap_rows = []
    for plant in dict.fromkeys(r["plant"] for r in cap):
        rr = {r["metal"]: r for r in cap if r["plant"] == plant}
        op = next(iter(rr.values()))["operator"]
        cells = [f'<span style="white-space:normal">{escape(op)}</span>']
        for metal in ("platinum", "palladium", "rhodium"):
            r = rr.get(metal)
            cells.append(f'{int(r["kg_per_year"]) / 1000:,.1f}' + (" (estimate)" if r["estimate"] == "yes" else "") if r else "not given")
        cap_rows.append(row(plant, cells))
    cap_tot = {m: sum(int(r["kg_per_year"]) for r in cap if r["metal"] == m) for m in ("platinum", "palladium", "rhodium")}
    cap_rows.append(row("Total of the refineries listed", ["", f'{cap_tot["platinum"] / 1000:,.1f}', f'{cap_tot["palladium"] / 1000:,.1f}', f'{cap_tot["rhodium"] / 1000:,.1f}']))
    v["capacity_rows"] = "\n".join(cap_rows)
    myb = reb["usgs_myb2022"]
    brak = myb["south_africa_brakpan_refined_2022_kg"]
    brak_cap = next(int(r["kg_per_year"]) for r in cap if r["plant"] == "Refinery at Brakpan" and r["metal"] == "platinum")
    sa_mine_pt = usgs["countries"]["South Africa"]["pt_2024"]
    need(cap_tot["platinum"] > sa_mine_pt, "listed South African refinery capacity is no longer above the country's mine output")
    need(brak["platinum"] < brak_cap, "Brakpan's refined platinum is no longer below its stated capacity")
    rus = myb["russia_refinery_output_2022_kg"]
    v.update({"cap_pt": f'{cap_tot["platinum"] / 1000:,.1f}', "cap_pd": f'{cap_tot["palladium"] / 1000:,.1f}',
              "cap_rh": f'{cap_tot["rhodium"] / 1000:,.1f}', "sa_mine_pt_2024": t(sa_mine_pt, places=0),
              "sa_mine_pd_2024": t(usgs["countries"]["South Africa"]["pd_2024"], places=1),
              "brak_pt": f'{brak["platinum"] / 1000:,.1f}', "brak_cap": f'{brak_cap / 1000:,.1f}',
              "brak_use": pct(brak["platinum"] / brak_cap), "ru_ref_pd": f'{rus["palladium"] / 1000:,.1f}',
              "ru_ref_pt": f'{rus["platinum"] / 1000:,.1f}',
              "usgs_za": link(src, "usgs_myb_za2022", "USGS Minerals Yearbook 2022, South Africa") + ".",
              "usgs_ru": link(src, "usgs_myb_ru2022", "USGS Minerals Yearbook 2022, Russia") + "."})

    # --- supply plan (Modelled)
    years = sp["years"]
    i30, i35 = years.index(2030), years.index(2035)
    sp_rows = []
    for region in ("South Africa", "Zimbabwe", "North America", "Russia", "Others"):
        cells = []
        for m in ("pt", "pd"):
            vals = sp["results"][m]["central"]["regions"][region]["values"]
            cells += [koz_t(vals[0]), koz_t(vals[i30]), koz_t(vals[i35])]
        sp_rows.append(row(region, cells))
    cells = []
    for m in ("pt", "pd"):
        w = sp["results"][m]["central"]["world"]
        cells += [koz_t(w[0]), koz_t(w[i30]), koz_t(w[i35])]
    sp_rows.append(row("Total", cells))
    v["supply_plan_rows"] = "\n".join(sp_rows)
    labels = {"central": "Plans as printed (central)", "sibanye_rate_continues": "Sibanye-Stillwater's guided rate of decline continues to 2035 (extrapolation)",
              "sibanye_flat": "Sibanye-Stillwater holds its 2025 output", "mimosa_extended": "Mimosa runs beyond 2035",
              "russia_minus_10": "Russia 10% lower in 2035 than in 2025 (no plan read)", "russia_plus_10": "Russia 10% higher in 2035 than in 2025 (no plan read)",
              "impala_decline": "What-if, not a plan: Impala Rustenburg declines every year to 2035 at Sibanye-Stillwater's guided yearly rate"}
    case_rows = []
    for c, lab in labels.items():
        cells = []
        for m in ("pt", "pd"):
            w = sp["results"][m][c]["world"]
            cells += [koz_t(w[i35]), pct(w[i35] / w[0] - 1, 1).replace("-", "−")]
        case_rows.append(row(lab, cells))
    v["supply_case_rows"] = "\n".join(case_rows)
    cpt, cpd = sp["results"]["pt"]["central"]["world"], sp["results"]["pd"]["central"]["world"]
    v.update({"sp_pt_change": lower(cpt[i35] / cpt[0] - 1), "sp_pd_change": lower(cpd[i35] / cpd[0] - 1),
              "sp_pt_change_t": koz_t(cpt[0] - cpt[i35]), "sp_pd_change_t": koz_t(cpd[0] - cpd[i35]),
              "sp_sib_rate": pct(sp["sibanye_rate"] * 5, 1)})
    allc = {m: [sp["results"][m][c]["world"][i35] / sp["results"][m][c]["world"][0] - 1 for c in labels] for m in ("pt", "pd")}
    need(max(allc["pt"]) < 0 and max(allc["pd"]) < 0, "a supply case now rises: rewrite the range as lower")
    v.update({"sp_pt_range": f'{abs(100 * max(allc["pt"])):.1f}% to {abs(100 * min(allc["pt"])):.1f}% lower',
              "sp_pd_range": f'{abs(100 * max(allc["pd"])):.1f}% to {abs(100 * min(allc["pd"])):.1f}% lower'})
    need(max(allc["pt"]) <= 0.12 and min(allc["pt"]) >= -0.2, "the platinum plan range moved outside the sentence")
    sa = sp["results"]["pt"]["central"]["regions"]["South Africa"]
    v["sp_sa_named_share"] = pct(sa["named_2025"] / sa["values"][0])
    wp = reb["wpic_mine_supply_koz"]
    v.update({"wpic_pt_2025": koz_t(wp["Platinum"]["Total"][0]), "wpic_pt_2030": koz_t(wp["Platinum"]["Total"][1]),
              "wpic_pd_2025": koz_t(wp["Palladium"]["Total"][0]), "wpic_pd_2030": koz_t(wp["Palladium"]["Total"][1]),
              "wpic_sa_pt_2030": koz_t(wp["Platinum"]["South Africa"][1]), "wpic_na_pd_2030": koz_t(wp["Palladium"]["North America"][1]),
              "wpic_na_pd_2025": koz_t(wp["Palladium"]["North America"][0])})
    unit_rows = []
    for u in data["units"]:
        unit_rows.append(row(u["unit"], [escape(u["region"]), f'{float(u["pt_koz"]):,.1f}', f'{float(u["pd_koz"]):,.1f}',
                                         escape(u["output_basis"]), escape(u["plan_statement"]), escape(u["source"])], numeric=False))
    v["unit_rows"] = "\n".join(unit_rows)

    # --- demand (Modelled)
    cars = rc["cars"]
    car_rows = [row(str(y), [f'{c["total"] / 1e6:,.2f}', f'{c["bev"] / 1e6:,.2f}', pct(c["bev_share"], 1),
                             f'{(c["hev_petrol"] or 0) / 1e6:,.2f}' if c["hev_petrol"] else "not published",
                             f'{c["phev_petrol"] / 1e6:,.2f}' if c["phev_petrol"] else "not published"]) for y, c in cars.items()]
    v["car_rows"] = "\n".join(car_rows)
    v.update({"bev_2021": pct(cars[2021]["bev_share"], 1), "bev_2025": pct(cars[2025]["bev_share"], 1),
              "cars_2025": f'{cars[2025]["total"] / 1e6:,.1f}'})
    eua = rc["jm_europe_auto_gross"]
    v.update({"eu_pd_auto_2019": koz_t(eua["Palladium"][2019]), "eu_pd_auto_2025": koz_t(eua["Palladium"][2025]),
              "eu_pt_auto_2019": koz_t(eua["Platinum"][2019]), "eu_pt_auto_2025": koz_t(eua["Platinum"][2025]),
              "eu_pt_auto_2015": koz_t(eua["Platinum"][2015])})
    d_rows = []
    for metal in METALS:
        b = dm["base_auto_koz"][metal]
        d_rows.append(row(metal, [koz_t(b), koz_t(b * dm["central"][2030]), koz_t(b * dm["central"][2035]),
                                  f'{koz_t(b * dm["f35_min"])} to {koz_t(b * dm["f35_max"])}',
                                  koz_t(-bal[metal]["movement_in_stocks"])]))
    v["demand_rows"] = "\n".join(d_rows)
    dcase_rows = [row("Central: EV share 50% in 2035, battery-electric 70% of EVs, loadings unchanged",
                      [pct(dm["central"][2030] - 1, 1).replace("-", "−"), pct(dm["central"][2035] - 1, 1).replace("-", "−")])]
    for c in dm["cases"]:
        dcase_rows.append(row(c["name"], [pct(c["f2030"] - 1, 1).replace("-", "−"), pct(c["f2035"] - 1, 1).replace("-", "−")]))
    v["demand_case_rows"] = "\n".join(dcase_rows)
    v.update({"dm_central_2035": pct(1 - dm["central"][2035]), "dm_central_2030": pct(1 - dm["central"][2030]),
              "dm_lo": pct(1 - dm["f35_max"]), "dm_hi": pct(1 - dm["f35_min"]),
              "dm_pd_2035_t": koz_t(-dm["change_koz"]["Palladium"][2035]), "dm_pt_2035_t": koz_t(-dm["change_koz"]["Platinum"][2035]),
              "dm_rh_2035_t": koz_t(-dm["change_koz"]["Rhodium"][2035])})
    need(dm["change_koz"]["Palladium"][2035] < 0 and -dm["change_koz"]["Palladium"][2035] > (cpd[0] - cpd[i35]),
         "the modelled fall in palladium autocatalyst demand is no longer larger than the planned fall in palladium mine supply")

    # --- recycling records
    jr = rc["jm_auto_recycling"]
    rec_rows = [row(str(y), [koz_t(jr["Platinum"][y]), koz_t(jr["Palladium"][y]), koz_t(jr["Rhodium"][y]),
                             f'{rc["elv_eu"][y] / 1e6:,.2f}' if rc["elv_eu"].get(y) else "not yet published"])
                for y in range(2015, 2026)]
    v["recycling_rows"] = "\n".join(rec_rows)
    v.update({"rec_pd_2019": koz_t(jr["Palladium"][2019]), "rec_pd_2023": koz_t(jr["Palladium"][2023]), "rec_pd_2025": koz_t(jr["Palladium"][2025]),
              "rec_pt_2019": koz_t(jr["Platinum"][2019]), "rec_pt_2023": koz_t(jr["Platinum"][2023]), "rec_pt_2025": koz_t(jr["Platinum"][2025]),
              "rec_pd_fall": pct(1 - jr["Palladium"][2023] / jr["Palladium"][2019]),
              "elv_2019": f'{rc["elv_eu"][2019] / 1e6:,.2f}', "elv_2023": f'{rc["elv_eu"][2023] / 1e6:,.2f}', "elv_2024": f'{rc["elv_eu"][2024] / 1e6:,.2f}',
              "cat_panel_n": len(rc["cat_panel_members"]), "cat_2019": f'{rc["cat_panel"][2019]:,}', "cat_2024": f'{rc["cat_panel"][2024]:,}',
              "cat_fr_2022": f'{rc["cat_by_member"]["FR"][2022]:,}', "cat_fr_2023": f'{rc["cat_by_member"]["FR"][2023]:,}',
              "cat_de_2019": f'{rc["cat_by_member"]["DE"][2019]:,}', "cat_de_2024": f'{rc["cat_by_member"]["DE"][2024]:,}',
              "cat_members_missing": "Italy, the Netherlands, Poland, Czechia, Romania, Lithuania, Luxembourg, Denmark and Croatia"})
    need(jr["Palladium"][2023] < jr["Palladium"][2025] < jr["Palladium"][2019], "recorded palladium autocatalyst recycling no longer fell to 2023 and partly recovered by 2025")
    need(not any(m in rc["cat_panel_members"] for m in ("IT", "NL", "PL")), "Italy, the Netherlands or Poland now report catalysts")

    # findings figures already in v; trade appendix kept; filed text
    v["filed_2026_11_25"] = FILED.read_text(encoding="utf-8")
    v["references"] = "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>'
                                for s in src.values())
    # figures typed into sentences, checked against the files
    cu = usgs["countries"]["United States"]
    v.update({"us_pt_2024": t(cu["pt_2024"], places=1), "us_pt_2025": t(cu["pt_2025"], places=1),
              "us_pd_2024": t(cu["pd_2024"], places=1), "us_pd_2025": t(cu["pd_2025"], places=1)})
    sib = next(r for r in reg if r["operator"] == "Sibanye-Stillwater" and r["measure"] == "recycled output")
    v["sib_rec"] = f'{float(sib["value"]):,.0f}'
    g = reb["sibanye_guidance_6e_koz"]
    v.update({"sib_g25": f'{g["2025"]:,}', "sib_g30": f'{g["2030"]:,}'})
    pd24 = tr["71102100"]["years"]["2024"]
    tr_eur = sum(int(r["eur"]) for r in data["pd_monthly"] if r["origin"] == "TR" and r["month"].startswith("2024") and int(r["grams"] or 0) >= 1_000_000)
    eur_g = (pd24["imports_eur"] - tr_eur) / (ru["total_2024_clean"] * 1000)
    v["pd_eur_g_2024"] = f"{eur_g:,.0f}"
    need(20 < eur_g < 40, "the 2024 palladium unit value moved: check the sentence on the flagged records")
    others = [m for m, ys in ru["by_member"].items() if m not in ("DE", "IT") and any(ys.get(str(y), 0) > 0 for y in range(2023, 2027))]
    need(not others, "a member state other than Germany and Italy imported Russian-origin palladium after 2022")
    need(ru["de_window_min"] >= 475, "Germany's monthly Russian palladium fell below 480 kg in 2022-2024: rewrite the sentence")
    it = [bym["IT"].get(str(y), 0) for y in range(2019, 2026)]
    need(min(it) >= 0.6 * it[0] and max(it) <= 1.25 * it[0], "Italy's yearly Russian palladium is no longer at a similar level")
    ldi = next(u for u in data["units"] if u["unit"] == "Lac des Iles")
    need(float(ldi["pd_koz"]) > 0.5 * (cpd[0] - cpd[i35]), "Lac des Iles is no longer most of the planned palladium fall")
    for metal in ("Platinum", "Palladium"):
        a, b = wp[metal]["Total"]
        need(abs(b / a - 1) < 0.02, f"the industry body's {metal} outlook is no longer close to flat")
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(v)
    import re
    need(not re.search(r"\$[A-Za-z_]", page), "an unfilled placeholder is left on the page")
    return page


def load_data():
    return {
        "origin": load(DATA / "eu_trade_by_origin.json"), "member": load(DATA / "eu_trade_by_member.json"),
        "pd_russia": rows_csv(DATA / "palladium_russia_by_member.csv"), "pd_monthly": rows_csv(DATA / "palladium_monthly.csv"),
        "prices": rows_csv(DATA / "prices_monthly.csv"), "jm_history": rows_csv(DATA / "jm_balance_history.csv"),
        "units": rows_csv(DATA / "supply_plan_inputs.csv"), "refiners": rows_csv(DATA / "refiners.csv"),
        "cars": rows_csv(DATA / "eu_new_cars.csv"), "elv": rows_csv(DATA / "eu_end_of_life_vehicles.csv"),
        "prodcom": load(DATA / "prodcom.json"), "capacity": rows_csv(DATA / "usgs_refinery_capacity.csv"),
    }


def summary(res):
    """A compact, JSON-safe copy of the results for out/pgm_chain.json."""
    keep = {k: res[k] for k in ("reserve_sum_kg", "usgs_shares_2024", "hhi_2024", "history", "balance_2025",
                                "palladium_tonnage_check", "bgs_all_pgm_shares", "demand_model")}
    keep["russian_palladium"] = {k: v for k, v in res["russia"].items() if k != "months"}
    keep["prices"] = {k: v for k, v in res["prices"].items() if k != "series"}
    sp = res["supply_plan"]
    keep["supply_plan_modelled"] = {m: {c: {"world": [round(x, 1) for x in r["world"]],
                                            "regions": {g: [round(x, 1) for x in rv["values"]] for g, rv in r["regions"].items()}}
                                        for c, r in cases.items()} for m, cases in sp["results"].items()}
    keep["supply_plan_modelled"]["years"] = sp["years"]
    keep["eu_trade_2025"] = {code: {k: v for k, v in r["years"]["2025"].items() if k not in ("origins", "origins_eur", "exports_partners")}
                             for code, r in res["trade"].items()}
    keep["records"] = {k: v for k, v in res["records"].items() if k != "prodcom"}
    return json.loads(json.dumps(keep, default=str))


def build():
    inputs = load(INPUTS)
    data = load_data()
    res = evaluate(inputs, data)
    page = render(inputs, res, data)
    sh = res["usgs_shares_2024"]
    out = {
        "title": "PGM / catalyst chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Autocatalysts and other PGM catalysts", "stage": "Mine supply, by metal", "mechanism": "geological",
            "physics": "The ore is concentrated in South Africa's Bushveld Complex and Russia's Norilsk deposits, and the metals are mined together",
            "holder": "South Africa; Russia for palladium",
            "share": (f'{pct(sh["South Africa"]["reserves"])} of reserves; {pct(sh["South Africa"]["pt_2024"])} of platinum and '
                      f'{pct(sh["Russia"]["pd_2024"])} (Russia) of palladium mine output (2024)'),
            "control": "—", "conf": "measured", "research": True,
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in ("usgs_mcs2026", "usgs_mcs2025_estimates_for_2024", "usgs_history", "jm_2025",
                                         "trade_checks", "rebuild_2026_12_13")},
        "results": summary(res),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote out/pgm_chain.json and pgm-catalyst-chain.html: Russian-origin palladium %s of EU extra-EU imports in 2025; "
          "Modelled 2035 autocatalyst demand %s lower (central)" % (pct(res["russia"]["ru_share"]["2025"], 1),
                                                                   pct(1 - res["demand_model"]["central"][2035])))


if __name__ == "__main__":
    build()
