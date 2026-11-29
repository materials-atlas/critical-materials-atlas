"""Build the static titanium study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 Nov 2026), article.html.in,
out/titanium_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py) and
out/titanium_trade.json (trade by value, written earlier by extract_baci.py). No network access. Run from the
repository root:
    python titanium-chain/record_titanium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "titanium_exposure.json"
TRADE = HERE / "out" / "titanium_trade.json"
OUT = HERE / "out" / "titanium_chain.json"
ARTICLE = HERE / "titanium-chain.html"

TITLE = "China makes two-thirds of titanium sponge but ships little of it, and supplies half the traded pigment"
DECK = ("Most titanium minerals become white pigment, not metal. China produced 67% of the sponge in 2024 on USGS estimates "
        "but 8% of unwrought titanium exports by weight; Japan, Kazakhstan and Saudi Arabia shipped 71%. "
        "China also shipped 49% of traded titanium dioxide pigment, a market the previous version of this page called diversified.")
PRODUCTS = ("concentrates", "pigment", "unwrought", "wrought")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def kt(x):
    return f"{x / 1000:,.0f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def check_total(rows, world, name, tol):
    if abs(sum(rows.values()) / world - 1) > tol:
        raise SystemExit(f"{name}: the country rows do not add to the published world total")


def concentrates(rec, name):
    """Ilmenite and rutile by country, TiO2 content, added; shares of the published combined world total."""
    check_total(rec["ilmenite"], rec["ilmenite_world"], name + " ilmenite", 0.01)
    check_total(rec["rutile"], rec["rutile_world"], name + " rutile", 0.01)
    both = {}
    for part in ("ilmenite", "rutile"):
        for c, v in rec[part].items():
            both[c] = both.get(c, 0) + v
    check_total(both, rec["world"], name, 0.01)
    ranked = sorted((c for c in both if c != "Other countries"), key=both.get, reverse=True)
    return {"rows": both, "ranked": ranked, "share": {c: v / rec["world"] for c, v in both.items()},
            "china_ilmenite_share": rec["ilmenite"]["China"] / rec["ilmenite_world"]}


def evaluate(inputs):
    co = inputs["concentrates_output"]
    c24, c25, c24f = (concentrates(co[k], k) for k in ("2024", "2025e", "2024_first_estimate"))
    s = c24["share"]
    conc = {"2024": c24, "2025e": c25, "first_estimate_2024": c24f, "top_three_2024": sum(s[c] for c in c24["ranked"][:3]),
            "china_2022_content_ilmenite": co["2022"]["china_ilmenite"] / co["2022"]["ilmenite_world"],
            "china_2022_content": co["2022"]["china_ilmenite"] / co["2022"]["world"],
            "china_2019": co["2019e"]["china_ilmenite"] / co["2019e"]["world"]}
    g = inputs["gross_2022"]
    conc["china_2022_gross_ilmenite"] = g["china_ilmenite"] / g["ilmenite_world"]
    check_total(g["slag"], g["slag_world"], "slag 2022", 0.01)

    so = inputs["sponge_output"]
    sponge = {}
    for k in ("2025e", "2024", "2024_first_estimate", "2018", "2019e"):
        rec = so[k]
        # world totals are rounded to two significant figures; country rows are themselves rounded estimates
        check_total(rec["rows"], rec["world"], "sponge " + k, 0.015)
        sponge[k] = {c: v / rec["world"] for c, v in rec["rows"].items()}
    sp24 = sponge["2024"]

    cap = inputs["capacity"]
    for k in ("2025e", "2019e"):
        check_total(cap[k]["pigment"], cap[k]["pigment_world"], "pigment capacity " + k, 0.01)
    check_total(cap["2025e"]["sponge"], cap["2025e"]["sponge_world"], "sponge capacity 2025", 0.015)
    capacity = {"pigment_china_2025": cap["2025e"]["pigment"]["China"] / cap["2025e"]["pigment_world"],
                "pigment_china_2019": cap["2019e"]["pigment"]["China"] / cap["2019e"]["pigment_world"],
                "sponge_china_2025": cap["2025e"]["sponge"]["China"] / cap["2025e"]["sponge_world"],
                "sponge_utilisation_2025": so["2025e"]["world"] / cap["2025e"]["sponge_world"]}

    # Modelled: titanium in sponge expressed as TiO2, against the TiO2 content of mineral output in the same year
    aw = inputs["atomic_weights"]
    factor = (aw["titanium"] + 2 * aw["oxygen"]) / aw["titanium"]
    modelled = {"factor": factor, "assumptions": ("all sponge is made from mineral concentrates produced in the same year; no losses in "
                                                    "chlorination or reduction; no stock changes; US sponge output, which USGS withholds, left out")}
    for year, srec, crec in (("2024", "2024", "2024"), ("2025", "2025e", "2025e"), ("2019", "2019e", "2019e")):
        tio2 = so[srec]["world"] * factor
        modelled[year] = {"sponge_t": so[srec]["world"], "sponge_as_tio2_t": tio2, "minerals_tio2_t": co[crec]["world"] * 1000,
                          "share": tio2 / (co[crec]["world"] * 1000)}

    exposure = load(EXPOSURE)
    years = [str(y) for y in exposure["years"]]
    year, base = years[-1], years[0]
    trade = {}
    for key in PRODUCTS:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        world = now["world"]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            top = rec["top"][0]
            own = market == now["world_leader"] or (market == "European Union" and now["world_leader"] in EU_MEMBERS)
            markets[market] = {"tonnes": rec["tonnes"], "from_world_leader": None if own else rec["share_from_world_leader"],
                               "from_china": rec["share_from_china"], "largest_supplier": top["name"], "largest_supplier_share": top["share"],
                               "suppliers": [(t["name"], t["share"]) for t in rec["top"]], "named": rec["named"],
                               "base_year_named": then["markets"][market]["named"],
                               "base_year_largest": then["markets"][market]["top"][0]["name"]}
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "world_tonnes": world["tonnes"], "leader": now["world_leader"], "leader_share": world["top"][0]["share"],
                      "named": world["named"], "base_year_named": then["world"]["named"], "base_year_leader": then["world_leader"],
                      "base_year_tonnes": then["world"]["tonnes"], "flows_without_weight": world["flows_without_weight"],
                      "top_exporters": [(t["name"], t["share"]) for t in world["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "china_export_share": now["china_exports_t"] / world["tonnes"], "china_exports_t": now["china_exports_t"],
                      "china_import_share": now["china_imports_t"] / world["tonnes"],
                      "china_import_share_base_year": then["china_imports_t"] / then["world"]["tonnes"],
                      "markets": markets}
    eu23 = exposure["by_year"]["2023"]["wrought"]["markets"]["European Union"]["named"]["Russia"]

    ut, wt, pt, ct = trade["unwrought"], trade["wrought"], trade["pigment"], trade["concentrates"]
    three = sum(ut["named"][c] for c in ("Japan", "Kazakhstan", "Saudi Arabia"))
    pg = inputs["pigment"]
    derived = {"unwrought_japan_kazakhstan_saudi": three,
               "china_unwrought_exports_over_sponge_output": ut["china_exports_t"] / so["2024"]["rows"]["China"],
               "china_pigment_exports_over_output_2022": pg["china_exports_2022_t"] / pg["china_output_2022_t"],
               "eu_wrought_russia": {"2019": trade["wrought"]["markets"]["European Union"]["base_year_named"]["Russia"], "2023": eu23,
                                     year: wt["markets"]["European Union"]["named"]["Russia"]}}

    mill = inputs["metal"]["jrc_mill_2021"]
    stages = [
        ("Mineral concentrate output, TiO2 content, 2024", s["China"], "USGS"),
        ("Mineral concentrate imports, gross weight, 2024", ct["china_import_share"], "BACI"),
        ("Pigment capacity, 2025", capacity["pigment_china_2025"], "USGS"),
        ("Pigment and titanium oxide exports, by weight, 2024", pt["china_export_share"], "BACI"),
        ("Sponge output, 2024", sp24["China"], "USGS"),
        ("Unwrought titanium exports, by weight, 2024", ut["china_export_share"], "BACI"),
        ("Mill product output, 2021", mill["China"] / 100, "JRC"),
        ("Other titanium articles exports, by weight, 2024", wt["china_export_share"], "BACI"),
    ]

    others = [m for m in MARKETS if m != "China"]
    checks = [
        (c24["ranked"][:4] == ["China", "Mozambique", "South Africa", "Australia"], "the order of the four leading concentrate producers has changed"),
        (round(100 * s["China"]) == 31 and round(100 * s["Mozambique"]) == 20 and round(100 * s["South Africa"]) == 14,
         "the 2024 concentrate shares no longer read 31%, 20% and 14%"),
        (round(100 * c24["china_ilmenite_share"]) == 33 and round(100 * conc["top_three_2024"]) == 66, "the ilmenite third or the three-country total has changed"),
        (round(100 * c24f["share"]["China"]) == 35 and co["2024_first_estimate"]["ilmenite"]["China"] > co["2024"]["ilmenite"]["China"],
         "the revision sentence for China's 2024 concentrate output no longer matches the two editions"),
        (conc["china_2022_gross_ilmenite"] > conc["china_2022_content_ilmenite"], "China's 2022 gross-weight share is no longer above its content share"),
        (0.06 < modelled["2024"]["share"] < 0.07, "the modelled 2024 metal share is no longer about 6.5%"),
        (0.04 < modelled["2019"]["share"] < 0.05 and modelled["2019"]["share"] < modelled["2024"]["share"],
         "the modelled metal share no longer rises from under 5% in 2019"),
        (round(100 * sp24["China"]) == 67 and round(100 * sponge["2025e"]["China"]) == 70, "China's sponge shares no longer read 67% and 70%"),
        (sorted(sp24, key=sp24.get, reverse=True)[:5] == ["China", "Japan", "Russia", "Kazakhstan", "Saudi Arabia"], "the sponge producer order has changed"),
        (round(100 * sponge["2018"]["China"]) == 39 and round(100 * sponge["2024_first_estimate"]["China"]) == 69,
         "the sponge history or revision sentence no longer matches"),
        (round(100 * capacity["pigment_china_2025"]) == 61 and round(100 * capacity["pigment_china_2019"]) == 42, "the pigment capacity shares have changed"),
        (ct["leader"] == "Mozambique" and round(100 * ct["leader_share"]) == 20 and round(100 * ct["china_import_share"]) == 48
         and round(100 * ct["china_import_share_base_year"]) == 34, "the concentrate trade sentences no longer match the data"),
        (ct["markets"]["China"]["largest_supplier"] == "Mozambique" and ct["markets"]["South Korea"]["largest_supplier"] == "Norway"
         and ct["markets"]["United States"]["largest_supplier"] == "Madagascar" and ct["markets"]["European Union"]["largest_supplier"] == "South Africa"
         and ct["markets"]["Japan"]["largest_supplier"] == "Canada", "a market's largest concentrate supplier has changed"),
        (pt["leader"] == "China" and round(100 * pt["leader_share"]) == 49 and round(100 * pt["base_year_named"]["China"]) == 28,
         "China's pigment export shares no longer read 49% and 28%"),
        (pt["markets"]["United States"]["largest_supplier"] == "Canada" and all(pt["markets"][m]["largest_supplier"] == "China" for m in others if m != "United States"),
         "China is no longer the largest pigment supplier of every market except the United States"),
        (ut["leader"] == "Japan" and round(100 * ut["leader_share"]) == 37 and round(100 * three) == 71 and round(100 * ut["china_export_share"]) == 8,
         "the unwrought titanium trade sentences in the deck no longer match the data"),
        (ut["markets"]["United States"]["largest_supplier"] == "Japan" and ut["markets"]["European Union"]["largest_supplier"] == "Kazakhstan"
         and ut["markets"]["Japan"]["largest_supplier"] == "Saudi Arabia" and ut["markets"]["South Korea"]["largest_supplier"] == "Kazakhstan",
         "a market's largest supplier of unwrought titanium has changed"),
        (sum(1 for m in MARKETS if pt["markets"][m]["largest_supplier"] == "China") == 4
         and not any(ut["markets"][m]["largest_supplier"] == "China" for m in MARKETS),
         "the count of markets buying pigment or unwrought titanium mainly from China has changed"),
        (wt["markets"]["India"]["named"]["China"] > 0.5 and wt["markets"]["South Korea"]["named"]["China"] > 0.5
         and pt["markets"]["India"]["named"]["China"] > 0.5 and pt["markets"]["South Korea"]["named"]["China"] > 0.5,
         "India or South Korea no longer buys most of its pigment and over half of its other titanium articles from China"),
        (derived["china_unwrought_exports_over_sponge_output"] < 0.05, "China's unwrought exports are no longer under 5% of its sponge output"),
        (ut["named"]["Russia"] < ut["base_year_named"]["Russia"] / 2, "Russia's share of unwrought exports no longer fell by more than half since the base year"),
        (wt["leader"] == "China" and [n for n, _ in wt["top_exporters"][:3]] == ["China", "United States", "Russia"],
         "the three leading exporters of other titanium articles have changed"),
        (wt["markets"]["European Union"]["largest_supplier"] == "Russia" and wt["markets"]["United States"]["largest_supplier"] == "Russia"
         and wt["markets"]["India"]["largest_supplier"] == "China" and wt["markets"]["South Korea"]["largest_supplier"] == "China"
         and wt["markets"]["Japan"]["largest_supplier"] == "United States" and wt["markets"]["China"]["largest_supplier"] == "Russia",
         "a market's largest supplier of other titanium articles has changed"),
        (mill["China"] == 66 and abs(sum(v for k, v in mill.items() if k != "note") - 100) < 1.5, "the JRC mill product shares were changed"),
        (inputs["use_split"]["pp1802t_shares"] == {"pigment": 0.93, "metal": 0.025} and inputs["use_split"]["jrc_shares"] == {"pigment": 0.95, "metal": 0.05},
         "the quoted use splits were changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("titanium page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "concentrates": conc, "sponge_share": sponge, "capacity": capacity,
            "modelled_metal_share": modelled, "trade_by_weight": trade, "derived": derived,
            "china_by_stage": [{"stage": st, "share": v, "source": src} for st, v, src in stages]}


def link(sources, key, label=None):
    src = sources[key]
    return f'<a href="{escape(src["url"], quote=True)}">{escape(label or src["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages):
    """China's share at each stage, one bar per stage, label above the bar."""
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for st in stages:
        colour = AMBER if st["source"] == "JRC" else TEAL
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(st["stage"])} ({escape(st["source"])})</text>')
        y += 16
        w = st["share"] * plot
        body.append(bar(left, y, w, h, colour, f'China, {st["stage"].lower()}: {st["share"]:.0%} ({st["source"]})'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{st["share"]:.0%}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China\'s share at each stage of the titanium chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_markets(trade):
    """Share of each market's imports, by weight, from the leading world exporter of four products."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key in PRODUCTS:
        t = trade[key]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(t["label"])}: share bought from {escape(t["leader"])}</text>')
        y += head
        for market in MARKETS:
            v = t["markets"][market]["from_world_leader"]
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if v is None:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, TEAL, f'{market}: {v:.0%} of imports of {t["label"].lower()} from {t["leader"]}'))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports from the leading world exporter, by market, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    co, so, cap = inputs["concentrates_output"], inputs["sponge_output"], inputs["capacity"]
    conc, sp, trade, der, mod = r["concentrates"], r["sponge_share"], r["trade_by_weight"], r["derived"], r["modelled_metal_share"]
    use, met, us, pg, g = inputs["use_split"], inputs["metal"], inputs["united_states"], inputs["pigment"], inputs["gross_2022"]

    def q(text):
        return escape(text, quote=False)

    c24, c25 = conc["2024"], conc["2025e"]
    order = c24["ranked"] + ["Other countries"]
    conc_rows = [row(c, [f'{c24["rows"][c]:,}', f'{c25["rows"].get(c, 0):,}', pct(c24["share"][c])]) for c in order]
    conc_rows.append(row("World (rounded)", [f'{co["2024"]["world"]:,}', f'{co["2025e"]["world"]:,}', "100%"]))

    s24, s25 = so["2024"]["rows"], so["2025e"]["rows"]
    sorder = sorted(s24, key=s24.get, reverse=True)
    sponge_rows = [row(c, [f'{s24[c]:,}', f'{s25[c]:,}', pct(sp["2024"][c]), f'{cap["2025e"]["sponge"][c]:,}']) for c in sorder]
    sponge_rows.insert(0, row("United States", ["withheld", "0", "not in total", "0"]))
    sponge_rows.append(row("World (rounded, excluding the United States)",
                           [f'{so["2024"]["world"]:,}', f'{so["2025e"]["world"]:,}', "100%", f'{cap["2025e"]["sponge_world"]:,}']))

    def cell(t, market):
        m = t["markets"][market]
        text = "own exporter" if m["from_world_leader"] is None else pct(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(trade[k]["label"], [f'{trade[k]["world_tonnes"] / 1000:,.0f}', f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [cell(trade[k], m) for m in MARKETS]) for k in PRODUCTS]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ct, pt, ut, wt = (trade[k] for k in PRODUCTS)

    def mk(t, market, country):
        return pct(t["markets"][market]["named"][country])

    mill = met["jrc_mill_2021"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": r["trade_year"], "base_year": r["base_year"],
        "chart_stages": chart_stages(r["china_by_stage"]), "chart_markets": chart_markets(trade),
        "conc_rows": "\n".join(conc_rows), "sponge_rows": "\n".join(sponge_rows), "exposure_rows": "\n".join(exposure_rows),
        # use split
        "u_pp_pig": q(use["pp1802t_pigment"]), "u_pp_met": q(use["pp1802t_metal"]), "u_pp_chem": q(use["pp1802t_chemical"]),
        "u_jrc": q(use["jrc_split"]), "u_mcs24": q(use["mcs2024_us"]), "u_mcs26": q(use["mcs2026_us"]), "u_mcs20": q(use["mcs2020_us"]),
        "u_ilm": q(use["mcs_ilmenite"]), "u_tied": q(use["mcs_tied"]),
        "mod_factor": f'{mod["factor"]:.3f}', "mod_24_sp": kt(mod["2024"]["sponge_t"]), "mod_24_tio2": kt(mod["2024"]["sponge_as_tio2_t"]),
        "mod_24_min": f'{mod["2024"]["minerals_tio2_t"] / 1e6:.2f}', "mod_24": pct(mod["2024"]["share"], 1), "mod_25": pct(mod["2025"]["share"], 1),
        "mod_19": pct(mod["2019"]["share"], 1), "mod_19_sp": kt(mod["2019"]["sponge_t"]),
        # concentrates
        "c_cn": pct(c24["share"]["China"]), "c_mz": pct(c24["share"]["Mozambique"]), "c_za": pct(c24["share"]["South Africa"]),
        "c_au": pct(c24["share"]["Australia"]), "c_top3": pct(conc["top_three_2024"]), "c_cn_ilm": pct(c24["china_ilmenite_share"]),
        "c_world": f'{co["2024"]["world"] / 1000:.2f}', "c_world25": f'{co["2025e"]["world"] / 1000:.2f}', "c_cn25": pct(c25["share"]["China"]),
        "c_au25": pct(c25["share"]["Australia"]), "c_ilm_third": q(inputs["china_mcs_text"]["ilmenite_third"]),
        "c_first_cn": f'{co["2024_first_estimate"]["ilmenite"]["China"]:,}', "c_now_cn": f'{co["2024"]["ilmenite"]["China"]:,}',
        "c_first_world": f'{co["2024_first_estimate"]["world"]:,}', "c_first_share": pct(conc["first_estimate_2024"]["share"]["China"]),
        "c_22_gross": pct(conc["china_2022_gross_ilmenite"]), "c_22_content": pct(conc["china_2022_content_ilmenite"]),
        "c_22_ilm_gross": f'{g["ilmenite_world"] / 1e6:.1f}', "c_19": pct(conc["china_2019"]),
        "slag_ca": f'{g["slag"]["Canada"] / 1e6:.1f}', "slag_za": f'{g["slag"]["South Africa"] / 1e6:.1f}', "slag_world": f'{g["slag_world"] / 1e6:.1f}',
        "slag_nq": q(g["slag_not_quantified"]), "slag_code": q(g["south_africa_slag_code"]),
        "ct_world": f'{ct["world_tonnes"] / 1e6:.1f}', "ct_mz": pct(ct["leader_share"]), "ct_za": pct(ct["named"]["South Africa"]),
        "ct_au": pct(ct["named"]["Australia"]), "ct_no": pct(ct["named"]["Norway"]), "ct_cn_imp": pct(ct["china_import_share"]),
        "ct_cn_imp_base": pct(ct["china_import_share_base_year"]), "ct_cn_mz": mk(ct, "China", "Mozambique"),
        "ct_us_mg": mk(ct, "United States", "Madagascar"), "ct_eu_za": mk(ct, "European Union", "South Africa"), "ct_jp_ca": mk(ct, "Japan", "Canada"),
        "ct_kr_no": mk(ct, "South Korea", "Norway"), "ct_in_mz": mk(ct, "India", "Mozambique"), "ct_cn_x": pct(ct["china_export_share"], 1),
        "cn_imp_2025": q(inputs["china_mcs_text"]["imports_2025"]),
        # pigment
        "pg_cap_cn": pct(r["capacity"]["pigment_china_2025"]), "pg_cap_cn19": pct(r["capacity"]["pigment_china_2019"]),
        "pg_cap_cn_t": f'{cap["2025e"]["pigment"]["China"] / 1e6:.1f}', "pg_cap_world": f'{cap["2025e"]["pigment_world"] / 1e6:.1f}',
        "pg_cap_us": f'{cap["2025e"]["pigment"]["United States"] / 1e6:.2f}',
        "pt_cn": pct(pt["leader_share"]), "pt_cn_base": pct(pt["base_year_named"]["China"]), "pt_world": f'{pt["world_tonnes"] / 1e6:.1f}',
        "pt_us": pct(pt["named"]["United States"]), "pt_de": pct(pt["named"]["Germany"]), "pt_cn_imp": pct(pt["china_import_share"]),
        "pt_kr": mk(pt, "South Korea", "China"), "pt_in": mk(pt, "India", "China"), "pt_eu": mk(pt, "European Union", "China"),
        "pt_jp": mk(pt, "Japan", "China"), "pt_us_ca": mk(pt, "United States", "Canada"), "pt_us_cn": mk(pt, "United States", "China"),
        "pt_eu_base": pct(pt["markets"]["European Union"]["base_year_named"]["China"]),
        "pg_smm": q(pg["myb2022_china_output"]), "pg_smm_x": q(pg["myb2022_china_exports"]), "pg_ratio": pct(der["china_pigment_exports_over_output_2022"]),
        "pg_sub": q(pg["mcs_substitutes"]),
        # sponge
        "sp_cn": pct(sp["2024"]["China"]), "sp_cn25": pct(sp["2025e"]["China"]), "sp_jp": pct(sp["2024"]["Japan"]), "sp_ru": pct(sp["2024"]["Russia"]),
        "sp_kz": pct(sp["2024"]["Kazakhstan"]), "sp_sa": pct(sp["2024"]["Saudi Arabia"]), "sp_world": kt(so["2024"]["world"]),
        "sp_world25": kt(so["2025e"]["world"]), "sp_first_cn": kt(so["2024_first_estimate"]["rows"]["China"]),
        "sp_first_world": kt(so["2024_first_estimate"]["world"]), "sp_first_share": pct(sp["2024_first_estimate"]["China"]),
        "sp_now_cn": kt(so["2024"]["rows"]["China"]),
        "sp_rev_pct": pct(so["2024"]["rows"]["China"] / so["2024_first_estimate"]["rows"]["China"] - 1), "sp_rev": q(so["revision_quote"]), "sp_18": pct(sp["2018"]["China"]),
        "sp_19": pct(sp["2019e"]["China"]), "sp_jrc": q(so["jrc_china_share"]), "sp_quality": q(so["jrc_quality"]),
        "sp_cap_cn": pct(r["capacity"]["sponge_china_2025"]), "sp_util": pct(r["capacity"]["sponge_utilisation_2025"]),
        "kroll": q(met["myb2022_kroll"]), "energy": q(met["jrc_energy"]), "jrc_eu": q(met["jrc_eu"]), "ingot_q": q(met["myb2022_ingot"]),
        # unwrought
        "ut_world": kt(ut["world_tonnes"]), "ut_jp": pct(ut["leader_share"]), "ut_kz": pct(ut["named"]["Kazakhstan"]), "ut_sa": pct(ut["named"]["Saudi Arabia"]),
        "ut_three": pct(der["unwrought_japan_kazakhstan_saudi"]), "ut_cn": pct(ut["china_export_share"]), "ut_us": pct(ut["named"]["United States"]),
        "ut_ru": pct(ut["named"]["Russia"]), "ut_ru_base": pct(ut["base_year_named"]["Russia"]), "ut_kz_base": pct(ut["base_year_named"]["Kazakhstan"]),
        "ut_cn_t": f'{ut["china_exports_t"]:,}', "ut_cn_ratio": pct(der["china_unwrought_exports_over_sponge_output"], 1),
        "ut_us_jp": mk(ut, "United States", "Japan"), "ut_us_sa": mk(ut, "United States", "Saudi Arabia"), "ut_eu_kz": mk(ut, "European Union", "Kazakhstan"),
        "ut_eu_jp": mk(ut, "European Union", "Japan"), "ut_eu_ru": mk(ut, "European Union", "Russia"),
        "ut_eu_ru_base": pct(ut["markets"]["European Union"]["base_year_named"]["Russia"]),
        "ut_jp_sa": mk(ut, "Japan", "Saudi Arabia"), "ut_jp_t": f'{ut["markets"]["Japan"]["tonnes"]:,}', "ut_kr_kz": mk(ut, "South Korea", "Kazakhstan"),
        "ut_in_nl": mk(ut, "India", "Netherlands"), "ut_cn_imp_t": f'{ut["markets"]["China"]["tonnes"]:,}', "ut_us_imp": pct(dict(ut["top_importers"])["United States"]),
        "saudi": q(met["myb2022_saudi"]), "us_ingot": q(us["ingot_capacity_2022"]),
        # wrought
        "wt_world": kt(wt["world_tonnes"]), "wt_cn": pct(wt["leader_share"]), "wt_us": pct(wt["named"]["United States"]), "wt_ru": pct(wt["named"]["Russia"]),
        "wt_eu_ru": mk(wt, "European Union", "Russia"), "wt_eu_us": mk(wt, "European Union", "United States"), "wt_eu_cn": mk(wt, "European Union", "China"),
        "wt_eu_ru_19": pct(der["eu_wrought_russia"]["2019"]), "wt_eu_ru_23": pct(der["eu_wrought_russia"]["2023"]),
        "wt_us_ru": mk(wt, "United States", "Russia"), "wt_us_cn": mk(wt, "United States", "China"), "wt_in_cn": mk(wt, "India", "China"),
        "wt_kr_cn": mk(wt, "South Korea", "China"), "wt_jp_us": mk(wt, "Japan", "United States"), "wt_cn_ru": mk(wt, "China", "Russia"),
        "wt_nowt": pct(wt["flows_without_weight"]), "ut_nowt": pct(ut["flows_without_weight"]),
        "mill_cn": f'{mill["China"]}%', "mill_us": f'{mill["United States"]}%', "mill_ru": f'{mill["Russia"]}%', "mill_jp": f'{mill["Japan"]}%',
        "mill_eu": f'{mill["EU"]}%', "aero_sup": q(met["jrc_aero_suppliers"]), "vsmpo_jrc": q(met["jrc_vsmpo"]), "vsmpo_myb": q(met["myb2022_vsmpo"]),
        "ru_unwrought": q(met["myb2022_russia_unwrought"]), "aero_use": q(met["myb2022_aero"]), "ti_sub": q(met["mcs_substitutes"]),
        # United States
        "us_nosp": q(us["no_sponge"]), "us_use": q(us["metal_use"]), "us_sp": q(us["sponge_sources_2021_24"]), "us_sp25": q(us["sponge_2025"]),
        "us_sp_t": f'{us["sponge_imports_2025_t"]:,}', "us_pig": q(us["pigment_net_exporter"]), "us_conc": q(us["concentrate_sources_2021_24"]),
        "us_wr22": q(us["wrought_2022"]), "us_sp22": q(us["sponge_2022"]),
        "hs_2614": q(inputs["hs"]["261400"]), "hs_8108": q(inputs["hs"]["810820"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026_min": "USGS, titanium mineral concentrates, 2026 edition", "mcs2026_ti": "USGS, titanium and titanium dioxide, 2026 edition",
              "mcs2025_min": "USGS, titanium mineral concentrates, 2025 edition", "mcs2025_ti": "USGS, titanium and titanium dioxide, 2025 edition",
              "mcs2024_min": "USGS, titanium mineral concentrates, 2024 edition", "mcs2024_ti": "USGS, titanium and titanium dioxide, 2024 edition",
              "mcs2020_min": "USGS, titanium mineral concentrates, 2020 edition", "mcs2020_ti": "USGS, titanium and titanium dioxide, 2020 edition",
              "myb2022": "USGS Minerals Yearbook 2022, titanium", "pp1802t": "USGS Professional Paper 1802-T",
              "jrc": "European Commission JRC, Titanium metal in the EU (2025)", "ciaaw": "IUPAC atomic weights",
              "wco_ch26": "WCO, HS 2022, Chapter 26", "wco_ch28": "WCO, HS 2022, Chapter 28", "wco_ch32": "WCO, HS 2022, Chapter 32",
              "wco_ch81": "WCO, HS 2022, Chapter 81", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    t, sp = results["trade_by_weight"], results["sponge_share"]
    data = {
        "title": "Titanium", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Titanium sponge and mill products", "stage": "Sponge + mill", "mechanism": "capability",
            "physics": ("Kroll process: concentrates are chlorinated to titanium tetrachloride and reduced with magnesium to sponge, "
                        "which is melted with scrap into ingot and worked into mill products. Aerospace parts need sponge and mill "
                        "products from approved sources (see the aerospace chain)"),
            "holder": "China (sponge output); Japan, Kazakhstan and Saudi Arabia (unwrought titanium exports)",
            "share": (f'{pct(sp["2024"]["China"])} of sponge output (2024, USGS estimate, US withheld); Japan {pct(t["unwrought"]["leader_share"])} '
                      f'and China {pct(t["unwrought"]["china_export_share"])} of unwrought titanium exports by weight ({results["trade_year"]}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../aerospace-chain/aerospace-chain", "label": "Aerospace chain"},
                    {"href": "../defence-chain/defence-chain", "label": "Defence chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote titanium_chain.json and titanium-chain.html: China %s of sponge output (2024), %s of unwrought exports; Japan %s"
          % (pct(sp["2024"]["China"]), pct(t["unwrought"]["china_export_share"]), pct(t["unwrought"]["leader_share"])))


if __name__ == "__main__":
    build()
