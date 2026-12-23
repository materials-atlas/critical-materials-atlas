"""Build the rare-earth magnet study and its record from data files in this folder.

Reads   evidence_inputs.json          figures and quotations transcribed from the sources
        out/comext_audit.json         Eurostat cells filed on 24 November 2026 (China and extra-EU)
        out/comext_origins.json       annual import mass by declared origin, 2023 to 2025
        out/comext_monthly.json       monthly import mass and value by declared origin
        out/prodcom_vehicles.json     EU sold production of vehicles with an electric motor
        us_census_magnets.json        US imports of sintered samarium-cobalt and NdFeB magnets
        out/magnet_trade.json         world trade by value (BACI), unchanged
        study.template                the page text
Writes  out/magnet_chain.json and magnet-chain.html

Nothing here downloads. Every share, sum and ratio on the page is computed below, and the
build stops with a plain message when a sentence of the page would no longer match the numbers.
"""

from __future__ import annotations

import json
import re
from html import escape, unescape
from pathlib import Path
from string import Template

import chain_data
import goods_model
import revision_text


HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "study.template"
RECORD = OUT / "magnet_chain.json"
ARTICLE = HERE / "magnet-chain.html"

REVISION = "2026-12-23"
REVISION_TEXT = "23 December 2026"
REFERENCE_YEAR = "2025"                      # latest full year, used for the arithmetic on shares
CUTS = (0.10, 0.25, 0.50)
STRESS_MONTHS = (4, 5, 6, 7, 8, 9)           # the comparison filed on 24 November 2026
SHOWN_ORIGINS = ("CN", "PH", "VN", "GB", "CH", "JP")
ORIGIN_NAMES = {"CN": "China", "PH": "Philippines", "VN": "Viet Nam", "GB": "United Kingdom",
                "CH": "Switzerland", "JP": "Japan"}
MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
LONG_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December")
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
NAVY, TEAL, AMBER, GREY, INK = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"
EMBEDDED = ("Magnets inside imported motors, generators, vehicles and other goods are declared as those goods "
            "and are not counted.")
ROUNDING = ("Totals, shares and changes are computed from unrounded values, so printed rows can differ from a "
            "printed total by one tonne.")
US_FLAGGED = ("2025", "2026")                # shipped weight of the US samarium-cobalt line breaks from its value
US_PERIOD = {"2026": "January to September 2026"}
LINK_LABELS = {
    "comext": "Eurostat Comext", "cn2023": "Combined Nomenclature 2023", "cn2022": "Combined Nomenclature 2022",
    "cn2026": "Combined Nomenclature 2026", "cn2027": "Combined Nomenclature 2027", "cbp": "US Customs Bulletin, 11 September 2024",
    "uk_ruling": "UK Advance Tariff Ruling 600005854",
    "cui2022": "Cui and others, 2022, Table II", "iea_ree": "IEA, Rare Earth Elements (2026)",
    "iea": "IEA, executive summary", "outlook": "IEA 2026 outlook announcement",
    "iea_gcmo2025": "IEA, Global Critical Minerals Outlook 2025", "census": "US Census Bureau data, derived table",
    "doe": "US Department of Energy (2022)", "commerce232": "US Department of Commerce (2022)",
    "vac_sds_ndfeb": "maker's data sheet, NdFeB", "vac_sds_smco5": "maker's data sheet, SmCo5",
    "vac_sds_sm2co17": "maker's data sheet, Sm2Co17", "jrc2023": "Joint Research Centre (2023)",
    "erma2021": "European Raw Materials Alliance (2021)", "com945": "COM(2025) 945",
    "ec_ree_factsheet": "Commission factsheet on rare earths (2025)", "ec_crm2020": "Commission factsheets (2020)",
    "mofcom18": "Announcement No. 18 of 2025", "mofcom57": "Announcement No. 57 of 2025",
    "mofcom70": "Announcement No. 70 of 2025", "mofcom2026_58": "Announcement No. 58 of 2026",
    "windeurope2024": "WindEurope, 2024 statistics", "windeurope2025": "WindEurope, 2025 statistics",
    "prodcom": "Eurostat PRODCOM extract", "prodcom_meta": "PRODCOM metadata", "usgs": "USGS mine table",
    "bgs": "BGS World Mineral Statistics", "baci": "CEPII BACI V202601", "geonom": "Eurostat geonomenclature",
    "japan_tariff": "Japan's tariff schedule", "export_controls": "Atlas export-controls study",
    "casestudies": "Atlas validation note", "neo_call": "Neo, earnings call of 10 November 2026",
    "neo_commercial": "Neo, 14 September 2026", "neo_fund": "Neo, 19 October 2026", "neo_aif": "Neo, annual information form",
    "neo_mda": "Neo, third-quarter 2026 report", "neo_open": "Neo, 22 September 2025",
    "energyfuels": "Energy Fuels, June 2026", "vac_brochure": "Vacuumschmelze brochure", "solvay": "Solvay, 8 April 2025",
    "carester": "Carester", "mkango": "Mkango, November 2026", "mkango_de": "Mkango, Germany", "reetec": "REEtec",
    "ionic": "Ionic Technologies", "lcm_lacq": "Less Common Metals, Lacq declaration", "usar_10k": "USA Rare Earth, annual report",
    "usar_jan2026": "USA Rare Earth, January 2026", "usar_sep2025": "USA Rare Earth, 29 September 2025",
    "lcm_about": "Less Common Metals", "magneti": "Magneti Ljubljana", "schramberg": "MS-Schramberg", "neorem": "Neorem",
    "magreesource": "MagREEsource", "arnold": "Arnold Magnetic Technologies", "bomatec": "Bomatec", "sgtec": "SG Technologies",
    "kolektor": "Kolektor", "baermann": "Max Baermann", "bonn": "Magnetfabrik Bonn", "schramberg_bonded": "MS-Schramberg",
    "sura": "Sura Magnets", "ceps2022": "CEPS (2022), Figure 9", "kfw2025": "KfW Research, Focus No. 516",
    "scrreen2023": "SCRREEN2 factsheet on rare earths (2023)", "jlmag2025": "JL MAG, annual report for 2025",
    "tianhe2024": "Baotou Tianhe Magnetics, prospectus", "neo_mda_2022q1": "Neo, first-quarter 2022 report",
    "neo_mda_2022q2": "Neo, second-quarter 2022 report", "efr_8k": "Energy Fuels, Form 8-K of 13 October 2026",
    "shinetsu2017": "Shin-Etsu Chemical, 22 June 2017", "prodcom_db": "Eurostat PRODCOM",
    "hmrc": "HMRC overseas trade statistics",
}


# ---------------------------------------------------------------- reading and formatting

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def t(value, places=0):
    return f"{value:,.{places}f}"


def signed(value):
    return f"{value:+,.0f}"


def pct(value, places=1):
    return f"{100 * value:.{places}f}%"


def money(value):
    return f"${value / 1e9:.1f}B" if value >= 1e9 else f"${value / 1e6:.1f}M"


def row(label, cells, attrs=""):
    data = "".join(f'<td class="n">{cell}</td>' for cell in cells)
    return f'<tr{attrs}><th scope="row">{label}</th>{data}</tr>'


def text_row(label, cells):
    data = "".join(f"<td>{cell}</td>" for cell in cells)
    return f'<tr><th scope="row">{label}</th>{data}</tr>'


def link(sources, key, label=None):
    source = sources[key]
    return f'<a href="{escape(source["url"], quote=True)}">{escape(label or LINK_LABELS.get(key) or source.get("label") or source["title"])}</a>'


# ---------------------------------------------------------------- calculations (tested in test_record_magnet.py)

def hhi(masses):
    """Herfindahl-Hirschman index of a list of masses, on a zero-to-one scale."""
    total = sum(masses)
    return sum((mass / total) ** 2 for mass in masses)


def hhi_of_total(masses, total):
    """Sum of squared shares of `total`, each mass counted separately.

    This is the index printed in Exhibit 1: every named origin enters on its own, and mass without
    a named origin stays in the denominator and adds nothing to the sum.
    """
    return sum((mass / total) ** 2 for mass in masses)


def origin_concentration(year_data):
    """Named-origin index and the range for all imports, as filed on 24 November 2026."""
    total = year_data["total"]["kg"]
    masses = [cell["kg"] for cell in year_data["named"].values()]
    named = sum(masses)
    unnamed = sum(cell["kg"] for cell in year_data["unnamed"].values())
    if total != named + unnamed:
        raise SystemExit("magnet study: origin masses do not add up to the extra-EU total")
    squares = sum(kg ** 2 for kg in masses)
    return {
        "unnamed_origin_kg": unnamed,
        "named_origin_hhi": squares / named ** 2,
        "all_import_hhi_bounds": [squares / total ** 2,
                                  (squares + 2 * max(masses) * unnamed + unnamed ** 2) / total ** 2],
    }


def period_by_origin(months, periods):
    """Sum monthly cells over a list of periods: {origin: {"kg", "eur"}} and the total."""
    origins, total = {}, {"kg": 0, "eur": 0}
    for period in periods:
        month = months[period]
        for unit in ("kg", "eur"):
            total[unit] += month["total"][unit]
        for code, cell in month["partners"].items():
            slot = origins.setdefault(code, {"kg": 0, "eur": 0})
            slot["kg"] += cell["kg"]
            slot["eur"] += cell["eur"]
    if sum(cell["kg"] for cell in origins.values()) != total["kg"]:
        raise SystemExit("magnet study: monthly origins do not add up to the extra-EU total")
    return origins, total


def shortfall(china_t, other_t, cuts=CUTS):
    """Tonnes that stated shares of China-origin mass amount to, for a year and for a quarter.

    Arithmetic on recorded gross imports. Other origins are held at their recorded level.
    `other_needed_t` is what the other origins would have to ship to make up the fall, and
    `other_needed_multiple` is that as a multiple of what they shipped.
    """
    rows = []
    for cut in cuts:
        missing = china_t * cut
        rows.append({
            "cut": cut,
            "missing_year_t": missing,
            "missing_quarter_t": missing / 4,
            "other_year_t": other_t,
            "other_quarter_t": other_t / 4,
            "multiple_of_other": missing / other_t,
            "other_needed_t": other_t + missing,
            "other_needed_multiple": (other_t + missing) / other_t,
        })
    return rows


def us_split(census):
    """Samarium-cobalt as a share of the two US sintered lines, by value and by shipped weight."""
    years = {}
    for year, data in census["years"].items():
        out = {}
        for origin in ("all_origins", "china"):
            smco, ndfeb = data[origin]["sintered_smco"], data[origin]["sintered_ndfeb"]
            smco_ship = smco["air_kg"] + smco["vessel_kg"]
            ndfeb_ship = ndfeb["air_kg"] + ndfeb["vessel_kg"]
            out[origin] = {
                "value_share": smco["usd"] / (smco["usd"] + ndfeb["usd"]),
                "shipped_share": smco_ship / (smco_ship + ndfeb_ship),
                "declared_share": (smco["declared_kg"] / (smco["declared_kg"] + ndfeb["declared_kg"])
                                   if smco["declared_kg"] is not None else None),
                "smco_shipped_t": smco_ship / 1000,
                "smco_declared_t": smco["declared_kg"] / 1000 if smco["declared_kg"] is not None else None,
                "smco_usd_per_shipped_kg": smco["usd"] / smco_ship,
                "smco_usd": smco["usd"],
            }
        years[year] = out
    return years


def extremes(us, years, origin, field):
    """Lowest and highest value of a field over a list of years, each with its year."""
    low = min(years, key=lambda year: us[year][origin][field])
    high = max(years, key=lambda year: us[year][origin][field])
    return {"min": us[low][origin][field], "min_year": low, "max": us[high][origin][field], "max_year": high}


def rounding_band(cell):
    """Eurostat's controlled rounding: the true value lies within one rounding base of the published one."""
    base = cell.get("rounding_base")
    if not base:
        return cell["units"], cell["units"], cell["units"]
    return cell["units"] - base, cell["units"], cell["units"] + base


def example_parts(p):
    """Magnet mass implied by one set of inputs, in tonnes, by use."""
    per_vehicle = p["pm_share"] * p["kg_per_motor"] / 1000          # one traction motor per vehicle
    parts = {
        "battery_electric": p["bev_units"] * per_vehicle,
        "hybrid_plug_in": p["phev_units"] * p["phev_pm_share"] * p["kg_per_motor"] / 1000,
        "hybrid_not_plug_in": p["other_hybrid_units"] * per_vehicle,
        "wind_offshore": p["offshore_gw"] * 1000 * p["offshore_pm_share"] * p["wind_kg_per_mw"] / 1000,
        "wind_onshore": p["onshore_gw"] * 1000 * p["onshore_pm_share"] * p["wind_kg_per_mw"] / 1000,
    }
    parts["total"] = sum(parts.values())
    return parts


def worked_example(vehicles, demand, year):
    """One central example and the effect of changing one input at a time.

    Vehicle inputs are EU production; wind inputs are capacity installed in the EU, wherever the
    turbines were made. Each change replaces a single input and reports the new total and its
    difference from the central total.
    """
    wind = demand["wind_gw"][year]
    central = demand["central"]
    low, mid, high = rounding_band(vehicles["hybrid_plug_in"])
    params = {
        "kg_per_motor": central["kg_per_motor"]["value"],
        "pm_share": central["pm_share"]["value"],
        "phev_pm_share": central["pm_share_phev"]["value"],
        "bev_units": vehicles["battery_electric"]["units"],
        "phev_units": mid,
        "other_hybrid_units": 0,
        "offshore_gw": round(wind["eu27_total"] - wind["eu27_onshore"], 3),
        "onshore_gw": wind["eu27_onshore"],
        "offshore_pm_share": central["wind_pm_share"]["offshore"]["value"],
        "onshore_pm_share": central["wind_pm_share"]["onshore"]["value"],
        "wind_kg_per_mw": central["wind_kg_per_mw"]["value"],
    }
    base = example_parts(params)
    alternatives = demand["alternatives"]
    changes = []

    def change(key, param, value, source=None, page=None):
        total = example_parts(dict(params, **{param: value}))["total"]
        changes.append({"key": key, "param": param, "value": value, "source": source, "page": page,
                        "total_t": total, "difference_t": total - base["total"]})

    for item in alternatives["kg_per_motor"]:
        change(f'kg_per_motor_{item["value"]:g}', "kg_per_motor", item["value"], item["source"], item["page"])
    for item in alternatives["pm_share"]:
        change(f'pm_share_{item["value"]:g}', "pm_share", item["value"], item["source"], item["page"])
    change("phev_units_low", "phev_units", low, "prodcom")
    change("phev_units_high", "phev_units", high, "prodcom")
    change("other_hybrids_included", "other_hybrid_units", vehicles["hybrid_not_plug_in"]["units"], "prodcom")
    for item in alternatives["wind_kg_per_mw"]:
        change(f'wind_kg_per_mw_{item["value"]:g}', "wind_kg_per_mw", item["value"], item["source"], item["page"])
    return {"year": year, "inputs": params, "central": base, "changes": changes,
            "gw_with_magnets": params["offshore_gw"] * params["offshore_pm_share"] + params["onshore_gw"] * params["onshore_pm_share"]}


# ---------------------------------------------------------------- evaluation and checks

def evaluate(inputs):
    audit = load(OUT / "comext_audit.json")
    origins = load(OUT / "comext_origins.json")
    monthly = load(OUT / "comext_monthly.json")
    vehicles = load(OUT / "prodcom_vehicles.json")
    census = load(HERE / "us_census_magnets.json")
    months = monthly["months"]
    periods = sorted(months)
    last = monthly["last_month"]
    last_year, last_month = last[:4], int(last[5:])
    partial = [f"{last_year}-{month:02d}" for month in range(1, last_month + 1)]
    partial_before = [f"{int(last_year) - 1}-{month:02d}" for month in range(1, last_month + 1)]

    # --- imports by origin: three full years from the annual extract, the latest months from the monthly one
    unnamed_codes = set(monthly["unnamed_partner_codes"])
    table = {}
    for year in ("2023", "2024", "2025"):
        data = origins["years"][year]
        table[year] = {
            "label": year,
            "origins_kg": {code: cell["kg"] for code, cell in data["named"].items()},
            "total_kg": data["total"]["kg"],
        }
        origin_concentration(data)                       # stops if the origins do not add up
        month_origins, month_total = period_by_origin(months, [f"{year}-{m:02d}" for m in range(1, 13)])
        if month_total["kg"] != data["total"]["kg"] or month_origins["CN"]["kg"] != data["named"]["CN"]["kg"]:
            raise SystemExit(f"magnet study: monthly and annual Comext extracts disagree for {year}")
        table[year]["china_value_share"] = month_origins["CN"]["eur"] / month_total["eur"]
        table[year]["china_eur_per_kg"] = month_origins["CN"]["eur"] / month_origins["CN"]["kg"]
        audit_row = audit["annual"]["rows"][year]
        if (round(audit_row["CN"]["QUANTITY_IN_100KG"]["value"] * 100) != data["named"]["CN"]["kg"]
                or round(audit_row["EXT_EU27_2020"]["QUANTITY_IN_100KG"]["value"] * 100) != data["total"]["kg"]):
            raise SystemExit(f"magnet study: the cells filed on 24 November 2026 no longer match for {year}")
    for key, months_list in (("latest", partial), ("latest_year_before", partial_before)):
        month_origins, month_total = period_by_origin(months, months_list)
        named = {code: cell["kg"] for code, cell in month_origins.items() if code not in unnamed_codes}
        table[key] = {
            "label": f"January to {LONG_MONTHS[last_month - 1]} {months_list[0][:4]}",
            "origins_kg": named, "total_kg": month_total["kg"],
            "china_value_share": month_origins["CN"]["eur"] / month_total["eur"],
            "china_eur_per_kg": month_origins["CN"]["eur"] / month_origins["CN"]["kg"],
        }
    for item in table.values():
        item["china_kg"] = item["origins_kg"]["CN"]
        item["other_kg"] = item["total_kg"] - item["china_kg"]
        item["china_share"] = item["china_kg"] / item["total_kg"]
        item["named_origins"] = len(item["origins_kg"])
        item["unnamed_kg"] = item["total_kg"] - sum(item["origins_kg"].values())
        item["concentration_index"] = hhi_of_total(item["origins_kg"].values(), item["total_kg"])
    imports = {key: {"total_t": item["total_kg"] / 1000, "china_t": item["china_kg"] / 1000,
                     "other_t": item["other_kg"] / 1000} for key, item in table.items()}

    # --- the monthly series and the comparison filed on 24 November 2026
    series = [{"period": period, "china_t": months[period]["partners"]["CN"]["kg"] / 1000,
               "other_t": (months[period]["total"]["kg"] - months[period]["partners"]["CN"]["kg"]) / 1000}
              for period in periods]
    china = {item["period"]: item["china_t"] for item in series}
    windows = {}
    for year in ("2024", "2025"):
        _, total = period_by_origin(months, [f"{year}-{m:02d}" for m in STRESS_MONTHS])
        china_kg = sum(months[f"{year}-{m:02d}"]["partners"]["CN"]["kg"] for m in STRESS_MONTHS)
        windows[year] = {"china_kg": china_kg, "other_kg": total["kg"] - china_kg, "extra_eu_kg": total["kg"]}
    filed = inputs["filed_2026_11_24"]
    episode = {
        "china_decline": 1 - windows["2025"]["china_kg"] / windows["2024"]["china_kg"],
        "other_decline": 1 - windows["2025"]["other_kg"] / windows["2024"]["other_kg"],
        "other_drop_t": (windows["2024"]["other_kg"] - windows["2025"]["other_kg"]) / 1000,
        "annual_gain": table["2025"]["china_kg"] / table["2024"]["china_kg"] - 1,
    }
    filed_ceiling = filed["phase_1b_t"] * (1 - filed["wind_share"]) * filed["months"] / 12
    filed_offset = filed_ceiling / (windows["2024"]["china_kg"] / 1000)
    growth = {
        "total": table["latest"]["total_kg"] / table["latest_year_before"]["total_kg"] - 1,
        "china": table["latest"]["china_kg"] / table["latest_year_before"]["china_kg"] - 1,
        "other": table["latest"]["other_kg"] / table["latest_year_before"]["other_kg"] - 1,
        "share_of_2025": table["latest"]["total_kg"] / table["2025"]["total_kg"],
        "months_above_year_before": sum(china[a] > china[b] for a, b in zip(partial, partial_before)),
        "months": len(partial),
    }

    # --- what is in the line
    world = inputs["world_output"]
    w20 = world["world_2020"]
    us = us_split(census)
    since_2022 = [year for year in us if int(year) >= 2022]
    weight_years = [year for year in us if year not in US_FLAGGED]
    us_summary = {
        "value_since_2022": extremes(us, since_2022, "all_origins", "value_share"),
        "shipped_unflagged_years": extremes(us, weight_years, "all_origins", "shipped_share"),
        "weight_years": [weight_years[0], weight_years[-1]],
    }

    # --- exhibit 1 arithmetic, the appendix, and the figures of scale
    reference = imports[REFERENCE_YEAR]
    falls = shortfall(reference["china_t"], reference["other_t"])
    scale = inputs["official_scale"]
    demand_in = inputs["demand"]
    need_year = str(demand_in["year"])
    example_result = worked_example(vehicles["years"][need_year], demand_in, need_year)
    example_result["imports_t"] = imports[need_year]["total_t"]
    wind_alt = {item["value"]: item for item in demand_in["alternatives"]["wind_kg_per_mw"]}
    doe_values = sorted(value for value, item in wind_alt.items() if item["source"] == "doe")
    ec_values = sorted(value for value, item in wind_alt.items() if item["source"] == "ec_crm2020")
    doe_wind = {"against_commission_direct_drive": [doe_values[0] / ec_values[-1], doe_values[-1] / ec_values[0]]}
    adopted = [item for item in example_result["changes"] if item["source"] != "doe" or item["param"] != "wind_kg_per_mw"]
    example_result["largest_change_outside_us_wind_figure"] = max(adopted, key=lambda item: abs(item["difference_t"]))
    usgs = inputs["usgs_mine_reo_tonnes"]

    results = {
        "imports_by_origin": table, "imports_t": imports, "monthly_series": series, "last_month": last,
        "comext_updated": monthly["updated"], "historical_windows": windows, "episode": episode, "growth": growth,
        "filed_check": {"block_ceiling_t": filed_ceiling, "gap_offset": filed_offset},
        "origin_addendum": {year: origin_concentration(origins["years"][year]) for year in ("2023", "2024", "2025")},
        "us_split": us, "us_summary": us_summary,
        "falls": falls,
        "implied_demand_t": scale["commission_t"] / scale["commission_share_of_demand"],
        "worked_example": example_result, "doe_wind_multiples": doe_wind,
        "usgs_china_mine_share": {year: usgs[year]["china"] / usgs[year]["world_rounded"] for year in ("2024", "2025")},
    }

    # --- checks: each one guards a sentence of the page
    april = [china[f"2025-{m:02d}"] for m in (4, 5, 6, 7)]
    before_october = [item["china_t"] for item in series if item["period"] < "2025-10"]
    by_key = {item["key"]: item for item in example_result["changes"]}
    central_total = example_result["central"]["total"]
    not_established = [item["origin"] for item in inputs["independence"] if "not established" in item["status"].lower()]
    plants = inputs["plants"]

    def count(stage, status, eu=True):
        return sum(1 for plant in plants if plant["stage"] == stage and plant["eu"] == eu and plant["status"] == status)

    usd_per_kg = {year: us[year]["all_origins"]["smco_usd_per_shipped_kg"] for year in ("2024", "2025", "2026")}
    checks = (
        (not monthly["observation_flags"], "a Comext cell now carries a flag"),
        (monthly["first_month"] == "2023-01" and last == "2026-09", "the monthly series no longer runs from January 2023 to September 2026"),
        (round(table["latest"]["total_kg"] / 1000) == 19955, "the nine-month 2026 total is no longer 19,955 tonnes"),
        (all(table[key]["china_share"] > 0.90 for key in ("2023", "2024", "2025", "latest")),
         "China's share of declared mass is no longer above nine tenths in every period, as the heading says"),
        (all(table[key]["named_origins"] > len(SHOWN_ORIGINS) and table[key]["unnamed_kg"] < 10000 for key in ("2023", "2024", "2025", "latest")),
         "the concentration index no longer rests on every named origin, or the mass without a named origin is no longer a few tonnes"),
        (f'{table["2024"]["concentration_index"]:.3f}' == "0.832" and f'{table["2025"]["concentration_index"]:.3f}' == "0.878",
         "the concentration index is no longer 0.832 in 2024 and 0.878 in 2025"),
        (sorted(table["2025"]["origins_kg"], key=table["2025"]["origins_kg"].get, reverse=True)[:2] == ["CN", "PH"]
         and sorted(table["2023"]["origins_kg"], key=table["2023"]["origins_kg"].get, reverse=True)[:2] == ["CN", "PH"],
         "the Philippines is no longer the second origin in 2023 and 2025"),
        (table["2025"]["origins_kg"]["PH"] < table["2023"]["origins_kg"]["PH"], "Philippine-origin mass no longer fell between 2023 and 2025"),
        (set(SHOWN_ORIGINS) == set(sorted(table["latest"]["origins_kg"], key=table["latest"]["origins_kg"].get, reverse=True)[:6]),
         "the six origins shown are no longer the six largest in the latest months"),
        (all(abs(table[year]["china_value_share"] - table[year]["china_share"]) < 0.02 for year in ("2023", "2024", "2025")),
         "China's share by value is no longer close to its share by mass in the three full years"),
        (abs(table["latest"]["china_share"] - table["2025"]["china_share"]) < 0.005,
         "China's share in the latest months is no longer nearly the same as in 2025"),
        (len(not_established) == 5 and len(inputs["independence"]) == 7,
         "the table on makers' inputs no longer has five of seven rows where the source of metal or alloy is not established"),
        (abs(table["latest"]["china_share"] - table["latest_year_before"]["china_share"]) < 0.005,
         "China's share in January to September is no longer nearly the same in 2025 and 2026"),
        (falls[0]["missing_year_t"] > falls[0]["other_year_t"], "one tenth of China-origin mass no longer exceeds the mass of all other origins"),
        (2.4 < falls[0]["other_needed_multiple"] < 2.6 and round(falls[0]["other_needed_t"]) == 3277,
         "other origins would no longer need about 3,277 tonnes, about 2.5 times their mass"),
        (w20["sintered_ndfeb_t"] > 40 * w20["smco_t"], "the 2020 estimate no longer puts sintered NdFeB at more than forty times samarium-cobalt"),
        (us_summary["value_since_2022"]["max"] < 0.05, "the US value share from 2022 is no longer under 5%"),
        (us_summary["weight_years"] == ["2016", "2024"] and us_summary["shipped_unflagged_years"]["max"] < 0.05,
         "the US shipped-weight share for 2016 to 2024 is no longer under 5%"),
        (usd_per_kg["2025"] < 15 and usd_per_kg["2026"] < 15 and usd_per_kg["2024"] > 50,
         "the break in US value per shipped kilogram in 2025 and 2026 no longer reads as stated"),
        (us["2022"]["all_origins"]["smco_declared_t"] > 10 * us["2022"]["all_origins"]["smco_shipped_t"],
         "the declared kilograms of the US samarium-cobalt line in 2022 no longer exceed ten times the shipped weight"),
        (count("Metal", "Operating") == 0 and count("Metal and alloy", "Operating", eu=False) == 1 and count("Sintered NdFeB", "Ramping") == 1
         and count("Sintered NdFeB", "Operating") == 4 and count("Alloy", "Operating") == 2,
         "the plant counts behind the paragraph on the plant register changed"),
        (round(results["implied_demand_t"]) == 19000, "the figure implied by the Commission's sentence is no longer 19,000 tonnes"),
        (abs(example_result["inputs"]["offshore_gw"] - 1.4) < 1e-9, "offshore installations in 2024 are no longer 1.4 GW"),
        (round(central_total) == 4519 and example_result["inputs"]["phev_pm_share"] == 1.0,
         "the central worked example no longer gives 4,519 tonnes with every plug-in hybrid on a permanent-magnet motor"),
        (example_result["largest_change_outside_us_wind_figure"]["key"] == "kg_per_motor_4"
         and by_key["wind_kg_per_mw_2700"]["difference_t"] > by_key["kg_per_motor_4"]["difference_t"],
         "the largest changes of the worked example are no longer in the order the page gives"),
        (2.2 < doe_wind["against_commission_direct_drive"][0] < 2.3 and 4.5 < doe_wind["against_commission_direct_drive"][1] < 4.6,
         "the US Department of Energy wind figure is no longer 2.25 to 4.57 times the Commission's range"),
        (april == sorted(april, reverse=True), "China-origin mass no longer fell each month from April to July 2025"),
        (china["2025-10"] > max(before_october), "October 2025 is no longer the highest month to that date"),
        (growth["months_above_year_before"] == growth["months"] == 9, "China-origin mass is no longer above the year before in each month of 2026"),
        (growth["other"] > 0 and growth["china"] > 0.3, "the 2026 growth figures no longer read as stated"),
        (windows["2024"] == filed["apr_sep_2024"] and {k: windows["2025"][k] for k in ("china_kg", "other_kg")} == filed["apr_sep_2025"],
         "the April to September comparison filed on 24 November 2026 no longer reproduces"),
        (round(episode["china_decline"], 3) == filed["china_decline"] and round(episode["other_decline"], 3) == filed["other_decline"]
         and round(episode["annual_gain"], 3) == filed["annual_gain"], "the filed percentage changes no longer reproduce"),
        (round(filed_ceiling) == filed["block_ceiling_t"] and round(filed_offset, 3) == filed["gap_offset"],
         "the filed 11.1% comparison no longer reproduces"),
        (round(results["usgs_china_mine_share"]["2024"], 2) == 0.71 and round(results["usgs_china_mine_share"]["2025"], 2) == 0.69,
         "the USGS ratios are no longer about 71% and 69%"),
    )
    for ok, message in checks:
        if not ok:
            raise SystemExit("magnet page text no longer matches the data: " + message)
    results["chain"] = chain_data.evaluate(inputs, results, census, monthly)
    results["goods"] = goods_model.evaluate(results)
    results["feed"] = revision_text.feed(inputs)
    return results


# ---------------------------------------------------------------- chart

def chart_monthly(series, measures):
    width, height, left, right, top, bottom = 640, 300, 44, 62, 40, 30
    plot_w, plot_h = width - left - right, height - top - bottom
    peak = 2500
    step = plot_w / len(series)

    def x(index):
        return left + (index + 0.5) * step

    def y(value):
        return top + plot_h * (1 - value / peak)

    index = {item["period"]: i for i, item in enumerate(series)}
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Declared net mass under CN 8505 11 10 by month, '
           f'January 2023 to September 2026, China and all other origins" style="{FONT};font-size:11.5px">']
    for value in range(0, peak + 1, 500):
        out.append(f'<line x1="{left}" y1="{y(value):.1f}" x2="{width - right}" y2="{y(value):.1f}" stroke="{GREY}" stroke-width="0.6"/>')
        out.append(f'<text x="{left - 6}" y="{y(value) + 4:.1f}" text-anchor="end" fill="{INK}">{value:,}</text>')
    out.append(f'<text x="{left - 38}" y="{top - 24}" fill="{INK}">Tonnes a month</text>')
    for i, item in enumerate(series):
        if item["period"].endswith("-01"):
            edge = left + i * step
            out.append(f'<line x1="{edge:.1f}" y1="{top + plot_h}" x2="{edge:.1f}" y2="{top + plot_h + 5}" stroke="{INK}" stroke-width="0.8"/>')
            out.append(f'<text x="{edge + 3:.1f}" y="{height - 8}" fill="{INK}">{item["period"][:4]}</text>')
    lifts, anchors = (0, 12, 0, 12), ("end", "end", "start", "start")
    for n, measure in enumerate(measures):
        period, day = measure["date"][:7], int(measure["date"][8:])
        if period not in index:
            continue
        mark = left + (index[period] + (day - 1) / 30) * step
        label_y = top - 6 - lifts[n]
        out.append(f'<line x1="{mark:.1f}" y1="{label_y + 3}" x2="{mark:.1f}" y2="{top + plot_h}" stroke="{AMBER}" stroke-width="1.2" stroke-dasharray="4 3">'
                   f'<title>{escape(measure["label"])}: {escape(measure["status"])}</title></line>')
        shift = -3 if anchors[n] == "end" else 3
        short = measure["label"].replace("April", "Apr").replace("October", "Oct").replace("November", "Nov")
        out.append(f'<text x="{mark + shift:.1f}" y="{label_y}" text-anchor="{anchors[n]}" fill="{AMBER}">{short}: {escape(measure["status"])}</text>')
    for key, colour, name in (("china_t", TEAL, "China"), ("other_t", NAVY, "All other origins")):
        points = " ".join(f"{x(i):.1f},{y(item[key]):.1f}" for i, item in enumerate(series))
        out.append(f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="1.8"/>')
        for i, item in enumerate(series):
            month = f'{MONTH_NAMES[int(item["period"][5:]) - 1]} {item["period"][:4]}'
            out.append(f'<circle cx="{x(i):.1f}" cy="{y(item[key]):.1f}" r="2.1" fill="{colour}"><title>{name}, {month}: {item[key]:,.0f} tonnes</title></circle>')
        end = series[-1]
        out.append(f'<text x="{x(len(series) - 1) + 6:.1f}" y="{y(end[key]) + 4:.1f}" fill="{colour}">{end[key]:,.0f} t</text>')
    first = series[0]
    out.append(f'<text x="{x(0) + 4:.1f}" y="{y(first["china_t"]) - 16:.1f}" fill="{TEAL}">China</text>')
    early_peak = max(item["other_t"] for item in series[:12])
    out.append(f'<text x="{x(0) + 4:.1f}" y="{y(early_peak) - 9:.1f}" fill="{NAVY}">All other origins</text>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- page

def render(inputs, r):
    sources = inputs["sources"]
    line = inputs["customs_line"]
    stage = inputs["stage_shares"]
    world = inputs["world_output"]
    comp = inputs["composition"]
    scale = inputs["official_scale"]
    demand_in = inputs["demand"]
    table, imports, us = r["imports_by_origin"], r["imports_t"], r["us_split"]
    columns = ("2023", "2024", "2025", "latest")

    def s(*keys):
        return " · ".join(link(sources, key) for key in keys)

    # stage figure
    stage_map = []
    for item in stage["stages"]:
        shown = f'China {pct(item["china_share"], 0)} of world output' if item["china_share"] is not None else "Comparable output share unavailable"
        stage_map.append(f'<li class="hop"><b>{escape(item["stage"])}</b><span>{escape(item["denominator"])}</span><strong>{shown}</strong></li>')

    # exhibit 1
    def cell(item, kg):
        return f'{t(kg / 1000)} <span class="note">({pct(kg / item["total_kg"])})</span>'

    origin_rows = []
    for code in SHOWN_ORIGINS:
        origin_rows.append(row(ORIGIN_NAMES[code], [cell(table[c], table[c]["origins_kg"].get(code, 0)) for c in columns]))
    origin_rows.append(row("All remaining origins", [
        cell(table[c], table[c]["total_kg"] - sum(table[c]["origins_kg"].get(code, 0) for code in SHOWN_ORIGINS)) for c in columns]))
    origin_rows.append(row("All origins other than China", [cell(table[c], table[c]["other_kg"]) for c in columns]))
    origin_rows.append(row("Total from outside the EU", [t(table[c]["total_kg"] / 1000) for c in columns]))
    origin_rows.append(row("China's share by value", [pct(table[c]["china_value_share"]) for c in columns]))
    origin_rows.append(row("Concentration index, every named origin counted separately",
                           [f'{table[c]["concentration_index"]:.3f}' for c in columns]))
    independence_rows = [text_row(escape(item["origin"]), [
        escape(item["finding"]) + (" " + escape(item["evidence"]) if item["evidence"] != "None." else "")
        + (" " + s(*item["sources"]) + "." if item["sources"] else ""), escape(item["status"])])
        for item in inputs["independence"]]

    # the US record
    us_rows = []
    for year, data in us.items():
        flag = " †" if year in US_FLAGGED else ""
        us_rows.append(row(US_PERIOD.get(year, year), [pct(data["all_origins"]["value_share"]),
                                                       pct(data["all_origins"]["shipped_share"]) + flag]))
    summary = r["us_summary"]
    value_range, weight_range = summary["value_since_2022"], summary["shipped_unflagged_years"]

    # exhibit 2
    plant_rows, previous = [], None
    for plant in inputs["plants"]:
        place = escape(plant["place"]) + ("" if plant["eu"] else " <span class=\"note\">(outside the EU)</span>")
        first = escape(plant["stage"]) if plant["stage"] != previous else ""
        previous = plant["stage"]
        dates = f'<br><span class="note">{escape(plant["dates"])}</span>' if plant.get("dates") else ""
        plant_rows.append(f'<tr><th scope="row">{first}</th><td>{escape(plant["operator"])}<br><span class="note">{place}</span></td>'
                          f'<td><strong>{escape(plant["status"])}</strong>{dates}</td><td>{escape(plant["capacity"])}</td><td>{escape(plant["output"])}</td>'
                          f'<td>{escape(plant.get("inputs", "Not stated"))}</td>'
                          f'<td>{escape(plant["owner"])}: {escape(plant["basis"])}<br><span class="note">{s(*plant["sources"])}</span></td></tr>')

    # appendix: a worked example
    ex = r["worked_example"]
    p, central = ex["inputs"], ex["central"]
    cw = demand_in["central"]
    example_rows = [
        text_row(f'Passenger vehicles with only an electric motor, EU sold production, {ex["year"]}',
                 [t(p["bev_units"]), f'{link(sources, "prodcom")}; flagged by Eurostat as an estimate.', t(central["battery_electric"])]),
        text_row(f'Plug-in hybrids, EU sold production, {ex["year"]}',
                 [t(p["phev_units"]), f'{link(sources, "prodcom")}; a rounded figure, published with a range ({link(sources, "prodcom_meta")}).',
                  t(central["hybrid_plug_in"])]),
        text_row("Share of battery-electric cars with a permanent-magnet traction motor",
                 [pct(p["pm_share"], 0), f'{link(sources, "jrc2023")}, p. {cw["pm_share"]["page"]}: two motor types with permanent magnets, 55% and 22% of motors in 2020; '
                  f'p. {cw["pm_share_phev"]["page"]}: “{escape(cw["pm_share_phev"]["quote"])}”', ""]),
        text_row("Share of plug-in hybrids with a permanent-magnet traction motor",
                 [pct(p["phev_pm_share"], 0), f'{link(sources, "jrc2023")}, p. {cw["pm_share_phev"]["page"]}, the same sentence.', ""]),
        text_row("Magnet mass per such motor, one motor per vehicle",
                 [f'{p["kg_per_motor"]:g} kg', f'{link(sources, "jrc2023")}, p. {cw["kg_per_motor"]["page"]}: “1.5 kg” on average.', ""]),
        text_row(f'Wind capacity installed offshore in the EU-27, {ex["year"]}',
                 [f'{p["offshore_gw"]:.1f} GW', f'{link(sources, "windeurope" + ex["year"])}, an industry association; all taken to have permanent-magnet generators '
                  f'(“nearly all” in 2020: {link(sources, "jrc2023")}, p. {cw["wind_pm_share"]["offshore"]["page"]}).', t(central["wind_offshore"])]),
        text_row(f'Wind capacity installed onshore in the EU-27, {ex["year"]}',
                 [f'{p["onshore_gw"]:.1f} GW', f'{link(sources, "windeurope" + ex["year"])}; {pct(p["onshore_pm_share"], 0)} of that capacity with permanent-magnet generators '
                  f'(“around 13%” in 2020: {link(sources, "jrc2023")}, p. {cw["wind_pm_share"]["onshore"]["page"]}).', t(central["wind_onshore"])]),
        text_row("Magnet mass per MW of a turbine with a permanent-magnet generator",
                 [f'{t(p["wind_kg_per_mw"])} kg', f'{link(sources, "jrc2023")}, p. {cw["wind_kg_per_mw"]["page"]}: “600 kg per MW” on average; turbine type not named.', ""]),
        text_row("Central example, sum", ["", "", f'<strong>{t(central["total"])}</strong>']),
    ]
    change_labels = {
        "kg_per_motor_1": "Magnet mass per motor 1 kg, the low end of “1-2 kg”",
        "kg_per_motor_2": "Magnet mass per motor 2 kg, the high end of “1-2 kg”",
        "kg_per_motor_4": "Magnet mass per motor 4 kg, the high end of “2 kilogrammes (kg) to 4 kg”",
        "pm_share_1": "All battery-electric cars have a permanent-magnet motor (“between 90% and 100%” by 2025)",
        "phev_units_low": "Plug-in hybrids at the low end of Eurostat's range",
        "phev_units_high": "Plug-in hybrids at the high end of Eurostat's range",
        "other_hybrids_included": "Hybrids that do not plug in are added at the mass and share used for battery-electric cars",
        "wind_kg_per_mw_700": "Wind at 700 kg per MW, the low end given for direct-drive turbines",
        "wind_kg_per_mw_1200": "Wind at 1,200 kg per MW, the high end given for direct-drive turbines",
        "wind_kg_per_mw_2700": "Wind at 2.7 tonnes per MW, the low end of the US Department of Energy's figure (not adopted)",
        "wind_kg_per_mw_3200": "Wind at 3.2 tonnes per MW, its high end (not adopted)",
    }
    change_rows = []
    for item in ex["changes"]:
        shown = {"phev_units": t(item["value"]), "other_hybrid_units": t(item["value"])}.get(item["param"], "")
        label = change_labels[item["key"]] + (f' ({shown} vehicles)' if shown else "")
        source = link(sources, item["source"]) + (f', p. {item["page"]}' if item["page"] else "")
        change_rows.append(text_row(label, [source, t(item["total_t"]), signed(item["difference_t"])]))

    # monthly section and filed notes
    series = r["monthly_series"]
    china = {item["period"]: item["china_t"] for item in series}
    pairs = [(china[f"2024-{m:02d}"], china[f"2025-{m:02d}"]) for m in STRESS_MONTHS]
    month_rows = [row(MONTH_NAMES[m - 1], [t(a), t(b2), f"{(b2 / a - 1) * 100:+.1f}%"]) for m, (a, b2) in zip(STRESS_MONTHS, pairs)]
    windows = r["historical_windows"]
    window_rows = [row(year, [t(windows[year]["china_kg"] / 1000), t(windows[year]["other_kg"] / 1000), t(windows[year]["extra_eu_kg"] / 1000)])
                   for year in ("2024", "2025")]
    measure_items = "".join(f'<li><strong>{escape(m["label"])}.</strong> {escape(m["text"])} {link(sources, m["source"])}.</li>' for m in inputs["measures"])
    addendum_rows = [row(year, [f'{item["unnamed_origin_kg"] / 1000:,.3f}', f'{item["named_origin_hhi"]:.5f}',
                                "–".join(f"{v:.5f}" for v in item["all_import_hhi_bounds"])])
                     for year, item in r["origin_addendum"].items()]

    # trade appendix, unchanged
    trade = load(OUT / "magnet_trade.json")
    trade_year = str(trade["years"][-1])
    trade_rows = []
    for code, item in trade["codes"].items():
        stats = trade["years_data"][trade_year][code]
        leader = stats["exporters"][0]
        trade_rows.append(f'<tr data-trade-code="{code}"><th scope="row">{escape(item["title"])} (HS {code})</th><td>{money(stats["world_usd"])}</td>'
                          f'<td>{escape(leader["name"])} · {leader["share"]:.0%}</td><td>{escape(inputs["trade_boundaries"][code])}</td></tr>')

    latest, before = table["latest"], table["latest_year_before"]
    g = r["growth"]
    falls = r["falls"]
    doe = r["doe_wind_multiples"]
    by_key = {item["key"]: item for item in ex["changes"]}

    def usd(year, places=2):
        return f'{us[year]["all_origins"]["smco_usd"] / 1e6:.{places}f}'

    def per_kg(year):
        return f'{us[year]["all_origins"]["smco_usd_per_shipped_kg"]:.1f}'

    values = dict(
        title=escape(title(r)), deck=escape(deck(r)), revision=REVISION, revision_text=REVISION_TEXT,
        embedded=EMBEDDED, rounding=ROUNDING,
        t2024=t(imports["2024"]["total_t"]), t2025=t(imports["2025"]["total_t"]),
        t2026=t(imports["latest"]["total_t"]), cn2026=t(imports["latest"]["china_t"]), other2026=t(imports["latest"]["other_t"]),
        t2025_same=t(imports["latest_year_before"]["total_t"]), cn2025_same=t(imports["latest_year_before"]["china_t"]),
        other2025_same=t(imports["latest_year_before"]["other_t"]),
        cn2025_share=pct(table["2025"]["china_share"]), other2025=t(imports["2025"]["other_t"]),
        s2023=pct(table["2023"]["china_share"]), s2024=pct(table["2024"]["china_share"]), s2025=pct(table["2025"]["china_share"]),
        s2026=pct(latest["china_share"]),
        hhi2024=f'{table["2024"]["concentration_index"]:.3f}', hhi2025=f'{table["2025"]["concentration_index"]:.3f}',
        unnamed2025=t(table["2025"]["unnamed_kg"] / 1000), origins2025=table["2025"]["named_origins"],
        ph2023=t(table["2023"]["origins_kg"]["PH"] / 1000), ph2025=t(table["2025"]["origins_kg"]["PH"] / 1000),
        v2026=pct(latest["china_value_share"]),
        cut10_year=t(falls[0]["missing_year_t"]), cut25_year=t(falls[1]["missing_year_t"]), cut50_year=t(falls[2]["missing_year_t"]),
        cut10_q=t(falls[0]["missing_quarter_t"]), cut25_q=t(falls[1]["missing_quarter_t"]), cut50_q=t(falls[2]["missing_quarter_t"]),
        cut10_multiple=f'{falls[0]["multiple_of_other"]:.1f}',
        other_needed=t(falls[0]["other_needed_t"]), other_needed_multiple=f'{falls[0]["other_needed_multiple"]:.1f}',
        reference_year=REFERENCE_YEAR, cn_reference=t(imports[REFERENCE_YEAR]["china_t"]),
        implied_demand=t(r["implied_demand_t"]),
        line_wording=escape(line["wording"]), line_parent=escape(line["parent_wording"]),
        blanks_quote=escape(line["blanks_quote"]), housing_quote_uk=escape(line["housing_quote_uk"]),
        housing_quote_us=escape(line["housing_quote_us"]), iea_label=escape(line["iea_label"]),
        metal_quote=escape(scale["commission_metal_quote"]), jrc_quote=escape(scale["jrc_quote"]),
        jrc_makers_quote=escape(scale["jrc_makers_quote"]), jrc_sinter_quote=escape(scale["jrc_sinter_quote"]),
        neorem_quote=escape(scale["neorem_quote"]), neo_ramp_quote=escape(scale["neo_ramp_quote"]),
        commission_quote=escape(scale["commission_quote"]), neo_low_quote=escape(scale["neo_low_quote"]),
        silmet_quote=escape(scale["silmet_quote"]),
        w_smco=t(world["world_2020"]["smco_t"]), w_ndfeb=t(world["world_2020"]["sintered_ndfeb_t"]),
        ndfeb_quote=escape(stage["ndfeb_share_quote"]), ndfeb_phrase=escape(stage["ndfeb_share_phrase"]),
        s2025_same=pct(before["china_share"]), rows_not_established=5, rows_inputs=len(inputs["independence"]),
        silmet_feed_quote=escape(scale["silmet_feed_quote"]),
        smco_use_quote=escape(stage["smco_use_quote"]),
        us_val_min=pct(value_range["min"]), us_val_min_period=US_PERIOD.get(value_range["min_year"], value_range["min_year"]),
        us_val_max=pct(value_range["max"]), us_val_max_period=US_PERIOD.get(value_range["max_year"], value_range["max_year"]),
        us_wt_min=pct(weight_range["min"]), us_wt_max=pct(weight_range["max"]),
        us_ship_2024=t(us["2024"]["all_origins"]["smco_shipped_t"], 1), us_ship_2025=t(us["2025"]["all_origins"]["smco_shipped_t"], 1),
        us_ship_2026=t(us["2026"]["all_origins"]["smco_shipped_t"], 1),
        us_usd_2024=usd("2024"), us_usd_2025=usd("2025"), us_usd_2026=usd("2026"),
        us_uv_2024=per_kg("2024"), us_uv_2025=per_kg("2025"), us_uv_2026=per_kg("2026"),
        us_decl_2022=t(us["2022"]["all_origins"]["smco_declared_t"]), us_ship_2022=t(us["2022"]["all_origins"]["smco_shipped_t"]),
        ndfeb_doe_quote=escape(comp["ndfeb_total_doe_quote"]),
        ndfeb_range=f'{pct(comp["ndfeb_maker_range"][0], 0)} to {pct(comp["ndfeb_maker_range"][1], 0)}',
        smco5_range=f'{pct(comp["smco5_maker_range"][0], 0)} to {pct(comp["smco5_maker_range"][1], 0)}',
        sm2co17_range=f'{pct(comp["sm2co17_maker_range"][0], 0)} to {pct(comp["sm2co17_maker_range"][1], 0)}',
        coating_max=pct(comp["coating_max"], 0), dy_low=pct(comp["dy_range_by_grade"][0]), dy_high=pct(comp["dy_range_by_grade"][1], 0),
        usgs_2024=pct(r["usgs_china_mine_share"]["2024"], 0), usgs_2025=pct(r["usgs_china_mine_share"]["2025"], 0),
        usgs_china=t(inputs["usgs_mine_reo_tonnes"]["2024"]["china"]), usgs_world_2024=t(inputs["usgs_mine_reo_tonnes"]["2024"]["world_rounded"]),
        usgs_world_2025=t(inputs["usgs_mine_reo_tonnes"]["2025"]["world_rounded"]),
        refining_2025=pct(stage["refining_2025_all_rare_earths"]["share"], 0),
        stage_map="\n".join(stage_map), origin_rows="\n".join(origin_rows),
        independence_rows="\n".join(independence_rows), us_rows="\n".join(us_rows),
        plant_rows="\n".join(plant_rows), example_rows="\n".join(example_rows),
        change_rows="\n".join(change_rows), month_rows="\n".join(month_rows), window_rows="\n".join(window_rows),
        measure_items=measure_items, addendum_rows="\n".join(addendum_rows), trade_rows="\n".join(trade_rows),
        trade_year=trade_year, latest_label=latest["label"],
        chart_monthly=chart_monthly(series, inputs["measures"]),
        other_drop=t(r["episode"]["other_drop_t"]),
        ex_year=ex["year"], ex_total=t(central["total"]), ex_imports=t(ex["imports_t"]),
        ex_vehicles=t(central["battery_electric"] + central["hybrid_plug_in"]),
        ex_wind=t(central["wind_offshore"] + central["wind_onshore"]),
        ex_kg4=signed(by_key["kg_per_motor_4"]["difference_t"]),
        ex_wind_doe_low=signed(by_key["wind_kg_per_mw_2700"]["difference_t"]), ex_wind_doe_high=signed(by_key["wind_kg_per_mw_3200"]["difference_t"]),
        doe_low=f'{doe["against_commission_direct_drive"][0]:.2f}', doe_high=f'{doe["against_commission_direct_drive"][1]:.2f}',
        doe_type_quote=escape(demand_in["doe_wind"]["type_quote"]),
        geared_quote=escape(demand_in["geared_statement"]["quote"]),
        embedded_quote=escape(demand_in["embedded_quote"]), conventional_quote=escape(demand_in["conventional_car_quote"]),
        apr25=t(china["2025-04"]), jul25=t(china["2025-07"]), sep25=t(china["2025-09"]), oct25=t(china["2025-10"]),
        china_decline=pct(r["episode"]["china_decline"]), other_decline=pct(r["episode"]["other_decline"]),
        annual_gain=pct(r["episode"]["annual_gain"]),
        g_total=pct(g["total"]), g_china=pct(g["china"]), g_other=pct(g["other"]), share_of_2025=pct(g["share_of_2025"], 0),
        uv2026=f'{latest["china_eur_per_kg"]:.2f}', uv2025=f'{before["china_eur_per_kg"]:.2f}',
        fall_quote=escape(inputs["iea_episode"]["quote_fall"]), recovery_quote=escape(inputs["iea_episode"]["quote_recovery"]),
        filed_ceiling=t(r["filed_check"]["block_ceiling_t"]), filed_gap=t(windows["2024"]["china_kg"] / 1000),
        filed_offset=pct(r["filed_check"]["gap_offset"]),
        comext_vintage=r["comext_updated"][:10], comext_vintage_day=chain_data.day(r["comext_updated"][:10]),
    )
    values.update({f"s_{key}": link(sources, key) for key in sources})
    values.update(chain_data.render(inputs, r, lambda key: link(sources, key)))
    values.update(revision_text.render(inputs, r, lambda key: link(sources, key), values))
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    for banned in ("NdFeB imports", "NdFeB import mass", "emand coverage", "wind output", "may be the larger flow"):
        if banned in page:
            raise SystemExit(f"magnet page: the text contains '{banned}'")
    bare = bare_percentages(page)
    if bare:
        raise SystemExit("magnet page: a percentage has no denominator nearby: " + bare[0])
    return page


# ---------------------------------------------------------------- percentages carry their denominator (added 23 December 2026)

# Phrases that say what a percentage is a share of, or what it measures (a change, a content, a stake). A sentence, or a
# table whose cells print bare figures, must hold one of them: in the sentence, or in the table's caption or column header.
DENOMINATORS = re.compile(
    r"\b(of|share|shares|per|by mass|by value|by weight|by shipped weight|lower|higher|less|more than|fell|rose|fall|falls|rise|rises|"
    r"growth|increase|decrease|change|content|stake|owned|interest|adoption|concentration|saves|saving|yield|purity|"
    r"from|against|rate)\b", flags=re.I)
ARCHIVE = re.compile(r'<section class="filed" id="filed".*?</section>', flags=re.S)


def bare_percentages(page):
    """Sentences of the page that print a percentage with no phrase saying what it is a share of or what it measures.

    Prose, list items, figure captions and the sentences inside table cells are read sentence by sentence. A table cell
    that is only a figure is covered by the table's caption and column headers, which must then name a denominator.
    Quotations are left out (they are the source's words), and so is the archive of the two notes filed on 24 November
    2026 (section id "filed"), which the page keeps word for word as filed."""
    out = []
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = ARCHIVE.sub(" ", body)
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", body, flags=re.S | re.I)

    def plain(fragment):
        text = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", fragment)))
        return re.sub(r"“[^”]*”", " QUOTE ", text).strip()

    def sentences(text):
        for block in text.split("¶"):
            for sentence in re.split(r"(?<=[.;:?])\s+(?=[A-Z(])", block):
                if re.search(r"\d%", sentence) and not DENOMINATORS.search(sentence):
                    out.append(sentence.strip()[:200])

    for table in re.findall(r"<table\b.*?</table>", body, flags=re.S):
        cap = re.search(r"<caption>(.*?)</caption>", table, flags=re.S)
        heads = " ".join(re.findall(r"<th scope=\"col\"[^>]*>(.*?)</th>", table, flags=re.S))
        named = DENOMINATORS.search(plain((cap.group(1) if cap else "") + " " + heads))
        cells = re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", re.sub(r"<thead>.*?</thead>", " ", table, flags=re.S), flags=re.S)
        for cell in cells:
            text = plain(cell)
            if not re.search(r"\d%", text):
                continue
            if re.search(r"[a-z]{3,}.*[a-z]{3,}", text) and re.search(r"[.;:]|\b(is|was|are|were|holds|gives)\b", text):
                sentences(text)                                   # a cell that is prose is read as prose
            elif not named:
                out.append("table cell with no denominator in caption or header: " + text[:80] + " | " + plain(table)[:100])
    text = re.sub(r"<table\b.*?</table>", " ", body, flags=re.S)
    text = re.sub(r"</(p|li|h1|h2|h3|h4|figcaption|caption|dd|dt)>", " ¶ ", text)
    sentences(plain(text))
    return out


def title(r):
    # The heading names the period of the customs series; it must follow the data.
    periods = set(r["imports_by_origin"])
    if not {"2023", "2024", "2025", "latest"} <= periods:
        raise SystemExit("magnet page: the heading says 2023 to 2026, but a period is missing from the import data")
    return ("Rare-earth magnets entering the EU, 2023 to 2026: what is declared, what is inside, and what Europe "
            "makes")


def deck(r):
    imports, table = r["imports_t"], r["imports_by_origin"]
    goods = r["goods"]
    year = goods["reference_year"]
    firm, weak = goods["totals"][year]["group1"], goods["totals"][year]["group2"]
    return ("How exposed is the EU's supply of rare-earth magnets, and what does Europe make itself? In 2025 the EU imported "
            f'{t(imports["2025"]["total_t"])} tonnes declared as magnets, {pct(table["2025"]["china_share"])} of that mass with China as declared origin. '
            f'A model of {len(goods["goods"])} imported goods puts a further {t(round(firm["central"], -2))} tonnes of magnets inside them on firm factors and '
            f'{t(round(weak["central"], -2))} more on weaker ones. '
            "The note follows Europe's own chain from separation to magnet and gives the dated record of each plant.")


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    stage = inputs["stage_shares"]
    record = {
        "title": title(results), "h1": title(results), "deck": deck(results), "revision": REVISION, "version": inputs["version"], "published": True,
        "chokepoint": {
            "product": "Rare-earth permanent magnets",
            "stage": "Separation, metals and sintered magnets",
            "mechanism": "capability",
            "physics": "Separated products, metals, alloys and magnets each need industrial capability. The binding stage depends on the grade, available routes and the shock.",
            "holder": "China (output)",
            "share": (f'{pct(stage["stages"][1]["china_share"], 0)} of magnet rare-earth refining, '
                      f'{pct(stage["stages"][4]["china_share"], 0)} of sintered magnets ({stage["year"]})'),
            "control": "Apr 2025",
            "conf": "estimate", "research": True,
        },
        "sources": inputs["sources"],
        "measure": {"name": "declared net mass under CN 8505 11 10", "scope": "EU-27 gross imports from outside the EU, by declared origin",
                    "not_counted": EMBEDDED},
        "inputs": {key: inputs[key] for key in inputs if key not in ("sources", "version", "note")},
        "results": results,
        "answer": revision_text.answer(inputs, results),
    }
    RECORD.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    imports = results["imports_t"]
    print("wrote magnet_chain.json and magnet-chain.html: %s t in 2025, China %s; %s t in %s; worked example %s t"
          % (t(imports["2025"]["total_t"]), pct(results["imports_by_origin"]["2025"]["china_share"]),
             t(imports["latest"]["total_t"]), results["imports_by_origin"]["latest"]["label"],
             t(results["worked_example"]["central"]["total"])))


if __name__ == "__main__":
    build()
