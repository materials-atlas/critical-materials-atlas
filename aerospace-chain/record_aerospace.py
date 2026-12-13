"""Build the civil aero-engine supply study from records kept in this folder.

Reads data/*.csv (USGS sponge output and capacity, Eurostat Comext trade, Eurostat PRODCOM, deliveries,
the legal and company record), evidence_inputs.json (figures and quotations transcribed from sources),
out/aerospace_trade.json (the frozen BACI extract for the trade appendix) and the two templates.
Writes aerospace-chain.html and out/aerospace_chain.json. No network.

Every number on the page is computed here. evaluate() stops with a plain message (SystemExit) when a
sentence on the page would no longer match the data.
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from html import escape
from pathlib import Path
from string import Template

HERE = Path(__file__).parent
DATA = HERE / "data"
OUT = HERE / "out"
VERSION = "2026-12-13"
VERSION_TEXT = "13 December 2026"
TITLE = "Where civil aero-engine supply can tighten"
DECK = ("Titanium grade changes who can supply the material. Programme approval, available capacity and stocks "
        "determine which alternatives a buyer can use.")

UNWROUGHT, SCRAP, BARS, PLATE, TUBES, ARTICLES, RHENIUM = (
    "81082000", "81083000", "81089030", "81089050", "81089060", "81089090", "81124190")
LINE_NAMES = {
    UNWROUGHT: "Unwrought titanium; powders",
    SCRAP: "Titanium waste and scrap",
    BARS: "Bars, rods, profiles and wire",
    PLATE: "Plates, sheets, strip and foil",
    TUBES: "Tubes and pipes",
    ARTICLES: "Other articles of titanium",
    RHENIUM: "Unwrought rhenium; powders",
}
LINE_HOLDS = {
    UNWROUGHT: "Sponge, ingot and powder together, of every grade. No EU subdivision. The US tariff splits the same "
               "heading into sponge (8108.20.00.10), powders (.15), ingots (.30) and other (.95).",
    SCRAP: "Turnings, solids and other scrap, of every alloy.",
    BARS: "Mill products of every grade and alloy; no aerospace subdivision.",
    PLATE: "Mill products of every grade and alloy; no aerospace subdivision.",
    TUBES: "All tubes and pipes.",
    ARTICLES: "Forgings, machined parts and other articles not elsewhere listed. A line for tubes with fittings "
              "for civil aircraft (8108 90 10) ended on 31 December 2005.",
    RHENIUM: "Own line since 1 January 2022 (HS 2022 subheading 8112.41); before that inside a basket with niobium "
             "and other metals.",
}
NAMES = {
    "AE": "United Arab Emirates", "AM": "Armenia", "AT": "Austria", "BE": "Belgium", "BR": "Brazil", "BY": "Belarus",
    "CA": "Canada", "CH": "Switzerland", "CN": "China", "CZ": "Czechia", "DE": "Germany", "EE": "Estonia",
    "ES": "Spain", "FR": "France", "GB": "United Kingdom", "HU": "Hungary", "IE": "Ireland", "IL": "Israel",
    "IN": "India", "IT": "Italy", "JP": "Japan", "KR": "South Korea", "KZ": "Kazakhstan", "LV": "Latvia",
    "MX": "Mexico", "NL": "Netherlands", "NO": "Norway", "PL": "Poland", "RO": "Romania", "RU": "Russia",
    "SA": "Saudi Arabia", "SE": "Sweden", "SG": "Singapore", "TR": "Türkiye", "TW": "Taiwan", "UA": "Ukraine",
    "US": "United States", "ZA": "South Africa", "QV": "Not specified", "QW": "Not specified", "XS": "Serbia",
    "EU27": "EU-27",
}
CERTIFIED = ("Japan", "Russia", "Kazakhstan")
COLOURS = {"navy": "#15323a", "teal": "#0e7c74", "amber": "#b7791f", "grey": "#aab5ba", "text": "#1a1f24"}


# ----------------------------------------------------------------------------- reading
def read_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def num(value):
    return None if value in ("", None) else float(value)


def load():
    inputs = json.loads((HERE / "evidence_inputs.json").read_text(encoding="utf-8"))
    return {
        "inputs": inputs,
        "sponge": read_csv("sponge_usgs.csv"),
        "trade": read_csv("eu_trade_annual.csv"),
        "origin": read_csv("eu_imports_by_origin.csv"),
        "importer": read_csv("eu_imports_by_importer.csv"),
        "monthly": read_csv("eu_imports_monthly.csv"),
        "scrap_dest": read_csv("eu_scrap_exports_by_destination.csv"),
        "prodcom": read_csv("prodcom_sold_production.csv"),
        "deliveries": read_csv("deliveries.csv"),
        "ge": read_csv("ge_engine_units.csv"),
        "events": read_csv("episode_events.csv"),
        "baci": json.loads((OUT / "aerospace_trade.json").read_text(encoding="utf-8")),
    }


# ----------------------------------------------------------------------------- calculations
def hhi(values):
    """Herfindahl-Hirschman index on the 0-10,000 scale from quantities in any unit."""
    values = [v for v in values if v]
    total = sum(values)
    if total <= 0:
        raise SystemExit("HHI asked for an empty set of values.")
    return sum((100 * v / total) ** 2 for v in values)


def stop(condition, message):
    if not condition:
        raise SystemExit(message)


def sponge_tables(rows):
    output, capacity, edition = defaultdict(dict), defaultdict(dict), {}
    for r in rows:
        year = int(r["year"])
        if num(r["output_t"]) is not None:
            output[year][r["country"]] = num(r["output_t"])
        if num(r["capacity_yearend_t"]) is not None:
            capacity[year][r["country"]] = num(r["capacity_yearend_t"])
        if r["country"] != "United States":  # US rows carry capacity only; the year's edition is that of the output table
            edition[year] = int(r["usgs_edition"])
    years = sorted(output)
    res = {"years": years, "output": output, "capacity": capacity, "edition": edition}
    res["sum"] = {y: sum(output[y].values()) for y in years}
    res["share"] = {y: {c: v / res["sum"][y] for c, v in output[y].items()} for y in years}
    res["hhi"] = {y: hhi(output[y].values()) for y in years}
    res["cap_sum"] = {y: sum(capacity[y].values()) for y in capacity}
    res["cap_hhi"] = {y: hhi(capacity[y].values()) for y in capacity}
    res["util"] = {y: {c: output[y][c] / capacity[y][c] for c in capacity[y] if capacity[y][c] and c in output[y]}
                   for y in capacity}
    res["certified"] = {y: sum(output[y][c] for c in CERTIFIED) for y in years}
    res["certified_share"] = {y: res["certified"][y] / res["sum"][y] for y in years}
    res["certified_hhi"] = {y: hhi([output[y][c] for c in CERTIFIED]) for y in years}
    res["certified_no_ru"] = {y: sum(output[y][c] for c in CERTIFIED if c != "Russia") for y in years}
    res["certified_no_ru_hhi"] = {y: hhi([output[y][c] for c in CERTIFIED if c != "Russia"]) for y in years}
    return res


def grade_split(sponge, jrc):
    """Rebuild JRC's aviation-grade capacity from USGS country capacity (end-2023)."""
    cap = sponge["capacity"][2023]
    whole = {c: cap[c] / 1000 for c in CERTIFIED}
    total = jrc["aviation_grade_kt"]
    china = total - sum(whole.values())
    implied = {**{c: 100 * v / total for c, v in whole.items()}, "China": 100 * china / total}
    printed = jrc["aviation_grade_shares_pct"]
    for country, share in printed.items():
        stop(abs(implied[country] - share) <= 1.0,
             f"The page says JRC's aviation-grade share for {country} equals the whole USGS capacity of the country; "
             f"implied {implied[country]:.1f}% against printed {share}%.")
    stop(abs(sponge["cap_sum"][2023] / 1000 - jrc["all_qualities_kt"]) <= 1.0,
         "USGS end-2023 capacity no longer sums to JRC's 414 kt.")
    return {"whole_kt": whole, "three_kt": sum(whole.values()), "china_kt": china, "implied_pct": implied,
            "printed_pct": printed, "total_kt": total,
            "capacity_hhi_2023": sponge["cap_hhi"][2023], "aviation_hhi_printed": hhi(printed.values())}


def trade_tables(d):
    totals = defaultdict(dict)
    for r in d["trade"]:
        totals[(r["line"], r["flow"])][r["year"]] = {"kg": float(r["kg"]), "eur": num(r["eur"])}
    origins = defaultdict(lambda: defaultdict(dict))
    for r in d["origin"]:
        origins[r["line"]][r["year"]][r["origin"]] = {"kg": float(r["kg"]), "eur": num(r["eur"]) or 0.0}
    # every year's origins must add up to the extra-EU total
    for line, years in origins.items():
        for year, by in years.items():
            total = totals.get((line, "import"), {}).get(year)
            if total is None or year < "2019":  # the page uses 2019 onwards; 2015-16 plate origins exceed the total
                continue
            got = sum(v["kg"] for v in by.values())
            stop(abs(got - total["kg"]) <= max(1000, 0.005 * total["kg"]),
                 f"Origins of {line} in {year} sum to {got:.0f} kg, not the extra-EU total {total['kg']:.0f} kg.")
    return totals, origins


def origin_rows(origins, line, year):
    by = origins[line][year]
    total = sum(v["kg"] for v in by.values())
    return total, sorted(((c, v["kg"], v["kg"] / total, v["eur"] / v["kg"] if v["kg"] else None) for c, v in by.items()),
                         key=lambda row: -row[1])


def importer_tables(rows):
    out = defaultdict(lambda: defaultdict(dict))  # (line, origin) -> importer -> year -> kg
    for r in rows:
        out[(r["line"], r["origin"])][r["importer"]][r["year"]] = float(r["kg"])
    return out


def monthly_tables(rows):
    out = defaultdict(lambda: defaultdict(dict))  # line -> origin -> month -> kg
    for r in rows:
        out[r["line"]][r["origin"]][r["month"]] = float(r["kg"])
    return out


WINDOWS = (
    ("pre", "Jan 2019 to Jan 2022", "2019-01", "2022-01"),
    ("w22", "Mar to Dec 2022", "2022-03", "2022-12"),
    ("y23", "2023", "2023-01", "2023-12"),
    ("y24", "2024", "2024-01", "2024-12"),
    ("y25", "2025", "2025-01", "2025-12"),
    ("y26", "Jan to Sep 2026", "2026-01", "2026-09"),
)


def russia_windows(monthly, lines):
    res = {}
    for line in lines:
        ext = monthly[line]["extra-EU"]
        ru = monthly[line].get("RU", {})
        res[line] = {}
        for key, label, a, b in WINDOWS:
            months = [m for m in ext if a <= m <= b]
            stop(months, f"No months for {line} in {label}.")
            ru_kg = sum(ru.get(m, 0.0) for m in months)
            ext_kg = sum(ext[m] for m in months)
            res[line][key] = {"label": label, "months": len(months), "ru_t_month": ru_kg / len(months) / 1000,
                              "ext_t_month": ext_kg / len(months) / 1000, "ru_share": ru_kg / ext_kg}
        stop(res[line]["y26"]["months"] == 9, f"The 2026 window for {line} no longer ends in September.")
    return res


def prodcom_tables(rows):
    out = defaultdict(lambda: defaultdict(dict))  # code -> country -> year -> row
    for r in rows:
        out[r["code"]][r["country"]][r["year"]] = r
    return out


def modelled_buy(deliveries, weights_block, year):
    weights = weights_block["weights"]
    mapping = weights_block["model_map"]
    rows, uncovered = [], []
    for r in deliveries:
        if int(r["year"]) != year or r["model"] == "Total":
            continue
        key = f'{r["maker"]}|{r["model"]}'
        n = int(r["deliveries"])
        if key in mapping:
            w = weights[mapping[key]]
            rows.append({"key": key, "maker": r["maker"], "model": r["model"], "deliveries": n, "weight": w,
                         "tonnes": n * w})
        elif n:
            uncovered.append({"key": key, "deliveries": n})
    central = sum(r["tonnes"] for r in rows)
    variants = []
    for v in weights_block["one_at_a_time"]:
        row = next((r for r in rows if r["key"] == v["model"]), None)
        if row is None:
            continue
        alt = weights[v["weight_of"]]
        variants.append({"label": v["label"], "tonnes": central - row["tonnes"] + row["deliveries"] * alt})
    return {"rows": rows, "uncovered": uncovered, "central_t": central, "variants": variants}


def deliveries_totals(rows):
    out = defaultdict(dict)
    for r in rows:
        if r["model"] == "Total":
            out[r["maker"]][int(r["year"])] = int(r["deliveries"])
    return out


def evaluate(d):
    inp = d["inputs"]
    R = {"inputs": inp}
    sp = R["sponge"] = sponge_tables(d["sponge"])
    R["grade"] = grade_split(sp, inp["jrc_capacity_2023"])
    totals, origins = trade_tables(d)
    R["totals"], R["origins"] = totals, origins
    R["importers"] = importer_tables(d["importer"])
    monthly = monthly_tables(d["monthly"])
    R["monthly"] = monthly
    R["windows"] = russia_windows(monthly, [UNWROUGHT, BARS, PLATE, ARTICLES, SCRAP])
    R["prodcom"] = prodcom_tables(d["prodcom"])
    R["events"] = d["events"]
    R["deliveries"] = deliveries_totals(d["deliveries"])
    R["buy"] = {y: modelled_buy(d["deliveries"], inp["titanium_buy_weight_t"], y) for y in range(2021, 2026)}
    R["ge"] = d["ge"]
    R["scrap_dest"] = d["scrap_dest"]
    R["baci"] = d["baci"]
    checks(R)
    return R


def imp(R, line, year):
    return R["totals"][(line, "import")][str(year)]["kg"]


def exp(R, line, year):
    return R["totals"][(line, "export")][str(year)]["kg"]


def share_of(R, line, year, origin):
    total, rows = origin_rows(R["origins"], line, str(year))
    return next((s for c, kg, s, uv in rows if c == origin), 0.0)


def kg_of(R, line, year, origin):
    return R["origins"][line][str(year)].get(origin, {"kg": 0.0})["kg"]


def wrought(R, country, year):
    row = R["prodcom"]["24453042"].get(country, {}).get(str(year))
    return None if row is None or row["kg"] == "" else float(row["kg"])


def checks(R):
    sp = R["sponge"]
    # Finding 1: China's share and the output HHI
    stop(round(100 * sp["share"][2025]["China"]) == 71, "China's 2025 share of sponge output is no longer 71%.")
    stop(sp["hhi"][2025] > sp["hhi"][2019] + 2000, "The output HHI no longer rises by more than 2,000 from 2019 to 2025.")
    stop(sp["output"][2025]["China"] == 260000 and sp["sum"][2025] < 370000 * 1.0,
         "China's 2025 sponge output is no longer 260 kt or the sum of countries exceeds USGS's rounded world total.")
    stop(sp["cap_hhi"][2023] < sp["hhi"][2023], "Capacity HHI 2023 is no longer below the output HHI 2023.")
    for c in ("China", "Japan"):
        stop(sp["util"][2025][c] > sp["util"][2025]["Russia"], f"{c} no longer runs at a higher rate than Russia in 2025.")
    stop(sp["util"][2025]["Russia"] == min(sp["util"][2025][c] for c in ("China", "Japan", "Russia", "Kazakhstan", "Saudi Arabia")),
         "Russia is no longer the least used capacity of the five in 2025.")
    # Finding 2: certified-country output falls while world output rises
    stop(sp["certified"][2025] < sp["certified"][2019] and sp["sum"][2025] > sp["sum"][2019],
         "Output of the three certified countries no longer falls while world output rises (2019 to 2025).")
    # Imports: Russia's share of unwrought falls, Saudi Arabia rises from nothing
    stop(share_of(R, UNWROUGHT, 2025, "RU") < 0.05 < share_of(R, UNWROUGHT, 2019, "RU"),
         "Russia's share of EU unwrought imports no longer falls below 5% by 2025 from above it in 2019.")
    stop(kg_of(R, UNWROUGHT, 2019, "SA") < 10000 and share_of(R, UNWROUGHT, 2025, "SA") > 0.15,
         "Saudi Arabia no longer goes from almost nothing (2019) to over 15% (2025) of EU unwrought imports.")
    uv = {c: u for c, kg, s, u in origin_rows(R["origins"], UNWROUGHT, "2025")[1]}
    stop(max(uv[c] for c in ("JP", "SA", "CN")) < min(uv[c] for c in ("KZ", "US", "GB")),
         "Unwrought titanium from Japan, Saudi Arabia and China is no longer cheaper per kg than from Kazakhstan, the US and the UK.")
    top_bars = origin_rows(R["origins"], BARS, "2025")[1][0][0]
    top_plate = origin_rows(R["origins"], PLATE, "2025")[1][0][0]
    stop(top_bars == "US" and top_plate == "US", "The US is no longer the first origin of EU bars and plate in 2025.")
    for line in (BARS, PLATE):
        uvl = {c: u for c, kg, s, u in origin_rows(R["origins"], line, "2025")[1]}
        stop(uvl["US"] > 2 * uvl["CN"], f"US {line} no longer enters at more than twice the Chinese price per kg.")
    # Russia episode: unwrought fell much more than mill products; articles rose
    w = R["windows"]
    drop = {k: w[k]["y25"]["ru_t_month"] / w[k]["pre"]["ru_t_month"] - 1 for k in (UNWROUGHT, BARS, PLATE, ARTICLES)}
    stop(drop[UNWROUGHT] < -0.75, "Russian unwrought imports no longer fall by more than three quarters.")
    stop(drop[UNWROUGHT] < drop[BARS] < drop[PLATE] < 0 < drop[ARTICLES],
         "The order of changes (unwrought < bars < plate < 0 < articles) no longer holds.")
    fr_plate = R["importers"][(PLATE, "RU")]["FR"]
    stop(fr_plate["2025"] > fr_plate["2019"], "France's Russian-origin plate imports no longer rise from 2019 to 2025.")
    de_plate = R["importers"][(PLATE, "RU")]["DE"]
    stop(de_plate["2025"] < de_plate["2019"], "Germany's Russian-origin plate imports no longer fall from 2019 to 2025.")
    # Scrap goes mainly to the US
    us_share = scrap_us_share(R, "2025")
    stop(us_share > 0.6, "The US no longer takes more than 60% of extra-EU scrap exports in 2025.")
    # Europe: wrought output below imports of mill products
    mill_2025 = sum(imp(R, l, 2025) for l in (BARS, PLATE, TUBES, ARTICLES))
    stop(wrought(R, "EU27", 2025) < mill_2025, "EU wrought output is no longer below extra-EU mill-product imports in 2025.")
    stop(wrought(R, "FR", 2025) == max(v for v in (wrought(R, c, 2025) for c in R["prodcom"]["24453042"] if c != "EU27") if v),
         "France is no longer the largest published wrought-titanium producer in 2025.")
    unw_pc = R["prodcom"]["24453041"]
    stop(float(unw_pc["DE"]["2025"]["kg"]) / float(unw_pc["EU27"]["2025"]["kg"]) > 0.95,
         "PRODCOM unwrought titanium is no longer almost all German in 2025.")
    re_members = [c for c, years in R["prodcom"]["24453097"].items()
                  if c != "EU27" and years.get("2022", {}).get("kg") not in (None, "", "0")]
    stop(re_members == ["DE"], "Germany is no longer the only member state with a published rhenium quantity in 2022.")
    # Modelled buy: central above every one-at-a-time variant
    b = R["buy"][2025]
    stop(all(v["tonnes"] < b["central_t"] for v in b["variants"]), "A one-at-a-time variant is no longer below the central case.")
    stop({u["key"] for u in b["uncovered"]} == {"Boeing|767", "Airbus|A220"},
         "The models without a purchase weight are no longer the 767 and the A220.")
    # Events: titanium is not in an import ban (the page says so) - the record must still say it
    stop(any("no titanium line in an import-ban annex" in e["event"] for e in R["events"]),
         "The legal record no longer states that titanium is in no import-ban annex.")


def scrap_us_share(R, year):
    rows = [r for r in R["scrap_dest"] if r["year"] == year]
    ext = next(float(r["kg"]) for r in rows if r["destination"] == "extra-EU")
    us = next(float(r["kg"]) for r in rows if r["destination"] == "US")
    return us / ext


# ----------------------------------------------------------------------------- formatting
def t(kg, digits=0):
    return f"{kg / 1000:,.{digits}f}"


def kt(tonnes, digits=1):
    return f"{tonnes / 1000:,.{digits}f}"


def pct(x, digits=0):
    return f"{100 * x:.{digits}f}%"


def name(code):
    return NAMES.get(code, code)


def row(cells, header=True, numeric_from=1):
    out = []
    for i, cell in enumerate(cells):
        if i == 0 and header:
            out.append(f'<th scope="row">{cell}</th>')
        else:
            cls = ' class="n"' if i >= numeric_from else ""
            out.append(f"<td{cls}>{cell}</td>")
    return "        <tr>" + "".join(out) + "</tr>"


def thead(cells, numeric_from=1):
    out = []
    for i, cell in enumerate(cells):
        cls = ' class="n"' if i >= numeric_from else ""
        out.append(f'<th scope="col"{cls}>{cell}</th>')
    return "<thead><tr>" + "".join(out) + "</tr></thead>"


def src(R, key, label=None):
    s = R["inputs"]["sources"][key]
    return f'<a href="{escape(s["url"])}">{escape(label or s["title"])}</a>'


def quote(R, key):
    return escape(R["inputs"]["quotes"][key]["text"])


# ----------------------------------------------------------------------------- charts
def chart_sponge(R):
    sp = R["sponge"]
    countries = ["China", "Japan", "Russia", "Kazakhstan", "Saudi Arabia"]
    out, cap = sp["output"][2025], sp["capacity"][2025]
    width, left, right, bar, gap = 640, 120, 140, 14, 16
    scale = (width - left - right) / max(cap.values())
    height = 40 + len(countries) * (2 * bar + gap) + 20
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-labelledby="sp-t sp-d" '
             f'font-family="inherit" font-size="12"><title id="sp-t">Titanium sponge output and capacity, 2025</title>'
             f'<desc id="sp-d">Output in 2025 and year-end operating capacity by country, thousand tonnes, USGS.</desc>']
    parts.append(f'<rect x="{left}" y="8" width="12" height="10" fill="{COLOURS["teal"]}"/>'
                 f'<text x="{left + 16}" y="17" fill="{COLOURS["text"]}">Output 2025</text>'
                 f'<rect x="{left + 110}" y="8" width="12" height="10" fill="{COLOURS["grey"]}"/>'
                 f'<text x="{left + 126}" y="17" fill="{COLOURS["text"]}">Year-end capacity 2025</text>')
    y = 34
    for c in countries:
        o, k = out[c], cap[c]
        parts.append(f'<text x="{left - 8}" y="{y + bar + 4}" text-anchor="end" fill="{COLOURS["text"]}">{c}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{o * scale:.1f}" height="{bar}" fill="{COLOURS["teal"]}">'
                     f'<title>{c}: output {kt(o)} kt in 2025</title></rect>')
        parts.append(f'<text x="{left + o * scale + 4:.1f}" y="{y + bar - 3}" fill="{COLOURS["text"]}">{kt(o)}</text>')
        parts.append(f'<rect x="{left}" y="{y + bar}" width="{k * scale:.1f}" height="{bar}" fill="{COLOURS["grey"]}">'
                     f'<title>{c}: capacity {kt(k)} kt at the end of 2025 ({pct(o / k)} used)</title></rect>')
        parts.append(f'<text x="{left + k * scale + 4:.1f}" y="{y + 2 * bar - 3}" fill="{COLOURS["text"]}">{kt(k)}'
                     f' ({pct(o / k)} used)</text>')
        y += 2 * bar + gap
    parts.append("</svg>")
    return "".join(parts)


def chart_russia(R):
    w = R["windows"]
    lines = [(UNWROUGHT, "Unwrought"), (BARS, "Bars, rods, wire"), (PLATE, "Plate, sheet"), (ARTICLES, "Other articles")]
    width, left, right, bar = 640, 150, 60, 11
    vmax = max(w[l][k]["ru_t_month"] for l, _ in lines for k, *_ in WINDOWS)
    scale = (width - left - right) / vmax
    height = 30 + len(lines) * (len(WINDOWS) * (bar + 2) + 26)
    colours = [COLOURS["navy"], COLOURS["grey"], COLOURS["grey"], COLOURS["grey"], COLOURS["teal"], COLOURS["teal"]]
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-labelledby="ru-t ru-d" font-family="inherit" '
             f'font-size="11"><title id="ru-t">EU imports of Russian-origin titanium, tonnes a month</title>'
             f'<desc id="ru-d">Monthly averages by period and customs line, Eurostat Comext.</desc>']
    y = 14
    for line, label in lines:
        parts.append(f'<text x="0" y="{y + 10}" font-weight="600" fill="{COLOURS["text"]}">{label} (CN {line[:4]} '
                     f'{line[4:6]} {line[6:]})</text>')
        y += 16
        for (key, wlabel, *_), colour in zip(WINDOWS, colours):
            v = w[line][key]["ru_t_month"]
            parts.append(f'<text x="{left - 6}" y="{y + bar - 2}" text-anchor="end" fill="{COLOURS["text"]}">{wlabel}</text>')
            parts.append(f'<rect x="{left}" y="{y}" width="{max(v * scale, 0.5):.1f}" height="{bar}" fill="{colour}">'
                         f'<title>{label}, {wlabel}: {v:,.0f} t a month, {pct(w[line][key]["ru_share"], 1)} of '
                         f'imports from outside the EU</title></rect>')
            parts.append(f'<text x="{left + v * scale + 4:.1f}" y="{y + bar - 2}" fill="{COLOURS["text"]}">{v:,.0f}</text>')
            y += bar + 2
        y += 10
    parts.append("</svg>")
    return "".join(parts)


# ----------------------------------------------------------------------------- page sections
def lines_table(R):
    rows = []
    for line in (UNWROUGHT, BARS, PLATE, TUBES, ARTICLES, SCRAP, RHENIUM):
        i19 = R["totals"][(line, "import")].get("2019")
        i21 = R["totals"][(line, "import")].get("2021")
        i25 = R["totals"][(line, "import")]["2025"]
        e25 = R["totals"][(line, "export")]["2025"]
        digits = 1 if line == RHENIUM else 0
        uv = i25["eur"] / i25["kg"] if i25["kg"] else None
        rows.append(row([f"CN {line[:4]} {line[4:6]} {line[6:]}<br>{LINE_NAMES[line]}", escape(LINE_HOLDS[line]),
                         t(i19["kg"]) if i19 else "no line", t(i21["kg"]) if i21 else "no line",
                         t(i25["kg"], digits), t(e25["kg"], digits), f"{uv:,.0f}" if line != RHENIUM else f"{uv:,.0f}"],
                        numeric_from=2))
    return "\n".join(rows)


def unwrought_origin_table(R):
    total19, rows19 = origin_rows(R["origins"], UNWROUGHT, "2019")
    total25, rows25 = origin_rows(R["origins"], UNWROUGHT, "2025")
    by19 = {c: (kg, s) for c, kg, s, uv in rows19}
    out = []
    shown = [c for c, *_ in rows25[:7]]
    for extra in ("RU", "UA", "GB"):
        if extra not in shown:
            shown.append(extra)
    for c in shown:
        r25 = next((r for r in rows25 if r[0] == c), (c, 0.0, 0.0, None))
        kg19, s19 = by19.get(c, (0.0, 0.0))
        out.append(row([name(c), t(kg19), pct(s19, 1), t(r25[1]), pct(r25[2], 1),
                        f"{r25[3]:,.1f}" if r25[3] else "–"]))
    rest25 = total25 - sum(next((r[1] for r in rows25 if r[0] == c), 0.0) for c in shown)
    rest19 = total19 - sum(by19.get(c, (0.0, 0.0))[0] for c in shown)
    out.append(row(["All other origins", t(rest19), pct(rest19 / total19, 1), t(rest25), pct(rest25 / total25, 1), ""]))
    out.append(row(["<strong>Total from outside the EU</strong>", t(total19), "100%", t(total25), "100%",
                    f"{R['totals'][(UNWROUGHT, 'import')]['2025']['eur'] / total25:,.1f}"]))
    return "\n".join(out)


def mill_origin_table(R):
    out = []
    for line in (BARS, PLATE, ARTICLES):
        total, rows = origin_rows(R["origins"], line, "2025")
        top = rows[:4]
        cells = "; ".join(f"{name(c)} {pct(s, 1)} ({uv:,.0f} EUR/kg)" for c, kg, s, uv in top)
        ru = next((r for r in rows if r[0] == "RU"), None)
        out.append(row([LINE_NAMES[line], t(total), escape(cells), pct(ru[2], 1) if ru else "0%"], numeric_from=1))
    return "\n".join(out)


def importer_table(R):
    ext = R["importers"][(UNWROUGHT, "extra-EU")]
    ranked = sorted(ext, key=lambda c: -ext[c].get("2025", 0.0))[:6]
    out = []
    total25 = imp(R, UNWROUGHT, 2025)
    for c in ranked:
        out.append(row([name(c), t(ext[c].get("2019", 0.0)), t(ext[c].get("2022", 0.0)), t(ext[c].get("2025", 0.0)),
                        pct(ext[c].get("2025", 0.0) / total25, 1)]))
    return "\n".join(out), ranked


def sponge_table(R):
    sp = R["sponge"]
    out = []
    years = sp["years"]
    for c in ["China", "Japan", "Russia", "Kazakhstan", "Saudi Arabia", "Ukraine", "India"]:
        cells = [c] + [kt(sp["output"][y].get(c, 0.0)) for y in years]
        cells += [pct(sp["share"][2025].get(c, 0.0), 1)]
        cap = sp["capacity"][2025].get(c)
        cells += [kt(cap) if cap is not None else "–",
                  pct(sp["util"][2025][c]) if c in sp["util"][2025] else "–"]
        out.append(row(cells))
    out.append(row(["<strong>Sum of countries</strong>"] + [kt(sp["sum"][y]) for y in years] + ["100%", kt(sp["cap_sum"][2025]), pct(sp["sum"][2025] / sp["cap_sum"][2025])]))
    out.append(row(["Output HHI"] + [f"{sp['hhi'][y]:,.0f}" for y in years] + ["", "", ""]))
    out.append(row(["USGS edition"] + [str(sp["edition"][y]) for y in years] + ["", "2026", ""]))
    return "\n".join(out)


def grade_table(R):
    g = R["grade"]
    sp = R["sponge"]
    out = []
    quals = {"Japan": "Certified in the US (Section 232 report, 2021); qualified by commercial consumers (TSWG); "
                      "qualified for aviation grade (JRC)",
             "Russia": "As Japan",
             "Kazakhstan": "As Japan",
             "China": "\"not yet been certified in the U.S.\" (Section 232 report); \"all but China are qualified\" (TSWG); "
                      "some producers supply the domestic aerospace market (JRC)",
             "Saudi Arabia": "\"aims to become a supplier of aeronautical titanium sponge\" (JRC)"}
    for c in ["Japan", "Russia", "Kazakhstan", "China", "Saudi Arabia"]:
        cap = sp["capacity"][2023][c] / 1000
        printed = g["printed_pct"].get(c)
        implied = g["implied_pct"].get(c)
        if c in CERTIFIED:
            note = f"{cap:,.1f} of {g['total_kt']:.0f} kt = {implied:.1f}%"
        elif c == "China":
            note = f"remainder {g['china_kt']:.1f} kt = {implied:.1f}% (assumed)"
        else:
            note = "none shown"
        out.append(row([c, f"{cap:,.1f}", f"{printed}%" if printed is not None else "–", escape(note),
                        kt(sp["output"][2025][c]), escape(quals[c])], numeric_from=1))
    return "\n".join(out)


def certified_table(R):
    sp = R["sponge"]
    out = []
    for y in sp["years"]:
        out.append(row([str(y), kt(sp["certified"][y]), pct(sp["certified_share"][y], 1),
                        f"{sp['certified_hhi'][y]:,.0f}", kt(sp["certified_no_ru"][y]), kt(sp["sum"][y])]))
    return "\n".join(out)


def plants_table(R):
    out = []
    for p in R["inputs"]["plants_eu"]:
        cap = f'{p["capacity_kt"]:.1f}' if p["capacity_kt"] is not None else "–"
        out.append(row([escape(p["operator"]), escape(p["place"]), escape(p["owners"]) or "–", escape(p["status"]), cap,
                        escape(p["output"]), escape(p["inputs"]) or "–"], numeric_from=4))
    return "\n".join(out)


def prodcom_table(R):
    pc = R["prodcom"]["24453042"]
    years = ["2022", "2023", "2024", "2025"]
    out = []
    order = ["EU27", "FR", "DE", "IT", "NL", "RO", "SE", "EE", "PL"]
    for c in order:
        cells = [name(c)]
        for y in years:
            r = pc.get(c, {}).get(y)
            if r is None or r["kg"] == "":
                cells.append("confidential" if r is not None else "–")
            else:
                flag = r["kg_flag"].replace(":", "")
                cells.append(t(float(r["kg"])) + (f" ({flag})" if flag else ""))
        out.append(row(cells))
    return "\n".join(out)


def prodcom_old_table(R):
    pc = R["prodcom"]["24453043"]
    out = []
    for y in ["2015", "2016", "2017", "2018", "2019", "2020", "2021"]:
        eu = pc["EU27"][y]
        fr = pc.get("FR", {}).get(y)
        de = pc.get("DE", {}).get(y)
        flag = eu["kg_flag"].replace(":", "")
        out.append(row([y, t(float(eu["kg"])) + (f" ({flag})" if flag else ""),
                        t(float(fr["kg"])) if fr and fr["kg"] else "–", t(float(de["kg"])) if de and de["kg"] else "–"]))
    return "\n".join(out)


def windows_table(R):
    w = R["windows"]
    out = []
    for line in (UNWROUGHT, BARS, PLATE, ARTICLES, SCRAP):
        cells = [LINE_NAMES[line]]
        for key, *_ in WINDOWS:
            cells.append(f'{w[line][key]["ru_t_month"]:,.0f} ({pct(w[line][key]["ru_share"], 1)})')
        change = w[line]["y25"]["ru_t_month"] / w[line]["pre"]["ru_t_month"] - 1
        cells.append(f"{100 * change:+.0f}%")
        out.append(row(cells))
    return "\n".join(out)


def replacement_table(R):
    out = []
    years = ["2019", "2021", "2022", "2023", "2024", "2025"]
    for c in ["RU", "KZ", "JP", "SA", "CN", "US", "UA", "GB"]:
        out.append(row([name(c)] + [t(kg_of(R, UNWROUGHT, y, c)) for y in years]))
    out.append(row(["<strong>All origins</strong>"] + [t(imp(R, UNWROUGHT, y)) for y in years]))
    return "\n".join(out)


def member_russia_table(R):
    out = []
    years = ["2019", "2021", "2023", "2025"]
    for line, label in ((PLATE, "Plate, sheet"), (BARS, "Bars, rods, wire"), (ARTICLES, "Other articles"),
                        (UNWROUGHT, "Unwrought"), (SCRAP, "Scrap")):
        data = R["importers"][(line, "RU")]
        for c in ("FR", "DE", "AT", "EE", "NL"):
            if c not in data:
                continue
            vals = [data[c].get(y, 0.0) for y in years]
            if max(vals) < 100000:
                continue
            out.append(row([f"{label}: {name(c)}"] + [t(v) for v in vals]))
    return "\n".join(out)


def events_table(R):
    out = []
    for e in R["events"]:
        q = f'"{escape(e["quotation"])}"' if e["quotation"] else ""
        out.append(row([escape(e["date"]), escape(e["actor"]), escape(e["event"]) + (f"<br>{q}" if q else ""),
                        escape(e["class"]), src(R, e["source"], "Source")], numeric_from=99))
    return "\n".join(out)


def buy_table(R):
    b = R["buy"][2025]
    out = []
    for r in b["rows"]:
        if not r["deliveries"]:
            continue
        out.append(row([f'{r["maker"]} {r["model"].replace("Family", " family")}', f'{r["deliveries"]:,}', f'{r["weight"]:,}',
                        kt(r["tonnes"])]))
    out.append(row(["<strong>Central case</strong>", f'{sum(r["deliveries"] for r in b["rows"]):,}', "", kt(b["central_t"])]))
    for v in b["variants"]:
        out.append(row([escape(v["label"]), "", "", kt(v["tonnes"])]))
    return "\n".join(out)


def buy_by_maker(R, year, maker):
    return sum(r["tonnes"] for r in R["buy"][year]["rows"] if r["maker"] == maker)


def buy_series_table(R):
    out = []
    for y in range(2021, 2026):
        b = R["buy"][y]
        out.append(row([str(y), f'{R["deliveries"]["Airbus"][y]:,}', f'{R["deliveries"]["Boeing"][y]:,}',
                        kt(buy_by_maker(R, y, "Airbus")), kt(buy_by_maker(R, y, "Boeing")), kt(b["central_t"])]))
    return "\n".join(out)


def ge_table(R):
    out = []
    by = defaultdict(dict)
    for r in R["ge"]:
        by[r["series"]][int(r["year"])] = int(r["units"])
    for series, label in (("Commercial engines (sales units)", "GE Aerospace commercial engines"),
                          ("LEAP engines", "of which LEAP (CFM International)")):
        out.append(row([label] + [f"{by[series][y]:,}" for y in range(2019, 2026)]))
    return "\n".join(out)


def ge_printed_2020(R):
    """The 2020 commercial-engine count as first printed (the report for 2020), kept in the note column."""
    for r in R["ge"]:
        if r["year"] == "2020" and "printed" in r["note"]:
            return int(re.search(r"printed (\d+)", r["note"]).group(1))
    raise SystemExit("The note with the 2020 GE figure as first printed is missing.")


def baci_rows(R):
    trade = R["baci"]
    year = trade["years"][-1]
    coverage = {
        "810820": "Sponge, ingot and powders. The heading does not identify grade or end use.",
        "750210": "Unalloyed nickel for many uses. The heading does not identify aerospace buyers.",
        "841112": "Turbojets traded as goods in this thrust category. Engines delivered in aircraft are outside this heading.",
        "841122": "Turboprop engines traded as goods in this power category.",
        "841191": "Parts as traded. The export country may be a repair or distribution hub.",
    }
    out = []
    for code, info in trade["codes"].items():
        item = trade["years_data"][str(year)][code]
        leader = item["exporters"][0] if item["exporters"] else None
        leading = f'{leader["name"]} · {leader["share"]:.0%}' if leader else "—"
        out.append(f'        <tr data-trade-code="{escape(code)}"><td>{escape(info["title"])} ({code})</td>'
                   f'<td>${item["world_usd"] / 1e9:,.1f}B</td><td>{escape(leading)}</td><td>{escape(coverage[code])}</td></tr>')
    return year, "\n".join(out)


# ----------------------------------------------------------------------------- render
def values(R):
    inp = R["inputs"]
    sp, g, w = R["sponge"], R["grade"], R["windows"]
    q = inp["quotes"]
    jrc = inp["jrc_capacity_2023"]
    total25, rows25 = origin_rows(R["origins"], UNWROUGHT, "2025")
    top5 = ", ".join(f"{name(c)} {pct(s, 1)}" for c, kg, s, uv in rows25[:5])
    uv = {c: u for c, kg, s, u in rows25}
    importer_rows, ranked = importer_table(R)
    ext_imp = R["importers"][(UNWROUGHT, "extra-EU")]
    mill_2025 = sum(imp(R, l, 2025) for l in (BARS, PLATE, TUBES, ARTICLES))
    drop = {k: w[k]["y25"]["ru_t_month"] / w[k]["pre"]["ru_t_month"] - 1 for k in (UNWROUGHT, BARS, PLATE, ARTICLES)}
    plate_ru = R["monthly"][PLATE]["RU"]
    peak_month = max((m for m in plate_ru if m.startswith("2022")), key=lambda m: plate_ru[m])
    stop(peak_month == "2022-03", "The 2022 peak of Russian plate imports is no longer March, the first full month after the invasion.")
    unw_ru = R["monthly"][UNWROUGHT]["RU"]
    bars_ru = R["monthly"][BARS]["RU"]
    fr = R["importers"]
    b25 = R["buy"][2025]
    variants = sorted(v["tonnes"] for v in b25["variants"])
    pc = R["prodcom"]
    unw_pc = pc["24453041"]["EU27"]
    re_pc = pc["24453097"]["EU27"]
    re22 = float(re_pc["2022"]["kg"])
    re_val22 = float(re_pc["2022"]["value_eur"])
    re_de = pc["24453097"]["DE"]["2022"]
    rhen = inp["rhenium"]
    scrap25 = scrap_us_share(R, "2025")
    scrap19 = scrap_us_share(R, "2019")
    plants = [p for p in inp["plants_eu"] if p["capacity_kt"]]
    melt_total = sum(p["capacity_kt"] for p in plants)
    ee_pc = pc["24453042"]["EE"]
    trade_year, trade_rows = baci_rows(R)
    us = inp["us_sponge"]
    v = {
        "title": escape(TITLE), "deck": escape(DECK), "date": VERSION, "date_text": VERSION_TEXT,
        # sponge
        "world_sum_25": kt(sp["sum"][2025], 1), "china_25": kt(sp["output"][2025]["China"], 0),
        "china_share_25": pct(sp["share"][2025]["China"], 1), "china_share_19": pct(sp["share"][2019]["China"], 1),
        "hhi_out_19": f"{sp['hhi'][2019]:,.0f}", "hhi_out_23": f"{sp['hhi'][2023]:,.0f}", "hhi_out_25": f"{sp['hhi'][2025]:,.0f}",
        "hhi_cap_23": f"{sp['cap_hhi'][2023]:,.0f}", "cap_sum_23": kt(sp["cap_sum"][2023], 1),
        "cap_sum_25": kt(sp["cap_sum"][2025], 1),
        "util_cn": pct(sp["util"][2025]["China"]), "util_jp": pct(sp["util"][2025]["Japan"]),
        "util_ru": pct(sp["util"][2025]["Russia"]), "util_kz": pct(sp["util"][2025]["Kazakhstan"]),
        "util_sa": pct(sp["util"][2025]["Saudi Arabia"]), "util_ru_23": pct(sp["util"][2023]["Russia"]),
        "util_all_25": pct(sp["sum"][2025] / sp["cap_sum"][2025]),
        "sponge_rows": sponge_table(R), "sponge_years": "".join(f'<th scope="col" class="n">{y}</th>' for y in sp["years"]),
        "chart_sponge": chart_sponge(R),
        "henderson": f"{us['henderson_capacity_t']:,}", "henderson_year": us["henderson_idle_since"],
        "usgs_revision": escape(us["revision_note"]),
        # grade split
        "jrc_all": jrc["all_qualities_kt"], "jrc_av": jrc["aviation_grade_kt"],
        "three_kt": f"{g['three_kt']:.1f}", "china_av_kt": f"{g['china_kt']:.1f}",
        "china_av_pct": f"{g['implied_pct']['China']:.0f}%", "hhi_av_printed": f"{g['aviation_hhi_printed']:,.0f}",
        "jrc_china_rule": escape(jrc["china_rule"]), "jrc_share_text": escape(jrc["aviation_share_text"]),
        "grade_rows": grade_table(R),
        "cert_25": kt(sp["certified"][2025], 1), "cert_19": kt(sp["certified"][2019], 1),
        "cert_share_25": pct(sp["certified_share"][2025], 1), "cert_share_19": pct(sp["certified_share"][2019], 1),
        "cert_hhi_25": f"{sp['certified_hhi'][2025]:,.0f}", "cert_no_ru_25": kt(sp["certified_no_ru"][2025], 1),
        "cert_no_ru_hhi_25": f"{sp['certified_no_ru_hhi'][2025]:,.0f}", "certified_rows": certified_table(R),
        "q_s232": quote(R, "s232_certified"), "q_tswg": quote(R, "tswg_qualified"), "q_tswg_lead": quote(R, "tswg_lead_time"),
        "q_jrc_qualified": quote(R, "jrc_qualified"), "q_jrc_saudi": quote(R, "jrc_saudi"), "q_jrc_box1": quote(R, "jrc_box1"),
        "q_ati22": quote(R, "ati_2022"), "q_ati25": quote(R, "ati_2025"),
        "us_imp_25": f"{us['us_imports_2025_t']:,}", "us_jp_25": f"{us['us_import_shares_2025_jan_jul_pct']['Japan']}%",
        "us_kz_25": f"{us['us_import_shares_2025_jan_jul_pct']['Kazakhstan']}%",
        "us_sa_25": f"{us['us_import_shares_2025_jan_jul_pct']['Saudi Arabia']}%", "us_2124": ", ".join(f"{k} {v}%" for k, v in us["us_import_shares_2021_24_pct"].items()),
        # imports
        "lines_rows": lines_table(R), "unw_25": t(imp(R, UNWROUGHT, 2025)), "unw_19": t(imp(R, UNWROUGHT, 2019)),
        "unw_21": t(imp(R, UNWROUGHT, 2021)), "bars_25": t(imp(R, BARS, 2025)), "plate_25": t(imp(R, PLATE, 2025)),
        "art_25": t(imp(R, ARTICLES, 2025)), "mill_25": t(mill_2025), "scrap_exp_25": t(exp(R, SCRAP, 2025)),
        "scrap_imp_25": t(imp(R, SCRAP, 2025)), "scrap_exp_19": t(exp(R, SCRAP, 2019)),
        "scrap_us_25": pct(scrap25), "scrap_us_19": pct(scrap19),
        "top5_unw": top5, "unw_origin_rows": unwrought_origin_table(R), "mill_origin_rows": mill_origin_table(R),
        "uv_jp": f"{uv['JP']:,.1f}", "uv_cn": f"{uv['CN']:,.1f}", "uv_kz": f"{uv['KZ']:,.1f}", "uv_sa": f"{uv['SA']:,.1f}",
        "uv_us": f"{uv['US']:,.1f}", "uv_gb": f"{uv['GB']:,.1f}", "uv_ru": f"{uv['RU']:,.1f}",
        "bars_us": pct(share_of(R, BARS, 2025, "US"), 1), "plate_us": pct(share_of(R, PLATE, 2025, "US"), 1),
        "bars_cn": pct(share_of(R, BARS, 2025, "CN"), 1), "plate_cn": pct(share_of(R, PLATE, 2025, "CN"), 1),
        "bars_ru": pct(share_of(R, BARS, 2025, "RU"), 1), "plate_ru": pct(share_of(R, PLATE, 2025, "RU"), 1),
        "importer_rows": importer_rows, "fr_unw_25": t(ext_imp["FR"]["2025"]), "ee_unw_25": t(ext_imp["EE"]["2025"]),
        "ee_unw_19": t(ext_imp["EE"]["2019"]),
        "ee_unw_sa_25": t(R["importers"][(UNWROUGHT, "SA")]["EE"]["2025"]),
        "ee_scrap_ru_23": t(R["importers"][(SCRAP, "RU")]["EE"]["2023"]),
        "ee_scrap_ru_24": t(R["importers"][(SCRAP, "RU")]["EE"]["2024"]),
        "ee_scrap_ru_25": t(R["importers"][(SCRAP, "RU")]["EE"]["2025"]),
        "ee_wrought_23": t(float(ee_pc["2023"]["kg"])), "ee_wrought_24": t(float(ee_pc["2024"]["kg"])),
        "ee_wrought_25": t(float(ee_pc["2025"]["kg"])),
        # europe
        "plants_rows": plants_table(R), "melt_total": f"{melt_total:.1f}",
        "wr_eu_25": t(wrought(R, "EU27", 2025)), "wr_eu_24": t(wrought(R, "EU27", 2024)),
        "wr_fr_25": t(wrought(R, "FR", 2025)), "wr_fr_share_25": pct(wrought(R, "FR", 2025) / wrought(R, "EU27", 2025)),
        "prodcom_rows": prodcom_table(R), "prodcom_old_rows": prodcom_old_table(R),
        "pc_old_19": t(float(pc["24453043"]["EU27"]["2019"]["kg"])), "pc_old_21": t(float(pc["24453043"]["EU27"]["2021"]["kg"])),
        "jrc_17": inp["jrc_eu_products"]["eu_all_products_2019_kt"], "jrc_8": inp["jrc_eu_products"]["eu_all_products_2021_kt"],
        "unw_pc_22": t(float(unw_pc["2022"]["kg"])), "unw_pc_25": t(float(unw_pc["2025"]["kg"])),
        "q_jrc_no_sponge": quote(R, "jrc_no_sponge"), "q_jrc_box3": quote(R, "jrc_box3"), "q_jrc_buyback": quote(R, "jrc_buyback"),
        "q_jrc_note5": escape(inp["jrc_melting"]["note5"]), "jrc_aero_melt": inp["jrc_melting"]["aerospace_melting_2020_kt"],
        "jrc_aero_solid": inp["jrc_melting"]["aerospace_solid_products_kt"],
        "q_uktmp_sales": quote(R, "uktmp_sales"), "q_uktmp_plant": quote(R, "uktmp_new_plant"), "q_eib": quote(R, "eib_ecotitanium"),
        # parameters
        "q_timet_weights": quote(R, "timet_weights"), "q_timet_maturity": quote(R, "timet_maturity"),
        "q_boeing_q21": quote(R, "boeing_qualification_2021"), "q_boeing_q25": quote(R, "boeing_qualification_2025"),
        "q_jrc_months": quote(R, "jrc_certification_months"), "q_jrc_stocks": quote(R, "jrc_stocks"),
        # episode
        "chart_russia": chart_russia(R), "windows_rows": windows_table(R),
        "window_heads": "".join(f'<th scope="col" class="n">{label}</th>' for _, label, *_ in WINDOWS),
        "drop_unw": f"{100 * drop[UNWROUGHT]:.0f}%", "drop_bars": f"{100 * drop[BARS]:.0f}%",
        "drop_plate": f"{100 * drop[PLATE]:.0f}%", "rise_art": f"{100 * drop[ARTICLES]:.0f}%", "fall_bars": f"{-100 * drop[BARS]:.0f}%", "fall_plate": f"{-100 * drop[PLATE]:.0f}%",
        "ru_unw_pre": f"{w[UNWROUGHT]['pre']['ru_t_month']:,.0f}", "ru_unw_25": f"{w[UNWROUGHT]['y25']['ru_t_month']:,.0f}",
        "ru_unw_share_pre": pct(w[UNWROUGHT]["pre"]["ru_share"], 1), "ru_unw_share_25": pct(w[UNWROUGHT]["y25"]["ru_share"], 1),
        "ru_plate_pre": f"{w[PLATE]['pre']['ru_t_month']:,.0f}",
        "peak_month": {"2022-03": "March 2022"}.get(peak_month, peak_month),
        "peak_plate": f"{plate_ru[peak_month] / 1000:,.0f}", "peak_unw": f"{unw_ru[peak_month] / 1000:,.0f}",
        "peak_bars": f"{bars_ru[peak_month] / 1000:,.0f}",
        "ru_scrap_25": f"{w[SCRAP]['y25']['ru_t_month']:,.0f}", "ru_scrap_26": f"{w[SCRAP]['y26']['ru_t_month']:,.0f}",
        "replacement_rows": replacement_table(R), "member_rows": member_russia_table(R),
        "fr_plate_19": t(fr[(PLATE, "RU")]["FR"]["2019"]), "fr_plate_25": t(fr[(PLATE, "RU")]["FR"]["2025"]),
        "fr_art_19": t(fr[(ARTICLES, "RU")]["FR"]["2019"]), "fr_art_25": t(fr[(ARTICLES, "RU")]["FR"]["2025"]),
        "de_plate_19": t(fr[(PLATE, "RU")]["DE"]["2019"]), "de_plate_25": t(fr[(PLATE, "RU")]["DE"]["2025"]),
        "de_bars_19": t(fr[(BARS, "RU")]["DE"]["2019"]), "de_bars_25": t(fr[(BARS, "RU")]["DE"]["2025"]),
        "sa_unw_25": t(kg_of(R, UNWROUGHT, "2025", "SA")), "jp_unw_19": t(kg_of(R, UNWROUGHT, "2019", "JP")),
        "jp_unw_25": t(kg_of(R, UNWROUGHT, "2025", "JP")), "cn_unw_19": t(kg_of(R, UNWROUGHT, "2019", "CN")),
        "cn_unw_25": t(kg_of(R, UNWROUGHT, "2025", "CN")), "kz_unw_19": t(kg_of(R, UNWROUGHT, "2019", "KZ")),
        "kz_unw_25": t(kg_of(R, UNWROUGHT, "2025", "KZ")), "kz_unw_24": t(kg_of(R, UNWROUGHT, "2024", "KZ")),
        "events_rows": events_table(R),
        "q_boeing_suspended": quote(R, "boeing_suspended"), "q_airbus": quote(R, "airbus_russia"),
        "q_embraer": quote(R, "embraer"), "q_jrc_exempt": quote(R, "jrc_exempt"), "q_jrc_ukraine": quote(R, "jrc_ukraine"), "q_jrc_unabated": quote(R, "jrc_unabated"),
        "q_eu_derog": quote(R, "eu_derogation_2022"), "q_eu_trans": quote(R, "eu_transactions"),
        # demand
        "buy_rows": buy_table(R), "buy_series_rows": buy_series_table(R), "ge_rows": ge_table(R),
        "buy_25": kt(b25["central_t"], 1), "buy_low": kt(variants[0], 1), "buy_high": kt(b25["central_t"], 1),
        "buy_var_787": kt(next(x["tonnes"] for x in b25["variants"] if x["label"].startswith("787")), 1),
        "buy_var_a350": kt(next(x["tonnes"] for x in b25["variants"] if x["label"].startswith("A350")), 1),
        "airbus_25": f'{R["deliveries"]["Airbus"][2025]:,}', "boeing_25": f'{R["deliveries"]["Boeing"][2025]:,}',
        "uncovered": ", ".join(f'{u["key"].split("|")[0]} {u["key"].split("|")[1]} ({u["deliveries"]})' for u in b25["uncovered"]),
        "jrc_av_shares": ", ".join(f"{c} {s}%" for c, s in jrc["aviation_grade_shares_pct"].items()),
        "hhi_all_printed": f"{hhi(list(jrc['all_quality_shares_pct'].values()) + [100 - sum(jrc['all_quality_shares_pct'].values())]):,.0f}",
        "china_series_years": str(len(R["baci"]["series"]["810820"])),
        "ge_2020_printed": f"{ge_printed_2020(R):,}",
        "jb_grounded": inp["jetblue_case"]["aircraft_grounded_reported"],
        "jb_days": inp["jetblue_case"]["projected_shop_visit_days"],
        "lines_head": thead(["CN line", "What it holds", "Imports 2019", "Imports 2021", "Imports 2025", "Exports 2025",
                             "EUR/kg, imports 2025"], numeric_from=2),
        "world_growth": pct(sp["sum"][2025] / sp["sum"][2019] - 1),
        "ee_scrap_share_24": pct(R["importers"][(SCRAP, "RU")]["EE"]["2024"] / (w[SCRAP]["y24"]["ru_t_month"] * 12000)),
        "ee_scrap_share_25": pct(R["importers"][(SCRAP, "RU")]["EE"]["2025"] / (w[SCRAP]["y25"]["ru_t_month"] * 12000)),
        "weights_rows": "\n".join(row([escape(k), f"{w:,}"]) for k, w in inp["titanium_buy_weight_t"]["weights"].items()),
        "buy_21": kt(R["buy"][2021]["central_t"], 1),
        "buy_airbus_25": kt(buy_by_maker(R, 2025, "Airbus"), 1), "buy_boeing_25": kt(buy_by_maker(R, 2025, "Boeing"), 1),
        "us_sponge_uv": f"{us['us_sponge_customs_value_2025_musd'] * 1e6 / us['us_imports_2025_t'] / 1000:,.1f}",
        "re_imp_uv_22": f"{R['totals'][(RHENIUM, 'import')]['2022']['eur'] / R['totals'][(RHENIUM, 'import')]['2022']['kg']:,.0f}",
        # rhenium
        "re_world": rhen["world_t"], "re_chile": rhen["chile_t"], "re_chile_share": pct(rhen["chile_t"] / rhen["world_t"]),
        "re_secondary": "–".join(str(x) for x in rhen["secondary_t_range"]), "re_year": rhen["year"],
        "re_price_22": f"{rhen['metal_price_usd_kg_2022']:,}", "re_price_25": f"{rhen['metal_price_usd_kg_2025']:,}",
        "re_imp_25": t(imp(R, RHENIUM, 2025), 1), "re_exp_25": t(exp(R, RHENIUM, 2025), 1),
        "re_pc_22": t(re22), "re_pc_24": t(float(re_pc["2024"]["kg"])), "re_pc_uv": f"{re_val22 / re22:,.0f}", "re_pc_25": t(float(re_pc["2025"]["kg"])),
        "re_de_22": f'{float(re_de["kg"]) / 1000:,.1f}', "re_de_val22": f'{float(re_de["value_eur"]) / 1e6:,.1f}',
        "re_de_uv": f'{float(re_de["value_eur"]) / float(re_de["kg"]):,.0f}',
        # appendix and sources
        "trade_year": trade_year, "trade_rows": trade_rows,
        "filed_followup": (HERE / "filed_followup_2026-11-25.html.in").read_text(encoding="utf-8"),
    }
    for key in inp["sources"]:
        v[f"src_{key}"] = src(R, key)
    v["source_items"] = "\n".join(f'    <li>{src(R, key)} ({escape(s["vintage"])})</li>' for key, s in inp["sources"].items())
    return v


def chokepoint(R):
    sp = R["sponge"]
    return {
        "product": "Civil aircraft",
        "stage": "Qualified engine parts and supply",
        "mechanism": "capability",
        "physics": ("Rotating engine parts need premium-quality titanium sponge from qualified plants; the sources that "
                    "name qualified producers name Japan, Russia and Kazakhstan. Qualifying a new source can take a year "
                    "or more (Boeing)."),
        "holder": "Japan, Russia and Kazakhstan (qualified sponge, all grades counted); China (all sponge output)",
        "share": (f"{pct(sp['certified_share'][2025])} of world sponge output in 2025 from the three countries with "
                  f"certified plants (all grades); China {pct(sp['share'][2025]['China'])} of all output (USGS)"),
        "control": "—",
        "conf": "estimate",
        "research": True,
    }


def evidence_json(R):
    sp, g = R["sponge"], R["grade"]
    return {
        "title": "Civil aero-engine supply",
        "h1": TITLE, "deck": DECK, "published": True, "version": VERSION,
        "chokepoint": chokepoint(R),
        "results": {
            "status": "Records (official statistics, legal texts, company filings) and one Modelled demand figure.",
            "sponge_output_t": {str(y): sp["output"][y] for y in sp["years"]},
            "sponge_output_hhi": {str(y): round(sp["hhi"][y]) for y in sp["years"]},
            "sponge_capacity_hhi_2023": round(sp["cap_hhi"][2023]),
            "utilisation_2025": {c: round(u, 3) for c, u in sp["util"][2025].items()},
            "certified_country_output_t": {str(y): sp["certified"][y] for y in sp["years"]},
            "grade_split_rebuilt": {"three_countries_kt": round(g["three_kt"], 1), "china_remainder_kt": round(g["china_kt"], 1),
                                    "implied_pct": {c: round(x, 1) for c, x in g["implied_pct"].items()},
                                    "printed_pct": g["printed_pct"]},
            "russia_windows": R["windows"],
            "modelled_titanium_buy_2025_t": {"central": R["buy"][2025]["central_t"],
                                             "variants": R["buy"][2025]["variants"],
                                             "not_covered": R["buy"][2025]["uncovered"]},
        },
        "sources": R["inputs"]["sources"],
    }


def render(R):
    v = values(R)
    page = Template((HERE / "article.html.in").read_text(encoding="utf-8")).substitute(v)
    stop(re.search(r"\$\{?[a-z_]{3,}", page) is None, "An unfilled $name remains in the page.")
    return page


def build():
    R = evaluate(load())
    (HERE / "aerospace-chain.html").write_text(render(R), encoding="utf-8", newline="\n")
    (OUT / "aerospace_chain.json").write_text(json.dumps(evidence_json(R), ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
