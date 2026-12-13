"""Build the heat-pump evidence review and its evidence JSON from files in this folder.

Reads evidence_inputs.json (figures and quotations transcribed from saved sources), the tables in data/
(Eurostat Comext and PRODCOM, written by pull_heat_pump_data.py; the plant register and unit sizes),
out/heat_pump_trade.json (BACI world trade by value) and article.html.in. No network access.
Run from the repository root:

    python heat-pump-chain/record_heat_pump.py

Every number on the page is computed here. A check stops the build (SystemExit, plain message)
when a sentence of the page would no longer match the data.
"""
from __future__ import annotations

import csv
from html import escape
import json
from pathlib import Path
from string import Template

from compressor_supply import evaluate, evaluate_recovery

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
INPUTS = HERE / "evidence_inputs.json"
TRADE = HERE / "out" / "heat_pump_trade.json"
TITLE = "What limits heat-pump supply?"
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
MEMBER_NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
                "DK": "Denmark", "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece",
                "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg",
                "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
                "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia", "EU27_2020": "EU-27"}
LINES = {
    "84186100": "Heat pumps other than air-conditioning machines",
    "84158100": "Reversible air-conditioning machines (not window, wall, ceiling or floor types)",
    "84151090": "Split-system air conditioners fixed to a window, wall, ceiling or floor, reversible or not",
    "84143081": "Hermetic or semi-hermetic compressors above 0.4 kW",
    "84143020": "Compressors of 0.4 kW or less",
    "84143089": "Other compressors above 0.4 kW",
}
COMPRESSORS = ("84143081", "84143020", "84143089")


def fail(message):
    raise SystemExit(f"heat-pump build stopped: {message}")


def check(condition, message):
    if not condition:
        fail(message)


def read_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def n(value):
    return f"{value:,.0f}"


def pct(x, places=1):
    return f"{100 * x:.{places}f}%"


def mkg(kg):
    return f"{kg / 1e6:.1f}"


def meur(eur):
    return f"{eur / 1e6:,.0f}"


def rows(items, numeric=True):
    cls = ' class="numbers"' if False else ""
    out = []
    for label, *cells in items:
        out.append("<tr>" + f'<th scope="row">{label}</th>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return "\n".join(out)


def table(caption, head, body, label, numeric=True):
    cls = ' class="numbers"' if numeric else ' class="wide"'
    heads = "".join(f'<th scope="col">{h}</th>' for h in head)
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label)}"><table{cls}>'
            f"<caption>{caption}</caption><thead><tr>{heads}</tr></thead><tbody>\n{body}\n</tbody></table></div>")


def hbars(title, items, unit, colours=(TEAL, NAVY), legend=None, width=560):
    """Horizontal bars; each item is (label, [segment values], total text). Values are printed at the bar ends."""
    left, right, bar, step, top = 150, 190, 16, 24, 30 if legend else 10
    plot = width - left - right
    peak = max(sum(v) for _, v, _ in items) or 1
    body = []
    y = top
    for label, segments, text in items:
        x = left
        for i, v in enumerate(segments):
            w = plot * v / peak
            if w > 0:
                name = f"{legend[i]} " if legend else ""
                body.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{bar}" fill="{colours[i % len(colours)]}">'
                            f'<title>{escape(label)}: {escape(name)}{escape(f"{v:,.1f}" if v < 1000 else f"{v:,.0f}")} {escape(unit)}</title></rect>')
            x += w
        body.append(f'<text x="{left - 8}" y="{y + 12}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    f'<text x="{x + 6:.1f}" y="{y + 12}" fill="{INK}">{escape(text)}</text>')
        y += step
    keys = ""
    if legend:
        kx = left
        for i, name in enumerate(legend):
            keys += (f'<rect x="{kx}" y="6" width="12" height="12" fill="{colours[i % len(colours)]}"/>'
                     f'<text x="{kx + 16}" y="16" fill="{INK}">{escape(name)}</text>')
            kx += 16 + 8 * len(name) + 18
    return (f'<svg viewBox="0 0 {width} {y + 6}" role="img" aria-label="{escape(title)}" style="{FONT};font-size:12.5px">'
            f'{keys}<line x1="{left}" x2="{left}" y1="{top - 4}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def link(sources, key, text=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(text or s["title"])}</a>'


def date_text(iso):
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December"]
    y, m, d = iso.split("-")
    return f"{int(d)} {months[int(m) - 1]} {y}"


# --------------------------------------------------------------------------- evidence

def hy_first_half_peak(data):
    first = data["rebuild"]["germany_half_years"]["first_half"]
    return max(first, key=first.get) == "2023"


def customs():
    annual = read_csv("eu_trade_annual.csv")
    origins = read_csv("eu_imports_by_origin.csv")
    members = read_csv("member_imports.csv")
    monthly = read_csv("monthly_imports.csv")

    def a(code, period, flow="import"):
        hit = [r for r in annual if r["code"] == code and r["period"] == period and r["flow"] == flow]
        check(len(hit) == 1, f"no single annual row for {code} {period} {flow}")
        return {k: int(v) for k, v in hit[0].items() if k not in ("code", "period", "flow")}

    def msum(code, importer, prefix, last=None):
        out = {"kg": 0, "eur": 0, "units": 0, "china_kg": 0, "china_eur": 0, "china_units": 0}
        for r in monthly:
            if r["code"] == code and r["importer"] == importer and r["month"].startswith(prefix) and (last is None or r["month"] <= last):
                for k in out:
                    out[k] += int(r[k])
        return out

    year = {}
    for code in LINES:
        if code in ("84186100", "84158100", "84143081"):
            y = a(code, "2025")
            m = msum(code, "EU27_2020", "2025")
            check(abs(m["kg"] - y["kg"]) <= 0.005 * y["kg"], f"monthly and annual 2025 mass disagree for {code}")
            year[code] = {"imp": y, "exp": a(code, "2025", "export")}
        else:
            year[code] = {"imp": msum(code, "EU27_2020", "2025"), "exp": None}
        year[code]["jan_sep_2025"] = a(code, "2025-01..09")
        year[code]["jan_sep_2026"] = a(code, "2026-01..09")
    series = {y: a("84186100", str(y)) for y in range(2019, 2026)}
    exports = {y: a("84186100", str(y), "export") for y in range(2019, 2026)}
    comp_series = {y: a("84143081", str(y)) for y in range(2019, 2026)}
    comp_exports = {y: a("84143081", str(y), "export") for y in range(2019, 2026)}

    def origin_table(code, yr, key):
        rs = [r for r in origins if r["code"] == code and r["year"] == yr]
        total = next(int(r[key]) for r in rs if r["origin"] == "TOTAL")
        named = sorted((r for r in rs if r["origin"] not in ("TOTAL", "OTHER")), key=lambda r: -int(r[key]))
        listed = sum(int(r[key]) for r in rs if r["origin"] not in ("TOTAL",))
        check(listed == total, f"origins do not sum to the total for {code} {yr}")
        return total, [(r["origin"], r["origin_name"].split(" (")[0], int(r[key]), int(r["kg"]), int(r["eur"]), int(r["units"])) for r in named]

    def member(code, period):
        return {r["importer"]: r for r in members if r["code"] == code and r["period"] == period}

    return {"year": year, "series": series, "exports": exports, "comp_series": comp_series, "comp_exports": comp_exports,
            "origin_table": origin_table, "member": member, "msum": msum, "monthly": monthly}


def prodcom():
    rows_ = read_csv("prodcom.csv")

    def get(code, year, country="EU27_2020"):
        hit = [r for r in rows_ if r["code"] == code and r["year"] == year and r["country"] == country]
        return hit[0] if hit else None
    return get, rows_


# --------------------------------------------------------------------------- page

def render(data, trade):
    src = data["sources"]
    rb = data["rebuild"]
    c = customs()
    get, prod_rows = prodcom()
    v = {}

    # ---- customs, 2025, by line
    yr = c["year"]
    hp = yr["84186100"]["imp"]
    comp = yr["84143081"]["imp"]
    split = yr["84151090"]["imp"]
    hp_cn_eur, hp_cn_kg = hp["china_eur"] / hp["eur"], hp["china_kg"] / hp["kg"]
    comp_cn_units = comp["china_units"] / comp["units"]
    check(0.6 < hp_cn_eur < 0.72, "the page says about two thirds of heat-pump imports by value came from China in 2025")
    check(hp_cn_kg > hp_cn_eur, "the page says China's share is higher by mass than by value")
    check(0.40 < comp_cn_units < 0.5, "the page says China supplied less than half of hermetic compressor units in 2025")
    exp_comp = yr["84143081"]["exp"]
    check(exp_comp["eur"] > comp["eur"] and exp_comp["kg"] > comp["kg"], "the page says EU exports of hermetic compressors exceed imports by value and mass")
    line_rows = []
    for code, label in LINES.items():
        y = yr[code]
        i, e = y["imp"], y["exp"]
        units = n(i["units"]) if i["units"] else "no unit"
        cn = pct(i["china_units"] / i["units"]) + " of units" if i["units"] else pct(i["china_eur"] / i["eur"]) + " of value"
        exp = f'{meur(e["eur"])}' if e else "not extracted"
        change = y["jan_sep_2026"]["kg"] / y["jan_sep_2025"]["kg"] - 1
        change = "0%" if abs(change) < 0.005 else f"{change:+.0%}".replace("-", "−")
        line_rows.append((f'{escape(label)}<br><span class="note">CN {code[:4]} {code[4:6]} {code[6:]}</span>',
                          mkg(i["kg"]), meur(i["eur"]), units, cn, exp, change))
    v["line_table"] = table(
        "<strong>Official statistic.</strong> What does the EU-27 import from outside the EU under each line? 2025, extra-EU imports; "
        "the last column compares January to September 2026 with the same months of 2025, by mass. Eurostat Comext, release of 13 November 2026.",
        ["Customs line", "Mass, million kg", "Value, million euros", "Units", "China's share", "Exports, million euros", "Mass, Jan–Sep 2026 against 2025"],
        rows(line_rows), "EU imports by customs line, 2025")

    total, hp_orig = c["origin_table"]("84186100", "2025", "eur")
    t24, _ = c["origin_table"]("84186100", "2024", "eur")
    v["hp_origin_table"] = table(
        "<strong>Official statistic.</strong> Where did the EU-27's imported heat pumps (CN 8418 61 00) come from? 2025, share of extra-EU imports by value and by mass; declared origin of the finished unit, not of its parts.",
        ["Origin", "Value, million euros", "Share of value", "Share of mass"],
        rows((escape(name), meur(eur), pct(eur / total), pct(kg / hp["kg"])) for _, name, _, kg, eur, _ in hp_orig[:8]),
        "Origins of EU heat-pump imports, 2025")
    second = hp_orig[1]
    v["hp_second"] = second[1]
    v["hp_second_share"] = pct(second[4] / total)
    check(second[0] == "CH", "the page names Switzerland as the second origin of heat-pump imports by value in 2025")

    ctot, comp_orig = c["origin_table"]("84143081", "2025", "units")
    v["comp_origin_table"] = table(
        "<strong>Official statistic.</strong> Where did the EU-27's imported hermetic compressors above 0.4 kW (CN 8414 30 81) come from? 2025, number of items; the line mixes refrigeration, air conditioning and heat pumps.",
        ["Origin", "Units", "Share of units", "Value, million euros", "Euros per unit"],
        rows((escape(name), n(units), pct(units / ctot), meur(eur), n(eur / units) if units else "—")
             for _, name, _, kg, eur, units in comp_orig[:7]), "Origins of EU compressor imports, 2025")
    check(comp_orig[1][0] == "BR" and comp_orig[2][0] == "JP", "the page names Brazil and Japan after China for compressor units in 2025")
    v["comp_br"] = pct(comp_orig[1][5] / ctot)
    v["comp_jp"] = pct(comp_orig[2][5] / ctot)

    # members
    m25 = c["member"]("84186100", "2025")
    m22, m23, m24 = (c["member"]("84186100", p) for p in ("2022", "2023", "2024"))
    m26 = c["member"]("84186100", "2026-01..09")
    top = sorted(m25.values(), key=lambda r: -int(r["eur"]))[:10]
    v["member_table"] = table(
        "<strong>Official statistic.</strong> Which member states import heat pumps (CN 8418 61 00) from outside the EU, and from where? "
        "Million euros by year; China's share of each importer's 2025 value; leading origin in 2025. Trade between member states is left out.",
        ["Importer", "2022", "2023", "2024", "2025", "China, 2025", "Leading origin, 2025"],
        rows((MEMBER_NAMES[r["importer"]], meur(int(m22[r["importer"]]["eur"])), meur(int(m23[r["importer"]]["eur"])),
              meur(int(m24[r["importer"]]["eur"])), meur(int(r["eur"])), pct(int(r["china_eur"]) / int(r["eur"])),
              escape(r["leading_origin_name"].split(" (")[0])) for r in top), "EU member-state imports of heat pumps")
    check([r["leading_origin"] for r in top[:4]].count("CN") == 3 and "DE" in [r["importer"] for r in top[:4]],
          "the page says Germany is the only one of the four largest importers not led by China")
    de25 = m25["DE"]
    check(de25["leading_origin"] == "CH", "the page says Switzerland led Germany's extra-EU heat-pump imports in 2025")
    v["de_cn_share"] = pct(int(de25["china_eur"]) / int(de25["eur"]))
    v["nl_cn_share"] = pct(int(m25["NL"]["china_eur"]) / int(m25["NL"]["eur"]))

    cm25 = c["member"]("84143081", "2025")
    ctop = sorted(cm25.values(), key=lambda r: -int(r["units"]))[:8]
    v["comp_member_table"] = table(
        "<strong>Official statistic.</strong> Which member states import hermetic compressors above 0.4 kW (CN 8414 30 81) from outside the EU? 2025, number of items.",
        ["Importer", "Units", "China's share of units", "Leading origin"],
        rows((MEMBER_NAMES[r["importer"]], n(int(r["units"])), pct(int(r["china_units"]) / int(r["units"])),
              escape(r["leading_origin_name"].split(" (")[0])) for r in ctop), "EU member-state imports of compressors")
    check(ctop[0]["importer"] == "IT" and ctop[0]["leading_origin"] == "BR", "the page says Italy imports the most compressor units, led by Brazil")

    # series and chart of heat-pump imports
    s = c["series"]
    check(s[2022]["kg"] == max(r["kg"] for r in s.values()), "the page says 2022 was the peak year of heat-pump imports by mass")
    check(s[2024]["kg"] < s[2023]["kg"] < s[2022]["kg"] and s[2025]["kg"] > s[2024]["kg"], "the import fall and partial recovery no longer match")
    j25, j26 = yr["84186100"]["jan_sep_2025"], yr["84186100"]["jan_sep_2026"]
    check(j26["kg"] > j25["kg"] and j26["kg"] > s[2025]["kg"], "the page says nine months of 2026 exceeded all of 2025 by mass")
    items = [(str(y), [s[y]["china_kg"] / 1e6, (s[y]["kg"] - s[y]["china_kg"]) / 1e6], f'{mkg(s[y]["kg"])} m kg') for y in range(2019, 2026)]
    items += [("Jan–Sep 2025", [j25["china_kg"] / 1e6, (j25["kg"] - j25["china_kg"]) / 1e6], f'{mkg(j25["kg"])} m kg'),
              ("Jan–Sep 2026", [j26["china_kg"] / 1e6, (j26["kg"] - j26["china_kg"]) / 1e6], f'{mkg(j26["kg"])} m kg')]
    v["chart_imports"] = hbars("EU-27 extra-EU imports of heat pumps by mass, China and other origins, 2019 to September 2026",
                               items, "million kg", colours=(TEAL, GREY), legend=["China", "Other origins"])
    v["imp_2019_kg"], v["imp_2022_kg"], v["imp_2024_kg"], v["imp_2025_kg"] = (mkg(s[y]["kg"]) for y in (2019, 2022, 2024, 2025))
    v["imp_2022_eur"], v["imp_2024_eur"] = meur(s[2022]["eur"]), meur(s[2024]["eur"])
    v["imp_fall_kg"] = pct(1 - s[2024]["kg"] / s[2022]["kg"], 0)
    v["j25_kg"], v["j26_kg"] = mkg(j25["kg"]), mkg(j26["kg"])
    v["j26_change"] = pct(j26["kg"] / j25["kg"] - 1, 0)
    v["j26_cn_kg"] = pct(j26["china_kg"] / j26["kg"], 0)
    v["j26_eur"] = meur(j26["eur"])
    v["exp_2025_eur"] = meur(c["exports"][2025]["eur"])
    v["exp_2025_kg"] = mkg(c["exports"][2025]["kg"])
    check(c["exports"][2025]["eur"] / c["exports"][2025]["kg"] > s[2025]["eur"] / s[2025]["kg"],
          "the page sets a higher value per kg for exported heat pumps than for imported ones")
    v["imp_eur_per_kg"] = f'{s[2025]["eur"] / s[2025]["kg"]:.1f}'
    v["exp_eur_per_kg"] = f'{c["exports"][2025]["eur"] / c["exports"][2025]["kg"]:.1f}'

    # monthly by member (episode)
    def yearly(code, importer, period):
        if period == "2026":
            return c["msum"](code, importer, "2026")["kg"]
        return c["msum"](code, importer, period)["kg"]
    ep_rows = []
    for imp in ("EU27_2020", "DE", "FR", "IT", "NL", "PL", "BE"):
        vals = [yearly("84186100", imp, str(y)) for y in range(2021, 2027)]
        peak = max(vals[:-1])
        ep_rows.append((MEMBER_NAMES[imp], *[mkg(x) for x in vals], pct(vals[3] / peak - 1, 0).replace("-", "−")))
    v["episode_member_table"] = table(
        "<strong>Official statistic.</strong> Where did imports of heat pumps from outside the EU fall, and where did they recover? "
        "Million kg by importer; 2026 is January to September; last column: 2024 against the importer's highest year 2021–2025.",
        ["Importer", "2021", "2022", "2023", "2024", "2025", "2026 (9 months)", "2024 against peak"], rows(ep_rows),
        "Heat-pump imports by member state, 2021 to 2026")
    it = [yearly("84186100", "IT", str(y)) for y in (2022, 2024)]
    be = [yearly("84186100", "BE", str(y)) for y in (2022, 2024)]
    check(it[1] / it[0] < 0.35 and be[1] / be[0] < 0.25, "the page says Italy's and Belgium's imports fell by more than two thirds and three quarters from 2022 to 2024")
    v["it_fall"] = pct(1 - it[1] / it[0], 0)
    v["be_fall"] = pct(1 - be[1] / be[0], 0)

    # compressor series
    cs, ce = c["comp_series"], c["comp_exports"]
    comp_rows = [(str(y), n(cs[y]["units"]), pct(cs[y]["china_units"] / cs[y]["units"]), n(ce[y]["units"]), meur(cs[y]["eur"]), meur(ce[y]["eur"]))
                 for y in range(2019, 2026)]
    v["comp_series_table"] = table(
        "<strong>Official statistic.</strong> How many hermetic compressors above 0.4 kW (CN 8414 30 81) does the EU-27 import and export? Extra-EU trade, number of items and million euros.",
        ["Year", "Imports, units", "China's share of imported units", "Exports, units", "Imports, million euros", "Exports, million euros"],
        rows(comp_rows), "EU compressor trade, 2019 to 2025")
    check(all(ce[y]["units"] > cs[y]["units"] for y in range(2019, 2025)) and abs(ce[2025]["units"] / cs[2025]["units"] - 1) < 0.03,
          "the page says EU compressor exports exceeded imports in units every year 2019-2024 and about matched them in 2025")
    check(hy_first_half_peak(data), "the page says German first-half sales were highest in 2023")
    v["comp_units"], v["comp_cn"] = n(comp["units"]), pct(comp_cn_units)
    v["comp_cn_eur"] = pct(comp["china_eur"] / comp["eur"])
    v["comp_exp_units"], v["comp_exp_eur"], v["comp_imp_eur"] = n(exp_comp["units"]), meur(exp_comp["eur"]), meur(comp["eur"])
    v["comp_cn_2024"] = pct(cs[2024]["china_units"] / cs[2024]["units"])
    j26c, j25c = yr["84143081"]["jan_sep_2026"], yr["84143081"]["jan_sep_2025"]
    v["comp_j26_cn"] = pct(j26c["china_units"] / j26c["units"])
    check(j26c["china_units"] / j26c["units"] > comp_cn_units, "the page says China's share of compressor units rose again in 2026")

    v["split_kg"], v["split_eur"], v["split_cn"] = mkg(split["kg"]), meur(split["eur"]), pct(split["china_eur"] / split["eur"])
    rev = yr["84158100"]["imp"]
    v["rev_eur"], v["rev_cn"] = meur(rev["eur"]), pct(rev["china_eur"] / rev["eur"])
    v["hp_eur"], v["hp_kg"], v["hp_cn"], v["hp_cn_kg"] = meur(hp["eur"]), mkg(hp["kg"]), pct(hp_cn_eur), pct(hp_cn_kg)
    check(split["kg"] > 5 * hp["kg"], "the page says the split-system line carries more than five times the mass of the heat-pump line")

    # BACI world exporter (kept in the appendix)
    year = trade["years"][-1]
    code, item = next(iter(trade["codes"].items()))
    snap = trade["years_data"][str(year)][code]
    lead = snap["exporters"][0]
    v.update({"trade_code": escape(code), "trade_title": escape(item["title"]), "trade_boundary": escape(item["boundary"]),
              "trade_year": year, "trade_value": f'{snap["world_usd"] / 1e9:.2f}', "trade_lead": f'{escape(lead["name"])} · {lead["share"]:.1%}',
              "world_cn_share": f'{lead["share"]:.1%}'})
    check(lead["name"] == "China" and lead["share"] < hp_cn_eur / 2, "the page contrasts China's world export share with its far larger share of EU imports")

    # ---- PRODCOM
    eu_prod = {y: get("28251380", str(y)) for y in range(2019, 2025)}
    flags = {"E": "Eurostat estimate", "R": "rounded by Eurostat", "": "as reported"}
    def plabel(r):
        if r["quantity_flag"] == "E":
            return f'{n(int(r["quantity"]))} (estimate)'
        if r["quantity_flag"] == "R":
            return f'{n(int(r["quantity"]))} (rounded to {n(int(r["quantity_rounding_base"]))})'
        return n(int(r["quantity"]))
    v["chart_prodcom"] = hbars("EU-27 sold production of heat pumps (PRODCOM 28.25.13.80), units, 2019 to 2024",
                               [(str(y), [int(eu_prod[y]["quantity"])], plabel(eu_prod[y])) for y in range(2019, 2025)],
                               "units", colours=(NAVY,))
    p24, p23 = eu_prod[2024], eu_prod[2023]
    check(int(p24["quantity"]) == 1055474 and p24["quantity_flag"] == "E", "PRODCOM 2024 sold production is no longer 1,055,474 (estimate)")
    check(int(p23["quantity"]) == 1600000 and p23["quantity_flag"] == "R", "PRODCOM 2023 sold production is no longer 1.6 million (rounded)")
    check(int(p24["quantity"]) < int(p23["quantity"]) - int(p23["quantity_rounding_base"]), "the page says 2024 was below 2023 even at the low end of the 2023 rounding")
    p19 = eu_prod[2019]
    check(int(p24["quantity"]) < int(p19["quantity"]) - int(p19["quantity_rounding_base"]), "the page says 2024 was below the 2019 level")
    check(int(p23["quantity"]) - int(p23["quantity_rounding_base"]) < int(eu_prod[2022]["quantity"]), "the page says the 2022 and 2023 figures cannot be ranked")
    v["prod_2024"], v["prod_2023_base"] = n(int(p24["quantity"])), n(int(p23["quantity_rounding_base"]))
    v["prod_2024_eur"] = f'{int(p24["value_eur"]) / 1e9:.1f}'
    v["prod_2019"] = n(int(eu_prod[2019]["quantity"]))
    mem_rows = []
    for country in ("DE", "SE", "ES", "IT", "CZ", "PL", "FR", "AT", "DK", "SK", "HU", "NL"):
        cells = []
        for y in (2021, 2022, 2023, 2024):
            r = get("28251380", str(y), country)
            if r is None:
                cells.append("—")
            elif r["quantity_flag"] == "C" or r["quantity"] == "":
                cells.append("confidential" if r["quantity_flag"] == "C" else "withheld")
            else:
                cells.append(n(int(r["quantity"])))
        mem_rows.append((MEMBER_NAMES[country], *cells))
    v["prodcom_member_table"] = table(
        "<strong>Official statistic.</strong> Which member states produce heat pumps for sale? PRODCOM 28.25.13.80 (heat pumps other than air-conditioning machines of HS 8415), units sold. "
        "Confidential cells are Eurostat's; they are counted in the EU total.",
        ["Member state", "2021", "2022", "2023", "2024"], rows(mem_rows), "Sold production of heat pumps by member state")
    de24 = get("28251380", "2024", "DE")
    destatis = rb["destatis_production"]["years"]
    check(abs(int(de24["quantity"]) - destatis["2024"]["units"]) <= 100, "PRODCOM Germany 2024 no longer matches Destatis's 162,400")
    check(get("28251380", "2023", "DE")["quantity_flag"] == "C", "the page says Germany's 2023 PRODCOM figure is confidential")
    v["de_prod_2024"], v["de_prod_2023"] = n(destatis["2024"]["units"]), n(destatis["2023"]["units"])
    v["de_prod_2024_prodcom"] = n(int(de24["quantity"]))
    v["de_prod_change"] = f'{rb["destatis_production"]["published_change_pct"]:.1f}%'.replace("-", "−")
    check(abs(destatis["2024"]["units"] / destatis["2023"]["units"] - 1 - rb["destatis_production"]["published_change_pct"] / 100) < 0.001,
          "Destatis's published change no longer matches its two figures")
    r25 = get("28251252", "2025")
    v["prod_2025_rev"] = n(int(r25["quantity"]))
    nr25 = get("28211400", "2025")
    check(nr25["quantity"] == "" and nr25["value_eur"] != "", "the page says 2025 PRODCOM gives no unit count for non-reversible heat pumps")
    v["prod_2025_nonrev_eur"] = f'{float(nr25["value_eur"]) / 1e9:.1f}'
    comp_prod = {y: get("28132300", str(y)) for y in range(2019, 2026)}
    v["comp_prod_2024"] = n(int(comp_prod[2024]["quantity"]))
    v["comp_prod_2025"] = n(int(comp_prod[2025]["quantity"]))
    v["comp_prod_2025_base"] = n(int(comp_prod[2025]["quantity_rounding_base"]))
    v["comp_prod_2019"] = n(int(comp_prod[2019]["quantity"]))

    # capacity against output
    jrc_units = data["benchmarks"]["eu_assembly"]["units_per_year"]
    v["prod_vs_jrc"] = pct(int(p24["quantity"]) / jrc_units, 0)
    v["prod_vs_swd"] = pct(int(p24["quantity"]) / 6_000_000, 1)
    cap_rows = [(escape(e["who"]), escape(e["measure"]), escape(e["value"]), e["year"], escape(e["class"]),
                 f'“{escape(e["quote"])}” {link(src, e["source"], e["locator"])}') for e in rb["capacity_estimates"]]
    cap_rows.append(("Eurostat PRODCOM", "EU-27 sold production, heat pumps other than air-conditioning machines", f'{n(int(p24["quantity"]))} units', "2024",
                     "Official statistic (estimate)", link(src, "prodcom", "PRODCOM DS-059358, code 28.25.13.80")))
    v["capacity_table"] = table("Which figures are capacity and which are output? Published estimates of EU heat-pump assembly capacity, and the output statistic.",
                                ["Who", "Measure", "Figure", "Year", "Class", "Words and locator"], rows(cap_rows), "Capacity and output", numeric=False)
    v["ehpa_sites"], v["ehpa_eu_sites"] = rb["ehpa_map"]["sites"], rb["ehpa_map"]["eu_sites"]
    v["jrc_factories_quote"] = escape(rb["jrc_factories"]["quote"])

    # plants
    register = read_csv("plants.csv")
    plant_rows = []
    for stage, op, town, country, product, status, capacity, output, cls, url in rb["plants_shown"]:
        check(any(r["town"].split(" ")[0] in town or town.split(" ")[0] in r["town"] for r in register if op.split(" ")[0] in r["operator"]),
              f"plant {op} {town} is not in data/plants.csv")
        plant_rows.append((f"{escape(op)}<br><span class=\"note\">{escape(town)}, {escape(country)}</span>", escape(product), escape(status),
                           escape(capacity), escape(output), f'<a href="{escape(url, quote=True)}">{escape(cls)}</a>'))
    assembly = [r for r in plant_rows if True]
    v["plant_table"] = table("<strong>Plant register (selection).</strong> Who assembles heat pumps or makes compressors in Europe, and what has been published about each plant? Capacity and output in separate columns; “not published” means no figure was found.",
                             ["Operator and place", "Product", "Status with dates", "Capacity", "Output", "Source and class"], rows(plant_rows),
                             "Heat-pump and compressor plants", numeric=False)
    v["register_rows"] = len(register)
    v["register_compressor_rows"] = sum(1 for r in register if r["stage"].startswith("compressor"))
    out_rows = [r for r in register if r["output_value"] and r["output_value"].lower() != "not published"]
    check(len(out_rows) <= 3, "more plant output figures are now in the register than the page says")
    v["register_output_rows"] = len(out_rows)

    # IEA capacity table (kept)
    gcap = data["benchmarks"]["global_final_assembly"]
    v["region_rows"] = rows((region, f"{share}%") for region, share in gcap["share_pct"].items())
    v["world_gw"], v["local_share"] = gcap["global_gw_per_year"], gcap["local_sourcing_pct_lower_bound"]
    v["rotary_share"] = data["benchmarks"]["rotary_compressors"]["china_share_pct"]

    # ---- unit sizes
    sizes = read_csv("unit_sizes.csv")

    def cbs(year, type_start):
        hit = [r for r in sizes if r["geography"] == "Netherlands" and r["year"] == year and r["type"].startswith(type_start)]
        check(len(hit) >= 1, f"no CBS row for {year} {type_start}")
        r = hit[0]
        return int(r["units"]), float(r["thermal_capacity_mw"])
    size_rows = []
    for year in rb["unit_size"]["cbs_years"]:
        u, mw = cbs(year, "all heat pumps; all buildings")
        size_rows.append((f"Netherlands, {year}", "All heat pumps commissioned", n(u), n(mw), f"{1000 * mw / u:.1f}", "Official statistic (CBS)"))
    for label, start in (("air-to-air", "air-to-air"), ("air-to-water", "air-to-water"), ("ground or water source", "ground")):
        hit = [r for r in sizes if r["geography"] == "Netherlands" and r["year"] == "2024" and r["type"].lower().startswith(start)
               and "all buildings" in r["type"]]
        check(hit, f"no CBS 2024 row for {label}")
        u, mw = int(hit[0]["units"]), float(hit[0]["thermal_capacity_mw"])
        size_rows.append(("Netherlands, 2024", f"{label.capitalize()} commissioned", n(u), n(mw), f"{1000 * mw / u:.1f}", "Official statistic (CBS)"))
    au = rb["unit_size"]["austria"]
    size_rows.append(("Austria, 2024", "Heating heat pumps sold, class above 5 to 10 kW", n(au["class_5_10"]), "—", f'{au["mean_5_10_kw"]:.1f}',
                      "Ministry-commissioned survey; class mean from 24 firms"))
    size_rows.append(("Austria, 2024", "Heating heat pumps sold, class above 10 to 20 kW", n(au["class_10_20"]), "—", f'{au["mean_10_20_kw"]:.1f}',
                      "Ministry-commissioned survey; class mean from 24 firms"))
    v["size_table"] = table("How large is a heat pump in practice? Units, thermal capacity and the average per unit, from statistics.",
                            ["Market and year", "What", "Units", "Thermal MW", "kW per unit", "Class"], rows(size_rows), "Heat-pump sizes")
    u24, mw24 = cbs("2024", "all heat pumps; all buildings")
    check(cbs("2024", "air-to-air")[0] > u24 / 2, "the page says most Dutch units commissioned in 2024 were air-to-air")
    v["nl_kw_2024"] = f"{1000 * mw24 / u24:.1f}"
    check(1000 * mw24 / u24 < data["benchmarks"]["eu_assembly"]["assumed_average_kw_thermal"], "the page says the Dutch average is below the JRC's 10 kW")
    v["au_share_5_20"] = pct((au["class_5_10"] + au["class_10_20"]) / au["domestic_total"], 0)
    v["jrc_at_nl_kw"] = f'{jrc_units * 1000 * mw24 / u24 / 1e6:.0f}'
    v["jrc_at_au_low"] = f'{jrc_units * au["mean_5_10_kw"] / 1e6:.0f}'
    v["jrc_at_au_high"] = f'{jrc_units * au["mean_10_20_kw"] / 1e6:.0f}'

    # ---- episode: sales
    sales = {s_["key"]: s_ for s_ in rb["sales"]}
    years = [str(y) for y in range(2020, 2026)]
    sales_rows = []
    for s_ in rb["sales"]:
        sales_rows.append((f'{escape(s_["market"])}<br><span class="note">{escape(s_["what"])}</span>',
                           *[n(s_["values"][y]) if y in s_["values"] else "—" for y in years],
                           link(src, s_["source"], s_["publisher"]) + f'<br><span class="note">{escape(s_["class"])}</span>'))
    v["sales_table"] = table("How far did heat-pump sales fall, and when did they recover? Units a year, by market, as published; a dash means the figure is not in the sources used.",
                             ["Market and measure", *years, "Publisher and class"], rows(sales_rows), "Heat-pump sales by market")
    de = sales["de"]["values"]
    check(de["2023"] == max(de.values()) and de["2024"] < de["2023"] and de["2025"] > de["2024"], "the German sales path no longer reads peak 2023, fall 2024, rise 2025")
    v["de_2023"], v["de_2024"], v["de_2025"] = n(de["2023"]), n(de["2024"]), n(de["2025"])
    v["de_fall"] = pct(1 - de["2024"] / de["2023"], 0)
    fr = sales["fr"]["values"]
    v["fr_2022"], v["fr_2024"], v["fr_2025"] = n(fr["2022"]), n(fr["2024"]), n(fr["2025"])
    v["fr_fall"] = pct(1 - fr["2024"] / fr["2022"], 0)
    check(fr["2025"] < fr["2024"], "the page says French air-to-water sales fell again slightly in 2025")
    pl = sales["pl"]["values"]
    v["pl_fall"] = pct(1 - pl["2023"] / pl["2022"], 0)
    hy = rb["germany_half_years"]["first_half"]
    v["chart_de_half"] = hbars("Heat pumps sold in Germany in the first half of each year, 2023 to 2026 (BDH and BWP)",
                               [(f"H1 {y}", [hy[y]], n(hy[y])) for y in ("2023", "2024", "2025", "2026")], "units", colours=(NAVY,))
    v["de_h1_2024"], v["de_h1_2026"] = n(hy["2024"]), n(hy["2026"])
    v["de_h1_change"] = pct(hy["2026"] / hy["2025"] - 1, 0)
    q1 = rb["germany_half_years"]["q1"]
    v["de_q1_2023"], v["de_q1_2024"] = n(q1["2023"]), n(q1["2024"])
    v["de_prod_vs_sales_2023"] = pct(destatis["2023"]["units"] / de["2023"] - 1, 0)

    # ---- policy and statements
    def when(item):
        return item.get("date_text") or date_text(item["date"])
    pol = sorted(rb["policy"], key=lambda p: p["date"])
    v["policy_table"] = table("What changed in subsidies and rules, and when? Dated events from official texts and association reports.",
                              ["Date", "Where", "What changed", "Source and class"],
                              rows((when(p), escape(p["where"]), escape(p["event"]), link(src, p["source"], p["class"])) for p in pol),
                              "Policy timeline", numeric=False)
    st = sorted(rb["statements"], key=lambda p: p["date"])

    def quote(p):
        text = f'“{escape(p["quote"])}”'
        if p.get("gloss"):
            text += f'<br><span class="note">In English: {escape(p["gloss"])}</span>'
        if p.get("figure"):
            text += f'<br><span class="note">{escape(p["figure"])}</span>'
        return text
    v["statement_table"] = table("What did makers and associations say about components, stocks and demand, and when? Exact words, dated.",
                                 ["Date", "Who", "Topic", "Statement", "Source and class"],
                                 rows((when(p), escape(p["who"]), escape(p["topic"]), quote(p), link(src, p["source"], p["class"])) for p in st),
                                 "Dated statements", numeric=False)
    v["europe_2024_quote"] = escape(rb["europe_totals"][0]["quote"])
    v["europe_2025_quote"] = escape(rb["europe_totals"][1]["quote"])

    # ---- legal and refrigerant rules
    legal = rb["legal"]
    v["legal_table"] = table("What does each customs line hold, by its legal text? Combined Nomenclature 2026 (unchanged for 2027).",
                             ["CN code", "Legal text (extract)", "Quantity recorded", "What it holds, and what is unclear"],
                             rows((escape(l["code"]), f'“{escape(l["text"])}”', escape(l["unit"]), escape(l["holds"])) for l in legal["lines"]),
                             "Customs lines and their legal texts", numeric=False)
    v["hs2017_quote"] = escape(legal["hs2017_quote"])
    v["cnen_finding"] = escape(legal["cnen_finding"])
    f = rb["fgas"]
    v["annex_table"] = table("Which refrigerant bans apply to heat pumps, and from when? Regulation (EU) 2024/573, Annex IV, exact wording of the points on heat pumps.",
                             ["Point", "Date of prohibition", "Products"], rows((p["point"], p["date"], escape(p["text"])) for p in f["annex_iv"]),
                             "F-gas bans for heat pumps", numeric=False)
    v["exemption_1"], v["exemption_2"] = escape(f["exemption_article1"]), escape(f["exemption_article1_2"])
    v["exemption_dates"], v["exemption_recital6"], v["exemption_request"] = (escape(f[k]) for k in ("exemption_dates", "exemption_recital6", "request"))

    # ---- statements on compressors and capacity, quoted
    cst = {s_["who"]: s_ for s_ in rb["compressor_statements"]}
    v["jrc_comp_quote"] = escape(rb["compressor_statements"][0]["quote"])
    v["swd_comp_quote"] = escape(rb["compressor_statements"][1]["quote"])
    v["iea_comp_quote"] = escape(rb["compressor_statements"][2]["quote"])
    v["qual_finding"] = escape(rb["qualification"]["finding"])
    v["per_unit_quote"] = escape(rb["qualification"]["compressors_per_unit_quote"])

    # ---- findings
    v["deck"] = escape(f"EU plants sold {v['prod_2024']} heat pumps in 2024 against published capacity estimates of more than 6 million and 7.7 million units a year. "
                       f"In 2025 China supplied {pct(hp_cn_eur, 1)} of the finished heat pumps the EU imported from outside the bloc by value, "
                       f"and {pct(comp_cn_units, 0)} of the hermetic compressors by number.")
    return v, c


def render_filed(data):
    """The modelled illustration and follow-up filed on 25 November 2026, rendered unchanged."""
    model = data["model"]
    point = model["point"]
    result = data["model_results"]
    target = data["benchmarks"]["eu_assembly"]
    review = data["second_review"]
    commission = review["commission_capacity"]
    recovery = review["backlog_results"]
    first_case = recovery["cases"][0]
    recovery_months = recovery["through_month"] - point["months"]
    initial_backlog = first_case["backlog_at_initial_horizon"]
    extra_units = (initial_backlog + recovery_months - 1) // recovery_months

    def erows(items):
        return "\n".join("<tr>" + f'<th scope="row">{escape(str(label))}</th>' + "".join(f"<td>{escape(str(cell))}</td>" for cell in cells) + "</tr>"
                         for label, *cells in items)
    capacity_crosswalk = erows((
        (f'European Commission (2025), {commission["reference_year"]}', f'About {commission["existing_gw_thermal"]} GW thermal',
         "Heat-pump final assembly. The section discusses residential hydronic equipment. The estimate does not give a technology breakdown or a kW-per-unit conversion.",
         f'More than {commission["announced_expansion_gw_thermal_lower_bound"]} GW thermal of expansions reported separately.'),
        (f'JRC (2025), {target["vintage"]}', f'{target["units_per_year"] / 1e6:g} million units per year, or {target["reported_gw_thermal_per_year"]} GW thermal',
         f'Mixed heat-pump types. Plant compilation with estimates for missing capacity. Uses {target["assumed_average_kw_thermal"]} kW per unit.',
         "Figure 28 separates planned plants from the estimate for existing factories."),
    ))
    recovery_rows = erows((case["label"], case["assumptions"]["extra_receipts"], case["cancelled_orders"], case["peak_backlog"],
                           f'{case["production"]:,}', case["closing_backlog"], case["clearance_month"] or "Still open") for case in recovery["cases"])
    scenarios = {case["id"]: case for case in result["scenarios"]}
    base_case = scenarios["shock"]
    changes = {"open": "Normal receipts", "shock": "Base interruption",
               "assembly": f'{scenarios["assembly"]["settings"]["monthly_assembly"]:,} units/month',
               "replacement": f'{scenarios["replacement"]["settings"]["replacement_capacity_per_month"]:,} compressors/month after qualification',
               "qualified": "No qualification delay", "stock": f'{scenarios["stock"]["settings"]["opening_stock"]:,} compressors at start'}
    scenario_rows = erows((case["label"], changes[case["id"]], f'{case["production"]:,}', f'{case["unmet_orders"]:,}', f'{case["production_lost_to_shock"]:,}')
                          for case in scenarios.values())
    month_rows = erows((row["month"], row["total_receipts"], row["replacement_receipts"], row["stock_draw"], row["ending_stock"], row["production"], row["unmet_orders"])
                       for row in base_case["monthly"])
    stocks = model["sensitivity"]["opening_stock"]
    delays = model["sensitivity"]["qualification_delay_months"]
    at_point = [case for case in result["sensitivity"] if case["monthly_demand"] == point["monthly_demand"]
                and case["replacement_capacity_per_month"] == point["replacement_capacity_per_month"]]
    losses = {(case["opening_stock"], case["qualification_delay_months"]): case["production_lost_to_shock"] for case in at_point}
    return {
        "f_review_date": review["date"], "f_capacity_crosswalk": capacity_crosswalk,
        "f_compressor_configuration": escape(review["compressor"]["configuration"]),
        "f_recovery_rows": recovery_rows,
        "f_regular_receipts": f'{point["normal_domestic_receipts"] + point["normal_import_receipts"]:,}',
        "f_recovery_first": point["months"] + 1, "f_recovery_last": recovery["through_month"],
        "f_delivered_initial": f'{first_case["delivered_by_initial_horizon"]:,}',
        "f_example_cancellations": max(case["cancelled_orders"] for case in recovery["cases"]),
        "f_initial_backlog": initial_backlog, "f_required_extra": extra_units * point["compressors_per_unit"],
        "f_recovery_rate": f'{point["monthly_demand"] + extra_units:,}',
        "f_nameplate_count": f'{target["units_per_year"] / 1e6:g}', "f_assumed_kw": target["assumed_average_kw_thermal"],
        "f_eu_nameplate_gw": target["reported_gw_thermal_per_year"], "f_flat_gw": target["flat_annual_deployment_gw_thermal"],
        "f_growth_gw": target["growth_path_2030_deployment_gw_thermal"],
        "f_flat_ratio": f'{data["assembly_comparison"]["coverage_of_flat_path"]:.0%}',
        "f_growth_ratio": f'{data["assembly_comparison"]["coverage_of_growth_path_in_2030"]:.0%}',
        "f_scenario_rows": scenario_rows, "f_month_rows": month_rows,
        "f_lost_imports_per_month": point["exposed_import_receipts"] * point["shock_cut_pct"] // 100,
        "f_assembly_loss": f'{scenarios["assembly"]["production_lost_to_shock"]:,}',
        "f_min_replacement": min(model["sensitivity"]["replacement_capacity_per_month"]),
        "f_max_replacement": max(model["sensitivity"]["replacement_capacity_per_month"]),
        "f_min_orders": f'{min(model["sensitivity"]["monthly_demand"]):,}', "f_max_orders": f'{max(model["sensitivity"]["monthly_demand"]):,}',
        **{f"f_{key}": f"{value:,}" for key, value in point.items()},
        "f_delay_head": "".join(f'<th scope="col">{delay} months</th>' for delay in delays),
        "f_loss_grid": erows((f"{stock:,}", *(f"{losses[stock, delay]:,}" for delay in delays)) for stock in stocks),
        "f_low_loss": f'{result["production_lost_range"][0]:,}', "f_high_loss": f'{result["production_lost_range"][1]:,}',
    }


def prepare(data):
    """Add the filed model's results to the inputs, as the filed text expects them."""
    target = data["benchmarks"]["eu_assembly"]
    capacity_rate = target["units_per_year"] * target["assumed_average_kw_thermal"] / 1_000_000
    check(capacity_rate == target["reported_gw_thermal_per_year"], "the JRC nameplate conversion no longer reproduces its published 77 GW")
    data["assembly_comparison"] = {
        "status": "Filed 25 November 2026; superseded 13 December 2026. Nameplate with an assumed 10 kW per unit, against modelled paths.",
        "coverage_of_flat_path": capacity_rate / target["flat_annual_deployment_gw_thermal"],
        "coverage_of_growth_path_in_2030": capacity_rate / target["growth_path_2030_deployment_gw_thermal"],
    }
    data["model_results"] = evaluate(data["model"])
    data["second_review"]["backlog_results"] = evaluate_recovery(data["model"]["point"], data["second_review"]["backlog"])
    return data


def page_and_data():
    data = prepare(json.loads(INPUTS.read_text(encoding="utf-8")))
    trade = json.loads(TRADE.read_text(encoding="utf-8"))
    values, c = render(data, trade)
    values.update(render_filed(data))
    links = {key: link(data["sources"], key) for key in data["sources"]}
    values.update({f"src_{k}": v for k, v in links.items()})
    values.update({"title": escape(TITLE), "date": data["rebuild"]["date"], "date_text": date_text(data["rebuild"]["date"])})
    page = Template((HERE / "article.html.in").read_text(encoding="utf-8")).substitute(values)
    check("$" not in page.replace("$$", ""), "an unfilled placeholder is left on the page")
    hp = c["year"]["84186100"]["imp"]
    comp = c["year"]["84143081"]["imp"]
    data.update({
        "title": "Heat-pump chain", "h1": TITLE, "deck": values["deck"], "published": True,
        "chokepoint": {
            "product": "Heat pumps", "stage": "Compatible compressors", "mechanism": "capability",
            "physics": "Compressor supply depends on the refrigerant, operating range, drive and qualification",
            "holder": "China (declared origin of EU imports)",
            "share": (f"{pct(hp['china_eur'] / hp['eur'])} of EU-27 extra-EU imports of heat pumps by value and "
                      f"{pct(comp['china_units'] / comp['units'])} of hermetic compressors above 0.4 kW by number (2025); "
                      f"about 90% of world rotary compressor capacity (IEA estimate, 2024)"),
            "control": "—", "conf": "estimate", "research": True,
        },
        "rebuild_results": {
            "eu_imports_2025": {code: c["year"][code]["imp"] for code in LINES},
            "eu_exports_2025": {code: c["year"][code]["exp"] for code in LINES if c["year"][code]["exp"]},
        },
    })
    return page, data


def build():
    page, data = page_and_data()
    (HERE / "out" / "heat_pump_chain.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (HERE / "heat-pump-chain.html").write_text(page, encoding="utf-8", newline="\n")
    print("Built heat-pump-chain.html")


if __name__ == "__main__":
    build()
