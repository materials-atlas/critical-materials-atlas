"""Build the static graphite study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 Nov 2026, European sources added
13 Dec 2026), article.html.in, the European tables in data/ (Eurostat Comext and PRODCOM extracts, the plant register,
the legal texts of the customs lines and the accumulator figures shared with the battery study; see data/README.md),
out/graphite_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/graphite_trade.json (trade by value, written earlier by the shared extractor) and, read only, the atlas's
export-controls results in ../out/export_controls.json and ../out/export_controls_origins.json. No network access.
Run from the repository root:
    python graphite-chain/record_graphite.py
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
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "graphite_exposure.json"
TRADE = HERE / "out" / "graphite_trade.json"
CONTROLS_STUDY = HERE.parent / "out" / "export_controls.json"
CONTROLS_ORIGINS = HERE.parent / "out" / "export_controls_origins.json"
OUT = HERE / "out" / "graphite_chain.json"
ARTICLE = HERE / "graphite-chain.html"

TITLE = "Graphite: China sold two-thirds of traded synthetic graphite in 2024, and a third of traded natural flake"
PRODUCTS = ("flake", "natural_other", "synthetic", "preparations", "electrodes")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 500         # a market buying fewer tonnes than this gets no share in the table
NAVY, TEAL, INK, RULE = "#15323a", "#0e7c74", "#1a1f24", "#e6e9e8"
AMBER, GREY = "#b7791f", "#aab5ba"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
DATE_TEXT = "13 December 2026"
ISO = {"CN": "China", "MZ": "Mozambique", "MG": "Madagascar", "BR": "Brazil", "NO": "Norway", "IN": "India", "TZ": "Tanzania",
       "CA": "Canada", "JP": "Japan", "US": "United States", "IS": "Iceland", "RU": "Russia", "UA": "Ukraine", "MX": "Mexico",
       "CH": "Switzerland", "GB": "United Kingdom", "KR": "South Korea", "BA": "Bosnia and Herzegovina", "TR": "Turkey",
       "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark",
       "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece", "HR": "Croatia", "HU": "Hungary",
       "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands",
       "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia", "ME": "Montenegro",
       "ID": "Indonesia", "MY": "Malaysia", "ZA": "South Africa", "TW": "Taiwan", "VN": "Vietnam", "LK": "Sri Lanka", "AU": "Australia"}
EU_LINES = (("25041000", "Natural graphite in powder or flakes"), ("25049000", "Natural graphite, other"),
            ("38011000", "Artificial graphite (to 2025)"), ("38011010", "Artificial graphite powders, ash 0.05% or less (from 2026)"),
            ("38011090", "Artificial graphite, other (from 2026)"), ("38013000", "Carbonaceous pastes for electrodes"),
            ("38019000", "Graphite and carbon preparations and semi-manufactures"), ("85451100", "Electrodes for electric furnaces"),
            ("85451900", "Other electrodes of graphite or carbon"), ("68151900", "Articles of graphite or carbon, non-electrical"))


def cn(code):
    """CN 25041000 -> 2504 10 00."""
    return f"{code[:4]} {code[4:6]} {code[6:]}"


def name(iso):
    return ISO.get(iso, iso)


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def kt(kg, places=1):
    return f"{kg / 1e6:,.{places}f}"


def tonnes(kg):
    return f"{kg / 1000:,.0f}"


def about(kg):
    """A Modelled tonnage, rounded to the nearest thousand tonnes."""
    return f"{round(kg / 1e6) * 1000:,}"


def eur_m(eur):
    return f"{eur / 1e6:,.1f}"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def share(x):
    """A market share for the page: a share that rounds to 100% but is not all is printed as over 99%."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def mine_table(table, tolerance):
    """Shares of the published world total for each year of a USGS table; the rows must add to that total within the tolerance."""
    out = {}
    for i, year in enumerate(table["years"]):
        rows = {k: v[i] for k, v in table["rows"].items()}
        world = table["world"][i]
        total = sum(rows.values())
        if abs(total / world - 1) > tolerance:
            raise SystemExit(f"graphite {year}: the USGS country rows do not add to the published world total")
        ranked = sorted(rows, key=rows.get, reverse=True)
        out[year] = {"world": world, "row_sum": total, "rows": rows, "ranked": ranked[:8],
                     "share": {c: rows[c] / world for c in ranked[:8]}, "china_share_of_row_sum": rows["China"] / total}
    return out


def evaluate(inputs):
    # mine output, USGS 2026 edition (2025 world total is rounded to two significant figures, hence the wider tolerance)
    mine = mine_table(inputs["mine_production"], 0.03)
    old = mine_table(inputs["mine_production_mcs2025"], 0.03)
    revision = {k: [inputs["mine_production_mcs2025"]["rows"][k][1], inputs["mine_production"]["rows"][k][0]]
                for k in ("China", "Mozambique", "Brazil", "Madagascar", "Canada", "Tanzania", "India")}
    revision["World"] = [inputs["mine_production_mcs2025"]["world"][1], inputs["mine_production"]["world"][0]]
    revision["china_share_2024"] = [old["2024"]["share"]["China"], mine["2024"]["share"]["China"]]
    t22 = inputs["mine_by_type_2022"]
    by_type = {"flake": t22["china"]["flake"] / t22["world"]["flake"], "amorphous": t22["china"]["amorphous"] / t22["world"]["amorphous"],
               "total": t22["china"]["total"] / t22["world"]["total"], "flake_share_of_world": t22["world"]["flake"] / t22["world"]["total"]}
    b = inputs["mine_production_bgs"]["rows"]
    bgs = {"total": sum(b.values()), "china": b["China"] / sum(b.values()), "france_t": b["France"], "india_t": b["India"]}

    # trade by weight
    ex = load(EXPOSURE)
    years = [str(y) for y in ex["years"]]
    last, base = years[-1], years[0]
    trade = {}
    for key in PRODUCTS:
        now = ex["by_year"][last][key]
        leader = now["world_leader"]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
            top = rec["top"][0] if rec["top"] else None
            markets[market] = {"tonnes": rec["tonnes"], "from_world_leader": None if own else rec["share_from_world_leader"],
                               "from_china": None if market == "China" else rec["share_from_china"],
                               "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                               "suppliers": {t["name"]: t["share"] for t in rec["top"]}}
        trade[key] = {"label": ex["products"][key]["label"], "codes": ex["products"][key]["codes"], "world_tonnes": now["world"]["tonnes"],
                      "world_usd": now["world"]["usd"], "leader": leader, "leader_share": now["world"]["top"][0]["share"],
                      "top_exporters": [(t["name"], t["share"]) for t in now["world"]["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["world"]["importers"]],
                      "china_share_by_year": {y: next((t["share"] for t in ex["by_year"][y][key]["world"]["top"] if t["name"] == "China"), 0.0) for y in years},
                      "world_tonnes_by_year": {y: ex["by_year"][y][key]["world"]["tonnes"] for y in years},
                      "markets": markets}
    now, then = ex["by_year"][last], ex["by_year"][base]
    flake = {"mozambique_to_china": [then["flake_destinations"]["Mozambique"]["share_to_china"], now["flake_destinations"]["Mozambique"]["share_to_china"]],
             "madagascar_to_china": [then["flake_destinations"]["Madagascar"]["share_to_china"], now["flake_destinations"]["Madagascar"]["share_to_china"]],
             "mozambique_t": [then["flake_destinations"]["Mozambique"]["tonnes"], now["flake_destinations"]["Mozambique"]["tonnes"]],
             "madagascar_t": [then["flake_destinations"]["Madagascar"]["tonnes"], now["flake_destinations"]["Madagascar"]["tonnes"]],
             "mozambique_top": [(t["name"], t["share"]) for t in now["flake_destinations"]["Mozambique"]["top"]],
             "madagascar_top": [(t["name"], t["share"]) for t in now["flake_destinations"]["Madagascar"]["top"]],
             "china_imports_t": [then["china_flake_suppliers"]["tonnes"], now["china_flake_suppliers"]["tonnes"]],
             "china_exports_t": [then["china_flake_destinations"]["tonnes"], now["china_flake_destinations"]["tonnes"]],
             "china_suppliers": [(t["name"], t["share"]) for t in now["china_flake_suppliers"]["top"][:3]],
             "china_destinations": [(t["name"], t["share"]) for t in now["china_flake_destinations"]["top"][:4]],
             "uae_2023": next((t["share"] for t in ex["by_year"]["2023"]["flake"]["world"]["top"] if t["name"] == "United Arab Emirates"), 0.0)}
    synthetic_dest = [(t["name"], t["share"]) for t in now["china_synthetic_destinations"]["top"][:4]]
    synthetic_t = [then["china_synthetic_destinations"]["tonnes"], now["china_synthetic_destinations"]["tonnes"]]

    # the value extract's own series for 250490, to show its noise
    tr = load(TRADE)
    noisy = {str(r["year"]): r["world_tonnes"] for r in tr["series"]["250490"]}

    # the atlas's export-controls study, read only, to keep the two pages consistent
    ecs = load(CONTROLS_ORIGINS)["controls"]["C2"]
    eu = next(r for r in load(CONTROLS_STUDY)["results"] if r["control"] == "C2" and r["importer"] == "EU")
    study = {"china_t_month": ecs["china_t_month"], "others_t_month": ecs["others_t_month"],
             "china_share_eu_imports_pre": ecs["comparison"]["china_share_eu_imports_pre"],
             "china_after_over_before": ecs["comparison"]["china_tonnes_after_over_before"],
             "unit_value_multiple": ecs["comparison"]["unit_value_multiple"],
             "china_share_bgs": ecs["comparison"]["china_share_world_production"]["graphite"],
             "china_share_wmd": ecs["comparison"]["china_share_world_production_wmd"]["graphite"],
             "pre": ecs["pre"], "post": ecs["post"], "y_china_ci95": eu["outcomes"]["y_china"]["ci95"],
             "largest_falls": [(f["name"], f["change_t_month"]) for f in ecs["largest_falls"]]}

    pr, us, eun, ctl = inputs["processing"], inputs["united_states"], inputs["european_union"], inputs["controls"]
    fl, sy, el, no = trade["flake"], trade["synthetic"], trade["electrodes"], trade["natural_other"]
    m24, m25 = mine["2024"], mine["2025"]
    checks = [
        (m24["ranked"][0] == "China" and round(100 * m24["share"]["China"]) == 82, "China's 2024 share in the 2026 USGS table is no longer 82%"),
        (round(100 * m25["share"]["China"]) == 78 and round(100 * m25["china_share_of_row_sum"]) == 80 and "82%" in inputs["mine_production"]["china_text_quote"],
         "the 2025 shares (78% of the rounded total, 80% of the row sum, 82% in the text) have changed"),
        (round(100 * old["2024"]["share"]["China"]) == 79 and "78%" in inputs["mine_production_mcs2025"]["china_text_quote"],
         "the 2025 edition's figures for 2024 have changed"),
        (revision["Mozambique"] == [75000, 39000] and revision["World"] == [1600000, 1550000], "the revision of Mozambique or the world total for 2024 has changed"),
        (m24["ranked"][1] == "Madagascar" and m25["ranked"][1:3] == ["Madagascar", "Tanzania"], "the order after China has changed"),
        (round(100 * by_type["flake"]) == 70 and round(100 * by_type["amorphous"]) == 88, "the 2022 shares by type have changed"),
        (round(100 * bgs["china"]) == 74 and bgs["france_t"] > 30000, "the BGS reading for 2024 has changed"),
        (fl["leader"] == "China" and 0.34 <= fl["leader_share"] < 0.36 and abs(fl["china_share_by_year"]["2023"] - fl["leader_share"]) < 0.01,
         "China's 35% of traded flake has changed"),
        ([n for n, _ in fl["top_exporters"][1:3]] == ["Mozambique", "Madagascar"], "Mozambique and Madagascar are no longer second and third in flake exports"),
        (sy["leader"] == "China" and 0.655 <= sy["leader_share"] < 0.665 and sy["china_share_by_year"][base] < 0.4
         and sy["china_share_by_year"][base] < sy["china_share_by_year"]["2022"] < sy["china_share_by_year"]["2023"] < sy["leader_share"],
         "China's share of synthetic graphite exports no longer rises year by year from 39% to 66%"),
        (all(sy["markets"][m]["from_china"] > 0.85 for m in ("Japan", "South Korea", "India")) and 0.7 < sy["markets"]["United States"]["from_china"] < 0.78
         and 0.6 < sy["markets"]["European Union"]["from_china"] < 0.7, "the synthetic graphite shares by market have left the range described"),
        (fl["markets"]["South Korea"]["from_china"] > 0.95 and fl["markets"]["Japan"]["from_china"] > 0.8 and fl["markets"]["India"]["from_china"] < 0.2
         and fl["markets"]["India"]["largest_supplier"] == "Madagascar" and fl["markets"]["European Union"]["from_china"] < 0.3
         and fl["markets"]["United States"]["largest_supplier"] == "China", "the flake shares by market have left the range described"),
        (flake["mozambique_to_china"][0] > 0.7 and flake["mozambique_to_china"][1] < 0.2 and flake["mozambique_top"][0][0] == "India"
         and flake["china_imports_t"][1] < 0.25 * flake["china_imports_t"][0], "the reading of flake sent to China has changed"),
        (fr_check(ex, last, inputs), "Mozambique's recorded flake exports no longer exceed the USGS figure for its 2024 output"),
        (el["top_importers"][0][0] == "Iceland" and el["top_exporters"][1][0] == "Netherlands", "Iceland is no longer the largest buyer, or the Netherlands the second exporter, of furnace electrodes"),
        (noisy["2021"] > 5 * noisy["2022"], "the 250490 tonnage no longer jumps between 2021 and 2022"),
        (abs(study["china_share_eu_imports_pre"] - 0.30) < 0.01 and study["china_after_over_before"] > 1
         and abs(fl["markets"]["European Union"]["from_china"] - study["china_share_eu_imports_pre"]) < 0.05,
         "the export-controls study's EU graphite figures no longer match the reading given"),
        ("over 95%" in pr["iea_battery_grade_quote"] and "more than 90%" in pr["iea_aam_2025_quote"], "the IEA quotations have changed"),
        (abs(sum(us["import_sources_2021_2024"].values()) - 1) < 0.005 and sum(eun["eu_sourcing"].values()) <= 1, "the US or EU source shares do not add up"),
        (ctl["no70"]["dated"] == "7 November 2025" and "2025年11月8日" in ctl["no58"]["in_force_quote"], "the dates of Announcements No. 58 and No. 70 have changed"),
        (pr["iea_numbers"]["synthetic_total_mt_2024"] > 2 * m24["world"] / 1e6, "IEA's synthetic output is no longer more than twice USGS's natural output"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("graphite page text no longer matches the data: " + message)
    return {"trade_year": int(last), "base_year": int(base), "years": [int(y) for y in years], "mine": mine, "mine_mcs2025": old,
            "revision": revision, "by_type_2022": by_type, "bgs_2024": bgs, "trade_by_weight": trade, "flake_routes": flake,
            "china_synthetic_destinations": synthetic_dest, "china_synthetic_exports_t": synthetic_t, "natural_other_tonnes": noisy,
            "controls_study": study}


def evaluate_europe(inputs, mine):
    """EU imports, exports and output, the plant register, the episodes and the Modelled content of imported cells."""
    n = lambda x: int(x) if x not in ("", None) else 0
    lines = defaultdict(dict)
    for r in read_csv(DATA / "eu_lines.csv"):
        lines[r["line"]][r["period"]] = {"kg": n(r["kg"]), "eur": n(r["eur"]), "china_kg": n(r["china_kg"]), "china_eur": n(r["china_eur"]),
                                         "months": n(r["months"]), "export_kg": n(r["export_kg"]) if r["export_kg"] else None,
                                         "export_eur": n(r["export_eur"]) if r["export_eur"] else None}
    origins = defaultdict(lambda: defaultdict(dict))
    for r in read_csv(DATA / "eu_origins.csv"):
        origins[r["line"]][r["period"]][r["origin"]] = (n(r["kg"]), n(r["eur"]))
    monthly = defaultdict(lambda: defaultdict(dict))
    for r in read_csv(DATA / "eu_monthly.csv"):
        monthly[r["line"]][r["month"]][r["origin"]] = (n(r["kg"]), n(r["eur"]))
    members = defaultdict(dict)
    for r in read_csv(DATA / "importers.csv"):
        members[(r["line"], r["period"], r["flow"])][r["importer"]] = (n(r["kg"]), n(r["eur"]), n(r["china_kg"]), n(r["china_eur"]))
    members_m = defaultdict(dict)
    for r in read_csv(DATA / "importers_monthly.csv"):
        members_m[(r["line"], r["month"])][r["importer"]] = (n(r["kg"]), n(r["china_kg"]))
    prodcom = defaultdict(dict)
    for r in read_csv(DATA / "prodcom.csv"):
        prodcom[(r["code"], r["year"])][r["country"]] = r
    plants = load(DATA / "plants.json")
    legal = load(DATA / "legal_lines.json")
    emb = load(DATA / "embedded.json")

    def summary(line, period):
        row = lines[line][period]
        named = sorted(((o, v) for o, v in origins[line][period].items() if len(o) == 2), key=lambda kv: -kv[1][0])
        return {"kg": row["kg"], "eur": row["eur"], "eur_per_kg": row["eur"] / row["kg"], "china_mass": row["china_kg"] / row["kg"],
                "china_value": row["china_eur"] / row["eur"], "top": [(o, v[0] / row["kg"]) for o, v in named[:3]],
                "export_kg": row["export_kg"], "export_eur": row["export_eur"],
                "net_kg": row["kg"] - row["export_kg"] if row["export_kg"] is not None else None, "months": row["months"]}

    table = {}
    for line, _ in EU_LINES:
        period = "2026-01..09" if line in ("38011010", "38011090") else "2025"
        table[line] = summary(line, period)
    table["38011000_2026"] = None  # the old line has no 2026 months

    def share_of_members(line, period, flow="import"):
        rec = members[(line, period, flow)]
        total = sum(v[0] for v in rec.values())
        ranked = sorted(rec.items(), key=lambda kv: -kv[1][0])
        return total, [(m, v[0] / total, (v[2] / v[0]) if (flow == "import" and v[0]) else None, v[1] / v[0] if v[0] else 0) for m, v in ranked]

    importers = {k: share_of_members(*k) for k in (("25041000", "2025"), ("38011000", "2025"), ("38011010", "2026-01..09"),
                                                  ("38011090", "2026-01..09"), ("85451100", "2025"))}
    elec_exp_total, elec_exp = share_of_members("85451100", "2025", "export")

    # PRODCOM, EU-27 and member states with a published figure
    def pc(code, year):
        rec = prodcom[(code, year)]
        eu = rec["EU27"]
        q = lambda r: n(r["quantity_kg"]) if r["quantity_kg"] else None
        v = lambda r: n(r["value_eur"]) if r["value_eur"] else None
        published = sorted(((c, q(r), v(r)) for c, r in rec.items() if c != "EU27" and (q(r) or v(r))), key=lambda x: -(x[1] or 0))
        confidential = sorted(c for c, r in rec.items() if c != "EU27" and (r["quantity_flag"] == ":C" or r["value_flag"] == ":C"))
        return {"kg": q(eu), "kg_flag": eu["quantity_flag"], "kg_base": n(eu["quantity_base"]) if eu["quantity_base"] else None,
                "eur": v(eu), "eur_flag": eu["value_flag"], "eur_base": n(eu["value_base"]) if eu["value_base"] else None,
                "export_kg": n(eu["export_kg"]), "import_kg": n(eu["import_kg"]), "published": published, "confidential": confidential}

    prod = {"natural_2025": pc("08992310", "2025"), "natural_2024": pc("08992910", "2024"), "artificial_2025": pc("23991400", "2025"),
            "artificial_2024": pc("23991400", "2024"), "electrodes_2025": pc("27901330", "2025"),
            "electrodes_series": {y: pc("27901330", y)["kg"] for y in ("2019", "2020", "2021", "2022", "2023", "2024")}}
    prod["electrodes_series"]["2025"] = prod["electrodes_2025"]["kg"]
    prod["electrodes_exports"] = {y: pc("27901330", y)["export_kg"] for y in ("2019", "2020", "2021", "2022", "2023", "2024")}
    prod["electrodes_exports"]["2025"] = prod["electrodes_2025"]["export_kg"]

    # mine output in Europe, USGS 2026 edition (2025 estimates)
    rows25 = mine["2025"]["rows"]
    eu_mine = {"Germany": rows25["Germany"], "Austria": rows25["Austria"]}
    eu_mine_total = sum(eu_mine.values())

    # episode 1: China's licensing from 1 December 2023
    def window(line, origin, first, last):
        return sum(v.get(origin, (0, 0))[0] for m, v in monthly[line].items() if first <= m <= last)

    ep = {"art_after": window("38011000", "CN", "2023-12", "2024-05"), "art_before": window("38011000", "CN", "2022-12", "2023-05"),
          "nat_after": window("25041000", "CN", "2023-12", "2024-05"), "nat_before": window("25041000", "CN", "2022-12", "2023-05"),
          "nat_jan24": monthly["25041000"]["2024-01"]["CN"][0], "nat_mar24": monthly["25041000"]["2024-03"]["CN"][0]}
    ep["art_change"] = ep["art_after"] / ep["art_before"] - 1
    ep["nat_change"] = ep["nat_after"] / ep["nat_before"] - 1
    mw = defaultdict(lambda: [0, 0])
    for (line, month), rec in members_m.items():
        if line != "25041000":
            continue
        for m, (kg, ckg) in rec.items():
            if "2022-12" <= month <= "2023-05":
                mw[m][0] += ckg
            elif "2023-12" <= month <= "2024-05":
                mw[m][1] += ckg
    ep["members"] = sorted(((m, v[0], v[1]) for m, v in mw.items() if v[0] + v[1] >= 100000), key=lambda x: -x[2])
    jan = members_m[("25041000", "2024-01")]
    ep["jan24_members"] = sorted(((m, v[1]) for m, v in jan.items() if v[1] >= 200000), key=lambda x: -x[1])
    uv = {y: lines["38011000"][y]["china_eur"] / lines["38011000"][y]["china_kg"] for y in ("2022", "2023", "2024", "2025")}
    uv["2026-01..09"] = ((lines["38011010"]["2026-01..09"]["china_eur"] + lines["38011090"]["2026-01..09"]["china_eur"])
                         / (lines["38011010"]["2026-01..09"]["china_kg"] + lines["38011090"]["2026-01..09"]["china_kg"]))
    ep["china_artificial_eur_per_kg"] = uv
    flake_cn = {mo: v["CN"][0] for mo, v in monthly["25041000"].items()}
    post = [k for mo, k in flake_cn.items() if "2025-11" <= mo <= "2026-09"]
    pre = [k for mo, k in flake_cn.items() if "2025-01" <= mo <= "2025-10"]
    ep["post_range"], ep["pre_range"] = (min(post), max(post)), (min(pre), max(pre))

    # episode 2: Mozambique's flake to the EU
    mz = {y: origins["25041000"][y].get("MZ", (0, 0))[0] for y in ("2022", "2023", "2024", "2025")}
    mg = {y: origins["25041000"][y].get("MG", (0, 0))[0] for y in ("2022", "2023", "2024", "2025")}
    mz_zero = [m for m in sorted(monthly["25041000"]) if "2025-01" <= m <= "2025-12" and monthly["25041000"][m]["MZ"][0] == 0]
    moz = {"mz": mz, "mg": mg, "mz_zero_months": mz_zero, "total": {y: lines["25041000"][y]["kg"] for y in ("2022", "2023", "2024", "2025")}}

    # Modelled: graphite inside imported lithium-ion accumulators, one factor at a time
    acc = emb["accumulators_85076000"]["2025"]
    c = emb["content"]
    id3 = c["id3_teardown"]
    cell_kg = id3["energy_wh"] / id3["cell_wh_per_kg"]
    shares = {"low": c["greet2023_lfp"]["graphite_share"], "central": c["greet2023_nmc811"]["graphite_share"],
              "high": id3["anode_coating_g"] / 1000 / cell_kg}
    direct = lines["25041000"]["2025"]["kg"] + lines["38011000"]["2025"]["kg"]
    embedded = {"acc_kg": acc["kg"], "acc_china_kg": acc["china_kg"], "shares": shares, "cell_kg": cell_kg,
                "graphite_kg": {k: acc["kg"] * s for k, s in shares.items()}, "direct_kg": direct,
                "kg_per_kwh": {"nmc811": c["greet2023_nmc811"]["graphite_share"] * 1000 / c["greet2023_nmc811"]["wh_per_kg"],
                               "lfp": c["greet2023_lfp"]["graphite_share"] * 1000 / c["greet2023_lfp"]["wh_per_kg"]}}

    ps = plants["plants"]
    anode_operating_eu = [p for p in ps if p["stage"] == "processing and anode material" and p["group"] == "EU-27" and p["status"].startswith("operating")]
    E = {"table": table, "importers": importers, "electrode_exports": {"total_kg": elec_exp_total, "by_member": elec_exp},
         "prod": prod, "eu_mine": eu_mine, "eu_mine_total": eu_mine_total, "norway_mine": [mine["2024"]["rows"]["Norway"], rows25["Norway"]],
         "episode": ep, "mozambique": moz, "embedded": embedded, "plants": plants, "legal": legal, "monthly": monthly,
         "flake_2022_kg": lines["25041000"]["2022"]["kg"], "artificial_2022_kg": lines["38011000"]["2022"]["kg"],
         "artificial_2023_kg": lines["38011000"]["2023"]["kg"],
         "artificial_2019_china": lines["38011000"]["2019"]["china_kg"] / lines["38011000"]["2019"]["kg"], "anode_operating_eu": [p["operator"] for p in anode_operating_eu]}

    t = table
    nl = next(x for x in elec_exp if x[0] == "NL")
    es = next(x for x in elec_exp if x[0] == "ES")
    checks = [
        (t["38011000"]["kg"] == 116045989 and round(1000 * t["38011000"]["china_mass"]) == 701, "EU artificial graphite imports in 2025 are no longer 116,046 t, 70.1% Chinese (the battery study's figure)"),
        (t["25041000"]["kg"] == 65283849 and round(1000 * t["25041000"]["china_mass"]) == 339, "EU natural flake imports in 2025 are no longer 65,284 t, 33.9% Chinese (the battery study's figure)"),
        (round(t["38011010"]["kg"] / 1000) == 16630, "the low-ash powder line no longer holds 16,630 t in January to September 2026"),
        (t["38011010"]["china_mass"] > 0.96 and importers[("38011010", "2026-01..09")][1][0][0] == "PL" and importers[("38011010", "2026-01..09")][1][0][1] > 0.9,
         "low-ash artificial graphite powders are no longer over 96% Chinese and over 90% declared in Poland"),
        (E["flake_2022_kg"] > 1.8 * t["25041000"]["kg"], "EU flake imports in 2025 are no longer below 55% of 2022"),
        (t["85451100"]["export_kg"] > 4 * t["85451100"]["kg"], "EU exports of furnace electrodes are no longer more than four times its imports"),
        (t["85451100"]["export_eur"] > t["85451100"]["eur"], "EU exports of furnace electrodes are no longer above its imports by value"),
        (t["38011000"]["eur"] == max(t[c]["eur"] for c, _ in EU_LINES if t[c]["months"] == 12), "artificial graphite is no longer the graphite line of largest value"),
        (nl[1] > 0.6 and elec_exp_total and nl[3] < 1.0 and es[3] > 2.5 and t["85451100"]["export_kg"] - nl[1] * elec_exp_total > t["85451100"]["kg"],
         "the Netherlands' low-value electrode exports, or the rest of the EU's surplus on the line, have changed"),
        (prod["electrodes_2025"]["kg"] == 270000000 and prod["electrodes_2025"]["kg_flag"] == ":R" and prod["electrodes_2025"]["kg_base"] == 30000000,
         "PRODCOM furnace electrodes 2025 is no longer 270,000 t rounded to 30,000 t"),
        (prod["electrodes_series"]["2022"] < prod["electrodes_exports"]["2022"] and prod["electrodes_series"]["2023"] < prod["electrodes_exports"]["2023"],
         "PRODCOM electrode output is no longer below recorded exports in 2022 and 2023"),
        (prod["natural_2025"]["kg"] == 300000000 and prod["natural_2025"]["eur"] / prod["natural_2025"]["kg"] < 0.15 < t["25041000"]["eur_per_kg"],
         "PRODCOM natural graphite 2025 is no longer 300,000 t at under EUR 0.15 a kilogram"),
        (eu_mine_total < 1000 and E["norway_mine"][1] > 5 * eu_mine_total, "EU mine output is no longer under 1,000 t, or Norway's no longer five times it"),
        (prod["artificial_2025"]["kg"] == 90000000 and prod["artificial_2025"]["kg_base"] == 30000000, "PRODCOM artificial graphite 2025 is no longer 90,000 t rounded to 30,000 t"),
        (round(1000 * ep["art_change"]) == -223 and round(1000 * ep["nat_change"]) == 389 and round(ep["nat_jan24"] / 1000) == 6522,
         "the December 2023 to May 2024 windows no longer match the battery study (-22.3%, +38.9%, 6,522 t)"),
        (round(ep["nat_mar24"] / 1000) == 489, "Chinese flake in March 2024 is no longer 489 t"),
        (uv["2023"] > 5.5 and uv["2025"] < 3.1, "the unit value of Chinese artificial graphite no longer fell from over EUR 5.5 to under EUR 3.1 a kilogram"),
        (mz["2024"] > 6 * mz["2025"] and mg["2025"] > mz["2025"] and {"2025-03", "2025-04", "2025-05", "2025-06", "2025-07", "2025-08"} <= set(mz_zero),
         "Mozambique's flake to the EU no longer fell sixfold with no shipment from March to August 2025"),
        (embedded["graphite_kg"]["low"] > direct, "graphite inside imported accumulators (Modelled, low end) is no longer above direct imports"),
        (0.30 < shares["high"] < 0.33 and shares["low"] < shares["central"] < shares["high"], "the content shares have changed"),
        (sorted(E["anode_operating_eu"]) == ["Graphit Kropfmühl", "Hycamite (methane pyrolysis)", "Talga (qualification plant)"],
         "the operating EU entries at the processing and anode stage have changed; the text names three"),
        (plants["strategic_projects"]["eu_2025"]["graphite"] == 11 and plants["strategic_projects"]["eu_2026"]["graphite"] == 4, "the strategic-project counts have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("graphite page text no longer matches the European data: " + message)
    return E


def fr_check(ex, last, inputs):
    """Mozambique's recorded flake exports in the last trade year exceed the 2024 output in the 2026 USGS table."""
    return ex["by_year"][last]["flake_destinations"]["Mozambique"]["tonnes"] > inputs["mine_production"]["rows"]["Mozambique"][0]


def link(sources, key, label=None):
    s = sources[key]
    if not s.get("url"):
        return f'{escape(label or s["title"])}.'
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_monthly(E):
    """EU-27 monthly imports of natural graphite in powder or flakes from China, Madagascar and Mozambique."""
    m = E["monthly"]["25041000"]
    months = [k for k in sorted(m) if "2022-01" <= k <= "2026-09"]
    series = (("CN", "China", NAVY), ("MG", "Madagascar", TEAL), ("MZ", "Mozambique", AMBER))
    left, top, w, h = 46, 34, 520, 210
    ymax = 7000
    x = lambda i: left + w * i / (len(months) - 1)
    y = lambda kg: top + h - h * min(kg / 1000, ymax) / ymax
    parts = [f'<line x1="{left}" x2="{left + w}" y1="{top + h}" y2="{top + h}" stroke="{RULE}"/>']
    for v in range(0, ymax + 1, 1000):
        parts.append(f'<line x1="{left}" x2="{left + w}" y1="{y(v * 1000):.1f}" y2="{y(v * 1000):.1f}" stroke="{RULE}" stroke-width="0.6"/>'
                     f'<text x="{left - 6}" y="{y(v * 1000) + 4:.1f}" fill="{INK}" text-anchor="end">{v:,}</text>')
    for i, k in enumerate(months):
        if k.endswith("-01"):
            parts.append(f'<text x="{x(i):.1f}" y="{top + h + 16}" fill="{INK}" text-anchor="middle">{k[:4]}</text>')
    for k, label in (("2023-12", "Licensing applies, 1 Dec 2023"), ("2025-06", "Balama restart reported, June 2025")):
        i = months.index(k)
        parts.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{top - 4}" y2="{top + h}" stroke="{GREY}" stroke-dasharray="3 3"/>'
                     f'<text x="{x(i) + 3:.1f}" y="{top - 6}" fill="{INK}" font-size="11">{escape(label)}</text>')
    for iso, label, colour in series:
        pts = " ".join(f"{x(i):.1f},{y(m[k][iso][0]):.1f}" for i, k in enumerate(months))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="1.8"><title>{label}, tonnes a month</title></polyline>')
        for i, k in enumerate(months):
            parts.append(f'<circle cx="{x(i):.1f}" cy="{y(m[k][iso][0]):.1f}" r="2" fill="{colour}"><title>{label}, {k}: {tonnes(m[k][iso][0])} t</title></circle>')
    # last values, moved apart so that the labels do not overlap
    ends = sorted(((y(m[months[-1]][iso][0]) + 4, tonnes(m[months[-1]][iso][0]), colour) for iso, _, colour in series), key=lambda e: e[0])
    placed = []
    for ypos, text, colour in ends:
        if placed and ypos - placed[-1] < 13:
            ypos = placed[-1] + 13
        placed.append(ypos)
        parts.append(f'<text x="{left + w + 4}" y="{ypos:.1f}" fill="{colour}">{text}</text>')
    legend = "".join(f'<rect x="{left + 150 * j}" y="{top + h + 26}" width="10" height="10" fill="{c}"/><text x="{left + 150 * j + 14}" y="{top + h + 35}" fill="{INK}">{l}</text>'
                     for j, (_, l, c) in enumerate(series))
    return (f'<svg viewBox="0 0 620 {top + h + 44}" role="img" aria-label="EU monthly imports of natural graphite in powder or flakes from China, Madagascar and Mozambique, tonnes" '
            f'style="{FONT};font-size:12px">' + "".join(parts) + legend + "</svg>")


def render_europe(inputs, E):
    """Values for the European sections of the page."""
    t, imp, prod, ep, moz, emb = E["table"], E["importers"], E["prod"], E["episode"], E["mozambique"], E["embedded"]
    eq = inputs["europe_quotes"]
    q = lambda text: escape(text, quote=False)

    def origins_text(s):
        return ", ".join(f"{name(o)} {pct(v, 1)}" for o, v in s["top"])

    line_rows = []
    for code, label in EU_LINES:
        s = t[code]
        period = "Jan to Sep 2026" if s["months"] == 9 else "2025"
        line_rows.append(row(f"{label} ({cn(code)})", [period, tonnes(s["kg"]), eur_m(s["eur"]), f'{s["eur_per_kg"]:.2f}', pct(s["china_mass"], 1),
                                                       pct(s["china_value"], 1), origins_text(s), tonnes(s["export_kg"]) if s["export_kg"] is not None else "not yet annual"]))
    member_rows = []
    for (code, period), label in ((("25041000", "2025"), "Natural graphite in powder or flakes"), (("38011000", "2025"), "Artificial graphite"),
                                  (("38011010", "2026-01..09"), "Artificial graphite powders, ash 0.05% or less"),
                                  (("38011090", "2026-01..09"), "Artificial graphite, other"), (("85451100", "2025"), "Electrodes for electric furnaces")):
        total, ranked = imp[(code, period)]
        cells = "; ".join(f"{name(m)} {pct(s, 1)} (China {pct(c, 0)})" for m, s, c, _ in ranked[:4])
        member_rows.append(row(f"{label} ({cn(code)})", ["Jan to Sep 2026" if period != "2025" else "2025", tonnes(total), cells]))

    legal_rows = []
    finer = {"25041000": "US: 2504.10.1000 (crystalline flake) and 2504.10.5000; China: 2504101000, 2504109100 (control-list codes)",
             "38011000": "Split in the EU from 2026 (next two rows); US: 3801.10.5010 and .5090 from 1 January 2025; China: 3801100030 for high purity, strength and density",
             "38011010": "New on 1 January 2026", "38011090": "New on 1 January 2026",
             "85451100": "None found in the EU line; the WCO text is the same six-digit subheading"}
    for r in E["legal"]["eu"]:
        if r["code"] in ("25041000", "38011000", "38011010", "38011090", "38019000", "85451100"):
            legal_rows.append(f'<tr><th scope="row">{cn(r["code"])}</th><td>{escape(r["text"])}</td><td>{escape(r["holds"])}</td>'
                              f'<td>{escape(finer.get(r["code"], "No finer EU line"))}</td></tr>')

    def pc_row(label, code, p, year):
        kg = f'{tonnes(p["kg"])}' + (f' (rounded to {tonnes(p["kg_base"])})' if p["kg_flag"] == ":R" and p["kg_base"] else " (estimate)" if p["kg_flag"] == ":E" else "")
        eur = f'{eur_m(p["eur"])}' + (f' (rounded to {eur_m(p["eur_base"])})' if p["eur_flag"] == ":R" and p["eur_base"] else " (estimate)" if p["eur_flag"] == ":E" else "")
        pub = ", ".join(f'{name(c)} {tonnes(k) + " t" if k else "value only"}' for c, k, v in p["published"][:4]) or "none"
        return row(f"{label} ({code[:2]}.{code[2:4]}.{code[4:6]}.{code[6:]})", [year, kg, eur, pub, ", ".join(name(c) for c in p["confidential"]) or "none",
                                                                                 tonnes(p["import_kg"]), tonnes(p["export_kg"])])

    prodcom_rows = [pc_row("Natural graphite", "08992310", prod["natural_2025"], "2025"),
                    pc_row("Artificial graphite, colloidal graphite and preparations", "23991400", prod["artificial_2025"], "2025"),
                    pc_row("Carbon electrodes for furnaces", "27901330", prod["electrodes_2025"], "2025")]

    stage_names = {"mine": "Natural graphite mines", "processing and anode material": "Processing, spherical graphite and anode material",
                   "electrodes and specialty graphite": "Synthetic graphite, electrodes and specialty graphite"}
    plant_rows = []
    for stage, title in stage_names.items():
        for group in ("EU-27", "Norway and Switzerland"):
            ps = [p for p in E["plants"]["plants"] if p["stage"] == stage and p["group"] == group]
            if not ps:
                continue
            plant_rows.append(f'<tr><th scope="rowgroup" colspan="4" class="grp">{escape(title)}: {escape(group)}</th></tr>')
            for p in ps:
                plant_rows.append(f'<tr><th scope="row">{escape(p["operator"])}<br><span class="note">{escape(p["place"])}, {escape(p["country"])}</span></th>'
                                  f'<td>{escape(p["status"])} <span class="note">({escape(p["status_class"])}, {escape(str(p["status_date"]))})</span></td>'
                                  f'<td>{escape(p["capacity"] or "not published")}</td><td>{escape(p["output"] or "not published")}</td></tr>')

    c = inputs["controls"]["no39"]
    pr = inputs["processing"]
    practice = [
        ("Purity of spherical purified graphite", "99.95%", "USGS Minerals Yearbook 2022, definition", "official definition"),
        ("EU line for high-purity artificial graphite powders", "ash 0.05% or less", "Combined Nomenclature 2026", "legal threshold of a customs line"),
        ("China's licence threshold for artificial graphite", "purity above 99.9%, flexural strength above 30 MPa, density above 1.73 g/cm3", "Announcement 2023 No. 39", "legal threshold"),
        ("Flake per tonne of refined natural anode material", f"about {700 / 280:.1f} t (700 kt for 280 kt)", "IEA, 2025", "agency equivalence, not a plant yield"),
        ("Graphite in a car battery pack, by mass", f'{pct(emb["shares"]["low"], 1)} (LFP) to {pct(emb["shares"]["central"], 1)} (NMC811); {emb["kg_per_kwh"]["nmc811"]:.3f} to {emb["kg_per_kwh"]["lfp"]:.3f} kg per kWh',
         "Argonne GREET 2023, via the battery study", "design model, no factory scrap"),
        ("Anode coating in one measured car cell", f'{pct(emb["shares"]["high"], 1)} of cell mass (includes binder and conductive additive)', "Volkswagen ID.3 cell teardown, via the battery study", "measurement, one cell"),
        ("Time to qualify a new anode-material supplier", "“may take at least two to three years to obtain”", "US International Trade Commission, 2026, via the battery study", "official finding (United States)"),
        ("Utilisation of graphite electrode plants", "64% in the third quarter of 2026, 68% in the first nine months", "GrafTech, three plants of which two in the EU", "company statement"),
    ]
    practice_rows = [row(a, [b, cc, d], numeric=False) for a, b, cc, d in practice]

    ep_rows = [row(name(m), [tonnes(a), tonnes(b), (f"{b / a - 1:+.0%}" if a else "from zero")]) for m, a, b in ep["members"]]
    acc = emb["acc_kg"]
    g = emb["graphite_kg"]
    emb_rows = [
        row("Lithium-ion accumulators imported, 2025 (CN 8507 60 00)", [f"{tonnes(acc)} t", "official statistic, Comext (same figure as the battery study)"], numeric=False),
        row("Graphite share of mass, central: car pack, NMC811 (GREET 2023)", [pct(emb["shares"]["central"], 1), f'about {about(g["central"])} t of graphite'], numeric=False),
        row("Low: car pack, LFP (GREET 2023)", [pct(emb["shares"]["low"], 1), f'about {about(g["low"])} t'], numeric=False),
        row("High: anode coating of one measured cell (ID.3); a cell, not a pack", [pct(emb["shares"]["high"], 1), f'about {about(g["high"])} t'], numeric=False),
        row("For scale: direct imports of the two main graphite lines, 2025 (CN 2504 10 00 and 3801 10 00)", [f'{tonnes(emb["direct_kg"])} t', "official statistic"], numeric=False),
    ]

    nat25, nat24 = prod["natural_2025"], prod["natural_2024"]
    el, ex = prod["electrodes_2025"], E["electrode_exports"]
    nl = next(x for x in ex["by_member"] if x[0] == "NL")
    es = next(x for x in ex["by_member"] if x[0] == "ES")
    fr = next(x for x in ex["by_member"] if x[0] == "FR")
    art = prod["artificial_2025"]
    pub = dict((cc, (k, v)) for cc, k, v in art["published"])
    elpub = dict((cc, (k, v)) for cc, k, v in el["published"])
    no_series = [r for r in read_csv(DATA / "eu_lines.csv") if r["line"] == "25049000"]
    no23 = next(int(r["kg"]) for r in no_series if r["period"] == "2023")
    no_other_max = max(int(r["kg"]) for r in no_series if r["period"] not in ("2023",))
    no_row = next(r for r in read_csv(DATA / "eu_origins.csv") if r["line"] == "25049000" and r["period"] == "2023" and r["origin"] == "NO")
    no_origin23, no_eur23 = int(no_row["kg"]), int(no_row["eur"])
    pl_low = imp[("38011010", "2026-01..09")][1][0]
    sp = E["plants"]["strategic_projects"]
    vals = {
        "date_text": DATE_TEXT,
        "eu_line_rows": "\n".join(line_rows), "eu_member_rows": "\n".join(member_rows), "legal_rows": "\n".join(legal_rows),
        "prodcom_rows": "\n".join(prodcom_rows), "plant_rows": "\n".join(plant_rows), "practice_rows": "\n".join(practice_rows),
        "episode_rows": "\n".join(ep_rows), "embedded_rows": "\n".join(emb_rows), "chart_monthly": chart_monthly(E),
        "art_t": tonnes(t["38011000"]["kg"]), "art_cn": pct(t["38011000"]["china_mass"], 1), "art_cn_v": pct(t["38011000"]["china_value"], 1),
        "art_t22": tonnes(E["artificial_2022_kg"]), "art_t23": tonnes(E["artificial_2023_kg"]),
        "eu_fl_t": tonnes(t["25041000"]["kg"]), "eu_fl_cn": pct(t["25041000"]["china_mass"], 1), "fl_t22": tonnes(E["flake_2022_kg"]),
        "fl_top": origins_text(t["25041000"]), "art_top": origins_text(t["38011000"]),
        "low_t": tonnes(t["38011010"]["kg"]), "low_cn": pct(t["38011010"]["china_mass"], 1), "low_pl": pct(pl_low[1], 1),
        "low_uv": f'{t["38011010"]["eur_per_kg"]:.2f}', "oth_t": tonnes(t["38011090"]["kg"]), "oth_cn": pct(t["38011090"]["china_mass"], 1),
        "oth_uv": f'{t["38011090"]["eur_per_kg"]:.2f}',
        "el_imp": tonnes(t["85451100"]["kg"]), "el_exp": tonnes(t["85451100"]["export_kg"]), "eu_el_cn": pct(t["85451100"]["china_mass"], 1),
        "el_top": origins_text(t["85451100"]), "eu_el_nl": pct(nl[1], 1), "el_nl_uv": f"{nl[3]:.2f}", "el_es": pct(es[1], 1), "el_es_uv": f"{es[3]:.2f}",
        "el_fr_uv": f"{fr[3]:.2f}", "el_exp_rest": tonnes(t["85451100"]["export_kg"] - nl[1] * ex["total_kg"]),
        "el_prod": tonnes(el["kg"]), "el_prod_base": tonnes(el["kg_base"]), "el_prod_eur": eur_m(el["eur"]),
        "el_es_t": tonnes(elpub["ES"][0]), "el_fr_t": tonnes(elpub["FR"][0]), "el_sk_t": tonnes(elpub["SK"][0]),
        "el_conf": ", ".join(name(cc) for cc in el["confidential"]),
        "el_p22": tonnes(prod["electrodes_series"]["2022"]), "el_x22": tonnes(prod["electrodes_exports"]["2022"]),
        "el_p19": tonnes(prod["electrodes_series"]["2019"]), "el_p23": tonnes(prod["electrodes_series"]["2023"]),
        "paste_t": tonnes(t["38013000"]["kg"]), "paste_top": origins_text(t["38013000"]), "paste_exp": tonnes(t["38013000"]["export_kg"]),
        "prep_t": tonnes(t["38019000"]["kg"]), "prep_top": origins_text(t["38019000"]), "prep_uv": f'{t["38019000"]["eur_per_kg"]:.2f}',
        "oel_t": tonnes(t["85451900"]["kg"]), "oel_cn": pct(t["85451900"]["china_mass"], 1), "oel_uv": f'{t["85451900"]["eur_per_kg"]:.2f}',
        "art68_t": tonnes(t["68151900"]["kg"]), "art68_eur": eur_m(t["68151900"]["eur"]), "art68_cn": pct(t["68151900"]["china_mass"], 1),
        "art68_exp": tonnes(t["68151900"]["export_kg"]),
        "no23_t": tonnes(no23), "no23_no": tonnes(no_origin23), "no23_no_eur": f"{no_eur23:,}", "no_other_max": tonnes(no_other_max),
        "art_exp": tonnes(t["38011000"]["export_kg"]),
        "fl_exp": tonnes(t["25041000"]["export_kg"]), "fl_uv": f'{t["25041000"]["eur_per_kg"]:.2f}', "art_uv": f'{t["38011000"]["eur_per_kg"]:.2f}',
        "eu_mine_de": f'{E["eu_mine"]["Germany"]:,}', "eu_mine_at": f'{E["eu_mine"]["Austria"]:,}', "eu_mine_total": f'{E["eu_mine_total"]:,}',
        "no_mine24": f'{E["norway_mine"][0]:,}', "no_mine25": f'{E["norway_mine"][1]:,}',
        "nat_prod": tonnes(nat25["kg"]), "nat_prod_base": tonnes(nat25["kg_base"]), "nat_prod_eur": eur_m(nat25["eur"]),
        "nat_prod_uv": f'{nat25["eur"] / nat25["kg"]:.2f}', "nat_prod24": tonnes(nat24["kg"]),
        "nat_conf": ", ".join(name(cc) for cc in nat25["confidential"]),
        "nat_pub": "; ".join(f'{name(cc)} {tonnes(k)} t' for cc, k, v in nat25["published"] if k),
        "art_prod": tonnes(art["kg"]), "art_prod_base": tonnes(art["kg_base"]), "art_prod_eur": eur_m(art["eur"]),
        "art_de_t": tonnes(pub["DE"][0]), "art_de_eur": eur_m(pub["DE"][1]), "art_de_uv": f'{pub["DE"][1] / pub["DE"][0]:.0f}',
        "art_pl_t": tonnes(pub["PL"][0]), "art_es_t": tonnes(pub["ES"][0]), "art_conf": ", ".join(name(cc) for cc in art["confidential"]),
        "sp25": sp["eu_2025"]["graphite"], "sp25_total": sp["eu_2025"]["total"], "sp26": sp["eu_2026"]["graphite"], "sp26_total": sp["eu_2026"]["total"],
        "q_sp25": q(sp["eu_2025"]["quote"]), "q_sp26": q(sp["eu_2026"]["quote"]),
        "ep_art": f'{-ep["art_change"]:.1%}', "ep_nat": f'{ep["nat_change"]:.1%}', "ep_jan": tonnes(ep["nat_jan24"]), "ep_mar": tonnes(ep["nat_mar24"]),
        "ep_art_a": tonnes(ep["art_after"]), "ep_art_b": tonnes(ep["art_before"]), "ep_nat_a": tonnes(ep["nat_after"]), "ep_nat_b": tonnes(ep["nat_before"]),
        "ep_jan_members": ", ".join(f"{name(m)} {tonnes(k)} t" for m, k in ep["jan24_members"]),
        "uv23": f'{ep["china_artificial_eur_per_kg"]["2023"]:.2f}', "uv22": f'{ep["china_artificial_eur_per_kg"]["2022"]:.2f}',
        "uv25": f'{ep["china_artificial_eur_per_kg"]["2025"]:.2f}', "uv26": f'{ep["china_artificial_eur_per_kg"]["2026-01..09"]:.2f}',
        "mz24": tonnes(moz["mz"]["2024"]), "mz25": tonnes(moz["mz"]["2025"]), "mz22": tonnes(moz["mz"]["2022"]), "eu_mg25": tonnes(moz["mg"]["2025"]),
        "eu_mg24": tonnes(moz["mg"]["2024"]), "fl_t24": tonnes(moz["total"]["2024"]),
        "acc_t": tonnes(acc), "acc_cn": pct(emb["acc_china_kg"] / acc, 1), "g_low": about(g["low"]), "g_mid": about(g["central"]), "g_high": about(g["high"]),
        "direct_t": tonnes(emb["direct_kg"]), "cell_g": f'{emb["cell_kg"] * 1000:,.0f}',
        "q_iea26_mine": q(eq["iea26_mine_share"]), "q_iea26_balama": q(eq["iea26_balama"]), "q_iea26_restr": q(eq["iea26_restrictions"]),
        "q_iea26_scaled": q(eq["iea26_scaled_back"]), "q_iea26_prices": q(eq["iea26_prices"]), "q_iea26_over": q(eq["iea26_oversupply"]),
        "q_iea26_equip": q(eq["iea26_equipment"]), "q_iea26_susp": q(eq["iea26_suspended"]),
        "q_us_lines": q(E["legal"]["us"]["quote_lines"]), "q_us_split": q(E["legal"]["us"]["quote_split"]), "q_us_mixed": q(E["legal"]["us"]["quote_mixed"]),
        "q_us_surface": q(E["legal"]["us"]["quote_surface"]),
        "art_cn19": pct(E["artificial_2019_china"], 1), "nat_fr": tonnes(dict((cc, k) for cc, k, v in nat25["published"])["FR"]),
        "post_min": tonnes(ep["post_range"][0]), "post_max": tonnes(ep["post_range"][1]),
        "pre_min": tonnes(ep["pre_range"][0]), "pre_max": tonnes(ep["pre_range"][1]),
    }
    return vals


def chart_china(trade):
    """Share of each market's imports bought from China, natural flake and synthetic graphite, last year."""
    left, plot, bar, gap, step, head = 118, 300, 12, 2, 32, 26
    body, y = [], 4
    body.append(f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{y + 9}" fill="{INK}">Natural, powder or flakes (250410)</text>'
                f'<rect x="{left + 230}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 244}" y="{y + 9}" fill="{INK}">Artificial (380110)</text>')
    y += head
    for market in MARKETS[:-1]:
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
        for i, (key, colour) in enumerate((("flake", NAVY), ("synthetic", TEAL))):
            v = trade[key]["markets"][market]["from_china"] or 0.0
            w = max(v * plot, 1.0)
            yy = y + i * (bar + gap)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(market)}: {share(v)} of '
                        f'{escape(trade[key]["label"].lower())} imports from China</title></rect>'
                        f'<text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{share(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Share of each market\'s graphite imports bought from China, by weight" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="{head}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def deck(r):
    m24, fl, sy = r["mine"]["2024"], r["trade_by_weight"]["flake"], r["trade_by_weight"]["synthetic"]
    lo = min(sy["markets"][m]["from_china"] for m in ("Japan", "South Korea", "India"))
    return (f'On USGS figures, {pct(m24["share"]["China"])} of the natural graphite mined in 2024 came from China, and the IEA puts China’s share of battery-grade '
            f'graphite production in 2024 above 95%. By weight, China sold {pct(fl["leader_share"])} of the natural flake traded in {r["trade_year"]} and '
            f'{pct(sy["leader_share"])} of the synthetic graphite, up from {pct(sy["china_share_by_year"][str(r["base_year"])])} in {r["base_year"]}; '
            f'Japan, South Korea and India bought {pct(lo)} or more of their synthetic graphite imports from China.')


def render(inputs, r, E=None):
    if E is None:
        E = evaluate_europe(inputs, r["mine"])
    src = inputs["sources"]
    mine, rev, bt, bgs, trade, fr, study = r["mine"], r["revision"], r["by_type_2022"], r["bgs_2024"], r["trade_by_weight"], r["flake_routes"], r["controls_study"]
    pr, ctl, us, eun, ce = inputs["processing"], inputs["controls"], inputs["united_states"], inputs["european_union"], inputs["china_exports_2024_usgs"]
    last, base = r["trade_year"], r["base_year"]

    def q(text):
        return escape(text, quote=False)

    m24, m25 = mine["2024"], mine["2025"]
    bgs_rows = inputs["mine_production_bgs"]["rows"]
    mine_rows = []
    for c in ("China", "Madagascar", "Tanzania", "Mozambique", "Brazil", "Russia", "India", "Canada"):
        bv = bgs_rows.get(c)
        mine_rows.append(row(c, [f'{m24["rows"][c]:,}', pct(m24["rows"][c] / m24["world"]), f'{m25["rows"][c]:,}', pct(m25["rows"][c] / m25["world"]),
                                 f'{bv:,}' if bv is not None else "—"]))
    mine_rows.append(row("World", [f'{m24["world"]:,}', "100%", f'{m25["world"]:,}', "100%", f'{bgs["total"]:,}']))

    fl, sy, el, no, pp = (trade[k] for k in ("flake", "synthetic", "electrodes", "natural_other", "preparations"))
    stage_rows = "\n".join([
        row("Natural graphite, mine output", ["2024", pct(m24["share"]["China"]), "tonnes, share of the USGS world total", "USGS, 2026 edition"], numeric=False),
        row("Natural graphite, mine output", ["2025", f'{pct(m25["share"]["China"])} (82% in the USGS text)', "tonnes, estimate", "USGS, 2026 edition"], numeric=False),
        row("Crystalline flake, mine output", ["2022", pct(bt["flake"]), "tonnes, share of world flake", "USGS Minerals Yearbook 2022"], numeric=False),
        row("Synthetic graphite, all grades", ["2022", "66%", "production, consultancy estimate", "USGS yearbook, citing Benchmark"], numeric=False),
        row("Synthetic graphite", ["2024", "“nearly all”", "production, no figure", "IEA, 2025"], numeric=False),
        row("Spherical purified graphite", ["2022", "“nearly 100%”", "production, consultancy estimate", "USGS yearbook, citing Benchmark"], numeric=False),
        row("Battery-grade graphite (spherical and synthetic)", ["2024", "over 95%", "production, by location and by ownership", "IEA, 2025"], numeric=False),
        row("Anode active material for electric-car batteries", ["2025", "more than 90%", "production", "IEA, 2026"], numeric=False),
        row("Exports, natural graphite in powder or flakes (250410)", [str(last), pct(fl["leader_share"]), "customs net weight", "CEPII BACI"], numeric=False),
        row("Exports, artificial graphite (380110)", [str(last), pct(sy["leader_share"]), "customs net weight", "CEPII BACI"], numeric=False),
    ])

    def cell(t, market):
        m = t["markets"][market]
        if m["from_world_leader"] is None:
            return "own exporter"
        if m["tonnes"] < SMALL:
            return f'under {SMALL} t'
        text = share(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {share(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{trade[k]["label"]} ({", ".join(trade[k]["codes"])})', [f'{trade[k]["world_tonnes"]:,}', f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [cell(trade[k], m) for m in MARKETS]) for k in PRODUCTS]
    china_rows = [row(f'{trade[k]["label"]} ({", ".join(trade[k]["codes"])})', [pct(trade[k]["china_share_by_year"][str(y)]) for y in r["years"]])
                  for k in ("flake", "synthetic", "preparations", "electrodes")]
    item_rows = "\n".join(f'<tr><td lang="zh">{escape(z)}</td><td>{escape(e)}</td></tr>' for z, e in (
        (ctl["no39"]["item1_quote"], ctl["no39"]["item1_en"]), (ctl["no39"]["item2_quote"], ctl["no39"]["item2_en"])))
    no58_rows = "\n".join(f'<tr><td lang="zh">{escape(it["zh"])}</td><td>{escape(it["en"])}</td></tr>' for it in ctl["no58"]["items"])

    tr = load(TRADE)
    tyear = tr["years"][-1]
    noisy = r["natural_other_tonnes"]
    fmt = {"t21": f'{noisy["2021"]:,.0f}', "t22": f'{noisy["2022"]:,.0f}'}
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code].format(**fmt))
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ust = us["import_sources_2021_2024"]
    values = {
        "title": escape(TITLE), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": last, "base_year": base,
        "mine_rows": "\n".join(mine_rows), "stage_rows": stage_rows, "exposure_rows": "\n".join(exposure_rows), "china_rows": "\n".join(china_rows),
        "item_rows": item_rows, "no58_rows": no58_rows, "chart_china": chart_china(trade),
        "cn24": pct(m24["share"]["China"]), "cn25": pct(m25["share"]["China"]), "cn25_rows": pct(m25["china_share_of_row_sum"]),
        "cn24_t": f'{m24["rows"]["China"] / 1e6:.2f}', "w24_t": f'{m24["world"] / 1e6:.2f}', "cn25_t": f'{m25["rows"]["China"] / 1e6:.1f}',
        "w25_t": f'{m25["world"] / 1e6:.1f}', "w25_rows": f'{m25["row_sum"] / 1e6:.2f}',
        "mg24": pct(m24["share"]["Madagascar"]), "mg25": pct(m25["share"]["Madagascar"]), "tz25": pct(m25["share"]["Tanzania"]),
        "tz24_t": f'{m24["rows"]["Tanzania"]:,}', "tz25_t": f'{m25["rows"]["Tanzania"]:,}',
        "q_text82": q(inputs["mine_production"]["china_text_quote"]), "q_flake": q(inputs["mine_production"]["flake_quote"]), "q_mozambique": q(inputs["mine_production"]["mozambique_quote"]),
        "q_rev": q(inputs["mine_production"]["revision_quote"]), "q_text78": q(inputs["mine_production_mcs2025"]["china_text_quote"]),
        "q_type": q(inputs["mine_production_mcs2025"]["china_type_quote"]),
        "rev_mz_old": f'{rev["Mozambique"][0]:,}', "rev_mz_new": f'{rev["Mozambique"][1]:,}', "rev_w_old": f'{rev["World"][0] / 1e6:.2f}',
        "rev_w_new": f'{rev["World"][1] / 1e6:.2f}', "rev_cn_old": pct(rev["china_share_2024"][0]), "rev_br_old": f'{rev["Brazil"][0]:,}', "rev_br_new": f'{rev["Brazil"][1]:,}',
        "flake22": pct(bt["flake"]), "amor22": pct(bt["amorphous"]), "tot22": pct(bt["total"]), "flake_world22": pct(bt["flake_share_of_world"]),
        "bgs_cn": pct(bgs["china"]), "bgs_fr": f'{bgs["france_t"]:,}', "bgs_in": f'{bgs["india_t"]:,}', "in24_t": f'{m24["rows"]["India"]:,}',
        "bgs_total": f'{bgs["total"] / 1e6:.2f}',
        "q_spg_def": q(pr["spg_definition_quote"]), "q_spg22": q(pr["spg_china_2022_quote"]), "q_syn22": q(pr["synthetic_china_2022_quote"]),
        "q_coat": q(pr["coating_quote"]), "q_outside": q(pr["outside_china_2022_quote"]), "q_electrode": q(pr["electrode_quote"]),
        "q_enduse": q(pr["world_end_use_2022_quote"]), "spg_x22": f'{pr["china_exports_2022_t"]["spg"]:,}', "anode_x22": f'{pr["china_exports_2022_t"]["synthetic_anode_material"]:,}',
        "q_iea95": q(pr["iea_battery_grade_quote"]), "q_iea_sph": q(pr["iea_spherodisation_quote"]), "q_iea_synctl": q(pr["iea_synthetic_control_quote"]),
        "q_iea_syn": q(pr["iea_synthetic_total_quote"]), "q_iea_synanode": q(pr["iea_synthetic_anode_quote"]), "q_iea_natanode": q(pr["iea_natural_anode_quote"]),
        "q_iea_sph24": q(pr["iea_spherical_2024_quote"]), "q_iea_flake": q(pr["iea_flake_quote"]), "q_iea_cons": q(pr["iea_consumption_quote"]),
        "q_aam": q(pr["iea_aam_2025_quote"]), "q_spg25": q(pr["usgs_spg_2025_quote"]), "q_spg_rec": q(pr["usgs_spg_recipients_quote"]),
        "q_indonesia": q(pr["usgs_indonesia_quote"]), "q_elsewhere": q(pr["usgs_elsewhere_quote"]), "q_us_spg": q(pr["usgs_us_spg_quote"]),
        "q_subst": q(pr["usgs_substitute_quote"]),
        "q_ce_flake": q(ce["flake_quote"]), "q_ce_early": q(ce["early_quote"]), "q_ce_lic": q(ce["licensing_quote"]), "q_ce_sph": q(ce["spherical_quote"]),
        "fl_t": f'{fl["world_tonnes"]:,}', "fl_cn": pct(fl["leader_share"]), "fl_mz": pct(dict(fl["top_exporters"])["Mozambique"]),
        "fl_mg": pct(dict(fl["top_exporters"])["Madagascar"]), "fl_cn_base": pct(fl["china_share_by_year"][str(base)]),
        "fl_kr": share(fl["markets"]["South Korea"]["from_china"]), "fl_jp": pct(fl["markets"]["Japan"]["from_china"]),
        "fl_us": pct(fl["markets"]["United States"]["from_china"]), "fl_eu": pct(fl["markets"]["European Union"]["from_china"]),
        "fl_in": pct(fl["markets"]["India"]["from_china"]), "fl_in_mg": pct(fl["markets"]["India"]["suppliers"]["Madagascar"]),
        "fl_in_mz": pct(fl["markets"]["India"]["suppliers"]["Mozambique"]), "fl_eu_mz": pct(fl["markets"]["European Union"]["suppliers"]["Mozambique"]),
        "fl_eu_mg": pct(fl["markets"]["European Union"]["suppliers"]["Madagascar"]), "fl_us_ca": pct(fl["markets"]["United States"]["suppliers"]["Canada"]),
        "fl_cn_imp_share": pct(fl["markets"]["China"]["tonnes"] / fl["world_tonnes"]),
        "uae23": pct(fr["uae_2023"]),
        "sy_t": f'{sy["world_tonnes"]:,}', "sy_cn": pct(sy["leader_share"]), "sy_cn_base": pct(sy["china_share_by_year"][str(base)]),
        "sy_cn_22": pct(sy["china_share_by_year"]["2022"]), "sy_cn_23": pct(sy["china_share_by_year"]["2023"]),
        "sy_jp": pct(sy["markets"]["Japan"]["from_china"]), "sy_kr": pct(sy["markets"]["South Korea"]["from_china"]), "sy_in": pct(sy["markets"]["India"]["from_china"]),
        "sy_us": pct(sy["markets"]["United States"]["from_china"]), "sy_eu": pct(sy["markets"]["European Union"]["from_china"]),
        "sy_2": f'{sy["top_exporters"][1][0]} ({pct(sy["top_exporters"][1][1])})', "sy_3": f'{sy["top_exporters"][2][0]} ({pct(sy["top_exporters"][2][1])})',
        "sy_cn_x_base": f'{r["china_synthetic_exports_t"][0]:,}', "sy_cn_x": f'{r["china_synthetic_exports_t"][1]:,}',
        "sy_dest": ", ".join(f"{n} {pct(s)}" for n, s in r["china_synthetic_destinations"]),
        "el_t": f'{el["world_tonnes"]:,}', "el_cn": pct(el["leader_share"]), "el_nl": pct(dict(el["top_exporters"])["Netherlands"]),
        "el_is": pct(dict(el["top_importers"])["Iceland"]), "el_us_in": pct(el["markets"]["United States"]["suppliers"]["India"]),
        "pp_cn": pct(pp["leader_share"]), "pp_jp": pct(pp["markets"]["Japan"]["from_china"]),
        "no_t": f'{no["world_tonnes"]:,}', "no_t21": f'{noisy["2021"]:,.0f}', "no_t22": f'{noisy["2022"]:,.0f}', "no_cn": pct(no["leader_share"]),
        "no_tz": pct(dict(no["top_exporters"])["Tanzania"]), "no_cn_tz": pct(no["markets"]["China"]["suppliers"]["Tanzania"]),
        "mz_cn_base": pct(fr["mozambique_to_china"][0]), "mz_cn": pct(fr["mozambique_to_china"][1]), "mz_t_base": f'{fr["mozambique_t"][0]:,}', "mz_t": f'{fr["mozambique_t"][1]:,}',
        "mg_cn_base": pct(fr["madagascar_to_china"][0]), "mg_cn": pct(fr["madagascar_to_china"][1]),
        "mz_top": ", ".join(f"{n} {pct(s)}" for n, s in fr["mozambique_top"]),
        "cn_imp_base": f'{fr["china_imports_t"][0]:,}', "cn_imp": f'{fr["china_imports_t"][1]:,}',
        "cn_sup": ", ".join(f"{n} {pct(s)}" for n, s in fr["china_suppliers"]),
        "cn_exp_base": f'{fr["china_exports_t"][0]:,}', "cn_exp": f'{fr["china_exports_t"][1]:,}',
        "cn_dest": ", ".join(f"{n} {pct(s)}" for n, s in fr["china_destinations"]),
        "q39_pre": q(ctl["no39"]["preamble_quote"]), "q39_pre_en": q(ctl["no39"]["preamble_en"]), "q39_c2": q(ctl["no39"]["clause2_quote"]),
        "q39_c2_en": q(ctl["no39"]["clause2_en"]), "q39_force": q(ctl["no39"]["in_force_quote"]), "q39_force_en": q(ctl["no39"]["in_force_en"]),
        "q46": q(ctl["no46"]["clause2_graphite_quote"]), "q46_en": q(ctl["no46"]["clause2_graphite_en"]),
        "q72": q(ctl["no72"]["quote"]), "q72_en": q(ctl["no72"]["en"]), "q59": q(ctl["no59"]["quote"]), "q59_en": q(ctl["no59"]["en"]),
        "q58_force": q(ctl["no58"]["in_force_quote"]), "q58_force_en": q(ctl["no58"]["in_force_en"]),
        "q70": q(ctl["no70"]["quote"]), "q70_en": q(ctl["no70"]["en"]), "q2658": q(ctl["no2658"]["quote"]), "q2658_en": q(ctl["no2658"]["en"]),
        "q_permits": q(ctl["iea_permits_quote"]),
        "ec_pre": f'{study["china_t_month"][0]:,.0f}', "ec_post": f'{study["china_t_month"][1]:,.0f}', "ec_share": pct(study["china_share_eu_imports_pre"]),
        "ec_bgs": pct(study["china_share_bgs"]), "ec_wmd": pct(study["china_share_wmd"]), "ec_uv": f'{study["unit_value_multiple"]:.2f}',
        "ec_oth_pre": f'{study["others_t_month"][0]:,.0f}', "ec_oth_post": f'{study["others_t_month"][1]:,.0f}',
        "us_imp24": f'{us["imports_t"]["2024"]:,}', "us_imp25": f'{us["imports_t"]["2025"]:,}', "us_ac25": f'{us["apparent_consumption_t"]["2025"]:,}',
        "us_flake": pct(us["import_mix_2025"]["flake and high-purity"], 1), "us_amor": pct(us["import_mix_2025"]["amorphous"], 1),
        "us_src": ", ".join(f"{c} {pct(v)}" for c, v in ust.items() if c != "Other"), "us_other": pct(ust["Other"]),
        "q_us_anode": q(us["anode_imports_quote"]), "q_us_anode_src": q(us["anode_sources_quote"]), "q_duties": q(us["duties_quote"]),
        "q_tariff": q(us["tariff_quote"]), "q_us_use": q(us["end_use_2022_quote"]), "q_us_syn": q(us["synthetic_use_2022_quote"]),
        "q_hp": q(us["high_purity_quote"]), "us_syn22": f'{us["synthetic_production_2022_t"]:,}', "us_synimp22": f'{us["synthetic_imports_2022_t"]:,}',
        "us_el22": f'{us["electrode_imports_2022_t"]:,}', "us_el_src": ", ".join(f"{c} {pct(v)}" for c, v in us["electrode_sources_2022"].items()),
        "eu_gl": ", ".join(f"{c} {pct(v)}" for c, v in eun["global_supply"].items()), "eu_src": ", ".join(f"{c} {pct(v)}" for c, v in eun["eu_sourcing"].items()),
        "eu_ir": pct(eun["import_reliance"]), "eu_eol": pct(eun["eol_rir"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join((f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' if s.get("url")
                                 else f'    <li>{escape(s["title"])} · {escape(s["vintage"])}</li>') for s in src.values()),
    }
    values.update(render_europe(inputs, E))
    labels = {"mcs2026": "USGS, graphite, 2026 edition", "mcs2025": "USGS, graphite, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, graphite",
              "bgs": "British Geological Survey", "iea_gcmo2025": "IEA, Global Critical Minerals Outlook 2025", "iea_gevo2026": "IEA, Global EV Outlook 2026",
              "ec2023": "European Commission, 2023", "mofcom39": "Announcement 2023 No. 39", "mofcom46": "Announcement 2024 No. 46",
              "mofcom72": "Announcement 2025 No. 72", "mofcom59": "Announcement 2026 No. 59", "mofcom58": "Announcement 2025 No. 58",
              "mofcom70": "Announcement 2025 No. 70", "mofcom2658": "Announcement 2026 No. 58", "wco_ch25": "WCO, HS 2017, Chapter 25",
              "wco_ch38": "WCO, HS 2017, Chapter 38", "wco_ch85": "WCO, HS 2017, Chapter 85", "baci": "CEPII BACI V202601",
              "comext": "Eurostat Comext", "prodcom": "Eurostat PRODCOM", "cn_file": "Combined Nomenclature", "wco2022": "WCO, HS 2022",
              "usitc_aam": "US International Trade Commission, Publication 5719", "iea_gcmo2026": "IEA, Global Critical Minerals Outlook 2026",
              "usgs_myb_norway": "USGS Minerals Yearbook 2024, Norway", "sgu_2024": "Geological Survey of Sweden, 2024",
              "sgl_2025": "SGL Carbon, Annual Report 2025", "graftech_q3": "GrafTech, third quarter 2026", "jde_tokai": "Le Journal des Entreprises, March 2025",
              "ec_c2025_1904": "Commission Decision C(2025) 1904", "ec_ip_25_864": "Commission press release, 25 March 2025",
              "ec_ip_26_2113": "Commission press release, 9 October 2026", "ely_shanshan": "Finnish ELY Centre, 30 June 2025",
              "yicai_putailai": "Yicai Global, December 2024", "vianode_2024": "Vianode, 15 October 2024", "talga_hanwa": "Talga, 2026",
              "battery_study": "battery-chain study"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    E = evaluate_europe(inputs, results["mine"])
    results["europe"] = {k: E[k] for k in ("table", "prod", "eu_mine", "eu_mine_total", "norway_mine", "episode", "mozambique", "embedded",
                                           "electrode_exports", "anode_operating_eu")}
    results["europe"]["importers"] = {f"{k[0]} {k[1]}": v for k, v in E["importers"].items()}
    m24, sy, fl = results["mine"]["2024"], results["trade_by_weight"]["synthetic"], results["trade_by_weight"]["flake"]
    data = {
        "title": "Graphite chain", "h1": TITLE, "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Battery anode", "stage": "Spherical and synthetic anode material", "mechanism": "capability",
            "physics": ("Anode material is made by rounding, purifying and coating natural flake, or by graphitising petroleum coke into synthetic graphite. "
                        "The IEA names spherodisation as the most concentrated step and puts over 95% of battery-grade graphite in China"),
            "holder": "China",
            "share": (f'over 95% of battery-grade graphite (2024, IEA); {pct(m24["share"]["China"])} of natural graphite mine output (2024, USGS); '
                      f'{pct(sy["leader_share"])} of artificial-graphite and {pct(fl["leader_share"])} of natural-flake exports by weight ({results["trade_year"]}, BACI)'),
            "control": "Export licences from 1 Dec 2023 (natural flake, spherical graphite, high-grade synthetic); anode-material controls of Oct 2025 suspended to 10 Jan 2027",
            # "estimate" until the source ledger carries the quoted rows; the basis note gives them
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results, E), encoding="utf-8", newline="\n")
    print("wrote graphite_chain.json and graphite-chain.html: China %s of natural graphite mined (2024), %s of flake and %s of synthetic exports (%d)"
          % (pct(m24["share"]["China"]), pct(fl["leader_share"]), pct(sy["leader_share"]), results["trade_year"]))


if __name__ == "__main__":
    build()
