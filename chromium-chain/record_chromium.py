"""Build the static chromium study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed on 26 November 2026 and checked again on 28 November 2026), article.html.in,
europe_inputs.json and data/ (the EU sections, computed and checked by chain_europe.py; see data/README.md),
content_inputs.json (chromium content of ferrochromium by origin, from US import records),
out/chromium_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py) and
out/chromium_trade.json (trade by value, frozen). No network access. Run from the repository root:
    python chromium-chain/record_chromium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chain_europe  # noqa: E402

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "chromium_exposure.json"
TRADE = HERE / "out" / "chromium_trade.json"
CONTENT = HERE / "content_inputs.json"
OUT = HERE / "out" / "chromium_chain.json"
ARTICLE = HERE / "chromium-chain.html"

TITLE = "The EU made about half the ferrochromium it took in 2025 and bought half its imports from South Africa"
DECK = ("South Africa shipped about four-fifths of the chromium ore traded in 2024, mostly to China, which made 51% of the "
        "ferrochromium and 63% of the stainless steel that year on industry figures. South African ferrochromium output about "
        "halved in 2025, after one of its two producers suspended its smelters, citing electricity costs.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
FE_TABLE = ("China", "South Africa", "Kazakhstan", "India", "Zimbabwe", "Finland", "Russia", "Indonesia")
SMALL = ("chromium_metal", "sodium_dichromate", "chromium_trioxide", "chromium_oxides")
NAVY, TEAL, AMBER, GREY, INK, MUT, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#667179", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def mt(tonnes, places=1):
    return f"{tonnes / 1e6:.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def span(pair, f):
    a, b = f(pair[0]), f(pair[1])
    return a if a == b else f"{a} to {b}"


def contained(by_code, content):
    """Restate ferrochromium exports in contained chromium. An origin with no measured content takes the lowest and
    the highest measured content for its code, which gives each exporter's share a low and a high figure."""
    gross, low, high, measured = {}, {}, {}, 0.0
    for code, exporters in by_code.items():
        spec = content["codes"][code]
        for exporter, tonnes in exporters.items():
            rec = spec["origins"].get(exporter)
            lo, hi = (rec["content"], rec["content"]) if rec else spec["other_origins"]
            gross[exporter] = gross.get(exporter, 0.0) + tonnes
            low[exporter] = low.get(exporter, 0.0) + tonnes * lo
            high[exporter] = high.get(exporter, 0.0) + tonnes * hi
            measured += tonnes if rec else 0.0
    total_gross, total_low, total_high = sum(gross.values()), sum(low.values()), sum(high.values())

    def share(e):
        return [low[e] / (low[e] + total_high - high[e]), high[e] / (high[e] + total_low - low[e])]

    ranked = sorted(gross, key=gross.get, reverse=True)[:4]
    return {"gross_t": total_gross, "contained_t": [total_low, total_high], "share_of_tonnage_with_measured_content": measured / total_gross,
            "exporters": [{"name": e, "gross_share": gross[e] / total_gross, "contained_share": share(e), "content": low[e] / gross[e]} for e in ranked]}


def evaluate(inputs):
    mp = inputs["mine_production"]
    for rows, world, what in ((mp["y2024"], mp["world_2024"], "2024"), (mp["y2025_estimate"], mp["world_2025_estimate"], "2025")):
        if abs(sum(rows.values()) / world - 1) > 0.01:
            raise SystemExit(f"chromium: the {what} country rows do not add to the published world total")
    rs, og = inputs["reserves"], inputs["ore_by_grade"]
    sa23 = og["south_africa_2023_t"]
    ug = og["icda_2025_t"]
    ug_sa = ug["South Africa, by-product of platinum mining (UG2)"]
    ug_total_sa = ug_sa + ug["South Africa, conventional ore"]
    mine = {"south_africa_share_2024": mp["y2024"]["South Africa"] / mp["world_2024"],
            "south_africa_share_2025_estimate": mp["y2025_estimate"]["South Africa"] / mp["world_2025_estimate"],
            "south_africa_share_2024_previous_edition": mp["previous_edition_for_2024"]["South Africa"] / mp["previous_edition_for_2024"]["World"],
            "second": sorted((k for k in mp["y2024"] if k != "Other countries"), key=mp["y2024"].get, reverse=True)[1],
            "south_africa_reserve_share_at_most": rs["ore_kt"]["South Africa"] / rs["world_ore_kt_at_least"],
            "south_africa_reserve_share_chromic_oxide_at_most": rs["chromic_oxide_kt"]["South Africa"] / rs["world_chromic_oxide_kt_at_least"],
            "south_africa_share_below_44_per_cent_2023": sa23["less than 44% chromic oxide"] / sa23["total"],
            "china_share_2023": og["china_2023_t"] / og["world_2023_t"],
            "ug2_share_of_south_africa_2025": ug_sa / ug_total_sa, "ug2_share_of_world_2025": ug_sa / sum(ug.values()),
            "association_chart_south_africa_2025_t": ug_total_sa}

    fe = inputs["ferrochromium_production_usgs_t"]
    y0, y1 = 0, len(fe["years"]) - 1
    countries = [k for k in fe if k not in ("note", "years", "World", "source")]
    if abs(sum(fe[c][y1] for c in countries) / fe["World"][y1] - 1) > 0.01 or abs(sum(fe[c][y0] for c in countries) / fe["World"][y0] - 1) > 0.01:
        raise SystemExit("chromium: the ferrochromium country rows do not add to the published world total")
    cap = inputs["capacity_2023"]
    a24, a25, cm = inputs["association_2024"], inputs["association_2025"], inputs["company_market_figures"]
    t25, o25 = sum(a25["ferrochrome_kt"].values()), sum(a25["chrome_ore_kt"].values())
    alloy = {"years": [fe["years"][y0], fe["years"][y1]],
             "share_2019": {c: fe[c][y0] / fe["World"][y0] for c in countries}, "share_2023": {c: fe[c][y1] / fe["World"][y1] for c in countries},
             "change_2019_2023": {c: fe[c][y1] / fe[c][y0] - 1 for c in countries},
             "other_2019_t": fe["World"][y0] - sum(fe[c][y0] for c in FE_TABLE), "other_2023_t": fe["World"][y1] - sum(fe[c][y1] for c in FE_TABLE),
             "capacity_use_2023": {c: fe[c][y1] / (cap["ferrochromium_kt_gross"][c] * 1000) for c in ("China", "South Africa", "Kazakhstan", "India", "World")},
             "capacity_share_2023": {c: cap["ferrochromium_kt_gross"][c] / cap["ferrochromium_kt_gross"]["World"] for c in ("China", "South Africa")},
             "association_2024_china_t": a24["ferrochrome_shares"]["China"] * a24["ferrochrome_world_mt"] * 1e6,
             "association_2024_south_africa_zimbabwe_t": a24["ferrochrome_shares"]["South Africa and Zimbabwe"] * a24["ferrochrome_world_mt"] * 1e6,
             "association_2025_total_kt": t25, "association_2025_china_share": a25["ferrochrome_kt"]["China"] / t25,
             "association_2025_south_africa_zimbabwe_share": a25["ferrochrome_kt"]["South Africa and Zimbabwe"] / t25,
             "association_2025_low_carbon_share": a25["ferrochrome_by_grade_kt"]["Low carbon"] / sum(a25["ferrochrome_by_grade_kt"].values()),
             "association_2025_ore_total_kt": o25, "association_2025_south_africa_ore_share": a25["chrome_ore_kt"]["South Africa"] / o25,
             "association_2024_south_africa_ore_kt_implied": a25["chrome_ore_kt"]["South Africa"] / (1 + a25["chrome_ore_change_south_africa_pct"] / 100),
             "company_south_africa_share": {y: cm["south_africa_ferrochrome_mt"][y] / cm["world_ferrochrome_mt"][y] for y in ("2024", "2025")},
             "company_china_share_2025": cm["china_ferrochrome_2025_mt"] / cm["world_ferrochrome_mt"]["2025"],
             "company_south_africa_change_2025": cm["south_africa_ferrochrome_mt"]["2025"] / cm["south_africa_ferrochrome_mt"]["2024"] - 1,
             "company_south_africa_ore_exports_2024_mt_implied": cm["south_africa_ore_exports_2025_mt"] / (1 + cm["south_africa_ore_exports_2025_change_pct"] / 100)}
    st = inputs["stainless"]
    stainless = {"china_share": {y: st["china_kt"][y] / st["world_kt"][y] for y in st["world_kt"]}}

    exposure = load(EXPOSURE)
    base, year = (str(y) for y in exposure["years"])
    transit = exposure["transit_country"]
    trade = {}
    for key in exposure["products"]:
        per_year = {}
        for y in (base, year):
            rec = exposure["by_year"][y][key]
            world, leader = rec["world"], rec["world_leader"]
            markets = {}
            for market in MARKETS:
                m = rec["markets"][market]
                own = market == leader
                markets[market] = {"tonnes": m["tonnes"], "share_of_world_trade": m["tonnes"] / world["tonnes"],
                                   "from_world_leader": None if own else m["share_from_world_leader"],
                                   "suppliers": [(t["name"], t["share"]) for t in m["top"]]}
            wt = world["without_transit_country"]
            per_year[y] = {"world_tonnes": world["tonnes"], "leader": leader, "leader_share": world["top"][0]["share"],
                           "exporters": [(t["name"], t["share"]) for t in world["top"]], "importers": [(t["name"], t["share"]) for t in world["importers"]],
                           "without_transit": {"world_tonnes": wt["tonnes"], "exporters": [(t["name"], t["share"]) for t in wt["top"]],
                                               "importers": [(t["name"], t["share"]) for t in wt["importers"]]},
                           "markets": markets}
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"], **per_year}

    def supplier(key, y, market, name):
        return dict(trade[key][y]["markets"][market]["suppliers"]).get(name, 0.0)

    def among(pairs, name):
        return dict(pairs).get(name, 0.0)

    series = exposure["series"]
    ore, fc = trade["chromium_ore"], trade["ferrochromium"]
    s24 = series[year]
    flows = {"transit_country": transit,
             "ore_to_transit_t": s24["chromium_ore"]["south_africa_to_transit_country"], "ferrochromium_to_transit_t": s24["ferrochromium"]["south_africa_to_transit_country"],
             "transit_exports_t": s24["chromium_ore"]["transit_country_exports"] + s24["ferrochromium"]["transit_country_exports"],
             "south_africa_ore_exports_t": s24["chromium_ore"]["south_africa_exports"],
             "south_africa_ore_exports_without_transit_t": s24["chromium_ore"]["south_africa_exports"] - s24["chromium_ore"]["south_africa_to_transit_country"],
             "south_africa_ore_share": [among(ore[year]["without_transit"]["exporters"], "South Africa"), ore[year]["leader_share"]],
             "china_ore_import_share": [among(ore[year]["importers"], "China"), among(ore[year]["without_transit"]["importers"], "China")],
             "south_africa_ferrochromium_share": [among(fc[year]["without_transit"]["exporters"], "South Africa"), fc[year]["leader_share"]],
             "kazakhstan_ferrochromium_share": [among(fc[year]["exporters"], "Kazakhstan"), among(fc[year]["without_transit"]["exporters"], "Kazakhstan")],
             "china_ferrochromium_import_share": [among(fc[year]["importers"], "China"), among(fc[year]["without_transit"]["importers"], "China")],
             "china_ferrochromium_imports_t": s24["ferrochromium"]["china_imports"], "china_ferrochromium_exports_t": s24["ferrochromium"]["china_exports"],
             "china_ferrochromium_export_share": s24["ferrochromium"]["china_exports"] / s24["ferrochromium"]["world_tonnes"],
             "china_ore_export_share": s24["chromium_ore"]["china_exports"] / s24["chromium_ore"]["world_tonnes"],
             "china_ore_imports_t": s24["chromium_ore"]["china_imports"], "china_ore_from_south_africa": supplier("chromium_ore", year, "China", "South Africa"),
             "years_without_transit_record": [y for y, s in series.items() if s["chromium_ore"]["south_africa_to_transit_country"] < 50000],
             "netherlands_ferrochromium_export_share": among(trade["ferrochromium_high_carbon"][year]["exporters"], "Netherlands"),
             "ore_importer_rank": [name for name, _ in ore[year]["importers"]], "ferrochromium_importer_rank": [name for name, _ in fc[year]["importers"]],
             "indonesia_ore_t": among(ore[year]["importers"], "Indonesia") * ore[year]["world_tonnes"],
             "indonesia_ferrochromium_t": among(fc[year]["importers"], "Indonesia") * fc[year]["world_tonnes"]}
    # Modelled: ferrochromium available in China = its own output on the association's 2024 figure, plus imports, less exports. No stocks.
    available = alloy["association_2024_china_t"] + flows["china_ferrochromium_imports_t"] - flows["china_ferrochromium_exports_t"]
    flows["modelled_china_ferrochromium_available_t"] = available
    flows["modelled_china_share_of_world_output"] = available / (a24["ferrochrome_world_mt"] * 1e6)

    content = load(CONTENT)
    by_code = exposure["exporters_by_code"]
    metal = {"all_recorded_flows": contained(by_code["codes"], content), "without_transit_country": contained(by_code["codes_without_transit_country"], content)}
    hc = content["codes"]["720241"]["origins"]
    metal["us_sample_share_of_exports"] = {c: hc[c]["gross_t"] / by_code["codes"]["720241"][c] for c in ("South Africa", "Kazakhstan")}
    us_fc, us_all, us_ore = content["us_high_carbon_ferrochromium_imports"], content["us_ferrochromium_imports_all_grades"], content["us_chromium_ore_imports_by_class"]
    ore24 = {k: v["gross_t"] for k, v in us_ore["2024"].items()}
    usa = {"south_africa_high_carbon_t": {y: us_fc[y]["origins"]["South Africa"]["gross_t"] for y in ("2024", "2025")},
           "south_africa_change_2025": us_fc["2025"]["origins"]["South Africa"]["gross_t"] / us_fc["2024"]["origins"]["South Africa"]["gross_t"] - 1,
           "all_grades_2024": us_all["2024"], "all_grades_2025": us_all["2025"],
           "ore_2024_t": sum(ore24.values()), "ore_2024_share_46_or_more": ore24["2610.00.0060"] / sum(ore24.values()),
           "baci_ore_2024_t": ore[year]["markets"]["United States"]["tonnes"], "baci_ferrochromium_2024_t": fc[year]["markets"]["United States"]["tonnes"]}

    el = inputs["electricity"]
    tariffs = [{"label": t["label"], "c_per_kwh": t["c_per_kwh"], "source": t["source"],
                "modelled_rand_per_tonne": el["kwh_per_tonne"] * t["c_per_kwh"] / 100} for t in el["tariffs"]]
    electricity = {"tariffs": tariffs, "reduction_from_agreement_tariff": 1 - el["tariffs"][3]["c_per_kwh"] / el["tariffs"][1]["c_per_kwh"],
                   "reduction_january_2026": 1 - el["tariffs"][2]["c_per_kwh"] / el["tariffs"][1]["c_per_kwh"]}
    ap = cm["attributable_ferrochrome_production_kt"]
    company = {"change_2025": ap["2025"] / ap["2024"] - 1, "change_nine_months_2026": ap["nine_months_2026"] / ap["nine_months_2025"] - 1}

    rst = inputs["restrictions"]
    restrictions = {"ore_world_exports_mt_implied": rst["ore"]["South Africa"][0] / rst["ore"]["South Africa"][1],
                    "ferrochromium_world_exports_mt_implied": rst["ferrochromium"]["South Africa"][0] / rst["ferrochromium"]["South Africa"][1],
                    "restricted_share_of_ore_exports": sum(v[1] for v in rst["ore"].values() if v[2] > 0)}

    small = {}
    for key in SMALL:
        now, then = trade[key][year], trade[key][base]
        small[key] = {"world_tonnes": now["world_tonnes"], "leader": now["leader"], "leader_share": now["leader_share"],
                      "leader_base_year": then["leader"], "leader_share_base_year": then["leader_share"], "second": now["exporters"][1]}
    mt_cap, ch_cap = cap["metal_kt_chromium"], cap["chemicals_kt_chromium"]
    small["chromium_metal"].update({"capacity_china_share": mt_cap["China"] / mt_cap["World"], "china_share_base_year": among(trade["chromium_metal"][base]["exporters"], "China"),
                                    "us_share_of_world_imports": trade["chromium_metal"][year]["markets"]["United States"]["share_of_world_trade"],
                                    "us_from_china": [supplier("chromium_metal", base, "United States", "China"), supplier("chromium_metal", year, "United States", "China")],
                                    "share_of_ferrochromium_tonnage": trade["chromium_metal"][year]["world_tonnes"] / fc[year]["world_tonnes"]})
    small["chemicals_capacity_china_share"] = ch_cap["China"] / ch_cap["World"]

    lc, hcx, cmx = trade["ferrochromium_low_carbon"], trade["ferrochromium_high_carbon"], trade["chromium_metal"]
    largest = {m: fc[year]["markets"][m]["suppliers"][0][0] for m in MARKETS}
    sa_c, kz_c = (metal["all_recorded_flows"]["exporters"][i] for i in (0, 1))
    sa_d, kz_d = (metal["without_transit_country"]["exporters"][i] for i in (0, 1))
    checks = [
        (0.455 < mine["south_africa_share_2024"] < 0.465 and mine["second"] == "Turkey", "South Africa's share of ore mined in 2024 is no longer 46%, or Turkey is no longer second"),
        (mine["south_africa_reserve_share_at_most"] < 0.3 and rs["ore_kt"]["South Africa"] == max(rs["ore_kt"].values()),
         "South Africa no longer has the largest reserve at under a third of the USGS total"),
        (0.85 < mine["south_africa_share_below_44_per_cent_2023"] < 0.9, "the share of South African ore below 44% chromic oxide is no longer 88%"),
        (0.25 < mine["ug2_share_of_south_africa_2025"] < 0.27 and abs(mine["association_chart_south_africa_2025_t"] / 1000 - a25["chrome_ore_kt"]["South Africa"]) > 500,
         "the by-product share of South African ore, or the gap between the association's two charts, has changed"),
        (all(0.78 <= v <= 0.84 for v in flows["south_africa_ore_share"]) and 0.81 < rst["ore"]["South Africa"][1] < 0.83,
         "South Africa's share of traded ore is no longer about four-fifths on every basis"),
        (flows["china_ore_import_share"][0] < 0.6 and 0.78 < flows["china_ore_import_share"][1] < 0.81 and 0.78 < flows["china_ore_from_south_africa"] < 0.81,
         "China's share of ore imports, with and without the Mozambique record, no longer reads 56% and 79%"),
        (flows["ore_to_transit_t"] > 8e6 and flows["ferrochromium_to_transit_t"] > 1e6 and flows["transit_exports_t"] < 1e5
         and flows["years_without_transit_record"] == ["2017", "2021", "2022"], "the record of South African shipments to Mozambique has changed"),
        (flows["south_africa_ore_exports_t"] / 1e3 > mp["y2024"]["South Africa"] > alloy["company_south_africa_ore_exports_2024_mt_implied"] * 1e3
         > rst["ore"]["South Africa"][0] * 1e3 > flows["south_africa_ore_exports_without_transit_t"] / 1e3,
         "the order of the five figures for South African ore in 2024 has changed"),
        (0.48 < alloy["share_2023"]["China"] < 0.5 and abs(a24["ferrochrome_shares"]["China"] - 0.5118) < 1e-9 and 0.58 < alloy["association_2025_china_share"] < 0.59
         and 0.59 < alloy["company_china_share_2025"] < 0.61, "China's ferrochromium shares are no longer 49%, 51%, 58% and about 60%"),
        (all(abs(sum(a24[k].values()) - 1) < 0.002 for k in ("ferrochrome_shares", "chrome_ore_shares")), "the 2024 shares read from the OECD figure do not add to 100%"),
        (-0.55 < alloy["company_south_africa_change_2025"] < -0.45 and a25["ferrochrome_change"]["South Africa and Zimbabwe"] == "-48%",
         "South African ferrochromium output no longer about halved in 2025"),
        (alloy["change_2019_2023"]["Kazakhstan"] < -0.2 and alloy["change_2019_2023"]["China"] > 0.25 and abs(alloy["change_2019_2023"]["South Africa"]) < 0.03,
         "the 2019 to 2023 changes in ferrochromium output no longer read as the page states"),
        (0.62 < stainless["china_share"]["2024"] < 0.635 and 0.63 < stainless["china_share"]["2025"] < 0.645, "China's share of stainless steel is no longer 63% and 64%"),
        (0.66 < flows["modelled_china_share_of_world_output"] < 0.70, "the modelled share of ferrochromium available in China is no longer about two-thirds"),
        (largest["Japan"] == "Kazakhstan" and all(largest[m] == "South Africa" for m in MARKETS if m != "Japan")
         and fc[base]["markets"]["Japan"]["suppliers"][0][0] == "Kazakhstan" and fc[base]["markets"]["India"]["suppliers"][0][0] == "China",
         "the largest ferrochromium supplier of a market has changed"),
        (lc[base]["leader"] == "Russia" and lc[year]["leader"] == "Kazakhstan" and supplier("ferrochromium_low_carbon", base, "European Union", "Russia") > 0.6
         and supplier("ferrochromium_low_carbon", year, "European Union", "Russia") < 0.2, "the low-carbon ferrochromium reading has changed"),
        (ore[year]["markets"]["European Union"]["suppliers"][0][0] == "Turkey" and ore[year]["markets"]["China"]["tonnes"] > 15e6
         and all(ore[year]["markets"][m]["tonnes"] < 0.5e6 for m in MARKETS if m != "China"), "the ore-buying pattern of the six markets has changed"),
        (sa_c["name"] == "South Africa" and kz_c["name"] == "Kazakhstan" and sa_c["contained_share"][1] < sa_c["gross_share"] and kz_c["contained_share"][0] > kz_c["gross_share"]
         and sa_d["contained_share"][1] < 0.43 and sa_c["content"] < 0.5 < 0.69 < kz_c["content"],
         "the restatement of ferrochromium trade in contained chromium no longer reads as the page states"),
        (el["share_of_cost_high"] < el["old_page_share"] and [t["c_per_kwh"] for t in tariffs] == sorted((t["c_per_kwh"] for t in tariffs), reverse=True)
         and 0.5 < electricity["reduction_from_agreement_tariff"] < 0.6 and 0.34 < electricity["reduction_january_2026"] < 0.36,
         "the electricity figures no longer read as the page states"),
        (el["kwh_per_tonne"] < min(el["kwh_per_tonne_other_alloys"].values()), "ferrochromium is no longer the least electricity-intensive alloy in the footnote"),
        (-0.65 < company["change_2025"] < -0.6 and ap["nine_months_2026"] < ap["nine_months_2025"], "the company's production figures no longer read as the page states"),
        (all(v[2] == 0 for v in rst["ferrochromium"].values()) and rst["ore"]["South Africa"][2] == 1 and rst["ore"]["Zimbabwe"][2] == 2 and rst["ore"]["India"][2] == 2,
         "the OECD count of export restrictions has changed"),
        (cmx[year]["leader"] == "China" and cmx[base]["leader"] == "Russia" and small["chromium_metal"]["us_from_china"][1] > 0.6 > 0.2 > small["chromium_metal"]["us_from_china"][0]
         and cmx[year]["markets"]["United States"]["suppliers"][0][0] == "China", "the chromium metal reading has changed"),
        (small["sodium_dichromate"]["leader"] == "South Africa" and small["chromium_oxides"]["leader"] == "Kazakhstan" and small["chromium_trioxide"]["leader"] == "Kazakhstan",
         "the leading exporter of a chromium chemical has changed"),
        (-0.15 < usa["south_africa_change_2025"] < -0.05 and usa["ore_2024_share_46_or_more"] > 0.7 and 1.8 < usa["ore_2024_t"] / usa["baci_ore_2024_t"] < 2.1 and usa["all_grades_2024"]["origins"]["South Africa"]["share"] > 0.5
         and dict(fc[year]["markets"]["United States"]["suppliers"])["Finland"] > 0.2 > usa["all_grades_2024"]["origins"]["Finland"]["share"],
         "the United States figures no longer read as the page states"),
        (hcx[year]["leader_share"] > fc[year]["leader_share"] and flows["netherlands_ferrochromium_export_share"] > 0.01, "the note on grades and re-exports has changed"),
        (inputs["united_states"]["recycling_share_2025_pct"] == 21 and st["average_chromium_content"] == 0.17, "a transcribed United States figure has changed"),
        (flows["ore_importer_rank"][2] == "Indonesia" and flows["ferrochromium_importer_rank"][2] == "Indonesia" and flows["ore_importer_rank"][1] == transit
         and flows["ferrochromium_importer_rank"][1] == transit and {"Hong Kong", "Singapore"} <= set(flows["ore_importer_rank"]),
         "the ranking of ore and ferrochromium importers no longer reads as the page states"),
        (among(fc[year]["markets"]["European Union"]["suppliers"], "South Africa") > 0.5 and among(fc[year]["markets"]["European Union"]["suppliers"], "India") < 0.1,
         "the EU's recorded suppliers no longer differ from the OECD's percentages as the page states"),
        (0.785 <= flows["china_ore_from_south_africa"] < 0.795, "China's share of ore imports from South Africa no longer matches the OECD's 79%"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("chromium page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "ferrochromium": alloy, "stainless": stainless, "trade_by_weight": trade,
            "south_africa_series": series, "flows": flows, "contained_chromium_2024": metal, "united_states": usa, "electricity": electricity,
            "company": company, "restrictions": restrictions, "small_chains": small}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_suppliers(trade, year):
    """Share of each market's ferrochromium imports that came from South Africa and from Kazakhstan."""
    left, plot, bar, y = 118, 300, 12, 30
    body = [f'<rect x="{left}" y="6" width="10" height="10" fill="{TEAL}"/><text x="{left + 15}" y="15" fill="{INK}">South Africa</text>'
            f'<rect x="{left + 105}" y="6" width="10" height="10" fill="{NAVY}"/><text x="{left + 120}" y="15" fill="{INK}">Kazakhstan</text>']
    top = y - 4
    for market in MARKETS:
        suppliers = dict(trade["ferrochromium"][year]["markets"][market]["suppliers"])
        body.append(f'<text x="{left - 8}" y="{y + 17}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
        for name, colour in (("South Africa", TEAL), ("Kazakhstan", NAVY)):
            v = suppliers.get(name, 0.0)
            w = max(v * plot, 1.0)
            r = min(3, w / 2)
            d = f"M{left} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{bar - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
            body.append(f'<path d="{d}" fill="{colour}"><title>{escape(market)}: {v:.0%} of ferrochromium imports from {name}</title></path>'
                        f'<text x="{left + w + 6:.1f}" y="{y + 10}" fill="{INK}">{v:.0%}</text>')
            y += bar + 2
        y += 9
    out = [f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of ferrochromium imports from South Africa and from Kazakhstan, by market, {year}" style="{FONT};font-size:12.5px">',
           f'<line x1="{left}" x2="{left}" y1="{top}" y2="{y - 6}" stroke="{RULE}"/>']
    return "".join(out + body) + "</svg>"


def render(inputs, r):
    src = inputs["sources"]
    content = load(CONTENT)
    q = {k: escape(v["text"], quote=False) for k, v in inputs["quotations"].items()}
    year, base = str(r["trade_year"]), str(r["base_year"])
    mine, alloy, trade, flows, metal, usa, small = (r[k] for k in ("mine", "ferrochromium", "trade_by_weight", "flows", "contained_chromium_2024", "united_states", "small_chains"))
    mp, rs, og, fe, cap, a24, a25, cm, st, el, rst, us = (inputs[k] for k in (
        "mine_production", "reserves", "ore_by_grade", "ferrochromium_production_usgs_t", "capacity_2023", "association_2024", "association_2025",
        "company_market_figures", "stainless", "electricity", "restrictions", "united_states"))
    ore, fc, lc, cmx = (trade[k] for k in ("chromium_ore", "ferrochromium", "ferrochromium_low_carbon", "chromium_metal"))

    def among(pairs, name):
        return dict(pairs).get(name, 0.0)

    def names(pairs, n=3):
        return ", ".join(f"{name} {pct(share)}" for name, share in pairs[:n])

    def sa_t(key, market):
        """Tonnes a market imported from South Africa in the trade year (share of the market's imports times its imports)."""
        m = trade[key][year]["markets"][market]
        return among(m["suppliers"], "South Africa") * m["tonnes"]
    five = [m for m in MARKETS if m != "China"]
    more_alloy = [m for m in five if sa_t("ferrochromium", m) > sa_t("chromium_ore", m)]
    if sorted(set(five) - set(more_alloy)) != ["India"]:
        raise SystemExit("chromium: India is no longer the only one of the five markets buying more South African ore than alloy")
    if max(five, key=lambda m: trade["chromium_ore"][year]["markets"][m]["tonnes"]) != "European Union":
        raise SystemExit("chromium: the EU is no longer the largest buyer of ore among the five markets")

    both = lambda pair: f"{pct(pair[0])} to {pct(pair[1])}"  # noqa: E731
    stage_rows = [
        row("Ore reserves", ["2026 edition", "USGS", f'at most {pct(mine["south_africa_reserve_share_at_most"])}', "not listed"], numeric=False),
        row("Ore mined", ["2024", "USGS", pct(mine["south_africa_share_2024"]), f'not named; {pct(mine["china_share_2023"], 1)} in 2023'], numeric=False),
        row("Ore mined", ["2024", "industry association, as published by the OECD", pct(a24["chrome_ore_shares"]["South Africa"]), "not named"], numeric=False),
        row("Ore exported, by weight", [year, "customs records", both(flows["south_africa_ore_share"]), pct(flows["china_ore_export_share"], 1)], numeric=False),
        row("Ore imported, by weight", [year, "customs records", "not applicable", both(flows["china_ore_import_share"])], numeric=False),
        row("Ferrochromium capacity", ["2023", "USGS", pct(alloy["capacity_share_2023"]["South Africa"]), pct(alloy["capacity_share_2023"]["China"])], numeric=False),
        row("Ferrochromium made", ["2023", "USGS", pct(alloy["share_2023"]["South Africa"]), pct(alloy["share_2023"]["China"])], numeric=False),
        row("Ferrochromium made", ["2024", "industry association, as published by the OECD", f'{pct(a24["ferrochrome_shares"]["South Africa and Zimbabwe"])} with Zimbabwe',
                                   pct(a24["ferrochrome_shares"]["China"])], numeric=False),
        row("Ferrochromium made", ["2025", "industry association, regions added here", f'{pct(alloy["association_2025_south_africa_zimbabwe_share"])} with Zimbabwe',
                                   pct(alloy["association_2025_china_share"])], numeric=False),
        row("Ferrochromium made", ["2025", "company report, citing a consultancy", pct(alloy["company_south_africa_share"]["2025"]), f'about {pct(alloy["company_china_share_2025"])}'], numeric=False),
        row("Ferrochromium exported, by weight", [year, "customs records", both(flows["south_africa_ferrochromium_share"]), pct(flows["china_ferrochromium_export_share"])], numeric=False),
        row("Ferrochromium imported, by weight", [year, "customs records", "not applicable", both(flows["china_ferrochromium_import_share"])], numeric=False),
        row("Stainless steel melted", ["2024", "industry association", "not given", pct(r["stainless"]["china_share"]["2024"])], numeric=False),
    ]
    series_rows = []
    for y, s in r["south_africa_series"].items():
        o, f = s["chromium_ore"], s["ferrochromium"]
        series_rows.append(row(y, [mt(o["south_africa_exports"]), mt(o["south_africa_to_china"]), mt(o["south_africa_to_transit_country"]), mt(o["china_imports"]),
                                   mt(f["south_africa_exports"]), mt(f["south_africa_to_transit_country"])]))
    ferro_rows = [row(c, [f"{fe[c][0] / 1e6:.2f}", f"{fe[c][-1] / 1e6:.2f}", pct(alloy["share_2023"][c]), f'{alloy["change_2019_2023"][c]:+.0%}']) for c in FE_TABLE]
    ferro_rows.append(row("Other countries", [f'{alloy["other_2019_t"] / 1e6:.2f}', f'{alloy["other_2023_t"] / 1e6:.2f}', pct(alloy["other_2023_t"] / fe["World"][-1]), ""]))
    ferro_rows.append(row("World", [f'{fe["World"][0] / 1e6:.1f}', f'{fe["World"][-1] / 1e6:.1f}', "100%", f'{fe["World"][-1] / fe["World"][0] - 1:+.0%}']))

    def supplier_rows(key):
        out = []
        for m in MARKETS:
            now, then = trade[key][year]["markets"][m], trade[key][base]["markets"][m]
            out.append(row(m, [f'{now["tonnes"] / 1000:,.0f}', names(now["suppliers"]), f'{then["tonnes"] / 1000:,.0f}', names(then["suppliers"])]))
        return out

    content_rows = []
    for i in range(4):
        a, d = metal["all_recorded_flows"]["exporters"][i], metal["without_transit_country"]["exporters"][i]
        content_rows.append(row(a["name"], [pct(a["content"]), pct(a["gross_share"]), span(a["contained_share"], pct), pct(d["gross_share"]), span(d["contained_share"], pct)]))
    tariff_rows = [row(t["label"], [f'{t["c_per_kwh"]:g}', f'{t["modelled_rand_per_tonne"]:,.0f}']) for t in r["electricity"]["tariffs"]]
    restriction_rows = [row(k, [f"{v[0]:.1f}", pct(v[1], 1), v[2]]) for k, v in rst["ore"].items()]
    restriction_fe_rows = [row(k, [f"{v[0]:.1f}", pct(v[1], 1), v[2]]) for k, v in rst["ferrochromium"].items()]
    timeline_rows = [f'<tr><th scope="row">{escape(e["date"])}</th><td>{escape(e["place"])}</td><td>{escape(e["event"])}</td><td>{link(src, e["source"], "Source")}</td></tr>'
                     for e in inputs["policy_timeline"]]
    small_rows = [row(trade[k]["label"], [f'{small[k]["world_tonnes"] / 1000:,.0f}', f'{small[k]["leader"]} {pct(small[k]["leader_share"])}',
                                           f'{small[k]["second"][0]} {pct(small[k]["second"][1])}',
                                           f'{small[k]["leader_base_year"]} {pct(small[k]["leader_share_base_year"])}']) for k in SMALL]
    chem_rows = [row(k, [f"{v:g}%"]) for k, v in inputs["chemicals_use_shares"]["rows"].items()]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    sa_a, kz_a = metal["all_recorded_flows"]["exporters"][0], metal["all_recorded_flows"]["exporters"][1]
    sa_d, kz_d = metal["without_transit_country"]["exporters"][0], metal["without_transit_country"]["exporters"][1]
    hc = content["codes"]["720241"]["origins"]
    grades = content["ferrochromium_grades_icda"]
    us24, us25 = usa["all_grades_2024"], usa["all_grades_2025"]
    eu_fc, jp_fc, cn_fc = (fc[year]["markets"][m] for m in ("European Union", "Japan", "China"))
    cmi = cm["attributable_ferrochrome_production_kt"]
    tariffs = r["electricity"]["tariffs"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base, "value_year": tyear,
        "stage_rows": "\n".join(stage_rows), "series_rows": "\n".join(series_rows), "ferro_rows": "\n".join(ferro_rows),
        "fc_supplier_rows": "\n".join(supplier_rows("ferrochromium")), "ore_supplier_rows": "\n".join(supplier_rows("chromium_ore")),
        "content_rows": "\n".join(content_rows), "tariff_rows": "\n".join(tariff_rows), "restriction_rows": "\n".join(restriction_rows),
        "restriction_fe_rows": "\n".join(restriction_fe_rows), "timeline_rows": "\n".join(timeline_rows), "small_rows": "\n".join(small_rows),
        "chem_rows": "\n".join(chem_rows), "trade_rows": "\n".join(trade_rows), "chart_suppliers": chart_suppliers(trade, year),
        # mining and ore
        "sa_mine": pct(mine["south_africa_share_2024"]), "sa_mine_t": f'{mp["y2024"]["South Africa"] / 1000:.1f}', "world_mine_t": f'{mp["world_2024"] / 1000:.1f}',
        "sa_mine_2025": pct(mine["south_africa_share_2025_estimate"]), "tr_mine_t": f'{mp["y2024"]["Turkey"] / 1000:.1f}', "kz_mine_t": f'{mp["y2024"]["Kazakhstan"] / 1000:.1f}',
        "in_mine_t": f'{mp["y2024"]["India"] / 1000:.1f}', "sa_mine_prev_t": f'{mp["previous_edition_for_2024"]["South Africa"] / 1000:.1f}',
        "sa_mine_assoc": pct(a24["chrome_ore_shares"]["South Africa"]), "sa_mine_assoc_2025": pct(alloy["association_2025_south_africa_ore_share"]),
        "assoc_ore_total_2025": f'{alloy["association_2025_ore_total_kt"] / 1000:.0f}', "sa_ore_assoc_2025_t": f'{a25["chrome_ore_kt"]["South Africa"] / 1000:.1f}',
        "sa_ore_assoc_2024_t": f'{alloy["association_2024_south_africa_ore_kt_implied"] / 1000:.1f}', "sa_ore_assoc_change": f'{a25["chrome_ore_change_south_africa_pct"]:g}',
        "sa_reserve": pct(mine["south_africa_reserve_share_at_most"]), "sa_reserve_t": f'{rs["ore_kt"]["South Africa"] / 1000:,.0f}', "world_reserve_t": f'{rs["world_ore_kt_at_least"] / 1000:,.0f}',
        "kz_reserve_t": f'{rs["ore_kt"]["Kazakhstan"] / 1000:,.0f}', "zw_reserve_t": f'{rs["ore_kt"]["Zimbabwe"] / 1000:,.0f}',
        "sa_low_grade": pct(mine["south_africa_share_below_44_per_cent_2023"]), "sa_2023_t": mt(og["south_africa_2023_t"]["total"]),
        "ug2_t": mt(og["icda_2025_t"]["South Africa, by-product of platinum mining (UG2)"]), "ug2_sa_share": pct(mine["ug2_share_of_south_africa_2025"]),
        "ug2_world_share": pct(mine["ug2_share_of_world_2025"]), "assoc_chart_sa_t": mt(mine["association_chart_south_africa_2025_t"]),
        "us_ore_t": f'{usa["ore_2024_t"] / 1000:,.0f}', "us_ore_high": pct(usa["ore_2024_share_46_or_more"]), "us_ore_baci_t": f'{usa["baci_ore_2024_t"] / 1000:,.0f}',
        # ore trade
        "sa_ore_x": pct(ore[year]["leader_share"]), "sa_ore_x_direct": pct(flows["south_africa_ore_share"][0]), "sa_ore_x_oecd": pct(rst["ore"]["South Africa"][1]),
        "cn_ore_m": pct(flows["china_ore_import_share"][0]), "cn_ore_m_direct": pct(flows["china_ore_import_share"][1]), "cn_ore_t": mt(flows["china_ore_imports_t"]),
        "cn_ore_from_sa": pct(flows["china_ore_from_south_africa"]), "moz_ore_t": mt(flows["ore_to_transit_t"]), "moz_fc_t": mt(flows["ferrochromium_to_transit_t"], 2),
        "sa_ore_baci_t": mt(flows["south_africa_ore_exports_t"]), "sa_ore_direct_t": mt(flows["south_africa_ore_exports_without_transit_t"]),
        "sa_ore_oecd_t": f'{rst["ore"]["South Africa"][0]:.1f}', "sa_ore_sars_2025_t": f'{cm["south_africa_ore_exports_2025_mt"]:.1f}',
        "sa_ore_sars_change": cm["south_africa_ore_exports_2025_change_pct"], "sa_ore_sars_2024_t": f'{alloy["company_south_africa_ore_exports_2024_mt_implied"]:.1f}',
        "cn_from_sa_cru_2024": f'{cm["china_ore_imports_from_south_africa_mt"]["2024"]:.1f}', "cn_from_sa_cru_2025": f'{cm["china_ore_imports_from_south_africa_mt"]["2025"]:.1f}',
        "cn_share_sars_2026": cm["china_share_of_south_african_ore_exports_2026_to_may_pct"], "world_ore_t": mt(ore[year]["world_tonnes"]),
        "world_ore_direct_t": mt(ore[year]["without_transit"]["world_tonnes"]), "world_ore_oecd_t": f'{r["restrictions"]["ore_world_exports_mt_implied"]:.1f}',
        "in_ore_sa_t": f'{sa_t("chromium_ore", "India") / 1000:,.0f}', "in_fc_sa_t": f'{sa_t("ferrochromium", "India") / 1000:,.0f}',
        "eu_ore_sa_t": f'{sa_t("chromium_ore", "European Union") / 1000:,.0f}', "eu_fc_sa_t": f'{sa_t("ferrochromium", "European Union") / 1000:,.0f}',
        "eu_ore_tr": pct(among(ore[year]["markets"]["European Union"]["suppliers"], "Turkey")), "eu_ore_t": f'{ore[year]["markets"]["European Union"]["tonnes"] / 1000:,.0f}',
        # ferrochromium
        "cn_fe_2023": pct(alloy["share_2023"]["China"]), "cn_fe_2019": pct(alloy["share_2019"]["China"]), "sa_fe_2023": pct(alloy["share_2023"]["South Africa"]),
        "sa_fe_2019": pct(alloy["share_2019"]["South Africa"]), "cn_fe_2024": pct(a24["ferrochrome_shares"]["China"]), "world_fe_2024": a24["ferrochrome_world_mt"],
        "cn_fe_2024_t": mt(alloy["association_2024_china_t"]), "sazw_fe_2024": pct(a24["ferrochrome_shares"]["South Africa and Zimbabwe"]),
        "sazw_fe_2024_t": mt(alloy["association_2024_south_africa_zimbabwe_t"]), "cn_fe_2025": pct(alloy["association_2025_china_share"]),
        "sazw_fe_2025": pct(alloy["association_2025_south_africa_zimbabwe_share"]), "sazw_fe_2025_t": f'{a25["ferrochrome_kt"]["South Africa and Zimbabwe"] / 1000:.1f}',
        "assoc_fe_total_2025": f'{alloy["association_2025_total_kt"] / 1000:.1f}', "sazw_change": a25["ferrochrome_change"]["South Africa and Zimbabwe"].replace("-", "").replace("%", ""),
        "cn_change": a25["ferrochrome_change"]["China"].replace("+", "").replace("%", ""), "lc_share_2025": pct(alloy["association_2025_low_carbon_share"]),
        "lc_2025_kt": f'{a25["ferrochrome_by_grade_kt"]["Low carbon"]:,}', "cru_world_2024": cm["world_ferrochrome_mt"]["2024"], "cru_world_2025": cm["world_ferrochrome_mt"]["2025"],
        "cru_sa_2024": cm["south_africa_ferrochrome_mt"]["2024"], "cru_sa_2025": cm["south_africa_ferrochrome_mt"]["2025"], "cru_sa_share_2024": pct(alloy["company_south_africa_share"]["2024"]),
        "cru_sa_share_2025": pct(alloy["company_south_africa_share"]["2025"]), "cru_cn_2025": cm["china_ferrochrome_2025_mt"], "cru_cn_share_2025": pct(alloy["company_china_share_2025"]),
        "kz_change": f'{-alloy["change_2019_2023"]["Kazakhstan"]:.0%}', "cn_change_1923": f'{alloy["change_2019_2023"]["China"]:.0%}', "kz_2019": f'{fe["Kazakhstan"][0] / 1e6:.2f}', "kz_2023": f'{fe["Kazakhstan"][-1] / 1e6:.2f}',
        "cn_2019": f'{fe["China"][0] / 1e6:.2f}', "cn_2023": f'{fe["China"][-1] / 1e6:.2f}', "sa_2019": f'{fe["South Africa"][0] / 1e6:.2f}', "sa_2023": f'{fe["South Africa"][-1] / 1e6:.2f}',
        "sa_2022": f'{fe["South Africa"][3] / 1e6:.1f}', "cap_world": f'{cap["ferrochromium_kt_gross"]["World"] / 1000:.1f}', "cap_use_world": pct(alloy["capacity_use_2023"]["World"]),
        "cap_use_cn": pct(alloy["capacity_use_2023"]["China"]), "cap_use_sa": pct(alloy["capacity_use_2023"]["South Africa"]), "cap_cn": f'{cap["ferrochromium_kt_gross"]["China"] / 1000:.1f}',
        "cap_sa": f'{cap["ferrochromium_kt_gross"]["South Africa"] / 1000:.1f}',
        "sa_fc_x": pct(fc[year]["leader_share"]), "sa_fc_x_direct": pct(flows["south_africa_ferrochromium_share"][0]), "sa_fc_x_oecd": pct(rst["ferrochromium"]["South Africa"][1], 1),
        "kz_fc_x": pct(flows["kazakhstan_ferrochromium_share"][0]), "kz_fc_x_direct": pct(flows["kazakhstan_ferrochromium_share"][1]),
        "world_fc_t": mt(fc[year]["world_tonnes"]), "world_fc_direct_t": mt(fc[year]["without_transit"]["world_tonnes"]),
        "world_fc_oecd_t": f'{r["restrictions"]["ferrochromium_world_exports_mt_implied"]:.1f}', "sa_fc_oecd_t": f'{rst["ferrochromium"]["South Africa"][0]:.1f}',
        "cn_fc_m_t": mt(flows["china_ferrochromium_imports_t"]), "cn_fc_m": both(flows["china_ferrochromium_import_share"]), "cn_fc_x_t": f'{flows["china_ferrochromium_exports_t"] / 1000:,.0f}',
        "cn_avail_t": mt(flows["modelled_china_ferrochromium_available_t"]), "cn_avail_share": pct(flows["modelled_china_share_of_world_output"]),
        "cn_stainless_2024": pct(r["stainless"]["china_share"]["2024"]), "cn_stainless_2025": pct(r["stainless"]["china_share"]["2025"]),
        "stainless_2024": f'{st["world_kt"]["2024"] / 1000:.1f}', "stainless_2025": f'{st["world_kt"]["2025"] / 1000:.1f}', "cn_stainless_2024_t": f'{st["china_kt"]["2024"] / 1000:.1f}',
        "jp_kz": pct(among(jp_fc["suppliers"], "Kazakhstan")), "jp_sa": pct(among(jp_fc["suppliers"], "South Africa")), "eu_sa": pct(among(eu_fc["suppliers"], "South Africa")),
        "cn_sa": pct(among(cn_fc["suppliers"], "South Africa")), "eu_kz": pct(among(eu_fc["suppliers"], "Kazakhstan")),
        "eu_zw": pct(among(eu_fc["suppliers"], "Zimbabwe")), "eu_in": pct(among(eu_fc["suppliers"], "India")),
        "id_ore_t": mt(flows["indonesia_ore_t"]), "id_fc_t": f'{flows["indonesia_ferrochromium_t"] / 1000:,.0f}',
        "id_fe_2023": f'{fe["Indonesia"][-1] / 1e6:.1f}', "moz_ore_m": pct(among(ore[year]["importers"], flows["transit_country"])), "cn_kz": pct(among(cn_fc["suppliers"], "Kazakhstan")),
        "cn_kz_base": pct(among(fc[base]["markets"]["China"]["suppliers"], "Kazakhstan")), "eu_fc_t": f'{eu_fc["tonnes"] / 1000:,.0f}',
        "lc_world_t": f'{lc[year]["world_tonnes"] / 1000:,.0f}', "lc_leader": lc[year]["leader"], "lc_leader_share": pct(lc[year]["leader_share"]),
        "lc_leader_base": lc[base]["leader"], "lc_leader_share_base": pct(lc[base]["leader_share"]), "lc_ru_now": pct(among(lc[year]["exporters"], "Russia")),
        "lc_eu_ru_base": pct(among(lc[base]["markets"]["European Union"]["suppliers"], "Russia")), "lc_eu_ru_now": pct(among(lc[year]["markets"]["European Union"]["suppliers"], "Russia")),
        "lc_cn_now": pct(among(lc[year]["exporters"], "China")), "nl_fc": pct(flows["netherlands_ferrochromium_export_share"], 1),
        "us_sa_baci": pct(among(fc[year]["markets"]["United States"]["suppliers"], "South Africa")), "us_fi_baci": pct(among(fc[year]["markets"]["United States"]["suppliers"], "Finland")),
        "us_fc_baci_t": f'{usa["baci_ferrochromium_2024_t"] / 1000:,.0f}', "us_fc_census_t": f'{us24["total_t"] / 1000:,.0f}', "us_sa_census": pct(us24["origins"]["South Africa"]["share"]),
        "us_kz_census": pct(us24["origins"]["Kazakhstan"]["share"]), "us_fi_census": pct(us24["origins"]["Finland"]["share"]),
        "us_sa_2024_t": f'{usa["south_africa_high_carbon_t"]["2024"] / 1000:,.0f}', "us_sa_2025_t": f'{usa["south_africa_high_carbon_t"]["2025"] / 1000:,.0f}',
        "us_sa_change": f'{-usa["south_africa_change_2025"]:.0%}', "us_sa_census_2025": pct(us25["origins"]["South Africa"]["share"]),
        # contained chromium
        "c_sa_grade": pct(sa_a["content"]), "c_kz_grade": pct(kz_a["content"]), "c_sa_gross": pct(sa_a["gross_share"]), "c_sa_cont": span(sa_a["contained_share"], pct),
        "c_kz_gross": pct(kz_a["gross_share"]), "c_kz_cont": span(kz_a["contained_share"], pct), "c_sa_gross_d": pct(sa_d["gross_share"]), "c_sa_cont_d": span(sa_d["contained_share"], pct),
        "c_kz_gross_d": pct(kz_d["gross_share"]), "c_kz_cont_d": span(kz_d["contained_share"], pct), "c_measured": pct(metal["all_recorded_flows"]["share_of_tonnage_with_measured_content"]),
        "c_sa_sample": pct(metal["us_sample_share_of_exports"]["South Africa"]), "c_kz_sample": pct(metal["us_sample_share_of_exports"]["Kazakhstan"]),
        "c_fi_grade": pct(hc["Finland"]["content"]), "c_zw_grade": pct(hc["Zimbabwe"]["content"]), "c_in_grade": pct(hc["India"]["content"]),
        "g_charge": f'{grades["charge_chrome"][0]:.0%} to {grades["charge_chrome"][1]:.0%}', "g_hc": f'{grades["high_carbon"][0]:.0%} to {grades["high_carbon"][1]:.0%}',
        "c_cr_t": span(metal["all_recorded_flows"]["contained_t"], lambda v: f"{v / 1e6:.1f}"),
        # electricity
        "el_low": pct(el["share_of_cost_low"]), "el_high": pct(el["share_of_cost_high"]), "el_old": pct(el["old_page_share"]), "el_kwh": f'{el["kwh_per_tonne"]:,}', "el_other_alloys": " and ".join([", ".join(f"{v:,} kWh for {k}" for k, v in list(el["kwh_per_tonne_other_alloys"].items())[:-1]), "{1:,} kWh for {0}".format(*list(el["kwh_per_tonne_other_alloys"].items())[-1])]),
        "el_947": el["tariff_increase_since_2005_pct"], "el_std": el["standard_tariff_2023_24"], "el_npa": f'{tariffs[1]["c_per_kwh"]:g}', "el_relief": f'{tariffs[2]["c_per_kwh"]:g}',
        "el_62": f'{tariffs[3]["c_per_kwh"]:g}', "el_cut_jan": pct(r["electricity"]["reduction_january_2026"]), "el_cut_total": pct(r["electricity"]["reduction_from_agreement_tariff"]),
        "el_r_npa": f'{tariffs[1]["modelled_rand_per_tonne"]:,.0f}', "el_r_62": f'{tariffs[3]["modelled_rand_per_tonne"]:,.0f}',
        "el_years_samancor": el["agreement_years"]["Samancor Chrome"], "el_years_venture": el["agreement_years"]["Glencore-Merafe Chrome Venture"],
        "co_2024": cmi["2024"], "co_2025": cmi["2025"], "co_change": f'{-r["company"]["change_2025"]:.0%}', "co_h1_2026": cmi["first_half_2026"], "co_h1_2025": cmi["first_half_2025"],
        "co_9m_2026": cmi["nine_months_2026"], "co_9m_2025": cmi["nine_months_2025"], "co_capacity": cm["venture_capacity_mt"],
        # restrictions
        "rst_share": pct(r["restrictions"]["restricted_share_of_ore_exports"]),
        # stainless, small chains, recycling
        "cr_avg": pct(st["average_chromium_content"]), "cr_in_stainless": mt(st["world_chromium_in_stainless_2023_t"]), "fc_per_1000": st["ferrochrome_per_1000_t_stainless"],
        "eu_tornio": inputs["european_union"]["tornio_share_of_eu_demand_pct"],
        "fi_2023": f'{fe["Finland"][-1] / 1e6:.2f}',
        "metal_cap": cap["metal_kt_chromium"]["World"], "metal_cap_cn": pct(small["chromium_metal"]["capacity_china_share"]), "metal_t": f'{small["chromium_metal"]["world_tonnes"] / 1000:,.0f}',
        "metal_cn": pct(small["chromium_metal"]["leader_share"]), "metal_cn_base": pct(small["chromium_metal"]["china_share_base_year"]),
        "metal_ru_base": pct(small["chromium_metal"]["leader_share_base_year"]), "metal_ru": pct(among(cmx[year]["exporters"], "Russia")),
        "metal_us_take": pct(small["chromium_metal"]["us_share_of_world_imports"]), "metal_us_cn_base": pct(small["chromium_metal"]["us_from_china"][0]),
        "metal_us_cn": pct(small["chromium_metal"]["us_from_china"][1]), "metal_vs_fc": pct(small["chromium_metal"]["share_of_ferrochromium_tonnage"], 1),
        "chem_cap": cap["chemicals_kt_chromium"]["World"], "chem_cap_cn": pct(small["chemicals_capacity_china_share"]),
        "scrap_t": mt(trade["stainless_scrap"][year]["world_tonnes"]), "us_recycling": us["recycling_share_2025_pct"], "us_reliance": us["net_import_reliance_pct"]["2025"],
        "us_steel_share": us["steelmaking_share_of_consumption_2023_pct"], "us_world_ore": us["share_of_world_ore_consumed_pct"],
        "us_src_fc": escape(us["import_sources_2021_24"]["Ferrochromium"]), "us_src_metal": escape(us["import_sources_2021_24"]["Chromium metal"]),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: v for k, v in q.items()})
    labels = {"mcs_chromium": "USGS, chromium, 2026 edition", "mcs2025_chromium": "USGS, chromium, 2025 edition", "myb_chromium": "USGS Minerals Yearbook 2023, chromium",
              "oecd_raw": "OECD, report on steelmaking raw materials, 2025 edition", "icda_market": "International Chromium Development Association, market insights",
              "icda_ore": "International Chromium Development Association, chrome ore", "icda_ferrochrome": "International Chromium Development Association, ferrochrome",
              "icda_metal": "International Chromium Development Association, chrome metal", "icda_chemicals": "International Chromium Development Association, chrome chemicals",
              "icda_foundry": "International Chromium Development Association, foundry sand", "icda_applications": "International Chromium Development Association, applications",
              "icda_recycling": "International Chromium Development Association, June 2023", "worldstainless_2024": "worldstainless, production in 2024",
              "worldstainless_2025": "worldstainless, production in 2025", "worldstainless_intro": "worldstainless, introduction to stainless steels",
              "nersa_2023": "South African energy regulator, decision of 26 October 2023", "nersa_2024": "South African energy regulator, decision of 28 March 2024",
              "nersa_2025": "South African energy regulator, decision of 21 July 2025", "nersa_jan2026": "South African energy regulator, 30 January 2026",
              "nersa_may2026": "South African energy regulator, 29 May 2026", "eskom_apr2026": "Eskom, 10 April 2026", "merafe_ir2025": "Merafe Resources, Integrated Annual Report 2025",
              "merafe_interim2026": "Merafe Resources, interim results, August 2026", "merafe_nov2026": "Merafe Resources, production report, 3 November 2026",
              "cabinet_2025": "South African Cabinet statement, 26 June 2025", "gazette_2025": "South African Government Gazette, Notice 6712, 3 October 2025",
              "itac_notices": "South African trade commission, list of gazette notices", "india_dgft": "India, Notification 13/2023, 22 June 2023",
              "maputo_2023": "Maputo Port Development Company, 16 January 2024", "census": "US Census Bureau, import records by tariff line", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    eu_v, eu_r = EUROPE
    values.update(eu_v)
    values["date"] = PUBLISHED
    values["eu_fc_comext"] = f'{(eu_r["lines"]["fecr_hc"]["2024"]["kg"] + eu_r["lines"]["fecr_lc"]["2024"]["kg"]) / 1e6:,.0f}'
    values["eu_last_month"] = month_name(eu_r["meta"]["last_month"])
    values["n_links"] = str(eu_r["links"]["all"])
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


PUBLISHED = "2026-12-16"
EUROPE = None


def month_name(ym):
    y, m = ym.split("-")
    return ("January February March April May June July August September October November December".split()[int(m) - 1]) + " " + y


def build():
    global EUROPE
    inputs = load(INPUTS)
    results = evaluate(inputs)
    EUROPE = chain_europe.run()
    eu = EUROPE[1]
    el, a24, flows = inputs["electricity"], inputs["association_2024"], results["flows"]
    data = {
        "title": "Chromium chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Stainless steel", "stage": "Ferrochrome smelting", "mechanism": "thermodynamic",
            "physics": (f'Smelting takes about {el["kwh_per_tonne"]:,} kWh per tonne of alloy (figure cited by the South African energy regulator); '
                        f'a consultation question of the same regulator states electricity at {pct(el["share_of_cost_low"])} to {pct(el["share_of_cost_high"])} '
                        f'of production cost in South Africa. USGS: chromium has no substitute in stainless steel'),
            "holder": "China · South Africa",
            "share": (f'China {pct(a24["ferrochrome_shares"]["China"])} of ferrochromium output (2024, industry association) and {pct(results["ferrochromium"]["share_2023"]["China"])} '
                      f'(2023, USGS); South Africa {pct(results["mine"]["south_africa_share_2024"])} of ore mined (2024, USGS) and '
                      f'{pct(flows["south_africa_ore_share"][0])} to {pct(flows["south_africa_ore_share"][1])} of ore traded (2024, by weight, '
                      f'without and with the tonnage recorded as shipped to Mozambique)'),
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "content_inputs": load(CONTENT),
        "results": results,
        "three_layers": eu["three_layers"],
        "europe": {"comext_updated": eu["meta"]["comext_updated"], "comext_updated_ferrochromium_and_ore_imports": eu["meta"]["comext_updated_ferrochromium_and_ore_imports"],
                   "imports_2025": {k: {"kg": v["2025"]["kg"], "eur": v["2025"]["eur"], "export_kg": v["2025"]["export_kg"],
                                        "top": [[o, x[0], x[1]] for o, x in v["2025"]["top"]]} for k, v in eu["lines"].items()},
                   "ferrochromium": eu["fecr"], "ferrochromium_balance": eu["fecr_balance"], "prodcom": eu["prodcom"],
                   "chromium_in_materials_t": {k: {x: v[x] for x in ("kg", "low_t", "central_t", "high_t")} for k, v in eu["material_cr"].items()},
                   "chromium_in_materials_total_t": eu["material_cr_total"],
                   "chromium_in_high_carbon_ferrochromium": {k: v for k, v in eu["hc_cr"].items() if k != "rows"},
                   "chromium_in_goods_t": {k: {x: v[x] for x in ("kg", "low_t", "high_t", "central_t", "scenarios_t", "scenario_class_t", "band_low_t", "band_high_t") if x in v}
                                           for k, v in eu["goods"].items() if isinstance(v, dict) and "kg" in v},
                   "stainless_origins": eu["goods"]["steel_origins"], "links": eu["links"], "quarters_high_carbon": eu["quarters"],
                   "south_african_high_carbon": eu["sa_hc"], "grade_signal": eu["grade_signal"], "label": "Modelled where content is estimated"},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote chromium_chain.json and chromium-chain.html: South Africa %s of ore mined, China %s of ferrochromium (2024), electricity %s to %s of cost"
          % (pct(results["mine"]["south_africa_share_2024"]), pct(a24["ferrochrome_shares"]["China"]), pct(el["share_of_cost_low"]), pct(el["share_of_cost_high"])))


if __name__ == "__main__":
    build()
