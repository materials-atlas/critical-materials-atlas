"""Build the static steel-alloying-metals study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 25 Nov 2026, Europe block added
13 Dec 2026), article.html.in, out/steel_exposure.json (trade by weight and each market's suppliers, written by
extract_exposure.py), out/steel_trade.json (trade by value, written by extract_baci.py), content_inputs.json, and the
tables in data/ (EU imports by line, origin, member state and month; PRODCOM; plants; dated statements and legal
texts; recycling rates; Japan's ferronickel lines; US chromium ore lines; USGS output by country), written by
pull_europe_steel.py or transcribed by hand. No network access. Run from the repository root:
    python steel-alloys-chain/record_steel.py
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
EXPOSURE = HERE / "out" / "steel_exposure.json"
TRADE = HERE / "out" / "steel_trade.json"
CONTENT = HERE / "content_inputs.json"
OUT = HERE / "out" / "steel_chain.json"
ARTICLE = HERE / "steel-alloys-chain.html"

TITLE = "Niobium has one main source; for steel's other alloying metals, exposure depends on the buyer"
DECK = ("Brazil mined 93% of the world's niobium in 2024 and supplied most of every large importer's ferroniobium. "
        "In 2024 Indonesia shipped 93% of traded ferronickel, almost all of it to China, and none of what the United States imported.")
METALS = ("niobium", "vanadium", "chromium", "manganese", "nickel", "molybdenum")
PRODUCTS = ("ferroniobium", "ferrovanadium", "ferrochromium", "ferromanganese", "ferronickel", "ferromolybdenum", "chromium_ore", "manganese_ore")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
CHARTED = ("ferroniobium", "ferrochromium", "ferronickel")
HUBS = ("Netherlands", "China", "Malaysia", "Singapore")     # countries that export ferroniobium and mine little or none
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
NAVY, TEAL, INK, MUT, RULE = "#15323a", "#0e7c74", "#1a1f24", "#667179", "#e6e9e8"
AMBER, GREY = "#b7791f", "#aab5ba"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
DATA = HERE / "data"
# EU products: key, label, Combined Nomenclature lines summed
EU_PRODUCTS = (
    ("ferrochromium_hc", "Ferrochromium, more than 4% carbon", ("72024110", "72024190")),
    ("ferrochromium_lc", "Ferrochromium, 4% carbon or less", ("72024910", "72024950", "72024990")),
    ("ferronickel", "Ferronickel", ("72026000",)),
    ("ferromanganese", "Ferromanganese", ("72021120", "72021180", "72021900")),
    ("silicomanganese", "Ferro-silico-manganese", ("72023000",)),
    ("ferrosilicon", "Ferrosilicon", ("72022100", "72022910", "72022990")),
    ("ferrovanadium", "Ferrovanadium", ("72029200",)),
    ("ferroniobium", "Ferroniobium", ("72029300",)),
    ("ferromolybdenum", "Ferromolybdenum", ("72027000",)),
    ("chromium_ore", "Chromium ores and concentrates", ("26100000",)),
    ("manganese_ore", "Manganese ores and concentrates", ("26020000",)),
)
LINE_TEXT = {"72024110": "more than 4% but not more than 6% carbon", "72024190": "more than 6% carbon",
             "72024910": "0.05% carbon or less", "72024950": "more than 0.05% but not more than 0.5% carbon",
             "72024990": "more than 0.5% but not more than 4% carbon"}
TOTAL, UNNAMED = "Extra-EU total", ("Not specified (commercial or military reasons)", "Not specified")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def contained_metal(exposure, content, mine):
    """Restate 2024 trade in contained metal, with a low and a high figure where an origin's content is not measured."""
    by_code = exposure["exporters_by_code"]["codes"]
    groups = {"ferroniobium": ("niobium", ["720293"]), "ferrovanadium": ("vanadium", ["720292"]), "ferrochromium": ("chromium", ["720241", "720249"]),
              "ferromanganese": ("manganese", ["720211", "720219", "720230"]), "ferronickel": ("nickel", ["720260"]),
              "ferromolybdenum": ("molybdenum", ["720270"]), "manganese_ore": ("manganese", ["260200"])}
    ore = content["manganese_ore_grade_2023"]
    out = {}
    for key, (metal, codes) in groups.items():
        gross, low, high, measured = {}, {}, {}, 0.0
        for code in codes:
            for exporter, tonnes in by_code[code].items():
                if key == "manganese_ore":
                    known = exporter in ore["origins"]
                    lo = hi = ore["origins"].get(exporter, ore["world"])
                else:
                    spec = content["codes"][code]
                    rec = spec["origins"].get(exporter)
                    known = rec is not None
                    lo, hi = (rec.get("range", [rec["content"], rec["content"]]) if known else spec["other_origins"])
                gross[exporter] = gross.get(exporter, 0.0) + tonnes
                low[exporter] = low.get(exporter, 0.0) + tonnes * lo
                high[exporter] = high.get(exporter, 0.0) + tonnes * hi
                measured += tonnes if known else 0.0
        total_gross, total_low, total_high = sum(gross.values()), sum(low.values()), sum(high.values())

        def share(exporter):
            """Lowest and highest share of contained metal the exporter can have, given the ranges of the others."""
            others_low, others_high = total_low - low[exporter], total_high - high[exporter]
            return [low[exporter] / (low[exporter] + others_high), high[exporter] / (high[exporter] + others_low)]

        ranked = sorted(gross, key=gross.get, reverse=True)[:4]
        unit = mine[metal]["unit"] if metal in mine else None
        world = mine[metal]["world"] * (1000 if unit and unit.startswith("thousand") else 1) if metal in mine and "content" in unit else None
        out[key] = {"metal": metal, "gross_t": total_gross, "contained_t": [total_low, total_high],
                    "share_of_tonnage_with_measured_content": measured / total_gross,
                    "exporters": [{"name": e, "gross_share": gross[e] / total_gross, "contained_share": share(e),
                                   "content": [low[e] / gross[e], high[e] / gross[e]]} for e in ranked],
                    "mine_output_t": world,
                    "contained_over_mine_output": [total_low / world, total_high / world] if world else None}
    return out


def evaluate(inputs):
    mine = {}
    for metal in METALS:
        table = inputs["mine_production_2024"][metal]
        rows, world = table["rows"], table["world"]
        if abs(sum(rows.values()) / world - 1) > 0.01:
            raise SystemExit(f"{metal}: the country rows do not add to the published world total")
        ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
        mine[metal] = {"unit": table["unit"], "world": world, "leader": ranked[0], "leader_share": rows[ranked[0]] / world,
                       "second": ranked[1], "second_share": rows[ranked[1]] / world}

    exposure = load(EXPOSURE)
    year, base = str(exposure["years"][-1]), str(exposure["years"][0])
    trade = {}
    for key in PRODUCTS:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        world = now["world"]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            top = rec["top"][0]
            # a market that is, or contains, the leading exporter cannot import from it in this table
            own = market == now["world_leader"] or (market == "European Union" and now["world_leader"] in EU_MEMBERS)
            markets[market] = {"tonnes": rec["tonnes"], "share_of_world_trade": rec["tonnes"] / world["tonnes"],
                               "from_world_leader": None if own else rec["share_from_world_leader"], "largest_supplier": top["name"],
                               "largest_supplier_share": top["share"]}
        shares = [m["from_world_leader"] for m in markets.values() if m["from_world_leader"] is not None]
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "world_tonnes": world["tonnes"], "export_hhi": world["hhi"], "leader": now["world_leader"],
                      "leader_share": world["top"][0]["share"], "leader_share_base_year": then["world"]["top"][0]["share"],
                      "leader_base_year": then["world_leader"], "markets": markets,
                      "top_exporters": [(t["name"], t["share"]) for t in world["top"]],
                      "markets_led_by_leader": sum(1 for m in markets.values() if m["largest_supplier"] == now["world_leader"]),
                      "lowest_market_share": min(shares), "highest_market_share": max(shares)}

    india_now, india_then = (exposure["by_year"][y]["ferroniobium"]["markets"]["India"] for y in (year, base))
    nb_detail = {"india_tonnes": india_now["tonnes"], "india_via_hubs": sum(t["share"] for t in india_now["top"] if t["name"] in HUBS),
                 "india_largest_base_year": india_then["top"][0]["name"], "india_largest_share_base_year": india_then["top"][0]["share"],
                 "hub_share_of_world_exports": sum(s for n, s in trade["ferroniobium"]["top_exporters"] if n in HUBS),
                 "hubs_listed": [n for n, _ in trade["ferroniobium"]["top_exporters"] if n in HUBS]}
    cr = inputs["chromium"]
    fe = cr["ferrochrome_2023_t"]
    icda_total = sum(cr["icda_2025_kt"].values())
    chromium = {"china_ferrochrome_share_2023": fe["China"] / fe["World"], "south_africa_ferrochrome_share_2023": fe["South Africa"] / fe["World"],
                "china_ferrochrome_share_2025_icda": cr["icda_2025_kt"]["China"] / icda_total, "icda_total_2025_kt": icda_total,
                "south_africa_ore_share_of_mining": mine["chromium"]["leader_share"],
                "south_africa_ore_share_of_trade": trade["chromium_ore"]["leader_share"],
                "china_share_of_ore_imports": trade["chromium_ore"]["markets"]["China"]["share_of_world_trade"],
                "china_ferrochrome_imports_t": trade["ferrochromium"]["markets"]["China"]["tonnes"],
                "south_africa_ore_exports_t": trade["chromium_ore"]["leader_share"] * trade["chromium_ore"]["world_tonnes"],
                "south_africa_ore_output_kt": inputs["mine_production_2024"]["chromium"]["rows"]["South Africa"],
                "icda_south_africa_ore_share_2025": cr["icda_ore_2025_kt"]["South Africa"] / sum(cr["icda_ore_2025_kt"].values()),
                "icda_ore_total_2025_kt": sum(cr["icda_ore_2025_kt"].values())}
    nickel = {"indonesia_mine_share": mine["nickel"]["leader_share"], "indonesia_ferronickel_trade_share": trade["ferronickel"]["leader_share"],
              "indonesia_ferronickel_trade_share_base_year": trade["ferronickel"]["leader_share_base_year"],
              "china_share_of_ferronickel_imports": trade["ferronickel"]["markets"]["China"]["share_of_world_trade"],
              "world_ferronickel_tonnes": trade["ferronickel"]["world_tonnes"],
              "world_ferronickel_tonnes_base_year": exposure["by_year"][base]["ferronickel"]["world"]["tonnes"]}
    bi = inputs["base_inputs"]
    ore, coal = bi["iron_ore_usable_2024_kt"], bi["met_coal_exports_2024_mt"]
    base_inputs = {"australia_share_of_iron_ore_output": ore["Australia"] / ore["World"], "brazil_share_of_iron_ore_output": ore["Brazil"] / ore["World"],
                   "australia_share_of_met_coal_exports": coal["Australia"] / coal["Total"],
                   "top_two_share_of_iron_ore_exports": bi["iron_ore_trade_2025"]["exporter_shares"]["Australia"] + bi["iron_ore_trade_2025"]["exporter_shares"]["Brazil"]}
    rv = inputs["revisions_of_2024"]
    revisions = {"vanadium_china_share_mcs2025": rv["vanadium_china"]["mcs2025"] / rv["vanadium_china"]["world_mcs2025"],
                 "vanadium_china_share_mcs2026": rv["vanadium_china"]["mcs2026"] / rv["vanadium_china"]["world_mcs2026"],
                 "chromium_south_africa_share_mcs2025": rv["chromium_south_africa"]["mcs2025"] / rv["chromium_south_africa"]["world_mcs2025"],
                 "chromium_south_africa_share_mcs2026": rv["chromium_south_africa"]["mcs2026"] / rv["chromium_south_africa"]["world_mcs2026"]}

    nb, ni, fc = trade["ferroniobium"], trade["ferronickel"], trade["ferrochromium"]
    checks = [
        (mine["niobium"]["leader"] == "Brazil" and 0.92 < mine["niobium"]["leader_share"] < 0.94, "Brazil's share of niobium mining is no longer 93%"),
        (nb["leader"] == "Brazil" and all(m["largest_supplier"] == "Brazil" for m in nb["markets"].values()) and nb["lowest_market_share"] > 0.5,
         "Brazil is no longer the largest ferroniobium supplier of every market, with more than half of each"),
        (ni["leader"] == "Indonesia" and 0.925 <= ni["leader_share"] < 0.935 and ni["markets"]["United States"]["from_world_leader"] == 0
         and ni["markets"]["China"]["from_world_leader"] > 0.95 and ni["markets"]["China"]["share_of_world_trade"] > 0.9,
         "the ferronickel sentences in the deck no longer match the data"),
        (fc["leader"] == "South Africa" and fc["markets"]["Japan"]["largest_supplier"] == "Kazakhstan", "the ferrochromium reading has changed"),
        (0.48 < chromium["china_ferrochrome_share_2023"] < 0.5, "China's 2023 ferrochromium share no longer reproduces the published 49%"),
        (all(abs(sum(cr["oecd_2024"][k].values()) - 1) < 0.002 for k in ("ferrochrome_shares", "chrome_ore_shares")),
         "the 2024 shares read from the OECD figure do not add to 100%"),
        (chromium["china_ferrochrome_share_2023"] < cr["oecd_2024"]["ferrochrome_shares"]["China"] < chromium["china_ferrochrome_share_2025_icda"],
         "the three ferrochromium shares for China are no longer in rising order"),
        (chromium["south_africa_ore_share_of_trade"] > 0.8 > 0.5 > chromium["south_africa_ore_share_of_mining"] > 0.44,
         "South Africa's shares of chromium ore mining and trade no longer read as the page states"),
        ([n for n, _ in trade["ferrovanadium"]["top_exporters"][:3]] == ["Austria", "China", "Czechia"] and mine["vanadium"]["leader"] == "China"
         and mine["vanadium"]["leader_share"] > 0.7, "the vanadium contrast between mining and ferrovanadium trade has changed"),
        (nb["markets_led_by_leader"] == 6 and fc["markets_led_by_leader"] == 5 and trade["manganese_ore"]["markets_led_by_leader"] == 5,
         "the counts of markets whose largest supplier is the world leader have changed"),
        (nb_detail["india_largest_base_year"] == "Singapore" and nb_detail["hubs_listed"] == list(HUBS) and 0.3 < nb_detail["india_via_hubs"] < 0.4,
         "the re-export reading for ferroniobium has changed"),
        (chromium["south_africa_ore_exports_t"] / 1000 > chromium["south_africa_ore_output_kt"], "South Africa's recorded ore exports no longer exceed the USGS output figure"),
        (mine["nickel"]["leader"] == "Indonesia" and 0.6 < mine["nickel"]["leader_share"] < 0.65, "Indonesia's share of nickel mining is no longer 62%"),
        (ni["markets"]["Japan"]["from_world_leader"] < 0.01 and ni["markets"]["India"]["largest_supplier"] == "Indonesia"
         and ni["markets"]["South Korea"]["largest_supplier"] == "Indonesia", "the ferronickel reading for Japan, India or South Korea has changed"),
        (mine["molybdenum"]["leader_share"] < mine["manganese"]["leader_share"] < mine["chromium"]["leader_share"] < 0.5,
         "the order of the chromium, manganese and molybdenum mine shares has changed"),
        (abs(sum(inputs["nickel"]["first_use_2024"].values()) - 1) < 0.005, "the nickel first-use shares do not add to 100%"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("steel-alloys page text no longer matches the data: " + message)
    content_in = load(CONTENT)
    contained = contained_metal(exposure, content_in, mine)
    by_code = exposure["exporters_by_code"]["codes"]
    # manganese ore: at these grades the trade record for South Africa carries more manganese than USGS has it mining
    mo = contained["manganese_ore"]
    sa_ore = by_code["260200"]["South Africa"] * content_in["manganese_ore_grade_2023"]["origins"]["South Africa"]
    sa_mine = inputs["mine_production_2024"]["manganese"]["rows"]["South Africa"] * 1000
    mo["south_africa_contained_over_its_mine_output"] = sa_ore / sa_mine
    mo["contained_over_mine_output"] = [(mo["contained_t"][0] - max(sa_ore - sa_mine, 0)) / mo["mine_output_t"], mo["contained_t"][1] / mo["mine_output_t"]]
    # how large the US sample is beside what each origin exports, for the two origins the ferrochromium result rests on
    us41 = content_in["codes"]["720241"]["origins"]
    sample = {c: us41[c]["gross_t"] / by_code["720241"][c] for c in ("South Africa", "Kazakhstan")}
    # ferronickel with Indonesian nickel pig iron at 10% nickel, the lowest grade the customs definition admits
    idt = by_code["720260"]["Indonesia"]
    fn_c = contained["ferronickel"]
    others_mid = (fn_c["contained_t"][0] + fn_c["contained_t"][1]) / 2 - idt * sum(content_in["codes"]["720260"]["origins"]["Indonesia"]["range"]) / 2
    extras = {"us_sample_share_of_exports_720241": sample, "indonesia_share_of_nickel_at_10_per_cent": idt * 0.10 / (idt * 0.10 + others_mid),
              "ferroniobium_at_documented_range_t": [contained["ferroniobium"]["gross_t"] * v for v in content_in["codes"]["720293"]["documented_range"]]}
    fcc, fnc = contained["ferrochromium"], contained["ferronickel"]
    content_checks = [
        ([e["name"] for e in fcc["exporters"][:2]] == ["South Africa", "Kazakhstan"]
         and fcc["exporters"][0]["contained_share"][1] < fcc["exporters"][0]["gross_share"]
         and fcc["exporters"][1]["contained_share"][0] > fcc["exporters"][1]["gross_share"],
         "ferrochromium: South Africa's share no longer falls, or Kazakhstan's no longer rises, in contained chromium"),
        (fnc["exporters"][0]["name"] == "Indonesia" and 0.8 < fnc["exporters"][0]["contained_share"][0]
         and fnc["exporters"][0]["contained_share"][1] < fnc["exporters"][0]["gross_share"],
         "ferronickel: Indonesia's share in contained nickel has left the range the page describes"),
        (all(abs(v["exporters"][0]["contained_share"][0] - v["exporters"][0]["gross_share"]) < 0.03 and
             abs(v["exporters"][0]["contained_share"][1] - v["exporters"][0]["gross_share"]) < 0.03
             for k, v in contained.items() if k in ("ferroniobium", "ferromanganese", "ferromolybdenum")),
         "an alloy described as little changed by the conversion now changes by more than three points"),
    ]
    for ok, message in content_checks:
        if not ok:
            raise SystemExit("steel-alloys page text no longer matches the data: " + message)
    eu, tables = europe(inputs, content_in)
    return {"trade_year": int(year), "base_year": int(base), "mine_2024": mine, "trade_by_weight": trade, "ferroniobium_detail": nb_detail,
            "contained_metal_2024": contained, "contained_metal_notes": extras,
            "chromium": chromium, "nickel": nickel,
            "base_inputs": base_inputs, "revisions_of_2024": revisions, "europe": eu, "_tables": tables}


# ---------------------------------------------------------------- Europe (added 13 December 2026)

def read_csv(name):
    with (DATA / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def eu_tables():
    """EU-27 imports from outside the EU: by product, year and origin (kg, eur); by member state; by month."""
    code2key = {c: k for k, _, cs in EU_PRODUCTS for c in cs}
    by_origin = defaultdict(lambda: [0, 0])
    by_line = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in read_csv("eu_imports_by_origin.csv"):
        key = code2key[r["cn8"]]
        by_origin[(key, int(r["year"]), r["origin"])][0] += int(r["kg"])
        by_origin[(key, int(r["year"]), r["origin"])][1] += int(r["eur"])
        by_line[(r["cn8"], int(r["year"]))][r["origin"]] = [int(r["kg"]), int(r["eur"])]
    by_member = defaultdict(lambda: [0, 0])
    for r in read_csv("eu_imports_by_member_state.csv"):
        k = (code2key[r["cn8"]], int(r["year"]), r["importer"], r["origin"])
        by_member[k][0] += int(r["kg"])
        by_member[k][1] += int(r["eur"])
    monthly = defaultdict(lambda: [0, 0])
    for r in read_csv("eu_imports_monthly.csv"):
        monthly[(r["product"], r["month"], r["importer"], r["origin"])] = [int(r["kg"]), int(r["eur"])]
    # every product: named origins add up to the published total
    for (key, year, origin), v in list(by_origin.items()):
        if origin == TOTAL:
            named = sum(w[0] for (k2, y2, o2), w in by_origin.items() if k2 == key and y2 == year and o2 != TOTAL)
            if named != v[0]:
                raise SystemExit(f"{key} {year}: origins do not add to the extra-EU total")
    return by_origin, by_line, by_member, monthly


def origins(by_origin, key, year):
    total = by_origin[(key, year, TOTAL)]
    rows = sorted(((o, v) for (k, y, o), v in by_origin.items() if k == key and y == year and o != TOTAL), key=lambda x: -x[1][0])
    return total, rows


def members(by_member, key, year):
    imp = defaultdict(lambda: [0, 0])
    for (k, y, m, o), v in by_member.items():
        if k == key and y == year:
            imp[m][0] += v[0]
            imp[m][1] += v[1]
    return sorted(imp.items(), key=lambda x: -x[1][0])


def from_origin(by_member, key, year, origin_set):
    out = defaultdict(int)
    for (k, y, m, o), v in by_member.items():
        if k == key and y == year and o in origin_set:
            out[m] += v[0]
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def count_nl_check(imports):
    return sum(1 for i in imports.values() if i["members"][0][0] == "Netherlands")


def europe(inputs, content):
    eu = inputs["europe"]
    by_origin, by_line, by_member, monthly = eu_tables()
    years = sorted({y for (_, y, _) in by_origin})
    last = years[-1]
    imports = {}
    for key, label, codes in EU_PRODUCTS:
        total, rows = origins(by_origin, key, last)
        mem = members(by_member, key, last)
        named = [r for r in rows if r[0] not in UNNAMED]
        imports[key] = {
            "label": label, "codes": list(codes), "kg": total[0], "eur": total[1], "eur_per_kg": total[1] / total[0],
            "top": [(o, v[0] / total[0], v[1] / total[1]) for o, v in named[:3]],
            "members": [(m, v[0] / total[0]) for m, v in mem[:3]],
            "series_kg": {y: by_origin[(key, y, TOTAL)][0] for y in years},
            "series_eur": {y: by_origin[(key, y, TOTAL)][1] for y in years},
        }
    # ferrochromium by carbon line
    fc_lines = {}
    for code in LINE_TEXT:
        cells = by_line[(code, last)]
        t = cells[TOTAL]
        named = sorted(((o, v) for o, v in cells.items() if o != TOTAL and o not in UNNAMED), key=lambda x: -x[1][0])
        fc_lines[code] = {"kg": t[0], "eur": t[1], "eur_per_kg": t[1] / t[0] if t[0] else 0,
                          "top": [(o, v[0] / t[0]) for o, v in named[:2]]}
    hc_share_6 = fc_lines["72024190"]["kg"] / (fc_lines["72024190"]["kg"] + fc_lines["72024110"]["kg"])

    # Modelled contained chromium in EU high-carbon ferrochromium imports: US-measured content by origin, then the
    # association's band edges for the kind of alloy that content indicates
    cr41 = content["codes"]["720241"]["origins"]
    alias = {"Türkiye": "Turkey"}
    icda = eu["ferrochromium_ranges_icda"]
    total_hc, rows_hc = origins(by_origin, "ferrochromium_hc", last)
    central = low = high = 0.0
    measured = 0
    for o, v in rows_hc:
        rec = cr41.get(alias.get(o, o))
        t = v[0] / 1000
        c = rec["content"] if rec else sum(content["codes"]["720241"]["other_origins"]) / 2
        band = icda["charge_chrome"] if c < 0.58 else icda["high_carbon"]
        central += t * c
        low += t * band[0]
        high += t * band[1]
        measured += v[0] if rec else 0
    fc_contained = {"central_t": central, "low_t": low, "high_t": high, "measured_share": measured / total_hc[0]}

    # chromium ore restated in chromium (Modelled)
    ore_t = by_origin[("chromium_ore", last, TOTAL)][0] / 1000
    k = eu["chromium_in_cr2o3"]["value"]
    g = eu["chromite_grade_usgs_assumption"]["value"]
    rg = eu["chromite_grade_range"]
    ore_cr = {"gross_t": ore_t, "central_t": ore_t * g * k, "low_t": ore_t * rg["low"] * k, "high_t": ore_t * rg["high"] * k}
    us_ore = {}
    for r in read_csv("us_chromium_ore.csv"):
        us_ore[(int(r["year"]), r["hts10"], r["origin"])] = (int(r["gross_t"]), int(r["cr2o3_t"]))
    sa40 = us_ore[(2024, "2610000040", "South Africa")]
    sa46 = us_ore[(2024, "2610000060", "South Africa")]
    us_lines = {"sa_40_46_grade": sa40[1] / sa40[0], "sa_40_46_t": sa40[0], "sa_46_grade": sa46[1] / sa46[0], "sa_46_t": sa46[0]}

    # Modelled chromium inside imported stainless steel (chapter 72 headings 7218-7223)
    st = defaultdict(int)
    st_origin = defaultdict(int)
    for r in read_csv("eu_stainless_trade.csv"):
        if r["origin"] == TOTAL:
            st[(r["flow"], int(r["year"]))] += int(r["kg"])
        elif r["flow"] == "imports":
            st_origin[(r["origin"], int(r["year"]))] += int(r["kg"])
    sc = eu["stainless_chromium"]
    st_imp = st[("imports", last)] / 1000
    stainless = {"imports_t": st_imp, "exports_t": st[("exports", last)] / 1000,
                 "imports_t_2023": st[("imports", 2023)] / 1000,
                 "indonesia_t": st_origin[("Indonesia", last)] / 1000, "indonesia_t_2023": st_origin[("Indonesia", 2023)] / 1000,
                 "cr_low_t": st_imp * sc["minimum"], "cr_central_t": st_imp * sc["central"], "cr_high_t": st_imp * sc["high"]}

    # ferronickel: Indonesian share, unit values, implied content (Modelled), Japan's lines
    fn = {}
    for y in years:
        t = by_origin[("ferronickel", y, TOTAL)]
        idn = by_origin[("ferronickel", y, "Indonesia")]
        fn[y] = {"kg": t[0], "indonesia_kg": idn[0], "indonesia_share": idn[0] / t[0],
                 "indonesia_eur_per_kg": idn[1] / idn[0] if idn[0] else None}
    br24, id24 = by_origin[("ferronickel", 2024, "Brazil")], by_origin[("ferronickel", 2024, "Indonesia")]
    uv_ratio = (id24[1] / id24[0]) / (br24[1] / br24[0])
    implied_ni = uv_ratio * eu["brazil_ferronickel_content_us"]["value"]
    fn_members_2024 = from_origin(by_member, "ferronickel", 2024, {"Indonesia"})
    jp = defaultdict(lambda: [0, 0])
    for r in read_csv("japan_ferronickel.csv"):
        jp[(int(r["year"]), r["code"][-3:])][0] += int(r["kg"])
        jp[(int(r["year"]), r["code"][-3:])][1] += int(r["value_thousand_yen"])
    japan = {y: jp[(y, "010")][0] / (jp[(y, "010")][0] + jp[(y, "090")][0]) for y in range(2019, 2026)}

    # episode 1: Russian ferro-alloys and the EU import ban
    ru = {}
    for key in ("ferrochromium_hc", "ferrochromium_lc", "ferronickel", "ferromanganese", "silicomanganese", "ferrosilicon"):
        for y in years:
            ru[(key, y)] = by_origin[(key, y, "Russia")][0]
    months = sorted({m for (_, m, _, _) in monthly})
    ru_month = {m: sum(monthly[(k, m, "EU-27", "Russia")][0] for k in ("ferrochromium_hc", "ferrochromium_lc")) for m in months}
    after = [m for m in months if m >= "2024-12"]
    ru_after_max = max(ru_month[m] for m in after)
    ru_after_total = sum(ru_month[m] for m in after)
    ru_after_months = sum(1 for m in after if ru_month[m] > 0)
    ru_2024_members = from_origin(by_member, "ferrochromium_lc", 2024, {"Russia"})
    lc22, lc24, lc25 = (origins(by_origin, "ferrochromium_lc", y) for y in (2022, 2024, 2025))
    russia = {
        "lc_share": {y: by_origin[("ferrochromium_lc", y, "Russia")][0] / by_origin[("ferrochromium_lc", y, TOTAL)][0] for y in years},
        "hc_share": {y: by_origin[("ferrochromium_hc", y, "Russia")][0] / by_origin[("ferrochromium_hc", y, TOTAL)][0] for y in years},
        "lc_t": {y: by_origin[("ferrochromium_lc", y, "Russia")][0] / 1000 for y in years},
        "hc_t": {y: by_origin[("ferrochromium_hc", y, "Russia")][0] / 1000 for y in years},
        "month": ru_month, "after_max_t": ru_after_max / 1000, "after_total_t": ru_after_total / 1000, "after_months": ru_after_months,
        "after_window": [after[0], after[-1]],
        "mar_2022_t": ru_month["2022-03"] / 1000,
        "nl_share_2024": ru_2024_members.get("Netherlands", 0) / sum(ru_2024_members.values()),
        "lc_2025_top": [(o, v[0] / lc25[0][0]) for o, v in lc25[1] if o not in UNNAMED][:3],
        "lc_total_t": {y: by_origin[("ferrochromium_lc", y, TOTAL)][0] / 1000 for y in years},
    }

    # episode 2: South Africa and Zimbabwe, 2024 to 2025, high-carbon ferrochromium by member state
    sz = {"South Africa", "Zimbabwe"}
    sz24, sz25 = (from_origin(by_member, "ferrochromium_hc", y, sz) for y in (2024, 2025))
    sz_tot = {y: sum(by_origin[("ferrochromium_hc", y, o)][0] for o in sz) / 1000 for y in years}
    southern = {"t": sz_tot, "change": sz_tot[2025] / sz_tot[2024] - 1,
                "members": [(m, sz24.get(m, 0) / 1000, sz25.get(m, 0) / 1000) for m in sorted(set(sz24) | set(sz25), key=lambda m: -sz25.get(m, 0))][:5],
                "share_2025": sz_tot[2025] * 1000 / by_origin[("ferrochromium_hc", 2025, TOTAL)][0]}

    # episode 3: the safeguard of 18 November 2025, December to September against a year earlier
    def window(key, origin, a, b, i=0):
        return sum(monthly[(key, m, "EU-27", origin)][i] for m in months if a <= m <= b)
    sg = {}
    for key in ("ferrosilicon", "ferromanganese", "silicomanganese"):
        rec = {}
        for o in ("Norway", "Iceland", TOTAL):
            before, after_ = window(key, o, "2024-12", "2025-09"), window(key, o, "2025-12", "2026-09")
            vb, va = window(key, o, "2024-12", "2025-09", 1), window(key, o, "2025-12", "2026-09", 1)
            rec[o] = {"before_t": before / 1000, "after_t": after_ / 1000, "change": (after_ / before - 1) if before else None,
                      "eur_kg_before": vb / before if before else None, "eur_kg_after": va / after_ if after_ else None}
        other_b = rec[TOTAL]["before_t"] - rec["Norway"]["before_t"] - rec["Iceland"]["before_t"]
        other_a = rec[TOTAL]["after_t"] - rec["Norway"]["after_t"] - rec["Iceland"]["after_t"]
        rec["Other origins"] = {"before_t": other_b, "after_t": other_a, "change": other_a / other_b - 1}
        sg[key] = rec
    eea24 = sum(by_origin[(k, 2024, o)][0] for k in ("ferrosilicon", "ferromanganese", "silicomanganese") for o in ("Norway", "Iceland"))
    all24 = sum(by_origin[(k, 2024, TOTAL)][0] for k in ("ferrosilicon", "ferromanganese", "silicomanganese"))
    safeguard = {"rows": sg, "eea_share_2024_three": eea24 / all24, "last_month": months[-1]}

    # episode 4: 2021 to 2022, energy prices; imports by value and mass
    energy = {k: {"kg_2021": by_origin[(k, 2021, TOTAL)][0], "kg_2022": by_origin[(k, 2022, TOTAL)][0],
                  "uv_2021": by_origin[(k, 2021, TOTAL)][1] / by_origin[(k, 2021, TOTAL)][0],
                  "uv_2022": by_origin[(k, 2022, TOTAL)][1] / by_origin[(k, 2022, TOTAL)][0]}
              for k in ("ferrosilicon", "silicomanganese", "ferromanganese", "ferrochromium_hc")}

    exports = {(r["product"], int(r["year"])): (int(r["kg"]), int(r["eur"])) for r in read_csv("eu_exports.csv")}
    europe_exports = {"ferrovanadium": exports[("ferrovanadium", last)][0], "ferrochromium": exports[("ferrochromium", last)][0]}
    # PRODCOM
    pc = json.loads((DATA / "prodcom.json").read_text(encoding="utf-8"))["products"]
    plants = read_csv("plants.csv")
    usgs = read_csv("usgs_ferroalloys_2019_2022.csv")
    statements = {r["key"]: r for r in read_csv("statements.csv")}
    legal = {r["key"]: r for r in read_csv("legal_events.csv")}
    recycling = read_csv("eu_recycling_rates.csv")
    fi = pc["24101260"]["years"]
    finland = {y: next((m["quantity"] for m in fi[y]["members_published"] if m["country"] == "FI"), None) for y in ("2024", "2025")}
    ofz = next(p for p in plants if p["operator"] == "OFZ")
    europe_out = {"year": last, "years": years, "imports": imports, "fc_lines": fc_lines, "hc_share_6": hc_share_6,
                  "fc_contained": fc_contained, "ore_cr": ore_cr, "us_ore_lines": us_lines, "stainless": stainless,
                  "ferronickel": fn, "fn_uv_ratio_2024": uv_ratio, "fn_implied_ni_2024": implied_ni,
                  "fn_indonesia_members_2024": fn_members_2024, "exports": europe_exports, "japan_010_share": japan, "russia": russia,
                  "southern": southern, "safeguard": safeguard, "energy": energy, "finland_prodcom": finland,
                  "months": [months[0], months[-1]]}
    checks = [
        (imports["ferrochromium_hc"]["top"][0][0] == "South Africa", "South Africa is no longer the first origin of high-carbon ferrochromium"),
        (0.8 < hc_share_6 < 0.92, "the share of the line above 6% carbon has left the range the page describes"),
        (russia["lc_share"][2022] > 0.6 and russia["lc_share"][2025] < 0.001 and russia["after_max_t"] < 2 and russia["after_total_t"] < 10,
         "the Russian ferrochromium reading (2022 above 60%, nothing from December 2024) no longer holds"),
        (russia["lc_2025_top"][0][0] == "Türkiye", "Türkiye is no longer the first origin of low-carbon ferrochromium in 2025"),
        (fn[2022]["indonesia_share"] < 0.01 and 0.4 < fn[2024]["indonesia_share"] < 0.42 and 0.23 < fn[2025]["indonesia_share"] < 0.25,
         "the Indonesian shares of EU ferronickel imports have changed"),
        (0.122 < implied_ni < 0.146, "the nickel content implied by unit values no longer lies between the company and USGS figures"),
        (all("Norway" in [o for o, _, _ in imports[k]["top"][:2]] for k in ("ferrosilicon", "ferromanganese", "silicomanganese")),
         "Norway is no longer first or second for all three manganese and silicon alloys"),
        (count_nl_check(imports) >= 9, "the Netherlands no longer records the largest share for most products"),
        (japan[2025] > 0.99 and min(japan[y] for y in range(2019, 2025)) > 0.8, "Japan's split of ferronickel imports has changed"),
        (southern["change"] > 0.3, "EU imports from South Africa and Zimbabwe no longer rose by more than 30% in 2025"),
        (sg["ferrosilicon"][TOTAL]["change"] < -0.2 and sg["ferromanganese"][TOTAL]["change"] < -0.2 and sg["silicomanganese"][TOTAL]["change"] > 0
         and sg["ferrosilicon"]["Iceland"]["change"] < -0.5 and sg["silicomanganese"]["Norway"]["change"] < -0.2,
         "the safeguard-window comparison no longer reads as the page states"),
        (0.4 < safeguard["eea_share_2024_three"] < 0.5, "Norway and Iceland's 2024 share of the three alloys has left the range near the Commission's 47.4%"),
        (all(abs(energy[k]["kg_2022"] / energy[k]["kg_2021"] - 1) < 0.05 for k in ("ferrosilicon", "ferrochromium_hc"))
         and all(energy[k]["uv_2022"] > energy[k]["uv_2021"] for k in energy),
         "the 2021 to 2022 import reading (little change in tonnage, higher value per kilogram) no longer holds"),
        (europe_exports["ferrovanadium"] > imports["ferrovanadium"]["kg"], "the EU no longer exported more ferrovanadium than it imported"),
        (stainless["cr_low_t"] < fc_contained["central_t"] < stainless["cr_high_t"],
         "chromium in imported stainless steel no longer brackets the chromium in ferrochromium imports"),
        (stainless["indonesia_t"] > 5 * fn[last]["indonesia_kg"] / 1000, "Indonesian stainless steel no longer exceeds Indonesian ferronickel five times over"),
        (us_lines["sa_46_grade"] > 0.63 and 0.40 < us_lines["sa_40_46_grade"] < 0.46, "the US chromium ore lines no longer read as the page states"),
        (finland["2025"] and finland["2025"] > 350e6, "Finland's published ferrochromium sales no longer match the page"),
        (ofz["latest_output_t"] == "46400", "the plant register changed under the text"),
        (all(k in statements for k in ("outokumpu_2022", "elkem_2022", "ferroglobe_2021", "commission_2025", "eramet_2026_price")), "a quoted statement is missing"),
        (all(k in legal for k in ("eu_ban_adopted", "eu_ban_winddown", "safeguard_measure", "indonesia_force")), "a legal text is missing"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("steel-alloys page text no longer matches the data: " + message)
    return europe_out, {"pc": pc, "plants": plants, "usgs": usgs, "statements": statements, "legal": legal, "recycling": recycling}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_exposure(trade):
    """Share of each market's imports that comes from the world's leading exporter, for three alloys."""
    left, plot, bar, step, head = 118, 300, 14, 19, 26
    out, y = [], 4
    body = []
    for key in CHARTED:
        t = trade[key]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(t["label"].split(",")[0])}: share bought from {escape(t["leader"])}</text>')
        y += head
        for market in MARKETS:
            v = t["markets"][market]["from_world_leader"]
            w = max(v * plot, 1.0)
            r = min(3, w / 2)
            d = f"M{left} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{bar - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>'
                        f'<path d="{d}" fill="{TEAL}"><title>{escape(market)}: {v:.0%} of {escape(t["label"].lower())} imports from {escape(t["leader"])}</title></path>'
                        f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
            y += step
        y += 10
    out.append(f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports from the world\'s leading exporter, by market, 2024" style="{FONT};font-size:12.5px">')
    out.append(f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>')
    out += body
    out.append("</svg>")
    return "".join(out)


def kt(kg, places=0):
    return f"{kg / 1e6:,.{places}f}"


def t_(x):
    return f"{x:,.0f}"


def signed(x):
    return f"{100 * x:+.0f}%".replace("-", "−") if x < 0 else f"+{100 * x:.0f}%"


def moved(x):
    """A change in words: 'rose by 3%', 'fell by 25%', 'was about unchanged'."""
    if abs(x) < 0.005:
        return "was about unchanged"
    return f"rose by {100 * x:.0f}%" if x > 0 else f"fell by {-100 * x:.0f}%"


def updown(x):
    """'25% lower' or '6% higher'."""
    return f"{abs(100 * x):.0f}% " + ("higher" if x > 0 else "lower")


MEMBER = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "CZ": "Czechia", "DK": "Denmark",
          "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece", "HU": "Hungary", "IE": "Ireland",
          "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "MT": "Malta", "NL": "Netherlands", "PL": "Poland",
          "PT": "Portugal", "RO": "Romania", "SK": "Slovakia", "SI": "Slovenia", "ES": "Spain", "SE": "Sweden", "NO": "Norway", "IS": "Iceland"}


def chart_hbar(title, rows, unit, colours=(TEAL,), label_w=150, width=520):
    """Horizontal bars. rows: (label, [values], [titles]); values in display units; one bar per value."""
    plot = width - label_w - 70
    vmax = max(v for _, vals, _ in rows for v in vals) or 1
    bar, gap = 13, 6
    y = 6
    body = []
    for label, vals, titles in rows:
        body.append(f'<text x="{label_w - 8}" y="{y + 10 + (len(vals) - 1) * (bar + 2) / 2:.1f}" fill="{INK}" text-anchor="end">{escape(label)}</text>')
        for i, (v, tt) in enumerate(zip(vals, titles)):
            w = max(v / vmax * plot, 0.8)
            colour = colours[i % len(colours)]
            body.append(f'<rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(tt)}</title></rect>'
                        f'<text x="{label_w + w + 5:.1f}" y="{y + 10}" fill="{INK}">{v:,.1f} {unit}</text>')
            y += bar + 2
        y += gap
    return (f'<svg viewBox="0 0 {width} {y + 4}" role="img" aria-label="{escape(title, quote=True)}" style="{FONT};font-size:12px">'
            f'<line x1="{label_w}" x2="{label_w}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def fmt_prodcom(rec):
    if rec is None:
        return "not asked"
    q, flag, base = rec.get("quantity"), rec.get("quantity_flag"), rec.get("quantity_rounding_base")
    if flag == ":C" or q is None:
        return "confidential"
    if flag == ":R":
        return f"{q / 1000:,.0f} (rounded, base {base / 1000:,.0f})"
    if flag == ":E":
        return f"{q / 1000:,.0f} (estimate)"
    return f"{q / 1000:,.0f}"


PRODCOM_ROWS = (("24101260", "Ferro-chromium"), ("24101240", "Ferro-nickel"), ("24101210", "Ferro-manganese, fine, above 65% Mn"),
                ("24101220", "Other ferro-manganese, above 2% carbon"), ("24101225", "Ferro-manganese, 2% carbon or less"),
                ("24101245", "Ferro-silico-manganese"), ("24101235", "Ferro-silicon, above 55% silicon"),
                ("24101265", "Ferro-vanadium"), ("24101270", "Ferro-niobium"), ("24101275", "Ferro-molybdenum"))


def render_europe(inputs, r):
    e, tb = r["europe"], r["_tables"]
    imp, ru, so, sg, en, fn = e["imports"], e["russia"], e["southern"], e["safeguard"]["rows"], e["energy"], e["ferronickel"]
    y = e["year"]
    st, lg = tb["statements"], tb["legal"]
    src_eu = inputs["europe"]["sources"]

    def q(key):
        s = st[key]
        return f'“{escape(s["quote"], quote=False)}” (<a href="{escape(s["url"], quote=True)}">{escape(s["source_title"])}</a>)'

    def lq(key):
        s = lg[key]
        return f'“{escape(s["quote"], quote=False)}” (<a href="{escape(s["url"], quote=True)}">{escape(s["instrument"])}</a>)'

    imp_rows = []
    for key, label, codes in EU_PRODUCTS:
        i = imp[key]
        top = "; ".join(f"{o} {pct(sm)}" for o, sm, _ in i["top"][:3])
        mem = "; ".join(f"{m} {pct(s)}" for m, s in i["members"][:3])
        imp_rows.append(row(label, [" ".join(c[:4] + " " + c[4:6] + " " + c[6:] for c in codes[:1]) + ("" if len(codes) == 1 else f" and {len(codes) - 1} more"),
                                    t_(i["kg"] / 1000), f'{i["eur"] / 1e6:,.1f}', f'{i["eur_per_kg"]:,.2f}', top, mem]))
    fl = e["fc_lines"]
    fc_rows = [row(f"CN {c[:4]} {c[4:6]} {c[6:]}", [LINE_TEXT[c], t_(fl[c]["kg"] / 1000), f'{fl[c]["eur_per_kg"]:.2f}',
                                                     "; ".join(f"{o} {pct(s)}" for o, s in fl[c]["top"])]) for c in LINE_TEXT]
    # PRODCOM table
    pc = tb["pc"]
    pc_rows = []
    for code, label in PRODCOM_ROWS:
        ys = pc[code]["years"]
        cells = [fmt_prodcom((ys.get(str(yy)) or {}).get("eu27")) for yy in (2021, 2022, 2023, 2024, 2025)]
        last = ys.get("2025") or {}
        pub = ", ".join(f'{m["name"]} {m["quantity"] / 1000:,.0f}' for m in last.get("members_published", []) if m.get("quantity"))
        conf = ", ".join(MEMBER.get(c, c) for c in last.get("members_confidential", []))
        pc_rows.append(row(label, cells + [pub or "none", conf or "none"]))
    usgs_rows = [row(f'{u["country"]}, {u["alloy"]}', [t_(int(u[f"t_{yy}"])) for yy in (2019, 2020, 2021, 2022)] + [u["estimated"] or "—"]) for u in tb["usgs"]]
    plant_rows = []
    for p in tb["plants"]:
        links = " ".join(f'<a href="{escape(u, quote=True)}">[{i + 1}]</a>' for i, u in enumerate(p["sources"].split()))
        cap = f'{int(p["capacity_t"]):,}' if p["capacity_t"] else "not published"
        out = f'{int(p["latest_output_t"]):,} ({p["latest_output_year"]})' if p["latest_output_t"] else "not published"
        plant_rows.append("<tr>" + f'<th scope="row">{escape(p["operator"])}, {escape(p["plant"])} ({escape(p["country"])})</th>'
                          + "".join(f"<td>{escape(c)}</td>" for c in (p["alloys"], p["status"]))
                          + f'<td class="n">{escape(cap)}</td><td>{escape(p["capacity_note"])}</td><td class="n">{escape(out)}</td>'
                          + f'<td>{escape(p["output_note"])}</td><td>{escape(p["feed"])}</td><td>{escape(p["class"])} {links}</td></tr>')
    ru_rows = [row(str(yy), [t_(ru["lc_t"][yy]), pct(ru["lc_share"][yy], 1), t_(ru["hc_t"][yy]), pct(ru["hc_share"][yy], 1)]) for yy in range(2021, 2026)]
    so_rows = [row(m, [t_(a), t_(b)]) for m, a, b in so["members"]]
    names = {"ferrosilicon": "Ferrosilicon", "ferromanganese": "Ferromanganese", "silicomanganese": "Ferro-silico-manganese"}
    sg_rows = []
    chart_rows = []
    for key in ("ferrosilicon", "ferromanganese", "silicomanganese"):
        for o in ("Norway", "Iceland", "Other origins", TOTAL):
            rec = sg[key][o]
            if not rec["before_t"]:
                continue
            sg_rows.append(row(f"{names[key]}, {o if o != TOTAL else 'all origins'}", [t_(rec["before_t"]), t_(rec["after_t"]), signed(rec["change"])]))
            if o != TOTAL:
                chart_rows.append((f"{names[key]}, {o}", [rec["before_t"] / 1000, rec["after_t"] / 1000],
                                   [f"{names[key]} from {o}, December 2024 to September 2025: {rec['before_t'] / 1000:,.1f} thousand tonnes",
                                    f"{names[key]} from {o}, December 2025 to September 2026: {rec['after_t'] / 1000:,.1f} thousand tonnes"]))
    # Russian ferrochromium by quarter
    quarters = defaultdict(float)
    for m, kg in ru["month"].items():
        if m >= "2022-01":
            quarters[f"{m[:4]} Q{(int(m[5:7]) - 1) // 3 + 1}"] += kg / 1e6
    ru_chart = chart_hbar("Ferrochromium of declared Russian origin entering the EU-27, by quarter",
                          [(k, [v], [f"{k}: {v:,.1f} thousand tonnes of ferrochromium of Russian origin"]) for k, v in sorted(quarters.items())], "kt", label_w=70, width=460)
    sg_chart = chart_hbar("Three ferro-alloys entering the EU-27, ten months before and after the safeguard", chart_rows, "kt", colours=(GREY, TEAL), label_w=250, width=580)
    stm_rows = [f'<tr><th scope="row">{escape(s["date"])}</th><td>{escape(s["body"])}</td><td>{escape(s["kind"])}</td>'
                f'<td>“{escape(s["quote"], quote=False)}” <a href="{escape(s["url"], quote=True)}">{escape(s["source_title"])}</a></td></tr>'
                for s in sorted(st.values(), key=lambda s: s["date"])]
    rec_rows = [row(rc["material"].capitalize(), [f'{rc["eol_rir_2023_percent"]}%', f'{rc["eol_rir_2020_percent"]}%',
                                                  (rc["us_recycled_share_2025"] + ("%" if rc["us_recycled_share_2025"][-1:].isdigit() else "")) if rc["us_recycled_share_2025"] else "—", rc["note"]])
                for rc in tb["recycling"]]
    jp = e["japan_010_share"]
    fc, ore, sl, us = e["fc_contained"], e["ore_cr"], e["stainless"], e["us_ore_lines"]
    eu_in = inputs["europe"]
    rg = eu_in["chromite_grade_range"]
    count_nl = sum(1 for k in imp if imp[k]["members"][0][0] == "Netherlands")
    return {
        "eu_year": y, "eu_last_month": "September 2026", "eu_imports_rows": "\n".join(imp_rows), "eu_fc_rows": "\n".join(fc_rows),
        "eu_pc_rows": "\n".join(pc_rows), "eu_usgs_rows": "\n".join(usgs_rows), "eu_plant_rows": "\n".join(plant_rows),
        "eu_ru_rows": "\n".join(ru_rows), "eu_so_rows": "\n".join(so_rows), "eu_sg_rows": "\n".join(sg_rows),
        "eu_stm_rows": "\n".join(stm_rows), "eu_rec_rows": "\n".join(rec_rows), "chart_russia": ru_chart, "chart_safeguard": sg_chart,
        "eu_count_nl": count_nl,
        "hc_kt": kt(imp["ferrochromium_hc"]["kg"]), "hc_sa": pct(imp["ferrochromium_hc"]["top"][0][1]), "hc_sa_v": pct(imp["ferrochromium_hc"]["top"][0][2]),
        "hc_zw": pct(imp["ferrochromium_hc"]["top"][1][1]),
        "lc_kt": kt(imp["ferrochromium_lc"]["kg"]), "fn_kt": kt(imp["ferronickel"]["kg"]), "fn_br": pct(imp["ferronickel"]["top"][0][1]),
        "fn_id": pct(imp["ferronickel"]["top"][1][1]), "fm_kt": kt(imp["ferromanganese"]["kg"]), "sm_kt": kt(imp["silicomanganese"]["kg"]),
        "fs_kt": kt(imp["ferrosilicon"]["kg"]), "fs_no": pct(imp["ferrosilicon"]["top"][0][1]), "fs_is": pct(imp["ferrosilicon"]["top"][1][1]),
        "fm_in": pct(imp["ferromanganese"]["top"][0][1]), "fm_no": pct(imp["ferromanganese"]["top"][1][1]), "sm_no": pct(imp["silicomanganese"]["top"][0][1]),
        "nb_t": t_(imp["ferroniobium"]["kg"] / 1000), "nb_br_eu": pct(imp["ferroniobium"]["top"][0][1]), "nb_nl": pct(imp["ferroniobium"]["members"][0][1]),
        "fv_t": t_(imp["ferrovanadium"]["kg"] / 1000), "fv_exp": t_(e["exports"]["ferrovanadium"] / 1000),
        "fc_exp": kt(e["exports"]["ferrochromium"]), "mo_t": t_(imp["ferromolybdenum"]["kg"] / 1000),
        "cro_kt": t_(ore["gross_t"] / 1000) if False else kt(imp["chromium_ore"]["kg"]), "cro_sa": pct(imp["chromium_ore"]["top"][0][1]),
        "cro_tr": pct(imp["chromium_ore"]["top"][1][1]), "mno_kt": kt(imp["manganese_ore"]["kg"]), "mno_fr": pct(imp["manganese_ore"]["members"][0][1]),
        "hc_nl": pct(imp["ferrochromium_hc"]["members"][0][1]), "hc_be": pct(imp["ferrochromium_hc"]["members"][1][1]), "hc_es": pct(imp["ferrochromium_hc"]["members"][2][1]),
        "hc6": pct(e["hc_share_6"]), "fc6_uv": f'{fl["72024190"]["eur_per_kg"]:.2f}', "fc4_uv": f'{fl["72024110"]["eur_per_kg"]:.2f}',
        "fc_c": kt(fc["central_t"] * 1000), "fc_lo": kt(fc["low_t"] * 1000), "fc_hi": kt(fc["high_t"] * 1000), "fc_meas": pct(fc["measured_share"]),
        "ore_c": kt(ore["central_t"] * 1000), "ore_lo": kt(ore["low_t"] * 1000), "ore_hi": kt(ore["high_t"] * 1000),
        "ore_g": pct(eu_in["chromite_grade_usgs_assumption"]["value"]), "ore_glo": pct(rg["low"]), "ore_ghi": pct(rg["high"]),
        "us_40": pct(us["sa_40_46_grade"], 1), "us_40_t": t_(us["sa_40_46_t"]), "us_46": pct(us["sa_46_grade"], 1), "us_46_t": t_(us["sa_46_t"]),
        "fn22": pct(fn[2022]["indonesia_share"], 1), "fn24": pct(fn[2024]["indonesia_share"], 1), "fn25": pct(fn[2025]["indonesia_share"], 1),
        "fn24_t": t_(fn[2024]["indonesia_kg"] / 1000), "fn25_t": t_(fn[2025]["indonesia_kg"] / 1000),
        "fn_uv_id": f'{fn[2024]["indonesia_eur_per_kg"]:.2f}', "fn_uv_ratio": pct(e["fn_uv_ratio_2024"]), "fn_impl": pct(e["fn_implied_ni_2024"], 1),
        "fn_nl": t_(e["fn_indonesia_members_2024"]["Netherlands"] / 1000), "fn_it": t_(e["fn_indonesia_members_2024"]["Italy"] / 1000),
        "jp_min": pct(min(jp[yy] for yy in range(2019, 2025))), "jp_max": pct(max(jp[yy] for yy in range(2019, 2025))), "jp_25": pct(jp[2025], 1),
        "ru_lc22": pct(ru["lc_share"][2022]), "ru_lc24": pct(ru["lc_share"][2024]), "ru_lc22_t": t_(ru["lc_t"][2022]), "ru_hc22_t": t_(ru["hc_t"][2022]),
        "ru_mar22": t_(ru["mar_2022_t"]), "ru_after_tot": f'{ru["after_total_t"]:.1f}', "ru_after_max": f'{ru["after_max_t"]:.1f}', "ru_after_m": ru["after_months"],
        "ru_nl24": pct(ru["nl_share_2024"]), "ru_tr25": pct(ru["lc_2025_top"][0][1]), "ru_kz25": pct(ru["lc_2025_top"][1][1]), "ru_br25": pct(ru["lc_2025_top"][2][1]),
        "so24": kt(so["t"][2024] * 1000), "so25": kt(so["t"][2025] * 1000), "so_ch": pct(so["change"]), "so_sh25": pct(so["share_2025"]),
        "so_nl24": t_(so["members"][0][1]), "so_nl25": t_(so["members"][0][2]), "so_be24": t_(so["members"][1][1]), "so_be25": t_(so["members"][1][2]),
        "icda_sz": f'{eu_in["icda_south_africa_zimbabwe_2025"]["kt"]:,}',
        "sg_fs": updown(sg["ferrosilicon"][TOTAL]["change"]), "sg_fs_is": updown(sg["ferrosilicon"]["Iceland"]["change"]), "sg_fs_no": updown(sg["ferrosilicon"]["Norway"]["change"]),
        "sg_fm": updown(sg["ferromanganese"][TOTAL]["change"]), "sg_fm_no": updown(sg["ferromanganese"]["Norway"]["change"]),
        "sg_sm": updown(sg["silicomanganese"][TOTAL]["change"]), "sg_sm_no": updown(sg["silicomanganese"]["Norway"]["change"]),
        "sg_sm_oth": updown(sg["silicomanganese"]["Other origins"]["change"]),
        "sg_fm_uvb": f'{sg["ferromanganese"]["Norway"]["eur_kg_before"]:.2f}', "sg_fm_uva": f'{sg["ferromanganese"]["Norway"]["eur_kg_after"]:.2f}',
        "sg_sm_uvb": f'{sg["silicomanganese"]["Norway"]["eur_kg_before"]:.2f}', "sg_sm_uva": f'{sg["silicomanganese"]["Norway"]["eur_kg_after"]:.2f}',
        "sg_eea24": pct(e["safeguard"]["eea_share_2024_three"], 1),
        "en_fs_uv": pct(en["ferrosilicon"]["uv_2022"] / en["ferrosilicon"]["uv_2021"] - 1), "en_sm_uv": pct(en["silicomanganese"]["uv_2022"] / en["silicomanganese"]["uv_2021"] - 1),
        "en_hc_uv": pct(en["ferrochromium_hc"]["uv_2022"] / en["ferrochromium_hc"]["uv_2021"] - 1), "en_fm_uv": pct(en["ferromanganese"]["uv_2022"] / en["ferromanganese"]["uv_2021"] - 1),
        "en_fs_kg": moved(en["ferrosilicon"]["kg_2022"] / en["ferrosilicon"]["kg_2021"] - 1), "en_sm_kg": moved(en["silicomanganese"]["kg_2022"] / en["silicomanganese"]["kg_2021"] - 1),
        "en_hc_kg": moved(en["ferrochromium_hc"]["kg_2022"] / en["ferrochromium_hc"]["kg_2021"] - 1), "en_fm_kg": moved(en["ferromanganese"]["kg_2022"] / en["ferromanganese"]["kg_2021"] - 1),
        "st_imp": f'{sl["imports_t"] / 1e6:.2f}', "st_exp": f'{sl["exports_t"] / 1e6:.2f}', "st_imp23": f'{sl["imports_t_2023"] / 1e6:.2f}',
        "st_lo": kt(sl["cr_low_t"] * 1000), "st_c": kt(sl["cr_central_t"] * 1000), "st_hi": kt(sl["cr_high_t"] * 1000),
        "st_id": kt(sl["indonesia_t"] * 1000), "st_id23": kt(sl["indonesia_t_2023"] * 1000),
        "fi_pc25": t_(e["finland_prodcom"]["2025"] / 1000), "fi_pc24_kg": t_(e["finland_prodcom"]["2024"]),
        "q_outokumpu": q("outokumpu_2022"), "q_outokumpu_b": q("outokumpu_2022b"), "q_outokumpu_2024": q("outokumpu_2024"),
        "q_elkem22": q("elkem_2022"), "q_elkem23": q("elkem_2023"), "q_ferroglobe21": q("ferroglobe_2021"), "q_ferroglobe_argus": q("ferroglobe_2022_argus"),
        "q_ferroglobe23": q("ferroglobe_2023"), "q_eurometaux": q("eurometaux_2022"), "q_commission24": q("commission_2024"), "q_commission25": q("commission_2025"),
        "q_elkem25": q("elkem_2025"), "q_elkem26": q("elkem_2026"), "q_ferroglobe26": q("ferroglobe_2026"), "q_eramet_price": q("eramet_2026_price"), "q_eramet": q("eramet_2026"),
        "l_id_announce": lq("indonesia_announce"), "l_id_force": lq("indonesia_force"), "l_wto": lq("wto_panel"), "l_wto_appeal": lq("wto_appeal"),
        "l_ban": lq("eu_ban_adopted"), "l_ban_force": lq("eu_ban_force"), "l_winddown": lq("eu_ban_winddown"), "l_uk": lq("uk_ban"), "l_us35": lq("us_35"), "l_us70": lq("us_70"),
        "l_sg_open": lq("safeguard_open"), "l_sg": lq("safeguard_measure"), "l_sg_level": lq("safeguard_level"), "l_sg_eea": lq("safeguard_eea"), "l_sg_end": lq("safeguard_end"),
        "l_sg_review": lq("safeguard_review"), "l_crisis": lq("crisis_framework"),
        "q_crm_def": escape(eu_in["quotes"]["crm_eol_rir_definition"]), "q_fenb_eu": escape(eu_in["quotes"]["ferroniobium_eu"]),
        "q_stainless_def": escape(eu_in["stainless_definition_quote"]["quote"]), "q_icda_fc": escape(eu_in["ferrochromium_ranges_icda"]["quote"]),
        "q_jp_split": escape(eu_in["quotes"]["japan_split_010"]),
        **{"se_" + k: f'<a href="{escape(v["url"], quote=True)}">{escape(v["title"])}</a>' for k, v in src_eu.items()},
    }


def render(inputs, r):
    src = inputs["sources"]
    mine, trade, cr, ni, bi_r, rev = r["mine_2024"], r["trade_by_weight"], r["chromium"], r["nickel"], r["base_inputs"], r["revisions_of_2024"]
    nbi, vi, cri, nii, om, gr, bi = (inputs[k] for k in ("niobium", "vanadium", "chromium", "nickel", "other_metals", "grades", "base_inputs"))

    def q(text):
        return escape(text, quote=False)

    mine_rows = [row(m.capitalize(), [f'{mine[m]["leader"]} {pct(mine[m]["leader_share"])}', f'{mine[m]["second"]} {pct(mine[m]["second_share"])}',
                                      f'{mine[m]["world"]:,}', mine[m]["unit"]]) for m in METALS]

    def cell(t, market):
        m = t["markets"][market]
        text = "own exporter" if m["from_world_leader"] is None else pct(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(trade[k]["label"], [f'{trade[k]["world_tonnes"] / 1000:,.0f}', f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [cell(trade[k], m) for m in MARKETS]) for k in PRODUCTS]
    fe = cri["ferrochrome_2023_t"]
    ferrochrome_rows = [row(c, [f'{fe[c] / 1e6:.2f}', pct(fe[c] / fe["World"])]) for c in fe if c != "World"]
    use = nii["first_use_2024"]
    grade_rows = ["<tr>" + f'<th scope="row">{escape(g["grade"])}</th>'
                  + "".join(f'<td class="n">{escape(g[k]) or "—"}</td>' for k in ("chromium", "nickel", "molybdenum", "vanadium", "niobium"))
                  + f'<td>{link(src, g["source"])}</td></tr>' for g in gr["rows"]]
    coal = bi["met_coal_exports_2024_mt"]
    ore_t = bi["iron_ore_trade_2025"]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    nb, fc, fn, fv, co = (trade[k] for k in ("ferroniobium", "ferrochromium", "ferronickel", "ferrovanadium", "chromium_ore"))
    nd, coal2 = r["ferroniobium_detail"], bi["met_coal_exports_2024_mt_australian_table"]
    fv_top = fv["top_exporters"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": r["trade_year"], "base_year": r["base_year"],
        "mine_rows": "\n".join(mine_rows), "exposure_rows": "\n".join(exposure_rows), "chart_exposure": chart_exposure(trade),
        "nb_mine": pct(mine["niobium"]["leader_share"]), "nb_trade": pct(nb["leader_share"]), "nb_trade_base": pct(nb["leader_share_base_year"]),
        "nb_low": pct(nb["lowest_market_share"]), "nb_high": pct(nb["highest_market_share"]),
        "nb_us": pct(nb["markets"]["United States"]["from_world_leader"]), "nb_cn": pct(nb["markets"]["China"]["from_world_leader"]),
        "nb_cn_take": pct(nb["markets"]["China"]["share_of_world_trade"]),
        "nb_capacity": f'{nbi["capacity_2025_t"]:,}', "nb_cap_br": pct(nbi["capacity_share_brazil"]), "nb_cap_ca": pct(nbi["capacity_share_canada"]),
        "nb_producers": q(nbi["producers"]), "cbmm_cap": f'{nbi["cbmm_capacity_t_ferroniobium_equivalent"]:,}',
        "cbmm_sales": f'{nbi["cbmm_sales_2025_t_ferroniobium_equivalent"]:,}', "cmoc_t": f'{nbi["cmoc_2025_t_niobium"]:,}',
        "cbmm_quote": q(nbi["cbmm_capacity_quote"]), "nb_us_use": q(nbi["us_end_use"]), "nb_world_use": q(nbi["world_steel_share_2022"]),
        "nb_recycling": q(nbi["recycling"]),
        "v_mine": pct(mine["vanadium"]["leader_share"]), "v_trade_leader": fv["leader"], "v_trade": pct(fv["leader_share"]),
        "v_coproduct": q(vi["usgs_coproduct"]), "v_slag": pct(vi["vanitec_split"]["steelmaking_slag"]), "v_primary": pct(vi["vanitec_split"]["primary_mines"]),
        "v_secondary": pct(vi["vanitec_split"]["secondary"]), "v_us_use": q(vi["us_use"]), "v_sub": q(vi["substitution"]), "v_sub_time": q(vi["substitution_time"]),
        "v_inter": q(vi["usgs_interchangeable"]),
        "cr_mine": pct(mine["chromium"]["leader_share"]), "cr_ore_trade": pct(co["leader_share"]), "cr_cn_ore": pct(cr["china_share_of_ore_imports"]),
        "cr_cn_fe": pct(cr["china_ferrochrome_share_2023"]), "cr_cn_fe_2025": pct(cr["china_ferrochrome_share_2025_icda"]),
        "cr_cn_fe_imports": f'{cr["china_ferrochrome_imports_t"] / 1e6:.1f}', "cr_fe_trade": pct(fc["leader_share"]),
        "cr_jp": pct(fc["markets"]["Japan"]["largest_supplier_share"]), "cr_sa_change": cri["icda_south_africa_change_2025"].replace("-", "").replace("%", ""),
        "ferrochrome_rows": "\n".join(ferrochrome_rows), "cr_use": q(cri["oecd_use"]), "cr_exports": q(cri["oecd_exports"]),
        "cr_sub": q(cri["usgs_substitute"]), "cr_stainless": q(cri["stainless_minimum"]), "cr_recycling": q(cri["usgs_recycling"]),
        "ni_mine": pct(ni["indonesia_mine_share"]), "ni_trade": pct(ni["indonesia_ferronickel_trade_share"]),
        "ni_trade_base": pct(ni["indonesia_ferronickel_trade_share_base_year"]), "ni_cn_take": pct(ni["china_share_of_ferronickel_imports"]),
        "ni_world": f'{ni["world_ferronickel_tonnes"] / 1e6:.1f}', "ni_world_base": f'{ni["world_ferronickel_tonnes_base_year"] / 1e6:.1f}',
        "ni_cn": pct(fn["markets"]["China"]["from_world_leader"]), "ni_in": pct(fn["markets"]["India"]["from_world_leader"]),
        "ni_eu": pct(fn["markets"]["European Union"]["from_world_leader"]),
        "ni_stainless": pct(use["Stainless steel"]), "ni_batteries": pct(use["Batteries"]), "ni_us_use": q(nii["us_use"]),
        "ni_refined": q(nii["oecd_refined"]), "ni_ban": q(nii["oecd_ban"]), "ni_recycling": q(nii["us_recycling"]),
        "mn_mine": pct(mine["manganese"]["leader_share"]), "mn_second": f'{mine["manganese"]["second"]} {pct(mine["manganese"]["second_share"])}',
        "mn_sub": q(om["manganese_substitute"]), "mo_mine": pct(mine["molybdenum"]["leader_share"]), "mo_sub": q(om["molybdenum_substitute"]),
        "mo_recycling": q(om["molybdenum_recycling"]), "nb_sub": q(om["niobium_substitute"]), "nb_sub_caveat": q(om["niobium_substitute_caveat"]),
        "grade_rows": "\n".join(grade_rows), "a572_scope": q(gr["a572_scope"]), "micro_lo": f'{gr["microalloy_range_pct"][0]:g}', "micro_hi": f'{gr["microalloy_range_pct"][1]:g}',
        "micro_g_lo": f'{gr["microalloy_range_pct"][0] * 10000:.0f}', "micro_g_hi": f'{gr["microalloy_range_pct"][1] * 10000:.0f}',
        "grades_count": q(gr["grades_count"]),
        "ore_au": pct(bi_r["australia_share_of_iron_ore_output"]), "ore_br": pct(bi_r["brazil_share_of_iron_ore_output"]),
        "ore_x_au": pct(ore_t["exporter_shares"]["Australia"]), "ore_x_br": pct(ore_t["exporter_shares"]["Brazil"]), "ore_m_cn": pct(ore_t["china_import_share"]),
        "ore_two": pct(bi_r["top_two_share_of_iron_ore_exports"]), "coal_au": pct(bi_r["australia_share_of_met_coal_exports"]),
        "coal_au_mt": coal["Australia"], "coal_total": coal["Total"], "coal_ru": coal["Russia"], "coal_us": coal["United States"], "coal_mn": coal["Mongolia"],
        "scrap": q(bi["scrap_restrictions"]),
        "rev_v_old_t": f'{inputs["revisions_of_2024"]["vanadium_china"]["mcs2025"]:,}', "rev_v_new_t": f'{inputs["revisions_of_2024"]["vanadium_china"]["mcs2026"]:,}',
        "rev_cr_old_t": f'{inputs["revisions_of_2024"]["chromium_south_africa"]["mcs2025"] / 1000:.1f}',
        "rev_cr_new_t": f'{inputs["revisions_of_2024"]["chromium_south_africa"]["mcs2026"] / 1000:.1f}',
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "in_t": f'{nd["india_tonnes"]:,}', "in_hubs": pct(nd["india_via_hubs"]), "in_base": pct(nd["india_largest_share_base_year"]),
        "nb_hubs": pct(nd["hub_share_of_world_exports"]), "fv_1": f"{fv_top[0][0]} ({pct(fv_top[0][1])})", "fv_2": f"{fv_top[1][0]} ({pct(fv_top[1][1])})",
        "fv_3": f"{fv_top[2][0]} ({pct(fv_top[2][1])})", "mo_trade_leader": trade["ferromolybdenum"]["leader"], "mo_trade": pct(trade["ferromolybdenum"]["leader_share"]),
        "cr_sa_x": f'{cr["south_africa_ore_exports_t"] / 1e6:.1f}', "cr_sa_out": f'{cr["south_africa_ore_output_kt"] / 1000:.1f}',
        "cr_icda_sa": pct(cr["icda_south_africa_ore_share_2025"]), "cr_icda_total": f'{cr["icda_ore_total_2025_kt"] / 1000:.0f}',
        "cr_restrictions": q(cri["oecd_restrictions"]), "cr_potential": q(cri["usgs_potential"]),
        "cr_oecd_cn": pct(cri["oecd_2024"]["ferrochrome_shares"]["China"]), "cr_oecd_total": cri["oecd_2024"]["ferrochrome_world_mt"],
        "cr_oecd_sa_ore": pct(cri["oecd_2024"]["chrome_ore_shares"]["South Africa"]),
        "nb_myb_world": f'{nbi["yearbook_2022_t_niobium"]["world"]:,}', "nb_myb_brazil": f'{nbi["yearbook_2022_t_niobium"]["brazil"]:,}',
        "taboca_t": f'{nbi["third_brazilian_producer_2022_t_gross"]:,}',
        "coal2_world": coal2["World"], "coal2_mn": coal2["Mongolia"], "coal2_ru": coal2["Russia"],
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>'
                                 for s in list(src.values()) + list(inputs["europe"]["sources"].values())),
    }
    labels = {"mcs_niobium": "USGS, niobium, 2026 edition", "mcs_vanadium": "USGS, vanadium, 2026 edition", "mcs_chromium": "USGS, chromium, 2026 edition",
              "mcs_manganese": "USGS, manganese, 2026 edition", "mcs_nickel": "USGS, nickel, 2026 edition", "mcs_molybdenum": "USGS, molybdenum, 2026 edition",
              "mcs_iron_ore": "USGS, iron ore, 2026 edition", "mcs2025_vanadium": "USGS, vanadium, 2025 edition", "mcs2025_chromium": "USGS, chromium, 2025 edition",
              "outlook": "USGS World Minerals Outlook, November 2026", "myb_niobium": "USGS Minerals Yearbook 2022, niobium",
              "myb_chromium": "USGS Minerals Yearbook 2023, chromium", "myb_vanadium": "USGS Minerals Yearbook 2023, vanadium",
              "pp1802u": "USGS Professional Paper 1802-U", "cbmm": "CBMM, 2025 Sustainability Report", "cmoc": "CMOC, 2025 Annual Report",
              "icda": "International Chromium Development Association", "vanitec": "Vanitec", "oecd_outlook": "OECD Steel Outlook 2026", "oecd_raw": "OECD, report on steelmaking raw materials, 2025 edition",
              "nickel_institute": "Nickel Institute, 2025", "req": "Australian Government, Resources and Energy Quarterly, September 2026",
              "nrcan": "Natural Resources Canada, Coal facts", "worldsteel_grades": "World Steel Association", "worldstainless": "worldstainless",
              "astm_a572": "ASTM A572/A572M", "baker": "Baker (2015)", "wco_ch72": "WCO, HS 2017, Chapter 72", "wco_ch26": "WCO, HS 2017, Chapter 26",
              "wco_ch27": "WCO, HS 2017, Chapter 27", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    cm = r["contained_metal_2024"]

    def span(pair, f):
        a, b = f(pair[0]), f(pair[1])
        return a if a == b else f"{a} to {b}"

    content_rows = []
    for key in ("ferroniobium", "ferrovanadium", "ferrochromium", "ferromanganese", "ferronickel", "ferromolybdenum", "manganese_ore"):
        c = cm[key]
        lead = c["exporters"][0]
        content_rows.append(row(trade[key]["label"], [
            f'{c["gross_t"] / 1000:,.0f}', span(c["contained_t"], lambda v: f"{v / 1000:,.0f}") + " of " + c["metal"],
            pct(c["share_of_tonnage_with_measured_content"]), f'{lead["name"]} {pct(lead["gross_share"])}', span(lead["contained_share"], pct),
            span(c["contained_over_mine_output"], pct) if c["contained_over_mine_output"] else "—"]))
    fcc, fnc, fvc, fmc, nbc, moc = (cm[k] for k in ("ferrochromium", "ferronickel", "ferrovanadium", "manganese_ore", "ferroniobium", "ferromolybdenum"))
    cinp = load(CONTENT)
    cr41 = cinp["codes"]["720241"]["origins"]
    values.update({
        "content_rows": "\n".join(content_rows),
        "c_sa_gross": pct(fcc["exporters"][0]["gross_share"]), "c_sa_cont": span(fcc["exporters"][0]["contained_share"], pct),
        "c_kz_gross": pct(fcc["exporters"][1]["gross_share"]), "c_kz_cont": span(fcc["exporters"][1]["contained_share"], pct),
        "c_sa_grade": pct(cr41["South Africa"]["content"]), "c_kz_grade": pct(cr41["Kazakhstan"]["content"]),
        "c_id_gross": pct(fnc["exporters"][0]["gross_share"]), "c_id_cont": span(fnc["exporters"][0]["contained_share"], pct),
        "c_id_usgs": pct(cinp["codes"]["720260"]["origins"]["Indonesia"]["content"], 1), "c_id_company": pct(cinp["codes"]["720260"]["origins"]["Indonesia"]["range"][0], 1),
        "c_id_at10": pct(r["contained_metal_notes"]["indonesia_share_of_nickel_at_10_per_cent"]),
        "c_sa_sample": pct(r["contained_metal_notes"]["us_sample_share_of_exports_720241"]["South Africa"]),
        "c_kz_sample": pct(r["contained_metal_notes"]["us_sample_share_of_exports_720241"]["Kazakhstan"]),
        "c_nb_t": f'{nbc["contained_t"][0] / 1000:,.0f}', "c_nb_range": span(r["contained_metal_notes"]["ferroniobium_at_documented_range_t"], lambda v: f"{v / 1000:,.0f}"),
        "c_mn_sa": f'{fmc["south_africa_contained_over_its_mine_output"]:.1f}',
        "c_fm_lead": pct(cm["ferromanganese"]["exporters"][0]["gross_share"]), "c_fm_cont": span(cm["ferromanganese"]["exporters"][0]["contained_share"], pct),
        "c_mo_lead": pct(moc["exporters"][0]["gross_share"]), "c_mo_cont": span(moc["exporters"][0]["contained_share"], pct),
        "c_fv_cont": span(fvc["exporters"][0]["contained_share"], pct),
        "s_icda_fc": link(cinp["sources"], "icda_ferrochrome", "International Chromium Development Association, ferrochrome"),
        "s_pp1802m": link(cinp["sources"], "usgs_pp1802m", "USGS Professional Paper 1802-M"),
        "c_ni_other": span(cinp["codes"]["720260"]["other_origins"], pct),
        "c_ni_t": span(fnc["contained_t"], lambda v: f"{v / 1e6:.1f}"), "c_ni_mine": span(fnc["contained_over_mine_output"], pct),
        "c_v_t": span(fvc["contained_t"], lambda v: f"{v / 1000:,.0f}"), "c_v_mine": span(fvc["contained_over_mine_output"], pct),
        "c_mn_ore_mine": span(fmc["contained_over_mine_output"], pct), "c_nb_mine": span(nbc["contained_over_mine_output"], pct),
        "c_ga_gross": pct(next(e for e in fmc["exporters"] if e["name"] == "Gabon")["gross_share"]),
        "c_ga_cont": pct(next(e for e in fmc["exporters"] if e["name"] == "Gabon")["contained_share"][0]),
        "c_gh_gross": pct(next(e for e in fmc["exporters"] if e["name"] == "Ghana")["gross_share"]),
        "c_gh_cont": pct(next(e for e in fmc["exporters"] if e["name"] == "Ghana")["contained_share"][0]),
        "s_census": link(cinp["sources"], "census", "US Census Bureau, import records by tariff line"),
        "s_usgs_indonesia": link(cinp["sources"], "usgs_indonesia", "USGS Minerals Yearbook 2024, Indonesia"),
        "s_nickel_industries": link(cinp["sources"], "nickel_industries", "Nickel Industries, Annual Report 2024"),
        "s_usgs_manganese": link(cinp["sources"], "usgs_manganese", "USGS Minerals Yearbook 2023, manganese"),
    })
    values.update(render_europe(inputs, r))
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m, t = results["mine_2024"], results["trade_by_weight"]
    data = {
        "title": "Steel alloying metals", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Steel alloying metals", "stage": "Niobium mining", "mechanism": "geological",
            "physics": "Two companies in Brazil and one in Canada produce nearly all niobium. Most of it goes into steel, at a few hundred grams per tonne",
            "holder": "Brazil",
            "share": (f'{pct(m["niobium"]["leader_share"])} of niobium mined (2024); Brazil supplied {pct(t["ferroniobium"]["lowest_market_share"])} to '
                      f'{pct(t["ferroniobium"]["highest_market_share"])} of ferroniobium imports in six large markets'),
            # "estimate" until the source ledger carries the quoted USGS row; the basis note gives it
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "content_inputs": load(CONTENT),
        "results": {k: v for k, v in results.items() if k != "_tables"},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote steel_chain.json and steel-alloys-chain.html: Brazil %s of niobium mined, %s of ferroniobium trade; Indonesia %s of ferronickel trade (2024)"
          % (pct(m["niobium"]["leader_share"]), pct(t["ferroniobium"]["leader_share"]), pct(t["ferronickel"]["leader_share"])))


if __name__ == "__main__":
    build()
