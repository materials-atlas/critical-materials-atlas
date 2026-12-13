"""Build the nuclear-fuel study and its evidence JSON.

Reads only files in this folder: evidence_inputs.json, comext_enriched_uranium.json, out/nuclear_trade.json and
data/*.json (Eurostat Comext cells, Euratom Supply Agency series, plant register, dated measures). Writes
nuclear-chain.html and out/nuclear_chain.json. Every sentence that quotes a number is checked against the data and
the build stops with a plain message when one no longer matches.
"""

from __future__ import annotations

from calendar import month_name
import json
import math
import re
from html import escape
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
TITLE = "What makes nuclear fuel supply hard to replace?"
DECK = (
    "Enrichment capacity is concentrated among a few operators. What utilities can replace "
    "after a supply interruption also depends on contracts, usable stocks and fuel qualification."
)
BUILT = "2026-12-13"
NAVY, TEAL, AMBER, GREY, INK = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"


# ---------------------------------------------------------------------------------------------
# Filed calculations of 24 November 2026 (kept for the archived section)
# ---------------------------------------------------------------------------------------------

def concentration(capacity):
    total = sum(capacity.values())
    shares = {name: amount / total for name, amount in capacity.items()}
    return {
        "row_sum": total,
        "shares": shares,
        "hhi": 10_000 * sum(share**2 for share in shares.values()),
        "top_three_share": sum(sorted(shares.values(), reverse=True)[:3]),
    }


def replacement_threshold(annual_loss, months, lag_months, usable_stock_months):
    """Minimum constant qualified supply after the lag that prevents any service shortfall."""
    horizon_loss = annual_loss * months / 12
    bridge = annual_loss * min(months, lag_months) / 12
    stock = annual_loss * usable_stock_months / 12
    remaining_months = max(0, months - lag_months)
    annual_rate = None
    if stock >= horizon_loss:
        annual_rate = 0.0
    elif stock >= bridge:
        annual_rate = (horizon_loss - stock) * 12 / remaining_months
    return {
        "gross_loss": horizon_loss,
        "usable_opening_stock": stock,
        "stock_required_before_replacements": bridge,
        "uncovered_before_replacements": max(0, bridge - stock),
        "minimum_annual_replacement": annual_rate,
    }


def calculate(data):
    conversion = concentration(data["world_conversion"]["rows"])
    enrichment = {key: concentration(series["rows"]) for key, series in data["world_enrichment"].items()}
    historical = {stage: concentration(data["world_capacity_shares_2022"][stage]) for stage in ("conversion", "enrichment")}
    wna = data["world_enrichment"]["wna_2025"]["rows"]
    conversion_rows = data["world_conversion"]["rows"]
    cn_sensitivity = {}
    for factor in data["sensitivity"]["cnnc_capacity_factors"]:
        cn_sensitivity[str(factor)] = {
            "conversion_hhi": concentration({**conversion_rows,
                                             "CNNC (estimated)": conversion_rows["CNNC (estimated)"] * factor})["hhi"],
            "enrichment_hhi": concentration({**wna, "CNNC": wna["CNNC"] * factor})["hhi"],
        }
    scenarios = {}
    for key, scenario in data["scenarios"].items():
        markets = []
        for market in scenario["markets"]:
            by_year = {year: [replacement_threshold(exposed, scenario["months"], case["lag_months"],
                                                    case["usable_stock_months"])
                              for case in data["sensitivity"]["cases"]]
                       for year, exposed in market["exposed"].items()}
            markets.append({"label": market["label"], "by_baseline_year": by_year})
        scenarios[key] = {"unit": scenario["unit"], "horizon_months": scenario["months"], "markets": markets}
    annual_loss = data["scenarios"]
    eu_enrichment, us_enrichment = annual_loss["russian_enrichment"]["markets"]
    eu_conversion = annual_loss["western_conversion"]["markets"][0]
    conversion_months = annual_loss["western_conversion"]["months"]
    residual = replacement_threshold(eu_conversion["exposed"]["2025"], conversion_months, 0, 3)
    return {
        "conversion": conversion,
        "nea_capacity_concentration_2022": historical,
        "enrichment": enrichment,
        "wna_2025_enrichment_row_difference": enrichment["wna_2025"]["row_sum"]
        - data["world_enrichment"]["wna_2025"]["published_total"],
        "cnnc_capacity_sensitivity": cn_sensitivity,
        "scenarios": scenarios,
        "joint_enrichment_threshold": {year: eu_enrichment["exposed"][year] + us_enrichment["exposed"][year]
                                       for year in eu_enrichment["exposed"]},
        "reversal_example": {
            "eu_conversion_uncovered_share_at_zero_replacement": (
                (residual["gross_loss"] - residual["usable_opening_stock"])
                / (eu_conversion["delivery_baseline"]["2025"] * conversion_months / 12)),
            "eu_enrichment_uncovered_share_at_full_immediate_replacement": 0,
        },
    }


def inventory_accounting(result):
    """Track the original opening reserve on the model's minimum-supply path."""
    opening = result["usable_opening_stock"]
    drawn = min(opening, result["gross_loss"])
    return {
        "opening_compatible_inventory_assumed": opening,
        "drawn_before_replacements": min(opening, result["stock_required_before_replacements"]),
        "drawn_by_scenario_end": drawn,
        "opening_reserve_remaining_at_end": opening - drawn,
    }


def scenario_addendum(data):
    """Preserve the filed results of 24 November 2026 with their inventory accounts."""
    calculated = data["calculated"]
    cases = data["sensitivity"]["cases"]
    scenarios = {}
    for key, scenario in calculated["scenarios"].items():
        accounts = []
        for market in scenario["markets"]:
            for year, results in market["by_baseline_year"].items():
                for case, result in zip(cases, results, strict=True):
                    accounts.append({
                        "market": market["label"], "baseline_year": int(year),
                        "replacement_delay_months": case["lag_months"],
                        "assumed_opening_stock_months": case["usable_stock_months"],
                        "gross_loss": result["gross_loss"], **inventory_accounting(result),
                        "early_service_gap": result["uncovered_before_replacements"],
                        "minimum_annual_replacement": result["minimum_annual_replacement"],
                    })
        scenarios[key] = {
            "unit": scenario["unit"], "available_qualified_uncommitted_supply": None, "actual_shortage": None,
            "reactor_level_consequences_assessed": False,
            "inventory_basis": "Assumed compatible service-equivalent opening reserve", "accounts": accounts,
        }
    rows = data["world_enrichment"]["esa_2025"]["rows"]
    capacity = {operator: rows[operator] for operator in ("Urenco", "Orano")}
    combined = sum(capacity.values())
    requirement = calculated["joint_enrichment_threshold"]["2025"]
    return {
        "date": "2026-11-24", "scenarios": scenarios,
        "enrichment_capacity_screen": {
            "source": "ESA 2025 Annual Report, Table 8", "unit": "thousand SWU/year",
            "reported_operator_capacity": capacity, "combined_reported_capacity": combined,
            "joint_immediate_no_stock_requirement": requirement,
            "required_share_if_two_operators_alone_replace": requirement / combined,
        },
    }


def account_rows(addendum, key):
    for row in addendum["scenarios"][key]["accounts"]:
        if row["baseline_year"] != 2025:
            continue
        rate = row["minimum_annual_replacement"]
        stock_months = row["assumed_opening_stock_months"]
        stock_label = f"{stock_months} months of stock" if stock_months else "No stock"
        yield (f'{row["market"]} · {stock_label}', row["replacement_delay_months"],
               display_number(row["gross_loss"], 2), display_number(row["opening_compatible_inventory_assumed"], 2),
               display_number(row["drawn_before_replacements"], 2), display_number(row["drawn_by_scenario_end"], 2),
               display_number(row["opening_reserve_remaining_at_end"], 2), display_number(row["early_service_gap"], 2),
               "No early-gap-free rate" if rate is None else display_number(rate, 2))


def historical_rows(data):
    for scenario, item in data["scenarios"].items():
        stage = "Enrichment" if scenario == "russian_enrichment" else "Conversion"
        provider = "Russia" if stage == "Enrichment" else "ConverDyn"
        for market in item["markets"]:
            for year, annual in market["delivery_baseline"].items():
                exposed = market["exposed"][year]
                yield (f'{market["label"]} · {stage}', year, f'{item["unit"]}/year', display_number(annual),
                       provider, display_number(exposed), pct(exposed / annual))


def sensitivity_rows(data, results, key):
    markets = results["scenarios"][key]["markets"]
    for index, case in enumerate(data["sensitivity"]["cases"]):
        cells = []
        for market in markets:
            result = market["by_baseline_year"]["2025"][index]
            rate = result["minimum_annual_replacement"]
            cells.append(f'Early gap of {display_number(result["uncovered_before_replacements"], 1)}'
                         if rate is None else display_number(rate, 1))
        yield case["label"], *cells


# ---------------------------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------------------------

def display_number(value, places=0):
    return f"{value:,.{places}f}"


def pct(value, places=2):
    return f"{value:.{places}%}"


def p1(value):
    return f"{100 * value:.1f}%"


def t(kg, places=0):
    return display_number(kg / 1000, places)


def long_date(iso):
    year, month, day = iso.split("-")
    return f"{int(day)} {month_name[int(month)]} {year}"


def table_rows(values, numeric=True):
    cells = []
    for title, *row in values:
        cls = ' class="n"' if numeric else ""
        cells.append(f'<tr><th scope="row">{escape(str(title))}</th>'
                     + "".join(f"<td{cls}>{escape(str(value))}</td>" for value in row) + "</tr>")
    return "\n".join(cells)


def bars(values, max_value, format_value):
    return "\n".join(
        f'<div class="barrow"><span>{escape(label)}</span><span class="track" aria-hidden="true"><span class="fill" '
        f'style="width:{value / max_value:.3%}"></span></span><span class="num">{format_value(value)}</span></div>'
        for label, value in values)


def source_links(sources):
    return {key: f'<a id="source-{key}" href="{escape(url, quote=True)}">{escape(label)}</a>'
            for key, (label, url) in sources.items()}


def stop(message):
    raise SystemExit("nuclear page: " + message)


# ---------------------------------------------------------------------------------------------
# The BACI appendix and the table of 12 December 2026 (unchanged)
# ---------------------------------------------------------------------------------------------

WITHDRAWN_BOUNDARY_WORDING = ("not a traded good", "invisible in customs", "traded as services")
ORIGIN_NAMES = {"GB": "United Kingdom", "RU": "Russia", "US": "United States", "CA": "Canada", "AU": "Australia",
                "CN": "China", "QW": "Not specified (Eurostat code QW)", "KZ": "Kazakhstan", "UZ": "Uzbekistan",
                "NE": "Niger", "NA": "Namibia", "ZA": "South Africa", "JP": "Japan", "KR": "South Korea"}
STATE_NAMES = {"FR": "France", "ES": "Spain", "SE": "Sweden", "DE": "Germany", "NL": "Netherlands", "BE": "Belgium",
               "CZ": "Czechia", "SK": "Slovakia", "HU": "Hungary", "FI": "Finland", "BG": "Bulgaria", "SI": "Slovenia",
               "HR": "Croatia", "RO": "Romania", "DK": "Denmark"}
MAIN_IMPORTERS = ("FR", "ES", "SE", "DE", "NL")


def trade_rows(trade, boundaries):
    """Static rows of the BACI table. The coverage text is this study's, keyed by customs code."""
    if set(trade["codes"]) != set(boundaries):
        stop("the coverage notes do not match the customs codes in the trade extract")
    year = trade["years"][-1]
    rows = []
    for code, item in trade["codes"].items():
        if any(phrase in boundaries[code] for phrase in WITHDRAWN_BOUNDARY_WORDING):
            stop(f"the coverage note for {code} uses wording withdrawn on 12 December 2026")
        annual = trade["years_data"][str(year)][code]
        top = next(iter(annual["exporters"]), None)
        cells = (f'${annual["world_usd"] / 1e9:,.1f} billion' if annual["world_usd"] else "—",
                 f'{top["name"]} · {top["share"]:.0%}' if top else "—", boundaries[code])
        # chainview.js keeps the last cell of a row carrying data-trade-code when the year changes.
        rows.append(f'<tr data-trade-code="{escape(code)}"><th scope="row">{escape(item["title"])} ({escape(code)})</th>'
                    + "".join(f"<td>{escape(cell)}</td>" for cell in cells) + "</tr>")
    return "\n".join(rows)


def enriched_imports(table, spec):
    """Check the Eurostat table of enriched-uranium imports and arrange it for the page."""
    years = table["years"]
    if table["product"] != spec["cn8"] or years != ["2022", "2023", "2024", "2025"]:
        stop("the Eurostat table is not CN 2844 20 35 for 2022 to 2025")
    total = table["extra_eu_total"]
    origins = table["extra_eu_by_origin"]
    states = {code: row["from_outside_eu"] for code, row in table["by_importing_member_state"].items()}
    for year in years:
        for unit in ("kg", "eur"):
            if sum(row[year][unit] for row in origins.values()) != total[year][unit]:
                stop(f"declared origins do not add to the extra-EU total in {year}")
            if abs(sum(row[year][unit] for row in states.values()) - total[year][unit]) > 100 * len(states):
                stop(f"importing member states do not add to the extra-EU total in {year}")

    def arrange(rows, names):
        listed = sorted((code for code, row in rows.items()
                         if max(row[year]["kg"] for year in years) >= spec["listing_threshold_kg"]),
                        key=lambda code: -sum(rows[code][year]["kg"] for year in years))
        if set(listed) - set(names):
            stop(f"no display name for {sorted(set(listed) - set(names))}")
        out = [{"code": code, "label": names[code], **{year: rows[code][year] for year in years}} for code in listed]
        rest = {year: {unit: sum(row[year][unit] for code, row in rows.items() if code not in listed)
                       for unit in ("kg", "eur")} for year in years}
        return out, rest

    origin_rows, other_origins = arrange(origins, ORIGIN_NAMES)
    state_rows, other_states = arrange(states, STATE_NAMES)
    main_share = {year: sum(states[code][year]["kg"] for code in MAIN_IMPORTERS) / total[year]["kg"] for year in years}
    leaders = {year: sorted(origins, key=lambda code: -origins[code][year]["kg"])[:2] for year in years}
    checks = (
        (all(set(pair) == {"GB", "RU"} for pair in leaders.values()),
         "the United Kingdom and Russia are no longer the two largest declared origins in each year"),
        (min(main_share.values()) > 0.99, "five member states no longer receive more than 99% of the tonnage in each year"),
        (max(max(other_origins[year]["kg"], other_states[year]["kg"]) for year in years) < spec["listing_threshold_kg"],
         "the pooled rows are no longer small"),
        (states["NL"][years[-1]]["eur"] / states["NL"][years[-1]]["kg"]
         < 0.1 * total[years[-1]]["eur"] / total[years[-1]]["kg"],
         "the Netherlands' latest entry no longer has a far lower value per tonne than the total"),
    )
    for ok, message in checks:
        if not ok:
            stop("the Eurostat table no longer matches: " + message)
    return {
        "source": "comext_enriched", "dataset": table["dataset"], "updated": table["updated"], "cn8": table["product"],
        "years": years, "units": table["units"], "partner_definition": table["partner_definition"],
        "extra_eu_total": total, "arrivals_from_member_states_total": table["arrivals_from_member_states_total"],
        "by_declared_origin": origin_rows, "other_origins": other_origins,
        "by_importing_member_state": state_rows, "other_member_states": other_states,
        "main_importers": list(MAIN_IMPORTERS), "main_importers_share_of_tonnes": main_share,
    }


def enriched_rows(result):
    years = result["years"]

    def line(label, row, strong=False):
        cells = []
        for unit, scale in (("kg", 1e3), ("eur", 1e6)):
            for year in years:
                published = row[year]["kg"] or row[year]["eur"]
                cells.append(f"{row[year][unit] / scale:,.1f}" if published else "–")
        tag = "b" if strong else "span"
        return (f'<tr><th scope="row"><{tag}>{escape(label)}</{tag}></th>'
                + "".join(f'<td class="n">{cell}</td>' for cell in cells) + "</tr>")

    def group(title, lines):
        head = f'<tr><th scope="rowgroup" colspan="{1 + 2 * len(years)}">{escape(title)}</th></tr>'
        return "<tbody>\n" + "\n".join([head, *lines]) + "\n</tbody>"

    return "\n".join((
        group("By declared origin", [*(line(row["label"], row) for row in result["by_declared_origin"]),
                                     line("Other origins", result["other_origins"]),
                                     line("All origins outside the EU", result["extra_eu_total"], strong=True)]),
        group("The same imports by importing member state", [
            *(line(row["label"], row) for row in result["by_importing_member_state"]),
            line("Other member states", result["other_member_states"])]),
        group("Not in the total", [line("Arrivals from other member states", result["arrivals_from_member_states_total"])]),
    ))


# ---------------------------------------------------------------------------------------------
# Rebuild of 13 December 2026: records
# ---------------------------------------------------------------------------------------------

def uranium_fractions(constants):
    """Mass fraction of uranium in UF6, U3O8 and UO2 from standard atomic weights (CIAAW)."""
    u, f, o = constants["U"], constants["F"], constants["O"]
    return {"UF6": u / (u + 6 * f), "U3O8": 3 * u / (3 * u + 8 * o), "UO2": u / (u + 2 * o)}


def value_function(x):
    return (2 * x - 1) * math.log(x / (1 - x))


def swu_per_kg(product, tails, feed):
    """Separative work (kg SWU) and natural feed (kg U) per kg of enriched product."""
    ratio = (product - tails) / (feed - tails)
    work = value_function(product) + (ratio - 1) * value_function(tails) - ratio * value_function(feed)
    return work, ratio


def get(series, period, unit):
    cell = series.get(period)
    return (cell or {}).get(unit) or 0


def esa_stages(esa):
    """Russia's share at each stage of deliveries to EU utilities, from the Supply Agency's own tables."""
    years = [str(y) for y in range(2019, 2026)]
    rows = []
    for year in years:
        nat = {k: v for k, v in esa["natural_uranium_tU_by_origin"][year].items() if not k.startswith("_")}
        conv = esa["conversion_tU_by_converter"][year]
        enr = esa["enrichment_tSW_by_origin"][year]
        nat_total = sum(nat.values())
        conv_rows = sum(v for k, v in conv.items() if k not in ("total", "_ref"))
        if abs(conv_rows - conv["total"]) > 10:
            stop(f"ESA conversion rows do not add to the total in {year}")
        enr_rows = sum(v for k, v in enr.items() if k in ("EU", "Russia", "Russian blended", "Other"))
        if abs(enr_rows - enr["total"]) > 2:
            stop(f"ESA enrichment rows do not add to the total in {year}")
        rows.append({
            "year": year, "natural_total": nat_total, "natural_russia": nat.get("Russia", 0),
            "natural_russia_share": nat.get("Russia", 0) / nat_total,
            "conversion_total": conv["total"], "conversion_rosatom": conv["Rosatom (Russia)"],
            "conversion_rosatom_share": conv["Rosatom (Russia)"] / conv["total"],
            "conversion_orano_share": conv["Orano (EU)"] / conv["total"],
            "enrichment_total": enr["total"], "enrichment_russia": enr["Russia"] + enr.get("Russian blended", 0),
            "enrichment_russia_share": (enr["Russia"] + enr.get("Russian blended", 0)) / enr["total"],
            "enrichment_eu_share": enr["EU"] / enr["total"],
            "inventory": esa["inventories_tU_natural_equivalent"][year]["total"],
        })
    by_year = {row["year"]: row for row in rows}
    peak = max(rows[2:], key=lambda r: r["enrichment_russia_share"])
    checks = (
        (peak["year"] == "2023", "Russia's share of enrichment deliveries no longer peaks in 2023 within 2021-2025"),
        (by_year["2025"]["enrichment_russia_share"] < by_year["2024"]["enrichment_russia_share"],
         "Russia's enrichment share in 2025 is no longer below 2024"),
        (by_year["2025"]["conversion_rosatom_share"] > by_year["2024"]["conversion_rosatom_share"],
         "Rosatom's conversion share in 2025 is no longer above 2024"),
        (all(0.15 < r["natural_russia_share"] < 0.24 for r in rows), "Russia's natural uranium share left 15-24%"),
    )
    for ok, message in checks:
        if not ok:
            stop(message)
    return {"rows": rows, "by_year": by_year}


def natural_uranium(comext, fractions):
    """Natural uranium lines: product mass, uranium content and what the ratio says about the form."""
    lines = ("28441090", "28441030")
    years = ["2022", "2023", "2024", "2025"]
    combined = {}
    for code in lines:
        for origin, series in comext["codes"][code]["by_origin"].items():
            for year in years:
                cell = series.get(year)
                if not cell:
                    continue
                row = combined.setdefault(origin, {}).setdefault(year, {"kg": 0, "eur": 0, "kgU": 0, "by_line": {}})
                row["kg"] += cell["kg"]
                row["eur"] += cell["eur"]
                row["kgU"] += cell["su"] or 0
                row["by_line"][code] = {"kg": cell["kg"], "kgU": cell["su"] or 0}
    totals = {year: {"kg": sum(get(comext["codes"][c]["extra_eu"], year, "kg") for c in lines),
                     "kgU": sum(get(comext["codes"][c]["extra_eu"], year, "su") for c in lines),
                     "eur": sum(get(comext["codes"][c]["extra_eu"], year, "eur") for c in lines)} for year in years}
    uf6, u3o8 = fractions["UF6"], fractions["U3O8"]

    def reading(ratio):
        if abs(ratio - uf6) <= 0.004:
            return "hexafluoride"
        if ratio >= 0.80:
            return "oxide concentrate"
        return "not determined"

    latest = "2025"
    rows = []
    for origin, by_year in combined.items():
        cell = by_year.get(latest)
        if not cell or cell["kg"] < 50_000:
            continue
        lines_2025 = []
        for code in lines:
            part = cell["by_line"].get(code)
            if part and part["kg"] >= 50_000:
                ratio = part["kgU"] / part["kg"]
                lines_2025.append({"code": code, "kg": part["kg"], "kgU": part["kgU"], "ratio": ratio,
                                   "reading": reading(ratio)})
        rows.append({"origin": origin, "kg": cell["kg"], "kgU": cell["kgU"], "eur": cell["eur"], "lines": lines_2025,
                     "kgU_by_year": {y: by_year.get(y, {}).get("kgU", 0) for y in years}})
    rows.sort(key=lambda r: -r["kgU"])
    hex_kgU = sum(l["kgU"] for r in rows for l in r["lines"] if l["reading"] == "hexafluoride")
    open_kgU = sum(l["kgU"] for r in rows for l in r["lines"] if l["reading"] == "not determined")
    russia_kgU = {y: combined.get("RU", {}).get(y, {}).get("kgU", 0) for y in years}
    importers = {}
    for code in lines:
        for state, series in comext["codes"][code]["by_importer"].items():
            importers.setdefault(state, {}).setdefault(code, get(series, latest, "kg"))
    checks = (
        (all(abs(l["ratio"] - uf6) <= 0.004 for r in rows if r["origin"] in ("CA", "US")
             for l in r["lines"] if l["code"] == "28441030"),
         "Canadian and US material under 2844 10 30 no longer carries the uranium share of hexafluoride"),
        (all(russia_kgU[y] < 0.01 * totals[y]["kgU"] for y in years),
         "Russian-origin natural uranium is no longer under 1% of the uranium in each year"),
        (importers["NL"]["28441030"] > 0.9 * get(comext["codes"]["28441030"]["extra_eu"], latest, "kg"),
         "the Netherlands no longer records more than 90% of the 2844 10 30 line"),
        (importers["FR"]["28441090"] > 0.8 * get(comext["codes"]["28441090"]["extra_eu"], latest, "kg"),
         "France no longer records more than 80% of the 2844 10 90 line"),
        (abs(totals[latest]["kgU"] / totals[latest]["kg"] - 0.75) < 0.05, "the overall uranium ratio moved"),
    )
    for ok, message in checks:
        if not ok:
            stop(message)
    return {"years": years, "totals": totals, "rows": rows, "hexafluoride_kgU_2025": hex_kgU,
            "not_determined_kgU_2025": open_kgU, "russia_kgU": russia_kgU, "importers_2025": importers,
            "uf6_fraction": uf6, "u3o8_fraction": u3o8}


def enriched_content(comext):
    """Enriched uranium by declared origin on three bases: mass, value and fissile content."""
    code = comext["codes"]["28442035"]
    years = ["2022", "2023", "2024", "2025"]
    out = {}
    for year in years:
        total = code["extra_eu"][year]
        rows = {}
        for origin, series in code["by_origin"].items():
            cell = series.get(year)
            if cell and cell["kg"] >= 1000:
                rows[origin] = {**cell, "share_kg": cell["kg"] / total["kg"], "share_eur": cell["eur"] / total["eur"],
                                "share_su": (cell["su"] or 0) / total["su"]}
        unnamed = code["unnamed_origin"].get(year) or {"kg": 0, "eur": 0, "su": 0}
        out[year] = {"total": total, "rows": rows, "unnamed": unnamed}
    nl = code["by_importer_and_origin"]["NL"]["RU"]["2025"]
    total25 = out["2025"]["total"]
    ru25 = out["2025"]["rows"]["RU"]
    rest = {k: ru25[k] - nl[k] for k in ("kg", "eur", "su")}
    netherlands = {
        "kg": nl["kg"], "eur": nl["eur"], "su": nl["su"],
        "g_per_kg": nl["su"] / nl["kg"], "eur_per_g": nl["eur"] / nl["su"], "eur_per_kg": nl["eur"] / nl["kg"],
        "total_g_per_kg": total25["su"] / total25["kg"], "total_eur_per_g": total25["eur"] / total25["su"],
        "total_eur_per_kg": total25["eur"] / total25["kg"],
        "rest_of_russia_g_per_kg": rest["su"] / rest["kg"], "rest_of_russia_kg": rest["kg"],
        "months": {m: v for m, v in code["monthly_russia_by_importer"].get("NL", {}).items() if m[:4] == "2025"},
    }
    netherlands["mass_at_eu_average_content_kg"] = nl["su"] / netherlands["total_g_per_kg"]
    exports = {year: code["exports_extra_eu"][year] for year in years}
    to_us = {year: code["exports_by_destination"]["US"][year] for year in years}
    to_ru = {year: code["exports_by_destination"].get("RU", {}).get(year) for year in years}
    checks = (
        (netherlands["g_per_kg"] < 1 and netherlands["total_g_per_kg"] > 15,
         "the Netherlands' 2025 entry no longer has a fissile content far below the rest"),
        (0.5 < netherlands["eur_per_g"] / netherlands["total_eur_per_g"] < 2,
         "the Netherlands' 2025 value per fissile gram is no longer close to the EU average"),
        (ru25["share_eur"] < ru25["share_su"] < ru25["share_kg"],
         "Russia's 2025 fissile share no longer lies between its value share and its mass share"),
        (all(exports[y]["kg"] > out[y]["total"]["kg"] for y in years), "EU exports no longer exceed imports in mass"),
        (max(out[y]["rows"]["RU"]["share_su"] for y in years) == out["2022"]["rows"]["RU"]["share_su"],
         "Russia's fissile share no longer peaks in 2022"),
        (all(get(code["exports_by_member_state_to_russia"].get("FR", {}), y, "kg") == (to_ru[y] or {}).get("kg", 0)
             for y in ("2023", "2025")), "France is no longer the only exporter to Russia under the line"),
        (out["2025"]["rows"]["GB"]["share_su"] == max(r["share_su"] for r in out["2025"]["rows"].values()),
         "the United Kingdom is no longer the largest origin by fissile content in 2025"),
    )
    for ok, message in checks:
        if not ok:
            stop(message)
    return {"years": years, "by_year": out, "netherlands_2025": netherlands, "exports": exports, "exports_to_us": to_us,
            "exports_to_russia": to_ru}


def fuel_elements(comext):
    code = comext["codes"]["84013000"]
    years = ["2022", "2023", "2024", "2025"]
    total = code["extra_eu"]
    russia = code["by_origin"]["RU"]
    rows = []
    for state, series in code["by_importer"].items():
        if max(get(series, y, "kg") for y in years) < 5000:
            continue
        ru = code["by_importer_and_origin"].get(state, {}).get("RU", {})
        rows.append({"importer": state, "kg": {y: get(series, y, "kg") for y in years},
                     "russia_kg": {y: get(ru, y, "kg") for y in years},
                     "main_origin": max(code["by_importer_and_origin"][state],
                                        key=lambda o: get(code["by_importer_and_origin"][state][o], "2025", "kg"))})
    rows.sort(key=lambda r: -r["kg"]["2025"])
    share = {y: get(russia, y, "kg") / total[y]["kg"] for y in years}
    vver = ("CZ", "HU", "SK", "BG")
    arrivals = code["arrivals_from_member_states_vver_importers"]
    checks = (
        (round(share["2025"], 3) == 0.730, "Russia's 2025 share of fuel-element mass is no longer 73.0%"),
        (all(r["russia_kg"][y] >= 0.999 * r["kg"][y] for r in rows if r["importer"] in vver for y in years),
         "a VVER member state other than Finland now imports fuel elements from outside the EU other than from Russia"),
        (not any(cell["kg"] >= 1000 for s in ("CZ", "SK", "BG") for origin in arrivals.get(s, {}).values()
                 for cell in origin.values()),
         "intra-EU arrivals of fuel elements into Czechia, Slovakia or Bulgaria are now published"),
    )
    for ok, message in checks:
        if not ok:
            stop(message)
    return {"years": years, "total": total, "russia": russia, "russia_share_kg": share, "rows": rows,
            "finland_arrivals": arrivals.get("FI", {})}


def russian_monthly(comext, months_window):
    code = comext["codes"]["28442035"]["monthly_russia_by_importer"]
    months = [m for m in comext["months"] if months_window[0] <= m <= months_window[1]]
    by_month = {m: {s: get(series, m, "su") for s, series in code.items() if get(series, m, "su")} for m in months}
    annual = {}
    for m, row in by_month.items():
        annual.setdefault(m[:4], 0)
        annual[m[:4]] += sum(row.values())
    jan_sep = {y: sum(sum(by_month[m].values()) for m in months if m.startswith(y) and m[5:] <= "09")
               for y in ("2025", "2026")}
    importers = {}
    for m, row in by_month.items():
        for s, v in row.items():
            importers.setdefault(s, {}).setdefault(m[:4], 0)
            importers[s][m[:4]] += v
    fuel = comext["codes"]["84013000"]["monthly_russia_by_importer"]
    fuel_annual = {}
    for s, series in fuel.items():
        for m, cell in series.items():
            if months_window[0] <= m <= months_window[1]:
                fuel_annual.setdefault(m[:4], 0)
                fuel_annual[m[:4]] += cell["kg"]
    fuel_jan_sep = {y: sum(cell["kg"] for series in fuel.values() for m, cell in series.items()
                           if m.startswith(y) and m[5:] <= "09") for y in ("2025", "2026")}
    fuel_2026 = sorted(s for s, series in fuel.items() if any(m >= "2026" and cell["kg"] for m, cell in series.items()))
    fuel_2025 = sorted(s for s, series in fuel.items() if any(m[:4] == "2025" and cell["kg"] for m, cell in series.items()))
    checks = (
        (fuel_2026 == ["CZ", "HU", "SK"] and fuel_2025 == ["CZ", "FI", "HU", "SK"],
         "the member states receiving Russian-origin fuel elements in 2025 and 2026 changed"),
        (jan_sep["2026"] >= annual["2025"], "Russian-origin fissile content of January to September 2026 no longer "
                                            "reaches the whole of 2025"),
        (sum(1 for m in months if m >= "2026-01" and by_month[m]) == 7,
         "Russian-origin enriched uranium no longer arrives in 7 of the 9 months of 2026"),
    )
    for ok, message in checks:
        if not ok:
            stop(message)
    return {"months": months, "by_month_g": by_month, "annual_g": annual, "jan_sep_g": jan_sep,
            "by_importer_g": importers, "fuel_annual_kg": fuel_annual, "fuel_jan_sep_kg": fuel_jan_sep}


def swu_model(comext, esa, inputs):
    """Modelled: separative work carried by Russian-origin goods in EU customs, beside the Supply Agency record."""
    m = inputs["swu_model"]
    feed = m["natural_assay"]
    bench = [swu_per_kg(b["product"], b["tails"], feed) for b in m["benchmark"]]
    for (work, ratio), b in zip(bench, m["benchmark"]):
        if abs(work - b["swu"]) > 0.1 or abs(ratio - b["feed_kg"]) > 0.15:
            stop("the separative work function no longer reproduces the published worked example")
    enriched = comext["codes"]["28442035"]["by_origin"]["RU"]
    fuel_rows = comext["codes"]["84013000"]["by_importer_and_origin"]
    years = ["2022", "2023", "2024", "2025"]
    out = {}
    for year in years:
        fissile_enriched = get(enriched, year, "su")
        fissile_fuel, dropped = 0, []
        for state, origins in fuel_rows.items():
            cell = origins.get("RU", {}).get(year)
            if not cell:
                continue
            if cell["su"] and cell["kg"] and cell["su"] / cell["kg"] > m["max_g_per_kg_fuel"]:
                dropped.append({"importer": state, **cell})
                continue
            fissile_fuel += cell["su"] or 0
        fissile = fissile_enriched + fissile_fuel

        def tsw(assay, tails):
            work, _ = swu_per_kg(assay, tails, feed)
            return fissile / 1000 / assay * work / 1000      # g -> kg U-235 -> kg U -> SWU -> thousand SWU

        central = tsw(m["assay"]["central"], m["tails"]["central"])
        ranges = {"assay": sorted((tsw(m["assay"]["low"], m["tails"]["central"]),
                                   tsw(m["assay"]["high"], m["tails"]["central"]))),
                  "tails": sorted((tsw(m["assay"]["central"], m["tails"]["low"]),
                                   tsw(m["assay"]["central"], m["tails"]["high"])))}
        esa_ru = esa["enrichment_tSW_by_origin"][year]["Russia"]
        out[year] = {"fissile_enriched_g": fissile_enriched, "fissile_fuel_g": fissile_fuel, "dropped_cells": dropped,
                     "central_tSW": central, "range_tSW": [min(r[0] for r in ranges.values()),
                                                           max(r[1] for r in ranges.values())],
                     "ranges": ranges, "esa_russia_tSW": esa_ru, "ratio_to_esa": central / esa_ru}
    if not out["2023"]["dropped_cells"] or out["2025"]["dropped_cells"]:
        stop("the fuel-element cells left out of the separative-work estimate are no longer the 2023 ones only")
    return {"benchmark": [{"swu": w, "feed_kg": r} for w, r in bench], "by_year": out, "assumptions": m}


def stocks(esa, stages):
    inv = esa["inventories_tU_natural_equivalent"]
    rows = []
    for year in ("2022", "2023", "2024", "2025"):
        forms = inv[year]["by_form"]
        if abs(sum(forms.values()) - inv[year]["total"]) > 2:
            stop(f"ESA inventory forms do not add to the total for {year}")
        enriched = forms["enriched UF6"] + forms["enriched UO2"] + forms["fresh fabricated fuel"]
        rows.append({"year": year, **forms, "total": inv[year]["total"], "enriched_and_fuel": enriched})
    last = rows[-1]
    enr25 = esa["enrichment_tSW_by_origin"]["2025"]
    feed_all, feed_ru = enr25["feed_tU"]["TOTAL"], enr25["feed_tU"]["Russia"]
    gross = esa["parameters_2025"]["natU_gross_2026_2035"]["value"]
    return {"rows": rows, "years_of_gross_requirement": last["total"] / gross,
            "enriched_years_of_all_feed": last["enriched_and_fuel"] / feed_all,
            "enriched_years_of_russian_feed": last["enriched_and_fuel"] / feed_ru,
            "feed_all": feed_all, "feed_russia": feed_ru, "gross_requirement": gross}


# ---------------------------------------------------------------------------------------------
# Rendering of the new sections
# ---------------------------------------------------------------------------------------------

def name(code):
    return ORIGIN_NAMES.get(code) or STATE_NAMES.get(code) or code


def esa_table(stages):
    head = "".join(f'<th scope="col" class="n">{r["year"]}</th>' for r in stages["rows"])
    lines = [
        ("Natural uranium delivered, tU", "natural_total", None),
        ("of Russian origin, share", "natural_russia_share", "share"),
        ("Conversion delivered, tU", "conversion_total", None),
        ("by Rosatom, share", "conversion_rosatom_share", "share"),
        ("by Orano (EU), share", "conversion_orano_share", "share"),
        ("Enrichment delivered, thousand SWU", "enrichment_total", None),
        ("of Russian origin, share", "enrichment_russia_share", "share"),
        ("by EU enrichers, share", "enrichment_eu_share", "share"),
        ("Utility inventories at year end, tU natural equivalent", "inventory", None),
    ]
    body = []
    for label, key, kind in lines:
        cells = "".join(f'<td class="n">{p1(r[key]) if kind else display_number(r[key])}</td>' for r in stages["rows"])
        body.append(f'<tr><th scope="row">{escape(label)}</th>{cells}</tr>')
    return head, "\n".join(body)


def svg_stage_chart(stages):
    years = [r for r in stages["rows"] if r["year"] >= "2021"]
    series = (("Natural uranium", "natural_russia_share", GREY), ("Conversion", "conversion_rosatom_share", NAVY),
              ("Enrichment", "enrichment_russia_share", TEAL))
    if max(r[key] for r in years for _, key, _ in series) >= 0.40:
        stop("a Russian share now exceeds the 40% scale of the stage chart")
    left, width, bar, gap = 150, 380, 11, 6
    y = 8
    parts = []
    for r in years:
        parts.append(f'<text x="{left - 10}" y="{y + 20}" text-anchor="end" fill="{INK}">{r["year"]}</text>')
        for label, key, colour in series:
            w = width * r[key] / 0.40
            parts.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}">'
                         f'<title>{label}, {r["year"]}: {p1(r[key])}</title></rect>'
                         f'<text x="{left + w + 5:.1f}" y="{y + 9}" font-size="10" fill="{INK}">{p1(r[key])}</text>')
            y += bar + 2
        y += gap + 6
    legend_y = y + 6
    for i, (label, _, colour) in enumerate(series):
        x = left + i * 130
        parts.append(f'<rect x="{x}" y="{legend_y}" width="10" height="10" fill="{colour}"/>'
                     f'<text x="{x + 15}" y="{legend_y + 9}" fill="{INK}">{label}</text>')
    height = legend_y + 18
    return (f'<svg viewBox="0 0 640 {height}" role="img" aria-label="Russian share of deliveries to EU utilities by '
            f'stage, 2021 to 2025" style="font-family:Inter,system-ui,Segoe UI,Arial,sans-serif;font-size:12px">'
            + "".join(parts) + "</svg>")


def svg_monthly_chart(monthly, marks):
    months = monthly["months"]
    colours = {"FR": NAVY, "DE": TEAL, "NL": AMBER, "ES": GREY}
    left, top, plot_h, step = 46, 18, 150, 9.6
    peak = max(sum(v.values()) for v in monthly["by_month_g"].values())
    scale = plot_h / (math.ceil(peak / 1e6) * 1e6)
    parts = []
    for tick in range(0, math.ceil(peak / 1e6) + 1):
        y = top + plot_h - tick * 1e6 * scale
        parts.append(f'<line x1="{left}" x2="{left + step * len(months)}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e3e7e9"/>'
                     f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="10" fill="{INK}">'
                     f'{tick * 1000:,}</text>')
    for i, m in enumerate(months):
        x = left + i * step
        base = top + plot_h
        for state in ("FR", "DE", "NL", "ES"):
            v = monthly["by_month_g"][m].get(state, 0)
            if not v:
                continue
            h = v * scale
            base -= h
            parts.append(f'<rect x="{x + 1:.1f}" y="{base:.1f}" width="{step - 2:.1f}" height="{h:.1f}" '
                         f'fill="{colours[state]}"><title>{name(state)}, {m}: {v / 1000:,.0f} kg of fissile isotopes'
                         f'</title></rect>')
        if m.endswith("-01"):
            parts.append(f'<text x="{x:.1f}" y="{top + plot_h + 14}" font-size="10" fill="{INK}">{m[:4]}</text>')
    for k, mark in enumerate(marks):
        if mark["month"] not in months:
            continue
        x = left + months.index(mark["month"]) * step + step / 2
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 4}" y2="{top + plot_h}" stroke="{INK}" '
                     f'stroke-dasharray="3 3"><title>{escape(mark["label"])}</title></line>'
                     f'<text x="{x + 3:.1f}" y="{top + 6 + 12 * k}" font-size="10" fill="{INK}">'
                     f'{escape(mark["label"])}</text>')
    legend_y = top + plot_h + 30
    for i, state in enumerate(("FR", "DE", "NL", "ES")):
        x = left + i * 110
        parts.append(f'<rect x="{x}" y="{legend_y}" width="10" height="10" fill="{colours[state]}"/>'
                     f'<text x="{x + 15}" y="{legend_y + 9}" fill="{INK}">{name(state)}</text>')
    width = left + step * len(months) + 10
    return (f'<svg viewBox="0 0 {width:.0f} {legend_y + 18}" role="img" aria-label="Monthly EU imports of enriched '
            f'uranium of Russian declared origin, kilograms of fissile isotopes, by importing member state" '
            f'style="font-family:Inter,system-ui,Segoe UI,Arial,sans-serif;font-size:12px">' + "".join(parts) + "</svg>")


def natural_rows(nat):
    out = []
    for r in nat["rows"]:
        readings = "; ".join(f'{l["code"][:4]} {l["code"][4:6]} {l["code"][6:]}: {l["ratio"]:.3f}, {l["reading"]}'
                             for l in r["lines"])
        out.append((name(r["origin"]), t(r["kg"]), t(r["kgU"]), f'{r["kgU"] / r["kg"]:.3f}', readings))
    tot = nat["totals"]["2025"]
    out.append(("All origins outside the EU", t(tot["kg"]), t(tot["kgU"]), f'{tot["kgU"] / tot["kg"]:.3f}', ""))
    return "\n".join(
        f'<tr><th scope="row">{escape(a)}</th><td class="n">{b}</td><td class="n">{c}</td><td class="n">{d}</td>'
        f'<td>{escape(e)}</td></tr>' for a, b, c, d, e in out)


def enriched_basis_rows(enr):
    years = enr["years"]
    origins = ("GB", "RU", "US", "CA")
    out = []
    for origin in origins:
        cells = []
        for basis in ("share_kg", "share_eur", "share_su"):
            for year in years:
                row = enr["by_year"][year]["rows"].get(origin)
                cells.append(p1(row[basis]) if row else "–")
        out.append(f'<tr><th scope="row">{name(origin)}</th>' + "".join(f'<td class="n">{c}</td>' for c in cells)
                   + "</tr>")
    cells = []
    for basis in ("kg", "eur", "su"):
        for year in years:
            u = enr["by_year"][year]["unnamed"]
            cells.append(p1(u[basis] / enr["by_year"][year]["total"][basis]))
    out.append('<tr><th scope="row">Not specified (QW)</th>' + "".join(f'<td class="n">{c}</td>' for c in cells) + "</tr>")
    return "\n".join(out)


def fuel_rows(fuel):
    out = []
    for r in fuel["rows"]:
        cells = [t(r["kg"][y], 1) for y in fuel["years"]]
        share = r["russia_kg"]["2025"] / r["kg"]["2025"] if r["kg"]["2025"] else 0
        out.append(f'<tr><th scope="row">{name(r["importer"])}</th>' + "".join(f'<td class="n">{c}</td>' for c in cells)
                   + f'<td class="n">{p1(share) if r["kg"]["2025"] else "–"}</td><td>{name(r["main_origin"])}</td></tr>')
    tot = [t(fuel["total"][y]["kg"], 1) for y in fuel["years"]]
    out.append('<tr><th scope="row"><b>All member states</b></th>' + "".join(f'<td class="n">{c}</td>' for c in tot)
               + f'<td class="n">{p1(fuel["russia_share_kg"]["2025"])}</td><td>Russia</td></tr>')
    return "\n".join(out)


def plant_rows(plants):
    out = []
    for p in plants["plants"]:
        out.append(f'<tr><th scope="row">{escape(p["plant"])}<br><span class="note">{escape(p["operator"])}, '
                   f'{escape(p["country"])} · {escape(p["stage"])}</span></th><td>{escape(p["status"])}</td>'
                   f'<td>{escape(p["capacity"])}</td><td>{escape(p["output"])}</td><td>{escape(p["expansion"])}</td></tr>')
    return "\n".join(out)


def timeline_rows(restrictions):
    out = []
    for e in sorted(restrictions["events"], key=lambda e: e["date"]):
        out.append(f'<tr><th scope="row">{long_date(e["date"])}</th><td>{escape(e["jurisdiction"])}<br>'
                   f'<span class="note">{escape(e["kind"])}</span></td><td><a href="{escape(e["url"], quote=True)}">'
                   f'{escape(e["document"])}</a>: “{escape(e["quote"])}”<br><span class="note">{escape(e["context"])}'
                   f'</span></td></tr>')
    return "\n".join(out)


def stock_rows(st):
    forms = ("U3O8", "natural UF6", "natural UO2", "enriched UF6", "enriched UO2", "fresh fabricated fuel")
    out = []
    for form in forms:
        out.append(f'<tr><th scope="row">{escape(form[0].upper() + form[1:])}</th>'
                   + "".join(f'<td class="n">{display_number(r[form])}</td>' for r in st["rows"]) + "</tr>")
    out.append('<tr><th scope="row"><b>All forms</b></th>'
               + "".join(f'<td class="n"><b>{display_number(r["total"])}</b></td>' for r in st["rows"]) + "</tr>")
    out.append('<tr><th scope="row">Of which enriched or in fresh fuel</th>'
               + "".join(f'<td class="n">{display_number(r["enriched_and_fuel"])}</td>' for r in st["rows"]) + "</tr>")
    return "\n".join(out)


def swu_rows(model):
    out = []
    for year, r in model["by_year"].items():
        out.append(f'<tr><th scope="row">{year}</th><td class="n">{r["fissile_enriched_g"] / 1000:,.0f}</td>'
                   f'<td class="n">{r["fissile_fuel_g"] / 1000:,.0f}</td><td class="n">{r["central_tSW"]:,.0f}</td>'
                   f'<td class="n">{r["range_tSW"][0]:,.0f} to {r["range_tSW"][1]:,.0f}</td>'
                   f'<td class="n">{r["esa_russia_tSW"]:,}</td><td class="n">{r["ratio_to_esa"]:.0%}</td></tr>')
    return "\n".join(out)


def coverage_rows(esa):
    cov = esa["contract_coverage_ar2025_pct"]
    years = [str(y) for y in range(2026, 2035)]
    head = "".join(f'<th scope="col" class="n">{y}</th>' for y in years)
    body = []
    for kind, label in (("natural_uranium", "Natural uranium"), ("enrichment", "Enrichment")):
        body.append(f'<tr><th scope="row">{label}, maximum</th>'
                    + "".join(f'<td class="n">{cov[kind][y]["max"]}%</td>' for y in years) + "</tr>")
        body.append(f'<tr><th scope="row">{label}, minimum</th>'
                    + "".join(f'<td class="n">{cov[kind][y]["min"]}%</td>' for y in years) + "</tr>")
    return head, "\n".join(body)


def render(data, trade):
    result = data["calculated"]
    wna_enrichment = result["enrichment"]["wna_2025"]
    esa_enrichment = result["enrichment"]["esa_2025"]
    historical = result["nea_capacity_concentration_2022"]
    conversion = result["conversion"]
    world_mining = data["world_mining"]
    world_fabrication = data["world_fabrication"]
    eu_enrichment = data["procurement"]["eu_enrichment_2025"]
    us_enrichment = data["procurement"]["us_enrichment_2025"]
    conversion_rows = data["world_conversion"]["rows"]
    wna_rows = data["world_enrichment"]["wna_2025"]["rows"]
    esa_rows = data["world_enrichment"]["esa_2025"]["rows"]
    cn_sensitivity = result["cnnc_capacity_sensitivity"].values()
    west = result["scenarios"]["western_conversion"]["markets"][0]["by_baseline_year"]
    addendum = data["scenario_addendum"]
    screen = addendum["enrichment_capacity_screen"]
    enriched = data["eu_enriched_uranium_imports"]
    latest = enriched["years"][-1]
    netherlands = next(row for row in enriched["by_importing_member_state"] if row["code"] == "NL")

    rb = data["rebuild_2026_12_13"]
    st, nat, enr, fuel, mon, swu, stk = (rb["stages"], rb["natural"], rb["enriched"], rb["fuel"], rb["monthly"],
                                         rb["swu"], rb["stocks"])
    esa, plants, restrictions = rb["esa"], rb["plants"], rb["restrictions"]
    s = st["by_year"]
    nl = enr["netherlands_2025"]
    e25 = enr["by_year"]["2025"]
    ru25 = e25["rows"]["RU"]
    params = esa["parameters_2025"]
    esa_head, esa_body = esa_table(st)
    cov_head, cov_body = coverage_rows(esa)
    w25 = swu["by_year"]["2025"]
    fin_arrivals = fuel["finland_arrivals"]
    world_conv = plants["world_conversion_output"]
    orano = plants["plants"][0]

    replacements = {
        "title": escape(TITLE), "deck": escape(DECK), "version": data["version"], "built": BUILT,
        "built_long": long_date(BUILT),
        "sources": "\n".join(f"<li>{link}</li>" for link in source_links(data["sources"]).values()),
        # findings and Europe's position
        "esa_head": esa_head, "esa_body": esa_body, "stage_chart": svg_stage_chart(st),
        "nat_ru_25": p1(s["2025"]["natural_russia_share"]), "nat_ru_t_25": display_number(s["2025"]["natural_russia"]),
        "nat_total_25": display_number(s["2025"]["natural_total"]),
        "conv_ru_25": p1(s["2025"]["conversion_rosatom_share"]), "conv_ru_24": p1(s["2024"]["conversion_rosatom_share"]),
        "conv_ru_23": p1(s["2023"]["conversion_rosatom_share"]), "conv_total_25": display_number(s["2025"]["conversion_total"]),
        "conv_orano_25": p1(s["2025"]["conversion_orano_share"]),
        "enr_ru_25": p1(s["2025"]["enrichment_russia_share"]), "enr_ru_24": p1(s["2024"]["enrichment_russia_share"]),
        "enr_ru_23": p1(s["2023"]["enrichment_russia_share"]), "enr_ru_22": p1(s["2022"]["enrichment_russia_share"]),
        "enr_eu_25": p1(s["2025"]["enrichment_eu_share"]), "enr_total_25": display_number(s["2025"]["enrichment_total"]),
        "enr_ru_tsw_25": display_number(s["2025"]["enrichment_russia"]),
        "inv_25": display_number(s["2025"]["inventory"]), "inv_22": display_number(s["2022"]["inventory"]),
        "esa_origin_quote": escape(data["esa_quotes"]["origin_definition"]["text"]),
        "esa_vver_2022": escape(data["esa_quotes"]["vver_2022_dependence"]["text"]),
        "esa_conversion_2024": escape(data["esa_quotes"]["conversion_eu_2024"]["text"]),
        "esa_inventory_range": escape(data["esa_quotes"]["inventory_2025_range"]["text"]),
        "esa_inventory_two_years": escape(data["esa_quotes"]["inventory_2024_two_years"]["text"]),
        "esa_vver_vulnerability": escape(data["esa_quotes"]["vver_2025_vulnerability"]["text"]),
        "esa_vver_contracts": escape(data["esa_quotes"]["vver_2025_contracts"]["text"]),
        "esa_loviisa": escape(data["esa_quotes"]["loviisa_2025"]["text"]),
        # natural uranium lines
        "natural_rows": natural_rows(nat), "nat_kg_25": t(nat["totals"]["2025"]["kg"]),
        "nat_kgU_25": t(nat["totals"]["2025"]["kgU"]), "nat_hex_25": t(nat["hexafluoride_kgU_2025"]),
        "nat_hex_share": p1(nat["hexafluoride_kgU_2025"] / nat["totals"]["2025"]["kgU"]),
        "nat_open_25": t(nat["not_determined_kgU_2025"]),
        "nat_hex_upper_share": p1((nat["hexafluoride_kgU_2025"] + nat["not_determined_kgU_2025"])
                                  / nat["totals"]["2025"]["kgU"]),
        "uf6_fraction": f'{nat["uf6_fraction"]:.3f}', "u3o8_fraction": f'{nat["u3o8_fraction"]:.3f}',
        "nat_ru_customs_24": t(nat["russia_kgU"]["2024"]),
        "nl_30_25": t(nat["importers_2025"]["NL"]["28441030"]), "fr_90_25": t(nat["importers_2025"]["FR"]["28441090"]),
        "de_90_25": t(nat["importers_2025"]["DE"].get("28441090", 0)),
        # enriched
        "enriched_basis_rows": enriched_basis_rows(enr),
        "enr_years_heads": "".join(f'<th scope="col" class="n">{y}</th>' for y in enr["years"]) * 3,
        "ru_kg_share_25": p1(ru25["share_kg"]), "ru_eur_share_25": p1(ru25["share_eur"]),
        "ru_su_share_25": p1(ru25["share_su"]), "ru_su_share_22": p1(enr["by_year"]["2022"]["rows"]["RU"]["share_su"]),
        "ru_su_share_24": p1(enr["by_year"]["2024"]["rows"]["RU"]["share_su"]),
        "gb_su_share_25": p1(e25["rows"]["GB"]["share_su"]),
        "eu_fissile_25": display_number(e25["total"]["su"] / 1000),
        "nat_g_per_kg_uf6": f'{nat["uf6_fraction"] * data["swu_model"]["natural_assay"] * 1000:.1f}',
        "nat_assay_pct": f'{100 * data["swu_model"]["natural_assay"]:.3f}%',
        "nl_kg": t(nl["kg"], 1), "nl_fissile": display_number(nl["su"] / 1000), "nl_g_per_kg": f'{nl["g_per_kg"]:.2f}',
        "nl_eur_m": display_number(nl["eur"] / 1e6, 1), "nl_eur_per_g": display_number(nl["eur_per_g"], 0),
        "eu_eur_per_g": display_number(nl["total_eur_per_g"], 0), "eu_g_per_kg": f'{nl["total_g_per_kg"]:.1f}',
        "nl_eur_per_kg": display_number(nl["eur_per_kg"], 0), "eu_eur_per_kg": display_number(nl["total_eur_per_kg"], 0),
        "rest_ru_g_per_kg": f'{nl["rest_of_russia_g_per_kg"]:.1f}', "rest_ru_kg": t(nl["rest_of_russia_kg"], 1),
        "nl_mass_at_avg": t(nl["mass_at_eu_average_content_kg"], 1),
        "nl_months": "; ".join(f'{long_date(m + "-01")[2:]}: {v["kg"]:,} kg, {v["su"] / 1000:,.1f} kg fissile, '
                               f'EUR {v["eur"] / 1e6:,.1f} million' for m, v in sorted(nl["months"].items())),
        "exp_kg_25": t(enr["exports"]["2025"]["kg"]), "imp_kg_25": t(e25["total"]["kg"]),
        "exp_us_kg_25": t(enr["exports_to_us"]["2025"]["kg"]), "exp_us_eur_25": display_number(enr["exports_to_us"]["2025"]["eur"] / 1e6),
        "exp_ru_kg_23": t(enr["exports_to_russia"]["2023"]["kg"]), "exp_ru_kg_25": t(enr["exports_to_russia"]["2025"]["kg"], 1),
        "exp_ru_eur_per_kg_23": f'{enr["exports_to_russia"]["2023"]["eur"] / enr["exports_to_russia"]["2023"]["kg"]:.1f}',
        "exp_ru_g_per_kg_23": f'{enr["exports_to_russia"]["2023"]["su"] / enr["exports_to_russia"]["2023"]["kg"]:.1f}',
        # fuel elements
        "fuel_rows": fuel_rows(fuel), "fuel_years_heads": "".join(f'<th scope="col" class="n">{y}</th>' for y in fuel["years"]),
        "fuel_ru_share_25": p1(fuel["russia_share_kg"]["2025"]), "fuel_total_25": t(fuel["total"]["2025"]["kg"], 1),
        "fuel_ru_25": t(fuel["russia"]["2025"]["kg"], 1),
        "fi_arrivals_25": t(sum(get(v, "2025", "kg") for v in fin_arrivals.values()), 1),
        # plants
        "plant_rows": plant_rows(plants), "world_conv_quote": escape(world_conv["text"]),
        "orano_out_25": display_number(orano["output_2025_t"]),
        "orano_out_share": p1(orano["output_2025_t"] / orano["capacity_licensed_tU"]),
        "orano_conv_tU_25": display_number(esa["conversion_tU_by_converter"]["2025"]["Orano (EU)"]),
        # parameters
        "assay_del": f'{params["delivery_assay_pct"]["value"]:.2f}%', "tails_del": f'{params["delivery_tails_pct"]["value"]:.2f}%',
        "assay_loaded": f'{params["loaded_assay_pct"]["value"]:.2f}%', "tails_loaded": f'{params["loaded_tails_pct"]["value"]:.2f}%',
        "repu_25": display_number(params["reprocessed_feed_tU"]["value"]),
        "mox_pu_25": display_number(params["mox_pu_kg"]["value"]),
        "fuel_loaded_25": display_number(esa["fuel_loaded"]["2025"]["fresh_fuel_loaded"]),
        "natfeed_25": display_number(esa["fuel_loaded"]["2025"]["natural_uranium_feed_in_fuel_loaded"]),
        "sw_loaded_25": display_number(esa["fuel_loaded"]["2025"]["separative_work_in_fuel_loaded"]),
        "gross_req": display_number(params["natU_gross_2026_2035"]["value"]),
        "sw_gross_req": display_number(params["SW_gross_2026_2035"]["value"]),
        "cov_head": cov_head, "cov_body": cov_body,
        "swu_bench_25": f'{swu["benchmark"][0]["swu"]:.1f}', "swu_bench_20": f'{swu["benchmark"][1]["swu"]:.1f}',
        "feed_bench_25": f'{swu["benchmark"][0]["feed_kg"]:.1f}', "feed_bench_20": f'{swu["benchmark"][1]["feed_kg"]:.1f}',
        # episode
        "timeline_rows": timeline_rows(restrictions), "monthly_chart": svg_monthly_chart(mon, restrictions["marks"]),
        "ru_fissile_22": display_number(mon["annual_g"]["2022"] / 1000), "ru_fissile_23": display_number(mon["annual_g"]["2023"] / 1000),
        "ru_fissile_24": display_number(mon["annual_g"]["2024"] / 1000), "ru_fissile_25": display_number(mon["annual_g"]["2025"] / 1000),
        "ru_fissile_js25": display_number(mon["jan_sep_g"]["2025"] / 1000),
        "ru_fissile_js26": display_number(mon["jan_sep_g"]["2026"] / 1000),
        "ru_fuel_js25": t(mon["fuel_jan_sep_kg"]["2025"], 1), "ru_fuel_js26": t(mon["fuel_jan_sep_kg"]["2026"], 1),
        "fr_ru_25": display_number(mon["by_importer_g"]["FR"]["2025"] / 1000),
        "de_ru_25": display_number(mon["by_importer_g"]["DE"]["2025"] / 1000),
        "es_ru_25": display_number(mon["by_importer_g"]["ES"]["2025"] / 1000),
        # stocks
        "stock_rows": stock_rows(stk), "stock_years_heads": "".join(f'<th scope="col" class="n">{r["year"]}</th>' for r in stk["rows"]),
        "stock_enr_25": display_number(stk["rows"][-1]["enriched_and_fuel"]),
        "stock_years_gross": f'{stk["years_of_gross_requirement"]:.1f}',
        "stock_years_feed": f'{stk["enriched_years_of_all_feed"]:.1f}',
        "stock_years_ru": f'{stk["enriched_years_of_russian_feed"]:.1f}',
        "feed_all": display_number(stk["feed_all"]), "feed_ru": display_number(stk["feed_russia"]),
        # SWU model
        "swu_rows": swu_rows(swu), "swu_central_25": display_number(w25["central_tSW"]),
        "swu_low_25": display_number(w25["range_tSW"][0]), "swu_high_25": display_number(w25["range_tSW"][1]),
        "swu_ratio_25": f'{w25["ratio_to_esa"]:.0%}',
        # filed content (24 November 2026)
        "enrichment_account_rows": table_rows(account_rows(addendum, "russian_enrichment")),
        "conversion_account_rows": table_rows(account_rows(addendum, "western_conversion")),
        "addendum_requirement": display_number(screen["joint_immediate_no_stock_requirement"] / 1_000, 3),
        "addendum_reported_capacity": display_number(screen["combined_reported_capacity"] / 1_000, 1),
        "addendum_capacity_share": f'{screen["required_share_if_two_operators_alone_replace"]:.1%}',
        "hhi_bars": bars([
            ("Conversion · WNA 2024", conversion["hhi"]), ("Conversion · NEA 2022", historical["conversion"]["hhi"]),
            ("Enrichment · NEA 2022", historical["enrichment"]["hhi"]), ("Enrichment · WNA 2025", wna_enrichment["hhi"]),
            ("Enrichment · ESA 2025", esa_enrichment["hhi"])], 10_000, display_number),
        "conversion_top_three": pct(conversion["top_three_share"]),
        "enrichment_top_three": pct(wna_enrichment["top_three_share"]),
        "conversion_hhi_low": display_number(min(x["conversion_hhi"] for x in cn_sensitivity)),
        "conversion_hhi_high": display_number(max(x["conversion_hhi"] for x in cn_sensitivity)),
        "enrichment_hhi_low": display_number(min(x["enrichment_hhi"] for x in cn_sensitivity)),
        "enrichment_hhi_high": display_number(max(x["enrichment_hhi"] for x in cn_sensitivity)),
        "mine_rows": table_rows((country, display_number(amount), pct(amount / world_mining["wna_reported_total"]))
                                for country, amount in world_mining["rows"].items()),
        "conversion_rows": table_rows((n, display_number(amount), pct(conversion["shares"][n]))
                                      for n, amount in conversion_rows.items()),
        "enrichment_rows": table_rows((n, display_number(amount), pct(wna_enrichment["shares"][n]),
                                       display_number(esa_rows[n]), pct(esa_enrichment["shares"][n]))
                                      for n, amount in wna_rows.items()),
        "fabrication_rows": table_rows((country, display_number(amount))
                                       for country, amount in world_fabrication["lwr_listed_by_plant_country"].items()),
        "exposure_bars": bars([
            ("Rosatom · world capacity", wna_enrichment["shares"]["Rosatom"]),
            ("Russia · EU deliveries", eu_enrichment["rows"]["Russia"] / eu_enrichment["total"]),
            ("Russia · US purchases", us_enrichment["rows"]["Russia"] / us_enrichment["total"])], 1, pct),
        "historical_rows": table_rows(historical_rows(data)),
        "enrichment_threshold_rows": table_rows(sensitivity_rows(data, result, "russian_enrichment")),
        "conversion_threshold_rows": table_rows(sensitivity_rows(data, result, "western_conversion")),
        "joint_enrichment": display_number(result["joint_enrichment_threshold"]["2025"] / 1_000, 3),
        "joint_enrichment_previous": display_number(result["joint_enrichment_threshold"]["2024"] / 1_000, 3),
        "conversion_loss_recent": display_number(west["2025"][0]["gross_loss"], 1),
        "conversion_loss_previous": display_number(west["2024"][0]["gross_loss"], 1),
        "reversal_share": pct(result["reversal_example"]["eu_conversion_uncovered_share_at_zero_replacement"]),
        "trade_year": trade["years"][-1],
        "trade_rows": trade_rows(trade, data["trade_boundaries"]),
        "enriched_rows": enriched_rows(enriched),
        "enriched_year_heads": "".join(f'<th scope="col">{year}, {unit}</th>'
                                       for unit in ("tonnes", "EUR million") for year in enriched["years"]),
        "enriched_updated": long_date(enriched["updated"][:10]),
        "enriched_year": latest,
        "enriched_tonnes": display_number(enriched["extra_eu_total"][latest]["kg"] / 1e3),
        "enriched_value": display_number(enriched["extra_eu_total"][latest]["eur"] / 1e9, 1),
        "enriched_nl_tonnes": display_number(netherlands[latest]["kg"] / 1e3, 1),
        "enriched_nl_value": display_number(netherlands[latest]["eur"] / 1e6, 1),
    }
    html = Template((HERE / "article.html.in").read_text(encoding="utf-8")).substitute(replacements)
    if re.search(r"\$\{?[A-Za-z_]", html):
        stop("an unfilled template field remains")
    return html


def rebuild(data):
    comext = json.loads((DATA / "comext_fuel_cycle.json").read_text(encoding="utf-8"))
    esa = json.loads((DATA / "esa_fuel_supply.json").read_text(encoding="utf-8"))
    plants = json.loads((DATA / "plants_europe.json").read_text(encoding="utf-8"))
    restrictions = json.loads((DATA / "restrictions.json").read_text(encoding="utf-8"))
    if comext["updated"] != ["2026-11-13T11:00:00+0100"]:
        stop("the Comext extract has a new release; re-read every sentence before rebuilding")
    fractions = uranium_fractions(data["atomic_weights"])
    stages = esa_stages(esa)
    return {
        "date": BUILT, "esa": esa, "plants": plants, "restrictions": restrictions, "uranium_fractions": fractions,
        "stages": stages, "natural": natural_uranium(comext, fractions), "enriched": enriched_content(comext),
        "fuel": fuel_elements(comext), "monthly": russian_monthly(comext, ("2022-01", "2026-09")),
        "swu": swu_model(comext, esa, data), "stocks": stocks(esa, stages),
    }


def main():
    data = json.loads((HERE / "evidence_inputs.json").read_text(encoding="utf-8"))
    trade = json.loads((HERE / "out" / "nuclear_trade.json").read_text(encoding="utf-8"))
    data.update({
        "title": "Nuclear fuel chain", "published": True, "h1": TITLE, "deck": DECK,
        "chokepoint": {
            "product": "Reactor fuel", "stage": "Conversion / enrichment / fabrication", "mechanism": "capability",
            "secondary": "policy", "research": True,
            "physics": "Concentrated fuel services and design-specific fabrication. Replacement depends on the market and disruption.",
            "holder": "Rosatom leads enrichment", "share": "43–44% of global enrichment capacity", "control": "—",
            "conf": "estimate",
        },
        "calculated": calculate(data),
    })
    data["scenario_addendum"] = scenario_addendum(data)
    data["eu_enriched_uranium_imports"] = enriched_imports(
        json.loads((HERE / "comext_enriched_uranium.json").read_text(encoding="utf-8")), data["enriched_uranium_trade"])
    data["rebuild_2026_12_13"] = rebuild(data)
    html = render(data, trade)
    data["sources"] = {key: {"title": label, "url": url} for key, (label, url) in data["sources"].items()}
    out = dict(data)
    out["rebuild_2026_12_13"] = {k: v for k, v in data["rebuild_2026_12_13"].items() if k not in ("esa", "plants")}
    (HERE / "out" / "nuclear_chain.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                                                     encoding="utf-8", newline="\n")
    (HERE / "nuclear-chain.html").write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
