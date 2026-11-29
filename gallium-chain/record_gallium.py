"""Build the static gallium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS tables and quotations, the Chinese export-control texts, and the US Census and
Eurostat records for the gallium tariff lines, transcribed and checked 29 Nov 2026), article.html.in and
out/gallium_trade.json (trade by value for the HS 811292 basket, written by an earlier extract and left unchanged).
No network access. Run from the repository root:
    python gallium-chain/record_gallium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "gallium_trade.json"
OUT = HERE / "out" / "gallium_chain.json"
ARTICLE = HERE / "gallium-chain.html"

TITLE = "China recovers almost all primary gallium; the EU and the United States buy it from different places"
DECK = ("China produced 99% of low-purity primary gallium in 2024, mostly at its alumina refineries, which made 60% of all alumina. "
        "By weight, China supplied 77% of the gallium the EU imported that year and 8% of what the United States imported, "
        "most of which was recorded as coming from Canada, Germany and Japan.")
YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
PRIMARY_2024 = ("China", "Japan", "Russia", "South Korea")   # primary producers for 2024 in the 2026 summary, plus South Korea from the 2025 one
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def tonnes(kg, places=1):
    return f"{kg / 1000:,.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def evaluate(inputs):
    pp = inputs["primary_production"]["years"]
    production = {}
    for year in YEARS:
        rec = pp[year]
        total = sum(rec["rows"].values())
        if abs(total / rec["world"] - 1) > 0.015:
            raise SystemExit(f"gallium {year}: the country rows do not add to the published world total")
        production[year] = {"china": rec["rows"]["China"], "world": rec["world"], "china_share": rec["rows"]["China"] / sum(rec["rows"].values()),
                            "outside_china": total - rec["rows"]["China"]}
    revisions = {y: {"earlier_china": r["china"], "later_china": r["later"]["china"], "earlier_share": r["china"] / r["world"],
                     "later_share": r["later"]["china"] / r["later"]["world"], "earlier_source": r["source"], "later_source": r["later"]["source"]}
                 for y, r in pp_earlier(inputs).items()}
    cap = inputs["capacity"]
    capacity = {"china_share_2025": cap["2025"]["rows"]["China"] / cap["2025"]["world"], "world_2025": cap["2025"]["world"],
                "china_2025": cap["2025"]["rows"]["China"], "china_share_2023": cap["2023"]["rows"]["China"] / cap["2023"]["world"],
                "use_2025": production["2025"]["world"] / cap["2025"]["world"], "china_use_2025": production["2025"]["china"] / cap["2025"]["rows"]["China"]}

    al = inputs["alumina"]
    alumina = {"china_share_2024": al["china_2024"] / al["world_2024"], "outside_china_share_2024": 1 - al["china_2024"] / al["world_2024"],
               "china_growth_2019_2024": al["china_2024"] / al["china_2019"] - 1,
               "ga_growth_2019_2024": production["2024"]["china"] / production["2019"]["china"],
               "g_per_t_2019": production["2019"]["china"] * 1000 / (al["china_2019"] * 1000),
               "g_per_t_2024": production["2024"]["china"] * 1000 / (al["china_2024"] * 1000),
               "ga_outside_china_share_2024": production["2024"]["outside_china"] / sum(pp["2024"]["rows"].values())}
    # Modelled: gallium contained in the bauxite mined in 2024 at the USGS average grade, against primary output
    contained_t = al["world_bauxite_2024_kt"] * 1000 * al["gallium_in_bauxite_ppm"] / 1e6
    modelled = {"contained_t": contained_t, "recovered_share": production["2024"]["world"] / 1000 / contained_t}

    rc = inputs["refined_and_consumption"]
    refined = {"share_of_low_purity_same_edition": rc["high_purity_refined_2024_kg"] / pp_earlier(inputs)["2024"]["world"],
               "china_consumption_share_2022": rc["china_consumption_2022_kg"] / rc["world_consumption_2022_kg"]}

    us = inputs["us_census"]["years"]
    us_r = {}
    for year in list(YEARS) + ["2026"]:
        rec = us[year]
        by = rec["by_country_kg"]
        primary = sum(by.get(c, 0) for c in PRIMARY_2024)
        us_r[year] = {"kg": rec["kg"], "usd": rec["usd"], "unit_value": rec["usd"] / rec["kg"], "china_share": by.get("China", 0) / rec["kg"],
                      "top": sorted(by.items(), key=lambda kv: -kv[1])[:3], "months": rec["months"],
                      "share_from_non_primary_producers": 1 - primary / rec["kg"]}
    us24 = us["2024"]["by_country_kg"]
    us_r["2024"]["shares"] = {c: v / us["2024"]["kg"] for c, v in us24.items()}
    period = ("2021", "2022", "2023", "2024")
    period_total = sum(us[y]["kg"] for y in period)
    usgs_sources = inputs["usgs_us"]["import_sources_2021_2024"]
    reproduced = {c: sum(us[y]["by_country_kg"].get(c, 0) for y in period) / period_total for c in usgs_sources if c != "Other"}
    monthly = inputs["us_census"]["china_monthly_kg"]
    lull = sum(v for m, v in monthly.items() if "2025-04" <= m <= "2026-03")
    resumed = sum(v for m, v in monthly.items() if "2026-04" <= m <= "2026-08")
    early_2025 = sum(v for m, v in monthly.items() if "2025-01" <= m <= "2025-03")
    after_2023 = sum(v for m, v in monthly.items() if "2023-08" <= m <= "2023-11")
    basket = inputs["us_census"]["basket_8112_92_by_line"]["2024"]
    basket_usd = sum(v["usd"] for v in basket.values())
    basket_kg = sum(v["kg"] for v in basket.values())
    us_basket = {"gallium_value_share_2024": basket["8112921000"]["usd"] / basket_usd, "gallium_weight_share_2024": basket["8112921000"]["kg"] / basket_kg,
                 "basket_usd_2024": basket_usd}

    eu = inputs["eu_comext"]["years"]
    eu_r = {}
    for year in YEARS:
        rec = eu[year]
        by = rec["by_partner_kg"]
        eu_r[year] = {"kg": rec["extra_eu_kg"], "eur": rec["extra_eu_eur"], "china_kg": by.get("China", 0), "china_share": by.get("China", 0) / rec["extra_eu_kg"],
                      "unit_value": rec["extra_eu_eur"] / rec["extra_eu_kg"], "top": sorted(by.items(), key=lambda kv: -kv[1])[:3]}
    eb = inputs["eu_comext"]["basket_811292_extra_eu"]["2024"]
    eu_basket = {"gallium_value_share_2024": eu["2024"]["extra_eu_eur"] / eb["eur"], "gallium_weight_share_2024": eu["2024"]["extra_eu_kg"] / eb["kg"]}

    wafers = inputs["us_census_gaas_wafers_doped"]["years"]
    wf = {y: {"usd": wafers[y]["usd"], "kg": wafers[y]["kg"], "china_usd": wafers[y]["by_country_usd"].get("China", 0),
              "top_usd": sorted(wafers[y]["by_country_usd"].items(), key=lambda kv: -kv[1])[:3]} for y in wafers}
    wf["2024"]["taiwan_value_share"] = wafers["2024"]["by_country_usd"]["Taiwan"] / wafers["2024"]["usd"]
    undoped = inputs["us_census_gaas_wafers_undoped"]["years"]
    undoped_uv_2025 = undoped["2025"]["usd"] / undoped["2025"]["kg"]

    trade = load(TRADE)
    t24 = trade["years_data"]["2024"]["811292"]
    basket_world = {"world_usd": t24["world_usd"], "leader": t24["exporters"][0]["name"], "leader_share": t24["exporters"][0]["share"],
                    "exporters": [(e["name"], e["share"]) for e in t24["exporters"][:6]]}

    c = inputs["controls"]
    ecp = inputs["atlas_export_controls_page"]
    p, a, u, e = production, alumina, us_r, eu_r
    checks = [
        (0.985 <= p["2024"]["china_share"] < 0.995, "China's 2024 share of primary gallium no longer rounds to 99%"),
        (0.595 <= a["china_share_2024"] < 0.605, "China's 2024 share of alumina no longer rounds to 60%"),
        (0.765 <= e["2024"]["china_share"] < 0.775 and 0.765 <= e["2025"]["china_share"] < 0.775,
         "China's share of EU gallium imports in 2024 or 2025 no longer rounds to 77%"),
        (0.075 <= u["2024"]["china_share"] < 0.085, "China's share of US gallium imports in 2024 no longer rounds to 8%"),
        ([k for k, _ in u["2024"]["top"]] == ["Canada", "Germany", "Japan"] and sum(v for _, v in u["2024"]["top"]) / u["2024"]["kg"] > 0.5,
         "Canada, Germany and Japan are no longer the three largest recorded origins of US imports, with most of the tonnage"),
        (all(abs(reproduced[k] - usgs_sources[k]) < 0.01 for k in reproduced), "the Census records no longer reproduce the USGS import sources for 2021-24"),
        (abs(u["2024"]["kg"] / inputs["usgs_us"]["imports_metal"]["2024"] - 1) < 0.01, "Census 2024 gallium imports no longer match the USGS figure"),
        (us_basket["gallium_value_share_2024"] < 0.02 and eu_basket["gallium_value_share_2024"] < 0.08,
         "gallium is no longer under 2% of US, or under 8% of EU, imports of the HS 811292 basket by value"),
        (a["ga_growth_2019_2024"] > 2.4 and a["china_growth_2019_2024"] < 0.2 and 1.9 < a["g_per_t_2024"] / a["g_per_t_2019"] < 2.2,
         "China's gallium and alumina growth no longer read as the page states"),
        (0.035 < modelled["recovered_share"] < 0.045, "the modelled recovery share is no longer about 4%"),
        (a["ga_outside_china_share_2024"] < 0.015 and a["outside_china_share_2024"] > 0.39, "the contrast outside China has changed"),
        (lull < 10 and resumed > 2000 and early_2025 > 1000 and after_2023 == 0, "the US monthly record of China-origin gallium no longer reads as stated"),
        (all(wf[y]["china_usd"] == 0 for y in ("2024", "2025", "2026")) and wf["2022"]["china_usd"] > 0 and wf["2023"]["china_usd"] > 0,
         "US imports of doped GaAs wafers from China no longer read as stated"),
        (wf["2024"]["top_usd"][0][0] == "Taiwan", "Taiwan is no longer the largest origin of US doped GaAs wafer imports by value"),
        (e["2022"]["china_kg"] > e["2023"]["china_kg"] < e["2024"]["china_kg"] > e["2025"]["china_kg"],
         "the EU's imports from China no longer fall, rise and fall as described"),
        (revisions["2022"]["later_china"] < revisions["2022"]["earlier_china"] and revisions["2023"]["later_china"] > revisions["2023"]["earlier_china"]
         and revisions["2024"]["later_china"] > revisions["2024"]["earlier_china"], "the direction of the USGS revisions has changed"),
        (c["no59"]["from"] == "2026-11-28" and c["no72"]["until"] == "2026-11-27", "the suspension notices no longer join without a gap"),
        (undoped_uv_2025 < 5, "the undoped wafer line no longer has an implausible unit value"),
        (0.5 < capacity["use_2025"] < 0.56 and 0.93 < capacity["china_share_2025"] < 0.95, "the capacity figures no longer read as stated"),
        (basket_world["leader"] == "China" and 0.28 < basket_world["leader_share"] < 0.3, "the basket's leading exporter by value has changed"),
        (u["2026"]["unit_value"] > u["2025"]["unit_value"] > u["2024"]["unit_value"], "US unit values no longer rise year by year"),
        (sum(v for _, v in u["2026"]["top"]) / u["2026"]["kg"] > 0.5, "the three largest origins of US imports in 2026 no longer supply most of them"),
        (all(p[y]["china_share"] > 0.96 for y in YEARS), "China's share of primary gallium has fallen below 97% in a year the page covers"),
        (all(p[a]["china"] < p[b]["china"] for a, b in (("2022", "2023"), ("2023", "2024"), ("2024", "2025"))), "China's output no longer rose in every year from 2022 to 2025"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("gallium page text no longer matches the data: " + message)
    return {"primary_production": production, "revisions": revisions, "capacity": capacity, "alumina": alumina,
            "modelled_recovery_2024": modelled, "refined": refined, "us_imports": us_r, "us_import_sources_reproduced_2021_2024": reproduced,
            "us_china_monthly": {"aug_nov_2023": after_2023, "jan_mar_2025": early_2025, "apr_2025_mar_2026": lull, "apr_aug_2026": resumed},
            "us_basket": us_basket, "eu_imports": eu_r, "japan_from_china_2022": rc["japan_import_share_from_china_2022"], "eu_basket": eu_basket, "us_gaas_wafers_doped": wf,
            "us_gaas_wafers_undoped_unit_value_2025": undoped_uv_2025, "basket_world_2024": basket_world,
            "export_controls_page": {"bgs_share": ecp["bgs_china_share_2021_2023"],
                                     "usgs_share_2021_2023": [p[y]["china_share"] for y in ("2021", "2022", "2023")]}}


def pp_earlier(inputs):
    return inputs["primary_production"]["earlier_estimates"]


def listing(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_shares(r):
    """China's share at each production stage and in each importer's records, labelled by measure."""
    rows = [
        ("Alumina output, 2024", r["alumina"]["china_share_2024"], NAVY, "USGS, production"),
        ("Primary gallium output, 2024", r["primary_production"]["2024"]["china_share"], NAVY, "USGS, production"),
        ("Primary gallium capacity, 2025", r["capacity"]["china_share_2025"], NAVY, "USGS, capacity"),
        ("Japan's gallium imports, 2022", r["japan_from_china_2022"], TEAL, "USGS estimate"),
        ("EU gallium imports, 2024", r["eu_imports"]["2024"]["china_share"], TEAL, "Eurostat, by weight"),
        ("US gallium imports, 2024", r["us_imports"]["2024"]["china_share"], TEAL, "US Census, by weight"),
        ("HS 811292 basket exports, 2024", r["basket_world_2024"]["leader_share"], GREY, "BACI, by value, not gallium alone"),
    ]
    left, plot, bar, step = 206, 260, 14, 24
    y = 8
    body = [f'<line x1="{left}" x2="{left}" y1="4" y2="{8 + step * len(rows)}" stroke="{RULE}"/>']
    for label, v, colour, basis in rows:
        w = max(v * plot, 1.0)
        rr = min(3, w / 2)
        d = f"M{left} {y}h{w - rr:.1f}a{rr} {rr} 0 0 1 {rr} {rr}v{bar - 2 * rr:.1f}a{rr} {rr} 0 0 1 -{rr} {rr}h-{w - rr:.1f}z"
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    f'<path d="{d}" fill="{colour}"><title>{escape(label)}: China {v:.0%} ({escape(basis)})</title></path>'
                    f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share by stage and in each importer\'s records" '
            f'style="{FONT};font-size:12.5px">' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    q = {k: escape(v, quote=False) for k, v in inputs["quotes"].items()}
    pp, rev, cap, al, mod = r["primary_production"], r["revisions"], r["capacity"], r["alumina"], r["modelled_recovery_2024"]
    us, eu, wf = r["us_imports"], r["eu_imports"], r["us_gaas_wafers_doped"]
    rc, uu, c = inputs["refined_and_consumption"], inputs["usgs_us"], inputs["controls"]
    pin = inputs["primary_production"]["years"]

    prod_rows = []
    for year in YEARS:
        rows = pin[year]["rows"]
        label = year + (" (estimate)" if pin[year].get("estimate") else "")
        prod_rows.append(row(label, [tonnes(rows["China"], 0), tonnes(rows["Japan"], 0), tonnes(rows["Russia"], 0),
                                     (tonnes(rows["Ukraine"], 0) if "Ukraine" in rows else "not listed"), tonnes(pin[year]["world"], 0), pct(pp[year]["china_share"])]))
    series_rows = []
    for year in list(YEARS) + ["2026"]:
        e = eu.get(year)
        u = us[year]
        label = year if year != "2026" else "2026, January to September"
        series_rows.append(row(label, [tonnes(e["kg"]) if e else "not yet published", pct(e["china_share"]) if e else "—",
                                       tonnes(u["kg"]), pct(u["china_share"]), f'{u["unit_value"]:,.0f}']))
    t = {"us": us["2024"]["top"], "eu": eu["2024"]["top"]}

    def others(top, total, skip="China"):
        return ", ".join(f"{n} {pct(v / total)}" for n, v in top if n != skip)

    market_rows = [
        row("United States", ["US Census, ten-digit line, by weight", "2024", f'{tonnes(us["2024"]["kg"])} t', pct(us["2024"]["china_share"]),
                              others(us["2024"]["top"], us["2024"]["kg"])]),
        row("European Union", ["Eurostat, eight-digit line, by weight, imports from outside the EU", "2024", f'{tonnes(eu["2024"]["kg"])} t',
                               pct(eu["2024"]["china_share"]), others(eu["2024"]["top"], eu["2024"]["kg"])]),
        row("Japan", ["USGS estimate, all imported gallium", "2022", "not published", pct(rc["japan_import_share_from_china_2022"]), "not published"]),
        row("South Korea", ["not found", "—", "—", "—", "—"]),
        row("India", ["not found", "—", "—", "—", "—"]),
        row("China", ["own producer", "2024", f'{pct(pp["2024"]["china_share"])} of primary output', "own producer", "—"]),
    ]
    items = c["no23"]["gallium_items"]
    item_rows = "\n".join(f'<tr><td lang="zh">{escape(i["zh"])}</td><td>{escape(i["en"])}</td><td>{escape(", ".join(i["codes"]))}</td></tr>' for i in items)

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'Other metals of heading 81.12, unwrought, powders, waste and scrap ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead,
                 inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(x)}</td>" for x in cells) + "</tr>")

    bw = r["basket_world_2024"]
    hubs = [(i + 1, n) for i, (n, _) in enumerate(bw["exporters"]) if n in ("Singapore", "China, Hong Kong SAR")]
    ordinal = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth"}
    re_exporters = " ".join(f'{"Hong Kong" if n == "China, Hong Kong SAR" else n}, the {ordinal[i]} exporter of the basket in {tyear}, appears in none of the USGS gallium production tables read here.' for i, n in hubs)
    mon = r["us_china_monthly"]
    revs = rev
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"],
        "chart_shares": chart_shares(r), "prod_rows": "\n".join(prod_rows), "series_rows": "\n".join(series_rows), "market_rows": "\n".join(market_rows),
        "item_rows": item_rows, "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "ga_cn": pct(pp["2024"]["china_share"]), "ga_world_t": tonnes(pp["2024"]["world"], 0), "ga_cn_t": tonnes(pp["2024"]["china"], 0),
        "ga_2019_t": tonnes(pp["2019"]["world"], 0), "ga_2025_t": tonnes(pp["2025"]["world"], 0),
        "al_cn": pct(al["china_share_2024"]), "al_out": pct(al["outside_china_share_2024"]), "ga_out": pct(al["ga_outside_china_share_2024"], 1),
        "ga_out_t": tonnes(pp["2024"]["outside_china"], 0),
        "ga_growth": f'{al["ga_growth_2019_2024"]:.1f}', "al_growth": pct(al["china_growth_2019_2024"]),
        "g19": f'{al["g_per_t_2019"]:.1f}', "g24": f'{al["g_per_t_2024"]:.1f}',
        "al_cn_2019": f'{inputs["alumina"]["china_2019"] / 1000:.1f}', "al_cn_2024": f'{inputs["alumina"]["china_2024"] / 1000:.1f}',
        "bx_world": f'{inputs["alumina"]["world_bauxite_2024_kt"] / 1000:.0f}', "contained_t": f'{mod["contained_t"]:,.0f}', "recovered": pct(mod["recovered_share"]),
        "cap_world_t": tonnes(cap["world_2025"], 0), "cap_cn": pct(cap["china_share_2025"]), "cap_use": pct(cap["use_2025"]), "cap_cn_use": pct(cap["china_use_2025"]),
        "cap_cn_2023": pct(cap["china_share_2023"]), "cap_cn_t": tonnes(cap["china_2025"], 0),
        "rev22_old": tonnes(revs["2022"]["earlier_china"], 0), "rev22_new": tonnes(revs["2022"]["later_china"], 0),
        "rev23_old": tonnes(revs["2023"]["earlier_china"], 0), "rev23_new": tonnes(revs["2023"]["later_china"], 0),
        "rev24_old": tonnes(revs["2024"]["earlier_china"], 0), "rev24_new": tonnes(revs["2024"]["later_china"], 0),
        "refined_t": tonnes(rc["high_purity_refined_2024_kg"], 0), "low_2024_old_t": tonnes(pp_earlier(inputs)["2024"]["world"], 0),
        "refined_share": pct(r["refined"]["share_of_low_purity_same_edition"]), "refcap_p": tonnes(rc["refining_capacity_primary_kg"], 0),
        "refcap_s": tonnes(rc["refining_capacity_secondary_kg"], 0), "recycled_22": tonnes(rc["recycled_new_scrap_2022_kg"], 0),
        "refined_22": tonnes(rc["high_purity_refined_2022_kg"], 0), "cons_22": tonnes(rc["world_consumption_2022_kg"], 0),
        "cn_cons_22": tonnes(rc["china_consumption_2022_kg"], 0), "cn_magnets": pct(rc["china_use_2022"]["NdFeB magnets"]),
        "cn_semi": pct(rc["china_use_2022"]["Semiconductors, LEDs and laser diodes"]), "cn_solar": pct(rc["china_use_2022"]["Solar cells"]),
        "us_cons_24": tonnes(uu["consumption"]["2024"]), "us_ic": pct(uu["end_use"]["Integrated circuits"]),
        "eu_cn": pct(eu["2024"]["china_share"]), "eu_cn_25": pct(eu["2025"]["china_share"]), "eu_cn_22": pct(eu["2022"]["china_share"]),
        "eu_t": tonnes(eu["2024"]["kg"]), "eu_others": others(eu["2024"]["top"], eu["2024"]["kg"]),
        "eu_cn_22_t": tonnes(eu["2022"]["china_kg"]), "eu_cn_23_t": tonnes(eu["2023"]["china_kg"]), "eu_cn_24_t": tonnes(eu["2024"]["china_kg"]),
        "eu_cn_25_t": tonnes(eu["2025"]["china_kg"]), "eu_uv_22": f'{eu["2022"]["unit_value"]:.0f}', "eu_uv_25": f'{eu["2025"]["unit_value"]:.0f}',
        "us_cn": pct(us["2024"]["china_share"]), "us_t": tonnes(us["2024"]["kg"]), "us_ca": pct(us["2024"]["shares"]["Canada"]),
        "us_de": pct(us["2024"]["shares"]["Germany"]), "us_jp": pct(us["2024"]["shares"]["Japan"]),
        "us_nonprimary": pct(us["2024"]["share_from_non_primary_producers"]), "us_cn_22": pct(us["2022"]["china_share"]),
        "us_cn_25": pct(us["2025"]["china_share"]), "us_t_25": tonnes(us["2025"]["kg"]), "us_t_26": tonnes(us["2026"]["kg"]),
        "us_uv_24": f'{us["2024"]["unit_value"]:,.0f}', "us_uv_25": f'{us["2025"]["unit_value"]:,.0f}', "us_uv_26": f'{us["2026"]["unit_value"]:,.0f}',
        "usgs_uv_25": f'{uu["unit_value_usd_per_kg"]["2025"]:,}', "usgs_imp_25": f'{uu["imports_metal"]["2025"] / 1000:.0f}',
        "us_top26": listing([n for n, _ in us["2026"]["top"]]),
        "mon_23": "none" if mon["aug_nov_2023"] == 0 else f'{mon["aug_nov_2023"]:,} kilograms', "mon_25": f'{mon["jan_mar_2025"]:,}', "mon_lull": f'{mon["apr_2025_mar_2026"]:,}',
        "mon_26": f'{mon["apr_aug_2026"]:,}',
        "us_basket": pct(r["us_basket"]["gallium_value_share_2024"], 1), "us_basket_w": pct(r["us_basket"]["gallium_weight_share_2024"], 1),
        "eu_basket": pct(r["eu_basket"]["gallium_value_share_2024"], 1), "eu_basket_w": pct(r["eu_basket"]["gallium_weight_share_2024"], 1),
        "wf_24_m": f'{wf["2024"]["usd"] / 1e6:.0f}', "wf_tw": pct(wf["2024"]["taiwan_value_share"]),
        "wf_cn_22": f'{wf["2022"]["china_usd"] / 1e6:.1f}', "wf_cn_23": f'{wf["2023"]["china_usd"] / 1e6:.1f}',
        "wf_top24": listing([n for n, _ in wf["2024"]["top_usd"]]),
        "undoped_uv": f'{r["us_gaas_wafers_undoped_unit_value_2025"]:.2f}',
        "basket_usd": f'{bw["world_usd"] / 1e6:,.0f}', "basket_cn": pct(bw["leader_share"]),
        "re_exporters": re_exporters,
        "ec_bgs": pct(r["export_controls_page"]["bgs_share"]),
        "ec_usgs_lo": pct(min(r["export_controls_page"]["usgs_share_2021_2023"])), "ec_usgs_hi": pct(max(r["export_controls_page"]["usgs_share_2021_2023"])),
        "no23_clause": escape(c["no23"]["licence_clause"]), "no23_clause_en": escape(c["no23"]["licence_clause_en"]),
        "no23_force": escape(c["no23"]["in_force_clause"]),
        "no46_c1": escape(c["no46"]["clause1"]), "no46_c1_en": escape(c["no46"]["clause1_en"].rstrip(".;")),
        "no46_c2": escape(c["no46"]["clause2"]), "no46_c2_en": escape(c["no46"]["clause2_en"].rstrip(".;")),
        "no72": escape(c["no72"]["text"]), "no72_en": escape(c["no72"]["text_en"].rstrip(".;")), "no59": escape(c["no59"]["text"]), "no59_en": escape(c["no59"]["text_en"].rstrip(".;")),
        "share_lo": pct(min(pp[y]["china_share"] for y in YEARS)), "share_hi": pct(max(pp[y]["china_share"] for y in YEARS)),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: v for k, v in q.items()})
    labels = {"mcs2026_gallium": "USGS, gallium, 2026 edition", "mcs2025_gallium": "USGS, gallium, 2025 edition", "mcs2024_gallium": "USGS, gallium, 2024 edition",
              "myb2022_gallium": "USGS Minerals Yearbook 2022, gallium", "myb2023_gallium": "USGS Minerals Yearbook 2023, gallium tables",
              "mcs2026_bauxite": "USGS, bauxite and alumina, 2026 edition", "mcs2021_bauxite": "USGS, bauxite and alumina, 2021 edition",
              "mofcom_2023_23": "MOFCOM and GAC, Announcement 2023 No. 23", "mofcom_2024_46": "MOFCOM, Announcement 2024 No. 46",
              "mofcom_2025_72": "MOFCOM, Announcement 2025 No. 72", "mofcom_2026_59": "MOFCOM, Announcement 2026 No. 59",
              "mofcom_2026_list": "MOFCOM, 2026 announcements", "census": "US Census Bureau", "comext": "Eurostat Comext",
              "wco_2017_ch81": "WCO, HS 2017, Chapter 81", "wco_2022_ch81": "WCO, HS 2022, Chapter 81", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    p, e, u = results["primary_production"], results["eu_imports"], results["us_imports"]
    data = {
        "title": "Gallium", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Primary gallium (GaAs and GaN chips, magnets)", "stage": "By-product recovery at alumina refineries", "mechanism": "byproduct",
            "physics": (f'Recovered from bauxite during alumina refining. China made {pct(results["alumina"]["china_share_2024"])} of alumina but '
                        f'{pct(p["2024"]["china_share"])} of primary gallium in 2024. About {pct(results["modelled_recovery_2024"]["recovered_share"])} of the gallium '
                        f'in the bauxite mined that year was recovered (modelled at the USGS average grade)'),
            "holder": "China",
            "share": (f'{pct(p["2024"]["china_share"])} of low-purity primary output (2024); {pct(e["2024"]["china_share"])} of EU and '
                      f'{pct(u["2024"]["china_share"])} of US gallium imports by weight (2024)'),
            "control": "Licence required since 1 Aug 2023; US refusal in principle suspended to 27 Jan 2027",
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote gallium_chain.json and gallium-chain.html: China %s of primary gallium (2024); %s of EU and %s of US gallium imports by weight"
          % (pct(p["2024"]["china_share"]), pct(e["2024"]["china_share"]), pct(u["2024"]["china_share"])))


if __name__ == "__main__":
    build()
