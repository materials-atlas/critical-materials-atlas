"""Build the static nickel study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed on 26 Nov 2026 and checked against the saved sources on 28 Nov 2026), article.html.in,
out/nickel_tonnage.json (trade by weight and each market's suppliers, written by extract_trade.py),
out/nickel_trade.json (trade by value, written by extract_baci.py) and, for one paragraph and one consistency
check, ../steel-alloys-chain/out/steel_chain.json. No network access. Run from the repository root:
    python nickel-chain/record_nickel.py
"""
from __future__ import annotations

from collections import defaultdict
import csv
from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TONNAGE = HERE / "out" / "nickel_tonnage.json"
TRADE = HERE / "out" / "nickel_trade.json"
STEEL = HERE.parent / "steel-alloys-chain" / "out" / "steel_chain.json"
OUT = HERE / "out" / "nickel_chain.json"
ARTICLE = HERE / "nickel-chain.html"

TITLE = "Indonesia mined 62% of nickel in 2024 and leads the export of four intermediate forms, mostly to China; refined metal has many exporters"
DECK = ("In 2024 Indonesia supplied 93% of traded ferronickel and nickel pig iron, 75% of other nickel intermediates and 53% of "
        "nickel matte, and most of each went to China. The largest exporter of refined nickel metal, Norway, had 16% of that trade. "
        "Indonesia's mine output fell by four-fifths after its 2014 ban on ore exports and passed the 2013 level in 2019.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
STAGES = ("ore", "ferronickel", "matte", "intermediates", "sulphate", "metal", "alloy")   # rows of the exposure table
FORMS = ("ferronickel", "matte", "intermediates", "sulphate")                               # the forms Indonesia leads
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 1000          # a market importing less than this many tonnes of a form is shown as such, without shares
WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
NAVY, TEAL, AMBER, INK, MUT, RULE = "#15323a", "#0e7c74", "#b7791f", "#1a1f24", "#667179", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
# years in which Indonesia allowed some export of nickel ore (2017 to 2019: ore below 1.7% nickel only)
EXPORT_YEARS = (2010, 2011, 2012, 2013, 2017, 2018, 2019)
CODES = {  # what each customs category holds, in the order of the chain
    "ore": "Wet ore, by gross weight, so tonnage is far above nickel content.",
    "ferronickel": "Headed “Ferro-nickel”: ferro-alloys with more than 10% of nickel and other such elements, so most nickel pig iron. Class 2, for stainless steel.",
    "matte": "A smelter product of nickel and sulphur, refined elsewhere into metal or sulphate.",
    "intermediates": "Oxide sinter and “other intermediate products of nickel metallurgy”. The trade record suggests mixed hydroxide precipitate is recorded here (see text).",
    "sulphate": "The chemical used for battery cathodes and plating.",
    "metal": "At least 99% nickel plus cobalt. Roughly the Class 1 metal.",
    "alloy": "Nickel alloys in unwrought form.",
    "oxides": "Nickel oxides and hydroxides as chemicals.",
    "scrap": "Nickel waste and scrap. Stainless steel scrap, the main form of recycled nickel, is recorded under steel scrap.",
}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    """A share in a table cell: one decimal below 1%, so that a small share is not printed as 0% or 1%."""
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def kt(x):
    return f"{x / 1000:,.0f}"


def mt(x, places=1):
    return f"{x / 1e6:.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def named(record, name):
    """A country's exact share of world exports or imports, stored by the extractor whatever its rank."""
    return record["named"][name]


def evaluate(inputs):
    mp = inputs["mine_production"]
    for year in ("2024", "2025"):
        if abs(sum(mp[f"rows_{year}"].values()) / mp[f"world_{year}"] - 1) > 0.01:
            raise SystemExit(f"nickel: the {year} country rows do not add to the published world total")
    rows24, rows25 = mp["rows_2024"], mp["rows_2025"]
    ranked = sorted((k for k in rows24 if k != "Other countries"), key=rows24.get, reverse=True)
    m23 = inputs["mine_2023"]
    mine = {"leader": ranked[0], "leader_share_2024": rows24[ranked[0]] / mp["world_2024"], "leader_share_2025": rows25["Indonesia"] / mp["world_2025"],
            "second": ranked[1], "second_share_2024": rows24[ranked[1]] / mp["world_2024"],
            "outside_indonesia": {"2023": m23["world"] - m23["rows"]["Indonesia"], "2024": mp["world_2024"] - rows24["Indonesia"],
                                  "2025": mp["world_2025"] - rows25["Indonesia"]},
            "first_estimate_share_2024": inputs["first_estimates_mcs2025"]["rows_2024"]["Indonesia"] / inputs["first_estimates_mcs2025"]["world_2024"],
            "reserve_share_at_most": mp["reserves"]["Indonesia"] / mp["reserves"]["World, more than"]}

    ser = inputs["indonesia_mine_series"]
    series = {int(y): {"indonesia": r["indonesia"], "world": r["world"], "share": r["indonesia"] / r["world"], "estimate": r.get("estimate", False)}
              for y, r in ser["rows"].items()}
    level_2013 = series[2013]["indonesia"]
    history = {"share_2000": ser["year_2000"]["indonesia"] / ser["year_2000"]["world"], "share_2013": series[2013]["share"],
               "fall_2013_2014": 1 - series[2014]["indonesia"] / level_2013,
               "lowest_share_year": min(series, key=lambda y: series[y]["share"]),
               "first_year_above_2013": next(y for y in sorted(series) if y > 2013 and series[y]["indonesia"] >= level_2013),
               "philippines_2013": ser["philippines_2013"]}
    history["lowest_share"] = series[history["lowest_share_year"]]["share"]

    ot = inputs["ore_types"]
    ore_types = {"laterite_share_2014": ot["2014"]["laterite"] / ot["2014"]["world"], "laterite_share_2023": ot["2023"]["laterite"] / ot["2023"]["world"],
                 "sulfide_share_2014": ot["2014"]["sulfide"] / ot["2014"]["world"], "sulfide_share_2023": ot["2023"]["sulfide"] / ot["2023"]["world"],
                 "undifferentiated_share_2023": ot["2023"]["undifferentiated"] / ot["2023"]["world"]}

    pp, im = inputs["primary_production"], inputs["intermediates_2023"]
    ip = inputs["indonesia_products"]
    last = len(ip["years"]) - 1
    id_2024 = ip["rows"]["Ferronickel and nickel pig iron"][last] + ip["rows"]["Ferronickel, listed separately"][last]
    primary = {"indonesia_share": {y: pp[y]["indonesia"] / pp[y]["world"] for y in ("2013", "2015", "2019", "2023")},
               "china_share_2023": pp["2023"]["china"] / pp["2023"]["world"],
               "metal_share": {y: pp[y]["metal"] / pp[y]["world"] for y in ("2014", "2023")},
               "ferronickel_share": {y: pp[y]["ferronickel_and_npi"] / pp[y]["world"] for y in ("2014", "2023")},
               "chemicals_share": {y: pp[y]["chemicals"] / pp[y]["world"] for y in ("2014", "2023")},
               "indonesia_alloy_2024": id_2024,
               "indonesia_alloy_over_mine_2024": id_2024 / rows24["Indonesia"],
               "npi_grade_2024": ip["rows"]["Ferronickel and nickel pig iron"][last] / ip["rows"]["Ferronickel and nickel pig iron, gross weight"][last],
               # Modelled: nickel in Indonesian matte and hydroxide made for export, counted in Indonesia instead of where it is finished
               "modelled_share_with_intermediates_2023": (pp["2023"]["indonesia"] + im["indonesia_matte"] + im["indonesia_hydroxide"]) / pp["2023"]["world"],
               "indonesia_matte_share_2023": im["indonesia_matte"] / im["world_matte"]}

    sm = inputs["smelters"]
    listed = sum(r["capacity"] for r in sm["rows"])
    named_capacity = sum(r["capacity"] for r in sm["rows"] if r["named_chinese_group"])
    smelters = {"listed_capacity": listed, "named_group_capacity": named_capacity, "named_group_share": named_capacity / listed, "rows_with_capacity": len(sm["rows"]),
                "plants_with_capacity": sum(r.get("plants", 1) for r in sm["rows"]),
                "hydroxide_capacity": sum(r["capacity_t_nickel"] for r in sm["hydroxide_plants"])}

    ton = load(TONNAGE)
    year, base = str(ton["years"][-1]), str(ton["years"][0])
    trade = {}
    for key in ton["products"]:
        now, then = ton["by_year"][year][key], ton["by_year"][base][key]
        leader = now["world_leader"]
        markets = {}
        for market in MARKETS:
            rec, old = now["markets"][market], then["markets"][market]
            own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
            markets[market] = {"tonnes": rec["tonnes"], "tonnes_base_year": old["tonnes"], "share_of_world_trade": rec["share_of_world_trade"],
                               "from_world_leader": None if own else rec["share_from_world_leader"],
                               "largest_supplier": rec["top"][0]["name"] if rec["top"] else None,
                               "largest_supplier_share": rec["top"][0]["share"] if rec["top"] else None,
                               "from_indonesia": rec["share_from"]["Indonesia"], "from_indonesia_base_year": old["share_from"]["Indonesia"],
                               "from_russia": rec["share_from"]["Russia"], "from_russia_base_year": old["share_from"]["Russia"]}
        trade[key] = {"label": ton["products"][key]["label"], "codes": ton["products"][key]["codes"],
                      "world_tonnes": now["world"]["tonnes"], "world_tonnes_base_year": then["world"]["tonnes"],
                      "leader": leader, "leader_share": now["world"]["top"][0]["share"],
                      "leader_base_year": then["world_leader"], "leader_share_base_year": then["world"]["top"][0]["share"],
                      "indonesia_share": named(now["world"], "Indonesia"), "indonesia_share_base_year": named(then["world"], "Indonesia"),
                      "china_share_of_imports": named(now["importers"], "China"),
                      "china_share_of_imports_base_year": named(then["importers"], "China"),
                      "exporter_shares": now["world"]["named"], "exporter_shares_base_year": then["world"]["named"],
                      "importer_shares": now["importers"]["named"], "importer_shares_base_year": then["importers"]["named"],
                      "top_exporters": [(t["name"], t["share"]) for t in now["world"]["top"]],
                      "top_exporters_base_year": [(t["name"], t["share"]) for t in then["world"]["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "destinations": {e: [(t["name"], t["share"]) for t in d["top"]] for e, d in now["destinations_of_leading_exporters"].items()},
                      "destinations_base_year": {e: [(t["name"], t["share"]) for t in d["top"]] for e, d in then["destinations_of_leading_exporters"].items()},
                      "markets": markets}
    flows = {int(y): {k: v for k, v in r.items()} for y, r in ton["series"].items()}
    last_year = int(year)
    indonesia = {"ore_exports": {y: flows[y]["ore"]["indonesia_exports_tonnes"] for y in flows},
                 "ferronickel_exports": {y: flows[y]["ferronickel"]["indonesia_exports_tonnes"] for y in flows},
                 "ore_imports_last_year": flows[last_year]["ore"]["indonesia_imports_tonnes"],
                 "ore_import_share_last_year": trade["ore"]["importer_shares"]["Indonesia"],
                 "to_china": {k: dict(trade[k]["destinations"]["Indonesia"]).get("China", 0.0) for k in FORMS},
                 "oxides_exports_last_year": flows[last_year]["oxides"]["indonesia_exports_tonnes"],
                 "intermediates_exports": {y: flows[y]["intermediates"]["indonesia_exports_tonnes"] for y in (int(base), last_year)},
                 "matte_exports": {y: flows[y]["matte"]["indonesia_exports_tonnes"] for y in (int(base), last_year)},
                 "sulphate_exports": {y: flows[y]["sulphate"]["indonesia_exports_tonnes"] for y in (int(base), last_year)},
                 "metal_exports": {y: flows[y]["metal"]["indonesia_exports_tonnes"] for y in (int(base), last_year)}}
    ph_dest = dict(trade["ore"]["destinations"]["Philippines"])
    philippines = {"ore_exports_tonnes": trade["ore"]["leader_share"] * trade["ore"]["world_tonnes"], "to_china": ph_dest.get("China", 0.0),
                   "to_indonesia": ph_dest.get("Indonesia", 0.0)}
    philippines["share_of_indonesian_ore_imports"] = (philippines["ore_exports_tonnes"] * philippines["to_indonesia"]
                                                      / indonesia["ore_imports_last_year"])
    changes = {c: mp["rows_2025"][c] / m23["rows"][c] - 1 for c in m23["rows"]}
    producers = {"change_2023_2025": changes, "largest_fall": min(changes, key=changes.get),
                 "new_caledonia_change_2024": rows24["New Caledonia"] / m23["rows"]["New Caledonia"] - 1,
                 "canada_revision_2024": rows24["Canada"] / inputs["first_estimates_mcs2025"]["rows_2024"]["Canada"] - 1}
    metal = trade["metal"]
    russia = {"export_share": metal["exporter_shares"]["Russia"], "export_share_base_year": metal["exporter_shares_base_year"]["Russia"],
              "to_china": dict(metal["destinations"]["Russia"]).get("China", 0.0), "to_china_base_year": dict(metal["destinations_base_year"]["Russia"]).get("China", 0.0),
              "matte_to_finland": dict(trade["matte"]["destinations"]["Russia"]).get("Finland", 0.0)}
    netherlands = {"export_share": metal["exporter_shares"]["Netherlands"], "import_share": metal["importer_shares"]["Netherlands"]}
    china_metal = {"export_share": metal["exporter_shares"]["China"], "export_share_base_year": metal["exporter_shares_base_year"]["China"],
                   "import_share": metal["china_share_of_imports"], "import_share_base_year": metal["china_share_of_imports_base_year"]}

    fig = inputs["figures"]
    d25, d21 = fig["iea_demand_kt"]["year_2025"], fig["iea_demand_kt"]["year_2021"]
    price = fig["lme_price_usd_per_tonne"]
    demand = {"first_use_total": sum(fig["first_use_2024"].values()),
              "battery_share_2025_iea": (d25["electric_vehicles"] + d25["battery_storage"]) / d25["total"],
              "battery_share_2021_iea": (d21["electric_vehicles"] + d21["battery_storage"]) / d21["total"],
              "price_change_2022_2025": price["2025"] / price["2022"] - 1}

    steel = load(STEEL)["results"]
    sfn, scm = steel["trade_by_weight"]["ferronickel"], steel["contained_metal_2024"]["ferronickel"]
    contained = {"nickel_t": scm["contained_t"], "over_mine_output": scm["contained_over_mine_output"], "indonesia_grade": scm["exporters"][0]["content"],
                 "indonesia_share_of_nickel": scm["exporters"][0]["contained_share"], "indonesia_share_of_tonnage": scm["exporters"][0]["gross_share"]}

    fn, mat, inter, sul, ore = (trade[k] for k in ("ferronickel", "matte", "intermediates", "sulphate", "ore"))
    us_small = [trade[k]["markets"]["United States"] for k in STAGES]
    checks = [
        (mine["leader"] == "Indonesia" and 0.615 <= mine["leader_share_2024"] < 0.625, "Indonesia's share of 2024 mine output is no longer 62%"),
        (0.665 <= mine["leader_share_2025"] < 0.675, "Indonesia's estimated share of 2025 mine output is no longer 67%"),
        (0.585 <= mine["first_estimate_share_2024"] < 0.6, "the first USGS estimate for 2024 no longer gives 59%"),
        (series[2013]["indonesia"] > history["philippines_2013"] and 0.295 <= history["share_2013"] < 0.305,
         "Indonesia is no longer the largest miner of 2013 with 30% of output"),
        (0.75 < history["fall_2013_2014"] < 0.82, "the fall in Indonesian mine output from 2013 to 2014 is no longer about four-fifths"),
        (history["first_year_above_2013"] == 2019, "Indonesian mine output no longer passes its 2013 level in 2019"),
        (history["lowest_share_year"] == 2015 and history["lowest_share"] < 0.07, "the low point of Indonesia's mine share is no longer 2015"),
        (0.075 < history["share_2000"] < 0.085, "Indonesia's share of 2000 mine output is no longer 8%"),
        (fn["leader"] == "Indonesia" and 0.925 <= fn["leader_share"] < 0.935 and inter["leader"] == "Indonesia" and 0.745 <= inter["leader_share"] < 0.755
         and mat["leader"] == "Indonesia" and 0.525 <= mat["leader_share"] < 0.535 and sul["leader"] == "Indonesia" and 0.44 < sul["leader_share"] < 0.455,
         "Indonesia's shares of the four intermediate forms no longer match the heading and deck"),
        (metal["leader"] == "Norway" and 0.155 <= metal["leader_share"] < 0.165, "Norway is no longer the largest exporter of refined metal with 16%"),
        (ore["leader"] == "Philippines" and ore["leader_share"] > 0.8 and indonesia["ore_exports"][last_year] < 1000,
         "the ore trade no longer reads as the page states"),
        (min(indonesia["to_china"].values()) > 0.7 and max(indonesia["to_china"].values()) > 0.99, "China's share of Indonesia's exports has left the range 72% to 100%"),
        (all(trade[k]["markets"]["China"]["from_indonesia"] > 0.8 for k in FORMS), "Indonesia no longer supplies more than 80% of China's imports of each intermediate form"),
        (all(m["tonnes"] < SMALL or m["from_indonesia"] < 0.02 for m in us_small), "the United States now buys a measurable share of some nickel form from Indonesia"),
        (0.19 < indonesia["ore_import_share_last_year"] < 0.21 and indonesia["ore_imports_last_year"] > 10e6, "Indonesia's ore imports no longer read as the page states"),
        (abs(fn["world_tonnes"] / sfn["world_tonnes"] - 1) < 0.001 and abs(fn["leader_share"] - sfn["leader_share"]) < 0.001
         and abs(fn["leader_share_base_year"] - sfn["leader_share_base_year"]) < 0.001, "the ferronickel figures differ from those of the steel study"),
        (0.41 < primary["indonesia_share"]["2023"] < 0.42 and 0.16 < primary["indonesia_share"]["2019"] < 0.17 and primary["indonesia_share"]["2013"] < 0.01,
         "Indonesia's share of primary nickel output (USGS) has changed"),
        (0.54 < primary["modelled_share_with_intermediates_2023"] < 0.56, "the modelled 2023 share with matte and hydroxide is no longer about 55%"),
        (primary["indonesia_share"]["2023"] < fig["iea_2025"]["indonesia_refined_share"] < primary["modelled_share_with_intermediates_2023"]
         < fig["oecd_refined_share"]["2024"],
         "the measures of Indonesia's share of processed nickel are no longer in the order the page gives"),
        (primary["metal_share"]["2023"] < 0.25 < 0.45 < primary["metal_share"]["2014"] and primary["ferronickel_share"]["2023"] > 0.6 > 0.41 > primary["ferronickel_share"]["2014"],
         "the split of primary nickel between metal and ferronickel has changed"),
        (ore_types["laterite_share_2023"] > 0.75 and ore_types["laterite_share_2014"] < 0.5, "the laterite share of mine output has changed"),
        (0.795 < smelters["named_group_share"] < 0.805, "the share of listed smelter capacity under the three named groups is no longer 80%"),
        (abs(demand["first_use_total"] - 1) < 0.005, "the first-use shares do not add to 100%"),
        (0.13 < demand["battery_share_2025_iea"] < 0.135 and 0.08 < demand["battery_share_2021_iea"] < 0.085, "the IEA battery shares of demand have changed"),
        (mine["outside_indonesia"]["2023"] > mine["outside_indonesia"]["2024"] > mine["outside_indonesia"]["2025"], "output outside Indonesia no longer falls in each year"),
        (russia["export_share_base_year"] > 0.2 and russia["export_share"] < 0.1 and metal["markets"]["European Union"]["from_russia_base_year"] > 0.25
         and metal["markets"]["European Union"]["from_russia"] < 0.1 and russia["to_china"] > russia["to_china_base_year"], "the reading for Russian nickel metal has changed"),
        (mat["markets"]["Japan"]["from_indonesia"] > 0.8 and mat["markets"]["Japan"]["from_indonesia_base_year"] > 0.8
         and mat["markets"]["European Union"]["from_russia"] > 0.8, "the matte reading for Japan or the EU has changed"),
        (fn["markets"]["European Union"]["from_indonesia_base_year"] < 0.01 and 0.39 < fn["markets"]["European Union"]["from_indonesia"] < 0.41
         and fn["markets"]["India"]["from_indonesia"] > 0.95 and fn["markets"]["South Korea"]["from_indonesia"] > 0.8, "the ferronickel reading for the EU, India or South Korea has changed"),
        (abs(philippines["to_indonesia"] - fig["philippines"]["to_indonesia_2024"]) < 0.02
         and abs(philippines["ore_exports_tonnes"] / 1e6 / fig["philippines"]["ore_exports_2024_mt"] - 1) < 0.03,
         "the trade record and USGS no longer agree on Philippine ore exports"),
        (netherlands["export_share"] > 0.05 and netherlands["import_share"] > 0.1, "the Netherlands is no longer among both the largest importers and exporters of metal"),
        (china_metal["export_share"] > 0.07 and china_metal["export_share_base_year"] < 0.02 and china_metal["import_share"] < china_metal["import_share_base_year"],
         "the reading for China's trade in refined metal has changed"),
        (indonesia["oxides_exports_last_year"] < 1000 and indonesia["intermediates_exports"][last_year] > 1.3e6, "the inference about where hydroxide is recorded no longer holds"),
        (-0.43 < demand["price_change_2022_2025"] < -0.41, "the fall in the nickel price from 2022 to 2025 is no longer 42%"),
        (contained["indonesia_share_of_nickel"][1] < contained["indonesia_share_of_tonnage"], "the steel study's contained-nickel reading has changed"),
        (philippines["share_of_indonesian_ore_imports"] > 0.95, "the Philippines no longer supplies nearly all of Indonesia's ore imports"),
        (producers["largest_fall"] == "Australia" and abs(producers["change_2023_2025"]["Russia"]) < 0.06, "the reading of the producers table has changed"),
        (0.64 < fig["first_use_2024"]["Stainless steel"] < 0.68 and 0.15 < fig["first_use_2024"]["Batteries"] < 0.18,
         "stainless steel and batteries are no longer two-thirds and about a sixth of first use"),
        (ore["markets"]["South Korea"]["largest_supplier"] == "New Caledonia" and ore["markets"]["South Korea"]["largest_supplier_share"] > 0.9,
         "South Korea no longer buys its ore from New Caledonia"),
        (fn["markets"]["United States"]["from_indonesia"] == 0 and fn["markets"]["Japan"]["from_indonesia"] < 0.01,
         "the United States or Japan now buys ferronickel from Indonesia"),
        (indonesia["ore_exports"][2016] < 50000 and indonesia["sulphate_exports"][int(base)] < 500 and indonesia["metal_exports"][int(base)] < 1000,
         "an Indonesian flow described as absent is no longer absent"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("nickel page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "mine_series": series, "history": history, "ore_types": ore_types,
            "primary_production": primary, "smelters": smelters, "trade_by_weight": trade, "indonesia_trade": indonesia,
            "philippines_trade": philippines, "producers": producers, "russia_trade": russia, "netherlands_trade": netherlands, "china_metal_trade": china_metal,
            "demand": demand, "ferronickel_contained_nickel_from_steel_study": contained}


def ore_value_share(inputs):
    """The Philippines' share of world ore exports by value in the latest year, from the frozen value extract."""
    tr = load(TRADE)
    item = tr["years_data"][str(tr["years"][-1])]["260400"]
    top = next(iter(item["exporters"]))
    if top["name"] != "Philippines":
        raise SystemExit("nickel page text no longer matches the data: the Philippines no longer leads ore exports by value")
    return top["share"]


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_mine(series):
    """Indonesia's mine output by year; the colour says whether ore exports were allowed that year."""
    left, plot, h, step = 62, 300, 14, 20
    top = max(v["indonesia"] for v in series.values())
    body, y = [], 28
    for year in sorted(series):
        v = series[year]
        allowed = year in EXPORT_YEARS
        label = f"{year}{' (estimate)' if v['estimate'] else ''}"
        w = v["indonesia"] / top * plot
        title = (f"{label}: {v['indonesia']:,} t of nickel, {v['share']:.0%} of world output; "
                 + ("some ore exports allowed" if allowed else "ore exports prohibited"))
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{year}{"e" if v["estimate"] else ""}</text>'
                    + bar(left, y, w, h, TEAL if allowed else NAVY, title)
                    + f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}">{v["indonesia"] / 1000:,.0f} · {v["share"]:.0%}</text>')
        y += step
    legend = (f'<rect x="{left}" y="4" width="10" height="10" rx="2" fill="{TEAL}"/><text x="{left + 15}" y="13" fill="{INK}">ore exports allowed</text>'
              f'<rect x="{left + 150}" y="4" width="10" height="10" rx="2" fill="{NAVY}"/><text x="{left + 165}" y="13" fill="{INK}">ore exports prohibited</text>')
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Nickel mined in Indonesia, 2010 to 2025, thousand tonnes and share of world output" '
            f'style="{FONT};font-size:12.5px">' + legend + f'<line x1="{left}" x2="{left}" y1="24" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_exports(ore, alloy):
    """Indonesia's exports of ore and of ferronickel by gross weight, year by year."""
    left, plot, h = 48, 330, 11
    top = max(max(ore.values()), max(alloy.values()))
    body, y = [], 28
    for year in sorted(ore):
        for value, fill, name in ((ore[year], NAVY, "nickel ore"), (alloy[year], TEAL, "ferronickel and nickel pig iron")):
            w = value / top * plot
            body.append(bar(left, y, w, h, fill, f"{year}: {value / 1e6:.1f} million tonnes of {name} exported by Indonesia")
                        + f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 9.5}" fill="{INK}">{value / 1e6:.1f}</text>')
            y += h + 1
        body.append(f'<text x="{left - 8}" y="{y - h + 2}" fill="{INK}" text-anchor="end">{year}</text>')
        y += 7
    legend = (f'<rect x="{left}" y="4" width="10" height="10" rx="2" fill="{NAVY}"/><text x="{left + 15}" y="13" fill="{INK}">nickel ore</text>'
              f'<rect x="{left + 110}" y="4" width="10" height="10" rx="2" fill="{TEAL}"/><text x="{left + 125}" y="13" fill="{INK}">ferronickel and nickel pig iron</text>')
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Indonesian exports of nickel ore and of ferronickel, million tonnes gross weight, by year" '
            f'style="{FONT};font-size:12px">' + legend + f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src, quotes, fig = inputs["sources"], inputs["quotes"], inputs["figures"]
    mine, series, hist, trade, idn = r["mine"], r["mine_series"], r["history"], r["trade_by_weight"], r["indonesia_trade"]
    prim, sm, dem, ru, cm = r["primary_production"], r["smelters"], r["demand"], r["russia_trade"], r["china_metal_trade"]
    year, base = r["trade_year"], r["base_year"]

    def exposure_cell(t, market):
        m = t["markets"][market]
        if m["tonnes"] < SMALL:
            return "under 1,000 t"
        text = "own exporter" if m["from_world_leader"] is None else pct_cell(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    def indonesia_cell(t, market):
        m = t["markets"][market]
        then = "–" if m["tonnes_base_year"] < SMALL else pct_cell(m["from_indonesia_base_year"])
        now = "–" if m["tonnes"] < SMALL else pct_cell(m["from_indonesia"])
        return "under 1,000 t" if then == now == "–" else f"{then} to {now}"

    exposure_rows = [row(trade[k]["label"], [kt(trade[k]["world_tonnes"]), f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [exposure_cell(trade[k], m) for m in MARKETS]) for k in STAGES]
    indonesia_rows = [row(trade[k]["label"], [f'{pct_cell(trade[k]["indonesia_share_base_year"])} to {pct_cell(trade[k]["indonesia_share"])}']
                          + [indonesia_cell(trade[k], m) for m in MARKETS]) for k in FORMS + ("metal",)]
    code_rows = []
    for k, text in CODES.items():
        t = trade[k]
        code = t["codes"][0]
        code_rows.append("<tr>" + f'<th scope="row">{code[:4]}.{code[4:]}</th><td>{escape(t["label"])}</td>'
                         + f'<td class="n">{kt(t["world_tonnes_base_year"])}</td><td class="n">{kt(t["world_tonnes"])}</td>'
                         + f'<td class="n">{escape(t["leader"])} {pct(t["leader_share"])}</td><td>{escape(text)}</td></tr>')
    timeline_rows = ["<tr>" + f'<th scope="row">{escape(e["date"])}</th><td>{escape(e["event"])}</td><td>{link(src, e["source"], LABELS[e["source"]])}</td></tr>'
                     for e in inputs["timeline"]]
    ip = inputs["indonesia_products"]
    product_rows = [row(name, [f"{v:,}" for v in values]) for name, values in ip["rows"].items()]
    smelter_rows = ["<tr>" + f'<th scope="row">{escape(s["company"])}</th><td>{escape(s["owners"]) or "not stated"}</td><td class="n">{s["capacity"] / 1e6:.2f}</td></tr>'
                    for s in inputs["smelters"]["rows"]]
    mp, m23, first = inputs["mine_production"], inputs["mine_2023"], inputs["first_estimates_mcs2025"]
    producer_rows = []
    for c in ("Indonesia", "Philippines", "Russia", "Canada", "New Caledonia", "Australia"):
        a, b, e = m23["rows"][c], mp["rows_2024"][c], mp["rows_2025"][c]
        producer_rows.append(row(c, [kt(a), kt(first["rows_2024"][c]), kt(b), kt(e), f"{100 * (e / a - 1):+.0f}%"]))
    out_i = mine["outside_indonesia"]
    producer_rows.append(row("World outside Indonesia", [kt(out_i["2023"]), kt(first["world_2024"] - first["rows_2024"]["Indonesia"]), kt(out_i["2024"]),
                                                        kt(out_i["2025"]), f'{100 * (out_i["2025"] / out_i["2023"] - 1):+.0f}%']))
    roy = inputs["royalty_2025"]
    pp = inputs["primary_production"]
    measure_rows = [
        ("Mine output", "2024", pct(mine["leader_share_2024"]), "USGS, 2026 edition. The 2025 edition first put it at " + pct(mine["first_estimate_share_2024"]) + "."),
        ("Mine output", "2025", pct(mine["leader_share_2025"]), "USGS estimate. The IEA writes “almost two-thirds”."),
        ("Primary nickel: products ready for use, without matte and other intermediates", "2023", pct(prim["indonesia_share"]["2023"]),
         "USGS Minerals Yearbook, 2023 edition, which gives " + pct(prim["indonesia_share"]["2019"]) + " for 2019. The 2018 edition gives " + pct(prim["indonesia_share"]["2015"]) + " for 2015."),
        ("Refined output", "2025", pct(fig["iea_2025"]["indonesia_refined_share"]), "IEA, which also writes “just under half”."),
        ("“Global market”", "2023", pct(fig["oecd_supply_change"]["project_blue_share_2023"]), "OECD report, citing a consultancy."),
        ("“Refined nickel output”", "2024", pct(fig["oecd_refined_share"]["2024"]),
         "OECD report, citing a newspaper, which gives " + pct(fig["oecd_refined_share"]["2015"]) + " for 2015."),
        ("Modelled: primary nickel plus the nickel in Indonesian matte and hydroxide made for export", "2023", "about " + pct(prim["modelled_share_with_intermediates_2023"]),
         "This note's sum of three USGS figures. It assumes that all of that matte and hydroxide was finished abroad in the same year and that none of the matte was made from nickel pig iron already counted."),
    ]
    measure_rows = ["<tr>" + f'<th scope="row">{escape(a)}</th><td class="n">{b}</td><td class="n">{escape(c)}</td><td>{escape(d)}</td></tr>' for a, b, c, d in measure_rows]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        name = {"Russian Federation": "Russia"}.get(top["name"], top["name"]) if top else None
        lead = f'{name} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    fn, mat, inter, sul, metal, ore = (trade[k] for k in ("ferronickel", "matte", "intermediates", "sulphate", "metal", "ore"))
    cn = {k: trade[k]["markets"]["China"]["from_indonesia"] for k in FORMS}
    con = r["ferronickel_contained_nickel_from_steel_study"]
    ph, nc, es, us = fig["philippines"], fig["new_caledonia"], fig["esdm"], fig["us"]
    price, surplus = fig["lme_price_usd_per_tonne"], fig["insg_surplus_t"]
    t8 = fig["oecd_table8"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base,
        "chart_mine": chart_mine(series), "chart_exports": chart_exports(idn["ore_exports"], idn["ferronickel_exports"]),
        "exposure_rows": "\n".join(exposure_rows), "indonesia_rows": "\n".join(indonesia_rows), "code_rows": "\n".join(code_rows),
        "timeline_rows": "\n".join(timeline_rows), "product_rows": "\n".join(product_rows), "smelter_rows": "\n".join(smelter_rows),
        "producer_rows": "\n".join(producer_rows), "measure_rows": "\n".join(measure_rows), "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "product_years": "".join(f'<th scope="col" class="n">{y}</th>' for y in ip["years"]),
        # mine
        "mine_share": pct(mine["leader_share_2024"]), "mine_share_2025": pct(mine["leader_share_2025"]), "mine_first": pct(mine["first_estimate_share_2024"]),
        "mine_second": mine["second"], "mine_second_share": pct(mine["second_share_2024"]),
        "id_2024_kt": kt(mp["rows_2024"]["Indonesia"]), "world_2024_kt": kt(mp["world_2024"]),
        "reserves_id": mt(mp["reserves"]["Indonesia"], 0), "reserves_world": mt(mp["reserves"]["World, more than"], 0),
        "id_2013_kt": kt(series[2013]["indonesia"]), "id_2013_share": pct(hist["share_2013"]), "ph_2013_kt": kt(hist["philippines_2013"]),
        "id_2014_kt": kt(series[2014]["indonesia"]), "fall_2014": pct(hist["fall_2013_2014"]), "id_2015_share": pct(hist["lowest_share"]),
        "id_2019_kt": kt(series[2019]["indonesia"]), "id_2019_share": pct(series[2019]["share"]), "id_2000_share": pct(hist["share_2000"]),
        "id_2010_share": pct(series[2010]["share"]),
        "ore_2013": mt(idn["ore_exports"][2013]), "ore_2014": mt(idn["ore_exports"][2014]), "ore_2017": mt(idn["ore_exports"][2017]),
        "ore_2019": mt(idn["ore_exports"][2019]), "ore_2020": mt(idn["ore_exports"][2020]),
        "ore_after": mt(max(idn["ore_exports"][y] for y in (2021, 2022, 2023))), "ore_last_t": f'{idn["ore_exports"][year]:,}',
        "ore_2013_wto": f'{fig["ore_exports_2013_mt"]["indonesia_statement_to_wto_panel"]:g}', "ore_2013_oecd": f'{fig["ore_exports_2013_mt"]["oecd_report"]:g}',
        "ore_2019_wto": f'{fig["ore_exports_2019_mt_indonesia_statement"]:g}',
        "fn_x_2013": mt(idn["ferronickel_exports"][2013]), "fn_x_2017": mt(idn["ferronickel_exports"][2017]), "fn_x_2019": mt(idn["ferronickel_exports"][2019]),
        "fn_x_2024": mt(idn["ferronickel_exports"][year]),
        # ore types and classes
        "lat_2014": pct(r["ore_types"]["laterite_share_2014"]), "lat_2023": pct(r["ore_types"]["laterite_share_2023"]),
        "sul_2014": pct(r["ore_types"]["sulfide_share_2014"]), "sul_2023": pct(r["ore_types"]["sulfide_share_2023"]),
        "undiff_2023": pct(r["ore_types"]["undifferentiated_share_2023"]),
        "metal_2014": pct(prim["metal_share"]["2014"]), "metal_2023": pct(prim["metal_share"]["2023"]),
        "fnpi_2014": pct(prim["ferronickel_share"]["2014"]), "fnpi_2023": pct(prim["ferronickel_share"]["2023"]),
        "chem_2014": pct(prim["chemicals_share"]["2014"]), "chem_2023": pct(prim["chemicals_share"]["2023"]),
        "primary_2014": mt(pp["2014"]["world"], 2), "primary_2023": mt(pp["2023"]["world"], 2),
        # smelting
        "cn_npi_2013": kt(pp["2013"]["china_npi"]), "cn_npi_2019": kt(pp["2019"]["china_npi"]), "cn_npi_2023": kt(pp["2023"]["china_npi"]),
        "id_alloy_2013": kt(pp["2013"]["indonesia"]), "id_alloy_2019": kt(pp["2019"]["indonesia"]), "id_alloy_2023": kt(pp["2023"]["indonesia"]),
        "id_alloy_2024": kt(prim["indonesia_alloy_2024"]), "id_npi_2024": kt(inputs["indonesia_products"]["rows"]["Ferronickel and nickel pig iron"][-1]), "id_fn_sep_2024": kt(inputs["indonesia_products"]["rows"]["Ferronickel, listed separately"][-1]), "id_alloy_mine": pct(prim["indonesia_alloy_over_mine_2024"]),
        "npi_grade": pct(prim["npi_grade_2024"], 1),
        "prim_2013": pct(prim["indonesia_share"]["2013"], 1), "prim_2019": pct(prim["indonesia_share"]["2019"]), "prim_2023": pct(prim["indonesia_share"]["2023"]),
        "prim_cn_2023": pct(prim["china_share_2023"]), "prim_modelled": pct(prim["modelled_share_with_intermediates_2023"]),
        "id_matte_share_2023": pct(prim["indonesia_matte_share_2023"]),
        "id_ore_imports": mt(idn["ore_imports_last_year"]), "id_ore_import_share": pct(idn["ore_import_share_last_year"]),
        "es_ore": f'{es["ore_mined_2024_mt"]:.0f}', "es_coal": f'{es["coal_for_smelters_2025_mt"]:g}',
        # smelters
        "sm_listed": mt(sm["listed_capacity"]), "sm_named": mt(sm["named_group_capacity"]), "sm_share": pct(sm["named_group_share"]),
        "sm_rows": sm["rows_with_capacity"], "sm_plants": sm["plants_with_capacity"], "sm_blank": WORDS[inputs["smelters"]["listed_without_capacity"]],
        "sm_hpal": kt(sm["hydroxide_capacity"]), "value_ore_leader_share": pct(ore_value_share(inputs)),
        "sm_standalone": pct(inputs["smelters"]["esdm_standalone_share"]),
        # trade
        "fn_share": pct(fn["leader_share"]), "fn_share_base": pct(fn["leader_share_base_year"]), "int_share": pct(inter["leader_share"]),
        "int_share_base": pct(inter["indonesia_share_base_year"]), "matte_share": pct(mat["leader_share"]), "matte_share_base": pct(mat["indonesia_share_base_year"]),
        "sul_share": pct(sul["leader_share"]), "metal_leader": metal["leader"], "metal_share": pct(metal["leader_share"]),
        "fn_world": mt(fn["world_tonnes"]), "fn_world_base": mt(fn["world_tonnes_base_year"]),
        "int_world": mt(inter["world_tonnes"], 2), "int_world_base": mt(inter["world_tonnes_base_year"], 2),
        "to_cn_lo": pct(min(idn["to_china"].values())), "to_cn_hi": pct(max(idn["to_china"].values())),
        "cn_lo": pct(min(cn.values())), "cn_hi": pct(max(cn.values())),
        "cn_fn_take": pct(fn["china_share_of_imports"]), "cn_int_take": pct(inter["china_share_of_imports"]), "cn_matte_take": pct(mat["china_share_of_imports"]),
        "cn_sul_take": pct(sul["china_share_of_imports"]), "cn_ore_take": pct(ore["china_share_of_imports"]),
        "cn_matte_take_base": pct(mat["china_share_of_imports_base_year"]),
        "ore_world": mt(ore["world_tonnes"]), "ore_world_base": mt(ore["world_tonnes_base_year"]), "ph_share": pct(ore["leader_share"]),
        "ph_share_base": pct(ore["leader_share_base_year"]), "id_ore_share_base": pct(ore["indonesia_share_base_year"]),
        "ph_to_cn": pct(r["philippines_trade"]["to_china"]), "ph_to_id": pct(r["philippines_trade"]["to_indonesia"]),
        "ph_x_baci": mt(r["philippines_trade"]["ore_exports_tonnes"]),
        "cn_ore_ph": pct(ore["markets"]["China"]["from_world_leader"]),
        "jp_matte": pct(mat["markets"]["Japan"]["from_indonesia"]), "eu_fn": pct(fn["markets"]["European Union"]["from_indonesia"]),
        "eu_fn_base": pct(fn["markets"]["European Union"]["from_indonesia_base_year"], 1), "in_fn": pct(fn["markets"]["India"]["from_indonesia"]),
        "kr_fn": pct(fn["markets"]["South Korea"]["from_indonesia"]),
        "us_metal_top": metal["markets"]["United States"]["largest_supplier"], "us_metal_top_share": pct(metal["markets"]["United States"]["largest_supplier_share"]),
        "eu_metal_no": pct(metal["markets"]["European Union"]["from_world_leader"]),
        "jp_metal_top": metal["markets"]["Japan"]["largest_supplier"], "jp_metal_top_share": pct(metal["markets"]["Japan"]["largest_supplier_share"]),
        "cn_metal_ru": pct(metal["markets"]["China"]["from_russia"]), "cn_metal_id": pct(metal["markets"]["China"]["from_indonesia"]),
        "eu_matte_ru": pct(mat["markets"]["European Union"]["from_russia"]), "ru_matte_fi": pct(ru["matte_to_finland"]),
        "ru_x": pct(ru["export_share"]), "ru_x_base": pct(ru["export_share_base_year"]), "ru_cn": pct(ru["to_china"]), "ru_cn_base": pct(ru["to_china_base_year"]),
        "eu_ru": pct(metal["markets"]["European Union"]["from_russia"]), "eu_ru_base": pct(metal["markets"]["European Union"]["from_russia_base_year"]),
        "nl_x": pct(r["netherlands_trade"]["export_share"], 1), "nl_m": pct(r["netherlands_trade"]["import_share"], 1),
        "cn_metal_x": pct(cm["export_share"], 1), "cn_metal_x_base": pct(cm["export_share_base_year"], 1),
        "cn_metal_m": pct(cm["import_share"]), "cn_metal_m_base": pct(cm["import_share_base_year"]),
        "id_metal_x": pct(metal["indonesia_share"], 1), "id_metal_t": kt(idn["metal_exports"][year]),
        "id_int_t": mt(idn["intermediates_exports"][year], 2), "id_int_t_base": kt(idn["intermediates_exports"][base]),
        "id_matte_t": kt(idn["matte_exports"][year]), "id_matte_t_base": kt(idn["matte_exports"][base]), "id_sul_t": kt(idn["sulphate_exports"][year]),
        "id_oxides_t": f'{idn["oxides_exports_last_year"]:,}', "scrap_world": kt(trade["scrap"]["world_tonnes"]),
        "scrap_us": pct(trade["scrap"]["leader_share"]),
        "c_lo": mt(con["nickel_t"][0]), "c_hi": mt(con["nickel_t"][1]), "c_mine_lo": pct(con["over_mine_output"][0]), "c_mine_hi": pct(con["over_mine_output"][1]),
        "c_id_lo": pct(con["indonesia_share_of_nickel"][0]), "c_id_hi": pct(con["indonesia_share_of_nickel"][1]),
        # other producers
        "out_2023": mt(out_i["2023"], 2), "out_2024": mt(out_i["2024"], 2), "out_2025": mt(out_i["2025"], 2),
        "ph_mined": f'{ph["ore_mined_2024_mt"]:g}', "ph_x": f'{ph["ore_exports_2024_mt"]:g}', "ph_x_2023": f'{ph["ore_exports_2023_mt"]:g}',
        "ph_cn": pct(ph["to_china_2024"]), "ph_id": pct(ph["to_indonesia_2024"]), "ph_cn_2023": pct(ph["to_china_2023"]),
        "ph_iea_share": pct(fig["iea_2025"]["philippines_share_of_mining"]),
        "nc_x": f'{nc["ore_exports_2024_mt"]:g}', "nc_kr": pct(nc["to_south_korea"]), "nc_cn": pct(nc["to_china"]), "nc_jp": pct(nc["to_japan"]),
        "t8_ph": t8["nickel_ores"]["Philippines"], "t8_nc": t8["nickel_ores"]["New Caledonia"], "t8_fn": t8["ferronickel"]["Indonesia"],
        "t8_int": t8["nickel_oxide_sinter_750120"]["Indonesia"],
        "price_2022": f'{price["2022"]:,}', "price_2024": f'{price["2024"]:,}', "price_2025": f'{price["2025"]:,}',
        "price_fall": pct(-dem["price_change_2022_2025"]),
        "surplus_2022": f'{surplus["2022"]:,}', "surplus_2023": f'{surplus["2023"]:,}', "surplus_2024": f'{surplus["2024"]:,}',
        "iea_surplus": fig["iea_2025"]["surplus_kt"],
        # measures
        "roy_lo": f'{roy["ore"]["below 18,000"]:g}', "roy_hi": f'{roy["ore"]["31,000 and above"]:g}', "roy_low_grade": f'{roy["ore_low_grade_for_batteries"]:g}',
        "roy_npi_lo": f'{roy["nickel_pig_iron"][0]:g}', "roy_npi_hi": f'{roy["nickel_pig_iron"][1]:g}',
        "roy_matte_lo": f'{roy["matte"][0]:g}', "roy_matte_hi": f'{roy["matte"][1]:g}',
        # demand
        "use_stainless": pct(fig["first_use_2024"]["Stainless steel"]), "use_batteries": pct(fig["first_use_2024"]["Batteries"]),
        "use_alloys": pct(fig["first_use_2024"]["Nickel-base alloys"]), "use_plating": pct(fig["first_use_2024"]["Plating"]),
        "iea_demand": f'{fig["iea_demand_kt"]["year_2025"]["total"] / 1000:.1f}', "iea_batt_2025": pct(dem["battery_share_2025_iea"]),
        "iea_batt_2021": pct(dem["battery_share_2021_iea"]),
        "iea_id_sulphate": pct(fig["iea_2025"]["indonesia_sulphate_share"]), "iea_cn_sulphate": pct(fig["iea_2025"]["china_sulphate_share"]),
        "us_reliance": pct(us["net_import_reliance_2025"]), "us_mine": f'{us["mine_2025_t"]:,}',
        "us_canada": pct(us["primary_import_sources_2021_24"]["Canada"]), "us_norway": pct(us["primary_import_sources_2021_24"]["Norway"]),
        "id_mhp_2024": f'{ip["rows"]["Nickel-cobalt hydroxide"][-1]:,}', "ore_2015": mt(idn["ore_exports"][2015]),
        "npi_gross": mt(ip["rows"]["Ferronickel and nickel pig iron, gross weight"][-1], 0), "ph_of_id": pct(r["philippines_trade"]["share_of_indonesian_ore_imports"]),
        "c_grade_lo": pct(con["indonesia_grade"][0], 1), "c_grade_hi": pct(con["indonesia_grade"][1], 1),
        "nc_change": pct(-r["producers"]["new_caledonia_change_2024"]), "ca_revision": pct(-r["producers"]["canada_revision_2024"]),
        "iea_ph_ban": escape(fig["iea_2025"]["philippines_ban_note"]), "oecd_refined": pct(fig["oecd_refined_share"]["2024"]),
        "sm_oecd_count": inputs["smelters"]["oecd_counts"]["by_mid_2023"], "sm_hpal_n": WORDS[len(inputs["smelters"]["hydroxide_plants"])],
        "lat_grade_lo": f'{fig["oecd_laterite_grade_pct"][0]:g}', "lat_grade_hi": f'{fig["oecd_laterite_grade_pct"][1]:g}',
        "iea_price_rise": pct(fig["iea_2025"]["price_rise_december_2025_to_mid_2026"]), "us_refinery_year": us["last_primary_refinery_closed"],
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: escape(v["text"], quote=False) for k, v in quotes.items()})
    values.update(render_europe(inputs, r["europe"], trade["matte"]["markets"]["European Union"]["from_russia"]))
    eu24 = r["europe"]
    values.update({"baci_eu_metal_no": pct(trade["metal"]["markets"]["European Union"]["from_world_leader"]),
                   "baci_eu_metal_ru": pct(trade["metal"]["markets"]["European Union"]["from_russia"]),
                   "eu_metal_no24": pct(eu24["metal_shares_2024"]["Norway"]), "eu_metal_ru24": pct(eu24["russia"]["metal"]["share"][2024])})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)



# ---------------------------------------------------------------------------------------------------------------
# Europe's own records (rebuild of 13 December 2026). Reads only data/ in this folder; checks the series it shares
# with sister studies against their committed files when those files are present.
# ---------------------------------------------------------------------------------------------------------------
DATA = HERE / "data"
SISTER = {"steel_origin": HERE.parent / "steel-alloys-chain" / "data" / "eu_imports_by_origin.csv",
          "steel_stainless": HERE.parent / "steel-alloys-chain" / "data" / "eu_stainless_trade.csv",
          "steel_content": HERE.parent / "steel-alloys-chain" / "content_inputs.json",
          "steel_recycling": HERE.parent / "steel-alloys-chain" / "data" / "eu_recycling_rates.csv",
          "battery": HERE.parent / "battery-chain" / "data" / "customs_annual.csv"}
EU_LINES = (  # key, CN8 lines, label
    ("ore", ("26040000",), "Nickel ores and concentrates"),
    ("matte", ("75011000",), "Nickel mattes"),
    ("intermediates", ("75012000",), "Nickel oxide sinters and other intermediate products"),
    ("ferronickel", ("72026000",), "Ferronickel"),
    ("metal", ("75021000",), "Nickel, not alloyed, unwrought"),
    ("alloy", ("75022000",), "Unwrought nickel alloys"),
    ("powder", ("75040000",), "Nickel powders and flakes"),
    ("sulphate", ("28332400",), "Nickel sulphates"),
    ("oxides", ("28254000",), "Nickel oxides and hydroxides"),
    ("scrap", ("75030010", "75030090"), "Nickel waste and scrap"),
)
NOT_NAMED = ("Extra-EU total", "Not specified", "Not specified (commercial or military reasons)")
PRODCOM_ROWS = (  # label, code in the list to 2024, code in the list from 2025
    ("Nickel ores and concentrates", "07291200", "07290200"), ("Nickel mattes", "24451210", "24451210"),
    ("Nickel oxide sinters and other intermediates", "24451220", "24451220"), ("Ferronickel", "24101240", "24101240"),
    ("Nickel, not alloyed, unwrought", "24451110", "24451110"), ("Unwrought nickel alloys", "24451120", "24451120"),
    ("Nickel powders and flakes", "24452100", "24452100"), ("Sulphates of nickel", "20134161", "20134161"),
    ("Nickel oxides and hydroxides", "20121965", "20121304"), ("Secondary raw materials of nickel", "38322400", "38212400"),
)
COUNTRY = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "ES": "Spain",
           "FI": "Finland", "FR": "France", "GR": "Greece", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia",
           "NL": "Netherlands", "NO": "Norway", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SE": "Sweden", "SI": "Slovenia",
           "SK": "Slovakia", "CY": "Cyprus", "HR": "Croatia", "EE": "Estonia", "LT": "Lithuania", "LU": "Luxembourg", "MT": "Malta"}


def read_csv(name):
    with (DATA / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def europe(inputs):
    ann, ms, mon = read_csv("eu_trade_annual.csv"), read_csv("eu_imports_by_member_state.csv"), read_csv("eu_imports_monthly.csv")
    st, prices, plants = read_csv("eu_stainless_by_nickel_class.csv"), read_csv("prices_monthly.csv"), read_csv("plants.csv")
    usgs = read_csv("usgs_country_nickel.csv")
    practice = load(DATA / "practice.json")
    prodcom = load(DATA / "prodcom.json")
    code2key = {c: k for k, cs, _ in EU_LINES for c in cs}
    year = max(int(r["year"]) for r in ann)
    years = list(range(2019, year + 1))

    flows = defaultdict(lambda: [0, 0])          # (key, year, flow, origin) -> [kg, eur]
    for r in ann:
        k = code2key[r["cn8"]]
        flows[(k, int(r["year"]), r["flow"], r["origin"])][0] += int(r["kg"])
        flows[(k, int(r["year"]), r["flow"], r["origin"])][1] += int(r["eur"])
    importers = defaultdict(int)                  # (key, year, member state) -> kg from named extra-EU origins
    member_origin = defaultdict(int)              # (key, year, member state, origin) -> kg
    for r in ms:
        if r["origin"] in NOT_NAMED:
            continue
        k = code2key[r["cn8"]]
        importers[(k, int(r["year"]), r["importer"])] += int(r["kg"])
        member_origin[(k, int(r["year"]), r["importer"], r["origin"])] += int(r["kg"])

    def total(k, y, flow="imports"):
        return flows[(k, y, flow, "Extra-EU total")]

    def origins(k, y, flow="imports"):
        rows = [(o, v[0], v[1]) for (kk, yy, ff, o), v in flows.items() if kk == k and yy == y and ff == flow and o not in NOT_NAMED]
        return sorted(rows, key=lambda x: -x[1])

    def share_from(k, y, origin, flow="imports"):
        t = total(k, y, flow)[0]
        return flows[(k, y, flow, origin)][0] / t if t else 0.0

    lines = {}
    for k, codes, label in EU_LINES:
        imp, exp = total(k, year), total(k, year, "exports")
        ms_rows = sorted(((m, v) for (kk, yy, m), v in importers.items() if kk == k and yy == year), key=lambda x: -x[1])
        ms_total = sum(v for _, v in ms_rows)
        lines[k] = {"label": label, "codes": codes, "kg": imp[0], "eur": imp[1], "eur_per_kg": imp[1] / imp[0] if imp[0] else None,
                    "export_kg": exp[0], "export_eur": exp[1],
                    "origins": [(o, kg / imp[0], eur / imp[1] if imp[1] else 0) for o, kg, eur in origins(k, year)[:3]],
                    "members": [(m, v / ms_total) for m, v in ms_rows[:3]],
                    "by_year_kg": {y: total(k, y)[0] for y in years},
                    "destinations": [(o, kg / exp[0]) for o, kg, _ in origins(k, year, "exports")[:3]] if exp[0] else []}

    # Russia: matte and metal, by year, by quarter and by member state
    russia = {k: {"share": {y: share_from(k, y, "Russia") for y in years}, "kg": {y: flows[(k, y, "imports", "Russia")][0] for y in years},
                  "eur": {y: flows[(k, y, "imports", "Russia")][1] for y in years}} for k in ("matte", "metal", "ferronickel", "sulphate", "ore")}
    russia["matte"]["finland_share"] = member_origin[("matte", year, "Finland", "Russia")] / russia["matte"]["kg"][year]
    russia["metal"]["netherlands_share"] = member_origin[("metal", year, "Netherlands", "Russia")] / russia["metal"]["kg"][year]
    monthly = defaultdict(int)
    for r in mon:
        k = code2key[r["cn8"]]
        if r["origin"] in ("Russia", "Extra-EU total"):
            monthly[(k, r["month"], r["origin"])] += int(r["kg"])
    last_month = max(r["month"] for r in mon)
    quarters = []
    y, q = 2021, 1
    while f"{y}-{3 * q:02d}" <= last_month:
        ms_q = [f"{y}-{m:02d}" for m in range(3 * q - 2, 3 * q + 1)]
        quarters.append({"label": f"{y} Q{q}", "matte": sum(monthly[("matte", m, "Russia")] for m in ms_q),
                         "metal": sum(monthly[("metal", m, "Russia")] for m in ms_q),
                         "metal_total": sum(monthly[("metal", m, "Extra-EU total")] for m in ms_q)})
        y, q = (y + 1, 1) if q == 4 else (y, q + 1)
    qd = {x["label"]: x for x in quarters}
    after = [x for x in quarters if x["label"] >= "2023 Q3"]
    russia["quarters"] = quarters
    russia["metal_q1_2022"] = qd["2022 Q1"]["metal"]
    russia["metal_max_from_2023q3"] = max(x["metal"] for x in after)
    russia["metal_mean_before_apr2024"] = sum(qd[l]["metal"] for l in ("2023 Q3", "2023 Q4", "2024 Q1")) / 3
    russia["metal_mean_after_apr2024"] = sum(x["metal"] for x in quarters if x["label"] >= "2024 Q3") / len([x for x in quarters if x["label"] >= "2024 Q3"])
    russia["matte_min_q"] = min(x["matte"] for x in quarters)
    russia["months_2026"] = [m for m in sorted({r["month"] for r in mon}) if m.startswith("2026")]
    russia["metal_2026"] = sum(monthly[("metal", m, "Russia")] for m in russia["months_2026"])
    russia["matte_2026"] = sum(monthly[("matte", m, "Russia")] for m in russia["months_2026"])
    russia["ore_after_ban"] = sum(monthly[("ore", m, "Russia")] for m in russia["months_2026"] if m >= "2026-09")

    # Modelled: nickel content of four forms imported in the latest year (central, low, high), one input at a time
    pr = practice
    fn = pr["ferronickel_by_origin"]
    fn_rows = []
    for o, kg, _ in origins("ferronickel", year):
        c = fn["origins"].get(o) or (fn["indonesia"] if o == "Indonesia" else fn["other_origins"])
        fn_rows.append((o, kg, c))
    content = {
        "metal": [lines["metal"]["kg"] * pr["metal_min"]["value"], lines["metal"]["kg"] * pr["metal_min"]["value"], lines["metal"]["kg"]],
        "ferronickel": [sum(kg * c[i] for _, kg, c in fn_rows) for i in range(3)],
        "sulphate": [lines["sulphate"]["kg"] * pr["sulphate"]["hexahydrate"], lines["sulphate"]["kg"] * pr["sulphate"]["heptahydrate"],
                     lines["sulphate"]["kg"] * pr["sulphate"]["hexahydrate"]],
        "matte": [lines["matte"]["kg"] * pr["matte"]["russian_to_finland"], lines["matte"]["kg"] * pr["matte"]["russian_to_finland"],
                  lines["matte"]["kg"] * pr["matte"]["soroako"]],
    }
    central_total = sum(v[0] for v in content.values())
    ru_metal = flows[("metal", year, "imports", "Russia")][0] * pr["metal_min"]["value"]
    ru_matte = {g: flows[("matte", year, "imports", "Russia")][0] * pr["matte"][g] for g in ("russian_to_finland", "soroako")}
    def ru_share(grade):
        tot = central_total - content["matte"][0] + lines["matte"]["kg"] * pr["matte"][grade]
        return (ru_metal + ru_matte[grade]) / tot
    modelled = {"content_t": {k: [v / 1000 for v in vals] for k, vals in content.items()}, "central_total_t": central_total / 1000,
                "total_at_78_t": (central_total - content["matte"][0] + lines["matte"]["kg"] * pr["matte"]["soroako"]) / 1000,
                "russia_share": [ru_share("russian_to_finland"), ru_share("soroako")],
                "matte_share_of_central": content["matte"][0] / central_total,
                "fn_measured_share": sum(kg for o, kg, c in fn_rows if o in fn["origins"]) / lines["ferronickel"]["kg"]}

    # Stainless steel lines split at 2.5% nickel
    stain = defaultdict(int)
    stain_origin = defaultdict(int)
    for r in st:
        cls = "ge_2.5" if r["nickel_class"] in ("ge_2.5", "ni_28_31") else r["nickel_class"]
        if r["origin"] == "Extra-EU total":
            stain[(int(r["year"]), cls)] += int(r["kg"])
        elif r["origin"] not in NOT_NAMED:
            stain_origin[(int(r["year"]), cls, r["origin"])] += int(r["kg"])
    st_years = sorted({y for y, _ in stain})
    ge = {y: stain[(y, "ge_2.5")] for y in st_years}
    ge_top = sorted(((o, v) for (y, c, o), v in stain_origin.items() if y == year and c == "ge_2.5"), key=lambda x: -x[1])
    s = pr["stainless"]
    stainless = {"years": st_years, "ge": ge, "lt": {y: stain[(y, "lt_2.5")] for y in st_years},
                 "not_stated": {y: stain[(y, "not_stated")] for y in st_years},
                 "total": {y: sum(v for (yy, _), v in stain.items() if yy == y) for y in st_years},
                 "ge_top": [(o, v / ge[year]) for o, v in ge_top[:4]],
                 "indonesia": {y: stain_origin[(y, "ge_2.5", "Indonesia")] for y in st_years},
                 "nickel_t": [ge[year] * s["legal_threshold"] / 1000, ge[year] * s["type_304"][0] / 1000, ge[year] * s["type_304"][1] / 1000],
                 "lt_nickel_max_t": stain[(year, "lt_2.5")] * s["legal_threshold"] / 1000}

    # Production statistics
    pc = prodcom["codes"]
    pc_rows = []
    for label, old, new in PRODCOM_ROWS:
        cells = {}
        for y in range(2021, year + 1):
            rec = pc.get(f"DS-059358:{old}" if y <= 2024 else f"DS-059367:{new}", {}).get("years", {}).get(str(y))
            cells[y] = rec
        pc_rows.append((label, cells))
    fi = {lab: (cells[year] or {}).get("published", {}).get("FI", {}).get("quantity") for lab, cells in pc_rows}
    fi24 = {lab: (cells[2024] or {}).get("published", {}).get("FI", {}).get("quantity") for lab, cells in pc_rows}

    # Prices
    pm = {r["month"]: int(r["usd_per_tonne"]) for r in prices}
    annual_price = {y: sum(v for m, v in pm.items() if m.startswith(str(y))) / len([m for m in pm if m.startswith(str(y))])
                    for y in range(2019, int(max(pm)[:4]) + 1)}
    price = {"monthly": pm, "annual": annual_price, "peak_month": max(pm, key=pm.get), "last_month": max(pm)}

    us = {r["country"] + "|" + r["row"]: r for r in usgs}
    plants_n = len(plants)

    sulphate_prod = (pc_rows[7][1][year] or {}).get("eu27") or {}
    metal_24 = total("metal", 2024)[0]
    res = {"metal_shares_2024": {o: kg / metal_24 for o, kg, _ in origins("metal", 2024)}, "year": year, "last_month": last_month, "lines": lines, "russia": russia, "modelled": modelled, "stainless": stainless,
           "prodcom_rows": pc_rows, "prodcom_finland": fi, "prodcom_finland_2024": fi24, "price": price, "usgs": us, "plants": plants,
           "fn_rows": [(o, kg, c) for o, kg, c in fn_rows], "sulphate_prod": sulphate_prod}

    # ------------------------------------------------------------------ checks: sister studies use the same series
    if SISTER["steel_origin"].exists():
        sfn = [r for r in csv.DictReader(SISTER["steel_origin"].open(encoding="utf-8"))
               if r["cn8"] == "72026000" and r["year"] == str(year) and r["origin"] == "Extra-EU total"]
        if not sfn or int(sfn[0]["kg"]) != lines["ferronickel"]["kg"]:
            raise SystemExit("nickel: EU ferronickel imports differ from the steel study's figure")
    if SISTER["battery"].exists():
        bs = [r for r in csv.DictReader(SISTER["battery"].open(encoding="utf-8")) if r["line"] == "28332400" and r["period"] == str(year)]
        if not bs or int(bs[0]["kg"]) != lines["sulphate"]["kg"]:
            raise SystemExit("nickel: EU nickel sulphate imports differ from the battery study's figure")
    if SISTER["steel_stainless"].exists():
        tot = sum(int(r["kg"]) for r in csv.DictReader(SISTER["steel_stainless"].open(encoding="utf-8"))
                  if r["year"] == str(year) and r["flow"] == "imports" and r["origin"] == "Extra-EU total")
        if abs(tot - stainless["total"][year]) > 0.001 * tot:
            raise SystemExit("nickel: EU stainless steel imports differ from the steel study's figure")
    if SISTER["steel_content"].exists():
        sc = load(SISTER["steel_content"])["codes"]["720260"]["origins"]
        for o, (c, lo, hi) in fn["origins"].items():
            name = {"Dominican Republic": "Dominican Rep."}.get(o, o)
            if abs(sc[name]["content"] - c) > 1e-6 or abs(sc[name]["range_2022_2025"][0] - lo) > 1e-6 or abs(sc[name]["range_2022_2025"][1] - hi) > 1e-6:
                raise SystemExit(f"nickel: the ferronickel content for {o} differs from the steel study")
    if SISTER["steel_recycling"].exists():
        rr = [r for r in csv.DictReader(SISTER["steel_recycling"].open(encoding="utf-8")) if r["material"] == "nickel"]
        if not rr or abs(int(rr[0]["eol_rir_2023_percent"]) / 100 - inputs["europe"]["crm2023"]["eol_rir_nickel"]) > 1e-9:
            raise SystemExit("nickel: the EU recycling rate differs from the steel study")

    L, R = lines, russia
    gq = inputs["europe"]["boliden_matte_quarters_2025_t"]
    checks = [
        (all(R["matte"]["share"][y] > 0.995 for y in years), "Russia is no longer the origin of all EU matte imports in every year"),
        (R["matte"]["finland_share"] > 0.999, "Finland no longer declares all Russian matte"),
        (R["metal"]["share"][2019] > 0.3 and R["metal"]["share"][2022] > 0.3 and R["metal"]["share"][2024] < 0.15 and 0.14 < R["metal"]["share"][year] < 0.18,
         "the Russian share of EU metal imports no longer reads 34%, 36%, 13% and 16%"),
        (R["metal"]["netherlands_share"] > 0.95, "the Netherlands no longer declares nearly all Russian metal"),
        (R["metal_max_from_2023q3"] < 6.5e6 and R["metal_q1_2022"] > 19e6, "the quarterly Russian metal series no longer reads as stated"),
        (abs(R["metal_mean_after_apr2024"] / R["metal_mean_before_apr2024"] - 1) < 0.25, "Russian metal imports changed by more than a quarter after April 2024"),
        (R["matte_2026"] > 60e6 and R["metal_2026"] > 10e6, "Russian matte or metal imports in 2026 no longer read as stated"),
        (L["metal"]["origins"][0][0] == "Norway" and L["metal"]["origins"][1][0] == "Canada", "Norway and Canada are no longer the two largest origins of EU metal"),
        (L["metal"]["members"][0][0] == "Netherlands", "the Netherlands no longer declares most EU metal imports"),
        (L["ore"]["members"][0][0] == "Finland" and L["ore"]["members"][0][1] > 0.9, "Finland no longer declares over 90% of EU ore and concentrate imports"),
        (L["sulphate"]["export_kg"] > L["sulphate"]["kg"], "the EU is no longer a net exporter of nickel sulphate"),
        (L["matte"]["export_kg"] < L["matte"]["kg"] and L["matte"]["export_kg"] > 0.5 * L["matte"]["kg"], "matte exports no longer read as stated"),
        (L["ferronickel"]["origins"][0][0] == "Brazil" and L["ferronickel"]["origins"][1][0] == "Indonesia", "the ferronickel origins no longer read Brazil then Indonesia"),
        (stainless["ge"][year] > 1.5 * stainless["ge"][stainless["years"][0]], "stainless steel with 2.5% nickel or more no longer grew by half since 2023"),
        (stainless["ge_top"][0][0] == "Indonesia", "Indonesia is no longer the largest origin of stainless steel with 2.5% nickel or more"),
        (stainless["nickel_t"][1] > modelled["content_t"]["ferronickel"][0], "nickel in stainless imports at 8% no longer exceeds nickel in ferronickel imports"),
        (0.2 < modelled["russia_share"][0] < modelled["russia_share"][1] < 0.5, "the Modelled Russian share of nickel in four forms has left 20% to 50%"),
        (sum(gq) == 33551, "Boliden's quarterly matte figures no longer add to 33,551 tonnes"),
        (price["peak_month"] == "2022-03", "March 2022 is no longer the highest monthly price in the series"),
        (annual_price[2022] > annual_price[2023] > annual_price[2024] > annual_price[2025], "the annual price no longer falls each year from 2022 to 2025"),
        (fi24["Nickel mattes"] is not None and fi24["Nickel mattes"] < 1e6 and fi["Nickel mattes"] is not None and fi["Nickel mattes"] > 5e7,
         "Finland's 2024 matte figure is no longer a thousandth of its neighbours"),
        (us["Finland|Nickel, smelter, matte, Ni content"]["t_2024"] == "40074", "USGS and Boliden no longer agree on 2024 matte"),
        (plants_n == 9, "the plant register no longer has nine rows"),
        (R["ore"]["kg"][year] == 0 and R["ferronickel"]["share"][2022] < 0.01, "Russian ore or ferronickel imports no longer read as stated"),
        (R["matte"]["share"][2024] > 0.99, "Russia's 2024 share of EU matte imports is no longer over 99%"),
        (sum(int(p["output_2025_t"]) for p in plants if p["plant"] == "Harjavalta smelter") == sum(gq), "the register and the quarterly matte figures differ"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("nickel page text no longer matches the European data: " + message)
    return res


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def month_name(ym):
    return f"{MONTHS[int(ym[5:7]) - 1]} {ym[:4]}"


def day_name(ymd):
    return f"{int(ymd[8:10])} {MONTHS[int(ymd[5:7]) - 1]} {ymd[:4]}"


def rnd(x, step=1000):
    """A Modelled tonnage rounded to the nearest step, as text."""
    return f"{round(x / step) * step:,.0f}"


def t_(kg):
    """Tonnes from kilograms, as text."""
    return f"{kg / 1000:,.0f}"


def chart_russia(quarters):
    """Quarterly EU imports of Russian-origin matte and metal, thousand tonnes."""
    left, plot, h = 70, 300, 9
    top = max(max(x["matte"], x["metal"]) for x in quarters)
    body, y = [], 28
    for x in quarters:
        for value, fill, name in ((x["matte"], NAVY, "nickel matte"), (x["metal"], TEAL, "unwrought nickel")):
            w = value / top * plot
            body.append(bar(left, y, w, h, fill, f"{x['label']}: {value / 1e6:.1f} thousand tonnes of {name} of Russian origin")
                        + f'<text x="{left + max(w, 1) + 5:.1f}" y="{y + 8}" fill="{INK}">{value / 1e6:.1f}</text>')
            y += h + 1
        body.append(f'<text x="{left - 6}" y="{y - h + 1}" fill="{INK}" text-anchor="end">{x["label"]}</text>')
        y += 5
    legend = (f'<rect x="{left}" y="4" width="10" height="10" rx="2" fill="{NAVY}"/><text x="{left + 15}" y="13" fill="{INK}">nickel matte</text>'
              f'<rect x="{left + 110}" y="4" width="10" height="10" rx="2" fill="{TEAL}"/><text x="{left + 125}" y="13" fill="{INK}">unwrought nickel</text>')
    return (f'<svg viewBox="0 0 480 {y}" role="img" aria-label="EU-27 imports of Russian-origin nickel matte and unwrought nickel by quarter, thousand tonnes" '
            f'style="{FONT};font-size:11.5px">' + legend + f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 4}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def flag_cell(rec):
    """A PRODCOM EU-27 quantity in tonnes with Eurostat's flag and rounding base."""
    if not rec or not rec.get("eu27") or rec["eu27"].get("quantity") is None:
        return "not published"
    e = rec["eu27"]
    text = f'{e["quantity"] / 1000:,.0f}'
    if e.get("quantity_flag") == ":R":
        text += f' R ({e["quantity_base"] / 1000:,.0f})' if e.get("quantity_base") else " R"
    elif e.get("quantity_flag") == ":E":
        text += " E"
    return text


def render_europe(inputs, eu, trade_eu_matte_ru):
    src = inputs["sources"]
    pl = {p["plant"]: p for p in eu["plants"]}
    q = inputs["europe"]["quotes"]
    L, R, M, S = eu["lines"], eu["russia"], eu["modelled"], eu["stainless"]
    y = eu["year"]
    pct0 = lambda x: pct(x)
    imp_rows = []
    for k, codes, label in EU_LINES:
        l = L[k]
        code_txt = " and ".join(f"{c[:4]} {c[4:6]} {c[6:]}" for c in codes)
        imp_rows.append("<tr>" + f'<th scope="row">{escape(label)}</th><td>{code_txt}</td><td class="n">{t_(l["kg"])}</td>'
                        f'<td class="n">{l["eur"] / 1e6:,.1f}</td><td class="n">{l["eur_per_kg"]:.2f}</td>'
                        f'<td>{escape("; ".join(f"{o} {pct0(s)}" for o, s, _ in l["origins"] if s >= 0.005))}</td>'
                        f'<td>{escape("; ".join(f"{m} {pct0(s)}" for m, s in l["members"] if s >= 0.005))}</td><td class="n">{t_(l["export_kg"])}</td></tr>')
    ru_rows = []
    for yy in range(2019, y + 1):
        ru_rows.append(row(str(yy), [t_(R["matte"]["kg"][yy]), pct(R["matte"]["share"][yy], 1), t_(R["metal"]["kg"][yy]), pct(R["metal"]["share"][yy]),
                                     f'{eu["price"]["annual"][yy]:,.0f}']))
    content_rows = []
    pr = load(DATA / "practice.json")
    labels = {"metal": ("Unwrought nickel, not alloyed", "at least 99% (legal definition); 100% at most"),
              "ferronickel": ("Ferronickel", "each origin's content in US imports; Indonesia 12.2% to 14.6%; other origins 20.6% to 40.4%"),
              "sulphate": ("Nickel sulphates", "22.3% (hexahydrate) or 20.9% (heptahydrate), chemical formula"),
              "matte": ("Nickel mattes", "40% (USGS estimate for Russian matte shipped to Finland) to 78% (the highest matte grade USGS reports)")}
    for k in ("metal", "ferronickel", "matte", "sulphate"):
        c, lo, hi = M["content_t"][k]
        content_rows.append("<tr>" + f'<th scope="row">{labels[k][0]}</th><td class="n">{t_(L[k]["kg"])}</td><td>{escape(labels[k][1])}</td>'
                            f'<td class="n">{rnd(c, 100)}</td><td class="n">{rnd(lo, 100)} to {rnd(hi, 100)}</td></tr>')
    pc_rows = []
    for label, cells in eu["prodcom_rows"]:
        last = cells[y] or {}
        pub = "; ".join(f'{COUNTRY.get(c, c)} {v["quantity"] / 1000:,.0f}' for c, v in sorted(last.get("published", {}).items())
                        if v.get("quantity")) or "none"
        conf = ", ".join(COUNTRY.get(c, c) for c in sorted(last.get("confidential", []))) or "none"
        pc_rows.append("<tr>" + f'<th scope="row">{escape(label)}</th>' + "".join(f'<td class="n">{flag_cell(cells[yy])}</td>' for yy in range(2021, y + 1))
                       + f"<td>{escape(pub)}</td><td>{escape(conf)}</td></tr>")
    us_rows = []
    for r in eu["usgs"].values():
        us_rows.append(row(f'{r["country"]}: {r["row"].replace("Ni content", "nickel content")}',
                           [f'{int(r[f"t_{yy}"]):,}' + ("e" if str(yy) in r["estimated_years"].split() else "") for yy in range(2020, 2025)]))
    plant_rows = []
    for p in eu["plants"]:
        links = " ".join(f'<a href="{escape(u, quote=True)}">[{i + 1}]</a>' for i, u in enumerate(p["sources"].split()))
        cap = f'{int(p["capacity_t"]):,}' if p["capacity_t"] else "not stated"
        o24 = f'{int(p["output_2024_t"]):,}' if p["output_2024_t"] else "not published"
        o25 = f'{int(p["output_2025_t"]):,}' if p["output_2025_t"] else "not published"
        plant_rows.append("<tr>" + f'<th scope="row">{escape(p["operator"])}, {escape(p["plant"])} ({escape(p["country"])})</th>'
                          f'<td>{escape(p["stage"])}: {escape(p["product"])}</td><td>{escape(p["status"])}</td><td class="n">{cap}</td>'
                          f'<td>{escape(p["capacity_basis"])}</td><td class="n">{o24}</td><td class="n">{o25}</td><td>{escape(p["output_basis"])}</td>'
                          f'<td>{escape(p["feed"])}</td><td>{escape(p["class"])} {links}</td></tr>')
    legal = read_csv("legal_events.csv")
    legal_rows = ["<tr>" + f'<th scope="row">{day_name(e["date"])}</th><td>{escape(e["instrument"])}</td><td>{escape(e["products"])}</td>'
                  f'<td>“{escape(e["quote"])}”</td></tr>' for e in legal]
    st_rows = []
    for yy in S["years"]:
        st_rows.append(row(str(yy), [f'{S["total"][yy] / 1e9:.2f}', f'{S["ge"][yy] / 1e9:.2f}', f'{S["lt"][yy] / 1e9:.2f}',
                                     f'{S["not_stated"][yy] / 1e9:.2f}', f'{S["indonesia"][yy] / 1e6:,.1f}']))
    pm = eu["price"]["monthly"]
    fi, fi24 = eu["prodcom_finland"], eu["prodcom_finland_2024"]
    us = eu["usgs"]
    sp = eu["sulphate_prod"]
    lab = lambda k, label=None: link(src, k, label)
    v = {
        "eu_year": y, "eu_last_month": month_name(eu["last_month"]), "mat_ru_s": pct(R["matte"]["share"][y], 1), "eu_imports_rows": "\n".join(imp_rows), "eu_ru_rows": "\n".join(ru_rows),
        "eu_content_rows": "\n".join(content_rows), "eu_pc_rows": "\n".join(pc_rows), "eu_usgs_rows": "\n".join(us_rows),
        "eu_plant_rows": "\n".join(plant_rows), "eu_legal_rows": "\n".join(legal_rows), "eu_st_rows": "\n".join(st_rows),
        "chart_russia": chart_russia(R["quarters"]),
        "m_kt": t_(L["metal"]["kg"]), "m_no": pct(L["metal"]["origins"][0][1]), "m_ca": pct(L["metal"]["origins"][1][1]),
        "m_third": L["metal"]["origins"][2][0], "m_third_s": pct(L["metal"]["origins"][2][1]),
        "m_nl": pct(L["metal"]["members"][0][1]), "m_eurkg": f'{L["metal"]["eur_per_kg"]:.2f}', "m_exp": t_(L["metal"]["export_kg"]),
        "m_2019": t_(L["metal"]["by_year_kg"][2019]),
        "fn_kt": t_(L["ferronickel"]["kg"]), "fn_br": pct(L["ferronickel"]["origins"][0][1]), "fn_id": pct(L["ferronickel"]["origins"][1][1]),
        "mat_kt": t_(L["matte"]["kg"]), "mat_eur": f'{L["matte"]["eur"] / 1e6:,.0f}', "mat_exp": t_(L["matte"]["export_kg"]),
        "mat_exp_no": pct(dict(L["matte"]["destinations"]).get("Norway", 0)),
        "ore_kt": t_(L["ore"]["kg"]), "ore_fi": pct(L["ore"]["members"][0][1]),
        "ore_o1": L["ore"]["origins"][0][0], "ore_o1s": pct(L["ore"]["origins"][0][1]), "ore_o2": L["ore"]["origins"][1][0],
        "ore_o2s": pct(L["ore"]["origins"][1][1]), "ore_o3": L["ore"]["origins"][2][0], "ore_o3s": pct(L["ore"]["origins"][2][1]),
        "int_kt": f'{L["intermediates"]["kg"] / 1e6:,.1f}', "int_o1": L["intermediates"]["origins"][0][0], "int_o1s": pct(L["intermediates"]["origins"][0][1]),
        "int_exp": t_(L["intermediates"]["export_kg"]),
        "sul_kt": f'{L["sulphate"]["kg"] / 1e6:,.1f}', "sul_exp": f'{L["sulphate"]["export_kg"] / 1e6:,.1f}',
        "sul_o1": L["sulphate"]["origins"][0][0], "sul_o1s": pct(L["sulphate"]["origins"][0][1]),
        "sul_2022": f'{L["sulphate"]["by_year_kg"][2022] / 1e6:,.1f}',
        "sul_prod": f'{sp.get("quantity", 0) / 1e6:,.0f}', "sul_prod_base": f'{(sp.get("quantity_base") or 0) / 1e6:,.0f}',
        "alloy_kt": t_(L["alloy"]["kg"]), "scrap_kt": t_(L["scrap"]["kg"]), "scrap_exp": t_(L["scrap"]["export_kg"]),
        "ru_mat_kt": t_(R["matte"]["kg"][y]), "ru_mat_eur": f'{R["matte"]["eur"][y] / 1e6:,.0f}', "ru_met_kt": t_(R["metal"]["kg"][y]),
        "ru_met_s": pct(R["metal"]["share"][y]), "ru_met_s19": pct(R["metal"]["share"][2019]), "ru_met_s22": pct(R["metal"]["share"][2022]),
        "ru_met_s24": pct(R["metal"]["share"][2024]), "ru_met_s23": pct(R["metal"]["share"][2023]),
        "ru_met_nl": pct(R["metal"]["netherlands_share"]), "ru_q1_22": f'{R["metal_q1_2022"] / 1e6:.1f}',
        "ru_qmax": f'{R["metal_max_from_2023q3"] / 1e6:.1f}', "ru_q_before": f'{R["metal_mean_before_apr2024"] / 1e6:.1f}',
        "ru_q_after": f'{R["metal_mean_after_apr2024"] / 1e6:.1f}', "ru_mat_qmin": f'{R["matte_min_q"] / 1e6:.1f}',
        "ru_26_months": len(R["months_2026"]), "ru_26_months_w": WORDS[len(R["months_2026"])] if len(R["months_2026"]) < len(WORDS) else str(len(R["months_2026"])), "ru_26_mat": t_(R["matte_2026"]), "ru_26_met": t_(R["metal_2026"]),
        "mod_total": rnd(M["central_total_t"]), "mod_total_78": rnd(M["total_at_78_t"]), "mod_fn_ni": rnd(M["content_t"]["ferronickel"][0]), "mod_ru_lo": pct(M["russia_share"][0]), "mod_ru_hi": pct(M["russia_share"][1]),
        "mod_mat_share": pct(M["matte_share_of_central"]), "mod_fn": rnd(M["content_t"]["ferronickel"][0]),
        "mod_fn_meas": pct(M["fn_measured_share"]), "mod_metal": rnd(M["content_t"]["metal"][0]),
        "st_ge": f'{S["ge"][y] / 1e9:.2f}', "st_ge23": f'{S["ge"][S["years"][0]] / 1e9:.2f}', "st_y0": S["years"][0],
        "st_id": pct(S["ge_top"][0][1]), "st_id_t": f'{S["indonesia"][y] / 1e6:,.0f}', "st_id23_t": f'{S["indonesia"][S["years"][0]] / 1e6:,.0f}',
        "st_o2": S["ge_top"][1][0], "st_o2s": pct(S["ge_top"][1][1]), "st_o3": S["ge_top"][2][0], "st_o3s": pct(S["ge_top"][2][1]),
        "st_ni_lo": rnd(S["nickel_t"][0]), "st_ni_mid": rnd(S["nickel_t"][1]), "st_ni_hi": rnd(S["nickel_t"][2]),
        "st_lt": f'{S["lt"][y] / 1e9:.2f}', "st_lt_max": rnd(S["lt_nickel_max_t"]), "st_ns": f'{S["not_stated"][y] / 1e9:.2f}',
        "p_2019": f'{eu["price"]["annual"][2019]:,.0f}', "p_2022": f'{eu["price"]["annual"][2022]:,.0f}', "p_2025": f'{eu["price"]["annual"][2025]:,.0f}',
        "p_mar22": f'{pm["2022-03"]:,}', "p_feb22": f'{pm["2022-02"]:,}', "p_last": f'{pm[eu["price"]["last_month"]]:,}',
        "p_last_month": month_name(eu["price"]["last_month"]),
        "fi_pc_metal": f'{fi["Nickel, not alloyed, unwrought"] / 1000:,.0f}', "fi_pc_sul": f'{fi["Sulphates of nickel"] / 1000:,.0f}',
        "fi_pc_matte": f'{fi["Nickel mattes"] / 1000:,.0f}', "fi_pc_matte24": f'{fi24["Nickel mattes"]:,}',
        "fi_pc_ore24": f'{fi24["Nickel ores and concentrates"]:,}',
        "us_fi_ref": f'{int(us["Finland|Nickel, refinery, metal, Ni content"]["t_2024"]):,}',
        "us_fi_mine": f'{int(us["Finland|Nickel, mine, Ni content"]["t_2024"]):,}',
        "us_fr_ref": f'{int(us["France|Nickel, refinery, metal, Ni content"]["t_2024"]):,}',
        "us_no_ref": f'{int(us["Norway|Nickel, refinery, metal, Ni content"]["t_2024"]):,}',
        "crm_eol": pct(inputs["europe"]["crm2023"]["eol_rir_nickel"]), "crm_ir": pct(inputs["europe"]["crm2023"]["import_reliance_nickel"]),
        "q_crm_sourcing": escape(q["crm_eu_sourcing"]), "q_crm_def": escape(q["crm_eol_rir_definition"]),
        "q_boliden_only": escape(q["boliden_only_smelter"]), "q_boliden_dist": escape(q["boliden_disturbances"]),
        "q_terrafame_record": escape(q["terrafame_record"]), "q_terrafame_largest": escape(q["terrafame_largest"]),
        "q_basf": escape(q["basf_harjavalta"]), "q_usgs_matte_fi": escape(q["usgs_matte_finland"]),
        "glen_own": f'{inputs["europe"]["glencore_own_sourced_2025_t"]:,}',
        "bol_25": f'{int(pl["Harjavalta smelter"]["output_2025_t"]):,}', "bol_24": f'{int(pl["Harjavalta smelter"]["output_2024_t"]):,}',
        "kev_25": f'{int(pl["Kevitsa mine"]["output_2025_t"]):,}', "kev_24": f'{int(pl["Kevitsa mine"]["output_2024_t"]):,}',
        "nik_25": f'{int(pl["Nikkelverk refinery"]["output_2025_t"]):,}',
        "fi_rest": f'{round((int(us["Finland|Nickel, mine, Ni content"]["t_2024"]) - int(pl["Kevitsa mine"]["output_2024_t"])) / 100) * 100:,}',
        "ru_fn22": pct(R["ferronickel"]["share"][2022], 1),
        "baci_eu_matte_ru": pct(trade_eu_matte_ru), "eu_matte_ru24": pct(R["matte"]["share"][2024], 1),
    }
    for key in ("comext", "prodcom", "cn_file", "myb_finland", "myb_france", "myb_greece", "myb_norway", "myb2021", "boliden_q4", "boliden_ar",
                "glencore", "terrafame", "basf", "larco_hradf", "eu_dec_2025_840", "eu_reg_2026_1848", "ofac_2024",
                "treasury_2024", "uk_2024", "ewhc_2023", "worldbank", "japan_tariff", "us_hts", "crm2023", "cliffs_304", "cliffs_316",
                "battery_study", "steel_study"):
        v["se_" + key] = lab(key)[:-1]
    return v


LABELS = {"mcs2026": "USGS, nickel, 2026 edition", "mcs2025": "USGS, nickel, 2025 edition", "mcs2024": "USGS, nickel, 2024 edition",
          "mcs2020": "USGS, nickel, 2020 edition", "mcs2018": "USGS, nickel, 2018 edition", "mcs2017": "USGS, nickel, 2017 edition",
          "mcs2016": "USGS, nickel, 2016 edition", "mcs2015": "USGS, nickel, 2015 edition", "mcs2002": "USGS, nickel, 2002 edition",
          "myb2023": "USGS Minerals Yearbook 2023, nickel", "myb2022": "USGS Minerals Yearbook 2022, nickel", "myb2018": "USGS Minerals Yearbook 2018, nickel",
          "myb2014": "USGS Minerals Yearbook 2014, nickel", "myb_indonesia": "USGS Minerals Yearbook 2024, Indonesia",
          "myb_philippines": "USGS Minerals Yearbook 2024, Philippines", "myb_new_caledonia": "USGS Minerals Yearbook 2024, New Caledonia",
          "oecd_raw": "OECD, report on steelmaking raw materials, 2025 edition", "iea2026": "IEA, Global Critical Minerals Outlook 2026",
          "wto_ds592": "WTO, dispute DS592", "wto_panel": "WTO, panel report WT/DS592/R", "pp19_2025": "Indonesia, Government Regulation No. 19/2025",
          "esdm_2024": "Indonesia, mining directorate, report for 2024", "esdm_2025": "Indonesia, mining directorate, report for 2025",
          "nickel_institute": "Nickel Institute, 2025", "wco_ch75": "WCO, HS 2017, Chapter 75", "wco_ch72": "WCO, HS 2017, Chapter 72",
          "wco_ch28": "WCO, HS 2017, Chapter 28", "wco_ch26": "WCO, HS 2017, Chapter 26", "steel_study": "Steel alloying metals, evidence review",
          "baci": "CEPII BACI V202601"}


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    results["europe"] = europe(inputs)
    m, t, p = results["mine"], results["trade_by_weight"], results["primary_production"]
    data = {
        "title": "Nickel chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Stainless + battery Ni", "stage": "Smelting of laterite ore", "mechanism": "policy",
            "physics": ("Indonesia prohibits the export of nickel ore (January 2014, eased 2017 to 2019, in full since January 2020). "
                        f'The ore is smelted there into nickel pig iron, matte and hydroxide, and {pct(min(results["indonesia_trade"]["to_china"].values()))} to '
                        f'{pct(max(results["indonesia_trade"]["to_china"].values()))} of each exported form went to China in {results["trade_year"]}. '
                        "USGS and the OECD attribute the smelters to the ban; the IEA lists it among several conditions"),
            "holder": "Indonesia (mining and smelting) · China (main buyer of the intermediates)",
            "share": (f'{pct(m["leader_share_2024"])} of nickel mined (2024); {pct(t["ferronickel"]["leader_share"])} of traded ferronickel and '
                      f'nickel pig iron by weight (2024); {pct(p["indonesia_share"]["2023"])} of primary nickel output (2023, USGS)'),
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote nickel_chain.json and nickel-chain.html: Indonesia %s of nickel mined (2024), %s of ferronickel trade, %s of primary nickel (2023); "
          "largest metal exporter %s %s" % (pct(m["leader_share_2024"]), pct(t["ferronickel"]["leader_share"]), pct(p["indonesia_share"]["2023"]),
                                           t["metal"]["leader"], pct(t["metal"]["leader_share"])))


if __name__ == "__main__":
    build()
