"""Build the static helium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, BLM, IEA, US Census, Eurostat and NIST figures and quotations, transcribed and checked on
29 Nov 2026), article.html.in, out/helium_exposure.json (trade in the HS 2804.29 basket by value and weight and each market's
suppliers, written by extract_exposure.py) and out/helium_trade.json (trade by value, written earlier by extract_baci.py and
not rewritten). No network access. Run from the repository root:
    python helium-chain/record_helium.py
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
EXPOSURE = HERE / "out" / "helium_exposure.json"
TRADE = HERE / "out" / "helium_trade.json"
OUT = HERE / "out" / "helium_chain.json"
ARTICLE = HERE / "helium-chain.html"

TITLE = "The United States and Qatar produced 79% of helium in 2024; plants ran at under half their capacity in 2023"
DECK = ("USGS puts 2024 output at 183 million cubic metres: 80 million in the United States, a sales figure that includes helium "
        "drawn from storage and helium extracted in Canada and purified in the United States, and 64 million in Qatar. Helium is traded inside a customs basket "
        "of rare gases; the national lines that isolate it show the United States buying 55% of its helium imports from Canada "
        "by volume in 2024 and the EU 37% from Algeria by value.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
COUNTRIES = ("United States", "Qatar", "Russia", "Algeria", "Canada", "China", "Poland", "South Africa", "Australia")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tolerance=0.03):
    """Shares of a published world total. USGS rounds the total to two or three significant figures (190 may stand for
    anything from 185 to 194), so the rows are allowed to differ from it by the tolerance."""
    if abs(sum(rows.values()) / world - 1) > tolerance:
        raise SystemExit(f"helium: the {name} country rows do not add to the published world total")
    ranked = sorted(rows, key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: v / world for k, v in rows.items()}}


def evaluate(inputs):
    wp, m25, yb, us, fr = inputs["world_production"], inputs["mcs2025_tables"], inputs["yearbook"], inputs["salient_us"], inputs["federal_reserve"]
    cen, cx, iea = inputs["census"], inputs["comext"], inputs["iea"]
    p24 = table_shares(wp["rows_2024"], wp["world_2024"], "2024")
    p25 = table_shares(wp["rows_2025"], wp["world_2025"], "2025")
    rows25ed = dict(m25["rows_2024"], **{"United States (extracted from natural gas)": m25["us_extracted_2024"],
                                          "United States (from the Cliffside Field)": m25["us_cliffside_2024"]})
    p24_first = table_shares(rows25ed, m25["world_2024"], "2025-edition 2024")
    s24, s25 = p24["share"], p25["share"]

    years = [str(y) for y in yb["years"]]
    history = {}
    for i, y in enumerate(years):
        rows = {c: v[i] for c, v in yb["production"].items()}
        history[y] = table_shares(rows, yb["world"][i], f"{y} yearbook", tolerance=0.02)["share"]
    history["2024"], history["2025e"] = s24, s25
    worlds = dict(zip(years, yb["world"]), **{"2024": wp["world_2024"], "2025e": wp["world_2025"]})

    i23 = years.index("2023")
    cap = yb["capacity_2023"]
    utilisation = {c: yb["production"][c][i23] / cap[c] for c in ("United States", "Qatar", "Algeria", "Russia", "Canada")}
    utilisation["world"] = yb["world"][i23] / cap["Total"]
    if abs(sum(v for k, v in cap.items() if k != "Total") / cap["Total"] - 1) > 0.02:
        raise SystemExit("helium: the 2023 capacity rows do not add to the published total")

    storage = {"conservation_end_2023": yb["blm_conservation_helium_dec31"][i23],
               "conservation_over_world_2023": yb["blm_conservation_helium_dec31"][i23] / yb["world"][i23],
               "net_withdrawal_2023": yb["us_withdrawn_from_storage"][i23] - yb["us_accepted_into_storage"][i23],
               "lots_total": fr["lot1_m3_million"] + fr["lot2_m3_million"],
               "cliffside_over_world_2024": m25["us_cliffside_2024"] / m25["world_2024"],
               "recovered_over_sales_2023": yb["us_recovered_from_gas"][i23] / yb["us_sales"][i23]}
    storage["net_withdrawal_over_world_2023"] = storage["net_withdrawal_2023"] / yb["world"][i23]

    conv = inputs["conversion"]
    tonnes_per_million_m3 = conv["tonnes_per_1000_ft3"] / conv["m3_per_1000_ft3"] * 1e6
    f = inputs["physics"]["usgs_substitute_limit_f"]
    kelvin = (f + 459.67) * 5 / 9

    # national lines that isolate helium
    ci, ce = cen["imports_helium"], cen["exports_helium"]
    us_lines = {}
    for y in ("2024", "2025"):
        rec = ci[y]
        us_lines[y] = {c: {"volume": rec[c][0] / rec["total_km3"], "value": rec[c][1] / rec["total_usd"]}
                       for c in rec if c not in ("total_km3", "total_usd")}
    us_basket = {y: ci[y]["total_usd"] / cen["imports_hs6_usd"][y] for y in ("2022", "2024", "2025")}
    us_basket_exports = {"2022": cen["exports_helium_usd_2022"] / cen["exports_hs6_usd"]["2022"],
                         "2024": ce["2024"]["total_usd"] / cen["exports_hs6_usd"]["2024"]}
    eu = {}
    for y, rec in cx["extra_eu_helium"].items():
        eu[y] = {c: rec[c] / rec["total_eur"] for c in rec if c not in ("total_eur", "total_100kg")}
    eu_basket = {y: cx["extra_eu_helium"][y]["total_eur"] / v for y, v in cx["extra_eu_rare_gases_eur"].items()}
    w24 = cx["weight_100kg_2024"]
    eu_weight_2024 = {c: w24[c] / cx["extra_eu_helium"]["2024"]["total_100kg"] for c in w24}
    eu_eur_per_kg_2024 = {c: cx["extra_eu_helium"]["2024"][c] / (w24[c] * 100) for c in w24}

    exposure = load(EXPOSURE)
    ty, by = [str(y) for y in exposure["years"]][-1], [str(y) for y in exposure["years"]][0]
    now, then = exposure["by_year"][ty], exposure["by_year"][by]
    leader = now["world"]["by_value"]["top"][0]["name"]
    markets = {}
    for m in MARKETS:
        rec = now["markets"][m]
        markets[m] = {"value_kusd": rec["by_value"]["tonnes"], "tonnes": rec["tonnes"],
                      "from_leader_value": None if m == leader else rec["by_value"]["named"].get(leader, 0.0),
                      "from_leader_weight": None if m == leader else rec["named"].get(leader, 0.0),
                      "largest_value": rec["by_value"]["top"][0]["name"], "largest_value_share": rec["by_value"]["top"][0]["share"],
                      "largest_weight": rec["top"][0]["name"], "largest_weight_share": rec["top"][0]["share"],
                      "named_value": rec["by_value"]["named"], "named_weight": rec["named"],
                      "base_named_value": then["markets"][m]["by_value"]["named"]}
    series = exposure["series"]
    world = now["world"]
    trade = {"year": int(ty), "base_year": int(by), "leader_by_value": leader, "world_kusd": world["by_value"]["tonnes"],
             "world_tonnes": world["tonnes"], "exporters_value": world["by_value"]["named"], "exporters_weight": world["named"],
             "leader_by_weight": world["top"][0]["name"], "usd_per_kg": world["usd_per_kg"], "usd_per_kg_all": world["usd_per_kg_all"],
             "markets": markets,
             "russia_exports_t": {y: series[y]["exporters_t"]["Russia"] for y in series},
             "china_from_russia_t": {y: series[y]["china_imports_from_t"]["Russia"] for y in series},
             "china_from_russia_share_t": {y: series[y]["china_imports_from_t"]["Russia"] / series[y]["china_imports_t"] for y in series},
             "russia_dest_china_t": now["destinations"]["Russia"]["named"]["China"],
             "us_exports_basket_t": series[ty]["exporters_t"]["United States"]}
    trade["us_helium_exports_converted_t"] = ce[ty]["total_km3"] / 1000 * tonnes_per_million_m3

    checks = [
        (p24["ranked"][:4] == ["United States", "Qatar", "Russia", "Algeria"], "the order of producers in 2024 has changed"),
        (round(100 * s24["United States"]) == 44 and round(100 * s24["Qatar"]) == 35 and round(100 * (s24["United States"] + s24["Qatar"])) == 79,
         "the 2024 shares no longer read United States 44%, Qatar 35%, together 79%"),
        (round(100 * s24["Russia"]) == 9 and round(100 * s24["Algeria"]) == 6, "Russia's or Algeria's 2024 share has changed"),
        (round(100 * s25["United States"]) == 43 and round(100 * s25["Qatar"]) == 33, "the 2025 estimates no longer read 43% and 33%"),
        (round(100 * p24_first["share"]["United States (extracted from natural gas)"]) == 38
         and round(100 * (p24_first["share"]["United States (extracted from natural gas)"] + p24_first["share"]["United States (from the Cliffside Field)"])) == 45,
         "the 2025-edition basis for the United States no longer reads 38% and 45%"),
        (round(100 * iea["qatar_share_of_production"]) == round(100 * s24["Qatar"]), "the IEA and USGS figures for Qatar no longer agree"),
        (round(100 * history["2019"]["United States"]) == 55 and round(100 * history["2019"]["Qatar"]) == 29
         and round(100 * history["2023"]["United States"]) == 47 and round(100 * history["2023"]["Qatar"]) == 38,
         "the 2019 and 2023 shares no longer read 55%, 29%, 47% and 38%"),
        (history["2019"]["Algeria"] > history["2023"]["Algeria"] and history["2023"]["Russia"] < history["2024"]["Russia"],
         "Algeria's fall or Russia's rise no longer shows"),
        (round(100 * utilisation["world"]) == 48 and round(100 * utilisation["Algeria"]) == 18 and round(100 * utilisation["Russia"]) == 26
         and round(100 * utilisation["Qatar"]) == 92 and round(100 * utilisation["United States"]) == 42, "the 2023 capacity use has changed"),
        (round(100 * storage["conservation_over_world_2023"]) == 30 and round(100 * storage["net_withdrawal_over_world_2023"]) == 10
         and round(100 * storage["cliffside_over_world_2024"]) == 7, "the storage figures no longer read 30%, 10% and 7% of world output"),
        (abs(storage["lots_total"] - storage["conservation_end_2023"]) < 3, "the helium sold in 2024 no longer matches the federal holding"),
        (round(100 * storage["recovered_over_sales_2023"]) == 78, "US recovery over sales in 2023 is no longer 78%"),
        (round(kelvin) == 17, "the USGS temperature limit no longer converts to about 17 K"),
        (round(100 * us_lines["2024"]["Canada"]["volume"]) == 55 and round(100 * us_lines["2024"]["Canada"]["value"]) == 69
         and round(100 * us_lines["2025"]["Canada"]["volume"]) == 78, "the US helium line no longer reads Canada 55%, 69% and 78%"),
        (round(100 * us_lines["2024"]["Algeria"]["volume"]) == 15 and round(100 * us_lines["2024"]["China"]["volume"]) == 14
         and round(100 * us_lines["2024"]["Qatar"]["volume"]) == 10, "the other US suppliers of 2024 have changed"),
        (abs(ci["2023"]["total_km3"] / 1000 - yb["us_imports_2023"]["total"]) < 0.1, "Census and USGS no longer agree on 2023 US imports"),
        (round(100 * us_basket["2024"]) == 88 and round(100 * us_basket["2022"]) == 43, "helium's share of US rare-gas imports has changed"),
        (round(100 * eu_basket["2024"]) == 97 and round(100 * eu_basket["2022"]) == 91, "helium's share of EU rare-gas imports has changed"),
        (round(100 * eu["2024"]["Algeria"]) == 37 and round(100 * eu["2024"]["Qatar"]) == 31 and round(100 * eu["2024"]["United States"]) == 21
         and round(100 * eu["2024"]["Russia"]) == 4 and eu["2025"]["Russia"] == 0, "the EU helium line no longer reads as the page states"),
        (round(100 * eu["2025"]["Qatar"]) == 36 and round(100 * eu["2025"]["Algeria"]) == 29, "the EU's 2025 suppliers have changed"),
        (trade["usd_per_kg"]["China"] < 0.3 * m25["base_price_2024_usd_m3"] / tonnes_per_million_m3 * 1000,
         "China's average export value is no longer well below the USGS helium price"),
        (round(100 * eu_weight_2024["China"]) == 32 and 0.10 < eu_eur_per_kg_2024["China"] / eu_eur_per_kg_2024["Qatar"] < 0.14,
         "the EU weight records for China no longer read as the page states"),
        (leader == "Qatar" and round(100 * trade["exporters_value"]["Qatar"]) == 31 and round(100 * trade["exporters_value"]["Algeria"]) == 17
         and round(100 * trade["exporters_value"]["United States"]) == 16, "the world exporters of the basket by value have changed"),
        (trade["leader_by_weight"] == "Qatar" and round(100 * trade["exporters_weight"]["China"]) == 11 and trade["usd_per_kg"]["China"] < 0.25 * trade["usd_per_kg"]["Qatar"],
         "the weight reading for China's exports has changed"),
        (trade["us_exports_basket_t"] < 0.7 * trade["us_helium_exports_converted_t"], "BACI's US tonnage no longer falls short of the converted Census volume"),
        (round(100 * markets["China"]["from_leader_value"]) == 59 and round(100 * markets["India"]["from_leader_value"]) == 71
         and round(100 * markets["South Korea"]["from_leader_value"]) == 49 and round(100 * markets["Japan"]["from_leader_value"]) == 30
         and round(100 * markets["European Union"]["from_leader_value"]) == 19 and round(100 * markets["United States"]["from_leader_value"]) == 8,
         "the share each market bought from Qatar has changed"),
        (markets["United States"]["largest_value"] == "Canada" and markets["European Union"]["largest_value"] == "Algeria"
         and markets["Japan"]["largest_value"] == "United States" and all(markets[m]["largest_value"] == "Qatar" for m in ("South Korea", "India", "China")),
         "the largest supplier of a market has changed"),
        (trade["china_from_russia_t"]["2021"] < 50 and round(100 * trade["china_from_russia_share_t"]["2024"]) == 33
         and round(100 * markets["China"]["named_value"]["Russia"]) == 24 and round(100 * markets["India"]["named_value"]["Russia"]) == 22,
         "the Russian supply to China and India no longer reads as the page states"),
        (round(100 * us["end_use_2025"]["magnetic resonance imaging"]) == 15 and us["end_use_2025"]["magnetic resonance imaging"] < us["end_use_2025"]["lifting gas"],
         "the US end-use ranking has changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("helium page text no longer matches the data: " + message)
    return {"production": {"2024": p24, "2025e": p25, "2024_in_2025_edition": p24_first}, "history": history, "history_world": worlds,
            "capacity_use_2023": utilisation, "storage": storage, "tonnes_per_million_m3": tonnes_per_million_m3,
            "usgs_substitute_limit_kelvin": kelvin, "us_helium_line": us_lines, "us_helium_share_of_basket_imports": us_basket,
            "us_helium_share_of_basket_exports": us_basket_exports, "eu_helium_line": eu, "eu_helium_share_of_basket": eu_basket,
            "eu_weight_shares_2024": eu_weight_2024, "eu_eur_per_kg_2024": eu_eur_per_kg_2024, "basket_trade": trade}


# ------------------------------------------------------------------------------------------------ Europe (rebuild of 16 Dec 2026)
DATA = HERE / "data"
HELIUM_CN, RARE_CN = "28042910", "28042990"
NAMES = {"QA": "Qatar", "DZ": "Algeria", "US": "United States", "CN": "China", "RU": "Russia", "AE": "United Arab Emirates",
         "GB": "United Kingdom", "CH": "Switzerland", "BA": "Bosnia and Herzegovina", "TR": "Türkiye", "UA": "Ukraine", "IN": "India",
         "JP": "Japan", "KR": "South Korea", "TH": "Thailand", "PH": "Philippines", "TW": "Taiwan", "SA": "Saudi Arabia", "MX": "Mexico",
         "NL": "Netherlands", "FR": "France", "BE": "Belgium", "DE": "Germany", "IT": "Italy", "IE": "Ireland", "AT": "Austria",
         "ES": "Spain", "PL": "Poland", "DK": "Denmark", "CZ": "Czechia", "SE": "Sweden", "HU": "Hungary", "PT": "Portugal",
         "FI": "Finland", "SK": "Slovakia", "SI": "Slovenia", "RO": "Romania", "GR": "Greece", "BG": "Bulgaria", "HR": "Croatia",
         "LT": "Lithuania", "LV": "Latvia", "EE": "Estonia", "LU": "Luxembourg", "CY": "Cyprus", "MT": "Malta"}
LOW_VALUE_EUR_PER_KG = 15.0      # below this declared value the mass cannot be Grade-A helium at any price on record here
MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTH_FULL = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


NL = chr(10)


PARTNERS = {}


def name(code):
    if not PARTNERS:
        PARTNERS.update(load(DATA / "eu_trade.json")["partner_names"])
    return NAMES.get(code, PARTNERS.get(code, code))


def mm3(x):
    return x / 1e6


def evaluate_europe(inputs, base):
    """Europe's imports in three measures, content scenarios, member states, the 2026 record, the three layers, the reference
    sources, helium inside goods. Every number the page prints in these sections comes from here."""
    T = load(DATA / "eu_trade.json")
    P = load(DATA / "prodcom.json")
    M = load(DATA / "mri_units.json")
    E = load(DATA / "eu_reference.json")
    S = load(DATA / "sourcing_links.json")
    G = load(DATA / "goods_practice.json")
    he = T["annual"][HELIUM_CN]
    m3_per_kg = 1 / G["conversion"]["gas_kg_per_m3_15c"]
    m3_per_litre = G["conversion"]["liquid_kg_per_m3"] / 1000 * m3_per_kg

    # the old evidence file and the new extract must agree where they overlap
    cx = inputs["comext"]["extra_eu_helium"]
    for y, rec in cx.items():
        if abs(he[y]["imports"]["eur"] / rec["total_eur"] - 1) > 0.001:   # Eurostat revises; the extract of 16 Dec 2026 is used
            raise SystemExit(f"helium: the Comext extract and the transcribed EU total disagree for {y}")

    def origin_table(y):
        imp = he[y]["imports"]
        rows = {}
        for p, r in imp["by_partner"].items():
            rows[p] = {"eur": r["eur"], "kg": r["kg"], "sup": r["sup"],
                       "eur_per_kg": r["eur"] / r["kg"] if r["kg"] else None,
                       "eur_per_m3": r["eur"] / r["sup"] if r["sup"] else None,
                       "m3_per_kg": r["sup"] / r["kg"] if r["kg"] else None,
                       "share_eur": r["eur"] / imp["eur"], "share_kg": r["kg"] / imp["kg"], "share_m3": r["sup"] / imp["sup"]}
        return rows

    years = sorted(he)
    origins = {y: origin_table(y) for y in years}
    totals = {y: {"eur": he[y]["imports"]["eur"], "kg": he[y]["imports"]["kg"], "sup": he[y]["imports"]["sup"],
                  "x_eur": he[y]["exports"]["eur"], "x_kg": he[y]["exports"]["kg"], "x_sup": he[y]["exports"]["sup"]} for y in years}

    def scenarios(y):
        o = origins[y]
        low = [p for p, r in o.items() if r["eur_per_kg"] is not None and r["eur_per_kg"] < LOW_VALUE_EUR_PER_KG]
        declared = totals[y]["sup"]
        excl = declared - sum(o[p]["sup"] for p in low)
        mass_read = sum(r["kg"] * m3_per_kg for p, r in o.items() if p not in low)
        factsheet = totals[y]["kg"] * E["scrreen"]["m3_per_kg"]
        return {"low_value_origins": low, "declared": declared, "declared_less_low_value": excl, "mass_as_helium": mass_read,
                "factsheet_method": factsheet, "low_value_kg_share": sum(o[p]["kg"] for p in low) / totals[y]["kg"]}

    sc = {y: scenarios(y) for y in ("2020", "2024", "2025")}
    world24 = inputs["world_production"]["world_2024"]
    world25 = inputs["world_production"]["world_2025"]
    eu_out = E["rmis"]["eu_production_mm3"]["2021"]           # JRC series, 2019-2021
    pl = E["poland"]
    pl_out24 = pl["odolanow_purified_helium_2024_mm3"]          # PIG-PIB via the Polish ministry, 2024
    net24 = {k: mm3(sc["2024"][k] - totals["2024"]["x_sup"]) for k in ("declared_less_low_value", "declared", "mass_as_helium")}
    consumption24 = {k: v + pl_out24 for k, v in net24.items()}
    reliance24 = {k: net24[k] / consumption24[k] for k in net24}

    # supplier shares 2017-2020 by mass, to set beside SCRREEN's 2016-2020 tonnage shares
    span = [str(y) for y in range(2017, 2021)]
    kg_all = sum(totals[y]["kg"] for y in span)
    span_share = {p: sum(origins[y].get(p, {"kg": 0})["kg"] for y in span) / kg_all for p in ("QA", "DZ", "US", "CN", "GB")}

    # member states (declarant of the import)
    members = {}
    for y in ("2019", "2024", "2025"):
        tot = sum(v["imports"]["eur"] for v in T["members"][y].values())
        if abs(tot - totals[y]["eur"]) > 0.001 * totals[y]["eur"]:
            raise SystemExit(f"helium: member-state imports do not add to the EU total for {y}")
        rows = []
        for m, v in T["members"][y].items():
            imp = v["imports"]
            top = max(imp["by_partner"].items(), key=lambda kv: kv[1]["eur"]) if imp["by_partner"] else (None, {"eur": 0})
            rows.append({"member": m, "eur": imp["eur"], "sup": imp["sup"], "kg": imp["kg"], "share_eur": imp["eur"] / tot,
                         "share_m3": imp["sup"] / totals[y]["sup"], "top": top[0], "top_share": top[1]["eur"] / imp["eur"] if imp["eur"] else 0,
                         "x_eur": v["exports"]["eur"]})
        members[y] = sorted(rows, key=lambda r: -r["eur"])

    def entry_share(y, origin, member):
        rec = T["members"][y].get(member, {"imports": {"by_partner": {}}})["imports"]["by_partner"].get(origin, {"eur": 0})
        return rec["eur"] / origins[y][origin]["eur"]
    entry = {"qa_nl": entry_share("2025", "QA", "NL"), "dz_fr": entry_share("2025", "DZ", "FR"), "us_be": entry_share("2025", "US", "BE"),
             "us_de": entry_share("2025", "US", "DE"), "us_ie": entry_share("2025", "US", "IE"), "us_it": entry_share("2025", "US", "IT"),
             "ru_de_at_2024": entry_share("2024", "RU", "DE") + entry_share("2024", "RU", "AT")}
    heavy = [r for p, r in origins["2024"].items() if p not in sc["2024"]["low_value_origins"] and r["kg"] > 10000 and r["sup"]]
    below_pure = all(r["m3_per_kg"] < m3_per_kg for r in heavy)

    # monthly record
    mo = T["monthly"][HELIUM_CN]
    months = mo["months"]

    def avg(series, first, last):
        i, j = months.index(first), months.index(last)
        vals = series[i:j + 1]
        return sum(vals) / len(vals)
    qa, tot = mo["by_origin"]["QA"], mo["total"]
    for k in ("eur", "sup"):
        s25 = sum(qa[k][months.index("2025-01"):months.index("2025-12") + 1])
        if abs(s25 - origins["2025"]["QA"][k if k == "eur" else "sup"]) > 0.01 * s25:
            raise SystemExit("helium: the monthly imports from Qatar do not add to the 2025 annual figure")
    last = months[-1]
    episode = {
        "last_month": last,
        "qa_eur_2025": avg(qa["eur"], "2025-01", "2025-12"), "qa_eur_jan_mar26": avg(qa["eur"], "2026-01", "2026-03"),
        "qa_eur_late": avg(qa["eur"], "2026-06", last), "qa_m3_2025": avg(qa["sup"], "2025-01", "2025-12"), "qa_m3_late": avg(qa["sup"], "2026-06", last),
        "tot_eur_2025": avg(tot["eur"], "2025-01", "2025-12"), "tot_eur_late": avg(tot["eur"], "2026-06", last),
        "tot_m3_2025": avg(tot["sup"], "2025-01", "2025-12"), "tot_m3_late": avg(tot["sup"], "2026-06", last),
        "dz_eur_2025": avg(mo["by_origin"]["DZ"]["eur"], "2025-01", "2025-12"), "dz_eur_late": avg(mo["by_origin"]["DZ"]["eur"], "2026-06", last),
        "us_eur_2025": avg(mo["by_origin"]["US"]["eur"], "2025-01", "2025-12"), "us_eur_late": avg(mo["by_origin"]["US"]["eur"], "2026-06", last),
        "cn_eur_2025": avg(mo["by_origin"]["CN"]["eur"], "2025-01", "2025-12"), "cn_eur_late": avg(mo["by_origin"]["CN"]["eur"], "2026-08", last),
        "ru_last_nonzero": max(m for m, v in zip(months, mo["by_origin"]["RU"]["eur"]) if v > 0),
    }
    nl = T["monthly_members"]["NL"]
    nl25 = [nl[m]["total"]["eur"] for m in nl if m.startswith("2025") and "total" in nl[m]]
    nl_late = [nl.get(m, {}).get("total", {"eur": 0})["eur"] for m in months[months.index("2026-06"):]]
    episode["nl_eur_2025"] = sum(nl25) / 12
    episode["nl_eur_late"] = sum(nl_late) / len(nl_late)
    episode["nl_qa_share_2025"] = sum(nl[m].get("QA", {"eur": 0})["eur"] for m in nl if m.startswith("2025")) / sum(nl25)
    episode["chart_months"] = months[months.index("2025-01"):]
    episode["chart"] = [(m, tot["eur"][months.index(m)], qa["eur"][months.index(m)]) for m in episode["chart_months"]]

    # PRODCOM 20.11.11.40 Helium
    prod = {(r["year"], r["country"]): r for r in P["rows"]}
    prodcom = {"eu_2025_m3": prod[("2025", "EU27_2020")]["m3"], "eu_2025_flag": prod[("2025", "EU27_2020")]["m3_flag"],
               "eu_2025_eur": prod[("2025", "EU27_2020")]["eur"], "eu_2024_m3": prod[("2024", "EU27_2020")]["m3"],
               "eu_2019_m3": prod[("2019", "EU27_2020")]["m3"], "es_2025_m3": prod[("2025", "ES")]["m3"],
               "confidential_2025": sorted(c for (y, c), r in prod.items() if y == "2025" and r["m3_flag"] == ":C")}

    # MRI scanners: helium carried inside imported magnets (Modelled)
    units = M["by_year"]
    eu_codes = ["BE", "BG", "CZ", "DK", "DE", "EE", "IE", "EL", "ES", "FR", "HR", "IT", "CY", "LV", "LT", "LU", "HU", "MT", "NL", "AT", "PL",
                "PT", "RO", "SI", "SK", "FI", "SE"]
    both = [g for g in eu_codes if g in units["2023"] and g in units["2024"]]
    stock23, stock24 = sum(units["2023"][g] for g in both), sum(units["2024"][g] for g in both)
    mri = G["mri"]
    life_short, life_long = mri["replacement_life_years"]

    def helium_in(installs, litres, filled):
        return installs * litres * filled * m3_per_litre / 1e6
    inst_high = (stock24 - stock23) + stock24 / life_short
    inst_low = (stock24 - stock23) + stock24 / life_long
    upper = helium_in(inst_high, mri["litres_conventional_high"], 1.0)
    ranges = {"installations": (helium_in(inst_low, mri["litres_conventional_high"], 1.0), upper),
              "litres": (helium_in(inst_high, mri["litres_sealed_philips"], 1.0), upper),
              "shipped_filled": (0.0, upper)}
    mri_goods = T["goods"]["90181300"]["2024"]
    goods = {"mri_upper_mm3": upper, "mri_upper_share": upper / mm3(totals["2024"]["sup"]), "mri_ranges": ranges,
             "inst_high": inst_high, "inst_low": inst_low, "stock23": stock23, "stock24": stock24, "members_counted": len(both),
             "stock_m3_msa": stock24 * mri["m3_per_machine_msa"] / 1e6,
             "mri_imports_eur": mri_goods["eur"], "mri_imports_kg": mri_goods["kg"],
             "mri_origins": {p: r["eur"] / mri_goods["eur"] for p, r in mri_goods["by_partner"].items()},
             "hdd_eur": T["goods"]["84717050"]["2024"]["eur"], "hdd_units": T["goods"]["84717050"]["2024"]["sup"],
             "app_eur": T["goods"]["85437090"]["2024"]["eur"], "m3_per_litre": m3_per_litre, "m3_per_kg": m3_per_kg}

    # three layers and sourcing links
    links = S["links"]
    eu_links = [l for l in links if l["europe"]]
    named = [l for l in eu_links if l["seller_country"] not in ("not stated", "redacted")]
    by_country = {}
    for l in named:
        for c in [x.strip() for x in l["seller_country"].replace(";", ",").split(",")]:
            by_country[c] = by_country.get(c, 0) + 1
    recent = [l for l in eu_links if any(t in l["period"] for t in ("2024", "2025", "2026"))]
    layers = {"links": len(links), "eu_links": len(eu_links), "named": len(named), "china": sum(l["china"] for l in links),
              "by_country": by_country, "silent": len(eu_links) - len(named), "recent_eu": len(recent),
              "sources": len(S["sources"])}
    s24p = base["production"]["2024"]["share"]
    usgs_ft3 = inputs["conversion"]["m3_per_1000_ft3"] / 1000
    contracts = {"airliquide_mm3": 300e6 * usgs_ft3 / 1e6, "messer_mm3": 100e6 * usgs_ft3 / 1e6, "uniper_mm3": 70e6 * usgs_ft3 / 1e6}
    layer_rows = [
        {"stage": "Helium at source (extraction, purification, liquefaction)", "line": "CN 2804 29 10",
         "layer1": {"country": "United States", "share": s24p["United States"], "second": "Qatar", "second_share": s24p["Qatar"], "year": 2024,
                    "basis": "million m3 of helium, world output; the US figure is sales", "class": "official statistic", "source": "USGS Mineral Commodity Summaries 2026"},
         "layer2": {"country": "Qatar", "share_value": origins["2025"]["QA"]["share_eur"], "share_m3": origins["2025"]["QA"]["share_m3"],
                    "share_mass": origins["2025"]["QA"]["share_kg"], "us_share_value": origins["2025"]["US"]["share_eur"], "year": 2025,
                    "basis": "EU-27 imports from outside the EU, declared origin; value, declared m3 and net mass", "class": "official statistic"},
         "layer3": {"links": sum(1 for l in eu_links if l["stage"] == "liquid helium at source"),
                    "what": "Air Liquide, Messer and (by press report) Uniper hold contracts with QatarEnergy announced in 2025-2026; none says what share goes to Europe. "
                            "The regulators' records of 2006 name contracts of Linde and BOC with Russian, Polish, Algerian, Qatari and US plants, several ordered divested."}},
        {"stage": "Distribution and storage in Europe", "line": "member state of import",
         "layer1": {"what": "three of the four established wholesalers held more than 80% of access to sources", "year": 2006, "class": "regulator's finding",
                    "source": "European Commission, M.4141"},
         "layer2": {"what": "entry states", "year": 2025},
         "layer3": {"links": sum(1 for l in eu_links if l["stage"] == "distribution and storage in Europe"),
                    "what": "independent retailers 'cannot distinguish' the source (2006); Air Liquide's German cavern holds 'more than one year of its helium sourcing', origin not stated"}},
        {"stage": "End use", "line": "none (helium is used up, not traded on)",
         "layer1": {"what": "EU uses 2016: MRI 22%, controlled atmospheres 18%, lifting gas 14% (JRC)", "class": "official study"},
         "layer2": {"what": "MRI apparatus imported: helium inside not recorded"},
         "layer3": {"links": sum(1 for l in links if l["stage"] == "end use"), "what": "CERN names no supplier or origin"}}]

    eu = {"origins": origins, "totals": totals, "scenarios": sc, "net_2024": net24, "consumption_2024": consumption24, "reliance_2024": reliance24,
          "eu_output_mm3": eu_out, "poland_output_2024_mm3": pl_out24, "poland": pl, "share_of_world_2024": {k: mm3(sc["2024"][k]) / world24 for k in ("declared_less_low_value", "declared", "mass_as_helium")},
          "share_of_world_2025_declared": mm3(sc["2025"]["declared"]) / world25,
          "span_share_2017_2020": span_share, "members": members, "episode": episode, "prodcom": prodcom, "goods": goods,
          "layers": layers, "three_layers": layer_rows, "contracts": contracts,
          "helium_share_of_rare_gases": {y: he[y]["imports"]["eur"] / (he[y]["imports"]["eur"] + T["annual"][RARE_CN][y]["imports"]["eur"]) for y in years},
          "m3_per_kg": m3_per_kg, "entry": entry, "below_pure": below_pure,
          "links_2006": sum(1 for l in named if l["source"] == "ec_m4141")}

    o24, o25, s24, s25 = origins["2024"], origins["2025"], sc["2024"], sc["2025"]
    ep = episode
    checks = [
        ({"CN", "CH"} <= set(s24["low_value_origins"]) and o24["CN"]["kg"] > 0.9 * sum(o24[p]["kg"] for p in s24["low_value_origins"] if p != "CH"), "the low-value origins of 2024 are no longer chiefly China and Switzerland"),
        (round(mm3(s24["declared"]), 1) == 27.6 and round(mm3(s24["declared_less_low_value"])) == 22 and round(mm3(s24["mass_as_helium"])) == 30,
         "the 2024 content readings no longer read 27.6, 22 and 30 million m3"),
        (round(mm3(s24["factsheet_method"])) == 46 and round(mm3(sc["2020"]["factsheet_method"])) == E["scrreen"]["eu_imports_2020_mm3"] + 0,
         "the factsheet's method no longer reproduces its 31 million m3 for 2020, or 46 for 2024"),
        (round(100 * o24["QA"]["share_m3"]) == 43 and round(100 * o24["CN"]["share_m3"]) == 20 and round(100 * o25["QA"]["share_m3"]) == 51,
         "Qatar's or China's share of declared volume has changed"),
        (o24["CN"]["eur_per_kg"] < 10 and o25["CN"]["eur_per_kg"] < 6 and o24["QA"]["eur_per_kg"] > 60, "the value per kg by origin has changed"),
        (round(totals["2025"]["kg"] / 1e6, 2) == E["rmis"]["trade_imports_kt"]["2025"] and abs(totals["2025"]["eur"] / 1e6 / E["rmis"]["trade_imports_meur"]["2025"] - 1) < 0.005,
         "RMIS and Comext no longer agree on 2025 imports"),
        (members["2024"][0]["member"] == "FR" and members["2025"][0]["member"] == "NL" and members["2025"][0]["top"] == "QA"
         and [r for r in members["2025"] if r["member"] == "FR"][0]["top"] == "DZ", "the entry member states have changed"),
        (ep["qa_eur_late"] < 0.2 * ep["qa_eur_2025"] and ep["qa_eur_jan_mar26"] > 0.8 * ep["qa_eur_2025"], "the 2026 record of imports from Qatar has changed"),
        (0.4 < ep["tot_eur_late"] / ep["tot_eur_2025"] < 0.55, "total EU imports in mid-2026 are no longer about half the 2025 monthly level"),
        (ep["us_eur_late"] < 1.1 * ep["us_eur_2025"] and ep["dz_eur_late"] < ep["dz_eur_2025"], "imports from the United States or Algeria rose in 2026: the page says they did not"),
        (ep["ru_last_nonzero"] <= "2024-11", "imports from Russia appear after November 2024"),
        (ep["nl_eur_late"] < 0.15 * ep["nl_eur_2025"] and ep["nl_qa_share_2025"] > 0.75, "the Dutch record no longer reads as the page states"),
        (prodcom["eu_2025_m3"] > 3.5 * pl["orlen_sales_mm3"]["2025"] * 1e6 and prodcom["eu_2019_m3"] > 10 * world24 * 1e6, "the PRODCOM helium line no longer reads as the page states"),
        (pl_out24 > 2 * eu_out and abs(pl["orlen_sales_mm3"]["2024"] / pl_out24 - 1) < 0.01, "the Polish 2024 output no longer differs from the JRC series, or no longer matches ORLEN's sales"),
        (0.04 < goods["mri_upper_share"] < 0.10, "the MRI upper bound is no longer under a tenth of declared imports"),
        (round(100 * reliance24["declared"]) == 90 and round(100 * reliance24["declared_less_low_value"]) == 87 and round(100 * reliance24["mass_as_helium"]) == 90,
         "net-import reliance in 2024 no longer reads 87% to 90% (90% on the declared volume)"),
        (layers["china"] == 0 and layers["eu_links"] >= 20, "the sourcing-link counts have changed"),
        (round(100 * eu["helium_share_of_rare_gases"]["2024"]) == 97 and round(100 * eu["helium_share_of_rare_gases"]["2022"]) == 91,
         "helium's share of EU rare-gas imports has changed"),
        (below_pure, "an origin declares more volume per kg than pure helium gas: the upper reading is no longer an upper reading"),
        (entry["ru_de_at_2024"] > 0.8 and entry["qa_nl"] > 0.55 and entry["dz_fr"] > 0.75
         and entry["us_be"] + entry["us_de"] + entry["us_ie"] + entry["us_it"] > 0.85, "the entry member states by origin have changed"),
        (0.10 < episode["qa_eur_late"] / episode["qa_eur_2025"] < 0.16, "imports from Qatar from June are no longer about an eighth of 2025"),
        (sum(1 for l in named if l["source"] == "ec_m4141") > len(named) / 2, "most named European links no longer come from the 2006 decision"),
        (abs(span_share["QA"] - E["scrreen"]["eu_suppliers_t"]["Qatar"]) < 0.03 and abs(span_share["DZ"] - E["scrreen"]["eu_suppliers_t"]["Algeria"]) < 0.03,
         "the 2017-2020 mass shares no longer agree with SCRREEN within 3 points"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("helium page text no longer matches the data: " + message)
    return eu


def chart_readings(eu):
    """Four readings of the same customs line, 2024, million m3 of helium."""
    s = eu["scenarios"]["2024"]
    items = [("Declared volume, low-value origins left out", s["declared_less_low_value"], TEAL),
             ("Declared volume (supplementary unit)", s["declared"], NAVY),
             ("Net mass read as helium, low-value origins left out", s["mass_as_helium"], AMBER),
             ("Whole net mass at the factsheet's factor", s["factsheet_method"], GREY)]
    left, plot, h, step = 8, 300, 16, 42
    body, y = [], 4
    for label, v, col in items:
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(label)}</text>')
        w = mm3(v) / 50 * plot
        body.append(bar(left, y + 16, w, h, col, f"{label}: {mm3(v):.1f} million cubic metres, 2024"))
        body.append(f'<text x="{left + w + 6:.1f}" y="{y + 28}" fill="{INK}" font-weight="600">{mm3(v):.1f}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 2}" role="img" aria-label="EU helium imports in 2024 under four readings, million cubic metres" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_monthly(eu):
    """EU imports of CN 2804 29 10 by month, value, with the part from Qatar."""
    left, plot, h, step = 64, 330, 12, 17
    body, y = [], 4
    top = max(t for _, t, _ in eu["episode"]["chart"])
    for m, t, q in eu["episode"]["chart"]:
        label = f'{MONTH_NAMES[int(m[5:]) - 1]} {m[:4]}'
        body.append(f'<text x="{left - 8}" y="{y + 10}" fill="{INK}" text-anchor="end">{label}</text>')
        wq, wt = q / top * plot, t / top * plot
        body.append(bar(left, y, max(wt, 1), h, GREY, f"{label}: EU imports of helium from outside the EU, €{t / 1e6:.1f} million"))
        body.append(bar(left, y, max(wq, 1), h, TEAL, f"{label}: from Qatar, €{q / 1e6:.1f} million"))
        body.append(f'<text x="{left + wt + 6:.1f}" y="{y + 10}" fill="{INK}">{t / 1e6:.1f} ({q / 1e6:.1f})</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Monthly EU helium imports, all origins and from Qatar, € million" style="{FONT};font-size:12px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render_europe(inputs, base, eu):
    """Template values for the Europe sections."""
    E = load(DATA / "eu_reference.json")
    C = load(DATA / "customs_lines.json")
    R = load(DATA / "europe_register.json")
    Rec = load(DATA / "records_2026.json")
    G = load(DATA / "goods_practice.json")
    S = load(DATA / "sourcing_links.json")
    o24, o25, t = eu["origins"]["2024"], eu["origins"]["2025"], eu["totals"]
    s24, s25 = eu["scenarios"]["2024"], eu["scenarios"]["2025"]
    ep, g, la = eu["episode"], eu["goods"], eu["layers"]

    def m(x, d=1):
        return f"{mm3(x):.{d}f}"

    def eur_m(x):
        return f"{x / 1e6:.1f}"

    origin_rows = []
    for p in ("QA", "DZ", "US", "CN", "RU", "AE", "GB", "CH"):
        a, b = o24.get(p), o25.get(p)

        def cells(r):
            if r is None:
                return ["0", "0", "0", "-", "-"]
            return [eur_m(r["eur"]), f'{r["kg"] / 1000:,.0f}', m(r["sup"], 2), f'{r["eur_per_kg"]:.0f}' if r["eur_per_kg"] else "-",
                    f'{r["m3_per_kg"]:.1f}' if r["m3_per_kg"] is not None else "-"]
        origin_rows.append(row(name(p), cells(a) + cells(b)))
    origin_rows.append(row("All origins", [eur_m(t["2024"]["eur"]), f'{t["2024"]["kg"] / 1000:,.0f}', m(t["2024"]["sup"], 2),
                                           f'{t["2024"]["eur"] / t["2024"]["kg"]:.0f}', f'{t["2024"]["sup"] / t["2024"]["kg"]:.1f}',
                                           eur_m(t["2025"]["eur"]), f'{t["2025"]["kg"] / 1000:,.0f}', m(t["2025"]["sup"], 2),
                                           f'{t["2025"]["eur"] / t["2025"]["kg"]:.0f}', f'{t["2025"]["sup"] / t["2025"]["kg"]:.1f}']))

    conv_rows = [
        row("1. Declared quantity", ["Comext, CN 2804 29 10, supplementary unit (m3) and net mass (kg)", "official statistic", f'{m(s24["declared"])} million m3; {t["2024"]["kg"] / 1000:,.0f} t'], numeric=False),
        row("2. Grade signal", [f"declared value per kg by origin; origins under €{LOW_VALUE_EUR_PER_KG:.0f} a kg treated as not Grade-A helium (2024: {', '.join(name(p) for p in s24['low_value_origins'])})",
                                "assumption, stated", f'{100 * s24["low_value_kg_share"]:.0f}% of the 2024 mass'], numeric=False),
        row("3. Gas per kg", [f"NIST: helium gas at 15 °C and 101.325 kPa, {eu['m3_per_kg']:.3f} m3 per kg", "reference data", "used to read mass as helium"], numeric=False),
        row("4. Gas per litre of liquid", [f"NIST: saturated liquid at 101.325 kPa, {G['conversion']['liquid_kg_per_m3']} kg/m3, so {g['m3_per_litre']:.3f} m3 of gas per litre", "reference data", "used for MRI fills"], numeric=False),
        row("5. The factsheet's factor", [f"SCRREEN: {E['scrreen']['m3_per_kg']} m3 per kg, conditions not stated", "official reference compilation", "reproduces its 2020 figure"], numeric=False)]

    member_rows = []
    for r in eu["members"]["2025"][:8]:
        r24 = [x for x in eu["members"]["2024"] if x["member"] == r["member"]]
        member_rows.append(row(name(r["member"]), [eur_m(r["eur"]), pct(r["share_eur"]), m(r["sup"], 2), f'{name(r["top"])} {pct(r["top_share"])}',
                                                   eur_m(r24[0]["eur"]) if r24 else "0"]))

    ref_rows = [
        row("World output", ["160 million m3 a year, 2016-2021 average; 171 (2022)", "164.2 (2021), 171 (2022)", f'{inputs["yearbook"]["world"][-1]} (2023), {inputs["world_production"]["world_2024"]} (2024), USGS', "agree for the same year"], numeric=False),
        row("EU output", ["2 million m3 (2020)", "1.1 million m3 (2019-2021); 3.0 (2016)", f'{eu["poland_output_2024_mm3"]} million m3 of purified helium at Odolanów (2024, Polish Geological Institute via the Polish ministry); not published by USGS; PRODCOM sold production {mm3(eu["prodcom"]["eu_2025_m3"]):.1f} million m3 (2025, estimate)',
                          "the sources read do not show which measure the JRC series follows; PRODCOM counts sold production, not extraction"], numeric=False),
        row("EU imports", [f'{E["scrreen"]["eu_imports_2020_mm3"]} million m3 (2020)', f'{E["rmis"]["trade_imports_kt"]["2025"]} thousand t (2025)', f'{m(eu["scenarios"]["2020"]["declared"])} million m3 declared (2020); {t["2025"]["kg"] / 1000:,.0f} t (2025)',
                           "the factsheet converts the whole net mass at 5.988 m3/kg; the declared volume is lower; the RMIS tonnage is the Comext mass"], numeric=False),
        row("Import reliance", ["100% (table), 69% (2019-2020), over 90% (text)", "94% (2016-2020, 2023 assessment)", f'{pct(eu["reliance_2024"]["declared"])} (2024, net imports on the declared volume over apparent use, Polish output of 2024)', "the 2020 study gave 89%; all agree that it is over 85% except the factsheet's 69%"], numeric=False),
        row("Suppliers", ["Qatar 35%, Algeria 27%, United States 24% (tonnes, 2016-2020)", "Qatar 34%, Algeria 29%, United States 21% (2016-2020)",
                          f'Qatar {pct(eu["span_share_2017_2020"]["QA"])}, Algeria {pct(eu["span_share_2017_2020"]["DZ"])}, United States {pct(eu["span_share_2017_2020"]["US"])} (net mass, 2017-2020)', "agree within 3 points"], numeric=False),
        row("End-of-life recycling input rate", ["1%", "1% (2016) and 2% (2023 assessment, expert judgement)", "not estimated", "helium is dissipated in use (95-100% assumed by the JRC)"], numeric=False),
        row("End uses in the EU", ["controlled atmospheres 23%, cryogenics 22%, balloons 14% (2012-2016)", "MRI 22%, controlled atmospheres 18%, lifting gas 14% (2016)", "USGS shares are US only", "two EU splits disagree on MRI and cryogenics"], numeric=False),
        row("Status", ["", "critical in 2023", "critical in the 2024 Act (Annex II), not strategic", "off the list in 2020 (economic importance 2.6)"], numeric=False)]

    code_rows = [row(r["schedule"], [r["code"], r["text"], r["unit"], r["holds"]], numeric=False) for r in C["rows"]]
    reg_rows = [row(r["name"], [r["place"], r["stage"], r["status"], r["output"], r["capacity"], r["class"]], numeric=False) for r in R["rows"]]
    prac_rows = [row(p["parameter"], [p["value"], p["class"]], numeric=False) for p in G["practice"]]
    rs = Rec["sources"]
    rec_rows = [row(e["date"], [f'“{e["quote"]}”', f'{rs[e["source"]]["publisher"]}', e["class"]], numeric=False) for e in Rec["events"]]
    earlier_rows = [row(e["date"], [f'“{e["quote"]}”', f'{rs[e["source"]]["publisher"]}', e["class"]], numeric=False) for e in Rec["earlier"]]

    tl = eu["three_layers"]
    l1, l2 = tl[0], tl[1]
    nl25 = [r for r in eu["members"]["2025"] if r["member"] == "NL"][0]
    fr25 = [r for r in eu["members"]["2025"] if r["member"] == "FR"][0]
    layer_rows = [
        row(l1["stage"], [f'United States {pct(l1["layer1"]["share"])}, Qatar {pct(l1["layer1"]["second_share"])} of world output (2024, million m3, USGS)',
                          f'Qatar {pct(l1["layer2"]["share_value"])} of value, {pct(l1["layer2"]["share_m3"])} of declared volume, {pct(l1["layer2"]["share_mass"])} of net mass (2025, Comext)',
                          f'{l1["layer3"]["links"]} links in Europe. {l1["layer3"]["what"]}'], numeric=False),
        row(l2["stage"], ["Three of the four established wholesalers held more than 80% of access to sources (2006, regulator's finding)",
                          f'Netherlands {pct(nl25["share_eur"])} of value ({name(nl25["top"])} {pct(nl25["top_share"])} of it), France {pct(fr25["share_eur"])} ({name(fr25["top"])} {pct(fr25["top_share"])}) (2025, member state of import)',
                          f'{l2["layer3"]["links"]} links. Retailers in 2006 could not tell the source; Air Liquide\'s cavern in Germany states no origin'], numeric=False),
        row(tl[2]["stage"], ["EU uses in 2016: MRI 22%, controlled atmospheres 18%, lifting gas 14% (JRC)", "not recorded: helium inside imported MRI magnets is not declared",
                             f'{tl[2]["layer3"]["links"]} link: CERN names no supplier and no origin'], numeric=False)]

    link_rows = []
    for l in S["links"]:
        if not l["europe"]:
            continue
        link_rows.append(row(l["buyer"], [l["seller"], l["seller_country"], l["period"], l["share"], l["class"]], numeric=False))

    mr = g["mri_ranges"]
    goods_rows = [
        row("MRI apparatus (CN 9018 13 00)", [f'€{g["mri_imports_eur"] / 1e6:,.0f} million; {g["mri_imports_kg"] / 1000:,.0f} t', "up to 1,700 litres (conventional), 7 or 0.7 litres (sealed) per magnet; filled at the factory or on site not stated",
                                               f'up to {g["mri_upper_mm3"]:.1f} million m3 (Modelled upper bound)'], numeric=False),
        row("Hard disk drives (CN 8471 70 50)", [f'€{g["hdd_eur"] / 1e6:,.0f} million; {g["hdd_units"] / 1e6:.1f} million drives', "no sourced factor", "not estimated"], numeric=False),
        row("Electrical apparatus n.e.s. (CN 8543 70 90), which may hold superconducting magnets", [f'€{g["app_eur"] / 1e6:,.0f} million', "no sourced factor", "not estimated"], numeric=False)]
    range_rows = [
        row("Upper case: all new scanners conventional, shipped full at 1,700 litres, replaced every 10 years", ["", f'{g["mri_upper_mm3"]:.2f}']),
        row(f"Replacement every 20 years in place of 10 ({g['inst_low']:,.0f} in place of {g['inst_high']:,.0f} installations a year)", [f'{mr["installations"][0]:.2f}', f'{mr["installations"][1]:.2f}']),
        row("Sealed magnet of 7 litres in place of 1,700", [f'{mr["litres"][0]:.3f}', f'{mr["litres"][1]:.2f}']),
        row("Shipped empty and filled on site in place of shipped full", [f'{mr["shipped_filled"][0]:.0f}', f'{mr["shipped_filled"][1]:.2f}'])]

    values = {
        "chart_readings": chart_readings(eu), "chart_monthly": chart_monthly(eu),
        "origin_rows": "\n".join(origin_rows), "conv_rows": "\n".join(conv_rows), "member_rows": "\n".join(member_rows),
        "ref_rows": "\n".join(ref_rows), "code_rows": "\n".join(code_rows), "reg_rows": "\n".join(reg_rows), "prac_rows": "\n".join(prac_rows),
        "rec_rows": "\n".join(rec_rows), "earlier_rows": "\n".join(earlier_rows), "layer_rows": "\n".join(layer_rows), "link_rows": "\n".join(link_rows),
        "goods_rows": "\n".join(goods_rows), "range_rows": "\n".join(range_rows),
        "eu_imp24_m3": m(s24["declared"]), "eu_imp24_low": f'{mm3(s24["declared_less_low_value"]):.0f}', "eu_imp24_mass": f'{mm3(s24["mass_as_helium"]):.0f}',
        "eu_imp24_fs": f'{mm3(s24["factsheet_method"]):.0f}', "eu_imp20_fs": f'{mm3(eu["scenarios"]["2020"]["factsheet_method"]):.1f}', "eu_imp20_m3": m(eu["scenarios"]["2020"]["declared"]),
        "eu_imp25_m3": m(s25["declared"]), "eu_imp25_low": f'{mm3(s25["declared_less_low_value"]):.0f}', "eu_imp25_mass": f'{mm3(s25["mass_as_helium"]):.0f}',
        "eu_imp24_t": f'{t["2024"]["kg"] / 1000:,.0f}', "eu_imp25_t": f'{t["2025"]["kg"] / 1000:,.0f}', "eu_imp24_eur": f'{t["2024"]["eur"] / 1e6:.0f}', "eu_imp25_eur": f'{t["2025"]["eur"] / 1e6:.0f}',
        "eu_exp24_m3": m(t["2024"]["x_sup"]), "eu_exp24_eur": f'{t["2024"]["x_eur"] / 1e6:.0f}',
        "eu_world_low": pct(eu["share_of_world_2024"]["declared_less_low_value"]), "eu_world_decl": pct(eu["share_of_world_2024"]["declared"]),
        "eu_world_mass": pct(eu["share_of_world_2024"]["mass_as_helium"]),
        "eu_cons_low": f'{eu["consumption_2024"]["declared_less_low_value"]:.0f}', "eu_cons_decl": f'{eu["consumption_2024"]["declared"]:.0f}', "eu_cons_mass": f'{eu["consumption_2024"]["mass_as_helium"]:.0f}',
        "eu_rel_decl": pct(eu["reliance_2024"]["declared"]), "eu_out": eu["eu_output_mm3"],
        "eu_qa24_m3s": pct(o24["QA"]["share_m3"]), "eu_cn24_m3s": pct(o24["CN"]["share_m3"]), "eu_dz24_m3s": pct(o24["DZ"]["share_m3"]), "eu_us24_m3s": pct(o24["US"]["share_m3"]),
        "eu_qa25_m3s": pct(o25["QA"]["share_m3"]), "eu_qa25_v": pct(o25["QA"]["share_eur"]), "eu_qa25_kg": pct(o25["QA"]["share_kg"]),
        "eu_cn24_kgs": pct(o24["CN"]["share_kg"]), "eu_cn25_kgs": pct(o25["CN"]["share_kg"]),
        "eu_cn24_ekg": f'{o24["CN"]["eur_per_kg"]:.1f}', "eu_cn25_ekg": f'{o25["CN"]["eur_per_kg"]:.1f}', "eu_qa24_ekg": f'{o24["QA"]["eur_per_kg"]:.0f}',
        "eu_dz24_ekg": f'{o24["DZ"]["eur_per_kg"]:.0f}', "eu_us24_ekg": f'{o24["US"]["eur_per_kg"]:.0f}', "eu_ch25_ekg": f'{o25["CH"]["eur_per_kg"]:.1f}',
        "eu_qa24_r": f'{o24["QA"]["m3_per_kg"]:.1f}', "eu_dz24_r": f'{o24["DZ"]["m3_per_kg"]:.1f}', "eu_us24_r": f'{o24["US"]["m3_per_kg"]:.1f}', "eu_cn25_r": f'{o25["CN"]["m3_per_kg"]:.2f}',
        "m3kg": f'{eu["m3_per_kg"]:.2f}', "low_eur": f'{LOW_VALUE_EUR_PER_KG:.0f}', "low_share24": pct(s24["low_value_kg_share"]), "low_share25": pct(s25["low_value_kg_share"]),
        "eu_cn25_t": f'{o25["CN"]["kg"] / 1000:,.0f}', "eu_ch25_t": f'{o25["CH"]["kg"] / 1000:,.0f}', "rmis_kt25": E["rmis"]["trade_imports_kt"]["2025"],
        "rmis_kt24": E["rmis"]["trade_imports_kt"]["2024"], "cnch25_t": f'{(o25["CN"]["kg"] + o25["CH"]["kg"]) / 1000:,.0f}',
        "cnch_rise_t": f'{(o25["CN"]["kg"] + o25["CH"]["kg"] - o24["CN"]["kg"] - o24["CH"]["kg"]) / 1000:,.0f}',
        "tot_rise_t": f'{(t["2025"]["kg"] - t["2024"]["kg"]) / 1000:,.0f}',
        "eu_imp24_nist": f'{t["2024"]["kg"] * eu["m3_per_kg"] / 1e6:.1f}', "eu_cn25_em3": f'{o25["CN"]["eur_per_kg"] / eu["m3_per_kg"]:.2f}',
        "eu_lo24_ekg": f'{min(o24[p]["eur_per_kg"] for p in ("QA", "DZ", "US")):.0f}', "eu_hi24_ekg": f'{max(o24[p]["eur_per_kg"] for p in ("QA", "DZ", "US")):.0f}',
        "pl_out24": eu["poland_output_2024_mm3"], "pl_dep24": eu["poland"]["extraction_from_documented_deposits_2024_mm3"],
        "pl_sales24": eu["poland"]["orlen_sales_mm3"]["2024"], "pl_sales25": eu["poland"]["orlen_sales_mm3"]["2025"],
        "pl_sales_x": pct(eu["poland"]["orlen_sales_intra_eu_and_export_share"]), "pl_days": eu["poland"]["orlen_storage_days_of_output"],
        "eu_rel_low": pct(eu["reliance_2024"]["declared_less_low_value"]), "eu_rel_mass": pct(eu["reliance_2024"]["mass_as_helium"]),
        "fs_factor": E["scrreen"]["m3_per_kg"], "fs_imp20": E["scrreen"]["eu_imports_2020_mm3"],
        # members
        "mem_nl25": pct(nl25["share_eur"]), "mem_nl25_qa": pct(nl25["top_share"]), "mem_fr25": pct(fr25["share_eur"]), "mem_fr25_dz": pct(fr25["top_share"]),
        "mem_nl25_m3": pct(nl25["share_m3"]),
        # episode
        "ep_last": f'{MONTH_FULL[int(ep["last_month"][5:]) - 1]} {ep["last_month"][:4]}',
        "ep_qa25": f'{ep["qa_eur_2025"] / 1e6:.1f}', "ep_qa_q1": f'{ep["qa_eur_jan_mar26"] / 1e6:.1f}', "ep_qa_late": f'{ep["qa_eur_late"] / 1e6:.1f}',
        "ep_qa_ratio": pct(ep["qa_eur_late"] / ep["qa_eur_2025"]), "ep_qa_m3_ratio": pct(ep["qa_m3_late"] / ep["qa_m3_2025"]),
        "ep_tot25": f'{ep["tot_eur_2025"] / 1e6:.1f}', "ep_tot_late": f'{ep["tot_eur_late"] / 1e6:.1f}', "ep_tot_ratio": pct(ep["tot_eur_late"] / ep["tot_eur_2025"]),
        "ep_totm3_ratio": pct(ep["tot_m3_late"] / ep["tot_m3_2025"]),
        "ep_dz25": f'{ep["dz_eur_2025"] / 1e6:.1f}', "ep_dz_late": f'{ep["dz_eur_late"] / 1e6:.1f}', "ep_us25": f'{ep["us_eur_2025"] / 1e6:.1f}', "ep_us_late": f'{ep["us_eur_late"] / 1e6:.1f}',
        "ep_cn25": f'{ep["cn_eur_2025"] / 1e6:.1f}', "ep_cn_late": f'{ep["cn_eur_late"] / 1e6:.2f}',
        "ep_nl25": f'{ep["nl_eur_2025"] / 1e6:.1f}', "ep_nl_late": f'{ep["nl_eur_late"] / 1e6:.1f}', "ep_nl_qa": pct(ep["nl_qa_share_2025"]),
        "ep_ru_last": f'{MONTH_FULL[int(ep["ru_last_nonzero"][5:]) - 1]} {ep["ru_last_nonzero"][:4]}',
        # prodcom
        "pc_eu25": f'{mm3(eu["prodcom"]["eu_2025_m3"]):.1f}', "pc_eu25_eur": f'{eu["prodcom"]["eu_2025_eur"] / 1e6:.0f}', "pc_es25": f'{mm3(eu["prodcom"]["es_2025_m3"]):.2f}',
        "pc_eu19": f'{eu["prodcom"]["eu_2019_m3"] / 1e9:.0f}',
        # goods
        "mri_upper": f'{g["mri_upper_mm3"]:.1f}', "mri_upper_s": pct(g["mri_upper_share"]), "mri_stock24": f'{g["stock24"]:,.0f}', "mri_stock23": f'{g["stock23"]:,.0f}',
        "mri_members": g["members_counted"], "mri_stock_m3": f'{g["stock_m3_msa"]:.1f}', "mri_inst_high": f'{g["inst_high"]:,.0f}', "mri_inst_low": f'{g["inst_low"]:,.0f}',
        "mri_gb": pct(g["mri_origins"]["GB"]), "mri_us": pct(g["mri_origins"]["US"]), "mri_cn": pct(g["mri_origins"]["CN"]),
        "mri_eur": f'{g["mri_imports_eur"] / 1e6:,.0f}', "m3l": f'{g["m3_per_litre"]:.3f}',
        # layers
        "sl_n": la["links"], "sl_eu": la["eu_links"], "sl_named": la["named"], "sl_silent": la["silent"], "sl_sources": la["sources"], "sl_recent": la["recent_eu"],
        "sl_qa": la["by_country"].get("Qatar", 0), "sl_us": la["by_country"].get("United States", 0), "sl_ru": la["by_country"].get("Russia", 0),
        "sl_dz": la["by_country"].get("Algeria", 0), "sl_pl": la["by_country"].get("Poland", 0),
        "c_al": f'{eu["contracts"]["airliquide_mm3"]:.1f}', "c_messer": f'{eu["contracts"]["messer_mm3"]:.1f}', "c_uniper": f'{eu["contracts"]["uniper_mm3"]:.1f}',
        "c_al_s": pct(eu["contracts"]["airliquide_mm3"] / mm3(s25["declared"])),
        "hs_share24": pct(eu["helium_share_of_rare_gases"]["2024"]), "hs_share22": pct(eu["helium_share_of_rare_gases"]["2022"]),
        "eu_updated": "16 December 2026",
        "qa_nl_s": pct(eu["entry"]["qa_nl"]), "dz_fr_s": pct(eu["entry"]["dz_fr"]), "us_be_s": pct(eu["entry"]["us_be"]), "us_de_s": pct(eu["entry"]["us_de"]),
        "us_ie_s": pct(eu["entry"]["us_ie"]), "us_it_s": pct(eu["entry"]["us_it"]),
        "q_msa_plant": escape(E["msa"]["quotes"]["plant"], quote=False), "q_msa_storage": escape(E["msa"]["quotes"]["storage"], quote=False),
        "q_sanc_recital": escape(E["sanctions"]["quotes"]["recital"], quote=False), "q_sanc_wind": escape(E["sanctions"]["quotes"]["wind_down"], quote=False),
        "q_fs_net": escape(E["scrreen"]["quotes"]["net_exporter"], quote=False), "q_crma": escape(E["crma"]["quotes"]["annex"], quote=False),
    }
    srcs = {"pl_mkis": E["sources"]["pl_mkis"], "jrc_msa": E["sources"]["msa"], "rmis": E["sources"]["rmis"], "scrreen": E["sources"]["scrreen"], "crm2020": E["sources"]["crm2020"],
            "crma": E["sources"]["crma"], "ec_m4141": S["sources"]["ec_m4141"],
            "prodcom": {"title": "Eurostat PRODCOM, 20.11.11.40 Helium (DS-059358, DS-059367)", "url": "https://ec.europa.eu/eurostat/web/prodcom/database"},
            "eurostat_mri": {"title": "Eurostat, medical technology: MRI units (hlth_rs_medim)", "url": "https://ec.europa.eu/eurostat/databrowser/view/hlth_rs_medim/default/table"}}
    short = {"pl_mkis": "Polish Ministry of Climate and Environment, reply to Sejm interpellation 16282 (4 May 2026)", "jrc_msa": "JRC material system analysis, helium (2021)", "rmis": "JRC RMIS, helium profile", "scrreen": "SCRREEN factsheet, helium (2023)",
             "crm2020": "EU critical raw materials study (2020)", "crma": "Regulation (EU) 2024/1252", "ec_m4141": "European Commission, M.4141 (2006)",
             "prodcom": "Eurostat PRODCOM, helium", "eurostat_mri": "Eurostat, MRI units"}
    for k, v in srcs.items():
        values["s_" + k] = f'<a href="{escape(v["url"], quote=True)}">{escape(short[k])}</a>.'
    allsrc = {}
    for block in (E["sources"], S["sources"], Rec["sources"], G["sources"]):
        for v in block.values():
            allsrc.setdefault(v["url"], v)
    allsrc.setdefault(srcs["prodcom"]["url"], dict(srcs["prodcom"], publisher="Eurostat", date="update of 15 December 2026"))
    allsrc.setdefault(srcs["eurostat_mri"]["url"], dict(srcs["eurostat_mri"], publisher="Eurostat", date="update of 13 July 2026"))
    allsrc.setdefault("comext-ds045409", {"title": "Eurostat Comext DS-045409, CN 2804 29 10, 2804 29 90, 9018 13 00, 8471 70 50, 8543 70 90, by origin and member state, annual 2017-2025 and monthly to " + values["ep_last"],
                                          "url": "https://ec.europa.eu/eurostat/comext/newxtweb/", "publisher": "Eurostat", "date": "update of 16 December 2026"})
    values["references_new"] = NL.join(f'    <li><a href="{escape(v["url"], quote=True)}">“{escape(v["title"])}”</a> · {escape(v.get("publisher", ""))} · {escape(v.get("date", ""))}</li>'
                                         for v in allsrc.values())
    for k in list(values):
        if k.endswith("_rows"):
            values[k] = re.sub(r"\bm3\b", "m³", values[k])
    return values


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_capacity(yb):
    """2023 output beside 2023 capacity, million cubic metres, one pair of bars per country."""
    i = yb["years"].index(2023)
    left, plot, h, scale = 112, 330, 12, 200.0
    body, y = [], 6
    for c in ("United States", "Qatar", "Algeria", "Russia", "Canada", "Poland"):
        out, cap = yb["production"][c][i], yb["capacity_2023"][c]
        body.append(f'<text x="{left - 8}" y="{y + 18}" fill="{INK}" text-anchor="end">{escape(c)}</text>')
        wc = cap / scale * plot
        body.append(bar(left, y, wc, h, GREY, f"{c}: capacity {cap} million cubic metres a year, end of 2023"))
        body.append(f'<text x="{left + wc + 6:.1f}" y="{y + 10}" fill="{INK}">{cap} capacity</text>')
        y += h + 2
        wo = out / scale * plot
        body.append(bar(left, y, wo, h, NAVY, f"{c}: output {out} million cubic metres in 2023"))
        body.append(f'<text x="{left + max(wo, 1) + 6:.1f}" y="{y + 10}" fill="{INK}" font-weight="600">{out} output</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Helium output and capacity by country, 2023" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_markets(trade):
    """Share of each market's imports of the HS 2804.29 basket, by value, bought from Qatar."""
    left, plot, h, step = 118, 300, 14, 20
    body, y = [], 4
    for m in MARKETS:
        v = trade["markets"][m]["from_leader_value"]
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(m)}</text>')
        w = max(v * plot, 1.0)
        body.append(bar(left, y, w, h, TEAL, f"{m}: {v:.0%} of its rare-gas imports by value came from Qatar in {trade['year']}"))
        body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Share of rare-gas imports from Qatar, by market, {trade["year"]}" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, helium and rare gases, 2026 edition", "mcs2025": "USGS, helium, 2025 edition", "mcs2024": "USGS, helium, 2024 edition",
          "mcs2023": "USGS, helium, 2023 edition", "myb2023": "USGS Minerals Yearbook 2023, helium", "sir2021": "USGS national helium assessment, 2021",
          "blm_bids": "BLM, 7 March 2024", "blm_sale": "BLM, 27 June 2024", "iea2026": "IEA, Global Critical Minerals Outlook 2026",
          "census": "US Census Bureau, HTS 2804.29.0010", "comext": "Eurostat Comext, CN 2804 29 10", "nist": "NIST Chemistry WebBook, helium",
          "baci": "CEPII BACI V202601"}


def render(inputs, r, eu_block):
    src, quotes = inputs["sources"], inputs["quotes"]
    wp, m25, yb, us, fr = inputs["world_production"], inputs["mcs2025_tables"], inputs["yearbook"], inputs["salient_us"], inputs["federal_reserve"]
    cen, cx, iea = inputs["census"], inputs["comext"], inputs["iea"]
    p, hist, st, t = r["production"], r["history"], r["storage"], r["basket_trade"]
    s24, s25 = p["2024"]["share"], p["2025e"]["share"]
    ul, eu, mk = r["us_helium_line"], r["eu_helium_line"], t["markets"]
    i23 = yb["years"].index(2023)

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    prod_rows = []
    for c in COUNTRIES:
        y23 = yb["production"].get(c, [None] * 5)[i23]
        cap = yb["capacity_2023"].get(c)
        v24, v25 = wp["rows_2024"].get(c), wp["rows_2025"].get(c)
        prod_rows.append(row(c, ["not listed" if y23 is None else y23,
                                 "not listed" if v24 is None else ("under 0.5" if c == "South Africa" and v24 == 0 else v24),
                                 "not listed" if v25 is None else ("under 0.5" if c == "South Africa" else v25),
                                 "not listed" if v24 is None else pct_cell(s24.get(c, 0)) if v24 else "0%",
                                 "not listed" if cap is None else cap]))
    prod_rows.append(row("World (rounded)", [yb["world"][i23], wp["world_2024"], wp["world_2025"], "100%", yb["capacity_2023"]["Total"]]))

    order = [str(y) for y in yb["years"]] + ["2024", "2025e"]
    history_rows = [row(y, [pct_cell(hist[y].get(c, 0)) for c in ("United States", "Qatar", "Russia", "Algeria", "Canada")]
                        + [r["history_world"][y], "Yearbook 2023" if y < "2024" else "Summaries 2026"]) for y in order]

    def us_cell(y, c):
        rec = ul[y].get(c)
        return "not listed" if rec is None else f'{pct(rec["volume"])} ({pct(rec["value"])})'
    us_rows = [row(c, [us_cell("2024", c), us_cell("2025", c)]) for c in ("Canada", "Algeria", "Qatar", "China", "Germany")]
    us_rows.append(row("Total, million cubic metres (US$ million)",
                       [f'{cen["imports_helium"]["2024"]["total_km3"] / 1000:.1f} ({cen["imports_helium"]["2024"]["total_usd"] / 1e6:.0f})',
                        f'{cen["imports_helium"]["2025"]["total_km3"] / 1000:.1f} ({cen["imports_helium"]["2025"]["total_usd"] / 1e6:.0f})']))
    eu_years = ("2019", "2021", "2024", "2025")
    eu_rows = [row(c, [pct_cell(eu[y][c]) if eu[y][c] else "0%" for y in eu_years]) for c in ("Algeria", "Qatar", "United States", "China", "Russia")]
    eu_rows.append(row("Total, € million", [f'{cx["extra_eu_helium"][y]["total_eur"] / 1e6:.0f}' for y in eu_years]))

    def m_cell(m):
        x = mk[m]
        return [f'{x["value_kusd"] / 1000:,.0f}', pct(x["from_leader_value"]), pct(x["from_leader_weight"]),
                f'{x["largest_value"]} {pct(x["largest_value_share"])}']
    market_rows = [row(m, m_cell(m)) for m in MARKETS]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    boundary = inputs["trade_boundaries"]["280429"].format(eu=pct(r["eu_helium_share_of_basket"]["2024"]), us=pct(r["us_helium_share_of_basket_imports"]["2024"]))
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = item["exporters"][0]
        cells = (f"Rare gases other than argon ({code})", f'USD {item["world_usd"] / 1e6:,.0f} million', f'{top["name"]} · {top["share"]:.0%}', boundary)
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    eu_c = r["eu_eur_per_kg_2024"]
    end = us["end_use_2025"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": t["year"], "base_year": t["base_year"], "value_year": tyear,
        "chart_capacity": chart_capacity(yb), "chart_markets": chart_markets(t), "prod_rows": "\n".join(prod_rows),
        "history_rows": "\n".join(history_rows), "us_rows": "\n".join(us_rows), "eu_rows": "\n".join(eu_rows),
        "market_rows": "\n".join(market_rows), "trade_rows": "\n".join(trade_rows),
        # production
        "w24": wp["world_2024"], "w25": wp["world_2025"], "us24": wp["rows_2024"]["United States"], "qa24": wp["rows_2024"]["Qatar"],
        "ru24": wp["rows_2024"]["Russia"], "dz24": wp["rows_2024"]["Algeria"], "ca24": wp["rows_2024"]["Canada"],
        "us_s": pct(s24["United States"]), "qa_s": pct(s24["Qatar"]), "ru_s": pct(s24["Russia"]), "dz_s": pct(s24["Algeria"]),
        "ca_s": pct(s24["Canada"]), "usqa_s": pct(s24["United States"] + s24["Qatar"]),
        "us_s25": pct(s25["United States"]), "qa_s25": pct(s25["Qatar"]), "ru_s25": pct(s25["Russia"]),
        "us_ext24": m25["us_extracted_2024"], "us_cl24": m25["us_cliffside_2024"], "w24_first": m25["world_2024"],
        "us_ext_s": pct(p["2024_in_2025_edition"]["share"]["United States (extracted from natural gas)"]),
        "us_both_s": pct(p["2024_in_2025_edition"]["share"]["United States (extracted from natural gas)"]
                         + p["2024_in_2025_edition"]["share"]["United States (from the Cliffside Field)"]),
        "us_rec23": yb["us_recovered_from_gas"][i23], "us_sales23": yb["us_sales"][i23], "rec_over_sales": pct(st["recovered_over_sales_2023"]),
        "h19_us": pct(hist["2019"]["United States"]), "h19_qa": pct(hist["2019"]["Qatar"]), "h19_dz": pct(hist["2019"]["Algeria"]),
        "h23_us": pct(hist["2023"]["United States"]), "h23_qa": pct(hist["2023"]["Qatar"]), "h23_dz": pct(hist["2023"]["Algeria"]),
        "h23_ru": pct(hist["2023"]["Russia"], 1), "w19": yb["world"][0], "w23": yb["world"][i23], "dz19": yb["production"]["Algeria"][0],
        "dz23": yb["production"]["Algeria"][i23], "ru22": yb["production"]["Russia"][3], "ru23": yb["production"]["Russia"][i23],
        "qa19": yb["production"]["Qatar"][0], "qa23": yb["production"]["Qatar"][i23],
        # capacity
        "cap_total": yb["capacity_2023"]["Total"], "cap_use": pct(r["capacity_use_2023"]["world"]), "cap_dz": yb["capacity_2023"]["Algeria"],
        "use_dz": pct(r["capacity_use_2023"]["Algeria"]), "cap_ru": yb["capacity_2023"]["Russia"], "use_ru": pct(r["capacity_use_2023"]["Russia"]),
        "cap_qa": yb["capacity_2023"]["Qatar"], "use_qa": pct(r["capacity_use_2023"]["Qatar"]), "cap_us": yb["capacity_2023"]["United States"],
        "use_us": pct(r["capacity_use_2023"]["United States"]), "amur": yb["amur_design_capacity"], "amur_train": yb["amur_train"],
        "qa4": yb["qatar4_capacity"],
        # storage and sale
        "cons23": st["conservation_end_2023"], "cons_share": pct(st["conservation_over_world_2023"]), "netw23": f'{st["net_withdrawal_2023"]:.1f}',
        "netw_share": pct(st["net_withdrawal_over_world_2023"]), "cl24_share": pct(st["cliffside_over_world_2024"]),
        "sys23": yb["storage_system_total_dec31"][i23], "sys19": yb["storage_system_total_dec31"][0],
        "lot1": fr["lot1_m3_million"], "lot2": fr["lot2_m3_million"], "bid": f'{fr["bid_usd"] / 1e6:.1f}',
        # conversion and physics
        "t_per_mm3": f'{r["tonnes_per_million_m3"]:.0f}', "kelvin": f'{r["usgs_substitute_limit_kelvin"]:.0f}', "tc": inputs["physics"]["critical_temperature_k"],
        # basket
        "us_bk24": pct(r["us_helium_share_of_basket_imports"]["2024"]), "us_bk22": pct(r["us_helium_share_of_basket_imports"]["2022"]),
        "us_bkx24": pct(r["us_helium_share_of_basket_exports"]["2024"]), "eu_bk24": pct(r["eu_helium_share_of_basket"]["2024"]),
        "eu_bk22": pct(r["eu_helium_share_of_basket"]["2022"]),
        "bk_world": f'{t["world_kusd"] / 1e6:.2f}', "bk_qa": pct(t["exporters_value"]["Qatar"]), "bk_dz": pct(t["exporters_value"]["Algeria"]),
        "bk_us": pct(t["exporters_value"]["United States"]), "bk_fr": pct(t["exporters_value"]["France"]), "bk_ru": pct(t["exporters_value"]["Russia"]),
        "bk_de": pct(t["exporters_value"]["Germany"]),
        "bkw_qa": pct(t["exporters_weight"]["Qatar"]), "bkw_cn": pct(t["exporters_weight"]["China"]), "bkw_us": pct(t["exporters_weight"]["United States"]),
        "kg_qa": f'{t["usd_per_kg"]["Qatar"]:.0f}', "kg_us": f'{t["usd_per_kg"]["United States"]:.0f}', "kg_dz": f'{t["usd_per_kg"]["Algeria"]:.0f}',
        "kg_cn": f'{t["usd_per_kg"]["China"]:.0f}', "kg_kr": f'{t["usd_per_kg"]["South Korea"]:.0f}',
        "bk_t": f'{t["world_tonnes"]:,.0f}', "us_bk_t": f'{t["us_exports_basket_t"]:,.0f}', "us_conv_t": f'{t["us_helium_exports_converted_t"]:,.0f}',
        # markets
        "m_cn": pct(mk["China"]["from_leader_value"]), "m_in": pct(mk["India"]["from_leader_value"]), "m_kr": pct(mk["South Korea"]["from_leader_value"]),
        "m_jp": pct(mk["Japan"]["from_leader_value"]), "m_eu": pct(mk["European Union"]["from_leader_value"]), "m_us": pct(mk["United States"]["from_leader_value"]),
        "mw_kr": pct(mk["South Korea"]["from_leader_weight"]), "m_jp_us": pct(mk["Japan"]["named_value"]["United States"]),
        "m_us_ca": pct(mk["United States"]["named_value"]["Canada"]), "m_eu_dz": pct(mk["European Union"]["named_value"]["Algeria"]),
        "m_cn_ru": pct(mk["China"]["named_value"]["Russia"]), "m_in_ru": pct(mk["India"]["named_value"]["Russia"]),
        "m_cn_ru_base": pct_cell(mk["China"]["base_named_value"]["Russia"]), "m_kr_us": pct(mk["South Korea"]["named_value"]["United States"]),
        "cn_ru21": f'{t["china_from_russia_t"]["2021"]:,.0f}', "cn_ru24": f'{t["china_from_russia_t"]["2024"]:,.0f}',
        "cn_ru24_s": pct(t["china_from_russia_share_t"]["2024"]), "ru_x21": f'{t["russia_exports_t"]["2021"]:,.0f}', "ru_x24": f'{t["russia_exports_t"]["2024"]:,.0f}',
        "ru_to_cn": pct(t["russia_dest_china_t"]),
        # national lines
        "us_im24": f'{cen["imports_helium"]["2024"]["total_km3"] / 1000:.1f}', "us_im25": f'{cen["imports_helium"]["2025"]["total_km3"] / 1000:.1f}',
        "us_ca24v": pct(ul["2024"]["Canada"]["volume"]), "us_ca24": pct(ul["2024"]["Canada"]["value"]), "us_ca25v": pct(ul["2025"]["Canada"]["volume"]),
        "us_dz24v": pct(ul["2024"]["Algeria"]["volume"]), "us_cn24v": pct(ul["2024"]["China"]["volume"]), "us_qa24v": pct(ul["2024"]["Qatar"]["volume"]),
        "us_ex24": f'{cen["exports_helium"]["2024"]["total_km3"] / 1000:.1f}', "us_ex25": f'{cen["exports_helium"]["2025"]["total_km3"] / 1000:.1f}',
        "mcs_ex24": us["exports"][3], "mcs25_ex24": m25["us_exports_2024"], "mcs_ex25": us["exports"][4],
        "eu_dz24": pct(eu["2024"]["Algeria"]), "eu_qa24": pct(eu["2024"]["Qatar"]), "eu_us24": pct(eu["2024"]["United States"]),
        "eu_cn24": pct(eu["2024"]["China"]), "eu_ru24": pct(eu["2024"]["Russia"]), "eu_qa25": pct(eu["2025"]["Qatar"]), "eu_dz25": pct(eu["2025"]["Algeria"]),
        "eu_us25": pct(eu["2025"]["United States"]), "eu_cn25": pct(eu["2025"]["China"]), "eu_ru24_eur": f'{cx["extra_eu_helium"]["2024"]["Russia"] / 1e6:.1f}',
        "eu_tot24": f'{cx["extra_eu_helium"]["2024"]["total_eur"] / 1e6:.0f}', "eu_cnw24": pct(r["eu_weight_shares_2024"]["China"]),
        "eu_kg_cn": f'{eu_c["China"]:.1f}', "eu_kg_qa": f'{eu_c["Qatar"]:.0f}',
        # 2026
        "p_feb": iea["price_feb_2026_usd_m3"], "p_apr": iea["price_apr_2026_usd_m3"], "price24": m25["base_price_2024_usd_m3"], "price24_kg": f'{m25["base_price_2024_usd_m3"] / r["tonnes_per_million_m3"] * 1000:.0f}', "price25": us["base_price_2025_usd_m3"],
        # United States
        "us_sold25": us["sold_or_used"][4], "us_cons25": us["apparent_consumption"][4], "us_imp25": us["imports"][4], "us_exp25": us["exports"][4],
        "us_val25": us["sales_value_2025_usd_m"],
        "is_ca": pct(us["import_sources_2021_24"]["Canada"]), "is_qa": pct(us["import_sources_2021_24"]["Qatar"]), "is_dz": pct(us["import_sources_2021_24"]["Algeria"]),
        "is_cn": pct(us["import_sources_2021_24"]["China"]), "is20_qa": pct(us["import_sources_2020_23"]["Qatar"]), "is20_ca": pct(us["import_sources_2020_23"]["Canada"]),
        "use_lab": pct(end["analytical, engineering, lab, science and specialty gases"]), "use_semi": pct(end["controlled atmospheres, fibre optics and semiconductors"]),
        "use_lift": pct(end["lifting gas"]), "use_mri": pct(end["magnetic resonance imaging"]), "use_aero": pct(end["aerospace"]), "use_weld": pct(end["welding"]),
        "use_mri24": pct(us["end_use_2024"]["magnetic resonance imaging"]),
        "res_qa": wp["resources_bcm"]["Qatar"], "res_dz": wp["resources_bcm"]["Algeria"], "res_ru": wp["resources_bcm"]["Russia"],
        "res_us": wp["resources_bcm"]["united_states"], "res_row": wp["resources_bcm"]["world_outside_us"],
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update(render_europe(inputs, r, eu_block))
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def page_checks(page):
    """No unfilled field; none of the words the house style excludes outside quotations; and helium is never said to be
    mined in the page's own words (USGS speaks of production and extraction from natural gas)."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("helium page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    own = re.sub(r"“[^”]*”", " ", body)          # the page's own words, quotations removed
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–", "chokepoint"):
        if word in own.lower():
            raise SystemExit(f"helium page uses a word or dash the house style excludes: {word}")
    m = re.search(r"\bmin(e|es|ed|ing)\b", own, flags=re.I)
    if m:
        raise SystemExit("helium page uses a mining word outside a quotation: " + own[max(0, m.start() - 80):m.end() + 40])


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    eu = evaluate_europe(inputs, results)
    page = render(inputs, results, eu)
    page_checks(page)
    p, t = results["production"]["2024"]["share"], results["basket_trade"]
    data = {
        "title": "Helium chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Cryogenics / MRI", "stage": "Extraction from natural gas", "mechanism": "byproduct", "secondary": "geological",
            "research": True,
            "physics": ("Helium is extracted from natural gas that holds it in unusual concentration (about 0.3 mole percent is the usual cut-off) "
                        f'and separated cryogenically; nothing replaces it below about {results["usgs_substitute_limit_kelvin"]:.0f} K. '
                        f'World output was {inputs["world_production"]["world_2024"]} million cubic metres in 2024, from a few plants; in 2023 they ran at '
                        f'{pct(results["capacity_use_2023"]["world"])} of capacity'),
            "holder": "United States and Qatar (production) · Qatar (exports)",
            "share": (f'United States {pct(p["United States"])} and Qatar {pct(p["Qatar"])} of world output, 2024 (USGS, million cubic metres; the US figure is sales, '
                      f'including helium from storage and helium extracted in Canada and purified in the US); Qatar {pct(t["exporters_value"]["Qatar"])} of world exports by value of HS 2804.29, '
                      f'a basket of helium, neon, krypton and xenon ({t["year"]}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../neon-chain/neon-chain", "label": "Neon chain"},
                    {"href": "../semiconductor-inputs-chain/semiconductor-inputs-chain", "label": "Semiconductor inputs"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
        "europe": {k: v for k, v in eu.items() if k not in ("three_layers",)},
        "three_layers": {"definitions": {
            "layer1": "share of world production of the stage held by the leading countries, with stage, year, unit and denominator",
            "layer2": "share of EU-27 imports from outside the EU, by declared origin (value, declared volume, net mass), or by member state of import",
            "layer3": "documented sourcing links of buyers in the EU or the European Economic Area (data/sourcing_links.json), each with a class of evidence"},
            "rows": eu["three_layers"], "links": eu["layers"]},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote helium_chain.json and helium-chain.html: United States %s and Qatar %s of world output (2024); Qatar %s of basket exports by value"
          % (pct(p["United States"]), pct(p["Qatar"]), pct(t["exporters_value"]["Qatar"])))


if __name__ == "__main__":
    build()
