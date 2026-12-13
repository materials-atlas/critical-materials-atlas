"""Build the defence materials evidence note from pinned inputs and Atlas aggregates."""
from __future__ import annotations

from calendar import month_abbr
import csv
from html import escape
import json
from pathlib import Path
from statistics import mean
from string import Template

HERE = Path(__file__).parent
OUT = HERE / "out"
DATA = HERE / "data"
DATE = "2026-12-13"
DATE_TEXT = "13 December 2026"
TITLE = "Materials and trade in defence supply chains"
DECK = "Production shares and trade records show where materials come from. Antimony imports show how origins and unit values changed around export controls."

SOURCES = {
    "china_usgs": ("USGS Open-File Report 2026-1018, Table 3", "https://pubs.usgs.gov/of/2026/1018/ofr20261018_pamphlet.pdf"),
    "mcs_2024": ("USGS Mineral Commodity Summaries 2024, Antimony", "https://pubs.usgs.gov/periodicals/mcs2024/mcs2024-antimony.pdf?v=101202"),
    "mcs_earlier": ("USGS Mineral Commodity Summaries 2025, Antimony", "https://pubs.usgs.gov/periodicals/mcs2025/mcs2025.pdf"),
    "mcs_antimony": ("USGS Mineral Commodity Summaries 2026, Antimony", "https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-antimony.pdf"),
    "outlook": ("USGS World Minerals Outlook, November 2026, Antimony", "https://pubs.usgs.gov/publication/sir20265081/full"),
    "magnets": ("IEA Rare Earth Elements, executive summary", "https://www.iea.org/reports/rare-earth-elements/executive-summary"),
    "iea_controls": ("IEA Global Critical Minerals Outlook 2026, p. 39", "https://www.iea.org/reports/global-critical-minerals-outlook-2026"),
    "comext": ("Eurostat Comext DS-045409", "https://ec.europa.eu/eurostat/databrowser/view/DS-045409/default/table?lang=en"),
    "gao": ("US GAO report on industrial supplier visibility, July 2025", "https://www.gao.gov/products/gao-25-107283"),
    "licenses": ("MOFCOM and Customs announcement 23 of 2023", "https://www.mofcom.gov.cn/zcfb/dwmygl/art/2023/art_52b9a321087f402bb3d310d18b07967e.html"),
    "antimony_licensing": ("MOFCOM and Customs announcement 33 of 2024", "https://www.mofcom.gov.cn/zcfb/zgdwjjmywg/art/2024/art_3840ffc4bd104de2aa673ccd74a646cc.html"),
    "ban": ("MOFCOM announcement 46 of 2024", "https://www.mofcom.gov.cn/zfxxgk/gkml/art/2024/art_99f5d51bbe6a412ca309d5818c4dee52.html"),
    "tungsten": ("MOFCOM and Customs announcement 10 of 2025", "https://exportcontrol.mofcom.gov.cn/article/hgfw/lywxcx/gzqd/202502/1102.html"),
    "rare_earths": ("MOFCOM and Customs announcement 18 of 2025", "https://english.mofcom.gov.cn/Policies/AnnouncementsOrders/art/2025/art_0dd87cbee7b045bf93fabe6ab2faceee.html/"),
    "suspension": ("MOFCOM announcement 72 of 2025", "https://www.mofcom.gov.cn/zfxxgk/gkml/art/2025/art_43489ca6f2094b70954c25249702b4cc.html"),
    "extension": ("MOFCOM announcement 59 of 2026", "https://aqygzj.mofcom.gov.cn/qdml/art/2026/art_98ae61c2a60f43638304f2e6a43f952f.html"),
    "hs_minor": ("UN Statistics Division, HS 2017 code 811292", "https://unstats.un.org/unsd/classifications/Econ/Detail/EN/2089/811292"),
    "baci": ("CEPII BACI V202601", "https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37"),
}
POLICIES = (
    ("3 July 2023", "Announcement 23 of 2023 was issued. It lists gallium and germanium metal, oxides and other compounds that may not be exported without a licence.", "licenses"),
    ("1 August 2023", "Licensing took effect for specified gallium and germanium items.", "licenses"),
    ("15 September 2024", "Licensing took effect for specified antimony and superhard-material items.", "antimony_licensing"),
    ("3 December 2024", "The second paragraph generally ruled out approval for certain US-bound gallium, germanium, antimony and superhard-material items. It tightened scrutiny for certain graphite exports.", "ban"),
    ("4 February 2025", "Licensing was introduced for specified tungsten and other items.", "tungsten"),
    ("4 April 2025", "Licensing was introduced for selected medium and heavy rare-earth items.", "rare_earths"),
    ("9 November 2025", "China suspended the second paragraph of announcement 46 through 27 November 2026.", "suspension"),
    ("24 November 2026", "China published an extension covering 28 November 2026 through 27 January 2027.", "extension"),
)
MINE = {"2024": {"china_t": 40000, "world_t": 119000}, "2025": {"china_t": 40000, "world_t": 110000}}
PRICES = {"mcs_2024": 10.24, "mcs_2025": 25, "outlook_2024": 10, "outlook_2025": 24, "april_2026_spot": 12}
TRADE_BOUNDARIES = {
    "811292": "Mixed minor metals and forms. BACI has no finer code; the EU and US schedules separate gallium and germanium (section above).",
    "811010": "Unwrought antimony and powders. Oxide is a separate heading.",
    "810194": "Unwrought tungsten, including bars and rods obtained simply by sintering. Tungsten powders are a separate code, 810110, which is not in this table. The heading gives no final end use.",
    "850511": "Metal permanent magnets, including more categories than the CN8 series above.",
    "810320": "Unwrought tantalum and powders. The heading gives no final end use.",
}
# Whether the six-digit subheading includes powders (WCO, HS 2017 and 2022, Chapter 81; read 12 December 2026).
# 8101.94 is unwrought tungsten only: tungsten powders are 8101.10.
POWDERS_IN_SUBHEADING = {"811292": True, "811010": True, "810194": False, "810320": True}
# The four CN8 codes of the EU antimony basket, as rows of the table: (codes, label).
ANTIMONY_COMPONENTS = (
    (("81101000",), "unwrought antimony and powders (CN 8110 10 00)"),
    (("26171000",), "ores and concentrates (CN 2617 10 00), weight of concentrate"),
    (("81102000", "81109000"), "waste, scrap and articles (CN 8110 20 00, 8110 90 00)"),
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def month_number(month):
    return int(month[:4]) * 12 + int(month[4:])


def month_label(month):
    return f"{month_abbr[int(month[4:])]} {month[:4]}"


def summarise_months(rows):
    total = sum(row["total_t"] for row in rows)
    return {
        "start": rows[0]["ym"], "end": rows[-1]["ym"], "months": len(rows),
        "china_t_per_month": mean(row["china_t"] for row in rows),
        "total_t_per_month": total / len(rows),
        "unit_value_per_kg": sum(row["uv"] * row["total_t"] for row in rows if row["uv"] is not None) / total,
    }


def antimony_episode():
    aggregate = load(DATA / "export_controls_c5.json")
    cases = {}
    for result in aggregate["results"]:
        if result["control"] != "C5" or result["importer"] not in ("EU", "US"):
            continue
        rows = result["monthly"]
        effective_month = month_number(result["in_force"])
        earlier = [row for row in rows if row["ym"] < result["announced"]]
        later = [row for row in rows if 7 <= month_number(row["ym"]) - effective_month <= 12]
        if any(row["uv"] is None and row["total_t"] > 0 for row in earlier + later):
            raise ValueError("Reported import mass has no corresponding customs unit value")
        cases[result["importer"]] = {
            "effective_month": result["in_force"], "announcement_month": result["announced"],
            "basket_codes": (
                ["81101000", "81102000", "81109000", "26171000"] if result["importer"] == "EU"
                else ["8110100000", "8110200000", "8110900000"]
            ),
            "earlier": summarise_months(earlier), "later": summarise_months(later),
            "monthly": [{key: row[key] for key in ("ym", "china_t", "total_t", "uv")} for row in rows],
        }
    return cases


def antimony_components(episode):
    """The EU basket split by customs code. It must add back to the filed totals shown on the page."""
    parts = load(HERE / "antimony_components.json")
    eu = episode["EU"]
    if sorted(parts["codes"]) != sorted(eu["basket_codes"]):
        raise SystemExit("defence page: the component codes are not the four codes of the EU antimony basket")
    out = {}
    for window in ("earlier", "later"):
        part, filed = parts["windows"][window], eu[window]
        if (part["start"], part["end"], part["months"]) != (filed["start"], filed["end"], filed["months"]):
            raise SystemExit(f"defence page: the {window} window of the components differs from the filed series")
        if (abs(sum(part["tonnes_per_month"].values()) - filed["total_t_per_month"]) > 0.03
                or abs(sum(part["china_origin_tonnes_per_month"].values()) - filed["china_t_per_month"]) > 0.03):
            raise SystemExit(f"defence page: the components do not add to the filed EU totals in the {window} window")
        rows = [{"codes": list(codes), "label": label,
                 "tonnes_per_month": sum(part["tonnes_per_month"][c] for c in codes),
                 "china_origin_tonnes_per_month": sum(part["china_origin_tonnes_per_month"][c] for c in codes)}
                for codes, label in ANTIMONY_COMPONENTS]
        out[window] = {"rows": rows, "ore_share_of_tonnes": part["tonnes_per_month"]["26171000"] / sum(part["tonnes_per_month"].values())}
    a, b = out["earlier"]["ore_share_of_tonnes"], out["later"]["ore_share_of_tonnes"]
    if not (0.08 < a < 0.10 and 0.08 < b < 0.10 and abs(a - b) < 0.01):
        raise SystemExit("defence page text no longer matches the data: the ore share of the EU basket has moved")
    return {"source": parts["source"], "selection": parts["selection"], "unit": parts["unit"], "code_texts": parts["codes"], **out}


def benchmark_magnets():
    comext = load(DATA / "magnet_comext_2024.json")
    benchmark = comext["row_2024"]
    china, total = benchmark["CN"], benchmark["EXT_EU27_2020"]
    return {
        "year": 2024, "source": comext["dataset"], "query": comext["query"], "code": comext["product"],
        "china_kg": round(china["QUANTITY_IN_100KG"]["value"] * 100),
        "total_kg": round(total["QUANTITY_IN_100KG"]["value"] * 100),
        "china_eur": china["VALUE_IN_EUROS"]["value"], "total_eur": total["VALUE_IN_EUROS"]["value"],
    }


def mine_history():
    data = load(DATA / "mined_years.json")
    return {
        material: {year: next((item["v"] for item in countries if item["c"] == "CN"), None)
                   for year, countries in data[material].items()}
        for material in ("antimony", "tungsten")
    }


def pathway_evidence(episode):
    """Material-by-material evidence, supply outside the nations US law names, and the observed antimony adjustment."""
    p = load(HERE / "pathway_inputs.json")
    named = set(p["covered_nations"]["names"])
    for item in p["materials"]:
        if set(item["grades"]) != {"pathway", "supplier", "quantity"} or not set(item["grades"].values()) <= set(p["grades"]):
            raise SystemExit(f'{item["material"]}: grades are incomplete or use an undefined letter')
        for key in item["use_sources"] + item["law_sources"] + item["supplier_sources"] + item["replace_sources"] + item.get("quantity_sources", []):
            if key not in p["sources"]:
                raise SystemExit(f'{item["material"]}: source {key} is not in the source list')
    supply = []
    for item in p["supply_outside"]:
        rows = item["rows"]
        total = sum(rows.values())
        if abs(total / item["world_published"] - 1) > 0.02:
            raise SystemExit(f'{item["material"]}: the country rows do not add to the published world total')
        other_named = sum(v for k, v in rows.items() if k in named and k != "China")
        rest = total - rows["China"] - other_named
        leader = max((k for k in rows if k not in named and not k.startswith("Other")), key=rows.get)
        supply.append({"material": item["material"], "stage": item["stage"], "year": item["year"], "unit": item["unit"],
                       "listed_total": total, "world_published": item["world_published"], "china": rows["China"],
                       "other_named_nations": other_named, "all_other_countries": rest, "all_other_share": rest / total,
                       "largest_other": leader, "largest_other_quantity": rows[leader], "note": item["note"], "source": item["source"]})
    adjustment = {}
    for market, case in episode.items():
        china = case["later"]["china_t_per_month"] - case["earlier"]["china_t_per_month"]
        total = case["later"]["total_t_per_month"] - case["earlier"]["total_t_per_month"]
        adjustment[market] = {"china_origin_t_per_month": china, "other_origins_t_per_month": total - china, "total_t_per_month": total,
                              "unit_value_ratio": case["later"]["unit_value_per_kg"] / case["earlier"]["unit_value_per_kg"]}
    us = p["antimony_us"]
    cover = {"ceiling_t": us["stockpile_purchase_ceiling_fy2025_t"], "consumption_2024_t": us["apparent_consumption_t"]["2024"],
             "days_of_2024_consumption": us["stockpile_purchase_ceiling_fy2025_t"] / us["apparent_consumption_t"]["2024"] * 365,
             "days_of_2025_consumption_estimate": us["stockpile_purchase_ceiling_fy2025_t"] / us["apparent_consumption_t"]["2025_estimate"] * 365}
    by = {s["material"]: s for s in supply}
    checks = (
        (adjustment["EU"]["other_origins_t_per_month"] > -adjustment["EU"]["china_origin_t_per_month"] > 0
         and 3.5 < adjustment["EU"]["unit_value_ratio"] < 4.5, "the EU antimony adjustment no longer reads as the page states"),
        (adjustment["US"]["other_origins_t_per_month"] < 0 and adjustment["US"]["china_origin_t_per_month"] < 0,
         "the US antimony adjustment no longer reads as the page states"),
        (by["Gallium"]["all_other_share"] < 0.01 and by["Antimony"]["largest_other"] == "Tajikistan",
         "the supply rows outside the named nations no longer read as the page states"),
        ([m["material"] for m in p["materials"] if m["grades"]["supplier"] == "A"] == ["Antimony", "Rare-earth magnets"]
         and all(m["grades"]["pathway"] == "B" for m in p["materials"]), "the grades no longer match the paragraph below the table"),
    )
    for ok, message in checks:
        if not ok:
            raise SystemExit("defence page text no longer matches the data: " + message)
    return {"checked": p["checked"], "grades": p["grades"], "covered_nations": p["covered_nations"], "materials": p["materials"],
            "supply_outside_china": supply, "germanium_supply_note": p["germanium_supply_note"], "antimony_adjustment": adjustment,
            "antimony_us": us, "antimony_stock_cover_modelled": cover, "visibility": p["visibility"], "sources": p["sources"]}


def pathway_values(pw):
    src = pw["sources"]

    def links(keys):
        return " ".join(f'<a href="{escape(src[k]["url"], quote=True)}">{escape(src[k]["title"])}</a>.' for k in keys)

    def cell(text, keys):
        return f"<td>{escape(text, quote=False)} {links(keys)}</td>" if keys else f"<td>{escape(text, quote=False)}</td>"

    grade_rows = "\n".join(f'<tr><th scope="row">{k}</th><td>{escape(v["name"])}</td><td>{escape(v["definition"])}</td></tr>'
                           for k, v in pw["grades"].items())
    rows, replace = [], []
    for m in pw["materials"]:
        use = m["use"] + (" " + m["quantity"] if m.get("quantity") else "")
        g = m["grades"]
        scope = f' ({m["supplier_scope"]})' if m.get("supplier_scope") else ""
        qscope = f' ({m["quantity_scope"]})' if m.get("quantity_scope") else ""
        rows.append(f'<tr><th scope="row">{escape(m["material"])}</th>' + cell(use, m["use_sources"] + m.get("quantity_sources", []))
                    + cell(m["law"], m["law_sources"]) + cell(m["supplier"], m["supplier_sources"])
                    + f'<td>{g["pathway"]}</td><td>{g["supplier"]}{escape(scope)}</td><td>{g["quantity"]}{escape(qscope)}</td></tr>')
        replace.append(f'<tr><th scope="row">{escape(m["material"])}</th>' + cell(m["substitutes"], []) + cell(m["stockpile"], [])
                       + cell(m["capacity"], m["replace_sources"]) + "</tr>")
    supply_rows = []
    for s in pw["supply_outside_china"]:
        supply_rows.append(
            f'<tr><th scope="row">{escape(s["material"])}: {escape(s["stage"].lower())}, {escape(s["year"])}</th>'
            + "".join(f'<td class="n">{v}</td>' for v in (
                f'{s["listed_total"]:,}', f'{s["china"]:,}', f'{s["other_named_nations"]:,}', f'{s["all_other_countries"]:,}',
                f'{s["all_other_share"]:.0%}' if s["all_other_share"] >= 0.01 else "under 1%",
                f'{escape(s["largest_other"])} {s["largest_other_quantity"]:,}'))
            + f'<td>{links([s["source"]])}</td></tr>')
    by = {s["material"]: s for s in pw["supply_outside_china"]}
    adj, cover = pw["antimony_adjustment"], pw["antimony_stock_cover_modelled"]
    antimony = next(i for i in load(HERE / "pathway_inputs.json")["supply_outside"] if i["material"] == "Antimony")
    return {
        "grade_rows": grade_rows, "pathway_rows": "\n".join(rows), "replace_rows": "\n".join(replace), "supply_rows": "\n".join(supply_rows),
        "sb_rest_share": f'{by["Antimony"]["all_other_share"]:.0%}', "w_rest_share": f'{by["Tungsten"]["all_other_share"]:.0%}',
        "re_rest_share": f'{by["Rare earths"]["all_other_share"]:.0%}',
        "sb_outside_china": f'{by["Antimony"]["listed_total"] - by["Antimony"]["china"]:,}', "sb_ru": f'{antimony["rows"]["Russia"]:,}',
        "sb_tj": f'{antimony["rows"]["Tajikistan"]:,}', "germanium_note": escape(pw["germanium_supply_note"], quote=False),
        "sb_ceiling": f'{cover["ceiling_t"]:,}', "sb_days": f'{cover["days_of_2024_consumption"]:.0f}', "sb_cons": f'{cover["consumption_2024_t"]:,}',
        "sb_days_2025": f'{cover["days_of_2025_consumption_estimate"]:.0f}', "sb_cons_2025": f'{pw["antimony_us"]["apparent_consumption_t"]["2025_estimate"]:,}',
        "sb_ox_2024": f'{pw["antimony_us"]["imports_for_consumption_t"]["oxide"]["2024"]:,}', "sb_ox_2025": f'{pw["antimony_us"]["imports_for_consumption_t"]["oxide"]["2025_estimate"]:,}',
        "sb_un_2024": f'{pw["antimony_us"]["imports_for_consumption_t"]["unwrought_and_powder"]["2024"]:,}',
        "sb_un_2025": f'{pw["antimony_us"]["imports_for_consumption_t"]["unwrought_and_powder"]["2025_estimate"]:,}',
        "re_estimated": "29,760", "pw_usgs_sb": links(["mcs_antimony"]), "pw_pl": links(["pl_119_60"]),
        "eu_china": f'{-adj["EU"]["china_origin_t_per_month"]:,.0f}', "eu_other": f'{adj["EU"]["other_origins_t_per_month"]:,.0f}',
        "us_china": f'{-adj["US"]["china_origin_t_per_month"]:,.0f}', "us_other": f'{-adj["US"]["other_origins_t_per_month"]:,.0f}',
        "pw_usgs": links(["mcs_gallium", "mcs_antimony", "mcs_tungsten", "mcs_rare_earths", "mcs_germanium"]),
        "pw_law": links(["usc_4872"]), "pw_gao_suppliers": links(["gao_suppliers"]), "pw_gao_materials": links(["gao_materials"]),
        "pw_gao_stockpile": links(["gao_stockpile"]), "pw_dla": links(["dla_plan"]),
        "pathway_references": "\n".join(f'    <li><a href="{escape(v["url"], quote=True)}">{escape(v["title"])}</a></li>' for v in src.values()),
    }


# ---------------------------------------------------------------- additions of 13 December 2026

COUNTRY = {"CN": "China", "CA": "Canada", "RU": "Russia", "US": "United States", "JP": "Japan", "KR": "South Korea",
           "TW": "Taiwan", "GB": "United Kingdom", "CH": "Switzerland", "HK": "Hong Kong", "AE": "United Arab Emirates",
           "IL": "Israel", "MX": "Mexico", "DE": "Germany", "NL": "Netherlands", "BE": "Belgium", "FR": "France",
           "RO": "Romania", "SK": "Slovakia", "IE": "Ireland", "EE": "Estonia", "SE": "Sweden", "PL": "Poland", "AT": "Austria",
           "IT": "Italy", "DK": "Denmark", "ES": "Spain", "CZ": "Czechia", "FI": "Finland"}
MONTHS = ("January February March April May June July August September October November December").split()
GA_GE_WINDOWS = (
    ("Twelve months before the announcement", "202207", "202306"),
    ("First year of licensing", "202308", "202407"),
    ("Second year", "202408", "202507"),
    ("Third year", "202508", "202607"),
)
CHART_MARKERS = (("2023-08", "Licensing in force"), ("2024-12", "Announcement 46"), ("2025-11", "Suspension of its second paragraph"))


def fmt_t(kg, digits=1):
    return f"{kg / 1000:,.{digits}f}"


def pct(x, digits=1):
    return f"{x * 100:.{digits}f}%"


def ga_ge_evidence():
    """Gallium and germanium metal, EU imports from outside the EU, by origin, member state and month."""
    raw = load(DATA / "ga_ge_comext.json")
    shared = load(DATA / "europe_own_slices.json")["products"]
    out = {"last_month": raw["last_month"], "updated": raw["updated"]}
    for metal in ("gallium", "germanium"):
        months = raw[metal]["monthly"]
        years = {}
        for row in months:
            y = years.setdefault(row["month"][:4], {"kg": 0, "eur": 0, "china_kg": 0, "months": 0, "origins": {}})
            y["kg"] += row["kg"]
            y["eur"] += row["eur"]
            y["months"] += 1
            for origin, v in row["origins"].items():
                y["origins"][origin] = y["origins"].get(origin, 0) + v["kg"]
            y["china_kg"] += row["origins"].get("CN", {}).get("kg", 0)
        for year, y in years.items():
            if year in shared[metal]["imports"] and abs(shared[metal]["imports"][year]["kg"] - y["kg"]) > 2:
                raise SystemExit(f"defence page: {metal} {year} differs from the shared EU trade layer")
            y["china_share"] = y["china_kg"] / y["kg"]
            y["eur_per_kg"] = y["eur"] / y["kg"]
            y["others"] = [(o, k) for o, k in sorted(y["origins"].items(), key=lambda x: -x[1]) if o != "CN" and k > 0][:3]
        windows = []
        for label, start, end in GA_GE_WINDOWS:
            inside = [r for r in months if start <= r["month"] <= end]
            if len(inside) != 12:
                raise SystemExit(f"defence page: the {metal} window {label} is not twelve months")
            kg = sum(r["kg"] for r in inside)
            cn = sum(r["origins"].get("CN", {}).get("kg", 0) for r in inside)
            windows.append({"label": label, "start": start, "end": end, "kg": kg, "china_kg": cn,
                            "eur_per_kg": sum(r["eur"] for r in inside) / kg})
        quarters = {}
        for r in months:
            q = f'{r["month"][:4]} Q{(int(r["month"][4:]) - 1) // 3 + 1}'
            item = quarters.setdefault(q, {"kg": 0, "china_kg": 0})
            item["kg"] += r["kg"]
            item["china_kg"] += r["origins"].get("CN", {}).get("kg", 0)
        members = {m: {y: v for y, v in ys.items()} for m, ys in raw[metal]["members"].items()}
        prodcom = next(p for p in shared[metal]["production"] if p["dataset"] == "DS-059367")
        out[metal] = {"code": raw[metal]["code"], "years": years, "windows": windows, "quarters": quarters,
                      "members": members, "exports": shared[metal]["exports"], "prodcom": shared[metal]["production"]}
    # Germany's PRODCOM figures repeat under the two codes: neither is used on the page.
    ga_de = {y: v["members_published"] for p in shared["gallium"]["production"] for y, v in p["years"].items()}
    ge_de = {y: v["members_published"] for p in shared["germanium"]["production"] for y, v in p["years"].items()}
    out["prodcom_duplicate_years"] = sorted(y for y in ga_de if ga_de[y] and ga_de[y] == ge_de.get(y))
    ga, ge = out["gallium"]["years"], out["germanium"]["years"]
    gm, em = out["gallium"]["members"], out["germanium"]["members"]
    checks = (
        (ga["2022"]["china_share"] > 0.95 and 0.77 < ga["2025"]["china_share"] < 0.78 and ga["2026"]["china_share"] < 0.6,
         "the China shares of gallium no longer read as the page states"),
        (gm["DE"]["2025"]["kg"] / ga["2025"]["kg"] > 0.98, "Germany no longer takes nearly all gallium imports in 2025"),
        (gm["NL"]["2022"]["china_kg"] > 20000 and gm["NL"].get("2025", {"china_kg": 0})["china_kg"] == 0,
         "the Netherlands' gallium imports from China no longer read as the page states"),
        (0.89 < ge["2024"]["china_share"] < 0.90 and 0.52 < ge["2025"]["china_share"] < 0.54,
         "the China shares of germanium no longer read as the page states"),
        (em["BE"]["2024"]["china_kg"] > 15000 and em["BE"]["2025"]["china_kg"] < 2500 and em["BE"]["2026"]["china_kg"] < 500,
         "Belgium's germanium imports from China no longer read as the page states"),
        (ge["2023"]["eur_per_kg"] < ge["2024"]["eur_per_kg"] < ge["2025"]["eur_per_kg"] < ge["2026"]["eur_per_kg"],
         "the unit value of germanium no longer rises every year"),
        (out["prodcom_duplicate_years"] == ["2023", "2024", "2025"], "the PRODCOM duplication no longer covers 2023 to 2025"),
        (ge["2026"]["months"] == 9 and ga["2026"]["months"] == 9, "the 2026 figures are no longer January to September"),
    )
    for ok, message in checks:
        if not ok:
            raise SystemExit("defence page text no longer matches the data: " + message)
    return out


def antimony_forms(components):
    """Antimony by customs form: calendar years, and the two windows of the filed series for oxide and sulphides."""
    raw = load(DATA / "antimony_forms.json")
    forms = raw["forms"]
    for form, code in (("metal", "81101000"), ("ore", "26171000")):
        for window in ("earlier", "later"):
            mine = forms[form]["windows"][window]
            filed = load(HERE / "antimony_components.json")["windows"][window]
            if (abs(mine["tonnes_per_month"] - filed["tonnes_per_month"][code]) > 0.02
                    or abs(mine["china_tonnes_per_month"] - filed["china_origin_tonnes_per_month"][code]) > 0.02):
                raise SystemExit(f"defence page: the {form} line of the new download differs from the filed series ({window})")
    for f in forms.values():
        for y, v in f["years"].items():
            v["eur_per_kg"] = v["eur"] / v["kg"] if v["kg"] else None
            v["china_share"] = v["china_kg"] / v["kg"] if v["kg"] else None
    shared = load(DATA / "europe_own_slices.json")["products"]
    oxide_prod = {}
    for p in shared["antimony_oxides"]["production"]:
        for y, v in p["years"].items():
            if y >= "2022":
                oxide_prod[y] = {"kg": v["eu27"]["quantity"], "flag": v["eu27"].get("quantity_flag"), "code": p["code"]}
    ox_trade = {"imports": shared["antimony_oxides"]["imports"], "exports": shared["antimony_oxides"]["exports"]}
    ox, sul, metal = forms["oxide"], forms["sulphides"], forms["metal"]
    checks = (
        (ox["windows"]["later"]["china_tonnes_per_month"] < ox["windows"]["earlier"]["china_tonnes_per_month"]
         and ox["windows"]["later"]["tonnes_per_month"] > ox["windows"]["earlier"]["tonnes_per_month"],
         "antimony oxide no longer shows China down and the total up between the windows"),
        (sul["years"]["2025"]["eur_per_kg"] < 0.1 * metal["years"]["2025"]["eur_per_kg"],
         "the unit value of the sulphide line is no longer far below that of antimony metal"),
        (ox_trade["exports"]["2025"]["kg"] > 3 * ox_trade["imports"]["2025"]["kg"]
         and all(oxide_prod[y]["kg"] > 15_000_000 for y in ("2022", "2023", "2024", "2025")),
         "EU antimony oxide output or trade no longer reads as the page states"),
        (abs(ox_trade["imports"]["2025"]["kg"] - ox["years"]["2025"]["kg"]) <= 2, "the oxide imports differ from the shared layer"),
    )
    for ok, message in checks:
        if not ok:
            raise SystemExit("defence page text no longer matches the data: " + message)
    return {"source": raw["source"], "updated": raw["updated"], "forms": forms, "oxide_prodcom": oxide_prod,
            "oxide_trade": ox_trade, "components": components}


def tungsten_forms():
    shared = load(DATA / "europe_own_slices.json")["products"]
    rows = []
    for key in ("tungsten_ore", "tungstates", "tungsten_carbide", "tungsten_powders", "tungsten_unwrought"):
        p = shared[key]
        prod = next(q for q in p["production"] if q["dataset"] == "DS-059367")["years"]["2025"]
        rows.append({"key": key, "name": p["name"], "code": p["lines"][0]["code"], "text": p["lines"][0]["text"],
                     "imports_kg": p["imports"]["2025"]["kg"], "china_kg": p["china_kg"]["2025"],
                     "china_share_2024": p["china_kg"]["2024"] / p["imports"]["2024"]["kg"],
                     "exports_kg": p["exports"]["2025"]["kg"], "prodcom": prod,
                     "prodcom_years": {y: v for q in p["production"] for y, v in q["years"].items()}})
    by = {r["key"]: r for r in rows}
    if not (by["tungsten_ore"]["exports_kg"] > 20 * by["tungsten_ore"]["imports_kg"]
            and by["tungstates"]["china_kg"] / by["tungstates"]["imports_kg"] > 0.8):
        raise SystemExit("defence page text no longer matches the data: tungsten trade by form has moved")
    return rows


def us_magnets():
    census = load(DATA / "us_magnets_census.json")
    out = {}
    for year in ("2024", "2025", "2026"):
        v = census["years"][year]
        out[year] = {"period": v["period"], **{kind: {"usd": v["all_origins"][kind]["usd"],
                                                      "china_share": v["china"][kind]["usd"] / v["all_origins"][kind]["usd"]}
                                               for kind in ("sintered_ndfeb", "sintered_smco")}}
    if not (out["2025"]["sintered_ndfeb"]["china_share"] > 0.75 and out["2025"]["sintered_smco"]["china_share"] < 0.4):
        raise SystemExit("defence page text no longer matches the data: US magnet imports by type have moved")
    return {"source": census["source"], "retrieved": census["retrieved"], "suffixes": census["suffixes"], "years": out}


def plants_and_measures():
    plants = load(DATA / "plants.json")
    for p in plants["plants"]:
        for key in p["sources"]:
            if key not in plants["sources"]:
                raise SystemExit(f'plant register: source {key} is not in the source list')
        if p["capacity"] == p["output"] and p["capacity"] not in ("None", "Not published"):
            raise SystemExit(f'plant register: capacity and output are the same text for {p["operator"]}')
    measures = load(DATA / "eu_measures.json")
    dates = [m["iso"] for m in measures["measures"]]
    if dates != sorted(dates):
        raise SystemExit("EU measures: not in date order")
    by_op = {(p["operator"], p["place"]): p for p in plants["plants"]}
    if ("835 t" not in by_op[("Wolfram Bergbau und Hütten (Sandvik)", "Mittersill, Austria")]["output"]
            or "does not produce titanium sponge" not in by_op[("No plant", "EU")]["status"]
            or "34,088" not in by_op[("Saloro (EQ Resources)", "Barruecopardo, Spain")]["output"]
            or "about 18,000 t" not in by_op[("Campine", "Beerse, Belgium")]["capacity"]
            or "China below 5%" not in by_op[("Campine", "Beerse, Belgium")]["feed"]):
        raise SystemExit("plant register: the findings no longer match the register")
    antimony = next(r for r in measures["projects"]["rows"] if r["material"] == "Antimony")
    if antimony["inside_eu"] or antimony["outside_eu"]:
        raise SystemExit("EU measures: the page says no antimony strategic project was selected")
    return {"plants": plants, "measures": measures, "tariff": load(DATA / "tariff_lines.json")}


def quarter_chart(ga_ge):
    """Two panels of stacked quarterly bars: China origin and other origins, tonnes, with the dates of the measures."""
    width, panel_h, top, left, gap = 760, 190, 34, 44, 56
    quarters = sorted(ga_ge["gallium"]["quarters"])
    n = len(quarters)
    step = (width - left - 10) / n
    bar = step * 0.68
    parts = [f'<svg viewBox="0 0 {width} {2 * (panel_h + gap) + 10}" role="img" aria-labelledby="gq-title" '
             f'style="width:100%;min-width:40rem;height:auto;font:11px system-ui,sans-serif">',
             '<title id="gq-title">EU imports of gallium and germanium metal from outside the EU, by quarter, tonnes, '
             'China origin and other origins</title>']
    for i, metal in enumerate(("gallium", "germanium")):
        q = ga_ge[metal]["quarters"]
        y0 = i * (panel_h + gap) + top
        peak = max(v["kg"] for v in q.values())
        scale = (panel_h - 30) / peak
        base = y0 + panel_h - 10
        parts.append(f'<text x="{left}" y="{y0 - 12}" fill="#1a1f24" font-weight="600">{metal.capitalize()} '
                     f'(CN {ga_ge[metal]["code"][:4]} {ga_ge[metal]["code"][4:6]} {ga_ge[metal]["code"][6:]}), tonnes per quarter</text>')
        parts.append(f'<line x1="{left}" x2="{width - 10}" y1="{base}" y2="{base}" stroke="#aab5ba"/>')
        for j, name in enumerate(quarters):
            v = q[name]
            x = left + j * step + (step - bar) / 2
            h_cn = v["china_kg"] * scale
            h_ot = (v["kg"] - v["china_kg"]) * scale
            label = f'{name}: {fmt_t(v["kg"])} t, of which China {fmt_t(v["china_kg"])} t'
            parts.append(f'<rect x="{x:.1f}" y="{base - h_cn:.1f}" width="{bar:.1f}" height="{h_cn:.1f}" fill="#15323a">'
                         f'<title>{escape(label)}</title></rect>')
            parts.append(f'<rect x="{x:.1f}" y="{base - h_cn - h_ot:.1f}" width="{bar:.1f}" height="{h_ot:.1f}" fill="#0e7c74">'
                         f'<title>{escape(label)}</title></rect>')
            parts.append(f'<text x="{x + bar / 2:.1f}" y="{base - h_cn - h_ot - 3:.1f}" text-anchor="middle" fill="#1a1f24" '
                         f'font-size="9">{fmt_t(v["kg"])}</text>')
            if name.endswith("Q1"):
                parts.append(f'<text x="{x + bar / 2:.1f}" y="{base + 13}" text-anchor="middle" fill="#1a1f24">{name[:4]}</text>')
        for month, text in CHART_MARKERS:
            qname = f'{month[:4]} Q{(int(month[5:]) - 1) // 3 + 1}'
            j = quarters.index(qname)
            x = left + j * step + (int(month[5:]) - 1) % 3 / 3 * step
            parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y0 - 4}" y2="{base}" stroke="#b7791f" stroke-dasharray="3 3">'
                         f'<title>{escape(text)}, {month}</title></line>')
            if i == 0:
                parts.append(f'<text x="{x + 3:.1f}" y="{y0 + 4}" fill="#b7791f" font-size="9">{escape(text)}</text>')
    legend_y = 2 * (panel_h + gap) - 18
    parts.append(f'<rect x="{left}" y="{legend_y}" width="10" height="10" fill="#15323a"/>'
                 f'<text x="{left + 14}" y="{legend_y + 9}" fill="#1a1f24">China origin</text>'
                 f'<rect x="{left + 110}" y="{legend_y}" width="10" height="10" fill="#0e7c74"/>'
                 f'<text x="{left + 124}" y="{legend_y + 9}" fill="#1a1f24">Other origins</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def addition_values(data):
    gg, sb, tw, us, pm = (data["gallium_germanium"], data["antimony_forms"], data["tungsten_forms"],
                          data["us_magnets"], data["plants_measures"])
    ga, ge = gg["gallium"], gg["germanium"]
    year_label = {"2026": "January to September 2026"}

    def origins_text(others):
        return ", ".join(f"{COUNTRY[o]} {fmt_t(k) if k >= 50 else 'under 0.1'}" for o, k in others) or "none"

    gg_rows = []
    for year in sorted(ga["years"]):
        a, e = ga["years"][year], ge["years"][year]
        gg_rows.append(f'<tr><th scope="row">{year_label.get(year, year)}</th>'
                       f'<td class="n">{fmt_t(a["kg"])}</td><td class="n">{pct(a["china_share"])}</td><td class="n">{a["eur_per_kg"]:,.0f}</td>'
                       f'<td>{escape(origins_text(a["others"]))}</td>'
                       f'<td class="n">{fmt_t(e["kg"])}</td><td class="n">{pct(e["china_share"])}</td><td class="n">{e["eur_per_kg"]:,.0f}</td>'
                       f'<td>{escape(origins_text(e["others"]))}</td></tr>')
    win_rows = []
    for wa, we in zip(ga["windows"], ge["windows"], strict=True):
        span = f'{month_label(wa["start"])} to {month_label(wa["end"])}'
        win_rows.append(f'<tr><th scope="row">{escape(wa["label"])}, {span}</th>'
                        f'<td class="n">{wa["kg"] / 12:,.0f}</td><td class="n">{wa["china_kg"] / 12:,.0f}</td><td class="n">{wa["eur_per_kg"]:,.0f}</td>'
                        f'<td class="n">{we["kg"] / 12:,.0f}</td><td class="n">{we["china_kg"] / 12:,.0f}</td><td class="n">{we["eur_per_kg"]:,.0f}</td></tr>')
    member_rows = []
    years = sorted(ga["years"])
    for metal, picks in (("Gallium", ("DE", "NL")), ("Germanium", ("BE", "DE", "RO"))):
        members = gg[metal.lower()]["members"]
        for m in picks:
            cells = "".join(
                f'<td class="n">{fmt_t(members[m][y]["kg"])} ({fmt_t(members[m][y]["china_kg"])})</td>' if y in members[m] else '<td class="n">0.0 (0.0)</td>'
                for y in years)
            member_rows.append(f'<tr><th scope="row">{metal}: {COUNTRY[m]}</th>{cells}</tr>')
    forms_rows = []
    labels = (("metal", "Unwrought antimony and powders (CN 8110 10 00)"), ("ore", "Ores and concentrates (CN 2617 10 00), weight of concentrate"),
              ("oxide", "Antimony oxides (CN 2825 80 00)"), ("sulphides", "Sulphides of calcium, of antimony or of iron (CN 2830 90 11)"))
    for key, label in labels:
        f = sb["forms"][key]["years"]
        cells = "".join(f'<td class="n">{fmt_t(f[y]["kg"], 0)} t<br><small>{pct(f[y]["china_share"], 0) if f[y]["china_share"] is not None else "-"} China; EUR {f[y]["eur_per_kg"]:,.1f}/kg</small></td>'
                        for y in sorted(f))
        forms_rows.append(f'<tr><th scope="row">{escape(label)}</th>{cells}</tr>')
    ox_w, sul_w = sb["forms"]["oxide"]["windows"], sb["forms"]["sulphides"]["windows"]
    tw_rows = []
    for r in tw:
        p = r["prodcom"]["eu27"]
        if r["key"] == "tungsten_ore":
            ore = [v["eu27"]["quantity"] for y, v in r["prodcom_years"].items() if "2022" <= y <= "2025"]
            prod = f"Not used: the rounded EU figures range from {fmt_t(min(ore), 0)} t to {fmt_t(max(ore), 0)} t between 2022 and 2025"
        elif r["key"] == "tungsten_unwrought":
            prod = "Included in the row above (one PRODCOM code for both)"
        else:
            flag = {":R": "rounded", ":E": "estimate"}.get(p.get("quantity_flag"), "")
            members = ", ".join(f'{COUNTRY.get(m["country"], m["country"])} {fmt_t(m["quantity"], 0)} t'
                                for m in r["prodcom"]["members_published"] if m.get("quantity"))
            prod = f'{fmt_t(p["quantity"], 0)} t ({flag})' + (f"; published: {members}" if members else "")
        tw_rows.append(f'<tr><th scope="row">{escape(r["text"])} (CN {r["code"][:4]} {r["code"][4:6]} {r["code"][6:]})</th>'
                       f'<td class="n">{fmt_t(r["imports_kg"], 0)}</td><td class="n">{pct(r["china_kg"] / r["imports_kg"], 0)}</td>'
                       f'<td class="n">{fmt_t(r["exports_kg"], 0)}</td><td>{escape(prod)}</td></tr>')
    psrc = pm["plants"]["sources"]

    def plinks(keys):
        return " ".join(f'<a href="{escape(psrc[k]["url"], quote=True)}">{escape(psrc[k]["title"])}</a>.' for k in keys)

    plant_rows = "\n".join(
        f'<tr><th scope="row">{escape(p["material"])}: {escape(p["operator"])}, {escape(p["place"])}</th><td>{escape(p["stage"])}</td>'
        f'<td>{escape(p["status"])}</td><td>{escape(p["capacity"])}</td><td>{escape(p["output"])}</td><td>{escape(p["feed"])} {plinks(p["sources"])}</td></tr>'
        for p in pm["plants"]["plants"])
    measure_rows = "\n".join(
        f'<tr><th scope="row">{escape(m["date"])}</th><td>{escape(m["measure"])}</td><td>“{escape(m["quote"])}” ({escape(m["where"])})</td>'
        f'<td><a href="{escape(m["url"], quote=True)}">{escape(m["title"])}</a>.</td></tr>' for m in pm["measures"]["measures"])
    project_rows = "\n".join(
        f'<tr><th scope="row">{escape(r["material"])}</th><td>{escape("; ".join(r["inside_eu"]) or "None")}</td>'
        f'<td>{escape("; ".join(r["outside_eu"]) or "None")}</td></tr>' for r in pm["measures"]["projects"]["rows"])
    tsrc = pm["tariff"]["sources"]
    line_rows = "\n".join(
        f'<tr><th scope="row">EU {escape(l["code"])}</th><td>{escape(l["text"])}</td><td>{escape(l["holds"])}</td>'
        f'<td><a href="{escape(tsrc[l["source"]]["url"], quote=True)}">{escape(tsrc[l["source"]]["title"])}</a>.</td></tr>'
        for l in pm["tariff"]["eu"]) + "\n" + "\n".join(
        f'<tr><th scope="row">US {escape(l["code"])}</th><td>{escape(l["text"])}</td><td>-</td>'
        f'<td><a href="{escape(tsrc[l["source"]]["url"], quote=True)}">{escape(tsrc[l["source"]]["title"])}</a>.</td></tr>'
        for l in pm["tariff"]["us"])
    nl, de, be = gg["gallium"]["members"]["NL"], gg["gallium"]["members"]["DE"], gg["germanium"]["members"]["BE"]
    ox_prod = sb["oxide_prodcom"]
    metal25 = sb["forms"]["metal"]["years"]["2025"]
    sul25 = sb["forms"]["sulphides"]["years"]["2025"]
    u = us["years"]
    dup25 = next(m for p in ga["prodcom"] for y, v in p["years"].items() if y == "2025" for m in v["members_published"])
    values = {
        "date_text": DATE_TEXT,
        "gg_rows": "\n".join(gg_rows), "gg_window_rows": "\n".join(win_rows), "gg_member_rows": "\n".join(member_rows),
        "gg_member_years": "".join(f'<th scope="col" class="n">{year_label.get(y, y)}</th>' for y in years),
        "gg_chart": quarter_chart(gg), "gg_last": f'{MONTHS[int(gg["last_month"][4:]) - 1]} {gg["last_month"][:4]}',
        "ga_2022": fmt_t(ga["years"]["2022"]["kg"]), "ga_2023": fmt_t(ga["years"]["2023"]["kg"]), "ga_2025": fmt_t(ga["years"]["2025"]["kg"]),
        "ga_cn_2022": pct(ga["years"]["2022"]["china_share"]), "ga_cn_2023": pct(ga["years"]["2023"]["china_share"]),
        "ga_cn_2025": pct(ga["years"]["2025"]["china_share"]), "ga_cn_2026": pct(ga["years"]["2026"]["china_share"]),
        "ga_de_share_2025": pct(de["2025"]["kg"] / ga["years"]["2025"]["kg"], 0),
        "ga_nl_cn_2022": fmt_t(nl["2022"]["china_kg"]), "ga_de_cn_2025": fmt_t(de["2025"]["china_kg"]),
        "ge_2024": fmt_t(ge["years"]["2024"]["kg"]), "ge_2025": fmt_t(ge["years"]["2025"]["kg"]), "ge_2026": fmt_t(ge["years"]["2026"]["kg"]),
        "ge_cn_2024": pct(ge["years"]["2024"]["china_share"]), "ge_cn_2025": pct(ge["years"]["2025"]["china_share"]),
        "ge_be_2024": fmt_t(be["2024"]["kg"]), "ge_be_cn_2024": fmt_t(be["2024"]["china_kg"]), "ge_be_cn_2025": fmt_t(be["2025"]["china_kg"]),
        "ge_be_cn_2026": f'{be["2026"]["china_kg"]:,}',
        "ge_uv_2023": f'{ge["years"]["2023"]["eur_per_kg"]:,.0f}', "ge_uv_2026": f'{ge["years"]["2026"]["eur_per_kg"]:,.0f}',
        "ga_exp_2025": fmt_t(ga["exports"]["2025"]["kg"]), "ge_exp_2025": fmt_t(ge["exports"]["2025"]["kg"]),
        "prodcom_dup_kg": f'{dup25["quantity"]:,}', "prodcom_dup_eur": f'{dup25["value_eur"]:,}',
        "forms_rows": "\n".join(forms_rows), "forms_years": "".join(f'<th scope="col" class="n">{year_label.get(y, y)}</th>' for y in sorted(sb["forms"]["metal"]["years"])),
        "ox_early": f'{ox_w["earlier"]["tonnes_per_month"]:,.0f}', "ox_late": f'{ox_w["later"]["tonnes_per_month"]:,.0f}',
        "ox_cn_early": f'{ox_w["earlier"]["china_tonnes_per_month"]:,.0f}', "ox_cn_late": f'{ox_w["later"]["china_tonnes_per_month"]:,.0f}',
        "ox_uv_early": f'{ox_w["earlier"]["eur_per_month"] / ox_w["earlier"]["tonnes_per_month"] / 1000:,.1f}',
        "ox_uv_late": f'{ox_w["later"]["eur_per_month"] / ox_w["later"]["tonnes_per_month"] / 1000:,.1f}',
        "sul_early": f'{sul_w["earlier"]["tonnes_per_month"]:,.0f}', "sul_late": f'{sul_w["later"]["tonnes_per_month"]:,.0f}',
        "ox_prod_2022": fmt_t(ox_prod["2022"]["kg"], 0), "ox_prod_2023": fmt_t(ox_prod["2023"]["kg"], 0),
        "ox_prod_2024": fmt_t(ox_prod["2024"]["kg"], 0), "ox_prod_2025": fmt_t(ox_prod["2025"]["kg"], 0),
        "ox_exp_2025": fmt_t(sb["oxide_trade"]["exports"]["2025"]["kg"], 0), "ox_imp_2025": fmt_t(sb["oxide_trade"]["imports"]["2025"]["kg"], 0),
        "sul_t_2025": fmt_t(sul25["kg"], 0), "sul_uv_2025": f'{sul25["eur_per_kg"]:,.1f}', "metal_uv_2025": f'{metal25["eur_per_kg"]:,.1f}',
        "tw_rows": "\n".join(tw_rows),
        "us_ndfeb_2025": f'{u["2025"]["sintered_ndfeb"]["usd"] / 1e6:,.1f}', "us_ndfeb_cn_2025": pct(u["2025"]["sintered_ndfeb"]["china_share"], 0),
        "us_smco_2025": f'{u["2025"]["sintered_smco"]["usd"] / 1e6:,.1f}', "us_smco_cn_2025": pct(u["2025"]["sintered_smco"]["china_share"], 0),
        "us_ndfeb_cn_2026": pct(u["2026"]["sintered_ndfeb"]["china_share"], 0), "us_smco_cn_2026": pct(u["2026"]["sintered_smco"]["china_share"], 0),
        "plant_rows": plant_rows, "plant_count": str(len(pm["plants"]["plants"])), "measure_rows": measure_rows, "project_rows": project_rows,
        "line_rows": line_rows,
    }
    values["findings"] = "\n".join(f"<li>{item}</li>" for item in (
        f'<strong>Gallium and germanium, separately.</strong> EU imports of unwrought gallium from outside the EU were {values["ga_2022"]} tonnes in 2022 and {values["ga_2025"]} tonnes in 2025; China’s share of the mass went from {values["ga_cn_2022"]} to {values["ga_cn_2025"]}, and was {values["ga_cn_2026"]} in January to September 2026. Germanium: {values["ge_2024"]} tonnes in 2024, {values["ge_2025"]} in 2025, China {values["ge_cn_2024"]} and then {values["ge_cn_2025"]}. Eurostat customs records (official statistic). <a href="#gallium-germanium">Section</a>.',
        f'<strong>By member state.</strong> Germany took {values["ga_de_share_2025"]} of extra-EU gallium imports in 2025. Belgium took {values["ge_be_2024"]} tonnes of germanium in 2024, {values["ge_be_cn_2024"]} of it from China; its imports from China were {values["ge_be_cn_2025"]} tonnes in 2025 and {values["ge_be_cn_2026"]} kg in January to September 2026 (official statistic).',
        f'<strong>Antimony oxide.</strong> Between the two windows of the antimony table, EU imports of antimony oxides from China fell from {values["ox_cn_early"]} to {values["ox_cn_late"]} tonnes a month while imports from all origins rose from {values["ox_early"]} to {values["ox_late"]} (official statistic). The EU makes oxide: sold production of about {values["ox_prod_2025"]} tonnes in 2025 (rounded), and exports of {values["ox_exp_2025"]} tonnes against imports of {values["ox_imp_2025"]} (official statistic). <a href="#antimony-forms">Section</a>.',
        f'<strong>Antimony trisulfide has no customs line of its own.</strong> In the EU it is declared with calcium and iron sulphides; that line’s unit value in 2025, EUR {values["sul_uv_2025"]}/kg, against EUR {values["metal_uv_2025"]}/kg for unwrought antimony, says most of its mass is something else (official statistic; the reading is an inference).',
        f'<strong>Magnets by chemistry.</strong> The EU line for rare-earth magnets is split from 1 January 2027 (official status). US records already separate the two sintered types: in 2025 China supplied {values["us_ndfeb_cn_2025"]} of the value of US imports of neodymium-iron-boron magnets and {values["us_smco_cn_2025"]} of samarium-cobalt (official statistic, US).',
        f'<strong>Europe’s own plants.</strong> A register of {values["plant_count"]} entries. Capacity comes from USGS tables or company statements; output is published for few: Austria’s tungsten mine output, 835 tonnes of tungsten content in 2024 (USGS estimate), and one Spanish mine’s quarterly output (company statement). The EU makes no titanium sponge (Joint Research Centre). <a href="#plants">Section</a>.',
        '<strong>EU measures.</strong> Gallium, germanium, tungsten, titanium metal and rare earths for magnets are strategic raw materials under the Critical Raw Materials Act; antimony is critical but not strategic, and none of the four selections of strategic projects includes an antimony project (official status). <a href="#eu-measures">Section</a>.',
    ))
    return values


def build_evidence():
    share = MINE["2025"]["china_t"] / MINE["2025"]["world_t"]
    materials = (
        ("Gallium", "Primary refined production", 2023, 0.98, "Semiconductor material across applications.", "china_usgs"),
        ("Germanium", "Refined production", 2023, 0.77, "Refined material for optics and electronics.", "china_usgs"),
        ("Antimony", "Mine production", 2025, share, "40,000 of 110,000 tonnes in the published estimate.", "mcs_antimony"),
        ("Tungsten", "Mine production", 2023, 0.83, "Mine output upstream of industrial tooling and other products.", "china_usgs"),
        ("Rare-earth magnets", "Sintered permanent magnet production", 2024, 0.94,
         "Sintered magnet output across markets. The estimate has a separate scope from bonded magnets.", "magnets"),
    )
    keys = ("material", "stage", "year", "china_share", "scope", "source")
    return {
        "title": TITLE, "h1": TITLE, "deck": DECK, "published": True, "version": DATE,
        "chokepoint": {
            "product": "Defence supply chains", "stage": "Selected materials", "mechanism": "capability",
            "physics": "Concentration varies by material and stage. Public trade does not identify defence procurement.",
            "holder": "Varies by material", "share": "—", "control": "multiple", "conf": "snapshot", "research": True,
        },
        "materials": [dict(zip(keys, row, strict=True)) for row in materials],
        "mine_history_bgs": mine_history(), "antimony_mine_usgs": MINE,
        "us_antimony_net_import_reliance": {"year": 2025, "share": 0.91, "source": "mcs_antimony"},
        "magnet_imports": benchmark_magnets(),
        "policy_timeline": [dict(date=date, measure=measure, source=source) for date, measure, source in POLICIES],
        "antimony_episode": (episode := antimony_episode()), "antimony_prices_usgs": PRICES,
        "antimony_eu_components": (components := antimony_components(episode)),
        "pathways": pathway_evidence(episode),
        "gallium_germanium": ga_ge_evidence(),
        "antimony_forms": antimony_forms(components["source"]),
        "tungsten_forms": tungsten_forms(),
        "us_magnets": us_magnets(),
        "plants_measures": plants_and_measures(),
        "sources": {key: {"title": title, "url": url} for key, (title, url) in SOURCES.items()},
    }


def display_rows(items):
    return "\n".join(
        f'<tr><th scope="row">{escape(str(head))}</th>'
        + "".join(f"<td>{escape(str(value))}</td>" for value in cells) + "</tr>"
        for head, *cells in items
    )


def source_link(key):
    title, url = SOURCES[key]
    return f'<a href="{escape(url, quote=True)}">{escape(title)}</a>.'


def trade_rows(trade, year):
    if set(trade["codes"]) != set(TRADE_BOUNDARIES):
        raise SystemExit("defence page: the coverage notes do not match the customs codes in the trade extract")
    for code, includes_powders in POWDERS_IN_SUBHEADING.items():
        for text in (trade["codes"][code]["title"], trade["codes"][code]["boundary"], TRADE_BOUNDARIES[code]):
            claims_powders = "powder" in text.lower().replace("powders are a separate code", "")
            if claims_powders and not includes_powders:
                raise SystemExit(f"defence page: the label of {code} names powders, which the subheading does not hold: {text}")
    for code, category in trade["codes"].items():
        row = trade["years_data"][str(year)][code]
        exporter = next(iter(row["exporters"]), None)
        lead = f'{exporter["name"]} · {exporter["share"]:.0%}' if exporter else "Unavailable"
        cells = (f'{category["title"]} ({code})', f'USD {row["world_usd"] / 1e6:,.1f} million',
                 lead, TRADE_BOUNDARIES[code])
        yield f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(cell)}</td>" for cell in cells) + "</tr>"


def render(data, trade):
    material_rows = []
    for row in data["materials"]:
        head = (row["material"], row["stage"], row["year"], f'{row["china_share"]:.0%}')
        material_rows.append(display_rows([head]).removesuffix("</tr>")
                             + f'<td>{escape(row["scope"])} {source_link(row["source"])}</td></tr>')
    policy_rows = [display_rows([(date, measure)]).removesuffix("</tr>")
                   + f"<td>{source_link(key)}</td></tr>" for date, measure, key in POLICIES]
    episode_rows = []
    for market, currency in (("EU", "EUR"), ("US", "USD")):
        case = data["antimony_episode"][market]
        metrics = (("china_t_per_month", "China origin, tonnes/month"), ("total_t_per_month", "Total, tonnes/month"),
                   ("unit_value_per_kg", f"Unit value, {currency}/kg"))
        for key, label in metrics:
            a, b = (case[window][key] for window in ("earlier", "later"))
            episode_rows.append((f"{market} · {label}", f"{a:,.2f}", f"{b:,.2f}", f"{b/a-1:+.1%}"))
            if market == "EU" and key == "total_t_per_month":
                parts = data["antimony_eu_components"]
                for early, late in zip(parts["earlier"]["rows"], parts["later"]["rows"], strict=True):
                    a, b = early["tonnes_per_month"], late["tonnes_per_month"]
                    episode_rows.append((f'EU · of which {early["label"]}, tonnes/month', f"{a:,.2f}", f"{b:,.2f}", f"{b/a-1:+.1%}"))
            if market == "EU" and key == "unit_value_per_kg":
                forms = data["antimony_forms"]["forms"]
                for form, label in (("oxide", "antimony oxides (CN 2825 80 00), not in the basket"),
                                    ("sulphides", "sulphides of calcium, antimony or iron (CN 2830 90 11), not in the basket")):
                    w = forms[form]["windows"]
                    for field, what in (("tonnes_per_month", "all origins"), ("china_tonnes_per_month", "China origin")):
                        a, b = w["earlier"][field], w["later"][field]
                        change = f"{b/a-1:+.1%}" if a else "-"
                        episode_rows.append((f"EU · {label}, {what}, tonnes/month", f"{a:,.2f}", f"{b:,.2f}", change))
    eu = data["antimony_episode"]["EU"]
    history = data["mine_history_bgs"]
    years = sorted(set(history["antimony"]) | set(history["tungsten"]))
    magnet = data["magnet_imports"]
    last = trade["years"][-1]
    values = {
        "title": TITLE, "deck": DECK, "date": DATE,
        "material_rows": "\n".join(material_rows), "policy_rows": "\n".join(policy_rows),
        "bgs_antimony_2024": f'{history["antimony"]["2024"]:g}%',
        "antimony_2024": f'{MINE["2024"]["china_t"] / MINE["2024"]["world_t"]:.1%}',
        "antimony_2025": f'{MINE["2025"]["china_t"] / MINE["2025"]["world_t"]:.1%}',
        "history_rows": display_rows((year, *(f"{v:g}%" if v is not None else "Unavailable" for v in (
            history["antimony"].get(year), history["tungsten"].get(year)))) for year in years),
        "magnet_china_kg": f'{magnet["china_kg"]:,}', "magnet_total_kg": f'{magnet["total_kg"]:,}',
        "magnet_mass": f'{magnet["china_kg"] / magnet["total_kg"]:.1%}',
        "magnet_value": f'{magnet["china_eur"] / magnet["total_eur"]:.1%}',
        "import_reliance": f'{data["us_antimony_net_import_reliance"]["share"]:.0%}',
        "early_window": f'{month_label(eu["earlier"]["start"])} to {month_label(eu["earlier"]["end"])}',
        "late_window": f'{month_label(eu["later"]["start"])} to {month_label(eu["later"]["end"])}',
        "episode_rows": display_rows(episode_rows),
        "ore_share_early": f'{data["antimony_eu_components"]["earlier"]["ore_share_of_tonnes"]:.1%}',
        "ore_share_late": f'{data["antimony_eu_components"]["later"]["ore_share_of_tonnes"]:.1%}',
        "price_2024": f'USD {PRICES["mcs_2024"]:g}', "price_2025": f'USD {PRICES["mcs_2025"]:g}',
        "outlook_2024": f'USD {PRICES["outlook_2024"]:g}', "outlook_2025": f'USD {PRICES["outlook_2025"]:g}',
        "april_spot": f'USD {PRICES["april_2026_spot"]:g}',
        "trade_year": last, "trade_rows": "\n".join(trade_rows(trade, last)),
        **{key: source_link(key) for key in SOURCES},
        **pathway_values(data["pathways"]),
        **addition_values(data),
    }
    return Template((HERE / "article.html.in").read_text(encoding="utf-8")).substitute(values)


def build():
    data = build_evidence()
    trade = load(OUT / "defence_trade.json")
    article = render(data, trade)
    (OUT / "defence_chain.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n",
    )
    (HERE / "defence-chain.html").write_text(article, encoding="utf-8", newline="\n")
    with (OUT / "defence_antimony_monthly.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("market", "month", "china_t", "total_t", "customs_unit_value_per_kg", "currency"))
        for market, case in data["antimony_episode"].items():
            for row in case["monthly"]:
                writer.writerow((market, row["ym"], row["china_t"], row["total_t"], row["uv"],
                                 "EUR" if market == "EU" else "USD"))


if __name__ == "__main__":
    build()
