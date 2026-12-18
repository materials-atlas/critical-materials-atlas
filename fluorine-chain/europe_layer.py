"""European layer of the fluorine note: EU imports and output, customs lines, content, goods, plants, sourcing links.

Imported by record_fluorine.py; running this file on its own only prints the headline figures. Reads files in the
repository only: this study's data/ folder (written by pull_fluorine_tables.py and transcribed by hand) and two
sister studies' derived tables for series they hold (battery-chain: lithium-ion batteries; aluminium-chain:
unwrought aluminium). Every sentence that carries a number is checked here and the build stops with a plain
message when the data no longer match it.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
ROOT = HERE.parent
LAST = "2026-01..09"
YEAR = "2025"
FIRST = "2019"
NAMES = {"MX": "Mexico", "ZA": "South Africa", "CN": "China", "VN": "Vietnam", "MA": "Morocco", "MN": "Mongolia", "CA": "Canada",
         "AU": "Australia", "TR": "Turkey", "PK": "Pakistan", "GB": "United Kingdom", "US": "United States", "SG": "Singapore",
         "TW": "Taiwan", "JP": "Japan", "IN": "India", "RU": "Russia", "BR": "Brazil", "BH": "Bahrain", "NO": "Norway",
         "TN": "Tunisia", "XS": "Serbia", "IS": "Iceland", "CH": "Switzerland", "KR": "South Korea", "TH": "Thailand",
         "ZM": "Zambia", "AE": "United Arab Emirates", "MZ": "Mozambique", "QZ": "not specified", "JO": "Jordan",
         "IT": "Italy", "DE": "Germany", "NL": "Netherlands", "ES": "Spain", "FR": "France", "BE": "Belgium", "PL": "Poland",
         "FI": "Finland", "SE": "Sweden", "CZ": "Czechia", "LT": "Lithuania", "SK": "Slovakia", "HU": "Hungary", "DK": "Denmark",
         "other": "other origins"}
LINES = [  # line, label, compound for content, PRODCOM code(s) and unit note
    ("25292200", "Fluorspar, more than 97% calcium fluoride (acid grade)", ["08911912", "08910912"]),
    ("25292100", "Fluorspar, 97% or less calcium fluoride", []),
    ("28111100", "Hydrogen fluoride", ["20132473"]),
    ("28261200", "Aluminium fluoride", []),
    ("28263000", "Synthetic cryolite", []),
    ("28269080", "Complex fluorine salts, other, including LiPF6", ["20133115"]),
    ("39046100", "Polytetrafluoroethylene (PTFE)", []),
    ("39046920", "Fluoroelastomers (FKM)", []),
    ("39046980", "Other fluoropolymers, including PVDF", []),
]
LABEL = {l: n for l, n, _ in LINES}
CN8 = {l: f"{l[:4]} {l[4:6]} {l[6:]}" for l, _, _ in LINES}


def n0(x):
    return f"{round(x):,}"


def pc(x, places=0):
    return f"{100 * x:.{places}f}%"


def kt(x):
    return f"{x / 1e6:,.1f}"


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def check(cond, msg):
    if not cond:
        raise SystemExit("fluorine Europe section no longer matches the data: " + msg)


def fraction(inputs, compound):
    w, c = inputs["atomic_weights"], inputs["compounds"][compound]["atoms"]
    total = sum(w[a] * k for a, k in c.items())
    return w["F"] * c["F"] / total


def evaluate(world):
    inputs = json.loads((DATA / "europe_inputs.json").read_text(encoding="utf-8"))
    links = json.loads((DATA / "sourcing_links.json").read_text(encoding="utf-8"))
    origin = defaultdict(dict)
    for r in read_csv(DATA / "eu_imports_by_origin.csv"):
        origin[(r["line"], r["period"])][r["origin"]] = (int(r["kg"]), int(r["eur"]))
    totals = {(r["line"], r["period"]): {k: int(v) for k, v in r.items() if k not in ("line", "period")}
              for r in read_csv(DATA / "eu_totals.csv")}
    importer = defaultdict(dict)
    for r in read_csv(DATA / "eu_imports_by_importer.csv"):
        importer[(r["line"], r["period"])][r["importer"]] = int(r["kg"])
    monthly = read_csv(DATA / "eu_monthly_by_origin.csv")
    acid_member = read_csv(DATA / "eu_acidspar_monthly_by_importer.csv")
    prodcom = read_csv(DATA / "prodcom.csv")
    res = {"inputs": inputs}

    # origin totals equal the line totals
    for (line, p), d in origin.items():
        t = totals[(line, p)]
        check(sum(v[0] for v in d.values()) == t["import_kg"], f"{line} {p}: origins do not add to the total")

    # 1. imports by line: shares, leading origin, China, exports, value per kg
    lines = {}
    for line, label, _ in LINES:
        row = {}
        for p in (FIRST, "2024", YEAR, LAST):
            d = origin.get((line, p), {})
            kg = sum(v[0] for v in d.values())
            eur = sum(v[1] for v in d.values())
            lead = max(d.items(), key=lambda x: x[1][0]) if d else ("", (0, 0))
            cn = d.get("CN", (0, 0))
            t = totals.get((line, p), {})
            row[p] = {"kg": kg, "eur": eur, "lead": lead[0], "lead_share": lead[1][0] / kg if kg else 0,
                      "cn_share": cn[0] / kg if kg else 0, "cn_share_value": cn[1] / eur if eur else 0,
                      "export_kg": t.get("export_kg", 0), "export_eur": t.get("export_eur", 0),
                      "origins": sorted(((o, v[0] / kg, v[1] / max(v[0], 1)) for o, v in d.items() if kg), key=lambda x: -x[1])}
        lines[line] = row
    res["lines"] = lines

    # 2. same months: January to September of each year
    jan_sep = defaultdict(lambda: defaultdict(int))
    for r in monthly:
        y, m = r["month"].split("-")
        if int(m) <= 9:
            jan_sep[(r["line"], y)][r["origin"]] += int(r["kg"])
    member_js = defaultdict(lambda: defaultdict(int))
    for r in acid_member:
        y, m = r["month"].split("-")
        if int(m) <= 9:
            member_js[y][r["importer"]] += int(r["kg"])
    acid = {y: sum(jan_sep[("25292200", y)].values()) for y in map(str, range(2019, 2027))}
    check(acid["2026"] == lines["25292200"][LAST]["kg"], "monthly and nine-month totals of acid grade differ")
    check(all(sum(member_js[y].values()) == acid[y] for y in acid), "member-state months do not add to the EU total")
    res["acid_js"] = acid
    acid_m25 = defaultdict(int)
    for r in monthly:
        if r["line"] == "25292200" and r["month"].startswith(YEAR):
            acid_m25[r["month"]] += int(r["kg"])
    res["acid_month_range_2025"] = (min(acid_m25.values()), max(acid_m25.values()))
    check(len(acid_m25) == 12 and res["acid_month_range_2025"][1] > 10 * res["acid_month_range_2025"][0], "monthly acid-grade arrivals in 2025 no longer vary tenfold")
    res["acid_js_origin"] = {y: dict(jan_sep[("25292200", y)]) for y in acid}
    res["acid_js_member"] = {y: dict(member_js[y]) for y in acid}
    res["acid_fall"] = 1 - acid["2026"] / acid["2025"]
    check(0.45 < res["acid_fall"] < 0.55, "the 2026 fall in acid-grade imports is no longer about half")
    res["it_fall"] = 1 - member_js["2026"]["IT"] / member_js["2025"]["IT"]
    acid_year = {p: lines["25292200"][p]["kg"] for p in (FIRST, YEAR)}
    res["acid_member_year"] = {p: importer[("25292200", p)] for p in (FIRST, "2024", YEAR, LAST)}
    res["salts_js"] = {y: (sum(jan_sep[("28269080", y)].values()), jan_sep[("28269080", y)].get("CN", 0)) for y in acid}
    eur_js = defaultdict(int)
    for r in monthly:
        y, m = r["month"].split("-")
        if r["line"] == "28269080" and int(m) <= 9:
            eur_js[y] += int(r["eur"])
    res["salts_js_eur"] = dict(eur_js)

    # 3. PRODCOM
    pc_rows = defaultdict(dict)
    for r in prodcom:
        pc_rows[(r["product"], r["area"])][r["year"]] = (int(r["quantity"]) if r["quantity"] else None, r["unit"], r["flag"])
    res["prodcom"] = {
        "hf": {y: pc_rows[("20132473", "EU27")].get(y) for y in map(str, range(2019, 2026))},
        "hf_es_2025": pc_rows[("20132473", "ES")].get("2025"),
        "hf_it_2025": pc_rows[("20132473", "IT")].get("2025"),
        "hf_fi_2025": pc_rows[("20132473", "FI")].get("2025"),
        "spar": {y: pc_rows[("08911912", "EU27")].get(y) for y in ("2022", "2023", "2024")} | {"2025": pc_rows[("08910912", "EU27")].get("2025")},
        "spar_de": {y: pc_rows[("08911912", "DE")].get(y) for y in ("2022", "2023", "2024")} | {"2025": pc_rows[("08910912", "DE")].get("2025")},
        "spar_fr": {y: pc_rows[("08911912", "FR")].get(y) for y in ("2022", "2023", "2024")} | {"2025": pc_rows[("08910912", "FR")].get("2025")},
        "fluorides": {y: pc_rows[("20133119", "EU27")].get(y) for y in map(str, range(2019, 2026))},
        "fluoropolymers": {y: pc_rows[("20163060", "EU27")].get(y) for y in map(str, range(2019, 2026))},
    }
    hf25 = res["prodcom"]["hf"]["2025"]
    check(hf25 and hf25[1] == "KG_HF" and hf25[0] > 30 * lines["28111100"][YEAR]["kg"], "EU HF output is no longer many times its imports")
    check(lines["28111100"][YEAR]["export_kg"] > lines["28111100"][YEAR]["kg"], "the EU is no longer a net exporter of HF")
    es = res["prodcom"]["hf_es_2025"][0]
    check(es <= 65000 * 1000, "Spain's HF output exceeds the stated capacity of the plant")

    # 4. fluorine content of direct imports, by stated grade-mix scenarios (Modelled)
    g = inputs["grades"]
    f = {c: fraction(inputs, c) for c in inputs["compounds"]}
    res["f"] = f
    y = lines
    content = []
    a = y["25292200"][YEAR]["kg"]
    content.append(("25292200", "CaF2", [a * s * f["CaF2"] for s in g["acid"]["scenarios"]], g["acid"]["basis"]))
    m = y["25292100"][YEAR]["kg"]
    content.append(("25292100", "CaF2", [m * s * f["CaF2"] for s in g["met"]["scenarios"]], "; ".join(g["met"]["basis"])))
    h = y["28111100"][YEAR]["kg"]
    content.append(("28111100", "HF", [h * s * f["HF"] for s in g["hf"]["scenarios"]], g["hf"]["basis"]))
    content.append(("28261200", "AlF3", [y["28261200"][YEAR]["kg"] * f["AlF3"]], "pure compound assumed; no grade record"))
    content.append(("28263000", "Na3AlF6", [y["28263000"][YEAR]["kg"] * f["Na3AlF6"]], "pure compound assumed; no grade record"))
    salts = y["28269080"][YEAR]["kg"]
    content.append(("28269080", " / ".join(g["salts"]["scenarios"]), [salts * f[c] for c in g["salts"]["scenarios"]], g["salts"]["basis"]))
    check(min(f[c] for c in g["salts"]["scenarios"]) > 0.5, "a salt scenario for CN 2826 90 80 holds less than half fluorine")
    content.append(("39046100", "PTFE", [y["39046100"][YEAR]["kg"] * f["PTFE"]], "repeat unit C2F4; fillers not deducted"))
    content.append(("39046980", "PVDF", [y["39046980"][YEAR]["kg"] * f["PVDF"], y["39046980"][YEAR]["kg"] * f["PTFE"]],
                    "between PVDF (lowest fluorine share of the polymers named) and a perfluorinated polymer such as PTFE"))
    res["content"] = content
    res["content_low"] = sum(min(c[2]) for c in content)
    res["content_high"] = sum(max(c[2]) for c in content)

    # 5. inside goods (Modelled, one input at a time)
    ins = inputs["inside"]
    bat = {r["period"]: r for r in read_csv(ROOT / "battery-chain" / "data" / "customs_annual.csv") if r["line"] == "85076000"}
    bat_kg = int(bat[YEAR]["kg"])
    pvdf_share = ins["dai_pvdf_kg"] / ins["dai_pack_kg"]
    lipf6_share = ins["dai_lipf6_kg"] / ins["dai_pack_kg"]
    per_kg = pvdf_share * f["PVDF"] + lipf6_share * f["LiPF6"]
    per_kwh = (ins["dai_pvdf_kg"] * f["PVDF"] + ins["dai_lipf6_kg"] * f["LiPF6"]) / ins["dai_kwh"]
    dai_pvdf_g_kwh = 1000 * ins["dai_pvdf_kg"] / ins["dai_kwh"]
    low_pvdf = [v / dai_pvdf_g_kwh for v in ins["vda_pvdf_g_per_kwh"]]
    bat_base = bat_kg * per_kg
    bat_low = bat_kg * (pvdf_share * low_pvdf[0] * f["PVDF"] + lipf6_share * f["LiPF6"])
    bat_cells = bat_kg * per_kg * ins["dai_pack_kg"] / ins["dai_cells_kg"]
    fg = ins["fgas_in_equipment_t"]
    fg_frac = sorted([f["HFO-1234yf"], f["HFC-32"], f["HFC-125"]])
    r410a = 0.5 * f["HFC-32"] + 0.5 * f["HFC-125"]
    alu = sum(int(r["kg"]) for r in read_csv(ROOT / "aluminium-chain" / "data" / "eu_imports_by_origin.csv")
              if r["year"] == YEAR and r["product"] == "unwrought_not_alloyed")
    alf = [alu / 1000 * k for k in ins["alf3_kg_per_t_al"]]  # kg of AlF3 used abroad
    cars = {r["line"]: r for r in read_csv(ROOT / "battery-chain" / "data" / "goods_with_batteries.csv")
            if r["year"] == YEAR and r["origin_scope"] == "all"}
    res["inside"] = {
        "bat_kg": bat_kg, "bat_cn": int(bat[YEAR]["china_kg"]) / bat_kg, "per_kg": per_kg, "per_kwh": per_kwh,
        "pvdf_share": pvdf_share, "lipf6_share": lipf6_share, "dai_pvdf_g_kwh": dai_pvdf_g_kwh,
        "bat_base": bat_base, "bat_low": bat_low, "bat_cells": bat_cells,
        "fg": fg, "fg_low": fg["2019"] * 1000 * fg_frac[0], "fg_high": fg["2019"] * 1000 * fg_frac[-1],
        "fg_mid": fg["2019"] * 1000 * r410a, "r410a": r410a, "fg_frac": fg_frac,
        "alu_kg": alu, "alf3": alf, "alf3_f": [x * f["AlF3"] for x in alf],
        "cars": cars,
    }
    check(bat_low < bat_base < bat_cells, "battery fluorine range is not ordered")
    check(abs(per_kwh - 0.175) < 0.002, "fluorine per kWh of the reference pack no longer 0.175 kg")

    # 6. sourcing links
    L = links["links"]
    eu = [l for l in L if l["europe"]]
    silent = ("origin not stated", "customers not named")
    named = [l for l in eu if not any(l["relation"].startswith(s) for s in silent)]
    by_stage = defaultdict(lambda: {"links": 0, "named": 0, "china": 0, "china_owner": 0})
    for l in eu:
        s = by_stage[l["stage"]]
        s["links"] += 1
        s["named"] += l in named
        s["china"] += l["china"] and "ownership" not in l["relation"]
        s["china_owner"] += l["china"] and "ownership" in l["relation"]
    res["links"] = {"all": len(L), "eu": len(eu), "named": len(named), "china": sum(l["china"] for l in eu),
                    "silent": len(eu) - len(named), "by_stage": dict(by_stage),
                    "classes": dict(sorted(defaultdict(int, {c: sum(1 for l in eu if l["class"].split(";")[0].split(" (")[0] == c)
                                                         for c in {l["class"].split(";")[0].split(" (")[0] for l in eu}}).items()))}

    # 7. reference cross-check
    ref = inputs["reference"]
    p19 = ref["rmis_eu_production"]["2019"]
    imp19 = lines["25292200"][FIRST]["kg"] / 1000 + lines["25292100"][FIRST]["kg"] / 1000
    exp19 = (lines["25292200"][FIRST]["export_kg"] + lines["25292100"][FIRST]["export_kg"]) / 1000
    app19 = p19 + imp19 - exp19
    res["ref"] = {"app19": app19, "ir19": (imp19 - exp19) / app19, "imp19": imp19, "exp19": exp19, "prod19": p19}
    sup = defaultdict(float)
    for code in ("25292200", "25292100"):
        for o, s, _ in lines[code][FIRST]["origins"]:
            sup[o] += s * lines[code][FIRST]["kg"] / 1000
    res["ref"]["mx19"] = sup["MX"] / (p19 + imp19)
    res["ref"]["cn19"] = sup["CN"] / (p19 + imp19)
    res["ref"]["es19"] = ref["rmis_es_production"]["2019"] / (p19 + imp19)
    check(abs(res["ref"]["ir19"] - ref["scrreen_import_reliance"]) < 0.12, "import reliance moved far from the reference sources")
    check(ref["rmis_de_production"]["2020"] == ref["bgr_de_concentrate"]["2020"], "RMIS and BGR no longer agree for Germany 2020")

    # 8. three layers
    t = world["trade_by_weight"]
    ty = str(world["trade_year"])
    usgs = world["mine"]["2024"]["share"]["China"]
    res["three_layers"] = [
        {"stage": "Fluorspar, acid grade", "line": "CN 2529 22 00",
         "layer1": {"country": "China", "share": usgs, "year": 2024, "basis": "tonnes of fluorspar of all grades, share of the USGS world total; no source splits output by grade for China", "class": "official statistic (estimate)", "source": "USGS Mineral Commodity Summaries 2026"},
         "layer2": _l2(lines["25292200"]), "layer3": _l3(by_stage, "fluorspar")},
        {"stage": "Hydrogen fluoride", "line": "CN 2811 11 00",
         "layer1": {"country": "China", "share": t["hf"]["leader_share"], "year": int(ty), "basis": "share of world EXPORTS by weight (CEPII BACI); no source gives output by country", "class": "official statistic (trade, not production)", "source": "CEPII BACI V202601"},
         "layer2": _l2(lines["28111100"]), "layer3": _l3(by_stage, "hydrogen fluoride")},
        {"stage": "Aluminium fluoride and cryolite", "line": "CN 2826 12 00 and 2826 30 00",
         "layer1": {"country": "", "share": None, "year": None, "basis": "no source read gives output or trade shares by country", "class": "not found", "source": ""},
         "layer2": _l2(lines["28261200"]), "layer3": _l3(by_stage, "aluminium fluoride")},
        {"stage": "Battery salt LiPF6 (in complex fluorine salts)", "line": "CN 2826 90 80",
         "layer1": {"country": "China", "share": t["complex_salts"]["leader_share"], "year": int(ty), "basis": "share of world EXPORTS by weight of HS 282690, which mixes the battery salt with other salts", "class": "official statistic (trade, not production)", "source": "CEPII BACI V202601"},
         "layer2": _l2(lines["28269080"]), "layer3": _l3(by_stage, "battery salts and electrolyte")},
        {"stage": "Fluoropolymers (PTFE)", "line": "CN 3904 61 00",
         "layer1": {"country": "China", "share": t["ptfe"]["leader_share"], "year": int(ty), "basis": "share of world EXPORTS by weight of HS 390461", "class": "official statistic (trade, not production)", "source": "CEPII BACI V202601"},
         "layer2": _l2(lines["39046100"]), "layer3": _l3(by_stage, "fluoropolymers")},
        {"stage": "Refrigerant gases", "line": "CN 2903 41 to 2903 59, 3827",
         "layer1": {"country": "", "share": None, "year": None, "basis": "not measured on this page", "class": "not measured", "source": ""},
         "layer2": None, "layer3": _l3(by_stage, "refrigerant gases")},
    ]
    res["acid_year"] = acid_year
    return res


def _l2(row):
    r = row[YEAR]
    return {"country": "China", "share_mass": round(r["cn_share"], 4), "share_value": round(r["cn_share_value"], 4),
            "leading_origin": NAMES.get(r["lead"], r["lead"]), "leading_share_mass": round(r["lead_share"], 4), "year": int(YEAR),
            "kg": r["kg"], "basis": "EU-27 imports from outside the EU, net mass of the product and statistical value, declared origin",
            "class": "official statistic", "china_share_mass_first_year": round(row[FIRST]["cn_share"], 4), "first_year": int(FIRST),
            "china_share_mass_2026_jan_sep": round(row[LAST]["cn_share"], 4)}


def _l3(by_stage, stage):
    s = by_stage.get(stage, {"links": 0, "named": 0, "china": 0, "china_owner": 0})
    return dict(s)


# ---------------------------------------------------------------- rendering

def table(label, caption, head, rows, numeric_from=1):
    num = ' class="n"'
    h = "".join(f'<th scope="col"{num if i >= numeric_from else ""}>{escape(c)}</th>' for i, c in enumerate(head))
    body = []
    for r in rows:
        cells = [f'<th scope="row">{r[0]}</th>'] + [f'<td{num if i + 1 >= numeric_from else ""}>{c}</td>' for i, c in enumerate(r[1:])]
        body.append("      <tr>" + "".join(cells) + "</tr>")
    return (f'  <div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}">\n    <table>\n'
            f'    <caption>{caption}</caption>\n    <thead><tr>{h}</tr></thead>\n    <tbody>\n' + "\n".join(body) + "\n    </tbody>\n    </table>\n  </div>")


SHORT = {"minersa2025": "Minersa, 2025 accounts", "igme2021": "IGME, 2021", "bgr2022": "BGR, 2022", "silius": "Il Sole 24 Ore, 2023",
         "usgs_bg2016": "USGS, Bulgaria 2016", "prodcom": "Eurostat PRODCOM", "eurofluor_members": "Eurofluor", "solvay2025": "Solvay, 2025",
         "fcg2023": "Fluorchemie Gruppe, 2023", "sole24_alkeemia": "Il Sole 24 Ore, 2025", "fluorsid_alf3": "Fluorsid", "fluorsid_sr2025": "Fluorsid, 2025 report",
         "fluorsid_treviglio": "Fluorsid", "alufluor": "Alufluor", "chemours_nl": "Province of South Holland, 2025", "3m2022": "3M, 2022",
         "dyneon2026": "CHEManager, 2026", "solvay_pvdf2022": "CHEManager, 2022", "dreal_arkema": "DREAL, 2024", "arkema_urd": "Arkema, 2025 report",
         "fluorok": "CORDIS", "comext": "Eurostat Comext", "scrreen": "SCRREEN, 2023", "rmis": "JRC RMIS", "cn2026": "Combined Nomenclature 2026",
         "taric": "TARIC", "hts2026": "US HTS 2026", "jp2026": "Customs Tariff of Japan", "cn_tariff": "Customs Tariff of China 2026", "ciaaw": "IUPAC atomic weights 2024",
         "myb2021": "USGS Minerals Yearbook 2021", "myb2022": "USGS Minerals Yearbook 2022", "ec2020": "European Commission, 2020", "dai2019": "Dai and others, 2019",
         "vda2024": "VDA, 2024", "eea2021": "EEA, 2021", "bref_nfm": "JRC reference document, 2017", "ad_fluorspar_2000": "Council Regulation 2011/2000",
         "fluorsid_hydro": "Fluorsid, 2024", "mofcom_dualuse": "MOFCOM dual-use list", "mofcom_licence2025": "MOFCOM licence catalogue 2025", "mofcom_58": "MOFCOM Announcement 2025 No. 58"}


def cite(src, key):
    s = src[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(SHORT.get(key, s["title"]))}</a>'


def chart_acid(res):
    years = sorted(res["acid_js"])
    top = max(res["acid_js"].values())
    w, bar, gap, left = 560, 22, 8, 54
    hgt = len(years) * (bar + gap) + 30
    out = [f'<svg viewBox="0 0 {w} {hgt}" role="img" aria-labelledby="acid-js-title"><title id="acid-js-title">EU-27 imports of acid-grade fluorspar from outside the EU, January to September of each year, tonnes; China in amber</title>']
    for i, y in enumerate(years):
        tot = res["acid_js"][y]
        cn = res["acid_js_origin"][y].get("CN", 0)
        yy = 10 + i * (bar + gap)
        wt = (w - left - 90) * tot / top
        wc = (w - left - 90) * cn / top
        out.append(f'<text x="{left - 8}" y="{yy + 15}" text-anchor="end" font-size="12" fill="#1a1f24">{y}</text>')
        out.append(f'<rect x="{left}" y="{yy}" width="{wt - wc:.1f}" height="{bar}" fill="{"#0e7c74" if y == years[-1] else "#15323a"}"><title>{y}, January to September: {n0(tot / 1000)} t, of which China {n0(cn / 1000)} t</title></rect>')
        if cn:
            out.append(f'<rect x="{left + wt - wc:.1f}" y="{yy}" width="{wc:.1f}" height="{bar}" fill="#b7791f"><title>{y}: China {n0(cn / 1000)} t</title></rect>')
        out.append(f'<text x="{left + wt + 6:.1f}" y="{yy + 15}" font-size="12" fill="#1a1f24">{n0(tot / 1000)} t</text>')
    out.append("</svg>")
    return "".join(out)


def render(res, world_sources):
    inp = res["inputs"]
    src = dict(world_sources)
    src.update(inp["sources"])
    L, q = res["lines"], inp["quotes"]
    a25, a19, a26 = L["25292200"][YEAR], L["25292200"][FIRST], L["25292200"][LAST]
    hf, pcm = L["28111100"][YEAR], res["prodcom"]
    hf25 = pcm["hf"]["2025"]
    s25 = L["28269080"][YEAR]
    ptfe, fkm = L["39046100"][YEAR], L["39046920"][YEAR]
    ins = res["inside"]
    k = res["links"]
    v = {}

    def org(row, n=3):
        return ", ".join(f"{NAMES.get(o, o)} {pc(s)}" for o, s, _ in row["origins"][:n])

    answer = (
        f"At the mineral stage the EU depends on imports but little on China: in 2025 it imported {n0(a25['kg'] / 1000)} tonnes of acid-grade fluorspar "
        f"(CN 2529 22 00, mass of the product) from outside the EU, {pc(a25['origins'][0][1])} from {NAMES[a25['origins'][0][0]]}, "
        f"{pc(a25['origins'][1][1])} from {NAMES[a25['origins'][1][0]]} and {pc(a25['cn_share'])} from China, and from January to September 2026 "
        f"it imported {n0(a26['kg'] / 1000)} tonnes, {pc(res['acid_fall'])} less than in the same months of 2025. "
        f"It makes its own hydrogen fluoride: Eurostat estimates EU sold production at {n0(hf25[0] / 1000)} tonnes of HF content in 2025, while imports from outside the EU were "
        f"{n0(hf['kg'] / 1000)} tonnes and exports {n0(hf['export_kg'] / 1000)} tonnes of product (net mass, anhydrous or in solution). "
        f"The reliance on China is at the end of the chain: by mass, China supplied {pc(s25['cn_share'])} of EU imports in the customs line that holds "
        f"the battery salt LiPF6 with other fluorine salts (CN 2826 90 80), {pc(ptfe['cn_share'])} of PTFE and {pc(fkm['cn_share'])} of FKM fluoroelastomers in 2025, "
        f"and no operating LiPF6 plant in the EU was found.")
    check(a25["origins"][0][0] == "MX" and a25["origins"][1][0] == "ZA", "Mexico and South Africa are no longer the two leading origins of acid grade")
    check(s25["cn_share"] > 0.8 and ptfe["cn_share"] > 0.4 and fkm["cn_share"] > 0.5, "China's shares of the downstream lines fell below the stated levels")

    it = res["acid_js_member"]
    findings = [
        (f"EU-27 imports of acid-grade fluorspar from outside the EU fell from {n0(a19['kg'] / 1000)} t in 2019 to {n0(a25['kg'] / 1000)} t in 2025, "
         f"mass of the product; {org(a25)} in 2025. China's share was {pc(a19['cn_share'])} in 2019 and {pc(a26['cn_share'])} in January to September 2026.", "official statistic"),
        (f"January to September 2026: {n0(res['acid_js']['2026'] / 1000)} t, against {n0(res['acid_js']['2025'] / 1000)} t in the same months of 2025 "
         f"and {n0(res['acid_js']['2019'] / 1000)} t in 2019. Italy, which takes most of it, imported {pc(res['it_fall'])} less. Shipments are lumpy, and the record does not show why.", "official statistic"),
        (f"EU sold production of hydrogen fluoride was {n0(hf25[0] / 1000)} t of HF content in 2025 (Eurostat estimate), {n0(pcm['hf_es_2025'][0] / 1000)} t of it reported by Spain; "
         f"imports from outside the EU were {n0(hf['kg'] / 1000)} t and exports {n0(hf['export_kg'] / 1000)} t of product.", "official statistic"),
        (f"China supplied {pc(s25['cn_share'])} by mass ({pc(s25['cn_share_value'])} by value) of the {n0(s25['kg'] / 1000)} t the EU imported in 2025 under CN 2826 90 80, "
         f"the line that holds LiPF6 with other salts; {pc(ptfe['cn_share'])} of PTFE and {pc(fkm['cn_share'])} of FKM.", "official statistic"),
        (f"Fluorine in these direct imports, on stated grade scenarios: {n0(res['content_low'] / 1e6)} to {n0(res['content_high'] / 1e6)} thousand t of fluorine in 2025.", "Modelled"),
        (f"Fluorine inside imported lithium-ion batteries in 2025: about {n0(ins['bat_base'] / 1e6)} thousand t (range {n0(ins['bat_low'] / 1e6)} to {n0(ins['bat_cells'] / 1e6)}), "
         f"on one design model's bill of materials; fluorinated gases inside imported equipment were {n0(ins['fg']['2019'])} t of gas in 2019 (EU-28).", "Modelled; official statistic"),
        (f"Spain's fluorspar producer gives capacity (155,000 t a year) but withholds output; Spain's acid-grade output was 139,863 t of calcium fluoride content in 2021, "
         f"Germany's 104,461 t of concentrate in 2022. Solvay announced that it will stop HF at Bad Wimpfen gradually by the end of 2026.", "company statement; official statistic"),
        (f"{k['eu']} documented sourcing links concern plants in the EU or the European Economic Area; {k['named']} name a seller, origin or owner, "
         f"{k['silent']} state that the supplier or customer is not named, and {k['china']} involve a Chinese seller, origin, owner or client.", "company statement; regulator's finding"),
        (f"The two EU reference sources give import reliance of 60% for fluorspar (2016 to 2020) and an end-of-life recycling input rate of 1% (2012); "
         f"the customs and production records give {pc(res['ref']['ir19'])} for 2019.", "official statistic; Modelled"),
        ("Hydrogen fluoride is on China's dual-use export control list (in force from 1 December 2024); fluorspar needs a Chinese export licence; "
         "China's battery export controls of October 2025, suspended, name no fluorine product.", "legal text"),
    ]
    li = "\n".join(f"    <li>{escape(t)} <em>({escape(c)})</em></li>" for t, c in findings)
    v["europe_top"] = f"""  <h2>The question this note answers</h2>
  <p><strong>Question.</strong> Where does the European Union depend on suppliers outside it, and on China, along the chain from fluorspar to hydrogen fluoride and fluorochemicals?</p>
  <p><strong>Answer.</strong> {escape(answer)}</p>
  <p><strong>Findings,</strong> each with its class of evidence. Masses are the net mass of the product as declared to customs unless a line says fluorine content.</p>
  <ul>
{li}
  </ul>"""

    # three layers
    rows = []
    for r in res["three_layers"]:
        l1 = r["layer1"]
        c1 = (f"{escape(l1['country'])} {pc(l1['share'])} ({l1['year']}); {escape(l1['basis'])}" if l1["share"] is not None else escape(l1["basis"]))
        l2 = r["layer2"]
        c2 = (f"China {pc(l2['share_mass'])} by mass, {pc(l2['share_value'])} by value; leading origin {escape(l2['leading_origin'])} {pc(l2['leading_share_mass'])} "
              f"({l2['year']}, {n0(l2['kg'] / 1000)} t); China {pc(l2['china_share_mass_first_year'])} in {l2['first_year']}" if l2 else "not tabled here")
        l3 = r["layer3"]
        c3 = f"{l3['links']} links, {l3['named']} naming a seller, origin or owner; {l3['china']} with a Chinese party (seller, origin or client), {l3['china_owner']} with a Chinese owner"
        rows.append([f"{escape(r['stage'])}<br><small>{escape(r['line'])}</small>", c1, c2, c3])
    v["europe_layers"] = table("Three layers of dependence by stage",
                               "Does concentration of production turn into dependence of the EU? Layer 1: share of world production, or of world exports where no production record exists. "
                               "Layer 2: China's share of EU-27 imports from outside the EU in 2025. Layer 3: documented sourcing links of buyers in the EU or EEA (data/sourcing_links.json).",
                               ["Stage and line", "1. World production or trade", "2. EU imports", "3. Documented links"], rows, numeric_from=9)

    # imports and output table
    rows = []
    for line, label, _ in LINES:
        r19, r25, r26 = L[line][FIRST], L[line][YEAR], L[line][LAST]
        rows.append([f"{escape(label)}<br><small>CN {CN8[line]}</small>", n0(r19["kg"] / 1000), n0(r25["kg"] / 1000), n0(r26["kg"] / 1000),
                     pc(r25["cn_share"]), escape(NAMES.get(r25["lead"], r25["lead"])) + " " + pc(r25["lead_share"]), n0(r25["export_kg"] / 1000)])
    v["europe_imports"] = table("EU-27 imports and exports by customs line",
                                "What does the EU buy from outside, from whom, and does it sell more than it buys? EU-27 trade with countries outside the EU, tonnes of product (net mass). "
                                "January to September 2026 is nine months. Eurostat Comext bulk files read 16 December 2026.",
                                ["Line", "Imports 2019, t", "Imports 2025, t", "Jan to Sep 2026, t", "China, 2025, by mass", "Leading origin, 2025", "Exports 2025, t"], rows)

    def pq(t):
        return "not published" if not t or t[0] is None else f"{n0(t[0] / 1000)} t" + (" (estimate)" if t[2] == "E" else " (rounded)" if t[2] == "R" else "")
    p = pcm
    rows = [
        ["Hydrogen fluoride (20.13.24.73), tonnes of HF"] + [pq(p["hf"][y]) for y in ("2019", "2022", "2024", "2025")],
        ["Fluorides, cryolite and other fluorine salts (20.13.31.19), tonnes of fluorine"] + [pq(p["fluorides"][y]) for y in ("2019", "2022", "2024", "2025")],
        ["Fluoropolymers (20.16.30.60), tonnes"] + [pq(p["fluoropolymers"][y]) for y in ("2019", "2022", "2024", "2025")],
        ["Fluorspar (08.91.19.12), tonnes"] + ["not published"] + [pq(p["spar"][y]) for y in ("2022", "2024", "2025")],
    ]
    v["europe_prodcom"] = table("EU-27 sold production of fluorine products",
                                "How much does the EU make? EU-27 sold production in Eurostat PRODCOM (update of 15 December 2026), with Eurostat's own flags: an estimate, or a total rounded because member states keep figures confidential.",
                                ["Product (PRODCOM code), unit", "2019", "2022", "2024", "2025"], rows)
    spar_de = p["spar_de"]
    check(spar_de["2022"][0] > 3 * inp["reference"]["bgr_de_concentrate"]["2022"] * 1000, "PRODCOM and BGR fluorspar figures for Germany now agree; rewrite the paragraph")
    de_supply22 = inp["reference"]["bgr_de_concentrate"]["2022"] + inp["reference"]["bgr_de_imports_2022"]["acid"] + inp["reference"]["bgr_de_imports_2022"]["met"]
    check(de_supply22 * 1000 < spar_de["2022"][0], "German concentrate plus fluorspar imports now reach the PRODCOM figure; rewrite the paragraph")
    v["europe_prodcom_note"] = (
        f"The units differ by product: Eurostat counts hydrogen fluoride in tonnes of HF and the fluoride salts in tonnes of fluorine, so those two rows are content, not product mass. "
        f"In 2025 Spain reported {n0(p['hf_es_2025'][0] / 1000)} t of HF, Italy {n0(p['hf_it_2025'][0] / 1000)} t and Finland {n0(p['hf_fi_2025'][0] / 1000)} t; "
        f"Germany's figure is confidential. Spain's figure is close to the 65,000 t a year of installed capacity that Minersa gives for its acid plant at Ontón. "
        f"The fluorspar row cannot be read as mine output: it gives Germany {n0(spar_de['2022'][0] / 1000)} t for 2022 (an estimate) and France {n0(p['spar_fr']['2022'][0] / 1000)} t, "
        f"while the German geological survey counts {n0(inp['reference']['bgr_de_concentrate']['2022'])} t of concentrate from German mines in 2022 and SCRREEN writes that mining in France ceased in 2006. "
        f"Nor is it German concentrate plus imported fluorspar: the survey's {n0(inp['reference']['bgr_de_concentrate']['2022'])} t of concentrate and Germany's imports of "
        f"{n0(inp['reference']['bgr_de_imports_2022']['acid'])} t of acid grade and {n0(inp['reference']['bgr_de_imports_2022']['met'])} t of metallurgical grade in 2022 add to "
        f"{n0(de_supply22)} t, {pc(de_supply22 / (spar_de['2022'][0] / 1000))} of the PRODCOM figure. Eurostat does not say what its fluorspar figure counts, and the record does not show it.")

    # episode
    years = sorted(res["acid_js"])
    rows = []
    for y in years:
        m = res["acid_js_member"][y]
        o = res["acid_js_origin"][y]
        rows.append([y, n0(res["acid_js"][y] / 1000), n0(m.get("IT", 0) / 1000), n0(m.get("NL", 0) / 1000), n0(m.get("DE", 0) / 1000),
                     n0(o.get("MX", 0) / 1000), n0(o.get("ZA", 0) / 1000), n0(o.get("CN", 0) / 1000)])
    v["europe_episode_table"] = table("Acid-grade fluorspar imports, January to September",
                                      "Is the 2026 fall real, and where? EU-27 imports of acid-grade fluorspar (CN 2529 22 00) from outside the EU, January to September of each year, tonnes of product, "
                                      "by the member state that declared the import and by the three main origins.",
                                      ["Year", "EU-27", "Italy", "Netherlands", "Germany", "from Mexico", "from South Africa", "from China"], rows)
    v["europe_episode_chart"] = chart_acid(res)
    js = res["salts_js"]
    eur = res["salts_js_eur"]
    v["europe_episode_text"] = (
        f"From January to September 2026 the EU imported {n0(res['acid_js']['2026'] / 1000)} t of acid-grade fluorspar, {pc(res['acid_fall'])} less than in the same months of 2025 "
        f"and {pc(res['acid_js']['2026'] / res['acid_js']['2019'])} of the 2019 level. Italy, home of the HF and aluminium fluoride plants at Assemini and Porto Marghera, took {n0(it['2026'].get('IT', 0) / 1000)} t against "
        f"{n0(it['2025'].get('IT', 0) / 1000)} t; Germany's imports had already fallen from {n0(it['2019'].get('DE', 0) / 1000)} t in the first nine months of 2019 to "
        f"{n0(it['2025'].get('DE', 0) / 1000)} t in 2025. Imports from China, {n0(res['acid_js_origin']['2025'].get('CN', 0) / 1000)} t in those months of 2025, were "
        f"{n0(res['acid_js_origin']['2026'].get('CN', 0) / 1000)} t in 2026. Monthly arrivals swing widely, from {n0(res['acid_month_range_2025'][0] / 1000)} t to {n0(res['acid_month_range_2025'][1] / 1000)} t a month in 2025, so the same nine months of each year are compared. "
        f"The record does not show why imports fell. Two dated statements bear on it. Solvay announced on 18 September 2025: “{escape(q['solvay_hf']['text'])}” "
        f"Fluorsid reports for 2025 that “{escape(q['fluorsid_spar']['text'])}”. Neither says what happened to imports in 2026.")
    v["europe_salts_text"] = (
        f"One step down, the line that holds the battery salt moved the other way. In January to September 2026 the EU imported {n0(js['2026'][0] / 1000)} t under CN 2826 90 80, "
        f"{n0(js['2026'][1] / 1000)} t of it from China, for EUR {n0(eur['2026'] / 1e6)} million, against {n0(js['2025'][0] / 1000)} t for EUR {n0(eur['2025'] / 1e6)} million in the same months of 2025. "
        f"The value per kilogram from China was EUR {L['28269080'][LAST]['origins'][0][2]:.2f} in 2026 and EUR {dict((o, u) for o, _, u in s25['origins'])['CN']:.2f} in 2025. "
        f"Value per kilogram is a grade and price signal, not a measure of grade; the line mixes LiPF6 with other salts and the record does not say which moved.")
    check(L["28269080"][LAST]["origins"][0][0] == "CN", "China is no longer the first origin of CN 2826 90 80 in 2026")

    # customs lines
    rows = [[f"{escape(c['stage'])}", escape(c["cn8"]), escape(c["taric10"]), escape(c["hts10"]), escape(c["jp9"]), escape(c["cn10"]), escape(c["mixes"])] for c in inp["codes"]]
    v["europe_codes"] = table("Customs lines from six digits to national ten digits",
                              "What does each customs line hold, and does any national schedule split it further? From the six-digit heading to the EU's CN8 and TARIC10, the US 10-digit, Japan's 9-digit "
                              "and China's 10-digit lines, read in each schedule's 2026 text. Eurostat publishes EU trade at CN8 only.",
                              ["Stage", "EU CN8", "EU TARIC10", "United States", "Japan", "China", "What the EU line still mixes"], rows, numeric_from=9)

    # content
    f = res["f"]
    conv = [[escape(inp["compounds"][c]["name"]), c, f"{f[c]:.4f}"] for c in ("CaF2", "HF", "AlF3", "Na3AlF6", "LiPF6", "K2SiF6", "Na2SiF6", "PTFE", "PVDF", "HFC-32", "HFC-125", "HFO-1234yf")]
    v["europe_conv"] = table("Fluorine share of each compound",
                             "How much fluorine is in a kilogram of each product? Mass fraction of fluorine computed from the formula and the IUPAC 2024 atomic weights (a reference constant, then a division).",
                             ["Compound", "Formula", "Fluorine, kg per kg"], conv)
    rows = []
    for line, comp, vals, basis in res["content"]:
        rows.append([f"{escape(LABEL[line])}<br><small>CN {CN8[line]}</small>", n0(L[line][YEAR]["kg"] / 1000), escape(comp),
                     " / ".join(n0(x / 1000) for x in vals), escape(basis)])
    rows.append(["<strong>All lines above</strong>", "", "", f"{n0(res['content_low'] / 1000)} to {n0(res['content_high'] / 1000)}", "lowest and highest scenario of each line added"])
    v["europe_content"] = table("Fluorine content of EU imports, 2025, Modelled",
                                "How much fluorine does the EU import as the material itself? Modelled: tonnes of product imported in 2025 times the stated grade scenarios times the fluorine share. "
                                "Each scenario is shown; none is a typical grade.",
                                ["Line", "Product, t", "Compound", "Fluorine, t, by scenario", "Scenarios and their basis"], rows)
    uv = []
    for line in ("25292100", "28269080"):
        for o, s, u in L[line][YEAR]["origins"][:5]:
            uv.append([f"{escape(LABEL[line])}, from {escape(NAMES.get(o, o))}", pc(s), f"{u:.2f}"])
    v["europe_unitvalues"] = table("Value per kilogram by origin",
                                   "Do origins ship different grades? EU-27 imports in 2025, share of the line's mass and euros per kilogram, by origin. A grade and price signal only.",
                                   ["Line and origin", "Share of mass", "EUR per kg"], uv)

    # inside goods
    cars = ins["cars"]
    rows = [
        [f"Lithium-ion batteries (CN 8507 60 00)", n0(ins["bat_kg"] / 1000),
         f"{pc(ins['pvdf_share'], 2)} PVDF binder and {pc(ins['lipf6_share'], 2)} LiPF6 by mass of the pack (design model, NMC111, 2019)",
         n0(ins["bat_base"] / 1000),
         f"{n0(ins['bat_low'] / 1000)} with the industry association's 15 g PVDF per kWh in place of {ins['dai_pvdf_g_kwh']:.0f} g; {n0(ins['bat_cells'] / 1000)} if all imports were cells, not packs"],
        [f"Fluorinated gases inside imported equipment (EEA, 2019, EU-28)", n0(ins["fg"]["2019"]),
         f"fluorine share of the gas, {ins['fg_frac'][0]:.3f} (HFO-1234yf) to {ins['fg_frac'][-1]:.3f} (HFC-125); R-410A {ins['r410a']:.3f}",
         n0(ins["fg_mid"] / 1000), f"{n0(ins['fg_low'] / 1000)} to {n0(ins['fg_high'] / 1000)}; the gas mix is not published"],
        [f"Unwrought aluminium, not alloyed (CN 7601 10)", n0(ins["alu_kg"] / 1000),
         f"{inp['inside']['alf3_kg_per_t_al'][0]} to {inp['inside']['alf3_kg_per_t_al'][1]} kg of aluminium fluoride used per tonne of aluminium smelted (prebake cells)",
         "none", f"{n0(ins['alf3'][0] / 1000)} to {n0(ins['alf3'][1] / 1000)} t of aluminium fluoride used abroad to make it; consumption, not content"],
    ]
    v["europe_inside"] = table("Fluorine inside imported goods, Modelled",
                               "How much fluorine enters the EU inside goods rather than as the material? Modelled from sourced factors, 2025 unless stated; one input moved at a time.",
                               ["Good", "EU imports, t", "Factor and source class", "Fluorine, t", "Range or note"], rows)
    no = "".join(f"<li>{escape(x['good'])}: {escape(x['why'])}.</li>" for x in inp["inside"]["no_factor"])
    v["europe_inside_text"] = (
        f"The battery estimate uses one published bill of materials (a 23.5 kWh NMC111 pack of {inp['inside']['dai_pack_kg']} kg with {inp['inside']['dai_pvdf_kg']} kg of PVDF and "
        f"{inp['inside']['dai_lipf6_kg']} kg of LiPF6), which gives {ins['per_kwh']:.3f} kg of fluorine per kWh. The German car industry association writes: “{escape(q['vda_pvdf']['text'])}”. "
        f"The design model holds {ins['dai_pvdf_g_kwh']:.0f} g of PVDF per kWh, three to ten times that range; the low case of the estimate uses the association's 15 g. {pc(ins['bat_cn'])} of the batteries came from China (battery-chain study, same Eurostat line). "
        f"No open bill of materials for the LFP cells that dominate those imports was found. The gas figure is the European Environment Agency's, whose briefing adds: "
        f"“{escape(q['eea_level']['text'])}” Later years are held on a server that refused requests on 16 December 2026. For these goods no sourced factor was found:")
    v["europe_inside_list"] = f"<ul>{no}</ul>"
    v["europe_inside_cars"] = (
        f"In 2025 the EU imported {n0(int(cars['87038010']['units']))} battery-electric cars under CN 8703 80 10 and {n0(int(cars['87036010']['units']))} plug-in hybrids under CN 8703 60 10 "
        f"(battery-chain study).")

    # plants
    rows = []
    for pl in inp["plants"]:
        rows.append([escape(pl["stage"]), escape(pl["operator"]), escape(", ".join(x for x in (pl["place"], pl["country"]) if x)), escape(pl["status"]),
                     escape(pl["capacity"] or "-"), escape(pl["output"] or "-"), escape(pl["class"]) + " " + " ".join(cite(src, s) for s in pl["sources"])])
    v["europe_plants"] = table("Plants in the EU by stage",
                               "What does the EU's own industry hold, and what does it actually produce? Plants by stage, with capacity and output kept apart. A register of what documents show, not a census.",
                               ["Stage", "Operator", "Place", "Status", "Capacity", "Output", "Class and source"], rows, numeric_from=9)
    v["europe_plants_text"] = (
        f"Minersa, whose 155,000 t a year is the largest fluorspar capacity in the register, withholds its output. Its 2025 accounts give installed capacity only, and say that “{escape(q['minersa_withheld']['text'])}” "
        f"(information on the quantities produced is particularly sensitive for reasons of competition; translation made for this note). "
        f"The industry association put European output at 240,000 t in 2012: “{escape(q['eurofluor_2012']['text'])}” "
        f"SCRREEN states: “{escape(q['scrreen_met']['text'])}” A German producer describes its own supply: “{escape(q['fcg_imports']['text'])}” "
        f"For the battery salt the only EU-funded plan found is a 45 t a year facility whose UK promoter claims: “{escape(q['fluorok']['text'])}” That is the applicant's claim, not the Commission's.")

    # links
    rows = []
    for st in ("fluorspar", "hydrogen fluoride", "aluminium fluoride", "fluoropolymers", "refrigerant gases", "battery salts and electrolyte"):
        s = k["by_stage"].get(st, {"links": 0, "named": 0, "china": 0, "china_owner": 0})
        rows.append([escape(st), str(s["links"]), str(s["named"]), str(s["china"]), str(s["china_owner"])])
    rows.append(["<strong>All stages</strong>", str(k["eu"]), str(k["named"]), str(k["china"]), str(sum(s["china_owner"] for s in k["by_stage"].values()))])
    v["europe_links"] = table("Documented sourcing links by stage",
                              "Who supplies Europe's plants, as far as documents say? Links that concern a plant in the EU or EEA, by stage: all links, links naming a seller, origin or owner, "
                              "links with a Chinese seller, origin or client, and links with a Chinese owner.",
                              ["Stage", "Links", "Naming a seller, origin or owner", "Chinese party (seller, origin or client)", "Chinese owner"], rows)
    v["europe_links_text"] = (
        f"The register in data/sourcing_links.json holds {k['all']} links read in company reports, trade-defence regulations and the press, {k['eu']} of them for plants in the EU or EEA. "
        f"The strongest are regulators' findings and announced contracts. In 2000 the Council found that the cooperating users, makers of fluorspar derivatives, had bought “{escape(q['ad2000_users']['text'])}” (recital 94). "
        f"The present-day supply relations on record run inside Europe or through ownership. Fluorsid announced in 2024: "
        f"“{escape(q['hydro_odda']['text'])}” Minersa's 2025 consolidated accounts list the South African mine Vergenoeg (94.87%) and the Spanish fluorochemicals maker Derivados del Flúor (100%) "
        f"among its subsidiaries. Alufluor's managers write (ICSOBA, 2023) that its raw material, fluorosilicic acid, is a by-product of the fertiliser industry. "
        f"No document read names the fluorspar supplier of any EU HF plant, the HF supplier of any EU fluoropolymer maker, the LiPF6 source of any EU electrolyte plant, "
        f"or any supplier of electronic-grade HF to a European chip plant; {k['silent']} links record that silence.")

    # reference sources
    ref, rr = inp["reference"], res["ref"]
    rows = [
        ["EU apparent consumption of fluorspar", f"{n0(ref['scrreen_consumption_t'])} t, {ref['scrreen_consumption_period']} (SCRREEN)",
         f"{n0(rr['app19'])} t in 2019: mine output {n0(rr['prod19'])} t (RMIS) plus imports {n0(rr['imp19'])} t less exports {n0(rr['exp19'])} t (Comext), product mass",
         "Close; SCRREEN's caption says “" + escape(q["scrreen_unit"]["text"]) + "” while its table is in tonnes, so the unit is not settled"],
        ["Import reliance, fluorspar", f"{pc(ref['scrreen_import_reliance'])} (SCRREEN and RMIS, 2016 to 2020); {pc(ref['scrreen_ir_extraction_2008_2020'], 1)} (SCRREEN, 2008 to 2020, fluorine content)",
         f"{pc(rr['ir19'])} in 2019", "Agree within the spread of years and units"],
        ["Import reliance, processing (HF, aluminium fluoride, cryolite)", f"{pc(ref['scrreen_ir_processing_2008_2020'], 2)} (SCRREEN, 2008 to 2020): a net exporter",
         f"HF exports {n0(L['28111100'][YEAR]['export_kg'] / 1000)} t against imports {n0(L['28111100'][YEAR]['kg'] / 1000)} t; aluminium fluoride exports {n0(L['28261200'][YEAR]['export_kg'] / 1000)} t against {n0(L['28261200'][YEAR]['kg'] / 1000)} t (2025)",
         "Agree: the EU sells more HF and aluminium fluoride than it buys"],
        ["EU suppliers of fluorspar", "Mexico 33%, Spain 23%, South Africa 11%, Germany 8%, China 6% (SCRREEN, 2016 to 2020, own output plus imports)",
         f"2019, same basis: Mexico {pc(rr['mx19'])}, Spain {pc(rr['es19'])}, China {pc(rr['cn19'])}", "Agree in order; years differ"],
        ["EU mine output", f"Germany and Spain {n0(ref['rmis_eu_production']['2019'])} t (2019), {n0(ref['rmis_eu_production']['2021'])} t (2021), RMIS",
         f"Germany {n0(ref['bgr_de_concentrate']['2021'])} t of concentrate in 2021 (BGR); Spain {n0(ref['igme_es_acid_caf2']['2021'])} t of acid grade as calcium fluoride (IGME)",
         "RMIS equals BGR for Germany; PRODCOM's fluorspar figure is several times higher (see above)"],
        ["China's share of world output", f"{pc(ref['rmis_china_share'])} of {ref['rmis_world_2022_mt']} Mt (RMIS dashboard, 2022)",
         f"{pc(ref['usgs_myb2022_china_share'])} of {n0(ref['usgs_myb2022_world_kt'])} thousand t (USGS Minerals Yearbook, 2022)", "Differ: different world totals and compilers for the same year"],
        ["End-of-life recycling input rate", f"{pc(ref['rmis_eol_rir'])} ({escape(ref['rmis_eol_rir_basis'])})", "no figure of this note's own", "Agree by default; the figure is old"],
        ["End uses in the EU", "SCRREEN: steel and iron making 36%, solid fluoropolymers 11% (2019); RMIS dashboard: other applications 42%, cookware, cable and membranes 15%, aluminium 8%",
         "this note gives world uses from USGS (hydrogen fluoride 51%, steel flux 23%, aluminium 19%, 2022)", "Differ: EU against world, and the two EU sources group uses differently"],
    ]
    v["europe_ref"] = table("Cross-check with the EU reference sources",
                            "Do the EU's own reference sources agree with the records used here? SCRREEN factsheet (December 2023) and the Joint Research Centre's RMIS profile against Comext, PRODCOM and national surveys.",
                            ["Figure", "SCRREEN or RMIS", "This note", "Verdict"], rows, numeric_from=9)
    def cites(*keys):
        return "; ".join(cite(src, x) for x in keys) + "."
    v["s_comext"] = cite(src, "comext") + "."
    v["s_codes"] = cites("cn2026", "taric", "hts2026", "jp2026", "cn_tariff")
    v["s_content"] = cites("ciaaw", "comext", "myb2021", "ec2020", "fluorsid_treviglio")
    v["s_inside"] = cites("dai2019", "vda2024", "eea2021", "bref_nfm")
    v["s_links"] = cites("ad_fluorspar_2000", "fluorsid_hydro", "minersa2025", "alufluor", "fcg2023")
    v["s_ref"] = cites("scrreen", "rmis", "bgr2022", "igme2021", "myb2022")
    v["s_china"] = cites("mofcom_dualuse", "mofcom_licence2025", "mofcom_58")
    v["s_prodcom"] = cite(src, "prodcom") + "."
    v["europe_china"] = (
        f"China's controls touch hydrogen fluoride but not, in the texts read, the battery salt. Its dual-use export control list, in force from 1 December 2024, includes under item 1C350 "
        f"“{escape(q['dualuse_hf']['text'])}” ({escape(q['dualuse_hf']['translation'])}; translation made for this note). China's 2025 export licence catalogue lists fluorspar among goods "
        f"that need an export licence. The battery export controls of 9 October 2025 (Announcement 2025 No. 58) list battery materials and equipment but no fluorine product, and were suspended, "
        f"according to a press report, until 10 January 2027. No document read shows a licence refused for a European buyer.")
    return v


if __name__ == "__main__":
    print("europe_layer: imported by record_fluorine.py")
