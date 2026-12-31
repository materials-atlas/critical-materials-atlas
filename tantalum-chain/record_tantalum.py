"""Build the static tantalum study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, World Mining Data, European Commission, US Census and legal texts, transcribed and
checked against the saved sources on 29 November 2026), article.html.in (the page text), out/tantalum_exposure.json
(trade by weight and by value and each market's suppliers, written by extract_exposure.py) and out/tantalum_trade.json
(trade by value, written earlier by extract_baci.py, unchanged). The lower case for ore of 31 December 2026 (a concentrate
blended below the transport exemption) reads the 'blending' block of the inputs. No network access. Run from the repository root:
    python tantalum-chain/record_tantalum.py
"""
from __future__ import annotations

from collections import Counter
import csv
from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "tantalum_exposure.json"
TRADE = HERE / "out" / "tantalum_trade.json"
OUT = HERE / "out" / "tantalum_chain.json"
ARTICLE = HERE / "tantalum-chain.html"

TITLE = ("The DR Congo and Rwanda produced 66% of tantalum in 2024 on USGS figures; China bought most of what they shipped, "
         "and the United States bought its tantalum ore from Australia")
DECK = ("USGS raised its 2024 figure for the DR Congo from 880 to 1,270 tonnes on a government report, and about half of that figure is "
        "tantalum it estimates inside tin concentrate. The customs code for the ore also holds niobium and vanadium ores. Unwrought "
        "tantalum and powder are exported mainly by China, the United States, Japan, Kazakhstan, Thailand and Germany, and tantalum "
        "capacitors have a customs code of their own.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
# rows of the exposure table: form and basis, in chain order
ROWS = (("ore", "value"), ("ore", "weight"), ("unwrought", "weight"), ("unwrought", "value"), ("scrap", "weight"), ("wrought", "weight"),
        ("capacitors", "value"))
SMALL = {"weight": {"ore": 100, "unwrought": 5, "scrap": 5, "wrought": 5, "capacitors": 5}, "value": 1000}  # tonnes; thousand US dollars
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
DRC = "Congo (Kinshasa)"
SHORT = {"ore": "Niobium, tantalum, vanadium ores", "unwrought": "Unwrought tantalum, powder", "scrap": "Waste and scrap",
         "wrought": "Other articles of tantalum", "capacitors": "Tantalum capacitors"}
HOLDS = {
    "ore": "Tantalum, niobium and vanadium ores in one code. Rwandan and Congolese shipments averaged over 40,000 US dollars a tonne; the largest shipments by weight were worth a few hundred to a few thousand.",
    "unwrought": "Ingot, sintered bars and powder, including capacitor-grade powder, which is not separated.",
    "scrap": "Tantalum waste and scrap.",
    "wrought": "Wire, sheet, sputtering-target blanks and other articles; split into two codes in the 2022 edition.",
    "capacitors": "Finished tantalum capacitors, by number of units in some national records and by weight in BACI.",
}
US_METAL = ("8103200030", "8103200090")
US_ORE_LINES = ("2615906060", "2615906030", "2615906090", "2615903000")
CAP_LINES = ("8532210020", "8532210040", "8532210050", "8532210080")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    """A share in a table cell: one decimal below 1%, so that a small share is not printed as 0% or 1%."""
    if x == 0:
        return "0%"
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def num(x):
    return f"{x:,.0f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def census_sum(census, lines, year, basis="qty", countries=None):
    """Sum of US imports for consumption over the given HTS lines and year, total or for the named countries."""
    total = 0.0
    for line in lines:
        rec = census["lines"].get(line, {}).get("years", {}).get(year)
        if not rec:
            continue
        by = rec["by_country_" + basis]
        total += sum(by.values()) if countries is None else sum(by.get(c, 0) for c in countries)
    return total


def census_shares(census, lines, years, basis="qty"):
    c = Counter()
    for y in years:
        for line in lines:
            rec = census["lines"].get(line, {}).get("years", {}).get(y)
            if rec:
                c.update(rec["by_country_" + basis])
    t = sum(c.values())
    return {k: v / t for k, v in c.most_common()}, t


def evaluate(inputs):
    m26, m25, m24, myb = inputs["mine_mcs2026"], inputs["mine_mcs2025"], inputs["mine_mcs2024"], inputs["mine_myb2022"]
    for rows, world, label in ((m26["rows_2024"], m26["world_2024"], "2026 edition, 2024"), (m26["rows_2025"], m26["world_2025"], "2026 edition, 2025"),
                               (m25["rows_2024"], m25["world_2024"], "2025 edition, 2024"), (m25["rows_2023"], m25["world_2023"], "2025 edition, 2023"),
                               (m24["rows_2023"], m24["world_2023"], "2024 edition, 2023")):
        if abs(sum(rows.values()) / world - 1) > 0.03:
            raise SystemExit(f"tantalum: the USGS country rows ({label}) do not add to the printed world total within 3%")

    def sh(rows, world, c):
        return rows.get(c, 0) / world

    ranked = sorted(m26["rows_2024"], key=m26["rows_2024"].get, reverse=True)
    mine = {"ranked_2024": ranked,
            "drc_2024": sh(m26["rows_2024"], m26["world_2024"], DRC), "rw_2024": sh(m26["rows_2024"], m26["world_2024"], "Rwanda"),
            "ng_2024": sh(m26["rows_2024"], m26["world_2024"], "Nigeria"), "br_2024": sh(m26["rows_2024"], m26["world_2024"], "Brazil"),
            "drc_2025": sh(m26["rows_2025"], m26["world_2025"], DRC), "rw_2025": sh(m26["rows_2025"], m26["world_2025"], "Rwanda"),
            "drc_2024_first": sh(m25["rows_2024"], m25["world_2024"], DRC), "rw_2024_first": sh(m25["rows_2024"], m25["world_2024"], "Rwanda"),
            "drc_2023_mcs25": sh(m25["rows_2023"], m25["world_2023"], DRC), "rw_2023_mcs25": sh(m25["rows_2023"], m25["world_2023"], "Rwanda"),
            "drc_2023_mcs24": sh(m24["rows_2023"], m24["world_2023"], DRC), "rw_2023_mcs24": sh(m24["rows_2023"], m24["world_2023"], "Rwanda"),
            "drc_revision_2024": m26["rows_2024"][DRC] / m25["rows_2024"][DRC] - 1,
            "world_revision_2024": m26["world_2024"] / m25["world_2024"] - 1}
    for k in ("2024", "2025", "2024_first", "2023_mcs25", "2023_mcs24"):
        mine["both_" + k] = mine["drc_" + k] + mine["rw_" + k]

    # history: each year from the latest USGS edition read that covers it
    series = {}
    for y, r in myb["years"].items():
        series[int(y)] = {"drc": r[DRC] / r["world"], "rw": r["Rwanda"] / r["world"], "world": r["world"], "estimate": False, "source": "myb2022"}
    series[2023] = {"drc": mine["drc_2023_mcs25"], "rw": mine["rw_2023_mcs25"], "world": m25["world_2023"], "estimate": False, "source": "mcs2025"}
    series[2024] = {"drc": mine["drc_2024"], "rw": mine["rw_2024"], "world": m26["world_2024"], "estimate": False, "source": "mcs2026"}
    series[2025] = {"drc": mine["drc_2025"], "rw": mine["rw_2025"], "world": m26["world_2025"], "estimate": True, "source": "mcs2026"}
    for v in series.values():
        v["both"] = v["drc"] + v["rw"]

    # composition of the Congolese and Rwandan figures (USGS country chapters)
    dt, rt, ta = inputs["drc_production_table"], inputs["rwanda_production_table"], inputs["ta_in_ta2o5"]
    i24 = dt["years"].index("2024")
    drc_total_2024 = dt["ta_in_coltan_t"][i24] + dt["ta_in_cassiterite_t"][i24]
    comp = {"drc_total_2024": drc_total_2024,
            "drc_cassiterite_share_2024": dt["ta_in_cassiterite_t"][i24] / drc_total_2024,
            "drc_cassiterite_shares": {y: c / (c + k) for y, c, k in zip(dt["years"], dt["ta_in_cassiterite_t"], dt["ta_in_coltan_t"])},
            # reproduction: gross tonnage times the assumed oxide grade times the tantalum share of the oxide
            "drc_coltan_reproduced": dt["coltan_gross_t"][i24] * dt["coltan_ta2o5_assumed"] * ta,
            "drc_cassiterite_reproduced": dt["cassiterite_gross_t"][i24] * dt["cassiterite_ta2o5_assumed"] * ta,
            "rw_total_2024": rt["ta_in_coltan_t"][-1] + rt["ta_in_cassiterite_t"][-1],
            "haut_katanga_share": dt["provinces_2024_t"]["Haut-Katanga"] / dt["coltan_gross_t"][i24],
            "kivus_share": (dt["provinces_2024_t"]["Sud-Kivu"] + dt["provinces_2024_t"]["Nord-Kivu"]) / dt["coltan_gross_t"][i24]}

    wmd, ec = inputs["wmd_2024"], inputs["ec_crm_2023"]
    other = {"wmd_drc": wmd["rows"]["Congo, D.R."] / wmd["total"], "wmd_rw": wmd["rows"]["Rwanda"] / wmd["total"],
             "wmd_ng": wmd["rows"]["Nigeria"] / wmd["total"], "wmd_br": wmd["rows"]["Brazil"] / wmd["total"],
             "ec_drc": ec["global_supply"]["Congo, D.R."], "ec_rw": ec["global_supply"]["Rwanda"]}
    other["wmd_both"] = other["wmd_drc"] + other["wmd_rw"]
    other["ec_both"] = other["ec_drc"] + other["ec_rw"]
    if abs(sum(wmd["rows"].values()) - wmd["total"]) > 2:
        raise SystemExit("tantalum: the World Mining Data rows no longer add to its total")

    # trade (BACI, through extract_exposure.py)
    ex = load(EXPOSURE)
    year, base = str(ex["years"][-1]), str(ex["years"][0])
    trade = {}
    for key in ex["products"]:
        rec = {"label": ex["products"][key]["label"], "codes": ex["products"][key]["codes"]}
        for b in ("weight", "value"):
            now, then = ex["by_year"][year][key][b], ex["by_year"][base][key][b]
            leader = now["world_leader"]
            markets = {}
            for market in MARKETS:
                mk, old = now["markets"][market], then["markets"][market]
                own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
                markets[market] = {"total": mk["total"], "from_world_leader": None if own else mk["share_from_world_leader"],
                                   "largest_supplier": mk["top"][0]["name"] if mk["top"] else None,
                                   "largest_supplier_share": mk["top"][0]["share"] if mk["top"] else None,
                                   "from": mk["share_from"], "from_base_year": old["share_from"]}
            rec[b] = {"world": now["world"]["total"], "world_base_year": then["world"]["total"], "leader": leader,
                      "leader_share": now["world"]["top"][0]["share"], "leader_base_year": then["world_leader"],
                      "leader_share_base_year": then["world"]["top"][0]["share"],
                      "exporters": now["world"]["named"], "importers": now["importers"]["named"],
                      "top_exporters": [(t["name"], t["share"]) for t in now["world"]["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "destinations": {e: [(t["name"], t["share"]) for t in d["top"]] for e, d in now["destinations_of_leading_exporters"].items()},
                      "markets": markets}
        rec["unit_values"] = ex["by_year"][year][key]["usd_per_tonne_of_leading_exporters"]
        trade[key] = rec
    ser = {int(y): r["ore"] for y, r in ex["series"].items()}
    last = int(year)
    ore, unw, cap = trade["ore"], trade["unwrought"], trade["capacitors"]
    records = {"years": dt["years"],
               "drc_reported_t": dt["coltan_gross_t"], "drc_baci_t": [ser[int(y)]["drc_exports_tonnes"] for y in dt["years"]],
               "rw_reported_t": [kg / 1000 for kg in rt["coltan_kg"]], "rw_reported_estimated": rt["coltan_estimated"],
               "rw_baci_t": [ser[int(y)]["rwanda_exports_tonnes"] for y in rt["years"]]}
    records["between_any_year"] = any(r["flows_between_drc_and_rwanda_tonnes"] or r["flows_between_drc_and_rwanda_usd_thousand"] for r in ser.values())
    records["rw_baci_over_reported_2024"] = records["rw_baci_t"][-1] / records["rw_reported_t"][-1]
    records["drc_baci_over_reported_2024"] = records["drc_baci_t"][-1] / records["drc_reported_t"][-1]
    records["rw_to_china_2024"] = ser[last]["rwanda_exports_to_china_tonnes"] / ser[last]["rwanda_exports_tonnes"]
    records["drc_to_china_2024"] = ser[last]["drc_exports_to_china_tonnes"] / ser[last]["drc_exports_tonnes"]
    records["rw_usd_2024"] = ser[last]["rwanda_exports_usd_thousand"]
    records["rw_nbr_nbta_usd_m"] = inputs["rwanda_production_table"]["exports_total_2024_usd_bn"] * 1000 * inputs["rwanda_production_table"]["exports_niobium_tantalum_share_2024"]

    # US Census records (HTS ten-digit lines)
    cs, us = inputs["census"], inputs["us"]
    ore_us = {}
    for y in ("2019", "2024", "2025"):
        tot = census_sum(cs, ("2615906060",), y)
        ore_us[y] = {"total_t": tot / 1000, "australia": census_sum(cs, ("2615906060",), y, countries=["Australia"]) / tot,
                     "mozambique": census_sum(cs, ("2615906060",), y, countries=["Mozambique"]) / tot,
                     "rwanda": census_sum(cs, ("2615906060",), y, countries=["Rwanda"]) / tot,
                     "drc": census_sum(cs, ("2615906060",), y, countries=["DR Congo"]) / tot}
    repro_ore, _ = census_shares(cs, ("2615906060",), ("2021", "2022", "2023", "2024"))
    repro_metal, _ = census_shares(cs, US_METAL, ("2021", "2022", "2023", "2024"))
    mix24 = {"ta_weight": census_sum(cs, ("2615906060",), "2024") / census_sum(cs, US_ORE_LINES, "2024"),
             "ta_value": census_sum(cs, ("2615906060",), "2024", "usd") / census_sum(cs, US_ORE_LINES, "2024", "usd")}
    metal = {}
    for y in ("2019", "2024", "2025", "2026"):
        tot = census_sum(cs, US_METAL, y)
        metal[y] = {"total_t": tot / 1000, **{c: census_sum(cs, US_METAL, y, countries=[c]) / tot for c in ("China", "Germany", "Kazakhstan", "Thailand")}}
    caps = {}
    for y in ("2024", "2025"):
        s, t = census_shares(cs, CAP_LINES, (y,), "usd")
        caps[y] = {"total_usd_m": t / 1e6, "shares": dict(list(s.items())[:8])}
    census_out = {"ore": ore_us, "repro_ore_2021_24": {k: repro_ore.get(k, 0) for k in ("Australia", "Mozambique", "DR Congo", "United Arab Emirates")},
                  "repro_metal_china_2021_24": repro_metal.get("China", 0), "mix_2024": mix24, "metal": metal, "capacitors": caps,
                  "baci_us_unwrought_t": unw["weight"]["markets"]["United States"]["total"]}

    usd = {"consumption_change_2025": us["apparent_consumption"]["2025"] / us["apparent_consumption"]["2024"] - 1,
           "imports_revision_2024": us["imports"]["2024"] / us["first_estimate_2024"]["imports"] - 1}
    end = inputs["end_use_world_2022"]["shares"]

    def to(rec, market, origin, b):
        return rec[b]["markets"][market]["from"][origin]

    checks = [
        (ranked[:4] == [DRC, "Nigeria", "Rwanda", "Brazil"], "the order of the 2024 producers is no longer DR Congo, Nigeria, Rwanda, Brazil"),
        (0.505 <= mine["drc_2024"] < 0.515 and 0.145 <= mine["rw_2024"] < 0.155 and 0.655 <= mine["both_2024"] < 0.665,
         "the 2024 shares are no longer 51%, 15% and 66%"),
        (0.675 <= mine["both_2025"] < 0.685 and 0.515 <= mine["drc_2025"] < 0.525, "the 2025 estimate is no longer 52% and 68%"),
        (0.415 <= mine["drc_2024_first"] < 0.425 and 0.585 <= mine["both_2024_first"] < 0.595, "the first 2024 estimate no longer gives 42% and 59%"),
        (0.435 <= mine["drc_revision_2024"] < 0.445, "the revision of the 2024 Congolese figure is no longer 44%"),
        (mine["rw_2023_mcs24"] > 0.2 > mine["rw_2023_mcs25"], "the revision of Rwanda's 2023 share no longer reads as stated"),
        (abs(comp["drc_total_2024"] - m26["rows_2024"][DRC]) <= 20, "the country chapter's 2024 Congolese figure no longer matches the annual summary"),
        (comp["drc_cassiterite_share_2024"] == 0.5 and 0.43 < comp["drc_cassiterite_shares"]["2020"] < 0.45 < 0.55
         < comp["drc_cassiterite_shares"]["2023"] < 0.57, "the share of the Congolese figure carried in cassiterite has changed"),
        (abs(comp["drc_coltan_reproduced"] / dt["ta_in_coltan_t"][i24] - 1) < 0.02 and abs(comp["drc_cassiterite_reproduced"] / dt["ta_in_cassiterite_t"][i24] - 1) < 0.02,
         "the Congolese tantalum figures are no longer reproduced from the reported tonnages and the stated grades"),
        (comp["rw_total_2024"] == m26["rows_2024"]["Rwanda"], "Rwanda's chapter no longer adds to the annual summary's figure"),
        (0.465 <= comp["haut_katanga_share"] < 0.475, "Haut-Katanga is no longer 47% of Congolese coltan"),
        (0.405 <= other["wmd_drc"] < 0.415 and 0.195 <= other["wmd_rw"] < 0.205 and 0.605 <= other["wmd_both"] < 0.615, "the World Mining Data shares have changed"),
        (abs(other["ec_both"] - 0.52) < 1e-9, "the European Commission shares no longer add to 52%"),
        (all(series[y]["drc"] < series[2024]["drc"] for y in series if y < 2024) and series[2018]["both"] < 0.55,
         "the Congolese share no longer reaches its highest value of the series in 2024"),
        (not records["between_any_year"], "BACI now records trade in 2615.90 between the DR Congo and Rwanda"),
        (2.2 <= records["rw_baci_over_reported_2024"] < 2.3 and 0.4 <= records["drc_baci_over_reported_2024"] < 0.42,
         "the comparison of BACI with the reported coltan exports has changed"),
        (records["rw_to_china_2024"] > 0.78 and records["drc_to_china_2024"] > 0.93, "China no longer takes most of the Rwandan and Congolese 2615.90 shipments"),
        (ore["value"]["leader"] == "Rwanda" and 0.26 <= ore["value"]["leader_share"] < 0.27 and 0.13 <= ore["value"]["exporters"]["DR Congo"] < 0.14,
         "Rwanda and the DR Congo no longer have 27% and 13% of 2615.90 by value"),
        (ore["weight"]["leader"] == "Australia" and ore["unit_values"]["South Africa"] < 500 and ore["unit_values"]["Rwanda"] > 40000
         and ore["unit_values"]["DR Congo"] > 40000, "the unit values under 2615.90 no longer read as stated"),
        (0.51 <= ore["value"]["importers"]["China"] < 0.52 and 0.46 < to(ore, "China", "Rwanda", "value") < 0.48, "China's 2615.90 purchases by value have changed"),
        (to(ore, "United States", "Rwanda", "value") == 0 and to(ore, "United States", "DR Congo", "value") == 0
         and ore["value"]["markets"]["United States"]["largest_supplier"] == "Australia", "the US 2615.90 suppliers have changed"),
        (unw["weight"]["leader"] == "China" and unw["value"]["leader"] == "United States" and 0.245 <= unw["weight"]["leader_share"] < 0.255,
         "the leaders of 8103.20 are no longer China by weight and the United States by value"),
        (cap["value"]["leader"] == "China" and 0.19 <= cap["value"]["leader_share"] < 0.20, "China no longer has 20% of tantalum capacitor exports by value"),
        (0.84 <= ore_us["2024"]["australia"] < 0.855 and ore_us["2024"]["rwanda"] == 0 and ore_us["2024"]["drc"] == 0 and ore_us["2025"]["australia"] > 0.955
         and 0.28 <= ore_us["2019"]["rwanda"] < 0.29, "the US tantalum-ore suppliers (HTS 2615.90.6060) have changed"),
        (all(abs(census_out["repro_ore_2021_24"][k] - v) < 0.01 for k, v in (("Australia", 0.64), ("Mozambique", 0.10), ("DR Congo", 0.09),
                                                                            ("United Arab Emirates", 0.05))),
         "the Census records no longer reproduce the USGS ore import sources for 2021-24"),
        (0.43 <= census_out["repro_metal_china_2021_24"] < 0.44, "the Census reading of China's share of US metal imports, 2021-24, has changed"),
        (0.29 < mix24["ta_weight"] < 0.31 and 0.81 < mix24["ta_value"] < 0.83, "the tantalum line's share of US 2615.90 imports has changed"),
        (0.615 <= metal["2024"]["China"] < 0.625 and 0.065 <= metal["2025"]["China"] < 0.075 and metal["2025"]["Kazakhstan"] > metal["2025"]["Germany"],
         "the US imports of unwrought tantalum from China no longer fall from 62% to 7%"),
        (max(caps["2024"]["shares"], key=caps["2024"]["shares"].get) == "Israel", "Israel is no longer the largest US source of tantalum capacitors by value"),
        (abs(sum(end.values()) - 1) < 0.005 and max(end, key=end.get) == "Capacitors", "the world end-use shares no longer add up or no longer lead with capacitors"),
        (abs(sum(us["import_sources_2021_24"]["ores"].values()) - 1) < 0.005 and abs(sum(us["import_sources_2021_24"]["metal_powder"].values()) - 1) < 0.005,
         "the US import-source shares do not add to 100%"),
        (0.56 <= usd["consumption_change_2025"] < 0.59, "the rise in US apparent consumption no longer matches the 58% in the USGS text"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("tantalum page text no longer matches the data: " + message)
    return {"trade_year": last, "base_year": int(base), "mine": mine, "series": series, "composition": comp, "other_estimates": other,
            "trade": trade, "records": records, "census": census_out, "us": usd}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def legend(items, left, y=4):
    out, x = [], left
    for fill, label, width in items:
        out.append(f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{fill}"/><text x="{x + 15}" y="{y + 9}" fill="{INK}">{escape(label)}</text>')
        x += width
    return "".join(out)


def chart_shares(series):
    """The DR Congo's and Rwanda's shares of world tantalum output, by year (USGS, latest edition read for each year)."""
    left, plot, h = 62, 330, 11
    body, y = [], 28
    for year in sorted(series):
        s = series[year]
        y0 = y
        for value, fill, name in ((s["drc"], NAVY, "the DR Congo's share of world tantalum output"), (s["rw"], TEAL, "Rwanda's share of world tantalum output")):
            w = value * plot
            est = " (estimate)" if s["estimate"] else ""
            body.append(bar(left, y, w, h, fill, f"{year}{est}: {name}, {value:.0%} of {s['world']:,} t")
                        + f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 9.5}" fill="{INK}">{value:.0%}</text>')
            y += h + 1
        body.append(f'<text x="{left - 8}" y="{(y0 + y) / 2 + 4:.1f}" fill="{INK}" text-anchor="end">{year}{"e" if s["estimate"] else ""}</text>')
        y += 7
    leg = legend(((NAVY, "DR Congo", 100), (TEAL, "Rwanda", 100)), left)
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="The DR Congo\'s and Rwanda\'s shares of world tantalum output, by year, USGS" '
            f'style="{FONT};font-size:12px">' + leg + f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_records(rec):
    """Coltan exports as reported by each country (via USGS) beside the 2615.90 exports in BACI, tonnes gross weight."""
    left, plot, h = 48, 360, 10
    top = max(max(rec[k]) for k in ("drc_reported_t", "drc_baci_t", "rw_reported_t", "rw_baci_t"))
    body, y = [], 44
    for i, year in enumerate(rec["years"]):
        y0 = y
        for key, fill, name in (("drc_reported_t", NAVY, "DR Congo, coltan marked as reported exports (USGS)"),
                                ("drc_baci_t", GREY, "DR Congo, exports under 2615.90 in BACI"),
                                ("rw_reported_t", TEAL, "Rwanda, coltan marked as reported exports (USGS)"),
                                ("rw_baci_t", AMBER, "Rwanda, exports under 2615.90 in BACI")):
            v = rec[key][i]
            w = v / top * plot
            est = " (estimate)" if key == "rw_reported_t" and rec["rw_reported_estimated"][i] else ""
            body.append(bar(left, y, w, h, fill, f"{year}: {name}{est}, {v:,.0f} t")
                        + f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 8.5}" fill="{INK}">{v:,.0f}</text>')
            y += h + 1
        body.append(f'<text x="{left - 8}" y="{(y0 + y) / 2 + 4:.1f}" fill="{INK}" text-anchor="end">{year}</text>')
        y += 8
    leg = (legend(((NAVY, "DR Congo, reported coltan exports", 235), (GREY, "DR Congo, 2615.90 in BACI", 200)), left)
           + legend(((TEAL, "Rwanda, reported coltan exports", 235), (AMBER, "Rwanda, 2615.90 in BACI", 200)), left, 22))
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Coltan exports reported by the DR Congo and Rwanda and their exports under HS 2615.90 in BACI, tonnes, 2020 to 2024" '
            f'style="{FONT};font-size:12px">' + leg + f'<line x1="{left}" x2="{left}" y1="40" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, tantalum, 2026 edition", "mcs2025": "USGS, tantalum, 2025 edition", "mcs2024": "USGS, tantalum, 2024 edition",
          "myb2022": "USGS Minerals Yearbook 2022, tantalum", "myb_drc": "USGS Minerals Yearbook 2024, Congo (Kinshasa)",
          "myb_rwanda": "USGS Minerals Yearbook 2024, Rwanda", "wmd": "World Mining Data 2026", "ec_crm_2023": "European Commission, CRM study 2023",
          "census": "US Census Bureau", "baci": "CEPII BACI V202601", "wco_ch26": "WCO, HS 2017, Chapter 26", "wco_ch81": "WCO, HS 2017, Chapter 81",
          "wco_ch81_2022": "WCO, HS 2022, Chapter 81", "wco_ch85": "WCO, HS 2017, Chapter 85", "dodd_frank": "Public Law 111-203, section 1502",
          "usc_78m": "15 U.S.C. 78m(p)", "eu_2017_821": "Regulation (EU) 2017/821", "eu_2020_1588": "Delegated Regulation (EU) 2020/1588"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    mine, ser, comp, oth, trade, rec, cs = (r[k] for k in ("mine", "series", "composition", "other_estimates", "trade", "records", "census"))
    year, base = r["trade_year"], r["base_year"]
    m26, m25, m24 = inputs["mine_mcs2026"], inputs["mine_mcs2025"], inputs["mine_mcs2024"]
    dt, rt, us, ec, wmd = inputs["drc_production_table"], inputs["rwanda_production_table"], inputs["us"], inputs["ec_crm_2023"], inputs["wmd_2024"]
    ore, unw, cap, scrap, wro = trade["ore"], trade["unwrought"], trade["capacitors"], trade["scrap"], trade["wrought"]

    def exposure_cell(t, market, b, key):
        m = t[b]["markets"][market]
        small = SMALL["value"] if b == "value" else SMALL["weight"][key]
        if m["total"] < small:
            return f"under USD {small // 1000} million" if b == "value" else f"under {small} t"
        text = "own exporter" if m["from_world_leader"] is None else pct_cell(m["from_world_leader"])
        if m["largest_supplier"] and m["largest_supplier"] != t[b]["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = []
    for key, b in ROWS:
        t = trade[key]
        code = t["codes"][0]
        world = f'{t[b]["world"]:,.0f} t' if b == "weight" else f'USD {t[b]["world"] / 1e3:,.0f} million'
        label = f'{code[:4]}.{code[4:]} {SHORT[key]}, by {b}'
        exposure_rows.append(row(label, [world, f'{t[b]["leader"]} {pct(t[b]["leader_share"])}'] + [exposure_cell(t, m, b, key) for m in MARKETS]))

    code_rows = []
    for key in ("ore", "unwrought", "scrap", "wrought", "capacitors"):
        t = trade[key]
        code = t["codes"][0]
        code_rows.append("<tr>" + f'<th scope="row">{code[:4]}.{code[4:]}</th><td>{escape(inputs["codes"][code]["heading"])}</td>'
                         + f'<td class="n">{t["weight"]["world_base_year"]:,.0f}</td><td class="n">{t["weight"]["world"]:,.0f}</td>'
                         + f'<td class="n">{escape(t["weight"]["leader"])} {pct(t["weight"]["leader_share"])}</td>'
                         + f'<td class="n">{escape(t["value"]["leader"])} {pct(t["value"]["leader_share"])}</td><td>{escape(HOLDS[key])}</td></tr>')

    measure_rows = [
        ("USGS annual summary, 2026 edition", "2024", mine["drc_2024"], mine["rw_2024"], f'{m26["world_2024"]:,} t of tantalum'),
        ("USGS annual summary, 2026 edition (estimate)", "2025", mine["drc_2025"], mine["rw_2025"], f'{m26["world_2025"]:,} t of tantalum'),
        ("USGS annual summary, 2025 edition (first estimate)", "2024", mine["drc_2024_first"], mine["rw_2024_first"], f'{m25["world_2024"]:,} t of tantalum'),
        ("USGS annual summary, 2025 edition", "2023", mine["drc_2023_mcs25"], mine["rw_2023_mcs25"], f'{m25["world_2023"]:,} t of tantalum'),
        ("USGS annual summary, 2024 edition (first estimate)", "2023", mine["drc_2023_mcs24"], mine["rw_2023_mcs24"], f'{m24["world_2023"]:,} t of tantalum'),
        ("World Mining Data, 2026 edition", "2024", oth["wmd_drc"], oth["wmd_rw"], f'{wmd["total"]:,} t of tantalum oxide'),
        ("European Commission, CRM study 2023", "2016 to 2020", oth["ec_drc"], oth["ec_rw"], "share of global supply, extraction stage"),
    ]
    measure_rows = ["<tr>" + f'<th scope="row">{escape(a)}</th><td class="n">{escape(b)}</td><td class="n">{pct(c)}</td><td class="n">{pct(d)}</td>'
                    f'<td class="n">{pct(c + d)}</td><td>{escape(e)}</td></tr>' for a, b, c, d, e in measure_rows]

    record_rows = []
    for i, y in enumerate(rec["years"]):
        rw = f'{rec["rw_reported_t"][i]:,.0f}' + (" (estimate)" if rec["rw_reported_estimated"][i] else "")
        record_rows.append(row(y, [f'{rec["drc_reported_t"][i]:,}', f'{rec["drc_baci_t"][i]:,}', rw, f'{rec["rw_baci_t"][i]:,}', "none recorded"]))

    comp_rows = []
    for i, y in enumerate(dt["years"]):
        comp_rows.append(row(y, [f'{dt["coltan_gross_t"][i]:,}', f'{dt["ta_in_coltan_t"][i]:,}', f'{dt["cassiterite_gross_t"][i]:,}',
                                 f'{dt["ta_in_cassiterite_t"][i]:,}', pct(comp["drc_cassiterite_shares"][y]),
                                 f'{rt["ta_in_coltan_t"][i]:,}', f'{rt["ta_in_cassiterite_t"][i]:,}']))

    rule_rows = ["<tr>" + f'<th scope="row">{escape(e["description"])}</th><td>{escape(e["cn"])}</td><td class="n">{e["threshold_kg"]:,}</td>'
                 f'<td>{escape(LABELS[e["set_by"]])}</td></tr>' for e in inputs["rules"]["eu"]["annex_i_tantalum"]]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        name = {"Dem. Rep. of the Congo": "DR Congo", "USA": "United States"}.get(top["name"], top["name"]) if top else None
        lead = f'{name} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")
    for code, key in (("261590", "ore"), ("810320", "unwrought")):
        lead = next(iter(tr["years_data"][str(tyear)][code]["exporters"]))
        want = {"ore": "RW", "unwrought": "US"}[key]
        if lead["iso"] != want or abs(lead["share"] - trade[key]["value"]["leader_share"]) > 0.001:
            raise SystemExit(f"tantalum page text no longer matches the data: the frozen value extract and extract_exposure.py differ for {code}")

    def mk(t, market, origin, b):
        return pct_cell(t[b]["markets"][market]["from"][origin])

    ex_list = lambda t, b, n: ", ".join(f"{k} {pct(v)}" for k, v in t[b]["top_exporters"][:n])  # noqa: E731
    im_list = lambda t, b, n: ", ".join(f"{k} {pct(v)}" for k, v in t[b]["top_importers"][:n])  # noqa: E731
    src_us = us["import_sources_2021_24"]
    end = inputs["end_use_world_2022"]["shares"]
    caps24 = cs["capacitors"]["2024"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base, "value_year": tyear,
        "chart_shares": chart_shares(ser), "chart_records": chart_records(rec),
        "code_rows": "\n".join(code_rows), "exposure_rows": "\n".join(exposure_rows), "measure_rows": "\n".join(measure_rows),
        "record_rows": "\n".join(record_rows), "comp_rows": "\n".join(comp_rows), "rule_rows": "\n".join(rule_rows), "trade_rows": "\n".join(trade_rows),
        # output
        "drc_24": pct(mine["drc_2024"]), "rw_24": pct(mine["rw_2024"]), "both_24": pct(mine["both_2024"]), "ng_24": pct(mine["ng_2024"]),
        "br_24": pct(mine["br_2024"]), "drc_24_t": num(m26["rows_2024"][DRC]), "rw_24_t": num(m26["rows_2024"]["Rwanda"]),
        "ng_24_t": num(m26["rows_2024"]["Nigeria"]), "br_24_t": num(m26["rows_2024"]["Brazil"]), "world_24": num(m26["world_2024"]),
        "drc_25": pct(mine["drc_2025"]), "rw_25": pct(mine["rw_2025"]), "both_25": pct(mine["both_2025"]),
        "drc_24_first": pct(mine["drc_2024_first"]), "both_24_first": pct(mine["both_2024_first"]), "drc_24_first_t": num(m25["rows_2024"][DRC]),
        "world_24_first": num(m25["world_2024"]), "drc_rev": pct(mine["drc_revision_2024"]), "world_rev": pct(mine["world_revision_2024"]),
        "rw_23_24ed": pct(mine["rw_2023_mcs24"]), "rw_23_25ed": pct(mine["rw_2023_mcs25"]), "rw_23_24ed_t": num(m24["rows_2023"]["Rwanda"]),
        "rw_23_25ed_t": num(m25["rows_2023"]["Rwanda"]), "ng_23_24ed_t": num(m24["rows_2023"]["Nigeria"]), "ng_23_25ed_t": num(m25["rows_2023"]["Nigeria"]),
        "both_2018": pct(ser[2018]["both"]), "drc_2018": pct(ser[2018]["drc"]), "drc_2019": pct(ser[2019]["drc"]), "rw_2018": pct(ser[2018]["rw"]),
        "wmd_drc": pct(oth["wmd_drc"]), "wmd_rw": pct(oth["wmd_rw"]), "wmd_both": pct(oth["wmd_both"]), "wmd_ng": pct(oth["wmd_ng"]), "wmd_br": pct(oth["wmd_br"]),
        "ec_both": pct(oth["ec_both"]),
        "drc_coltan_t": num(dt["coltan_gross_t"][-1]), "drc_cass_t": num(dt["cassiterite_gross_t"][-1]), "drc_ta_coltan": num(dt["ta_in_coltan_t"][-1]),
        "drc_ta_cass": num(dt["ta_in_cassiterite_t"][-1]), "drc_cass_share": pct(comp["drc_cassiterite_share_2024"]),
        "drc_cass_2020": pct(comp["drc_cassiterite_shares"]["2020"]), "drc_cass_2023": pct(comp["drc_cassiterite_shares"]["2023"]),
        "drc_chapter_total": num(comp["drc_total_2024"]), "hk_share": pct(comp["haut_katanga_share"]), "kivus_share": pct(comp["kivus_share"]),
        "rw_ta_coltan": num(rt["ta_in_coltan_t"][-1]), "rw_ta_cass": num(rt["ta_in_cassiterite_t"][-1]), "rw_coltan_t": num(rt["coltan_kg"][-1] / 1000),
        # the records of the two countries
        "rw_ratio": f'{rec["rw_baci_over_reported_2024"]:.1f}', "drc_ratio": pct(rec["drc_baci_over_reported_2024"]),
        "rw_baci_24": num(rec["rw_baci_t"][-1]), "drc_baci_24": num(rec["drc_baci_t"][-1]),
        "rw_to_cn": pct(rec["rw_to_china_2024"]), "drc_to_cn": pct(rec["drc_to_china_2024"]),
        "rw_baci_usd": f'{rec["rw_usd_2024"] / 1000:,.0f}', "rw_nbr_usd": f'{rec["rw_nbr_nbta_usd_m"]:,.0f}',
        # trade
        "ore_world_v": f'{ore["value"]["world"] / 1000:,.0f}', "ore_world_w_kt": f'{ore["weight"]["world"] / 1000:,.0f}',
        "ore_rw_v": pct(ore["value"]["leader_share"]), "ore_drc_v": pct(ore["value"]["exporters"]["DR Congo"]),
        "ore_au_w": pct(ore["weight"]["leader_share"]), "ore_za_w": pct(ore["weight"]["exporters"]["South Africa"]),
        "ore_cn_m_v": pct(ore["value"]["importers"]["China"]), "ore_cn_rw_v": mk(ore, "China", "Rwanda", "value"), "ore_cn_drc_v": mk(ore, "China", "DR Congo", "value"),
        "ore_cn_m_w": pct(ore["weight"]["importers"]["China"]), "ore_th_m_w": pct(ore["weight"]["importers"]["Thailand"]),
        "uv_za": num(ore["unit_values"]["South Africa"]), "uv_au": num(ore["unit_values"]["Australia"]), "uv_rw": num(ore["unit_values"]["Rwanda"]),
        "uv_drc": num(ore["unit_values"]["DR Congo"]), "uv_br": num(ore["unit_values"]["Brazil"]),
        "ore_us_au_v": mk(ore, "United States", "Australia", "value"), "ore_eu_top": ore["value"]["markets"]["European Union"]["largest_supplier"],
        "ore_eu_top_share": pct(ore["value"]["markets"]["European Union"]["largest_supplier_share"]), "ore_jp_rw_v": mk(ore, "Japan", "Rwanda", "value"),
        "ore_importers_v": im_list(ore, "value", 4),
        "unw_world_t": num(unw["weight"]["world"]), "unw_world_v": f'{unw["value"]["world"] / 1000:,.0f}',
        "unw_ex_w": ex_list(unw, "weight", 6), "unw_ex_v": ex_list(unw, "value", 6), "unw_im_w": im_list(unw, "weight", 5),
        "unw_us_cn_w": mk(unw, "United States", "China", "weight"), "unw_us_kz_w": mk(unw, "United States", "Kazakhstan", "weight"),
        "unw_eu_top": unw["weight"]["markets"]["European Union"]["largest_supplier"],
        "unw_eu_top_share": pct(unw["weight"]["markets"]["European Union"]["largest_supplier_share"]),
        "unw_jp_top": unw["weight"]["markets"]["Japan"]["largest_supplier"], "unw_jp_top_share": pct(unw["weight"]["markets"]["Japan"]["largest_supplier_share"]),
        "unw_kr_top": unw["weight"]["markets"]["South Korea"]["largest_supplier"],
        "unw_kr_top_share": pct(unw["weight"]["markets"]["South Korea"]["largest_supplier_share"]),
        "uv_unw_cn": num(unw["unit_values"]["China"]), "uv_unw_us": num(unw["unit_values"]["United States"]), "uv_unw_de": num(unw["unit_values"]["Germany"]),
        "uv_unw_jp": num(unw["unit_values"]["Japan"]),
        "wro_cn_w": pct(wro["weight"]["exporters"]["China"]), "wro_im": im_list(wro, "value", 3), "wro_us_cn": mk(wro, "United States", "China", "weight"),
        "scrap_world_t": num(scrap["weight"]["world"]), "scrap_us_m": pct(scrap["weight"]["importers"]["United States"]),
        "cap_world_v": f'{cap["value"]["world"] / 1000:,.0f}', "cap_ex_v": ex_list(cap, "value", 8), "cap_im_v": im_list(cap, "value", 3),
        "cap_hk_x": pct(cap["value"]["exporters"]["Hong Kong"]), "cap_hk_m": pct(cap["value"]["importers"]["Hong Kong"]),
        "cap_us_top": cap["value"]["markets"]["United States"]["largest_supplier"],
        "cap_us_top_share": pct(cap["value"]["markets"]["United States"]["largest_supplier_share"]),
        "unw_im_mx": pct(unw["weight"]["importers"]["Mexico"]), "unw_im_id": pct(unw["weight"]["importers"]["Indonesia"]),
        "unw_im_sv": pct(unw["weight"]["importers"]["El Salvador"]),
        "cap_x_mx": pct(cap["value"]["exporters"]["Mexico"]), "cap_x_id": pct(cap["value"]["exporters"]["Indonesia"]),
        "cap_x_sv": pct(cap["value"]["exporters"]["El Salvador"]),
        # US Census
        "us_ore_24_t": num(cs["ore"]["2024"]["total_t"]), "us_ore_au_24": pct(cs["ore"]["2024"]["australia"]), "us_ore_mz_24": pct(cs["ore"]["2024"]["mozambique"]),
        "us_ore_au_25": pct(cs["ore"]["2025"]["australia"]), "us_ore_rw_19": pct(cs["ore"]["2019"]["rwanda"]),
        "rp_au": pct(cs["repro_ore_2021_24"]["Australia"], 1), "rp_mz": pct(cs["repro_ore_2021_24"]["Mozambique"], 1),
        "rp_drc": pct(cs["repro_ore_2021_24"]["DR Congo"], 1), "rp_ae": pct(cs["repro_ore_2021_24"]["United Arab Emirates"], 1),
        "rp_cn_metal": pct(cs["repro_metal_china_2021_24"]), "mix_w": pct(cs["mix_2024"]["ta_weight"]), "mix_v": pct(cs["mix_2024"]["ta_value"]),
        "us_met_24_t": num(cs["metal"]["2024"]["total_t"]), "us_met_cn_24": pct(cs["metal"]["2024"]["China"]), "us_met_25_t": num(cs["metal"]["2025"]["total_t"]),
        "us_met_cn_25": pct(cs["metal"]["2025"]["China"]), "us_met_kz_25": pct(cs["metal"]["2025"]["Kazakhstan"]), "us_met_de_25": pct(cs["metal"]["2025"]["Germany"]),
        "us_met_cn_26": pct(cs["metal"]["2026"]["China"]), "us_met_cn_19": pct(cs["metal"]["2019"]["China"]), "baci_us_unw_t": num(cs["baci_us_unwrought_t"]),
        "us_cap_24_usd": f'{caps24["total_usd_m"]:,.0f}',
        "us_cap_list": ", ".join(f"{k} {pct(v)}" for k, v in list(caps24["shares"].items())[:5]),
        # US figures from USGS
        "us_imp_24": num(us["imports"]["2024"]), "us_imp_24_first": num(us["first_estimate_2024"]["imports"]), "us_imp_25": num(us["imports"]["2025"]),
        "us_cons_24": num(us["apparent_consumption"]["2024"]), "us_cons_25": num(us["apparent_consumption"]["2025"]),
        "us_cons_change": pct(r["us"]["consumption_change_2025"]), "us_nir": pct(us["net_import_reliance"]), "us_value_m": num(us["value_consumed_2025_usd_m"]),
        "us_price_24": num(us["price_tantalite_usd_kg_ta2o5"]["2024"]), "us_price_25": num(us["price_tantalite_usd_kg_ta2o5"]["2025"]),
        "us_o_au": pct(src_us["ores"]["Australia"]), "us_o_drc": pct(src_us["ores"]["Congo (Kinshasa)"]), "us_o_mz": pct(src_us["ores"]["Mozambique"]),
        "us_o_ae": pct(src_us["ores"]["United Arab Emirates"]),
        "us_m_cn": pct(src_us["metal_powder"]["China"]), "us_m_de": pct(src_us["metal_powder"]["Germany"]), "us_m_kz": pct(src_us["metal_powder"]["Kazakhstan"]),
        "us_m_th": pct(src_us["metal_powder"]["Thailand"]), "us_dla": f'{us["dla_order_usd_m"]:g}', "us_dla_contract": num(us["dla_contract_usd_m"]),
        # end use
        "eu_cap": pct(end["Capacitors"]), "eu_chem": pct(end["Chemicals"]), "eu_sput": pct(end["Sputtering targets"]), "eu_super": pct(end["Superalloys"]),
        "ec_ir": pct(ec["import_reliance"]),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update(render_europe(inputs, r["europe"], r))
    values.update({"q_" + k: escape(v["text"], quote=False) for k, v in quotes.items()})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


# ---------------------------------------------------------------------------------------------------------------------
# Europe's own record (added 16 December 2026; lower case for ore added 31 December 2026): Eurostat Comext and PRODCOM tables in data/, the sourced figures of the
# 'europe' block of evidence_inputs.json and the documented sourcing links in data/sourcing_links.json.
# ---------------------------------------------------------------------------------------------------------------------
DATA = HERE / "data"
LINKS = DATA / "sourcing_links.json"
EU_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
LAST = "2025"
# the lines of the chain as they appear on the page; two pairs of lines were renumbered on 1 January 2022
EU_LINES = (
    ("ore", "Ore and concentrate, published line", ("26159000",), "2615 90 00"),
    ("ore_conf", "Ores of heading 2615, confidential trade", ("2615XXXX",), "2615 not elsewhere specified"),
    ("slag", "Slag mainly of niobium or tantalum", ("26209920",), "2620 99 20"),
    ("unwrought", "Unwrought tantalum and powder", ("81032000",), "8103 20 00"),
    ("scrap", "Waste and scrap", ("81033000",), "8103 30 00"),
    ("mill", "Bars, rods, wire, sheet, foil", ("81039910", "81039010"), "8103 99 10 (8103 90 10 to 2021)"),
    ("articles", "Other articles and crucibles", ("81039990", "81039090", "81039100"), "8103 99 90, 8103 91 00 (8103 90 90 to 2021)"),
    ("capacitors", "Tantalum capacitors", ("85322100",), "8532 21 00"),
)
ORE_CODES = ("26159000", "2615XXXX")
HIDDEN_LINES = {"unwrought": ("810320XX",), "scrap": ("810330XX",), "articles": ("810399XX",), "capacitors": ("853221XX",)}
NO_FACTOR = (  # goods that carry tantalum for which no sourced factor was found; import size from Comext
    ("85171300", "Smartphones", "units"), ("84715000", "Processing units of computers", "units"), ("85423190", "Processors and controllers", "kg"),
    ("84111230", "Turbojets of 44 to 132 kN thrust", "units"), ("84111280", "Turbojets of over 132 kN thrust", "units"), ("84119100", "Parts of turbojets and turbopropellers", "kg"),
    ("75022000", "Unwrought nickel alloys", "kg"), ("75051200", "Bars, rods and profiles of nickel alloys", "kg"), ("75062000", "Plates, sheet and foil of nickel alloys", "kg"),
    ("82090020", "Inserts of cemented carbides", "kg"), ("82090080", "Other tips and plates of cemented carbides", "kg"),
)


def read_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def eu_trade(rows, codes, year, flow="import"):
    """Extra-EU total and partners for a set of CN8 lines in one year: {origin: [kg, eur]}."""
    out = {}
    for r in rows:
        if r["cn8"] in codes and r["year"] == year and r["flow"] == flow:
            slot = out.setdefault(r["origin"], [0, 0])
            slot[0] += int(r["kg"])
            slot[1] += int(r["eur"])
    return out


def top(d, k=0, n=3, skip=("Extra-EU total",)):
    items = sorted(((o, v) for o, v in d.items() if o not in skip and "not specified" not in o), key=lambda x: -x[1][k])
    return items[:n]


def evaluate_europe(inputs):
    eu_in = inputs["europe"]
    ann, mem, intra = read_csv("eu_annual.csv"), read_csv("eu_members_annual.csv"), read_csv("eu_intra_trade.csv")
    hist = read_csv("eu_imports_history.csv")
    meta = load(DATA / "eurostat_meta.json")
    prod = load(DATA / "prodcom.json")
    links = load(LINKS)
    r = {"eurostat_updated": meta["eurostat_updated"]}

    # 1. imports from outside the EU by line, mass and value
    lines = {}
    for key, label, codes, cn in EU_LINES:
        per_year = {}
        for y in EU_YEARS:
            d = eu_trade(ann, codes, y)
            t = d.get("Extra-EU total", [0, 0])
            hid = eu_trade(ann, HIDDEN_LINES.get(key, ()), y).get("Extra-EU total", [0, 0])
            per_year[y] = {"kg": t[0], "eur": t[1], "hidden_kg": hid[0], "hidden_eur": hid[1]}
        last = eu_trade(ann, codes, LAST)
        tot = last.get("Extra-EU total", [0, 0])
        lines[key] = {"label": label, "cn": cn, "codes": list(codes), "years": per_year,
                      "top_value": [(o, v[1] / tot[1] if tot[1] else 0) for o, v in top(last, 1)],
                      "top_mass": [(o, v[0] / tot[0] if tot[0] else 0) for o, v in top(last, 0)],
                      "exports": {y: eu_trade(ann, codes, y, "export").get("Extra-EU total", [0, 0]) for y in EU_YEARS}}
    r["lines"] = lines

    # 2. the ore line: unit value by origin as a grade signal, 2019 to 2025
    g = eu_in["ore_grade_scenarios"]
    ore_rows, cand_kg = [], {}
    for y in EU_YEARS:
        merged = {}
        for code in ORE_CODES:  # each line classified on its own, then origins summed
            for o, v in eu_trade(ann, (code,), y).items():
                if o != "Extra-EU total" and v[0] > 0 and v[1] / v[0] >= g["uv_threshold_eur_kg"]:
                    slot = merged.setdefault(o, [0, 0])
                    slot[0] += v[0]
                    slot[1] += v[1]
        cand = list(merged.items())
        cand_kg[y] = sum(v[0] for o, v in cand)
        ore_rows.append((y, eu_trade(ann, ORE_CODES, y).get("Extra-EU total", [0, 0]), cand))
    cand_by_origin = {y: {o: v for o, v in c} for y, t, c in ore_rows}
    r["ore_grade"] = {"candidate_kg": cand_kg, "candidate_eur": {y: sum(v[1] for v in cand_by_origin[y].values()) for y in EU_YEARS},
                      "all_kg": {y: t[0] for y, t, c in ore_rows}, "by_origin": cand_by_origin,
                      "visible_candidate_kg": {y: sum(v[0] for o, v in eu_trade(ann, ("26159000",), y).items()
                                                      if o != "Extra-EU total" and v[0] > 0 and v[1] / v[0] >= g["uv_threshold_eur_kg"]) for y in EU_YEARS},
                      "ta_t_scenarios": {k: cand_kg[LAST] * g["ta2o5_" + k] * inputs["ta_in_ta2o5"] / 1000 for k in ("low", "central", "high")}}
    # history: when did ore of tantalum grade last enter the EU-27 from outside
    hist_ore = {}
    for rr in hist:
        if rr["cn8"] == "26159000" and rr["origin"] != "Extra-EU total" and int(rr["kg"]) > 0:
            uv = int(rr["eur"]) / int(rr["kg"])
            if uv >= g["uv_threshold_eur_kg"]:
                hist_ore.setdefault(rr["year"], []).append((rr["origin"], int(rr["kg"]), uv))
    r["ore_history"] = {y: sorted(v, key=lambda x: -x[1]) for y, v in sorted(hist_ore.items())}
    r["ore_history_totals"] = {rr["year"]: int(rr["kg"]) for rr in hist if rr["cn8"] == "26159000" and rr["origin"] == "Extra-EU total"}
    r["slag_history_totals"] = {rr["year"]: int(rr["kg"]) for rr in hist if rr["cn8"] == "26209920" and rr["origin"] == "Extra-EU total"}

    # 3. member states: who imports what in the last year
    def members(code, flow="import", year=LAST):
        out = {}
        for rr in mem:
            if rr["cn8"] == code and rr["flow"] == flow and rr["year"] == year and rr["origin"] == "Extra-EU total":
                out[rr["member_state"]] = (int(rr["kg"]), int(rr["eur"]))
        return dict(sorted(out.items(), key=lambda x: -x[1][0]))

    def member_origin(code, member, flow="import", year=LAST):
        out = {}
        for rr in mem:
            if rr["cn8"] == code and rr["flow"] == flow and rr["year"] == year and rr["member_state"] == member and rr["origin"] != "Extra-EU total":
                out[rr["origin"]] = (int(rr["kg"]), int(rr["eur"]))
        return dict(sorted(out.items(), key=lambda x: -x[1][0]))

    r["members"] = {"unwrought": members("81032000"), "scrap": members("81033000"), "capacitors": members("85322100"),
                    "ore_exports": members("26159000", "export"), "ore_conf": {y: members("2615XXXX", "import", y) for y in EU_YEARS},
                    "products_conf_exports": {y: members("8103XXXX", "export", y) for y in EU_YEARS}}
    r["conf_exports"] = {y: eu_trade(ann, ("8103XXXX",), y, "export").get("Extra-EU total", [0, 0]) for y in EU_YEARS}
    r["conf_exports_dest"] = [(o, v[1] / r["conf_exports"][LAST][1]) for o, v in top(eu_trade(ann, ("8103XXXX",), LAST, "export"), 1)]
    r["cz_unwrought"] = member_origin("81032000", "Czechia")
    r["cz_unwrought_intra"] = sum(int(x["kg"]) for x in intra if x["cn8"] == "81032000" and x["year"] == LAST and x["importer"] == "Czechia")
    r["de_ore_exports"] = member_origin("26159000", "Germany", "export")
    r["ee_unwrought_exports"] = {y: members("81032000", "export", y).get("Estonia", (0, 0)) for y in EU_YEARS}
    r["intra_ee_de"] = {y: sum(int(x["kg"]) for x in intra if x["cn8"] == "81032000" and x["year"] == y and x["importer"] == "Germany" and x["origin"] == "Estonia")
                        for y in EU_YEARS}

    # 4. PRODCOM sold production
    def pc(key, ctry):
        out = {}
        for y, cells in prod["products"].get(key, {}).get("years", {}).items():
            c = cells.get(ctry, {})
            out[y] = {"kg": c.get("PRODQNT"), "eur": c.get("PRODVAL"), "flag": (c.get("PQNTFLAG") or "").strip(), "vflag": (c.get("PVALFLAG") or "").strip()}
        return dict(sorted(out.items()))
    r["prodcom"] = {"unwrought_ee": pc("unwrought", "EE"), "unwrought_de": pc("unwrought", "DE"), "unwrought_eu": pc("unwrought", "EU27_2020"),
                    "mill_de": pc("bars_sheet_wire", "DE"), "mill_ee": pc("bars_sheet_wire", "EE"), "mill_eu": pc("bars_sheet_wire", "EU27_2020"),
                    "articles_de": pc("articles", "DE"), "articles_eu": pc("articles", "EU27_2020"),
                    "tantalates_de": pc("tantalates", "DE"), "caps_eu": pc("electrolytic_capacitors", "EU27_2020")}
    reporters = {y: [c for c, v in cells.items() if not c.startswith("EU") and (v.get("PRODQNT") or 0) > 0]
                 for y, cells in prod["products"]["unwrought"]["years"].items()}
    r["prodcom_unwrought_reporters"] = reporters

    # 5. tantalum content of what enters (Modelled): conversion steps
    cs = eu_in["capacitor_ta_share"]
    og_kg = r["ore_grade"]["candidate_kg"][LAST]
    caps_kg = lines["capacitors"]["years"][LAST]["kg"]
    content = {
        "ore": {k: og_kg * g["ta2o5_" + k] * inputs["ta_in_ta2o5"] / 1000 for k in ("low", "central", "high")},
        "unwrought": {k: lines["unwrought"]["years"][LAST]["kg"] / 1000 for k in ("low", "central", "high")},
        "mill": {k: lines["mill"]["years"][LAST]["kg"] / 1000 for k in ("low", "central", "high")},
        "articles": {k: lines["articles"]["years"][LAST]["kg"] / 1000 for k in ("low", "central", "high")},
        "capacitors": {k: caps_kg * cs[k]["value"] / 1000 for k in ("low", "central", "high")},
    }
    r["content"] = content
    r["content_as_material"] = {k: sum(content[x][k] for x in ("ore", "unwrought", "mill", "articles")) for k in ("low", "central", "high")}

    # 6. inside goods (Modelled): capacitors and notebooks; goods with no sourced factor
    nb = eu_in["notebook_ta_g"]
    lap = eu_trade(ann, ("84713000",), LAST).get("Extra-EU total")
    lap_units = next(float(x["supplementary_units"]) for x in ann if x["cn8"] == "84713000" and x["year"] == LAST and x["flow"] == "import" and x["origin"] == "Extra-EU total")
    notebook = {"units": lap_units, "kg": lap[0], "eur": lap[1],
                "t": {"low": lap_units * nb["capacitor_mass_g"] * nb["share_low"] / 1e6, "central": lap_units * nb["central"] / 1e6,
                      "high": lap_units * nb["capacitor_mass_g"] * nb["share_high"] / 1e6}}
    nf = []
    for code, label, unit in NO_FACTOR:
        rec = next((x for x in ann if x["cn8"] == code and x["year"] == LAST and x["flow"] == "import" and x["origin"] == "Extra-EU total"), None)
        if rec is None:
            raise SystemExit(f"tantalum: no {LAST} EU import record for {code}")
        nf.append({"code": code, "label": label, "unit": unit, "kg": int(rec["kg"]), "eur": int(rec["eur"]),
                   "units": float(rec["supplementary_units"]) if rec["supplementary_units"] else None})
    r["inside"] = {"capacitors": content["capacitors"], "notebooks": notebook, "no_factor": nf}

    # 7. the episode: monthly EU imports of unwrought tantalum and powder, and Estonia's sold output
    mon = read_csv("eu_monthly.csv")
    q = {}
    for rr in mon:
        if rr["cn8"] == "81032000" and rr["flow"] == "import" and rr["origin"] == "Extra-EU total":
            yq = rr["month"][:4]
            q[yq] = q.get(yq, 0) + int(rr["kg"])
    r["unwrought_monthly_sum"] = q
    lastm = {}
    for rr in mon:
        if rr["cn8"] in ORE_CODES and rr["flow"] == "import" and rr["origin"] in ("DR Congo", "Rwanda") and int(rr["kg"]) > 0:
            if int(rr["eur"]) / int(rr["kg"]) >= g["uv_threshold_eur_kg"]:
                lastm[rr["origin"]] = max(lastm.get(rr["origin"], ""), rr["month"])
    r["last_month_drc_rw"] = lastm
    r["monthly_last"] = max(rr["month"] for rr in mon)

    # 7b. lower case for ore (added 31 December 2026): a concentrate blended below the transport exemption, the grade that
    # the customs values imply, and what a lower unit-value line would add. The three grades of step 5 are kept.
    bl = eu_in["blending"]
    thr, alt = g["uv_threshold_eur_kg"], g["screen_alt_eur_kg"]
    content["ore"]["blended"] = og_kg * g["ta2o5_blended"] * inputs["ta_in_ta2o5"] / 1000
    r["ore_grade"]["ta_t_scenarios"]["blended"] = content["ore"]["blended"]
    r["content_as_material"]["blended"] = content["ore"]["blended"] + sum(content[x]["central"] for x in ("unwrought", "mill", "articles"))
    limit = bl["exemption"]["table_value_bq_g"] * bl["exemption"]["factor"]
    ratios = bl["tic_2007"]["table_b5"]["bq_g_per_pct_ta2o5"]
    price = {**bl["price_usd_kg_ta2o5"]["years"], **inputs["us"]["price_tantalite_usd_kg_ta2o5"]}
    fx = bl["usd_per_eur"]["years"]
    implied = lambda eur_kg, y: eur_kg * fx[y] / price[y]  # noqa: E731  grade at which the value equals the USGS price of the content
    years = {}
    for y in EU_YEARS:
        kg, eur = cand_kg[y], r["ore_grade"]["candidate_eur"][y]
        rows_alt = [(code, o, v) for code in ORE_CODES for o, v in eu_trade(ann, (code,), y).items()
                    if o != "Extra-EU total" and v[0] > 0 and alt <= v[1] / v[0] < thr]
        years[y] = {"kg": kg, "eur_kg": eur / kg, "price_usd_kg_ta2o5": price[y], "usd_per_eur": fx[y], "implied_grade": implied(eur / kg, y),
                    "blended_eur_kg": g["ta2o5_blended"] * price[y] / fx[y], "screen_grade": thr * fx[y] / price[y],
                    "origins": {o: {"kg": v[0], "eur_kg": v[1] / v[0], "implied_grade": implied(v[1] / v[0], y)}
                                for o, v in cand_by_origin[y].items() if v[0] >= 5000},
                    "added_at_alt_kg": sum(v[0] for _, _, v in rows_alt),
                    "added_at_alt_rows": sorted(([code, o, v[0], v[1] / v[0]] for code, o, v in rows_alt), key=lambda x: -x[2])}
    # the largest row between the two lines, month by month: a blended concentrate, or a yearly average of two kinds of ore?
    big_y = max(EU_YEARS, key=lambda y: years[y]["added_at_alt_kg"])
    big_code, big_o, big_kg, big_uv = years[big_y]["added_at_alt_rows"][0]
    big_months = [(int(rr["kg"]), int(rr["eur"]) / int(rr["kg"])) for rr in mon
                  if rr["cn8"] == big_code and rr["flow"] == "import" and rr["origin"] == big_o and rr["month"][:4] == big_y and int(rr["kg"]) >= 1000]
    # months of a tonne or more below the line, within the lines and origins counted for the year
    counted = {y: {(code, o) for code in ORE_CODES for o, v in eu_trade(ann, (code,), y).items()
                   if o != "Extra-EU total" and v[0] > 0 and v[1] / v[0] >= thr} for y in EU_YEARS}
    low_lots = [{"month": rr["month"], "line": rr["cn8"], "origin": rr["origin"], "kg": int(rr["kg"]), "eur_kg": int(rr["eur"]) / int(rr["kg"]),
                 "implied_grade": implied(int(rr["eur"]) / int(rr["kg"]), rr["month"][:4])}
                for rr in mon if rr["flow"] == "import" and rr["month"][:4] in counted and (rr["cn8"], rr["origin"]) in counted[rr["month"][:4]]
                and int(rr["kg"]) >= 1000 and int(rr["eur"]) / int(rr["kg"]) < thr]
    low_conf = [x for x in low_lots if x["line"] == "2615XXXX"]
    low_pub_last = [x for x in low_lots if x["line"] == "26159000" and x["month"][:4] == LAST]
    r["blending"] = {
        "grade": g["ta2o5_blended"], "exemption_bq_g": limit, "ore_t": content["ore"]["blended"], "material_t": r["content_as_material"]["blended"],
        "grade_at_exemption": {k: limit / ratios[k] / 100 for k in ("median", "p90", "max")},
        "activity_central_at_median_bq_g": 100 * g["ta2o5_central"] * ratios["median"],
        "years": years, "price_ratio_last": years[LAST]["implied_grade"] / g["ta2o5_blended"],
        "screen_alt_eur_kg": alt, "screen_alt_grade": implied(alt, LAST),
        "largest_alt_row": {"year": big_y, "line": big_code, "origin": big_o, "kg": big_kg, "eur_kg": big_uv,
                            "months_low_kg": sum(k for k, u in big_months if u < alt), "months_low_max_eur_kg": max(u for k, u in big_months if u < alt),
                            "months_high_kg": sum(k for k, u in big_months if u >= thr), "months_high_min_eur_kg": min(u for k, u in big_months if u >= thr),
                            "months_between_kg": sum(k for k, u in big_months if alt <= u < thr)},
        "low_lots": low_lots, "low_lots_confidential": low_conf, "low_lots_published_last": low_pub_last,
    }

    # 8. sourcing links: counts per stage
    L = links["links"]
    for l in L:
        tc = l.get("trade_check")
        if tc:
            rows = read_csv(tc["file"])
            keys = [k for k in tc if k != "file"]
            hit = [x for x in rows if all(x[k] == tc[k] for k in keys)]
            if not hit or int(hit[0]["kg"]) <= 0:
                raise SystemExit(f"tantalum: sourcing link {l['id']} no longer has a trade record")
            l["computed"] = {"kg": int(hit[0]["kg"]), "eur": int(hit[0]["eur"])}
    r["links"] = {"total": len(L), "europe": sum(1 for l in L if l["europe"]),
                  "named": sum(1 for l in L if l["europe"] and (l["seller"] != "none named" or l["seller_country"] not in ("not stated",))),
                  "suspended": sum(1 for l in L if l["relation"] == "sourcing suspended"),
                  "suspended_buyers": sorted({l["buyer"].split(" (")[0].replace("TANIOBIS GmbH", "TANIOBIS Group") for l in L if l["relation"] == "sourcing suspended"}),
                  "processing_stopped": sum(1 for l in L if l["relation"] == "ore processing stopped"),
                  "ngo": sum(1 for l in L if l["class"] == "NGO investigation"),
                  "silent": sum(1 for l in L if l["relation"] in ("origin not stated", "customers not named")),
                  "china": sum(1 for l in L if l["china"]),
                  "by_class": dict(Counter(l["class"] for l in L))}
    r["links_list"] = L

    # checks: each sentence below depends on them
    ul, last_unw = lines["unwrought"], lines["unwrought"]["years"][LAST]
    og = r["ore_grade"]
    drc_rw = lambda y: sum(og["by_origin"][y].get(c, (0, 0))[0] for c in ("DR Congo", "Rwanda"))  # noqa: E731
    r["ore_drc_rw_share"] = {y: drc_rw(y) / og["candidate_kg"][y] for y in EU_YEARS}
    conf_members = {m for y in EU_YEARS for m in r["members"]["ore_conf"][y]}
    checks = [
        (conf_members == {"Germany"}, "a member state other than Germany now holds trade under the confidential ore heading"),
        (all(drc_rw(y) == 0 for y in ("2024", "2025")), "ore from the DR Congo or Rwanda at concentrate unit values entered the EU again in 2024 or 2025"),
        (max(lastm.values()) == "2023-05", "the last month of ore from the DR Congo or Rwanda is no longer May 2023"),
        (og["candidate_kg"]["2022"] > 3 * og["candidate_kg"][LAST], "tantalum-grade ore imports no longer fell more than three-fold from 2022"),
        (max(og["by_origin"][LAST], key=lambda o: og["by_origin"][LAST][o][0]) == "Brazil", "Brazil is no longer the largest origin of tantalum-grade ore"),
        (sum(og["visible_candidate_kg"].values()) < 0.01 * sum(og["candidate_kg"].values()), "the published ore line now carries 1% or more of the tantalum-grade ore"),
        (max(r["members"]["unwrought"], key=lambda m: r["members"]["unwrought"][m][0]) == "Czechia", "Czechia is no longer the largest importer of 8103 20 00"),
        (lines["unwrought"]["top_value"][0][0] == "Japan", "Japan is no longer the largest origin of 8103 20 00 by value"),
        (lines["unwrought"]["years"]["2022"]["kg"] > 5 * lines["unwrought"]["years"][LAST]["kg"], "EU imports of 8103 20 00 no longer fell more than five-fold from 2022"),
        (all(v == ["EE"] for y, v in reporters.items() if v), "a country other than Estonia now reports sold production of unwrought tantalum"),
        (r["prodcom"]["unwrought_ee"]["2022"]["kg"] > 3 * r["prodcom"]["unwrought_ee"]["2024"]["kg"], "Estonia's sold output no longer fell more than three-fold from 2022 to 2024"),
        (content["capacitors"]["low"] > content["unwrought"]["central"], "tantalum in imported capacitors no longer exceeds unwrought imports at the low share"),
        (all(lines[k]["years"][LAST]["hidden_kg"] < 0.05 * max(lines[k]["years"][LAST]["kg"], 1) for k in HIDDEN_LINES), "trade hidden for confidentiality is now 5% or more of a product line"),
        (all(lines[k]["years"][LAST]["hidden_kg"] < 0.02 * max(lines[k]["years"][LAST]["kg"], 1) for k in HIDDEN_LINES), "hidden trade is now 2% or more of a product line"),
        (r["conf_exports"][LAST][0] > sum(lines[k]["exports"][LAST][0] for k in ("unwrought", "scrap", "mill", "articles"))
         and r["conf_exports"][LAST][1] > sum(lines[k]["exports"][LAST][1] for k in ("unwrought", "scrap", "mill", "articles")),
         "Germany's confidential exports of heading 8103 are no longer larger than the published exports"),
        (max(("slag", "ore_conf", "ore", "capacitors"), key=lambda k: lines[k]["years"][LAST]["kg"]) in ("slag", "ore_conf", "ore")
         and max(lines, key=lambda k: lines[k]["years"][LAST]["eur"]) == "capacitors", "the largest lines by mass or by value have changed"),
        (content["capacitors"]["central"] + r["inside"]["notebooks"]["t"]["central"] > sum(content[x]["central"] for x in ("ore", "unwrought", "mill", "articles")),
         "tantalum inside capacitors and notebooks no longer exceeds that in ore, metal and articles on central factors"),
        (0.25 <= min(r["ore_drc_rw_share"][y] for y in ("2019", "2020", "2021", "2022")) and max(r["ore_drc_rw_share"][y] for y in ("2019", "2020", "2021", "2022")) <= 0.67,
         "the DR Congo and Rwanda share of 2019-2022 is no longer between a quarter and two thirds"),
        (set(m for y in EU_YEARS for m in r["members"]["products_conf_exports"][y]) == {"Germany"}, "a member state other than Germany now holds confidential exports of heading 8103"),
        (content["capacitors"]["low"] + r["inside"]["notebooks"]["t"]["low"] <= r["content_as_material"]["high"] < content["capacitors"]["high"] + r["inside"]["notebooks"]["t"]["high"],
         "the range for tantalum inside capacitors and notebooks no longer overlaps that for ore, metal and articles only at its low end"),
        ((r["members"]["unwrought"]["Czechia"][0] + r["cz_unwrought_intra"]) / 1000 < content["capacitors"]["low"],
         "Czechia's intake of unwrought tantalum and powder is no longer below the tantalum in imported capacitors at the low share"),
        (max(r["members"]["unwrought"].values(), key=lambda v: v[0]) == r["members"]["unwrought"]["Czechia"]
         and sorted(v[0] for v in r["members"]["unwrought"].values())[-2] < 0.5 * r["members"]["unwrought"]["Czechia"][0],
         "another member state now imports half or more of Czechia's tonnage of unwrought tantalum and powder"),
        (r["links"]["suspended"] == 2 and r["links"]["suspended_buyers"] == ["TANIOBIS Group"] and r["links"]["processing_stopped"] == 1,
         "the links recording a stopped origin or stopped ore processing have changed"),
        (r["de_ore_exports"].get("Thailand", (0, 1))[1] / max(r["de_ore_exports"].get("Thailand", (1, 1))[0], 1) >= g["uv_threshold_eur_kg"],
         "Germany's ore exports to Thailand are no longer at a tantalum-concentrate unit value"),
        # lower case for ore (31 December 2026)
        (g["ta2o5_blended"] < g["ta2o5_low"] and limit == 10, "the lower case is no longer below the three grades, or the exemption is no longer 10 Bq/g"),
        (r["blending"]["grade_at_exemption"]["max"] < g["ta2o5_blended"] <= r["blending"]["grade_at_exemption"]["p90"] < r["blending"]["grade_at_exemption"]["median"]
         <= g["ta2o5_low"] + 0.005, "the lower case no longer lies at or under the grade that nine sampled shipments in ten would reach at the exemption"),
        (thr <= years[LAST]["blended_eur_kg"] < thr + 2 and round(100 * years[LAST]["screen_grade"]) == 9,
         "a concentrate at the lower case is no longer worth just above the unit-value line at the latest price"),
        (all(g["ta2o5_low"] <= years[y]["implied_grade"] <= g["ta2o5_high"] + 0.02 for y in EU_YEARS),
         "the grade that the customs values imply has left the range of the three grades in some year"),
        (round(r["blending"]["price_ratio_last"]) == 3, "the customs value of the latest year is no longer about three times that of a concentrate at the lower case"),
        (years[LAST]["added_at_alt_kg"] < 0.02 * cand_kg[LAST] and all(years[y]["added_at_alt_kg"] < 1000 for y in ("2020", "2021", "2022", "2023")),
         "a lower unit-value line now adds 2% or more in the latest year, or a tonne or more in 2020 to 2023"),
        (big_y == "2019" and big_o == "Australia" and big_kg > 0.99 * years["2019"]["added_at_alt_kg"]
         and r["blending"]["largest_alt_row"]["months_between_kg"] == 0
         and r["blending"]["largest_alt_row"]["months_low_kg"] + r["blending"]["largest_alt_row"]["months_high_kg"] > 0.999 * big_kg,
         "the one large row between the two unit-value lines is no longer Australia in 2019, or its months no longer divide into two groups"),
        (len(low_conf) == 3 and all(0.07 <= x["implied_grade"] <= 0.11 for x in low_conf) and {x["origin"] for x in low_conf} == {"Brazil", "Ethiopia"},
         "the monthly entries below the line in the confidential heading, within the origins counted, have changed"),
        (len(low_pub_last) == 1 and low_pub_last[0]["origin"] == "China" and low_pub_last[0]["kg"] > 0.5 * r["ore_grade"]["visible_candidate_kg"][LAST],
         "the tonnage counted in the published line in the latest year is no longer mostly one low-valued monthly entry from China"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("tantalum page text no longer matches the data: " + message)
    return r


def t1(kg, places=1):
    """kilograms to tonnes, as text"""
    return f"{kg / 1000:,.{places}f}"


def eur_m(eur, places=1):
    return f"{eur / 1e6:,.{places}f}"


def cell(text, numeric=False):
    return f'<td class="n">{text}</td>' if numeric else f"<td>{text}</td>"


def table(caption, label, head, rows):
    h = "".join(f'<th scope="col">{escape(x)}</th>' for x in head)
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}"><table><caption>{caption}</caption>'
            f"<thead><tr>{h}</tr></thead><tbody>\n" + "\n".join(rows) + "\n</tbody></table></div>")


def chart_ore(eu):
    """Stacked bars: EU imports of ore at concentrate unit values, by origin group, 2019 to 2025 (tonnes)."""
    og = eu["ore_grade"]
    groups = (("DR Congo, Rwanda, Burundi", NAVY, ("DR Congo", "Rwanda", "Burundi")), ("Brazil", TEAL, ("Brazil",)), ("Other origins", AMBER, None))
    W, H, left, top_, bh, gap = 640, 330, 70, 34, 26, 12
    peak = max(og["candidate_kg"].values()) / 1000
    scale = (W - left - 90) / peak
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="EU imports of ore at concentrate unit values by origin, 2019 to 2025" style="{FONT};font-size:12px">',
             legend([(c, n, len(n) * 7 + 34) for n, c, _ in groups], left)]
    for i, y in enumerate(EU_YEARS):
        yy = top_ + i * (bh + gap)
        x = left
        bo = og["by_origin"][y]
        named = set()
        for name, colour, members in groups:
            if members:
                kg = sum(bo.get(m, (0, 0))[0] for m in members)
                named |= set(members)
            else:
                kg = sum(v[0] for o, v in bo.items() if o not in named)
            w = kg / 1000 * scale
            if kg:
                parts.append(bar(x, yy, w, bh, colour, f"{y}: {name}, {t1(kg, 0)} t"))
            x += w
        parts.append(f'<text x="{left - 8}" y="{yy + bh / 2 + 4}" text-anchor="end" font-size="12" fill="{INK}">{y}</text>')
        parts.append(f'<text x="{x + 6}" y="{yy + bh / 2 + 4}" font-size="12" fill="{INK}">{t1(og["candidate_kg"][y], 0)} t</text>')
    parts.append("</svg>")
    return "".join(parts)


def render_europe(inputs, eu, r):
    E, src = inputs["europe"], inputs["sources"]
    L, og, P, content, inside = eu["lines"], eu["ore_grade"], eu["prodcom"], eu["content"], eu["inside"]
    y0 = LAST
    v = {}
    # imports table
    rows = []
    for key, label, codes, cn in EU_LINES:
        d = L[key]
        yrs = d["years"]
        last = yrs[y0]
        uv = last["eur"] / last["kg"] if last["kg"] else 0
        leaders = ", ".join(f"{escape(o)} {pct(s)}" for o, s in d["top_value"]) if last["eur"] else "none"
        rows.append("<tr>" + f'<th scope="row">{escape(label)}<br><small>{escape(cn)}</small></th>'
                    + "".join(cell(t1(yrs[y]["kg"]), True) for y in ("2019", "2022", "2023", "2024", y0))
                    + cell(eur_m(last["eur"]), True) + cell(f"{uv:,.0f}", True) + cell(leaders) + "</tr>")
    v["eu_import_table"] = table(
        "Which forms of tantalum does the EU-27 buy from outside the EU, and from where? Imports from outside the EU, tonnes of product mass as declared "
        f"(the mass of the goods, not of the tantalum in them), value in million euros and euros a kilogram for {y0}, and the three largest origins by value in {y0} "
        "(share of the line's value). Eurostat Comext, DS-045409, update of 16 December 2026.",
        "EU imports of tantalum forms by customs line",
        ["Line", "2019 (t)", "2022 (t)", "2023 (t)", "2024 (t)", f"{y0} (t)", f"{y0} (EUR m)", "EUR/kg", f"Largest origins by value, {y0}"], rows)
    # ore by origin
    orow = []
    for y in EU_YEARS:
        bo = sorted(og["by_origin"][y].items(), key=lambda x: -x[1][0])
        listing = ", ".join(f"{escape(o)} {t1(k[0])} t at {k[1] / k[0]:,.0f} EUR/kg" for o, k in bo if k[0] >= 1000)
        orow.append("<tr>" + f'<th scope="row">{y}</th>' + cell(t1(og["all_kg"][y], 0), True) + cell(t1(og["candidate_kg"][y], 0), True)
                    + cell(pct(eu["ore_drc_rw_share"][y]), True) + cell(listing) + "</tr>")
    v["ore_table"] = table(
        "Where does the EU's tantalum ore come from, and did it change? EU-27 imports from outside the EU under heading 2615 (the published line 2615 90 00 and the "
        f"confidential trade of the heading), tonnes of product mass. A line is counted as concentrate when its unit value is at least {E['ore_grade_scenarios']['uv_threshold_eur_kg']} euros "
        "a kilogram, a grade signal, not a grade. Share of the DR Congo and Rwanda in that tonnage. Origins of 1 t or more listed. Eurostat Comext.",
        "EU imports of tantalum-grade ore by origin",
        ["Year", "All of heading 2615 (t)", "At concentrate unit values (t)", "DR Congo and Rwanda", "Origins at concentrate unit values"], orow)
    v["chart_ore"] = chart_ore(eu)
    # customs split
    crow = []
    for c in E["customs_split"]:
        crow.append("<tr>" + f'<th scope="row">{escape(c["stage"])}<br><small>HS {escape(c["hs6"])}</small></th>' + cell(escape(c["cn8"])) + cell(escape(c["taric10"]))
                    + cell(escape(c["us"])) + cell(escape(c["jp"])) + cell(escape(c["cn"])) + cell(escape(c["mixes"])) + "</tr>")
    v["customs_table"] = table(
        "What does each customs line hold, from the six-digit heading to the finest national split? Legal texts of the EU Combined Nomenclature (CN8) and TARIC (ten digits), "
        "the US tariff (ten digits), Japan's statistical code (nine digits); China's schedule was not read and its split is given only where an EU source reports it.",
        "Customs lines for tantalum from HS6 to national ten-digit lines", ["Stage", "EU CN8", "EU TARIC10", "United States HTS10", "Japan 9-digit", "China 10-digit", "What the line still mixes"], crow)
    # conversion steps (Modelled)
    g, cs, nb = E["ore_grade_scenarios"], E["capacitor_ta_share"], E["notebook_ta_g"]
    lo_hi = lambda d: f'{d["low"]:,.0f} / {d["central"]:,.0f} / {d["high"]:,.0f}'  # noqa: E731
    steps = [
        ("Ore at concentrate unit values", f'{t1(og["candidate_kg"][y0], 0)} t of concentrate (product mass)',
         f'Ta2O5 grade {pct(g["ta2o5_low"])} / {pct(g["ta2o5_central"])} / {pct(g["ta2o5_high"])} (assumption; {pct(g["ta2o5_central"])} is the grade USGS assumes for Congolese coltan); tantalum is {inputs["ta_in_ta2o5"]:.3f} of Ta2O5 by mass (stoichiometry)',
         lo_hi(content["ore"])),
        ("Ore at concentrate unit values, lower case: blended for transport", f'{t1(og["candidate_kg"][y0], 0)} t of concentrate (product mass)',
         f'Ta2O5 grade {pct(g["ta2o5_blended"])} (assumption: a concentrate blended below the transport exemption of {eu["blending"]["exemption_bq_g"]} Bq/g; basis in the next section); tantalum is {inputs["ta_in_ta2o5"]:.3f} of Ta2O5 by mass',
         f'{content["ore"]["blended"]:,.0f}'),
        ("Unwrought tantalum and powder", f'{t1(L["unwrought"]["years"][y0]["kg"])} t', "product mass taken as tantalum mass (assumption: metal and powder)", f'{content["unwrought"]["central"]:,.0f}'),
        ("Bars, rods, wire, sheet, foil", f'{t1(L["mill"]["years"][y0]["kg"])} t', "product mass taken as tantalum mass (assumption; alloys would carry less)", f'{content["mill"]["central"]:,.0f}'),
        ("Other articles and crucibles", f'{t1(L["articles"]["years"][y0]["kg"])} t', "product mass taken as tantalum mass (assumption; articles may include other metals)", f'{content["articles"]["central"]:,.0f}'),
        ("Waste and scrap", f'{t1(L["scrap"]["years"][y0]["kg"])} t', "no sourced factor: content of scrap is not stated in any source read", "not estimated"),
        ("Tantalum capacitors", f'{t1(L["capacitors"]["years"][y0]["kg"])} t',
         f'tantalum {pct(cs["low"]["value"])} / {pct(cs["central"]["value"], 1)} / {pct(cs["high"]["value"], 1)} of capacitor mass (peer-reviewed measurement of one type; industry association range quoted by the Oeko-Institut)',
         lo_hi(content["capacitors"])),
        ("Notebooks and other portable computers (CN 8471 30 00)", f'{inside["notebooks"]["units"] / 1e6:,.1f} million units',
         f'{nb["central"]:g} g of tantalum a notebook (Oeko-Institut, notebooks sold in Germany in 2010); range {nb["capacitor_mass_g"]:g} g of tantalum capacitors at {pct(nb["share_low"], 1)} to {pct(nb["share_high"], 1)} tantalum',
         lo_hi(inside["notebooks"]["t"])),
    ]
    v["conversion_table"] = table(
        f"How much tantalum did the EU's imports of {y0} carry? Modelled: conversion steps from the mass of the customs line to the mass of the element, each with its source and class. "
        "Tonnes of tantalum; three figures are low / central / high, moving one input at a time; the lower case for ore is a fourth figure, on a row of its own.",
        "Conversion from customs mass to tantalum content", ["Good", f"Imported in {y0}", "Step and source", "Tantalum (t)"],
        ["<tr>" + f'<th scope="row">{escape(a)}</th>' + cell(escape(b), True) + cell(escape(c)) + cell(d, True) + "</tr>" for a, b, c, d in steps])
    # inside goods: goods with no sourced factor
    nrow = []
    for x in inside["no_factor"]:
        size = f'{x["units"] / 1e6:,.1f} million units' if x["unit"] == "units" and x["units"] and x["units"] > 1e5 else (
            f'{x["units"]:,.0f} units' if x["unit"] == "units" and x["units"] else f'{t1(x["kg"], 0)} t')
        nrow.append("<tr>" + f'<th scope="row">{escape(x["label"])}<br><small>CN {x["code"][:4]} {x["code"][4:6]} {x["code"][6:]}</small></th>' + cell(size, True)
                    + cell(eur_m(x["eur"], 0), True) + "</tr>")
    v["no_factor_table"] = table(
        f"Which imported goods carry tantalum for which no sourced factor was found? EU-27 imports from outside the EU in {y0}: supplementary units where Eurostat records them, otherwise tonnes of product mass; value in million euros. No tantalum content is estimated for these lines.",
        "Imported goods that carry tantalum, with no sourced factor", ["Good", f"Imported in {y0}", "Value (EUR m)"], nrow)
    # plants
    prow = []
    for p in E["plants"]:
        prow.append("<tr>" + f'<th scope="row">{escape(p["operator"])}</th>' + "".join(cell(escape(p[k])) for k in ("place", "stage", "status", "capacity", "output", "inputs"))
                    + cell(link(src, p["source"], LABELS_EU.get(p["source"]))) + "</tr>")
    v["plant_table"] = table(
        "Which plants in the EU handle tantalum, and what do they say they make and buy? Capacity is kept apart from output; 'not published' means no figure was found in the sources read.",
        "Register of tantalum plants in the EU", ["Operator", "Place", "Stage", "Status", "Capacity", "Output", "Inputs, as stated", "Source"], prow)
    # PRODCOM
    def pcell(d, y):
        c = d.get(y)
        if not c or c["kg"] is None:
            return cell("confidential" if c and "C" in c["flag"] else "not reported", True)
        mark = " (estimate)" if "E" in c["flag"] else ""
        return cell(f'{c["kg"] / 1000:,.1f}{mark}', True)
    pcy = ("2019", "2021", "2022", "2023", "2024", "2025")
    pc_rows = [("Unwrought tantalum and powder (24.45.30.20), Estonia", P["unwrought_ee"]), ("Bars, rods, wire, sheet (24.45.30.21), Germany", P["mill_de"]),
               ("Bars, rods, wire, sheet (24.45.30.21), Estonia", P["mill_ee"]), ("Other articles of tantalum (24.45.30.22), Germany", P["articles_de"])]
    v["prodcom_table"] = table(
        "What does the EU make, by the official production statistics? PRODCOM sold production, tonnes of product mass; Germany's figures are Eurostat estimates. "
        "No other member state reports a quantity under these codes in these years; the cells of several member states, Austria and France among them, are confidential in some years.",
        "PRODCOM sold production of tantalum products", ["Product and country"] + list(pcy),
        ["<tr>" + f'<th scope="row">{escape(a)}</th>' + "".join(pcell(d, y) for y in pcy) + "</tr>" for a, d in pc_rows])
    # three layers
    m26 = inputs["mine_mcs2026"]
    drc24 = m26["rows_2024"][DRC] / m26["world_2024"]
    rw24 = m26["rows_2024"]["Rwanda"] / m26["world_2024"]
    fac = E["rmis"]["facilities_july_2023"]
    fac_total = sum(fac.values())
    trade = r["trade"]
    ul, cl = L["unwrought"], L["capacitors"]
    by_stage = lambda words: [l for l in eu["links_list"] if l["europe"] and any(w in l["stage"] for w in words)]  # noqa: E731

    def l3(words):
        ls = by_stage(words)
        named = [l for l in ls if l["seller"] != "none named" or l["seller_country"] != "not stated"]
        return len(ls), len(named)
    lay = [
        ("Ore and concentrate", "CN 2615 90 00 and confidential trade of heading 2615",
         f'DR Congo {pct(drc24)}, Rwanda {pct(rw24)} of world output (2024, tonnes of tantalum content; USGS estimate)',
         f'DR Congo and Rwanda {pct(eu["ore_drc_rw_share"][y0])} of the tonnage at concentrate unit values in {y0} ({pct(eu["ore_drc_rw_share"]["2022"])} in 2022); Brazil {pct(og["by_origin"][y0]["Brazil"][0] / og["candidate_kg"][y0])}',
         l3(("ore",)), "TANIOBIS and NPM Silmet state they stopped buying ore from the DR Congo and Rwanda, or stopped processing ore, at the end of 2023; the Penouta mine names no buyer"),
        ("Processed materials (oxide, salts)", "no line of its own",
         f'China {fac["China"]} of {fac_total} smelters, refiners and processors (July 2023; a count of facilities, not output; JRC)',
         "not measurable: tantalum oxide and potassium fluorotantalate share basket lines with other compounds",
         l3(("processed",)), "TANIOBIS: intermediates only from smelters on the RMI conformant list, none named; owned by JX Advanced Metals of Japan since 2018"),
        ("Metal and powder", "CN 8103 20 00",
         f'no output by country published; world exports {trade["unwrought"]["weight"]["leader"]} {pct(trade["unwrought"]["weight"]["leader_share"])} by weight (2024, BACI; trade, not production)',
         f'Japan {pct(ul["top_value"][0][1])}, China {pct(dict(ul["top_value"])["China"])} of the value in {y0}; Czechia {pct(eu["members"]["unwrought"]["Czechia"][0] / ul["years"][y0]["kg"])} of the mass',
         l3(("metal and powder",)), "NPM Silmet (Estonia) owned by Neo Performance Materials (Canada); KYOCERA AVX names no powder supplier; trade records Japan and China to Czechia, Estonia to Germany"),
        ("Capacitors", "CN 8532 21 00",
         f'no output by country published; world exports {trade["capacitors"]["value"]["leader"]} {pct(trade["capacitors"]["value"]["leader_share"])} by value (2024, BACI; trade, not production)',
         f'United States {pct(cl["top_value"][0][1])}, China {pct(dict(cl["top_value"])["China"])} of the value in {y0}',
         l3(("capacitors",)), "the Lanškroun plant belongs to KYOCERA AVX; no document names a European buyer's capacitor supplier"),
    ]
    v["layers_table"] = table(
        "Does the share of world production carry through to what Europe imports and to what its firms say they buy? Layer 1: the world's production or, where none is published, world trade at the stage, by country. Layer 2: the EU's imports from outside the EU, by origin, as its customs statistics record them. "
        "Layer 3: documented links of buyers with plants in the EU (data/sourcing_links.json): links recorded, and of them links that name a seller, origin or owner.",
        "Three layers of dependence for tantalum", ["Stage and customs line", "Layer 1: share of world production", "Layer 2: share of EU imports", "Layer 3: links (named)", "What the links document"],
        ["<tr>" + f'<th scope="row">{escape(a)}<br><small>{escape(b)}</small></th>' + cell(escape(c)) + cell(escape(d)) + cell(f"{n[0]} ({n[1]})", True) + cell(escape(w)) + "</tr>"
         for a, b, c, d, n, w in lay])
    eu["three_layers_rows"] = [{"stage": a, "line": b, "layer1": c, "layer2": d, "layer3": {"links": n[0], "named": n[1], "what": w}} for a, b, c, d, n, w in lay]
    # links table
    lrow = []
    for l in eu["links_list"]:
        if l["class"] == "inference from trade":
            c = l["computed"]
            what = f'{t1(c["kg"])} t, {eur_m(c["eur"], 2)} million euros in {l["period"]} ({c["eur"] / c["kg"]:,.0f} EUR/kg)'
        else:
            what = f'“{escape(l["quote"])}”'
            if l.get("position"):
                what += f'<br><small>Company position: {escape(l["position"])}</small>'
        lrow.append("<tr>" + f'<th scope="row">{escape(l["buyer"])} <small>({escape(l["buyer_country"])})</small></th>' + cell(f'{escape(l["seller"])} <small>({escape(l["seller_country"])})</small>')
                    + cell(escape(l["relation"])) + cell(escape(l["period"])) + cell(what) + cell(escape(l["class"])) + "</tr>")
    v["links_table"] = table(
        "Who buys tantalum from whom, on the record? Each row is one documented link: buyer, seller or origin, relation, period, the words of the source (or the customs figures for a link read from trade), and the class of evidence. For a link from an NGO investigation, the company's stated position is given under the words of the source.",
        "Documented sourcing links of the tantalum chain", ["Buyer", "Seller, origin or owner", "Relation", "Period", "Evidence", "Class"], lrow)
    # cross-check with the two EU reference sources
    sc, rm, ms = E["scrreen"], E["rmis"], E["msa_2016"]
    sp = E["usgs_spain"]["years"]
    xrow = [
        ("Import reliance", f'{pct(sc["import_reliance"])} (SCRREEN, extraction stage, 2016-2020)', f'EU mine output {sp["2023"]} t of tantalum in 2023 and {sp["2024"]} in 2024 (USGS, Spain)', "Agree: the EU mines almost no tantalum."),
        ("EU suppliers of ore", f'DR Congo {pct(sc["eu_suppliers"]["DR Congo"])}, Rwanda {pct(sc["eu_suppliers"]["Rwanda"])}, Brazil {pct(sc["eu_suppliers"]["Brazil"])} (SCRREEN; RMIS repeats them)',
         f'DR Congo and Rwanda {pct(min(eu["ore_drc_rw_share"][y] for y in ("2019", "2020", "2021", "2022")))} to {pct(max(eu["ore_drc_rw_share"][y] for y in ("2019", "2020", "2021", "2022")))} of the EU tonnage at concentrate unit values in 2019-2022, none in 2024-{y0}',
         "Differ. SCRREEN's 'EU suppliers' are the same figures as its world producers, so they are world shares used as a proxy; its text adds that tantalum trade cannot be read in Comext. The confidential heading carries it."),
        ("Trade code", f'“{escape(sc["quote_trade"])}”', "Tantalum-grade ore enters almost wholly under the confidential trade of heading 2615, all declared by Germany", "Agree on the published line; the confidential heading, not used by SCRREEN, adds the origins."),
        ("EU primary production", f'{rm["eu_primary_t_ta"]["2021"]:g} t of tantalum in 2021: Spain {rm["spain_t_ta"]["2021"]:g}, France {rm["france_t_ta"]:g} (RMIS)', f'Spain {sp["2021"]} t in 2021 (USGS)',
         "Differ for Spain by about a quarter; the sources read do not explain the difference. RMIS counts the French by-product; USGS has no French row."),
        ("Processing in the EU", f'“{escape(sc["quote_processing"])}”; Germany 3 and Estonia 2 of {fac_total} facilities worldwide, July 2023 (RMIS)', "Register above: Goslar and Laufenburg operating; Sillamäe stopped processing ore in December 2023",
         "Agree on Germany and Estonia; the Estonian plant's change after December 2023 is later than both sources."),
        ("Capacitor making", f'“{escape(sc["quote_avx"])}”', f'Czechia took {pct(eu["members"]["unwrought"]["Czechia"][0] / ul["years"][y0]["kg"])} of the EU\'s imports of unwrought tantalum and powder by mass in {y0}; KYOCERA AVX states that its Lanškroun plant makes tantalum electrolytic capacitors (register above)',
         f'Agree on the plant and its place: no other member state took more than {pct(sorted(v[0] for v in eu["members"]["unwrought"].values())[-2] / ul["years"][y0]["kg"])} of that mass. The customs record cannot count makers, so it is consistent with SCRREEN\'s one maker but does not show that there is only one.'),
        ("Capacitors used in the EU", f'“{escape(sc["quote_capacitors"])}”', f'Modelled: {content["capacitors"]["low"]:,.0f} to {content["capacitors"]["high"]:,.0f} t of tantalum in imported tantalum capacitors in {y0}, against {t1(eu["members"]["unwrought"]["Czechia"][0] + eu["cz_unwrought_intra"])} t of unwrought tantalum and powder received by Czechia from all origins',
         "Agree on the comparison that can be made: imported capacitors carry several times the metal and powder that reached Czechia. EU use of tantalum in capacitor making is not published, so the share is not computed."),
        ("End uses", "Capacitors 36%, superalloys 28%, chemicals 14%, mill products 12%, carbides 9% (RMIS; finished products used in the EU, 2016)",
         "World, 2022: capacitors 39%, chemicals 21%, sputtering targets 16%, superalloys 11%, mill products 9%, cemented carbides 4% (USGS citing a market-research company)",
         "Differ in scope (EU against world), year and categories: superalloys weigh more in the EU, where SCRREEN cites an estimate that the EU could use half of the tantalum used in superalloys."),
        ("Recycling", f'End-of-life recycling input rate {pct(ms["eol_rir"])}, collection rate {pct(ms["collection_rate"])}, end-of-life recycling rate {pct(ms["eol_rr"])} (JRC, 2016)',
         f'EU imports of tantalum waste and scrap {t1(L["scrap"]["years"][y0]["kg"])} t in {y0}, content unknown; US: "as much as 30%" of consumption by primary processors (USGS)',
         "Not comparable: the JRC rates are EU flows of 2016; no later EU figure was found."),
        ("Flows in 2016", f'{ms["input_primary"]} t of tantalum in primary and {ms["input_secondary"]} t in secondary material entered EU refining; {ms["processed_output"]} t of processed materials made (JRC)',
         f'Modelled: {content["ore"]["low"]:,.0f} to {content["ore"]["high"]:,.0f} t of tantalum in ore at concentrate unit values in {y0} ({content["ore"]["blended"]:,.0f} t in the lower case of a blended concentrate)', "Differ in year and basis; the customs record read here does not reach back to 2016 for the confidential heading, so the two cannot be joined into a series."),
    ]
    v["crosscheck_table"] = table(
        "Do the EU's two reference sources agree with this record? Each figure with its source, year, unit and stage; where they differ, the reason found.",
        "Cross-check with SCRREEN and the JRC Raw Materials Information System", ["Indicator", "SCRREEN or RMIS", "This page", "Agreement and reason"],
        ["<tr>" + f'<th scope="row">{escape(a)}</th>' + cell(b) + cell(escape(c)) + cell(escape(d)) + "</tr>" for a, b, c, d in xrow])
    # lower case for ore: the grade that the customs values imply, year by year
    B, bl_in = eu["blending"], E["blending"]
    t5 = bl_in["tic_2007"]["table_b5"]
    brow = []
    for y in EU_YEARS:
        b = B["years"][y]
        brow.append("<tr>" + f'<th scope="row">{y}</th>' + cell(t1(b["kg"], 0), True) + cell(f'{b["eur_kg"]:,.1f}', True) + cell(f'{b["price_usd_kg_ta2o5"]:,.0f}', True)
                    + cell(f'{b["usd_per_eur"]:.3f}', True) + cell(pct(b["implied_grade"]), True) + cell(f'{b["blended_eur_kg"]:,.1f}', True) + "</tr>")
    v["blending_table"] = table(
        "Do the customs values fit a concentrate blended down to " + pct(g["ta2o5_blended"]) + " Ta2O5? EU-27 imports of ore at concentrate unit values: tonnes of product mass, "
        "average customs value in euros a kilogram, the USGS annual average price of tantalite in US dollars a kilogram of Ta2O5 content, the ECB annual average "
        "exchange rate, the grade at which the value equals the price of the Ta2O5 contained (Modelled: value x exchange rate / price), and the value that a concentrate of "
        + pct(g["ta2o5_blended"]) + " would have at that price. Eurostat Comext; USGS Mineral Commodity Summaries 2024 (2019, 2020) and 2026 (2021 to 2025); European Central Bank.",
        "Grade implied by the customs value of EU ore imports",
        ["Year", "At concentrate unit values (t)", "Average value (EUR/kg)", "USGS price (USD/kg of Ta2O5)", "US dollars per euro", "Grade the value implies",
         f"Value of a {pct(g['ta2o5_blended'])} concentrate (EUR/kg)"], brow)
    A, lots = B["largest_alt_row"], B["low_lots_confidential"]
    early, late = [y for y in EU_YEARS if y < "2022"], [y for y in EU_YEARS if y >= "2022"]  # the USGS price rose in 2022
    if not min(B["years"][y]["screen_grade"] for y in early) >= g["ta2o5_blended"] > max(B["years"][y]["screen_grade"] for y in late):
        raise SystemExit("tantalum page text no longer matches the data: the unit-value line no longer stands above the lower case before 2022 and below it since")
    quiet = [y for y in EU_YEARS if B["years"][y]["added_at_alt_kg"] < 1000]
    if quiet != ["2020", "2021", "2022", "2023"]:
        raise SystemExit("tantalum page text no longer matches the data: the years in which a lower unit-value line adds under a tonne have changed")
    v.update({
        "bl_grade": pct(g["ta2o5_blended"]), "bl_limit": B["exemption_bq_g"], "bl_table_value": bl_in["exemption"]["table_value_bq_g"],
        "bl_ore_t": f'{B["ore_t"]:,.0f}', "bl_mat_t": f'{B["material_t"]:,.0f}', "eu_ore_ta_c": f'{content["ore"]["central"]:,.0f}',
        "bl_n": bl_in["tic_2007"]["shipments_tantalite"], "bl_min": f'{bl_in["tic_2007"]["total_bq_g"]["min"]:g}', "bl_max": f'{bl_in["tic_2007"]["total_bq_g"]["max"]:g}',
        "bl_mean": f'{bl_in["tic_2007"]["total_bq_g"]["mean"]:g}', "bl_share_above": pct(bl_in["tic_2007"]["share_above_10"]),
        "bl_g_min": pct(t5["ta2o5_pct"]["min"] / 100), "bl_g_max": pct(t5["ta2o5_pct"]["max"] / 100), "bl_g_median": pct(t5["ta2o5_pct"]["median"] / 100),
        "bl_n_20_35": t5["from_20_to_35pct"], "bl_n_below20": t5["below_20pct"], "bl_n_below10": t5["below_10pct"], "bl_n_9_10": t5["at_9_or_10pct"],
        "bl_n_hi": t5["at_20pct_or_more"], "bl_ratio_med": f'{t5["bq_g_per_pct_ta2o5"]["median"]:.2f}', "bl_act_med": f'{B["activity_central_at_median_bq_g"]:.1f}',
        "bl_central": pct(g["ta2o5_central"]), "bl_low": pct(g["ta2o5_low"]), "bl_high": pct(g["ta2o5_high"]),
        "bl_ex_med": pct(B["grade_at_exemption"]["median"]), "bl_ex_p90": pct(B["grade_at_exemption"]["p90"]), "bl_ex_max": pct(B["grade_at_exemption"]["max"]),
        "bl_range_lo": bl_in["tic_2021"]["range_bq_g"][0], "bl_range_hi": bl_in["tic_2021"]["range_bq_g"][1],
        "bl_uv_blended": f'{B["years"][y0]["blended_eur_kg"]:,.1f}', "bl_uv_25": f'{B["years"][y0]["eur_kg"]:,.0f}',
        "bl_implied_25": pct(B["years"][y0]["implied_grade"]), "bl_implied_br": pct(B["years"][y0]["origins"]["Brazil"]["implied_grade"]),
        "bl_implied_et": pct(B["years"][y0]["origins"]["Ethiopia"]["implied_grade"]),
        "bl_implied_min": pct(min(b["implied_grade"] for b in B["years"].values())), "bl_implied_max": pct(max(b["implied_grade"] for b in B["years"].values())),
        "bl_first_year": EU_YEARS[0], "bl_price_ratio": f'{B["price_ratio_last"]:.1f}', "bl_usgs_grade": pct(bl_in["usgs_trade_grade"]["value"]),
        "bl_screen_grade_25": pct(B["years"][y0]["screen_grade"]), "bl_alt": B["screen_alt_eur_kg"], "bl_alt_grade": pct(B["screen_alt_grade"]),
        "bl_add_25": t1(B["years"][y0]["added_at_alt_kg"], 0), "bl_add_25_share": pct(B["years"][y0]["added_at_alt_kg"] / og["candidate_kg"][y0], 1),
        "bl_add_24": t1(B["years"]["2024"]["added_at_alt_kg"], 0), "bl_quiet_from": quiet[0], "bl_quiet_to": quiet[-1],
        "bl_add_19": t1(B["years"][A["year"]]["added_at_alt_kg"], 0), "bl_au_year": A["year"], "bl_au_t": t1(A["kg"], 0), "bl_au_uv": f'{A["eur_kg"]:,.1f}',
        "bl_au_low_t": t1(A["months_low_kg"], 0), "bl_au_low_max": f'{A["months_low_max_eur_kg"]:,.1f}', "bl_au_high_t": t1(A["months_high_kg"], 0),
        "bl_au_high_min": f'{A["months_high_min_eur_kg"]:,.0f}',
        "bl_pub_lot_t": t1(B["low_lots_published_last"][0]["kg"]), "bl_pub_lot_uv": f'{B["low_lots_published_last"][0]["eur_kg"]:,.1f}',
        "bl_lots": len(lots), "bl_lots_t": t1(sum(x["kg"] for x in lots), 0), "bl_lots_min": pct(min(x["implied_grade"] for x in lots)),
        "bl_lots_max": pct(max(x["implied_grade"] for x in lots)), "bl_years_n": len(EU_YEARS),
        "bl_primary_lo": bl_in["primary_concentrate"]["low_pct"], "bl_primary_hi": bl_in["primary_concentrate"]["high_pct"],
        "bl_patent_year": bl_in["patent"]["filed"][-4:],
        "bl_early_from": early[0], "bl_early_to": early[-1], "bl_late_from": late[0],
        "bl_early_min": pct(min(B["years"][y]["screen_grade"] for y in early)), "bl_early_max": pct(max(B["years"][y]["screen_grade"] for y in early)),
        "bl_late_min": pct(min(B["years"][y]["screen_grade"] for y in late)), "bl_late_max": pct(max(B["years"][y]["screen_grade"] for y in late)),
        "q_bl_rule": escape(bl_in["exemption"]["quote"]), "q_bl_guide": escape(bl_in["tic_guide"]["quote"]), "q_bl_2021": escape(bl_in["tic_2021"]["quote"]),
        "q_bl_sand": escape(bl_in["tic_2021"]["quote_sand"]), "q_bl_patent": escape(bl_in["patent"]["quote"]), "q_bl_payable": escape(bl_in["tic_specs"]["quote_payable"]),
        "q_bl_grade": escape(bl_in["tic_specs"]["quote_grade"]),
    })
    # numbers for the prose
    bo25, bo22 = og["by_origin"][y0], og["by_origin"]["2022"]
    v.update({
        "eu_y": y0, "eu_og_25": t1(og["candidate_kg"][y0], 0), "eu_og_22": t1(og["candidate_kg"]["2022"], 0), "eu_og_21": t1(og["candidate_kg"]["2021"], 0),
        "eu_og_drcrw_22": pct(eu["ore_drc_rw_share"]["2022"]), "eu_og_drc_22": t1(bo22["DR Congo"][0], 0), "eu_og_rw_22": t1(bo22["Rwanda"][0], 0),
        "eu_og_br_25": t1(bo25["Brazil"][0], 0), "eu_og_et_25": t1(bo25["Ethiopia"][0], 0), "eu_og_br_share": pct(bo25["Brazil"][0] / og["candidate_kg"][y0]),
        "eu_og_br_uv": f'{bo25["Brazil"][1] / bo25["Brazil"][0]:,.0f}', "eu_og_drc_uv22": f'{bo22["DR Congo"][1] / bo22["DR Congo"][0]:,.0f}',
        "eu_ore_conf_25_t": t1(L["ore_conf"]["years"][y0]["kg"], 0), "eu_ore_conf_25_v": eur_m(L["ore_conf"]["years"][y0]["eur"]),
        "eu_ore_pub_25_t": t1(L["ore"]["years"][y0]["kg"], 0), "eu_ore_pub_25_v": eur_m(L["ore"]["years"][y0]["eur"]),
        "eu_ore_pub_uv": f'{L["ore"]["years"][y0]["eur"] / L["ore"]["years"][y0]["kg"]:,.1f}',
        "eu_ore_conf_br_v": pct(L["ore_conf"]["top_value"][0][1]),
        "eu_last_rw": "May 2023", "eu_last_drc": "October 2022", "eu_monthly_last": "October 2026",
        "eu_vis_max": f'{max(og["visible_candidate_kg"][y] for y in EU_YEARS) / 1000:,.0f}',
        "eu_hist_drc_18": t1(dict((o, k) for o, k, u in eu["ore_history"]["2018"])["DR Congo"], 0),
        "eu_hist_rw_18": t1(dict((o, k) for o, k, u in eu["ore_history"]["2018"])["Rwanda"], 0),
        "eu_unw_22": t1(ul["years"]["2022"]["kg"]), "eu_unw_25": t1(ul["years"][y0]["kg"]), "eu_unw_19": t1(ul["years"]["2019"]["kg"]),
        "eu_unw_jp": pct(ul["top_value"][0][1]), "eu_unw_cn": pct(dict(ul["top_value"])["China"]), "eu_unw_us": pct(dict(ul["top_value"])["United States"]),
        "eu_unw_cz": pct(eu["members"]["unwrought"]["Czechia"][0] / ul["years"][y0]["kg"]), "eu_unw_de": pct(eu["members"]["unwrought"]["Germany"][0] / ul["years"][y0]["kg"]),
        "eu_cz_jp_t": t1(eu["cz_unwrought"]["Japan"][0]), "eu_cz_cn_t": t1(eu["cz_unwrought"]["China"][0]),
        "eu_cz_all_t": t1(eu["members"]["unwrought"]["Czechia"][0] + eu["cz_unwrought_intra"]), "eu_cz_intra_kg": f'{eu["cz_unwrought_intra"]:,.0f}',
        "eu_unw_second": pct(sorted(v[0] for v in eu["members"]["unwrought"].values())[-2] / ul["years"][y0]["kg"]),
        "eu_og_conf_25": t1(og["candidate_kg"][y0] - og["visible_candidate_kg"][y0], 0), "eu_og_pub_25": t1(og["visible_candidate_kg"][y0], 0),
        "eu_cap_sv_v": pct(dict(L["capacitors"]["top_value"])["El Salvador"]), "eu_cap_sv_m": pct(dict(L["capacitors"]["top_mass"])["El Salvador"]),
        "eu_links_proc": eu["links"]["processing_stopped"], "eu_links_ngo": eu["links"]["ngo"],
        "eu_ee_22": t1(P["unwrought_ee"]["2022"]["kg"]), "eu_ee_23": t1(P["unwrought_ee"]["2023"]["kg"]), "eu_ee_24": t1(P["unwrought_ee"]["2024"]["kg"]),
        "eu_ee_25": t1(P["unwrought_ee"][y0]["kg"]), "eu_ee_21": t1(P["unwrought_ee"]["2021"]["kg"]),
        "eu_ee_x_22": t1(eu["ee_unwrought_exports"]["2022"][0]), "eu_ee_x_23": t1(eu["ee_unwrought_exports"]["2023"][0]),
        "eu_ee_de_25": t1(eu["intra_ee_de"][y0]), "eu_ee_de_22": t1(eu["intra_ee_de"]["2022"]),
        "eu_de_art_19": t1(P["articles_de"]["2019"]["kg"], 0), "eu_de_art_24": t1(P["articles_de"]["2024"]["kg"], 0),
        "eu_de_th_t": t1(eu["de_ore_exports"]["Thailand"][0]), "eu_de_th_uv": f'{eu["de_ore_exports"]["Thailand"][1] / eu["de_ore_exports"]["Thailand"][0]:,.0f}',
        "eu_conf_x_25_t": t1(eu["conf_exports"][y0][0], 0), "eu_conf_x_25_v": eur_m(eu["conf_exports"][y0][1], 0), "eu_conf_x_22_t": t1(eu["conf_exports"]["2022"][0], 0),
        "eu_conf_x_us": pct(eu["conf_exports_dest"][0][1]),
        "eu_slag_25": t1(L["slag"]["years"][y0]["kg"], 0), "eu_slag_th": pct(L["slag"]["top_mass"][0][1]),
        "eu_slag_uv": f'{L["slag"]["years"][y0]["eur"] / L["slag"]["years"][y0]["kg"]:,.1f}',
        "eu_scrap_25": t1(L["scrap"]["years"][y0]["kg"], 0), "eu_scrap_us": pct(L["scrap"]["top_value"][0][1]),
        "eu_cap_25_t": t1(L["capacitors"]["years"][y0]["kg"], 0), "eu_cap_25_v": eur_m(L["capacitors"]["years"][y0]["eur"], 0),
        "eu_cap_19_t": t1(L["capacitors"]["years"]["2019"]["kg"], 0),
        "eu_cap_de": pct(eu["members"]["capacitors"]["Germany"][0] / L["capacitors"]["years"][y0]["kg"]),
        "eu_mat_lo": f'{eu["content_as_material"]["low"]:,.0f}', "eu_mat_hi": f'{eu["content_as_material"]["high"]:,.0f}', "eu_mat_c": f'{eu["content_as_material"]["central"]:,.0f}',
        "eu_metal_t": f'{content["unwrought"]["central"] + content["mill"]["central"] + content["articles"]["central"]:,.0f}',
        "eu_ore_ta_lo": f'{content["ore"]["low"]:,.0f}', "eu_ore_ta_hi": f'{content["ore"]["high"]:,.0f}',
        "eu_cap_ta_lo": f'{content["capacitors"]["low"]:,.0f}', "eu_cap_ta_c": f'{content["capacitors"]["central"]:,.0f}', "eu_cap_ta_hi": f'{content["capacitors"]["high"]:,.0f}',
        "eu_nb_lo": f'{inside["notebooks"]["t"]["low"]:,.0f}', "eu_nb_c": f'{inside["notebooks"]["t"]["central"]:,.0f}', "eu_nb_hi": f'{inside["notebooks"]["t"]["high"]:,.0f}',
        "eu_nb_units": f'{inside["notebooks"]["units"] / 1e6:,.1f}',
        "eu_inside_c": f'{content["capacitors"]["central"] + inside["notebooks"]["t"]["central"]:,.0f}',
        "eu_drcrw_min": pct(min(eu["ore_drc_rw_share"][y] for y in ("2019", "2020", "2021", "2022"))),
        "eu_drcrw_max": pct(max(eu["ore_drc_rw_share"][y] for y in ("2019", "2020", "2021", "2022"))),
        "eu_inside_lo": f'{content["capacitors"]["low"] + inside["notebooks"]["t"]["low"]:,.0f}', "eu_inside_hi": f'{content["capacitors"]["high"] + inside["notebooks"]["t"]["high"]:,.0f}',
        "eu_phones": f'{inside["no_factor"][0]["units"] / 1e6:,.0f}',
        "eu_links": eu["links"]["total"], "eu_links_eu": eu["links"]["europe"], "eu_links_named": eu["links"]["named"], "eu_links_susp": eu["links"]["suspended"],
        "eu_links_silent": eu["links"]["silent"], "eu_links_china": eu["links"]["china"],
        "eu_drc_24": pct(drc24), "eu_rw_24": pct(rw24),
        "eu_fac_cn": fac["China"], "eu_fac_total": fac_total,
        "es_20": sp["2020"], "es_21": sp["2021"], "es_22": sp["2022"], "es_23": sp["2023"], "es_24": sp["2024"], "es_cap": E["usgs_spain"]["capacity_t"],
        "q_usgs_spain": escape(E["usgs_spain"]["quote"]), "q_penouta": escape(E["penouta_company"]["quote"]), "q_nb": escape(nb["quote"]), "q_nb_caveat": escape(nb["caveat"]),
        "q_phone": escape(E["smartphone_quote"]["quote"]), "q_msa_unc": escape(ms["quote_uncertainty"]), "q_apparent": escape(sc["quote_apparent"]),
        "uv_threshold": g["uv_threshold_eur_kg"], "threshold_basis": escape(g["threshold_basis"]),
        "eurostat_update": "16 December 2026", "prodcom_update": "15 December 2026",
        "tantalates_uv": f'{P["tantalates_de"][y0]["eur"] / P["tantalates_de"][y0]["kg"]:,.1f}', "tantalates_t": t1(P["tantalates_de"][y0]["kg"], 0),
    })
    v.update({"s_" + k: link(src, k, lab) for k, lab in LABELS_EU.items()})
    return v


LABELS_EU = {"scrreen_2023": "SCRREEN2, tantalum factsheet, 2023", "rmis": "JRC, RMIS tantalum profile", "jrc_msa_2021": "JRC, Material System Analysis 2021",
             "comext": "Eurostat Comext", "prodcom": "Eurostat PRODCOM", "taric": "EU TARIC", "jp_tariff": "Japan's Tariff Schedule", "myb_spain": "USGS Minerals Yearbook 2024, Spain",
             "taniobis_dd_2025": "TANIOBIS due-diligence report for 2025", "neo_aif_2025": "Neo Performance Materials, annual information form 2025",
             "kavx_lanskroun": "KYOCERA AVX, Lanškroun", "etm_penouta": "Energy Transition Minerals, Penouta", "un_2024_969": "UN Group of Experts, S/2024/969",
             "un_2025_446": "UN Group of Experts, S/2025/446", "eu_2025_509": "Council Implementing Regulation (EU) 2025/509", "treasury_2025": "US Treasury, 12 August 2025",
             "chen_2019": "Chen et al. 2019", "chen_2022": "Chen et al. 2022", "oeko_2012": "Oeko-Institut 2012",
             "gw_2026": "Global Witness, 10 June 2026",
             "iaea_ssr6_2018": "IAEA transport regulations, 2018 edition", "iaea_ssr6_2025": "IAEA transport regulations, 2025 edition",
             "tic_norm_guide_2016": "T.I.C., Transporting NORM, 2016", "tic_norm_page": "T.I.C., Transporting NORM", "tic_senes_2007": "SENES for the T.I.C., 2007",
             "tic_bulletin_185": "T.I.C. Bulletin No. 185, April 2021", "tic_specs": "T.I.C., Typical market specifications",
             "us_patent_6641641": "US Patent 6,641,641", "pilbara_2017": "Pilbara Minerals, 20 December 2017", "ecb_exr": "European Central Bank"}


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    results["europe"] = evaluate_europe(inputs)
    page = render(inputs, results)
    m, t = results["mine"], results["trade"]
    data = {
        "title": "Tantalum chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Capacitors", "stage": "Mine (3TG)", "mechanism": "governance",
            "physics": ("Tantalum is mined as coltan and recovered from tin concentrate, much of it at artisanal mines in the DR Congo and Rwanda, "
                        "and coltan is a conflict mineral under the US disclosure rule and covered by the EU due-diligence regulation. Their ore is shipped mainly to China, "
                        "and metal, powder and capacitors are made in several countries"),
            "holder": "DR Congo · Rwanda (output) · China (largest buyer of the ore)",
            "share": (f'{pct(m["both_2024"])} of tantalum output from the DR Congo and Rwanda together (2024, USGS; {pct(m["drc_2024"])} and {pct(m["rw_2024"])}); '
                      f'{pct(t["ore"]["value"]["importers"]["China"])} of world imports under HS 2615.90 by value to China (2024, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note", "census")},
        "three_layers": {
            "definitions": {
                "layer1": "share of world production of the stage held by the leading country, with stage, year, unit and denominator; where no production by country is published, the trade measure is named as such",
                "layer2": "share of EU-27 imports from outside the EU, by declared origin, under the customs line that holds the good; for ore, the tonnage at concentrate unit values under heading 2615, published and confidential",
                "layer3": "documented sourcing links of buyers with plants in the EU: links recorded, and links that name a seller, origin or owner; each link carries a class of evidence (data/sourcing_links.json)",
            },
            "rows": results["europe"]["three_layers_rows"],
            "links_file": "data/sourcing_links.json",
            "links": results["europe"]["links"],
        },
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote tantalum_chain.json and tantalum-chain.html: DR Congo %s and Rwanda %s of output (2024, USGS), Rwanda %s of 2615.90 by value, "
          "China %s of 2615.90 imports by value (%s)" % (pct(m["drc_2024"]), pct(m["rw_2024"]), pct(t["ore"]["value"]["leader_share"]),
                                                          pct(t["ore"]["value"]["importers"]["China"]), results["trade_year"]))


if __name__ == "__main__":
    build()
