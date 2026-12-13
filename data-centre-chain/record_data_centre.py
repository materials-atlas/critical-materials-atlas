"""Build the data-centre evidence review from the records in this folder.

Reads `evidence_inputs.json`, the tables in `data/`, the world trade extract in `out/` and the
Atlas transformer study in `../out/buildout_study.json`. Writes `data-centre-chain.html` and
`out/data_centre_chain.json`. Every number on the page is computed here from those files, and
the build stops with a plain message when a sentence would no longer match the numbers.
"""
from __future__ import annotations

from calendar import month_abbr, month_name
import csv
from html import escape
import json
from pathlib import Path
from string import Template

from project_readiness import ASSUMPTIONS, evaluate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"
INPUTS = HERE / "evidence_inputs.json"
EVIDENCE = HERE / "out" / "data_centre_chain.json"
TRADE = HERE / "out" / "data_centre_trade.json"
ARTICLE = HERE / "data-centre-chain.html"
TEMPLATE = HERE / "article.html.in"
STUDY = ROOT / "out" / "buildout_study.json"
VERSION = "2026-12-13"
TITLE = "What delays AI data-centre deployment?"
DECK = (
    "An operating data centre needs compatible servers, electrical equipment, firm power "
    "and a completed facility. Which dependency sets the commissioning date varies by project."
)
NAVY, TEAL, AMBER, GREY, INK = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"

NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
    "DK": "Denmark", "EE": "Estonia", "EL": "Greece", "GR": "Greece", "ES": "Spain", "FI": "Finland",
    "FR": "France", "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania",
    "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal",
    "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia",
}
GROUPS = {
    "servers": "Servers and computer boards", "processors": "Processors", "memory": "Memory",
    "storage": "Storage", "network": "Network equipment", "transformers": "Transformers",
    "switchgear": "Switchgear and boards", "ups": "Power conversion (uninterruptible power has no line)",
    "batteries": "Batteries", "generators": "Diesel generating sets", "cooling": "Cooling",
}

# Kept from the review of 24 November 2026 (world and US electricity estimates, trade appendix).
OLD_SOURCES = {
    "iea_update": {"title": "IEA, Key Questions on Energy and AI", "year": 2026,
                   "url": "https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary"},
    "iea_demand": {"title": "IEA, Energy and AI, energy demand", "year": 2025,
                   "url": "https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai"},
    "iea_grid": {"title": "IEA, Energy and AI, grid connection risks", "year": 2025,
                 "url": "https://www.iea.org/reports/energy-and-ai/ai-and-energy-security"},
    "doe_lbnl": {"title": "Berkeley Lab, US Data Center Energy Usage Report", "year": 2024,
                 "url": "https://eta-publications.lbl.gov/publications/2024-lbnl-data-center-energy-usage-report"},
    "doe_transformers": {"title": "US DOE, Large Power Transformer Resilience", "year": 2024,
                         "url": "https://www.energy.gov/sites/default/files/2024-10/EXEC-2022-001242%20-%20Large%20Power%20Transformer%20Resilience%20Report%207-10-24.pdf"},
    "grid_trade": {"title": "Atlas research note on transformers and electrical steel", "year": 2026, "url": "../grid-trade"},
    "buildout": {"title": "Atlas AI build-out in customs data", "year": 2026, "url": "../ai-buildout"},
    "baci": {"title": "CEPII BACI V202601, based on UN Comtrade", "year": 2026,
             "url": "https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/baci_webpage.html"},
    "tva": {"title": "TVA board minutes, additional firm power for a Memphis load", "year": 2026,
            "url": "https://tva-azr-eastus-cdn-ep-tvawcm-prd.azureedge.net/cdn-tvawcma/docs/default-source/about-tva/board-of-directors/february-11--2026/february-11-2026-board-meeting-minutes.pdf?sfvrsn=1658d52d_1#page=8"},
    "planning": {"title": "Woodlands Park appeal decision and inspector report", "year": 2025,
                 "url": "https://acp.planninginspectorate.gov.uk/ViewDocument.aspx?fileid=63029892"},
    "hts_processors": {"title": "US International Trade Commission, Harmonized Tariff Schedule, subheading 8542.31.00, 2026 Revision 24",
                       "year": 2026, "url": "https://hts.usitc.gov/search?query=8542.31"},
    "hts_change_2024": {"title": "US International Trade Commission, Harmonized Tariff Schedule, 2024 Revision 4, Change Record",
                        "year": 2024, "url": "https://hts.usitc.gov/reststop/file?release=2024HTSRev4&filename=Change%20Record"},
    "cn_2025": {"title": "Commission Implementing Regulation (EU) 2024/2522, Combined Nomenclature for 2025, codes 8471 50 00 and 8542 31",
                "year": 2024, "url": "https://eur-lex.europa.eu/eli/reg_impl/2024/2522/oj"},
}
TRADE_BOUNDARIES = {
    "847150": "Includes servers and other processing units. Customs data do not identify data-centre buyers.",
    "854231": ("Broad chip category. Coverage starts in 2017 in this extract. The six-digit code does not separate "
               "AI accelerators from other processors and controllers."),
}
PROCESSOR_LINES = {
    "hs6": "8542.31",
    "eu_split_by_processor_type": False,
    "us_gpu_line": {"code": "8542.31.00.40", "text": "Graphics processing units (GPUs)", "unit": "number",
                    "parent": "Processors (including microprocessors)", "established": "2024-07-01",
                    "change_record": "8542.31.0040 Established July 1, 2024 484(f)"},
    "us_figures_on_this_page": False,
}
WITHDRAWN_BOUNDARY_WORDING = "cannot isolate AI accelerators"
LEAD_LABELS = {
    "25": "Power transformers, 245 to 420 kV", "28": "High-voltage circuit breakers, 245 to 420 kV",
    "18": "Large power transformers", "0": "Large power transformers, 100 MVA and above",
    "3": "Distribution transformers, 2024", "4": "Distribution transformers, 2019",
    "11": "Bushings and on-load tap changers for large transformers", "38": "Power transformers, average, second quarter of 2025",
    "39": "Switchgear, average, second quarter of 2025", "48": "Uninterruptible power, power distribution and cooling: window in which most of the backlog is to ship (maker's statement)",
    "54": "Data-centre generator sets: demand horizon (maker's statement)",
}


def join_names(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def statement_date(text):
    import re
    if re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", text):
        return date_text(text)
    match = re.fullmatch(r"(\d{4}-\d{2}) \((.*)\)", text)
    return f"{date_text(match.group(1))} ({match.group(2)})" if match else text


def country(name):
    return {"Korea, Republic of": "South Korea", "Viet Nam": "Vietnam"}.get(name, name.split(" (")[0])
ENERGY = [
    {"scope": "United States", "period": "2014", "twh": 60, "kind": "Historical estimate", "source": "doe_lbnl"},
    {"scope": "United States", "period": "2023", "twh": 176, "kind": "Historical estimate", "source": "doe_lbnl"},
    {"scope": "United States", "period": "2028", "twh": [325, 580], "kind": "Scenario range", "source": "doe_lbnl"},
    {"scope": "World", "period": "2025", "twh": 485, "kind": "Estimated base year", "source": "iea_update"},
    {"scope": "World", "period": "2030", "twh": 950, "kind": "Central projection", "source": "iea_update"},
]


def stop(message):
    raise SystemExit(f"data-centre page: {message}")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(name):
    with (DATA / name).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def num(value, digits=0):
    return f"{value:,.{digits}f}"


def pct(part, whole, digits=0):
    return f"{100 * part / whole:.{digits}f}%"


def billions(eur):
    return f"{eur / 1e9:,.1f}"


def millions(eur):
    return f"{eur / 1e6:,.0f}"


def date_text(iso):
    parts = iso.split("-")
    if len(parts) == 3:
        return f"{int(parts[2])} {month_name[int(parts[1])]} {parts[0]}"
    if len(parts) == 2:
        return f"{month_name[int(parts[1])]} {parts[0]}"
    return iso


# --------------------------------------------------------------------------- evaluation
def ireland(inputs):
    rows = read_csv("ireland_cso.csv")
    years = [int(r["year"]) for r in rows]
    gwh = [int(r["data_centres_gwh"]) for r in rows]
    if years != list(range(2015, 2026)):
        stop("the CSO series no longer runs from 2015 to 2025")
    if any(b <= a for a, b in zip(gwh, gwh[1:])):
        stop("the CSO series no longer rises every year, as the page says")
    for r in rows:
        computed = 100 * int(r["data_centres_gwh"]) / int(r["all_metered_gwh"])
        if abs(computed - int(r["share_published_pct"])) > 0.5:
            stop(f"the CSO share for {r['year']} does not match its GWh figures")
    first, last = rows[0], rows[-1]
    return {"rows": rows, "gwh_2015": gwh[0], "gwh_2025": gwh[-1], "share_2015": int(first["share_published_pct"]),
            "share_2025": int(last["share_published_pct"]), "multiple": gwh[-1] / gwh[0],
            "gwh_2019": gwh[years.index(2019)]}


def member_states(inputs):
    figures = inputs["figures"]
    elec = {}
    for r in read_csv("eurostat_dc_electricity.csv"):
        if r["year"] == "2024":
            elec[r["member_state"]] = (float(r["gwh"]) if r["gwh"] else None, r["flag"])
    capacity = figures["capacity_mw_2025_ia"]["values"]
    pue = figures["eu_reporting"]["pue_by_member_state_chart_labels"]
    rows = []
    for code in sorted(set(capacity) | set(elec), key=lambda c: -(elec.get(c, (0, ""))[0] or 0)):
        gwh, flag = elec.get(code, (None, "no value"))
        p = pue.get(code)
        rows.append({"code": code, "name": NAMES[code], "gwh": gwh, "flag": flag, "mw": capacity.get(code),
                     "pue": p[0] if p else None, "pue_three": p[1] if p else None})
    with_value = [r for r in rows if r["gwh"] is not None]
    confidential = sorted(r["name"] for r in rows if r["flag"] == "C")
    missing = sorted(r["name"] for r in rows if r["gwh"] is None and r["flag"] != "C")
    total_gwh = sum(r["gwh"] for r in with_value)
    if rows[0]["code"] != "DE" or rows[1]["code"] != "IE":
        stop("Germany and Ireland are no longer the two largest users in the Eurostat table")
    mw_total = sum(capacity.values())
    if not 12000 <= mw_total <= figures["capacity_mw_2025_ia"]["total_gw_text"] * 1000:
        stop("the member-state capacities no longer sum to about the 12.4 GW the impact assessment states")
    three = {c: v[0] for c, v in pue.items() if v[1]}
    below = sorted(NAMES[c] for c, v in three.items() if v < inputs["figures"]["pue_practice"][3]["value"])
    lo, hi = min(three.values()), max(three.values())
    if (lo, hi) != tuple(figures["eu_reporting"]["pue_range"]):
        stop("the national PUE range no longer matches the Commission's 1.15 to 1.66")
    return {"rows": rows, "with_value": len(with_value), "total_gwh": total_gwh, "confidential": confidential,
            "missing": missing, "mw_total": mw_total, "pue_below_assumed": below, "pue_three_count": len(three)}


def imports(inputs):
    lines = load(DATA / "lines.json")["lines"]
    data = load(DATA / "eu_imports.json")["lines"]
    if {l["code"] for l in lines} != set(data):
        stop("the import tables and the list of customs lines disagree")
    rows = []
    for line in lines:
        rec = data[line["code"]]
        y25, y22 = rec["years"].get("2025"), rec["years"].get("2022")
        rows.append({"line": line, "rec": rec, "y25": y25, "y22": y22})
    pu = data["84715000"]
    y = pu["years"]
    unit = {k: y[k]["eur"] / y[k]["su"] for k in ("2022", "2025")}
    months = sorted(pu["monthly"])
    last12 = sum(pu["monthly"][m] for m in months[-12:])
    prior12 = sum(pu["monthly"][m] for m in months[-24:-12])
    nl = pu["members"][0]
    if nl["importer"] != "NL":
        stop("the Netherlands is no longer the largest importer of processing units")
    origins = [o["origin"] for o in y["2025"]["origins"][:4]]
    if origins[:3] != ["US", "MX", "CN"]:
        stop("the three leading origins of processing units in 2025 changed")
    if not last12 > 2 * prior12:
        stop("imports of processing units in the latest twelve months are no longer more than twice the twelve before")
    # transformers above 10 MVA against PRODCOM sold production
    prod = load(DATA / "prodcom.json")["codes"]
    bands = [("85042100", ["27114120"], "Up to 650 kVA"), ("85042210+85042290", ["27114150"], "650 kVA to 10 MVA"),
             ("85042300", ["27114180"], "Above 10 MVA")]
    tf = []
    for codes, pcodes, label in bands:
        ids = codes.split("+")
        imp = sum(data[c]["years"]["2025"]["eur"] for c in ids)
        imp22 = sum(data[c]["years"]["2022"]["eur"] for c in ids)
        cn = sum(data[c]["years"]["2025"]["china"]["eur"] for c in ids)
        su = sum(data[c]["years"]["2025"]["su"] for c in ids)
        exp = sum(data[c]["exports"]["2025"]["eur"] for c in ids)
        p = prod[pcodes[0]]["years"]["2025"]
        kg = sum(data[c]["years"]["2025"]["kg"] for c in ids)
        tf.append({"label": label, "codes": ids, "imp": imp, "imp22": imp22, "cn": cn, "su": su, "exp": exp, "kg": kg,
                   "prod": p["value_eur"], "prod_flag": p["value_flag"], "prod_units": p["quantity"]})
    top = tf[2]
    if not top["prod"] > top["imp"]:
        stop("EU sold production of transformers above 10 MVA is no longer larger than imports")
    if not top["cn"] / top["imp"] > 0.5:
        stop("Chinese declared origin is no longer more than half of transformer imports above 10 MVA")
    return {"rows": rows, "unit": unit, "months": months, "last12": last12, "prior12": prior12,
            "pu": pu, "nl_share": nl["eur"] / y["2025"]["eur"], "transformers": tf,
            "pu_prod_2025": prod["26201500"]["years"]["2025"]}


def lead_times(inputs):
    rows = read_csv("lead_times.csv")
    months = []
    for r in rows:
        factor = 1 if r["unit"] == "months" else 12 / 52.18
        low = float(r["lead_time_low"]) * factor if r["lead_time_low"] else None
        high = float(r["lead_time_high"]) * factor if r["lead_time_high"] else None
        months.append({**r, "low_m": low, "high_m": high})
    power = [m for m in months if m["row"] in ("25", "18", "0", "38")]
    shortest = min(min(x for x in (m["low_m"], m["high_m"]) if x) for m in power)
    assumed = next(a for a in load(ASSUMPTIONS)["activities"] if a["id"] == "transformer")["months"]
    if not assumed < shortest:
        stop("the old schedule's transformer duration is no longer below every power-transformer lead time on the page")
    dist = next(m for m in months if m["row"] == "3")
    if not dist["low_m"] <= assumed <= dist["high_m"]:
        stop("the old schedule's 16 months no longer lies inside the US distribution-transformer range")
    return {"rows": months, "shortest_power": shortest, "assumed": assumed}


def waits(inputs, lead):
    out = []
    for w in inputs["figures"]["waits"]:
        if "low_months" in w:
            out.append({**w, "low": w["low_months"], "high": w["high_months"] or w["low_months"], "computed": False})
        else:
            year, month = (int(x) for x in w["from"].split("-"))
            months = (w["to_year"] - year) * 12 + (1 - month)
            out.append({**w, "low": months, "high": months, "computed": True})
    grid = [w for w in out if w["computed"]]
    equipment = [w for w in out if not w["computed"]]
    if not min(w["low"] for w in grid) > max(w["high"] for w in equipment):
        stop("a grid wait in the illustration is no longer longer than every equipment lead time")
    return out


def queues(inputs):
    f = inputs["figures"]
    se = f["sweden_queue"]
    if se["data_centres"] + se["industry"] + se["storage"] + se["other_use"] != se["total_use"]:
        stop("the Swedish queue no longer adds up")
    return {"se_share": se["data_centres"] / se["total_use"]}


def lead_text(r):
    low, high, unit = r["lead_time_low"], r["lead_time_high"], r["unit"]
    if low and high and low != high:
        return f"{low} to {high} {unit}"
    if high and not low:
        return f"up to {high} {unit}"
    if "at least" in r["quote"]:
        return f"at least {low} {unit}"
    return f"{low} {unit}"


def literal_checks(inputs):
    """Figures typed in the template's sentences, checked against the transcribed sources."""
    q = {x["id"]: x["text"] for x in inputs["quotes"]}
    src = inputs["sources"]
    lead = {r["row"]: r for r in read_csv("lead_times.csv")}
    old = load(ASSUMPTIONS)["project"]
    checks = [
        ("equivalent to or greater than their demand" in q["cru_criterion_generation"], "the Irish 2021 criterion"),
        (src["cru_21_124"]["date"] == "2021-11-23", "the date of CRU/21/124"),
        (src["eirgrid_constrained_2026"]["date"] == "2026-05-20", "the date of EirGrid's constrained-area overview"),
        ("670 MVA tot 2030" in q["nl_amsterdam_cap"], "Amsterdam's 670 MVA cap"),
        ("30 juni 2027" in q["se_pause"], "the end of the Swedish pause"),
        (src["dk_energinet"]["date"] == "2026-11-30", "the date of Energinet's statement"),
        ("at least 36 months" in lead["25"]["quote"] and lead["25"]["statement_date"] == "2026-10-30", "the ENTSO-E transformer lead time"),
        (lead["38"]["lead_time_low"] == "128" and lead["38"]["unit"] == "weeks", "the 128-week power-transformer figure"),
        (inputs["figures"]["pue_practice"][3]["value"] == old["design_pue"] == 1.25, "the earlier assumed PUE of 1.25"),
        (old["it_load_mw"] == 100, "the earlier 100 MW phase"),
        ([r["drawn_share_pct"] for r in inputs["figures"]["ireland_contracted"]["rows"][:2]] == [30, 34], "EirGrid's 30% and 34%"),
        (inputs["figures"]["germany_register"]["published"] == "2026-08-14", "the date the German register was published"),
    ]
    for ok, what in checks:
        if not ok:
            stop(f"a sentence on the page no longer matches the sources: {what}")


def evaluate_all(inputs):
    literal_checks(inputs)
    return {
        "ireland": ireland(inputs), "members": member_states(inputs), "imports": imports(inputs),
        "lead": lead_times(inputs), "queues": queues(inputs),
    }


# --------------------------------------------------------------------------- charts
def bar_chart(items, label, unit_fmt, colour=TEAL, left=120, width=640, note_colour=None):
    """Horizontal bars; items = [(label, value, colour or None, title)]."""
    peak = max(v for _, v, _, _ in items)
    scale = (width - left - 110) / peak
    parts, y = [], 8
    for name, value, fill, title in items:
        w = max(value * scale, 1)
        parts.append(f'<text x="{left - 8}" y="{y + 13}" text-anchor="end" fill="{INK}">{escape(name)}</text>'
                     f'<rect x="{left}" y="{y}" width="{w:.1f}" height="18" rx="3" fill="{fill or colour}">'
                     f'<title>{escape(title)}</title></rect>'
                     f'<text x="{left + w + 6:.1f}" y="{y + 13}" fill="{INK}">{escape(unit_fmt(value))}</text>')
        y += 28
    return (f'<svg viewBox="0 0 {width} {y + 4}" role="img" aria-label="{escape(label, quote=True)}" '
            f'style="font-family:Inter,system-ui,Segoe UI,Arial,sans-serif;font-size:12px">{"".join(parts)}</svg>')


def ireland_chart(ie):
    items = [(r["year"], int(r["data_centres_gwh"]), TEAL if r["year"] != "2025" else NAVY,
              f'{r["year"]}: {int(r["data_centres_gwh"]):,} GWh, {r["share_published_pct"]}% of metered electricity')
             for r in ie["rows"]]
    def fmt(v):
        share = next(r["share_published_pct"] for r in ie["rows"] if int(r["data_centres_gwh"]) == v)
        return f"{v:,} GWh ({share}%)"
    return bar_chart(items, "Metered electricity used by data centres in Ireland, 2015 to 2025, GWh", fmt, left=60)


def monthly_chart(months, values):
    width, height, left, bottom, top = 640, 260, 54, 226, 24
    peak = max(values)
    step = 500_000_000
    ceiling = (int(peak // step) + 1) * step
    xstep = (width - left - 60) / (len(months) - 1)
    ys = lambda v: bottom - (bottom - top) * v / ceiling
    parts = []
    tick = 0
    while tick <= ceiling:
        parts.append(f'<line x1="{left}" y1="{ys(tick):.1f}" x2="{width - 50}" y2="{ys(tick):.1f}" stroke="{GREY}" stroke-width="0.6"/>'
                     f'<text x="{left - 6}" y="{ys(tick) + 4:.1f}" text-anchor="end" fill="{INK}">{tick / 1e9:.1f}</text>')
        tick += step * 2 if ceiling > 3e9 else step
    parts.append(f'<text x="4" y="14" fill="{INK}">EUR billion a month</text>')
    points = []
    for i, (m, v) in enumerate(zip(months, values)):
        x = left + i * xstep
        points.append(f"{x:.1f},{ys(v):.1f}")
        year, mon = m.split("-")
        if mon == "01":
            parts.append(f'<line x1="{x:.1f}" y1="{bottom}" x2="{x:.1f}" y2="{bottom + 5}" stroke="{INK}" stroke-width="0.8"/>'
                         f'<text x="{x + 3:.1f}" y="{bottom + 20}" fill="{INK}">{year}</text>')
    parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{TEAL}" stroke-width="1.8"/>')
    for i, (m, v) in enumerate(zip(months, values)):
        x = left + i * xstep
        year, mon = m.split("-")
        parts.append(f'<circle cx="{x:.1f}" cy="{ys(v):.1f}" r="2.2" fill="{TEAL}"><title>{month_abbr[int(mon)]} {year}: EUR {v / 1e9:,.2f} billion</title></circle>')
    x_last = left + (len(months) - 1) * xstep
    parts.append(f'<text x="{x_last + 6:.1f}" y="{ys(values[-1]) + 4:.1f}" fill="{TEAL}">{values[-1] / 1e9:,.2f}</text>')
    return (f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="EU imports from outside the EU under CN 8471 50 00 by month, EUR billion" '
            f'style="font-family:Inter,system-ui,Segoe UI,Arial,sans-serif;font-size:11.5px">{"".join(parts)}</svg>')


def waits_chart(items):
    width, left = 640, 250
    peak = max(w["high"] for w in items)
    scale = (width - left - 80) / peak
    parts, y = [], 8
    for w in items:
        fill = NAVY if w["computed"] else TEAL
        x0 = left + w["low"] * scale if w["high"] != w["low"] else left
        if w["computed"]:
            label = f'{w["low"]:.0f} months'
            title = f'{w["gate"]}: {w["low"]:.0f} months from {date_text(w["from"])} to 1 January {w["to_year"]} (Modelled)'
            parts.append(f'<rect x="{left}" y="{y}" width="{w["low"] * scale:.1f}" height="18" rx="3" fill="{fill}"><title>{escape(title)}</title></rect>')
            end = left + w["low"] * scale
        else:
            label = f'{w["low"]:.0f} months' if w["high"] == w["low"] else f'{w["low"]:.0f} to {w["high"]:.0f} months'
            if "at least" in w["kind"]:
                label = "at least " + label
            title = f'{w["gate"]}: {label}, {w["kind"]}'
            parts.append(f'<rect x="{left}" y="{y}" width="{w["low"] * scale:.1f}" height="18" rx="3" fill="{fill}"><title>{escape(title)}</title></rect>')
            if w["high"] != w["low"]:
                parts.append(f'<line x1="{left + w["low"] * scale:.1f}" y1="{y + 9}" x2="{left + w["high"] * scale:.1f}" y2="{y + 9}" stroke="{AMBER}" stroke-width="2"><title>{escape(title)}</title></line>')
            end = left + w["high"] * scale
        parts.append(f'<text x="{left - 8}" y="{y + 13}" text-anchor="end" fill="{INK}">{escape(w["short"])}</text>'
                     f'<text x="{end + 6:.1f}" y="{y + 13}" fill="{INK}">{escape(label)}</text>')
        y += 28
    return (f'<svg viewBox="0 0 {width} {y + 4}" role="img" aria-label="Published lead times and published grid-connection waits, months" '
            f'style="font-family:Inter,system-ui,Segoe UI,Arial,sans-serif;font-size:11.5px">{"".join(parts)}</svg>')


# --------------------------------------------------------------------------- rendering functions
def table_rows(rows, header_first=True):
    out = []
    for cells in rows:
        first, *rest = cells
        tag = 'th scope="row"' if header_first else "td"
        close = "th" if header_first else "td"
        out.append(f"<tr><{tag}>{first}</{close}>" + "".join(f"<td>{c}</td>" for c in rest) + "</tr>")
    return "\n".join(out)


def link(inputs, key, label=None):
    s = inputs["sources"][key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>'


def quote(inputs, qid, with_translation=True):
    q = next(q for q in inputs["quotes"] if q["id"] == qid)
    text = f"“{escape(q['text'])}”"
    if with_translation and q.get("translation"):
        text += f" (translation: “{escape(q['translation'])}”)"
    return text


def transformer_evidence(study):
    designs = [("Filed comparison: heavy machinery", study["designs"]["B_transformers"]),
               ("Electrical equipment: motors, pumps and compressors", study["checks"]["contaminated_controls"])]
    comparisons = []
    for label, design in designs:
        for key, measure in (("price", "Unit value"), ("volume", "Tonnes")):
            estimate = design[key]["coefs"]["TxP2"]
            comparisons.append({"comparison": label, "measure": measure, "gap_percent": estimate["pct"],
                                "interval_log_points": estimate["ci95_wild_line"], "p": estimate["p_wild_line"]})
    goes = study["checks"]["suppliers_goes_combined"]
    return {"source": "grid_trade", "baseline": "2012–2020", "comparison_period": "2023–2024",
            "filed_pretrend_passed": all(study["checks"]["pretrend_rule"][k]["did_language_allowed"] for k in ("B_price", "B_volume")),
            "comparisons": comparisons,
            "goes_export_share_china": {year: goes[year]["china_share"] for year in ("2019", "2024")}}


def old_link(key, label=None):
    s = OLD_SOURCES[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"] + " (" + str(s["year"]) + ")")}</a>'


def render(inputs, results, trade, study, schedule):
    f = inputs["figures"]
    ie, ms, im, lead = results["ireland"], results["members"], results["imports"], results["lead"]
    s = {}
    s["title"], s["deck"], s["version"] = escape(TITLE), escape(DECK), VERSION
    s["byline_date"] = date_text(VERSION)

    # ----- Ireland
    s["ie_gwh_2025"], s["ie_gwh_2015"] = num(ie["gwh_2025"]), num(ie["gwh_2015"])
    s["ie_share_2025"], s["ie_share_2015"] = ie["share_2025"], ie["share_2015"]
    s["ie_multiple"] = f'{ie["multiple"]:.1f}'
    s["ie_chart"] = ireland_chart(ie)
    s["q_cso_method"] = quote(inputs, "cso_method")
    conn = f["ireland_connections_nov_2021"]["rows"]
    s["ie_conn_rows"] = table_rows([(f'{r["network"]}, {r["region"]}', f'{r["connected"]:,}', f'{r["contracted"]:,}',
                                     f'{r["application"]:,}', f'{r["on_hold"]:,}') for r in conn])
    dub = [r for r in conn if r["region"] == "Greater Dublin"]
    s["ie_dublin_connected"] = num(sum(r["connected"] for r in dub))
    s["ie_dublin_contracted"] = num(sum(r["contracted"] for r in dub))
    con = f["ireland_contracted"]["rows"]
    s["ie_contracted_rows"] = table_rows([
        (escape(r["as_of"]), num(r["transmission"]), num(r["distribution"]) if r["distribution"] else "not stated",
         f'{r["drawn_share_pct"]}%' if r["drawn_share_pct"] else "not stated", link(inputs, r["source"], inputs["sources"][r["source"]]["title"].split(",")[1].strip() + ", " + r["page"]))
        for r in con])
    ig = f["ireland_interest_gw"]
    s["ie_contracted_gw"], s["ie_interest_gw"], s["ie_peak_gw"] = ig["contracted_gw"], ig["further_interest_gw"], ig["peak_gw"]
    s["ie_west"] = f'{ig["west_mw"][0]} to {ig["west_mw"][1]} MW'
    for key in ("cru_criterion_generation", "cru_no_moratorium", "cru_2025_mic", "cru_2025_renewables", "ie_statement_limited",
                "eirgrid_one_contracted", "eirgrid_dublin", "eirgrid_west", "nl_hold_2019", "nl_amsterdam_cap", "nl_amsterdam_full",
                "nl_haarlemmermeer_cap", "nl_tennet_ten_years", "nl_liander_vijfhuizen", "nl_cbs", "de_nrm", "de_uba_load",
                "de_uba_count", "se_pause", "dk_none", "fi_enquiries", "gb_queue", "ec_pue", "ec_reporters", "ec_68", "iea_europe",
                "ia_99", "ec_dashboard_monthly", "uptime_pue", "ec_grid_2032", "cso_growth"):
        s["q_" + key] = quote(inputs, key)
    for key in inputs["sources"]:
        s["l_" + key] = link(inputs, key)

    # ----- Netherlands and queues
    nl = f["netherlands_cbs"]
    s["nl_gwh"], s["nl_share"], s["nl_share_2024"] = num(nl["gwh_2025"]), f'{nl["share_2025_pct"]:.1f}', f'{nl["share_2024_pct"]:.1f}'
    tq = f["netherlands_tennet_queue"]
    s["nl_tennet_requests"], s["nl_tennet_gw"] = tq["requests"], f'{tq["gw_chart_label"]:.1f}'
    se = f["sweden_queue"]
    s["se_dc"], s["se_total"] = num(se["data_centres"]), num(se["total_use"])
    s["se_dc_share"] = f'{100 * results["queues"]["se_share"]:.0f}'
    dk = f["denmark_capacity"]
    s["dk_free"], s["dk_now"] = dk["free_gw_incl_agreements"], dk["current_consumption_capacity_gw"]
    gb = f["gb_queue"]
    s["gb_gw"], s["gb_projects"], s["gb_2030"] = gb["gw"], gb["projects"], gb["by_2030_gw"]
    de = f["germany_register"]
    s["de_count"], s["de_util"] = de["data_centres"], de["utilisation_pct"]

    # ----- member states
    def cell_gwh(r):
        if r["gwh"] is None:
            return "confidential" if r["flag"] == "C" else "no value"
        text = num(r["gwh"])
        return text + (" (estimated)" if r["flag"] == "e" else "")
    def cell_pue(r):
        if r["pue"] is None:
            return "none reported"
        return f'{r["pue"]:.2f}' + ("" if r["pue_three"] else " (fewer than 3 reporters)")
    s["ms_rows"] = table_rows([(escape(r["name"]), cell_gwh(r), num(r["mw"]) if r["mw"] else "not given", cell_pue(r))
                               for r in ms["rows"]])
    s["ms_with_value"], s["ms_total_twh"] = ms["with_value"], f'{ms["total_gwh"] / 1000:.1f}'
    s["ms_confidential"] = join_names(ms["confidential"])
    s["ms_missing"] = join_names(ms["missing"])
    s["ms_mw_total"] = num(ms["mw_total"])
    s["pue_below"] = join_names(ms["pue_below_assumed"])
    s["pue_below_n"] = len(ms["pue_below_assumed"])
    s["pue_three_n"] = ms["pue_three_count"]
    s["totals_rows"] = table_rows([(escape(t["scope"]), escape(t["year"]), f'{t["twh"]:g}' if t["twh"] else "not read",
                                    escape(t["class"]), escape(t["note"]) + " · " + link(inputs, t["source"], "source"))
                                   for t in f["eu_totals"]])
    er = f["eu_reporting"]
    s["eu_reporters"], s["eu_reporters_share"], s["eu_pue_n"] = er["reporters"], er["share_of_obliged_pct"], er["pue_reliable_reporters"]
    s["eu_pue"], s["eu_pue_lo"], s["eu_pue_hi"] = f'{er["pue_eu"]:.2f}', f'{er["pue_range"][0]:.2f}', f'{er["pue_range"][1]:.2f}'
    s["pue_rows"] = table_rows([(escape(p["measure"]), f'{p["value"]:.2f}', escape(p["scope"]), escape(p["class"]),
                                 link(inputs, p["source"], "source") if p["source"] else "this page, 24 November 2026")
                                for p in f["pue_practice"]])
    s["iea_cf"] = f["iea_europe_capacity_factor_pct"]["2024"]

    # ----- lead times
    s["lead_rows"] = table_rows([
        (escape(LEAD_LABELS[r["row"]]),
         escape(lead_text(r)),
         escape(r["region"].split(" (")[0]), escape(statement_date(r["statement_date"])),
         escape(r["body"].split(" (")[0]) + f' ({escape(r["body_type"])})',
         f'<a href="{escape(r["url"], quote=True)}">{escape(r["page"])}</a>')
        for r in lead["rows"]])
    s["lead_shortest_power"] = f'{lead["shortest_power"]:.0f}'
    s["lead_assumed"] = lead["assumed"]

    # ----- imports
    rows = []
    for r in im["rows"]:
        line, rec, y25, y22 = r["line"], r["rec"], r["y25"], r["y22"]
        code = line["code"]
        code_text = f"{code[:4]} {code[4:6]} {code[6:]}"
        name = f'{escape(line["name"])} <span class="note">({code_text})</span>'
        if not y25 or not y25["eur"]:
            rows.append((name, f'closed 31 Dec 2022; 2022: {millions(y22["eur"])}', "—", "—", "—", "—", "—"))
            continue
        lead_o = y25["origins"][0]
        m = rec["members"][0]
        change = f'{y25["eur"] / y22["eur"]:.1f}×' if y22 and y22["eur"] else "new line"
        rows.append((name, millions(y25["eur"]), change, f'{y25["kg"] / 1e6:,.1f}',
                     f'{escape(country(lead_o["name"]))} {pct(lead_o["eur"], y25["eur"])}',
                     pct(y25["china"]["eur"], y25["eur"]),
                     f'{NAMES.get(m["importer"], m["importer"])} {pct(m["eur"], y25["eur"])}'))
    group_rows, current = [], None
    for r, cells in zip(im["rows"], rows):
        g = r["line"]["group"]
        if g != current:
            group_rows.append(f'<tr><th scope="rowgroup" colspan="7">{escape(GROUPS[g])}</th></tr>')
            current = g
        group_rows.append(table_rows([cells]))
    s["import_rows"] = "\n".join(group_rows)
    pu = im["pu"]["years"]
    s["pu_2025"], s["pu_2022"] = billions(pu["2025"]["eur"]), billions(pu["2022"]["eur"])
    s["pu_12m"], s["pu_prior12"] = billions(im["last12"]), billions(im["prior12"])
    s["pu_last_month"] = date_text(im["months"][-1])
    s["pu_unit_2022"], s["pu_unit_2025"] = num(im["unit"]["2022"]), num(im["unit"]["2025"])
    s["pu_items_2022"], s["pu_items_2025"] = f'{pu["2022"]["su"] / 1e6:.1f}', f'{pu["2025"]["su"] / 1e6:.1f}'
    s["pu_nl"] = f'{100 * im["nl_share"]:.0f}'
    o = pu["2025"]["origins"]
    s["pu_origins"] = ", ".join(f'{country(x["name"])} {pct(x["eur"], pu["2025"]["eur"])}' for x in o[:4])
    s["pu_cn_2022"] = pct(pu["2022"]["china"]["eur"], pu["2022"]["eur"])
    s["pu_exports"] = billions(im["pu"]["exports"]["2025"]["eur"])
    s["pu_prod"] = billions(im["pu_prod_2025"]["value_eur"])
    lead_member = im["pu_prod_2025"]["leading_member"]
    s["pu_prod_lead"] = f'{NAMES[lead_member["country"]]} (EUR {billions(lead_member["value_eur"])} billion)'
    s["monthly_chart"] = monthly_chart(im["months"], [im["pu"]["monthly"][m] for m in im["months"]])
    s["monthly_first"] = date_text(im["months"][0])
    tf = im["transformers"]
    s["tf_rows"] = table_rows([
        (escape(t["label"]), millions(t["imp22"]), millions(t["imp"]), pct(t["cn"], t["imp"]), num(t["su"]),
         num(t["imp"] / t["su"]), millions(t["exp"]), millions(t["prod"]) + (" (estimated)" if t["prod_flag"] == ":E" else ""),
         num(t["prod_units"]), num(t["prod"] / t["prod_units"]))
        for t in tf])
    for t in tf:
        if not t["imp"] / t["su"] < 0.2 * t["prod"] / t["prod_units"]:
            stop("imported transformers per declared item are no longer far cheaper than EU-made units in every band")
    top = tf[2]
    s["t23_2025"], s["t23_2022"], s["t23_cn"] = millions(top["imp"]), millions(top["imp22"]), pct(top["cn"], top["imp"])
    s["t23_prod"], s["t23_exp"] = millions(top["prod"]), millions(top["exp"])
    s["t23_prod_units"] = num(top["prod_units"])
    s["t23_per_item"], s["t23_per_unit"] = num(top["imp"] / top["su"]), num(top["prod"] / top["prod_units"])
    s["t23_t_per_item"] = f'{top["kg"] / top["su"] / 1000:.1f}'
    s["t23_items"] = num(top["su"])
    s["ups_2022"] = millions(next(r for r in im["rows"] if r["line"]["code"] == "85044030")["y22"]["eur"])
    s["ups_2025"] = millions(next(r for r in im["rows"] if r["line"]["code"] == "85044095")["y25"]["eur"])
    li = next(r for r in im["rows"] if r["line"]["code"] == "85076000")
    s["li_cn"] = pct(li["y25"]["china"]["eur"], li["y25"]["eur"])
    s["li_2025"] = billions(li["y25"]["eur"])
    s["boards_2025"] = billions(next(r for r in im["rows"] if r["line"]["code"] == "84733020")["y25"]["eur"])
    s["proc_2025"] = billions(sum(r["y25"]["eur"] for r in im["rows"] if r["line"]["group"] == "processors"))
    s["import_source_date"] = "13 November 2026"

    # ----- GPU line (correction of 12 December 2026)
    gpu = PROCESSOR_LINES["us_gpu_line"]
    year, month, day = (int(p) for p in gpu["established"].split("-"))
    if (year, month, day) != (2024, 7, 1) or "July 1, 2024" not in gpu["change_record"] or gpu["code"].replace(".", "")[:6] != "854231":
        stop("the US line for graphics processing units no longer matches the text")
    s["gpu_code"], s["gpu_since"] = gpu["code"], f"{day} {month_name[month]} {year}"
    s["hts_processors"] = old_link("hts_processors", "US tariff schedule, subheading 8542.31.00")
    s["hts_change"] = old_link("hts_change_2024", "Change Record, 2024 Revision 4")
    s["cn_2025"] = old_link("cn_2025", "Combined Nomenclature for 2025")

    # ----- waits illustration
    w = waits(inputs, lead)
    s["waits_chart"] = waits_chart(w)
    s["waits_rows"] = table_rows([(escape(x["gate"]), (f'{x["low"]:.0f}' if x["low"] == x["high"] else f'{x["low"]:.0f} to {x["high"]:.0f}'),
                                   escape(x["kind"]) + (" (Modelled: months to 1 January of that year)" if x["computed"] else ""),
                                   escape(date_text(x["dated"])),
                                   link(inputs, x["source"], "source") if x["source"] in inputs["sources"] else "lead-time table above")
                                  for x in w])
    base = schedule["scenarios"]["baseline"]
    s["old_baseline_month"], s["old_baseline_elapsed"] = base["calendar_month"], base["commissioning_month"]
    s["old_sens_n"], s["old_sens_lo"], s["old_sens_hi"] = (schedule["sensitivity"]["combinations"],
                                                         schedule["sensitivity"]["earliest_month"], schedule["sensitivity"]["latest_month"])

    # ----- transformer comparison (kept)
    info = transformer_evidence(study)
    s["estimate_rows"] = table_rows([(escape(c["comparison"]), c["measure"], f'{c["gap_percent"]:+.0f}%',
                                      f'{c["interval_log_points"][0]:+.3f} to {c["interval_log_points"][1]:+.3f}', f'{c["p"]:.3f}')
                                     for c in info["comparisons"]])
    goes = info["goes_export_share_china"]
    s["goes_2019"], s["goes_2024"] = f'{100 * goes["2019"]:.0f}', f'{100 * goes["2024"]:.0f}'
    if info["filed_pretrend_passed"]:
        stop("the transformer study's pre-trend rule now passes; the paragraph says it failed")
    s["doe_transformers"] = old_link("doe_transformers", "US DOE (2024), p. 2")
    s["grid_study"] = old_link("grid_trade", "September 2026 Atlas transformer study, §4.2")
    s["buildout"] = old_link("buildout", "Atlas AI build-out analysis")
    s["tva"] = old_link("tva", "TVA board minutes, 11 February 2026, pp. 8–9")
    s["planning"] = old_link("planning", "Planning decision and inspector report, ¶5.3")
    s["iea_grid"] = old_link("iea_grid", "IEA (2025), Figure 2.27")
    s["iea_hardware"] = old_link("iea_update", "IEA (2026), executive summary")

    # ----- world and US electricity (kept)
    energy_rows = []
    for item in ENERGY:
        twh = "–".join(f"{v:,}" for v in item["twh"]) if isinstance(item["twh"], list) else f'{item["twh"]:,}'
        energy_rows.append(f'<tr><td>{item["scope"]}</td><td>{item["period"]}</td><td>{twh}</td><td>{item["kind"]}</td><td>{old_link(item["source"])}</td></tr>')
    s["energy_rows"] = "\n".join(energy_rows)

    # ----- trade appendix (kept)
    last_year = trade["years"][-1]
    currency = trade["years_data"][str(last_year)]
    if set(trade["codes"]) != set(TRADE_BOUNDARIES):
        stop("the coverage notes do not match the customs codes in the trade extract")
    if any(WITHDRAWN_BOUNDARY_WORDING in note for note in TRADE_BOUNDARIES.values()):
        stop("a coverage note uses wording withdrawn on 12 December 2026")
    trade_rows = []
    for code, tinfo in trade["codes"].items():
        item = currency[code]
        top_x = next(iter(item["exporters"]), None)
        leadx = f'{top_x["name"]} · {top_x["share"]:.0%}' if top_x else "—"
        value = f'${item["world_usd"] / 1e9:,.1f} billion' if item["world_usd"] else "—"
        trade_rows.append(f'<tr data-trade-code="{escape(code)}"><th scope="row">{escape(tinfo["title"])} ({escape(code)})</th>'
                          + "".join(f"<td>{escape(c)}</td>" for c in (value, leadx, TRADE_BOUNDARIES[code])) + "</tr>")
    s["trade_rows"], s["trade_year"] = "\n".join(trade_rows), last_year

    # ----- sources list
    items = [f'<li>{link(inputs, k, v["title"] + " (" + date_text(v["date"]) + ")")}</li>' for k, v in inputs["sources"].items()]
    items += [f"<li>{old_link(k)}</li>" for k in OLD_SOURCES]
    s["source_items"] = "\n".join(items)

    try:
        page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(s)
    except KeyError as missing:
        stop(f"the template asks for a field the builder does not fill: {missing}")
    return page, info, w


def build():
    inputs = load(INPUTS)
    results = evaluate_all(inputs)
    trade = load(TRADE)
    study = load(STUDY)
    schedule = evaluate(load(ASSUMPTIONS))
    page, info, w = render(inputs, results, trade, study, schedule)
    ms = results["members"]
    evidence = {
        "title": "Data-centre / AI chain", "h1": TITLE, "deck": DECK, "published": True, "evidence_review": VERSION,
        "chokepoint": {
            "product": "AI compute", "stage": "Project commissioning", "mechanism": "diffuse",
            "physics": ("Grid connection capacity, firm power and electrical equipment set local limits; in Ireland, "
                        "the Netherlands, Denmark and Sweden new large connections are rationed by published decisions"),
            "holder": "—", "share": "—", "control": "—", "conf": "assessment", "research": True,
        },
        "sources": inputs["sources"],
        "ireland_cso": results["ireland"]["rows"],
        "member_states": ms["rows"],
        "eu_totals": inputs["figures"]["eu_totals"],
        "pue_practice": inputs["figures"]["pue_practice"],
        "lead_times": [{k: v for k, v in r.items() if k not in ("quote",)} for r in results["lead"]["rows"]],
        "waits_illustration": {"label": "Modelled illustration", "rows": w},
        "imports_2025": {r["line"]["code"]: {"name": r["line"]["name"], "eur": (r["y25"] or {}).get("eur"),
                                             "kg": (r["y25"] or {}).get("kg")} for r in results["imports"]["rows"]},
        "transformers_vs_production_2025": results["imports"]["transformers"],
        "transformers_trade_comparison": info,
        "trade": {"source": "baci", "years": trade["years"], "nomenclature": trade["vintage"],
                  "codes": {code: {"title": i["title"], "boundary": TRADE_BOUNDARIES[code]} for code, i in trade["codes"].items()},
                  "processor_lines": PROCESSOR_LINES},
        "energy_world_us": ENERGY,
        "superseded_schedule": {"superseded": VERSION, "note": "Illustrative assumptions of 24 November 2026, kept for the record.",
                                "result": schedule},
    }
    EVIDENCE.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    return evidence


if __name__ == "__main__":
    build()
