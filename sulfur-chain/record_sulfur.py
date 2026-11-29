"""Build the static sulphur study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, IEA, WCO and journal figures and quotations, transcribed and checked on 29 Nov 2026),
article.html.in, out/sulfur_exposure.json (trade in elemental sulphur, HS 2503, and sulphuric acid, HS 2807, by weight and
each market's suppliers, written by extract_exposure.py) and out/sulfur_trade.json (trade by value, written earlier by
extract_baci.py and not rewritten). No network access. Run from the repository root:
    python sulfur-chain/record_sulfur.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "sulfur_exposure.json"
TRADE = HERE / "out" / "sulfur_trade.json"
OUT = HERE / "out" / "sulfur_chain.json"
ARTICLE = HERE / "sulfur-chain.html"

TITLE = "China produced 23% of sulphur in 2024; five Gulf states produced 24% and shipped 52% of the elemental sulphur traded"
DECK = ("USGS puts 2024 output of sulphur in all forms at 83.9 million tonnes, recovered mostly at oil refineries, gas plants and metal "
        "smelters. Iran, Kuwait, Qatar, Saudi Arabia and the United Arab Emirates produced 24% of it and shipped 52% of world trade in "
        "elemental sulphur (HS 2503) by weight, including 71% of Indonesia's imports, 75% of India's and 48% of China's. The forecast of a "
        "sulphuric acid shortfall by 2040 is one paper's projection; USGS expects supplies to be adequate.")
GULF5 = ("Iran", "Kuwait", "Qatar", "Saudi Arabia", "United Arab Emirates")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
TABLE_COUNTRIES = ("China", "United States", "Russia", "Saudi Arabia", "United Arab Emirates", "Canada", "Kazakhstan", "India",
                   "South Korea", "Qatar", "Japan", "Iran", "Chile", "Kuwait", "Oman", "Morocco", "Indonesia")
HYDRO = ("Natural gas", "Natural gas and petroleum", "Petroleum")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    if x is None:
        return "own exporter"
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tolerance=0.02):
    """Shares of a published world total. USGS rounds the total to three significant figures and estimates most rows, so the
    rows are allowed to differ from it by the tolerance."""
    if abs(sum(rows.values()) / world - 1) > tolerance:
        raise SystemExit(f"sulphur: the {name} country rows do not add to the published world total")
    ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: v / world for k, v in rows.items()},
            "gulf5": sum(rows[k] for k in GULF5) / world}


def evaluate(inputs):
    wp, m25, yb, us, iea, ms = (inputs[k] for k in ("world_production", "mcs2025_tables", "yearbook", "salient_us", "iea", "maslin"))
    p24 = table_shares(wp["rows_2024"], wp["world_2024"], "2024")
    p25 = table_shares(wp["rows_2025"], wp["world_2025"], "2025")
    p24_first = table_shares(m25["rows_2024"], m25["world_2024"], "2025-edition 2024")

    # world output by source, USGS yearbook table 11
    sources = {}
    for i, y in enumerate(yb["years"]):
        s = {k: v[i] for k, v in yb["world_by_source"].items()}
        world = yb["world"][i]
        if abs(sum(s.values()) / world - 1) > 0.01:
            raise SystemExit(f"sulphur: the {y} source rows do not add to the published world total")
        share = {k: v / world for k, v in s.items()}
        sources[str(y)] = {"world": world, "share": share, "oil_and_gas": sum(share[k] for k in HYDRO),
                           "byproduct": sum(share[k] for k in HYDRO) + share["Metallurgy"],
                           "discretionary": share["Frasch, native"] + share["Pyrites"],
                           "gulf5_output": sum(yb["gulf5_rows"][k][i] for k in GULF5) / world}
    cs = yb["country_sources_2023"]
    i23 = yb["years"].index(2023)
    country_sources = {
        "china_metallurgy": cs["China"]["Metallurgy"] / cs["China"]["Total"], "china_pyrites": cs["China"]["Pyrites"] / cs["China"]["Total"],
        "china_share_of_world_pyrites": cs["China"]["Pyrites"] / yb["world_by_source"]["Pyrites"][i23],
        "japan_metallurgy": cs["Japan"]["Metallurgy"] / cs["Japan"]["Total"], "korea_metallurgy": cs["South Korea"]["Metallurgy"] / cs["South Korea"]["Total"],
        "us_metallurgy": cs["United States"]["Metallurgy"] / cs["United States"]["Total"],
        "poland_frasch_share_of_world_frasch_native": cs["Poland"]["Frasch"] / yb["world_by_source"]["Frasch, native"][i23]}

    # trade by weight
    ex = load(EXPOSURE)
    ty, by = [str(y) for y in ex["years"]][-1], [str(y) for y in ex["years"]][0]
    trade = {}
    for code in ("250300", "280700"):
        now, then = ex["by_year"][ty][code], ex["by_year"][by][code]
        markets = {}
        for m in MARKETS:
            rec = now["markets"][m]
            markets[m] = {"tonnes": rec["tonnes"], "from_leader": None if rec["own_exporter"] else rec["share_from_world_leader"],
                          "gulf5": rec["gulf5"], "gulf5_base": then["markets"][m]["gulf5"], "named": rec["named"],
                          "largest": rec["top"][0]["name"] if rec["top"] else None, "largest_share": rec["top"][0]["share"] if rec["top"] else None}
        trade[code] = {"world_tonnes": now["world"]["tonnes"], "world_tonnes_base": then["world"]["tonnes"], "leader": now["world_leader"],
                       "leader_base": then["world_leader"], "exporters": now["world"]["named"], "exporters_base": then["world"]["named"],
                       "top": [(t["name"], t["share"]) for t in now["world"]["top"]], "by_value": now["world"]["by_value"]["named"],
                       "value_leader": now["world"]["by_value"]["top"][0]["name"], "importers": now["importers"]["named"],
                       "importers_base": then["importers"]["named"], "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                       "gulf5": now["world"]["gulf5"], "gulf5_base": then["world"]["gulf5"], "markets": markets,
                       "origins": now["origins"], "destinations": now["destinations"], "origins_base": then["origins"],
                       "flows_without_weight": now["world"]["flows_without_weight"]}
    s, a = trade["250300"], trade["280700"]
    wider = ("Oman", "Bahrain", "Iraq")
    origins = {c: {"tonnes": s["origins"][c]["tonnes"], "gulf5": s["origins"][c]["gulf5"],
                   "gulf5_wider": s["origins"][c]["gulf5"] + sum(s["origins"][c]["named"][k] for k in wider),
                   "top": s["origins"][c]["top"]} for c in ("China", "Indonesia", "India", "Morocco", "Chile", "Brazil", "United States")}
    exports_over_output = {c: s["exporters"][c] * s["world_tonnes"] / (wp["rows_2024"][c] * 1000)
                           for c in ("United Arab Emirates", "Qatar", "Kazakhstan", "Saudi Arabia", "Canada", "Russia")}
    acid = {"china_t": a["exporters"]["China"] * a["world_tonnes"], "china_share": a["exporters"]["China"],
            "china_to_chile": a["destinations"]["China"]["named"]["Chile"], "china_to_indonesia": a["destinations"]["China"]["named"]["Indonesia"],
            "china_to_morocco": a["destinations"]["China"]["named"]["Morocco"],
            "chile_from_china": a["origins"]["Chile"]["named"]["China"], "chile_from_peru": a["origins"]["Chile"]["named"]["Peru"],
            "chile_t": a["origins"]["Chile"]["tonnes"], "indonesia_from_china": a["origins"]["Indonesia"]["named"]["China"],
            "trade_over_maslin_use": a["world_tonnes"] / (ms["baseline_acid_mt"] * 1e6)}
    series = ex["series"]
    gulf_series = {y: series[y]["250300"]["gulf5_share"] for y in series}
    china_acid_series = {y: series[y]["280700"]["exporters_t"]["China"] for y in series}
    elemental_over_output = s["world_tonnes"] / (wp["world_2024"] * 1000)

    # the forecast and its check against the published record
    forecast = {"shortfall_over_baseline": [v / ms["baseline_acid_mt"] for v in ms["shortfall_2040_mt_acid"]],
                "acid_per_sulphur": ms["baseline_acid_mt"] / ms["baseline_sulfur_mt"],
                "myb_2021_world": yb["world"][yb["years"].index(2021)]}
    # United States only
    eu = yb["us_end_use_2023"]
    i24 = us["years"].index(2024)
    us_only = {"byproduct_acid_share_2024": us["other_forms"][i24] / us["production_total"][i24],
               "phosphatic_share_of_acid_2023": eu["Phosphatic fertilizers (acid)"] / eu["Sulfuric acid, total"],
               "copper_ores_share_of_acid_2023": eu["Copper ores (acid)"] / eu["Sulfuric acid, total"],
               "copper_share_of_byproduct_acid_2023": yb["us_by_product_acid_2023"]["Copper"] / yb["us_by_product_acid_2023"]["Total"]}
    revision = {"world_2024_first": m25["world_2024"], "world_2024_now": wp["world_2024"],
                "change": wp["world_2024"] / m25["world_2024"] - 1}

    s24, src23, src19 = p24["share"], sources["2023"], sources["2019"]
    mk = s["markets"]
    checks = [
        (p24["ranked"][:5] == ["China", "United States", "Russia", "Saudi Arabia", "United Arab Emirates"], "the order of the five largest producers in 2024 has changed"),
        (round(100 * s24["China"]) == 23 and round(100 * s24["United States"]) == 10, "China's or the US share of 2024 output no longer reads 23% and 10%"),
        (round(100 * p24["gulf5"]) == 24 and round(100 * s["gulf5"]) == 52, "the Gulf five no longer read 24% of output and 52% of HS 2503 exports"),
        (round(100 * sources["2019"]["gulf5_output"]) == 20 and round(100 * s["gulf5_base"]) == 39, "the Gulf five's 2019 shares no longer read 20% and 39%"),
        (round(100 * src23["oil_and_gas"]) == 64 and round(100 * src23["share"]["Metallurgy"]) == 18 and round(100 * src23["byproduct"]) == 82,
         "the 2023 source shares no longer read 64%, 18% and 82%"),
        (round(100 * src23["share"]["Pyrites"]) == 7 and round(100 * src23["share"]["Frasch, native"]) == 1 and round(100 * src23["discretionary"]) == 7
         and round(100 * src23["share"]["All forms and sources, unspecified"]) == 10, "the 2023 shares of pyrites, Frasch and unspecified have changed"),
        (round(100 * src19["discretionary"]) == 9, "the 2019 discretionary share no longer reproduces the USGS 9%"),
        (round(100 * country_sources["china_share_of_world_pyrites"]) == 93 and round(100 * country_sources["japan_metallurgy"]) == 55
         and round(100 * country_sources["korea_metallurgy"]) == 35, "the country source shares have changed"),
        (s["leader"] == "United Arab Emirates" and round(100 * s["exporters"]["United Arab Emirates"]) == 22 and round(100 * s["exporters"]["Kazakhstan"]) == 13
         and round(100 * s["exporters"]["Qatar"]) == 12 and round(100 * s["exporters"]["Saudi Arabia"]) == 12, "the leading HS 2503 exporters of 2024 have changed"),
        (s["top_importers"][0][0] == "Morocco" and round(100 * s["importers"]["Morocco"]) == 29 and round(100 * s["importers"]["China"]) == 23
         and round(100 * s["importers"]["Indonesia"]) == 9, "the leading HS 2503 importers of 2024 have changed"),
        (all(exports_over_output[c] > 1 for c in ("United Arab Emirates", "Qatar", "Kazakhstan")) and exports_over_output["Saudi Arabia"] < 1
         and exports_over_output["Russia"] < 0.2, "recorded exports no longer exceed USGS output for the UAE, Qatar and Kazakhstan"),
        (round(100 * origins["Indonesia"]["gulf5"]) == 71 and round(100 * origins["China"]["gulf5"]) == 48 and round(100 * mk["India"]["gulf5"]) == 75,
         "the Gulf five's shares of Indonesia, China and India imports have changed"),
        (round(100 * origins["China"]["gulf5_wider"]) == 54 and round(100 * origins["Indonesia"]["gulf5_wider"]) == 72,
         "the wider Middle East shares set beside the IEA figures have changed"),
        (round(100 * origins["Morocco"]["gulf5"]) == 65 and round(100 * s["origins"]["Morocco"]["named"]["Kazakhstan"]) == 30,
         "Morocco's suppliers have changed"),
        (mk["United States"]["largest"] == "Canada" and round(100 * mk["United States"]["largest_share"]) == 88 and mk["European Union"]["largest"] == "Kazakhstan"
         and round(100 * mk["European Union"]["largest_share"]) == 50 and mk["European Union"]["gulf5"] < 0.01, "the US or EU suppliers of HS 2503 have changed"),
        (mk["Japan"]["tonnes"] < 1000 and mk["South Korea"]["tonnes"] < 50000 and mk["Japan"]["largest"] == "South Korea" and mk["South Korea"]["largest"] == "Japan",
         "Japan's and South Korea's small imports no longer read as the page states"),
        (round(100 * mk["China"]["from_leader"]) == 18 and round(100 * mk["India"]["from_leader"]) == 31 and mk["United States"]["from_leader"] == 0,
         "the share bought from the UAE has changed"),
        (a["leader"] == "Japan" and a["value_leader"] == "China" and round(100 * a["exporters"]["Japan"]) == 14 and round(100 * a["exporters"]["China"]) == 14
         and round(100 * a["exporters"]["South Korea"]) == 11, "the leading HS 2807 exporters of 2024 have changed"),
        (a["top_importers"][0][0] == "Morocco" and round(100 * a["importers"]["Chile"]) == 15 and round(100 * a["importers"]["United States"]) == 14,
         "the leading HS 2807 importers have changed"),
        (round(acid["china_t"] / 1e5) == 32 and round(100 * acid["china_to_chile"]) == 38 and round(100 * acid["china_to_indonesia"]) == 10,
         "China's acid exports no longer read 3.2 Mt, 38% to Chile and 10% to Indonesia"),
        (round(100 * acid["chile_from_china"]) == 34 and round(100 * acid["chile_from_peru"]) == 31, "Chile's acid suppliers have changed"),
        (a["markets"]["India"]["largest"] == "South Korea" and a["markets"]["United States"]["largest"] == "Canada" and a["markets"]["China"]["largest"] == "South Korea",
         "the largest acid suppliers of India, the US or China have changed"),
        (round(100 * acid["trade_over_maslin_use"]) == 10, "acid trade is no longer about a tenth of the 246 Mt used"),
        (round(100 * elemental_over_output) == 50, "HS 2503 trade is no longer about half of world output"),
        (abs(forecast["shortfall_over_baseline"][0] - 0.40) < 0.02 and abs(forecast["shortfall_over_baseline"][1] - 1.30) < 0.02,
         "the shortfall no longer reproduces the paper's 40% to 130% of its baseline"),
        (abs(round(100 * us_only["byproduct_acid_share_2024"]) - 6) == 0 and round(100 * us_only["phosphatic_share_of_acid_2023"]) == 80,
         "the US-only shares have changed"),
        (round(100 * revision["change"]) == -1 and round(100 * p24_first["gulf5"]) == 23, "the revision of 2024 between the two USGS editions has changed"),
        (min(yb["world"]) == 80300 and max(yb["world"]) == 85800 and yb["world"].index(max(yb["world"])) == 4, "the range of world output 2019 to 2023 has changed"),
        (gulf_series["2024"] == max(gulf_series.values()) and min(gulf_series.values()) > 0.37, "the Gulf five's 2024 export share is no longer the highest since 2017"),
        (abs(trade["250300"]["origins_base"]["China"]["tonnes"] / 1e6 - inputs["yearbook_2019"]["china_imports_2019_mt"]) < 0.5
         and round(100 * s["importers_base"]["China"]) == 32, "BACI and USGS no longer agree on China's 2019 imports"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("sulphur page text no longer matches the data: " + message)
    return {"production": {"2024": p24, "2025e": p25, "2024_in_2025_edition": p24_first}, "sources_of_output": sources,
            "country_sources_2023": country_sources, "trade_by_weight": trade, "trade_year": int(ty), "base_year": int(by),
            "hs2503_origins": origins, "exports_over_output_2024": exports_over_output, "acid": acid,
            "gulf5_export_share_series": gulf_series, "china_acid_exports_series_t": china_acid_series,
            "elemental_trade_over_world_output": elemental_over_output, "forecast": forecast, "united_states_only": us_only,
            "revision_2024": revision}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_sources(src):
    """World output in all forms by source, 2023, as a share of the USGS world total."""
    items = [("Natural gas and petroleum", "Natural gas and petroleum", NAVY), ("Petroleum", "Petroleum", NAVY), ("Natural gas", "Natural gas", NAVY),
             ("Metallurgy", "Metal smelting", TEAL), ("All forms and sources, unspecified", "Unspecified", GREY), ("Pyrites", "Pyrites", AMBER),
             ("Frasch, native", "Frasch and native", AMBER)]
    left, plot, h, step = 170, 280, 14, 21
    body, y = [], 4
    for key, label, fill in items:
        v = src["share"][key]
        w = v * plot / 0.4
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label)}</text>')
        body.append(bar(left, y, w, h, fill, f"{label}: {pct(v)} of world sulphur output in all forms, 2023"))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}">{pct(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="World sulphur output by source, 2023" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_gulf(trade, ty, by):
    """Share of each market's imports of elemental sulphur (HS 2503) bought from the five Gulf states, base year and latest year."""
    left, plot, h = 118, 300, 12
    body, y = [], 4
    for m in MARKETS:
        rec = trade["250300"]["markets"][m]
        body.append(f'<text x="{left - 8}" y="{y + 18}" fill="{INK}" text-anchor="end">{escape(m)}</text>')
        for year, v, fill, weight in ((by, rec["gulf5_base"], GREY, "400"), (ty, rec["gulf5"], TEAL, "600")):
            w = max(v * plot, 1.0)
            body.append(bar(left, y, w, h, fill, f"{m}: {pct(v)} of its HS 2503 imports by weight from the five Gulf states in {year}"))
            body.append(f'<text x="{left + w + 6:.1f}" y="{y + 10}" fill="{INK}" font-weight="{weight}">{pct(v)} {year}</text>')
            y += h + 2
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of elemental sulphur imports from five Gulf states, by market" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, sulphur, 2026 edition", "mcs2025": "USGS, sulphur, 2025 edition", "mcs2022": "USGS, sulphur, 2022 edition",
          "myb2023": "USGS Minerals Yearbook 2023, sulphur tables", "myb2019": "USGS Minerals Yearbook 2019, sulphur",
          "iea2026": "IEA, Global Critical Minerals Outlook 2026", "iea2021": "IEA, The Role of Critical Minerals in Clean Energy Transitions, 2021",
          "maslin2022": "Maslin, Van Heerde and Day, 2022", "wco_ch25": "WCO, HS 2017, Chapter 25", "wco_ch28": "WCO, HS 2017, Chapter 28",
          "baci": "CEPII BACI V202601"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    wp, m25, yb, us, iea, ms = (inputs[k] for k in ("world_production", "mcs2025_tables", "yearbook", "salient_us", "iea", "maslin"))
    p24, p25 = r["production"]["2024"], r["production"]["2025e"]
    s24, s25 = p24["share"], p25["share"]
    t, ty, by = r["trade_by_weight"], r["trade_year"], r["base_year"]
    s, a = t["250300"], t["280700"]
    src23, src19 = r["sources_of_output"]["2023"], r["sources_of_output"]["2019"]
    o, cs, ac = r["hs2503_origins"], r["country_sources_2023"], r["acid"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    def share_or(d, c):
        v = d.get(c)
        return "under 0.1%" if v is not None and 0 < v < 0.001 else (pct(v, 1) if v is not None and 0 < v < 0.01 else (pct(v) if v else "0%"))

    out_rows = []
    for c in TABLE_COUNTRIES:
        v24 = wp["rows_2024"].get(c)
        out_rows.append(row(c, [f"{v24:,}" if v24 else "in other countries", pct(s24[c]) if v24 else "",
                                share_or(s["exporters"], c), share_or(s["importers"], c), share_or(a["exporters"], c)]))
    out_rows.append(row("Five Gulf states", [f'{sum(wp["rows_2024"][k] for k in GULF5):,}', pct(p24["gulf5"]), pct(s["gulf5"]),
                                             pct(sum(s["importers"][k] for k in GULF5)), pct(sum(a["exporters"][k] for k in GULF5), 1)]))
    out_rows.append(row("World", [f'{wp["world_2024"]:,}', "100%", f'{s["world_tonnes"] / 1e6:.1f} Mt', "", f'{a["world_tonnes"] / 1e6:.1f} Mt']))

    src_rows = []
    labels = {"Natural gas and petroleum": "By-product, natural gas and petroleum", "Petroleum": "By-product, petroleum", "Natural gas": "By-product, natural gas",
              "Metallurgy": "By-product, metallurgy", "All forms and sources, unspecified": "All forms and sources, unspecified",
              "Pyrites": "Pyrites", "Frasch, native": "Frasch and other native sulphur"}
    for k, lab in labels.items():
        src_rows.append(row(lab, [f'{yb["world_by_source"][k][0]:,}', pct_cell(src19["share"][k]), f'{yb["world_by_source"][k][-1]:,}', pct_cell(src23["share"][k])]))
    src_rows.append(row("World (published total)", [f'{yb["world"][0]:,}', "100%", f'{yb["world"][-1]:,}', "100%"]))

    def m_cell_s(m):
        x = s["markets"][m]
        lead = "" if x["largest"] is None else f'{x["largest"]} {pct(x["largest_share"])}'
        return [f'{x["tonnes"] / 1000:,.0f}', pct_cell(x["from_leader"]), pct_cell(x["gulf5"]), lead]
    market_rows_s = [row(m, m_cell_s(m)) for m in MARKETS]

    def m_cell_a(m):
        x = a["markets"][m]
        china = "own exporter" if m == "China" else pct_cell(x["named"]["China"])
        return [f'{x["tonnes"] / 1000:,.0f}', pct_cell(x["from_leader"]), china, f'{x["largest"]} {pct(x["largest_share"])}']
    market_rows_a = [row(m, m_cell_a(m)) for m in MARKETS]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    titles = {"250300": "Sulphur of all kinds, except sublimed, precipitated and colloidal (250300)", "280700": "Sulphuric acid; oleum (280700)"}
    for code in tr["codes"]:
        item = tr["years_data"][str(tyear)][code]
        top = item["exporters"][0]
        cells = (titles[code], f'USD {item["world_usd"] / 1e6:,.0f} million', f'{top["name"]} · {top["share"]:.0%}', inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    eo = r["exports_over_output_2024"]
    usd = r["united_states_only"]
    i24 = us["years"].index(2024)
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": ty, "base_year": by, "value_year": tyear,
        "chart_sources": chart_sources(src23), "chart_gulf": chart_gulf(t, ty, by),
        "out_rows": "\n".join(out_rows), "src_rows": "\n".join(src_rows), "market_rows_s": "\n".join(market_rows_s),
        "market_rows_a": "\n".join(market_rows_a), "trade_rows": "\n".join(trade_rows),
        # production
        "w24": f'{wp["world_2024"] / 1000:.1f}', "w25": f'{wp["world_2025"] / 1000:.1f}', "w24_first": f'{m25["world_2024"] / 1000:.1f}',
        "w23": f'{yb["world"][-1] / 1000:.1f}', "w19": f'{yb["world"][0] / 1000:.1f}',
        "cn_s": pct(s24["China"]), "us_s": pct(s24["United States"]), "ru_s": pct(s24["Russia"]), "sa_s": pct(s24["Saudi Arabia"]),
        "ae_s": pct(s24["United Arab Emirates"]), "ca_s": pct(s24["Canada"]), "kz_s": pct(s24["Kazakhstan"]), "qa_s": pct(s24["Qatar"]),
        "cn_s25": pct(s25["China"]), "g5_out": pct(p24["gulf5"]), "g5_out25": pct(p25["gulf5"]), "g5_out19": pct(src19["gulf5_output"]),
        "g5_out_first": pct(r["production"]["2024_in_2025_edition"]["gulf5"]),
        # sources
        "og23": pct(src23["oil_and_gas"]), "met23": pct(src23["share"]["Metallurgy"]), "bp23": pct(src23["byproduct"]),
        "un23": pct(src23["share"]["All forms and sources, unspecified"]), "py23": pct(src23["share"]["Pyrites"]),
        "fr23": pct(src23["share"]["Frasch, native"], 1), "disc23": pct(src23["discretionary"]), "disc19": pct(src19["discretionary"]),
        "og19": pct(src19["oil_and_gas"]), "met19": pct(src19["share"]["Metallurgy"]),
        "cn_met": pct(cs["china_metallurgy"]), "cn_py": pct(cs["china_pyrites"]), "cn_py_world": pct(cs["china_share_of_world_pyrites"]),
        "jp_met": pct(cs["japan_metallurgy"]), "kr_met": pct(cs["korea_metallurgy"]), "pl_frasch": pct(cs["poland_frasch_share_of_world_frasch_native"]),
        "sa23": f'{yb["country_sources_2023"]["Saudi Arabia"]["Total"] / 1000:.1f}',
        "w_min": f'{min(yb["world"]) / 1000:.1f}', "w_max": f'{max(yb["world"]) / 1000:.1f}',
        "y_min": yb["years"][yb["world"].index(min(yb["world"]))], "y_max": yb["years"][yb["world"].index(max(yb["world"]))],
        # elemental trade
        "s_world": f'{s["world_tonnes"] / 1e6:.1f}', "s_world_base": f'{s["world_tonnes_base"] / 1e6:.1f}',
        "s_ae": pct(s["exporters"]["United Arab Emirates"]), "s_kz": pct(s["exporters"]["Kazakhstan"]), "s_qa": pct(s["exporters"]["Qatar"]),
        "s_sa": pct(s["exporters"]["Saudi Arabia"]), "s_ca": pct(s["exporters"]["Canada"]), "s_us": pct(s["exporters"]["United States"]),
        "s_ru": pct(s["exporters"]["Russia"]), "s_ru_base": pct(s["exporters_base"]["Russia"]), "s_cn": pct(s["exporters"]["China"], 1),
        "s_kr": pct(s["exporters"]["South Korea"]), "s_jp": pct(s["exporters"]["Japan"]),
        "s_g5": pct(s["gulf5"]), "s_g5_base": pct(s["gulf5_base"]), "s_ae_v": pct(s["by_value"]["United Arab Emirates"]),
        "s_noweight": pct(s["flows_without_weight"], 1),
        "si_ma": pct(s["importers"]["Morocco"]), "si_cn": pct(s["importers"]["China"]), "si_id": pct(s["importers"]["Indonesia"]),
        "si_br": pct(s["importers"]["Brazil"]), "si_in": pct(s["importers"]["India"]), "si_cn_base": pct(s["importers_base"]["China"]),
        "si_sg": pct(s["importers"]["Singapore"]), "si_ch": pct(s["importers"]["Switzerland"]),
        "s_over_out": pct(r["elemental_trade_over_world_output"]),
        "eo_ae": f'{eo["United Arab Emirates"]:.1f}', "eo_qa": f'{eo["Qatar"]:.1f}', "eo_kz": f'{eo["Kazakhstan"]:.1f}',
        "x_ae": f'{s["exporters"]["United Arab Emirates"] * s["world_tonnes"] / 1e6:.1f}', "x_qa": f'{s["exporters"]["Qatar"] * s["world_tonnes"] / 1e6:.1f}',
        "x_kz": f'{s["exporters"]["Kazakhstan"] * s["world_tonnes"] / 1e6:.1f}',
        "o_ae": f'{wp["rows_2024"]["United Arab Emirates"] / 1000:.1f}', "o_qa": f'{wp["rows_2024"]["Qatar"] / 1000:.1f}', "o_kz": f'{wp["rows_2024"]["Kazakhstan"] / 1000:.2f}',
        "cn19_mt": f'{s["origins_base"]["China"]["tonnes"] / 1e6:.1f}', "cn19_usgs": inputs["yearbook_2019"]["china_imports_2019_mt"],
        # markets
        "m_us_ca": pct(s["markets"]["United States"]["largest_share"]), "m_us_g5": pct(s["markets"]["United States"]["gulf5"]),
        "m_eu_kz": pct(s["markets"]["European Union"]["largest_share"]), "m_eu_kt": f'{s["markets"]["European Union"]["tonnes"] / 1000:,.0f}',
        "m_in_g5": pct(s["markets"]["India"]["gulf5"]), "m_in_g5_base": pct(s["markets"]["India"]["gulf5_base"]), "m_in_ae": pct(s["markets"]["India"]["from_leader"]),
        "m_in_om": pct(s["markets"]["India"]["named"]["Oman"]), "m_cn_g5": pct(s["markets"]["China"]["gulf5"]), "m_cn_g5_base": pct(s["markets"]["China"]["gulf5_base"]),
        "m_cn_ae": pct(s["markets"]["China"]["from_leader"]), "m_cn_ca": pct(s["markets"]["China"]["named"]["Canada"]),
        "m_cn_kr": pct(s["markets"]["China"]["named"]["South Korea"]), "m_cn_jp": pct(s["markets"]["China"]["named"]["Japan"]),
        "m_jp_t": f'{s["markets"]["Japan"]["tonnes"]:,.0f}', "m_kr_kt": f'{s["markets"]["South Korea"]["tonnes"] / 1000:,.0f}',
        "cn_wide": pct(o["China"]["gulf5_wider"]), "id_g5": pct(o["Indonesia"]["gulf5"]), "id_wide": pct(o["Indonesia"]["gulf5_wider"]),
        "id_mt": f'{o["Indonesia"]["tonnes"] / 1e6:.1f}', "id_mt_base": f'{s["origins_base"]["Indonesia"]["tonnes"] / 1e6:.1f}',
        "ma_g5": pct(o["Morocco"]["gulf5"]), "ma_kz": pct(s["origins"]["Morocco"]["named"]["Kazakhstan"]), "ma_mt": f'{o["Morocco"]["tonnes"] / 1e6:.1f}',
        "cl_ca": pct(s["origins"]["Chile"]["named"]["Canada"]), "kz_to_ma": pct(s["destinations"]["Kazakhstan"]["named"]["Morocco"]),
        "kr_to_cn": pct(s["destinations"]["South Korea"]["named"]["China"]), "jp_to_cn": pct(s["destinations"]["Japan"]["named"]["China"]),
        "g5_2017": pct(r["gulf5_export_share_series"]["2017"]),
        # acid
        "a_world": f'{a["world_tonnes"] / 1e6:.1f}', "a_world_base": f'{a["world_tonnes_base"] / 1e6:.1f}',
        "a_jp": pct(a["exporters"]["Japan"]), "a_cn": pct(a["exporters"]["China"]), "a_kr": pct(a["exporters"]["South Korea"]),
        "a_ca": pct(a["exporters"]["Canada"]), "a_bg": pct(a["exporters"]["Bulgaria"]), "a_pe": pct(a["exporters"]["Peru"]),
        "a_cn_v": pct(a["by_value"]["China"]), "a_leader_base": a["leader_base"],
        "ai_ma": pct(a["importers"]["Morocco"]), "ai_cl": pct(a["importers"]["Chile"]), "ai_us": pct(a["importers"]["United States"]),
        "ai_in": pct(a["importers"]["India"]), "ai_ph": pct(a["importers"]["Philippines"]), "ai_id": pct(a["importers"]["Indonesia"]),
        "a_cn_t": f'{ac["china_t"] / 1e6:.1f}', "a_cn_cl": pct(ac["china_to_chile"]), "a_cn_id": pct(ac["china_to_indonesia"]),
        "a_cn_ma": pct(ac["china_to_morocco"]), "a_cl_cn": pct(ac["chile_from_china"]), "a_cl_pe": pct(ac["chile_from_peru"]),
        "a_cl_mt": f'{ac["chile_t"] / 1e6:.1f}', "a_id_cn": pct(ac["indonesia_from_china"]), "a_over_use": pct(ac["trade_over_maslin_use"]),
        "a_cn_t19": f'{r["china_acid_exports_series_t"]["2019"] / 1e6:.1f}', "a_cn_t22": f'{r["china_acid_exports_series_t"]["2022"] / 1e6:.1f}',
        "a_cn_t23": f'{r["china_acid_exports_series_t"]["2023"] / 1e6:.1f}',
        "a_in_kr": pct(a["markets"]["India"]["largest_share"]), "a_in_jp": pct(a["markets"]["India"]["from_leader"]),
        "a_us_ca": pct(a["markets"]["United States"]["largest_share"]), "a_cn_kr": pct(a["markets"]["China"]["largest_share"]),
        "a_cn_imp_kt": f'{a["markets"]["China"]["tonnes"] / 1000:,.0f}',
        "a_eu_kt": f'{a["markets"]["European Union"]["tonnes"] / 1000:,.0f}', "a_eu_top": a["markets"]["European Union"]["largest"],
        "a_eu_top_s": pct(a["markets"]["European Union"]["largest_share"]),
        # IEA
        "iea_cn55": pct(iea["china_imports_from_middle_east_2025"]), "iea_id75": pct(iea["indonesia_imports_from_middle_east"]),
        "iea_cn_acid": iea["china_acid_exports_2025_mt"],
        # forecast
        "m_base_s": ms["baseline_sulfur_mt"], "m_base_a": ms["baseline_acid_mt"], "m_g1": ms["demand_growth_pct_per_year"][0],
        "m_g2": ms["demand_growth_pct_per_year"][1], "m_g3": ms["demand_growth_pct_per_year"][2], "m_lo": ms["shortfall_2040_mt_acid"][0],
        "m_hi": ms["shortfall_2040_mt_acid"][1], "myb21": f'{r["forecast"]["myb_2021_world"] / 1000:.1f}',
        # United States only
        "us_p24": f'{us["production_total"][i24] / 1000:.2f}', "us_bp24": pct(usd["byproduct_acid_share_2024"]),
        "us_phos": pct(usd["phosphatic_share_of_acid_2023"]), "us_cu": pct(usd["copper_ores_share_of_acid_2023"]),
        "us_cu_bp": pct(usd["copper_share_of_byproduct_acid_2023"]), "us_nir24": us["net_import_reliance_pct"][i24],
        "us_ca": pct(us["import_sources_2021_24_total"]["Canada"]), "us_mx": pct(us["import_sources_2021_24_total"]["Mexico"]),
        "us_pr24": f'{us["price_usd_per_t"][i24]:.0f}', "us_pr25": f'{us["price_usd_per_t"][-1]:.0f}',
        "us_ops": us["operations_2025"], "tampa0": us["tampa_2025_usd_per_long_ton"]["start"], "tampa1": us["tampa_2025_usd_per_long_ton"]["early_october"],
        "references": "\n".join(f'    <li><a href="{escape(x["url"], quote=True)}">{escape(x["title"])}</a> · {escape(x["vintage"])}</li>' for x in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def own_words(page):
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r'<ul class="refs">.*?</ul>', " ", body, flags=re.S)       # source titles keep their own spelling
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    return re.sub(r"“[^”]*”", " ", body)                                      # quotations removed


def page_checks(page):
    """No unfilled field; none of the words the house style excludes outside quotations; sulphur is never said to be mined in
    the page's own words (USGS reports production and recovery); and the page's own words use British spelling."""
    m = re.search(r"\$[a-z_]\w*", page)
    if m:
        raise SystemExit("sulphur page has an unfilled field: " + m.group(0))
    own = own_words(page)
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "the world’s", "—", "–", "chokepoint", "draining"):
        if word in own.lower():
            raise SystemExit(f"sulphur page uses a word or dash the house style excludes: {word}")
    m = re.search(r"\bmin(e|es|ed|ing)\b", own, flags=re.I)
    if m:
        raise SystemExit("sulphur page uses a mining word outside a quotation: " + own[max(0, m.start() - 80):m.end() + 40])
    m = re.search(r"\bsulfur|\bsulfuric|fertiliz|desulfur", own, flags=re.I)
    if m:
        raise SystemExit("sulphur page uses US spelling outside a quotation or title: " + own[max(0, m.start() - 80):m.end() + 40])


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    page = render(inputs, results)
    page_checks(page)
    p, t = results["production"]["2024"], results["trade_by_weight"]["250300"]
    src23 = results["sources_of_output"]["2023"]
    data = {
        "title": "Sulphur and sulphuric acid chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Fertiliser · metal leaching", "stage": "Recovery at refineries, gas plants and smelters", "mechanism": "byproduct",
            "physics": (f"Sulphur is recovered when oil and gas are desulphurised and when sulphide ores are smelted, so output follows those industries, "
                        f"not demand for sulphur; in 2023 USGS attributed {pct(src23['oil_and_gas'])} of world output to oil and gas, "
                        f"{pct(src23['share']['Metallurgy'])} to metallurgy and {pct(src23['discretionary'])} to Frasch, native sulphur and pyrites"),
            "holder": "China (output in all forms) · five Gulf states (exports of elemental sulphur)",
            "share": (f'China {pct(p["share"]["China"])} of world output in all forms, 2024 (USGS, sulphur content); Iran, Kuwait, Qatar, Saudi Arabia and '
                      f'the United Arab Emirates {pct(p["gulf5"])} of output and {pct(t["gulf5"])} of world exports of elemental sulphur by weight '
                      f'(HS 2503, {results["trade_year"]}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../phosphate-food-chain/phosphate-food-chain", "label": "Phosphate / food chain"},
                    {"href": "../copper-chain/copper-chain", "label": "Copper chain"},
                    {"href": "../nickel-chain/nickel-chain", "label": "Nickel chain"},
                    {"href": "../battery-chain/battery-chain", "label": "Battery chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote sulfur_chain.json and sulfur-chain.html: China %s of world output (2024); Gulf five %s of output and %s of HS 2503 exports by weight"
          % (pct(p["share"]["China"]), pct(p["gulf5"]), pct(t["gulf5"])))


if __name__ == "__main__":
    build()
