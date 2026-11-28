"""Build the static nickel study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed on 26 Nov 2026 and checked against the saved sources on 28 Nov 2026), article.html.in,
out/nickel_tonnage.json (trade by weight and each market's suppliers, written by extract_trade.py),
out/nickel_trade.json (trade by value, written by extract_baci.py) and, for one paragraph and one consistency
check, ../steel-alloys-chain/out/steel_chain.json. No network access. Run from the repository root:
    python nickel-chain/record_nickel.py
"""
from __future__ import annotations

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
        "id_alloy_2024": kt(prim["indonesia_alloy_2024"]), "id_alloy_mine": pct(prim["indonesia_alloy_over_mine_2024"]),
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
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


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
