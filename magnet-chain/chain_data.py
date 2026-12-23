"""Calculations and page fragments added on 11 December 2026, revised on 16 December 2026.

Read by record_magnet.py. Everything is computed from the tables in data/ and from evidence_inputs.json:
the two magnet types in the customs line, the rare earths inside the imports (Modelled), Europe's chain in production and trade statistics, Estonia's trade with Russia,
the 2025 licensing by member state, and EU exports. Nothing here downloads.
"""

from __future__ import annotations

import re
import copy
import csv
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
ELEMENTS = ("Nd", "Pr", "Dy", "Tb", "Sm")
ELEMENT_NAMES = {"Nd": "Neodymium", "Pr": "Praseodymium", "Dy": "Dysprosium", "Tb": "Terbium", "Sm": "Samarium"}
EU = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())
MEMBER_NAMES = {"DE": "Germany", "FR": "France", "IT": "Italy", "HU": "Hungary", "PL": "Poland", "NL": "Netherlands",
                "CZ": "Czechia", "ES": "Spain", "SI": "Slovenia", "BE": "Belgium", "DK": "Denmark", "SK": "Slovakia",
                "AT": "Austria", "RO": "Romania", "EU27_2020": "EU-27"}
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
NAVY, TEAL, AMBER, GREY, INK = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"
PERIOD_LABELS = {"2026 Jan-Sep": "January to September 2026", "2026 Jan-09": "January to September 2026"}
STAGE_OF_MONTHS = 9


def table(name):
    with open(DATA / name, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def num(value):
    return float(value) if value not in ("", None) else 0.0


def t(value, places=0):
    return f"{value:,.{places}f}"


def pct(value, places=1):
    return f"{100 * value:.{places}f}%"


def cells(label, values, numeric=True):
    kind = ' class="n"' if numeric else ""
    return f'<tr><th scope="row">{label}</th>' + "".join(f"<td{kind}>{value}</td>" for value in values) + "</tr>"


# ---------------------------------------------------------------- the rare earths inside the imports (Modelled)

def central_mix(inp):
    shares = inp["application_shares_central"]
    mix = [(key, value * shares["assessed_share_of_market"], shares["class_of"][key])
           for key, value in shares["shares_of_assessed"].items()]
    mix.append(("not assessed", 1 - shares["assessed_share_of_market"], shares["class_of"]["not assessed"]))
    return mix


def element_run(inp, mass_t, mix=None, traction="traction"):
    """Tonnes of each element in a declared mass, for one set of inputs."""
    mix = mix or central_mix(inp)
    total = sum(share for _, share, _ in mix)
    if abs(total - 1) > 0.021:                                  # published shares add to 98-100% after rounding
        raise SystemExit("magnet study: the application shares of the element model do not add to one")
    mix = [(key, share / total, cls) for key, share, cls in mix]
    mass = mass_t * (1 - inp["non_alloy_share_of_declared_mass"]["central"])
    smco = mass * inp["smco_mass_share"]["central"]
    ndfeb = mass - smco
    diffusion = inp["grain_boundary_diffusion"]
    factor = 1 - diffusion["share_of_output"] * diffusion["reduction_central"]
    by_class = inp["dy_table_by_class_pct"]
    heavy = 0.0
    for _, share, cls in mix:
        content = by_class[traction] if cls == "traction" else by_class[cls]
        if cls in diffusion["applies_to"]:
            content *= factor
        heavy += share * content / 100
    tb = heavy * inp["tb_share_of_dy_plus_tb"]["central"]
    ndpr = inp["ndfeb_total_rare_earth_share"]["central"] - heavy
    pr = ndpr * inp["pr_share_of_nd_plus_pr"]["central"]
    return {"Nd": ndfeb * (ndpr - pr), "Pr": ndfeb * pr, "Dy": ndfeb * (heavy - tb), "Tb": ndfeb * tb,
            "Sm": smco * inp["sm_share_of_smco_mass"]["central"], "ndfeb_t": ndfeb, "smco_t": smco,
            "heavy_share_of_ndfeb": heavy}


def element_cases(inp):
    """The one-at-a-time changes of the element model: (key, label, inputs, keyword arguments)."""
    def variant(path, value):
        changed = copy.deepcopy(inp)
        node = changed
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        return changed

    def remix(drop=(), reclass=None):
        mix = [(key, share, (reclass or {}).get(key, cls)) for key, share, cls in central_mix(inp) if key not in drop]
        total = sum(share for _, share, _ in mix)
        return [(key, share / total, cls) for key, share, cls in mix]

    world = [(key, value[0], value[1]) for key, value in inp["application_shares_alt_world_doe"]["shares"].items()]
    smco, total, diffusion, samarium = (inp["smco_mass_share"], inp["ndfeb_total_rare_earth_share"],
                                        inp["grain_boundary_diffusion"], inp["sm_share_of_smco_mass"])
    return [
        ("smco_low", "Samarium-cobalt 1% of the mass", variant(["smco_mass_share", "central"], smco["low"]), {}),
        ("smco_high", "Samarium-cobalt 4% of the mass", variant(["smco_mass_share", "central"], smco["high"]), {}),
        ("coating", "9% of declared mass is coating (one maker's upper limit)",
         variant(["non_alloy_share_of_declared_mass", "central"], inp["non_alloy_share_of_declared_mass"]["alt"]), {}),
        ("re_low", "Total rare earths in NdFeB 28%", variant(["ndfeb_total_rare_earth_share", "central"], total["low"]), {}),
        ("re_high", "Total rare earths in NdFeB 34%", variant(["ndfeb_total_rare_earth_share", "central"], total["high"]), {}),
        ("mix_world", "Application mix of world demand in 2020 instead of the EU's", inp, {"mix": world}),
        ("mix_m", "The 32% of the EU market not assessed put in a lower grade", inp, {"mix": remix(reclass={"not assessed": "M"})}),
        ("mix_no_electronics", "Consumer electronics and audio left out (they arrive inside goods)", inp,
         {"mix": remix(drop=("consumer electronics", "audio devices"))}),
        ("appliances_sh", "Home appliances put in a higher grade", inp, {"mix": remix(reclass={"home appliances": "SH"})}),
        ("traction_low", "Traction grade at 8.5% dysprosium, the low end of the published range", inp, {"traction": "traction_low"}),
        ("traction_high", "Traction grade at 11% dysprosium, the high end", inp, {"traction": "traction_high"}),
        ("diffusion_50", "Grain-boundary diffusion saves 50%", variant(["grain_boundary_diffusion", "reduction_central"], diffusion["reduction_low"]), {}),
        ("diffusion_80", "Grain-boundary diffusion saves 80%", variant(["grain_boundary_diffusion", "reduction_central"], diffusion["reduction_high"]), {}),
        ("no_diffusion", "No grain-boundary diffusion: the published grade table as printed",
         variant(["grain_boundary_diffusion", "share_of_output"], 0.0), {}),
        ("tb_low", "Terbium 3.8% of dysprosium plus terbium (oxide inputs of 2008)",
         variant(["tb_share_of_dy_plus_tb", "central"], inp["tb_share_of_dy_plus_tb"]["alt"]), {}),
        ("sm_low", "Samarium 23% of samarium-cobalt mass", variant(["sm_share_of_smco_mass", "central"], samarium["low"]), {}),
        ("sm_high", "Samarium 38% of samarium-cobalt mass", variant(["sm_share_of_smco_mass", "central"], samarium["high"]), {}),
    ]


def element_model(inp, masses):
    """Central values, one-at-a-time changes and their envelope, for each year in `masses`."""
    out = {}
    for year, mass in masses.items():
        central = element_run(inp, mass)
        changes = []
        for key, label, changed, kwargs in element_cases(inp):
            run = element_run(changed, mass, **kwargs)
            changes.append({"key": key, "label": label, **{e: run[e] for e in ELEMENTS}})
        ranges = {e: [min([c[e] for c in changes] + [central[e]]), max([c[e] for c in changes] + [central[e]])] for e in ELEMENTS}
        out[year] = {"central": central, "changes": changes, "range": ranges}
    return out


# ---------------------------------------------------------------- the two magnet types

def us_on_eu_weights(us_year, china_weight, field):
    """Samarium-cobalt share of the EU line if the US split by origin group held for the EU's origins.

    `us_year` holds the US lines for all origins and for China; other origins are the difference.
    `field` is "usd" or "shipped".
    """
    def amount(origin, kind):
        cell = us_year[origin][kind]
        return cell["usd"] if field == "usd" else cell["air_kg"] + cell["vessel_kg"]

    china = amount("china", "sintered_smco") / (amount("china", "sintered_smco") + amount("china", "sintered_ndfeb"))
    other_smco = amount("all_origins", "sintered_smco") - amount("china", "sintered_smco")
    other_ndfeb = amount("all_origins", "sintered_ndfeb") - amount("china", "sintered_ndfeb")
    other = other_smco / (other_smco + other_ndfeb)
    return china_weight * china + (1 - china_weight) * other


def type_routes(inputs, census, imports_table, imports_t):
    estimate = inputs["type_estimate"]
    china = {(row["year"], row["period"], row["type"]): num(row["tonnes"]) for row in table("china_output_by_type.csv")}

    def china_share(year, period):
        smco = china[year, period, "Sm-Co"]
        return smco / (china[year, period, "sintered NdFeB"] + china[year, period, "bonded NdFeB"] + smco), smco

    world = inputs["world_output"]["world_2020"]
    world_share = world["smco_t"] / (world["sintered_ndfeb_t"] + world["bonded_ndfeb_t"] + world["smco_t"])
    weights = imports_table["2025"]
    mass = [us_on_eu_weights(census["years"][year], weights["china_share"], "shipped") for year in estimate["us_split_years_mass"]]
    value = [us_on_eu_weights(census["years"][year], weights["china_value_share"], "usd") for year in estimate["us_split_years_value"]]
    balance = estimate["samarium_balance"]
    samarium_t = inputs["world_output"]["samarium_demand_2024_t"]["value"] * balance["europe_share_of_world_demand"] * balance["magnets_share_of_world_demand"]
    magnets_t = sorted(samarium_t / share for share in balance["samarium_share_of_magnet"])
    line = imports_t["2025"]["total_t"]
    return {
        "china_2021": china_share("2021", "FY"), "china_2022_q1": china_share("2022", "Q1"),
        "world_2020": world_share,
        "us_on_eu_mass": [min(mass), max(mass)], "us_on_eu_value": [min(value), max(value)],
        "samarium_in_magnets_europe_t": samarium_t, "samarium_cobalt_from_balance_t": magnets_t,
        "samarium_balance_share_of_line": [magnets_t[0] / line, magnets_t[1] / line],
        "estimate_t": {key: share * line for key, share in estimate["mass_share"].items()},
    }


# ---------------------------------------------------------------- Europe's chain, Estonia and Russia

def prodcom():
    out = {}
    for row in table("prodcom_selected.csv") + table("prodcom_2025.csv"):      # the 2025 product list is a dataset of its own
        if row["sold_quantity"] == "":
            continue
        out[row["product"], row["reporter"], row["year"]] = {
            "t": num(row["sold_quantity"]) / 1000, "eur": num(row["sold_value_eur"]),
            "quantity_flag": row["quantity_flag"].strip(":"), "value_flag": row["value_flag"].strip(":")}
    return out


def europe_chain(inputs):
    p = prodcom()
    chain = inputs["europe_chain"]
    estonia = {}
    for year in range(2015, 2026):
        key = str(year)
        if ("20136500", "EE", key) in p:
            estonia[key] = dict(p["20136500", "EE", key])
        else:
            cerium, light = p["20136510", "EE", key], p["20136520", "EE", key]
            estonia[key] = {"t": cerium["t"] + light["t"], "eur": cerium["eur"] + light["eur"],
                            "cerium_t": cerium["t"], "light_t": light["t"], "light_eur": light["eur"]}
    metal_2024 = [p["20132310", "EU27_2020", "2024"], p["20132311", "EU27_2020", "2024"]]
    metal_codes = {year: {code: p[code, "EU27_2020", year] for code in ("20132310", "20132311", "20132312") if (code, "EU27_2020", year) in p}
                   for year in ("2024", "2025")}
    magnets = {reporter: {year: p["25992995", reporter, year] for year in ("2017", "2021", "2022", "2023", "2024", "2025")
                          if ("25992995", reporter, year) in p} for reporter in ("EU27_2020", "DE", "FI", "HU", "EE", "FR")}
    hungary_2024 = p["25992995", "HU", "2024"]
    hungary_2025 = p["25992995", "HU", "2025"]
    eu_2024 = magnets["EU27_2020"]["2024"]

    annual = {row["period"]: {key: num(value) for key, value in row.items() if key != "period"}
              for row in table("estonia_rare_earth_trade_annual.csv")}
    monthly = table("estonia_rare_earth_trade_monthly.csv")
    metal = {}
    for period, row in annual.items():
        by_origin = {"Viet Nam": row["import_metals_VN_kg"], "Thailand": row["import_metals_TH_kg"],
                     "China": row["import_metals_CN_kg"], "other": row["import_metals_other_kg"]}
        metal[period] = {"by_origin_t": {key: value / 1000 for key, value in by_origin.items()}, "t": sum(by_origin.values()) / 1000,
                         "eur": row["import_metals_VN_eur"] + row["import_metals_TH_eur"] + row["import_metals_CN_eur"] + row["import_metals_other_eur"]}
    metal_months = [row["period"] for row in monthly
                    if num(row["import_metals_VN_kg"]) + num(row["import_metals_TH_kg"]) + num(row["import_metals_CN_kg"]) > 5000]
    latest = "2026 Jan-09"
    grade = {}
    for row in table("rare_earth_metal_imports_selected.csv"):
        if row["year"] != latest or row["origin_or_dispatch"] in EU or len(row["origin_or_dispatch"]) != 2:
            continue
        if row["product"] in ("28053029", "28053031") or (row["product"] == "28053010" and num(row["eur_per_kg"]) >= 30):
            grade[row["reporter"]] = grade.get(row["reporter"], 0) + num(row["kg"]) / 1000
    shares = chain["ndfeb_rare_earth_share"]
    alloy = sorted(metal[latest]["t"] / share for share in shares)
    alloy_year = [value * 12 / STAGE_OF_MONTHS for value in alloy]

    finland_2024 = magnets["FI"]["2024"]
    finland_value_per_kg = finland_2024["eur"] / (finland_2024["t"] * 1000)
    exports = {(row["reporter"], row["period"], row["partner_group"]): row for row in table("magnet_exports_selected_member_states.csv")}
    finland_export_value_per_kg = num(exports["FI", "2024", "WORLD"]["eur"]) / num(exports["FI", "2024", "WORLD"]["kg"])
    revenue = chain["german_group"]["division_revenue_eur"]["2024"]
    group = sorted([revenue / finland_export_value_per_kg / 1000, revenue / finland_value_per_kg / 1000])

    candidate = table("estonia_85051990_exports.csv")
    hmrc = {(row["partner"], row["year"]): num(row["kg"]) / 1000 for row in table("uk_alloy_exports_hmrc.csv")}
    mirror = {}
    for row in table("germany_alloy_from_uk_comext.csv"):
        mirror[row["period"][:4]] = mirror.get(row["period"][:4], 0) + num(row["kg"]) / 1000

    russia = {}
    for period, row in annual.items():
        total = row["import_compounds_RU_kg"] + row["import_compounds_US_kg"] + row["import_compounds_other_kg"]
        russia[period] = {"import_t": row["import_compounds_RU_kg"] / 1000, "import_eur": row["import_compounds_RU_eur"],
                          "share_of_weight": row["import_compounds_RU_kg"] / total,
                          "export_t": row["export_compounds_RU_kg"] / 1000,
                          "export_all_t": (row["export_compounds_RU_kg"] + row["export_compounds_other_kg"]) / 1000,
                          "export_all_eur": row["export_compounds_RU_eur"] + row["export_compounds_other_eur"]}
    months_without = [row["period"] for row in monthly if num(row["import_compounds_RU_kg"]) == 0]
    export_months = [row["period"] for row in monthly if num(row["export_compounds_RU_kg"]) > 0]
    return {
        "estonia_compounds": estonia, "eu_metal_2024_t": sum(item["t"] for item in metal_2024), "eu_metal_light_2024_t": metal_2024[0]["t"],
        "eu_metal_2024_flags": sorted({item["quantity_flag"] for item in metal_2024}),
        "eu_metal_by_code_t": {year: {code: item["t"] for code, item in codes.items()} for year, codes in metal_codes.items()},
        "eu_metal_by_code_eur": {year: {code: item["eur"] for code, item in codes.items()} for year, codes in metal_codes.items()},
        "hungary_2025": hungary_2025, "eu_2025_without_hungary_t": magnets["EU27_2020"]["2025"]["t"] - hungary_2025["t"],
        "magnets_sold": magnets, "hungary_2024": hungary_2024,
        "eu_2024_without_hungary_t": eu_2024["t"] - hungary_2024["t"],
        "germany_change_2017_2024": magnets["DE"]["2024"]["t"] / magnets["DE"]["2017"]["t"] - 1,
        "germany_eur_per_kg": {year: item["eur"] / (item["t"] * 1000) for year, item in magnets["DE"].items()},
        "finland_eur_per_kg_2024": finland_value_per_kg, "finland_export_eur_per_kg_2024": finland_export_value_per_kg,
        "finland_share_of_stated_capacity": [min(item["t"] for item in magnets["FI"].values()) / chain["ulvila_stated_capacity_t"],
                                             max(item["t"] for item in magnets["FI"].values()) / chain["ulvila_stated_capacity_t"]],
        "german_group_t": group,
        "estonia_metal": metal, "estonia_metal_first_month": metal_months[0], "latest": latest,
        "magnet_grade_metal_latest": {"estonia_t": grade.get("EE", 0), "eu_t": sum(grade.values()),
                                      "germany_t": grade.get("DE", 0)},
        "narva_alloy_ceiling_t": alloy, "narva_alloy_ceiling_year_t": alloy_year,
        "narva_alloy_share_of_nameplate": [value / chain["narva_nameplate_t"] for value in alloy_year],
        "candidate_series": {"t": sum(num(row["total_kg"]) for row in candidate) / 1000, "eur": sum(num(row["total_eur"]) for row in candidate),
                             "first_month": min(row["period"] for row in candidate), "last_month": max(row["period"] for row in candidate)},
        "estonia_magnet_exports_2025_t": num(exports["EE", "2025", "WORLD"]["kg"]) / 1000,
        "uk_alloy_to_germany_hmrc_t": {year: hmrc["DE", year] for year in ("2021", "2022", "2023")},
        "uk_alloy_to_germany_comext_t": {year: mirror.get(year, 0) for year in ("2021", "2022", "2023")},
        "russia": russia, "months_without_russian_imports": months_without,
        "first_month": monthly[0]["period"], "last_month": monthly[-1]["period"],
        "last_month_russian_import_t": num(monthly[-1]["import_compounds_RU_kg"]) / 1000,
        "export_to_russia_months": export_months,
        "export_to_russia_late_lots_t": {row["period"]: num(row["export_compounds_RU_kg"]) / 1000 for row in monthly
                                         if row["period"] > "2022-06" and num(row["export_compounds_RU_kg"]) > 0},
        "export_to_russia_2022_06_t": next(num(row["export_compounds_RU_kg"]) / 1000 for row in monthly if row["period"] == "2022-06"),
    }


# ---------------------------------------------------------------- member states and exports

def member_states():
    rows = table("memberstates_china.csv")
    def parse(value):
        try:
            return float(value)
        except ValueError:
            return value

    return {row["member_state"]: {key: parse(value) for key, value in row.items() if key != "member_state"} for row in rows}


def exports_2025(imports_t, import_eur_per_kg):
    rows = table("exports_by_destination_2025.csv")
    total = next(row for row in rows if row["destination"] == "EXT_EU27_2020")
    named = [row for row in rows if len(row["destination"]) == 2][:6]
    return {"t": num(total["tonnes"]), "eur_per_kg": num(total["eur_per_kg"]), "import_eur_per_kg": import_eur_per_kg,
            "net_imports_t": imports_t["2025"]["total_t"] - num(total["tonnes"]),
            "destinations": [{"code": row["destination"], "name": row["name"].split(" (")[0], "t": num(row["tonnes"]),
                              "share": num(row["share_of_extra_eu_exports"]), "eur_per_kg": num(row["eur_per_kg"])} for row in named]}


# ---------------------------------------------------------------- evaluation and checks

def evaluate(inputs, base, census, monthly):
    """`base` is the result of record_magnet.evaluate before these additions."""
    imports_t, imports_table = base["imports_t"], base["imports_by_origin"]
    model_inputs = json.loads((DATA / "model_inputs.json").read_text(encoding="utf-8"))
    for year in ("2024", "2025"):
        if abs(model_inputs["import_mass_tonnes"][year] - imports_t[year]["total_t"]) > 0.1:
            raise SystemExit(f"magnet study: the element model's import mass for {year} no longer matches the Comext extract")
    estimate = inputs["type_estimate"]
    if (model_inputs["smco_mass_share"]["central"], model_inputs["smco_mass_share"]["low"], model_inputs["smco_mass_share"]["high"]) != (
            estimate["mass_share"]["central"], estimate["mass_share"]["low"], estimate["mass_share"]["high"]):
        raise SystemExit("magnet study: the samarium-cobalt share differs between the element model and the type estimate")
    elements = element_model(model_inputs, {year: imports_t[year]["total_t"] for year in ("2024", "2025")})
    routes = type_routes(inputs, census, imports_table, imports_t)
    chain = europe_chain(inputs)
    states = member_states()
    months = monthly["months"]
    china_price = {period: month["partners"]["CN"]["eur"] / month["partners"]["CN"]["kg"] for period, month in months.items()}

    def year_price(year, code=None):
        cells_ = [months[f"{year}-{m:02d}"] for m in range(1, 13)]
        if code:
            return sum(c["partners"][code]["eur"] for c in cells_) / sum(c["partners"][code]["kg"] for c in cells_)
        return sum(c["total"]["eur"] for c in cells_) / sum(c["total"]["kg"] for c in cells_)

    shipped = exports_2025(imports_t, year_price("2025"))
    bench = inputs["element_benchmarks"]
    four = {year: sum(elements[year]["central"][e] for e in ("Nd", "Pr", "Dy", "Tb")) for year in elements}
    raw = bench["eu_raw_forms_2016_2020_t"]
    raw_four = raw["Nd"] + raw["Pr"] + raw["Dy"] + raw["Tb"]
    no_diffusion = {year: next(c for c in elements[year]["changes"] if c["key"] == "no_diffusion") for year in elements}
    results = {
        "elements": {year: {"central": {e: item["central"][e] for e in ELEMENTS}, "range": item["range"],
                            "changes": item["changes"], "ndfeb_t": item["central"]["ndfeb_t"], "smco_t": item["central"]["smco_t"],
                            "heavy_share_of_ndfeb": item["central"]["heavy_share_of_ndfeb"]} for year, item in elements.items()},
        "element_inputs": {key: model_inputs[key] for key in model_inputs if key not in ("note",)},
        "four_elements_t": four, "raw_forms_four_t": raw_four,
        "four_elements_range_t": {year: [min(sum(c[e] for e in ("Nd", "Pr", "Dy", "Tb")) for c in elements[year]["changes"]),
                                         max(sum(c[e] for e in ("Nd", "Pr", "Dy", "Tb")) for c in elements[year]["changes"])] for year in elements},
        "content_over_kfw_2024": four["2024"] / bench["kfw_net_imports_2024_t"]["value"],
        "content_over_raw_forms": four["2024"] / raw_four,
        "without_diffusion": {year: {e: no_diffusion[year][e] for e in ("Dy", "Tb")} for year in elements},
        "type_routes": routes,
        "europe_chain": chain,
        "member_states": states,
        "china_eur_per_kg": {"2024": year_price("2024", "CN"), "2025": year_price("2025", "CN"),
                             "monthly": {period: round(value, 2) for period, value in china_price.items()}},
        "exports_2025": shipped,
    }

    # checks: each guards a sentence of the page
    eu = states["EU27_2020"]
    windows = base["historical_windows"]
    russia = chain["russia"]
    central = elements["2025"]["central"]
    checks = (
        ([round(central[e]) for e in ELEMENTS] == [4308, 1436, 336, 61, 104], "the modelled element content of 2025 is no longer 4,308 / 1,436 / 336 / 61 / 104 tonnes"),
        (1.9 < no_diffusion["2025"]["Dy"] / central["Dy"] < 2.4, "leaving out grain-boundary diffusion no longer about doubles dysprosium"),
        (23 < results["content_over_kfw_2024"] < 26 and 24 < results["content_over_raw_forms"] < 27,
         "the content of the line is no longer about 24 to 25 times the recorded raw forms"),
        (0.011 < routes["china_2022_q1"][0] < routes["china_2021"][0] < 0.014, "China's output mix is no longer 1.2% to 1.3% samarium-cobalt"),
        (0.02 < routes["world_2020"] < 0.022, "the world estimate of 2020 is no longer 2.1% samarium-cobalt"),
        (0.010 < routes["us_on_eu_mass"][0] and routes["us_on_eu_mass"][1] < 0.03 and 0.025 < routes["us_on_eu_value"][0]
         and routes["us_on_eu_value"][1] < 0.03, "the US split placed on the EU's origins no longer gives 1.1% to 2.8% by shipped weight and 2.5% to 2.9% by value"),
        (0.024 < routes["samarium_balance_share_of_line"][0] and routes["samarium_balance_share_of_line"][1] < 0.04,
         "the samarium balance no longer gives 2.5% to 3.7% of the line"),
        (all(estimate["mass_share"]["low"] <= value <= estimate["mass_share"]["high"] for value in
             (routes["china_2021"][0], routes["world_2020"], *routes["us_on_eu_mass"], *routes["samarium_balance_share_of_line"])),
         "a route now falls outside the estimate of 1% to 4%"),
        (len(set(round(value, 1) for value in chain["eu_metal_by_code_t"]["2025"].values())) == 1 and len(chain["eu_metal_by_code_t"]["2025"]) == 3
         and len(set(chain["eu_metal_by_code_eur"]["2025"].values())) == 1 and 2.5 < chain["eu_metal_by_code_t"]["2025"]["20132310"] < 3.5,
         "the 2025 production statistics no longer print the same rounded 3 tonnes of metal under each of three codes"),
        (round(chain["estonia_compounds"]["2025"]["t"]) == 2205 and 7.0 < chain["magnets_sold"]["EE"]["2025"]["t"] < 7.5 and chain["magnets_sold"]["EE"]["2024"]["t"] < 0.2,
         "Estonia's sold production of 2025 (compounds 2,205 t; metal magnets 7.3 t) changed"),
        (chain["hungary_2025"]["t"] > 100000 and 3500 < chain["eu_2025_without_hungary_t"] < 3800, "the Hungarian entry of 2025 or the EU total without it changed"),
        (round(chain["estonia_compounds"]["2024"]["t"]) == 1280 and round(chain["estonia_compounds"]["2022"]["t"]) == 3515,
         "Estonia's sold production of rare-earth compounds is no longer 3,515 t (2022) and 1,280 t (2024)"),
        (chain["estonia_metal_first_month"] == "2024-11" and all(chain["estonia_metal"][str(y)]["t"] < 1.5 for y in range(2019, 2024)),
         "Estonia's imports of rare-earth metal no longer start in November 2024"),
        (round(chain["estonia_metal"][chain["latest"]]["t"]) == 103 and round(chain["magnet_grade_metal_latest"]["eu_t"]) == 117
         and round(chain["magnet_grade_metal_latest"]["estonia_t"]) == 103, "Estonia no longer takes 103 of 117 tonnes under the three customs lines for rare-earth metal named on the page"),
        (0.20 < chain["narva_alloy_share_of_nameplate"][0] and chain["narva_alloy_share_of_nameplate"][1] < 0.24,
         "the ceiling on Narva's alloy is no longer 21% to 23% of nameplate"),
        (-0.71 < chain["germany_change_2017_2024"] < -0.69, "German sold production of metal magnets no longer fell by 70% from 2017 to 2024"),
        (chain["hungary_2024"]["t"] > 50000 and chain["hungary_2024"]["eur"] < 100000 and 4800 < chain["eu_2024_without_hungary_t"] < 4900,
         "the Hungarian entry of 2024 or the EU total without it changed"),
        (470 < chain["german_group_t"][0] < 490 and 700 < chain["german_group_t"][1] < 715, "the modelled range for the German group is no longer about 480 to 710 tonnes"),
        (all(chain["uk_alloy_to_germany_hmrc_t"][y] > 2 * chain["uk_alloy_to_germany_comext_t"][y] for y in ("2021", "2022", "2023")),
         "the UK record of alloy shipped to Germany is no longer more than twice the EU record"),
        (23 < chain["candidate_series"]["t"] < 25, "the series under CN 8505 19 90 is no longer about 24 tonnes"),
        (chain["months_without_russian_imports"] == ["2023-06"] and chain["first_month"] == "2019-01" and chain["last_month"] == "2026-09",
         "imports from Russia no longer arrive in every month but June 2023"),
        ([month for month in chain["export_to_russia_months"] if month > "2022-06"] == ["2022-10", "2023-02"],
         "Estonia's exports of compounds to Russia no longer end in June 2022 with two later lots"),
        (all(russia[key]["share_of_weight"] >= 0.9 for key in russia), "Russia's share of Estonia's imports of rare-earth compounds fell below nine tenths"),
        (abs(eu["apr_sep_2024_t"] - windows["2024"]["china_kg"] / 1000) < 0.1 and abs(eu["apr_sep_2025_t"] - windows["2025"]["china_kg"] / 1000) < 0.1,
         "the member-state table no longer agrees with the EU series for April to September"),
        (0.6 < states["PL"]["apr_sep_change_t"] / eu["apr_sep_change_t"] < 0.62 and states["DE"]["apr_sep_change_pct"] > -2
         and states["FR"]["apr_sep_change_pct"] > 40, "the member-state changes of April to September 2025 no longer read as stated"),
        (0.50 < states["DE"]["china_t_2025"] / eu["china_t_2025"] < 0.52, "Germany no longer receives about half of the EU's China-origin mass"),
        (round(shipped["t"]) == 988 and 19850 < shipped["net_imports_t"] < 19950 and shipped["destinations"][0]["code"] == "US",
         "EU exports of 2025 or net imports changed"),
        (china_price["2025-05"] < china_price["2025-07"] and 1.12 < china_price["2025-07"] / china_price["2024-07"] < 1.14
         and 0.90 < results["china_eur_per_kg"]["2025"] / results["china_eur_per_kg"]["2024"] < 0.92,
         "the value per kilogram of China-origin mass no longer reads as stated"),
        (abs(routes["samarium_in_magnets_europe_t"] / bench["iea_europe_2024_t"]["Sm"] - estimate["samarium_balance"]["magnets_share_of_world_demand"]) < 0.002,
         "the two samarium figures read from the IEA chart are no longer the same demand, for all uses and for magnets"),
        (routes["china_2022_q1"][0] > estimate["mass_share"]["low"] and estimate["mass_share"]["high"] < base["us_summary"]["shipped_unflagged_years"]["max"] < 0.045
         and abs(estimate["value_share"]["high"] - base["us_summary"]["value_since_2022"]["max"]) < 0.001,
         "the ends of the samarium-cobalt range no longer stand to the routes as the page says"),
        (1.4 < chain["hungary_2024"]["eur"] / chain["hungary_2024"]["t"] < 1.6, "the Hungarian entry no longer implies about EUR 1.5 a tonne"),
        ("Russian supplier" in inputs["europe_chain"]["neo_quotes"][0]["quote"] and inputs["europe_chain"]["neo_quotes"][0]["source"] == "neo_mda_2022q1",
         "the sentence that identifies the supplier of the separation plant is no longer the first of the company's statements"),
        (1.9 < chain["germany_eur_per_kg"]["2024"] / chain["germany_eur_per_kg"]["2017"] < 2.3,
         "the value per kilogram of German sold production no longer doubled from 2017 to 2024"),
        (abs(russia["2024"]["export_all_eur"] / chain["estonia_compounds"]["2024"]["eur"] - 1) < 0.1
         and russia["2024"]["export_all_t"] > 1.9 * chain["estonia_compounds"]["2024"]["t"],
         "Estonia's exports and sold production of compounds in 2024 no longer agree in value and differ in weight"),
    )
    for ok, message in checks:
        if not ok:
            raise SystemExit("magnet page text no longer matches the data: " + message)
    return results


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def day(iso):
    """'2025-06-04' as '4 June 2025'."""
    year, month, number = iso.split("-")
    return f"{int(number)} {MONTHS[int(month) - 1]} {year}"


def source_text(text):
    """A factor's source as printed: without the row numbers of the working table."""
    text = re.sub(r"\s*\[rows? [^\]]*\]", "", text)
    return text.replace("COMPUTED from", "Computed from").replace("PM motors", "permanent-magnet motors").replace(" x ", " × ")


# ---------------------------------------------------------------- charts

def bar_chart(rows, label, unit="t", left=230, width=640, whiskers=None, places=0):
    """Horizontal bars. rows: (label, value, colour). whiskers: {index: (low, high)}."""
    bar_h, gap, top = 18, 10, 8
    peak = max([value for _, value, _ in rows] + [high for _, high in (whiskers or {}).values()])
    scale = (width - left - 90) / peak
    out = [f'<svg viewBox="0 0 {width} {top + len(rows) * (bar_h + gap)}" role="img" aria-label="{escape(label)}" style="{FONT};font-size:12px">']
    for i, (name, value, colour) in enumerate(rows):
        y = top + i * (bar_h + gap)
        out.append(f'<text x="{left - 8}" y="{y + 13}" text-anchor="end" fill="{INK}">{escape(name)}</text>')
        out.append(f'<rect x="{left}" y="{y}" width="{max(value * scale, 0.5):.1f}" height="{bar_h}" rx="3" fill="{colour}">'
                   f'<title>{escape(name)}: {value:,.{places}f} {unit}</title></rect>')
        end = left + value * scale
        if whiskers and i in whiskers:
            low, high = whiskers[i]
            out.append(f'<line x1="{left + low * scale:.1f}" y1="{y + bar_h / 2}" x2="{left + high * scale:.1f}" y2="{y + bar_h / 2}" stroke="{AMBER}" stroke-width="2">'
                       f'<title>{escape(name)}: {low:,.0f} to {high:,.0f} {unit} when one assumption is changed</title></line>')
            end = left + high * scale
        out.append(f'<text x="{end + 6:.1f}" y="{y + 13}" fill="{INK}">{value:,.{places}f} {unit}</text>')
    out.append("</svg>")
    return "".join(out)


def change_chart(rows, label):
    """Horizontal bars around zero. rows: (label, per cent, tonnes)."""
    width, left, bar_h, gap, top = 640, 110, 16, 8, 8
    span = max(abs(value) for _, value, _ in rows)
    half = (width - left - 150) / 2
    zero = left + half
    out = [f'<svg viewBox="0 0 {width} {top + len(rows) * (bar_h + gap)}" role="img" aria-label="{escape(label)}" style="{FONT};font-size:12px">']
    out.append(f'<line x1="{zero}" y1="{top - 4}" x2="{zero}" y2="{top + len(rows) * (bar_h + gap) - gap + 4}" stroke="{GREY}" stroke-width="1"/>')
    for i, (name, value, tonnes) in enumerate(rows):
        y = top + i * (bar_h + gap)
        length = abs(value) / span * half
        x = zero - length if value < 0 else zero
        colour = TEAL if value < 0 else NAVY
        out.append(f'<text x="{left - 8}" y="{y + 12}" text-anchor="end" fill="{INK}">{escape(name)}</text>')
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{max(length, 0.5):.1f}" height="{bar_h}" rx="3" fill="{colour}">'
                   f'<title>{escape(name)}: {value:+.0f}%, {tonnes:+,.0f} tonnes</title></rect>')
        out.append(f'<text x="{zero + half + 8:.1f}" y="{y + 12}" fill="{INK}">{value:+.0f}% ({tonnes:+,.0f} t)</text>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- page fragments

def render(inputs, r, link):
    """Template values for the sections added on 11 December 2026. `link(key)` gives a source link."""
    n = r["chain"]
    el, routes, chain, states, shipped = (n["elements"], n["type_routes"], n["europe_chain"], n["member_states"], n["exports_2025"])
    imports_t = r["imports_t"]
    estimate = inputs["type_estimate"]
    bench = inputs["element_benchmarks"]
    values = {}

    # the two magnet types
    route_rows = [
        cells("China's output by type, 2021 and first quarter of 2022",
              [f'{pct(routes["china_2022_q1"][0])} to {pct(routes["china_2021"][0])}', "Output, by mass",
               f'Association figures relayed in a ministry notice: {t(routes["china_2021"][1])} tonnes of samarium-cobalt magnets in 2021'], False),
        cells("World output, 2020", [pct(routes["world_2020"]), "Output, by mass", f'An estimate in a peer-reviewed paper. {link("cui2022")}'], False),
        cells("The US split by origin, placed on the EU's origins",
              [f'{pct(routes["us_on_eu_mass"][0])} to {pct(routes["us_on_eu_mass"][1])} by shipped weight (air and vessel); {pct(routes["us_on_eu_value"][0])} to {pct(routes["us_on_eu_value"][1])} by customs value',
               "EU line, if the EU bought each origin's US mix",
               f'Modelled from an official record of another market: US shares for China and for other origins, shipped weight of 2022 to 2024 and customs value of 2022 to 2025. {link("census")}'], False),
        cells("Samarium balance",
              [f'{pct(routes["samarium_balance_share_of_line"][0])} to {pct(routes["samarium_balance_share_of_line"][1])}', "A demand-based benchmark: it includes magnets made in Europe, and gross imports of a year can exceed that year's demand",
               f'Modelled: world samarium demand of 2024 for all uses times the share of the IEA\'s Europe region ({t(bench["iea_europe_2024_t"]["Sm"])} tonnes) times the share used in magnets '
               f'({t(routes["samarium_in_magnets_europe_t"])} tonnes), shares measured on the IEA\'s chart, '
               f'made into magnets at 36% or 25% samarium ({t(routes["samarium_cobalt_from_balance_t"][0])} to {t(routes["samarium_cobalt_from_balance_t"][1])} tonnes). {link("iea_gcmo2025")}, p. 166'], False),
    ]
    values.update(
        route_rows="\n".join(route_rows),
        type_central=pct(estimate["mass_share"]["central"], 0), type_low=pct(estimate["mass_share"]["low"], 0), type_high=pct(estimate["mass_share"]["high"], 0),
        type_t=t(round(routes["estimate_t"]["central"], -2)), type_t_low=t(round(routes["estimate_t"]["low"], -1)), type_t_high=t(round(routes["estimate_t"]["high"], -1)),
        type_value=pct(estimate["value_share"]["central"], 0), type_value_low=pct(estimate["value_share"]["low"]), type_value_high=pct(estimate["value_share"]["high"]),
        schedules=", ".join(estimate["schedules_checked"][:-2]) + " and " + estimate["schedules_checked"][-2],
        china_mix_low=pct(routes["china_2022_q1"][0]), china_mix_high=pct(routes["china_2021"][0]),
        sm_magnets_europe=t(routes["samarium_in_magnets_europe_t"]),
        silmet_supplier_quote=escape(inputs["europe_chain"]["neo_quotes"][0]["quote"]),
    )

    # the elements
    element_rows = [cells(ELEMENT_NAMES[e], [t(el["2024"]["central"][e]), f'{t(el["2024"]["range"][e][0])} to {t(el["2024"]["range"][e][1])}',
                                             t(el["2025"]["central"][e]), f'{t(el["2025"]["range"][e][0])} to {t(el["2025"]["range"][e][1])}'])
                    for e in ELEMENTS]
    change_rows = [cells(escape(c["label"]), [t(c[e]) for e in ELEMENTS]) for c in el["2025"]["changes"]]
    change_rows.insert(0, cells("Central case", [f'<strong>{t(el["2025"]["central"][e])}</strong>' for e in ELEMENTS]))
    mi = n["element_inputs"]
    diffusion = mi["grain_boundary_diffusion"]
    iea = bench["iea_europe_2024_t"]
    raw = bench["eu_raw_forms_2016_2020_t"]
    values.update(
        element_rows="\n".join(element_rows), element_change_rows="\n".join(change_rows),
        nd25=t(round(el["2025"]["central"]["Nd"], -2)), pr25=t(round(el["2025"]["central"]["Pr"], -2)),
        dy25=t(round(el["2025"]["central"]["Dy"], -1)), tb25=t(round(el["2025"]["central"]["Tb"], -1)), sm25=t(round(el["2025"]["central"]["Sm"], -1)),
        dy24=t(el["2024"]["central"]["Dy"]), tb24=t(el["2024"]["central"]["Tb"]), sm24=t(el["2024"]["central"]["Sm"]),
        dy25_plain=t(el["2025"]["central"]["Dy"]), tb25_plain=t(el["2025"]["central"]["Tb"]),
        dy25_no_diffusion=t(n["without_diffusion"]["2025"]["Dy"]), tb25_no_diffusion=t(n["without_diffusion"]["2025"]["Tb"]),
        diffusion_share=pct(diffusion["share_of_output"], 0), diffusion_saving=pct(diffusion["reduction_central"], 0),
        heavy_share=pct(el["2025"]["heavy_share_of_ndfeb"]),
        four24=t(n["four_elements_t"]["2024"]), four25=t(n["four_elements_t"]["2025"]), four24_round=t(round(n["four_elements_t"]["2024"], -2)),
        four24_low=t(round(n["four_elements_range_t"]["2024"][0], -2)), four24_high=t(round(n["four_elements_range_t"]["2024"][1], -2)),
        kfw_multiple_low=f'{n["four_elements_range_t"]["2024"][0] / bench["kfw_net_imports_2024_t"]["value"]:.0f}',
        kfw_multiple_high=f'{n["four_elements_range_t"]["2024"][1] / bench["kfw_net_imports_2024_t"]["value"]:.0f}',
        nd25_low=t(round(el["2025"]["range"]["Nd"][0], -2)), nd25_high=t(round(el["2025"]["range"]["Nd"][1], -2)),
        pr25_low=t(round(el["2025"]["range"]["Pr"][0], -2)), pr25_high=t(round(el["2025"]["range"]["Pr"][1], -2)),
        dy25_low=t(round(el["2025"]["range"]["Dy"][0], -1)), dy25_high=t(round(el["2025"]["range"]["Dy"][1], -1)),
        tb25_low=t(el["2025"]["range"]["Tb"][0]), tb25_high=t(el["2025"]["range"]["Tb"][1]),
        sm25_low=t(round(el["2025"]["range"]["Sm"][0], -1)), sm25_high=t(round(el["2025"]["range"]["Sm"][1], -1)),
        chart_elements=bar_chart([(ELEMENT_NAMES[e], el["2025"]["central"][e], TEAL if e in ("Nd", "Pr") else NAVY if e in ("Dy", "Tb") else GREY)
                                  for e in ELEMENTS], "Modelled rare earths inside EU imports under CN 8505 11 10, 2025, tonnes", left=120,
                                 whiskers={i: el["2025"]["range"][e] for i, e in enumerate(ELEMENTS)}),
        kfw_t=t(bench["kfw_net_imports_2024_t"]["value"]), kfw_quote=escape(bench["kfw_net_imports_2024_t"]["quote"]),
        kfw_multiple=f'{n["content_over_kfw_2024"]:.0f}', raw_four=t(n["raw_forms_four_t"]), raw_multiple=f'{n["content_over_raw_forms"]:.0f}',
        raw_nd=t(raw["Nd"]), raw_pr=t(raw["Pr"]), raw_dy=f'{raw["Dy"]:.1f}', raw_tb=f'{raw["Tb"]:.1f}', raw_sm=f'{raw["Sm"]:.1f}',
        iea_dy=t(iea["Dy"]), iea_tb=t(iea["Tb"]), iea_tb_magnets=t(iea["Tb_in_magnets"]), iea_sm=t(iea["Sm"]),
        assessed=pct(mi["application_shares_central"]["assessed_share_of_market"], 0),
        tb_split=pct(mi["tb_share_of_dy_plus_tb"]["central"]), pr_split=pct(mi["pr_share_of_nd_plus_pr"]["central"], 0),
    )

    # Europe's chain
    es = chain["estonia_compounds"]
    estonia_rows = [cells(year, [t(es[year]["t"]), f'{es[year]["eur"] / 1e6:.1f}',
                                 t(es[year]["light_t"]) if "light_t" in es[year] else "not split",
                                 f'{es[year]["light_eur"] / 1e6:.1f}' if "light_t" in es[year] else "not split"]) for year in sorted(es)]
    sold = chain["magnets_sold"]

    def sold_cell(reporter, year):
        item = sold[reporter].get(year)
        if not item:
            return "no figure"
        flag = {"E": " (estimated)", "R": " (rounded)"}.get(item["quantity_flag"], "")
        return f'{t(item["t"])}{flag}'

    magnet_rows = [cells(year, [sold_cell("EU27_2020", year), sold_cell("DE", year), f'{chain["germany_eur_per_kg"][year]:.0f}', sold_cell("FI", year)])
                   for year in ("2017", "2021", "2022", "2023", "2024", "2025")]
    metal = chain["estonia_metal"]
    metal_rows = []
    for period in ("2024", "2025", chain["latest"]):
        item = metal[period]
        metal_rows.append(cells(PERIOD_LABELS.get(period, period), [f'{item["t"]:.1f}'] + [f'{item["by_origin_t"][key]:.1f}' for key in ("Viet Nam", "Thailand", "China", "other")]
                                + [f'{item["eur"] / 1e6:.1f}']))
    latest_metal = metal[chain["latest"]]
    grade = chain["magnet_grade_metal_latest"]
    hmrc, mirror = chain["uk_alloy_to_germany_hmrc_t"], chain["uk_alloy_to_germany_comext_t"]
    group = inputs["europe_chain"]["german_group"]
    values.update(
        estonia_rows="\n".join(estonia_rows), magnet_rows="\n".join(magnet_rows), metal_rows="\n".join(metal_rows),
        es22=t(es["2022"]["t"]), es24=t(es["2024"]["t"]), es22_eur=f'{es["2022"]["eur"] / 1e6:.1f}', es24_eur=f'{es["2024"]["eur"] / 1e6:.1f}',
        es25=t(es["2025"]["t"]), es25_eur=f'{es["2025"]["eur"] / 1e6:.1f}', es25_light=t(es["2025"]["light_t"]), es25_light_eur=f'{es["2025"]["light_eur"] / 1e6:.1f}',
        es25_light_price=f'{es["2025"]["light_eur"] / (es["2025"]["light_t"] * 1000):.0f}',
        es25_ce_price=f'{(es["2025"]["eur"] - es["2025"]["light_eur"]) / (es["2025"]["cerium_t"] * 1000):.1f}',
        metal_light24=f'{chain["eu_metal_by_code_t"]["2024"]["20132310"]:.1f}', metal_heavy24=f'{chain["eu_metal_by_code_t"]["2024"]["20132311"]:.1f}',
        metal_2025=f'{chain["eu_metal_by_code_t"]["2025"]["20132310"]:.0f}',
        de25=t(sold["DE"]["2025"]["t"]), de25_price=f'{chain["germany_eur_per_kg"]["2025"]:.0f}',
        ee_mag25=f'{sold["EE"]["2025"]["t"]:.1f}', ee_mag25_eur=f'{sold["EE"]["2025"]["eur"] / 1e6:.2f}', ee_mag24_kg=t(sold["EE"]["2024"]["t"] * 1000),
        eu25_published=t(sold["EU27_2020"]["2025"]["t"]), eu25_without=t(round(chain["eu_2025_without_hungary_t"], -1)),
        hu25_t=t(chain["hungary_2025"]["t"]), hu25_eur=t(chain["hungary_2025"]["eur"]),
        de17=t(sold["DE"]["2017"]["t"]), de24=t(sold["DE"]["2024"]["t"]), de_fall=pct(-chain["germany_change_2017_2024"], 0),
        fi24=t(sold["FI"]["2024"]["t"]), fi_eur_kg=f'{chain["finland_eur_per_kg_2024"]:.0f}',
        fi_share_low=pct(chain["finland_share_of_stated_capacity"][0], 0), fi_share_high=pct(chain["finland_share_of_stated_capacity"][1], 0),
        fi_t_low=t(min(item["t"] for item in sold["FI"].values())), fi_t_high=t(max(item["t"] for item in sold["FI"].values())),
        hu_t=t(chain["hungary_2024"]["t"]), hu_eur=t(chain["hungary_2024"]["eur"]),
        hu_eur_per_t=f'{chain["hungary_2024"]["eur"] / chain["hungary_2024"]["t"]:.1f}', eu24_published=t(sold["EU27_2020"]["2024"]["t"]),
        eu24_without=t(round(chain["eu_2024_without_hungary_t"], -1)), eu23=t(sold["EU27_2020"]["2023"]["t"]), eu17=t(sold["EU27_2020"]["2017"]["t"]),
        group_low=t(round(chain["german_group_t"][0], -1)), group_high=t(round(chain["german_group_t"][1], -1)),
        group_revenue=f'{group["division_revenue_eur"]["2024"] / 1e6:.1f}', fi_export_eur_kg=f'{chain["finland_export_eur_per_kg_2024"]:.0f}',
        group_alloy_quote=escape(group["alloy_quote"]),
        metal26=f'{latest_metal["t"]:.0f}', metal26_vn=f'{latest_metal["by_origin_t"]["Viet Nam"]:.0f}', metal26_eur=f'{latest_metal["eur"] / 1e6:.1f}',
        metal25=f'{metal["2025"]["t"]:.1f}', grade_ee=f'{grade["estonia_t"]:.0f}', grade_eu=f'{grade["eu_t"]:.0f}', grade_de=f'{grade["germany_t"]:.1f}',
        alloy_low=t(chain["narva_alloy_ceiling_t"][0]), alloy_high=t(chain["narva_alloy_ceiling_t"][1]),
        alloy_year_low=t(chain["narva_alloy_ceiling_year_t"][0]), alloy_year_high=t(chain["narva_alloy_ceiling_year_t"][1]),
        alloy_share_low=pct(chain["narva_alloy_share_of_nameplate"][0], 0), alloy_share_high=pct(chain["narva_alloy_share_of_nameplate"][1], 0),
        nameplate=t(inputs["europe_chain"]["narva_nameplate_t"]),
        candidate_t=f'{chain["candidate_series"]["t"]:.1f}', candidate_eur=f'{chain["candidate_series"]["eur"] / 1e6:.2f}',
        ee_magnet_exports=f'{chain["estonia_magnet_exports_2025_t"]:.1f}',
        hmrc21=f'{hmrc["2021"]:.1f}', hmrc22=f'{hmrc["2022"]:.1f}', hmrc23=f'{hmrc["2023"]:.1f}',
        mirror21=f'{mirror["2021"]:.1f}', mirror22=f'{mirror["2022"]:.1f}', mirror23=f'{mirror["2023"]:.1f}',
    )

    # Russia
    russia = chain["russia"]
    russia_rows = [cells(PERIOD_LABELS.get(period, period), [t(item["import_t"]), f'{item["import_eur"] / 1e6:.1f}', pct(item["share_of_weight"], 0),
                                                              t(item["export_t"]), t(item["export_all_t"]), f'{item["export_all_eur"] / 1e6:.1f}'])
                   for period, item in russia.items()]
    quotes = "".join(f'<li><strong>{escape(q["date"])}.</strong> “{escape(q["quote"])}” {link(q["source"])}, p. {q["page"]}.</li>'
                     for q in inputs["europe_chain"]["neo_quotes"])
    values.update(
        russia_rows="\n".join(russia_rows), neo_quotes=quotes,
        ru22=t(russia["2022"]["import_t"]), ru24=t(russia["2024"]["import_t"]), ru25=t(russia["2025"]["import_t"]), ru26=t(russia[chain["latest"]]["import_t"]),
        ru_fall=pct(1 - russia["2024"]["import_t"] / russia["2022"]["import_t"], 0), ru_last=t(chain["last_month_russian_import_t"]),
        ee_exp24=t(russia["2024"]["export_all_t"]), ee_exp24_eur=f'{russia["2024"]["export_all_eur"] / 1e6:.1f}',
        ru_exp21=t(russia["2021"]["export_t"]), ru_exp22=t(russia["2022"]["export_t"]), ru_exp23=t(russia["2023"]["export_t"]),
        chart_russia=bar_chart([(PERIOD_LABELS.get(period, period).replace("January to September", "Jan-Sep"), item["import_t"],
                                 GREY if period == chain["latest"] else TEAL) for period, item in russia.items()],
                               "Estonia's imports of rare-earth compounds from Russia by year, tonnes", left=110),
    )

    # member states
    eu = states["EU27_2020"]
    order = sorted((code for code in states if code in MEMBER_NAMES and code != "EU27_2020"), key=lambda code: -states[code]["china_t_2025"])[:12]
    state_rows = [cells(MEMBER_NAMES[code], [t(states[code]["china_t_2025"]), t(states[code]["apr_sep_2024_t"]), t(states[code]["apr_sep_2025_t"]),
                                             f'{states[code]["apr_sep_change_pct"]:+.1f}%', f'{states[code]["apr_sep_change_t"]:+,.0f}'])
                  for code in order + ["EU27_2020"]]
    price = n["china_eur_per_kg"]["monthly"]
    values.update(
        state_rows="\n".join(state_rows),
        pl_change=f'{-states["PL"]["apr_sep_change_pct"]:.0f}%', pl_t=t(-states["PL"]["apr_sep_change_t"]), eu_fall_t=t(-eu["apr_sep_change_t"]),
        pl_from=t(states["PL"]["apr_sep_2024_t"]), pl_to=t(states["PL"]["apr_sep_2025_t"]),
        sk_change=f'{-states["SK"]["apr_sep_change_pct"]:.0f}%', dk_change=f'{-states["DK"]["apr_sep_change_pct"]:.0f}%', nl_change=f'{-states["NL"]["apr_sep_change_pct"]:.0f}%',
        de_change=f'{-states["DE"]["apr_sep_change_pct"]:.0f}%', fr_change=f'{states["FR"]["apr_sep_change_pct"]:.0f}%',
        de_share=pct(states["DE"]["china_t_2025"] / eu["china_t_2025"], 0), de_2025=t(states["DE"]["china_t_2025"]),
        price24=f'{n["china_eur_per_kg"]["2024"]:.2f}', price25=f'{n["china_eur_per_kg"]["2025"]:.2f}',
        price_may25=f'{price["2025-05"]:.2f}', price_jul25=f'{price["2025-07"]:.2f}', price_jul24=f'{price["2024-07"]:.2f}', price_sep26=f'{price["2026-09"]:.2f}',
        price_year_change=pct(1 - n["china_eur_per_kg"]["2025"] / n["china_eur_per_kg"]["2024"]),
        price_jul_change=pct(price["2025-07"] / price["2024-07"] - 1, 0),
        chart_states=change_chart([(MEMBER_NAMES[code], states[code]["apr_sep_change_pct"], states[code]["apr_sep_change_t"]) for code in order],
                                  "China-origin mass under CN 8505 11 10 by member state, April to September 2025 against the same months of 2024"),
    )
    statement_rows = []
    for row in table("statements_selected.csv"):
        stated = row["what_it_states"][:1].upper() + row["what_it_states"][1:]
        statement_rows.append(f'<tr><th scope="row">{day(row["date"])}</th><td>{escape(row["issuer"])}</td><td>“{escape(row["exact_quote"])}”</td>'
                              f'<td>{escape(stated)}</td><td><a href="{escape(row["url"], quote=True)}">source</a></td></tr>')
    values["statement_rows"] = "\n".join(statement_rows)

    # exports
    values.update(
        exp_t=t(shipped["t"]), exp_price=f'{shipped["eur_per_kg"]:.0f}', imp_price=f'{shipped["import_eur_per_kg"]:.0f}', net_t=t(round(shipped["net_imports_t"], -2)),
        exp_dest=", ".join(f'{item["name"]} {t(item["t"])} t' for item in shipped["destinations"]),
        exp_us_share=pct(shipped["destinations"][0]["share"], 0),
    )
    makers = inputs["europe_chain"]["makers"]
    values.update(ph_quote=escape(makers["us_commerce_ph_quote"]), hitachi_quote=escape(makers["us_commerce_hitachi_quote"]),
                  shinetsu_quote=escape(makers["shinetsu_quote"]), shinetsu_t=t(makers["shinetsu_capacity_t"]))
    return values
