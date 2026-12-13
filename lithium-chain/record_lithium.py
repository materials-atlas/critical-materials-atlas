"""Build the static lithium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, IEA, Western Australian government and WCO figures and quotations, transcribed and
checked against the saved sources on 29 Nov 2026), article.html.in (the page text), out/lithium_tonnage.json (trade by
weight and each market's suppliers, written by extract_trade.py), out/lithium_trade.json (trade by value, written
earlier by extract_baci.py, unchanged) and, for one consistency check, ../out/mined_shares.json. No network access.
Run from the repository root:
    python lithium-chain/record_lithium.py
"""
from __future__ import annotations

from html import escape, unescape
import json
from pathlib import Path
import re
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TONNAGE = HERE / "out" / "lithium_tonnage.json"
TRADE = HERE / "out" / "lithium_trade.json"
MINED = HERE.parent / "out" / "mined_shares.json"
OUT = HERE / "out" / "lithium_chain.json"
ARTICLE = HERE / "lithium-chain.html"

TITLE = "Lithium: Australia mined 37% of lithium content in 2024 and China made an estimated 70% of lithium chemicals; no EU refinery publishes its output"
DECK = ("In 2024 Australia shipped 95% of its exports under the customs code that holds spodumene concentrate to China, and 77% of "
        "Chile's lithium carbonate exports went there. In 2024 China in turn supplied 82% of South Korea's and 86% of Japan's lithium "
        "hydroxide imports, by weight. "
        "The chemical shares are IEA estimates: no official statistic of lithium refining by country was found.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 1000            # a market importing less than this many tonnes is shown as such
CHEAP = 2000            # USD per tonne: below this a shipment under the hydroxide code is far below any hydroxide price read
HIST_COUNTRIES = ("Australia", "Chile", "China", "Zimbabwe", "Argentina")
NAVY, TEAL, AMBER, GREY, INK, MUT, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#667179", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
LI2CO3_LI = 2 * 6.941 / 73.891       # lithium content of lithium carbonate by formula; checked below against the USGS table


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def kt(x, places=0):
    return f"{x / 1000:,.{places}f}"


def mt(x, places=1):
    return f"{x / 1e6:.{places}f}"


def row(label, cells):
    return (f'<tr><th scope="row">{escape(str(label))}</th>' + "".join(f'<td class="n">{escape(str(c))}</td>' for c in cells) + "</tr>")


def evaluate(inputs):
    mp = inputs["mine_production"]
    for year in ("2024", "2025"):
        if abs(sum(mp[f"rows_{year}"].values()) / mp[f"world_{year}"] - 1) > 0.01:
            raise SystemExit(f"lithium: the {year} country rows do not add to the published world total")
    hist = inputs["history"]["rows"]
    for year, r in hist.items():
        if abs(sum(r["rows"].values()) / r["world"] - 1) > 0.01:
            raise SystemExit(f"lithium: the {year} history rows do not add to the published world total")
    fe = mp["first_estimate_2024"]
    share = {y: {c: v / mp[f"world_{y}"] for c, v in mp[f"rows_{y}"].items()} for y in ("2024", "2025")}
    ranked = {y: sorted(share[y], key=share[y].get, reverse=True) for y in share}
    mine = {"share_2024": share["2024"], "share_2025": share["2025"], "leader_2024": ranked["2024"][0], "leader_2025": ranked["2025"][0],
            "top3_2024": sum(share["2024"][c] for c in ranked["2024"][:3]), "top3_2025": sum(share["2025"][c] for c in ranked["2025"][:3]),
            "top3_names_2025": ranked["2025"][:3],
            "first_estimate_australia_2024": fe["rows"]["Australia"] / fe["world"], "world_revision_2024": mp["world_2024"] / fe["world"] - 1,
            "growth_2025": mp["world_2025"] / mp["world_2024"] - 1}
    res = mp["reserves"]
    reserves = {c: v / res["world"] for c, v in res["rows"].items()}
    mine["reserves_share"] = reserves
    mine["triangle_reserves_share"] = reserves["Chile"] + reserves["Argentina"]
    mine["triangle_output_share_2025"] = share["2025"]["Chile"] + share["2025"]["Argentina"]

    history = {int(y): {c: r["rows"].get(c, 0) / r["world"] for c in HIST_COUNTRIES} for y, r in hist.items()}
    for y in (2024, 2025):
        history[y] = {c: share[str(y)].get(c, 0.0) for c in HIST_COUNTRIES}
    hist_sources = {int(y): r["source"] for y, r in hist.items()} | {2024: "mcs2026", 2025: "mcs2026"}
    peak_year = max(history, key=lambda y: history[y]["Australia"])
    fp = inputs["history"]["first_published"]
    first_2018 = fp["2018"]["australia"] / fp["2018"]["world"]
    first_2017 = fp["2017"]["australia"] / fp["2017"]["world"]

    pr = inputs["products_2022"]
    au = pr["rows"]["Australia, spodumene concentrate"]
    cl = pr["rows"]["Chile, lithium carbonate from brine"]
    products = {"australia_gross_share": au["gross"] / pr["world"]["gross"], "australia_li_share": au["li"] / pr["world"]["li"],
                "spodumene_li_grade": au["li"] / au["gross"], "lce_per_li": au["lce"] / au["li"], "carbonate_li": cl["li"] / cl["gross"]}
    cc = pr["china_chemicals_2022_bmi"]
    products["china_carbonate_from_spodumene"] = cc["carbonate_from_spodumene_t"] / cc["carbonate_t"]
    products["china_hydroxide_from_spodumene"] = cc["hydroxide_from_spodumene_t"] / cc["hydroxide_t"]

    iea = inputs["iea_supply"]
    chem = {y: {c: v / iea[y]["chemicals_world"] for c, v in iea[y]["chemicals"].items()} for y in ("2024", "2025")}
    raw = {y: {c: v / iea[y]["raw_world"] for c, v in iea[y]["raw"].items()} for y in ("2024", "2025")}
    gap = {y: iea[y]["chemicals"]["China"] - iea[y]["raw"]["China"] for y in ("2024", "2025")}
    refining = {"chemicals_share": chem, "raw_share": raw,
                "china_chem_2021": iea["2021"]["chemicals_china"] / iea["2021"]["chemicals_world"],
                # Modelled: China's chemical output less its own raw-material output, kt Li
                "china_gap_kt": gap, "china_gap_over_world_raw": {y: gap[y] / iea[y]["raw_world"] for y in gap},
                "chem_over_raw_2025": iea["2025"]["chemicals_world"] / iea["2025"]["raw_world"],
                "top3_chem_2025": sum(sorted(chem["2025"].values(), reverse=True)[:3])}
    fig = inputs["iea_figures"]
    d25 = fig["demand_kt_li"]["2025"]
    demand = {"battery_share_2025_iea": (d25["electric_vehicles"] + d25["battery_storage"]) / d25["total"],
              "total_2025_kt": d25["total"], "ev_2025_kt": d25["electric_vehicles"], "storage_2025_kt": d25["battery_storage"]}
    us = inputs["usgs"]
    price = us["price_battery_carbonate_real_usd_per_t"]
    demand["price_fall_2022_2025"] = price["2025"] / price["2022"] - 1
    demand["usgs_consumption_growth_2025"] = us["world_consumption_t"]["2025"] / us["world_consumption_t"]["2024"] - 1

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
            markets[market] = {"tonnes": rec["tonnes"], "tonnes_base_year": old["tonnes"],
                               "from_world_leader": None if own else rec["share_from_world_leader"],
                               "from_world_leader_base_year": old["share_from_world_leader"],
                               "largest_supplier": rec["top"][0]["name"] if rec["top"] else None,
                               "largest_supplier_share": rec["top"][0]["share"] if rec["top"] else None,
                               "share_from": rec["share_from"], "share_from_base_year": old["share_from"]}
        w = now["world"]
        unit_value = {n: w["named_usd_thousand"][n] * 1000 / w["named_tonnes"][n] for n in w["named_tonnes"] if w["named_tonnes"][n] >= SMALL}
        trade[key] = {"label": ton["products"][key]["label"], "codes": ton["products"][key]["codes"],
                      "world_tonnes": w["tonnes"], "world_tonnes_base_year": then["world"]["tonnes"],
                      "leader": leader, "leader_share": w["top"][0]["share"], "leader_base_year": then["world_leader"],
                      "leader_share_base_year": then["world"]["top"][0]["share"],
                      "exporter_shares": w["named"], "exporter_shares_base_year": then["world"]["named"],
                      "importer_shares": now["importers"]["named"], "importer_shares_base_year": then["importers"]["named"],
                      "top_exporters": [(t["name"], t["share"]) for t in w["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "value_share": {n: w["named_usd_thousand"][n] / w["usd_thousand"] for n in w["named_usd_thousand"]},
                      "unit_value_usd_per_t": unit_value, "world_unit_value": w["usd_thousand"] * 1000 / w["tonnes"],
                      "destinations": {e: [(t["name"], t["share"]) for t in d["top"]] for e, d in now["destinations"].items()},
                      "destinations_base_year": {e: [(t["name"], t["share"]) for t in d["top"]] for e, d in then["destinations"].items()},
                      "markets": markets}
    carb, hyd, bsk = trade["carbonate"], trade["hydroxide"], trade["basket"]
    cheap = [n for n, uv in hyd["unit_value_usd_per_t"].items() if uv < CHEAP]
    w24 = ton["by_year"][year]["hydroxide"]["world"]
    cheap_t = sum(w24["named_tonnes"][n] for n in cheap)
    china_hyd_imports = ton["by_year"][year]["hydroxide"]["markets"]["China"]
    anomalies = {"cheap_hydroxide_exporters": cheap, "cheap_tonnes": cheap_t, "cheap_share_of_code": cheap_t / hyd["world_tonnes"],
                 "cheap_unit_values": {n: hyd["unit_value_usd_per_t"][n] for n in cheap},
                 "china_hydroxide_imports_t": china_hyd_imports["tonnes"],
                 "china_hydroxide_imports_from_cheap": sum(t["share"] for t in china_hyd_imports["top"] if t["name"] in cheap)}
    ser = ton["series"]
    au_basket = {int(y): r["basket"]["Australia"] for y, r in ser.items()}
    zw_basket = {int(y): r["basket"]["Zimbabwe"] for y, r in ser.items()}
    spod = {int(y): v for y, v in pr["australia_spodumene_gross"].items()}
    basket = {"australia_exports_t": {y: v["exports_tonnes"] for y, v in au_basket.items()},
              "australia_to_china": {y: v["exports_to_china_tonnes"] / v["exports_tonnes"] for y, v in au_basket.items()},
              "australia_unit_value": {y: v["exports_usd_thousand"] * 1000 / v["exports_tonnes"] for y, v in au_basket.items()},
              "australia_over_usgs_spodumene": {y: au_basket[y]["exports_tonnes"] / spod[y] for y in spod if y in au_basket},
              "zimbabwe_exports_t": {y: v["exports_tonnes"] for y, v in zw_basket.items()},
              "zimbabwe_to_china": {y: (v["exports_to_china_tonnes"] / v["exports_tonnes"]) if v["exports_tonnes"] else 0.0 for y, v in zw_basket.items()},
              "china_imports_t": bsk["importer_shares"]["China"] * bsk["world_tonnes"],
              "china_share_of_imports": bsk["importer_shares"]["China"],
              "australia_value_share": bsk["value_share"]["Australia"],
              "china_from": {n: bsk["markets"]["China"]["share_from"].get(n, 0.0) for n in ("Australia", "Zimbabwe")}}
    china_top = dict((t[0], t[1]) for t in [(r["name"], r["share"]) for r in ton["by_year"][year]["basket"]["markets"]["China"]["top"]])
    basket["china_from_south_africa"] = china_top.get("South Africa", 0.0)
    carbonate_series = {int(y): {"world_t": r["carbonate"]["world_tonnes"], "china_imports_t": r["carbonate"]["China"]["imports_tonnes"]} for y, r in ser.items()}
    # Modelled: lithium in Chile's carbonate exports, at the formula content, against USGS output
    chile_li_in_exports = carb["exporter_shares"]["Chile"] * carb["world_tonnes"] * LI2CO3_LI
    chile = {"carbonate_exports_t": carb["exporter_shares"]["Chile"] * carb["world_tonnes"], "li_in_exports_t": chile_li_in_exports,
             "li_in_exports_over_output_2024": chile_li_in_exports / mp["rows_2024"]["Chile"]}
    tr = load(TRADE)
    value = {code: tr["years_data"][str(tr["years"][-1])][code] for code in tr["codes"]}
    value_year = tr["years"][-1]

    mined = load(MINED)["materials"]["lithium"]["mined"]
    store = {x["c"]: x["v"] for x in mined}

    m24, m25 = share["2024"], share["2025"]
    checks = [
        (mine["leader_2024"] == "Australia" and 0.365 <= m24["Australia"] < 0.375, "Australia is no longer the leading miner of 2024 with 37%"),
        (round(100 * m24["Australia"]) == store.get("AU"), "Australia's 2024 share differs from out/mined_shares.json (same source and year)"),
        (round(100 * m24["Chile"]) == 22 and round(100 * m24["China"]) == 19 and round(100 * m24["Zimbabwe"]) == 9, "the 2024 shares of Chile, China or Zimbabwe have changed"),
        (round(100 * m25["Australia"]) == 32 and round(100 * m25["China"]) == 21 and round(100 * m25["Chile"]) == 19 and m25["China"] > m25["Chile"],
         "the 2025 estimates no longer read Australia 32%, China 21%, Chile 19%"),
        (0.775 <= mine["top3_2024"] < 0.785 and 0.715 <= mine["top3_2025"] < 0.725, "the three-country shares (78% and 72%) have changed"),
        (round(100 * mine["first_estimate_australia_2024"]) == 37 and -0.08 < mine["world_revision_2024"] < -0.07, "the 2024 revision no longer reads as stated"),
        (all(history[y]["Chile"] > history[y]["Australia"] for y in (2003, 2008, 2012, 2016)), "Chile no longer leads in each early year shown"),
        (peak_year == 2018 and 0.595 <= history[2018]["Australia"] < 0.605 and 0.615 <= first_2018 < 0.625, "the 2018 peak no longer reads 60% revised, 62% first published"),
        (all(history[y]["Australia"] > history[y + 1]["Australia"] for y in (2021, 2022, 2023, 2024)), "Australia's share no longer falls in each year from 2021 to 2025"),
        (history[2022]["Zimbabwe"] < 0.01 and history[2025]["Zimbabwe"] > 0.09, "Zimbabwe's rise no longer reads as stated"),
        (0.83 <= products["australia_gross_share"] < 0.835 and 0.51 <= products["australia_li_share"] < 0.515, "the gross-weight and content shares for 2022 have changed"),
        (0.027 < products["spodumene_li_grade"] < 0.029 and abs(products["carbonate_li"] - LI2CO3_LI) < 0.001 and abs(products["lce_per_li"] - 1 / LI2CO3_LI) < 0.01,
         "the unit conversions in the USGS table no longer match the formula values"),
        (0.695 <= chem["2024"]["China"] < 0.705 and 0.735 <= chem["2025"]["China"] < 0.745, "the IEA chemical shares for China are no longer 70% and 74%"),
        (fig["china_refining_share_text_2024"] == 0.70 and fig["china_refining_share_text_2025"] == 0.75 and fig["china_refining_share_export_table_2025"] == 0.71,
         "the three IEA statements of China's 2025 share have changed"),
        (0.22 <= raw["2024"]["China"] < 0.23 and 0.345 <= raw["2024"]["Australia"] < 0.355 and 0.34 <= raw["2025"]["Australia"] < 0.35,
         "the IEA raw-material shares have changed"),
        (chem["2024"]["Australia"] < 0.02 and chem["2025"]["Australia"] < 0.02, "Australia's share of chemicals is no longer below 2%"),
        (110 <= gap["2024"] <= 115 and 160 <= gap["2025"] <= 170, "the modelled gap between China's chemical and raw-material output has changed"),
        (0.645 <= products["china_carbonate_from_spodumene"] < 0.655 and 0.925 <= products["china_hydroxide_from_spodumene"] < 0.935, "the 2022 feedstock shares have changed"),
        (carb["leader"] == "Chile" and 0.735 <= carb["leader_share"] < 0.745 and 0.195 <= carb["exporter_shares"]["Argentina"] < 0.205, "the carbonate exporters have changed"),
        (0.73 <= carb["importer_shares"]["China"] < 0.74 and 0.19 <= carb["importer_shares_base_year"]["China"] < 0.2, "China's share of carbonate imports has changed"),
        (0.765 <= dict(carb["destinations"]["Chile"])["China"] < 0.775 and 0.715 <= dict(carb["destinations"]["Argentina"])["China"] < 0.725,
         "the share of Chilean and Argentine carbonate going to China has changed"),
        (hyd["leader"] == "China" and 0.655 <= hyd["leader_share"] < 0.665 and 0.735 <= hyd["value_share"]["China"] < 0.745
         and 0.36 <= hyd["leader_share_base_year"] < 0.37, "China's share of hydroxide exports has changed"),
        (0.815 <= hyd["markets"]["South Korea"]["from_world_leader"] < 0.825 and 0.855 <= hyd["markets"]["Japan"]["from_world_leader"] < 0.865,
         "the South Korean and Japanese hydroxide shares from China have changed"),
        (hyd["markets"]["European Union"]["largest_supplier"] == "Chile" and hyd["markets"]["United States"]["tonnes"] < SMALL
         and hyd["markets"]["India"]["tonnes"] < 2000, "the EU, US or Indian hydroxide reading has changed"),
        (all(carb["markets"][m]["largest_supplier"] == "Chile" for m in ("United States", "European Union", "Japan", "South Korea", "China")),
         "Chile is no longer the largest carbonate supplier of five markets"),
        (carb["markets"]["India"]["tonnes"] < 2000, "India's carbonate imports are no longer small"),
        (set(cheap) == {"Nigeria", "Brazil"} and 0.075 < anomalies["cheap_share_of_code"] < 0.085 and anomalies["china_hydroxide_imports_from_cheap"] > 0.6,
         "the low-value hydroxide shipments no longer read as stated"),
        (all(0.95 < basket["australia_over_usgs_spodumene"][y] < 1.05 for y in (2019, 2020, 2021, 2022)) and basket["australia_over_usgs_spodumene"][2018] > 1.5,
         "Australia's basket exports no longer track USGS spodumene output as stated"),
        (1.9 < basket["australia_over_usgs_spodumene"][2018] < 2.1 and 250 < basket["australia_unit_value"][2018] < 350,
         "Australia's 2018 basket exports are no longer about twice the concentrate output near 300 dollars a tonne"),
        (0.94 <= basket["australia_to_china"][2024] < 0.95 and 0.905 <= basket["zimbabwe_to_china"][2024] < 0.915, "the basket shares going to China have changed"),
        (basket["zimbabwe_exports_t"][2022] < 150000 and basket["zimbabwe_exports_t"][2024] > 1.1e6, "Zimbabwe's basket exports no longer read as stated"),
        (bsk["leader"] == "Australia" and 0.22 <= bsk["leader_share"] < 0.23 and 0.54 <= basket["australia_value_share"] < 0.55, "Australia's basket shares have changed"),
        (basket["australia_unit_value"][2023] > 3 * basket["australia_unit_value"][2024], "the fall in Australia's basket unit value has changed"),
        (0.9 < chile["li_in_exports_over_output_2024"] < 0.96, "the modelled lithium in Chile's carbonate exports no longer reads about 93%"),
        (0.735 <= demand["battery_share_2025_iea"] < 0.745, "the IEA battery share of 2025 demand is no longer 74%"),
        (-0.86 < demand["price_fall_2022_2025"] < -0.85, "the fall in the USGS carbonate price is no longer 86%"),
        (0.245 <= reserves["Chile"] < 0.255 and 0.36 <= mine["triangle_reserves_share"] < 0.37 and 0.27 <= mine["triangle_output_share_2025"] < 0.28,
         "the reserves comparison has changed"),
        (res["rows"]["Argentina"] == res["rows"]["United States"], "Argentina and the United States no longer have equal reserves"),
        (value["283691"]["exporters"][0]["name"] == "Chile" and value["282520"]["exporters"][0]["name"] == "China", "the leading exporters by value have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("lithium page text no longer matches the data: " + message)
    eu = europe()
    europe_checks(eu)
    return {"europe": eu, "trade_year": int(year), "base_year": int(base), "mine": mine, "history": {str(y): history[y] for y in sorted(history)},
            "history_sources": {str(y): hist_sources[y] for y in sorted(hist_sources)}, "history_peak_year": peak_year,
            "first_published_share": {"2018": first_2018, "2017_estimate": first_2017},
            "products_2022": products, "refining": refining, "demand": demand, "trade_by_weight": trade, "hydroxide_anomalies": anomalies,
            "basket": basket, "carbonate_series": carbonate_series, "chile_modelled": chile,
            "value_year": value_year}


# ---------------------------------------------------------------- Europe's own imports, output and plants (13 December 2026)

DATA = HERE / "data"
LINES = {"28369100": "Lithium carbonates", "28252000": "Lithium oxide and hydroxide",
         "25309040": "Lithium minerals (spodumene, petalite, lepidolite and others)", "25309000": "Other mineral substances n.e.s. (basket, to 2022)",
         "28051990": "Alkali metals other than sodium", "28419040": "Lithium nickel manganese cobalt oxides", "28429020": "Lithium iron phosphate"}
YEARS = [str(y) for y in range(2019, 2026)]
NINE = "2026-01..09"
COUNTRY = {"CL": "Chile", "AR": "Argentina", "CN": "China", "US": "United States", "AU": "Australia", "RU": "Russia", "KR": "South Korea",
           "GB": "United Kingdom", "JP": "Japan", "ZW": "Zimbabwe", "BR": "Brazil", "CA": "Canada", "CH": "Switzerland", "IN": "India",
           "TW": "Taiwan", "QZ": "not specified (confidential)", "QY": "not specified (confidential)", "QW": "not specified", "QX": "not specified (confidential)", "NO": "Norway", "TR": "Turkey", "ZA": "South Africa", "NG": "Nigeria", "MZ": "Mozambique", "NA": "Namibia",
           "IL": "Israel", "BO": "Bolivia", "VN": "Vietnam", "MY": "Malaysia", "SG": "Singapore", "HK": "Hong Kong", "RS": "Serbia",
           "UA": "Ukraine", "MA": "Morocco", "EG": "Egypt", "AE": "United Arab Emirates", "SA": "Saudi Arabia", "TH": "Thailand",
           "ID": "Indonesia", "PE": "Peru", "MX": "Mexico", "XC": "Ceuta", "RW": "Rwanda", "CD": "DR Congo", "ET": "Ethiopia", "ML": "Mali",
           "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "EE": "Estonia",
           "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece", "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
           "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal",
           "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia", "EU27_2020": "EU-27"}
ATOMIC = None   # filled from data/practice.json


def name(code):
    return COUNTRY.get(code, code)


def read_csv(path):
    import csv
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def li_share(formula, atomic):
    mass = sum(atomic[el] * n for el, n in formula.items())
    return atomic["Li"] * formula["Li"] / mass


def europe():
    """EU-27 trade, member states, PRODCOM, plants, practice, episode and the Modelled lithium content."""
    practice, plants, episode, emb = (load(DATA / f) for f in ("practice.json", "plants.json", "episode.json", "embedded.json"))
    atomic = practice["formula_content"]["atomic"]
    content = {"Li2CO3": li_share({"Li": 2, "C": 1, "O": 3}, atomic), "LiOH": li_share({"Li": 1, "O": 1, "H": 1}, atomic),
               "LiOH.H2O": li_share({"Li": 1, "O": 2, "H": 3}, atomic), "Li2O": li_share({"Li": 2, "O": 1}, atomic)}
    for k, c in emb["cathodes"].items():
        content[k] = li_share(c["formula"], atomic)
    annual = {}
    for r in read_csv(DATA / "eu_annual.csv"):
        annual[(r["line"], r["period"], r["flow"])] = (int(r["kg"]), int(r["eur"]))
    origins = {}
    for r in read_csv(DATA / "eu_origins.csv"):
        origins.setdefault((r["line"], r["period"]), {})[r["origin"]] = (int(r["kg"]), int(r["eur"]))
    dests = {}
    for r in read_csv(DATA / "eu_destinations.csv"):
        dests.setdefault((r["line"], r["period"]), {})[r["destination"]] = (int(r["kg"]), int(r["eur"]))
    importers = {}
    for r in read_csv(DATA / "importers.csv"):
        importers.setdefault((r["line"], r["period"]), {})[r["importer"]] = (int(r["kg_extra_eu"]), int(r["eur_extra_eu"]), int(r["kg_intra_eu"]), int(r["eur_intra_eu"]))
    monthly = {}
    for r in read_csv(DATA / "eu_monthly.csv"):
        monthly[(r["line"], r["month"], r["flow"])] = (int(r["kg"]), int(r["eur"]))
    mm = {}
    for r in read_csv(DATA / "importers_monthly.csv"):
        mm.setdefault((r["line"], r["month"]), []).append((r["importer"], r["origin"], int(r["kg"]), int(r["eur"])))
    prodcom = read_csv(DATA / "prodcom.csv")

    def tot(line, per, flow="import"):
        return annual.get((line, per, flow), (0, 0))

    def share_from(line, per, code):
        k = tot(line, per)[0]
        return origins.get((line, per), {}).get(code, (0, 0))[0] / k if k else 0.0

    def top(dic, n=3, idx=0):
        total = sum(v[idx] for v in dic.values()) or 1
        return [(c, v[idx], v[idx] / total) for c, v in sorted(dic.items(), key=lambda kv: -kv[1][idx])[:n]]

    lines = {}
    for line in ("28369100", "28252000", "25309040", "25309000", "28051990", "28419040", "28429020"):
        rows = {}
        for per in YEARS + [NINE]:
            kg, eur = tot(line, per)
            if not kg and not eur:
                continue
            xkg, xeur = tot(line, per, "export")
            rows[per] = {"kg": kg, "eur": eur, "eur_per_kg": eur / kg if kg else None, "export_kg": xkg, "export_eur": xeur,
                         "net_kg": kg - xkg, "china": share_from(line, per, "CN"),
                         "top_origins": top(origins.get((line, per), {})), "top_importers": top(importers.get((line, per), {}))}
        lines[line] = rows
    # each origin's share of a line by year, for the origin tables
    def origin_shares(line, codes):
        return {per: {c: share_from(line, per, c) for c in codes} for per in lines[line]}
    carb, hyd, mine = lines["28369100"], lines["28252000"], lines["25309040"]
    res = {"content": content, "lines": lines,
           "origin_kg": {line: {per: {c: v[0] for c, v in origins.get((line, per), {}).items()} for per in lines[line]} for line in lines},
           "carb_origins": origin_shares("28369100", ("CL", "AR", "US", "CN", "GB", "RU")),
           "hyd_origins": origin_shares("28252000", ("CN", "CL", "US", "RU", "AU", "KR", "AR", "GB", "JP")),
           "mine_origins": origin_shares("25309040", ("BR", "ZW", "CA", "AU", "NA", "PT", "US", "CN", "NO", "ZA", "MZ")),
           "carb_importers": {per: top(importers.get(("28369100", per), {}), 5) for per in carb},
           "hyd_importers": {per: top(importers.get(("28252000", per), {}), 5) for per in hyd},
           "mine_importers": {per: top(importers.get(("25309040", per), {}), 5) for per in mine}}
    # Russia and the hydroxide line, by month
    ru = {}
    for (line, month, flow), _ in monthly.items():
        if line == "28252000" and flow == "import":
            ru[month] = sum(kg for imp, o, kg, eur in mm.get((line, month), []) if o == "RU")
    res["hyd_russia_monthly"] = dict(sorted(ru.items()))
    res["hyd_russia_by_year"] = {per: origins.get(("28252000", per), {}).get("RU", (0, 0)) for per in YEARS + [NINE]}
    res["carb_russia_by_year"] = {per: origins.get(("28369100", per), {}).get("RU", (0, 0)) for per in YEARS + [NINE]}
    ru_imp = {}
    for (line, month), recs in mm.items():
        if line == "28252000":
            for imp, o, kg, eur in recs:
                if o == "RU":
                    ru_imp[imp] = ru_imp.get(imp, 0) + kg
    res["hyd_russia_importers"] = sorted(ru_imp.items(), key=lambda kv: -kv[1])
    # monthly series of the two chemicals, extra-EU imports and unit value
    res["monthly"] = {line: {m: monthly[(line, m, "import")] for (l, m, f) in sorted(monthly) if l == line and f == "import"}
                      for line in ("28369100", "28252000", "25309040")}
    # hydroxide by member state and origin in Jan-Sep 2026
    hm = {}
    for (line, month), recs in mm.items():
        if line == "28252000" and month.startswith("2026"):
            for imp, o, kg, eur in recs:
                if o != "EXTRA_EU":
                    hm.setdefault(imp, {}).setdefault(o, 0)
                    hm[imp][o] += kg
    res["hyd_2026_member_origin"] = hm
    # low-value shipments under the hydroxide line: member state and origin pairs below EUR 2 a kg, by year
    low = {}
    for (line, month), recs in mm.items():
        if line != "28252000":
            continue
        for imp, o, kg, eur in recs:
            if o == "EXTRA_EU" or not kg:
                continue
            low.setdefault(period_of(month), {}).setdefault((imp, o), [0, 0])
            low[period_of(month)][(imp, o)][0] += kg
            low[period_of(month)][(imp, o)][1] += eur
    res["hyd_low_value"] = {per: {f"{a}-{b}": v for (a, b), v in d.items() if v[0] >= 10000 and v[1] / v[0] < 2.0} for per, d in low.items()}
    # PRODCOM
    pc = {}
    for r in prodcom:
        pc.setdefault((r["code"], r["year"]), {})[r["country"]] = r
    res["prodcom"] = pc
    # Modelled lithium content of 2025 extra-EU imports, one input at a time
    c = content
    k25 = {line: lines[line]["2025"]["kg"] for line in ("28369100", "28252000", "25309040")}
    k26 = {line: lines[line][NINE]["kg"] for line in ("28369100", "28252000", "25309040", "28419040", "28429020")}
    li_grade = {"low": practice["zimbabwe_threshold"]["petalite_lepidolite_li2o_pct"] / 100 * c["Li2O"],
                "high": 6.0 / 100 * c["Li2O"]}
    acc = emb["accumulators"]
    cases = {}
    for case in emb["cases"]:
        share = case["cam_share"] if "cam_share" in case else case["coating_g"] / case["cell_g"]
        cases[case["key"]] = share * c[case["cathode"]]
    res["modelled"] = {
        "carbonate_li_2025": k25["28369100"] * c["Li2CO3"],
        "hydroxide_li_2025": (k25["28252000"] * c["LiOH.H2O"], k25["28252000"] * c["LiOH"]),
        "mineral_li_2025": (k25["25309040"] * li_grade["low"], k25["25309040"] * li_grade["high"]),
        "accumulator_li_share": cases,
        "accumulator_li_2025": {k: acc["kg_extra_eu"] * v for k, v in cases.items()},
        "accumulator_kg_2025": acc["kg_extra_eu"],
        "carbonate_li_2026": k26["28369100"] * c["Li2CO3"],
        "hydroxide_li_2026": (k26["28252000"] * c["LiOH.H2O"], k26["28252000"] * c["LiOH"]),
        "nmc_li_2026": (k26["28419040"] * c["NMC811"], k26["28419040"] * c["NMC111"]),
        "lfp_li_2026": k26["28429020"] * c["LFP"],
        "grade": li_grade}
    m = res["modelled"]
    m["chemicals_li_2025"] = (m["carbonate_li_2025"] + m["hydroxide_li_2025"][0], m["carbonate_li_2025"] + m["hydroxide_li_2025"][1])
    acc_vals = sorted(m["accumulator_li_2025"].values())
    m["accumulator_li_2025_range"] = (acc_vals[0], acc_vals[-1])
    m["ratio_range"] = (acc_vals[0] / m["chemicals_li_2025"][1], acc_vals[-1] / m["chemicals_li_2025"][0])
    # practice: Kwinana output against nameplate
    kw = practice["kwinana"]
    fy = {"FY25": sum(kw["quarters"][q] for q in ("2024-09", "2024-12", "2025-03", "2025-06")),
          "FY26": sum(kw["quarters"][q] for q in ("2025-09", "2025-12", "2026-03", "2026-06"))}
    res["kwinana"] = {"fy": fy, "fy_share": {k: v / kw["nameplate_t"] for k, v in fy.items()},
                      "best_quarter": max(kw["quarters"].items(), key=lambda kv: kv[1]),
                      "best_quarter_share": max(kw["quarters"].values()) / (kw["nameplate_t"] / 4)}
    kem = practice["kemerton"]
    res["kemerton_ratio"] = kem["design_concentrate_t"] / kem["design_hydroxide_t"]
    res["plants"], res["practice"], res["episode"], res["embedded"] = plants, practice, episode, emb
    res["portugal"] = load(DATA / "portugal.json")
    ex = [r for r in read_csv(DATA / "exporters.csv") if r["line"] == "28252000" and r["period"] in ("2025", NINE)]
    res["hyd_exp_nl_cn"] = sum(int(r["kg_to_cn"]) for r in ex if r["exporter"] == "NL") / max(1, sum(int(r["kg_to_cn"]) for r in ex))
    intra = importers.get(("25309040", "2025"), {})
    res["mineral_intra_2025"] = (sum(v[2] for v in intra.values()), sum(v[3] for v in intra.values()))
    res["planned_capacity_t"] = {p["operator"]: p["capacity_t"] for p in plants["plants"] if p["capacity_kind"] == "target" and p["capacity_t"]}
    return res


def period_of(month):
    return month[:4] if month[:4] <= "2025" else NINE


def tn(kg):
    return f"{kg / 1000:,.0f}"


def eurm(eur, places=1):
    return f"{eur / 1e6:,.{places}f}"


def p1(x):
    return f"{100 * x:.1f}%"


def month_name(month):
    names = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
    return f"{names[int(month[5:]) - 1]} {month[:4]}"


def per_label(per):
    return "Jan to Sep 2026" if per == NINE else per


def dest_kg(line, per, code):
    for r in read_csv(DATA / "eu_destinations.csv"):
        if r["line"] == line and r["period"] == per and r["destination"] == code:
            return int(r["kg"])
    return 0


def chart_hydroxide(e):
    """EU-27 imports of lithium oxide and hydroxide from outside the EU, by origin, tonnes, stacked by year."""
    groups = [("RU", "Russia", NAVY), ("CN", "China", AMBER), ("CL", "Chile", TEAL), ("AU", "Australia", "#5b8c85"), ("CH", "Switzerland (low value)", GREY)]
    rows = e["lines"]["28252000"]
    left, plot, h, step = 92, 380, 16, 24
    top = max(r["kg"] for r in rows.values())
    body, y = [], 34
    for per, r in rows.items():
        full = {}
        for code, label, colour in groups:
            full[code] = e["origin_kg"]["28252000"][per].get(code, 0)
        x = left
        body.append(f'<text x="{left - 8}" y="{y + 12}" fill="{INK}" text-anchor="end">{escape(per_label(per))}</text>')
        for code, label, colour in groups:
            w = full[code] / top * plot
            if w <= 0:
                continue
            body.append(bar(x, y, w, h, colour, f"{per_label(per)}: {label} {tn(full[code])} tonnes of {tn(r['kg'])}."))
            x += w
        rest = r["kg"] - sum(full.values())
        body.append(bar(x, y, max(rest, 0) / top * plot, h, RULE, f"{per_label(per)}: other origins {tn(rest)} tonnes."))
        x += max(rest, 0) / top * plot
        body.append(f'<text x="{x + 6:.1f}" y="{y + 12}" fill="{INK}">{tn(r["kg"])} t</text>')
        y += step
    legend = "".join(f'<rect x="{8 + i * 100}" y="4" width="10" height="10" rx="2" fill="{c}"/><text x="{8 + i * 100 + 14}" y="13" fill="{INK}" font-size="11">{escape(l.split(" (")[0])}</text>'
                     for i, (code, l, c) in enumerate(groups))
    return (f'<svg viewBox="0 0 540 {y + 4}" role="img" aria-label="EU imports of lithium oxide and hydroxide from outside the EU by origin, 2019 to September 2026" '
            f'style="{FONT};font-size:12.5px">' + legend + "".join(body) + "</svg>")


def chart_kwinana(practice):
    """Kwinana Train 1 quarterly output against a quarter of its nameplate."""
    kw = practice["kwinana"]
    q = kw["quarters"]
    left, plot, h, step = 70, 400, 13, 18
    cap = kw["nameplate_t"] / 4
    body, y = [], 30
    for quarter, t in q.items():
        w = t / cap * plot
        body.append(f'<text x="{left - 8}" y="{y + 10}" fill="{INK}" text-anchor="end">{quarter}</text>'
                    + bar(left, y, w, h, TEAL, f"Quarter to {quarter}: {t:,} tonnes, {t / cap:.0%} of a quarter of nameplate.")
                    + f'<text x="{left + w + 6:.1f}" y="{y + 10}" fill="{INK}">{t:,}</text>')
        y += step
    body.append(f'<line x1="{left + plot}" y1="22" x2="{left + plot}" y2="{y}" stroke="{NAVY}" stroke-dasharray="4 3"/>'
                f'<text x="{left + plot - 4}" y="16" fill="{NAVY}" text-anchor="end" font-size="11">nameplate, {cap:,.0f} t a quarter</text>')
    return (f'<svg viewBox="0 0 540 {y + 4}" role="img" aria-label="Kwinana lithium hydroxide output by quarter against nameplate" '
            f'style="{FONT};font-size:12px">' + "".join(body) + "</svg>")


def europe_values(e):
    """Text values and table rows for the European sections."""
    L = e["lines"]
    carb, hyd, mine, alk, base = L["28369100"], L["28252000"], L["25309040"], L["28051990"], L["25309000"]
    nmc, lfp = L["28419040"][NINE], L["28429020"][NINE]
    co, ho, mo = e["carb_origins"], e["hyd_origins"], e["mine_origins"]
    m, pr, pl, ep = e["modelled"], e["practice"], e["plants"], e["episode"]["records"]
    imp = {k: dict((c, s) for c, kg, s in v) for k, v in (("carb25", e["carb_importers"]["2025"]), ("carb26", e["carb_importers"][NINE]),
                                                          ("hyd25", e["hyd_importers"]["2025"]), ("hyd26", e["hyd_importers"][NINE]),
                                                          ("min25", e["mine_importers"]["2025"]))}
    v = {}
    # imports table
    rows = []
    for line, label in (("28369100", "Lithium carbonates (2836 91 00)"), ("28252000", "Lithium oxide and hydroxide (2825 20 00)"),
                        ("25309040", "Lithium minerals (2530 90 40, from 2023)"), ("28051990", "Alkali metals other than sodium (2805 19 90)")):
        for per, r in L[line].items():
            if per in ("2019", "2021", "2023", "2025", NINE) or line == "28252000":
                rows.append(row(f"{label}, {per_label(per)}", [tn(r["kg"]), eurm(r["eur"]), f'{r["eur_per_kg"]:.2f}', tn(r["export_kg"]),
                                                               ", ".join(f"{name(c)} {p1(s)}" for c, k, s in r["top_origins"])]))
    v["eu_rows"] = "\n".join(rows)
    # origin shares table for the two chemicals
    orow = []
    for per in YEARS + [NINE]:
        orow.append(row(per_label(per), [p1(co[per]["CL"]), p1(co[per]["AR"]), p1(co[per]["CN"]), p1(ho[per]["RU"]), p1(ho[per]["CN"]), p1(ho[per]["CL"]),
                                          p1(ho[per]["US"]), p1(ho[per]["AU"]), p1(ho[per]["KR"])]))
    v["origin_rows"] = "\n".join(orow)
    # member states
    mrow = []
    for key, label in (("carb25", "Lithium carbonates, 2025"), ("carb26", "Lithium carbonates, Jan to Sep 2026"), ("hyd25", "Lithium oxide and hydroxide, 2025"),
                       ("hyd26", "Lithium oxide and hydroxide, Jan to Sep 2026"), ("min25", "Lithium minerals, 2025")):
        mrow.append(row(label, ["; ".join(f"{name(c)} {p1(s)}" for c, s in list(imp[key].items())[:4])]))
    v["member_rows"] = "\n".join(mrow)
    v.update({
        "carb_t25": tn(carb["2025"]["kg"]), "carb_eur25": eurm(carb["2025"]["eur"]), "hyd_t25": tn(hyd["2025"]["kg"]), "hyd_eur25": eurm(hyd["2025"]["eur"]),
        "carb_cl25": p1(co["2025"]["CL"]), "carb_ar25": p1(co["2025"]["AR"]), "carb_cn25": p1(co["2025"]["CN"]), "carb_us25": p1(co["2025"]["US"]),
        "carb_t19": tn(carb["2019"]["kg"]), "carb_t21": tn(carb["2021"]["kg"]), "carb_t22": tn(carb["2022"]["kg"]), "carb_t23": tn(carb["2023"]["kg"]),
        "carb_t26": tn(carb[NINE]["kg"]), "carb_cl26": p1(co[NINE]["CL"]),
        "hyd_t26": tn(hyd[NINE]["kg"]), "hyd_eur26": eurm(hyd[NINE]["eur"]), "hyd_ratio": f'{hyd[NINE]["kg"] / hyd["2025"]["kg"]:.1f}',
        "hyd_cn26": p1(ho[NINE]["CN"]), "hyd_cl26": p1(ho[NINE]["CL"]), "hyd_kr26": p1(ho[NINE]["KR"]), "hyd_au25": p1(ho["2025"]["AU"]), "hyd_cn25": p1(ho["2025"]["CN"]),
        "hyd_cn24": p1(ho["2024"]["CN"]), "hyd_cn22": p1(ho["2022"]["CN"]), "hyd_au26": p1(ho[NINE]["AU"]),
        "hyd_hu26": p1(imp["hyd26"]["HU"]), "hyd_pl26": p1(imp["hyd26"]["PL"]), "hyd_nl26": p1(imp["hyd26"]["NL"]), "hyd_nl25": p1(imp["hyd25"]["NL"]),
        "carb_nl25": p1(imp["carb25"]["NL"]), "carb_de25": p1(imp["carb25"]["DE"]),
        "hu_cn26_t": tn(e["hyd_2026_member_origin"]["HU"]["CN"]), "pl_kr26_t": tn(e["hyd_2026_member_origin"]["PL"]["KR"]),
        "pl_cl26_t": tn(e["hyd_2026_member_origin"]["PL"]["CL"]), "pl_cn26_t": tn(e["hyd_2026_member_origin"]["PL"]["CN"]),
        "nl_cl26_t": tn(e["hyd_2026_member_origin"]["NL"]["CL"]),
        "uv_carb21": f'{carb["2021"]["eur_per_kg"]:.2f}', "uv_carb23": f'{carb["2023"]["eur_per_kg"]:.2f}', "uv_carb25": f'{carb["2025"]["eur_per_kg"]:.2f}',
        "uv_carb26": f'{carb[NINE]["eur_per_kg"]:.2f}', "uv_hyd23": f'{hyd["2023"]["eur_per_kg"]:.2f}', "uv_hyd25": f'{hyd["2025"]["eur_per_kg"]:.2f}',
        "uv_hyd26": f'{hyd[NINE]["eur_per_kg"]:.2f}',
        # minerals
        "min_t23": tn(mine["2023"]["kg"]), "min_t25": tn(mine["2025"]["kg"]), "min_t26": tn(mine[NINE]["kg"]), "min_au25": p1(mo["2025"]["AU"]),
        "min_be25": p1(imp["min25"]["BE"]), "min_uv23": f'{mine["2023"]["eur_per_kg"]:.2f}', "min_uv25": f'{mine["2025"]["eur_per_kg"]:.2f}',
        "min_uv26": f'{mine[NINE]["eur_per_kg"]:.2f}', "min_eur23": eurm(mine["2023"]["eur"]),
        "base_t22": f'{base["2022"]["kg"] / 1e9:.1f}', "base_ch22": p1(dict((c, s) for c, k, s in base["2022"]["top_origins"])["CH"]),
        "base_uv22": f'{base["2022"]["eur_per_kg"] * 1000:,.0f}',
        "alk_t25": tn(alk["2025"]["kg"]), "alk_uv25": f'{alk["2025"]["eur_per_kg"]:.0f}', "alk_uv22": f'{alk["2022"]["eur_per_kg"]:.0f}',
        "nmc_t": tn(nmc["kg"]), "nmc_cn": p1(nmc["china"]), "lfp_t": tn(lfp["kg"]), "lfp_cn": p1(lfp["china"]),
    })
    # low-value shipments under the hydroxide line
    low = e["hyd_low_value"]
    v.update({"low_t19": tn(low["2019"]["ES-CH"][0]), "low_uv19": f'{low["2019"]["ES-CH"][1] / low["2019"]["ES-CH"][0]:.2f}',
              "low_share19": p1(low["2019"]["ES-CH"][0] / hyd["2019"]["kg"]), "low_t26": tn(low[NINE]["ES-CH"][0]),
              "low_uv26": f'{low[NINE]["ES-CH"][1] / low[NINE]["ES-CH"][0]:.2f}', "low_t21": tn(low["2021"]["ES-CH"][0]),
              "low_share21": p1(low["2021"]["ES-CH"][0] / hyd["2021"]["kg"])})
    # Russia
    ru = e["hyd_russia_by_year"]
    last_ru = max(mth for mth, kg in e["hyd_russia_monthly"].items() if kg >= 1000)
    v.update({"ru_t19": tn(ru["2019"][0]), "ru_t20": tn(ru["2020"][0]), "ru_t22": tn(ru["2022"][0]), "ru_t23": tn(ru["2023"][0]), "ru_t24": tn(ru["2024"][0]),
              "ru_s20": p1(ho["2020"]["RU"]), "ru_s22": p1(ho["2022"]["RU"]), "ru_s19": p1(ho["2019"]["RU"]), "ru_last": month_name(last_ru),
              "ru_imp": ", ".join(f"{name(c)} {tn(k)} t" for c, k in e["hyd_russia_importers"][:4]),
              "rux20": tn(dest_kg("28369100", "2020", "RU")), "rux22": tn(dest_kg("28369100", "2022", "RU")), "rux23": tn(dest_kg("28369100", "2023", "RU")),
              "rux_share20": p1(dest_kg("28369100", "2020", "RU") / carb["2020"]["export_kg"]),
              "cnx24": tn(dest_kg("28252000", "2024", "CN")), "cnx25": tn(dest_kg("28252000", "2025", "CN")), "cnx26": tn(dest_kg("28252000", NINE, "CN"))})
    rrows = []
    for per in YEARS + [NINE]:
        rrows.append(row(per_label(per), [tn(ru[per][0]), p1(ho[per]["RU"]), tn(dest_kg("28369100", per, "RU")), tn(dest_kg("28252000", per, "CN"))]))
    v["russia_rows"] = "\n".join(rrows)
    for key in ("eu_ru_2022", "eu_ru_carbonate", "eu_ru_carbonate_winddown", "eu_ru_export", "eu_ru_2026", "eu_ru_2026_winddown", "zw_2022", "zw_2027_announced",
                "zw_2026_suspension", "zw_quota", "cn_tech", "cn_tech_licence"):
        v["ep_" + key] = escape(ep[key]["quote"], quote=False)
        v["ep_" + key + "_link"] = f'<a href="{escape(ep[key]["url"], quote=True)}">{escape(ep[key]["title"])}</a>' if ep[key]["url"] else escape(ep[key]["title"])
    v["ep_cn_tech_gloss"] = escape(ep["cn_tech"]["gloss"])
    carb_q, new_q = ep["eu_ru_carbonate"]["quote"], ep["eu_ru_2026"]["quote"]
    v["ep_eu_ru_carbonate_short"] = escape(carb_q[carb_q.index("carbonates"):carb_q.index(" \"percarbonates")], quote=False)
    v["ep_eu_ru_2026_entry"] = escape(new_q[new_q.index("ex 2825"):].rstrip("’"), quote=False)
    v["ep_cn_tech_licence_gloss"] = escape(ep["cn_tech_licence"]["gloss"])
    # PRODCOM
    pc = e["prodcom"]

    def pcq(code, year, country="EU27_2020"):
        r = pc.get((code, year), {}).get(country)
        if not r:
            return "no figure"
        if r["quantity_flag"] == "C":
            return "confidential"
        q = float(r["quantity"]) / 1000 if r["quantity"] else 0
        txt = f"{q:,.1f}" if 0 < q < 10 else f"{q:,.0f}"
        if r["quantity_flag"] == "R":
            b = float(r["quantity_base"]) / 1000
            return f"{txt} (rounded, base {b:,.0f})" if b >= 1 else f"{txt} (rounded, base under 1)"
        if r["quantity_flag"] == "E":
            return f"{txt} (estimate)"
        return txt
    prow = []
    for code, ds_years, label in (("20134350", ("2019", "2020", "2021"), "Lithium carbonates (20.13.43.50)"),
                                  ("20134351", ("2022", "2023", "2024", "2025"), "Lithium carbonates, 99.5% or more (20.13.43.51)"),
                                  ("20134352", ("2022", "2023", "2024", "2025"), "Lithium carbonates, below 99.5% (20.13.43.52)"),
                                  ("20121955", ("2019", "2020", "2021", "2022", "2023", "2024"), "Lithium oxide and hydroxide (20.12.19.55)"),
                                  ("20132500", ("2025",), "Lithium oxide and hydroxide (20.13.25.00)")):
        for y in ds_years:
            prow.append(row(f"{label}, {y}", [pcq(code, y), pcq(code, y, "DE")]))
    v["prodcom_rows"] = "\n".join(prow)
    de24 = float(pc[("20134351", "2024")]["DE"]["quantity"])
    v.update({"de_carb24": f"{de24 / 1000:,.0f}", "de_carb24_li": f"{de24 * e['content']['Li2CO3'] / 1e6:,.1f}",
              "de_carb19": f'{float(pc[("20134350", "2019")]["DE"]["quantity"]) / 1000:,.0f}',
              "de_carb20": f'{float(pc[("20134350", "2020")]["DE"]["quantity"]) / 1000:,.0f}'})
    # plants
    prow = []
    for p in pl["plants"]:
        src = "; ".join((f'<a href="{escape(pl["sources"][k]["url"], quote=True)}">' if pl["sources"][k]["url"] else "<span>")
                        + f'{escape(pl["sources"][k]["title"].split(",")[0])}, {escape(pl["sources"][k]["date"])}'
                        + ("</a>" if pl["sources"][k]["url"] else "</span>") for k in p["sources"])
        cells = [escape(p["operator"]), escape(f'{p["place"]} ({p["state"]})'), escape(p["stage"] + "; " + p["product"]),
                 escape(f'{p["status"]} ({p["status_class"]}, {p["status_date"]})'), escape(p["capacity"] + (f' [{p["capacity_kind"]}]' if p["capacity_kind"] else "")),
                 escape(p["output"] or "not published"), escape(p["inputs"] or "not stated"), src]
        prow.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    v["plant_rows"] = "\n".join(prow)
    targets = [p for p in pl["plants"] if p["capacity_kind"] == "target" and p["capacity_t"]]
    v["n_targets"] = str(len(targets))
    v["jadar"] = escape(pl["outside_eu"][0]["status"])
    pt = e["portugal"]
    v.update({"pt_t24": f'{pt["tonnes"]["2024"]:,.0f}', "pt_t23": f'{pt["tonnes"]["2023"]:,.0f}', "pt_t22": f'{pt["tonnes"]["2022"]:,.0f}',
              "pt_v24": f'{pt["thousand_eur"]["2024"] * 1000 / pt["tonnes"]["2024"]:,.0f}', "pt_li24": f'{pt["usgs_li_t"]["2024"]:,}',
              "pt_li25": f'{pt["usgs_li_t"]["2025"]:,}', "q_pt_ceramics": escape(pt["usgs_quote"]["text"], quote=False),
              "src_dgeg": f'<a href="{escape(pt["source"]["url"], quote=True)}">{escape(pt["source"]["title"])}, {escape(pt["source"]["date"])}</a>.',
              "min_intra_t25": tn(e["mineral_intra_2025"][0]), "min_intra_uv25": f'{e["mineral_intra_2025"][1] / e["mineral_intra_2025"][0]:.2f}',
              "pc_hyd25": f'{float(e["prodcom"][("20132500", "2025")]["EU27_2020"]["quantity"]) / 1000:,.0f}'})
    eurostat = {"comext": ("Eurostat, Comext database DS-045409 (EU trade since 1988 by CN8), monthly, data stamp 13 November 2026", "https://ec.europa.eu/eurostat/comext/newxtweb/"),
                "cn": ("Eurostat, Combined Nomenclature texts with validity dates (CN.txt), read 13 December 2026", "https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_METADATA/CLASSIFICATIONS_AND_RELATIONS/CLASSIFICATIONS/ENGLISH/CN.txt"),
                "prodcom": ("Eurostat, PRODCOM DS-059358 (to 2024, update 20 October 2026) and DS-059367 (2025, update 27 November 2026)", "https://ec.europa.eu/eurostat/web/prodcom")}
    for k, (title, url) in eurostat.items():
        v["src_" + k] = f'<a href="{escape(url, quote=True)}">{escape(title)}</a>.'
    refs = [f'    <li><a href="{escape(url, quote=True)}">{escape(title)}</a></li>' for title, url in eurostat.values()]
    seen = set()
    for block in (pt["source"],):
        refs.append(f'    <li><a href="{escape(block["url"], quote=True)}">{escape(block["title"])}</a> · {escape(block["date"])}</li>')
    for srcs in (pl["sources"], pr["sources"], e["embedded"]["sources"]):
        for k, s in srcs.items():
            if s["url"] in seen:
                continue
            seen.add(s["url"])
            link = f'<a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a>' if s["url"] else escape(s["title"])
            refs.append(f'    <li>{link} · {escape(s["date"])}</li>')
    for k, rec in e["episode"]["records"].items():
        if rec["url"] and rec["url"] not in seen:
            seen.add(rec["url"])
            refs.append(f'    <li><a href="{escape(rec["url"], quote=True)}">{escape(rec["title"])}</a> · {escape(rec["date"])}</li>')
    v["references_new"] = "\n".join(refs)
    # practice
    kw, kem = pr["kwinana"], pr["kemerton"]
    conc = pr["concentrate"]
    crow = [row(f'{c["producer"]}: {c["what"]}', [f'{c["low"]:g} to {c["high"]:g}', escape(c["class"])]) for c in conc]
    crow.append(row("USGS yearbook 2022, Australian spodumene concentrate: lithium content / gross weight, expressed as Li2O",
                    [f'{e["spod_li_grade"] / e["content"]["Li2O"] * 100:.1f}', "official statistic"]))
    crow.append(row("Zimbabwe, minimum lithia content for exportable concentrate (spodumene; petalite and lepidolite)",
                    [f'{pr["zimbabwe_threshold"]["spodumene_li2o_pct"]:g}; {pr["zimbabwe_threshold"]["petalite_lepidolite_li2o_pct"]:g}', "official text (press reproduction)"]))
    v["conc_rows"] = "\n".join(crow)
    ks = e["kwinana"]
    v.update({"kw_fy26": f'{kw["fy26_t"]:,}', "kw_fy26_share": pct(kw["fy26_t"] / kw["nameplate_t"]), "kw_np": f'{kw["nameplate_t"]:,}',
              "kw_best": f'{ks["best_quarter"][1]:,}', "kw_best_q": month_name(ks["best_quarter"][0]), "kw_best_share": pct(ks["best_quarter_share"]),
              "kw_sep26": f'{kw["quarters"]["2026-09"]:,}', "kw_q_ret": escape(kw["events"][2]["quote"], quote=False),
              "kw_q_lhp2": escape(kw["events"][0]["quote"], quote=False), "kw_q_jun26": escape(kw["events"][3]["quote"], quote=False),
              "kem_ratio": f'{e["kemerton_ratio"]:.0f}', "kem_q_design": escape(kem["design_quote"], quote=False), "kem_q_design2": escape(kem["design_quote_2"], quote=False),
              "kem_q_2024": escape(kem["events"][0]["quote"], quote=False), "kem_q_2026": escape(kem["events"][1]["quote"], quote=False),
              "kem_q_no": escape(kem["events"][2]["quote"], quote=False),
              "chart_kwinana": chart_kwinana(pr), "chart_hydroxide": chart_hydroxide(e)})
    links = {}
    for block in (pr["sources"], pl["sources"]):
        for k, s in block.items():
            links[k] = f'<a href="{escape(s["url"], quote=True)}">{escape(s["title"])}, {escape(s["date"])}</a>.'
    v.update({"src_" + k: s for k, s in links.items()})
    # content factors and the Modelled lithium
    c = e["content"]
    v.update({"c_carb": p1(c["Li2CO3"]), "c_lioh": p1(c["LiOH"]), "c_liohh2o": p1(c["LiOH.H2O"]), "c_li2o": p1(c["Li2O"]), "c_nmc811": p1(c["NMC811"]),
              "c_nmc111": p1(c["NMC111"]), "c_lfp": p1(c["LFP"]),
              "g_low": p1(m["grade"]["low"]), "g_high": p1(m["grade"]["high"])})
    acc = m["accumulator_li_2025"]
    v.update({"m_carb25": f'{m["carbonate_li_2025"] / 1e6:,.2f}', "m_hyd25_lo": f'{m["hydroxide_li_2025"][0] / 1e6:,.2f}', "m_hyd25_hi": f'{m["hydroxide_li_2025"][1] / 1e6:,.2f}',
              "m_chem25_lo": f'{m["chemicals_li_2025"][0] / 1e6:,.1f}', "m_chem25_hi": f'{m["chemicals_li_2025"][1] / 1e6:,.1f}',
              "m_min25_lo": f'{m["mineral_li_2025"][0] / 1e6:,.2f}', "m_min25_hi": f'{m["mineral_li_2025"][1] / 1e6:,.2f}',
              "m_acc_t": tn(m["accumulator_kg_2025"]), "m_acc_lfp": f'{acc["lfp_pack"] / 1e6:,.1f}', "m_acc_nmc": f'{acc["nmc811_pack"] / 1e6:,.1f}',
              "m_acc_cell": f'{acc["nmc_cell"] / 1e6:,.1f}', "s_acc_lfp": p1(m["accumulator_li_share"]["lfp_pack"]), "s_acc_nmc": p1(m["accumulator_li_share"]["nmc811_pack"]),
              "s_acc_cell": p1(m["accumulator_li_share"]["nmc_cell"]),
              "m_ratio_lo": f'{m["ratio_range"][0]:.0f}', "m_ratio_hi": f'{m["ratio_range"][1]:.0f}',
              "m_nmc26": f'{m["nmc_li_2026"][0] / 1e6:,.1f}', "m_chem26_lo": f'{(m["carbonate_li_2026"] + m["hydroxide_li_2026"][0]) / 1e6:,.1f}',
              "m_chem26_hi": f'{(m["carbonate_li_2026"] + m["hydroxide_li_2026"][1]) / 1e6:,.1f}', "m_lfp26": f'{m["lfp_li_2026"] / 1e3:,.0f}'})
    return v


def europe_checks(e):
    """Each sentence of the European sections that states a result in words, against the data."""
    L, co, ho, mo = e["lines"], e["carb_origins"], e["hyd_origins"], e["mine_origins"]
    carb, hyd, mine = L["28369100"], L["28252000"], L["25309040"]
    m, ru = e["modelled"], e["hyd_russia_by_year"]
    first = lambda r: r["top_origins"][0][0]
    imp = lambda key, per: e[key][per][0][0]
    checks = [
        (all(first(carb[p]) == "CL" for p in carb), "Chile is no longer the leading origin of EU carbonate imports in every year"),
        (carb["2025"]["kg"] < carb["2024"]["kg"] and carb["2023"]["kg"] < carb["2022"]["kg"], "the carbonate import tonnages no longer fall in 2023 and 2025"),
        (first(hyd[NINE]) == "CN" and first(hyd["2025"]) == "AU" and hyd[NINE]["kg"] > 2.5 * hyd["2025"]["kg"], "the 2025 and 2026 hydroxide readings have changed"),
        (imp("hyd_importers", NINE) == "HU" and e["hyd_2026_member_origin"]["HU"]["CN"] > 0.9 * sum(e["hyd_2026_member_origin"]["HU"].values()),
         "Hungary is no longer the leading declarant of 2026 hydroxide imports, almost all from China"),
        (imp("carb_importers", "2025") == "NL" and imp("hyd_importers", "2025") == "NL", "the Netherlands no longer declares most carbonate and hydroxide in 2025"),
        ([first(hyd[p]) for p in YEARS + [NINE]] == ["CH", "RU", "CH", "RU", "CN", "CN", "AU", "CN"], "the sequence of leading hydroxide origins has changed"),
        (carb["2025"]["kg"] < carb["2021"]["kg"], "carbonate imports in 2025 are no longer below 2021"),
        (all(mo[p]["ZW"] < 0.01 for p in mine), "EU imports of Zimbabwean lithium minerals are no longer negligible"),
        (dest_kg("28252000", "2025", "CN") > 0 and e["hyd_exp_nl_cn"] > 0.5, "the Netherlands no longer declares most hydroxide exports to China"),
        (hyd[NINE]["eur_per_kg"] > hyd["2025"]["eur_per_kg"], "the 2026 hydroxide value per kilogram no longer rose"),
        (abs(e["portugal"]["thousand_eur"]["2024"] * 1000 / e["portugal"]["tonnes"]["2024"] - 14) < 1, "the Portuguese value per tonne is no longer about EUR 14"),
        (all(mo[p]["AU"] > 0.9 for p in mine) and all(imp("mine_importers", p) == "BE" for p in mine), "the lithium-mineral line is no longer Australian and Belgian"),
        (mine[NINE]["eur_per_kg"] < 0.4 * mine["2023"]["eur_per_kg"], "the value per kilogram of the lithium-mineral line no longer fell by more than half"),
        (carb["2023"]["eur_per_kg"] > 4 * carb["2021"]["eur_per_kg"] and carb["2025"]["eur_per_kg"] < 0.4 * carb["2023"]["eur_per_kg"], "the carbonate unit-value path has changed"),
        (ho["2020"]["RU"] == max(ho["2020"].values()) and first(hyd["2022"]) == "RU", "Russia was no longer the leading hydroxide origin in 2020 and 2022"),
        (ru["2025"][0] < 1000 and ru[NINE][0] < 1000 and ru["2024"][0] < 100000 and ru["2023"][0] < 0.3 * ru["2022"][0], "the fall of Russian hydroxide no longer reads as stated"),
        (max(mth for mth, kg in e["hyd_russia_monthly"].items() if kg >= 1000) < "2026-04", "Russian hydroxide reached the EU after the April 2026 ban"),
        (dest_kg("28369100", "2020", "RU") > 0.7 * carb["2020"]["export_kg"] and dest_kg("28369100", "2024", "RU") < 1000, "carbonate exports to Russia no longer read as stated"),
        (dest_kg("28252000", "2025", "CN") > 0.5 * hyd["2025"]["export_kg"], "China is no longer the main destination of EU hydroxide exports in 2025"),
        ("ES-CH" in e["hyd_low_value"]["2019"] and all("ES-CH" in e["hyd_low_value"][p] for p in YEARS + [NINE]), "the low-value Swiss shipments into Spain no longer appear every year"),
        (0.35 < e["hyd_low_value"]["2019"]["ES-CH"][0] / hyd["2019"]["kg"] < 0.42, "the Swiss share of the 2019 hydroxide line is no longer about 39%"),
        (m["ratio_range"][0] > 5, "lithium in imported accumulators is no longer several times that in imported chemicals"),
        (m["nmc_li_2026"][0] > 0.7 * (m["carbonate_li_2026"] + m["hydroxide_li_2026"][0]), "lithium in NMC imports is no longer comparable to that in chemicals"),
        (0.36 <= e["kwinana"]["fy_share"]["FY26"] < 0.375 and e["practice"]["kwinana"]["fy26_t"] == e["kwinana"]["fy"]["FY26"], "Kwinana's FY26 output no longer reads 37% of nameplate"),
        (0.5 <= e["kwinana"]["best_quarter_share"] < 0.52, "Kwinana's best quarter no longer reads 51%"),
        (all(p["output"] in ("", "none") or "no " in p["output"] or "samples" in p["output"] or p["state"] == "PT"
             for p in e["plants"]["plants"] if p["stage"] in ("refinery", "brine extraction and refinery", "brine extraction and refinery, demonstration")),
         "a European refinery now publishes an output tonnage"),
    ]
    pc = e["prodcom"]
    checks += [
        (pc[("20121955", "2024")]["EU27_2020"]["quantity"] in ("0", "0.0") and "DE" not in pc.get(("20132500", "2025"), {}), "PRODCOM now records German lithium hydroxide"),
        (pc[("20134351", "2024")]["DE"]["quantity"] == pc[("20134352", "2024")]["DE"]["quantity"], "the two PRODCOM purity codes no longer carry the same German 2024 figure"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("lithium page (Europe) no longer matches the data: " + message)


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="2" fill="{fill}"><title>{escape(title)}</title></rect>'


def chart_history(history, sources):
    """Shares of world output by lithium content, one stacked bar per year shown."""
    left, plot, h, step = 52, 400, 16, 22
    colours = {"Australia": NAVY, "Chile": TEAL, "China": AMBER, "Zimbabwe": GREY}
    body, y = [], 30
    for year in sorted(history, key=int):
        shares = history[year]
        x = left
        body.append(f'<text x="{left - 8}" y="{y + 12}" fill="{INK}" text-anchor="end">{year}{"e" if year == "2025" else ""}</text>')
        for c in ("Australia", "Chile", "China", "Zimbabwe"):
            w = shares[c] * plot
            if w <= 0:
                continue
            body.append(bar(x, y, w, h, colours[c], f"{year}: {c} {shares[c]:.0%} of world output by lithium content."))
            if w > 26:
                body.append(f'<text x="{x + w / 2:.1f}" y="{y + 12}" fill="#ffffff" text-anchor="middle" font-size="11">{shares[c]:.0%}</text>')
            x += w
        rest = 1 - sum(shares[c] for c in colours)
        body.append(bar(x, y, rest * plot, h, RULE, f"{year}: other countries {rest:.0%}."))
        y += step
    legend = "".join(f'<rect x="{left + i * 100}" y="4" width="10" height="10" rx="2" fill="{colours[c]}"/>'
                     f'<text x="{left + i * 100 + 15}" y="13" fill="{INK}">{c}</text>' for i, c in enumerate(colours))
    legend += f'<rect x="{left + 400}" y="4" width="10" height="10" rx="2" fill="{RULE}"/><text x="{left + 415}" y="13" fill="{INK}">other</text>'
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Shares of world lithium output by lithium content, selected years 2003 to 2025" '
            f'style="{FONT};font-size:12.5px">' + legend + "".join(body) + "</svg>")


def chart_stages(r):
    """Australia, Chile and China at four stages in 2024; each bar is a share of a different total."""
    m, chem, carb, hyd = r["mine"]["share_2024"], r["refining"]["chemicals_share"]["2024"], r["trade_by_weight"]["carbonate"], r["trade_by_weight"]["hydroxide"]
    stages = [("Output from mines and brines", "lithium content, USGS", {c: m.get(c, 0.0) for c in ("Australia", "Chile", "China")}),
              ("Lithium chemical output", "lithium content, IEA estimate", {c: chem.get(c, 0.0) for c in ("Australia", "Chile", "China")}),
              ("Lithium carbonate exports", "gross weight, BACI", {c: carb["exporter_shares"][c] for c in ("Australia", "Chile", "China")}),
              ("Lithium hydroxide exports", "gross weight, BACI", {c: hyd["exporter_shares"][c] for c in ("Australia", "Chile", "China")})]
    colours = {"Australia": NAVY, "Chile": TEAL, "China": AMBER}
    left, plot, h = 90, 340, 13
    body, y = [], 30
    for name, basis, vals in stages:
        body.append(f'<text x="0" y="{y + 10}" fill="{INK}" font-weight="600">{escape(name)}</text>'
                    f'<text x="0" y="{y + 25}" fill="{MUT}" font-size="11">{escape(basis)}</text>')
        y += 32
        for c in ("Australia", "Chile", "China"):
            v = vals[c]
            w = v * plot
            body.append(f'<text x="{left - 8}" y="{y + 10}" fill="{INK}" text-anchor="end">{c}</text>'
                        + bar(left, y, w, h, colours[c], f"{c}, {name.lower()} in 2024 ({basis}): {pct_cell(v)}.")
                        + f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 10}" fill="{INK}">{pct_cell(v)}</text>')
            y += h + 4
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Shares of Australia, Chile and China at four stages of the lithium chain in 2024" '
            f'style="{FONT};font-size:12.5px">' + "".join(body) + "</svg>")


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


LABELS = {"mcs2026": "USGS, lithium, 2026 edition", "mcs2025": "USGS, lithium, 2025 edition", "mcs2020": "USGS, lithium, 2020 edition",
          "mcs2018": "USGS, lithium, 2018 edition", "mcs2014": "USGS, lithium, 2014 edition", "mcs2010": "USGS, lithium, 2010 edition",
          "mcs2005": "USGS, lithium, 2005 edition", "myb2022": "USGS Minerals Yearbook 2022, lithium", "iea2026": "IEA, Global Critical Minerals Outlook 2026",
          "iea2025": "IEA, Global Critical Minerals Outlook 2025", "wa_profile": "Government of Western Australia, June 2026",
          "wco_ch25": "WCO, HS 2017, Chapter 25", "wco_ch26": "WCO, HS 2017, Chapter 26", "wco_ch28": "WCO, HS 2017, Chapter 28",
          "battery_study": "Battery manufacturing, evidence release", "baci": "CEPII BACI V202601"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    mp, fig, us, pr = inputs["mine_production"], inputs["iea_figures"], inputs["usgs"], inputs["products_2022"]
    m24, m25 = r["mine"]["share_2024"], r["mine"]["share_2025"]
    hist, ref, trade, bk = r["history"], r["refining"], r["trade_by_weight"], r["basket"]
    carb, hyd, bsk = trade["carbonate"], trade["hydroxide"], trade["basket"]
    year, base = r["trade_year"], r["base_year"]
    iea = inputs["iea_supply"]

    history_rows = [row(f'{y}{" (estimate)" if y == "2025" else ""}', [pct(hist[y][c]) for c in HIST_COUNTRIES] + [LABELS[r["history_sources"][y]].replace("USGS, lithium, ", "")])
                    for y in sorted(hist, key=int)]
    product_rows = [row(name, [f'{v["gross"]:,}', f'{v["li"]:,}', f'{v["lce"]:,}']) for name, v in pr["rows"].items()]
    product_rows.append(row("World total (United States excluded)", [f'{pr["world"]["gross"]:,}', f'{pr["world"]["li"]:,}', f'{pr["world"]["lce"]:,}']))
    chem_rows = []
    for c in ("China", "Chile", "Argentina", "Australia", "United States", "Germany", "Rest of world"):
        chem_rows.append(row(c, [iea["2024"]["chemicals"].get(c, 0), pct(ref["chemicals_share"]["2024"].get(c, 0.0)),
                                 iea["2025"]["chemicals"].get(c, 0), pct(ref["chemicals_share"]["2025"].get(c, 0.0))]))
    chem_rows.append(row("World", [iea["2024"]["chemicals_world"], "100%", iea["2025"]["chemicals_world"], "100%"]))
    producer_rows = []
    fe = mp["first_estimate_2024"]
    for c in ("Australia", "Chile", "China", "Zimbabwe", "Argentina", "Brazil", "Canada", "Mali"):
        producer_rows.append(row(c, [f'{fe["rows"].get(c, 0):,}', f'{mp["rows_2024"][c]:,}', pct_cell(m24[c]), f'{mp["rows_2025"][c]:,}', pct_cell(m25[c])]))
    producer_rows.append(row("Namibia", [f'{fe["rows"]["Namibia"]:,}', "not listed", "", "not listed", ""]))
    producer_rows.append(row("World total, United States excluded", [f'{fe["world"]:,}', f'{mp["world_2024"]:,}', "100%", f'{mp["world_2025"]:,}', "100%"]))

    def exposure_cell(t, market):
        m = t["markets"][market]
        if m["tonnes"] < SMALL:
            return f'{m["tonnes"]:,} t only'
        text = "own exporter" if m["from_world_leader"] is None else pct_cell(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = []
    for k in ("carbonate", "hydroxide"):
        t = trade[k]
        exposure_rows.append(row(f'{t["label"]}, {year}', [kt(t["world_tonnes"]), f'{t["leader"]} {pct(t["leader_share"])}'] + [exposure_cell(t, m) for m in MARKETS]))
        old = {"markets": {m: {"tonnes": t["markets"][m]["tonnes_base_year"], "from_world_leader": None if t["markets"][m]["from_world_leader"] is None else t["markets"][m]["from_world_leader_base_year"],
                               "largest_supplier": t["leader"], "largest_supplier_share": 0} for m in MARKETS}, "leader": t["leader"]}
        exposure_rows.append(row(f'{t["label"]}, {base}', [kt(t["world_tonnes_base_year"]), f'{t["leader_base_year"]} {pct(t["leader_share_base_year"])}']
                                 + [exposure_cell(old, m) for m in MARKETS]))
    basket_rows = []
    for y in sorted(bk["australia_exports_t"]):
        usgs = pr["australia_spodumene_gross"].get(str(y))
        basket_rows.append(row(y, [kt(bk["australia_exports_t"][y]), kt(usgs) if usgs else "not read", pct(bk["australia_to_china"][y]),
                                   f'{bk["australia_unit_value"][y]:,.0f}', kt(bk["zimbabwe_exports_t"][y]), pct(bk["zimbabwe_to_china"][y]) if bk["zimbabwe_exports_t"][y] else "–"]))
    tr = load(TRADE)
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(r["value_year"])][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    an = r["hydroxide_anomalies"]
    price = us["price_battery_carbonate_real_usd_per_t"]
    res = mp["reserves"]
    cc = pr["china_chemicals_2022_bmi"]
    d25 = fig["demand_kt_li"]["2025"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base, "value_year": r["value_year"],
        "chart_history": chart_history(hist, r["history_sources"]), "chart_stages": chart_stages(r),
        "history_rows": "\n".join(history_rows), "product_rows": "\n".join(product_rows), "chem_rows": "\n".join(chem_rows),
        "producer_rows": "\n".join(producer_rows), "exposure_rows": "\n".join(exposure_rows), "basket_rows": "\n".join(basket_rows),
        "trade_rows": "\n".join(trade_rows),
        # mine output
        "au24": pct(m24["Australia"]), "cl24": pct(m24["Chile"]), "cn24": pct(m24["China"]), "zw24": pct(m24["Zimbabwe"]), "ar24": pct(m24["Argentina"]),
        "au25": pct(m25["Australia"]), "cl25": pct(m25["Chile"]), "cn25": pct(m25["China"]), "zw25": pct(m25["Zimbabwe"]), "ar25": pct(m25["Argentina"]),
        "top3_24": pct(r["mine"]["top3_2024"]), "top3_25": pct(r["mine"]["top3_2025"]),
        "world24": f'{mp["world_2024"]:,}', "world25": f'{mp["world_2025"]:,}', "world_fe": f'{fe["world"]:,}', "growth25": pct(r["mine"]["growth_2025"]),
        "au24_t": f'{mp["rows_2024"]["Australia"]:,}', "au_fe_t": f'{fe["rows"]["Australia"]:,}', "revision": pct(-r["mine"]["world_revision_2024"], 1),
        "au_fe": pct(r["mine"]["first_estimate_australia_2024"]),
        "h03_cl": pct(hist["2003"]["Chile"]), "h03_au": pct(hist["2003"]["Australia"]), "h16_cl": pct(hist["2016"]["Chile"]), "h16_au": pct(hist["2016"]["Australia"]),
        "h18_au": pct(hist["2018"]["Australia"]), "first18": pct(r["first_published_share"]["2018"]), "first17": pct(r["first_published_share"]["2017_estimate"]),
        "h22_zw": pct(hist["2022"]["Zimbabwe"]), "h21_au": pct(hist["2021"]["Australia"]),
        # products and units
        "au_gross": pct(r["products_2022"]["australia_gross_share"]), "au_li": pct(r["products_2022"]["australia_li_share"]),
        "spod_grade": pct(r["products_2022"]["spodumene_li_grade"], 1), "lce_factor": f'{r["products_2022"]["lce_per_li"]:.2f}',
        "carb_li": pct(r["products_2022"]["carbonate_li"], 1),
        "au_spod_t": mt(pr["rows"]["Australia, spodumene concentrate"]["gross"], 2), "au_spod_li": f'{pr["rows"]["Australia, spodumene concentrate"]["li"]:,}',
        "cn_carb_t": kt(cc["carbonate_t"]), "cn_carb_spod": pct(r["products_2022"]["china_carbonate_from_spodumene"]),
        "cn_hyd_t": kt(cc["hydroxide_t"]), "cn_hyd_spod": pct(r["products_2022"]["china_hydroxide_from_spodumene"]),
        "cn_dom_lce": kt(cc["domestic_raw_lce_t"]), "cn_dom_brine": pct(cc["domestic_brine_share"]), "cn_dom_lepid": pct(cc["domestic_lepidolite_share"]),
        "cn_dom_spod": pct(cc["domestic_spodumene_share"]),
        # refining
        "chem_cn24": pct(ref["chemicals_share"]["2024"]["China"]), "chem_cn25": pct(ref["chemicals_share"]["2025"]["China"]),
        "chem_cl24": pct(ref["chemicals_share"]["2024"]["Chile"]), "chem_ar24": pct(ref["chemicals_share"]["2024"]["Argentina"]),
        "chem_au24": pct(ref["chemicals_share"]["2024"]["Australia"]), "chem_au25": pct(ref["chemicals_share"]["2025"]["Australia"]),
        "chem_cn21": pct(ref["china_chem_2021"]), "chem_top3_25": pct(ref["top3_chem_2025"]),
        "chem_world24": iea["2024"]["chemicals_world"], "chem_world25": iea["2025"]["chemicals_world"], "chem_cn24_kt": iea["2024"]["chemicals"]["China"],
        "chem_cn25_kt": iea["2025"]["chemicals"]["China"],
        "raw_cn24": pct(ref["raw_share"]["2024"]["China"]), "raw_au24": pct(ref["raw_share"]["2024"]["Australia"]), "raw_au25": pct(ref["raw_share"]["2025"]["Australia"]),
        "raw_world24": iea["2024"]["raw_world"], "raw_world25": iea["2025"]["raw_world"], "raw_au25_kt": iea["2025"]["raw"]["Australia"],
        "raw_cn25_kt": iea["2025"]["raw"]["China"], "raw_cn24_kt": iea["2024"]["raw"]["China"],
        "gap24": ref["china_gap_kt"]["2024"], "gap25": ref["china_gap_kt"]["2025"], "gap25_share": pct(ref["china_gap_over_world_raw"]["2025"]),
        "iea_text24": pct(fig["china_refining_share_text_2024"]), "iea_text25": pct(fig["china_refining_share_text_2025"]),
        "iea_table25": pct(fig["china_refining_share_export_table_2025"]), "iea_zw25": pct(fig["zimbabwe_mining_share_export_table_2025"]),
        "iea_2035": pct(inputs["iea_supply"]["base_case_2035_china_share"]), "iea_recycling": pct(fig["recycling_share_of_supply_2025"]),
        "iea_africa": pct(fig["africa_share_of_supply_2025"]), "huayou": f'{fig["huayou_zimbabwe_capacity_kt"]:g}',
        # trade
        "carb_world": kt(carb["world_tonnes"]), "carb_world_base": kt(carb["world_tonnes_base_year"]), "carb_cl": pct(carb["leader_share"]),
        "carb_cl_base": pct(carb["leader_share_base_year"]), "carb_ar": pct(carb["exporter_shares"]["Argentina"]),
        "carb_cn_x": pct(carb["exporter_shares"]["China"], 1), "carb_cn_x_base": pct(carb["exporter_shares_base_year"]["China"]),
        "carb_cn_m": pct(carb["importer_shares"]["China"]), "carb_cn_m_base": pct(carb["importer_shares_base_year"]["China"]),
        "carb_kr_m_base": pct(carb["importer_shares_base_year"]["South Korea"]),
        "cl_to_cn": pct(dict(carb["destinations"]["Chile"])["China"]), "ar_to_cn": pct(dict(carb["destinations"]["Argentina"])["China"]),
        "cl_to_cn_base": pct(dict(carb["destinations_base_year"]["Chile"])["China"]),
        "us_carb_cl": pct(carb["markets"]["United States"]["share_from"]["Chile"]), "us_carb_ar": pct(carb["markets"]["United States"]["share_from"]["Argentina"]),
        "eu_carb_cl": pct(carb["markets"]["European Union"]["share_from"]["Chile"]), "in_carb_t": f'{carb["markets"]["India"]["tonnes"]:,}',
        "hyd_world": kt(hyd["world_tonnes"]), "hyd_world_base": kt(hyd["world_tonnes_base_year"]), "hyd_cn": pct(hyd["leader_share"]),
        "hyd_cn_v": pct(hyd["value_share"]["China"]), "hyd_cn_base": pct(hyd["leader_share_base_year"]), "hyd_cl": pct(hyd["exporter_shares"]["Chile"]),
        "hyd_kr_m": pct(hyd["importer_shares"]["South Korea"]), "hyd_jp_m": pct(hyd["importer_shares"]["Japan"]),
        "cn_hyd_kr": pct(dict(hyd["destinations"]["China"])["South Korea"]), "cn_hyd_jp": pct(dict(hyd["destinations"]["China"])["Japan"]),
        "kr_hyd_cn": pct(hyd["markets"]["South Korea"]["from_world_leader"]), "jp_hyd_cn": pct(hyd["markets"]["Japan"]["from_world_leader"]),
        "kr_hyd_cn_base": pct(hyd["markets"]["South Korea"]["from_world_leader_base_year"]), "jp_hyd_cn_base": pct(hyd["markets"]["Japan"]["from_world_leader_base_year"]),
        "kr_hyd_cl": pct(hyd["markets"]["South Korea"]["share_from"]["Chile"]),
        "eu_hyd_cl": pct(hyd["markets"]["European Union"]["share_from"]["Chile"]), "eu_hyd_cn": pct(hyd["markets"]["European Union"]["share_from"]["China"]),
        "eu_hyd_t": f'{hyd["markets"]["European Union"]["tonnes"]:,}', "us_hyd_t": f'{hyd["markets"]["United States"]["tonnes"]:,}',
        "in_hyd_t": f'{hyd["markets"]["India"]["tonnes"]:,}', "au_hyd_x": pct(hyd["exporter_shares"]["Australia"], 1),
        "cheap_names": " and ".join(an["cheap_hydroxide_exporters"]), "cheap_t": f'{an["cheap_tonnes"]:,}', "cheap_share": pct(an["cheap_share_of_code"]),
        "cheap_uv": " and ".join(f'USD {v:,.0f}' for v in an["cheap_unit_values"].values()), "cn_hyd_uv": f'{hyd["unit_value_usd_per_t"]["China"]:,.0f}',
        "cn_hyd_m_t": f'{an["china_hydroxide_imports_t"]:,}', "cn_hyd_m_cheap": pct(an["china_hydroxide_imports_from_cheap"]),
        "bsk_world": mt(bsk["world_tonnes"]), "bsk_au": pct(bsk["leader_share"]), "bsk_au_v": pct(bk["australia_value_share"]),
        "bsk_au_t": mt(bk["australia_exports_t"][year], 2), "bsk_au_cn": pct(bk["australia_to_china"][year]),
        "bsk_zw_t": mt(bk["zimbabwe_exports_t"][year], 2), "bsk_zw_t22": kt(bk["zimbabwe_exports_t"][2022]), "bsk_zw_cn": pct(bk["zimbabwe_to_china"][year]),
        "bsk_cn_m": pct(bk["china_share_of_imports"]), "bsk_cn_m_t": mt(bk["china_imports_t"]), "bsk_cn_au": pct(bk["china_from"]["Australia"]),
        "bsk_cn_zw": pct(bk["china_from"]["Zimbabwe"]), "bsk_cn_za": pct(bk["china_from_south_africa"]),
        "bsk_uv23": f'{bk["australia_unit_value"][2023]:,.0f}', "bsk_uv24": f'{bk["australia_unit_value"][2024]:,.0f}',
        "cl_li_exp": kt(r["chile_modelled"]["li_in_exports_t"], 1), "cl_li_out": f'{mp["rows_2024"]["Chile"]:,}',
        "cl_li_ratio": pct(r["chile_modelled"]["li_in_exports_over_output_2024"]), "cl_carb_x_t": kt(r["chile_modelled"]["carbonate_exports_t"]),
        # uses, prices, reserves, US
        "use_batt": pct(us["global_end_use_2025"]["Batteries"]), "use_glass": pct(us["global_end_use_2025"]["Ceramics and glass"]),
        "use_grease": pct(us["global_end_use_2025"]["Lubricating greases"]),
        "cons24": f'{us["world_consumption_t"]["2024"]:,}', "cons25": f'{us["world_consumption_t"]["2025"]:,}',
        "iea_dem25": d25["total"], "iea_ev25": d25["electric_vehicles"], "iea_st25": d25["battery_storage"], "iea_batt25": pct(r["demand"]["battery_share_2025_iea"]),
        "price22": f'{price["2022"]:,}', "price24": f'{price["2024"]:,}', "price25": f'{price["2025"]:,}', "price_fall": pct(-r["demand"]["price_fall_2022_2025"]),
        "spod_jan": us["spodumene_price_usd_per_t_2025"]["January"], "spod_nov": us["spodumene_price_usd_per_t_2025"]["November"],
        "iea_peak": f'{fig["price_peak_2022_usd_per_t_lce"]:,}', "iea_2026": f'{fig["price_early_2026_usd_per_t_lce"]:,}',
        "us_cl": pct(us["us_import_sources_2021_24"]["Chile"]), "us_ar": pct(us["us_import_sources_2021_24"]["Argentina"]),
        "us_nir": us["us_net_import_reliance"]["2025"].lstrip(">"), "au25_t": f'{mp["rows_2025"]["Australia"]:,}', "us_imp25": f'{us["us_imports_t"]["2025"]:,}',
        "res_world": mt(res["world"], 0), "res_cl": mt(res["rows"]["Chile"], 1), "res_au": mt(res["rows"]["Australia"], 1), "res_au_jorc": mt(res["australia_jorc"], 1),
        "res_cn": mt(res["rows"]["China"], 1), "res_ar": mt(res["rows"]["Argentina"], 1), "res_us": mt(res["rows"]["United States"], 1),
        "res_cl_share": pct(r["mine"]["reserves_share"]["Chile"]), "res_tri": pct(r["mine"]["triangle_reserves_share"]),
        "out_tri25": pct(r["mine"]["triangle_output_share_2025"]), "res_bo": mt(mp["resources_bolivia_t"], 0), "res_world_resources": mt(mp["resources_world_t"], 0),
        "wa_royalty": pct(inputs["wa_profile"]["royalty_rate_spodumene"]), "wa_sales": f'{inputs["wa_profile"]["lithium_sales_value_2025_aud_billion"]:g}',
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: escape(v["text"], quote=False) for k, v in quotes.items()})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    eu = r["europe"]
    eu["spod_li_grade"] = r["products_2022"]["spodumene_li_grade"]
    values.update(europe_values(eu))
    values.update({"iea_de24": iea["2024"]["chemicals"]["Germany"], "iea_de25": iea["2025"]["chemicals"]["Germany"]})
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    left = re.findall(r"\$[a-z_][a-z0-9_]*", page)
    if left:
        raise SystemExit("lithium page has unfilled fields: " + ", ".join(sorted(set(left))))
    return page


def miner_sentences(page, want):
    """The site rule, applied to this page before it is written: a sentence that names lithium, Australia (the top
    miner in the current USGS year), a percentage and a word like "mined" must give Australia's current share."""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page, flags=re.S)
    text = unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text)
    gap = r"[^.%/→·|]{0,30}?"
    rx = (r"\bAustralia\b" + gap + r"(~|about |around |roughly )?\b(\d{1,3}(?:\.\d+)?)\s?%" + gap
          + r"\b(?:of\s+)?(?:the\s+)?(?:world\S*\s+|global\s+)?(?:\w+\s+)?(?:mine|mining|mined)\b")
    bad = []
    for sent in re.split(r"(?<=[.;!?])\s", text):
        sl = sent.lower()
        if "%" not in sl or "lithium" not in sl or not re.search(r"\bmin(e|es|ed|ing)\b", sl):
            continue
        for m in re.finditer(rx, sent):
            tol = 2.5 if m.group(1) else 0.5
            if abs(float(m.group(2)) - want) > tol:
                bad.append(sent[:200])
    return bad


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    page = render(inputs, results)
    bad = miner_sentences(page, round(100 * results["mine"]["share_2024"]["Australia"]))
    if bad:
        raise SystemExit("lithium page: a sentence reads as Australia's current mine share with another number: " + " | ".join(bad))
    m, ref, t = results["mine"], results["refining"], results["trade_by_weight"]
    data = {
        "title": "Lithium chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Battery lithium chemicals", "stage": "Conversion into lithium carbonate and hydroxide", "mechanism": "capability",
            "physics": ("Hard-rock concentrate, mostly Australian spodumene, is shipped to China and converted there into lithium carbonate and "
                        "hydroxide; brine is made into carbonate at the salt flats in Chile and Argentina, and "
                        f'{pct(dict(t["carbonate"]["destinations"]["Chile"])["China"])} of Chile\'s carbonate exports went to China in {results["trade_year"]}. '
                        "Refining shares are IEA estimates, not official statistics"),
            "holder": "China (conversion) · Australia (hard-rock concentrate) · Chile and Argentina (brine carbonate)",
            "share": (f'{pct(ref["chemicals_share"]["2024"]["China"])} of lithium chemical output (2024, IEA estimate; '
                      f'{pct(ref["chemicals_share"]["2025"]["China"])} to 75% for 2025); {pct(t["hydroxide"]["leader_share"])} of lithium hydroxide exports by weight '
                      f'({results["trade_year"]}, BACI); Australia {pct(m["share_2024"]["Australia"])} of mine output by lithium content (2024, USGS)'),
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": {k: v for k, v in results.items() if k != "europe"},
        "europe": {k: results["europe"][k] for k in ("content", "lines", "carb_origins", "hyd_origins", "mine_origins", "hyd_russia_by_year",
                                                     "modelled", "kwinana", "kemerton_ratio")},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote lithium_chain.json and lithium-chain.html: Australia %s of 2024 mine output (lithium content); China %s of lithium chemicals "
          "(2024, IEA); hydroxide exports China %s, carbonate exports Chile %s by weight (%s)"
          % (pct(m["share_2024"]["Australia"]), pct(ref["chemicals_share"]["2024"]["China"]), pct(t["hydroxide"]["leader_share"]),
             pct(t["carbonate"]["leader_share"]), results["trade_year"]))


if __name__ == "__main__":
    build()
