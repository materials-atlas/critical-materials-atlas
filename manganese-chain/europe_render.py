"""HTML blocks for the Europe sections of the manganese page. Read by record_manganese.py; computes nothing new."""
from __future__ import annotations

from html import escape
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import europe_section as eu  # noqa: E402
from europe_section import GROUPS, TOTAL, YEAR, FIRST, pc, t_, cn_fmt, top_text, table, tr  # noqa: E402

STAGE_LINKS = {"ore": "ore", "alloys": "ferro-alloys", "dioxide": "manganese dioxide", "sulphate": "manganese sulphate"}


def three_layers(r, w):
    """rows of the three-layer table; also written to the evidence JSON"""
    c, lc, L = r["content"], r["link_counts"], r["lines"]
    ore_cs = c["ore_content_share_year"]
    alloy_by = c["alloys_by_origin"]
    at = sum(alloy_by.values())
    akg = sum(L[g]["kg"] for g in ("femn_hc", "femn_ref", "simn"))
    acn = sum(L[g]["kg"] * L[g]["china_mass"] for g in ("femn_hc", "femn_ref", "simn")) / akg
    s24 = w["ore_output"]["2024"]["share"]
    none = {"links": 0, "named": 0, "europe": 0, "china_supply": 0, "china_owner": 0}
    return [
        {"stage": "Ore", "line": "CN 2602 00 00",
         "layer1": {"text": f'South Africa {pc(s24["South Africa"])}, Gabon {pc(s24["Gabon"])}; China {pc(s24["China"])}',
                    "basis": "2024, manganese content of mine output, share of the world total (USGS; official statistic)"},
         "layer2": {"text": (f'South Africa {pc(dict(L["ore"]["top"])["South Africa"])} and Gabon {pc(dict(L["ore"]["top"])["Gabon"])} of the mass; '
                             f'of the manganese in it (Modelled) Gabon {pc(ore_cs["Gabon"])}, South Africa {pc(ore_cs["South Africa"])}; China under 0.1%'),
                    "basis": f'{YEAR}, EU-27 imports from outside the EU, {t_(L["ore"]["kg"])} tonnes of ore (Eurostat; official statistic)'},
         "layer3": lc["ore"]},
        {"stage": "Ferromanganese and ferro-silico-manganese", "line": "CN 7202 11 20, 7202 11 80, 7202 19 00, 7202 30 00",
         "layer1": {"text": f'China {pc(w["ferroalloys_2023"]["China"])}, India {pc(w["ferroalloys_2023"]["India"])}',
                    "basis": "2023, gross weight of output, share of the world total without the United States (USGS; official statistic)"},
         "layer2": {"text": (f'of the manganese in them (Modelled) Norway {pc(alloy_by.get("Norway", 0) / at)}, India {pc(alloy_by.get("India", 0) / at)}; '
                             f'China under 0.1% of the mass'),
                    "basis": f'{YEAR}, EU-27 imports from outside the EU, {t_(akg)} tonnes of alloy (Eurostat; official statistic)'},
         "layer3": lc["ferro-alloys"]},
        {"stage": "Manganese metal", "line": "CN 8111 00 11",
         "layer1": {"text": f'China {pc(w["trade_by_weight"]["metal"]["leader_share"])} of world exports under 8111.00; no production share found',
                    "basis": f'{w["trade_year"]}, customs net weight (BACI); the industry association calls production "mostly Chinese"'},
         "layer2": {"text": f'China {pc(L["metal"]["china_mass"], 1)} of the mass',
                    "basis": f'{YEAR}, EU-27 imports from outside the EU, {t_(L["metal"]["kg"])} tonnes (Eurostat; official statistic)'},
         "layer3": none},
        {"stage": "Manganese dioxide", "line": "CN 2820 10 00 (TARIC 2820 10 00 10 for the electrolytic kind)",
         "layer1": {"text": "no world production share found", "basis": "the EU regulator gives Union figures only"},
         "layer2": {"text": f'China {pc(L["dioxide"]["china_mass"])} of the mass',
                    "basis": f'{YEAR}, EU-27 imports from outside the EU, {t_(L["dioxide"]["kg"])} tonnes, every kind of dioxide (Eurostat; official statistic)'},
         "layer3": lc["manganese dioxide"]},
        {"stage": "High-purity manganese sulphate", "line": "inside CN 2833 29 80",
         "layer1": {"text": "China 95%", "basis": "2024, output of about 90 thousand tonnes (IEA, resting on a market consultancy; estimate)"},
         "layer2": {"text": "not measurable: the line is a basket of other sulphates",
                    "basis": f'the basket held {t_(L["sulphates"]["kg"])} tonnes in {YEAR}, {pc(L["sulphates"]["china_mass"])} of it from China'},
         "layer3": lc["manganese sulphate"]},
    ]


def three_layers_table(rows):
    out = []
    for row in rows:
        l3 = row["layer3"]
        cnt = (f'{l3["links"]} link{"s" if l3["links"] != 1 else ""}; {l3["named"]} name a seller, origin or owner; {l3["china_supply"]} name a Chinese seller or origin; '
               f'{l3["china_owner"]} a Chinese owner') if l3["links"] else "no link found"
        out.append(f'<tr><th scope="row">{escape(row["stage"])}<br><span class="sub">{escape(row["line"])}</span></th>'
                   f'<td>{escape(row["layer1"]["text"])}<br><span class="sub">{escape(row["layer1"]["basis"])}</span></td>'
                   f'<td>{escape(row["layer2"]["text"])}<br><span class="sub">{escape(row["layer2"]["basis"])}</span></td>'
                   f'<td>{cnt}</td></tr>')
    return table("Does the share of world production carry through to what the EU imports and to what firms in Europe say they buy? "
                 "Layer 1: where the stage is made, with year and basis. Layer 2: what the EU's customs record, by declared origin. "
                 "Layer 3: documented links of buyers with plants in the EU or Norway, counted from the link file.",
                 "Three layers of dependence by stage",
                 ["Stage and customs line", "Layer 1: share of world production", "Layer 2: share of EU imports", "Layer 3: documented links"],
                 out, numeric_from=9)


def lines_table(r):
    rows = []
    for g in GROUPS:
        t = r["lines"][g]
        if not t["kg"]:
            continue
        codes = ", ".join(cn_fmt(c) for c in t["lines"])
        rows.append(tr(f'{escape(t["label"])}<br><span class="sub">{codes}</span>',
                       [t_(t["kg"]), f'{t["eur"] / 1e6:,.1f}', f'{t["eur_per_kg"]:.2f}', pc(t["china_mass"], 1), top_text(t["top"]),
                        top_text(t["members"]), t_(t["kg_first"])]))
    return table(f"What does the EU import under each manganese line, and from where? EU-27 imports from outside the EU in {YEAR}: tonnes of goods "
                 f"under the line (net mass of the goods, not of manganese), statistical value in EUR million, EUR per kg, China's share of the mass, "
                 f"the three leading declared origins and the three member states that declared most of the mass, with {FIRST} for comparison. "
                 "Eurostat Comext DS-045409; official statistic.",
                 "EU imports by manganese line", ["Line", "Tonnes", "EUR million", "EUR per kg", "China, share of mass", "Leading origins, share of mass",
                                                  "Declaring member states, share of mass", f"Tonnes, {FIRST}"], rows)


def ore_content_table(r):
    c, cells = r["content"], r["lines"]["ore"]
    tot = cells["kg"] / 1000
    rows = []
    for o, s in cells["top"]:
        mass = s * tot
        gr = r["ore_grades"][o]
        rows.append(tr(escape(o), [f"{mass:,.0f}", f'{cells["unit_values"][o]:.3f}', pc(gr["us_record"]), *(r3(mass * gr[k]) for k in ("floor", "us_record", "ceiling"))]))
    rest = tot - sum(s * tot for _, s in cells["top"])
    rows.append(tr("Other origins", [f"{rest:,.0f}", "", "", "", "", ""]))
    rows.append(tr("All origins", [f"{tot:,.0f}", f'{cells["eur_per_kg"]:.3f}', pc(c["ore"]["us_record"] / tot),
                                   *(r3(c["ore"][k]) for k in ("floor", "us_record", "ceiling"))]))
    return table(f"How much manganese is in the ore the EU imported in {YEAR}? Mass of the customs line by declared origin (official statistic), value "
                 "per kg as a grade signal, and the manganese in the ore under three stated grade scenarios (Modelled; tonnes of manganese). The grade "
                 "column is that of the US-record scenario.", "Manganese in EU ore imports by scenario",
                 ["Origin", "Tonnes of ore", "EUR per kg", "Grade, US-record scenario", "Manganese, floor", "Manganese, US record", "Manganese, ceiling"], rows)


def steps_table(r, f):
    o = f["ore"]["grade_classes"]
    s = f["steel"]
    g = r["us_grades"]
    ga = r["us_grades_alloys"]
    rows = [
        tr("1. Ore: grade classes", ["more than 40% manganese is high grade; 30% to 40% is medium grade; sinter about 56%; the price benchmark is 44% ore",
                                     "Eramet, registration document 2025", "company statement"], numeric=False),
        tr("2. Ore: which origin is in which class", ["Gabon, Australia and Brazil high grade; every other origin medium grade",
                                                     "Eramet for Gabon and Australia; US import lines for Brazil", "company statement; assumption for the rest"], numeric=False),
        tr("3. Ore: measured grade by origin", [f'US imports 2022 and 2023: Gabon {pc(g["Gabon"]["pooled"], 1)} (years {pc(g["Gabon"]["low"])} and {pc(g["Gabon"]["high"])}), '
                                                f'South Africa {pc(g["South Africa"]["pooled"], 1)}, Mexico {pc(g["Mexico"]["pooled"], 1)}',
                                                "USGS Minerals Yearbook 2023, table 5", "official statistic (another market's imports)"], numeric=False),
        tr("4. Ore: three scenarios", ["floor: each class at its lower edge (40% and 30%); US record: step 3 where the United States imported at least 1,000 tonnes, "
                                       "else 44% or 35%; ceiling: 56% and 40%", "this study", "Modelled"], numeric=False),
        tr("5. Ferromanganese and ferro-silico-manganese: grade by origin",
           [f'manganese content of US imports by origin, 2022 and 2023 together (ferromanganese: Norway {pc(ga["femn"]["Norway"]["pooled"])}, India {pc(ga["femn"]["India"]["pooled"])}, '
            f'Malaysia {pc(ga["femn"]["Malaysia"]["pooled"])}; ferro-silico-manganese: Norway {pc(ga["simn"]["Norway"]["pooled"])}, India {pc(ga["simn"]["India"]["pooled"])}, '
            f'Georgia {pc(ga["simn"]["Georgia"]["pooled"])}); the range takes the lower and higher year', "USGS Minerals Yearbook 2023, table 5", "official statistic; Modelled when applied to the EU"], numeric=False),
        tr("6. Manganese metal and dioxide", ["metal counted at its mass; dioxide at 63.2% (the share of manganese in MnO2)", "chemistry; US tariff line texts", "Modelled"], numeric=False),
        tr("7. Steel", [f'carbon and alloy steel {s["carbon_and_alloy_steel"]["low"] * 1000:.1f} to {s["carbon_and_alloy_steel"]["high"] * 1000:.1f} kg of manganese per tonne '
                        f'(70% of 6 to 9 kg used per tonne stays in the steel); stainless 300 series {pc(s["stainless_300"]["low"], 2)} to {pc(s["stainless_300"]["high"], 2)}, '
                        f'200 series {pc(s["stainless_200"]["low"], 1)} to {pc(s["stainless_200"]["high"], 1)}; share of 200 series in stainless imports 0%, 10% or 25%',
                        "SCRREEN 2025 quoting USGS; Aperam and Outokumpu data sheets", "quotation; company specification; assumption"], numeric=False),
        tr("8. NMC cathode material", ["NMC811 5.6%, NMC622 11.3%, NMC111 19.0% manganese by mass", "chemistry", "Modelled"], numeric=False),
    ]
    return table("How is customs mass turned into manganese content on this page? The conversion steps, each with its source and class of evidence.",
                 "Conversion steps from mass to manganese content", ["Step", "Value", "Source", "Class"], rows, numeric_from=9)


def alloys_content_table(r):
    c = r["content"]
    rows = []
    for key, label in (("femn", "Ferromanganese (both lines)"), ("simn", "Ferro-silico-manganese")):
        a = c[key]
        rows.append(tr(label, [f'{a["mass_t"]:,.0f}', pc(a["recorded_mass_share"]), r3(a["low"]), r3(a["central"]), r3(a["high"])]))
    rows.append(tr("Manganese metal (8111 00 11)", [f'{r["lines"]["metal"]["kg"] / 1000:,.0f}', "", "", r3(c["metal_t"]), ""]))
    rows.append(tr("Manganese dioxide (2820 10 00)", [f'{r["lines"]["dioxide"]["kg"] / 1000:,.0f}', "", "", r3(c["dioxide_t"]), ""]))
    return table(f"How much manganese is in the alloys, metal and dioxide the EU imported in {YEAR}? Tonnes of goods (official statistic) and tonnes of "
                 "manganese (Modelled): the low and high columns take, for each origin, the lower and the higher of the two US years. The second column "
                 "is the share of the mass from origins with a US record of at least 1,000 tonnes.", "Manganese in EU alloy imports",
                 ["Product", "Tonnes of goods", "Mass with a US grade record", "Manganese, low", "Manganese, central", "Manganese, high"], rows)


def customs_table(lines):
    rows = []
    for l in lines["lines"]:
        rows.append(f'<tr><th scope="row">{escape(l["product"])}<br><span class="sub">HS {escape(l["hs6"])}: “{escape(l["hs_text"])}”</span></th>'
                    f'<td>{escape(l["cn8"])}</td><td>{escape(l["taric10"])}</td><td>{escape(l["us_hts10"])}</td><td>{escape(l["japan9"])}</td>'
                    f'<td>{escape(l["china10"])}</td><td>{escape(l["still_mixes"])}</td></tr>')
    return table("How finely can each manganese product be followed in the customs schedules? HS subheading with its legal text, then the EU's CN8 and "
                 "TARIC10, the US ten-digit line, Japan's nine-digit line and China's ten-digit line, and what the finest line still mixes.",
                 "Finest customs split by product", ["Product", "EU CN8 (2026)", "EU TARIC10", "US HTS10", "Japan 9-digit", "China 10-digit", "What still mixes"],
                 rows, numeric_from=9)


def plants_table(p):
    rows = []
    for x in p["plants"]:
        src = " ".join(f'<a href="{escape(p["sources"][k]["url"], quote=True)}">[{i + 1}]</a>' for i, k in enumerate(x["sources"]))
        rows.append(f'<tr><th scope="row">{escape(x["operator"])}<br><span class="sub">{escape(x["place"])} ({escape(x["country"])})</span></th>'
                    f'<td>{escape(x["stage"])}: {escape(x["product"])}</td><td>{escape(x["status"])}</td><td>{escape(x["capacity"])}</td>'
                    f'<td>{escape(x["output"])}</td><td>{escape(x["feed"])}</td><td>{escape(x["class"])} {src}</td></tr>')
    return table("Which plants in the EU and Norway make a manganese product, and what do they publish? Capacity and output are kept apart; "
                 "capacity is not output.", "Plant register", ["Operator and place", "Stage and product", "Status, with dates", "Capacity",
                                                                "Output", "Feed", "Class and sources"], rows, numeric_from=9)


def prodcom_table(r):
    labels = {"ore": "Manganese ore (07.29.19.15 to 2024; 07.29.09.15 from 2025)", "femn": "Ferromanganese, all three codes (24.10.12.10, .20, .25)",
              "simn": "Ferro-silico-manganese (24.10.12.45)", "dioxide": "Manganese dioxide (20.12.12.10)", "metal": "Unwrought manganese and powders (24.45.30.85)"}
    years = [str(y) for y in range(2019, int(YEAR) + 1)]
    rows = []
    for k, lab in labels.items():
        cells = []
        for y in years:
            v = r["prodcom"][k].get(y)
            if not v:
                cells.append("not published")
                continue
            note = ""
            if v["flags"]:
                fl = ", ".join({":C": "confidential", ":E": "estimate", ":R": "rounded", ":U": "low reliability"}.get(x, x) for x in v["flags"])
                note = f'<br><span class="sub">{fl}{" to " + t_(sum(v["bases"])) + " t" if v["bases"] else ""}</span>'
            cells.append(f'{t_(v["kg"])}{note}')
        rows.append(tr(escape(lab), cells))
    return table("How much did the EU-27 itself sell of each manganese product? PRODCOM sold production, tonnes of product, with Eurostat's flags; a "
                 "rounded figure carries its rounding base. Eurostat DS-059358 (to 2024) and DS-059367 (2025); official statistic.",
                 "EU sold production of manganese products", ["Product"] + years, rows)


def safeguard_table(r):
    s = r["safeguard"]
    m = s["months"]
    rows = []
    for key, lab in (("femn", "Ferromanganese (7202 11, 7202 19)"), ("simn", "Ferro-silico-manganese (7202 30)"), ("ore", "Manganese ore (2602, not under the safeguard)")):
        for o in (TOTAL, "Norway", "India", "Georgia", "South Africa", "Malaysia", "Gabon"):
            v = s["lines"][key][o]
            if max(v["before_kg"], v["after_kg"]) < 0.03 * s["lines"][key][TOTAL]["before_kg"]:
                continue
            name = "All origins" if o == TOTAL else o
            rows.append(tr(f'{escape(lab)}: {escape(name)}', [t_(v["before_kg"]), t_(v["after_kg"]), f'{100 * v["change"]:+.0f}%'.replace("-", "−")]))
    return table(f"What did EU imports do after the tariff quotas began on 18 November 2025? EU-27 imports from outside the EU, tonnes, "
                 f"{month_name(m[2])} to {month_name(m[3])} (after) against {month_name(m[0])} to {month_name(m[1])} (before); origins with at least 3% of "
                 "the line's mass before, before or after. Eurostat Comext DS-045409, monthly; official statistic. The record shows what followed, not why.",
                 "EU imports before and after the safeguard", ["Product and origin", "Tonnes, before", "Tonnes, after", "Change"], rows)


def month_name(m):
    y, mm = m.split("-")
    return ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][int(mm) - 1] + " " + y


def emd_table(r):
    e = r["emd"]["annual"]
    rows = [tr(y, [t_(v["total_kg"]), t_(v["china_kg"]), pc(v["china_kg"] / v["total_kg"]) if v["total_kg"] else ""]) for y, v in e.items()]
    return table("How much manganese dioxide did the EU import from China before and after the anti-dumping duties of October 2023 and March 2024? "
                 "EU-27 imports under CN 2820 10 00 (every kind of dioxide), tonnes. Eurostat Comext DS-045409; official statistic.",
                 "EU imports of manganese dioxide", ["Year", "Tonnes, all origins", "Tonnes from China", "China, share of mass"], rows)


def inside_table(r):
    i = r["inside"]
    cs, ss, nm = i["carbon_steel"], i["stainless"], i["nmc"]
    rows = [
        tr("Carbon and alloy steel, headings 7206 to 7217 and 7224 to 7229", [t_(cs["kg"]), t_(cs["exports_kg"]), f'{r3(cs["low"])} to {r3(cs["high"])}']),
        tr("Stainless steel, headings 7218 to 7223", [t_(ss["kg"]), t_(ss["exports_kg"]),
                                                       f'{r3(ss["scenarios"]["0.0"]["low"])} to {r3(ss["scenarios"]["0.25"]["high"])}']),
        tr(f'NMC cathode material, 2841 90 40, {month_name(nm["months"][0])} to {month_name(nm["months"][1])}', [t_(nm["kg"]), "", f'{r3(nm["low"])} to {r3(nm["high"])}']),
        tr("For comparison: manganese in ore, alloys, metal and dioxide imported directly (US-record scenario for ore, central estimate for alloys)", ["", "", r3(i["direct_central"])]),
    ]
    return table(f"How much manganese enters the EU inside imported goods, beside the manganese products themselves? EU-27 imports and exports in {YEAR} "
                 "(tonnes of goods; official statistic) and the manganese in the imports (tonnes; Modelled, from the factors in the conversion table; "
                 "each range sets every factor low together and high together).", "Manganese inside imported goods", ["Goods", "Tonnes imported", "Tonnes exported", "Manganese in the imports, tonnes"], rows)


def no_factor_table(r):
    i = r["inside"]
    lab = {"850760": "Lithium-ion accumulators (8507 60)", "850610": "Manganese dioxide primary cells (8506 10)", "76": "Aluminium and articles (chapter 76)",
           "73": "Articles of iron or steel (chapter 73)", "84": "Machinery (chapter 84)", "85": "Electrical machinery (chapter 85)", "87": "Vehicles (chapter 87)"}
    rows = [tr(lab[c], [t_(i["no_factor"][c]), f'{i["no_factor_value"][c] / 1e9:,.1f}']) for c in lab]
    return table(f"Which imported goods carry manganese but have no sourced factor on this page? EU-27 imports from outside the EU in {YEAR}, tonnes of "
                 "goods and EUR billion; official statistic. The manganese in them is not estimated.", "Goods with no sourced manganese factor",
                 ["Goods", "Tonnes", "EUR billion"], rows)


def crosscheck_table(r, w):
    ref = r["ref"]
    s25, s23, rm, crm, msa = ref["scrreen_2025"], ref["scrreen_2023"], ref["rmis"], ref["crm_2023"], ref["msa_2020"]
    c = r["content"]
    cs = c["ore_content_share_2020_2024"]
    ms = c["ore_mass_share_2020_2024"]
    s24 = w["ore_output"]["2024"]["share"]
    scr_imp = {k: s25["extraction"]["eu_suppliers"][k] / (100 - s25["extraction"]["eu_suppliers"]["Romania"]) for k in ("Gabon", "South Africa")}
    mine, imp = s25["eu_mine_output_t_per_year_2019_2023"], s25["eu_ore_imports_mn_t_per_year_2019_2024"]
    rel_own = imp / (imp + mine)
    rel_lo = c["ore_avg_2019_2024"]["floor"] / (c["ore_avg_2019_2024"]["floor"] + mine)
    rel_hi = max(c["ore_avg_2019_2024"].values()) / (max(c["ore_avg_2019_2024"].values()) + mine)
    rows = [
        ("EU ore imports by supplier", f'Gabon {s25["extraction"]["eu_suppliers"]["Gabon"]}%, South Africa {s25["extraction"]["eu_suppliers"]["South Africa"]}%, Brazil {s25["extraction"]["eu_suppliers"]["Brazil"]}%, Romania {s25["extraction"]["eu_suppliers"]["Romania"]}% (2020 to 2024, manganese content, EU output included); RMIS: South Africa 41%, Gabon 39%, Brazil 8%',
         f'2020 to 2024, imports only: by mass Gabon {pc(ms["Gabon"])}, South Africa {pc(ms["South Africa"])}; by manganese content (Modelled, US-record scenario) Gabon {pc(cs["Gabon"])}, South Africa {pc(cs["South Africa"])}',
         f"Taken as shares of imports alone (Romania left out) the factsheet's figures become Gabon {pc(scr_imp['Gabon'])} and South Africa {pc(scr_imp['South Africa'])}: close to this page's shares by mass, not by content (see below). RMIS repeats the 2023 study's shares, close to the 2016 to 2020 average of the 2023 factsheet (South Africa 42%, Gabon 40%)."),
        ("Manganese in ore imports, per year", f'about {s25["eu_ore_imports_mn_t_per_year_2019_2024"] / 1000:,.0f} thousand tonnes a year, average 2019 to 2024',
         f'{c["ore_avg_2019_2024"]["floor"] / 1000:,.0f} thousand tonnes a year over the same years in the floor scenario, {c["ore_avg_2019_2024"]["ceiling"] / 1000:,.0f} in the ceiling and {c["ore_avg_2019_2024"]["us_record"] / 1000:,.0f} in the US-record scenario (Modelled)',
         "Differ: the factsheet's figure is below even the floor scenario. The factsheet does not print its conversion factors."),
        ("Import reliance, extraction", f'{s25["extraction"]["import_reliance"]}% (2025 factsheet), {s23["extraction"]["import_reliance"]}% (2023), {rm["import_reliance_extraction"]}% (RMIS), {crm["import_reliance_extraction"]}% (2023 criticality study)',
         f'EU mine output about {s25["eu_mine_output_t_per_year_2019_2023"] / 1000:.1f} thousand tonnes a year in 2019 to 2023 (factsheet; it does not say whether of ore or of manganese); '
         f'manganese imported in ore, 2019 to 2024: {s25["eu_ore_imports_mn_t_per_year_2019_2024"] / 1000:,.0f} thousand tonnes a year (factsheet), '
         f'{c["ore_avg_2019_2024"]["floor"] / 1000:,.0f} to {max(c["ore_avg_2019_2024"].values()) / 1000:,.0f} thousand (this page, Modelled)',
         f'Agree: on the factsheet\'s own two figures, imports are {pc(rel_own)} of mine output plus imports, as in its import reliance of {s25["extraction"]["import_reliance"]}%; '
         f'with this page\'s import range the share is {pc(rel_lo)} to {pc(rel_hi)}, even if the 10.5 thousand tonnes were all manganese.'),
        ("EU suppliers of processed manganese", "Norway 25%, India 17%, Ukraine 15%, France 11%, South Africa 7%, Spain 6% (2020 to 2024, manganese content; EU producers counted as suppliers); RMIS: Norway 21%, Ukraine 19%, Spain 14%",
         f'{YEAR}, alloys imported from outside the EU only, manganese content (Modelled): Norway {pc(c["alloys_by_origin"]["Norway"] / sum(c["alloys_by_origin"].values()))}, India {pc(c["alloys_by_origin"]["India"] / sum(c["alloys_by_origin"].values()))}',
         "Differ by scope and year: the reference sources include EU producers and manganese dioxide and average 2020 to 2024, when Ukraine still shipped; this page shows imports in 2025."),
        ("Import reliance, processing", f'{s25["processing"]["import_reliance"]}% (2025 factsheet), {s23["processing"]["import_reliance"]}% (2023), {rm["import_reliance_processing"]}% (RMIS)',
         "no comparable figure: EU alloy output is published only rounded or as a total of all ferro-alloys (table of sold production below)", "Between the two editions Union output of the ferro-alloys fell in the safeguard record; the factsheets do not explain the change."),
        ("World mine output", f'South Africa {s25["extraction"]["producers"]["South Africa"]}%, Gabon {s25["extraction"]["producers"]["Gabon"]}%, Australia {s25["extraction"]["producers"]["Australia"]}% (2020 to 2024 average)',
         f'South Africa {pc(s24["South Africa"])}, Gabon {pc(s24["Gabon"])}, Australia {pc(s24["Australia"])} (2024, USGS, manganese content)', "Differ by years and source: USGS records that a cyclone suspended operations in northern Australia during 2024; the factsheet rests on World Mining Data."),
        ("World processing", f'China {s25["processing"]["producers"]["China"]}%, India {s25["processing"]["producers"]["India"]}% (2020 to 2024); 2023 study: China 58.2%', f'China {pc(w["ferroalloys_2023"]["China"])}, India {pc(w["ferroalloys_2023"]["India"])} of alloy output (2023, USGS, gross weight)',
         "Same order; the shares differ by basis (content against gross weight) and years."),
        ("High-purity manganese", "over 90% refined in China", "IEA: China 95% of high-purity sulphate output in 2024", "Agree."),
        ("End-of-life recycling input rate", f'{s23["eol_rir"]}% (Material System Analysis 2020, flows of 2016); collection rate {msa["collection_rate"]}%, end-of-life recycling rate {msa["eol_rr"]}%', "not on the earlier page; added here", "Added. Most manganese returns inside steel scrap; the rate counts what is recovered as manganese."),
        ("EU end uses", "building and construction 43%, transport 20%, engineering 17%, metalware 14%, batteries 2% (2023 factsheet; RMIS the same)", "world shares only on the earlier page", "Added; the factsheet itself treats EU and world end uses as similar."),
    ]
    out = [f'<tr><th scope="row">{escape(a)}</th><td>{escape(b)}</td><td>{escape(c_)}</td><td>{escape(d)}</td></tr>' for a, b, c_, d in rows]
    return table("Do the EU's two reference sources agree with this page? The SCRREEN factsheets (2025 and 2023 editions) and the Commission's Raw "
                 "Materials Information System, figure by figure, with the reason where they differ.", "Cross-check against the EU reference sources",
                 ["Figure", "EU reference sources", "This page", "Agreement, or why they differ"], out, numeric_from=9)


def links_table(links):
    S = links["sources"]
    rows = []
    for l in links["links"]:
        s = S[l["source"]]
        q = escape(l["quote"]) + (f'<br><span class="sub">{escape(l["translation"])}</span>' if l["translation"] else "")
        rows.append(f'<tr><th scope="row">{escape(l["buyer"])}<br><span class="sub">{escape(l["buyer_country"])}</span></th>'
                    f'<td>{escape(l["seller"])}<br><span class="sub">{escape(l["seller_country"])}</span></td><td>{escape(l["stage"])}; {escape(l["relation"])}; {escape(l["period"])}; '
                    f'share: {escape(l["share"])}</td><td>“{q}”</td><td>{escape(l["class"])}; <a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a>, {escape(l["locator"])}</td></tr>')
    return table("Who in Europe is documented as buying from whom? Each link as the source states it, with its class of evidence. A list of what public "
                 "documents say, not a census of supply relations.", "Documented sourcing links",
                 ["Buyer", "Seller, origin or owner", "Stage, relation, period, share", "Words of the source", "Class and source"], rows, numeric_from=9)


def k_(tonnes, places=0):
    """a Modelled tonnage in thousand tonnes"""
    return f"{tonnes / 1000:,.{places}f}"


def r3(tonnes):
    """a Modelled tonnage rounded to the nearest thousand tonnes, for tables"""
    return f"{round(tonnes, -3):,.0f}"


def small(share):
    return "under 0.1%" if share < 0.001 else pc(share, 1)


def src_link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>.'


def signed(x):
    return f"{100 * x:+.0f}%".replace("-", "−")


def fall(x):
    """a change as 'X% lower' or 'X% higher'"""
    return f"{abs(100 * x):.0f}% {'lower' if x < 0 else 'higher'}"


def europe_values(e, w):
    L, c, i = e["lines"], e["content"], e["inside"]
    tc = e["trade_cases"]
    sg, sg9 = e["safeguard"]["lines"], e["safeguard_jan_sep"]
    links = eu.read_json("sourcing_links.json")
    ref = e["ref"]
    year = YEAR
    top = lambda g: dict(L[g]["top"])
    mem = lambda g: dict(L[g]["members"])
    femn_kg = L["femn_hc"]["kg"] + L["femn_ref"]["kg"]
    femn_no = (L["femn_hc"]["kg"] * top("femn_hc").get("Norway", 0) + L["femn_ref"]["kg"] * top("femn_ref").get("Norway", 0)) / femn_kg
    femn_in = (L["femn_hc"]["kg"] * top("femn_hc").get("India", 0) + L["femn_ref"]["kg"] * top("femn_ref").get("India", 0)) / femn_kg
    alloys_kg = femn_kg + L["simn"]["kg"]
    alloy_cn = sum(L[g]["kg"] * L[g]["china_mass"] for g in ("femn_hc", "femn_ref", "simn")) / alloys_kg
    ab = c["alloys_by_origin"]
    abt = sum(ab.values())
    ore_lo = min(c["ore"].values())
    ore_hi = max(c["ore"].values())
    ocs = c["ore_content_share_year"]
    mo = e["safeguard"]["months"]
    uv_prem = [y for y in [str(x) for x in range(2019, int(year))] if e["uv_ore"][y]["Gabon"] > e["uv_ore"][y]["South Africa"]]
    uv_years = f"{uv_prem[0]} to {uv_prem[-1]}" if uv_prem and len(uv_prem) == int(uv_prem[-1]) - int(uv_prem[0]) + 1 else ", ".join(uv_prem)
    sc = tc["safeguard"]
    q = {(row["product"], row["origin"]): float(row["year1_t"]) for row in e["quotas"]}
    emd_a = e["emd"]["annual"]
    emd_m = e["emd"]["monthly_avg_china_kg"]
    scr = ref["scrreen_2025"]
    avg_mass = c["ore_avg_mass_2019_2024_t"]
    scr_grade = scr["eu_ore_imports_mn_t_per_year_2019_2024"] / avg_mass
    ms = c["ore_mass_share_2020_2024"]
    cs20 = c["ore_content_share_2020_2024"]
    scr_ro = scr["extraction"]["eu_suppliers"]["Romania"]
    scr_ga_imp = scr["extraction"]["eu_suppliers"]["Gabon"] / (100 - scr_ro)
    scr_sa_imp = scr["extraction"]["eu_suppliers"]["South Africa"] / (100 - scr_ro)
    sgl = e["safeguard"]["lines"]
    nl = {g: mem(g).get("Netherlands", 0) for g in ("femn_hc", "femn_ref", "simn", "metal")}
    for g in ("femn_hc", "femn_ref", "simn", "metal"):
        if max(mem(g), key=mem(g).get) != "Netherlands":
            raise SystemExit("manganese page text no longer matches the data: the Netherlands is not the largest declarant of " + g)
    alloys_nl = sum(L[g]["kg"] * nl[g] for g in ("femn_hc", "femn_ref", "simn")) / sum(L[g]["kg"] for g in ("femn_hc", "femn_ref", "simn"))
    for o in ("Norway", "India", "Malaysia", "South Africa"):
        if sgl["femn"][o]["change"] >= 0:
            raise SystemExit("manganese page text no longer matches the data: ferromanganese from " + o + " did not fall")
    if not (sgl["simn"]["South Africa"]["change"] > 0 and sgl["simn"]["Malaysia"]["change"] > 0 and sgl["simn"]["Norway"]["change"] < 0 and sgl["simn"]["India"]["change"] < 0):
        raise SystemExit("manganese page text no longer matches the data: ferro-silico-manganese changes by origin")
    metal_heading = L["metal"]["kg"] + L["scrap"]["kg"] + L["articles"]["kg"]
    steel_lo, steel_hi = i["steel_range"]
    nmc = i["nmc"]
    sis = e["sister"]

    answer = (f'For the two products that carry most of its manganese, the EU depends on a few countries but not on China: in {year} South Africa and Gabon '
              f'supplied {pc(top("ore")["South Africa"] + top("ore")["Gabon"])} of the ore it imported by weight, and Norway and India '
              f'{pc((ab["Norway"] + ab["India"]) / abt)} of the manganese in its ferromanganese and ferro-silico-manganese imports (Modelled), with China '
              f'under 1% of either. China, which made {pc(w["ferroalloys_2023"]["China"])} of the world\'s manganese alloy in 2023, holds the smaller stages '
              f'instead: it supplied {pc(L["metal"]["china_mass"])} of the EU\'s imports of unwrought manganese metal and {pc(L["dioxide"]["china_mass"])} of its '
              f'manganese dioxide in {year}, and the IEA puts it at 95% of world output of battery-grade sulphate, a product EU customs cannot isolate. '
              f'Europe\'s own industry has shrunk: the Union producers of the ferro-alloys under the 2025 safeguard made {sc["union_production_t"]["2024"]:,} tonnes '
              f'in 2024 against {sc["union_production_t"]["2019"]:,} in 2019 (all those ferro-alloys together), while the documented links tie Norway\'s smelters '
              f'to Gabonese ore from their own group and Europe\'s alkaline-battery makers to dioxide from Greece, Spain and China.')

    findings = [
        ("Ore (official statistic; content Modelled).", f'The EU imported {t_(L["ore"]["kg"])} tonnes of manganese ore in {year}, {fall(L["ore"]["kg"] / L["ore"]["kg_first"] - 1)} than in {FIRST}: '
         f'South Africa {pc(top("ore")["South Africa"])} and Gabon {pc(top("ore")["Gabon"])} by mass. By manganese content Gabon leads in all three grade scenarios '
         f'({pc(ocs["Gabon"])} against {pc(ocs["South Africa"])} in the US-record one). The ore held {k_(ore_lo)} to {k_(ore_hi)} thousand tonnes of manganese. China supplied {t_(L["ore"]["china_mass"] * L["ore"]["kg"])} tonnes.'),
        ("Alloys (official statistic; content Modelled).", f'Ferromanganese and ferro-silico-manganese imports were {t_(alloys_kg)} tonnes in {year}, China {small(alloy_cn)} of the mass. '
         f'Norway supplied {pc(ab["Norway"] / abt)} and India {pc(ab["India"] / abt)} of the manganese in them; Georgia {pc(ab["Georgia"] / abt)}.'),
        ("Metal and dioxide (official statistic).", f'China supplied {pc(L["metal"]["china_mass"], 1)} of the {t_(L["metal"]["kg"])} tonnes of unwrought manganese and powders imported in {year}, '
         f'and {pc(L["dioxide"]["china_mass"])} of the {t_(L["dioxide"]["kg"])} tonnes of manganese dioxide.'),
        ("Electrolytic dioxide (regulator's finding; official statistic).", f'After anti-dumping duties from October 2023, imports of manganese dioxide from China fell from '
         f'{t_(emd_a["2022"]["china_kg"])} tonnes in 2022 to {t_(emd_a[year]["china_kg"])} in {year}. The two Union producers, in Greece and Spain, made [25.0 to 27.0] million kg in 2022.'),
        ("The safeguard (official status; official statistic).", f'Tariff quotas on ferro-alloys apply from 18 November 2025. From January to October 2026 ferromanganese imports were '
         f'{fall(sg["femn"][TOTAL]["change"])} than a year earlier and ferro-silico-manganese imports {fall(sg["simn"][TOTAL]["change"])}; the record does not show the cause.'),
        ("Europe's own output (regulator's finding; company statement).", f'Union output of the ferro-alloys under the safeguard fell from {sc["union_production_t"]["2019"]:,} tonnes in 2019 to '
         f'{sc["union_production_t"]["2024"]:,} in 2024. Eramet states that its three Norwegian smelters have 555,000 tonnes of alloy capacity a year (registration document 2025) and use close to 1 million tonnes of ore a year, more than half from its Comilog mine in Gabon. '
         f'A Belgian plant makes high-purity sulphate (company); a Czech project plans to start production in 2032.'),
        ("Inside goods (Modelled).", f'The steel the EU imported in {year} carried about {k_(i["steel_central"])} thousand tonnes of manganese ({k_(steel_lo)} to {k_(steel_hi)} thousand), '
         f'{pc(i["steel_over_direct"])} of the manganese imported directly in ore, alloys, metal and dioxide.'),
        ("Documented links (company statements; regulator's findings).", f'{e["n_links"]} links were found, {e["n_links_europe"]} for plants in the EU or Norway; '
         f'{e["n_links_china"]} name a Chinese origin, both for electrolytic dioxide; none names a Chinese owner of a plant in Europe.'),
        ("Reference sources (official study).", f'The SCRREEN factsheet\'s ore suppliers by content, Gabon {scr["extraction"]["eu_suppliers"]["Gabon"]}% and South Africa {scr["extraction"]["eu_suppliers"]["South Africa"]}%, '
         f'include the EU\'s own output (Romania {scr_ro}%); as shares of imports alone ({pc(scr_ga_imp)} and {pc(scr_sa_imp)}) they are close to this page\'s shares by mass, '
         f'{pc(ms["Gabon"])} and {pc(ms["South Africa"])} in 2020 to 2024, not to its content estimate. Its 212 thousand tonnes of manganese a year in imported ore (2019 to 2024) implies a grade of {pc(scr_grade)}, below every scenario here.'),
    ]
    findings_html = "\n".join(f"    <li><strong>{escape(a)}</strong> {escape(b)}</li>" for a, b in findings)

    v = {
        "answer": escape(answer), "findings": findings_html, "year": year, "first": FIRST,
        "eurostat_update": "updates of 15 and 16 December 2026" if len(e["eurostat_updates"]) > 1 else "update of 16 December 2026",
        "latest_month": month_name(e["latest_month"]), "latest_month_name": month_name(e["latest_month"]),
        "three_layers_table": three_layers_table(e["three_layers"]),
        "s_links": src_link("data/sourcing_links.json", "Sourcing links, with the words of each source"),
        "alloy_cn_mass": small(alloy_cn), "metal_cn": pc(L["metal"]["china_mass"]),
        "n_links": e["n_links"], "n_links_europe": e["n_links_europe"], "n_links_china": ["none", "one", "two", "three"][e["n_links_china"]] if e["n_links_china"] < 4 else e["n_links_china"],
        "lines_table": lines_table(e),
        "ore_fr": pc(mem("ore")["France"]), "ore_es": pc(mem("ore")["Spain"]), "simn_nl": pc(mem("simn")["Netherlands"]), "metal_nl": pc(mem("metal")["Netherlands"]),
        "ore_fall": pc(1 - L["ore"]["kg"] / L["ore"]["kg_first"]),
        "s_comext": src_link("https://ec.europa.eu/eurostat/databrowser/view/ds-045409/default/table?lang=en", "Eurostat Comext DS-045409, EU trade since 1988 by HS2-4-6 and CN8"),
        "alloys_t": t_(alloys_kg), "femn_no": pc(femn_no), "simn_no": pc(top("simn")["Norway"]), "femn_in": pc(femn_in), "simn_in": pc(top("simn")["India"]),
        "simn_rev": f'{abs(L["simn"]["kg"] / 1000 - sis["steel_alloys_chain"]["imports_2025_t"]["simn"]):,.0f}',
        "metal_t": t_(L["metal"]["kg"]), "metal_t_first": t_(L["metal"]["kg_first"]), "dio_t": t_(L["dioxide"]["kg"]), "sulph_t": t_(L["sulphates"]["kg"]),
        "steps_table": steps_table(e, eu.read_json("content_factors.json")), "ore_content_table": ore_content_table(e),
        "ore_mn_lo": k_(ore_lo), "ore_mn_hi": k_(ore_hi), "ore_sa_mass": pc(top("ore")["South Africa"]), "ore_ga_mass": pc(top("ore")["Gabon"]),
        "ore_ga_content": pc(ocs["Gabon"]), "ore_sa_content": pc(ocs["South Africa"]), "uv_years": uv_years,
        "uv_ga": f'{L["ore"]["unit_values"]["Gabon"]:.3f}', "uv_sa": f'{L["ore"]["unit_values"]["South Africa"]:.3f}',
        "alloys_content_table": alloys_content_table(e), "alloy_mn": k_(c["alloys_central"]), "alloy_mn_lo": k_(c["alloys_low"]), "alloy_mn_hi": k_(c["alloys_high"]),
        "alloy_no_c": pc(ab["Norway"] / abt), "alloy_in_c": pc(ab["India"] / abt), "direct_mn": f'{i["direct_central"] / 1e6:.2f}',
        "customs_table": customs_table(e["customs_lines"]), "emd_reg_cn": f'{tc["emd"]["imports_china_kg"]["2022"]:,}', "emd_cn22": f'{emd_a["2022"]["china_kg"]:,}',
        "plants_table": plants_table(e["plants"]), "prodcom_table": prodcom_table(e),
        "sg_p19": f'{sc["union_production_t"]["2019"]:,}', "sg_p24": f'{sc["union_production_t"]["2024"]:,}', "sg_c19": f'{sc["union_capacity_t"]["2019"]:,}', "sg_c24": f'{sc["union_capacity_t"]["2024"]:,}',
        "s_safeguard": src_link(tc["sources"]["safeguard_2025"]["url"], "Implementing Regulation (EU) 2025/2351, ferro-alloys safeguard"),
        "s_prodcom": src_link("https://ec.europa.eu/eurostat/databrowser/view/ds-059358/default/table?lang=en", "Eurostat PRODCOM DS-059358 and DS-059367, sold production"),
        "q_femn_no": f'{q[("Ferro-Manganese", "Norway")]:,.0f}', "q_femn_in": f'{q[("Ferro-Manganese", "India")]:,.0f}',
        "q_simn_no": f'{q[("Ferro-Silico-Manganese", "Norway")]:,.0f}', "q_simn_in": f'{q[("Ferro-Silico-Manganese", "India")]:,.0f}',
        "safeguard_table": safeguard_table(e), "sg_femn": pc(-sg["femn"][TOTAL]["change"]),
        "sg_femn_no": pc(-sg["femn"]["Norway"]["change"]), "sg_femn_in": pc(-sg["femn"]["India"]["change"]), "sg_femn_my": pc(-sg["femn"]["Malaysia"]["change"]),
        "sg_femn_za": pc(-sg["femn"]["South Africa"]["change"]), "sg_simn_in": pc(-sg["simn"]["India"]["change"]),
        "sg_simn_za_b": k_(sg["simn"]["South Africa"]["before_kg"] / 1000), "sg_simn_za_a": k_(sg["simn"]["South Africa"]["after_kg"] / 1000),
        "sg_simn_my_b": k_(sg["simn"]["Malaysia"]["before_kg"] / 1000), "sg_simn_my_a": k_(sg["simn"]["Malaysia"]["after_kg"] / 1000),
        "femn_hc_nl": pc(nl["femn_hc"]), "femn_ref_nl": pc(nl["femn_ref"]), "alloys_nl": pc(alloys_nl),
        "scr_ga": f'{scr["extraction"]["eu_suppliers"]["Gabon"]}%', "scr_sa": f'{scr["extraction"]["eu_suppliers"]["South Africa"]}%', "scr_ro": f'{scr_ro}%',
        "scr_ga_imp": pc(scr_ga_imp), "scr_sa_imp": pc(scr_sa_imp), "cs_ga": pc(cs20["Gabon"]), "cs_sa": pc(cs20["South Africa"]),
        "ore_avg_mass": f'{avg_mass / 1000:,.0f}',
        "us_ga_lo": pc(e["us_grades"]["Gabon"]["low"], 1), "us_ga_hi": pc(e["us_grades"]["Gabon"]["high"], 1), "us_ga": pc(e["us_grades"]["Gabon"]["pooled"], 1),
        "ore_us_k": k_(c["ore"]["us_record"]), "ore_ceil_k": k_(c["ore"]["ceiling"]),
        "sg_simn": fall(sg["simn"][TOTAL]["change"]), "sg_simn_no": pc(-sg["simn"]["Norway"]["change"]), "sg_ore": fall(sg["ore"][TOTAL]["change"]),
        "sg9_femn": signed(sg9["femn"]), "sg9_simn": signed(sg9["simn"]),
        "emd_cert": escape(tc["emd"]["certification_quote"]),
        "s_emd_prov": src_link(tc["sources"]["emd_provisional"]["url"], "Implementing Regulation (EU) 2023/2120, provisional duty"),
        "s_emd_def": src_link(tc["sources"]["emd_definitive"]["url"], "Implementing Regulation (EU) 2024/844, definitive duty"),
        "emd_table": emd_table(e), "emd_cn22_t": t_(emd_a["2022"]["china_kg"]), "emd_cn_last_t": t_(emd_a[year]["china_kg"]),
        "emd_m_ip": f'{emd_m["ip_2022"]:,.0f}', "emd_m_23": f'{emd_m["mar_aug_2023"]:,.0f}', "emd_m_last": f'{emd_m["last12"]:,.0f}', "emd_tot_last_t": t_(emd_a[year]["total_kg"]),
        "inside_table": inside_table(e), "steel_mn": k_(i["steel_central"]), "steel_lo": k_(steel_lo), "steel_hi": k_(steel_hi),
        "steel_ratio": pc(i["steel_over_direct"]), "steel_x": f'{(i["carbon_steel"]["exports_kg"] + i["stainless"]["exports_kg"]) / 1e9:,.1f}',
        "nmc_months": f'{month_name(nmc["months"][0])} to {month_name(nmc["months"][1])}', "nmc_lo": k_(nmc["low"], 1), "nmc_hi": k_(nmc["high"], 1),
        "no_factor_table": no_factor_table(e),
        "s_scrreen25": src_link(ref["sources"]["scrreen_2025"]["url"], "SCRREEN3, factsheet on manganese, 2025"),
        "s_scrreen23": src_link(ref["sources"]["scrreen_2023"]["url"], "SCRREEN2, factsheet on manganese, 2023"),
        "s_rmis": src_link(ref["sources"]["rmis"]["url"], "JRC Raw Materials Information System, manganese"),
        "crosscheck_table": crosscheck_table(e, w), "ms_ga": pc(ms["Gabon"]), "ms_sa": pc(ms["South Africa"]), "scr_grade": pc(scr_grade),
        "scr_warning": escape(scr["consumption_warning"]),
        "links_table": links_table(links), "metal_line_share": pc(L["metal"]["kg"] / metal_heading, 1),
    }
    checks_data = {"alloy_cn": alloy_cn, "scr_grade": scr_grade, "uv_prem": uv_prem, "femn_no": femn_no, "femn_in": femn_in,
                   "metal_line_share": L["metal"]["kg"] / metal_heading, "ab_share": {k: x / abt for k, x in ab.items()}}
    return v, checks_data
