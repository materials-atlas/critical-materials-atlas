"""Build the optical-fibre study page and its evidence JSON.

Reads only files in this folder: evidence_inputs.json, article.html.in, data/*.json (written by
fetch_comext_lines.py, fetch_cablemap_counts.py and pull_europe_own.py, and the hand-made
data/plants.json), comext_germanium.json (table of 12 December 2026) and out/fibre_trade.json (the
frozen BACI extract). No network access. Run from the repository root:

    python fibre-optics-chain/record_fibre.py

Every number on the page is computed here. The build stops with a plain message when a sentence
on the page would no longer match the data.
"""
from __future__ import annotations

from calendar import month_name
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "fibre_trade.json"
COMEXT = HERE / "comext_germanium.json"
OUT = HERE / "out" / "fibre_chain.json"
ARTICLE = HERE / "fibre-optics-chain.html"

TITLE = "Germanium in optical fibre and the suppliers of submarine cables"
DECK = ("Standard optical fibre has a germanium-doped core. The quantity is small and known only from estimates. "
        "Fibre for the longest submarine cables is offered with a pure silica core. "
        "Four suppliers built 83% of submarine cable length between 2020 and 2024.")
BYLINE_DATE = "2026-12-13"

NAMES = {"CN": "China", "US": "United States", "JP": "Japan", "GB": "United Kingdom", "CH": "Switzerland", "KR": "South Korea",
         "HK": "Hong Kong", "CA": "Canada", "RU": "Russia", "TW": "Taiwan", "AU": "Australia", "ZA": "South Africa", "IN": "India",
         "NO": "Norway", "MA": "Morocco", "TR": "Türkiye", "ID": "Indonesia", "TN": "Tunisia", "IL": "Israel", "AE": "United Arab Emirates",
         "VN": "Viet Nam", "SG": "Singapore", "GE": "Georgia", "LI": "Liechtenstein", "BR": "Brazil", "MX": "Mexico", "TH": "Thailand",
         "BE": "Belgium", "DE": "Germany", "FR": "France", "NL": "Netherlands", "RO": "Romania", "IE": "Ireland", "AT": "Austria",
         "IT": "Italy", "ES": "Spain", "PL": "Poland", "SE": "Sweden", "CZ": "Czechia", "DK": "Denmark", "FI": "Finland", "PT": "Portugal",
         "HU": "Hungary", "GR": "Greece", "SK": "Slovakia", "EE": "Estonia", "LV": "Latvia"}
YEARS = ["2022", "2023", "2024", "2025"]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def t1(kg):
    if 0 < abs(kg) < 50:
        return "&lt;0.1" if kg > 0 else "&gt;-0.1"
    return f"{kg / 1000:,.1f}"


def t0(kg):
    return f"{kg / 1000:,.0f}"


def name(code):
    if code not in NAMES:
        raise SystemExit(f"fibre page: no display name for {code}")
    return NAMES[code]


def need(ok, message):
    if not ok:
        raise SystemExit("fibre page text no longer matches the data: " + message)


def row(label, cells, numeric=True, head_html=None):
    cls = ' class="n"' if numeric else ""
    head = head_html if head_html is not None else escape(str(label))
    return f'<tr><th scope="row">{head}</th>' + "".join(f"<td{cls}>{c}</td>" for c in cells) + "</tr>"


def table(caption, aria, heads, rows, first="Measure"):
    th = f'<th scope="col">{escape(first)}</th>' + "".join(f'<th scope="col" class="n">{escape(h)}</th>' for h in heads)
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(aria, quote=True)}">\n<table>\n'
            f"<caption>{caption}</caption>\n<thead><tr>{th}</tr></thead>\n<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>\n</div>")


# ---------------------------------------------------------------- germanium metal, CN 8112 92 95

def metal_results(metal, inputs):
    annual = defaultdict(lambda: defaultdict(lambda: {"kg": 0, "eur": 0}))
    for r in metal["annual_by_origin"]:
        annual[r["period"]][r["origin"]] = {"kg": r["kg"], "eur": r["eur"]}
    monthly = metal["monthly_by_importer_and_origin"]
    months = sorted({r["period"] for r in monthly})
    need(months[0] == "2022-01" and months[-1] == "2026-09", "the monthly series no longer runs from January 2022 to September 2026")

    def agg(rows, period_test, key):
        out = defaultdict(lambda: {"kg": 0, "eur": 0})
        for r in rows:
            if period_test(r["period"]):
                k = key(r)
                out[k]["kg"] += r["kg"]
                out[k]["eur"] += r["eur"]
        return out

    jan_sep = {y: agg(monthly, lambda p, y=y: p[:4] == y and int(p[5:]) <= 9, lambda r: r["origin"]) for y in ("2024", "2025", "2026")}
    for y in YEARS:      # twelve months against the annual figure
        m = agg(monthly, lambda p, y=y: p[:4] == y, lambda r: r["origin"])
        total_m, total_a = sum(v["kg"] for v in m.values()), metal["annual_totals"][y]["kg"]
        need(abs(total_m - total_a) <= max(300, 0.02 * total_a), f"the months of {y} no longer add to the annual total")

    periods = ["2019", "2020", "2021", *YEARS]
    cols = {p: annual[p] for p in periods}
    cols["Jan–Sep 2025"] = jan_sep["2025"]
    cols["Jan–Sep 2026"] = jan_sep["2026"]
    totals = {p: {u: sum(v[u] for v in c.values()) for u in ("kg", "eur")} for p, c in cols.items()}
    for p in periods:
        need(totals[p] == {u: metal["annual_totals"][p][u] for u in ("kg", "eur")}, f"origins no longer add to the published total for {p}")
    china_share = {p: cols[p]["CN"]["kg"] / totals[p]["kg"] for p in cols}
    shown = ["CN", "US", "JP", "GB", "CH", "KR", "HK"]
    uv_cn = {p: cols[p]["CN"]["eur"] / cols[p]["CN"]["kg"] for p in cols}
    other = {p: {u: totals[p][u] - cols[p]["CN"][u] for u in ("kg", "eur")} for p in cols}

    by_state = {}
    for label, test in (("2023", lambda p: p[:4] == "2023"), ("2024", lambda p: p[:4] == "2024"), ("2025", lambda p: p[:4] == "2025"),
                        ("Jan–Sep 2026", lambda p: p[:4] == "2026")):
        by_state[label] = agg(monthly, test, lambda r: (r["importer"], "CN" if r["origin"] == "CN" else "other"))

    change = {o: cols["2025"][o]["kg"] - cols["2024"][o]["kg"] for o in set(cols["2025"]) | set(cols["2024"])}
    rose = sorted(((o, d) for o, d in change.items() if o != "CN" and d > 0), key=lambda x: -x[1])
    replaced = sum(change[o] for o in ("JP", "US", "GB", "CH"))

    q = defaultdict(lambda: {"CN": 0, "other": 0})
    for r in monthly:
        y, m = r["period"][:4], int(r["period"][5:])
        q[f"{y} Q{(m - 1) // 3 + 1}"]["CN" if r["origin"] == "CN" else "other"] += r["kg"]
    cn_month = agg(monthly, lambda p: True, lambda r: (r["period"], "CN" if r["origin"] == "CN" else "other"))

    # flagged cells: value per kg far below the European metal price of the year
    price = inputs["germanium_market"]["price_metal_usd_per_kg"]
    ratio = inputs["metal_low_value_ratio"]
    low = []
    for r in metal["annual_by_importer_and_origin"]:
        if r["period"] in price and r["kg"] >= 100 and r["eur"] / r["kg"] < ratio * price[r["period"]]:
            low.append(r)

    mk = inputs["germanium_market"]
    dest = mk["china_export_destinations_2025"]
    mirror = {s: dest[n] * mk["china_metal_exports_jan_sep_kg"]["2025"] for s, n in (("BE", "Belgium"), ("DE", "Germany"))}
    eu_cn_jan_sep_2025 = agg(monthly, lambda p: p[:4] == "2025" and int(p[5:]) <= 9, lambda r: (r["importer"], r["origin"]))
    mirror_eu = {s: eu_cn_jan_sep_2025[(s, "CN")]["kg"] for s in ("BE", "DE")}

    exports = defaultdict(lambda: defaultdict(lambda: {"kg": 0, "eur": 0}))
    for r in metal["exports_by_destination"]:
        exports[r["period"]][r["destination"]] = {"kg": r["kg"], "eur": r["eur"]}

    ro_us25 = sum(r["kg"] for r in metal["annual_by_importer_and_origin"] if r["period"] == "2025" and r["importer"] == "RO" and r["origin"] == "US")
    res = {"ro_us25": ro_us25, "cols": cols, "totals": totals, "china_share": china_share, "shown": shown, "uv_cn": uv_cn, "other": other,
           "by_state": by_state, "change": change, "rose": rose, "replaced": replaced, "quarters": dict(q),
           "cn_month": cn_month, "low_value_cells": low, "mirror_usgs": mirror, "mirror_eu": mirror_eu,
           "exports": exports, "export_totals": metal["export_totals"]}

    # sentences on the page
    need(round(100 * china_share["2024"]) == 89 and round(100 * china_share["2025"]) == 53, "China's share no longer falls from 89% to 53%")
    need(cn_month[("2023-08", "CN")]["kg"] > 1000 and cn_month[("2023-09", "CN")]["kg"] < 10, "the September 2023 gap is no longer in the record")
    need(all(cn_month[(f"2025-0{m}", "CN")]["kg"] < 100 for m in (4, 5, 6, 9)), "China-origin mass is no longer under 100 kg in April, May, June and September 2025")
    need(totals["2025"]["kg"] < 0.45 * totals["2024"]["kg"], "the 2025 total is no longer less than half of 2024")
    need(replaced < 0.2 * -change["CN"], "the other origins no longer make up less than a fifth of China's fall")
    need([o for o, _ in rose[:4]] == ["JP", "US", "GB", "CH"], "Japan, the United States, the United Kingdom and Switzerland are no longer the four largest gains, in that order")
    need(uv_cn["Jan–Sep 2026"] > 3 * uv_cn["2024"], "the China-origin value per kilogram is no longer more than three times its 2024 level")
    need(by_state["2024"][("BE", "CN")]["kg"] > 5 * by_state["2025"][("BE", "CN")]["kg"], "Belgium's China-origin imports no longer fell more than fivefold")
    need(abs(by_state["2025"][("DE", "CN")]["kg"] - by_state["2024"][("DE", "CN")]["kg"]) < 0.1 * by_state["2024"][("DE", "CN")]["kg"],
         "Germany's China-origin imports are no longer within 10% of their 2024 level")
    need(abs(mirror_eu["BE"] - mirror["BE"]) < 0.05 * mirror["BE"], "Belgium's record no longer matches China's reported exports to Belgium within 5%")
    need(mirror_eu["DE"] < mirror["DE"], "Germany's record is no longer below China's reported exports to Germany")
    need(max(exports["2025"], key=lambda d: exports["2025"][d]["kg"]) == "US", "the United States is no longer the largest destination of EU exports")
    return res


def metal_tables(r, inputs):
    cols = list(r["cols"])
    rows = []
    for o in r["shown"]:
        rows.append(row(name(o), [t1(r["cols"][p][o]["kg"]) if r["cols"][p][o]["kg"] else "–" for p in cols]))
    rest = {p: r["totals"][p]["kg"] - sum(r["cols"][p][o]["kg"] for o in r["shown"]) for p in cols}
    rows.append(row("Other origins", [t1(rest[p]) for p in cols]))
    rows.append(row("All origins outside the EU", [f"<b>{t1(r['totals'][p]['kg'])}</b>" for p in cols]))
    rows.append(row("China's share of the mass", [pct(r["china_share"][p]) for p in cols]))
    rows.append(row("Value, all origins, EUR million", [f"{r['totals'][p]['eur'] / 1e6:,.1f}" for p in cols]))
    rows.append(row("Value per kilogram, China origin, EUR", [f"{r['uv_cn'][p]:,.0f}" for p in cols]))
    rows.append(row("Value per kilogram, other origins, EUR", [f"{r['other'][p]['eur'] / r['other'][p]['kg']:,.0f}" for p in cols]))
    origin_table = table("EU-27 imports of unwrought germanium and germanium powders (CN 8112 92 95) from outside the EU, by declared origin. "
                         "Tonnes of net mass unless stated. The columns for January to September are built from the monthly records. "
                         "Eurostat Comext, data updated 13 November 2026.",
                         "EU germanium metal imports by declared origin, 2019 to 2026", cols, rows, first="Declared origin")

    labels = list(r["by_state"])
    states = sorted({s for lab in labels for (s, _) in r["by_state"][lab]},
                    key=lambda s: -sum(r["by_state"][lab][(s, o)]["kg"] for lab in labels for o in ("CN", "other")))
    top = [s for s in states if max(r["by_state"][lab][(s, o)]["kg"] for lab in labels for o in ("CN", "other")) >= 300]
    srows = []
    for s in top:
        cells = []
        for lab in labels:
            cells += [t1(r["by_state"][lab][(s, "CN")]["kg"]), t1(r["by_state"][lab][(s, "other")]["kg"])]
        srows.append(row(name(s), cells))
    cells = []
    for lab in labels:
        for o in ("CN", "other"):
            cells.append(t1(sum(r["by_state"][lab][(s, o)]["kg"] for s in states if s not in top)))
    srows.append(row("Other member states", cells))
    heads = [f"{lab}, {'China' if o == 'CN' else 'other origins'}" for lab in labels for o in ("CN", "other")]
    state_table = table("The same imports by importing member state, split into China origin and all other origins. Tonnes. "
                        "Built from the monthly records. Member states that never reach 0.3 tonnes in a cell are pooled.",
                        "EU germanium metal imports by member state", heads, srows, first="Importing member state")

    crow = []
    for o, d in sorted(r["change"].items(), key=lambda x: x[1]):
        if abs(d) >= 100:
            crow.append(row(name(o), [t1(r["cols"]["2024"][o]["kg"]), t1(r["cols"]["2025"][o]["kg"]), f"{d / 1000:+,.1f}"]))
    rest_d = sum(d for o, d in r["change"].items() if abs(d) < 100)
    crow.append(row("Other origins", ["", "", f"{rest_d / 1000:+,.1f}"]))
    crow.append(row("All origins", [t1(r["totals"]["2024"]["kg"]), t1(r["totals"]["2025"]["kg"]),
                                    f"{(r['totals']['2025']['kg'] - r['totals']['2024']['kg']) / 1000:+,.1f}"]))
    change_table = table("Change in EU-27 imports under CN 8112 92 95 from 2024 to 2025, by declared origin. Tonnes. Origins that moved by at least 0.1 tonnes are shown.",
                         "Change in EU germanium metal imports by origin, 2024 to 2025", ["2024", "2025", "Change"], crow, first="Declared origin")

    mrows = []
    for period in [*(f"2023-{m:02d}" for m in range(7, 13)), *(f"2025-{m:02d}" for m in range(1, 13))]:
        y, m = period.split("-")
        mrows.append(row(f"{month_name[int(m)]} {y}", [f'{r["cn_month"][(period, "CN")]["kg"]:,}', f'{r["cn_month"][(period, "other")]["kg"]:,}']))
    month_table = table("EU-27 imports under CN 8112 92 95 by month, kilograms: China origin and all other origins, July to December 2023 and the twelve months of 2025.",
                        "EU germanium metal imports by month around the two control dates", ["China origin, kg", "Other origins, kg"], mrows, first="Month")

    xrows = []
    for d in ("US", "GB", "JP", "CH", "CN", "KR"):
        xrows.append(row(name(d), [t1(r["exports"][y][d]["kg"]) if r["exports"][y][d]["kg"] else "–" for y in YEARS]))
    xrows.append(row("All destinations outside the EU", [t1(r["export_totals"][y]["kg"]) for y in YEARS]))
    xrows.append(row("Value, EUR million", [f'{r["export_totals"][y]["eur"] / 1e6:,.1f}' for y in YEARS]))
    export_table = table("EU-27 exports under CN 8112 92 95 to outside the EU, by destination. Tonnes.",
                         "EU germanium metal exports by destination", YEARS, xrows, first="Destination")
    return origin_table, state_table, change_table, month_table, export_table


def quarter_chart(q):
    keys = sorted(q)
    vmax = max(v["CN"] + v["other"] for v in q.values())
    w_label, w_bar, h_row, top = 64, 260, 18, 22
    height = top + h_row * len(keys) + 40
    out = [f'<figure class="plot"><div class="plot-wrap"><svg viewBox="0 0 420 {height}" role="img" aria-label="EU imports of germanium metal by quarter, China origin and other origins" style="width:100%;max-width:640px;height:auto;font:11px system-ui,sans-serif">',
           f'<text x="{w_label}" y="12" fill="#1a1f24">Tonnes a quarter</text>',
           f'<rect x="{w_label + 110}" y="4" width="10" height="10" fill="#15323a"/><text x="{w_label + 124}" y="13" fill="#1a1f24">China origin</text>',
           f'<rect x="{w_label + 200}" y="4" width="10" height="10" fill="#b7791f"/><text x="{w_label + 214}" y="13" fill="#1a1f24">Other origins</text>']
    for i, k in enumerate(keys):
        y = top + i * h_row
        cn, ot = q[k]["CN"], q[k]["other"]
        wc, wo = w_bar * cn / vmax, w_bar * ot / vmax
        out.append(f'<text x="{w_label - 6}" y="{y + 12}" text-anchor="end" fill="#1a1f24">{k}</text>')
        out.append(f'<rect x="{w_label}" y="{y + 2}" width="{wc:.1f}" height="{h_row - 5}" fill="#15323a"><title>{k}: China origin {cn / 1000:.1f} t</title></rect>')
        out.append(f'<rect x="{w_label + wc:.1f}" y="{y + 2}" width="{wo:.1f}" height="{h_row - 5}" fill="#b7791f"><title>{k}: other origins {ot / 1000:.1f} t</title></rect>')
        out.append(f'<text x="{w_label + wc + wo + 4:.1f}" y="{y + 12}" fill="#1a1f24">{(cn + ot) / 1000:.1f}</text>')
    y = top + h_row * len(keys) + 16
    out.append(f'<text x="{w_label}" y="{y}" fill="#5b6770">Export licensing from 1 August 2023 (2023 Q3).</text>')
    out.append(f'<text x="{w_label}" y="{y + 14}" fill="#5b6770">Clause on the United States from 3 December 2024 (2024 Q4).</text>')
    out.append("</svg></div><figcaption>EU-27 imports under CN 8112 92 95 from outside the EU, by quarter, tonnes of net mass. Values at the bar ends are the quarter's total. Eurostat Comext.</figcaption></figure>")
    return "\n".join(out)


# ---------------------------------------------------------------- germanium dioxide and tetrachloride baskets

def compound_results(comp, inputs):
    cl = inputs["customs_lines"]
    th = cl["dioxide_threshold_eur_per_kg"]
    ge_frac = inputs["germanium_market"]["dioxide_germanium_fraction_usgs"]
    ox = comp["lines"]["28256000"]["rows"]
    chl = comp["lines"]["28273985"]["rows"]
    res = {"dioxide": {}, "chloride": {}}
    for y in YEARS:
        rows = [r for r in ox if r["period"] == y]
        tot = {u: sum(r[u] for r in rows) for u in ("kg", "eur")}
        cand = {}
        for k, t in th.items():
            sel = [r for r in rows if r["kg"] and r["eur"] / r["kg"] >= t]
            cand[k] = {"kg": sum(r["kg"] for r in sel), "eur": sum(r["eur"] for r in sel), "cells": sel}
        origins = defaultdict(int)
        for r in cand["central"]["cells"]:
            origins[r["origin"]] += r["kg"]
        res["dioxide"][y] = {"total": tot, "candidates": {k: {"kg": v["kg"], "eur": v["eur"]} for k, v in cand.items()},
                             "ge_kg": {k: v["kg"] * ge_frac for k, v in cand.items()}, "origins": dict(origins)}
        rows = [r for r in chl if r["period"] == y]
        tot = {u: sum(r[u] for r in rows) for u in ("kg", "eur")}
        sel = [r for r in rows if r["kg"] and r["eur"] / r["kg"] >= cl["chloride_threshold_eur_per_kg"]]
        pairs = defaultdict(int)
        for r in sel:
            pairs[(r["importer"], r["origin"])] += r["kg"]
        res["chloride"][y] = {"total": tot, "high": {"kg": sum(r["kg"] for r in sel), "eur": sum(r["eur"] for r in sel)},
                              "max_ge_kg": sum(r["kg"] for r in sel) * cl["teck_ge_in_gecl4"], "pairs": {f"{a}-{b}": v for (a, b), v in pairs.items()}}
    for code in ("81129221", "81129940"):
        res[code] = comp["lines"][code]["annual_totals"]
    floors = {"28256000": th["central"], "28273985": cl["chloride_threshold_eur_per_kg"], "28121990": cl["chloride_threshold_eur_per_kg"]}
    res["intra"], res["nonmetal_chloride"] = {}, {}
    for code, floor in floors.items():
        res["intra"][code] = {}
        for y in YEARS:
            sel = [r for r in comp["lines"][code]["arrivals_from_member_states"] if r["period"] == y and r["kg"] and r["eur"] / r["kg"] >= floor]
            res["intra"][code][y] = {"kg": sum(r["kg"] for r in sel), "max_cell_kg": max([r["kg"] for r in sel] or [0])}
    for y in YEARS:
        sel = [r for r in comp["lines"]["28121990"]["rows"] if r["period"] == y and r["kg"] and r["eur"] / r["kg"] >= floors["28121990"]]
        res["nonmetal_chloride"][y] = {"kg": sum(r["kg"] for r in sel)}
    need(max(res["intra"]["28256000"][y]["kg"] for y in YEARS) < 3000, "oxide-line arrivals at dioxide prices are no longer under 3 tonnes a year")
    need(max(res["intra"]["28273985"][y]["kg"] for y in YEARS) < 100, "chloride-line arrivals at high prices are no longer under 0.1 tonnes a year")
    need(max(res["nonmetal_chloride"][y]["kg"] for y in YEARS) < 2000, "high-value cells of 2812 19 90 are no longer under 2 tonnes a year")
    d, c = res["dioxide"], res["chloride"]
    need(all(d[y]["candidates"]["central"]["kg"] < 0.002 * d[y]["total"]["kg"] for y in YEARS), "the dioxide candidates are no longer under 0.2% of the line")
    need(all(d[y]["candidates"]["central"]["kg"] < 5000 for y in YEARS), "the central dioxide estimate is no longer under 5 tonnes in every year")
    need(max(d[y]["candidates"]["low"]["kg"] for y in YEARS) < 20000, "the low-threshold dioxide estimate is no longer under 20 tonnes")
    need(all(c[y]["high"]["kg"] < 10000 for y in YEARS), "the high-value chloride cells are no longer under 10 tonnes a year")
    need(all(d[y]["total"]["eur"] / d[y]["total"]["kg"] < 10 for y in YEARS), "the dioxide line no longer averages under EUR 10 per kilogram")
    need(all(d[y]["candidates"]["central"]["kg"] < 1000 for y in YEARS), "the central dioxide estimate is no longer under one tonne in every year")
    need(min(inputs["germanium_market"]["us_imports_dioxide_kg"].values()) > 10 * max(d[y]["ge_kg"]["central"] for y in YEARS), "US dioxide imports are no longer ten times the EU central estimate")
    return res


def compound_tables(c, inputs):
    th = inputs["customs_lines"]["dioxide_threshold_eur_per_kg"]
    rows = []
    for y in YEARS:
        d = c["dioxide"][y]
        top = ", ".join(f"{name(o)} {v:,} kg" for o, v in sorted(d["origins"].items(), key=lambda x: -x[1])[:3]) or "none"
        rows.append(row(y, [t0(d["total"]["kg"]), f'{d["total"]["eur"] / d["total"]["kg"]:,.1f}',
                            t1(d["candidates"]["central"]["kg"]), f'{d["candidates"]["central"]["eur"] / 1e6:,.2f}',
                            t1(d["ge_kg"]["central"]), f'{t1(d["candidates"]["high"]["kg"])} to {t1(d["candidates"]["low"]["kg"])}', escape(top)]))
    dioxide = table(f"Modelled. CN 2825 60 00 (germanium oxides and zirconium dioxide), EU-27 imports from outside the EU. "
                    f"A cell is one importing member state and one declared origin in one year. Cells declared at EUR {th['central']} a kilogram or more are counted as germanium dioxide; "
                    f"the range moves the threshold to EUR {th['high']} and to EUR {th['low']}. Germanium content at 69%, the factor USGS uses.",
                    "Germanium dioxide inside the EU oxide basket line, estimated from declared values",
                    ["Whole line, tonnes", "Whole line, EUR per kg", f"Cells at EUR {th['central']}/kg or more, tonnes", "Their value, EUR million",
                     "Germanium content, tonnes", f"Range, tonnes (EUR {th['high']} to {th['low']})", "Main origins of the counted cells"], rows, first="Year")
    rows = []
    for y in YEARS:
        h = c["chloride"][y]
        rows.append(row(y, [t0(h["total"]["kg"]), t1(h["high"]["kg"]), f'{h["high"]["eur"] / 1e6:,.2f}', t1(h["max_ge_kg"])]))
    thr = inputs["customs_lines"]["chloride_threshold_eur_per_kg"]
    chloride = table(f"CN 2827 39 85 (other chlorides), EU-27 imports from outside the EU. Cells declared at EUR {thr} a kilogram or more, and the germanium they would hold "
                     f"if all of them were germanium tetrachloride (33.86% germanium). An upper bound: no record says what these cells contain.",
                     "High-value cells of the EU residual chloride line", ["Whole line, tonnes", f"Cells at EUR {thr}/kg or more, tonnes", "Their value, EUR million",
                                                                           "Germanium if all were tetrachloride, tonnes"], rows, first="Year")
    return dioxide, chloride


# ---------------------------------------------------------------- fibre and cable trade, production

def europe_results(eo):
    p = eo["products"]
    res = {}
    for k in ("optical_fibre", "cables", "glass_rods"):
        prod = p[k]
        cn = {o["origin"]: o for o in prod["origins"]}
        res[k] = {"imports": prod["imports_by_year"], "exports": prod["exports_by_year"],
                  "china_share_kg": {y: cn["CN"]["kg"][y] / prod["imports_by_year"][y]["kg"] for y in YEARS},
                  "top_2025": sorted(prod["origins"], key=lambda o: -o["kg"]["2025"])[:5],
                  "members_2025": prod["members_2025"][:5]}
    gp = {}
    for pr in p["germanium"]["production"]:
        for y, v in pr["years"].items():
            de = next((m for m in v["members_published"] if m["country"] == "DE"), None)
            gp[y] = {"eu_kg": v["eu27"]["quantity"], "eu_flag": v["eu27"]["quantity_flag"], "eu_base": v["eu27"]["quantity_rounding_base"],
                     "eu_eur": v["eu27"]["value_eur"], "de_kg": de and de["quantity"], "de_eur": de and de["value_eur"], "confidential": v["members_confidential"]}
    fp = {}
    for k, code_key in (("optical_fibre", "fibre"), ("cables", "cable")):
        for pr in p[k]["production"]:
            for y, v in pr["years"].items():
                fp.setdefault(code_key, {})[y] = {"eu_kg": v["eu27"]["quantity"], "eu_flag": v["eu27"]["quantity_flag"], "eu_eur": v["eu27"]["value_eur"],
                                                  "eu_vflag": v["eu27"]["value_flag"], "code": pr["code"],
                                                  "published": {m["country"]: (m["quantity"], m["value_eur"]) for m in v["members_published"]},
                                                  "confidential": v["members_confidential"]}
    res["ge_production"] = gp
    res["fibre_production"] = fp
    need(all("BE" in gp[y]["confidential"] for y in gp), "Belgium's germanium production is no longer confidential in every year")
    need(all(gp[y]["de_eur"] / gp[y]["de_kg"] < 200 for y in gp if gp[y]["de_kg"]), "Germany's germanium value per kilogram is no longer under EUR 200")
    c25, c23 = fp["cable"]["2025"], fp["cable"]["2023"]
    need(c25["published"]["PL"][0] > 0.5 * c25["eu_kg"] and c25["published"]["PL"][0] > 3 * c23["published"]["PL"][0],
         "Poland no longer carries most of the EU cable total, or no longer at more than three times its 2023 figure")
    need(res["optical_fibre"]["china_share_kg"]["2025"] > 0.4 and res["cables"]["china_share_kg"]["2025"] < 0.3, "China's shares of fibre and cable imports changed")
    return res


def europe_tables(e):
    rows = []
    for k, label in (("optical_fibre", "Fibres, bundles and unsheathed cables (CN 9001 10 90)"), ("cables", "Cables of individually sheathed fibres (CN 8544 70 00)")):
        x = e[k]
        rows.append(row(label + ", imports, tonnes", [t0(x["imports"][y]["kg"]) for y in YEARS]))
        rows.append(row("Imports, EUR million", [f'{x["imports"][y]["eur"] / 1e6:,.0f}' for y in YEARS]))
        rows.append(row("China's share of import mass", [pct(x["china_share_kg"][y]) for y in YEARS]))
        rows.append(row("Exports to outside the EU, tonnes", [t0(x["exports"][y]["kg"]) for y in YEARS]))
    trade = table("EU-27 trade with countries outside the EU in optical fibre and optical fibre cable. Eurostat Comext, via the atlas's shared data layer.",
                  "EU trade in optical fibre and cable", YEARS, rows)
    rows = []
    gp = e["ge_production"]
    for y in sorted(gp):
        g = gp[y]
        base = f" (rounded, base {g['eu_base'] / 1000:,.0f} t)" if g["eu_base"] else ""
        rows.append(row(y, [f"{g['eu_kg'] / 1000:,.0f}{base}", f"{g['eu_eur'] / 1e6:,.0f}",
                            f"{g['de_kg'] / 1000:,.1f}" if g["de_kg"] else "–", f"{g['de_eur'] / 1e6:,.2f}" if g["de_eur"] else "–",
                            ", ".join(name(c) for c in g["confidential"])]))
    prod = table("EU-27 sold production of unwrought germanium and germanium powders (PRODCOM 24.45.30.79). Eurostat PRODCOM; the EU totals are rounded by Eurostat "
                 "and the German figures are flagged as estimates.", "EU sold production of germanium metal",
                 ["EU-27, tonnes", "EU-27, EUR million", "Germany, tonnes", "Germany, EUR million", "Confidential"], rows, first="Year")
    rows = []
    for key, label in (("fibre", "Fibres, bundles, unsheathed cables (27.31.12.00)"), ("cable", "Cables of sheathed fibres (27.31.11.00)")):
        fp = e["fibre_production"][key]
        for y in ("2023", "2024", "2025"):
            v = fp[y]
            flag = " (rounded)" if v["eu_flag"] == ":R" else (" (estimate)" if v["eu_flag"] == ":E" else "")
            pub = ", ".join(f"{name(c)} {q / 1000:,.0f} t" for c, (q, _) in sorted(v["published"].items(), key=lambda kv: -(kv[1][0] or 0))[:3] if q)
            rows.append(row(f"{label}, {y}", [f"{v['eu_kg'] / 1000:,.0f}{flag}", f"{v['eu_eur'] / 1e6:,.0f}", escape(pub) or "–"]))
    fprod = table("EU-27 sold production of optical fibre and optical fibre cable, PRODCOM, in tonnes, converted from the kilograms Eurostat publishes. "
                  "Fibre-km are not published; a kilogram of these goods ranges from bare fibre to finished cable.", "EU sold production of fibre and cable",
                  ["EU-27, tonnes", "EU-27, EUR million", "Largest published member states"], rows)
    return trade, prod, fprod


# ---------------------------------------------------------------- germanium per kilometre (Modelled)

def per_km_results(inputs):
    g = inputs["germanium_in_fibre"]
    mm = g["molar_mass"]
    x = g["mdpi_smf28_geo2_mol_fraction"]
    geo2_mass = x * mm["GeO2"] / (x * mm["GeO2"] + (1 - x) * mm["SiO2"])
    ge_mass = geo2_mass * mm["Ge"] / mm["GeO2"]
    core = g["usgs_single_mode_core_g_per_km"]
    model = inputs["usgs_fibre_model"]
    bases = {"usgs": model["single_mode"]["germanium_g_per_km"],
             "mdpi": core * ge_mass,
             "iift": g["iift_gecl4_g_per_fibre_km_incorporated"] * inputs["customs_lines"]["teck_ge_in_gecl4"]}
    fl = inputs["fibre_length"]
    world = fl["cru_world_demand_million_fkm"]["2025"]
    contained = {k: world * v for k, v in bases.items()}        # million km times g/km = tonnes
    mm_step = world * 0.01 * (model["multimode"]["germanium_g_per_km"] - bases["usgs"])
    inc = g["process_usgs_2015_study"]["incorporated_share"]
    inputs_needed = {k: (v / inc[1], v / inc[0]) for k, v in contained.items()}
    lo_w, hi_w = (v / 1000 for v in g["usgs_world_range_2023_kg"])
    shares = g["fibre_use_share_world"]
    fibre_use = (lo_w * min(shares.values()), hi_w * max(shares.values()))
    per_100m = {k: 100 * v for k, v in bases.items()}
    china = fl["china_nbs_cable_10k_fkm"]
    res = {"geo2_mass_fraction": geo2_mass, "ge_mass_fraction": ge_mass, "bases_g_per_km": bases, "world_million_fkm": world,
           "contained_t": contained, "multimode_step_t_per_point": mm_step, "input_t": inputs_needed, "fibre_use_t": fibre_use,
           "per_100m_fkm_t": per_100m, "china_2025_million_fkm": china["2025"] / 100,
           "china_share_of_cru_2025": china["2025"] / 100 / world, "usgs_to_mdpi": bases["mdpi"] / bases["usgs"]}
    need(0.06 < geo2_mass < 0.065, "the SMF-28 estimate no longer converts to about 6% germanium dioxide by mass")
    need(1.4 < res["usgs_to_mdpi"] < 1.7, "the SMF-28 estimate is no longer about one and a half times the USGS assumption")
    need(all(1.5 < v < 3.5 for v in contained.values()), "single-mode fibre no longer holds 2 to 3.5 tonnes of germanium in a year of world demand")
    need(0.9 < mm_step < 1.1, "each point of multimode share no longer adds about a tonne")
    in_lo, in_hi = min(v[0] for v in inputs_needed.values()), max(v[1] for v in inputs_needed.values())
    need(in_lo < fibre_use[0] <= in_hi < fibre_use[1], "the input range no longer overlaps only the lower end of the use-share range")
    return res


def per_km_table(p, inputs):
    labels = {"usgs": "USGS assumption, 4% germanium dioxide in a 9 µm core",
              "mdpi": "Peer-reviewed estimate for a standard fibre (Corning SMF-28), 3.67 mol% germanium dioxide, same core",
              "iift": "Indian trade-policy brief, 0.015 g of germanium tetrachloride incorporated per fibre-km"}
    rows = []
    for k in ("usgs", "iift", "mdpi"):
        lo, hi = p["input_t"][k]
        rows.append(row(labels[k], [f'{p["bases_g_per_km"][k]:.4f}', f'{p["per_100m_fkm_t"][k]:.2f}', f'{p["contained_t"][k]:.1f}', f"{lo:.0f} to {hi:.0f}"]))
    inc = inputs["germanium_in_fibre"]["process_usgs_2015_study"]["incorporated_share"]
    return table(f"Modelled. Germanium in single-mode fibre on three published bases, applied to CRU's estimate of {p['world_million_fkm']} million fibre-km of world cable demand in 2025. "
                 f"The input column divides the contained germanium by the share incorporated in the glass, {pct(inc[1])} and {pct(inc[0])} (a 2015 study quoted by USGS). "
                 f"Each percentage point of multimode fibre in the world length would add about {p['multimode_step_t_per_point']:.1f} tonnes to the contained figure on the USGS multimode basis.",
                 "Germanium in a year of world single-mode fibre on three bases",
                 ["Grams of germanium per fibre-km", "Tonnes per 100 million fibre-km", f"Contained in {p['world_million_fkm']} million fibre-km, tonnes", "Germanium fed to the process, tonnes"],
                 rows, first="Basis")


# ---------------------------------------------------------------- submarine cables

def cable_results(cm, inputs):
    s = cm["summary"]
    asn_map = next(g for g in s["groups"] if g["label"] == "ASN")["built_2020_2024"]["km"] / 1000
    asn_annex = next(x["thousand_km"] for x in inputs["submarine_suppliers_2020_2024"]["suppliers"] if x["name"] == "ASN")
    need(abs(asn_map - asn_annex) < 0.05 * asn_annex, "the map and the expert group no longer agree on ASN length within 5%")
    need(s["big4_share_of_named_km_2020_2024"] > 0.9 and s["big4_share_of_named_km_planned"] > 0.9, "the four suppliers no longer exceed 90% of named length")
    need(cm["licence_read"], "the cable map licence note is missing")
    need(s["systems_with_supplier_named_2020_2024"] > 0, "no submarine systems with a named supplier in 2020 to 2024")
    return s


def cable_tables(cm):
    s = cm["summary"]
    groups = s["groups"]
    rows = []
    for g in groups:
        rows.append(row(g["label"], [f'{g["built_2020_2024"]["systems"]:,}', f'{g["built_2020_2024"]["km"] / 1000:,.1f}',
                                     f'{g["planned"]["systems"]:,}', f'{g["planned"]["km"] / 1000:,.1f}']))
    caption = (f"Submarine cable systems in TeleGeography's public map, read on 13 December 2026, counted by the supplier the map names. "
               f"Ready for service 2020 to 2024, and systems the map marks as planned. Lengths are the map's, in thousand km, for the whole system. "
               f"A system with two or more suppliers is counted once in its own row. Derived counts; the map's records are not reproduced.")
    return table(caption, "Submarine cable systems by supplier, from the public cable map",
                 ["Systems, 2020–2024", "Thousand km, 2020–2024", "Systems planned", "Thousand km planned"], rows, first="Supplier named in the map")


def cable_chart(cm):
    groups = [g for g in cm["summary"]["groups"] if g["built_2020_2024"]["km"] or g["planned"]["km"]]
    vmax = max(max(g["built_2020_2024"]["km"], g["planned"]["km"]) for g in groups)
    w_label, w_bar, h = 150, 200, 30
    height = 28 + h * len(groups)
    out = [f'<figure class="plot"><div class="plot-wrap"><svg viewBox="0 0 420 {height}" role="img" aria-label="Submarine cable length by supplier, built 2020 to 2024 and planned" style="width:100%;max-width:640px;height:auto;font:11px system-ui,sans-serif">',
           f'<rect x="{w_label}" y="4" width="10" height="10" fill="#0e7c74"/><text x="{w_label + 14}" y="13" fill="#1a1f24">Ready 2020–2024</text>',
           f'<rect x="{w_label + 110}" y="4" width="10" height="10" fill="#aab5ba"/><text x="{w_label + 124}" y="13" fill="#1a1f24">Planned</text>']
    for i, g in enumerate(groups):
        y = 22 + i * h
        b, p = g["built_2020_2024"]["km"], g["planned"]["km"]
        out.append(f'<text x="{w_label - 6}" y="{y + 15}" text-anchor="end" fill="#1a1f24">{escape(g["label"])}</text>')
        out.append(f'<rect x="{w_label}" y="{y + 2}" width="{w_bar * b / vmax:.1f}" height="11" fill="#0e7c74"><title>{escape(g["label"])}: {b / 1000:,.1f} thousand km ready 2020–2024</title></rect>')
        out.append(f'<text x="{w_label + w_bar * b / vmax + 4:.1f}" y="{y + 11}" fill="#1a1f24">{b / 1000:,.1f}</text>')
        out.append(f'<rect x="{w_label}" y="{y + 14}" width="{w_bar * p / vmax:.1f}" height="11" fill="#aab5ba"><title>{escape(g["label"])}: {p / 1000:,.1f} thousand km planned</title></rect>')
        out.append(f'<text x="{w_label + w_bar * p / vmax + 4:.1f}" y="{y + 23}" fill="#1a1f24">{p / 1000:,.1f}</text>')
    out.append("</svg></div><figcaption>Submarine cable length by the supplier named in TeleGeography's public map, thousand km, systems ready for service in 2020 to 2024 and systems marked as planned. Values at the bar ends.</figcaption></figure>")
    return "\n".join(out)


# ---------------------------------------------------------------- the older blocks kept from 25 November and 12 December

def old_results(inputs):
    m = inputs["usgs_fibre_model"]
    sm, mm = m["single_mode"], m["multimode"]
    need(abs(sm["germanium_tonnes"] + mm["germanium_tonnes"] - m["total_contained_tonnes"]) <= 0.005, "the two fibre types do not add to the USGS total")
    need(abs(m["total_contained_tonnes"] * m["primary_to_incorporated_ratio"] - m["primary_tonnes"]) <= 0.05, "the USGS ratio does not give the USGS primary figure")
    sup = inputs["submarine_suppliers_2020_2024"]
    total_km = sum(s["thousand_km"] for s in sup["suppliers"])
    shares = {}
    for s in sup["suppliers"]:
        shares[s["name"]] = s["thousand_km"] / total_km
        need(abs(shares[s["name"]] - s["printed_share"]) <= 0.0006, f'{s["name"]}: the cable length does not reproduce the printed share')
    suppliers = {"total_thousand_km": total_km, "shares": shares, "tier_one_share": sum(shares[n] for n in sup["tier_one"]),
                 "hhi_lower_bound": round(sum((100 * shares[n]) ** 2 for n in sup["tier_one"] + ["Xtera"]))}
    ves = inputs["vessels_2025"]
    laying = sum(o["laying"] for o in ves["owners"])
    maint = sum(o["maintenance"] for o in ves["owners"])
    need((laying, maint, laying + maint) == tuple(ves["printed_totals"][k] for k in ("laying", "maintenance", "all")), "the vessel rows do not add to the printed totals")
    own = {o["owner"]: o for o in ves["owners"]}
    vessels = {"laying": laying, "maintenance": maint, "all": laying + maint,
               "subcom_asn_share_of_laying": (own["SubCom"]["laying"] + own["ASN"]["laying"]) / laying}
    need(0.825 <= suppliers["tier_one_share"] < 0.835, "the four suppliers no longer hold 83% of cable length")
    need(vessels["subcom_asn_share_of_laying"] == 0.5, "SubCom and ASN no longer own half of the cable-laying vessels")
    w22 = inputs["germanium_supply"]["usgs_world_2022"]
    need(sum(w22["primary_tonnes"].values()) == w22["total_tonnes"], "the USGS 2022 country estimates do not add to its world total")
    china22 = w22["primary_tonnes"]["China"] / w22["total_tonnes"]
    need(0.84 < china22 < 0.87, "China is no longer 86% of the USGS 2022 estimate")
    return {"suppliers": suppliers, "vessels": vessels, "china_share_usgs_2022": china22,
            "us_model_multimode_share_of_contained": mm["germanium_tonnes"] / m["total_contained_tonnes"]}


def germanium_line_rows(g):
    """The table of 12 December 2026 (comext_germanium.json), kept as filed."""
    years = g["years"]

    def line(label, r, strong=False):
        cells = []
        for unit, scale, places in (("kg", 1e3, 2), ("eur", 1e6, 1)):
            for y in years:
                cells.append(f"{r[y][unit] / scale:,.{places}f}" if r[y]["kg"] or r[y]["eur"] else "–")
        head = f"<b>{escape(label)}</b>" if strong else escape(label)
        return f'<tr><th scope="row">{head}</th>' + "".join(f'<td class="n">{c}</td>' for c in cells) + "</tr>"

    def group(title, lines):
        return ("<tbody>\n" + f'<tr><th scope="rowgroup" colspan="{1 + 2 * len(years)}">{escape(title)}</th></tr>\n' + "\n".join(lines) + "\n</tbody>")

    return "\n".join((
        group("By declared origin", [*(line(r["label"], r) for r in g["by_declared_origin"]), line("Other origins", g["other_origins"]),
                                     line("All origins outside the EU", g["extra_eu_total"], strong=True)]),
        group("The same imports by importing member state", [*(line(r["label"], r) for r in g["by_importing_member_state"]),
                                                              line("Other member states", g["other_member_states"])]),
    ))


def germanium_line_filed(table_, spec):
    years = table_["years"]
    need(table_["product"] == spec["cn8"] and years == YEARS, "the table of 12 December is not CN 8112 92 95 for 2022 to 2025")
    total = table_["extra_eu_total"]
    origins = table_["extra_eu_by_origin"]
    states = {code: r["from_outside_eu"] for code, r in table_["by_importing_member_state"].items()}
    for y in years:
        for u in ("kg", "eur"):
            need(sum(r[y][u] for r in origins.values()) == total[y][u], f"declared origins do not add to the extra-EU total in {y}")

    def arrange(rows):
        listed = sorted((c for c, r in rows.items() if max(r[y]["kg"] for y in years) >= spec["listing_threshold_kg"]),
                        key=lambda c: -sum(rows[c][y]["kg"] for y in years))
        rest = {y: {u: sum(r[y][u] for c, r in rows.items() if c not in listed) for u in ("kg", "eur")} for y in years}
        return [{"code": c, "label": name(c), **{y: rows[c][y] for y in years}} for c in listed], rest

    o_rows, o_rest = arrange(origins)
    s_rows, s_rest = arrange(states)
    return {"years": years, "updated": table_["updated"], "extra_eu_total": total, "by_declared_origin": o_rows, "other_origins": o_rest,
            "by_importing_member_state": s_rows, "other_member_states": s_rest,
            "china_share_of_tonnes": {y: origins["CN"][y]["kg"] / total[y]["kg"] for y in years}}


# ---------------------------------------------------------------- evaluate, render, build

def evaluate(inputs):
    metal = load(DATA / "ge_metal_imports.json")
    comp = load(DATA / "ge_compound_lines.json")
    eo = load(DATA / "europe_own_extract.json")
    cm = load(DATA / "submarine_cables.json")
    plants = load(DATA / "plants.json")
    res = {"metal": metal_results(metal, inputs), "compounds": compound_results(comp, inputs), "europe": europe_results(eo),
           "per_km": per_km_results(inputs), "cables": cable_results(cm, inputs), "old": old_results(inputs),
           "filed_table": germanium_line_filed(load(COMEXT), inputs["germanium_trade_lines"])}
    # the table of 12 December and the new extract must agree where they overlap
    for y in YEARS:
        need(res["filed_table"]["extra_eu_total"][y]["kg"] == res["metal"]["totals"][y]["kg"], f"the table of 12 December and the new extract differ for {y}")
    need(len(plants["plants"]) >= 10 and all(p["quotes"] for p in plants["plants"]), "a plant in the register has no quotation")
    return res


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def plant_table(plants, sources):
    blocks = []
    for st in plants["stages"]:
        rows = []
        for p in plants["plants"]:
            if p["stage"] != st["key"]:
                continue
            srcs = " ".join(f'<a href="{escape(sources[k]["url"], quote=True)}">[{i + 1}]</a>' for i, k in enumerate(p["sources"]))
            rows.append(f'<tr><th scope="row">{escape(p["operator"])}</th><td>{escape(p["place"])}</td><td>{escape(p["activity"])}</td>'
                        f'<td>{escape(p["status"])}</td><td>{escape(p["capacity"])}</td><td>{escape(p["output"])}</td><td>{escape(p["class"])} {srcs}</td></tr>')
        blocks.append(f'<tbody><tr><th scope="rowgroup" colspan="7">{escape(st["title"])}</th></tr>\n' + "\n".join(rows) + "</tbody>")
    return ('<div class="table-wrap" tabindex="0" role="region" aria-label="Plant register"><table class="register">\n'
            "<caption>Plants in Europe (and two that feed them) by stage. Capacity and output are kept apart; “not published” means no document opened gives the figure. "
            "Status is as of the dated source. The quotations behind each row are in the data file linked below the table.</caption>\n"
            '<thead><tr><th scope="col">Operator</th><th scope="col">Place</th><th scope="col">Activity</th><th scope="col">Status</th>'
            '<th scope="col">Capacity</th><th scope="col">Output</th><th scope="col">Kind of source</th></tr></thead>\n' + "\n".join(blocks) + "\n</table></div>")


def notices_list(ec, sources):
    items = []
    for n in ec["notices"]:
        q = " ".join(f"“{escape(x['zh'])}” ({escape(x['en'])})" for x in n["quotes"])
        y, num = n["key"].split("_")[1:]
        d = n["date"]
        when = f'{int(d[8:10])} {month_name[int(d[5:7])]} {d[:4]}'
        items.append(f'<li><strong>Announcement {y} No. {num}, dated {when}.</strong> {q} {link(sources, n["key"], sources[n["key"]]["title"].split(",")[0])}</li>')
    return '<ul class="plain">\n' + "\n".join(items) + "\n</ul>"


def render(inputs, r):
    src = inputs["sources"]
    plants = load(DATA / "plants.json")
    cm = load(DATA / "submarine_cables.json")
    me, cp, eu, pk, cb, old = r["metal"], r["compounds"], r["europe"], r["per_km"], r["cables"], r["old"]
    origin_t, state_t, change_t, month_t, export_t = metal_tables(me, inputs)
    dioxide_t, chloride_t = compound_tables(cp, inputs)
    trade_t, gprod_t, fprod_t = europe_tables(eu)
    mk = inputs["germanium_market"]
    m = inputs["usgs_fibre_model"]
    sm, mm = m["single_mode"], m["multimode"]
    sup_r, ves = old["suppliers"], old["vessels"]
    supply = inputs["germanium_supply"]
    g = inputs["germanium_in_fibre"]
    fl = inputs["fibre_length"]
    gp = eu["ge_production"]

    model_rows = [
        row("Core diameter, micrometres", [sm["core_diameter_um"], mm["core_diameter_um"]]),
        row("Mass of the core, grams per kilometre of fibre", [sm["core_g_per_km"], mm["core_g_per_km"]]),
        row("Germanium, grams per kilometre of fibre", [sm["germanium_g_per_km"], mm["germanium_g_per_km"]]),
        row("Share of the US market", [pct(sm["us_market_share"], 1), pct(mm["us_market_share"], 1)]),
        row("Length made in the United States in 2021, million kilometres", [sm["us_million_fibre_km"], mm["us_million_fibre_km"]]),
        row("Germanium contained, tonnes", [sm["germanium_tonnes"], mm["germanium_tonnes"]]),
    ]
    sup = inputs["submarine_suppliers_2020_2024"]
    supplier_rows = []
    for s in sup["suppliers"]:
        v = "" if s["laying_vessels"] is None else (str(s["laying_vessels"]) if s["laying_vessels"] else "none")
        supplier_rows.append(row(s["name"], [escape(s["country"]), f'{s["thousand_km"]:,.1f}', pct(sup_r["shares"][s["name"]], 1), v]))
    supplier_rows.append(row("Total", ["", f'{sup_r["total_thousand_km"]:,.1f}', "", ""]))

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e9:,.1f} billion', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ge = r["filed_table"]
    cols = me["cols"]
    bs = me["by_state"]
    d25 = cp["dioxide"]["2025"]
    s = cb
    ann = inputs["submarine_suppliers_2020_2024"]
    big4 = {gr["label"]: gr for gr in s["groups"]}
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": BYLINE_DATE, "date_text": "13 December 2026",
        # findings and metal
        "m24": t1(me["totals"]["2024"]["kg"]), "m25": t1(me["totals"]["2025"]["kg"]), "m26": t1(me["totals"]["Jan–Sep 2026"]["kg"]),
        "m25js": t1(me["totals"]["Jan–Sep 2025"]["kg"]),
        "cn24": pct(me["china_share"]["2024"]), "cn25": pct(me["china_share"]["2025"]), "cn26": pct(me["china_share"]["Jan–Sep 2026"]),
        "cn_fall": t1(-me["change"]["CN"]), "replaced": t1(me["replaced"]),
        "jp_gain": t1(me["change"]["JP"]), "us_gain": t1(me["change"]["US"]), "gb_gain": t1(me["change"]["GB"]), "ch_gain": t1(me["change"]["CH"]),
        "be_cn24": t1(bs["2024"][("BE", "CN")]["kg"]), "be_cn25": t1(bs["2025"][("BE", "CN")]["kg"]), "be_cn26": t1(bs["Jan–Sep 2026"][("BE", "CN")]["kg"]),
        "be_ot24": t1(bs["2024"][("BE", "other")]["kg"]), "be_ot25": t1(bs["2025"][("BE", "other")]["kg"]),
        "de_cn24": t1(bs["2024"][("DE", "CN")]["kg"]), "de_cn25": t1(bs["2025"][("DE", "CN")]["kg"]), "de_cn26": t1(bs["Jan–Sep 2026"][("DE", "CN")]["kg"]),
        "ro_ot25": t1(bs["2025"][("RO", "other")]["kg"]),
        "uv24": f'{me["uv_cn"]["2024"]:,.0f}', "uv25": f'{me["uv_cn"]["2025"]:,.0f}', "uv26": f'{me["uv_cn"]["Jan–Sep 2026"]:,.0f}', "uv23": f'{me["uv_cn"]["2023"]:,.0f}',
        "p23": f'{mk["price_metal_usd_per_kg"]["2023"]:,}', "p24": f'{mk["price_metal_usd_per_kg"]["2024"]:,}', "p25": f'{mk["price_metal_usd_per_kg"]["2025"]:,}',
        "p25a": f'{mk["price_metal_2025_jan_oct_usd_per_kg"][0]:,}', "p25b": f'{mk["price_metal_2025_jan_oct_usd_per_kg"][1]:,}',
        "aug23": f'{me["cn_month"][("2023-08", "CN")]["kg"]:,}', "sep23": f'{me["cn_month"][("2023-09", "CN")]["kg"]:,}',
        "oct23": f'{me["cn_month"][("2023-10", "CN")]["kg"]:,}', "dec23": f'{me["cn_month"][("2023-12", "CN")]["kg"]:,}',
        "apr25": f'{me["cn_month"][("2025-04", "CN")]["kg"]:,}', "may25": f'{me["cn_month"][("2025-05", "CN")]["kg"]:,}',
        "jun25": f'{me["cn_month"][("2025-06", "CN")]["kg"]:,}', "sep25": f'{me["cn_month"][("2025-09", "CN")]["kg"]:,}',
        "may25o": f'{me["cn_month"][("2025-05", "other")]["kg"]:,}', "jun25o": f'{me["cn_month"][("2025-06", "other")]["kg"]:,}',
        "ex23": f'{mk["china_metal_exports_jan_sep_kg"]["2023"]:,}', "ex24": f'{mk["china_metal_exports_jan_sep_kg"]["2024"]:,}', "ex25": f'{mk["china_metal_exports_jan_sep_kg"]["2025"]:,}',
        "mir_be": f'{me["mirror_usgs"]["BE"]:,.0f}', "mir_de": f'{me["mirror_usgs"]["DE"]:,.0f}',
        "eu_be": f'{me["mirror_eu"]["BE"]:,}', "eu_de": f'{me["mirror_eu"]["DE"]:,}',
        "x_us24": t1(me["exports"]["2024"]["US"]["kg"]), "x_us25": t1(me["exports"]["2025"]["US"]["kg"]), "x25": t1(me["export_totals"]["2025"]["kg"]),
        "low_cells": "; ".join(f'{name(c["importer"])} from {name(c["origin"])} in {c["period"]}, {c["kg"]:,} kg at EUR {c["eur"] / c["kg"]:,.0f} a kilogram'
                               for c in sorted(me["low_value_cells"], key=lambda c: -c["kg"])[:4]),
        "origin_table": origin_t, "state_table": state_t, "change_table": change_t, "month_table": month_t, "export_table": export_t,
        "quarter_chart": quarter_chart(me["quarters"]), "notices": notices_list(inputs["export_controls"], src),
        # baskets
        "dioxide_table": dioxide_t, "chloride_table": chloride_t,
        "dx25": t1(d25["candidates"]["central"]["kg"]), "dx25_ge": t1(d25["ge_kg"]["central"]), "dx25_lo": t1(d25["candidates"]["high"]["kg"]), "dx25_hi": t1(d25["candidates"]["low"]["kg"]),
        "dx_line25": t0(d25["total"]["kg"]), "dx_uv25": f'{d25["total"]["eur"] / d25["total"]["kg"]:,.1f}',
        "dx_max": t1(max(cp["dioxide"][y]["candidates"]["central"]["kg"] for y in YEARS)),
        "dx_hi_max": t1(max(cp["dioxide"][y]["candidates"]["low"]["kg"] for y in YEARS)),
        "us_dx_lo": f'{min(mk["us_imports_dioxide_kg"].values()):,}', "us_dx_hi": f'{max(mk["us_imports_dioxide_kg"].values()):,}',
        "ro_us25": t1(me["ro_us25"]),
        "pl_c25": f'{eu["fibre_production"]["cable"]["2025"]["published"]["PL"][0] / 1000:,.0f}',
        "pl_ratio": f'{eu["fibre_production"]["cable"]["2025"]["published"]["PL"][0] / eu["fibre_production"]["cable"]["2023"]["published"]["PL"][0]:.1f}',
        "cm_asn_km": f'{big4["ASN"]["built_2020_2024"]["km"] / 1000:,.1f}', "annex_asn_km": f'{next(x["thousand_km"] for x in ann["suppliers"] if x["name"] == "ASN"):,.1f}',
        "cl_max": t1(max(cp["chloride"][y]["high"]["kg"] for y in YEARS)), "cl_ge_max": t1(max(cp["chloride"][y]["max_ge_kg"] for y in YEARS)),
        "ix_ox25": t1(cp["intra"]["28256000"]["2025"]["kg"]), "ix_ox25_max": t1(cp["intra"]["28256000"]["2025"]["max_cell_kg"]),
        "ix_ox_lo": t1(min(cp["intra"]["28256000"][y]["kg"] for y in YEARS[:-1])), "ix_ox_hi": t1(max(cp["intra"]["28256000"][y]["kg"] for y in YEARS[:-1])),
        "ix_cl_max": f'{max(cp["intra"]["28273985"][y]["kg"] for y in YEARS):,}', "nm_max": t1(max(cp["nonmetal_chloride"][y]["kg"] for y in YEARS)),
        "ws25": t0(cp["81129221"]["2025"]["kg"]), "ar25": t1(cp["81129940"]["2025"]["kg"]),
        # Europe trade and production
        "trade_table": trade_t, "gprod_table": gprod_t, "fprod_table": fprod_t,
        "f_cn25": pct(eu["optical_fibre"]["china_share_kg"]["2025"]), "c_cn25": pct(eu["cables"]["china_share_kg"]["2025"]),
        "c_imp25": t0(eu["cables"]["imports"]["2025"]["kg"]), "c_exp25": t0(eu["cables"]["exports"]["2025"]["kg"]),
        "f_imp25": t0(eu["optical_fibre"]["imports"]["2025"]["kg"]), "f_exp25": t0(eu["optical_fibre"]["exports"]["2025"]["kg"]),
        "g_eu25": f'{gp["2025"]["eu_kg"] / 1000:,.0f}', "g_base25": f'{gp["2025"]["eu_base"] / 1000:,.0f}', "g_de25": f'{gp["2025"]["de_kg"] / 1000:,.1f}',
        "g_de25_eur": f'{gp["2025"]["de_eur"] / 1e6:,.2f}', "g_de25_uv": f'{gp["2025"]["de_eur"] / gp["2025"]["de_kg"]:,.0f}',
        "plant_table": plant_table(plants, src), "ec_share": pct(supply["ec_eu_share_refining_2016_2020"]),
        # per km
        "per_km_table": per_km_table(pk, inputs),
        "geo2_mass": pct(pk["geo2_mass_fraction"], 1), "ge_mass": pct(pk["ge_mass_fraction"], 1), "mdpi_g": f'{pk["bases_g_per_km"]["mdpi"]:.4f}',
        "iift_g": f'{pk["bases_g_per_km"]["iift"]:.4f}', "usgs_g": f'{pk["bases_g_per_km"]["usgs"]:.4f}', "usgs_to_mdpi": f'{pk["usgs_to_mdpi"]:.1f}',
        "cont_lo": f'{min(pk["contained_t"].values()):.1f}', "cont_hi": f'{max(pk["contained_t"].values()):.1f}',
        "in_lo": f'{min(v[0] for v in pk["input_t"].values()):.0f}', "in_hi": f'{max(v[1] for v in pk["input_t"].values()):.0f}',
        "use_lo": f'{pk["fibre_use_t"][0]:.0f}', "use_hi": f'{pk["fibre_use_t"][1]:.0f}', "mm_step": f'{pk["multimode_step_t_per_point"]:.1f}',
        "per100_lo": f'{min(pk["per_100m_fkm_t"].values()):.2f}', "per100_hi": f'{max(pk["per_100m_fkm_t"].values()):.2f}',
        "cru17": fl["cru_world_demand_million_fkm"]["2017"], "cru22": fl["cru_world_demand_million_fkm"]["2022"], "cru23": fl["cru_world_demand_million_fkm"]["2023"],
        "cru25": fl["cru_world_demand_million_fkm"]["2025"],
        "cn_cable21": f'{fl["china_nbs_cable_10k_fkm"]["2021"] / 100:,.0f}', "cn_cable25": f'{pk["china_2025_million_fkm"]:,.0f}',
        "cn_cable_share": pct(pk["china_share_of_cru_2025"]),
        "jp22": f'{fl["japan_meti_thousand_km_core"]["telecom_cable"]["2022"] / 1000:,.1f}', "jp23": f'{fl["japan_meti_thousand_km_core"]["telecom_cable"]["2023"] / 1000:,.1f}',
        "jp25": f'{fl["japan_meti_thousand_km_core"]["telecom_cable"]["2025"] / 1000:,.1f}', "jpf25": f'{fl["japan_meti_thousand_km_core"]["fibre_for_users"]["2025"] / 1000:,.1f}',
        "inc_lo": pct(m["process"]["incorporated_share"][0]), "inc_hi": pct(m["process"]["incorporated_share"][1]),
        "rec_lo": pct(m["process"]["waste_recovered_share"][0]), "rec_hi": pct(m["process"]["waste_recovered_share"][1]),
        "recycled_input": pct(m["process"]["recycled_share_of_input"]),
        "w_lo": f'{g["usgs_world_range_2023_kg"][0] / 1000:,.0f}', "w_hi": f'{g["usgs_world_range_2023_kg"][1] / 1000:,.0f}',
        # USGS model (illustration)
        "model_rows": "\n".join(model_rows), "sm_g": sm["germanium_g_per_km"], "mm_g": mm["germanium_g_per_km"],
        "contained": m["total_contained_tonnes"], "mm_contained": mm["germanium_tonnes"], "sm_contained": sm["germanium_tonnes"],
        "primary": m["primary_tonnes"], "ratio": m["primary_to_incorporated_ratio"],
        "us_2016": pct(inputs["germanium_use_shares"]["us_2016_fibre"]), "world_use": pct(inputs["germanium_use_shares"]["world_2020_2022_fibre"]),
        # supply
        "w22": supply["usgs_world_2022"]["total_tonnes"], "w22_cn": supply["usgs_world_2022"]["primary_tonnes"]["China"],
        "w22_cn_share": pct(old["china_share_usgs_2022"]), "w22_out": supply["usgs_world_2022"]["outside_china_tonnes"],
        "w22_ca": supply["usgs_world_2022"]["primary_tonnes"]["Canada"], "w22_ru": supply["usgs_world_2022"]["primary_tonnes"]["Russia"],
        "w22_be": supply["usgs_world_2022"]["primary_tonnes"]["Belgium"],
        "cn_t": supply["usgs_china_2023"]["refined_tonnes"], "cn_share": pct(supply["usgs_china_2023"]["share"]),
        "assumed_world": supply["usgs_china_2023"]["assumed_world_tonnes"], "cn_cap": supply["usgs_china_2023"]["china_capacity_tonnes"],
        "iea_share": pct(supply["iea_2025_table_share"]), "kz": supply["iea_korea_zinc_planned_tonnes"], "old_share": pct(supply["previous_page_share"]),
        # cables
        "supplier_rows": "\n".join(supplier_rows), "tier_share": pct(sup_r["tier_one_share"]),
        "asn": pct(sup_r["shares"]["ASN"], 1), "subcom": pct(sup_r["shares"]["SubCom"], 1), "nec": pct(sup_r["shares"]["NEC"], 1),
        "hmn": pct(sup_r["shares"]["HMN Tech"], 1), "other": pct(sup_r["shares"]["Other suppliers (systems without repeaters)"], 1),
        "xtera": pct(sup_r["shares"]["Xtera"], 1), "three_share": pct(sup_r["shares"]["ASN"] + sup_r["shares"]["SubCom"] + sup_r["shares"]["NEC"]),
        "hhi": f'{sup_r["hhi_lower_bound"]:,}', "v_all": ves["all"], "v_lay": ves["laying"], "v_maint": ves["maintenance"],
        "cable_table": cable_tables(cm), "cable_chart": cable_chart(cm),
        "cm_all": f'{s["systems_total"]:,}', "cm_named_share": pct(s["share_with_supplier_named"]),
        "cm_2024": f'{s["systems_ready_2020_2024"]:,}', "cm_2024_named": f'{s["systems_with_supplier_named_2020_2024"]:,}',
        "cm_planned": f'{s["systems_planned"]:,}', "cm_planned_named": f'{s["systems_planned_supplier_named"]:,}',
        "cm_asn_share_km": pct(s["asn_share_of_named_km_2020_2024"]), "cm_big4_share_km": pct(s["big4_share_of_named_km_2020_2024"]),
        "cm_planned_big4_km": pct(s["big4_share_of_named_km_planned"]),
        "myb_quote": escape(inputs["export_controls"]["usgs_quotes"][0]["text"]),
        "cm_unnamed_built": f'{big4["No supplier named"]["built_2020_2024"]["km"] / 1000:,.1f}', "cm_unnamed_planned": f'{big4["No supplier named"]["planned"]["km"] / 1000:,.1f}',
        "trade_rows": "\n".join(trade_rows), "trade_year": tyear,
        # filed table of 12 December
        "ge_rows": germanium_line_rows(ge), "ge_updated": f'{int(ge["updated"][8:10])} {month_name[int(ge["updated"][5:7])]} {ge["updated"][:4]}',
        "ge_year_heads": "".join(f'<th scope="col" class="n">{y}, {u}</th>' for u in ("tonnes", "EUR million") for y in ge["years"]),
        "ge_cn": ", ".join(f'{pct(ge["china_share_of_tonnes"][y])} in {y}' for y in ge["years"][:-1]) + f' and {pct(ge["china_share_of_tonnes"][ge["years"][-1]])} in {ge["years"][-1]}',
        "ge_first": f'{ge["extra_eu_total"][ge["years"][-2]]["kg"] / 1e3:.1f}', "ge_last": f'{ge["extra_eu_total"][ge["years"][-1]]["kg"] / 1e3:.1f}',
        "ge_prev_year": ge["years"][-2], "ge_last_year": ge["years"][-1],
        "market_rows": "\n".join([
            row("Germanium metal price, US dollars per kilogram", [f'{mk["price_metal_usd_per_kg"][y]:,}' for y in ("2021", "2022", "2023", "2024", "2025")]),
            row("Germanium dioxide price, US dollars per kilogram", [f'{mk["price_dioxide_usd_per_kg"][y]:,}' for y in ("2021", "2022", "2023", "2024", "2025")]),
            row("US imports of germanium metal, kilograms", [f'{mk["us_imports_metal_kg"][y]:,}' for y in ("2021", "2022", "2023", "2024", "2025")]),
            row("US imports of germanium dioxide, kilograms of germanium", [f'{mk["us_imports_dioxide_kg"][y]:,}' for y in ("2021", "2022", "2023", "2024", "2025")]),
            row("China's exports of germanium metal, January to September, kilograms",
                [f'{mk["china_metal_exports_jan_sep_kg"][y]:,}' if y in mk["china_metal_exports_jan_sep_kg"] else "" for y in ("2021", "2022", "2023", "2024", "2025")])]),
        "ds_be": pct(mk["us_dioxide_sources_2021_2024"]["Belgium"]), "ds_ca": pct(mk["us_dioxide_sources_2021_2024"]["Canada"]),
        "ms_cn": pct(mk["us_metal_sources_2021_2024"]["China"]), "ms_be": pct(mk["us_metal_sources_2021_2024"]["Belgium"]),
        "ms_de": pct(mk["us_metal_sources_2021_2024"]["Germany"]),
        "gecl4_lo": f'{min(m["us_gecl4_for_fibre_kg"].values()) / 1000:.1f}', "gecl4_hi": f'{max(m["us_gecl4_for_fibre_kg"].values()) / 1000:.1f}',
        "sei_km": inputs["world_fibre"]["sumitomo_2018_million_km"],
        "cn_preform": pct(inputs["world_fibre"]["china_2025_brokerage_estimate"]["preform"]),
        "cn_fibre": pct(inputs["world_fibre"]["china_2025_brokerage_estimate"]["fibre"]),
        "cn_cable": pct(inputs["world_fibre"]["china_2025_brokerage_estimate"]["cable"]),
        "references": "\n".join(f'    <li><a href="{escape(v["url"], quote=True)}">{escape(v["title"])}</a> · {escape(v["vintage"])}</li>' for v in src.values()),
    }
    for key in [k for k in src]:
        values["s_" + key] = link(src, key, src[key]["title"].split(",")[0])
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    if "$" in page.replace("$$", ""):
        stray = page[page.index("$") - 40: page.index("$") + 40]
        if "$" in stray and "{" not in stray:
            raise SystemExit("fibre page: an unfilled placeholder remains near: " + stray)
    return page


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    tier = pct(results["old"]["suppliers"]["tier_one_share"])
    makers = len(inputs["submarine_suppliers_2020_2024"]["repeatered_fibre_makers"])
    me = results["metal"]
    data = {
        "title": "Fibre-optics / telecom chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Optical fibre and submarine cable systems", "stage": "Fibre for long submarine systems; cable system supply",
            "mechanism": "capability",
            "physics": "Ultra-low-loss fibre and cable systems with repeaters are each made by a few firms; single-mode fibre holds about 4 to 6 g of germanium per thousand km (Modelled), with several times more fed to the process",
            "holder": "US · JP (fibre); FR · US · JP · CN (systems)",
            "share": f"{makers} firms make fibre for submarine systems with repeaters; 4 suppliers built {tier} of cable length (2020–2024); "
                     f"China {pct(me['china_share']['2025'])} of EU germanium metal imports by mass in 2025 ({pct(me['china_share']['2024'])} in 2024)",
            "control": "China: germanium export licensing since 1 August 2023", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in ("export_controls", "germanium_market", "customs_lines", "germanium_in_fibre", "fibre_length", "usgs_fibre_model",
                                         "germanium_use_shares", "germanium_supply", "world_fibre", "submarine_suppliers_2020_2024", "vessels_2025",
                                         "germanium_trade_lines")},
        "results": _jsonable(results),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print(f"wrote fibre_chain.json and fibre-optics-chain.html: EU germanium metal imports {me['totals']['2024']['kg'] / 1000:.1f} t (2024) "
          f"and {me['totals']['2025']['kg'] / 1000:.1f} t (2025); China {pct(me['china_share']['2024'])} then {pct(me['china_share']['2025'])}")


def _jsonable(o):
    if isinstance(o, dict):
        return {(" / ".join(k) if isinstance(k, tuple) else str(k)): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    return o


if __name__ == "__main__":
    build()
