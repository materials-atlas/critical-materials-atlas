"""Build the silicon-to-chip evidence review (rebuild of 13 December 2026, revision of 16 December 2026).

Reads, all inside this folder:
  data/eu_trade.json, data/prodcom.json      EU trade and sold production (from pull_comext_tables.py)
  data/plant_register.csv                     hand-transcribed plant register
  data/usgs_silicon_metal.csv                 USGS country estimates
  evidence_inputs.json                        sources, quotations and transcribed figures
  out/silicon_stages.json                     the archived BACI extract (trade appendix)
  article.html.in                             the page as a string.Template
  data/sourcing_links.json, data/sourcing_evidence.json, data/silicon_trade_monthly.json,
  data/mirror_exports.json, data/code_resolution.json   the sourcing section (see sourcing_section.py)
Writes silicon-chain.html, out/semiconductor_chain.json and out/semiconductor_tables.zip.
Stops (SystemExit, plain message) when a sentence on the page would no longer match the numbers.
Run from the repository root: python silicon-chip/record_semiconductor.py
"""
from __future__ import annotations

import csv
from html import escape
from io import BytesIO, StringIO
import json
import os
import re
from string import Template
import sys
from zipfile import ZipFile, ZipInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sourcing_section as sourcing  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "semiconductor_chain.json")
TRADE = os.path.join(HERE, "out", "silicon_stages.json")
TABLES = os.path.join(HERE, "out", "semiconductor_tables.zip")
ARTICLE = os.path.join(HERE, "silicon-chain.html")
TEMPLATE = os.path.join(HERE, "article.html.in")
EU_TRADE = os.path.join(HERE, "data", "eu_trade.json")
PRODCOM = os.path.join(HERE, "data", "prodcom.json")
PLANTS = os.path.join(HERE, "data", "plant_register.csv")
USGS_SI = os.path.join(HERE, "data", "usgs_silicon_metal.csv")
EVIDENCE = os.path.join(HERE, "evidence_inputs.json")
BYLINE_DATE = ("2026-12-16", "16 December 2026")

POLYSILICON_FORECAST_BY = "TECHCET"      # SIA filing, Figure 1: "Source: TECHCET, estimates for photovoltaic (PV) based upon BloombergNEF installation forecasts."
TRADE_CATEGORIES = {
    "280469": ("Silicon under 99.99%", "Usable silicon-metal context", "okflag"),
    "280461": ("Silicon at least 99.99%", "Solar and semiconductor grades", "flag"),
    "381800": ("Doped elements / compounds", "Mixed materials and end uses", "flag"),
}
NAVY, TEAL, AMBER, GREY, INK = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"

NAMES = {
    "NO": "Norway", "CN": "China", "BR": "Brazil", "US": "United States", "JP": "Japan", "TW": "Taiwan",
    "KR": "South Korea", "SG": "Singapore", "GB": "United Kingdom", "MY": "Malaysia", "VN": "Viet Nam",
    "CH": "Switzerland", "IS": "Iceland", "AO": "Angola", "AU": "Australia", "KZ": "Kazakhstan", "RU": "Russia",
    "CA": "Canada", "UA": "Ukraine", "HK": "Hong Kong", "IL": "Israel", "PH": "Philippines", "TH": "Thailand",
    "TR": "Türkiye", "MK": "North Macedonia", "BA": "Bosnia and Herzegovina", "CR": "Costa Rica", "IN": "India",
    "DE": "Germany", "FR": "France", "IT": "Italy", "AT": "Austria", "NL": "Netherlands", "BE": "Belgium",
    "IE": "Ireland", "CZ": "Czechia", "DK": "Denmark", "ES": "Spain", "PL": "Poland", "EE": "Estonia",
    "RO": "Romania", "SE": "Sweden", "FI": "Finland", "SK": "Slovakia", "HU": "Hungary", "PT": "Portugal",
    "LV": "Latvia", "SI": "Slovenia", "MT": "Malta", "LU": "Luxembourg", "LT": "Lithuania", "GR": "Greece",
    "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "SN": "Senegal", "TT": "Trinidad and Tobago", "MU": "Mauritius",
}

SOURCES = {
    "iea_pvps_2024": {
        "title": "IEA-PVPS, Trends in Photovoltaic Applications 2024",
        "year": 2024,
        "url": "https://iea-pvps.org/wp-content/uploads/2024/10/IEA-PVPS-Task-1-Trends-Report-2024.pdf",
    },
    "oecd_silicates_2026": {
        "title": "OECD, Due Diligence for Responsible Sand and Silicate Supply Chains",
        "year": 2026,
        "url": "https://www.oecd.org/en/publications/due-diligence-for-responsible-sand-and-silicate-supply-chains_7be0093e-en/full-report/component-5.html",
    },
    "oecd_mapping_2025": {
        "title": "OECD, Mapping the Semiconductor Value Chain",
        "year": 2025,
        "url": "https://www.oecd.org/en/publications/mapping-the-semiconductor-value-chain_4154cdbf-en.html",
    },
    "oecd_fabs_2025": {
        "title": "OECD, The Chip Landscape: Geographical Distribution of Wafer Fabrication Capacity",
        "year": 2025,
        "url": "https://www.oecd.org/en/publications/the-chip-landscape_02dbd028-en/full-report/component-6.html",
    },
    "sia_poly_2025": {
        "title": "Semiconductor Industry Association comments on the polysilicon Section 232 investigation",
        "year": 2025,
        "url": "https://www.semiconductors.org/wp-content/uploads/2025/08/Semiconductor-Industry-Association-SIA-Comments-Polysilicon-Section-232-Investigation.pdf",
    },
    "sia_bcg_2024": {
        "title": "SIA/BCG, Emerging Resilience in the Semiconductor Supply Chain",
        "year": 2024,
        "url": "https://www.semiconductors.org/wp-content/uploads/2024/05/Report_Emerging-Resilience-in-the-Semiconductor-Supply-Chain.pdf#page=15",
    },
    "semi_wafers_2016": {
        "title": "SEMI, Another Record Year for Silicon Wafer Shipment Volumes in 2015",
        "year": 2016,
        "url": "https://www.semi.org/en/another-record-year-silicon-wafer-shipment-volumes-2015",
    },
    "semi_wafers_2020": {
        "title": "SEMI, 2019 Global Silicon Shipments",
        "year": 2020,
        "url": "https://www.semi.org/en/news-resources/press/2019-global-silicon-shipments",
    },
    "semi_wafers_2025": {
        "title": "SEMI, Worldwide Silicon Wafer Shipments and Revenue Start Recovery in Late 2024",
        "year": 2025,
        "url": "https://www.semi.org/en/semi-press-release/worldwide-silicon-wafer-shipments-and-revenue-start-recovery-in-late-2024-semi-reports",
    },
    "semi_wafers_2026": {
        "title": "SEMI, 2025 Annual Worldwide Silicon Wafer Shipments and Revenue Results",
        "year": 2026,
        "url": "https://www.semi.org/en/semi-press-release/semi-reports-2025-annual-worldwide-silicon-wafer-shipments-and-revenue-results",
    },
}

# Global shipments for semiconductor applications only; solar is explicitly excluded.
# MSI = million square inches. Revenue is nominal USD billions.
WAFER_SHIPMENTS = [
    {"year": 2007, "msi": 8661, "revenue_usd_bn": 12.1, "source": "semi_wafers_2016"},
    {"year": 2008, "msi": 8137, "revenue_usd_bn": 11.4, "source": "semi_wafers_2016"},
    {"year": 2009, "msi": 6707, "revenue_usd_bn": 6.7, "source": "semi_wafers_2016"},
    {"year": 2010, "msi": 9370, "revenue_usd_bn": 9.7, "source": "semi_wafers_2016"},
    {"year": 2011, "msi": 9043, "revenue_usd_bn": 9.9, "source": "semi_wafers_2016"},
    {"year": 2012, "msi": 9031, "revenue_usd_bn": 8.7, "source": "semi_wafers_2016"},
    {"year": 2013, "msi": 9067, "revenue_usd_bn": 7.5, "source": "semi_wafers_2016"},
    {"year": 2014, "msi": 10098, "revenue_usd_bn": 7.6, "source": "semi_wafers_2016"},
    {"year": 2015, "msi": 10434, "revenue_usd_bn": 7.2, "source": "semi_wafers_2016"},
    {"year": 2016, "msi": 10738, "revenue_usd_bn": 7.2, "source": "semi_wafers_2020"},
    {"year": 2017, "msi": 11810, "revenue_usd_bn": 8.7, "source": "semi_wafers_2020"},
    {"year": 2018, "msi": 12732, "revenue_usd_bn": 11.4, "source": "semi_wafers_2020"},
    {"year": 2019, "msi": 11810, "revenue_usd_bn": 11.2, "source": "semi_wafers_2020"},
    {"year": 2020, "msi": 12407, "revenue_usd_bn": 11.2, "source": "semi_wafers_2025"},
    {"year": 2021, "msi": 14165, "revenue_usd_bn": 12.6, "source": "semi_wafers_2025"},
    {"year": 2022, "msi": 14713, "revenue_usd_bn": 13.8, "source": "semi_wafers_2025"},
    {"year": 2023, "msi": 12602, "revenue_usd_bn": 12.3, "source": "semi_wafers_2025"},
    {"year": 2024, "msi": 12266, "revenue_usd_bn": 11.5, "source": "semi_wafers_2025"},
    {"year": 2025, "msi": 12973, "revenue_usd_bn": 11.4, "source": "semi_wafers_2026"},
]

# Share of global commercial fab capacity, 200 mm and above, expressed in
# 300 mm-equivalent wafer starts per month. 2025 onward is a forecast.
FAB_CAPACITY_SHARE = [
    {"year": 1990, "US": 37, "Europe": 44, "Japan": 17, "Korea": 0, "Taiwan": 2, "China": 0, "Other": 0},  # Exhibit 7: the 1990 "2%" label is orange = Taiwan (was transcribed as Other)
    {"year": 1995, "US": 27, "Europe": 24, "Japan": 19, "Korea": 12, "Taiwan": 15, "China": 0, "Other": 3},
    {"year": 2000, "US": 19, "Europe": 25, "Japan": 16, "Korea": 13, "Taiwan": 22, "China": 0, "Other": 4},
    {"year": 2005, "US": 14, "Europe": 17, "Japan": 21, "Korea": 14, "Taiwan": 21, "China": 7, "Other": 7},
    {"year": 2010, "US": 13, "Europe": 13, "Japan": 18, "Korea": 15, "Taiwan": 22, "China": 11, "Other": 8},
    {"year": 2015, "US": 13, "Europe": 11, "Japan": 15, "Korea": 18, "Taiwan": 24, "China": 12, "Other": 7},
    {"year": 2020, "US": 12, "Europe": 7, "Japan": 18, "Korea": 18, "Taiwan": 19, "China": 18, "Other": 8},
    {"year": 2022, "US": 10, "Europe": 8, "Japan": 17, "Korea": 17, "Taiwan": 18, "China": 24, "Other": 7},
    {"year": 2025, "forecast": True, "US": 11, "Europe": 8, "Japan": 15, "Korea": 18, "Taiwan": 18, "China": 24, "Other": 6},
    {"year": 2030, "forecast": True, "US": 13, "Europe": 8, "Japan": 15, "Korea": 19, "Taiwan": 17, "China": 22, "Other": 6},
    {"year": 2032, "forecast": True, "US": 14, "Europe": 8, "Japan": 15, "Korea": 19, "Taiwan": 17, "China": 21, "Other": 5},
]

FAB_BY_TYPE_2025 = {
    "as_of": "September 2025",
    "unit": "million 8-inch-equivalent wafer starts per month",
    "source": "oecd_fabs_2025",
    "types": [
        {"type": "Power & discrete", "leaders": [{"economy": "China", "value": 6.28}, {"economy": "Taiwan", "value": 2.42}, {"economy": "Japan", "value": 1.60}]},
        {"type": "Analog", "leaders": [{"economy": "China", "value": 3.64}, {"economy": "Taiwan", "value": 2.09}, {"economy": "United States", "value": 1.90}]},
        {"type": "Mature logic (>=20 nm)", "leaders": [{"economy": "China", "value": 4.23}, {"economy": "Taiwan", "value": 2.48}, {"economy": "Japan", "value": 1.24}]},
        {"type": "Advanced logic (<20 nm)", "leaders": [{"economy": "Taiwan", "value": 1.55}, {"economy": "United States", "value": 0.84}, {"economy": "China", "value": 0.39}]},
        {"type": "Commodity memory", "leaders": [{"economy": "Korea", "value": 4.58}, {"economy": "China", "value": 2.37}, {"economy": "Japan", "value": 2.21}]},
        {"type": "Specialty memory", "leaders": [{"economy": "Taiwan", "value": 1.18}, {"economy": "China", "value": 0.92}, {"economy": "United States", "value": 0.67}]},
    ],
}

LINE_LABELS = {
    "28046900": "Silicon under 99.99% (silicon metal)",
    "28046100": "Silicon of 99.99% or more (polysilicon, both grades)",
    "38180010": "Doped silicon, all forms (to 2025)",
    "38180019": "Doped silicon other than photovoltaic wafers (from 2026)",
    "38180011": "Photovoltaic wafers (from 2026)",
    "38180090": "Other doped elements and compounds (GaAs, SiC and others)",
    "81129289": "Unwrought gallium; powders",
    "81129295": "Unwrought germanium; powders",
    "28042990": "Neon, krypton and xenon",
    "28111100": "Hydrogen fluoride",
    "28129000": "Non-metal halides other than chlorides (includes nitrogen trifluoride)",
    "28256000": "Germanium oxides and zirconium dioxide",
}


# ---------------------------------------------------------------- formatting
def name(code):
    return NAMES.get(code, code)


def tonnes(kg, digits=None):
    t = kg / 1000
    if digits is None:
        digits = 0 if t >= 100 else 1
    return f"{t:,.{digits}f}"


def meur(eur):
    m = eur / 1e6
    return f"{m:,.0f}" if m >= 10 else f"{m:,.1f}"


def pct(x, digits=1):
    return f"{100 * x:.{digits}f}%"


def per_kg(eur, kg):
    v = eur / kg
    return f"{v:,.0f}" if v >= 100 else f"{v:,.1f}"


def cell(v, cls="n"):
    return f'<td class="{cls}">{v}</td>'


def table(caption, head, rows, first_col_min=None):
    num = ' class="n"'
    th = "".join(f'<th scope="col"{num if i else ""}>{h}</th>' for i, h in enumerate(head))
    body = "\n".join(rows)
    return (f'<div class="table-wrap"><table><caption>{caption}</caption><thead><tr>{th}</tr></thead>'
            f"<tbody>\n{body}\n</tbody></table></div>")


# ---------------------------------------------------------------- data
def load():
    with open(EU_TRADE, encoding="utf-8") as f:
        trade = json.load(f)
    with open(PRODCOM, encoding="utf-8") as f:
        prod = json.load(f)
    with open(EVIDENCE, encoding="utf-8") as f:
        ev = json.load(f)
    with open(PLANTS, encoding="utf-8", newline="") as f:
        plants = list(csv.DictReader(f))
    with open(USGS_SI, encoding="utf-8", newline="") as f:
        usgs = list(csv.DictReader(f))
    with open(TRADE, encoding="utf-8") as f:
        baci = json.load(f)
    return trade, prod, ev, plants, usgs, baci


def year_flow(trade, code, year, flow="imports"):
    return trade["annual"][code][year][flow]


def share(part, whole):
    return part / whole if whole else 0.0


def origin_share(entry, code_, key="kg"):
    return share(entry["by_partner"].get(code_, {key: 0})[key], entry[key])


def lead(entry, key="kg"):
    best = max(entry["by_partner"].items(), key=lambda x: x[1][key])
    return best[0], share(best[1][key], entry[key])


def prodcom_row(prod, code, year, country="EU27_2020"):
    for r in prod["rows"]:
        if r["code"] == code and r["year"] == year and r["country"] == country:
            return r
    return None


# ---------------------------------------------------------------- evaluation
def evaluate(trade, prod, ev, plants, usgs):
    R = {}
    A = trade["annual"]
    # Stage lines, 2025 and 2026
    si = year_flow(trade, "28046900", "2025")
    si21 = year_flow(trade, "28046900", "2021")
    R["si_2025"] = si
    R["si_no_share"] = origin_share(si, "NO")
    R["si_cn_share"] = origin_share(si, "CN")
    R["si_cn_share_2021"] = origin_share(si21, "CN")
    R["si_cn_share_value"] = origin_share(si, "CN", "eur")
    R["si_no_share_value"] = origin_share(si, "NO", "eur")
    R["si_exports"] = year_flow(trade, "28046900", "2025", "exports")
    R["si_value_2022"] = year_flow(trade, "28046900", "2022")["eur"]
    poly = {y: year_flow(trade, "28046100", y) for y in ("2022", "2025")}
    polyx = {y: year_flow(trade, "28046100", y, "exports") for y in ("2022", "2025")}
    R["poly"], R["polyx"] = poly, polyx
    R["poly_cn_uv"] = poly["2025"]["by_partner"]["CN"]["eur"] / poly["2025"]["by_partner"]["CN"]["kg"]
    R["poly_us_uv"] = poly["2025"]["by_partner"]["US"]["eur"] / poly["2025"]["by_partner"]["US"]["kg"]
    R["poly_cn_share"] = origin_share(poly["2025"], "CN")
    R["poly_cn_share_value"] = origin_share(poly["2025"], "CN", "eur")
    R["poly_us_share_value"] = origin_share(poly["2025"], "US", "eur")
    R["polyx_fall"] = 1 - polyx["2025"]["kg"] / polyx["2022"]["kg"]
    R["polyx_cn_2022"] = origin_share(polyx["2022"], "CN")
    R["polyx_cn_2025"] = origin_share(polyx["2025"], "CN")
    wf = year_flow(trade, "38180010", "2025")
    R["wf_2025"] = wf
    R["wf_x_2025"] = year_flow(trade, "38180010", "2025", "exports")
    R["wf_jp"] = origin_share(wf, "JP")
    R["wf_jp_value"] = origin_share(wf, "JP", "eur")
    R["wf_cn"] = origin_share(wf, "CN")
    R["wf_cn_value"] = origin_share(wf, "CN", "eur")
    w26 = trade["wafer_2026"]
    pv, other = w26["38180011"], w26["38180019"]
    R["pv"], R["other"] = pv, other
    R["pv_cn"] = share(pv["by_origin"]["CN"]["kg"], pv["imports"]["kg"])
    R["pv_it"] = share(pv["members"]["IT"]["kg"], pv["imports"]["kg"])
    R["other_jp"] = share(other["by_origin"]["JP"]["kg"], other["imports"]["kg"])
    R["other_jp_value"] = share(other["by_origin"]["JP"]["eur"], other["imports"]["eur"])
    R["other_cn"] = share(other["by_origin"]["CN"]["kg"], other["imports"]["kg"])
    R["other_cn_value"] = share(other["by_origin"]["CN"]["eur"], other["imports"]["eur"])
    R["pv_mass_share_2026"] = share(pv["imports"]["kg"], pv["imports"]["kg"] + other["imports"]["kg"])
    R["pv_value_share_2026"] = share(pv["imports"]["eur"], pv["imports"]["eur"] + other["imports"]["eur"])
    # Modelled: photovoltaic share of the 2025 doped-silicon line.
    ratio = {}
    for o in set(pv["by_origin"]) | set(other["by_origin"]):
        a = pv["by_origin"].get(o, {"kg": 0})["kg"]
        b = other["by_origin"].get(o, {"kg": 0})["kg"]
        if a + b:
            ratio[o] = a / (a + b)
    overall = R["pv_mass_share_2026"]
    central = sum(r["kg"] * ratio.get(o, overall) for o, r in wf["by_partner"].items())
    rest = wf["kg"] - sum(r["kg"] for r in wf["by_partner"].values())
    central += rest * overall
    it_cn = trade["members"]["38180010"]["2025"]["IT"]["by_origin"]["CN"]["kg"]
    R["model_pv_2025"] = {
        "central_kg": central, "central_share": central / wf["kg"],
        "low_kg": it_cn, "low_share": it_cn / wf["kg"],
        "high_kg": wf["by_partner"]["CN"]["kg"], "high_share": wf["by_partner"]["CN"]["kg"] / wf["kg"],
        "flat_kg": overall * wf["kg"], "flat_share": overall,
    }
    # Members
    R["wf_members_2025"] = trade["members"]["38180010"]["2025"]
    # Gallium and germanium
    ga = {y: year_flow(trade, "81129289", y) for y in A["81129289"]}
    ge = {y: year_flow(trade, "81129295", y) for y in A["81129295"]}
    R["ga"], R["ge"] = ga, ge
    R["ga_fall"] = 1 - ga["2025"]["kg"] / ga["2022"]["kg"]
    R["ga_cn"] = {y: origin_share(ga[y], "CN") for y in ga}
    R["ge_cn"] = {y: origin_share(ge[y], "CN") for y in ge}
    R["ga_uv"] = {y: ga[y]["eur"] / ga[y]["kg"] for y in ga}
    R["ge_uv"] = {y: ge[y]["eur"] / ge[y]["kg"] for y in ge}
    ga_m = trade["members"]["81129289"]["2025"]
    R["ga_de_share"] = share(ga_m["DE"]["kg"], sum(v["kg"] for v in ga_m.values()))
    mge = trade["monthly"]["81129295"]
    months26 = [i for i, m in enumerate(mge["months"]) if m.startswith("2026")]
    R["ge_2026"] = {
        "first": mge["months"][months26[0]], "last": mge["months"][months26[-1]],
        "kg": sum(mge["kg"][i] for i in months26), "eur": sum(mge["eur"][i] for i in months26),
        "cn_kg": sum(mge["cn_kg"][i] for i in months26),
    }
    mga = trade["monthly"]["81129289"]
    m26 = [i for i, m in enumerate(mga["months"]) if m.startswith("2026")]
    R["ga_2026"] = {"kg": sum(mga["kg"][i] for i in m26), "eur": sum(mga["eur"][i] for i in m26),
                    "cn_kg": sum(mga["cn_kg"][i] for i in m26)}

    def window(series, first, last):
        idx = [i for i, m in enumerate(series["months"]) if first <= m <= last]
        kg = sum(series["kg"][i] for i in idx)
        return {"kg": kg, "eur": sum(series["eur"][i] for i in idx), "cn_kg": sum(series["cn_kg"][i] for i in idx)}
    R["ga_before"] = window(mga, "2022-08", "2023-07")
    R["ga_after"] = window(mga, "2023-08", "2024-07")
    R["ge_before"] = window(mge, "2022-08", "2023-07")
    R["ge_after"] = window(mge, "2023-08", "2024-07")
    R["ge_aug_sep_2023"] = window(mge, "2023-08", "2023-09")
    R["ge_month"] = dict(zip(mge["months"], mge["cn_kg"]))
    R["ga_month"] = dict(zip(mga["months"], mga["cn_kg"]))
    # Neon basket by value
    ne = {y: year_flow(trade, "28042990", y) for y in A["28042990"]}
    R["ne"] = ne
    R["ne_ua_value"] = {y: origin_share(ne[y], "UA", "eur") for y in ne}
    R["ne_ch_mass"] = {y: origin_share(ne[y], "CH") for y in ne}
    # GaAs / SiC wafers line
    R["x90"] = year_flow(trade, "38180090", "2025")
    # Integrated circuits
    R["ic"] = trade["ic_8542"]["2025"]
    # PRODCOM
    R["prod_si_2025"] = prodcom_row(prod, "20132170", "2025")
    R["prod_poly_2025"] = prodcom_row(prod, "20132160", "2025")
    R["prod_wafer_2025"] = prodcom_row(prod, "20595310", "2025")
    R["prod_wafer_2024"] = prodcom_row(prod, "20595300", "2024")
    R["prod_no_si_2022"] = prodcom_row(prod, "20132170", "2022", "NO")
    R["prod_is_si"] = {y: prodcom_row(prod, "20132170", y, "IS") for y in ("2022", "2024", "2025")}
    R["prod_es_si_2025"] = prodcom_row(prod, "20132170", "2025", "ES")
    R["prod_fr_wafer_2025"] = prodcom_row(prod, "20595310", "2025", "FR")
    R["prod_fi_wafer_2025"] = prodcom_row(prod, "20595310", "2025", "FI")
    # Independent records beside the filing
    F = ev["figures"]
    R["iea_rem_2025"] = F["iea_pvps_2026_total_2025_mt"]["value"] - F["iea_pvps_2026_solar_2025_mt"]["value"]
    R["iea_rem_2025_share"] = R["iea_rem_2025"] / F["iea_pvps_2026_total_2025_mt"]["value"]
    R["iea_rem_2024"] = F["iea_pvps_2025_total_2024_mt"]["value"] - F["iea_pvps_2025_solar_2024_mt"]["value"]
    R["iea_rem_2024_share"] = R["iea_rem_2024"] / F["iea_pvps_2025_total_2024_mt"]["value"]
    R["techcet_share"] = F["techcet_semi_2025_t"]["value"] / (F["techcet_semi_2025_t"]["value"] + F["techcet_solar_2025_t"]["value"])
    m300 = F["meti_300mm_2018"]
    R["meti_days_300"] = m300["year_end_stock_ksqin"] / m300["production_ksqin"] * 365
    mall = F["meti_all_diameters_2018"]
    R["meti_days_all"] = mall["year_end_stock_ksqin"] / mall["production_ksqin"] * 365
    R["meti_300_share"] = m300["production_ksqin"] / mall["production_ksqin"]
    ws = F["wacker_polysilicon_sales_meur"]
    R["wacker_sales"] = ws
    R["ge_price"] = F["usgs_ge_price_usd_kg"]
    ga_w = F["usgs_ga_world_kg"]
    R["usgs_ga_cn_2025"] = ga_w["china_2025"] / ga_w["2025"]
    R["usgs_si"] = {r["country"]: (int(r["kt_2024"]), int(r["kt_2025"])) for r in usgs}
    cn24, w24 = R["usgs_si"]["China"][0], R["usgs_si"]["World total excluding the United States"][0]
    R["usgs_cn_si_2024"] = cn24 / w24
    R["plants"] = plants
    check(R, ev)
    return R


def check(R, ev):
    """Stop when a sentence on the page would no longer match the numbers."""
    def stop(msg):
        raise SystemExit("silicon page: " + msg)
    if not R["polyx"]["2025"]["kg"] > R["poly"]["2025"]["kg"]:
        stop("the EU is no longer a net exporter of polysilicon by mass in 2025")
    if not R["polyx"]["2025"]["eur"] > R["poly"]["2025"]["eur"]:
        stop("the EU is no longer a net exporter of polysilicon by value in 2025")
    if not (R["poly_cn_uv"] < 5 and R["poly_us_uv"] > 30):
        stop("the unit values of China- and US-origin polysilicon no longer show the grade gap the text describes")
    if lead(R["si_2025"])[0] != "NO" or R["si_no_share"] < 0.5:
        stop("Norway is no longer the origin of more than half of silicon-metal imports")
    if not R["si_cn_share"] > 2 * R["si_cn_share_2021"]:
        stop("China's share of silicon-metal imports has not more than doubled since 2021")
    if lead({"by_partner": R["other"]["by_origin"], "kg": R["other"]["imports"]["kg"]})[0] != "JP":
        stop("Japan is no longer the leading origin of non-photovoltaic doped silicon")
    if R["pv_cn"] < 0.95 or R["pv_it"] < 0.9:
        stop("photovoltaic wafers are no longer almost all of Chinese origin and into Italy")
    if not R["other"]["exports"]["eur"] > R["other"]["imports"]["eur"]:
        stop("exports of non-photovoltaic doped silicon no longer exceed imports by value")
    m = R["model_pv_2025"]
    if not (m["low_share"] < m["central_share"] < max(m["high_share"], m["flat_share"])):
        stop("the Modelled photovoltaic share of 2025 is outside its one-at-a-time range")
    if round(100 * R["ga_fall"]) != 56:
        stop("the gallium fall no longer matches Eurostat's -56%")
    if not (R["ge_cn"]["2024"] > 0.85 and R["ge_cn"]["2025"] < 0.6):
        stop("China's share of germanium imports no longer falls from above 85% to below 60%")
    if not R["ge_uv"]["2025"] > 1.5 * R["ge_uv"]["2024"]:
        stop("the germanium import unit value no longer rises by more than half in 2025")
    if R["ga_de_share"] < 0.95:
        stop("Germany no longer takes almost all EU gallium imports")
    if not (R["ge_month"]["2023-09"] < 100 and R["ge_month"]["2023-08"] > 1000):
        stop("China-origin germanium imports no longer show the August 2023 arrivals and the September 2023 gap")
    if round(R["techcet_share"], 3) != 0.024:
        stop("the TECHCET tonnages no longer give the 2.4% share")
    if not (0.04 < R["iea_rem_2025_share"] < 0.06):
        stop("the IEA-PVPS remainder for 2025 is no longer about 5%")
    if round(R["meti_days_300"], 1) != 11.5:
        stop("the METI 300 mm stock no longer gives 11.5 days")
    if round(100 * R["usgs_cn_si_2024"]) != 87:
        stop("USGS no longer gives China 87% of 2024 silicon-metal output")
    from datetime import date
    if (date(2011, 7, 1) - date(2011, 3, 11)).days // 7 != 16:
        stop("the Shirakawa interval is no longer sixteen weeks")
    cn_pv = R["pv"]["by_origin"]["CN"]["kg"] / (R["pv"]["by_origin"]["CN"]["kg"] + R["other"]["by_origin"]["CN"]["kg"])
    if cn_pv < 0.5:
        stop("China-origin doped silicon is no longer mostly photovoltaic wafers in 2026")
    esmc = [r for r in R["plants"] if r["operator"].startswith("ESMC")]
    if not esmc or esmc[0]["capacity"] != "480,000":
        stop("the ESMC capacity quoted in the fab panel no longer matches the register")
    us = R["usgs_si"]
    if not all(us[c][1] < us[c][0] for c in ("France", "Germany", "Iceland")):
        stop("USGS no longer shows lower 2025 output in France, Germany and Iceland")
    es = R["prod_es_si_2025"]["kg"] / 1000 / (us["Spain"][1] * 1000)
    if es < 3:
        stop("the Spanish PRODCOM figure is no longer several times the USGS estimate")
    statuses = {(r["operator"], r["plant"]): r["status"] for r in R["plants"]}
    if statuses.get(("AMG (AMG Silicon; formerly RW silicium)", "Pocking")) != "closed":
        stop("the plant register no longer records the Pocking closure")
    for q in ev["quotes"].values():
        if q["source"] not in ev["sources"]:
            stop("a quotation cites a source that is not in evidence_inputs.json")


# ---------------------------------------------------------------- charts
def bar_chart(title, rows, unit, colour, label_fmt, width=640, bar_h=22, left=150):
    """Horizontal bars, value at the bar end, a <title> on each mark."""
    vmax = max(v for _, v, _ in rows) or 1
    h = 24 + bar_h * len(rows) + 8
    inner = width - left - 90
    parts = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="{escape(title)}">',
             f'<text x="{left}" y="14" font-size="11" fill="{INK}">{escape(unit)}</text>']
    for i, (lab, v, tip) in enumerate(rows):
        y = 24 + i * bar_h
        w = max(1.0, inner * v / vmax)
        parts.append(f'<text x="{left - 8}" y="{y + bar_h * 0.65:.1f}" font-size="12" text-anchor="end" fill="{INK}">{escape(lab)}</text>')
        parts.append(f'<rect x="{left}" y="{y + 3}" width="{w:.1f}" height="{bar_h - 7}" fill="{colour}"><title>{escape(tip)}</title></rect>')
        parts.append(f'<text x="{left + w + 6:.1f}" y="{y + bar_h * 0.65:.1f}" font-size="12" fill="{INK}">{escape(label_fmt(v))}</text>')
    parts.append("</svg>")
    return "".join(parts)


def stacked_years(title, years, china, other, uv, width=640, height=250):
    """Vertical stacked bars (China-origin and other mass) with the unit value printed above each bar."""
    left, bottom, top = 50, height - 30, 40
    n = len(years)
    slot = (width - left - 10) / n
    vmax = max(c + o for c, o in zip(china, other)) or 1
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
             f'<text x="{left}" y="14" font-size="11" fill="{INK}">Tonnes imported (bars) and EUR per kg (above the bars)</text>']
    for i, y in enumerate(years):
        x = left + i * slot + slot * 0.18
        bw = slot * 0.64
        hc = (bottom - top) * china[i] / vmax
        ho = (bottom - top) * other[i] / vmax
        parts.append(f'<rect x="{x:.1f}" y="{bottom - hc:.1f}" width="{bw:.1f}" height="{hc:.1f}" fill="{NAVY}"><title>{y}: {china[i] / 1000:,.1f} t of Chinese declared origin</title></rect>')
        parts.append(f'<rect x="{x:.1f}" y="{bottom - hc - ho:.1f}" width="{bw:.1f}" height="{ho:.1f}" fill="{TEAL}"><title>{y}: {other[i] / 1000:,.1f} t of other declared origins</title></rect>')
        parts.append(f'<text x="{x + bw / 2:.1f}" y="{bottom - hc - ho - 16:.1f}" font-size="10.5" text-anchor="middle" fill="{INK}">{(china[i] + other[i]) / 1000:,.1f} t</text>')
        parts.append(f'<text x="{x + bw / 2:.1f}" y="{bottom - hc - ho - 4:.1f}" font-size="10.5" text-anchor="middle" fill="{AMBER}">€{uv[i]:,.0f}</text>')
        parts.append(f'<text x="{x + bw / 2:.1f}" y="{bottom + 16}" font-size="11" text-anchor="middle" fill="{INK}">{y}</text>')
    parts.append(f'<line x1="{left}" y1="{bottom}" x2="{width - 10}" y2="{bottom}" stroke="{GREY}"/>')
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------- tables
def stage_table(R, trade):
    rows = []
    for code, year in (("28046900", "2025"), ("28046100", "2025"), ("38180010", "2025"), ("38180090", "2025")):
        im = year_flow(trade, code, year)
        ex = year_flow(trade, code, year, "exports")
        lk, ls = lead(im)
        lv, lvs = lead(im, "eur")
        rows.append(f'<tr><th scope="row">CN {code[:4]} {code[4:6]} {code[6:]}<br><span class="sub">{escape(LINE_LABELS[code])}</span></th>'
                    f"{cell(year, '')}{cell(tonnes(im['kg']))}{cell(meur(im['eur']))}{cell(per_kg(im['eur'], im['kg']))}"
                    f"{cell(tonnes(ex['kg']))}{cell(meur(ex['eur']))}"
                    f"<td>{name(lk)} {pct(ls)}</td><td>{name(lv)} {pct(lvs)}</td></tr>")
    for code in ("38180019", "38180011"):
        w = trade["wafer_2026"][code]
        im, ex = w["imports"], w["exports"]
        lk, ls = lead({"by_partner": w["by_origin"], "kg": im["kg"]})
        lv, lvs = lead({"by_partner": w["by_origin"], "eur": im["eur"]}, "eur")
        rows.append(f'<tr><th scope="row">CN {code[:4]} {code[4:6]} {code[6:]}<br><span class="sub">{escape(LINE_LABELS[code])}</span></th>'
                    f"{cell('Jan–Sep 2026', '')}{cell(tonnes(im['kg']))}{cell(meur(im['eur']))}{cell(per_kg(im['eur'], im['kg']))}"
                    f"{cell(tonnes(ex['kg']))}{cell(meur(ex['eur']))}"
                    f"<td>{name(lk)} {pct(ls)}</td><td>{name(lv)} {pct(lvs)}</td></tr>")
    return table("EU-27 trade with countries outside the EU, by customs line. Which origins supply each stage, by mass and by value? "
                 "Tonnes; EUR million; EUR per kg; shares of the line's extra-EU imports in the period.",
                 ["Line", "Period", "Imports t", "Imports EUR m", "EUR/kg", "Exports t", "Exports EUR m",
                  "Leading origin, mass", "Leading origin, value"], rows)


def origins_table(entries, caption, top=7):
    """entries: list of (label, entry with by_partner/kg/eur)."""
    head = ["Origin"] + [f"{lab} t" for lab, _ in entries] + [f"{lab} share of mass" for lab, _ in entries] + \
           [f"{lab} share of value" for lab, _ in entries] + [f"{lab} EUR/kg" for lab, _ in entries]
    origins = []
    for _, e in entries:
        for o in sorted(e["by_partner"], key=lambda k: -e["by_partner"][k]["kg"])[:top]:
            if o not in origins:
                origins.append(o)
    rows = []
    for o in origins:
        tds = []
        for _, e in entries:
            r = e["by_partner"].get(o, {"kg": 0, "eur": 0})
            tds.append(cell(tonnes(r["kg"]) if r["kg"] else "–"))
        for _, e in entries:
            r = e["by_partner"].get(o, {"kg": 0, "eur": 0})
            tds.append(cell(pct(share(r["kg"], e["kg"])) if r["kg"] else "–"))
        for _, e in entries:
            r = e["by_partner"].get(o, {"kg": 0, "eur": 0})
            tds.append(cell(pct(share(r["eur"], e["eur"])) if r["eur"] else "–"))
        for _, e in entries:
            r = e["by_partner"].get(o, {"kg": 0, "eur": 0})
            tds.append(cell(per_kg(r["eur"], r["kg"]) if r["kg"] else "–"))
        rows.append(f'<tr><th scope="row">{name(o)}</th>{"".join(tds)}</tr>')
    tot = []
    for _, e in entries:
        tot.append(cell(tonnes(e["kg"])))
    tot += [cell("100%")] * (2 * len(entries))
    for _, e in entries:
        tot.append(cell(per_kg(e["eur"], e["kg"])))
    rows.append(f'<tr><th scope="row">All origins</th>{"".join(tot)}</tr>')
    return table(caption, head, rows)


def members_table(members, caption, top=6):
    total_kg = sum(v["kg"] for v in members.values())
    rows = []
    for m, v in sorted(members.items(), key=lambda x: -x[1]["kg"])[:top]:
        origins = ", ".join(f"{name(o)} {tonnes(r['kg'])} t" for o, r in list(v["by_origin"].items())[:3])
        rows.append(f'<tr><th scope="row">{name(m)}</th>{cell(tonnes(v["kg"]))}{cell(pct(share(v["kg"], total_kg)))}'
                    f'{cell(meur(v["eur"]))}<td>{origins}</td></tr>')
    return table(caption, ["Importing member state", "Tonnes", "Share of EU mass", "EUR m", "Largest declared origins"], rows)


def plant_table(plants, sources):
    rows = []
    for r in plants:
        cap = escape(r["capacity"]) + (" " + escape(r["capacity_unit"]) if r["capacity_unit"] else "") if r["capacity"] else "not published"
        out = escape(r["output"]) + (" " + escape(r["output_unit"]) if r["output_unit"] else "") if r["output"] else "not published"
        src = sources[r["source"]]
        rows.append(f'<tr><th scope="row">{escape(r["operator"])}, {escape(r["plant"])}<br><span class="sub">{escape(r["stage"])} · {escape(r["country"])}</span></th>'
                    f'<td>{escape(r["status"])}; {escape(r["status_date"])}</td><td>{cap}</td><td>{out}</td>'
                    f'<td>{escape(r["class"])}; <a href="{escape(src["url"])}">{escape(src["title"])}</a></td></tr>')
    return table("Plants in Europe that matter for the page's question. Which plants exist, in what state, and what do they say about capacity and output? "
                 "Capacity is what a plant can make; output is what it made. Blank cells were not published in any document obtained.",
                 ["Operator and plant", "Status, with date", "Capacity", "Output", "Class and source"], rows)


def q(ev, key, with_source=True):
    item = ev["quotes"][key]
    src = ev["sources"][item["source"]]
    text = f"“{escape(item['text'])}”"
    if with_source:
        text += f' (<a href="{escape(src["url"])}">{escape(src["title"])}</a>, {escape(item["locator"])})'
    return text


def src_link(ev, key, label=None):
    s = ev["sources"][key]
    return f'<a href="{escape(s["url"])}">{escape(label or s["title"])}</a>'


def published_table(ev, R):
    def row(topic, what, cls, source):
        return f'<tr><th scope="row">{topic}</th><td>{what}</td><td>{cls}</td><td>{source}</td></tr>'
    rows = [
        row("Qualification of a wafer", q(ev, "sia_qualified", False), "industry association statement",
            src_link(ev, "sia_filing_2025", "SIA filing, August 2025, p. 6")),
        row("Qualification of a new supplier", q(ev, "siltronic_new_suppliers", False) + ". No duration is given.", "company statement",
            src_link(ev, "siltronic_ar2025", "Siltronic Annual Report 2025, p. 41")),
        row("Qualified alternatives inside one supplier", q(ev, "siltronic_locations", False), "company statement",
            src_link(ev, "siltronic_ar2025", "Siltronic Annual Report 2025, p. 41")),
        row("From start of a new fab to customer qualification", q(ev, "siltronic_singapore", False), "company statement",
            src_link(ev, "siltronic_ar2025", "Siltronic Annual Report 2025, p. 23")),
        row("Approval by chip customers", q(ev, "infineon_approval", False), "company statement",
            src_link(ev, "infineon_ar2025", "Infineon Annual Report 2025, p. 75")),
        row("Equipment for wafer making", q(ev, "sumco_equipment", False), "company statement",
            src_link(ev, "sumco_risk", "SUMCO, business risks, item 7")),
        row("Spare capacity", q(ev, "swd_spare", False), "official study",
            src_link(ev, "swd_2022_147", "Commission SWD(2022) 147, p. 13")),
        row("Recovery time after a demand surge", q(ev, "swd_recover", False), "official study",
            src_link(ev, "swd_2022_147", "Commission SWD(2022) 147, p. 13")),
        row("Lead times in 2021", q(ev, "swd_leadtimes", False), "official study",
            src_link(ev, "swd_2022_147", "Commission SWD(2022) 147, p. 14")),
        row("Time to build a fab", q(ev, "bcg_build", False), "industry association study",
            src_link(ev, "sia_bcg_2021", "SIA and BCG, April 2021, p. 45")),
        row("Utilisation of advanced fabs", q(ev, "gw_util", False) + ". The company cites unnamed data.", "company statement",
            src_link(ev, "globalwafers_ar2025", "GlobalWafers 2025 Annual Report, p. 118")),
        row("Contracted wafer volumes", q(ev, "siltronic_backlog", False) + f" Siltronic's 2025 sales were EUR {ev['figures']['siltronic_sales_2025_meur']['value']:,.1f} million.",
            "company statement", src_link(ev, "siltronic_ar2025", "Siltronic Annual Report 2025, pp. 2 and 139")),
        row("Stocks held by wafer makers",
            f"Wafer makers in Japan held {ev['figures']['meti_300mm_2018']['year_end_stock_ksqin']:,} thousand square inches of 300 mm wafers at the end of 2018, "
            f"against {ev['figures']['meti_300mm_2018']['production_ksqin']:,} thousand produced in the year: {R['meti_days_300']:.1f} days of output "
            f"({R['meti_days_all']:.1f} days for all diameters). The division is the Atlas's. Japan stopped publishing the series after 2018.",
            "official statistic", src_link(ev, "meti_2021", "METI Current Production Statistics, form 9060")),
        row("Replacement time after a plant stopped",
            "Shin-Etsu's Shirakawa wafer plant: stopped on 11 March 2011, shipped from stock from 11 April, partial restart on 20 April, "
            "full-scale operation from the end of June, pre-earthquake capacity on 1 July 2011. The group raised output at its other bases meanwhile. "
            "The record is below.", "company statement", src_link(ev, "shinetsu_2011_11", "Shin-Etsu releases, March to July 2011")),
    ]
    return table("What is published on qualified alternatives, spare capacity and replacement times. What can a buyer count on when a supplier stops? "
                 "Quotations are exact; the class is the kind of document.", ["Topic", "What the document says", "Class", "Source"], rows)


def shares_table(ev, R):
    F = ev["figures"]
    rows = [
        '<tr><th scope="row">Six largest wafer makers</th><td>92% of the global silicon wafer market</td><td>no year, basis or source given</td>'
        f'<td>industry association statement in a trade-remedy filing; {src_link(ev, "sia_filing_2025", "SIA, p. 6")}</td></tr>',
        '<tr><th scope="row">Top five wafer makers</th><td>over 90% of global market share</td><td>basis: “financial disclosures from industry peers”</td>'
        f'<td>company statement; {src_link(ev, "globalwafers_ar2025", "GlobalWafers Annual Report 2025, p. 130")}</td></tr>',
        '<tr><th scope="row">GlobalWafers</th><td>approximately 15–20% of global semiconductor wafer output, ranking third</td><td>same basis</td>'
        f'<td>company statement; {src_link(ev, "globalwafers_ar2025", "GlobalWafers Annual Report 2025, p. 130")}</td></tr>',
        '<tr><th scope="row">Five largest makers, Siltronic among them</th><td>roughly 75% of global demand</td><td>no year or basis given</td>'
        f'<td>company statement; {src_link(ev, "siltronic_ar2025", "Siltronic Annual Report 2025, p. 20")}</td></tr>',
        '<tr><th scope="row">Wafer makers by home country</th><td>Japan 56%, Taiwan 16%, Germany 14%, South Korea 10%, China under 5%</td><td>about 2020; market share by headquarters</td>'
        f'<td>official study citing a research centre; {src_link(ev, "whitehouse_2021", "White House 100-day review, June 2021, p. 46")}</td></tr>',
        f'<tr><th scope="row">Semiconductor share of polysilicon</th><td>{pct(R["techcet_share"])} of 2025 demand by weight</td><td>forecast</td>'
        f'<td>TECHCET forecast reported in an SIA filing; {src_link(ev, "sia_filing_2025", "SIA, pp. 3-5")}</td></tr>',
        f'<tr><th scope="row">Polysilicon not made for solar cells</th><td>about {R["iea_rem_2025"] * 1000:,.0f} thousand tonnes of {F["iea_pvps_2026_total_2025_mt"]["value"]} million in 2025 ({pct(R["iea_rem_2025_share"], 0)}); '
        f'about {R["iea_rem_2024"] * 1000:,.0f} thousand of {F["iea_pvps_2025_total_2024_mt"]["value"]} million in 2024 ({pct(R["iea_rem_2024_share"], 0)})</td>'
        '<td>production; the Atlas subtracts the rounded solar figure from the rounded total, so the remainder is approximate and is not labelled semiconductor by the source</td>'
        f'<td>official study; {src_link(ev, "iea_pvps_2026", "IEA PVPS Trends 2026")} and {src_link(ev, "iea_pvps_2025", "2025")}</td></tr>',
        '<tr><th scope="row">Solar share of polysilicon demand</th><td>90%</td><td>about 2020</td>'
        f'<td>official study; {src_link(ev, "whitehouse_2021", "White House 100-day review, p. 45")}</td></tr>',
        f'<tr><th scope="row">High-purity polysilicon made in Japan</th><td>{F["meti_japan_hp_poly_t"]["2017"]:,.0f} t (2017); {F["meti_japan_hp_poly_t"]["2018"]:,.0f} t (2018); confidential since</td><td>production</td>'
        f'<td>official statistic; {src_link(ev, "meti_2021", "METI form 9060")}. IEA PVPS 2026: {q(ev, "iea26_kj", False)}.</td></tr>',
    ]
    return table("Records beside the filing's figures. Do other documents give the same concentration of wafer makers and the same chip-grade share of polysilicon?",
                 ["Measure", "Figure", "Year and basis", "Class and source"], rows)


def series_table(ev):
    rows = [
        '<tr><th scope="row">EU Combined Nomenclature</th><td>to 2025: all doped silicon in one line (CN 3818 00 10). From 1 January 2026: photovoltaic wafers, rectangular and at most 200 µm thick (CN 3818 00 11), apart from other doped silicon (CN 3818 00 19). Other doped elements and compounds in CN 3818 00 90.</td><td>none</td>'
        f'<td>{src_link(ev, "cn_text", "Eurostat CN texts")}</td></tr>',
        '<tr><th scope="row">US tariff schedule, statistical suffixes</th><td>gallium arsenide (.10), polycrystalline silicon (.20), silicon carbide (.30); monocrystalline silicon round, made to SEMI M1 for semiconductors (.40), pseudo-square or rectangular for solar cells (.45), other (.50); other (.91)</td><td>none</td>'
        f'<td>{src_link(ev, "hts_ch38", "HTS 2026, chapter 38, notes 2 and 3")}</td></tr>',
        '<tr><th scope="row">Japan tariff schedule</th><td>doped silicon in discs and wafers (3818.00-010); other (-020)</td><td>none</td>'
        f'<td>{src_link(ev, "japan_tariff", "Japan Customs, 1 January 2026")}</td></tr>',
        '<tr><th scope="row">Japan production statistics (METI form 9060)</th><td>silicon wafers made in Japan: production, sales, stocks</td><td>5 inches or less, 6, 8, and 12 inches or more; published for 2017 and 2018, confidential since 2019</td>'
        f'<td>{src_link(ev, "meti_2021", "METI yearbook 2021")}</td></tr>',
        '<tr><th scope="row">EU PRODCOM</th><td>to 2024 one code for doped elements and compounds (20.59.53); from 2025 doped silicon (20.59.53.10) apart from other elements and compounds (20.59.53.20)</td><td>none</td>'
        f'<td>{src_link(ev, "prodcom", "Eurostat PRODCOM")}</td></tr>',
        '<tr><th scope="row">SEMI shipment statistics (public releases)</th><td>world area shipped and revenue, semiconductor wafers only; solar excluded</td><td>none in the public releases</td>'
        f'<td>{src_link(ev, "sia_filing_2025", "industry association")}; see the chart below</td></tr>',
    ]
    return table("What each official series separates. Can any public series give wafers by diameter or by use?",
                 ["Series", "What it separates", "Diameter", "Source"], rows)


def episode_table(ev):
    def row(date, actor, what, cls, key=None, source=None):
        return f'<tr><th scope="row">{date}</th><td>{actor}</td><td>{what}</td><td>{cls}</td><td>{source or ""}</td></tr>'
    Q = ev["quotes"]
    rows = [
        row("3 July 2023", "MOFCOM and China Customs", f"{q(ev, 'mofcom23_art1', False)} (“{escape(Q['mofcom23_art1']['translation'])}”). The list names eight gallium items and six germanium items, from the metals to gallium arsenide and germanium dioxide.",
            "official text", None, src_link(ev, "mofcom_2023_23", "Announcement No. 23 of 2023, art. 1")),
        row("1 August 2023", "MOFCOM and China Customs", f"{q(ev, 'mofcom23_art8', False)} (“{escape(Q['mofcom23_art8']['translation'])}”)", "official text", None,
            src_link(ev, "mofcom_2023_23", "art. 8")),
        row("August and September 2023", "USGS", q(ev, "usgs24_ge", False), "official statistic (US)", None, src_link(ev, "usgs_mcs2024_ge", "MCS 2024, germanium, p. 81")),
        row("2023", "Umicore (germanium refiner, Belgium)", q(ev, "umicore_ge", False), "company statement", None, src_link(ev, "umicore_2023", "Integrated Annual Report 2023")),
        row("3 December 2024", "MOFCOM", f"{q(ev, 'mofcom46_art2', False)} (“{escape(Q['mofcom46_art2']['translation'])}”)", "official text", None,
            src_link(ev, "mofcom_2024_46", "Announcement No. 46 of 2024, art. 2")),
        row("9 November 2025", "MOFCOM", f"Article 2 of No. 46 suspended until 27 November 2026: {q(ev, 'mofcom72', False)}", "official text", None,
            src_link(ev, "mofcom_2025_72", "Announcement No. 72 of 2025")),
        row("23 November 2026", "MOFCOM", f"Suspension extended from 28 November 2026 to 27 January 2027: {q(ev, 'mofcom59', False)}", "official text", None,
            src_link(ev, "mofcom_2026_59", "Announcement No. 59 of 2026")),
        row("2026", "USGS", q(ev, "usgs26_ge_exports", False), "official statistic (US)", None, src_link(ev, "usgs_mcs2026_ge", "MCS 2026, germanium")),
        row("2026", "USGS", q(ev, "usgs26_ge_price", False) + " (Europe, January to October 2025)", "price assessment reported by an official statistic", None,
            src_link(ev, "usgs_mcs2026_ge", "MCS 2026, germanium")),
        row("June 2026", "Eurostat", q(ev, "eurostat_ga", False) + " The causal wording is Eurostat's.", "official statistics publication", None,
            src_link(ev, "eurostat_crm", "Statistics Explained")),
    ]
    return table("Dated records of the gallium and germanium controls. What did the authorities decide, and what did the records show afterwards? "
                 "Chinese texts quoted as published, with the Atlas's translation.", ["Date", "Body", "Record", "Class", "Source"], rows)


def gage_table(R):
    rows = []
    for y in sorted(R["ga"]):
        if y < "2019":
            continue
        ga, ge = R["ga"][y], R["ge"][y]
        rows.append(f'<tr><th scope="row">{y}</th>{cell(tonnes(ga["kg"], 1))}{cell(pct(R["ga_cn"][y]))}{cell(per_kg(ga["eur"], ga["kg"]))}'
                    f'{cell(tonnes(ge["kg"], 1))}{cell(pct(R["ge_cn"][y]))}{cell(per_kg(ge["eur"], ge["kg"]))}</tr>')
    g = R["ga_2026"]
    e = R["ge_2026"]
    rows.append(f'<tr><th scope="row">Jan–Sep 2026</th>{cell(tonnes(g["kg"], 1))}{cell(pct(share(g["cn_kg"], g["kg"])))}{cell(per_kg(g["eur"], g["kg"]))}'
                f'{cell(tonnes(e["kg"], 1))}{cell(pct(share(e["cn_kg"], e["kg"])))}{cell(per_kg(e["eur"], e["kg"]))}</tr>')
    return table("EU-27 imports from outside the EU of unwrought gallium (CN 8112 92 89) and unwrought germanium (CN 8112 92 95). How much came in, how much from China, and at what declared value? "
                 "Tonnes; share of mass of Chinese declared origin; EUR per kg.",
                 ["Year", "Gallium t", "Gallium, China share", "Gallium EUR/kg", "Germanium t", "Germanium, China share", "Germanium EUR/kg"], rows)


def inputs_table(trade):
    rows = []
    for code in ("81129289", "81129295", "28042990", "28111100", "28129000", "28256000", "38180090"):
        im = year_flow(trade, code, "2025")
        ex = year_flow(trade, code, "2025", "exports")
        lk, ls = lead(im)
        lv, lvs = lead(im, "eur")
        verdict = {"81129289": "single product", "81129295": "single product", "28042990": "basket of three gases",
                   "28111100": "single product, all grades", "28129000": "basket: nitrogen trifluoride with other halides",
                   "28256000": "basket: germanium oxides with zirconium dioxide", "38180090": "basket: gallium arsenide, silicon carbide and other doped compounds"}[code]
        rows.append(f'<tr><th scope="row">CN {code[:4]} {code[4:6]} {code[6:]}<br><span class="sub">{escape(LINE_LABELS[code])}</span></th>'
                    f'<td>{verdict}</td>{cell(tonnes(im["kg"], 1))}{cell(meur(im["eur"]))}{cell(tonnes(ex["kg"], 1))}{cell(meur(ex["eur"]))}'
                    f'<td>{name(lk)} {pct(ls)}</td><td>{name(lv)} {pct(lvs)}</td></tr>')
    return table("Gases and chemicals with their own customs lines, EU-27 extra-EU trade in 2025. Where do the chain's other inputs come from, and does the line hold only that input? "
                 "Tonnes and EUR million.", ["Line", "What the line holds", "Imports t", "Imports EUR m", "Exports t", "Exports EUR m",
                                             "Leading origin, mass", "Leading origin, value"], rows)


# ---------------------------------------------------------------- old static tables (kept)
def replace_content(article, tag, element_id, content):
    pattern = rf'(<{tag} id="{element_id}"[^>]*>).*?(</{tag}>)'
    article, matches = re.subn(pattern, lambda m: m[1] + content + m[2], article, flags=re.DOTALL)
    if matches != 1:
        raise ValueError(f"Expected one {tag} with id {element_id}, found {matches}")
    return article


def render_static_tables(article, data, trade):
    by_type = data["fab_capacity_by_type_2025"]["types"]
    capacity_rows = []
    for chip in by_type:
        leaders = "".join(f'<td>{escape(leader["economy"])} · {leader["value"]:.2f}</td>' for leader in chip["leaders"])
        capacity_rows.append(f'<tr><th scope="row">{escape(chip["type"])}</th>{leaders}</tr>')
    suppliers = data["electronic_grade_polysilicon"]["snapshot_2025"]["major_suppliers"]
    supplier_rows = [f'<tr><th scope="row">{escape(row["company"])}</th><td>{escape(row["home"])}</td></tr>' for row in suppliers]
    year = trade["years"][-1]
    trade_rows = []
    for code, (label, scope, flag) in TRADE_CATEGORIES.items():
        row = trade["years_data"][str(year)][code]
        usd = row["world_usd"]
        money = f"${usd / 1e9:.1f}B" if usd >= 1e9 else f"${int(usd / 1e6 + 0.5)}M"
        share_ = int(row["china_export_share"] * 100 + 0.5)
        trade_rows.append(
            f'<tr data-hs-code="{code}"><th scope="row" class="tradecell"><b>{code}</b><span>{escape(label)}</span></th>'
            f'<td data-trade-value>{money}</td><td data-china-share>{share_}%</td>'
            f'<td><span class="{flag}">{escape(scope)}</span></td></tr>')
    for element_id, rows in (("type-body", capacity_rows), ("poly-body", supplier_rows), ("trade-body", trade_rows)):
        article = replace_content(article, "tbody", element_id, "\n" + "\n".join(rows) + "\n")
    return replace_content(article, "span", "trade-year", str(year))


def check_polysilicon_forecast(article, data):
    """The 2025 demand forecast is TECHCET's, reported by SIA: the page must label it as the filing does."""
    poly = data["electronic_grade_polysilicon"]
    chip = next(row for row in poly["global_volume"] if row["year"] == 2025)
    solar = poly["snapshot_2025"]["solar_grade_demand_forecast_tonnes"]
    share_ = chip["tonnes"] / (chip["tonnes"] + solar)
    if round(share_, 3) != poly["snapshot_2025"]["semiconductor_share_of_all_polysilicon_demand"]:
        raise SystemExit("silicon page: the forecast tonnages no longer give the 2.4% share")
    box = re.search(r'<div class="v">2\.4%</div><div class="l">(.*?)</div></div>', article, flags=re.DOTALL)
    callout = re.search(r"<b>Demand and production\.</b>(.*?)</div>", article, flags=re.DOTALL)
    if not box or not callout or any(chip["forecast_by"] not in part[1] or "SIA forecast" in part[1] for part in (box, callout)):
        raise SystemExit("silicon page: the 2025 polysilicon forecast is not attributed to " + chip["forecast_by"])


def check_page(article):
    if re.search(r"\$[A-Za-z_]", re.sub(r"<script>.*?</script>", "", article, flags=re.DOTALL)):
        raise SystemExit("silicon page: an unfilled template name remains")
    if re.search(r'class="[^"]*\bchart\b', article):
        raise SystemExit("silicon page: the class name 'chart' is used")
    if "—" in re.sub(r"<(title|script|style)>.*?</\1>", "", article, flags=re.DOTALL).split("<article>")[1].split("</article>")[0]:
        raise SystemExit("silicon page: an em-dash appears in the running text")
    for word in ("dominate", "stranglehold", "weaponis", "crisis"):
        body = article.split("<article>")[1].split("</article>")[0]
        body = re.sub(r"“[^”]*”", "", body)
        if word in body.lower():
            raise SystemExit(f"silicon page: the word '{word}' appears outside a quotation")


# ---------------------------------------------------------------- page values
def page_values(R, ev, trade, prod):
    V = {}
    si = R["si_2025"]
    V["si_t"] = tonnes(si["kg"])
    V["si_meur"] = meur(si["eur"])
    V["si_meur_2022"] = meur(R["si_value_2022"])
    V["si_no"] = pct(R["si_no_share"])
    V["si_no_v"] = pct(R["si_no_share_value"])
    V["si_cn"] = pct(R["si_cn_share"])
    V["si_cn_v"] = pct(R["si_cn_share_value"])
    V["si_cn_2021"] = pct(R["si_cn_share_2021"])
    V["si_x_t"] = tonnes(R["si_exports"]["kg"])
    p, px = R["poly"], R["polyx"]
    V["poly_im_t"] = tonnes(p["2025"]["kg"])
    V["poly_im_meur"] = meur(p["2025"]["eur"])
    V["poly_x_t"] = tonnes(px["2025"]["kg"])
    V["poly_x_meur"] = meur(px["2025"]["eur"])
    V["poly_x_t_2022"] = tonnes(px["2022"]["kg"])
    V["poly_x_fall"] = pct(R["polyx_fall"], 0)
    V["poly_x_cn_2022"] = pct(R["polyx_cn_2022"])
    V["poly_x_cn_2025"] = pct(R["polyx_cn_2025"])
    V["poly_cn"] = pct(R["poly_cn_share"])
    V["poly_cn_v"] = pct(R["poly_cn_share_value"])
    V["poly_us_v"] = pct(R["poly_us_share_value"])
    V["poly_cn_uv"] = f"{R['poly_cn_uv']:.1f}"
    V["poly_us_uv"] = f"{R['poly_us_uv']:.1f}"
    ws = R["wacker_sales"]
    V["wacker_2022"] = f"{ws['2022']:,.1f}"
    V["wacker_2025"] = f"{ws['2025']:,.1f}"
    V["wf_t"] = tonnes(R["wf_2025"]["kg"])
    V["wf_meur"] = meur(R["wf_2025"]["eur"])
    V["wf_jp"] = pct(R["wf_jp"])
    V["wf_jp_v"] = pct(R["wf_jp_value"])
    V["wf_cn"] = pct(R["wf_cn"])
    V["wf_cn_v"] = pct(R["wf_cn_value"])
    V["wf_x_meur"] = meur(R["wf_x_2025"]["eur"])
    pv, other = R["pv"], R["other"]
    V["pv_t"] = tonnes(pv["imports"]["kg"])
    V["pv_meur"] = meur(pv["imports"]["eur"])
    V["pv_uv"] = per_kg(pv["imports"]["eur"], pv["imports"]["kg"])
    V["pv_cn"] = pct(R["pv_cn"])
    V["pv_it"] = pct(R["pv_it"])
    V["pv_it_t"] = tonnes(pv["members"]["IT"]["kg"])
    V["oth_t"] = tonnes(other["imports"]["kg"])
    V["oth_meur"] = meur(other["imports"]["eur"])
    V["oth_uv"] = per_kg(other["imports"]["eur"], other["imports"]["kg"])
    V["oth_x_t"] = tonnes(other["exports"]["kg"])
    V["oth_x_meur"] = meur(other["exports"]["eur"])
    V["oth_jp"] = pct(R["other_jp"])
    V["oth_jp_v"] = pct(R["other_jp_value"])
    V["oth_cn"] = pct(R["other_cn"])
    V["oth_cn_v"] = pct(R["other_cn_value"])
    V["pv_mass_share"] = pct(R["pv_mass_share_2026"])
    V["pv_value_share"] = pct(R["pv_value_share_2026"])
    m = R["model_pv_2025"]
    V["m_central_t"] = tonnes(m["central_kg"])
    V["m_central"] = pct(m["central_share"], 0)
    V["m_low_t"] = tonnes(m["low_kg"])
    V["m_low"] = pct(m["low_share"], 0)
    V["m_high_t"] = tonnes(m["high_kg"])
    V["m_high"] = pct(m["high_share"], 0)
    V["m_flat"] = pct(m["flat_share"], 0)
    V["m_flat_t"] = tonnes(m["flat_kg"])
    V["m_chip_t"] = tonnes(R["wf_2025"]["kg"] - m["central_kg"])
    oth_m = other["members"]
    tot = sum(v["kg"] for v in oth_m.values())
    V["oth_de"] = pct(share(oth_m["DE"]["kg"], tot))
    V["oth_fr"] = pct(share(oth_m["FR"]["kg"], tot))
    # gallium and germanium
    V["ga_2022_t"] = tonnes(R["ga"]["2022"]["kg"], 1)
    V["ga_2025_t"] = tonnes(R["ga"]["2025"]["kg"], 1)
    V["ga_fall"] = pct(R["ga_fall"], 0)
    V["ga_cn_2022"] = pct(R["ga_cn"]["2022"])
    V["ga_cn_2025"] = pct(R["ga_cn"]["2025"])
    V["ga_de"] = pct(R["ga_de_share"], 0)
    V["ga_uv_2021"] = per_kg(R["ga"]["2021"]["eur"], R["ga"]["2021"]["kg"])
    V["ga_uv_2022"] = per_kg(R["ga"]["2022"]["eur"], R["ga"]["2022"]["kg"])
    V["ga_uv_2025"] = per_kg(R["ga"]["2025"]["eur"], R["ga"]["2025"]["kg"])
    V["ga_uv_2026"] = per_kg(R["ga_2026"]["eur"], R["ga_2026"]["kg"])
    V["ga_cn_before"] = pct(share(R["ga_before"]["cn_kg"], R["ga_before"]["kg"]))
    V["ga_cn_after"] = pct(share(R["ga_after"]["cn_kg"], R["ga_after"]["kg"]))
    V["ga_before_t"] = tonnes(R["ga_before"]["kg"], 1)
    V["ga_after_t"] = tonnes(R["ga_after"]["kg"], 1)
    V["ge_cn_2024"] = pct(R["ge_cn"]["2024"])
    V["ge_cn_2025"] = pct(R["ge_cn"]["2025"])
    V["ge_uv_2024"] = per_kg(R["ge"]["2024"]["eur"], R["ge"]["2024"]["kg"])
    V["ge_uv_2025"] = per_kg(R["ge"]["2025"]["eur"], R["ge"]["2025"]["kg"])
    V["ge_uv_2026"] = per_kg(R["ge_2026"]["eur"], R["ge_2026"]["kg"])
    V["ge_2026_t"] = tonnes(R["ge_2026"]["kg"], 1)
    V["ge_2024_t"] = tonnes(R["ge"]["2024"]["kg"], 1)
    V["ge_2025_t"] = tonnes(R["ge"]["2025"]["kg"], 1)
    V["ge_cn_2023_08"] = f"{R['ge_month']['2023-08']:,}"
    V["ge_cn_2023_09"] = f"{R['ge_month']['2023-09']:,}"
    V["ge_cn_2023_10"] = f"{R['ge_month']['2023-10']:,}"
    V["ge_before_cn_month"] = f"{R['ge_before']['cn_kg'] / 12:,.0f}"
    gp = R["ge_price"]
    V["ge_usd_2022"] = f"{gp['2022']:,}"
    V["ge_usd_2025"] = f"{gp['2025']:,}"
    # neon
    V["ne_ua_2021"] = pct(R["ne_ua_value"]["2021"])
    V["ne_ua_2022"] = pct(R["ne_ua_value"]["2022"])
    V["ne_ua_2017"] = pct(R["ne_ua_value"]["2017"])
    V["ne_ch_2024"] = pct(R["ne_ch_mass"]["2024"])
    V["ne_2021_meur"] = meur(R["ne"]["2021"]["eur"])
    V["ne_2022_meur"] = meur(R["ne"]["2022"]["eur"])
    # GaAs/SiC line and chips
    x90 = R["x90"]
    V["x90_t"] = tonnes(x90["kg"])
    V["x90_meur"] = meur(x90["eur"])
    V["x90_cn"] = pct(origin_share(x90, "CN"))
    V["x90_cn_v"] = pct(origin_share(x90, "CN", "eur"))
    ic = R["ic"]
    V["ic_bn"] = f"{ic['eur'] / 1e9:.1f}"
    V["ic_t"] = tonnes(ic["kg"])
    top = list(ic["by_partner"].items())[:3]
    V["ic_top"] = ", ".join(f"{name(o)} {pct(share(r['eur'], ic['eur']))}" for o, r in top)
    V["ic_ratio"] = f"{ic['eur'] / R['wf_2025']['eur']:.0f}"
    # PRODCOM
    ps = R["prod_si_2025"]
    V["prod_si_t"] = tonnes(ps["kg"])
    V["prod_si_base_t"] = tonnes(ps["kg_rounding_base"])
    pp = R["prod_poly_2025"]
    V["prod_poly_t"] = tonnes(pp["kg"])
    V["prod_poly_base_t"] = tonnes(pp["kg_rounding_base"])
    V["prod_poly_meur"] = meur(pp["eur"])
    V["prod_poly_base_meur"] = meur(pp["eur_rounding_base"])
    pw = R["prod_wafer_2025"]
    V["prod_wf_t"] = tonnes(pw["kg"])
    V["prod_wf_base_t"] = tonnes(pw["kg_rounding_base"])
    V["prod_wf_meur"] = meur(pw["eur"])
    V["prod_wf_base_meur"] = meur(pw["eur_rounding_base"])
    V["prod_fr_wf_t"] = tonnes(R["prod_fr_wafer_2025"]["kg"])
    V["prod_fr_wf_meur"] = meur(R["prod_fr_wafer_2025"]["eur"])
    V["prod_fi_wf_t"] = tonnes(R["prod_fi_wafer_2025"]["kg"], 1)
    V["prod_fi_wf_meur"] = meur(R["prod_fi_wafer_2025"]["eur"])
    V["prod_no_si_2022_t"] = tonnes(R["prod_no_si_2022"]["kg"])
    V["prod_is_2022_t"] = tonnes(R["prod_is_si"]["2022"]["kg"])
    V["prod_is_2025_t"] = tonnes(R["prod_is_si"]["2025"]["kg"])
    V["prod_es_2025_t"] = tonnes(R["prod_es_si_2025"]["kg"])
    us = R["usgs_si"]
    V["usgs_fr"] = f"{us['France'][0]} and {us['France'][1]}"
    V["usgs_de"] = f"{us['Germany'][0]} and {us['Germany'][1]}"
    V["usgs_no"] = f"{us['Norway'][0]} and {us['Norway'][1]}"
    V["usgs_is"] = f"{us['Iceland'][0]} and {us['Iceland'][1]}"
    V["usgs_es"] = f"{us['Spain'][0]} and {us['Spain'][1]}"
    V["usgs_cn_share_2024"] = pct(R["usgs_cn_si_2024"], 0)
    V["techcet"] = pct(R["techcet_share"])
    V["iea_rem_2025"] = pct(R["iea_rem_2025_share"], 0)
    V["iea_rem_2024"] = pct(R["iea_rem_2024_share"], 0)
    V["meti_days"] = f"{R['meti_days_300']:.1f}"
    V["meti_300_share"] = pct(R["meti_300_share"], 0)
    V["comext_stamp"] = "13 November 2026"
    for key in ("shinetsu_stop", "shinetsu_stock", "shinetsu_restart", "shinetsu_full", "shinetsu_other_bases",
                "shinetsu_recovered", "wacker_2017_stop", "wacker_2017_volume", "wacker_2018_full", "sia_neon"):
        V[key] = q(ev, key, False)
    V["wacker_own_si_q"] = q(ev, "wacker_own_si", False)
    V["uv_ratio"] = f"{(other['imports']['eur'] / other['imports']['kg']) / (pv['imports']['eur'] / pv['imports']['kg']):.0f}"
    V["byline_iso"], V["byline_date"] = BYLINE_DATE
    # tables and charts
    V["stage_table"] = stage_table(R, trade)
    V["si_origins"] = origins_table([("2021", year_flow(trade, "28046900", "2021")), ("2025", R["si_2025"])],
                                    "Silicon metal (CN 2804 69 00), EU-27 imports by declared origin. Which countries supply Europe's silicon metal, and has that changed since 2021? Tonnes; shares of mass and of value; EUR per kg.")
    V["poly_origins"] = origins_table([("2022", p["2022"]), ("2025", p["2025"])],
                                      "Polysilicon (CN 2804 61 00), EU-27 imports by declared origin. Do the two grades show in the declared values? Tonnes; shares; EUR per kg.", top=6)
    V["wafer_origins_2026"] = origins_table(
        [("PV wafers", {"by_partner": pv["by_origin"], "kg": pv["imports"]["kg"], "eur": pv["imports"]["eur"]}),
         ("Other doped silicon", {"by_partner": other["by_origin"], "kg": other["imports"]["kg"], "eur": other["imports"]["eur"]})],
        "Doped silicon, January to September 2026, the first months with a separate photovoltaic line. Who supplies doped silicon other than photovoltaic wafers? Tonnes; shares; EUR per kg.", top=8)
    V["wafer_origins_2025"] = origins_table([("2025", R["wf_2025"])],
                                            "Doped silicon, all forms (CN 3818 00 10), EU-27 imports by declared origin in 2025, the last year of the single line. Tonnes; shares; EUR per kg.", top=8)
    V["wafer_members_2025"] = members_table(R["wf_members_2025"], "Doped silicon (CN 3818 00 10), 2025, by importing member state. Where does the line enter the EU? Tonnes; EUR million.")
    V["other_members_2026"] = members_table(other["members"], "Doped silicon other than photovoltaic wafers (CN 3818 00 19), January to September 2026, by importing member state. Tonnes; EUR million.")
    V["inputs_table"] = inputs_table(trade)
    V["plant_table"] = plant_table(R["plants"], ev["sources"])
    V["published_table"] = published_table(ev, R)
    V["shares_table"] = shares_table(ev, R)
    V["series_table"] = series_table(ev)
    V["episode_table"] = episode_table(ev)
    V["gage_table"] = gage_table(R)
    yrs = [y for y in sorted(R["ge"]) if y >= "2019"]
    V["ge_chart"] = stacked_years("EU imports of unwrought germanium by year, Chinese declared origin and other",
                                  yrs, [R["ge"][y]["by_partner"].get("CN", {"kg": 0})["kg"] for y in yrs],
                                  [R["ge"][y]["kg"] - R["ge"][y]["by_partner"].get("CN", {"kg": 0})["kg"] for y in yrs],
                                  [R["ge_uv"][y] for y in yrs])
    V["ga_chart"] = stacked_years("EU imports of unwrought gallium by year, Chinese declared origin and other",
                                  yrs, [R["ga"][y]["by_partner"].get("CN", {"kg": 0})["kg"] for y in yrs],
                                  [R["ga"][y]["kg"] - R["ga"][y]["by_partner"].get("CN", {"kg": 0})["kg"] for y in yrs],
                                  [R["ga_uv"][y] for y in yrs])
    orig = sorted(other["by_origin"].items(), key=lambda x: -x[1]["kg"])[:8]
    V["wafer_chart"] = bar_chart("Doped silicon other than photovoltaic wafers, EU imports January to September 2026 by declared origin, tonnes",
                                 [(name(o), r["kg"] / 1000, f"{name(o)}: {r['kg'] / 1000:,.1f} t, EUR {r['eur'] / 1e6:,.1f} million") for o, r in orig],
                                 "Tonnes, January to September 2026", TEAL, lambda v: f"{v:,.0f} t")
    return V


# ---------------------------------------------------------------- tables zip
def write_csv(bundle, name_, columns, rows):
    text = StringIO(newline="")
    writer = csv.writer(text)
    writer.writerow(columns)
    writer.writerows(rows)
    entry = ZipInfo(name_)
    entry.create_system = 0
    bundle.writestr(entry, text.getvalue().encode("utf-8"))


def sourcing_values(trade, R):
    """The sourcing section: figures (with their checks) and the names the template fills."""
    links, evidence, monthly, mirror, codes = sourcing.load()
    S = sourcing.evaluate(links, evidence, monthly, mirror, codes, trade, R["usgs_cn_si_2024"])
    return S, sourcing.page_values(S, R)


def tables_zip(data, baci, eu, S=None):
    fab = data["fab_capacity_share"]
    regions = ("US", "Europe", "Japan", "Korea", "Taiwan", "China", "Other")
    by_type = data["fab_capacity_by_type_2025"]
    suppliers = data["electronic_grade_polysilicon"]["snapshot_2025"]["major_suppliers"]
    baci_src = ("baci_v202601", baci["source"], 2026, "https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/baci_webpage.html")
    archive = BytesIO()
    with ZipFile(archive, "w") as bundle:
        write_csv(bundle, "fab_capacity_shares.csv",
                  ("year", "status", "source", *(f"{region}_pct" for region in regions)),
                  ((row["year"], "forecast" if row.get("forecast") else "reported", fab["source"], *(row[region] for region in regions)) for row in fab["series"]))
        write_csv(bundle, "fab_capacity_by_chip_type.csv",
                  ("as_of", "chip_type", "rank", "economy", "million_8in_eq_starts_per_month", "source"),
                  ((by_type["as_of"], row["type"], rank, leader["economy"], leader["value"], by_type["source"])
                   for row in by_type["types"] for rank, leader in enumerate(row["leaders"], start=1)))
        write_csv(bundle, "wafer_shipments.csv", ("year", "million_square_inches", "nominal_revenue_usd_billions", "source"),
                  ((row["year"], row["msi"], row["revenue_usd_bn"], row["source"]) for row in data["semiconductor_wafers"]["shipments"]))
        write_csv(bundle, "polysilicon_suppliers.csv", ("company", "home_economy", "source"),
                  ((s["company"], s["home"], "sia_poly_2025") for s in suppliers))
        trade_rows = []
        for year in baci["years"]:
            for code in TRADE_CATEGORIES:
                row = baci["years_data"][str(year)][code]
                trade_rows.append((year, row["hs"], code, row["title"], row["world_usd"], row["world_tonnes"],
                                   row["china_export_share"], row["flag"], baci_src[0]))
        write_csv(bundle, "silicon_trade.csv", ("year", "hs_revision", "hs6", "category", "world_nominal_usd", "world_reported_tonnes",
                                                "china_export_share_of_value", "scope", "source"), trade_rows)
        eu_rows = []
        for code, years in eu["annual"].items():
            for y, flows in years.items():
                for flow, f in flows.items():
                    for o, r in f["by_partner"].items():
                        eu_rows.append((code, y, flow, o, r["kg"], r["eur"]))
                    eu_rows.append((code, y, flow, "extra-EU total", f["kg"], f["eur"]))
        write_csv(bundle, "eu_trade_by_origin.csv", ("cn8", "year", "flow", "origin_or_destination", "kg", "eur"), eu_rows)
        w_rows = []
        for code, w in eu["wafer_2026"].items():
            for o, r in w["by_origin"].items():
                w_rows.append((code, f"{w['first_month']} to {w['last_month']}", "origin", o, r["kg"], r["eur"]))
            for m, r in w["members"].items():
                w_rows.append((code, f"{w['first_month']} to {w['last_month']}", "importer", m, r["kg"], r["eur"]))
        write_csv(bundle, "doped_silicon_2026.csv", ("cn8", "period", "breakdown", "country", "kg", "eur"), w_rows)
        if S is not None:
            write_csv(bundle, "sourcing_links.csv",
                      ("id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share_or_volume",
                       "words_of_the_source", "class", "source", "locator", "url", "plant_in_europe", "names_china"),
                      ((l["id"], l["buyer"], l["buyer_country"], l["seller"], l["seller_country"], l["product"], l["stage"], l["relation"],
                        l["period"], l["share"], l["quote"], l["class"], S["links"]["sources"][l["source"]]["title"], l["locator"],
                        S["links"]["sources"][l["source"]]["url"], l["europe"], l["china"]) for l in S["links"]["links"]))
            si_rows = []
            for y in S["periods"]:
                label = y if y != S["ytd_year"] else S["ytd_label"]
                for o, r in S["si_eu"][y]["by_origin"].items():
                    si_rows.append(("EU-27", label, o, r["kg"], r["eur"], r["ip_kg"]))
                for imp, years in S["si_members"].items():
                    for o, r in years[y]["by_origin"].items():
                        si_rows.append((imp, label, o, r["kg"], "", r["ip_kg"]))
            write_csv(bundle, "silicon_metal_imports_by_importer_and_origin.csv",
                      ("importer", "period", "origin", "kg", "eur", "kg_under_inward_processing"), si_rows)
        with open(PLANTS, encoding="utf-8") as f:
            entry = ZipInfo("plant_register.csv")
            entry.create_system = 0
            bundle.writestr(entry, f.read().encode("utf-8"))
        sources = [(key, s["title"], s["year"], s["url"]) for key, s in data["sources"].items()]
        write_csv(bundle, "sources.csv", ("source", "title", "publication_year", "url"), [*sources, baci_src])
        readme = """Silicon-to-chip study evidence tables
Critical Materials Atlas, 13 December 2026, revised 16 December 2026

The CSV files use UTF-8. Join the source column to sources.csv, or see evidence_inputs.json in the study folder.

fab_capacity_shares.csv: SIA/BCG Exhibit 7. Shares of global capacity in 300 mm-equivalent wafer starts per month.
Commercial fabs below 200 mm or 5,000 monthly starts are excluded. 2025, 2030 and 2032 are forecasts published in 2024.

fab_capacity_by_chip_type.csv: OECD operating capacity in September 2025. Each chip type has its own ranking.

wafer_shipments.csv: SEMI global semiconductor-wafer shipments and nominal revenue. All diameters pooled; solar excluded.

polysilicon_suppliers.csv: companies named in the SIA filing and their home economies.

silicon_trade.csv: CEPII BACI V202601, world trade context. China export shares are fractions of world value.

eu_trade_by_origin.csv: Eurostat Comext DS-045409 (update of 13 November 2026), EU-27 trade with countries outside
the EU, net mass in kg and statistical value in EUR, by CN8 line, year, flow and partner (origin for imports,
destination for exports). Up to 15 partners per line, year and flow, plus the extra-EU total.

doped_silicon_2026.csv: CN 3818 00 11 (photovoltaic wafers) and CN 3818 00 19 (other doped silicon), January to
September 2026, by declared origin and by importing member state.

plant_register.csv: plants in Europe by stage, with status, capacity and output where published, class and source.

sourcing_links.csv: documented sourcing links of the silicon chain (data/sourcing_links.json), one row per link:
buyer, seller or origin, product, period, share or volume as stated, the words of the source, class of evidence.

silicon_metal_imports_by_importer_and_origin.csv: Eurostat Comext monthly files summed by year, CN 2804 69 00,
EU-27 and each member state, imports from outside the EU by declared origin, with the mass under inward processing
(value in EUR for the EU-27 rows only).
"""
        entry = ZipInfo("README.txt")
        entry.create_system = 0
        bundle.writestr(entry, readme.encode("utf-8"))
    return archive.getvalue()


# ---------------------------------------------------------------- build
def evidence_json(R, ev):
    return {
        "title": "Semiconductor chain evidence",
        "status": "evidence review",
        "updated": BYLINE_DATE[0],
        "principle": "Production, ownership and trade are separate measures. Mixed customs codes are never allocated to chips by price.",
        "coverage": {
            "fab_capacity": "1990–2022 reported; 2025, 2030 and 2032 forecast by SIA/BCG in 2024",
            "semiconductor_wafer_shipments": "2007-2025 annual",
            "electronic_grade_polysilicon": "2023 reported production, 2025 forecast demand and dated market estimates",
            "blank_wafer_geography": "dated market estimates by economy and supplier",
            "baci_trade_context": "2002-2024 annual; mixed-code context only",
            "eu_trade": "Eurostat Comext CN8, 2017-2025 annual and January 2021 to September 2026 monthly",
            "eu_production": "Eurostat PRODCOM 2019-2025",
        },
        "silicon_metal": {
            "snapshot": {"year": 2024, "source_vintage": 2026, "china_production_share": 0.85,
                         "measure": "estimated share of global silicon-metal production by weight", "source": "oecd_silicates_2026"},
            "trade_series": "See silicon_stages.json; HS 280469, 2002-2024.",
        },
        "electronic_grade_polysilicon": {
            "purity": ">=11N",
            "global_volume": [
                {"year": 2023, "tonnes": 38800, "measure": "semiconductor-use volume reported within total polysilicon production", "source": "iea_pvps_2024"},
                {"year": 2025, "tonnes": 33500, "measure": "global semiconductor-grade polysilicon demand forecast",
                 "source": "sia_poly_2025", "forecast_by": POLYSILICON_FORECAST_BY},
            ],
            "snapshot_2025": {
                "semiconductor_share_of_all_polysilicon_demand": 0.024,
                "solar_grade_demand_forecast_tonnes": 1379400,
                "demand_share_basis": "share by weight of 2025 global demand, a TECHCET forecast reported in the SIA filing (Figure 1; "
                                      "photovoltaic estimates based on BloombergNEF installation forecasts)",
                "germany_us_combined_share": 0.65,
                "china_share_upper_bound": 0.10,
                "economy_share_basis": "OECD estimates citing a 2025 industry report; exact reference period unspecified",
                "wacker_hemlock_combined_share": 0.75,
                "supplier_share_basis": "SIA industry estimate; individual supplier shares and measurement basis unspecified",
                "major_suppliers": [
                    {"company": "Wacker Chemie", "home": "Germany"},
                    {"company": "Hemlock Semiconductor", "home": "United States"},
                    {"company": "Tokuyama", "home": "Japan"},
                    {"company": "SUMCO", "home": "Japan"},
                    {"company": "OCI", "home": "Korea"},
                ],
                "sources": ["sia_poly_2025", "oecd_silicates_2026"],
            },
            "trade_warning": "HS 280461 combines solar- and semiconductor-grade polysilicon; SIA states that trade data cannot distinguish them.",
        },
        "semiconductor_wafers": {
            "shipments": WAFER_SHIPMENTS,
            "snapshot_2025": {
                "top_two_japanese_suppliers_share_lower_bound": 0.50,
                "top_six_supplier_share": 0.92,
                "leading_suppliers": ["Shin-Etsu Handotai", "SUMCO", "GlobalWafers", "SK Siltron", "Siltronic"],
                "leading_production_economies": ["Japan", "Germany", "Korea", "United States", "Taiwan"],
                "leading_economies_combined_share_estimate": 0.85,
                "sources": ["sia_poly_2025", "oecd_mapping_2025", "oecd_silicates_2026"],
            },
            "trade_warning": "HS 381800 also contains other doped elements and compounds and does not isolate semiconductor silicon wafers globally.",
        },
        "fab_capacity_share": {
            "unit": "percent of global 300 mm-equivalent capacity",
            "scope": "commercial fabs >=200 mm; facilities below 5,000 WSPM excluded",
            "forecast_vintage": 2024,
            "rounding": "Source shares are rounded and can sum to more or less than 100%.",
            "source": "sia_bcg_2024",
            "series": FAB_CAPACITY_SHARE,
        },
        "fab_capacity_by_type_2025": FAB_BY_TYPE_2025,
        "current_concentration": {
            "year": 2025, "top_five_economies_share": 0.87, "as_of": "September 2025",
            "measure": "share of OECD global in-production wafer fabrication capacity",
            "economies": ["China", "Taiwan", "Korea", "Japan", "United States"], "source": "oecd_fabs_2025",
        },
        "europe_2026_rebuild": {
            "polysilicon_2025": {"imports_kg": R["poly"]["2025"]["kg"], "exports_kg": R["polyx"]["2025"]["kg"],
                                 "china_origin_eur_per_kg": round(R["poly_cn_uv"], 2), "us_origin_eur_per_kg": round(R["poly_us_uv"], 2)},
            "silicon_metal_2025": {"imports_kg": R["si_2025"]["kg"], "norway_share_of_mass": round(R["si_no_share"], 4),
                                   "china_share_of_mass": round(R["si_cn_share"], 4)},
            "doped_silicon_2026_jan_sep": {"pv_wafers_kg": R["pv"]["imports"]["kg"], "other_kg": R["other"]["imports"]["kg"],
                                           "other_japan_share_of_mass": round(R["other_jp"], 4), "other_china_share_of_mass": round(R["other_cn"], 4)},
            "modelled_pv_share_of_2025_doped_silicon_mass": {k: round(v, 4) for k, v in R["model_pv_2025"].items() if k.endswith("share")},
            "germanium_china_share_of_mass": {y: round(v, 4) for y, v in R["ge_cn"].items()},
            "gallium_china_share_of_mass": {y: round(v, 4) for y, v in R["ga_cn"].items()},
            "sources": "data/eu_trade.json, data/prodcom.json, data/plant_register.csv, evidence_inputs.json",
        },
        "sources": SOURCES,
    }


def build():
    trade, prod, ev, plants, usgs, baci = load()
    R = evaluate(trade, prod, ev, plants, usgs)
    V = page_values(R, ev, trade, prod)
    S, V_sourcing = sourcing_values(trade, R)
    V.update(V_sourcing)
    with open(TEMPLATE, encoding="utf-8") as f:
        template = Template(f.read())
    article = template.substitute(V)
    data = evidence_json(R, ev)
    data["three_layers"] = sourcing.json_block(S, R)
    article = render_static_tables(article, data, baci)
    check_polysilicon_forecast(article, data)
    check_page(article)
    bundle = tables_zip(data, baci, trade, S)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(TABLES, "wb") as f:
        f.write(bundle)
    with open(ARTICLE, "w", encoding="utf-8", newline="\n") as f:
        f.write(article)
    print("WROTE", OUT, TABLES, "and", ARTICLE)
    return data, R, V


if __name__ == "__main__":
    build()
