"""Build the supplier-exposure working paper (grid-exposure.html) from the filed results.

Inputs: out/eu_grid_supply.json (the filed results by year), eu-grid-supply/eurostat_audit.json (the second
Eurostat extraction), eu-grid-supply/exposure.py (bands and sensitivity), out/buildout_us.json (US customs
shares from the September study) and paper.html.in. No network access. Run from the repository root:
    python eu-grid-supply/build_paper.py
Nothing here changes a filed figure. Additions made after filing are labelled on the page.

Addendum of 13 December 2026. The paper of 25 November 2026 is rendered exactly as before; the dated addendum
(addendum_2025.html.in, figures from eu-grid-supply/addendum_2025/) is inserted as marked blocks: one
navigation link, one dated note after the paragraph that said no 2025 supply share could be formed, two dated
corrections (after the deck and after the steel-exports paragraph), and one section before the sources. The builder stops if the page with those blocks removed is not byte for byte the
rendering of 25 November 2026 (FILED_RENDER_SHA256), or if the 2024 figures recomputed by the addendum code do
not equal the filed ones. The addendum's inputs are written by fetch_addendum_2025.py (network) and
pull_addendum_trade.py (the monthly customs files of the filed run); this builder reads only the saved files.
"""
from __future__ import annotations

from html import escape
import hashlib
import json
from pathlib import Path
from runpy import run_path
from string import Template

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = "2026-11-25"
TITLE = "Which parts of Europe's grid come from China, on a supply basis?"
DECK = ("In 2024 China supplied 34% of the EU's transformer imports and 9% of its transformer supply. "
        "The difference between the two measures is the part of supply that the EU imports at all.")
LABELS = {
    "transformers": "Liquid-dielectric transformers", "goes": "Grain-oriented electrical steel",
    "cables": "Insulated conductors above 1,000 V", "switchgear": "Switchgear above 1,000 V",
    "switchboards": "Switchboards above 1,000 V", "inverters": "Inverters above 7.5 kVA",
    "meters": "Electricity meters, including household smart meters",
}
SOURCES = {
    "prodcom": ("Eurostat, sold production, DS-059358, October 2026 snapshot",
                "https://ec.europa.eu/eurostat/databrowser/view/ds-059358/default/table?lang=en"),
    "comext": ("Eurostat, EU trade by HS and CN, DS-045409, November 2026 snapshot",
               "https://ec.europa.eu/eurostat/databrowser/view/ds-045409/default/table?lang=en"),
    "crosswalk": ("Eurostat, Prodcom List 2024 with CN correspondence, published by Statistics Netherlands",
                  "https://www.cbs.nl/-/media/_pdf/2025/21/prodcom-list_en_2024.pdf"),
    "prodcom_flags": ("Eurostat, DS-059358 quick guide, flag and rounding-base definitions, p. 2",
                      "https://ec.europa.eu/eurostat/documents/120432/19597181/Quick%2Bguide%2Bon%2Baccessing%2BPRODCOM%2Bdata%2BDS-059358.pdf/30ad2839-31cd-32b0-c0f2-d43f200be35e?t=1762360585715"),
    "mejean": ("Mejean and Rousseaux, Identifying European trade dependencies, version of 9 July 2025 (published as chapter 3 of CEPR Paris Report 2, 2024)",
               "https://pierrerousseaux.github.io/research/MejeanRousseaux_ITCEI.pdf"),
    "arjona": ("Arjona, Connell and Herghelegiu, An enhanced methodology to monitor the EU's strategic dependencies and vulnerabilities, Single Market Economics Papers WP2023/14",
               "https://single-market-economy.ec.europa.eu/publications/enhanced-methodology-monitor-eus-strategic-dependencies-and-vulnerabilities_en"),
    "safeguard": ("Commission Implementing Regulation (EU) 2026/2133 of 18 September 2026, provisional safeguard on grain-oriented electrical steel, tables 1, 5 and 6",
                  "https://eur-lex.europa.eu/eli/reg_impl/2026/2133/oj"),
    "prereg": ("Critical Materials Atlas, pre-registration of the seven-component study, filed 21 September 2026",
               "eu-grid-supply/PREREGISTRATION.md"),
    "trade": ("Critical Materials Atlas, September 2026 transformer trade study, sections 4.6b, 4.6c and 4.7", "grid-trade"),
}
YEARS = ("2019", "2020", "2021", "2022", "2023", "2024")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def pct(x, places=1):
    return "" if x is None else f"{100 * x:.{places}f}%"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def reading(ratio):
    """The filed two-sided reading of the ratio of the supply share to the import share."""
    if ratio < 0.5:
        return "overstates dependence"
    return "partly overstates dependence" if ratio < 0.8 else "a fair guide"


def filed_band(share):
    for limit, name in ((0.10, "low (under 10%)"), (0.25, "material (10% to 25%)"), (0.50, "high (25% to 50%)")):
        if share < limit:
            return name
    return "critical (above 50%)"


def evaluate():
    published = read("out/eu_grid_supply.json")
    audit = read("eu-grid-supply/eurostat_audit.json")
    exposure = run_path(str(HERE / "exposure.py"))["analyze"](published, audit)
    year = str(published["headline_year"])
    components = {}
    for key, comp in published["components"].items():
        r = comp["years"][year]
        m, s = r["china_share_of_imports"], r["china_share_of_supply"]
        penetration = r["imports_meur"] / r["apparent_supply_meur"]
        if abs(m * penetration - s) > 0.001:
            raise SystemExit(f"{key}: import share times import penetration does not give the published supply share")
        x = exposure["components"][key]
        context = {}
        for y in YEARS:
            ry = comp["years"][y]
            context[y] = None if ry["production_missing_codes"] else ry["china_share_of_supply"]
        components[key] = {
            "label": LABELS[key], "share_of_imports": m, "import_penetration": penetration, "share_of_supply": s,
            "supply_share_under_half_import_share": s < 0.5 * m,
            "ratio_supply_to_import_share": s / m, "filed_reading": reading(s / m), "filed_band": filed_band(s),
            "net_trade_meur": r["exports_meur"] - r["imports_meur"],
            "band": x["exposure_band"], "prodcom": x["prodcom"], "cn8_2024": x["cn8_2024"],
            "second_extraction_share": x["crosscheck_value_share"],
            "production_flags": sorted(set(x["production_flags"].values())),
            "sensitivity": x["sensitivity"], "context_supply_share": context,
        }
    us = read("out/buildout_us.json")["checks"]
    steel = read("grid-chain/firm_inputs.json")["eu_electrical_steel"]
    i24 = steel["years"].index("2024")
    mass = exposure["goes_mass_check_2024"]
    union_sales, com_imports, com_production = (steel["union_sales_to_unrelated_customers_t"][i24], steel["imports_steel_t"][i24], steel["union_production_t"][i24])
    commission = {
        "source": steel["source"], "url": steel["url"], "imports_2024_t": com_imports, "atlas_imports_2024_t": round(mass["imports_kg"] / 1000),
        "union_production_2024_t": com_production, "atlas_production_2024_t": round(mass["production_kg"] / 1000),
        "union_sales_2024_t": union_sales, "sales_plus_imports_2024_t": union_sales + com_imports,
        "china_share_on_sales_plus_imports": mass["imports_from_china_kg"] / 1000 / (union_sales + com_imports),
        "atlas_china_share_by_mass": mass["china_apparent_supply_share"],
        "recorded_exports_2024_t": round(mass["exports_kg"] / 1000), "production_less_union_sales_2024_t": com_production - union_sales,
    }
    if abs(commission["imports_2024_t"] - commission["atlas_imports_2024_t"]) > 500:
        raise SystemExit("the Commission import figure and the Comext extraction no longer agree")
    if not (commission["recorded_exports_2024_t"] > 1.5 * commission["production_less_union_sales_2024_t"]
            and commission["china_share_on_sales_plus_imports"] < commission["atlas_china_share_by_mass"]):
        raise SystemExit("the electrical-steel cross-check no longer reads as the page states")
    split = published["inverters_2026_by_function"]
    return {
        "headline_year": int(year), "components": components,
        "n_supply_share_under_half": sum(c["supply_share_under_half_import_share"] for c in components.values()),
        "max_second_extraction_difference": max(abs(c["second_extraction_share"] - c["share_of_supply"]) for c in components.values()),
        "bands_spanned": {k: len(c["sensitivity"]["combined_excluding_scope"]["exposure_bands"]) for k, c in components.items()},
        "goes_mass_check_2024": exposure["goes_mass_check_2024"],
        "goes_import_share_2025": audit["goes_imports"]["2025"]["eur"]["china"] / audit["goes_imports"]["2025"]["eur"]["all"],
        "inverter_rounding": exposure["components"]["inverters"]["published_production_rounding"],
        "inverters_jan_jul_2026_china_share_of_imports": {
            "solar": split["solar_mppt_85044084"]["from_china_meur"] / split["solar_mppt_85044084"]["imports_meur"],
            "other": split["other_85044087"]["from_china_meur"] / split["other_85044087"]["imports_meur"]},
        "electrical_steel_cross_check": commission,
        "us_2024": {"goes_china_share_of_import_value": us["goes_us_imports"]["2024"]["china_value_share"],
                    "transformer_china_share_of_import_value": us["transformer_import_origins"]["2024"]["china_share"]},
        "eurostat_source_dates": {k: audit[k]["updated"] for k in ("trade", "sold_production")},
    }


def pair_bars(components):
    return "\n".join(
        f'<div class="pair"><b>{escape(c["label"])}</b>'
        f'<div class="paired-value"><span>Imports</span><span class="track" aria-hidden="true">'
        f'<span class="fill imported" style="width:{c["share_of_imports"]:.1%}"></span></span><strong>{pct(c["share_of_imports"])}</strong></div>'
        f'<div class="paired-value"><span>Supply</span><span class="track" aria-hidden="true">'
        f'<span class="fill" style="width:{c["share_of_supply"]:.1%}"></span></span><strong>{pct(c["share_of_supply"])}</strong></div></div>'
        for c in components.values())


def render(r):
    comps = r["components"]
    tr, go, inv = comps["transformers"], comps["goes"], comps["inverters"]
    # The page states these in words. Stop if the numbers no longer support the sentences.
    exporters = {k for k, c in comps.items() if c["net_trade_meur"] > 0}
    checks = [
        (r["n_supply_share_under_half"] == 6 and not inv["supply_share_under_half_import_share"], "the half-share rule no longer holds for six components with inverters the exception"),
        (exporters == {"transformers", "cables", "switchgear", "switchboards", "inverters"}, "the list of net-exported components has changed"),
        (max(comps, key=lambda k: comps[k]["import_penetration"]) == "inverters", "inverters no longer have the highest import penetration"),
        (sorted(r["bands_spanned"].values()) == [1, 1, 1, 2, 2, 2, 2], "the number of bands spanned by the sensitivity ranges has changed"),
        (round(100 * tr["share_of_imports"]) == 34 and round(100 * tr["share_of_supply"]) == 9, "the transformer shares in the deck have changed"),
        (all(2 <= 1 / c["ratio_supply_to_import_share"] < 7.5 for k, c in comps.items() if k != "inverters"),
         "the overstatement is no longer a factor of two to seven"),
        (inv["filed_reading"] == "a fair guide" and 0.45 < go["ratio_supply_to_import_share"] < 0.5, "the inverter reading or the electrical-steel borderline has changed"),
        (all(round(1000 * c["second_extraction_share"]) == round(1000 * c["share_of_supply"]) for c in comps.values()),
         "the second extraction no longer reproduces every share to the first decimal place"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("grid-exposure text no longer matches the data: " + message)

    lowest = min(comps.values(), key=lambda c: c["import_penetration"])
    result_rows = [row(c["label"], [pct(c["share_of_imports"]), f'{c["ratio_supply_to_import_share"]:.2f}', pct(c["share_of_supply"]),
                                    c["filed_reading"], f'{c["net_trade_meur"]:+,.0f}', c["filed_band"]]) for c in comps.values()]
    context_rows = [row(c["label"], [pct(c["context_supply_share"][y]) for y in YEARS]) for c in comps.values()]
    code_rows = [row(c["label"], [", ".join(c["prodcom"]), ", ".join(c["cn8_2024"]), pct(c["second_extraction_share"]),
                                  ", ".join(c["production_flags"]) or "none"], numeric=False) for c in comps.values()]
    cases = ("production", "trade_valuation", "exports", "product_scope", "reexport", "combined_excluding_scope")
    sens_rows = [row(c["label"], [" to ".join(pct(v) for v in c["sensitivity"][case]["range"]) for case in cases]
                     + [", ".join(c["sensitivity"]["combined_excluding_scope"]["exposure_bands"])]) for c in comps.values()]
    mass, rounding = r["goes_mass_check_2024"], r["inverter_rounding"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "version": VERSION,
        "tr_m": pct(tr["share_of_imports"]), "tr_s": pct(tr["share_of_supply"]),
        "go_m": pct(go["share_of_imports"]), "go_s": pct(go["share_of_supply"]),
        "inv_m": pct(inv["share_of_imports"]), "inv_s": pct(inv["share_of_supply"]),
        "n_under_half": "six", "pairs": pair_bars(comps),
        "result_rows": "\n".join(result_rows), "context_rows": "\n".join(context_rows),
        "code_rows": "\n".join(code_rows), "sensitivity_rows": "\n".join(sens_rows),
        "pen_min": f'{lowest["ratio_supply_to_import_share"]:.2f}', "pen_min_label": lowest["label"].split(" above")[0].lower() + " above 1,000 V" if " above" in lowest["label"] else lowest["label"].lower(),
        "pen_max": f'{inv["ratio_supply_to_import_share"]:.2f}', "go_ratio": f'{go["ratio_supply_to_import_share"]:.2f}',
        "inv_solar": pct(r["inverters_jan_jul_2026_china_share_of_imports"]["solar"], 0),
        "inv_other": pct(r["inverters_jan_jul_2026_china_share_of_imports"]["other"], 0),
        "go_m_2025": pct(r["goes_import_share_2025"]),
        "go_m_mass": pct(mass["china_import_share"]), "go_s_mass": pct(mass["china_apparent_supply_share"]),
        "tr_lo": pct(tr["sensitivity"]["combined_excluding_scope"]["range"][0]), "tr_hi": pct(tr["sensitivity"]["combined_excluding_scope"]["range"][1]),
        "inv_lo": pct(inv["sensitivity"]["production"]["range"][0]), "inv_hi": pct(inv["sensitivity"]["production"]["range"][1]),
        "inv_base": f'{rounding["base_eur"] / 1e9:.0f}', "inv_round_lo": pct(rounding["share_from_production_rounding_alone"][0]),
        "x_imp": f'{r["electrical_steel_cross_check"]["imports_2024_t"]:,}', "x_imp_atlas": f'{r["electrical_steel_cross_check"]["atlas_imports_2024_t"]:,}',
        "x_sales": f'{r["electrical_steel_cross_check"]["union_sales_2024_t"]:,}', "x_share": pct(r["electrical_steel_cross_check"]["china_share_on_sales_plus_imports"]),
        "x_share_atlas": pct(r["electrical_steel_cross_check"]["atlas_china_share_by_mass"]),
        "x_prod": f'{r["electrical_steel_cross_check"]["union_production_2024_t"]:,}', "x_prod_atlas": f'{r["electrical_steel_cross_check"]["atlas_production_2024_t"]:,}',
        "x_exports": f'{r["electrical_steel_cross_check"]["recorded_exports_2024_t"]:,}', "x_left": f'{r["electrical_steel_cross_check"]["production_less_union_sales_2024_t"]:,}',
        "go_lo": pct(go["sensitivity"]["combined_excluding_scope"]["range"][0]), "go_hi": pct(go["sensitivity"]["combined_excluding_scope"]["range"][1]),
        "us_goes": pct(r["us_2024"]["goes_china_share_of_import_value"]), "us_tr": pct(r["us_2024"]["transformer_china_share_of_import_value"]),
        "sources": "\n".join(f'  <li id="source-{k}"><a href="{escape(url, quote=True)}">{escape(label)}</a></li>' for k, (label, url) in SOURCES.items()),
    }
    return Template((HERE / "paper.html.in").read_text(encoding="utf-8")).substitute(values)


# ---------------------------------------------------------------------------------------------------------
# Addendum of 13 December 2026: the filed measure on 2025 data. Everything below adds; nothing above changes.
# ---------------------------------------------------------------------------------------------------------
ADDENDUM_DATE = "2026-12-13"
ADDENDUM = HERE / "addendum_2025"
FILED_RENDER_SHA256 = "052c1084a9c366aac9ea5221576141fee3e40bd2718161d8c407cf3cf7aef436"   # render() of 25 November 2026
OPEN, CLOSE = f"<!-- addendum {ADDENDUM_DATE} -->", f"<!-- /addendum {ADDENDUM_DATE} -->"
MEMBER_STATES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
                 "DK": "Denmark", "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece",
                 "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg",
                 "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
                 "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia"}
SIZE_BANDS = (("Up to 650 kVA", ["27114120"], ["85042100"]),
              ("Above 650 kVA, up to 10 MVA", ["27114150"], ["85042210", "85042290"]),
              ("Above 10 MVA", ["27114180"], ["85042300"]))
STEEL_LINES = (("600 mm wide or more", ["24105310"], ["72251100"]), ("Under 600 mm wide", ["24105410"], ["72261100"]))
CORES = "85049013"
ADDENDUM_SOURCES = {
    "prodcom2025": ("Eurostat, sold production by Prodcom list (CPA 2.2), DS-059367, update of 27 November 2026",
                    "https://ec.europa.eu/eurostat/databrowser/view/ds-059367/default/table?lang=en"),
    "comext2025": ("Eurostat, EU trade by HS and CN, DS-045409, update of 13 November 2026",
                   "https://ec.europa.eu/eurostat/databrowser/view/ds-045409/default/table?lang=en"),
    "bulk": ("Eurostat, Comext monthly product files, downloaded on 21 September 2026 for the filed run",
             "https://ec.europa.eu/eurostat/api/dissemination/files?dir=comext%2FCOMEXT_DATA%2FPRODUCTS"),
}


def flag(cell):
    return (cell.get("PVALFLAG") or "").lstrip(":")


def filed_row(production, pcodes, cn, eu, year):
    """The loop body of analysis.main() for one component and one year, with the same rounding."""
    present = {c: production.get(c) for c in pcodes}
    missing = [c for c, v in present.items() if v is None]
    prod = sum(v for v in present.values() if v is not None) / 1e6
    imp_all = sum(eu[c][year]["imports_eur"] for c in cn) / 1e6
    imp_cn = sum(eu[c][year]["imports_from_china_eur"] for c in cn) / 1e6
    exp_all = sum(eu[c][year]["exports_eur"] for c in cn) / 1e6
    supply = prod + imp_all - exp_all
    sh_imp = imp_cn / imp_all if imp_all > 0 else None
    sh_sup = imp_cn / supply if supply > 0 else None
    return {"production_meur": round(prod, 1), "production_missing_codes": missing,
            "imports_meur": round(imp_all, 1), "imports_from_china_meur": round(imp_cn, 1),
            "exports_meur": round(exp_all, 1), "apparent_supply_meur": round(supply, 1),
            "china_share_of_imports": round(sh_imp, 4) if sh_imp is not None else None,
            "china_share_of_supply": (round(sh_sup, 4) if (sh_sup is not None and not missing) else None),
            "china_share_of_supply_upper_bound": (round(sh_sup, 4) if (sh_sup is not None and missing) else None)}


class Api:
    """The annual Eurostat extract saved by fetch_addendum_2025.py."""

    def __init__(self, data):
        self.d = data
        self.cells = {}
        for r in data["trade"]:
            k = (r["code"], r["year"], r["flow"], r["member_state"], r["origin"], r["indicator"])
            self.cells[k] = self.cells.get(k, 0) + r["value"]

    def get(self, codes, year, flow, origin, indicator="VALUE_IN_EUROS", ms="EU27_2020"):
        return sum(self.cells.get((c, year, flow, ms, origin, indicator), 0) for c in codes)

    def extra(self, codes, year, flow, indicator="VALUE_IN_EUROS", ms="EU27_2020"):
        """Imports from (or exports to) outside the EU, less the United Kingdom (GB and XI)."""
        return (self.get(codes, year, flow, "EXT_EU27_2020", indicator, ms)
                - self.get(codes, year, flow, "GB", indicator, ms) - self.get(codes, year, flow, "XI", indicator, ms))

    def production(self, year, code, ms="EU27_2020"):
        return self.d["production"].get(year, {}).get(code, {}).get(ms, {})


def pair_share(api, bulk, pcodes, cn, year):
    """China's share of imports and of apparent supply for one production-and-customs pairing, by value, with the
    range that Eurostat's rounding base on production allows (as in exposure.py)."""
    cells = [api.production(year, c) for c in pcodes]
    prod = sum(c["PRODVAL"] for c in cells) / 1e6
    base = sum(c.get("PVALBASE", 0) for c in cells) / 1e6
    imp = sum(bulk[c][year]["imports_eur"] for c in cn) / 1e6
    icn = sum(bulk[c][year]["imports_from_china_eur"] for c in cn) / 1e6
    exp = sum(bulk[c][year]["exports_eur"] for c in cn) / 1e6
    supply = prod + imp - exp
    low_supply = max(0, prod - base) + imp - exp
    return {"production_meur": prod, "rounding_base_meur": base, "flags": sorted({flag(c) for c in cells} - {""}),
            "imports_meur": imp, "imports_from_china_meur": icn, "exports_meur": exp, "apparent_supply_meur": supply,
            "share_of_imports": icn / imp, "share_of_supply": icn / supply,
            "rounding_range": [icn / (supply + base), icn / low_supply if low_supply > 0 else None]}


def evaluate_addendum():
    filed = read("out/eu_grid_supply.json")
    bulk_file = read("eu-grid-supply/addendum_2025/comext_monthly_sums.json")
    bulk = bulk_file["eu27_extra_eu_by_cn8"]
    api = Api(read("eu-grid-supply/addendum_2025/eurostat_api.json"))
    cache = read("eu-grid-supply/prodcom_cache.json")
    filed_run = run_path(str(HERE / "analysis.py"))
    sensitivity = run_path(str(HERE / "exposure.py"))["sensitivity"]
    if bulk_file["months_2025"] != [f"2025{m:02d}" for m in range(1, 13)]:
        raise SystemExit("the monthly customs files no longer hold the twelve months of 2025")
    if sorted(api.d["production_refused"]) != ["DS-059367/2025/27904155"] or \
            api.d["production_refused"]["DS-059367/2025/27904155"]["repeat_without_year"]["product_dimension_size"] != 0:
        raise SystemExit("the 2025 production dataset no longer lacks only the inverter code")
    comps = {}
    for key, label, pcodes, cn in filed_run["COMPONENTS"]:
        # 1. The same code, run on 2024, must give the filed 2024 row exactly.
        again = filed_row({c: cache.get(c, {}).get("2024") for c in pcodes}, pcodes, cn, bulk, "2024")
        if again != filed["components"][key]["years"]["2024"]:
            raise SystemExit(f"{key}: the addendum code no longer reproduces the filed 2024 row")
        for c in pcodes:
            if api.production("2024", c).get("PRODVAL") != cache.get(c, {}).get("2024"):
                raise SystemExit(f"{c}: DS-059358 no longer gives the 2024 value the filed run used")
        # 2. The same code on 2025, with 2025 sold production from DS-059367.
        prod25 = {c: api.production("2025", c).get("PRODVAL") for c in pcodes}
        row = filed_row(prod25, pcodes, cn, bulk, "2025")
        s25, m25 = row["china_share_of_supply"], row["china_share_of_imports"]
        ratio = s25 / m25 if s25 is not None else None
        # 3. Second extraction: the annual dataset of November 2026, same boundary.
        a_imp = api.extra(cn, "2025", "1") / 1e6
        a_cn = api.get(cn, "2025", "1", "CN") / 1e6
        a_exp = api.extra(cn, "2025", "2") / 1e6
        a_sup = row["production_meur"] + a_imp - a_exp
        f24 = filed["components"][key]["years"]["2024"]
        comps[key] = {
            "label": LABELS[key], "prodcom": pcodes, "cn8": [c for c in cn if c != "85044088"],
            "filed_2024": f24, "year_2025": row,
            "ratio_2024": f24["china_share_of_supply"] / f24["china_share_of_imports"], "ratio_2025": ratio,
            "reading_2025": filed_run["ratio_reading"](ratio), "band_2024": filed_band(f24["china_share_of_supply"]),
            "band_2025": filed_band(s25) if s25 is not None else None,
            "production_flags_2025": {c: flag(api.production("2025", c)) for c in pcodes if c in api.d["production"]["2025"]},
            "second_extraction_2025": {"imports_meur": a_imp, "imports_from_china_meur": a_cn, "exports_meur": a_exp,
                                       "share_of_supply": a_cn / a_sup if (a_sup > 0 and s25 is not None) else None},
            "sensitivity_2025": sensitivity(row)["combined_excluding_scope"] if s25 is not None else None,
        }
    formed = {k: c for k, c in comps.items() if c["year_2025"]["china_share_of_supply"] is not None}
    inv = comps["inverters"]["year_2025"]
    successor = api.d["not_filed_code_2025"]
    bands = {name: {y: pair_share(api, bulk, pc, cn, y) for y in ("2024", "2025")} for name, pc, cn in SIZE_BANDS}
    steel = {name: {y: pair_share(api, bulk, pc, cn, y) for y in ("2024", "2025")} for name, pc, cn in STEEL_LINES}
    steel_mass = {}
    for y in ("2024", "2025"):
        cn = ["72251100", "72261100"]
        prod = sum(api.production(y, c)["PRODQNT"] for c in ("24105310", "24105410"))
        imp, icn, exp = (sum(bulk[c][y][k] for c in cn) for k in ("imports_kg", "imports_from_china_kg", "exports_kg"))
        steel_mass[y] = {"production_t": prod / 1000, "imports_t": imp / 1000, "imports_from_china_t": icn / 1000,
                         "exports_t": exp / 1000, "share_of_imports": icn / imp, "share_of_supply": icn / (prod + imp - exp)}
    cores = {y: {"imports_meur": api.extra([CORES], y, "1") / 1e6, "imports_from_china_meur": api.get([CORES], y, "1", "CN") / 1e6,
                 "exports_meur": api.extra([CORES], y, "2") / 1e6,
                 "imports_t": api.extra([CORES], y, "1", "QUANTITY_IN_100KG") / 10,
                 "imports_from_china_t": api.get([CORES], y, "1", "CN", "QUANTITY_IN_100KG") / 10}
             for y in ("2024", "2025")}
    for c in cores.values():
        c["share_of_imports"] = c["imports_from_china_meur"] / c["imports_meur"]
        c["share_of_imports_by_mass"] = c["imports_from_china_t"] / c["imports_t"]
    # Imports above 10 MVA by declaring member state (annual dataset), with sold production on the paired code.
    top = "85042300"
    states = []
    for ms, name in MEMBER_STATES.items():
        r = {"code": ms, "name": name}
        for y in ("2024", "2025"):
            p = api.production(y, "27114180", ms)
            r[y] = {"from_china_meur": api.get([top], y, "1", "CN", ms=ms) / 1e6,
                    "imports_meur": api.extra([top], y, "1", ms=ms) / 1e6,
                    "production_meur": p["PRODVAL"] / 1e6 if "PRODVAL" in p else None,
                    "production_confidential": flag(p) == "C"}
        states.append(r)
    states.sort(key=lambda r: -r["2025"]["from_china_meur"])
    eu_top = {y: {"from_china_meur": api.get([top], y, "1", "CN") / 1e6, "imports_meur": api.extra([top], y, "1") / 1e6}
              for y in ("2024", "2025")}
    for y in ("2024", "2025"):
        total = sum(r[y]["from_china_meur"] for r in states)
        if abs(total - eu_top[y]["from_china_meur"]) > 0.5:
            raise SystemExit("the member-state imports above 10 MVA no longer add up to the EU total")
    units = {y: {"from_china_units": api.get([top], y, "1", "CN", "SUPPLEMENTARY_QUANTITY"),
                 "from_china_meur": api.get([top], y, "1", "CN") / 1e6,
                 "spain_units": api.get([top], y, "1", "CN", "SUPPLEMENTARY_QUANTITY", ms="ES"),
                 "eu_made_units": api.production(y, "27114180")["PRODQNT"],
                 "eu_made_meur": api.production(y, "27114180")["PRODVAL"] / 1e6} for y in ("2024", "2025")}
    return {"date": ADDENDUM_DATE, "components": comps, "formed": sorted(formed), "inverters_2025": inv,
            "inverter_code_not_filed": successor, "size_bands": bands, "steel_by_width": steel, "steel_mass": steel_mass,
            "cores": cores, "member_states_above_10mva": states, "eu_above_10mva": eu_top, "units_above_10mva": units,
            "dataset_updates": api.d["updated"], "dataset_labels": api.d["dataset_labels"],
            "production_labels": api.d["production_labels"],
            "max_second_extraction_difference_2025": max(abs(c["second_extraction_2025"]["share_of_supply"] - c["year_2025"]["china_share_of_supply"])
                                                         for c in formed.values())}


def same_description(a, b):
    """Prodcom descriptions compared with Eurostat's typography (non-breaking spaces, <= written as a sign) set aside."""
    norm = lambda t: " ".join(t.replace(" ", " ").replace("<=", "≤").replace("≤ ", "≤").split()).replace(" ", "")
    return norm(a) == norm(b)


def meur(x):
    return f"{x:,.0f}"


def render_addendum(a):
    c = a["components"]
    tr, go, me, inv = c["transformers"], c["goes"], c["meters"], c["inverters"]
    s = lambda k, y="2025": (c[k]["year_2025"] if y == "2025" else c[k]["filed_2024"])["china_share_of_supply"]
    m = lambda k, y="2025": (c[k]["year_2025"] if y == "2025" else c[k]["filed_2024"])["china_share_of_imports"]
    formed = a["formed"]
    low_three = ("cables", "switchgear", "switchboards")
    under_half = [k for k in formed if c[k]["ratio_2025"] < 0.5]
    bands, steel, mass, cores, units = a["size_bands"], a["steel_by_width"], a["steel_mass"], a["cores"], a["units_above_10mva"]
    states = {r["code"]: r for r in a["member_states_above_10mva"]}
    succ = a["inverter_code_not_filed"]["EU27_2020"]
    # The addendum states these in words. Stop if the numbers no longer support the sentences.
    checks = [
        (formed == sorted(k for k in c if k != "inverters"), "a 2025 supply share is formed for a set of components other than the six"),
        (all(s(k) > s(k, "2024") for k in formed), "China's supply share no longer rose in every formed component"),
        ((tr["band_2024"], tr["band_2025"]) == ("low (under 10%)", "material (10% to 25%)"), "the transformer band change has changed"),
        ((go["band_2024"], go["band_2025"]) == ("material (10% to 25%)", "high (25% to 50%)"), "the electrical-steel band change has changed"),
        ((me["band_2024"], me["band_2025"]) == ("material (10% to 25%)", "high (25% to 50%)") and s("meters") < 0.26, "the meter band change has changed"),
        (all(c[k]["band_2025"] == "low (under 10%)" for k in low_three), "cables, switchgear or switchboards left the low band"),
        (sorted(under_half) == sorted(["transformers", "cables", "switchgear", "switchboards", "meters"])
         and go["reading_2025"] == "the import share partly overstates it", "the 2025 readings have changed"),
        (inv["year_2025"]["production_missing_codes"] == ["27904155"] and inv["year_2025"]["apparent_supply_meur"] < 0, "the inverter row no longer gives a negative total"),
        (a["max_second_extraction_difference_2025"] < 0.002, "the second extraction differs by more than 0.2 points"),
        (max(states, key=lambda k: states[k]["2025"]["from_china_meur"]) == "ES"
         and round(states["ES"]["2024"]["from_china_meur"], 1) == 63.6 and round(states["ES"]["2025"]["from_china_meur"], 1) == 118.2,
         "Spain's imports from China above 10 MVA have changed"),
        (all(units[y]["from_china_units"] > 5 * units[y]["eu_made_units"] and
             units[y]["from_china_meur"] / units[y]["from_china_units"] < 0.05 * units[y]["eu_made_meur"] / units[y]["eu_made_units"]
             for y in units),
         "the customs unit counts above 10 MVA no longer read as stated"),
        (bands["Above 650 kVA, up to 10 MVA"]["2025"]["share_of_supply"] == max(b["2025"]["share_of_supply"] for b in bands.values()),
         "the middle size band no longer has the highest supply share"),
        (steel["Under 600 mm wide"]["2025"]["exports_meur"] > steel["Under 600 mm wide"]["2025"]["imports_meur"], "narrow steel is no longer net exported"),
        ([bands[n]["2024"]["flags"] for n, _, _ in SIZE_BANDS] == [["R"], ["R"], ["R"]]
         and [bands[n]["2025"]["flags"] for n, _, _ in SIZE_BANDS] == [["E"], ["E"], []], "the transformer production flags have changed"),
        (bands["Above 10 MVA"]["2025"]["production_meur"] > 0.5 * tr["year_2025"]["production_meur"], "most EU transformer output is no longer above 10 MVA"),
        (all(same_description(a["production_labels"]["DS-059358"][p], a["production_labels"]["DS-059367"][p])
             for k in formed for p in c[k]["prodcom"]), "a filed production code changed its description in DS-059367"),
        (me["sensitivity_2025"]["exposure_bands"] == ["10% to below 25%", "25% to below 50%"], "the meter sensitivity range no longer covers both bands"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("grid-exposure addendum no longer matches the data: " + message)

    def rng(pair):
        """The range Eurostat's rounding base allows; 'not rounded' where no base is published."""
        if not pair["rounding_base_meur"]:
            return "not rounded"
        lo, hi = pair["rounding_range"]
        if hi is None or hi > 1:
            return f"{pct(lo)} or more"
        return f"{pct(lo)}, within 0.1 points" if pct(lo) == pct(hi) else f"{pct(lo)} to {pct(hi)}"

    main_rows = [row(x["label"], [pct(x["filed_2024"]["china_share_of_imports"]), pct(x["year_2025"]["china_share_of_imports"]),
                                  pct(x["filed_2024"]["china_share_of_supply"]), pct(x["year_2025"]["china_share_of_supply"]) or "none",
                                  f'{x["ratio_2025"]:.2f}' if x["ratio_2025"] is not None else "none",
                                  reading(x["ratio_2025"]) if x["ratio_2025"] is not None else "none",
                                  x["band_2024"].split(" (")[0], (x["band_2025"] or "none").split(" (")[0]]) for x in c.values()]
    input_rows = []
    for k, x in c.items():
        y = x["year_2025"]
        flags = ", ".join(sorted(set(v for v in x["production_flags_2025"].values() if v))) or "none"
        input_rows.append(row(x["label"], [
            meur(y["production_meur"]) if not y["production_missing_codes"] else "not published under the filed code",
            flags if not y["production_missing_codes"] else "", meur(y["imports_meur"]), meur(y["imports_from_china_meur"]),
            meur(y["exports_meur"]), meur(y["apparent_supply_meur"]),
            pct(x["second_extraction_2025"]["share_of_supply"]) or "none"]))
    sens_rows = [row(c[k]["label"], [" to ".join(pct(v) for v in c[k]["sensitivity_2025"]["range"]),
                                     ", ".join(c[k]["sensitivity_2025"]["exposure_bands"])]) for k in c if k in formed]
    band_rows = [row(name, [", ".join(pc), ", ".join(cn), pct(bands[name]["2024"]["share_of_imports"]),
                            pct(bands[name]["2024"]["share_of_supply"]), rng(bands[name]["2024"]),
                            pct(bands[name]["2025"]["share_of_imports"]), pct(bands[name]["2025"]["share_of_supply"]),
                            meur(bands[name]["2025"]["production_meur"])]) for name, pc, cn in SIZE_BANDS]
    shown = [r for r in a["member_states_above_10mva"] if r["2025"]["from_china_meur"] >= 5]
    rest = [r for r in a["member_states_above_10mva"] if r["2025"]["from_china_meur"] < 5]

    def prod_cell(r, y):
        p = r[y]
        return "confidential" if p["production_confidential"] else ("none" if not p["production_meur"] else meur(p["production_meur"]))

    ms_rows = [row(r["name"], [f'{r["2024"]["from_china_meur"]:,.1f}', f'{r["2025"]["from_china_meur"]:,.1f}',
                               f'{r["2025"]["imports_meur"]:,.1f}', pct(r["2025"]["from_china_meur"] / r["2025"]["imports_meur"], 0)
                               if r["2025"]["imports_meur"] > 0 else "", prod_cell(r, "2024"), prod_cell(r, "2025")]) for r in shown]
    rest_cn = {y: sum(r[y]["from_china_meur"] for r in rest) for y in ("2024", "2025")}
    rest_imp = sum(r["2025"]["imports_meur"] for r in rest)
    ms_rows.append(row(f"Other {len(rest)} member states", [f'{rest_cn["2024"]:,.1f}', f'{rest_cn["2025"]:,.1f}', f"{rest_imp:,.1f}",
                                                           pct(rest_cn["2025"] / rest_imp, 0), "", ""]))
    eu = a["eu_above_10mva"]
    ms_rows.append(row("EU27", [f'{eu["2024"]["from_china_meur"]:,.1f}', f'{eu["2025"]["from_china_meur"]:,.1f}',
                                f'{eu["2025"]["imports_meur"]:,.1f}', pct(eu["2025"]["from_china_meur"] / eu["2025"]["imports_meur"], 0),
                                meur(bands["Above 10 MVA"]["2024"]["production_meur"]), meur(bands["Above 10 MVA"]["2025"]["production_meur"])]))
    steel_rows = [row(name, [", ".join(pc), ", ".join(cn), pct(steel[name]["2024"]["share_of_imports"]), pct(steel[name]["2024"]["share_of_supply"]),
                             rng(steel[name]["2024"]), pct(steel[name]["2025"]["share_of_imports"]),
                             pct(steel[name]["2025"]["share_of_supply"]), rng(steel[name]["2025"])]) for name, pc, cn in STEEL_LINES]
    steel_rows.append(row("Both lines, by mass", ["24105310, 24105410", "72251100, 72261100", pct(mass["2024"]["share_of_imports"]), pct(mass["2024"]["share_of_supply"]),
                                                  "", pct(mass["2025"]["share_of_imports"]), pct(mass["2025"]["share_of_supply"]), ""]))
    core_rows = [row(y, [f'{cores[y]["imports_meur"]:,.1f}', f'{cores[y]["imports_from_china_meur"]:,.1f}', pct(cores[y]["share_of_imports"]),
                         f'{cores[y]["imports_t"]:,.0f}', f'{cores[y]["imports_from_china_t"]:,.0f}', pct(cores[y]["share_of_imports_by_mass"]),
                         f'{cores[y]["exports_meur"]:,.1f}']) for y in ("2024", "2025")]
    es, it, de = states["ES"], states["IT"], states["DE"]
    narrow = steel["Under 600 mm wide"]
    values = {
        "date": ADDENDUM_DATE, "prodcom_updated": "27 November 2026", "comext_updated": "13 November 2026",
        "tr_m24": pct(m("transformers", "2024")), "tr_s24": pct(s("transformers", "2024")), "tr_m25": pct(m("transformers")), "tr_s25": pct(s("transformers")),
        "go_m24": pct(m("goes", "2024")), "go_s24": pct(s("goes", "2024")), "go_m25": pct(m("goes")), "go_s25": pct(s("goes")),
        "go_r24": f'{go["ratio_2024"]:.2f}', "go_r25": f'{go["ratio_2025"]:.2f}',
        "me_s24": pct(s("meters", "2024")), "me_s25": pct(s("meters")),
        "ca_s25": pct(s("cables")), "sg_s25": pct(s("switchgear")), "sb_s25": pct(s("switchboards")),
        "main_rows": "\n".join(main_rows), "input_rows": "\n".join(input_rows), "sens_rows": "\n".join(sens_rows),
        "max_diff": f'{100 * a["max_second_extraction_difference_2025"]:.2f}',
        "tr_prod24": meur(c["transformers"]["filed_2024"]["production_meur"]), "tr_prod25": meur(c["transformers"]["year_2025"]["production_meur"]),
        "top_prod25": meur(bands["Above 10 MVA"]["2025"]["production_meur"]),
        "inv_imp": meur(inv["year_2025"]["imports_meur"]), "inv_exp": meur(inv["year_2025"]["exports_meur"]),
        "inv_sup": meur(-inv["year_2025"]["apparent_supply_meur"]),
        "inv_m24": pct(m("inverters", "2024")), "inv_m25": pct(m("inverters")),
        "succ_label": escape(a["inverter_code_not_filed"]["label"]), "succ_val": f'{succ["PRODVAL"] / 1e9:.1f}', "succ_base": f'{succ["PVALBASE"] / 1e9:.1f}',
        "band_rows": "\n".join(band_rows),
        "mid_s25": pct(bands["Above 650 kVA, up to 10 MVA"]["2025"]["share_of_supply"]),
        "top_s24": pct(bands["Above 10 MVA"]["2024"]["share_of_supply"]), "top_s25": pct(bands["Above 10 MVA"]["2025"]["share_of_supply"]),
        "top_range24": rng(bands["Above 10 MVA"]["2024"]),
        "top_m25": pct(bands["Above 10 MVA"]["2025"]["share_of_imports"]),
        "u_cn25": f'{units["2025"]["from_china_units"]:,}', "u_cn24": f'{units["2024"]["from_china_units"]:,}',
        "uv25": f'{units["2025"]["from_china_meur"] * 1e6 / units["2025"]["from_china_units"]:,.0f}',
        "uv24": f'{units["2024"]["from_china_meur"] * 1e6 / units["2024"]["from_china_units"]:,.0f}',
        "u_eu25": f'{units["2025"]["eu_made_units"]:,}',
        "uv_eu25": f'{units["2025"]["eu_made_meur"] / units["2025"]["eu_made_units"]:,.2f}',
        "u_es25": f'{units["2025"]["spain_units"]:,}',
        "ms_rows": "\n".join(ms_rows),
        "es24": f'{es["2024"]["from_china_meur"]:,.1f}', "es25": f'{es["2025"]["from_china_meur"]:,.1f}',
        "it24": f'{it["2024"]["from_china_meur"]:,.1f}', "it25": f'{it["2025"]["from_china_meur"]:,.1f}',
        "de24": f'{de["2024"]["from_china_meur"]:,.1f}', "de25": f'{de["2025"]["from_china_meur"]:,.1f}',
        "es_prod25": meur(es["2025"]["production_meur"]),
        "steel_rows": "\n".join(steel_rows),
        "nar_imp25": meur(narrow["2025"]["imports_meur"]), "nar_exp25": meur(narrow["2025"]["exports_meur"]),
        "core_rows": "\n".join(core_rows),
        "n_under_half": {5: "five"}.get(len(under_half), str(len(under_half))),
        "sources": "\n".join(f'  <li id="source-{k}"><a href="{escape(url, quote=True)}">{escape(label)}</a></li>'
                             for k, (label, url) in ADDENDUM_SOURCES.items()),
    }
    return Template((HERE / "addendum_2025.html.in").read_text(encoding="utf-8")).substitute(values)


NAV_ANCHOR = '  <a href="#sources">Sources</a>\n'
NOTE_ANCHOR = "No supply share can be formed for 2025 until the production statistics are published.</p>\n"
SECTION_ANCHOR = '<h2 id="sources">Sources and downloads</h2>\n'
DECK_ANCHOR = ("The difference between the two measures is the part of supply that the EU imports at all.</p>\n")
STEEL_ANCHOR = ("makes the total too small and the share too large. <a href=\"#source-safeguard\">Commission Implementing "
                "Regulation (EU) 2026/2133.</a></p>\n")
CORRECTION_DECK = ('<p class="note"><span class="conf snapshot">Correction, 13 December 2026</span> Both shares above are '
                   'by value and for liquid-dielectric transformers only (34.2% and 9.1%). The two measures are linked by a '
                   'ratio, not a difference: the supply share is the import share multiplied by the part of supply that '
                   'is imported from outside the EU, 0.27 in 2024. The sentence above is kept as written on 25 November 2026.</p>')
CORRECTION_STEEL = ('<p class="note"><span class="conf snapshot">Correction, 13 December 2026</span> Imports that are shipped '
                    'out again cancel in apparent supply, because they are counted once in imports and once in exports; '
                    'they raise China\'s share only through the gross imports from China in the numerator. Exports drawn '
                    'from stocks make the total too small and the share too large. The paragraph above is kept as written '
                    'on 25 November 2026.</p>')


def block(text):
    return f"{OPEN}\n{text.rstrip()}\n{CLOSE}\n"


def strip_blocks(page):
    out, rest = [], page
    while OPEN in rest:
        before, _, after = rest.partition(OPEN + "\n")
        _, _, rest = after.partition(CLOSE + "\n")
        out.append(before)
    return "".join(out) + rest


def with_addendum(filed_page, addendum_html):
    """Insert the three dated blocks into the filed page; every filed byte stays where it was."""
    for anchor in (NAV_ANCHOR, NOTE_ANCHOR, SECTION_ANCHOR, DECK_ANCHOR, STEEL_ANCHOR):
        if filed_page.count(anchor) != 1:
            raise SystemExit("an anchor for the addendum is missing from the filed page or occurs twice")
    nav = '  <a href="#addendum-2025">Addendum of 13 December 2026</a>'
    note = ('<p class="note"><span class="conf snapshot">Note of 13 December 2026</span> Eurostat has since published sold '
            'production for 2025. The 2025 supply shares, computed by the filed method, are in the '
            '<a href="#addendum-2025">addendum</a>. The sentence above is kept as written on 25 November 2026.</p>')
    page = filed_page.replace(NAV_ANCHOR, block(nav) + NAV_ANCHOR)
    page = page.replace(NOTE_ANCHOR, NOTE_ANCHOR + block(note))
    page = page.replace(DECK_ANCHOR, DECK_ANCHOR + block(CORRECTION_DECK))
    page = page.replace(STEEL_ANCHOR, STEEL_ANCHOR + block(CORRECTION_STEEL))
    page = page.replace(SECTION_ANCHOR, block(addendum_html) + SECTION_ANCHOR)
    if strip_blocks(page) != filed_page:
        raise SystemExit("removing the addendum does not give back the filed page")
    return page


def build_page(results, addendum):
    filed_page = render(results)
    if hashlib.sha256(filed_page.encode("utf-8")).hexdigest() != FILED_RENDER_SHA256:
        raise SystemExit("the paper of 25 November 2026 no longer renders byte for byte as filed; the addendum is not added")
    page = with_addendum(filed_page, render_addendum(addendum))
    if "${" in page:
        raise SystemExit("an unfilled placeholder is left on the page")
    return page


def main():
    results = evaluate()
    data = {"title": TITLE, "deck": DECK, "version": VERSION,
            "filed": "eu-grid-supply/PREREGISTRATION.md, 21 September 2026; results in grid-trade.html sections 4.6b and 4.6c",
            "added_after_filing": ["decomposition into import penetration", "product-correspondence check", "sensitivity ranges"],
            "sources": {k: {"title": t, "url": u} for k, (t, u) in SOURCES.items()}, "results": results}
    addendum = evaluate_addendum()
    page = build_page(results, addendum)
    (ROOT / "out" / "grid_exposure.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (ADDENDUM / "results.json").write_text(json.dumps(
        {"title": "Addendum of 13 December 2026: the filed measure on 2025 data", "date": ADDENDUM_DATE,
         "filed_page_sha256": FILED_RENDER_SHA256,
         "sources": {k: {"title": t, "url": u} for k, (t, u) in ADDENDUM_SOURCES.items()}, "results": addendum},
        ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "grid-exposure.html").write_text(page, encoding="utf-8", newline="\n")
    t = results["components"]["transformers"]
    t25 = addendum["components"]["transformers"]["year_2025"]
    print("wrote grid-exposure.html, out/grid_exposure.json and eu-grid-supply/addendum_2025/results.json: "
          "transformers %s of imports, %s of supply (2024, filed); %s and %s (2025, addendum)"
          % (pct(t["share_of_imports"]), pct(t["share_of_supply"]), pct(t25["china_share_of_imports"]), pct(t25["china_share_of_supply"])))


if __name__ == "__main__":
    main()
