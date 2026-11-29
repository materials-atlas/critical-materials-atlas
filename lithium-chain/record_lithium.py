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

TITLE = "Australia mined 37% of lithium in 2024; China made 70% of lithium chemicals"
DECK = ("Most Australian spodumene concentrate is shipped to China for conversion, and 77% of Chile's lithium carbonate exports "
        "went there in 2024. China in turn supplied 82% of South Korea's and 86% of Japan's lithium hydroxide imports, by weight. "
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
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "history": {str(y): history[y] for y in sorted(history)},
            "history_sources": {str(y): hist_sources[y] for y in sorted(hist_sources)}, "history_peak_year": peak_year,
            "first_published_share": {"2018": first_2018, "2017_estimate": first_2017},
            "products_2022": products, "refining": refining, "demand": demand, "trade_by_weight": trade, "hydroxide_anomalies": anomalies,
            "basket": basket, "carbonate_series": carbonate_series, "chile_modelled": chile,
            "value_year": value_year}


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
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote lithium_chain.json and lithium-chain.html: Australia %s of 2024 mine output (lithium content); China %s of lithium chemicals "
          "(2024, IEA); hydroxide exports China %s, carbonate exports Chile %s by weight (%s)"
          % (pct(m["share_2024"]["Australia"]), pct(ref["chemicals_share"]["2024"]["China"]), pct(t["hydroxide"]["leader_share"]),
             pct(t["carbonate"]["leader_share"]), results["trade_year"]))


if __name__ == "__main__":
    build()
