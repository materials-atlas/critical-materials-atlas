"""Build the static gallium study and its evidence JSON.

Inputs, all in this folder (no network access):
  evidence_inputs.json      USGS tables and quotations, the Chinese export-control texts, and the US Census and
                            Eurostat records for the gallium tariff lines, transcribed and checked 29 Nov 2026;
  data/europe_records.json  the European plant register, technical parameters, customs-line texts and quotations,
                            transcribed 13 Dec 2026;
  data/eu_monthly_origin.csv, data/eu_monthly_member.csv, data/eu_monthly_exports.csv, data/eu_annual.json,
  data/related_lines.json, data/prodcom.json, data/names.json
                            Eurostat Comext and PRODCOM tables written by pull_gallium_tables.py;
  article.html.in           the page text;
  out/gallium_trade.json    trade by value for the HS 811292 basket, written by an earlier extract and left unchanged.
Run from the repository root:
    python gallium-chain/record_gallium.py
"""
from __future__ import annotations

from collections import defaultdict
import csv
from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
INPUTS = HERE / "evidence_inputs.json"
RECORDS = DATA / "europe_records.json"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "gallium_trade.json"
OUT = HERE / "out" / "gallium_chain.json"
ARTICLE = HERE / "gallium-chain.html"

DATE, DATE_TEXT = "2026-12-13", "13 December 2026"
TITLE = "China recovers almost all primary gallium; the EU and the United States buy it from different places"
DECK = ("China produced 99% of low-purity primary gallium in 2024, mostly at its alumina refineries, which made 60% of all alumina. "
        "By weight, China supplied 77% of the gallium the EU imported that year and 8% of what the United States imported, "
        "most of which was recorded as coming from Canada, Germany and Japan.")
YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
PRIMARY_2024 = ("China", "Japan", "Russia", "South Korea")   # primary producers for 2024 in the 2026 summary, plus South Korea from the 2025 one
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
SHORT = {"RU": "Russia", "US": "United States", "KR": "South Korea", "GB": "United Kingdom", "CH": "Switzerland", "DE": "Germany",
         "FR": "France", "VN": "Viet Nam", "ZA": "South Africa", "IL": "Israel", "BE": "Belgium", "IT": "Italy", "TR": "Türkiye"}
LABELS = {"usgs_de_2024": "USGS 2024, Germany", "usgs_be_2024": "USGS 2024, Belgium", "usgs_sk_2024": "USGS 2024, Slovakia",
          "mcs2026_gallium": "USGS 2026, gallium", "myb2023_gallium": "USGS 2023, gallium tables", "metlen_2025": "METLEN, 16 January 2025",
          "metlen_2026": "METLEN, 5 October 2026", "crma_2025": "Commission, 25 March 2025", "crma_2026": "Commission, 9 October 2026",
          "cmk_refining": "CMK, refining", "cmk_recycling": "CMK, recycling", "fcm": "Freiberger Compound Materials",
          "mcs2026_bauxite": "USGS 2026, bauxite and alumina", "myb2022_gallium": "USGS Minerals Yearbook 2022, gallium",
          "ciaaw": "CIAAW, atomic weights", "ec_crm_2023": "Commission, critical raw materials study 2023"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def tonnes(kg, places=1):
    return f"{kg / 1000:,.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def listing(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def name(code, names):
    if code in SHORT:
        return SHORT[code]
    return names.get(code, code).split(" (")[0]


def pp_earlier(inputs):
    return inputs["primary_production"]["earlier_estimates"]


# ---------------------------------------------------------------- Europe's records

def evaluate_europe(rec, eu_annual, monthly, members, exports_m, related, prodcom, names):
    last = max(r["month"] for r in monthly)
    partial = last[:4]
    periods = list(YEARS) + [partial]
    imp = {p: defaultdict(lambda: [0, 0]) for p in periods}
    for r in monthly:
        imp[r["month"][:4]][r["origin"]][0] += int(r["kg"])
        imp[r["month"][:4]][r["origin"]][1] += int(r["eur"])
    for y in YEARS:   # the monthly records must add up to Eurostat's annual figures
        a = eu_annual["years"][y]["imports_extra_eu"]
        if sum(v[0] for v in imp[y].values()) != a["kg"] or abs(sum(v[1] for v in imp[y].values()) - a["eur"]) > 5:
            raise SystemExit(f"gallium {y}: monthly EU imports do not add up to the annual figure")
    eu = {}
    for p in periods:
        by = imp[p]
        kg, eur = sum(v[0] for v in by.values()), sum(v[1] for v in by.values())
        cn = by.get("CN", [0, 0])
        okg, oeur = kg - cn[0], eur - cn[1]
        others = sorted(((c, v[0]) for c, v in by.items() if c != "CN"), key=lambda kv: -kv[1])[:3]
        eu[p] = {"kg": kg, "eur": eur, "china_kg": cn[0], "china_eur": cn[1], "china_share": cn[0] / kg, "uv": eur / kg,
                 "uv_china": cn[1] / cn[0], "other_kg": okg, "uv_other": oeur / okg if okg else None, "top_other": others}
    ex = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in exports_m:
        ex[r["month"][:4]][r["destination"]][0] += int(r["kg"])
        ex[r["month"][:4]][r["destination"]][1] += int(r["eur"])
    for y in YEARS:
        if sum(v[0] for v in ex[y].values()) != eu_annual["years"][y]["exports_extra_eu"]["kg"]:
            raise SystemExit(f"gallium {y}: monthly EU exports do not add up to the annual figure")
    for p in periods:
        eu[p]["exports_kg"] = sum(v[0] for v in ex[p].values())
        eu[p]["exports_top"] = sorted(((c, v[0]) for c, v in ex[p].items()), key=lambda kv: -kv[1])[:3]
        eu[p]["exports_china_kg"] = ex[p].get("CN", [0, 0])[0]
    # member states
    mem = defaultdict(lambda: [0, 0])
    for r in members:
        k = (r["month"][:4], r["importer"])
        mem[k][0] += int(r["kg"])
        if r["origin"] == "CN":
            mem[k][1] += int(r["kg"])
    for p in periods:
        if sum(v[0] for (y, _), v in mem.items() if y == p) != eu[p]["kg"]:
            raise SystemExit(f"gallium {p}: member-state imports do not add up to the EU total")
    shown = sorted({m for (y, m), v in mem.items() if v[0] >= 1000}, key=lambda m: -sum(v[0] for (y, mm), v in mem.items() if mm == m))
    member = {m: {p: {"kg": mem[(p, m)][0], "china_kg": mem[(p, m)][1]} for p in periods} for m in shown}
    exporters_22 = eu_annual["years"]["2022"]["members"]
    de_export_share_22 = exporters_22["DE"]["exports_kg"] / eu_annual["years"]["2022"]["exports_extra_eu"]["kg"]
    # quarters
    q = defaultdict(lambda: [0, 0])
    for r in monthly:
        key = f'{r["month"][:4]} Q{(int(r["month"][5:7]) - 1) // 3 + 1}'
        q[key][0] += int(r["kg"])
        if r["origin"] == "CN":
            q[key][1] += int(r["kg"])
    mo = defaultdict(int)
    for r in monthly:
        if r["origin"] == "CN":
            mo[r["month"]] += int(r["kg"])
    aug_dec_23 = sum(mo[f"2023-{m:02d}"] for m in range(8, 13))
    jan_jun_23 = sum(mo[f"2023-{m:02d}"] for m in range(1, 7))
    # related lines and PRODCOM
    rel_year = YEARS[-1]
    rel = {code: related[code]["years"][rel_year] for code in related}
    de73, de79 = prodcom["24453073"].get("DE", {}), prodcom["24453079"].get("DE", {})
    dup = [y for y in sorted(de73) if de73[y].get("PRODQNT") and de73[y].get("PRODQNT") == de79.get(y, {}).get("PRODQNT")
           and de73[y].get("PRODVAL") == de79.get(y, {}).get("PRODVAL")]
    p25 = de73.get(rel_year, {})
    eu27_73 = prodcom["24453073"].get("EU27_2020", {})
    published_73 = [y for y in sorted(eu27_73) if eu27_73[y].get("PRODQNT")]
    # parameters and Modelled bounds
    m = rec["metlen"]
    metlen_gpt = m["gallium_capacity_t"] * 1e6 / m["alumina_capacity_after_t"]
    aw = rec["atomic_weights"]
    gaas_share = aw["Ga"] / (aw["Ga"] + aw["As"])
    lo, hi = rec["ndfeb_doping_share"]
    mag_cn_kg = rel["85051110"]["china_kg"]
    waf_kg = rel["38180090"]["imports_kg"]
    plants = {p["operator"]: p for p in rec["plants"]}
    return {"periods": periods, "partial": partial, "last_month": last, "eu": eu, "member": member,
            "de_export_share_2022": de_export_share_22, "quarters": dict(sorted(q.items())),
            "china_kg_aug_dec_2023": aug_dec_23, "china_kg_jan_jun_2023": jan_jun_23,
            "related_year": rel_year, "related": rel, "prodcom_duplicate_years": dup, "prodcom_published_years_gallium": published_73,
            "prodcom_de_2025": {"kg": p25.get("PRODQNT"), "eur": p25.get("PRODVAL"), "flag": p25.get("PQNTFLAG"),
                                "eur_per_kg": p25["PRODVAL"] / p25["PRODQNT"] if p25.get("PRODQNT") else None},
            "metlen_g_per_t_alumina": metlen_gpt, "metlen_vs_eu_imports_2025": m["gallium_capacity_t"] * 1000 / eu["2025"]["kg"],
            "gaas_gallium_share": gaas_share,
            "modelled_magnets": {"china_magnets_kg": mag_cn_kg, "gallium_low_kg": mag_cn_kg * lo, "gallium_high_kg": mag_cn_kg * hi,
                                 "assumption": "every tonne of CN 8505 11 10 imported from China is gallium-doped NdFeB; doping 0.15% to 0.45% of magnet weight"},
            "modelled_wafers": {"imports_kg": waf_kg, "gallium_if_all_gaas_kg": waf_kg * gaas_share,
                                "assumption": "every tonne of CN 3818 00 90 imported is gallium arsenide"},
            "plants_count": len(plants)}


def chart_quarters(quarters):
    """Stacked bars by quarter: China origin and other origins, with three dated marks."""
    keys = list(quarters)
    left, top, height, step, bar = 40, 14, 170, 16.5, 12
    vmax = max(v[0] for v in quarters.values())
    scale = height / (vmax * 1.08)
    base = top + height
    width = left + step * len(keys) + 10
    body = [f'<line x1="{left}" x2="{width - 6:.0f}" y1="{base}" y2="{base}" stroke="{GREY}"/>']
    for t in (5, 10, 15):
        y = base - t * 1000 * scale
        body.append(f'<line x1="{left}" x2="{width - 6:.0f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{RULE}"/>'
                    f'<text x="{left - 4}" y="{y + 4:.1f}" fill="{INK}" text-anchor="end">{t}</text>')
    marks = {"2023 Q3": "Licensing", "2024 Q4": "No. 46", "2025 Q4": "Suspension"}
    for i, k in enumerate(keys):
        total, cn = quarters[k]
        x = left + 4 + i * step
        hc, ho = cn * scale, (total - cn) * scale
        tip = f"{k}: {tonnes(total)} t, of which China {tonnes(cn)} t"
        body.append(f'<rect x="{x:.1f}" y="{base - hc:.1f}" width="{bar}" height="{hc:.1f}" fill="{NAVY}"><title>{escape(tip)}</title></rect>')
        body.append(f'<rect x="{x:.1f}" y="{base - hc - ho:.1f}" width="{bar}" height="{ho:.1f}" fill="{TEAL}"><title>{escape(tip)}</title></rect>')
        if total >= 8000:
            body.append(f'<text x="{x + bar / 2:.1f}" y="{base - hc - ho - 3:.1f}" fill="{INK}" text-anchor="middle" font-size="9">{tonnes(total)}</text>')
        if k.endswith("Q1"):
            body.append(f'<text x="{x + bar / 2:.1f}" y="{base + 14}" fill="{INK}" text-anchor="middle">{k[:4]}</text>')
        if k in marks:
            mx = x + bar + 2
            body.append(f'<line x1="{mx:.1f}" x2="{mx:.1f}" y1="{top}" y2="{base}" stroke="{AMBER}" stroke-dasharray="3 3"/>'
                        f'<text x="{mx + 2:.1f}" y="{top + 2 + 11 * list(marks).index(k)}" fill="{INK}" font-size="10">{marks[k]}</text>')
    body.append(f'<text x="{left - 4}" y="{top - 2}" fill="{INK}" text-anchor="end" font-size="10">t</text>')
    legend_y = base + 30
    body.append(f'<rect x="{left}" y="{legend_y - 9}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{legend_y}" fill="{INK}">China</text>'
                f'<rect x="{left + 70}" y="{legend_y - 9}" width="10" height="10" fill="{TEAL}"/><text x="{left + 84}" y="{legend_y}" fill="{INK}">Other origins</text>')
    return (f'<svg class="wide" viewBox="0 0 {width:.0f} {legend_y + 8}" role="img" aria-label="EU gallium imports by quarter, China and other origins" '
            f'style="{FONT};font-size:11px">' + "".join(body) + "</svg>")


# ---------------------------------------------------------------- evaluation

def evaluate(inputs, rec, eu_annual, monthly, members, exports_m, related, prodcom, names):
    pp = inputs["primary_production"]["years"]
    production = {}
    for year in YEARS:
        r = pp[year]
        total = sum(r["rows"].values())
        if abs(total / r["world"] - 1) > 0.015:
            raise SystemExit(f"gallium {year}: the country rows do not add to the published world total")
        production[year] = {"china": r["rows"]["China"], "world": r["world"], "china_share": r["rows"]["China"] / total,
                            "outside_china": total - r["rows"]["China"]}
    revisions = {y: {"earlier_china": r["china"], "later_china": r["later"]["china"], "earlier_share": r["china"] / r["world"],
                     "later_share": r["later"]["china"] / r["later"]["world"], "earlier_source": r["source"], "later_source": r["later"]["source"]}
                 for y, r in pp_earlier(inputs).items()}
    cap = inputs["capacity"]
    capacity = {"china_share_2025": cap["2025"]["rows"]["China"] / cap["2025"]["world"], "world_2025": cap["2025"]["world"],
                "china_2025": cap["2025"]["rows"]["China"], "china_share_2023": cap["2023"]["rows"]["China"] / cap["2023"]["world"],
                "use_2025": production["2025"]["world"] / cap["2025"]["world"], "china_use_2025": production["2025"]["china"] / cap["2025"]["rows"]["China"]}

    al = inputs["alumina"]
    alumina = {"china_share_2024": al["china_2024"] / al["world_2024"], "outside_china_share_2024": 1 - al["china_2024"] / al["world_2024"],
               "china_growth_2019_2024": al["china_2024"] / al["china_2019"] - 1,
               "ga_growth_2019_2024": production["2024"]["china"] / production["2019"]["china"],
               "g_per_t_2019": production["2019"]["china"] * 1000 / (al["china_2019"] * 1000),
               "g_per_t_2024": production["2024"]["china"] * 1000 / (al["china_2024"] * 1000),
               "ga_outside_china_share_2024": production["2024"]["outside_china"] / sum(pp["2024"]["rows"].values())}
    contained_t = al["world_bauxite_2024_kt"] * 1000 * al["gallium_in_bauxite_ppm"] / 1e6
    modelled = {"contained_t": contained_t, "recovered_share": production["2024"]["world"] / 1000 / contained_t}

    rc = inputs["refined_and_consumption"]
    refined = {"share_of_low_purity_same_edition": rc["high_purity_refined_2024_kg"] / pp_earlier(inputs)["2024"]["world"],
               "china_consumption_share_2022": rc["china_consumption_2022_kg"] / rc["world_consumption_2022_kg"]}

    us = inputs["us_census"]["years"]
    us_r = {}
    for year in list(YEARS) + ["2026"]:
        r = us[year]
        by = r["by_country_kg"]
        primary = sum(by.get(c, 0) for c in PRIMARY_2024)
        us_r[year] = {"kg": r["kg"], "usd": r["usd"], "unit_value": r["usd"] / r["kg"], "china_share": by.get("China", 0) / r["kg"],
                      "top": sorted(by.items(), key=lambda kv: -kv[1])[:3], "months": r["months"],
                      "share_from_non_primary_producers": 1 - primary / r["kg"]}
    us24 = us["2024"]["by_country_kg"]
    us_r["2024"]["shares"] = {c: v / us["2024"]["kg"] for c, v in us24.items()}
    period = ("2021", "2022", "2023", "2024")
    period_total = sum(us[y]["kg"] for y in period)
    usgs_sources = inputs["usgs_us"]["import_sources_2021_2024"]
    reproduced = {c: sum(us[y]["by_country_kg"].get(c, 0) for y in period) / period_total for c in usgs_sources if c != "Other"}
    monthly_us = inputs["us_census"]["china_monthly_kg"]
    lull = sum(v for m, v in monthly_us.items() if "2025-04" <= m <= "2026-03")
    resumed = sum(v for m, v in monthly_us.items() if "2026-04" <= m <= "2026-08")
    early_2025 = sum(v for m, v in monthly_us.items() if "2025-01" <= m <= "2025-03")
    after_2023 = sum(v for m, v in monthly_us.items() if "2023-08" <= m <= "2023-11")
    basket = inputs["us_census"]["basket_8112_92_by_line"]["2024"]
    basket_usd = sum(v["usd"] for v in basket.values())
    basket_kg = sum(v["kg"] for v in basket.values())
    us_basket = {"gallium_value_share_2024": basket["8112921000"]["usd"] / basket_usd, "gallium_weight_share_2024": basket["8112921000"]["kg"] / basket_kg,
                 "basket_usd_2024": basket_usd}

    eu_in = inputs["eu_comext"]["years"]
    eu_r = {}
    for year in YEARS:
        r = eu_in[year]
        by = r["by_partner_kg"]
        eu_r[year] = {"kg": r["extra_eu_kg"], "eur": r["extra_eu_eur"], "china_kg": by.get("China", 0), "china_share": by.get("China", 0) / r["extra_eu_kg"],
                      "unit_value": r["extra_eu_eur"] / r["extra_eu_kg"], "top": sorted(by.items(), key=lambda kv: -kv[1])[:3]}
    eb = inputs["eu_comext"]["basket_811292_extra_eu"]["2024"]
    eu_basket = {"gallium_value_share_2024": eu_in["2024"]["extra_eu_eur"] / eb["eur"], "gallium_weight_share_2024": eu_in["2024"]["extra_eu_kg"] / eb["kg"]}

    wafers = inputs["us_census_gaas_wafers_doped"]["years"]
    wf = {y: {"usd": wafers[y]["usd"], "kg": wafers[y]["kg"], "china_usd": wafers[y]["by_country_usd"].get("China", 0),
              "top_usd": sorted(wafers[y]["by_country_usd"].items(), key=lambda kv: -kv[1])[:3]} for y in wafers}
    wf["2024"]["taiwan_value_share"] = wafers["2024"]["by_country_usd"]["Taiwan"] / wafers["2024"]["usd"]
    undoped = inputs["us_census_gaas_wafers_undoped"]["years"]
    undoped_uv_2025 = undoped["2025"]["usd"] / undoped["2025"]["kg"]

    trade = load(TRADE)
    t24 = trade["years_data"]["2024"]["811292"]
    basket_world = {"world_usd": t24["world_usd"], "leader": t24["exporters"][0]["name"], "leader_share": t24["exporters"][0]["share"],
                    "exporters": [(e["name"], e["share"]) for e in t24["exporters"][:6]]}

    europe = evaluate_europe(rec, eu_annual, monthly, members, exports_m, related, prodcom, names)
    E = europe["eu"]
    c = inputs["controls"]
    ecp = inputs["atlas_export_controls_page"]
    p, a, u, e = production, alumina, us_r, eu_r
    ptl = europe["partial"]
    mem = europe["member"]
    de25 = mem["DE"]["2025"]["kg"] / E["2025"]["kg"]
    de26 = mem["DE"][ptl]["kg"] / E[ptl]["kg"]
    rel = europe["related"]
    checks = [
        (0.985 <= p["2024"]["china_share"] < 0.995, "China's 2024 share of primary gallium no longer rounds to 99%"),
        (0.595 <= a["china_share_2024"] < 0.605, "China's 2024 share of alumina no longer rounds to 60%"),
        (0.765 <= e["2024"]["china_share"] < 0.775 and 0.765 <= e["2025"]["china_share"] < 0.775,
         "China's share of EU gallium imports in 2024 or 2025 no longer rounds to 77%"),
        (0.075 <= u["2024"]["china_share"] < 0.085, "China's share of US gallium imports in 2024 no longer rounds to 8%"),
        ([k for k, _ in u["2024"]["top"]] == ["Canada", "Germany", "Japan"] and sum(v for _, v in u["2024"]["top"]) / u["2024"]["kg"] > 0.5,
         "Canada, Germany and Japan are no longer the three largest recorded origins of US imports, with most of the tonnage"),
        (all(abs(reproduced[k] - usgs_sources[k]) < 0.01 for k in reproduced), "the Census records no longer reproduce the USGS import sources for 2021-24"),
        (abs(u["2024"]["kg"] / inputs["usgs_us"]["imports_metal"]["2024"] - 1) < 0.01, "Census 2024 gallium imports no longer match the USGS figure"),
        (us_basket["gallium_value_share_2024"] < 0.02 and eu_basket["gallium_value_share_2024"] < 0.08,
         "gallium is no longer under 2% of US, or under 8% of EU, imports of the HS 811292 basket by value"),
        (a["ga_growth_2019_2024"] > 2.4 and a["china_growth_2019_2024"] < 0.2 and 1.9 < a["g_per_t_2024"] / a["g_per_t_2019"] < 2.2,
         "China's gallium and alumina growth no longer read as the page states"),
        (0.035 < modelled["recovered_share"] < 0.045, "the modelled recovery share is no longer about 4%"),
        (a["ga_outside_china_share_2024"] < 0.015 and a["outside_china_share_2024"] > 0.39, "the contrast outside China has changed"),
        (lull < 10 and resumed > 2000 and early_2025 > 1000 and after_2023 == 0, "the US monthly record of China-origin gallium no longer reads as stated"),
        (all(wf[y]["china_usd"] == 0 for y in ("2024", "2025", "2026")) and wf["2022"]["china_usd"] > 0 and wf["2023"]["china_usd"] > 0,
         "US imports of doped GaAs wafers from China no longer read as stated"),
        (wf["2024"]["top_usd"][0][0] == "Taiwan", "Taiwan is no longer the largest origin of US doped GaAs wafer imports by value"),
        (e["2022"]["china_kg"] > e["2023"]["china_kg"] < e["2024"]["china_kg"] > e["2025"]["china_kg"],
         "the EU's imports from China no longer fall, rise and fall as described"),
        (revisions["2022"]["later_china"] < revisions["2022"]["earlier_china"] and revisions["2023"]["later_china"] > revisions["2023"]["earlier_china"]
         and revisions["2024"]["later_china"] > revisions["2024"]["earlier_china"], "the direction of the USGS revisions has changed"),
        (c["no59"]["from"] == "2026-11-28" and c["no72"]["until"] == "2026-11-27", "the suspension notices no longer join without a gap"),
        (undoped_uv_2025 < 5, "the undoped wafer line no longer has an implausible unit value"),
        (0.5 < capacity["use_2025"] < 0.56 and 0.93 < capacity["china_share_2025"] < 0.95, "the capacity figures no longer read as stated"),
        (basket_world["leader"] == "China" and 0.28 < basket_world["leader_share"] < 0.3, "the basket's leading exporter by value has changed"),
        (u["2026"]["unit_value"] > u["2025"]["unit_value"] > u["2024"]["unit_value"], "US unit values no longer rise year by year"),
        (sum(v for _, v in u["2026"]["top"]) / u["2026"]["kg"] > 0.5, "the three largest origins of US imports in 2026 no longer supply most of them"),
        (all(p[y]["china_share"] > 0.96 for y in YEARS), "China's share of primary gallium has fallen below 97% in a year the page covers"),
        (all(p[x]["china"] < p[y]["china"] for x, y in (("2022", "2023"), ("2023", "2024"), ("2024", "2025"))), "China's output no longer rose in every year from 2022 to 2025"),
        # Europe's records (added 13 December 2026)
        (all(E[y]["kg"] == e[y]["kg"] and E[y]["china_kg"] == e[y]["china_kg"] for y in YEARS),
         "the Comext tables of 13 December no longer agree with the figures transcribed on 29 November"),
        (de25 > 0.95 and de26 > 0.7, "Germany no longer takes almost all EU gallium imports"),
        (mem["NL"]["2025"]["kg"] < 100 and mem["NL"]["2022"]["kg"] > 20000, "the Netherlands' imports no longer read as stated"),
        (max(YEARS, key=lambda y: E[y]["kg"]) == "2022", "2022 is no longer the peak year of EU imports"),
        (E[ptl]["uv_other"] > 2.5 * E[ptl]["uv_china"] and 0.9 < E["2025"]["uv_other"] / E["2025"]["uv_china"] < 1.1,
         "the two price levels of 2026, or their closeness in 2025, no longer read as stated"),
        (E["2022"]["uv_other"] < E["2022"]["uv_china"] and E["2023"]["uv_other"] < E["2023"]["uv_china"] and E["2024"]["uv_other"] > E["2024"]["uv_china"],
         "the order of unit values by origin group before 2026 has changed"),
        (sum(1 for y in ("2021", "2022", "2023", "2024", "2025") if {"CA", "RU"} <= {k for k, _ in E[y]["top_other"]}) >= 4,
         "Canada and Russia are no longer the regular other origins"),
        (E["2022"]["exports_china_kg"] > 15000 and europe["de_export_share_2022"] > 0.9, "EU exports of 2022 no longer read as stated"),
        ([k for k, _ in E["2025"]["exports_top"][:2]] == ["US", "JP"], "the United States and Japan no longer lead EU exports in 2025"),
        (E[ptl]["china_share"] < 0.6, "China's share of EU imports in 2026 is no longer below 60%"),
        (europe["china_kg_aug_dec_2023"] * 5 < europe["china_kg_jan_jun_2023"], "EU imports from China after August 2023 no longer read as stated"),
        (europe["prodcom_duplicate_years"] == ["2023", "2024", "2025"] and europe["prodcom_de_2025"]["eur_per_kg"] < E["2025"]["uv"] / 2,
         "the PRODCOM figures no longer repeat across the two codes, or their value per kilogram has changed"),
        (europe["metlen_g_per_t_alumina"] > 3 * a["g_per_t_2024"], "the design ratio no longer differs from China's realised ratio"),
        (2 < europe["metlen_vs_eu_imports_2025"] < 2.5, "METLEN's capacity no longer stands at about twice EU imports"),
        (europe["modelled_magnets"]["gallium_low_kg"] > E["2025"]["china_kg"] and europe["modelled_magnets"]["gallium_low_kg"] < 10 * E["2025"]["china_kg"],
         "the magnet bound is no longer of the same order as the metal"),
        (rel["38180090"]["imports_kg"] > 0 and rel["81129221"]["imports_kg"] > 0, "a related customs line has no imports"),
        (mem.get("SK", {}).get(ptl, {}).get("kg", 0) >= 1000, "Slovakia's 2026 imports no longer reach one tonne"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("gallium page text no longer matches the data: " + message)
    return {"primary_production": production, "revisions": revisions, "capacity": capacity, "alumina": alumina,
            "modelled_recovery_2024": modelled, "refined": refined, "us_imports": us_r, "us_import_sources_reproduced_2021_2024": reproduced,
            "us_china_monthly": {"aug_nov_2023": after_2023, "jan_mar_2025": early_2025, "apr_2025_mar_2026": lull, "apr_aug_2026": resumed},
            "us_basket": us_basket, "eu_imports": eu_r, "japan_from_china_2022": rc["japan_import_share_from_china_2022"], "eu_basket": eu_basket, "us_gaas_wafers_doped": wf,
            "us_gaas_wafers_undoped_unit_value_2025": undoped_uv_2025, "basket_world_2024": basket_world,
            "export_controls_page": {"bgs_share": ecp["bgs_china_share_2021_2023"],
                                     "usgs_share_2021_2023": [p[y]["china_share"] for y in ("2021", "2022", "2023")]},
            "europe": europe, "germany_share_of_eu_imports": {"2025": de25, ptl: de26}}


# ---------------------------------------------------------------- rendering

def chart_shares(r):
    """China's share at each production stage and in each importer's records, labelled by measure."""
    rows = [
        ("Alumina output, 2024", r["alumina"]["china_share_2024"], NAVY, "USGS, production"),
        ("Primary gallium output, 2024", r["primary_production"]["2024"]["china_share"], NAVY, "USGS, production"),
        ("Primary gallium capacity, 2025", r["capacity"]["china_share_2025"], NAVY, "USGS, capacity"),
        ("Japan's gallium imports, 2022", r["japan_from_china_2022"], TEAL, "USGS estimate"),
        ("EU gallium imports, 2024", r["eu_imports"]["2024"]["china_share"], TEAL, "Eurostat, by weight"),
        ("US gallium imports, 2024", r["us_imports"]["2024"]["china_share"], TEAL, "US Census, by weight"),
        ("HS 811292 basket exports, 2024", r["basket_world_2024"]["leader_share"], GREY, "BACI, by value, not gallium alone"),
    ]
    left, plot, bar, step = 206, 260, 14, 24
    y = 8
    body = [f'<line x1="{left}" x2="{left}" y1="4" y2="{8 + step * len(rows)}" stroke="{RULE}"/>']
    for label, v, colour, basis in rows:
        w = max(v * plot, 1.0)
        rr = min(3, w / 2)
        d = f"M{left} {y}h{w - rr:.1f}a{rr} {rr} 0 0 1 {rr} {rr}v{bar - 2 * rr:.1f}a{rr} {rr} 0 0 1 -{rr} {rr}h-{w - rr:.1f}z"
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    f'<path d="{d}" fill="{colour}"><title>{escape(label)}: China {v:.0%} ({escape(basis)})</title></path>'
                    f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share by stage and in each importer\'s records" '
            f'style="{FONT};font-size:12.5px">' + "".join(body) + "</svg>")


def t_small(kg):
    return "under 0.1" if kg < 50 else tonnes(kg)


def render(inputs, rec, r, names):
    src = dict(inputs["sources"])
    src.update(rec["sources"])
    q = {k: escape(v, quote=False) for k, v in inputs["quotes"].items()}
    q.update({k: escape(v, quote=False) for k, v in rec["quotes"].items()})
    pp, rev, cap, al, mod = r["primary_production"], r["revisions"], r["capacity"], r["alumina"], r["modelled_recovery_2024"]
    us, eu, wf = r["us_imports"], r["eu_imports"], r["us_gaas_wafers_doped"]
    rc, uu, c = inputs["refined_and_consumption"], inputs["usgs_us"], inputs["controls"]
    pin = inputs["primary_production"]["years"]
    europe = r["europe"]
    E, ptl = europe["eu"], europe["partial"]
    last_m = int(europe["last_month"][5:7])
    ptl_label = f"{ptl}, January to {MONTHS[last_m - 1]}"

    prod_rows = []
    for year in YEARS:
        rows = pin[year]["rows"]
        label = year + (" (estimate)" if pin[year].get("estimate") else "")
        prod_rows.append(row(label, [tonnes(rows["China"], 0), tonnes(rows["Japan"], 0), tonnes(rows["Russia"], 0),
                                     (tonnes(rows["Ukraine"], 0) if "Ukraine" in rows else "not listed"), tonnes(pin[year]["world"], 0), pct(pp[year]["china_share"])]))
    series_rows = []
    for year in list(YEARS) + ["2026"]:
        e = E[year]
        u = us[year]
        label = year if year != "2026" else f"2026, January to {MONTHS[last_m - 1]}"
        series_rows.append(row(label, [tonnes(e["kg"]), pct(e["china_share"]), tonnes(u["kg"]), pct(u["china_share"]), f'{u["unit_value"]:,.0f}']))

    def others(top, total, skip="China"):
        return ", ".join(f"{n} {pct(v / total)}" for n, v in top if n != skip)

    market_rows = [
        row("United States", ["US Census, ten-digit line, by weight", "2024", f'{tonnes(us["2024"]["kg"])} t', pct(us["2024"]["china_share"]),
                              others(us["2024"]["top"], us["2024"]["kg"])]),
        row("European Union", ["Eurostat, eight-digit line, by weight, imports from outside the EU", "2024", f'{tonnes(eu["2024"]["kg"])} t',
                               pct(eu["2024"]["china_share"]), others(eu["2024"]["top"], eu["2024"]["kg"])]),
        row("Japan", ["USGS estimate, all imported gallium", "2022", "not published", pct(rc["japan_import_share_from_china_2022"]), "not published"]),
        row("South Korea", ["not found", "—", "—", "—", "—"]),
        row("India", ["not found", "—", "—", "—", "—"]),
        row("China", ["own producer", "2024", "—", "—", f'own producer: {pct(pp["2024"]["china_share"])} of world primary output']),
    ]
    items = c["no23"]["gallium_items"]
    item_rows = "\n".join(f'<tr><td lang="zh">{escape(i["zh"])}</td><td>{escape(i["en"])}</td><td>{escape(", ".join(i["codes"]))}</td></tr>' for i in items)

    # Europe tables
    eu_rows = []
    for per in europe["periods"]:
        e = E[per]
        label = ptl_label if per == ptl else per
        oth = ", ".join(f"{name(k, names)} {t_small(v)}" for k, v in e["top_other"])
        eu_rows.append(f'<tr><th scope="row">{escape(label)}</th><td class="n">{tonnes(e["kg"])}</td><td class="n">{pct(e["china_share"], 1)}</td>'
                       f'<td class="n">{e["uv"]:,.0f}</td><td>{escape(oth)}</td><td class="n">{tonnes(e["exports_kg"])}</td></tr>')
    member_head = "".join(f'<th scope="col" class="n">{escape(ptl_label if p == ptl else p)}</th>' for p in europe["periods"])
    member_rows = []
    for m, rows in europe["member"].items():
        member_rows.append(row(name(m, names), [f'{tonnes(v["kg"])} ({tonnes(v["china_kg"])})' for v in rows.values()]))
    uv_rows = []
    for per in europe["periods"]:
        e = E[per]
        uv_rows.append(row(ptl_label if per == ptl else per, [tonnes(e["china_kg"]), f'{e["uv_china"]:,.0f}', tonnes(e["other_kg"]),
                                                              f'{e["uv_other"]:,.0f}' if e["uv_other"] else "—"]))
    plant_rows = []
    for pl in rec["plants"]:
        links = " ".join(link(src, k, LABELS[k]) for k in pl["sources"])
        plant_rows.append(f'<tr><th scope="row">{escape(pl["operator"])}<br><span class="note">{escape(pl["place"])}</span></th>'
                          f'<td>{escape(pl["stage"])}</td><td>{escape(pl["status"])}</td><td>{escape(pl["capacity"])}</td>'
                          f'<td>{escape(pl["output"])}</td><td>{escape(pl["feed"])} {links}</td></tr>')
    ec = rec["ec_crm_2023"]
    params = [
        ("Gallium content of bauxite", "50 ppm", "World average", "Official statement", "mcs2026_gallium"),
        ("Gallium recovered per tonne of alumina", f'{al["g_per_t_2019"]:.1f} g (2019); {al["g_per_t_2024"]:.1f} g (2024)', "China; estimated output divided by estimated output", "Computed from official estimates", "mcs2026_bauxite"),
        ("Gallium per tonne of alumina, design", f'{europe["metlen_g_per_t_alumina"]:.0f} g', "METLEN, Agios Nikolaos, at full stated capacity", "Company statement of capacity, not output", "metlen_2025"),
        ("Output as a share of capacity", f'{pct(cap["use_2025"])} world; {pct(cap["china_use_2025"])} China', "2025", "Computed from official estimates", "mcs2026_gallium"),
        ("Purity of metal consumed", "99.99999% to 99.999999%", "United States, 2022", "Official statement (US only)", "myb2022_gallium"),
        ("Refinery input and product", "3N to 4N in, up to 7N out; recycling of GaAs waste yields 4N", "CMK, Slovakia", "Company statement", "cmk_refining"),
        ("Gallium in neodymium magnets", "0.15% to 0.45% of magnet weight", "Doped magnets, as reported by USGS from a 2023 paper", "Published range", "myb2022_gallium"),
        ("Gallium share of gallium arsenide by mass", pct(europe["gaas_gallium_share"], 1), "Standard atomic weights", "Physical constant", "ciaaw"),
        ("End-of-life recycling input rate", pct(ec["eol_rir"]), "EU, 2016 to 2020", "Official study", "ec_crm_2023"),
        ("Old scrap recycled", "None", "United States, 2025", "Official statement (US only)", "mcs2026_gallium"),
    ]
    param_rows = "\n".join(f'<tr><th scope="row">{escape(a)}</th><td>{escape(b)}</td><td>{escape(cc)}</td><td>{escape(d)}</td><td>{link(src, k, LABELS[k])}</td></tr>'
                           for a, b, cc, d, k in params)
    rel, ry = europe["related"], europe["related_year"]
    line_rows = []
    for ln in rec["lines"]:
        key = ln["key"]
        if key == "81129289":
            vals = [tonnes(E[ry]["kg"]), tonnes(E[ry]["china_kg"]), f'{E[ry]["eur"] / 1e6:,.1f}']
        elif key:
            vals = [f'{rel[key]["imports_kg"] / 1000:,.0f}', f'{rel[key]["china_kg"] / 1000:,.0f}', f'{rel[key]["imports_eur"] / 1e6:,.1f}']
        else:
            vals = ["not read", "—", "—"]
        line_rows.append(f'<tr><th scope="row">{escape(ln["code"])}</th><td>{escape(ln["text"])}</td><td>{escape(ln["verdict"])}</td>'
                         + "".join(f'<td class="n">{escape(v)}</td>' for v in vals) + "</tr>")

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'Other metals of heading 81.12, unwrought, powders, waste and scrap ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead,
                 inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(x)}</td>" for x in cells) + "</tr>")

    bw = r["basket_world_2024"]
    hubs = [(i + 1, n) for i, (n, _) in enumerate(bw["exporters"]) if n in ("Singapore", "China, Hong Kong SAR")]
    ordinal = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth"}
    re_exporters = " ".join(f'{"Hong Kong" if n == "China, Hong Kong SAR" else n}, the {ordinal[i]} exporter of the basket in {tyear}, appears in none of the USGS gallium production tables read here.' for i, n in hubs)
    mon = r["us_china_monthly"]
    revs = rev
    plants = {p["operator"].split(" (")[0]: p for p in rec["plants"]}
    mag = europe["modelled_magnets"]
    waf = europe["modelled_wafers"]
    dup = europe["prodcom_duplicate_years"]
    pc = europe["prodcom_de_2025"]
    member = europe["member"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": DATE, "date_text": DATE_TEXT,
        "chart_shares": chart_shares(r), "chart_quarters": chart_quarters(europe["quarters"]),
        "prod_rows": "\n".join(prod_rows), "series_rows": "\n".join(series_rows), "market_rows": "\n".join(market_rows),
        "item_rows": item_rows, "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "eu_rows": "\n".join(eu_rows), "member_head": member_head, "member_rows": "\n".join(member_rows), "uv_rows": "\n".join(uv_rows),
        "plant_rows": "\n".join(plant_rows), "param_rows": param_rows, "line_rows": "\n".join(line_rows), "rel_year": ry,
        "last_month_text": f"{MONTHS[last_m - 1]} {ptl}", "comext_updated": "13 November 2026",
        "eu_t_22": tonnes(E["2022"]["kg"]), "eu_t_23": tonnes(E["2023"]["kg"]), "eu_t_25": tonnes(E["2025"]["kg"]), "eu_t_26": tonnes(E[ptl]["kg"]),
        "eu_cn_26": pct(E[ptl]["china_share"], 1), "eu_cn_25_1": pct(E["2025"]["china_share"], 1), "eu_cn_26_t": tonnes(E[ptl]["china_kg"]),
        "de_share_25": pct(r["germany_share_of_eu_imports"]["2025"]), "de_share_26": pct(r["germany_share_of_eu_imports"][ptl]),
        "nl_t_22": tonnes(member["NL"]["2022"]["kg"]), "nl_kg_25": f'{member["NL"]["2025"]["kg"]:,}', "sk_t_26": tonnes(member["SK"][ptl]["kg"]), "sk_cn_t_26": tonnes(member["SK"][ptl]["china_kg"]),
        "de_cn_24_t": tonnes(member["DE"]["2024"]["china_kg"]),
        "uv_cn_26": f'{E[ptl]["uv_china"]:,.0f}', "uv_ot_26": f'{E[ptl]["uv_other"]:,.0f}', "uv_cn_25": f'{E["2025"]["uv_china"]:,.0f}',
        "uv_ot_25": f'{E["2025"]["uv_other"]:,.0f}', "uv_ratio_26": f'{E[ptl]["uv_other"] / E[ptl]["uv_china"]:.1f}', "eu_uv_26": f'{E[ptl]["uv"]:,.0f}',
        "ex_t_22": tonnes(E["2022"]["exports_kg"]), "ex_cn_t_22": tonnes(E["2022"]["exports_china_kg"]), "ex_t_25": tonnes(E["2025"]["exports_kg"]),
        "aug_dec_23_cn": f'{europe["china_kg_aug_dec_2023"]:,}', "jan_jun_23_cn": f'{europe["china_kg_jan_jun_2023"]:,}',
        "ec_ir": pct(rec["ec_crm_2023"]["eu_import_reliance_processing"]), "ec_eol": pct(rec["ec_crm_2023"]["eol_rir"]),
        "ec_ic": pct(rec["ec_crm_2023"]["eu_end_use"]["Integrated circuits"]), "ec_light": pct(rec["ec_crm_2023"]["eu_end_use"]["Lighting"]),
        "ec_cigs": pct(rec["ec_crm_2023"]["eu_end_use"]["CIGS solar cells"]),
        "stade_t": "35", "metlen_t": str(rec["metlen"]["gallium_capacity_t"]), "metlen_jp": pct(rec["metlen"]["japan_offtake_max_share"]),
        "cmk_t": "4", "metlen_gpt": f'{europe["metlen_g_per_t_alumina"]:.0f}', "metlen_vs_eu": f'{europe["metlen_vs_eu_imports_2025"]:.1f}',
        "prodcom_dup_years": listing(dup), "prodcom_25_kg": f'{pc["kg"]:,.0f}', "prodcom_25_eur": f'{pc["eur"]:,.0f}', "prodcom_25_uv": f'{pc["eur_per_kg"]:.0f}',
        "mag_cn_t": f'{mag["china_magnets_kg"] / 1000:,.0f}', "mag_lo": f'{mag["gallium_low_kg"] / 1000:.0f}', "mag_hi": f'{mag["gallium_high_kg"] / 1000:.0f}',
        "gaas_share": pct(europe["gaas_gallium_share"], 1), "waf_t": f'{waf["imports_kg"] / 1000:,.0f}', "waf_ga": f'{waf["gallium_if_all_gaas_kg"] / 1000:,.0f}',
        "waf_m": f'{rel["38180090"]["imports_eur"] / 1e6:,.0f}',
        "q_usgs_other_capacity_short": escape("estimated to still have primary low-purity gallium production capacity"),
        "q_metlen_second_short": escape("the second strategic commercial arrangement announced by METLEN for the future supply of gallium"),
        "ga_cn": pct(pp["2024"]["china_share"]), "ga_world_t": tonnes(pp["2024"]["world"], 0), "ga_cn_t": tonnes(pp["2024"]["china"], 0),
        "ga_2019_t": tonnes(pp["2019"]["world"], 0), "ga_2025_t": tonnes(pp["2025"]["world"], 0),
        "al_cn": pct(al["china_share_2024"]), "al_out": pct(al["outside_china_share_2024"]), "ga_out": pct(al["ga_outside_china_share_2024"], 1),
        "ga_out_t": tonnes(pp["2024"]["outside_china"], 0),
        "ga_growth": f'{al["ga_growth_2019_2024"]:.1f}', "al_growth": pct(al["china_growth_2019_2024"]),
        "g19": f'{al["g_per_t_2019"]:.1f}', "g24": f'{al["g_per_t_2024"]:.1f}',
        "al_cn_2019": f'{inputs["alumina"]["china_2019"] / 1000:.1f}', "al_cn_2024": f'{inputs["alumina"]["china_2024"] / 1000:.1f}',
        "bx_world": f'{inputs["alumina"]["world_bauxite_2024_kt"] / 1000:.0f}', "contained_t": f'{mod["contained_t"]:,.0f}', "recovered": pct(mod["recovered_share"]),
        "cap_world_t": tonnes(cap["world_2025"], 0), "cap_cn": pct(cap["china_share_2025"]), "cap_use": pct(cap["use_2025"]), "cap_cn_use": pct(cap["china_use_2025"]),
        "cap_cn_2023": pct(cap["china_share_2023"]), "cap_cn_t": tonnes(cap["china_2025"], 0),
        "rev22_old": tonnes(revs["2022"]["earlier_china"], 0), "rev22_new": tonnes(revs["2022"]["later_china"], 0),
        "rev23_old": tonnes(revs["2023"]["earlier_china"], 0), "rev23_new": tonnes(revs["2023"]["later_china"], 0),
        "rev24_old": tonnes(revs["2024"]["earlier_china"], 0), "rev24_new": tonnes(revs["2024"]["later_china"], 0),
        "refined_t": tonnes(rc["high_purity_refined_2024_kg"], 0), "low_2024_old_t": tonnes(pp_earlier(inputs)["2024"]["world"], 0),
        "refined_share": pct(r["refined"]["share_of_low_purity_same_edition"]), "refcap_p": tonnes(rc["refining_capacity_primary_kg"], 0),
        "refcap_s": tonnes(rc["refining_capacity_secondary_kg"], 0), "recycled_22": tonnes(rc["recycled_new_scrap_2022_kg"], 0),
        "refined_22": tonnes(rc["high_purity_refined_2022_kg"], 0), "cons_22": tonnes(rc["world_consumption_2022_kg"], 0),
        "cn_cons_22": tonnes(rc["china_consumption_2022_kg"], 0), "cn_magnets": pct(rc["china_use_2022"]["NdFeB magnets"]),
        "cn_semi": pct(rc["china_use_2022"]["Semiconductors, LEDs and laser diodes"]), "cn_solar": pct(rc["china_use_2022"]["Solar cells"]),
        "us_cons_24": tonnes(uu["consumption"]["2024"]), "us_ic": pct(uu["end_use"]["Integrated circuits"]),
        "eu_cn": pct(eu["2024"]["china_share"]), "eu_cn_25": pct(eu["2025"]["china_share"]), "eu_cn_22": pct(eu["2022"]["china_share"]),
        "eu_t": tonnes(eu["2024"]["kg"]),
        "eu_cn_22_t": tonnes(eu["2022"]["china_kg"]), "eu_cn_23_t": tonnes(eu["2023"]["china_kg"]), "eu_cn_24_t": tonnes(eu["2024"]["china_kg"]),
        "eu_cn_25_t": tonnes(eu["2025"]["china_kg"]), "eu_uv_22": f'{eu["2022"]["unit_value"]:.0f}', "eu_uv_25": f'{eu["2025"]["unit_value"]:.0f}',
        "us_cn": pct(us["2024"]["china_share"]), "us_t": tonnes(us["2024"]["kg"]), "us_ca": pct(us["2024"]["shares"]["Canada"]),
        "us_de": pct(us["2024"]["shares"]["Germany"]), "us_jp": pct(us["2024"]["shares"]["Japan"]),
        "us_nonprimary": pct(us["2024"]["share_from_non_primary_producers"]), "us_cn_22": pct(us["2022"]["china_share"]),
        "us_cn_25": pct(us["2025"]["china_share"]), "us_t_25": tonnes(us["2025"]["kg"]), "us_t_26": tonnes(us["2026"]["kg"]),
        "us_uv_24": f'{us["2024"]["unit_value"]:,.0f}', "us_uv_25": f'{us["2025"]["unit_value"]:,.0f}', "us_uv_26": f'{us["2026"]["unit_value"]:,.0f}',
        "usgs_uv_25": f'{uu["unit_value_usd_per_kg"]["2025"]:,}', "usgs_imp_25": f'{uu["imports_metal"]["2025"] / 1000:.0f}',
        "us_top26": listing([n for n, _ in us["2026"]["top"]]),
        "mon_23": "none" if mon["aug_nov_2023"] == 0 else f'{mon["aug_nov_2023"]:,} kilograms', "mon_25": f'{mon["jan_mar_2025"]:,}', "mon_lull": f'{mon["apr_2025_mar_2026"]:,}',
        "mon_26": f'{mon["apr_aug_2026"]:,}',
        "us_basket": pct(r["us_basket"]["gallium_value_share_2024"], 1), "us_basket_w": pct(r["us_basket"]["gallium_weight_share_2024"], 1),
        "eu_basket": pct(r["eu_basket"]["gallium_value_share_2024"], 1), "eu_basket_w": pct(r["eu_basket"]["gallium_weight_share_2024"], 1),
        "wf_24_m": f'{wf["2024"]["usd"] / 1e6:.0f}', "wf_tw": pct(wf["2024"]["taiwan_value_share"]),
        "wf_cn_22": f'{wf["2022"]["china_usd"] / 1e6:.1f}', "wf_cn_23": f'{wf["2023"]["china_usd"] / 1e6:.1f}',
        "wf_top24": listing([n for n, _ in wf["2024"]["top_usd"]]),
        "undoped_uv": f'{r["us_gaas_wafers_undoped_unit_value_2025"]:.2f}',
        "basket_usd": f'{bw["world_usd"] / 1e6:,.0f}', "basket_cn": pct(bw["leader_share"]),
        "re_exporters": re_exporters,
        "ec_bgs": pct(r["export_controls_page"]["bgs_share"]),
        "ec_usgs_lo": pct(min(r["export_controls_page"]["usgs_share_2021_2023"])), "ec_usgs_hi": pct(max(r["export_controls_page"]["usgs_share_2021_2023"])),
        "no23_clause": escape(c["no23"]["licence_clause"]), "no23_clause_en": escape(c["no23"]["licence_clause_en"]),
        "no23_force": escape(c["no23"]["in_force_clause"]),
        "no46_c1": escape(c["no46"]["clause1"]), "no46_c1_en": escape(c["no46"]["clause1_en"].rstrip(".;")),
        "no46_c2": escape(c["no46"]["clause2"]), "no46_c2_en": escape(c["no46"]["clause2_en"].rstrip(".;")),
        "no72": escape(c["no72"]["text"]), "no72_en": escape(c["no72"]["text_en"].rstrip(".;")), "no59": escape(c["no59"]["text"]), "no59_en": escape(c["no59"]["text_en"].rstrip(".;")),
        "share_lo": pct(min(pp[y]["china_share"] for y in YEARS)), "share_hi": pct(max(pp[y]["china_share"] for y in YEARS)),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    # quotations: the short forms must be substrings of the full quotations
    full_other = rec["quotes"]["usgs_other_capacity"]
    if "estimated to still have primary low-purity gallium production capacity" not in full_other or \
       "the second strategic commercial arrangement announced by METLEN for the future supply of gallium" not in rec["quotes"]["metlen_second"]:
        raise SystemExit("a shortened quotation no longer matches its source text")
    if rec["plants"][1]["capacity"].split(" ")[0] != values["stade_t"] or rec["plants"][3]["capacity"].split(" ")[0] != values["cmk_t"]:
        raise SystemExit("the capacities in the findings no longer match the register")
    values.update({"q_" + k: v for k, v in q.items()})
    labels = {"mcs2026_gallium": "USGS, gallium, 2026 edition", "mcs2025_gallium": "USGS, gallium, 2025 edition", "mcs2024_gallium": "USGS, gallium, 2024 edition",
              "myb2022_gallium": "USGS Minerals Yearbook 2022, gallium", "myb2023_gallium": "USGS Minerals Yearbook 2023, gallium tables",
              "mcs2026_bauxite": "USGS, bauxite and alumina, 2026 edition", "mcs2021_bauxite": "USGS, bauxite and alumina, 2021 edition",
              "mofcom_2023_23": "MOFCOM and GAC, Announcement 2023 No. 23", "mofcom_2024_46": "MOFCOM, Announcement 2024 No. 46",
              "mofcom_2025_72": "MOFCOM, Announcement 2025 No. 72", "mofcom_2026_59": "MOFCOM, Announcement 2026 No. 59",
              "mofcom_2026_list": "MOFCOM, 2026 announcements", "census": "US Census Bureau", "comext": "Eurostat Comext",
              "wco_2017_ch81": "WCO, HS 2017, Chapter 81", "wco_2022_ch81": "WCO, HS 2022, Chapter 81", "baci": "CEPII BACI V202601",
              "metlen_2025": "METLEN, 16 January 2025", "metlen_2026": "METLEN, 5 October 2026", "crma_2025": "European Commission, strategic projects, 25 March 2025",
              "crma_2026": "European Commission, strategic projects, 9 October 2026", "ec_crm_2023": "European Commission, critical raw materials study 2023",
              "fcm": "Freiberger Compound Materials", "cn_2026": "Combined Nomenclature 2026", "ciaaw": "IUPAC Commission on Isotopic Abundances and Atomic Weights",
              "prodcom": "Eurostat PRODCOM"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    if "$" in page.replace("$$", ""):
        stray = [w for w in page.split() if w.startswith("$") and len(w) > 1 and w[1].isalpha()]
        if stray:
            raise SystemExit(f"unfilled template fields: {stray[:5]}")
    return page


def build():
    inputs = load(INPUTS)
    rec = load(RECORDS)
    names = load(DATA / "names.json")
    args = (load(DATA / "eu_annual.json"), read_csv(DATA / "eu_monthly_origin.csv"), read_csv(DATA / "eu_monthly_member.csv"),
            read_csv(DATA / "eu_monthly_exports.csv"), load(DATA / "related_lines.json"), load(DATA / "prodcom.json"), names)
    results = evaluate(inputs, rec, *args)
    p, e, u = results["primary_production"], results["eu_imports"], results["us_imports"]
    data = {
        "title": "Gallium", "h1": TITLE, "deck": DECK, "published": True, "version": DATE,
        "chokepoint": {
            "product": "Primary gallium (GaAs and GaN chips, magnets)", "stage": "By-product recovery at alumina refineries", "mechanism": "byproduct",
            "physics": (f'Recovered from bauxite during alumina refining. China made {pct(results["alumina"]["china_share_2024"])} of alumina but '
                        f'{pct(p["2024"]["china_share"])} of primary gallium in 2024. About {pct(results["modelled_recovery_2024"]["recovered_share"])} of the gallium '
                        f'in the bauxite mined that year was recovered (modelled at the USGS average grade)'),
            "holder": "China",
            "share": (f'{pct(p["2024"]["china_share"])} of low-purity primary output (2024); {pct(e["2024"]["china_share"])} of EU and '
                      f'{pct(u["2024"]["china_share"])} of US gallium imports by weight (2024)'),
            "control": "Licence required since 1 Aug 2023; US refusal in principle suspended to 27 Jan 2027",
            "conf": "estimate",
        },
        "sources": {**inputs["sources"], **rec["sources"]},
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "europe_records": {k: rec[k] for k in rec if k != "sources"},
        "results": results,
    }
    page = render(inputs, rec, results, names)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    E = results["europe"]["eu"]
    print("wrote gallium_chain.json and gallium-chain.html: China %s of primary gallium (2024); %s of EU and %s of US gallium imports by weight; "
          "EU imports %s t in 2025, Germany %s"
          % (pct(p["2024"]["china_share"]), pct(e["2024"]["china_share"]), pct(u["2024"]["china_share"]), tonnes(E["2025"]["kg"]),
             pct(results["germany_share_of_eu_imports"]["2025"])))


if __name__ == "__main__":
    build()
