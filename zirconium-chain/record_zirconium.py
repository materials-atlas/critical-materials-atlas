"""Build the static zirconium study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 and 30 Nov 2026), article.html.in,
out/zirconium_exposure.json (trade by weight and by value and each market's suppliers, written by extract_exposure.py)
and out/zirconium_trade.json (trade by value, written earlier by extract_baci.py). No network access. Run from the
repository root:
    python zirconium-chain/record_zirconium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "zirconium_exposure.json"
TRADE = HERE / "out" / "zirconium_trade.json"
OUT = HERE / "out" / "zirconium_chain.json"
ARTICLE = HERE / "zirconium-chain.html"

TITLE = "Zircon comes mainly from Australia and South Africa; zirconium metal articles come mainly from France and the United States"
DECK = ("On USGS estimates Australia and South Africa produced 53% of zirconium mineral concentrates in 2024, by gross weight, and China "
        "took 68% of the concentrate traded by weight. The metal is a different stage, and no agency publishes its output by country. "
        "By value, France and the United States shipped 80% of other zirconium articles in 2024, and China shipped 42% of unwrought zirconium.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
# rows of the market table and chart: (product key, basis)
VIEWS = (("concentrates", "value"), ("concentrates", "weight"), ("oxide", "weight"), ("unwrought", "value"), ("articles", "value"))
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def check_total(rows, world, name, tol):
    if abs(sum(rows.values()) / world - 1) > tol:
        raise SystemExit(f"{name}: the country rows do not add to the published world total")


def output_shares(rec, name, tol):
    """Country rows over the published (rounded) world total. USGS rounds the US row to the nearest 100,000 t and the
    world total to two figures, so rows can differ from the total by a few per cent."""
    check_total(rec["rows"], rec["world"], name, tol)
    ranked = sorted((c for c in rec["rows"] if c != "Other countries"), key=rec["rows"].get, reverse=True)
    return {"share": {c: v / rec["world"] for c, v in rec["rows"].items()}, "ranked": ranked, "rows_sum": sum(rec["rows"].values())}


def evaluate(inputs):
    co = inputs["concentrates_output"]
    out24 = output_shares(co["2024"], "concentrates 2024", 0.01)
    out25 = output_shares(co["2025e"], "concentrates 2025", 0.04)
    out24f = output_shares(co["2024_first_estimate"], "concentrates 2024 first estimate", 0.01)
    out19 = output_shares(co["2019e"], "concentrates 2019", 0.04)
    s24 = out24["share"]
    conc = {"2024": out24, "2025e": out25, "first_estimate_2024": out24f, "2019e": out19,
            "au_za_2024": s24["Australia"] + s24["South Africa"],
            "world_change_2025": co["2025e"]["world"] / co["2024"]["world"] - 1,
            "rows_change_2025": out25["rows_sum"] / out24["rows_sum"] - 1}
    ec = inputs["ec_2016_2020"]
    check_total(ec["zirconium_extraction_global"], 100, "EC zirconium supply", 0.01)
    check_total(ec["hafnium_processing_global"], 100, "EC hafnium supply", 0.01)
    check_total(ec["zirconium_eu_uses"], 100, "EC zirconium uses", 0.01)
    check_total(ec["hafnium_eu_uses"], 100, "EC hafnium uses", 0.01)

    exposure = load(EXPOSURE)
    years = [str(y) for y in exposure["years"]]
    year, base = years[-1], years[0]
    trade = {}
    for key in exposure["products"]:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        rec = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
               "flows_without_weight": now["world"]["flows_without_weight"], "low_price_tonnes_share": now["world"]["low_price_tonnes_share"],
               "low_price_value_share": now["world"]["low_price_value_share"], "unit_value": now["unit_value_usd_per_t"],
               "china_exports": now["china_exports"], "china_imports": now["china_imports"]}
        for basis in ("weight", "value"):
            world = now["world"][basis]
            leader = world["top"][0]["name"]
            markets = {}
            for market in MARKETS:
                m = now["markets"][market][basis]
                top = m["top"][0]
                own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
                markets[market] = {"total": m["total"], "from_world_leader": None if own else m["share_from_world_leader"],
                                   "from_china": m["share_from_china"], "largest_supplier": top["name"], "largest_supplier_share": top["share"],
                                   "suppliers": [(t["name"], t["share"]) for t in m["top"]], "named": m["named"],
                                   "base_year_named": then["markets"][market][basis]["named"]}
            rec[basis] = {"total": world["total"], "leader": leader, "leader_share": world["top"][0]["share"], "named": world["named"],
                          "top_exporters": [(t["name"], t["share"]) for t in world["top"]],
                          "top_importers": [(t["name"], t["share"]) for t in now["importers"][basis]["top"]],
                          "importers_named": now["importers"][basis]["named"],
                          "base_year_named": then["world"][basis]["named"], "base_year_leader": then["world"][basis]["top"][0]["name"],
                          "base_year_importers_named": then["importers"][basis]["named"], "markets": markets}
        trade[key] = rec
    flows = exposure["largest_flows"][year]

    ct, ot, ut, at = (trade[k] for k in ("concentrates", "oxide", "unwrought", "articles"))
    cw = ct["weight"]
    za_t = cw["named"]["South Africa"] * cw["total"]
    au_t = cw["named"]["Australia"] * cw["total"]
    china21 = exposure["by_year"]["2021"]["concentrates"]["markets"]["China"]["weight"]
    china_ru = next(f for f in flows["unwrought"] if f["exporter"] == "China" and f["importer"] == "Russia")
    mz_cn = next(f for f in flows["unwrought"] if f["exporter"] == "Mozambique" and f["importer"] == "China")
    za_cn = next(f for f in flows["articles"] if f["exporter"] == "South Africa" and f["importer"] == "China")
    pr = inputs["prices"]
    cen = inputs["census"]
    i21, i91, x91, x21 = (cen["imports"]["8109210000"], cen["imports"]["8109910000"], cen["exports"]["8109910000"], cen["exports"]["8109210000"])
    derived = {
        "za_exports_t": za_t, "au_exports_t": au_t,
        "za_exports_over_output": za_t / (co["2024"]["rows"]["South Africa"] * 1000),
        "au_exports_over_output": au_t / (co["2024"]["rows"]["Australia"] * 1000),
        "trade_over_world_output": cw["total"] / (co["2024"]["world"] * 1000),
        "china_2021_baci_t": china21["total"], "china_2021_baci_australia": china21["named"]["Australia"],
        "china_2021_baci_south_africa": china21["named"]["South Africa"],
        "fr_us_articles": at["value"]["named"]["France"] + at["value"]["named"]["United States"],
        "fr_us_articles_base": at["value"]["base_year_named"]["France"] + at["value"]["base_year_named"]["United States"],
        "china_russia_unwrought": china_ru, "mozambique_china_unwrought": mz_cn, "south_africa_china_articles": za_cn,
        "hafnium_over_sponge_2025": pr["hafnium_usd_kg"]["2025"] / pr["sponge_china_usd_kg"]["2025"],
        "sponge_over_zircon_2025": pr["sponge_china_usd_kg"]["2025"] * 1000 / pr["zircon_cif_china_usd_t"]["2025"],
        "us_hf_free_unwrought_china": {y: v["China_kg"] / v["total_kg"] for y, v in i21.items()},
        "us_hf_free_articles_france": {y: v["France_kg"] / v["total_kg"] for y, v in i91.items()},
        "us_hf_free_articles_exports_korea_2025": x91["2025"]["South Korea_kg"] / x91["2025"]["total_kg"],
        "us_hf_free_articles_exports_canada_2025": x91["2025"]["Canada_kg"] / x91["2025"]["total_kg"],
        "us_hf_free_unwrought_exports_france_2025": x21["2025"]["France_kg"] / x21["2025"]["total_kg"],
        "us_hf_free_unwrought_china_growth": i21["2025"]["China_kg"] / i21["2022"]["China_kg"],
    }

    stages = [
        ("Concentrate output, gross weight, 2024", "Australia", s24["Australia"], "USGS"),
        ("Concentrate exports, by value, " + year, ct["value"]["leader"], ct["value"]["leader_share"], "BACI"),
        ("Concentrate imports, by weight, " + year, "China", cw["importers_named"]["China"], "BACI"),
        ("Zirconium dioxide and germanium oxide exports, by weight, " + year, ot["weight"]["leader"], ot["weight"]["leader_share"], "BACI"),
        ("Unwrought zirconium exports, by value, " + year, ut["value"]["leader"], ut["value"]["leader_share"], "BACI"),
        ("Other zirconium articles exports, by value, " + year, at["value"]["leader"], at["value"]["leader_share"], "BACI"),
        ("Hafnium output, 2016 to 2020", "France", ec["hafnium_processing_global"]["France"] / 100, "European Commission"),
    ]

    others = [m for m in MARKETS if m != "China"]
    checks = [
        (out24["ranked"][:3] == ["Australia", "South Africa", "Mozambique"], "the order of the three leading concentrate producers in 2024 has changed"),
        (round(100 * s24["Australia"]) == 31 and round(100 * s24["South Africa"]) == 22 and round(100 * conc["au_za_2024"]) == 53,
         "the 2024 output shares no longer read 31%, 22% and 53%"),
        (round(100 * out24f["share"]["Australia"]) == 33 and co["2024_first_estimate"]["world"] > co["2024"]["world"],
         "the revision sentence for 2024 no longer matches the two editions"),
        (round(100 * out19["share"]["Australia"]) == 39 and round(100 * out19["share"]["South Africa"]) == 26, "the 2019 output shares have changed"),
        (round(100 * conc["world_change_2025"]) == -8 and round(100 * conc["rows_change_2025"]) == -4,
         "the comparison of the 12% decline with the table no longer reads 8% and 4%"),
        (ct["value"]["leader"] == "South Africa" and round(100 * ct["value"]["leader_share"]) == 36 and round(100 * ct["value"]["named"]["Australia"]) == 16
         and round(100 * cw["named"]["Australia"]) == 9 and cw["leader"] == "South Africa", "the concentrate export shares no longer read 36%, 16% and 9%"),
        (round(100 * cw["importers_named"]["China"]) == 68 and round(100 * cw["base_year_importers_named"]["China"]) == 54
         and round(100 * ct["value"]["importers_named"]["China"]) == 48, "China's concentrate import shares no longer read 68%, 54% and 48%"),
        (1.8 < derived["za_exports_over_output"] < 2.0 and 0.30 < derived["au_exports_over_output"] < 0.36,
         "South Africa's exports are no longer nearly twice, or Australia's about a third of, their estimated output"),
        (ct["unit_value"]["Australia"] > 1.5 * ct["unit_value"]["South Africa"] and ct["unit_value"]["Nigeria"] < 400 and ct["unit_value"]["Mozambique"] < 700,
         "the unit values of concentrate exports no longer rank as the page says"),
        (derived["china_2021_baci_australia"] < 0.10 and derived["china_2021_baci_t"] < 700000,
         "BACI's 2021 record of China's concentrate imports no longer contradicts the yearbook as the page says"),
        (all(ct["value"]["markets"][m]["largest_supplier"] == "South Africa" for m in ("United States", "European Union", "South Korea", "China"))
         and ct["value"]["markets"]["Japan"]["largest_supplier"] == "Australia" and ct["value"]["markets"]["India"]["largest_supplier"] == "Australia",
         "a market's largest concentrate supplier by value has changed"),
        (ot["weight"]["leader"] == "China" and round(100 * ot["weight"]["leader_share"]) == 59 and round(100 * ot["value"]["leader_share"]) == 40
         and all(ot["weight"]["markets"][m]["largest_supplier"] == "China" for m in others), "the zirconium dioxide sentences no longer match the data"),
        (ut["value"]["leader"] == "China" and round(100 * ut["value"]["leader_share"]) == 42 and round(100 * ut["value"]["named"]["United States"]) == 26
         and round(100 * ut["value"]["named"]["Germany"]) == 18 and round(100 * ut["value"]["base_year_named"]["United States"]) == 31
         and round(100 * ut["value"]["base_year_named"]["China"]) == 29, "the unwrought zirconium value shares no longer match the page"),
        (ut["weight"]["leader"] == "Mozambique" and round(100 * ut["weight"]["leader_share"]) == 46 and mz_cn["usd_per_t"] < 1000
         and round(100 * ut["low_price_tonnes_share"]) == 55 and ut["low_price_value_share"] < 0.02, "the unwrought weight caveat no longer matches the data"),
        (at["value"]["leader"] == "France" and round(100 * at["value"]["leader_share"]) == 44 and round(100 * at["value"]["named"]["United States"]) == 36
         and round(100 * derived["fr_us_articles"]) == 80 and round(100 * at["value"]["base_year_named"]["United States"]) == 38
         and round(100 * at["value"]["base_year_named"]["France"]) == 35, "the articles value shares no longer match the page"),
        (at["weight"]["leader"] == "South Africa" and round(100 * at["weight"]["leader_share"]) == 61 and za_cn["usd_per_t"] < 1500
         and round(100 * at["low_price_tonnes_share"]) == 63, "the articles weight caveat no longer matches the data"),
        (ut["value"]["markets"]["United States"]["largest_supplier"] == "China" and ut["value"]["markets"]["European Union"]["largest_supplier"] == "United States"
         and ut["value"]["markets"]["China"]["largest_supplier"] == "Germany", "a market's largest supplier of unwrought zirconium has changed"),
        (at["value"]["markets"]["United States"]["largest_supplier"] == "France" and at["value"]["markets"]["Japan"]["largest_supplier"] == "France"
         and at["value"]["markets"]["China"]["largest_supplier"] == "France" and at["value"]["markets"]["European Union"]["largest_supplier"] == "United States"
         and at["value"]["markets"]["South Korea"]["largest_supplier"] == "United States" and at["value"]["markets"]["India"]["largest_supplier"] == "China",
         "a market's largest supplier of other zirconium articles has changed"),
        (round(100 * ut["value"]["importers_named"]["Russia"]) == 20 and china_ru["kusd"] > 20000, "the Russia import sentence no longer matches the data"),
        (round(100 * derived["us_hf_free_unwrought_china"]["2025"]) == 94 and round(100 * derived["us_hf_free_unwrought_china"]["2022"]) == 48
         and round(100 * derived["us_hf_free_articles_france"]["2025"]) == 87, "the US hafnium-free import shares have changed"),
        (round(100 * derived["us_hf_free_articles_exports_korea_2025"]) == 31 and round(100 * derived["us_hf_free_articles_exports_canada_2025"]) == 30
         and round(100 * derived["us_hf_free_unwrought_exports_france_2025"]) == 61, "the US hafnium-free export shares have changed"),
        (ec["hafnium_processing_global"]["France"] == 49.3 and ec["hafnium_processing_global"]["United States"] == 43.7, "the EC hafnium shares were changed"),
        (ec["zirconium_eu_uses"]["Superalloys, Nuclear"] == 3 and ec["zirconium_eu_uses"]["Ceramics"] == 50, "the EC zirconium use shares were changed"),
        (round(derived["hafnium_over_sponge_2025"]) == 173, "the hafnium to sponge price ratio has changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("zirconium page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "concentrates": conc, "trade": trade, "derived": derived,
            "leader_by_stage": [{"stage": st, "country": c, "share": v, "source": src} for st, c, v, src in stages]}


def link(sources, key, label=None):
    src = sources[key]
    return f'<a href="{escape(src["url"], quote=True)}">{escape(label or src["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages):
    """The leading country's share at each stage, one bar per stage, label above the bar."""
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for st in stages:
        colour = AMBER if st["source"] == "European Commission" else TEAL
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(st["country"])}: {escape(st["stage"].lower())} ({escape(st["source"])})</text>')
        y += 16
        w = st["share"] * plot
        body.append(bar(left, y, w, h, colour, f'{st["country"]}, {st["stage"].lower()}: {st["share"]:.0%} ({st["source"]})'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{st["share"]:.0%}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="The leading country and its share at each stage of the zirconium chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def view_label(trade, key, basis):
    return f'{trade[key]["label"]}, by {basis}'


def chart_markets(trade):
    """Share of each market's imports that came from the leading world exporter, for four views."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key, basis in (("concentrates", "value"), ("oxide", "weight"), ("unwrought", "value"), ("articles", "value")):
        t = trade[key][basis]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(view_label(trade, key, basis))}: share from {escape(t["leader"])}</text>')
        y += head
        for market in MARKETS:
            v = t["markets"][market]["from_world_leader"]
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if v is None:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, TEAL, f'{market}: {v:.0%} of imports ({basis}) of {trade[key]["label"].lower()} from {t["leader"]}'))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports from the leading world exporter, by market, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src, co, ec, qt = inputs["sources"], inputs["concentrates_output"], inputs["ec_2016_2020"], inputs["quotes"]
    conc, trade, der = r["concentrates"], r["trade"], r["derived"]
    pr, us, cen = inputs["prices"], inputs["united_states"], inputs["census"]

    def q(key):
        return escape(qt[key]["text"], quote=False)

    o24, o25 = conc["2024"], conc["2025e"]
    order = o24["ranked"] + ["Other countries"]
    out_rows = [row(c, [f'{co["2024"]["rows"][c]:,}', f'{co["2025e"]["rows"].get(c, 0):,}', pct(o24["share"][c])]) for c in order]
    out_rows.append(row("World (rounded)", [f'{co["2024"]["world"]:,}', f'{co["2025e"]["world"]:,}', "100%"]))

    def cell(t, market, basis):
        m = t[basis]["markets"][market]
        text = "own exporter" if m["from_world_leader"] is None else pct(m["from_world_leader"])
        if m["largest_supplier"] != t[basis]["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    def size(t, basis):
        return f'USD {t["value"]["total"] / 1000:,.0f} million' if basis == "value" else f'{t["weight"]["total"] / 1000:,.1f} thousand t'

    exposure_rows = [row(view_label(trade, k, b), [size(trade[k], b), f'{trade[k][b]["leader"]} {pct(trade[k][b]["leader_share"])}']
                         + [cell(trade[k], m, b) for m in MARKETS]) for k, b in VIEWS]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ct, ot, ut, at = (trade[k] for k in ("concentrates", "oxide", "unwrought", "articles"))
    cw, cv = ct["weight"], ct["value"]

    def mk(t, basis, market, country):
        return pct(t[basis]["markets"][market]["named"][country])

    i21, i91 = cen["imports"]["8109210000"], cen["imports"]["8109910000"]
    x91, x21 = cen["exports"]["8109910000"], cen["exports"]["8109210000"]
    ru, mz, za = der["china_russia_unwrought"], der["mozambique_china_unwrought"], der["south_africa_china_articles"]
    zr_uses = ec["zirconium_eu_uses"]
    hf_uses = ec["hafnium_eu_uses"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": r["trade_year"], "base_year": r["base_year"],
        "chart_stages": chart_stages(r["leader_by_stage"]), "chart_markets": chart_markets(trade),
        "out_rows": "\n".join(out_rows), "exposure_rows": "\n".join(exposure_rows),
        # output
        "o_au": pct(o24["share"]["Australia"]), "o_za": pct(o24["share"]["South Africa"]), "o_mz": pct(o24["share"]["Mozambique"]),
        "o_cn": pct(o24["share"]["China"]), "o_auza": pct(conc["au_za_2024"]), "o_world": f'{co["2024"]["world"] / 1000:.1f}',
        "o_world25": f'{co["2025e"]["world"] / 1000:.1f}', "o_au25": pct(o25["share"]["Australia"]),
        "o_us": f'{co["2024"]["rows"]["United States"]:,}', "o_us_round": q("mcs26_us_rounded"),
        "o_first_au": f'{co["2024_first_estimate"]["rows"]["Australia"]:,}', "o_first_world": f'{co["2024_first_estimate"]["world"] / 1000:.1f}',
        "o_first_au_share": pct(conc["first_estimate_2024"]["share"]["Australia"]), "o_now_au": f'{co["2024"]["rows"]["Australia"]:,}',
        "o_rev": escape(co["revision"]), "o_19_au": pct(conc["2019e"]["share"]["Australia"]), "o_19_za": pct(conc["2019e"]["share"]["South Africa"]),
        "o_txt25": escape(co["text_2025"]), "o_chg_world": pct(-conc["world_change_2025"]), "o_chg_rows": pct(-conc["rows_change_2025"]),
        "ec_au": f'{ec["zirconium_extraction_global"]["Australia"]:.0f}%', "ec_za": f'{ec["zirconium_extraction_global"]["South Africa"]:.0f}%',
        "ec_mz": f'{ec["zirconium_extraction_global"]["Mozambique"]:.0f}%', "ec_cn": f'{ec["zirconium_extraction_global"]["China"]:.0f}%',
        "ec_eu_za": f'{ec["zirconium_eu_sourcing"]["South Africa"]}%', "ec_eu_au": f'{ec["zirconium_eu_sourcing"]["Australia"]}%',
        "ec_ir_zr": f'{ec["import_reliance"]["zirconium_extraction"]}%',
        "iaea_prod": q("iaea_producers"), "iaea_prod_en": escape(inputs["translations"]["iaea_producers"]),
        "coproduct": q("myb_coproduct"), "byproduct": q("pp_byproduct"), "exporters_q": q("mcs26_exporters"), "mixed": q("mcs25_mixed"),
        # uses
        "pp95": q("pp_95"), "glob_uses": q("myb_global_uses"), "iaea90": q("iaea_90"), "iaea90_en": escape(inputs["translations"]["iaea_90"]),
        "eu_cer": f'{zr_uses["Ceramics"]}%', "eu_fdy": f'{zr_uses["Foundry"]}%', "eu_ref": f'{zr_uses["Refractories"]}%',
        "eu_chem": f'{zr_uses["Chemicals"]}%', "eu_pig": f'{zr_uses["Pigments"]}%', "eu_nuc": f'{zr_uses["Superalloys, Nuclear"]}%',
        "us_uses": q("mcs26_us_uses"),
        # concentrate trade
        "cv_world": f'{cv["total"] / 1e6:.2f}', "cw_world": f'{cw["total"] / 1e6:.2f}', "cv_za": pct(cv["leader_share"]), "cv_au": pct(cv["named"]["Australia"]),
        "cv_id": pct(cv["named"]["Indonesia"]), "cw_za": pct(cw["leader_share"]), "cw_mz": pct(cw["named"]["Mozambique"]), "cw_au": pct(cw["named"]["Australia"]),
        "cw_ng": pct(cw["named"]["Nigeria"]), "uv_au": f'{ct["unit_value"]["Australia"]:,}', "uv_za": f'{ct["unit_value"]["South Africa"]:,}',
        "uv_mz": f'{ct["unit_value"]["Mozambique"]:,}', "uv_ng": f'{ct["unit_value"]["Nigeria"]:,}',
        "zircon_price24": f'{pr["zircon_cif_china_usd_t"]["2024"]:,}',
        "za_x_t": f'{der["za_exports_t"] / 1000:,.0f}', "au_x_t": f'{der["au_exports_t"] / 1000:,.0f}',
        "za_out": f'{co["2024"]["rows"]["South Africa"]:,}', "au_out": f'{co["2024"]["rows"]["Australia"]:,}',
        "trade_over_out": f'{der["trade_over_world_output"]:.2f}',
        "cw_cn_imp": pct(cw["importers_named"]["China"]), "cw_cn_imp_base": pct(cw["base_year_importers_named"]["China"]),
        "cv_cn_imp": pct(cv["importers_named"]["China"]),
        "cv_cn_za": mk(ct, "value", "China", "South Africa"), "cv_us_za": mk(ct, "value", "United States", "South Africa"),
        "cv_us_au": mk(ct, "value", "United States", "Australia"), "cv_eu_za": mk(ct, "value", "European Union", "South Africa"),
        "cv_eu_au": mk(ct, "value", "European Union", "Australia"), "cv_jp_au": mk(ct, "value", "Japan", "Australia"),
        "cv_kr_za": mk(ct, "value", "South Korea", "South Africa"), "cv_in_au": mk(ct, "value", "India", "Australia"),
        "cv_in_id": mk(ct, "value", "India", "Indonesia"),
        "myb_cn_imp": q("myb_china_imports"), "myb_cn_src": q("myb_china_sources"),
        "cn21_t": f'{der["china_2021_baci_t"] / 1e6:.2f}', "cn21_au": pct(der["china_2021_baci_australia"]), "cn21_za": pct(der["china_2021_baci_south_africa"]),
        "us_conc_src": q("mcs26_us_conc"),
        # oxide
        "ow_world": f'{ot["weight"]["total"] / 1000:.1f}', "ow_cn": pct(ot["weight"]["leader_share"]), "ov_cn": pct(ot["value"]["leader_share"]),
        "ow_cn_base": pct(ot["weight"]["base_year_named"]["China"]),
        "ow_eu": mk(ot, "weight", "European Union", "China"), "ow_jp": mk(ot, "weight", "Japan", "China"), "ow_kr": mk(ot, "weight", "South Korea", "China"),
        "ow_in": mk(ot, "weight", "India", "China"), "ow_us": mk(ot, "weight", "United States", "China"),
        "uv_ox_cn": f'{ot["unit_value"]["China"]:,}', "uv_ox_ca": f'{ot["unit_value"]["Canada"]:,}',
        # metal and separation
        "twins": q("pp_twins"), "pp_comm": q("pp_commercial"), "pp_sep": q("pp_separate"), "pp_proc": q("pp_process"),
        "cladding": q("myb_cladding"), "rods": q("myb_control_rods"), "commercial": q("myb_commercial"),
        "ratio_myb": q("myb_ratio"), "ratio50": q("pp_ratio_50"), "ratio336": q("pp_ratio_336"),
        "producers": q("myb_producers"), "no_metal": q("myb_no_metal_data"), "us_fr_ru": q("pp_us_france_russia"), "france_q": q("myb_france"),
        "hf_byp": q("ec_hf_byproduct"), "hf_data": q("ec_hf_data"), "hf_na": q("mcs26_hf_na"),
        "hf_fr": f'{ec["hafnium_processing_global"]["France"]}%', "hf_us": f'{ec["hafnium_processing_global"]["United States"]}%',
        "hf_ru": f'{ec["hafnium_processing_global"]["Russia"]}%', "hf_cn": f'{ec["hafnium_processing_global"]["China"]}%',
        "hf_ua": f'{ec["hafnium_processing_global"]["Ukraine"]}%', "hf_eu_fr": f'{ec["hafnium_eu_sourcing"]["France"]}%',
        "hf_ir": f'{ec["import_reliance"]["hafnium_processing"]}%',
        "hf_sup": f'{hf_uses["Superalloys"]}%', "hf_plasma": f'{hf_uses["Plasma cutting tips"]}%', "hf_rods": f'{hf_uses["Nuclear control rod"]}%',
        "hf_semi": f'{hf_uses["Semiconductors"]}%', "hf_exporters": q("mcs26_hf_exporters"),
        "p_zircon": f'{pr["zircon_cif_china_usd_t"]["2025"]:,}', "p_sponge": f'{pr["sponge_china_usd_kg"]["2025"]}', "p_hf": f'{pr["hafnium_usd_kg"]["2025"]:,}',
        "p_hf23": f'{pr["hafnium_usd_kg"]["2023"]:,}', "p_hf21": f'{pr["hafnium_usd_kg"]["2021"]:,}',
        "p_ratio": f'{der["hafnium_over_sponge_2025"]:.0f}', "p_ratio_sz": f'{der["sponge_over_zircon_2025"]:.0f}',
        "subs_nuc": q("mcs26_subs_nuclear"), "subs_hf": q("mcs26_subs_hf"),
        # metal trade
        "uv_world": f'{ut["value"]["total"] / 1000:,.0f}', "uv_cn": pct(ut["value"]["leader_share"]), "uv_us": pct(ut["value"]["named"]["United States"]),
        "uv_de": pct(ut["value"]["named"]["Germany"]), "uv_fr": pct(ut["value"]["named"]["France"]),
        "uv_us_base": pct(ut["value"]["base_year_named"]["United States"]), "uv_cn_base": pct(ut["value"]["base_year_named"]["China"]),
        "uw_mz": pct(ut["weight"]["leader_share"]), "uw_low": pct(ut["low_price_tonnes_share"]), "uw_low_v": pct(ut["low_price_value_share"], 1),
        "mz_t": f'{mz["tonnes"]:,}', "mz_uv": f'{mz["usd_per_t"]:,}',
        "uv_ru_imp": pct(ut["value"]["importers_named"]["Russia"]), "ru_t": f'{ru["tonnes"]:,}', "ru_musd": f'{ru["kusd"] / 1000:.0f}',
        "uv_m_us_cn": mk(ut, "value", "United States", "China"), "uv_m_eu_us": mk(ut, "value", "European Union", "United States"),
        "uv_m_cn_de": mk(ut, "value", "China", "Germany"), "uv_m_jp_fr": mk(ut, "value", "Japan", "France"),
        "av_world": f'{at["value"]["total"] / 1000:,.0f}', "av_fr": pct(at["value"]["leader_share"]), "av_us": pct(at["value"]["named"]["United States"]),
        "av_cn": pct(at["value"]["named"]["China"]), "av_frus": pct(der["fr_us_articles"]), "av_frus_base": pct(der["fr_us_articles_base"]),
        "av_fr_base": pct(at["value"]["base_year_named"]["France"]), "av_us_base": pct(at["value"]["base_year_named"]["United States"]),
        "aw_za": pct(at["weight"]["leader_share"]), "aw_low": pct(at["low_price_tonnes_share"]), "aw_low_v": pct(at["low_price_value_share"], 1),
        "za_t": f'{za["tonnes"]:,}', "za_uv": f'{za["usd_per_t"]:,}',
        "av_m_us_fr": mk(at, "value", "United States", "France"), "av_m_jp_fr": mk(at, "value", "Japan", "France"),
        "av_m_cn_fr": mk(at, "value", "China", "France"), "av_m_eu_us": mk(at, "value", "European Union", "United States"),
        "av_m_kr_us": mk(at, "value", "South Korea", "United States"), "av_m_in_cn": mk(at, "value", "India", "China"),
        "av_in_size": f'{at["value"]["markets"]["India"]["total"] / 1000:.1f}',
        "av_imp_us": pct(at["value"]["importers_named"]["United States"]), "av_imp_ca": pct(at["value"]["importers_named"]["Canada"]),
        "av_imp_kr": pct(at["value"]["importers_named"]["South Korea"]),
        "nowt_u": pct(ut["flows_without_weight"]), "nowt_a": pct(at["flows_without_weight"]),
        "low_price": f'{5000:,}',
        # United States
        "us_metal": q("mcs26_us_metal"), "us_zircon": q("mcs26_us_zircon"), "us_prod": q("myb_us_producers"), "us_net": q("mcs26_net_exporter"),
        "us_unw_src": q("mcs26_us_unwrought"), "us_wr_src": q("mcs26_us_wrought"), "stockpile": q("mcs25_stockpile"),
        "us_imp_wr25": f'{us["imports_t"]["wrought"]["2025"]:,}', "us_exp_wr25": f'{us["exports_t"]["wrought"]["2025"]:,}',
        "us_imp_un25": f'{us["imports_t"]["unwrought_powder_scrap"]["2025"]:,}', "us_exp_un25": f'{us["exports_t"]["unwrought_powder_scrap"]["2025"]:,}',
        "c21_cn22": f'{i21["2022"]["China_kg"] / 1000:,.0f}', "c21_cn25": f'{i21["2025"]["China_kg"] / 1000:,.0f}',
        "c21_tot22": f'{i21["2022"]["total_kg"] / 1000:,.0f}', "c21_tot25": f'{i21["2025"]["total_kg"] / 1000:,.0f}',
        "c21_sh22": pct(der["us_hf_free_unwrought_china"]["2022"]), "c21_sh25": pct(der["us_hf_free_unwrought_china"]["2025"]),
        "c91_fr25": f'{i91["2025"]["France_kg"] / 1000:,.0f}', "c91_tot25": f'{i91["2025"]["total_kg"] / 1000:,.0f}',
        "c91_sh25": pct(der["us_hf_free_articles_france"]["2025"]),
        "x91_tot25": f'{x91["2025"]["total_kg"] / 1000:,.0f}', "x91_kr": pct(der["us_hf_free_articles_exports_korea_2025"]),
        "x91_ca": pct(der["us_hf_free_articles_exports_canada_2025"]),
        "x21_tot25": f'{x21["2025"]["total_kg"] / 1000:,.0f}', "x21_fr": pct(der["us_hf_free_unwrought_exports_france_2025"]),
        # customs
        "hs_2615": escape(inputs["hs"]["261510"]), "hs_2825": escape(inputs["hs"]["282560"]), "hs_8109": escape(inputs["hs"]["810920"]),
        "hs_hf_free": escape(inputs["hs"]["hs2022_hf_free"]), "hs_hf17": escape(inputs["hs"]["hs2017_hafnium"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, zirconium and hafnium, 2026 edition", "mcs2025": "USGS, zirconium and hafnium, 2025 edition",
              "mcs2020": "USGS, zirconium and hafnium, 2020 edition", "myb2021": "USGS Minerals Yearbook 2021, zirconium and hafnium",
              "myb2022": "USGS Minerals Yearbook 2022, zirconium tables", "pp1802v": "USGS Professional Paper 1802-V",
              "ec_crm_2023": "European Commission, critical raw materials study (2023)", "iaea": "IAEA (2024, in French)",
              "census": "US Census Bureau trade records", "wco_ch26": "WCO, HS 2017, Chapter 26", "wco_ch28": "WCO, HS 2017, Chapter 28",
              "wco_ch81_2017": "WCO, HS 2017, Chapter 81", "wco_ch81_2022": "WCO, HS 2022, Chapter 81", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    t, s24, ec = results["trade"], results["concentrates"]["2024"]["share"], inputs["ec_2016_2020"]
    data = {
        "title": "Zirconium", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Nuclear-grade (hafnium-free) zirconium", "stage": "Zirconium-hafnium separation and metal", "mechanism": "capability",
            "physics": ("Zircon carries hafnium, which absorbs neutrons; cladding needs zirconium with the hafnium chemically separated out "
                        "(HS 2022 threshold: under 1 part hafnium to 500 parts zirconium) before reduction to metal by the Kroll process. "
                        "USGS names China, France, India, Russia and the United States as metal producers but publishes no output by country"),
            "holder": "France and the United States (hafnium output, a by-product of the separation; other zirconium articles exports); China (unwrought zirconium exports)",
            "share": (f'France {ec["hafnium_processing_global"]["France"]}% and the United States {ec["hafnium_processing_global"]["United States"]}% '
                      f'of hafnium output (2016-2020, European Commission, commercial data); France {pct(t["articles"]["value"]["leader_share"])} and the '
                      f'United States {pct(t["articles"]["value"]["named"]["United States"])} of other zirconium articles exports by value, China '
                      f'{pct(t["unwrought"]["value"]["leader_share"])} of unwrought zirconium exports by value ({results["trade_year"]}, BACI); '
                      f'zircon output: Australia {pct(s24["Australia"])}, South Africa {pct(s24["South Africa"])} (2024, USGS, gross weight)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../nuclear-chain/nuclear-chain", "label": "Nuclear fuel chain"},
                    {"href": "../titanium-chain/titanium-chain", "label": "Titanium chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote zirconium_chain.json and zirconium-chain.html: Australia %s of 2024 concentrate output; France %s and China %s by value"
          % (pct(s24["Australia"]), pct(t["articles"]["value"]["leader_share"]), pct(t["unwrought"]["value"]["leader_share"])))


if __name__ == "__main__":
    build()
