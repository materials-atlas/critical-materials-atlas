"""Build the static titanium study and its evidence JSON.

Inputs, all in the study folder (no network access):
- evidence_inputs.json: USGS, JRC and customs-heading texts transcribed and checked on 29 November 2026;
- data/europe_evidence.json: the European Commission's anti-dumping findings, the plant register, content factors,
  factors for titanium dioxide inside goods and the EU reference sources, transcribed on 16 December 2026;
- data/sourcing_links.json: documented sourcing links (who buys from whom);
- data/code_resolution.json: the finest public split of each customs line;
- data/eu_*.csv and data/prodcom_sold_production.csv: Eurostat Comext and PRODCOM tables written by
  fetch_titanium_comext.py; data/metal_*.csv: the titanium metal tables of the aerospace study, copied unchanged;
- out/titanium_exposure.json (world trade by weight, from extract_exposure.py) and out/titanium_trade.json (trade by
  value, frozen);
- article.html.in: the page text.
It writes titanium-chain.html and out/titanium_chain.json, and stops with a plain message when a sentence on the page
would no longer match the numbers. Run from the repository root:
    python titanium-chain/record_titanium.py
"""
from __future__ import annotations

import csv
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
INPUTS = HERE / "evidence_inputs.json"
EUROPE = DATA / "europe_evidence.json"
LINKS = DATA / "sourcing_links.json"
CODES = DATA / "code_resolution.json"
DEPOSITS = DATA / "deposits.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "titanium_exposure.json"
TRADE = HERE / "out" / "titanium_trade.json"
OUT = HERE / "out" / "titanium_chain.json"
ARTICLE = HERE / "titanium-chain.html"
DATE = "2026-12-18"
DATE_TEXT = "18 December 2026"

TITLE = "China leads world titanium output; in the EU's 2025 imports its largest share is in pigment, 26%"
DECK = ("Most titanium minerals become white pigment, not metal. China produced 67% of the sponge in 2024 on USGS estimates "
        "but 8% of unwrought titanium exports by weight; Japan, Kazakhstan and Saudi Arabia shipped 71%. "
        "China also shipped 49% of traded titanium dioxide pigment, a market the previous version of this page called diversified.")
PRODUCTS = ("concentrates", "pigment", "unwrought", "wrought")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"

NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark",
    "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece", "HR": "Croatia", "HU": "Hungary",
    "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia",
    "CN": "China", "NO": "Norway", "ZA": "South Africa", "CA": "Canada", "UA": "Ukraine", "MZ": "Mozambique",
    "SL": "Sierra Leone", "AU": "Australia", "IN": "India", "GB": "United Kingdom", "US": "United States", "MX": "Mexico",
    "SA": "Saudi Arabia", "KR": "South Korea", "JP": "Japan", "RU": "Russia", "KZ": "Kazakhstan", "VN": "Vietnam",
    "TR": "Türkiye", "CH": "Switzerland", "MY": "Malaysia", "HK": "Hong Kong", "SN": "Senegal", "MG": "Madagascar",
    "KE": "Kenya", "BR": "Brazil", "GE": "Georgia", "TW": "Taiwan", "ID": "Indonesia", "AE": "United Arab Emirates",
    "EG": "Egypt", "TH": "Thailand", "QZ": "not specified (QZ)", "QV": "not specified (QV)", "QW": "not specified (QW)",
    "extra-EU": "all origins outside the EU",
}
EU27 = ("AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU", "LV", "MT",
        "NL", "PL", "PT", "RO", "SE", "SI", "SK")
LINES = [
    ("26140000", "2614 00 00", "Titanium ores and concentrates", "Ilmenite, leucoxene, rutile and synthetic rutile of every grade; mass of concentrate, not of TiO2"),
    ("26209960", "2620 99 60", "Slag, ash and residues containing mainly titanium", "Titanium slag of every grade"),
    ("28230000", "2823 00 00", "Titanium oxides", "Titanium dioxide; TARIC splits it for the anti-dumping duty"),
    ("32061100", "3206 11 00", "Pigments and preparations, 80% or more TiO2 on the dry matter", "Finished titanium dioxide pigment; mass of product, 80% to nearly 100% TiO2"),
    ("32061900", "3206 19 00", "Pigments and preparations, less than 80% TiO2", "Preparations such as masterbatches; TiO2 content not recorded"),
    ("72029100", "7202 91 00", "Ferro-titanium and ferro-silico-titanium", "Alloy for steelmaking, every grade"),
    ("81082000", "8108 20 00", "Unwrought titanium; powders", "Sponge, ingot and powder together; TARIC 8108 20 00 10 is sponge, but Eurostat publishes 8 digits"),
    ("81083000", "8108 30 00", "Titanium waste and scrap", "Scrap of every alloy"),
    ("81089030", "8108 90 30", "Bars, rods, profiles and wire", "Mill products of every grade and alloy"),
    ("81089050", "8108 90 50", "Plates, sheets, strip and foil", "Mill products of every grade and alloy"),
    ("81089060", "8108 90 60", "Tubes and pipes", "All tubes and pipes"),
    ("81089090", "8108 90 90", "Other articles of titanium", "Forgings, machined parts and other articles"),
]
METAL = ("81082000", "81083000", "81089030", "81089050", "81089060", "81089090")
MILL = ("81089030", "81089050", "81089060", "81089090")
PIG = ("32061100", "28230000")
Y0, YM, YL = 2019, 2023, 2025
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
TI_PER_TIO2 = None  # set from the atomic weights


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def p1(x):
    return pct(x, 1)


def kt(x):
    return f"{x / 1000:,.0f}"


def t(kg):
    return f"{kg / 1000:,.0f}"


def nm(code):
    return NAMES.get(code, code)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def raw_row(label, cells):
    """Row whose cells are already HTML (escaped by the caller)."""
    return f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def table(label, caption, head, rows, numeric_from=1):
    num = ' class="n"'
    ths = "".join(f'<th scope="col"{num if i >= numeric_from else ""}>{escape(h)}</th>' for i, h in enumerate(head))
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}">\n<table>\n'
            f"<caption>{caption}</caption>\n<thead><tr>{ths}</tr></thead>\n<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>\n</div>")


def check_total(rows, world, name, tol):
    if abs(sum(rows.values()) / world - 1) > tol:
        raise SystemExit(f"{name}: the country rows do not add to the published world total")


# ----------------------------------------------------------------------------------------------------------------------
# World part (USGS, JRC, BACI): unchanged in substance from the review of 29 November 2026
# ----------------------------------------------------------------------------------------------------------------------

def concentrates(rec, name):
    """Ilmenite and rutile by country, TiO2 content, added; shares of the published combined world total."""
    check_total(rec["ilmenite"], rec["ilmenite_world"], name + " ilmenite", 0.01)
    check_total(rec["rutile"], rec["rutile_world"], name + " rutile", 0.01)
    both = {}
    for part in ("ilmenite", "rutile"):
        for c, v in rec[part].items():
            both[c] = both.get(c, 0) + v
    check_total(both, rec["world"], name, 0.01)
    ranked = sorted((c for c in both if c != "Other countries"), key=both.get, reverse=True)
    return {"rows": both, "ranked": ranked, "share": {c: v / rec["world"] for c, v in both.items()},
            "china_ilmenite_share": rec["ilmenite"]["China"] / rec["ilmenite_world"]}


def evaluate_world(inputs):
    co = inputs["concentrates_output"]
    c24, c25, c24f = (concentrates(co[k], k) for k in ("2024", "2025e", "2024_first_estimate"))
    s = c24["share"]
    conc = {"2024": c24, "2025e": c25, "first_estimate_2024": c24f, "top_three_2024": sum(s[c] for c in c24["ranked"][:3]),
            "china_2022_content_ilmenite": co["2022"]["china_ilmenite"] / co["2022"]["ilmenite_world"],
            "china_2022_content": co["2022"]["china_ilmenite"] / co["2022"]["world"],
            "china_2019": co["2019e"]["china_ilmenite"] / co["2019e"]["world"]}
    g = inputs["gross_2022"]
    conc["china_2022_gross_ilmenite"] = g["china_ilmenite"] / g["ilmenite_world"]
    check_total(g["slag"], g["slag_world"], "slag 2022", 0.01)

    so = inputs["sponge_output"]
    sponge = {}
    for k in ("2025e", "2024", "2024_first_estimate", "2018", "2019e"):
        rec = so[k]
        check_total(rec["rows"], rec["world"], "sponge " + k, 0.015)
        sponge[k] = {c: v / rec["world"] for c, v in rec["rows"].items()}
    sp24 = sponge["2024"]

    cap = inputs["capacity"]
    for k in ("2025e", "2019e"):
        check_total(cap[k]["pigment"], cap[k]["pigment_world"], "pigment capacity " + k, 0.01)
    check_total(cap["2025e"]["sponge"], cap["2025e"]["sponge_world"], "sponge capacity 2025", 0.015)
    capacity = {"pigment_china_2025": cap["2025e"]["pigment"]["China"] / cap["2025e"]["pigment_world"],
                "pigment_china_2019": cap["2019e"]["pigment"]["China"] / cap["2019e"]["pigment_world"],
                "sponge_china_2025": cap["2025e"]["sponge"]["China"] / cap["2025e"]["sponge_world"],
                "sponge_utilisation_2025": so["2025e"]["world"] / cap["2025e"]["sponge_world"]}

    aw = inputs["atomic_weights"]
    factor = (aw["titanium"] + 2 * aw["oxygen"]) / aw["titanium"]
    modelled = {"factor": factor, "assumptions": ("all sponge is made from mineral concentrates produced in the same year; no losses in "
                                                    "chlorination or reduction; no stock changes; US sponge output, which USGS withholds, left out")}
    for year, srec, crec in (("2024", "2024", "2024"), ("2025", "2025e", "2025e"), ("2019", "2019e", "2019e")):
        tio2 = so[srec]["world"] * factor
        modelled[year] = {"sponge_t": so[srec]["world"], "sponge_as_tio2_t": tio2, "minerals_tio2_t": co[crec]["world"] * 1000,
                          "share": tio2 / (co[crec]["world"] * 1000)}

    exposure = load(EXPOSURE)
    years = [str(y) for y in exposure["years"]]
    year, base = years[-1], years[0]
    trade = {}
    for key in PRODUCTS:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        world = now["world"]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            top = rec["top"][0]
            own = market == now["world_leader"] or (market == "European Union" and now["world_leader"] in EU_MEMBERS)
            markets[market] = {"tonnes": rec["tonnes"], "from_world_leader": None if own else rec["share_from_world_leader"],
                               "from_china": rec["share_from_china"], "largest_supplier": top["name"], "largest_supplier_share": top["share"],
                               "suppliers": [(x["name"], x["share"]) for x in rec["top"]], "named": rec["named"],
                               "base_year_named": then["markets"][market]["named"],
                               "base_year_largest": then["markets"][market]["top"][0]["name"]}
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "world_tonnes": world["tonnes"], "leader": now["world_leader"], "leader_share": world["top"][0]["share"],
                      "named": world["named"], "base_year_named": then["world"]["named"], "base_year_leader": then["world_leader"],
                      "base_year_tonnes": then["world"]["tonnes"], "flows_without_weight": world["flows_without_weight"],
                      "top_exporters": [(x["name"], x["share"]) for x in world["top"]],
                      "top_importers": [(x["name"], x["share"]) for x in now["importers"]["top"]],
                      "china_export_share": now["china_exports_t"] / world["tonnes"], "china_exports_t": now["china_exports_t"],
                      "china_import_share": now["china_imports_t"] / world["tonnes"],
                      "china_import_share_base_year": then["china_imports_t"] / then["world"]["tonnes"],
                      "markets": markets}
    eu23 = exposure["by_year"]["2023"]["wrought"]["markets"]["European Union"]["named"]["Russia"]

    ut, wt, pt, ct = trade["unwrought"], trade["wrought"], trade["pigment"], trade["concentrates"]
    three = sum(ut["named"][c] for c in ("Japan", "Kazakhstan", "Saudi Arabia"))
    pg = inputs["pigment"]
    derived = {"unwrought_japan_kazakhstan_saudi": three,
               "china_unwrought_exports_over_sponge_output": ut["china_exports_t"] / so["2024"]["rows"]["China"],
               "china_pigment_exports_over_output_2022": pg["china_exports_2022_t"] / pg["china_output_2022_t"],
               "eu_wrought_russia": {"2019": trade["wrought"]["markets"]["European Union"]["base_year_named"]["Russia"], "2023": eu23,
                                     year: wt["markets"]["European Union"]["named"]["Russia"]}}

    mill = inputs["metal"]["jrc_mill_2021"]
    stages = [
        ("Mineral concentrate output, TiO2 content, 2024", s["China"], "USGS"),
        ("Mineral concentrate imports, gross weight, 2024", ct["china_import_share"], "BACI"),
        ("Pigment capacity, 2025", capacity["pigment_china_2025"], "USGS"),
        ("Pigment and titanium oxide exports, by weight, 2024", pt["china_export_share"], "BACI"),
        ("Sponge output, 2024", sp24["China"], "USGS"),
        ("Unwrought titanium exports, by weight, 2024", ut["china_export_share"], "BACI"),
        ("Mill product output, 2021", mill["China"] / 100, "JRC"),
        ("Other titanium articles exports, by weight, 2024", wt["china_export_share"], "BACI"),
    ]

    others = [m for m in MARKETS if m != "China"]
    checks = [
        (c24["ranked"][:4] == ["China", "Mozambique", "South Africa", "Australia"], "the order of the four leading concentrate producers has changed"),
        (round(100 * s["China"]) == 31 and round(100 * s["Mozambique"]) == 20 and round(100 * s["South Africa"]) == 14,
         "the 2024 concentrate shares no longer read 31%, 20% and 14%"),
        (round(100 * c24["china_ilmenite_share"]) == 33 and round(100 * conc["top_three_2024"]) == 66, "the ilmenite third or the three-country total has changed"),
        (round(100 * c24f["share"]["China"]) == 35 and co["2024_first_estimate"]["ilmenite"]["China"] > co["2024"]["ilmenite"]["China"],
         "the revision sentence for China's 2024 concentrate output no longer matches the two editions"),
        (conc["china_2022_gross_ilmenite"] > conc["china_2022_content_ilmenite"], "China's 2022 gross-weight share is no longer above its content share"),
        (0.06 < modelled["2024"]["share"] < 0.07, "the modelled 2024 metal share is no longer about 6.5%"),
        (0.04 < modelled["2019"]["share"] < 0.05 and modelled["2019"]["share"] < modelled["2024"]["share"],
         "the modelled metal share no longer rises from under 5% in 2019"),
        (round(100 * sp24["China"]) == 67 and round(100 * sponge["2025e"]["China"]) == 70, "China's sponge shares no longer read 67% and 70%"),
        (sorted(sp24, key=sp24.get, reverse=True)[:5] == ["China", "Japan", "Russia", "Kazakhstan", "Saudi Arabia"], "the sponge producer order has changed"),
        (round(100 * sponge["2018"]["China"]) == 39 and round(100 * sponge["2024_first_estimate"]["China"]) == 69,
         "the sponge history or revision sentence no longer matches"),
        (round(100 * capacity["pigment_china_2025"]) == 61 and round(100 * capacity["pigment_china_2019"]) == 42, "the pigment capacity shares have changed"),
        (ct["leader"] == "Mozambique" and round(100 * ct["leader_share"]) == 20 and round(100 * ct["china_import_share"]) == 48
         and round(100 * ct["china_import_share_base_year"]) == 34, "the concentrate trade sentences no longer match the data"),
        (ct["markets"]["China"]["largest_supplier"] == "Mozambique" and ct["markets"]["South Korea"]["largest_supplier"] == "Norway"
         and ct["markets"]["United States"]["largest_supplier"] == "Madagascar" and ct["markets"]["European Union"]["largest_supplier"] == "South Africa"
         and ct["markets"]["Japan"]["largest_supplier"] == "Canada", "a market's largest concentrate supplier has changed"),
        (pt["leader"] == "China" and round(100 * pt["leader_share"]) == 49 and round(100 * pt["base_year_named"]["China"]) == 28,
         "China's pigment export shares no longer read 49% and 28%"),
        (pt["markets"]["United States"]["largest_supplier"] == "Canada" and all(pt["markets"][m]["largest_supplier"] == "China" for m in others if m != "United States"),
         "China is no longer the largest pigment supplier of every market except the United States"),
        (ut["leader"] == "Japan" and round(100 * ut["leader_share"]) == 37 and round(100 * three) == 71 and round(100 * ut["china_export_share"]) == 8,
         "the unwrought titanium trade sentences in the deck no longer match the data"),
        (ut["markets"]["United States"]["largest_supplier"] == "Japan" and ut["markets"]["European Union"]["largest_supplier"] == "Kazakhstan"
         and ut["markets"]["Japan"]["largest_supplier"] == "Saudi Arabia" and ut["markets"]["South Korea"]["largest_supplier"] == "Kazakhstan",
         "a market's largest supplier of unwrought titanium has changed"),
        (sum(1 for m in MARKETS if pt["markets"][m]["largest_supplier"] == "China") == 4
         and not any(ut["markets"][m]["largest_supplier"] == "China" for m in MARKETS),
         "the count of markets buying pigment or unwrought titanium mainly from China has changed"),
        (wt["markets"]["India"]["named"]["China"] > 0.5 and wt["markets"]["South Korea"]["named"]["China"] > 0.5
         and pt["markets"]["India"]["named"]["China"] > 0.5 and pt["markets"]["South Korea"]["named"]["China"] > 0.5,
         "India or South Korea no longer buys most of its pigment and over half of its other titanium articles from China"),
        (derived["china_unwrought_exports_over_sponge_output"] < 0.05, "China's unwrought exports are no longer under 5% of its sponge output"),
        (ut["named"]["Russia"] < ut["base_year_named"]["Russia"] / 2, "Russia's share of unwrought exports no longer fell by more than half since the base year"),
        (wt["leader"] == "China" and [n for n, _ in wt["top_exporters"][:3]] == ["China", "United States", "Russia"],
         "the three leading exporters of other titanium articles have changed"),
        (wt["markets"]["European Union"]["largest_supplier"] == "Russia" and wt["markets"]["United States"]["largest_supplier"] == "Russia"
         and wt["markets"]["India"]["largest_supplier"] == "China" and wt["markets"]["South Korea"]["largest_supplier"] == "China"
         and wt["markets"]["Japan"]["largest_supplier"] == "United States" and wt["markets"]["China"]["largest_supplier"] == "Russia",
         "a market's largest supplier of other titanium articles has changed"),
        (mill["China"] == 66 and abs(sum(v for k, v in mill.items() if k != "note") - 100) < 1.5, "the JRC mill product shares were changed"),
        (inputs["use_split"]["pp1802t_shares"] == {"pigment": 0.93, "metal": 0.025} and inputs["use_split"]["jrc_shares"] == {"pigment": 0.95, "metal": 0.05},
         "the quoted use splits were changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("titanium page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "concentrates": conc, "sponge_share": sponge, "capacity": capacity,
            "modelled_metal_share": modelled, "trade_by_weight": trade, "derived": derived,
            "china_by_stage": [{"stage": st, "share": v, "source": src} for st, v, src in stages]}


# ----------------------------------------------------------------------------------------------------------------------
# European part (Eurostat, the Commission's trade-defence findings, companies, EU reference sources)
# ----------------------------------------------------------------------------------------------------------------------

def read_csv(name):
    with open(DATA / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_trade():
    """EU-27 trade with countries outside the EU. Own lines from the 16 December 2026 Eurostat update; metal lines from
    the aerospace study's tables (13 November 2026 update), so that both studies print the same figures."""
    ann, orig, mon = {}, defaultdict(dict), defaultdict(dict)
    imp = defaultdict(lambda: defaultdict(dict))
    for prefix in ("", "metal_"):
        for r in read_csv(prefix + "eu_trade_annual.csv"):
            if prefix == "" and r["line"] in METAL:
                continue
            ann[(r["line"], r["flow"], int(r["year"]))] = (int(r["kg"]), int(r["eur"] or 0))
        for r in read_csv(prefix + "eu_imports_by_origin.csv"):
            if prefix == "" and r["line"] in METAL:
                continue
            orig[(r["line"], int(r["year"]))][r["origin"]] = (int(r["kg"]), int(r["eur"] or 0))
        for r in read_csv(prefix + "eu_imports_by_importer.csv"):
            if prefix == "" and r["line"] in METAL:
                continue
            imp[(r["line"], int(r["year"]))][r["importer"]][r["origin"]] = (int(r["kg"]), int(r["eur"] or 0))
        for r in read_csv(prefix + "eu_imports_monthly.csv"):
            if prefix == "" and r["line"] in METAL:
                continue
            mon[(r["line"], r["origin"])][r["month"]] = (int(r["kg"]), int(r["eur"] or 0))
    return {"ann": ann, "orig": orig, "imp": imp, "mon": mon}


def evaluate_deposits(D, imp, ann, ti_per_tio2, old, union_cap):
    """Revision of 18 December 2026: grade by deposit and product, flow by flow (origin x importing member state, 2025).

    Each 2025 EU import flow of ores (2614 00 00) and slag (2620 99 60) above 1,000 t is assigned in data/deposits.json
    to a product class whose TiO2 grade range is stated by the operator, the geological survey or USGS. Flows whose
    product the documents do not identify are read as a two-product mix (ilmenite and rutile) that reproduces their
    unit value between the EU's 2025 unit values of sand ilmenite and of Sierra Leone's rutile. Modelled.
    """
    C, A, MSR = D["classes"], D["anchors"], D["member_states"]
    flows = []
    for f in D["flows_2025"]:
        kg, eur = imp[(f["line"], YL)].get(f["importer"], {}).get(f["origin"], (0, 0))
        if kg < 1_000_000:
            raise SystemExit(f"deposit table: the flow {f['origin']} to {f['importer']} ({f['line']}) is no longer above 1,000 t in {YL}")
        flows.append({**f, "kg": kg, "eur": eur, "uv": eur / kg})

    def uv_of(classes):
        sel = [x for x in flows if x["class"] in classes]
        return sum(x["eur"] for x in sel) / sum(x["kg"] for x in sel)
    u_ilm, u_rut = uv_of(A["ilmenite_classes"]), uv_of(A["rutile_classes"])
    for x in flows:
        cl = C[x["class"]]
        if x["class"] == "unidentified":
            r = min(1.0, max(0.0, (x["uv"] - u_ilm) / (u_rut - u_ilm)))
            x["rutile_share"] = r
            x["grade"] = {"low": A["mix_low"]["ilmenite"] + r * (A["mix_low"]["rutile"] - A["mix_low"]["ilmenite"]),
                          "central": A["mix_central"]["ilmenite"] + r * (A["mix_central"]["rutile"] - A["mix_central"]["ilmenite"]),
                          "high": cl["high"]}
        else:
            x["grade"] = {sc: cl[sc] for sc in ("low", "central", "high")}
        x["tio2_t"] = {sc: x["kg"] * g / 1000 for sc, g in x["grade"].items()}
        x["route"] = MSR.get(x["importer"], {}).get("route", "no pigment plant")
        x["plants"] = MSR.get(x["importer"], {}).get("plants", "")
    # unit-value consistency of the classes (the grade signal)
    for x in flows:
        if x["class"].startswith("ilmenite") or x["class"] == "rock_ilmenite":
            if x["uv"] >= A["ilmenite_max_uv"]:
                raise SystemExit(f"deposit table: the {x['origin']}-{x['importer']} flow is classed as ilmenite but entered at {x['uv']:.2f} EUR/kg")
        if x["class"] in ("rutile", "rutile_sr") and x["uv"] < A["rutile_min_uv"]:
            raise SystemExit(f"deposit table: the {x['origin']}-{x['importer']} flow is classed as rutile but entered at {x['uv']:.2f} EUR/kg")
        if x["class"] == "unidentified" and not (u_ilm < x["uv"] < u_rut):
            raise SystemExit(f"deposit table: the unidentified {x['origin']}-{x['importer']} flow no longer lies between the ilmenite and rutile unit values")
    lines = {}
    for line in ("26140000", "26209960"):
        tot_kg = ann[(line, "import", YL)][0]
        sel = [x for x in flows if x["line"] == line]
        rest = tot_kg - sum(x["kg"] for x in sel)
        if not 0 <= rest < 0.03 * tot_kg:
            raise SystemExit(f"deposit table: the flows assigned for {line} no longer cover 97% of {YL} imports")
        res_ = {sc: rest * C["residual"][sc] / 1000 for sc in ("low", "central", "high")}
        lines[line] = {"total_t": tot_kg / 1000, "assigned_t": (tot_kg - rest) / 1000, "residual_t": rest / 1000,
                       "tio2_t": {sc: sum(x["tio2_t"][sc] for x in sel) + res_[sc] for sc in ("low", "central", "high")}, "residual_tio2_t": res_}
        lines[line]["grade"] = {sc: lines[line]["tio2_t"][sc] / lines[line]["total_t"] for sc in ("low", "central", "high")}
        lines[line]["ti_t"] = {sc: v * ti_per_tio2 for sc, v in lines[line]["tio2_t"].items()}
    ore = lines["26140000"]
    # one at a time: each group moved from low to high, the others central
    groups = defaultdict(list)
    for x in flows:
        key = x["class"] if x["class"] != "unidentified" else "unidentified_" + x["origin"]
        groups[key].append(x)
    oat = []
    for key, xs in groups.items():
        lo = sum(x["tio2_t"]["low"] - x["tio2_t"]["central"] for x in xs)
        hi = sum(x["tio2_t"]["high"] - x["tio2_t"]["central"] for x in xs)
        oat.append({"group": key, "t": sum(x["kg"] for x in xs) / 1000, "low": lo, "high": hi, "swing": hi - lo,
                    "line": xs[0]["line"]})
    oat.sort(key=lambda r: r["swing"], reverse=True)
    # by route of the importing member state and by grade band, ores and slag together
    by_route = defaultdict(lambda: {"t": 0.0, "tio2_t": 0.0})
    for x in flows:
        by_route[x["route"]]["t"] += x["kg"] / 1000
        by_route[x["route"]]["tio2_t"] += x["tio2_t"]["central"]

    def band(x):
        if x["class"] == "unidentified":
            return "not identified"
        if x["class"].startswith("slag"):
            return "slag declared as ore"
        g = x["grade"]["central"]
        return "under 50%" if g < 0.50 else ("50% to 65%" if g < 0.65 else "75% and over")
    by_band = defaultdict(float)
    for x in flows:
        if x["line"] == "26140000":
            by_band[band(x)] += x["kg"] / 1000
    by_origin = defaultdict(lambda: {"t": 0.0, "low": 0.0, "central": 0.0, "high": 0.0})
    for x in flows:
        if x["line"] == "26140000":
            o = by_origin[x["origin"]]
            o["t"] += x["kg"] / 1000
            for sc in ("low", "central", "high"):
                o[sc] += x["tio2_t"][sc]
    rock = sum(x["kg"] for x in flows if x["class"] == "rock_ilmenite") / 1000
    sulphate_rock = all(x["route"] in ("sulphate", "both") for x in flows if x["class"] == "rock_ilmenite")
    out = {"flows": flows, "anchors": {"ilmenite_uv": u_ilm, "rutile_uv": u_rut}, "lines": lines, "oat": oat,
           "by_route": dict(by_route), "by_band": dict(by_band), "by_origin": dict(by_origin),
           "rock_t": rock, "rock_share_of_ore": rock / ore["total_t"],
           "old_central_tio2_t": old["central"], "old_low_tio2_t": old["low"], "old_high_tio2_t": old["high"], "scrreen_tio2_t": old["scrreen"]}
    # capacity by route: the 2002 BREF table for the EU-27 sites, and a floor for sulphate capacity in the investigation period
    b02 = D["bref_capacity_2002"]["plants"]
    not_eu = ("Grimsby", "Greatham", "Stallingborough", "Fredrikstad")
    cap02 = {"chloride": sum(v[0] for k, v in b02.items() if k not in not_eu) * 1000,
             "sulphate": sum(v[1] for k, v in b02.items() if k not in not_eu) * 1000}
    if sum(v[0] for v in b02.values()) != D["bref_capacity_2002"]["chloride_kt"] or sum(v[1] for v in b02.values()) != D["bref_capacity_2002"]["sulphate_kt"]:
        raise SystemExit("the BREF plant capacities no longer add to its published totals")
    ip = D["capacity_ip"]
    sul_floor = sum(x.get("t", 0) + x.get("share", 0) * union_cap for x in ip["sulphate"])
    chl_known = sum(x["t"] for x in ip["chloride"])
    out["capacity"] = {"eu27_2002": cap02, "eu27_2002_chloride_share": cap02["chloride"] / (cap02["chloride"] + cap02["sulphate"]),
                       "union_ip_t": union_cap, "sulphate_floor_t": sul_floor, "sulphate_floor_share": sul_floor / union_cap,
                       "chloride_known_t": chl_known, "rest_t": union_cap - sul_floor - chl_known,
                       "chloride_ceiling_share": (union_cap - sul_floor) / union_cap}
    checks = [
        (0.45 < sul_floor / union_cap < 0.55, "the documented sulphate capacity is no longer about half of the Union's capacity in the investigation period"),
        (cap02["sulphate"] > 4 * cap02["chloride"], "the BREF's 2002 EU-27 sulphate capacity is no longer over four times the chloride"),
        (sulphate_rock, "a flow of Norwegian rock ilmenite now goes to a member state without a sulphate plant"),
        (all(x["route"] in ("chloride", "both") for x in flows if x["class"] in ("rutile", "rutile_sr")), "a rutile flow now goes to a member state without a chloride or chlorination plant"),
        (oat[0]["group"] == "unidentified_ZA", "South Africa's unidentified flows are no longer the assumption that moves the TiO2 total most"),
        (0.25 < out["rock_share_of_ore"] < 0.32, "the share of ore mass under 50% TiO2 (Norwegian rock ilmenite) no longer lies between 25% and 32%"),
        (old["scrreen"] < ore["tio2_t"]["low"], "SCRREEN's single factor no longer falls below the new range"),
        (ore["tio2_t"]["central"] > old["central"], "the new central estimate is no longer above the 16 December central scenario"),
        (u_ilm < 0.40 and u_rut > 1.0, "the ilmenite and rutile anchors are no longer below 0.40 and above 1.00 EUR/kg"),
        (by_route["chloride"]["t"] > by_route["sulphate"]["t"] * 0.5, "the chloride-state share of feed sentence no longer holds"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("titanium page text no longer matches the deposit data: " + message)
    return out


def evaluate_national(D, dep, orig, imp):
    """Extension of 18 December 2026: the producing countries' own official reports set against the flow-by-flow reading.

    Every official figure is in data/deposits.json (official_figures, za_official, fx); the EU side comes from the
    Comext tables of this study. Currency conversions use the ECB's annual mean reference rates. Unit values in
    euros per kilogram: the producing country's figure is free on board (or as declared), the EU's is at the border,
    so the EU's is expected to be somewhat higher.
    """
    F, Z, FX = D["official_figures"], D["za_official"], D["fx"]
    ore_line = "26140000"
    ore = dep["lines"][ore_line]

    def eu(origin, year, line=ore_line):
        kg, eur = orig[(line, year)].get(origin, (0, 0))
        return kg / 1000, (eur / kg if kg else None)

    # South Africa: the EU's record against South Africa's whole reported concentrate exports
    za_years = sorted(Z["concentrate_exports_kt"])
    za_rows = [{"year": int(y), "sa_exports_kt": Z["concentrate_exports_kt"][y], "eu_imports_kt": eu("ZA", int(y))[0] / 1000,
                "eu_uv": eu("ZA", int(y))[1]} for y in za_years]
    sa_conc_uv23 = Z["concentrate_export_zar_per_t"]["2023"] / Z["zar_per_eur"]["2023"] / 1000
    sa_slag_uv23 = Z["slag_export_zar_thousand"]["2023"] * 1000 / Z["slag_exports_t"]["2023"] / Z["zar_per_eur"]["2023"] / 1000
    za = dep["by_origin"]["ZA"]
    alt = D["za_slag_reading"]
    za_slag = {sc: za["t"] * alt[sc] for sc in ("low", "central", "high")}
    za_alt_total = ore["tio2_t"]["central"] - za["central"] + za_slag["central"]
    # Canada: the same product moved from the ore line to the slag line
    ca_series = {y: {"ore_kt": eu("CA", y)[0] / 1000, "slag_kt": eu("CA", y, "26209960")[0] / 1000} for y in range(2019, YL + 1)}
    A = D["anchors"]
    u_ilm, u_rut = dep["anchors"]["ilmenite_uv"], dep["anchors"]["rutile_uv"]
    ca_flows = [x for x in dep["flows"] if x["origin"] == "CA" and x["line"] == ore_line]
    ca_mix = sum(x["kg"] / 1000 * (A["mix_central"]["ilmenite"] + (x["uv"] - u_ilm) / (u_rut - u_ilm) * (A["mix_central"]["rutile"] - A["mix_central"]["ilmenite"]))
                 for x in ca_flows)
    ca_now = sum(x["tio2_t"]["central"] for x in ca_flows)
    tot25 = ore["total_t"]
    crm = F["eu_crm23_sourcing_ores"]
    eu_share25 = {k: eu(k, YL)[0] / tot25 for k in crm if k not in ("GB", "note")}
    # Sierra Leone, Ukraine, Mozambique, Australia, India: unit values side by side
    usd = FX["usd_per_eur"]
    sl_uv23 = F["sl_rutile_exports_2023"][1] / F["sl_rutile_exports_2023"][0] / usd["2023"] / 1000
    ua = F["ua_2023"]
    ua_cz_uv = ua["czechia_musd"] / ua["czechia_kt"] / usd["2023"]
    eu_ua_cz23 = imp[(ore_line, 2023)].get("CZ", {}).get("UA", (0, 0))
    mz = F["mz_2024"]
    mz_uv24 = mz["heavy_sand_export_usd"] / mz["all_heavy_sand_exports_t"] / usd["2024"] / 1000
    wa = {k: v[1] / v[0] / FX["aud_per_eur"]["2025"] / 1000 for k, v in F["wa_2025_sales"].items() if k != "note"}
    au = {x["importer"]: x["uv"] for x in dep["flows"] if x["origin"] == "AU"}
    ind = F["india_exports_t"]
    in_uv = {"BE 2021-22": ind["2021-22"]["BE"][1] / ind["2021-22"]["BE"][0], "NL 2021-22": ind["2021-22"]["NL"][1] / ind["2021-22"]["NL"][0],
             "NL 2022-23": ind["2022-23"]["NL"][1] / ind["2022-23"]["NL"][0], "all 2022-23": ind["all_2022-23"][1] / ind["all_2022-23"][0]}
    out = {"za": {"rows": za_rows, "sa_conc_uv23": sa_conc_uv23, "sa_slag_uv23": sa_slag_uv23, "slag_reading": za_slag,
                  "alt_total_central": za_alt_total, "alt_change": za_alt_total - ore["tio2_t"]["central"]},
           "ca": {"series": ca_series, "mix_central_t": ca_mix, "slag_central_t": ca_now, "change_t": ca_now - ca_mix, "t": sum(x["kg"] for x in ca_flows) / 1000},
           "crm": {"crm2023": crm, "eu_2025": eu_share25},
           "sl": {"official_rutile_uv23": sl_uv23, "eu_uv23": eu("SL", 2023)[1], "eu_t23": eu("SL", 2023)[0]},
           "ua": {"official_cz_kt": ua["czechia_kt"], "official_cz_uv": ua_cz_uv, "eu_cz_kt": eu_ua_cz23[0] / 1e6,
                  "eu_cz_uv": eu_ua_cz23[1] / eu_ua_cz23[0] if eu_ua_cz23[0] else None, "official_total_kt": ua["exports_kt"], "eu_total_kt": eu("UA", 2023)[0] / 1000},
           "mz": {"official_uv24": mz_uv24, "eu_uv24": eu("MZ", 2024)[1], "eu_t24": eu("MZ", 2024)[0]},
           "au": {"wa_uv25": wa, "eu_uv25": au},
           "in": {"rupee_k_per_t": in_uv}}
    checks = [
        (all(r["eu_imports_kt"] >= 0.9 * r["sa_exports_kt"] for r in za_rows), "EU imports of South African ore are no longer close to or above South Africa's reported concentrate exports in every year"),
        (all(r["eu_imports_kt"] > r["sa_exports_kt"] for r in za_rows if r["year"] >= 2022), "EU imports of South African ore no longer exceed South Africa's reported concentrate exports in 2022 and 2023"),
        (ore["tio2_t"]["low"] < za_alt_total < ore["tio2_t"]["high"], "the slag reading of South Africa's ore no longer lies inside the range"),
        (abs(sa_conc_uv23 / sa_slag_uv23 - 1) < 0.05, "South Africa's concentrate and slag export unit values of 2023 are no longer within 5% of each other"),
        (ca_series[2019]["ore_kt"] > 10 * ca_series[2024]["ore_kt"] and ca_series[2024]["slag_kt"] > ca_series[2019]["slag_kt"], "Canada's ore line no longer fell while its slag line rose"),
        (crm["CA"] > 3 * eu_share25["CA"], "Canada's 2025 share of EU ore imports is no longer far below the CRM study's 14%"),
        (abs(out["sl"]["eu_uv23"] / sl_uv23 - 1) < 0.05, "Sierra Leone's 2023 EU unit value is no longer within 5% of its official rutile export unit value"),
        (out["ua"]["eu_cz_uv"] is not None and out["ua"]["eu_cz_uv"] > ua_cz_uv and out["ua"]["eu_cz_kt"] < ua["czechia_kt"],
         "the EU's 2023 record of Ukrainian ore in Czechia is no longer smaller in tonnes and dearer per kilogram than Ukraine's"),
        (out["mz"]["eu_uv24"] > 2 * mz_uv24, "the EU's Mozambican unit value is no longer over twice Mozambique's average heavy-sand export value"),
        (wa["ilmenite"] < au["FR"] < wa["leucoxene"] and au["BE"] > wa["synthetic rutile"] * 0.95, "Australia's EU unit values no longer sit at the Western Australian ilmenite and synthetic rutile levels"),
        (in_uv["NL 2022-23"] < 0.6 * in_uv["all 2022-23"] and in_uv["BE 2021-22"] < in_uv["NL 2022-23"], "India's EU-bound ilmenite is no longer the cheapest of its exports"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("titanium page text no longer matches the official reports: " + message)
    return out


def evaluate_europe(inputs, world):
    T = load_trade()
    E = load(EUROPE)
    L = load(LINKS)
    ann, orig, imp, mon = T["ann"], T["orig"], T["imp"], T["mon"]
    aw = E["content"]["atomic_weights"]
    ti_per_tio2 = aw["titanium"] / (aw["titanium"] + 2 * aw["oxygen"])
    tio2_per_ti = 1 / ti_per_tio2

    def imports(line, y):
        return ann.get((line, "import", y), (0, 0))

    def exports(line, y):
        return ann.get((line, "export", y), (0, 0))

    def origins(lines, y):
        out = defaultdict(lambda: [0, 0])
        for line in lines:
            for o, (kg, eur) in orig.get((line, y), {}).items():
                out[o][0] += kg
                out[o][1] += eur
        return out

    def total(lines, y, flow="import"):
        kg = sum(ann.get((line, flow, y), (0, 0))[0] for line in lines)
        eur = sum(ann.get((line, flow, y), (0, 0))[1] for line in lines)
        return kg, eur

    def shares(lines, y):
        tot = total(lines, y)[0]
        o = origins(lines, y)
        if abs(sum(v[0] for v in o.values()) / tot - 1) > 0.01:
            raise SystemExit(f"origins of {lines} in {y} do not add to the extra-EU total")
        return {k: v[0] / tot for k, v in o.items()}, o, tot

    def ranked(lines, y):
        s, _, _ = shares(lines, y)
        return sorted(s, key=s.get, reverse=True)

    # 1. EU trade by line
    lines = {}
    for code, cn, label, holds in LINES:
        s, o, tot = shares([code], YL)
        top = ranked([code], YL)[0]
        lines[code] = {"cn": cn, "label": label, "holds": holds,
                       "imports_t": {y: imports(code, y)[0] / 1000 for y in range(2015, 2026) if (code, "import", y) in ann},
                       "imports_eur": {y: imports(code, y)[1] for y in range(2015, 2026) if (code, "import", y) in ann},
                       "exports_t": {y: exports(code, y)[0] / 1000 for y in range(2015, 2026) if (code, "export", y) in ann},
                       "uv_2025": imports(code, YL)[1] / imports(code, YL)[0],
                       "top_origin": top, "top_share": s[top], "china_share": s.get("CN", 0.0)}

    # 2. Ores: origins, unit values and grade scenarios
    c = E["content"]
    usgs = c["usgs_country_2022"]
    central = {k: v["content_kt"] * 1000 / v["gross_t"] for k, v in usgs.items() if len(k) == 2}
    central["SL"] = usgs["SL_rutile"]["content_kt"] * 1000 / usgs["SL_rutile"]["gross_t"]
    central["NO"] = (c["norway"]["low"] + c["norway"]["high"]) / 2
    scrreen_tio2 = c["scrreen_ores_ti"] * tio2_per_ti
    no_usgs = usgs["NO_usgs"]["content_kt"] * 1000 / usgs["NO_usgs"]["gross_t"]

    def grade(origin, scenario):
        if scenario == "low":
            return c["norway"]["low"] if origin == "NO" else c["ilmenite_range"]["low"]
        if scenario == "high":
            if origin == "NO":
                return c["norway"]["high"]
            return 0.95 if origin in ("ZA", "AU", "SL", "UA") else c["ilmenite_range"]["high"]
        return central.get(origin, scrreen_tio2)

    def ore_content(y, scenario):
        _, o, _ = shares(["26140000"], y)
        return sum(kg * grade(k, scenario) for k, (kg, _) in o.items())

    ore_s, ore_o, ore_tot = shares(["26140000"], YL)
    ore_rank = ranked(["26140000"], YL)
    ore_rows = []
    for k in ore_rank[:8]:
        kg, eur = ore_o[k]
        ore_rows.append({"origin": k, "t_2019": origins(["26140000"], Y0).get(k, [0, 0])[0] / 1000, "t": kg / 1000,
                         "share": ore_s[k], "uv": eur / kg, "grade": grade(k, "central"), "tio2_t": kg * grade(k, "central") / 1000})
    ore_scen = {sc: ore_content(YL, sc) / 1000 for sc in ("low", "central", "high")}
    ore_central_no_usgs = ore_scen["central"] + ore_o["NO"][0] * (no_usgs - central["NO"]) / 1000
    ore_scen_ti = {sc: v * ti_per_tio2 for sc, v in ore_scen.items()}
    ore_scrreen_tio2 = ore_tot * scrreen_tio2 / 1000

    # SCRREEN benchmark: its own rule (32% titanium on net imports, 2016-2020) against its published 456,539 t
    yrs = range(2016, 2021)
    net = sum(imports("26140000", y)[0] - exports("26140000", y)[0] for y in yrs) / len(yrs)
    bench = {"net_imports_t": net / 1000, "ti_t_rule": net * c["scrreen_ores_ti"] / 1000,
             "published_t": E["reference"]["scrreen_table1"]["eu_consumption_t_ti"],
             "central_ti_t": sum(ore_content(y, "central") for y in yrs) / len(yrs) * ti_per_tio2 / 1000}
    bench["rule_over_published"] = bench["ti_t_rule"] / bench["published_t"]
    sup_1620 = defaultdict(int)
    tot_1620 = 0
    for y in yrs:
        _, o, tt = shares(["26140000"], y)
        tot_1620 += tt
        for k, (kg, _) in o.items():
            sup_1620[k] += kg
    sup_1620 = {k: v / tot_1620 for k, v in sup_1620.items()}
    gross_1516 = sum(imports("26140000", y)[0] for y in (2015, 2016)) / 2 / 1000
    met_1620 = defaultdict(int)
    met_tot = 0
    for y in yrs:
        _, o, tt = shares(["81082000"], y)
        met_tot += tt
        for k, (kg, _) in o.items():
            met_1620[k] += kg
    met_1620 = {k: v / met_tot for k, v in met_1620.items()}
    rmis_tr = E["reference"]["rmis_trade_meur"]
    rmis_diff = max(abs(imports(code, int(y))[1] / 1e6 / val - 1) for code, d in rmis_tr.items() for y, val in d.items())

    # 3. Slag
    slag_s, slag_o, slag_tot = shares(["26209960"], YL)
    slag = {"t": {y: imports("26209960", y)[0] / 1000 for y in (Y0, 2022, YM, 2024, YL)},
            "canada": {y: shares(["26209960"], y)[0].get("CA", 0) for y in (Y0, YM, YL)},
            "norway": {y: shares(["26209960"], y)[0].get("NO", 0) for y in (Y0, YM, YL)},
            "uv_ca": slag_o["CA"][1] / slag_o["CA"][0], "uv_no": slag_o["NO"][1] / slag_o["NO"][0]}
    slag_grade = {"low": c["us_slag_floor_ti"] * tio2_per_ti, "central": c["scrreen_slag_ti"] * tio2_per_ti, "high": 0.95}
    slag["tio2_t"] = {sc: slag_tot * g / 1000 for sc, g in slag_grade.items()}
    deposits = evaluate_deposits(load(DEPOSITS), imp, ann, ti_per_tio2, {**ore_scen, "scrreen": ore_scrreen_tio2},
                                  E["ad_case"]["union_capacity_t"][-1])
    deposits["national"] = evaluate_national(load(DEPOSITS), deposits, orig, imp)

    # 4. Member states importing ores and slag
    ms = []
    for m in EU27:
        o_kg = imp[("26140000", YL)].get(m, {}).get("extra-EU", (0, 0))[0]
        s_kg = imp[("26209960", YL)].get(m, {}).get("extra-EU", (0, 0))[0]
        if o_kg + s_kg == 0:
            continue
        named = {k: v[0] for k, v in imp[("26140000", YL)].get(m, {}).items() if k != "extra-EU"}
        top = max(named, key=named.get) if named else None
        ms.append({"importer": m, "ores_t": o_kg / 1000, "slag_t": s_kg / 1000, "top_origin": top,
                   "top_share": (named[top] / o_kg) if top and o_kg else 0.0})
    ms.sort(key=lambda r: r["ores_t"] + r["slag_t"], reverse=True)

    def top_origin(line, member):
        named = {k: v[0] for k, v in imp[(line, YL)].get(member, {}).items() if k != "extra-EU"}
        return max(named, key=named.get) if named else None
    ms_origin = {mm: {"ores": top_origin("26140000", mm), "slag": top_origin("26209960", mm)} for mm in ("DE", "CZ", "SI", "BE", "PL", "ES")}
    ore_s24 = shares(["26140000"], 2024)[0]
    ms_tot = sum(r["ores_t"] + r["slag_t"] for r in ms)

    # 5. Pigment (3206 11 00 and 2823 00 00 together: the product of the anti-dumping case)
    pig = {}
    for y in (Y0, 2022, YM, 2024, YL):
        s, o, tot = shares(PIG, y)
        pig[y] = {"t": tot / 1000, "china": s.get("CN", 0.0), "shares": s, "kg": {k: v[0] for k, v in o.items()},
                  "uv": {k: v[1] / v[0] for k, v in o.items() if v[0]}, "exports_t": total(PIG, y, "export")[0] / 1000}
    pig3206 = {y: shares(["32061100"], y)[0].get("CN", 0.0) for y in (Y0, YM, 2024, YL)}
    pig_rank = sorted(pig[YL]["kg"], key=pig[YL]["kg"].get, reverse=True)

    # PRODCOM sold production, EU-27
    prod = defaultdict(dict)
    for r in read_csv("prodcom_sold_production.csv"):
        if r["country"] == "EU27":
            prod[r["code"]][int(r["year"])] = {"q": int(r["quantity"]) if r["quantity"] else None, "flag": r["quantity_flag"],
                                               "unit": r["unit"]}
    pc = {y: {"oxides_t": prod["20121150"][y]["q"] / 1000, "oxides_flag": prod["20121150"][y]["flag"],
              "pigments_t": prod["20122415"][y]["q"] / 1000, "pigments_flag": prod["20122415"][y]["flag"],
              "other_t": prod["20122419"][y]["q"] / 1000, "other_flag": prod["20122419"][y]["flag"]} for y in range(2019, 2026)}
    for y in pc:
        pc[y]["sum_t"] = pc[y]["oxides_t"] + pc[y]["pigments_t"]
    ores_prodcom = {y: (prod["07291930"][y]["q"] or 0) / 1000 for y in range(2019, 2025)}
    feti_prodcom = {y: (prod["24101255"][y]["q"] or 0) / 1000 for y in (2023, 2024, 2025)}
    # Apparent consumption in tonnes of TiO2. PRODCOM counts kilograms of TiO2; trade is converted at 100% for
    # 2823 00 00 and at 90% for 3206 11 00 (the middle of the line's 80% to 100%), with 80% and 100% as bounds,
    # the same factors as for titanium dioxide imported directly (section 9).
    f3206 = {"low": 0.80, "central": 0.90, "high": 1.00}

    def tio2_t(kg_2823, kg_3206, f):
        return (kg_2823 + kg_3206 * f) / 1000

    app = {}
    for y in (Y0, YM, YL):
        cn = (origins(["28230000"], y).get("CN", [0, 0])[0], origins(["32061100"], y).get("CN", [0, 0])[0])
        a, net = {}, {}
        for sc, f in f3206.items():
            net[sc] = (tio2_t(imports("28230000", y)[0], imports("32061100", y)[0], f)
                       - tio2_t(exports("28230000", y)[0], exports("32061100", y)[0], f))
            a[sc] = pc[y]["sum_t"] + net[sc]
        app[y] = {"t": a["central"], "t_low": a["low"], "t_high": a["high"], "basis": "tonnes of TiO2",
                  "china_share": tio2_t(cn[0], cn[1], f3206["central"]) / a["central"],
                  "net_import_reliance": net["central"] / a["central"]}

    # SCRREEN's oxide stage on its own scope (its Figure 22): PRODCOM 20121150 plus net trade in 2823 00 00 and
    # 2620 99 60, in titanium content at its factors (60% for oxides, 54% for slag); 2016-2020 average.
    ox_f, sl_f = E["content"]["scrreen_oxides_ti"], E["content"]["scrreen_slag_ti"]

    def scr_ox(y):
        net_ti = ((imports("28230000", y)[0] - exports("28230000", y)[0]) * ox_f
                  + (imports("26209960", y)[0] - exports("26209960", y)[0]) * sl_f) / 1000
        return prod["20121150"][y]["q"] / 1000 * ox_f + net_ti, net_ti
    ox_years = [scr_ox(y) for y in range(2016, 2021)]
    scr_oxides = {"consumption_t_ti": sum(c_ for c_, _ in ox_years) / 5,
                  "import_reliance": sum(n for _, n in ox_years) / sum(c_ for c_, _ in ox_years),
                  "import_reliance_latest": scr_ox(YL)[1] / scr_ox(YL)[0],
                  "published_t": E["reference"]["scrreen_table2"]["eu_consumption_t"],
                  "published_reliance": E["reference"]["scrreen_table2"]["import_reliance"]}

    ad = E["ad_case"]

    # 6. The episode: monthly imports of the duty's product, China and all origins outside the EU
    months = sorted({m for (line, o), d in mon.items() if line in PIG for m in d})

    def month_kg(m, origin):
        return sum(mon.get((line, origin), {}).get(m, (0, 0))[0] for line in PIG)

    def month_eur(m, origin):
        return sum(mon.get((line, origin), {}).get(m, (0, 0))[1] for line in PIG)

    def span(a, b):
        return [m for m in months if a <= m <= b]

    periods = [("Investigation period", "Oct 2022 to Sep 2023", "2022-10", "2023-09"),
               ("After initiation, before duties", "Dec 2023 to Jun 2024", "2023-12", "2024-06"),
               ("Provisional duty", "Aug to Dec 2024", "2024-08", "2024-12"),
               ("Definitive duty", "Feb to Dec 2025", "2025-02", "2025-12"),
               ("Definitive duty", "Jan to Oct 2026", "2026-01", months[-1])]
    ep = []
    for label, when, a, b in periods:
        ms_ = span(a, b)
        cn = sum(month_kg(m, "CN") for m in ms_) / len(ms_)
        allx = sum(month_kg(m, "extra-EU") for m in ms_) / len(ms_)
        uv = sum(month_eur(m, "CN") for m in ms_) / sum(month_kg(m, "CN") for m in ms_)
        ep.append({"label": label, "when": when, "months": len(ms_), "china_t": cn / 1000, "all_t": allx / 1000,
                   "other_t": (allx - cn) / 1000, "china_share": cn / allx, "china_uv": uv})
    monthly = [{"month": m, "china_t": month_kg(m, "CN") / 1000, "all_t": month_kg(m, "extra-EU") / 1000} for m in months if m >= "2022-01"]
    low_month = min((r for r in monthly if "2024-07" <= r["month"] <= "2025-12"), key=lambda r: r["china_t"] / r["all_t"])

    grew = []
    for k in sorted(set(pig[YM]["kg"]) | set(pig[YL]["kg"]), key=lambda k: -pig[YL]["kg"].get(k, 0)):
        a, b = pig[YM]["kg"].get(k, 0) / 1000, pig[YL]["kg"].get(k, 0) / 1000
        grew.append({"origin": k, "t_2023": a, "t_2025": b, "change_t": b - a})
    top_grew = [g for g in grew if g["origin"] != "CN"][:6]

    def ms_pig(m, y, origin):
        return sum(imp[(line, y)].get(m, {}).get(origin, (0, 0))[0] for line in PIG) / 1000

    ms_cn = []
    for m in EU27:
        a, b = ms_pig(m, YM, "CN"), ms_pig(m, YL, "CN")
        xa, xb = ms_pig(m, YM, "extra-EU"), ms_pig(m, YL, "extra-EU")
        if max(a, b) < 1:
            continue
        ms_cn.append({"importer": m, "cn_2023": a, "cn_2025": b, "share_2023": a / xa if xa else 0, "share_2025": b / xb if xb else 0,
                      "x_2025": xb})
    ms_cn.sort(key=lambda r: r["cn_2023"], reverse=True)

    # 7. Ferro-titanium
    fe = {y: shares(["72029100"], y) for y in (2024, YL)}
    feti = {"t_2024": fe[2024][2] / 1000, "t_2025": fe[YL][2] / 1000, "ru_2024": fe[2024][0].get("RU", 0), "ru_2025": fe[YL][0].get("RU", 0),
            "gb_2025": fe[YL][0].get("GB", 0), "in_2025": fe[YL][0].get("IN", 0)}

    # 8. Metal (aerospace study's tables)
    un_s, un_o, un_tot = shares(["81082000"], YL)
    mill_s, mill_o, mill_tot = shares(list(MILL), YL)
    mill_s19, _, _ = shares(list(MILL), Y0)
    sponge = defaultdict(dict)
    for r in read_csv("metal_sponge_usgs.csv"):
        if r["output_t"]:
            sponge[int(r["year"])][r["country"]] = float(r["output_t"])
    sp25 = sponge[YL]
    sp25_sum = sum(sp25.values())
    metal = {"unwrought_t": un_tot / 1000, "unwrought_shares": {k: un_s.get(k, 0) for k in ("KZ", "SA", "JP", "US", "CN", "RU")},
             "unwrought_rank": ranked(["81082000"], YL)[:5], "mill_t": mill_tot / 1000, "mill_china": mill_s.get("CN", 0),
             "mill_us": mill_s.get("US", 0), "mill_russia": mill_s.get("RU", 0), "mill_russia_2019": mill_s19.get("RU", 0),
             "mill_rank": ranked(list(MILL), YL)[:4], "scrap_exports_t": exports("81083000", YL)[0] / 1000,
             "sponge_sum_2025_kt": sp25_sum / 1000, "sponge_china_2025": sp25["China"] / sp25_sum, "sponge_china_2025_kt": sp25["China"] / 1000}

    # 9. Titanium dioxide inside goods (Modelled)
    goods_kg = {}
    for r in read_csv("eu_goods_imports.csv"):
        if r["origin"] == "extra-EU" and int(r["year"]) == YL:
            goods_kg[r["heading"]] = (int(r["kg"]), int(r["eur"] or 0))
    goods_kg["32061900"] = imports("32061900", YL)
    ig = E["inside_goods"]
    goods = []
    for g in ig["goods"]:
        kg, eur = goods_kg[g["heading"]]
        goods.append({**g, "t": kg / 1000, "eur": eur, "tio2": {sc: kg * g[sc] / 1000 for sc in ("low", "central", "high")}})
    inside_central = sum(g["tio2"]["central"] for g in goods)
    oat = []
    for g in goods:
        lo = inside_central - g["tio2"]["central"] + g["tio2"]["low"]
        hi = inside_central - g["tio2"]["central"] + g["tio2"]["high"]
        oat.append({"heading": g["heading"], "low": lo, "high": hi, "swing": hi - lo})
    oat.sort(key=lambda r: r["swing"], reverse=True)
    inside_all_low = sum(g["tio2"]["low"] for g in goods)
    inside_all_high = sum(g["tio2"]["high"] for g in goods)
    direct = {"2823": imports("28230000", YL)[0] / 1000, "3206": imports("32061100", YL)[0] / 1000}
    direct_tio2 = {"low": direct["2823"] + direct["3206"] * 0.80, "central": direct["2823"] + direct["3206"] * 0.90,
                   "high": direct["2823"] + direct["3206"] * 1.0}
    no_factor = []
    for g in ig["no_factor"]:
        kg, eur = goods_kg.get(g["heading"], (None, None))
        no_factor.append({**g, "t": None if kg is None else kg / 1000, "eur": eur})

    # 10. Three layers
    links = L["links"]

    def layer3(stage):
        ls = [x for x in links if x["stage"] == stage]
        named = [x for x in ls if not (x["seller"] in ("none named",) and x["seller_country"] in ("not stated",))]
        return {"links": len(ls), "europe": sum(1 for x in ls if x["europe"]), "named": len(named),
                "china_supply": sum(1 for x in ls if x["china"] and x["relation"] != "ownership"),
                "china_owner": sum(1 for x in ls if x["china"] and x["relation"] == "ownership")}

    w = world
    g22 = inputs["gross_2022"]
    rows3 = [
        {"stage": "Mineral concentrates", "line": "CN 2614 00 00",
         "layer1": {"country": "China", "share": w["concentrates"]["2024"]["share"]["China"], "year": 2024,
                    "basis": "TiO2 content of ilmenite and rutile output, share of the world total", "class": "official statistic (estimate)", "source": "USGS Mineral Commodity Summaries 2026"},
         "layer2": {"country": "China", "share_mass": ore_s.get("CN", 0.0), "leading_origin": ore_rank[0], "leading_share_mass": ore_s[ore_rank[0]],
                    "second_origin": ore_rank[1], "second_share_mass": ore_s[ore_rank[1]], "year": YL,
                    "basis": "EU-27 imports from outside the EU by declared origin, gross weight of concentrate", "class": "official statistic"},
         "layer3": {**layer3("ores"), "what": "Kronos feeds its European sulphate plants from its own Tellnes mine and buys natural rutile or upgraded slag for its chloride plants from suppliers it does not name; Eramet supplies ilmenite to INEOS Tyssedal under a long-term contract; Ukraine's seller names Belgium, Poland and Czechia among its export markets; Cinkarna names no supplier"}},
        {"stage": "Titanium slag", "line": "CN 2620 99 60",
         "layer1": {"country": "South Africa and Canada (only countries quantified)", "share": g22["slag"]["South Africa"] / g22["slag_world"],
                    "canada_share": g22["slag"]["Canada"] / g22["slag_world"], "year": 2022,
                    "basis": "gross weight; slag made in China, India, Kazakhstan, Norway, Russia and Vietnam is not quantified", "class": "official statistic", "source": "USGS Minerals Yearbook 2022"},
         "layer2": {"country": "China", "share_mass": slag_s.get("CN", 0.0), "leading_origin": "CA", "leading_share_mass": slag_s["CA"], "year": YL,
                    "basis": "EU-27 imports from outside the EU, gross weight", "class": "official statistic"},
         "layer3": {**layer3("slag"), "what": "Rio Tinto sells its Sorel slag mainly to sulphate-process pigment makers it does not name; the customs record shows Canadian slag cleared in Slovenia, the Netherlands and Spain; INEOS Tyssedal names no customer"}},
        {"stage": "Titanium dioxide pigment", "line": "CN 3206 11 00 and 2823 00 00",
         "layer1": {"country": "China", "share": w["capacity"]["pigment_china_2025"], "year": 2025,
                    "basis": "year-end pigment capacity, not output; no source read gives world output by country", "class": "official statistic (capacity)", "source": "USGS Mineral Commodity Summaries 2026"},
         "layer2": {"country": "China", "share_mass": pig[YL]["china"], "share_mass_2023": pig[YM]["china"], "year": YL,
                    "basis": "EU-27 imports from outside the EU, mass of product", "class": "official statistic"},
         "layer3": {**layer3("pigment"), "what": "The Commission found that the two laminate-paper makers bought [10-40]% of their titanium dioxide from China, and that Chinese titanium dioxide was a negligible, minor or partial share of costs for the paint, ink and masterbatch makers it verified"}},
        {"stage": "Sponge and unwrought titanium", "line": "CN 8108 20 00",
         "layer1": {"country": "China", "share": metal["sponge_china_2025"], "year": YL,
                    "basis": "sponge output, share of the sum of countries (US output nil in 2025)", "class": "official statistic (estimate)", "source": "USGS Mineral Commodity Summaries 2026"},
         "layer2": {"country": "China", "share_mass": un_s.get("CN", 0.0), "leading_origin": metal["unwrought_rank"][0],
                    "leading_share_mass": un_s[metal["unwrought_rank"][0]], "year": YL, "basis": "EU-27 imports from outside the EU, mass; sponge, ingot and powder together", "class": "official statistic"},
         "layer3": {**layer3("sponge and unwrought metal"), "what": "The JRC names Kazakhstan as an example origin of the sponge melted at Timet Savoie and EcoTitanium in France; a US melter names China among four sponge origins"}},
        {"stage": "Mill products and other articles", "line": "CN 8108 90 30, 50, 60 and 90",
         "layer1": {"country": "China", "share": inputs["metal"]["jrc_mill_2021"]["China"] / 100, "year": 2021,
                    "basis": "mill product output, share of the world", "class": "estimate (JRC, from industry data)", "source": "JRC (2025)"},
         "layer2": {"country": "China", "share_mass": mill_s.get("CN", 0.0), "leading_origin": metal["mill_rank"][0],
                    "leading_share_mass": mill_s[metal["mill_rank"][0]], "year": YL, "basis": "EU-27 imports from outside the EU, mass of the four lines together", "class": "official statistic"},
         "layer3": {**layer3("mill products"), "what": "Airbus wrote in 2022 that part of its titanium came from Russia; no document read names a Chinese supplier of mill products to a European buyer"}},
    ]
    three_layers = {
        "definitions": {
            "layer1": "share of world production of the stage held by the leading country, with stage, year, unit and denominator",
            "layer2": "share of EU-27 imports from outside the EU, by declared origin, under the customs line that holds the good; mass",
            "layer3": "documented sourcing links, data/sourcing_links.json: links recorded, links with a buyer in the EU or EEA, links that name a seller or origin, links that name a Chinese seller or origin, links that name a Chinese owner",
        },
        "rows": rows3, "links_file": "data/sourcing_links.json", "links": len(links),
        "links_buyers_in_europe": sum(1 for x in links if x["europe"]),
        "links_china_supply": sum(1 for x in links if x["china"] and x["relation"] != "ownership"),
        "links_china_supply_europe": sum(1 for x in links if x["china"] and x["relation"] != "ownership" and x["europe"]),
        "links_china_owner": sum(1 for x in links if x["china"] and x["relation"] == "ownership"),
    }

    # 11. Plant register counts
    plants = E["plants"]
    pigment_eu = [p for p in plants if p["stage"] == "pigment" and p["country"] not in ("Norway", "United Kingdom")]
    stopped = {"Duisburg-Homberg": 50000, "Scarlino": 80000, "Botlek, Rotterdam": 90000}
    stopped_t = sum(stopped.values())

    res = {"lines": lines, "ore": {"rows": ore_rows, "rank": ore_rank, "shares": ore_s, "total_t": ore_tot / 1000,
                                   "scenarios_tio2_t": ore_scen, "scenarios_ti_t": ore_scen_ti, "scrreen_tio2_t": ore_scrreen_tio2,
                                   "scrreen_factor_tio2": scrreen_tio2, "norway_usgs_ratio": no_usgs, "central_grades": central,
                                   "central_tio2_t_norway_at_usgs": ore_central_no_usgs,
                                   "uv": {k: v[1] / v[0] for k, v in ore_o.items() if v[0]}},
           "bench": bench, "suppliers_2016_2020": sup_1620, "gross_2015_2016_t": gross_1516, "metal_suppliers_2016_2020": met_1620,
           "rmis_trade_max_diff": rmis_diff,
           "slag": slag, "slag_grade": slag_grade, "member_states": ms, "member_states_total_t": ms_tot, "member_state_origins": ms_origin,
           "ore_shares_2024": {k: ore_s24.get(k, 0) for k in ("NO", "ZA")},
           "pigment": {str(y): v for y, v in pig.items()}, "pigment_3206_china": pig3206, "pigment_rank": pig_rank,
           "prodcom": pc, "scrreen_oxides": scr_oxides, "ores_prodcom": ores_prodcom, "feti_prodcom": feti_prodcom, "apparent": app, "episode": ep, "monthly": monthly, "low_month": low_month, "grew": top_grew,
           "member_states_china": ms_cn, "feti": feti, "metal": metal,
           "inside": {"goods": goods, "central": inside_central, "oat": oat, "all_low": inside_all_low, "all_high": inside_all_high,
                      "direct_tio2": direct_tio2, "no_factor": no_factor},
           "three_layers": three_layers, "plants": {"count": len(plants), "pigment_eu": len(pigment_eu), "stopped_t": stopped_t,
                                                     "stopped_share_of_capacity": stopped_t / ad["union_capacity_t"][-1]},
           "ti_per_tio2": ti_per_tio2, "deposits": deposits}
    checks_europe(res, E, ad)
    return res


def checks_europe(r, E, ad):
    L, ore, pig, ep, m = r["lines"], r["ore"], r["pigment"], r["episode"], r["metal"]
    tl = r["three_layers"]
    checks = [
        (ore["rank"][:2] == ["NO", "ZA"], "Norway and South Africa are no longer the two leading origins of EU ore imports in 2025"),
        (ore["shares"].get("CN", 0) < 0.005, "China's share of EU ore imports is no longer under half a percent"),
        (ore["uv"]["NO"] < ore["uv"]["ZA"] < ore["uv"]["SL"], "the unit-value order Norway < South Africa < Sierra Leone no longer holds"),
        (ore["scenarios_tio2_t"]["low"] < ore["scrreen_tio2_t"] < ore["scenarios_tio2_t"]["high"], "SCRREEN's factor no longer falls inside the scenario range"),
        (0.95 < r["bench"]["rule_over_published"] < 1.10, "SCRREEN's rule no longer reproduces its published consumption to within 10%"),
        (r["slag"]["canada"][2025] > 0.9 and r["slag"]["canada"][2019] > 0.85, "Canada no longer supplies over 90% of EU slag imports"),
        (pig["2023"]["china"] > 0.40 and pig["2025"]["china"] < 0.30 and pig["2019"]["china"] < pig["2023"]["china"],
         "the pigment sentence (China above 40% in 2023, below 30% in 2025) no longer matches"),
        (r["pigment_rank"][0] == "CN" and r["pigment_rank"][1] == "GB" and set(r["pigment_rank"][:3]) == {"CN", "GB", "MX"},
         "China, the UK and Mexico are no longer the three leading pigment origins in that order"),
        (max(pig["2019"]["shares"], key=pig["2019"]["shares"].get) == "GB" and max(pig["2023"]["shares"], key=pig["2023"]["shares"].get) == "CN",
         "the answer (China became the largest origin between 2019 and 2023) no longer matches"),
        (ep[0]["china_share"] > 0.40 and ep[3]["china_share"] < 0.30 and ep[2]["china_share"] < ep[1]["china_share"],
         "the episode table no longer shows China's share falling after the duties"),
        (ep[1]["china_t"] > ep[0]["china_t"], "Chinese imports no longer rose after initiation"),
        (ep[3]["china_uv"] < ep[0]["china_uv"] and ep[4]["china_uv"] < ep[1]["china_uv"], "the Chinese unit value no longer fell"),
        (r["feti"]["ru_2024"] > 0.5 and r["feti"]["ru_2025"] < 0.02, "the ferro-titanium sentence no longer matches"),
        (round(m["unwrought_t"]) == 15728 and round(1000 * m["unwrought_shares"]["KZ"]) == 242 and round(1000 * m["unwrought_shares"]["CN"]) == 127,
         "the metal figures no longer equal those of the aerospace study (15,728 t; Kazakhstan 24.2%; China 12.7%)"),
        (round(m["mill_t"]) == 31014, "the mill-product total no longer equals the aerospace study's 31,014 t"),
        (abs(m["sponge_sum_2025_kt"] - 366.3) < 0.05 and round(1000 * m["sponge_china_2025"]) == 710, "the 2025 sponge figures no longer equal the aerospace study's"),
        (r["apparent"][2025]["china_share"] < ad["china_share"][-1], "China's share of apparent consumption in 2025 is no longer below the 22% of the investigation period"),
        (r["inside"]["central"] < r["inside"]["direct_tio2"]["central"] / 4, "the inside-goods central estimate is no longer under a quarter of direct imports"),
        (tl["links_china_supply"] == sum(1 for row in tl["rows"] for _ in range(row["layer3"]["china_supply"])), "the link counts do not add up"),
        (tl["rows"][0]["layer3"]["china_supply"] == 0 and tl["rows"][1]["layer3"]["china_supply"] == 0, "a link now names a Chinese supplier of ores or slag"),
        (r["plants"]["stopped_t"] == 220000, "the capacity named as stopped no longer adds to 220,000 t"),
        (L["81082000"]["top_origin"] == "KZ" and L["26209960"]["top_origin"] == "CA" and L["26140000"]["top_origin"] == "NO",
         "a leading origin in the trade table has changed"),
        (r["member_state_origins"]["DE"]["ores"] == "NO" and r["member_state_origins"]["CZ"]["ores"] == "UA"
         and r["member_state_origins"]["SI"]["ores"] == "MZ" and r["member_state_origins"]["SI"]["slag"] == "CA",
         "the member-state origins sentence (Germany Norway, Czechia Ukraine, Slovenia Mozambique and Canada) no longer matches"),
        (r["ore_shares_2024"]["NO"] > r["ore_shares_2024"]["ZA"], "Norway is no longer ahead of South Africa in 2024 Eurostat ore imports"),
        (all(row["layer2"]["share_mass"] < row["layer1"]["share"] for row in tl["rows"] if row["layer1"]["country"] == "China"),
         "China's share of EU imports is no longer below its world share at every stage"),
        (tl["links_china_supply"] - tl["rows"][2]["layer3"]["china_supply"] == 1, "the links naming China are no longer all but one for pigment"),
        ({g["origin"] for g in r["grew"] if g["change_t"] > 15000} == {"GB", "MX", "SA"},
         "Mexico, Saudi Arabia and the United Kingdom are no longer the origins that grew by more than 15,000 t"),
        (abs(r["scrreen_oxides"]["import_reliance"] - r["scrreen_oxides"]["published_reliance"]) < 0.02,
         "SCRREEN's oxide-stage rule no longer reproduces its 18% import reliance to within two points"),
        (r["apparent"][YM]["t_low"] < r["apparent"][YM]["t"] < r["apparent"][YM]["t_high"] <= ad["consumption_t"][-1] * 1.05,
         "the TiO2-basis apparent consumption range is no longer ordered or no longer near the Commission's figure"),
        (min(r["ore"]["uv"][x["origin"]] for x in r["ore"]["rows"]) == r["ore"]["uv"]["NO"],
         "Norway is no longer the lowest value per kilogram of the eight largest ore origins"),
        (r["lines"]["26140000"]["uv_2025"] == min(x["uv_2025"] for x in r["lines"].values())
         and r["lines"]["81089090"]["uv_2025"] == max(x["uv_2025"] for x in r["lines"].values()),
         "ores and other articles are no longer the cheapest and dearest lines per kilogram"),
        (abs(r["apparent"][YM]["t"] / ad["consumption_t"][-1] - 1) < 0.05, "apparent consumption 2023 no longer agrees with the Commission's to within 5%"),
        (r["ores_prodcom"][2021] == r["ores_prodcom"][2022] == r["ores_prodcom"][2023] == 12000.0, "the PRODCOM ore figure is no longer 12,000 t in 2021-2023"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("titanium page text no longer matches the European data: " + message)


# ----------------------------------------------------------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------------------------------------------------------

def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages):
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for st in stages:
        colour = AMBER if st["source"] == "JRC" else TEAL
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(st["stage"])} ({escape(st["source"])})</text>')
        y += 16
        w = st["share"] * plot
        body.append(bar(left, y, w, h, colour, f'China, {st["stage"].lower()}: {st["share"]:.0%} ({st["source"]})'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{st["share"]:.0%}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China\'s share at each stage of the titanium chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_markets(trade):
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key in PRODUCTS:
        tr = trade[key]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(tr["label"])}: share bought from {escape(tr["leader"])}</text>')
        y += head
        for market in MARKETS:
            v = tr["markets"][market]["from_world_leader"]
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if v is None:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, TEAL, f'{market}: {v:.0%} of imports of {tr["label"].lower()} from {tr["leader"]}'))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports from the leading world exporter, by market, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_episode(monthly):
    """Monthly EU imports of titanium dioxide (3206 11 00 + 2823 00 00): China and other origins outside the EU, stacked."""
    left, top, height, width = 44, 14, 190, 600
    n = len(monthly)
    step = width / n
    peak = max(r["all_t"] for r in monthly)
    ymax = 10000 * (int(peak / 10000) + 1)
    sc = height / ymax
    body = []
    for k in range(0, ymax + 1, 10000):
        yy = top + height - k * sc
        body.append(f'<line x1="{left}" x2="{left + width}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{RULE}"/>')
        body.append(f'<text x="{left - 6}" y="{yy + 4:.1f}" fill="{INK}" text-anchor="end">{k // 1000}</text>')
    for i, r in enumerate(monthly):
        x = left + i * step
        hc, ho = r["china_t"] * sc, (r["all_t"] - r["china_t"]) * sc
        y_c = top + height - hc
        body.append(f'<rect x="{x + 0.6:.1f}" y="{y_c:.1f}" width="{step - 1.2:.1f}" height="{hc:.1f}" fill="{TEAL}">'
                    f'<title>{r["month"]}: China {r["china_t"]:,.0f} t of {r["all_t"]:,.0f} t ({r["china_t"] / r["all_t"]:.0%})</title></rect>')
        body.append(f'<rect x="{x + 0.6:.1f}" y="{y_c - ho:.1f}" width="{step - 1.2:.1f}" height="{ho:.1f}" fill="{GREY}">'
                    f'<title>{r["month"]}: other origins {r["all_t"] - r["china_t"]:,.0f} t</title></rect>')
        if r["month"].endswith("-01"):
            body.append(f'<text x="{x:.1f}" y="{top + height + 14}" fill="{INK}">{r["month"][:4]}</text>')
    marks = [("2023-11", "initiation"), ("2024-07", "provisional duty"), ("2025-01", "definitive duty")]
    idx = {r["month"]: i for i, r in enumerate(monthly)}
    for mth, label in marks:
        if mth in idx:
            x = left + idx[mth] * step + step / 2
            body.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{top + height}" stroke="{NAVY}" stroke-dasharray="3 3"/>')
            body.append(f'<text x="{x + 3:.1f}" y="{top + 9}" fill="{NAVY}" font-size="11">{label}</text>')
    body.append(f'<text x="{left - 40}" y="{top - 4}" fill="{INK}" font-size="11">thousand t</text>')
    return (f'<svg viewBox="0 0 {left + width + 10} {top + height + 22}" role="img" aria-label="Monthly EU imports of titanium dioxide from China and from other origins, January 2022 to the latest month" '
            f'style="{FONT};font-size:12px">' + "".join(body) + "</svg>")


def chart_layers(rows):
    """China's share at three layers for each stage: world production, EU imports (mass)."""
    left, plot, h, y = 6, 360, 12, 6
    body = []
    for r in rows:
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}" font-weight="600">{escape(r["stage"])}</text>')
        y += 16
        pairs = []
        if r["layer1"]["country"] == "China":
            pairs.append((f'world {"capacity" if "capacity" in r["layer1"]["basis"] else "output"}, {r["layer1"]["year"]}', r["layer1"]["share"], NAVY))
        pairs.append((f'EU imports, {r["layer2"]["year"]}', r["layer2"]["share_mass"], TEAL))
        for label, v, colour in pairs:
            w = v * plot
            body.append(f'<text x="{left}" y="{y + 10}" fill="{INK}" font-size="11">{escape(label)}</text>')
            body.append(bar(left + 150, y, w, h, colour, f'{r["stage"]}: China {v:.0%} of {label}'))
            body.append(f'<text x="{left + 150 + max(w, 1) + 6:.1f}" y="{y + 10}" fill="{INK}">{v:.0%}</text>')
            y += h + 6
        y += 8
    return (f'<svg viewBox="0 0 560 {y}" role="img" aria-label="China\'s share of world production and of EU imports at each stage" style="{FONT};font-size:12px">'
            + "".join(body) + "</svg>")


# ----------------------------------------------------------------------------------------------------------------------
# Rendering
# ----------------------------------------------------------------------------------------------------------------------

def link(sources, key, label=None):
    src = sources[key]
    return f'<a href="{escape(src["url"], quote=True)}">{escape(label or src["title"])}</a>.'


def world_values(inputs, r):
    src = inputs["sources"]
    co, so, cap = inputs["concentrates_output"], inputs["sponge_output"], inputs["capacity"]
    conc, sp, trade, der, mod = r["concentrates"], r["sponge_share"], r["trade_by_weight"], r["derived"], r["modelled_metal_share"]
    use, met, us, pg, g = inputs["use_split"], inputs["metal"], inputs["united_states"], inputs["pigment"], inputs["gross_2022"]

    def q(text):
        return escape(text, quote=False)

    c24, c25 = conc["2024"], conc["2025e"]
    order = c24["ranked"] + ["Other countries"]
    conc_rows = [row(c, [f'{c24["rows"][c]:,}', f'{c25["rows"].get(c, 0):,}', pct(c24["share"][c])]) for c in order]
    conc_rows.append(row("World (rounded)", [f'{co["2024"]["world"]:,}', f'{co["2025e"]["world"]:,}', "100%"]))
    s24, s25 = so["2024"]["rows"], so["2025e"]["rows"]
    sorder = sorted(s24, key=s24.get, reverse=True)
    sponge_rows = [row(c, [f'{s24[c]:,}', f'{s25[c]:,}', pct(sp["2024"][c]), f'{cap["2025e"]["sponge"][c]:,}']) for c in sorder]
    sponge_rows.insert(0, row("United States", ["withheld", "0", "not in total", "0"]))
    sponge_rows.append(row("World (rounded, excluding the United States)",
                           [f'{so["2024"]["world"]:,}', f'{so["2025e"]["world"]:,}', "100%", f'{cap["2025e"]["sponge_world"]:,}']))

    def cell(tr, market):
        mm = tr["markets"][market]
        text = "own exporter" if mm["from_world_leader"] is None else pct(mm["from_world_leader"])
        if mm["largest_supplier"] != tr["leader"]:
            text += f' ({mm["largest_supplier"]} {pct(mm["largest_supplier_share"])})'
        return text

    exposure_rows = [row(trade[k]["label"], [f'{trade[k]["world_tonnes"] / 1000:,.0f}', f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [cell(trade[k], mk) for mk in MARKETS]) for k in PRODUCTS]
    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(x)}</td>" for x in cells) + "</tr>")
    ct, pt, ut, wt = (trade[k] for k in PRODUCTS)

    def mk(tr_, market, country):
        return pct(tr_["markets"][market]["named"][country])

    mill = met["jrc_mill_2021"]
    values = {
        "chart_stages": chart_stages(r["china_by_stage"]), "chart_markets": chart_markets(trade), "trade_year": r["trade_year"], "base_year": r["base_year"],
        "conc_rows": "\n".join(conc_rows), "sponge_rows": "\n".join(sponge_rows), "exposure_rows": "\n".join(exposure_rows),
        "u_pp_pig": q(use["pp1802t_pigment"]), "u_pp_met": q(use["pp1802t_metal"]), "u_jrc": q(use["jrc_split"]), "u_mcs24": q(use["mcs2024_us"]),
        "u_mcs26": q(use["mcs2026_us"]), "u_mcs20": q(use["mcs2020_us"]), "u_ilm": q(use["mcs_ilmenite"]), "u_tied": q(use["mcs_tied"]),
        "mod_factor": f'{mod["factor"]:.3f}', "mod_24_sp": kt(mod["2024"]["sponge_t"]), "mod_24_tio2": kt(mod["2024"]["sponge_as_tio2_t"]),
        "mod_24_min": f'{mod["2024"]["minerals_tio2_t"] / 1e6:.2f}', "mod_24": pct(mod["2024"]["share"], 1), "mod_25": pct(mod["2025"]["share"], 1),
        "mod_19": pct(mod["2019"]["share"], 1), "mod_19_sp": kt(mod["2019"]["sponge_t"]),
        "c_cn": pct(c24["share"]["China"]), "c_mz": pct(c24["share"]["Mozambique"]), "c_za": pct(c24["share"]["South Africa"]),
        "c_au": pct(c24["share"]["Australia"]), "c_top3": pct(conc["top_three_2024"]), "c_cn_ilm": pct(c24["china_ilmenite_share"]),
        "c_world": f'{co["2024"]["world"] / 1000:.2f}', "c_world25": f'{co["2025e"]["world"] / 1000:.2f}', "c_cn25": pct(c25["share"]["China"]),
        "c_au25": pct(c25["share"]["Australia"]), "c_ilm_third": q(inputs["china_mcs_text"]["ilmenite_third"]),
        "c_first_cn": f'{co["2024_first_estimate"]["ilmenite"]["China"]:,}', "c_now_cn": f'{co["2024"]["ilmenite"]["China"]:,}',
        "c_first_world": f'{co["2024_first_estimate"]["world"]:,}', "c_first_share": pct(conc["first_estimate_2024"]["share"]["China"]),
        "c_22_gross": pct(conc["china_2022_gross_ilmenite"]), "c_22_content": pct(conc["china_2022_content_ilmenite"]),
        "c_22_ilm_gross": f'{g["ilmenite_world"] / 1e6:.1f}', "c_19": pct(conc["china_2019"]),
        "slag_ca": f'{g["slag"]["Canada"] / 1e6:.1f}', "slag_za": f'{g["slag"]["South Africa"] / 1e6:.1f}', "slag_world": f'{g["slag_world"] / 1e6:.1f}',
        "slag_nq": q(g["slag_not_quantified"]), "slag_code": q(g["south_africa_slag_code"]),
        "ct_world": f'{ct["world_tonnes"] / 1e6:.1f}', "ct_mz": pct(ct["leader_share"]), "ct_za": pct(ct["named"]["South Africa"]),
        "ct_au": pct(ct["named"]["Australia"]), "ct_no": pct(ct["named"]["Norway"]), "ct_cn_imp": pct(ct["china_import_share"]),
        "ct_cn_imp_base": pct(ct["china_import_share_base_year"]), "ct_cn_mz": mk(ct, "China", "Mozambique"),
        "ct_us_mg": mk(ct, "United States", "Madagascar"), "ct_eu_za": mk(ct, "European Union", "South Africa"), "ct_jp_ca": mk(ct, "Japan", "Canada"),
        "ct_kr_no": mk(ct, "South Korea", "Norway"), "ct_in_mz": mk(ct, "India", "Mozambique"), "ct_cn_x": pct(ct["china_export_share"], 1),
        "cn_imp_2025": q(inputs["china_mcs_text"]["imports_2025"]),
        "pg_cap_cn": pct(r["capacity"]["pigment_china_2025"]), "pg_cap_cn19": pct(r["capacity"]["pigment_china_2019"]),
        "pg_cap_cn_t": f'{cap["2025e"]["pigment"]["China"] / 1e6:.1f}', "pg_cap_world": f'{cap["2025e"]["pigment_world"] / 1e6:.1f}',
        "pg_cap_us": f'{cap["2025e"]["pigment"]["United States"] / 1e6:.2f}',
        "pt_cn": pct(pt["leader_share"]), "pt_cn_base": pct(pt["base_year_named"]["China"]), "pt_world": f'{pt["world_tonnes"] / 1e6:.1f}',
        "pt_us": pct(pt["named"]["United States"]), "pt_de": pct(pt["named"]["Germany"]), "pt_cn_imp": pct(pt["china_import_share"]),
        "pt_kr": mk(pt, "South Korea", "China"), "pt_in": mk(pt, "India", "China"), "pt_eu": mk(pt, "European Union", "China"),
        "pt_jp": mk(pt, "Japan", "China"), "pt_us_ca": mk(pt, "United States", "Canada"), "pt_us_cn": mk(pt, "United States", "China"),
        "pt_eu_base": pct(pt["markets"]["European Union"]["base_year_named"]["China"]),
        "pg_smm": q(pg["myb2022_china_output"]), "pg_smm_x": q(pg["myb2022_china_exports"]), "pg_ratio": pct(der["china_pigment_exports_over_output_2022"]),
        "pg_sub": q(pg["mcs_substitutes"]),
        "sp_cn": pct(sp["2024"]["China"]), "sp_cn25": pct(sp["2025e"]["China"]), "sp_jp": pct(sp["2024"]["Japan"]), "sp_ru": pct(sp["2024"]["Russia"]),
        "sp_kz": pct(sp["2024"]["Kazakhstan"]), "sp_sa": pct(sp["2024"]["Saudi Arabia"]), "sp_world": kt(so["2024"]["world"]),
        "sp_world25": kt(so["2025e"]["world"]), "sp_first_cn": kt(so["2024_first_estimate"]["rows"]["China"]),
        "sp_first_world": kt(so["2024_first_estimate"]["world"]), "sp_first_share": pct(sp["2024_first_estimate"]["China"]),
        "sp_now_cn": kt(so["2024"]["rows"]["China"]),
        "sp_rev_pct": pct(so["2024"]["rows"]["China"] / so["2024_first_estimate"]["rows"]["China"] - 1), "sp_rev": q(so["revision_quote"]), "sp_18": pct(sp["2018"]["China"]),
        "sp_19": pct(sp["2019e"]["China"]), "sp_jrc": q(so["jrc_china_share"]), "sp_quality": q(so["jrc_quality"]),
        "sp_cap_cn": pct(r["capacity"]["sponge_china_2025"]), "sp_util": pct(r["capacity"]["sponge_utilisation_2025"]),
        "kroll": q(met["myb2022_kroll"]), "energy": q(met["jrc_energy"]), "jrc_eu": q(met["jrc_eu"]), "ingot_q": q(met["myb2022_ingot"]),
        "ut_world": kt(ut["world_tonnes"]), "ut_jp": pct(ut["leader_share"]), "ut_kz": pct(ut["named"]["Kazakhstan"]), "ut_sa": pct(ut["named"]["Saudi Arabia"]),
        "ut_three": pct(der["unwrought_japan_kazakhstan_saudi"]), "ut_cn": pct(ut["china_export_share"]), "ut_us": pct(ut["named"]["United States"]),
        "ut_ru": pct(ut["named"]["Russia"]), "ut_ru_base": pct(ut["base_year_named"]["Russia"]), "ut_kz_base": pct(ut["base_year_named"]["Kazakhstan"]),
        "ut_cn_t": f'{ut["china_exports_t"]:,}', "ut_cn_ratio": pct(der["china_unwrought_exports_over_sponge_output"], 1),
        "ut_us_jp": mk(ut, "United States", "Japan"), "ut_us_sa": mk(ut, "United States", "Saudi Arabia"), "ut_eu_kz": mk(ut, "European Union", "Kazakhstan"),
        "ut_eu_jp": mk(ut, "European Union", "Japan"), "ut_eu_ru": mk(ut, "European Union", "Russia"),
        "ut_eu_ru_base": pct(ut["markets"]["European Union"]["base_year_named"]["Russia"]),
        "ut_jp_sa": mk(ut, "Japan", "Saudi Arabia"), "ut_jp_t": f'{ut["markets"]["Japan"]["tonnes"]:,}', "ut_kr_kz": mk(ut, "South Korea", "Kazakhstan"),
        "ut_in_nl": mk(ut, "India", "Netherlands"), "ut_us_imp": pct(dict(ut["top_importers"])["United States"]),
        "saudi": q(met["myb2022_saudi"]), "us_ingot": q(us["ingot_capacity_2022"]),
        "wt_world": kt(wt["world_tonnes"]), "wt_cn": pct(wt["leader_share"]), "wt_us": pct(wt["named"]["United States"]), "wt_ru": pct(wt["named"]["Russia"]),
        "wt_eu_ru": mk(wt, "European Union", "Russia"), "wt_eu_us": mk(wt, "European Union", "United States"), "wt_eu_cn": mk(wt, "European Union", "China"),
        "wt_eu_ru_19": pct(der["eu_wrought_russia"]["2019"]), "wt_eu_ru_23": pct(der["eu_wrought_russia"]["2023"]),
        "wt_us_ru": mk(wt, "United States", "Russia"), "wt_us_cn": mk(wt, "United States", "China"), "wt_in_cn": mk(wt, "India", "China"),
        "wt_kr_cn": mk(wt, "South Korea", "China"), "wt_jp_us": mk(wt, "Japan", "United States"), "wt_cn_ru": mk(wt, "China", "Russia"),
        "wt_nowt": pct(wt["flows_without_weight"]), "ut_nowt": pct(ut["flows_without_weight"]),
        "mill_cn": f'{mill["China"]}%', "mill_us": f'{mill["United States"]}%', "mill_ru": f'{mill["Russia"]}%', "mill_jp": f'{mill["Japan"]}%',
        "mill_eu": f'{mill["EU"]}%', "aero_sup": q(met["jrc_aero_suppliers"]), "vsmpo_jrc": q(met["jrc_vsmpo"]), "vsmpo_myb": q(met["myb2022_vsmpo"]),
        "aero_use": q(met["myb2022_aero"]), "ti_sub": q(met["mcs_substitutes"]),
        "us_nosp": q(us["no_sponge"]), "us_use": q(us["metal_use"]), "us_sp": q(us["sponge_sources_2021_24"]), "us_sp25": q(us["sponge_2025"]),
        "us_sp_t": f'{us["sponge_imports_2025_t"]:,}', "us_pig": q(us["pigment_net_exporter"]), "us_conc": q(us["concentrate_sources_2021_24"]),
        "us_wr22": q(us["wrought_2022"]), "us_sp22": q(us["sponge_2022"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "hs_2614": q(inputs["hs"]["261400"]), "hs_8108": q(inputs["hs"]["810820"]), "ut_cn_imp_t": f'{ut["markets"]["China"]["tonnes"]:,}',
    }
    labels = {"mcs2026_min": "USGS, titanium mineral concentrates, 2026 edition", "mcs2026_ti": "USGS, titanium and titanium dioxide, 2026 edition",
              "mcs2025_min": "USGS, titanium mineral concentrates, 2025 edition", "mcs2025_ti": "USGS, titanium and titanium dioxide, 2025 edition",
              "mcs2024_min": "USGS, titanium mineral concentrates, 2024 edition", "mcs2024_ti": "USGS, titanium and titanium dioxide, 2024 edition",
              "mcs2020_min": "USGS, titanium mineral concentrates, 2020 edition", "mcs2020_ti": "USGS, titanium and titanium dioxide, 2020 edition",
              "myb2022": "USGS Minerals Yearbook 2022, titanium", "pp1802t": "USGS Professional Paper 1802-T",
              "jrc": "European Commission JRC, Titanium metal in the EU (2025)", "ciaaw": "IUPAC atomic weights",
              "wco_ch26": "WCO, HS 2022, Chapter 26", "wco_ch28": "WCO, HS 2022, Chapter 28", "wco_ch32": "WCO, HS 2022, Chapter 32",
              "wco_ch81": "WCO, HS 2022, Chapter 81", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return values


def europe_values(inputs, w, e):
    E = load(EUROPE)
    L = load(LINKS)
    codes = load(CODES)
    src = E["sources"]
    ad = E["ad_case"]
    lines, ore, pig, ep, m, ins, tl = e["lines"], e["ore"], e["pigment"], e["episode"], e["metal"], e["inside"], e["three_layers"]
    v = {}

    def q(key):
        return escape(ad["quotes"][key]["quote"], quote=False)

    # trade table
    rows = []
    for code, cn, label, holds in LINES:
        x = lines[code]
        rows.append(raw_row(f"CN {cn}", [escape(label), escape(holds), f'{x["imports_t"][Y0]:,.0f}', f'{x["imports_t"][YM]:,.0f}',
                                          f'{x["imports_t"][YL]:,.0f}', f'{x["exports_t"].get(YL, 0):,.0f}', f'{x["uv_2025"]:.2f}',
                                          f'{escape(nm(x["top_origin"]))} {p1(x["top_share"])}', p1(x["china_share"])]))
    v["eu_trade_table"] = table(
        "EU-27 trade in titanium by customs line",
        "<strong>Official statistic.</strong> Question: how much of each titanium form crossed the EU border from outside, from where, and at what value per kilogram? "
        "EU-27 imports from and exports to countries outside the EU, tonnes of product (the mass of the customs line, not of titanium or TiO2), "
        "value per kilogram of imports in 2025, the largest origin by mass in 2025 and China's share of 2025 import mass. "
        "Eurostat Comext DS-045409: ores, slag, pigment and ferro-titanium from the update of 16 December 2026; the six metal lines as in the aerospace study (update of 13 November 2026).",
        ["CN line", "Label", "What the line holds", f"Imports {Y0}", f"Imports {YM}", f"Imports {YL}", f"Exports {YL}", "EUR/kg", f"Largest origin {YL}", f"China {YL}"],
        rows, numeric_from=3)

    # ores
    ore_rows = []
    dpo = e["deposits"]["by_origin"]
    shown_tio2 = 0.0
    for rr in ore["rows"]:
        g = dpo[rr["origin"]]["central"] / dpo[rr["origin"]]["t"]
        shown_tio2 += rr["t"] * g
        ore_rows.append(row(nm(rr["origin"]), [f'{rr["t_2019"]:,.0f}', f'{rr["t"]:,.0f}', p1(rr["share"]), f'{rr["uv"]:.2f}',
                                               pct(g), f'{rr["t"] * g:,.0f}']))
    shown = sum(rr["t"] for rr in ore["rows"])
    dp_ore = e["deposits"]["lines"]["26140000"]["tio2_t"]["central"]
    ore_rows.append(row("Other origins", ["", f'{ore["total_t"] - shown:,.0f}', p1(1 - shown / ore["total_t"]), "", "", f'{dp_ore - shown_tio2:,.0f}']))
    ore_rows.append(row("All origins outside the EU", [f'{lines["26140000"]["imports_t"][Y0]:,.0f}', f'{ore["total_t"]:,.0f}', "100%",
                                                       f'{lines["26140000"]["uv_2025"]:.2f}', pct(dp_ore / ore["total_t"]), f'{dp_ore:,.0f}']))
    v["ore_table"] = table(
        "EU imports of titanium ores and concentrates by origin",
        "Question: where do the ores that feed Europe's pigment plants come from, and what does their price say about their grade? "
        f"EU-27 imports of CN 2614 00 00 by declared origin, tonnes of concentrate (customs mass, not TiO2 content) in {Y0} and {YL}, share of {YL} mass, "
        f"{YL} value per kilogram (a grade signal: rutile is dearer than ilmenite), and the central TiO2 grade and TiO2 of the flow-by-flow reading (deposits section). "
        "Official statistic (Eurostat), except the last two columns, which are Modelled (see the conversion table).",
        ["Origin", f"{Y0}, t", f"{YL}, t", f"Share {YL}", "EUR/kg", "TiO2 grade, central", "TiO2, t, central"], ore_rows)

    # conversion steps
    c = E["content"]
    conv = [
        raw_row("Ores, Norway", ["44% to 45% TiO2", "NGU Focus 3 (2022): Tellnes ilmenite concentrate", "official statement",
                                f'USGS figures for Norway give {pct(ore["norway_usgs_ratio"])}: not used, as a ratio of two USGS estimates from different publications, against the published grade of the one mine']),
        raw_row("Ores, by deposit and product", ["44% to 96% TiO2, by product class", "Operators, geological surveys and USGS (deposit table)", "company statement; official statement",
                                                "Each 2025 flow above 1,000 t carries the grade of its class; central values are stated in the flow table"]),
        raw_row("Ores, product not identified", ["ilmenite and rutile mixed in the proportion that gives the flow's unit value: central 55% and 95%, low 44% and 92%; high 95% for the whole flow",
                                                 "Eurostat unit values of 2025 flows of sand ilmenite and of Sierra Leone's rutile", "Modelled", "Mostly South African ore"]),
        raw_row("Ores, flows under 1,000 t", [f'{pct(ore["scrreen_factor_tio2"], 1)} TiO2 (32% titanium)', "SCRREEN2 factsheet (2024)", "reference factor", "Under 1% of the mass"]),
        raw_row("Slag", ["Canada 75% to 95% TiO2, central 80%; Norway 75% to 80%",
                         "Rio Tinto: SORELSLAG about 80%, UGS about 95%; the BREF's range for sulphate slag", "company statement; official reference document", "The EU line has no grade floor"]),
        raw_row("Titanium oxides (2823)", ["about 100% TiO2", "legal text of the line; SCRREEN 60% titanium", "definition", ""]),
        raw_row("Pigment (3206 11)", ["80% to 100% TiO2, central 90%", "legal text: 80% or more on the dry matter; central is an assumption", "legal text; assumption", "Coatings and moisture make the rest"]),
        raw_row("Ferro-titanium (7202 91)", ["65% titanium", "SCRREEN2", "reference factor", "Grades are not split in the CN"]),
        raw_row("Unwrought titanium, scrap", ["100% and 75% titanium", "SCRREEN2", "reference factor", "Alloying elements make the difference"]),
        raw_row("TiO2 to titanium", [f'{e["ti_per_tio2"]:.4f}', "IUPAC atomic weights: 47.867 and 15.999", "measurement (constant)", ""]),
    ]
    v["conversion_table"] = table(
        "Conversion steps from customs mass to TiO2 and titanium",
        "Question: how much TiO2 or titanium is inside a tonne of each customs line? One row per conversion step, with its source and class.",
        ["Step", "Factor", "Source", "Class", "Note"], conv, numeric_from=9)
    sc = ore["scenarios_tio2_t"]
    sti = ore["scenarios_ti_t"]
    v["scenario_rows"] = table(
        "Grade-mix scenarios for EU ore imports, 2025",
        f"<strong>Modelled.</strong> Question: how much TiO2 and titanium did the {ore['total_t']:,.0f} t of ores imported in {YL} contain? Three stated grade-mix scenarios by origin, and SCRREEN's single factor for comparison. Thousand tonnes.",
        ["Scenario", "Rule", "TiO2, kt", "Titanium, kt", "Share of gross weight"],
        [raw_row("Low", [escape(c["scenarios"]["low"]), f'{sc["low"] / 1000:,.0f}', f'{sti["low"] / 1000:,.0f}', pct(sc["low"] / ore["total_t"])]),
         raw_row("Central", [escape(c["scenarios"]["central"]), f'{sc["central"] / 1000:,.0f}', f'{sti["central"] / 1000:,.0f}', pct(sc["central"] / ore["total_t"])]),
         raw_row("High", [escape(c["scenarios"]["high"]), f'{sc["high"] / 1000:,.0f}', f'{sti["high"] / 1000:,.0f}', pct(sc["high"] / ore["total_t"])]),
         raw_row("SCRREEN factor", ["every tonne at 32% titanium", f'{ore["scrreen_tio2_t"] / 1000:,.0f}', f'{ore["scrreen_tio2_t"] * e["ti_per_tio2"] / 1000:,.0f}', pct(ore["scrreen_factor_tio2"])])],
        numeric_from=2)

    # member states
    ms_rows = [row(nm(r_["importer"]), [f'{r_["ores_t"]:,.0f}', f'{r_["slag_t"]:,.0f}', p1((r_["ores_t"] + r_["slag_t"]) / e["member_states_total_t"]),
                                        f'{nm(r_["top_origin"])} {pct(r_["top_share"])}' if r_["top_origin"] else ""]) for r_ in e["member_states"][:9]]
    v["ms_table"] = table(
        "EU member states importing titanium ores and slag, 2025",
        f"<strong>Official statistic.</strong> Question: which member states import the feedstock, and from where? Imports from outside the EU in {YL}, tonnes of product, "
        "the member state's share of the EU's ore and slag tonnage together, and its largest named origin of ores. A member state's imports are the goods cleared there, which is not always where they are used.",
        ["Member state", "Ores, t", "Slag, t", "Share of EU ores and slag", "Largest origin of ores"], ms_rows)

    # pigment origins
    prow = []
    for k in e["pigment_rank"][:8]:
        prow.append(row(nm(k), [f'{pig[str(Y0)]["kg"].get(k, 0) / 1000:,.0f}', f'{pig[str(YM)]["kg"].get(k, 0) / 1000:,.0f}', f'{pig[str(YL)]["kg"].get(k, 0) / 1000:,.0f}',
                                p1(pig[str(YM)]["shares"].get(k, 0)), p1(pig[str(YL)]["shares"].get(k, 0)), f'{pig[str(YL)]["uv"].get(k, 0):.2f}']))
    prow.append(row("All origins outside the EU", [f'{pig[str(Y0)]["t"]:,.0f}', f'{pig[str(YM)]["t"]:,.0f}', f'{pig[str(YL)]["t"]:,.0f}', "100%", "100%", ""]))
    v["pig_table"] = table(
        "EU imports of titanium dioxide by origin",
        "<strong>Official statistic.</strong> Question: from where does the EU import titanium dioxide, and how did the origins change? "
        f"EU-27 imports of CN 3206 11 00 and 2823 00 00 together (the product of the anti-dumping case) by declared origin, tonnes of product, shares of mass, and {YL} value per kilogram.",
        ["Origin", f"{Y0}, t", f"{YM}, t", f"{YL}, t", f"Share {YM}", f"Share {YL}", f"EUR/kg {YL}"], prow)

    # AD tables and PRODCOM
    ad_rows = [row(lab, [f'{x:,}' if isinstance(x, int) else x for x in vals]) for lab, vals in (
        ("Union consumption, t", ad["consumption_t"]),
        ("Imports from China, t", ad["china_imports_t"]),
        ("China's share of consumption", [pct(x) for x in ad["china_share"]]),
        ("Union production, t", ad["union_production_t"]),
        ("Union capacity, t", ad["union_capacity_t"]),
        ("Capacity utilisation", [pct(x) for x in ad["union_utilisation"]]),
        ("Union producers' sales in the Union, t", ad["union_sales_t"]),
        ("Union producers' share of consumption", [pct(x) for x in ad["union_share"]]),
        ("Employees", ad["union_employees"]),
        ("Chinese import price, EUR/t", ad["china_price_eur_t"]),
        ("Union sales price, EUR/t", ad["union_price_eur_t"]),
        ("Union unit cost, EUR/t", ad["union_cost_eur_t"]))]
    v["ad_table"] = table(
        "The Commission's findings on the Union titanium dioxide industry",
        "<strong>Regulator's finding.</strong> Question: how much titanium dioxide did the Union make, use and import from China before the duties? "
        "Tables 2 to 8 of Regulation (EU) 2024/1923; the investigation period (IP) ran from 1 October 2022 to 30 September 2023. Production and capacity come from the complainant's macro questionnaire as verified by the Commission; prices and costs from the three sampled producers. Tonnes of product.",
        ["Indicator", "2020", "2021", "2022", "IP"], ad_rows)
    pc = e["prodcom"]

    def fl(flag):
        return {":E": " (estimate)", ":R": " (rounded)"}.get(flag, "")
    pc_rows = [row(str(y), [f'{pc[y]["oxides_t"]:,.0f}{fl(pc[y]["oxides_flag"])}', f'{pc[y]["pigments_t"]:,.0f}{fl(pc[y]["pigments_flag"])}',
                            f'{pc[y]["sum_t"]:,.0f}']) for y in range(2019, 2026)]
    v["prodcom_table"] = table(
        "EU-27 sold production of titanium oxides and pigments, PRODCOM",
        "<strong>Official statistic.</strong> Question: how much titanium dioxide did EU plants sell? Eurostat PRODCOM, EU-27 sold production, tonnes: "
        "20121150 titanium oxides and 20122415 pigments and preparations with 80% or more TiO2, both in kilograms of TiO2. Eurostat's flags as printed: many member-state cells are confidential, so the EU totals are Eurostat estimates or rounded figures.",
        ["Year", "Titanium oxides, t TiO2", "Pigments 80% or more, t TiO2", "Sum, t TiO2"], pc_rows)
    ap = e["apparent"]
    v.update({
        "pc_2019": f'{pc[2019]["sum_t"]:,.0f}', "pc_2025": f'{pc[2025]["sum_t"]:,.0f}', "pc_ox_19": f'{pc[2019]["oxides_t"]:,.0f}', "pc_ox_25": f'{pc[2025]["oxides_t"]:,.0f}',
        "ap_23": f'{ap[YM]["t"]:,.0f}', "ap_25": f'{ap[YL]["t"]:,.0f}', "ap_23_lo": f'{ap[YM]["t_low"]:,.0f}', "ap_23_hi": f'{ap[YM]["t_high"]:,.0f}',
        "scr_ox_nir": pct(e["scrreen_oxides"]["import_reliance"]), "scr_ox_nir25": pct(e["scrreen_oxides"]["import_reliance_latest"]),
        "uv_ores": f'{lines["26140000"]["uv_2025"]:.2f}', "uv_art": f'{lines["81089090"]["uv_2025"]:.2f}',
        "uv_ratio": f'{lines["81089090"]["uv_2025"] / lines["26140000"]["uv_2025"]:.0f}',
        "no_usgs_pct": pct(ore["norway_usgs_ratio"]), "sc_cen_no_usgs": f'{ore["central_tio2_t_norway_at_usgs"] / 1000:,.0f}', "ap_cn_23": pct(ap[YM]["china_share"]), "ap_cn_25": pct(ap[YL]["china_share"]),
        "ap_nir_25": pct(ap[YL]["net_import_reliance"]), "ad_cons_ip": f'{ad["consumption_t"][-1]:,}', "ad_cn_ip": pct(ad["china_share"][-1]),
        "ad_cn_20": pct(ad["china_share"][0]), "ad_prod_ip": f'{ad["union_production_t"][-1]:,}', "ad_prod_20": f'{ad["union_production_t"][0]:,}',
        "ad_cap_ip": f'{ad["union_capacity_t"][-1]:,}', "ad_util_ip": pct(ad["union_utilisation"][-1]), "ad_share_ip": pct(ad["union_share"][-1]),
        "ad_cost_ip": f'{ad["union_cost_eur_t"][-1]:,}', "ad_price_ip": f'{ad["union_price_eur_t"][-1]:,}', "ad_cn_price_ip": f'{ad["china_price_eur_t"][-1]:,}',
        "ad_producers": ad["producers"], "q_producers": q("producers"), "q_captive": q("captive"), "q_closures": q("venator_closures"),
        "q_small": q("small_producers"), "q_leverkusen": q("leverkusen"), "q_inks": q("inks"), "q_registration": q("registration"),
        "q_noretro": q("no_retroactive"), "q_feti": escape(E["feti_sanctions"]["quote"], quote=False), "q_mexico": q("mexico_spare"), "q_cinkarna": q("cinkarna_2025"), "q_tronox": q("tronox_reason"),
    })

    # plant register
    prow = []
    for p in E["plants"]:
        prow.append(raw_row(escape(p["country"]), [escape(p["operator"]), escape(p["place"]), escape(p["process"]), escape(p["status"]),
                                                   escape(p["capacity"]), escape(p["inputs"]),
                                                   "; ".join(f'<a href="{escape(src[k]["url"], quote=True)}">{escape(src[k]["title"])}</a>'
                                                             for k in (p["source"], p.get("source2")) if k)]))
    v["plant_table"] = table(
        "Register of titanium ore, slag and pigment plants in Europe",
        "Question: which plants in Europe make titanium feedstock or titanium dioxide, are they running, and what is published about their capacity, output and inputs? "
        f"The {E['plants_2017']['count']} pigment sites listed by the industry-commissioned RPA study in 2017 (Table 3-3), with their status as later documents record it, plus the Norwegian mine and smelter. "
        "Capacity is never output: no operator in the register publishes plant output in the documents read. Norway is in the European Economic Area; the United Kingdom is outside the EU and is shown for its plants' role in EU supply.",
        ["Country", "Operator", "Place", "Process", "Status (source date)", "Capacity", "Inputs", "Source"], prow, numeric_from=99)
    v.update({"stopped_t": f'{e["plants"]["stopped_t"]:,}', "stopped_share": pct(e["plants"]["stopped_share_of_capacity"]),
              "plants_2017": E["plants_2017"]["count"]})

    # episode
    ep_rows = [row(f'{x["label"]} ({x["when"]})', [f'{x["china_t"]:,.0f}', f'{x["other_t"]:,.0f}', f'{x["all_t"]:,.0f}',
                                                  pct(x["china_share"]), f'{x["china_uv"]:.2f}']) for x in ep]
    v["episode_table"] = table(
        "EU imports of titanium dioxide around the anti-dumping duties",
        "<strong>Official statistic.</strong> Question: what happened to EU imports of titanium dioxide from China, and from everyone else, when the duties came? "
        "Monthly averages of EU-27 imports of CN 3206 11 00 and 2823 00 00, tonnes of product; China's share of mass; value per kilogram of Chinese imports at the border (before duty). "
        "July 2024 and January 2025, the months in which a duty took effect, are left out. Eurostat Comext, monthly data to October 2026.",
        ["Period", "China, t a month", "Other origins, t a month", "All origins, t a month", "China's share", "China, EUR/kg"], ep_rows)
    v["chart_episode"] = chart_episode(e["monthly"])
    g_rows = [row(nm(g["origin"]), [f'{g["t_2023"]:,.0f}', f'{g["t_2025"]:,.0f}', f'{g["change_t"]:+,.0f}']) for g in e["grew"]]
    cn = next(g for g in [{"origin": "CN", "t_2023": pig[str(YM)]["kg"]["CN"] / 1000, "t_2025": pig[str(YL)]["kg"]["CN"] / 1000}])
    g_rows.insert(0, row("China", [f'{cn["t_2023"]:,.0f}', f'{cn["t_2025"]:,.0f}', f'{cn["t_2025"] - cn["t_2023"]:+,.0f}']))
    g_rows.append(row("All origins outside the EU", [f'{pig[str(YM)]["t"]:,.0f}', f'{pig[str(YL)]["t"]:,.0f}', f'{pig[str(YL)]["t"] - pig[str(YM)]["t"]:+,.0f}']))
    v["grew_table"] = table(
        "Which origins of titanium dioxide grew and fell, 2023 to 2025",
        f"<strong>Official statistic.</strong> Question: which suppliers took the place of Chinese titanium dioxide? EU-27 imports of CN 3206 11 00 and 2823 00 00, tonnes, {YM} and {YL}. Declared origins; the record shows quantities, not reasons.",
        ["Origin", f"{YM}, t", f"{YL}, t", "Change, t"], g_rows)
    msr = [row(nm(x["importer"]), [f'{x["cn_2023"]:,.0f}', f'{x["cn_2025"]:,.0f}', pct(x["share_2023"]), pct(x["share_2025"])]) for x in e["member_states_china"][:10]]
    v["ms_cn_table"] = table(
        "Member states' imports of Chinese titanium dioxide, 2023 and 2025",
        f"<strong>Official statistic.</strong> Question: where in the EU was Chinese titanium dioxide cleared, and how much did each member state's reliance on it change? Imports of Chinese origin, tonnes, and their share of the member state's imports from outside the EU, CN 3206 11 00 and 2823 00 00, {YM} and {YL}; the ten largest in {YM}.",
        ["Member state", f"China {YM}, t", f"China {YL}, t", f"Share {YM}", f"Share {YL}"], msr)

    # inside goods
    igr = []
    for g in ins["goods"]:
        igr.append(raw_row(escape(g["heading"]), [escape(g["label"]), f'{g["t"]:,.0f}', f'{pct(g["low"], 1)} / {pct(g["central"], 1)} / {pct(g["high"])}',
                                                  f'{g["tio2"]["low"]:,.0f}', f'{g["tio2"]["central"]:,.0f}', f'{g["tio2"]["high"]:,.0f}', escape(g["basis"])]))
    igr.append(raw_row("Total", ["", f'{sum(g["t"] for g in ins["goods"]):,.0f}', "", f'{ins["all_low"]:,.0f}', f'{ins["central"]:,.0f}', f'{ins["all_high"]:,.0f}', ""]))
    v["inside_table"] = table(
        "Titanium dioxide inside goods imported by the EU, 2025",
        f"<strong>Modelled.</strong> Question: how much titanium dioxide enters the EU inside goods, beside the {ins['direct_tio2']['central']:,.0f} t (central) that enters as titanium dioxide itself? "
        f"EU-27 imports from outside the EU in {YL}, tonnes of goods, times the TiO2 share by weight (low / central / high), giving tonnes of TiO2. "
        "Factors: typical concentrations reported by the industry-commissioned RPA study (2017); the central value inside each range is this study's assumption.",
        ["Heading", "Goods", "Imports, t", "TiO2 share", "TiO2 low, t", "TiO2 central, t", "TiO2 high, t", "Basis"], igr, numeric_from=2)
    oat_rows = [row(x["heading"], [f'{x["low"]:,.0f}', f'{x["high"]:,.0f}', f'{x["swing"]:,.0f}']) for x in ins["oat"]]
    v["oat_table"] = table(
        "One-at-a-time ranges for titanium dioxide inside goods",
        f"<strong>Modelled.</strong> Question: which factor moves the estimate most? The total of {ins['central']:,.0f} t of TiO2 when one heading's factor goes to its low or high value and the others stay central, tonnes of TiO2.",
        ["Heading moved", "Total, low", "Total, high", "Swing"], oat_rows)
    nf = [row(g["heading"], [g["label"], "not fetched" if g["t"] is None else f'{g["t"]:,.0f}',
                             "not fetched" if g["eur"] is None else f'{g["eur"] / 1e9:,.1f}', g["why"]], numeric=False) for g in ins["no_factor"]]
    v["nofactor_table"] = table(
        "Goods with titanium inside and no factor that fits the customs line",
        f"Question: what is left out of the estimate, and how large is it? EU-27 imports from outside the EU in {YL}: tonnes and billions of euros.",
        ["Heading", "Goods", "Imports, t", "Imports, EUR billion", "Why no factor"], nf, numeric_from=99)

    # three layers
    t_rows = []
    for r_ in tl["rows"]:
        l1, l2, l3 = r_["layer1"], r_["layer2"], r_["layer3"]
        if r_["stage"] == "Titanium slag":
            c1 = f'South Africa {pct(l1["share"])}, Canada {pct(l1["canada_share"])} of the quantified total ({l1["year"]}); China not quantified'
        else:
            c1 = f'{l1["country"]} {pct(l1["share"])} ({l1["year"]}; {l1["basis"]})'
        c2 = f'China {p1(l2["share_mass"])}'
        if "leading_origin" in l2:
            c2 += f'; largest {nm(l2["leading_origin"])} {p1(l2["leading_share_mass"])}'
        if "share_mass_2023" in l2:
            c2 += f' (2023: {p1(l2["share_mass_2023"])})'
        c3 = f'{l3["links"]} links, {l3["europe"]} with a buyer in Europe; {l3["china_supply"]} name a Chinese seller or origin, {l3["china_owner"]} a Chinese owner. {l3["what"]}'
        t_rows.append(raw_row(escape(r_["stage"]) + f'<br><span class="note">{escape(r_["line"])}</span>', [escape(c1), escape(c2), escape(c3)]))
    v["layers_table"] = table(
        "Three layers: world production, EU imports and documented sourcing links",
        "Question: does China's share of world production at each stage translate into Europe's dependence on China? "
        "Layer 1: China's (or the leader's) share of world production or capacity, as each source states it. Layer 2: China's share of EU-27 import mass from outside the EU in 2025, under the customs line of the stage. "
        "Layer 3: sourcing links documented in company statements, regulators' findings and official reports (data/sourcing_links.json).",
        ["Stage", "1. World production", "2. EU imports, 2025", "3. Documented links"], t_rows, numeric_from=99)
    v["chart_layers"] = chart_layers(tl["rows"])
    link_rows = []
    for x in L["links"]:
        s_ = L["sources"][x["source"]]
        link_rows.append(raw_row(escape(x["stage"]), [escape(x["buyer"]), escape(x["seller"]) + f' ({escape(x["seller_country"])})', escape(x["relation"]),
                                                      escape(x["share"]), "“" + escape(x["quote"]) + "”" if x["quote"] else "",
                                                      f'<a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a>, {escape(x["locator"])}', escape(x["class"])]))
    v["links_table"] = table(
        "Documented sourcing links in the titanium chain",
        "Question: who in Europe buys titanium feedstock, pigment and metal from whom, on the record? Each row is one statement in a document; shares are as the source states them. Rows with a buyer outside Europe are kept for contrast.",
        ["Stage", "Buyer", "Seller or origin", "Relation", "Share or volume", "Words of the source", "Source", "Class"], link_rows, numeric_from=99)
    rows_ = tl["rows"]
    v.update({
        "tl_links": tl["links"], "tl_eu": tl["links_buyers_in_europe"], "tl_cn": tl["links_china_supply"], "tl_cn_eu": tl["links_china_supply_europe"],
        "tl_cn_owner": tl["links_china_owner"], "tl_pig_cn": rows_[2]["layer3"]["china_supply"], "tl_pig": rows_[2]["layer3"]["links"],
    })

    # reference cross-check
    R = E["reference"]
    b = e["bench"]
    so = e["scrreen_oxides"]
    sup = e["suppliers_2016_2020"]
    rmis = R["rmis_dashboard"]
    rows_ref = [
        ("EU mine output of titanium ores", "SCRREEN: no primary titanium ore mining in the EU; RMIS: import reliance 100%", "No EU mine in the register; the Norwegian mine is outside the EU", "Agree"),
        ("EU consumption of ores, titanium content", f'SCRREEN: {R["scrreen_table1"]["eu_consumption_t_ti"]:,} t a year, 2016-2020 (32% titanium on net imports)',
         f'Same rule on the Comext data read here: {b["ti_t_rule"]:,.0f} t; country scenario of 16 December 2026: {b["central_ti_t"]:,.0f} t; {YL}, flow by flow: {e["deposits"]["lines"]["26140000"]["ti_t"]["central"]:,.0f} t against {e["deposits"]["scrreen_tio2_t"] * e["ti_per_tio2"]:,.0f} t on the 32% factor',
         f'The rule reproduces SCRREEN to within {pct(abs(b["rule_over_published"] - 1), 1)}. The origin-by-origin grades give {pct(abs(b["central_ti_t"] / R["scrreen_table1"]["eu_consumption_t_ti"] - 1))} {"more" if b["central_ti_t"] > R["scrreen_table1"]["eu_consumption_t_ti"] else "less"}: one factor of 32% titanium understates rutile and rich ilmenite and overstates the 44% ilmenite from Norway'),
        ("EU consumption of ores, older profile", f'RMIS profile (2017): "around 1.5Mt", called titanium content',
         f'Gross weight of ore imports: {e["gross_2015_2016_t"]:,.0f} t a year in 2015-2016, {lines["26140000"]["imports_t"][Y0]:,.0f} t in {Y0}',
         "Differ: 1.5 Mt is the size of the customs line's mass of concentrate, not of its titanium content, which SCRREEN later put at under half a million tonnes"),
        ("EU suppliers of ores", "SCRREEN 2016-2020: Norway 23%, South Africa 16%, Canada 14%; RMIS dashboard: Norway 23, South Africa 15, Canada 14",
         f'Comext 2016-2020 by mass: Norway {pct(sup.get("NO", 0))}, Canada {pct(sup.get("CA", 0))}, South Africa {pct(sup.get("ZA", 0))}; 2025: Norway {p1(ore["shares"]["NO"])}, South Africa {p1(ore["shares"]["ZA"])}, Canada {p1(ore["shares"].get("CA", 0))}',
         "Agree on 2016-2020 to within a few points; Canada has since fallen away"),
        ("EU suppliers of slag", "SCRREEN: 'almost exclusively imported from Canada (90%)'", f'Comext {YL}: Canada {p1(e["slag"]["canada"][YL])}', "Agree"),
        ("Import reliance, oxides stage", "SCRREEN: 18% (2016-2020; titanium oxides 2823 00 00 and slag 2620 99 60, output of PRODCOM 20121150, titanium content: its Figure 22)",
         f'Same scope and factors on the data read here: 2016-2020 {so["import_reliance"]:.0%}, consumption {so["consumption_t_ti"]:,.0f} t of titanium against SCRREEN\'s {so["published_t"]:,} t; {YL} {so["import_reliance_latest"]:.0%}. '
         f'Titanium dioxide and pigment of 80% or more, tonnes of TiO2: 2019 {ap[Y0]["net_import_reliance"]:.0%}; {YL} {ap[YL]["net_import_reliance"]:.0%}',
         f'The reliance agrees to within {abs(so["import_reliance"] - so["published_reliance"]) * 100:.0f} point; the consumption computed here is {abs(so["consumption_t_ti"] / so["published_t"] - 1):.0%} lower, a gap that the method described in the factsheet does not explain. The rise since 2020 follows the fall in EU output'),
        ("EU output of titanium compounds", f'SCRREEN: {R["scrreen_compounds_kt"]} kt a year, 2016-2020 (Eurostat)',
         f'PRODCOM, titanium oxides alone, 2019: {pc[2019]["oxides_t"]:,.0f} t; oxides and pigment of 80% or more: 2019 {pc[2019]["sum_t"]:,.0f} t, {YL} {pc[YL]["sum_t"]:,.0f} t',
         "SCRREEN's figure is close in size to the titanium-oxides code alone; the pigment code adds more. Output has fallen since"),
        ("EU suppliers of titanium metal", "SCRREEN 2016-2020: Kazakhstan 37%, Russia 35%, China 10%; RMIS: Kazakhstan 36, Russia 34, China 9",
         f'Comext, unwrought titanium by mass, 2016-2020: Kazakhstan {pct(e["metal_suppliers_2016_2020"].get("KZ", 0))}, Russia {pct(e["metal_suppliers_2016_2020"].get("RU", 0))}, China {pct(e["metal_suppliers_2016_2020"].get("CN", 0))}; {YL}: Kazakhstan {p1(m["unwrought_shares"]["KZ"])}, Russia {p1(m["unwrought_shares"]["RU"])}, China {p1(m["unwrought_shares"]["CN"])}',
         "SCRREEN's own text ('Kazhastan, USA, and Russia (about 20% each on the 2016-2020 period)') matches Comext; its table, on titanium content and leaving out the United States, does not. For 2025 both differ, after Russia's share fell (aerospace study)"),
        ("End-of-life recycling input rate", f'SCRREEN and the 2017 profile: 19% (UNEP method, world); RMIS: {rmis["eolrir_titanium"]}% for titanium and {rmis["metal_eolrir"]}% for titanium metal (expert judgment, CRM 2023)',
         "Not estimated here", "The reference sources differ among themselves; the 19% is a world figure on UNEP's scrap totals"),
        ("End uses", f'SCRREEN: paints {pct(R["scrreen_paints"])} of titanium; RMIS: pigments and paints {rmis["uses"]["Pigments / Paints"]}%, polymers {rmis["uses"]["Polymers (Pigments)"]}%, aerospace {rmis["uses"]["Aerospace components"]}%',
         "RPA (industry, world 2013): paint 53%, plastics 25%, paper and laminates 12%, inks 4%", "Agree in order of size"),
        ("Trade values", "RMIS: ores 373.10, slag 49.85, oxides 45.40 million euros (2025 imports)",
         f'Comext {YL}: ores {lines["26140000"]["imports_eur"][YL] / 1e6:,.2f}, slag {lines["26209960"]["imports_eur"][YL] / 1e6:,.2f}, oxides {lines["28230000"]["imports_eur"][YL] / 1e6:,.2f}',
         f'Agree: for 2023 to {YL} the two readings of the same Eurostat series differ by at most {pct(e["rmis_trade_max_diff"], 1)} (revisions between readings)'),
        ("Substitution", "SCRREEN: calcium carbonate, kaolin or talc for some pigment uses; few substitutes for the metal", "USGS says the same (world section)", "Agree"),
    ]
    v["ref_table"] = table(
        "Cross-check against the EU's two reference sources",
        "Question: where do the EU's own reference sources, the SCRREEN2 factsheet (2024) and the JRC's Raw Materials Information System, agree with this page, and why do they differ where they do?",
        ["Figure", "SCRREEN and RMIS", "This page", "Verdict and reason"], [row(a, [b_, c_, d_], numeric=False) for a, b_, c_, d_ in rows_ref], numeric_from=99)

    # customs split
    cs = []
    for item in codes["summary"]:
        for s_ in item["schedules"]:
            cs.append(raw_row(escape(item["line"]), [escape(s_["schedule"]), escape(s_["codes"]), escape(s_["text"]), escape(s_["separates"]), escape(s_["still_mixes"])]))
    v["codes_table"] = table(
        "The finest public split of each customs line",
        "Question: which schedule records titanium in the most detail, and what does each line still mix? HS 6 digits, EU CN 8 and TARIC 10 digits, US 10 digits, Japan 9 digits, China 8 digits (its 10-digit statistical codes were not obtained). Legal texts read on 16 December 2026 (data/code_resolution.json; 'TRANSLATION' marks an English rendering made for this study).",
        ["HS line", "Schedule", "Codes", "Text", "Separates", "Still mixes"], cs, numeric_from=99)

    # sentences
    sl = e["slag"]
    ft = e["feti"]
    v.update({
        "date": DATE, "date_text": DATE_TEXT, "YL": YL, "q_production": q("production"),
        "ap_nir_19": pct(ap[Y0]["net_import_reliance"]), "ores_pc": f'{e["ores_prodcom"][2022]:,.0f}',
        "ore_no24": p1(e["ore_shares_2024"]["NO"]), "ore_za24": p1(e["ore_shares_2024"]["ZA"]),
        "mx_change": f'{next(g["change_t"] for g in e["grew"] if g["origin"] == "MX"):,.0f}', "ad_cons_20": f'{ad["consumption_t"][0]:,}',
        "ore_t": f'{ore["total_t"]:,.0f}', "ore_t19": f'{lines["26140000"]["imports_t"][Y0]:,.0f}', "ore_no": p1(ore["shares"]["NO"]),
        "ore_za": p1(ore["shares"]["ZA"]), "ore_ua": p1(ore["shares"]["UA"]), "ore_mz": p1(ore["shares"]["MZ"]), "ore_cn": p1(ore["shares"].get("CN", 0)),
        "ore_uv_no": f'{ore["uv"]["NO"]:.2f}', "ore_uv_za": f'{ore["uv"]["ZA"]:.2f}', "ore_uv_sl": f'{ore["uv"]["SL"]:.2f}', "ore_uv_mz": f'{ore["uv"]["MZ"]:.2f}',
        "ore_uv_ua": f'{ore["uv"]["UA"]:.2f}', "ore_uv_au": f'{ore["uv"]["AU"]:.2f}',
        "sc_low": f'{sc["low"] / 1000:,.0f}', "sc_cen": f'{sc["central"] / 1000:,.0f}', "sc_high": f'{sc["high"] / 1000:,.0f}',
        "sc_ti_cen": f'{sti["central"] / 1000:,.0f}', "sc_scr": f'{ore["scrreen_tio2_t"] / 1000:,.0f}',
        "slag_t25": f'{sl["t"][YL]:,.0f}', "slag_t22": f'{sl["t"][2022]:,.0f}', "slag_t19": f'{sl["t"][Y0]:,.0f}', "slag_ca25": p1(sl["canada"][YL]),
        "slag_no25": p1(sl["norway"][YL]), "slag_tio2_cen": f'{sl["tio2_t"]["central"]:,.0f}',
        "ms_top": nm(e["member_states"][0]["importer"]), "ms_top_share": pct((e["member_states"][0]["ores_t"] + e["member_states"][0]["slag_t"]) / e["member_states_total_t"]),
        "pig_t25": f'{pig[str(YL)]["t"]:,.0f}', "pig_t23": f'{pig[str(YM)]["t"]:,.0f}', "pig_cn19": p1(pig[str(Y0)]["china"]), "pig_cn23": p1(pig[str(YM)]["china"]),
        "pig_cn24": p1(pig["2024"]["china"]), "pig_cn25": p1(pig[str(YL)]["china"]), "pig_gb25": p1(pig[str(YL)]["shares"]["GB"]), "pig_mx25": p1(pig[str(YL)]["shares"]["MX"]),
        "pig_x25": f'{pig[str(YL)]["exports_t"]:,.0f}', "pig_cn_uv25": f'{pig[str(YL)]["uv"]["CN"]:.2f}', "pig_gb_uv25": f'{pig[str(YL)]["uv"]["GB"]:.2f}',
        "p3206_cn19": p1(e["pigment_3206_china"][Y0]), "p3206_cn23": p1(e["pigment_3206_china"][YM]), "p3206_cn25": p1(e["pigment_3206_china"][YL]),
        "ep_ip_cn": f'{ep[0]["china_t"]:,.0f}', "ep_pre_cn": f'{ep[1]["china_t"]:,.0f}', "ep_prov_cn": f'{ep[2]["china_t"]:,.0f}',
        "ep_25_cn": f'{ep[3]["china_t"]:,.0f}', "ep_26_cn": f'{ep[4]["china_t"]:,.0f}', "ep_ip_sh": pct(ep[0]["china_share"]),
        "ep_pre_sh": pct(ep[1]["china_share"]), "ep_prov_sh": pct(ep[2]["china_share"]), "ep_25_sh": pct(ep[3]["china_share"]), "ep_26_sh": pct(ep[4]["china_share"]),
        "ep_ip_all": f'{ep[0]["all_t"]:,.0f}', "ep_25_all": f'{ep[3]["all_t"]:,.0f}', "ep_26_all": f'{ep[4]["all_t"]:,.0f}',
        "ep_ip_uv": f'{ep[0]["china_uv"]:.2f}', "ep_25_uv": f'{ep[3]["china_uv"]:.2f}', "ep_26_uv": f'{ep[4]["china_uv"]:.2f}', "ep_last": MONTHS[int(e["monthly"][-1]["month"][5:]) - 1] + " " + e["monthly"][-1]["month"][:4],
        "ep_last_month": MONTHS[int(e["monthly"][-1]["month"][5:]) - 1],
        "low_month": MONTHS[int(e["low_month"]["month"][5:]) - 1] + " " + e["low_month"]["month"][:4], "low_month_sh": pct(e["low_month"]["china_t"] / e["low_month"]["all_t"]),
        "duty_lb": f'{ad["definitive_duty_eur_kg"]["LB group"]:.2f}', "duty_ags": f'{ad["definitive_duty_eur_kg"]["Anhui Gold Star group"]:.2f}',
        "duty_oth": f'{ad["definitive_duty_eur_kg"]["other cooperating companies"]:.2f}', "pduty_lb": ad["provisional_duty"]["LB group"],
        "pduty_ags": ad["provisional_duty"]["Anhui Gold Star group"], "pduty_oth": ad["provisional_duty"]["other cooperating companies"],
        "feti_24": f'{ft["t_2024"]:,.0f}', "feti_25": f'{ft["t_2025"]:,.0f}', "feti_ru24": p1(ft["ru_2024"]), "feti_ru25": p1(ft["ru_2025"]),
        "feti_gb25": p1(ft["gb_2025"]), "feti_in25": p1(ft["in_2025"]),
        "m_un_t": f'{m["unwrought_t"]:,.0f}', "m_un_kz": p1(m["unwrought_shares"]["KZ"]), "m_un_sa": p1(m["unwrought_shares"]["SA"]),
        "m_un_jp": p1(m["unwrought_shares"]["JP"]), "m_un_us": p1(m["unwrought_shares"]["US"]), "m_un_cn": p1(m["unwrought_shares"]["CN"]),
        "m_un_ru": p1(m["unwrought_shares"]["RU"]), "m_mill_t": f'{m["mill_t"]:,.0f}', "m_mill_cn": p1(m["mill_china"]), "m_mill_us": p1(m["mill_us"]),
        "m_mill_ru": p1(m["mill_russia"]), "m_mill_ru19": p1(m["mill_russia_2019"]), "m_scrap_x": f'{m["scrap_exports_t"]:,.0f}',
        "m_sp_sum": f'{m["sponge_sum_2025_kt"]:.1f}', "m_sp_cn": p1(m["sponge_china_2025"]), "m_sp_cn_kt": f'{m["sponge_china_2025_kt"]:.0f}',
        "slag_cn25": p1(e["three_layers"]["rows"][1]["layer2"]["share_mass"]), "ins_central": f'{ins["central"]:,.0f}', "ins_low": f'{ins["all_low"]:,.0f}', "ins_high": f'{ins["all_high"]:,.0f}',
        "ins_direct": f'{ins["direct_tio2"]["central"]:,.0f}', "ins_share": pct(ins["central"] / ins["direct_tio2"]["central"]),
        "ins_top": ins["oat"][0]["heading"], "ins_top_lo": f'{ins["oat"][0]["low"]:,.0f}', "ins_top_hi": f'{ins["oat"][0]["high"]:,.0f}',
        "scr_cons": f'{R["scrreen_table1"]["eu_consumption_t_ti"]:,}', "scr_rule": f'{b["ti_t_rule"]:,.0f}', "scr_central": f'{b["central_ti_t"]:,.0f}',
    })
    v.update(deposit_values(e))
    v["europe_sources"] = "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values())
    v.update({"se_" + k: link(src, k) for k in src})
    v["se_links"] = '<a href="data/sourcing_links.json">Sourcing links (data file)</a>.'
    return v


ROUTE_WORDS = {"sulphate": "sulphate", "chloride": "chloride", "both": "both routes", "no pigment plant": "no pigment plant"}
GROUP_LABEL = {"rock_ilmenite": "Norway, Tellnes rock ilmenite (44% to 45%)", "slag_ca": "Canadian slag, on the slag and ore lines (75% to 95%)",
               "ilmenite_ua": "Ukrainian ilmenite (54% to 63%)", "ilmenite_mz": "Mozambican ilmenite (50% to 56%)",
               "ilmenite_in": "Indian ilmenite (50.25% to 60%)", "ilmenite_au": "Australian ilmenite (55% to 65%)",
               "rutile": "Sierra Leone rutile (92% to 96%)", "rutile_sr": "Australian rutile or synthetic rutile (88% to 95%)",
               "slag_no": "Norwegian slag (75% to 80%)"}


def gp(x):
    """A grade as a percentage with one decimal only when it has one."""
    return f"{100 * x:.1f}".rstrip("0").rstrip(".") + "%"


def deposit_values(e):
    """Page text for the revision of 18 December 2026: deposits, grades and pigment routes."""
    D = load(DEPOSITS)
    d = e["deposits"]
    S, C = D["sources"], D["classes"]
    ore, slag = d["lines"]["26140000"], d["lines"]["26209960"]
    v = {}

    def sl(key):
        return f'<a href="{escape(S[key]["url"], quote=True)}">{escape(S[key]["short"])}</a>'

    def quote(src_q):
        return "“" + escape(src_q["quote"], quote=False) + "”"

    # 1. deposit table, one row per operation, origins in order of 2025 ore mass
    order = sorted(d["by_origin"], key=lambda k: -d["by_origin"][k]["t"])
    t_ore = {k: v_["t"] for k, v_ in d["by_origin"].items()}
    rows = []
    done = set()
    for o in sorted(D["origins"], key=lambda r: order.index(r["origin"]) if r["origin"] in order else 99):
        tt = t_ore.get(o["origin"])
        imp_cell = (f'{tt:,.0f} t ({p1(tt / ore["total_t"])})' if tt else "under 1,000 t per member state") if o["origin"] not in done else "(same origin)"
        done.add(o["origin"])
        srcs = "; ".join(sorted({sl(x["source"]) for x in o["sources"]}))
        rows.append(raw_row(escape(nm(o["origin"])), [imp_cell, escape(o["operation"]), f'<strong>{escape(o["deposit_type"])}</strong>. {escape(o["deposit"])}',
                                                      escape(o["products"]), escape(o["coproducts"]), escape(o["impurities"]), escape(o["route"]), srcs]))
    v["deposit_table"] = table(
        "Deposits behind the EU's titanium ore and slag imports",
        "Question: from which deposits do the EU's imported ores and slag come, what does each sell, at what TiO2 grade, and which pigment route takes it? "
        f"One row per operation; the first column gives EU-27 imports of CN 2614 00 00 from that origin in {YL} in the flows above 1,000 t (tonnes of concentrate). "
        "Deposit type in the source's words; grades as the operator, the geological survey or USGS state them. Company statements are the companies' own; no operator publishes a full impurity analysis of the products sold.",
        ["Origin", f"EU ores {YL}", "Operation", "Deposit", "Products and stated TiO2 grade", "Co-products", "Impurities published", "Route", "Sources"],
        rows, numeric_from=99)

    # 2. flows: origin x member state, class, grade, route of the plants there
    fr = []
    for x in sorted(d["flows"], key=lambda r: (r["line"], -r["kg"])):
        cl = C[x["class"]]
        g = x["grade"]
        what = escape(cl["label"])
        if x["class"] == "unidentified":
            what += f' (read as {pct(x["rutile_share"])} rutile by mass)'
        if x["class"].startswith("slag") and x["line"] == "26140000":
            what += " (declared under the ore line)"
        fr.append(raw_row(f'{escape(nm(x["origin"]))} to {escape(nm(x["importer"]))}',
                          ["ore" if x["line"] == "26140000" else "slag", f'{x["kg"] / 1000:,.0f}', f'{x["uv"]:.2f}', what,
                           f'{gp(g["low"])} / {gp(g["central"])} / {gp(g["high"])}', f'{x["tio2_t"]["central"]:,.0f}',
                           escape(x["plants"])]))
    fr.append(raw_row("Flows under 1,000 t", ["ore and slag", f'{ore["residual_t"] + slag["residual_t"]:,.0f}', "", escape(C["residual"]["label"]),
                                              f'{pct(C["residual"]["low"])} / {pct(C["residual"]["central"], 1)} / {pct(C["residual"]["high"])}',
                                              f'{ore["residual_tio2_t"]["central"] + slag["residual_tio2_t"]["central"]:,.0f}', ""]))
    v["flow_table"] = table(
        "EU ore and slag imports by origin and member state, 2025, with grade and pigment route",
        f"Question: which ore went where, at what grade, and can the plants there use it? EU-27 imports from outside the EU in {YL}, each flow from one origin to one member state above 1,000 t: "
        "tonnes of product and value per kilogram (official statistic, Eurostat); the product class and its TiO2 grade, low / central / high (<strong>Modelled</strong>: the class is this study's reading of the documents and of the unit value); "
        "TiO2 in the flow at the central grade; and the pigment plants in the member state with their route (company statements). A member state's imports are the goods cleared there, not always where they are used: Antwerp and Rotterdam are also transit ports.",
        ["Flow", "Line", "Tonnes", "EUR/kg", "Product class", "TiO2 grade", "TiO2, t (central)", "Pigment plants in the member state (route)"], fr, numeric_from=2)

    # 3. route requirements and the 50% line
    rr = [raw_row(escape(x["feed"]), [escape(x["route"]), escape(x["tio2"]), escape(x["limits"]), quote(x) + " " + sl(x["source"])]) for x in D["route_requirements"]]
    v["route_table"] = table(
        "Which feed each pigment route takes",
        "Question: which ores and slags can a sulphate plant and a chloride plant use, and what limits the choice? One row per feed, with the source's words. "
        "The EU reference document (BREF) is official; its data were supplied by the industry in 1999 to 2004. The chloride specification is a typical one from the literature, not a named buyer's contract.",
        ["Feed", "Route", "TiO2", "Limits named", "Source"], rr, numeric_from=99)
    imp_rows = []
    for x in D["impurities"]:
        imp_rows.append(raw_row(escape(x["product"]), [escape(x["origin"]), escape(x["basis"]), escape(x["tio2"]), escape(x["cao"]), escape(x["mgo"]), escape(x["sio2"]),
                                                       escape(x["al2o3"]), escape(x["cr2o3"]), escape(x["v2o5"]), escape(x["u_th"]), sl(x["source"])]))
    v["impurity_table"] = table(
        "Published impurity figures for titanium feedstocks",
        "Question: what do the published analyses say about the elements that decide the route (calcium, magnesium, silica, alumina, chromium, vanadium, uranium and thorium)? "
        "Per cent by weight unless stated; a blank cell means the source gives no figure. Only these analyses were found in the documents read; the large exporters of South Africa, Mozambique, Sierra Leone, Ukraine and Canada publish none.",
        ["Product", "Origin", "Basis", "TiO2", "CaO", "MgO", "SiO2", "Al2O3", "Cr2O3", "V2O5", "U and Th", "Source"], imp_rows, numeric_from=99)

    # 4. route split of the flows and of capacity
    br = d["by_route"]
    tot_t = sum(x["t"] for x in br.values())
    tot_ti = sum(x["tio2_t"] for x in br.values())
    route_rows = [row({"sulphate": "Member states whose plants use the sulphate route (Poland, Czechia, Spain, Slovenia)",
                       "chloride": "Member states whose plants use the chloride route (Belgium, the Netherlands)",
                       "both": "Member states with both (Germany; France, where Thann also chlorinates feed)"}[k],
                      [f'{br[k]["t"]:,.0f}', pct(br[k]["t"] / tot_t), f'{br[k]["tio2_t"]:,.0f}', pct(br[k]["tio2_t"] / tot_ti)])
                  for k in ("sulphate", "chloride", "both") if k in br]
    v["route_split_table"] = table(
        "EU ore and slag imports by the pigment route of the importing member state, 2025",
        f"Question: how much of the imported feed was cleared where sulphate plants stand, and how much where chloride plants stand? The flows of the table above (ores and slag, {YL}), grouped by the route of the pigment plants in the importing member state. "
        "Tonnes of product (official statistic) and tonnes of TiO2 at the central grade (<strong>Modelled</strong>).",
        ["Importing member states", "Tonnes", "Share", "TiO2, t", "Share of TiO2"], route_rows)
    cap = d["capacity"]
    v.update({
        "dp_rock_t": f'{d["rock_t"]:,.0f}', "dp_rock_sh": pct(d["rock_share_of_ore"]),
        "dp_band_ilm": pct(d["by_band"].get("50% to 65%", 0) / ore["total_t"]), "dp_band_hi": pct(d["by_band"].get("75% and over", 0) / ore["total_t"]),
        "dp_band_un": pct(d["by_band"].get("not identified", 0) / ore["total_t"]),
        "dp_u_ilm": f'{d["anchors"]["ilmenite_uv"]:.2f}', "dp_u_rut": f'{d["anchors"]["rutile_uv"]:.2f}',
        "dp_za_t": f'{d["by_origin"]["ZA"]["t"]:,.0f}', "dp_za_cen": pct(d["by_origin"]["ZA"]["central"] / d["by_origin"]["ZA"]["t"]),
        "dp_r_chl_t": f'{br["chloride"]["t"]:,.0f}', "dp_r_chl": pct(br["chloride"]["t"] / tot_t), "dp_r_chl_ti": pct(br["chloride"]["tio2_t"] / tot_ti),
        "dp_r_sul_t": f'{br["sulphate"]["t"]:,.0f}', "dp_r_sul": pct(br["sulphate"]["t"] / tot_t), "dp_r_sul_ti": pct(br["sulphate"]["tio2_t"] / tot_ti),
        "dp_r_both": pct(br["both"]["t"] / tot_t),
        "dp_cap02_chl": f'{cap["eu27_2002"]["chloride"]:,}', "dp_cap02_sul": f'{cap["eu27_2002"]["sulphate"]:,}', "dp_cap02_sh": pct(cap["eu27_2002_chloride_share"]),
        "dp_cap_ip": f'{cap["union_ip_t"]:,}', "dp_sul_floor": f'{cap["sulphate_floor_t"]:,.0f}', "dp_sul_floor_sh": pct(cap["sulphate_floor_share"]),
        "dp_chl_ceiling": pct(cap["chloride_ceiling_share"]), "dp_rest": f'{cap["rest_t"]:,.0f}',
        "dp_ore_lo": f'{ore["tio2_t"]["low"] / 1000:,.0f}', "dp_ore_cen": f'{ore["tio2_t"]["central"] / 1000:,.0f}', "dp_ore_hi": f'{ore["tio2_t"]["high"] / 1000:,.0f}',
        "dp_ore_g": pct(ore["grade"]["central"]), "dp_ore_ti": f'{ore["ti_t"]["central"] / 1000:,.0f}',
        "dp_slag_lo": f'{slag["tio2_t"]["low"] / 1000:,.0f}', "dp_slag_cen": f'{slag["tio2_t"]["central"] / 1000:,.0f}', "dp_slag_hi": f'{slag["tio2_t"]["high"] / 1000:,.0f}',
        "dp_old_lo": f'{d["old_low_tio2_t"] / 1000:,.0f}', "dp_old_cen": f'{d["old_central_tio2_t"] / 1000:,.0f}', "dp_old_hi": f'{d["old_high_tio2_t"] / 1000:,.0f}',
        "dp_scr": f'{d["scrreen_tio2_t"] / 1000:,.0f}', "dp_scr_gap": pct(1 - d["scrreen_tio2_t"] / ore["tio2_t"]["central"]),
        "dp_top_sw": f'{d["oat"][0]["swing"] / 1000:,.0f}', "dp_top2": escape(GROUP_LABEL.get(d["oat"][1]["group"], d["oat"][1]["group"])),
        "dp_top2_sw": f'{d["oat"][1]["swing"] / 1000:,.0f}',
        "dp_feed_445": f'{D["feed_use"]["sulphate_tio2_in_feed_kg"] / 0.445 / 1000:.2f}', "dp_feed_55": f'{D["feed_use"]["sulphate_tio2_in_feed_kg"] / 0.55 / 1000:.2f}',
        "dp_feed_80": f'{D["feed_use"]["sulphate_tio2_in_feed_kg"] / 0.80 / 1000:.2f}', "dp_feed_tio2": f'{D["feed_use"]["sulphate_tio2_in_feed_kg"]:,}',
        "dp_feed_ilm": f'{D["feed_use"]["sulphate_ilmenite_kg"]:,}', "dp_feed_slag": f'{D["feed_use"]["sulphate_slag_kg"]:,}', "dp_grimsby": f'{D["feed_use"]["grimsby_ilmenite_kg"]:,}',
        "q_dp_bref_rock": escape(D["rock_note"]["bref_quote"], quote=False), "q_dp_qit_rock": escape(D["rock_note"]["qit_quote"], quote=False),
        "q_dp_ad47": escape(D["rock_note"]["ad_quote"], quote=False), "q_dp_weather": escape(D["weathering_quote"]["quote"], quote=False),
        "q_dp_monazite": escape(D["monazite_quote"]["quote"], quote=False), "q_dp_radio": escape(D["radioactive_quote"]["quote"], quote=False),
        "q_dp_silica": escape(D["silica_quote"]["quote"], quote=False), "q_dp_kronos_cl": escape(D["kronos_chloride_quote"]["quote"], quote=False),
        "q_dp_huelva": escape(D["huelva"]["quote"], quote=False), "q_dp_huelva_g": escape(D["huelva"]["grades_quote"], quote=False),
        "q_dp_sl": escape(D["origins"][[o["origin"] for o in D["origins"]].index("SL")]["sources"][0]["quote"], quote=False),
        "q_dp_ngu": escape(D["origins"][0]["sources"][2]["quote"], quote=False), "q_dp_kronos_rock": escape(D["origins"][0]["sources"][1]["quote"], quote=False),
        "q_dp_qit50": escape(D["route_requirements"][3]["quote"], quote=False), "q_dp_bref80": escape(D["route_requirements"][0]["quote"], quote=False),
        "q_dp_saimm": escape(D["route_requirements"][2]["quote"], quote=False),
        "q_dp_akzo": escape(D["ad_majority"]["quote"], quote=False), "q_dp_weld": escape(D["welding_quote"]["quote"], quote=False),
        "dp_stopped_sul": f'{sum(x["t"] for x in D["capacity_ip"]["sulphate"] if x["plant"].split(" (")[0] in ("Krefeld-Uerdingen", "Scarlino", "Duisburg-Homberg")):,}',
        "dp_stopped_chl": f'{D["capacity_ip"]["chloride"][0]["t"]:,}',
    })
    v.update({"sd_" + k: sl(k) for k in S})

    # 4b. the producing countries' own official reports (extension of 18 December 2026)
    N, F, Q = d["national"], D["official_figures"], D["official_quotes"]

    def oq(key):
        x = Q[key]
        tr = f' (translated: “{escape(x["translation"], quote=False)}”)' if x.get("translation") else ""
        return f'“{escape(x["quote"], quote=False)}”{tr}'

    def eur(x, places=2):
        return f"{x:.{places}f}"
    za, ca, sl_, ua, mz, au, in_ = N["za"], N["ca"], N["sl"], N["ua"], N["mz"], N["au"], N["in"]
    zr = {r["year"]: r for r in za["rows"]}
    eu_za_list = ", ".join(format(r["eu_imports_kt"], ",.0f") for r in za["rows"])
    crm, e25 = N["crm"]["crm2023"], N["crm"]["eu_2025"]
    wa = au["wa_uv25"]
    nat = [
        ("European Union", "sl:eu_crm23",
         f'Titanium is not on the critical list, titanium metal is: {oq("eu_crm23")} EU sourcing of titanium ores: Norway {pct(crm["NO"])}, South Africa {pct(crm["ZA"])}, '
         f'Canada {pct(crm["CA"])}, Mozambique, the United Kingdom and Ukraine {pct(crm["MZ"])} each, Australia {pct(crm["AU"])}, Sierra Leone {pct(crm["SL"])}, India {pct(crm["IN"])} '
         "(the factsheet behind it uses 2016-2020 averages). Import reliance 100% at extraction, 18% at processing. No grade and no conversion factor.",
         f'Customs mass, {YL}: Norway {pct(e25["NO"])}, South Africa {pct(e25["ZA"])}, Ukraine {pct(e25["UA"])}, Mozambique {pct(e25["MZ"])}, Canada {p1(e25["CA"])}. '
         f'Canada differs most; the customs record suggests that its product moved from the ore line to the slag line (an inference): Comext records {ca["series"][2019]["ore_kt"]:,.0f} kt of Canadian ore and '
         f'{ca["series"][2019]["slag_kt"]:,.0f} kt of Canadian slag in 2019, {ca["series"][2024]["ore_kt"]:,.1f} kt and {ca["series"][2024]["slag_kt"]:,.0f} kt in 2024, at alike unit values.',
         "Agrees on the order of the large origins; explains Canada's lower share today. No grade to compare."),
        ("Norway", "sl:dmf25; sl:ngu_web; sl:ngu_2024_023; sl:ngu_2008_085",
         f'The Directorate of Mining publishes no ilmenite or rutile output: {oq("dmf25")} Engebø: {oq("dmf25_engebo")} NGU: Tellnes about 500,000 t a year of concentrate at 44-45% TiO2; '
         f'{oq("ngu_2024_023")} Engebø test rutile concentrates (1991, laboratory) held 92.88% to 96.35% TiO2.',
         "Agrees: the Tellnes grade, the hard-rock and eclogite deposits, Engebø's start and the Senegalese feed of the Tyssedal smelter are as on the page.",
         "No change. The Directorate does not publish Tellnes output; Norway's higher-value ore cleared in Belgium and the Netherlands stays unidentified, as no commercial Engebø grade is published."),
        ("Canada", "sl:nrcan24; sl:nrcan25",
         f'Canada reports ilmenite output of 0 in 2024 and 2025 (preliminary), and its titanium output only as titanium dioxide, suppressed for confidentiality: {oq("nrcan25")}',
         f'The page read Canada\'s {ca["t"]:,.0f} t of {YL} ore as an ilmenite and rutile mix ({ca["mix_central_t"]:,.0f} t of TiO2, central). Canada reports no ilmenite output, and the unit value is that of its slag.',
         f'<strong>Corrected.</strong> Read as Canadian slag declared under the ore line (75% / 80% / 95%): {ca["slag_central_t"]:,.0f} t of TiO2, {ca["change_t"]:+,.0f} t.'),
        ("Australia", "sl:ga_facts; sl:aimr25; sl:wa_mcd",
         "Geoscience Australia: “In the Becher process, ilmenite concentrate containing 55%-65% TiO2” is upgraded to synthetic rutile; "
         f'{oq("ga_facts")}. Output in 2024: {F["aimr_2024_production_mt"]["ilmenite"]} Mt of ilmenite and {F["aimr_2024_production_mt"]["rutile"]} Mt of rutile, no grade by operation. '
         f'Western Australia\'s 2025 sales, per kg at the ECB mean rate: synthetic rutile {eur(wa["synthetic rutile"])} euros, leucoxene {eur(wa["leucoxene"])}, rutile {eur(wa["rutile"])}, ilmenite {eur(wa["ilmenite"])}.',
         f'Australia\'s ore entered Belgium at {eur(au["eu_uv25"]["BE"])} euros per kg (read as rutile or synthetic rutile) and France at {eur(au["eu_uv25"]["FR"])} (read as ilmenite): '
         "the levels of Western Australia's synthetic rutile and ilmenite, with transport added.",
         "Confirmed; the high grade of Australian ilmenite raised from 62% to 65%, Geoscience Australia's upper end."),
        ("India", "sl:ibm2023; sl:imyb22",
         f'{oq("ibm2023")}; Manavalakurichi over 55%; OSCOM 50%, most of it exported for slag and sulphate (anatase) pigment. '
         f'Ilmenite exports: Belgium {F["india_exports_t"]["2021-22"]["BE"][0]:,} t and the Netherlands {F["india_exports_t"]["2021-22"]["NL"][0]:,} t in 2021-22, the Netherlands {F["india_exports_t"]["2022-23"]["NL"][0]:,} t in 2022-23; no rutile to the EU.',
         f'The EU-bound lots were the cheapest India sold: {in_["rupee_k_per_t"]["BE 2021-22"]:,.1f} thousand rupees a tonne to Belgium (2021-22), {in_["rupee_k_per_t"]["NL 2021-22"]:,.1f} and {in_["rupee_k_per_t"]["NL 2022-23"]:,.1f} to the Netherlands (2021-22 and 2022-23), '
         f'against {in_["rupee_k_per_t"]["all 2022-23"]:,.1f} for all destinations in 2022-23: '
         "OSCOM's 50% ilmenite rather than Chavara's 60%.",
         "Confirms the central 50.25%. The 2022 yearbook printed 75.8% for Chavara in the same sentence; the 2023 yearbook gives 60%, which the page uses. Official data stop in 2022-23."),
        ("South Africa", "sl:sami23; sl:dera_cgs14",
         f'Titanium concentrate exports to all destinations: {", ".join(str(r["sa_exports_kt"]) for r in za["rows"])} kt in {za["rows"][0]["year"]}-{za["rows"][-1]["year"]}; '
         f'about 1.6 Mt a year sold within South Africa; slag: {D["za_official"]["slag_production_t"]["2023"]:,} t produced and {D["za_official"]["slag_exports_t"]["2023"]:,} t exported in 2023, none sold locally. {oq("sami23")} '
         f'In 2023 concentrate exports were worth {eur(za["sa_conc_uv23"])} euros per kg and slag exports {eur(za["sa_slag_uv23"])}. '
         f'Sand ilmenite holds about 48% TiO2, Richards Bay\'s 49.7%, smelted to 85% slag (geological surveys, 2014).',
         f'The EU recorded {eu_za_list} kt of South African ore in the same years: about as much as South Africa\'s whole reported concentrate exports in 2019 and 2020, '
         f'and more from 2021, by {zr[2021]["eu_imports_kt"] - zr[2021]["sa_exports_kt"]:,.0f} kt, {zr[2022]["eu_imports_kt"] - zr[2022]["sa_exports_kt"]:,.0f} kt and {zr[2023]["eu_imports_kt"] - zr[2023]["sa_exports_kt"]:,.0f} kt. '
         "Part of what the EU records as South African ore is therefore something South Africa records otherwise, most plausibly slag; the documents read do not say.",
         f'Adds an alternative reading: South Africa\'s {YL} ore read as slag of 85% to 89% would hold {za["slag_reading"]["central"] / 1000:,.0f} thousand tonnes of TiO2 and raise the ore total to '
         f'{za["alt_total_central"] / 1000:,.0f} thousand ({za["alt_change"] / 1000:+,.0f}), inside the range. The central reading stays the mix, because no document names the product.'),
        ("Mozambique", "sl:mz_eiti13; sl:mz_mireme24",
         f'Ilmenite exports {F["mz_2024"]["ilmenite_exports_t"]:,} t in 2024, of which Kenmare {F["mz_2024"]["kenmare_ilmenite_t"]:,} t and Africa Great Wall {F["mz_2024"]["africa_great_wall_ilmenite_t"]:,} t; '
         f'all heavy-sand exports worth {eur(mz["official_uv24"])} euros per kg on average, zircon included. No grade, no destination. The report warns that the government\'s data {oq("mz_eiti13_warn")}.',
         f'The EU\'s Mozambican ore entered at {eur(mz["eu_uv24"])} euros per kg in 2024, over twice the national average, zircon included: dearer ilmenite than most of what Mozambique ships. The reports give no price by company.',
         "No change: no official grade."),
        ("Sierra Leone", "sl:sl_eiti",
         f'Rutile exports {F["sl_rutile_exports_2023"][0]:,} t in 2023, worth {eur(sl_["official_rutile_uv23"])} euros per kg. {oq("sl_eiti")} The producer {oq("sl_eiti_ams")}.',
         f'The EU\'s Sierra Leonean ore entered at {eur(sl_["eu_uv23"])} euros per kg in 2023: the value of the rutile.',
         "Confirms the rutile class and the rutile anchor of the unit-value reading."),
        ("Senegal", "sl:sn_itie24",
         f'Grande Côte exported {F["sn_2024"]["ilmenite_54_t"]:,} t of “ILMENITE 54”, {F["sn_2024"]["ilmenite_56_t"]:,} t of “ILMENITE 56” and {F["sn_2024"]["ilmenite_58_t"]:,} t of “ILMENITE 58” in 2024; '
         f'customs record {F["sn_2024"]["customs_to_norway_t"]:,} t of ilmenite shipped to Norway.',
         "Agrees: the grades are the product names, and the Norwegian destination is the Tyssedal smelter, outside the EU; direct EU imports from Senegal are small.",
         "No change."),
        ("Ukraine", "sl:ua_eiti23",
         f'Exports of titanium ores in 2023: {F["ua_2023"]["exports_kt"]} kt; {oq("ua_eiti23")}: {ua["official_cz_kt"]} kt at {eur(ua["official_cz_uv"])} euros per kg; '
         f'Mexico {F["ua_2023"]["mexico_kt"]:.1f} kt, the United States {F["ua_2023"]["usa_kt"]:.1f} kt. Output by company is blacked out; {oq("ua_eiti23_secret")}.',
         f'The EU recorded {ua["eu_cz_kt"]:,.1f} kt of Ukrainian ore cleared in Czechia in 2023, at {eur(ua["eu_cz_uv"])} euros per kg: the same destination at an ilmenite price, '
         "but fewer tonnes and a higher value per kg. The documents read do not explain the gap; transport to the EU border and the timing of clearance may account for part of it.",
         "No change: no official grade; the grade stays the State Property Fund's."),
    ]

    def srcs(spec):
        return "; ".join(sl(k.split(":")[1]) for k in spec.split("; "))
    v["national_table"] = table(
        "What the producing countries' own reports say",
        "Question: do the official reports of the EU and of the producing countries confirm, correct or add to this page's deposits, grades and flows? "
        "One row per country: the report (geological survey, mines ministry, statistical office, or an EITI report, which publishes the government's figures), what it says, how it compares with this page, and what changed. "
        "Official statistics and official reports; translations are this study's. Euro figures are converted at the ECB's annual mean reference rates; the producing country's values are at its border, the EU's at the EU's, so the EU's are expected to be somewhat higher. "
        "Tables of the reports were read on the page images where the text layer is scrambled.",
        ["Country", "What the official reports say", "Against this page", "Effect on this page", "Reports"],
        [raw_row(escape(c), [says, against, effect, srcs(spec)]) for c, spec, says, against, effect in nat], numeric_from=99)
    v.update({
        "nat_ca_change": f'{ca["change_t"] / 1000:.1f}', "nat_za_alt": f'{za["alt_total_central"] / 1000:,.0f}', "nat_za_alt_ch": f'{za["alt_change"] / 1000:+,.0f}',
        "nat_za_ex22": f'{zr[2022]["eu_imports_kt"] - zr[2022]["sa_exports_kt"]:,.0f}', "nat_za_ex23": f'{zr[2023]["eu_imports_kt"] - zr[2023]["sa_exports_kt"]:,.0f}',
        "nat_ca_crm": pct(crm["CA"]), "nat_ca_25": p1(e25["CA"]),
        "dp_band_slag": pct(d["by_band"].get("slag declared as ore", 0) / ore["total_t"]), "dp_ca_ore_t": f'{ca["t"]:,.0f}',
    })

    # 5. the estimate rebuilt, against the 16 December scenarios and SCRREEN
    est = [
        raw_row("This revision: by deposit and product, flow by flow", ["Each flow's class grade (table above); flows not identified read from their unit value",
                                                                       f'{ore["tio2_t"]["low"] / 1000:,.0f}', f'{ore["tio2_t"]["central"] / 1000:,.0f}', f'{ore["tio2_t"]["high"] / 1000:,.0f}',
                                                                       pct(ore["grade"]["central"])]),
        raw_row("16 December 2026: by country", ["Low every origin at 35% (Norway 44%); central USGS country ratios; high rutile origins at 95%, others 65%",
                                                 f'{d["old_low_tio2_t"] / 1000:,.0f}', f'{d["old_central_tio2_t"] / 1000:,.0f}', f'{d["old_high_tio2_t"] / 1000:,.0f}',
                                                 pct(d["old_central_tio2_t"] / ore["total_t"])]),
        raw_row("SCRREEN factor", ["Every tonne at 32% titanium (53.4% TiO2)", "", f'{d["scrreen_tio2_t"] / 1000:,.0f}', "", "53.4%"]),
        raw_row("Alternative: South Africa's ore read as slag", ["South Africa's flows at its slag grade, 85% / 87% / 89% (official reports: South Africa exports all its slag and only 0.1 to 0.2 million tonnes of concentrates a year); other flows central",
                                                                f'{(za["alt_total_central"] - za["slag_reading"]["central"] + za["slag_reading"]["low"]) / 1000:,.0f}',
                                                                f'{za["alt_total_central"] / 1000:,.0f}',
                                                                f'{(za["alt_total_central"] - za["slag_reading"]["central"] + za["slag_reading"]["high"]) / 1000:,.0f}',
                                                                pct(za["alt_total_central"] / ore["total_t"])]),
        raw_row("Slag (this revision)", ["Canadian slag 75% / 80% / 95%; Norwegian 75% / 77.5% / 80%",
                                         f'{slag["tio2_t"]["low"] / 1000:,.0f}', f'{slag["tio2_t"]["central"] / 1000:,.0f}', f'{slag["tio2_t"]["high"] / 1000:,.0f}',
                                         pct(slag["grade"]["central"])]),
    ]
    v["estimate_table"] = table(
        "TiO2 in the EU's 2025 ore imports: this revision, the previous scenarios and SCRREEN",
        f"<strong>Modelled.</strong> Question: how much TiO2 did the {ore['total_t']:,.0f} t of ores (and the {slag['total_t']:,.0f} t of slag) imported in {YL} contain, and how much does the answer depend on the method? Thousand tonnes of TiO2; the last column is the central TiO2 over the customs mass.",
        ["Method", "Rule", "Low, kt", "Central, kt", "High, kt", "Central grade"], est, numeric_from=2)
    oat_rows = [row(GROUP_LABEL.get(x["group"], "Not identified, " + nm(x["group"].split("_")[1])),
                    [f'{x["t"]:,.0f}', f'{x["low"] / 1000:+,.1f}', f'{x["high"] / 1000:+,.1f}', f'{x["swing"] / 1000:,.1f}']) for x in d["oat"][:8]]
    v["dp_oat_table"] = table(
        "Which assumption moves the TiO2 estimate most",
        f"<strong>Modelled.</strong> Question: which reading changes the TiO2 total most? Each group of flows moved to its low and high grade while the others stay central: change in the {YL} total (ores and slag), thousand tonnes of TiO2. The eight largest swings.",
        ["Group of flows", "Tonnes", "Low, kt", "High, kt", "Swing, kt"], oat_rows)
    return v


def render(inputs, w, e):
    values = {"title": escape(TITLE), "deck": escape(DECK)}
    values.update(world_values(inputs, w))
    values.update(europe_values(inputs, w, e))
    values["references"] = "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>'
                                     for s in inputs["sources"].values())
    html = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    if "$" in html.replace("$(", "").replace("US$", ""):
        raise SystemExit("an unfilled $name is left on the page")
    return html


def build():
    inputs = load(INPUTS)
    world = evaluate_world(inputs)
    europe = evaluate_europe(inputs, world)
    t_, sp = world["trade_by_weight"], world["sponge_share"]
    m = europe["metal"]
    data = {
        "title": "Titanium", "h1": TITLE, "deck": DECK, "published": True, "version": DATE,
        "question": "Does China's lead in titanium production make Europe dependent on China, stage by stage?",
        "chokepoint": {
            "product": "Titanium sponge and mill products", "stage": "Sponge + mill", "mechanism": "capability",
            "physics": ("Kroll process: concentrates are chlorinated to titanium tetrachloride and reduced with magnesium to sponge, "
                        "which is melted with scrap into ingot and worked into mill products. Aerospace parts need sponge and mill "
                        "products from approved sources (see the aerospace chain)"),
            "holder": "China (sponge output); Japan, Kazakhstan and Saudi Arabia (unwrought titanium exports)",
            "share": (f'{pct(sp["2024"]["China"])} of sponge output (2024, USGS estimate, US withheld); Japan {pct(t_["unwrought"]["leader_share"])} '
                      f'and China {pct(t_["unwrought"]["china_export_share"])} of unwrought titanium exports by weight ({world["trade_year"]}, BACI); '
                      f'China {p1(m["unwrought_shares"]["CN"])} of EU-27 unwrought titanium imports by mass (2025, Eurostat)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../aerospace-chain/aerospace-chain", "label": "Aerospace chain"},
                    {"href": "../defence-chain/defence-chain", "label": "Defence chain"}],
        "sources": {**inputs["sources"], **{"eu_" + k: v for k, v in load(EUROPE)["sources"].items()}},
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": world,
        "europe": {k: v for k, v in europe.items() if k != "three_layers"},
        "three_layers": europe["three_layers"],
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, world, europe), encoding="utf-8", newline="\n")
    print("wrote titanium_chain.json and titanium-chain.html: China %s of EU titanium dioxide imports in 2023, %s in 2025; %s of EU unwrought titanium imports"
          % (p1(europe["pigment"]["2023"]["china"]), p1(europe["pigment"]["2025"]["china"]), p1(m["unwrought_shares"]["CN"])))


if __name__ == "__main__":
    build()
