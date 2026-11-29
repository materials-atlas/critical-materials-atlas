"""Build the static tantalum study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, World Mining Data, European Commission, US Census and legal texts, transcribed and
checked against the saved sources on 29 November 2026), article.html.in (the page text), out/tantalum_exposure.json
(trade by weight and by value and each market's suppliers, written by extract_exposure.py) and out/tantalum_trade.json
(trade by value, written earlier by extract_baci.py, unchanged). No network access. Run from the repository root:
    python tantalum-chain/record_tantalum.py
"""
from __future__ import annotations

from collections import Counter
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
    values.update({"q_" + k: escape(v["text"], quote=False) for k, v in quotes.items()})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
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
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote tantalum_chain.json and tantalum-chain.html: DR Congo %s and Rwanda %s of output (2024, USGS), Rwanda %s of 2615.90 by value, "
          "China %s of 2615.90 imports by value (%s)" % (pct(m["drc_2024"]), pct(m["rw_2024"]), pct(t["ore"]["value"]["leader_share"]),
                                                          pct(t["ore"]["value"]["importers"]["China"]), results["trade_year"]))


if __name__ == "__main__":
    build()
