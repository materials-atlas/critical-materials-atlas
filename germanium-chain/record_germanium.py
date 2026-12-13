"""Build the static germanium study and its evidence JSON.

Inputs, all in this folder (no network access):
- evidence_inputs.json: USGS, British Geological Survey, European Commission and IEA figures and quotations, the Chinese
  export-control texts, the US Census records for the germanium tariff lines, the legal texts of the EU lines, dated
  statements and parameters, transcribed and checked on 29 November and 13 December 2026;
- data/eu_germanium_trade.json: Eurostat Comext records of the EU germanium lines (written by fetch_germanium_comext.py);
- data/eu_prodcom.json: Eurostat PRODCOM sold production (written by fetch_germanium_prodcom.py);
- data/plants.json: the register of European plants and projects, transcribed by hand;
- article.html.in: the page text; out/germanium_trade.json: world trade by value for the HS 811292 basket, written by
  an earlier extract and left unchanged.
Run from the repository root:
    python germanium-chain/record_germanium.py
"""
from __future__ import annotations

from collections import defaultdict
from html import escape
import json
from pathlib import Path
import re
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "germanium_trade.json"
EU_TRADE = HERE / "data" / "eu_germanium_trade.json"
PRODCOM = HERE / "data" / "eu_prodcom.json"
PLANTS = HERE / "data" / "plants.json"
OUT = HERE / "out" / "germanium_chain.json"
ARTICLE = HERE / "germanium-chain.html"

BYLINE_DATE = ("2026-12-13", "13 December 2026")
TITLE = "Germanium output by country is estimated, not reported; in 2024 the EU imported it mainly from China, the United States from Germany and Belgium"
DECK = ("USGS's annual summary withdrew its country estimates of germanium output after 2020, when it put China at 68%. For 2024 the British "
        "Geological Survey, which records only three producing countries, gives China 94%. By weight, China supplied 89% of the "
        "unwrought germanium the EU imported in 2024 and 17% of the germanium metal the United States imported.")
US_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026")
EU_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
BGS_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024")
MS_YEARS = ("2022", "2023", "2024", "2025")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
NAMES = {"CN": "China", "US": "United States", "JP": "Japan", "GB": "United Kingdom", "CH": "Switzerland", "KR": "South Korea",
         "HK": "Hong Kong", "RU": "Russia", "CA": "Canada", "TW": "Taiwan", "IL": "Israel", "SG": "Singapore", "IN": "India",
         "BE": "Belgium", "DE": "Germany", "RO": "Romania", "FR": "France", "NL": "Netherlands", "IE": "Ireland", "TR": "Türkiye",
         "ZA": "South Africa", "PL": "Poland"}
MONTH = {"01": "January", "02": "February", "03": "March", "04": "April", "05": "May", "06": "June", "07": "July",
         "08": "August", "09": "September", "10": "October", "11": "November", "12": "December"}
EPISODE_MONTHS = ["2023-05", "2023-06", "2023-07", "2023-08", "2023-09", "2023-10", "2023-11", "2023-12", "2024-01",
                  "2024-11", "2024-12", "2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"]
OXIDE_THRESHOLDS = {"low": 200, "central": 500, "high": 1000}
DIOXIDE_GE = 0.69


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def tonnes(kg, places=1):
    return f"{kg / 1000:,.{places}f}"


def t1(kg):
    """Tonnes with one decimal; small non-zero values as '<0.1', zero as '–'."""
    if not kg:
        return "–"
    return "<0.1" if kg < 50 else f"{kg / 1000:,.1f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def listing(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def name(code):
    return NAMES.get(code, code)


def month_label(p):
    return f"{MONTH[p[5:]]} {p[:4]}"


def us_filtered(rec):
    """US metal imports for one year with the low-value records removed (USGS excludes low unit-value shipments)."""
    kg, usd = dict(rec["by_country_kg"]), dict(rec["by_country_usd"])
    for e in rec["excluded_low_value_records"]:
        kg[e["country"]] -= e["kg"]
        usd[e["country"]] -= e["usd"]
    kg = {k: v for k, v in kg.items() if v > 0}
    return kg, usd


def need(ok, message):
    if not ok:
        raise SystemExit("germanium page text no longer matches the data: " + message)


# ---------------------------------------------------------------- EU records (Comext, PRODCOM, register)

def evaluate_eu(inputs, trade, prodcom, plants):
    m, o = trade["metal"], trade["other_lines"]
    tot = m["annual_totals"]
    by_origin = defaultdict(dict)
    for r in m["annual_by_origin"]:
        by_origin[r["period"]][r["origin"]] = r
    for y in EU_YEARS:
        need(sum(v["kg"] for v in by_origin[y].values()) == tot[y]["kg"], f"EU origins no longer add to the extra-EU total in {y}")
        old = inputs["eu_comext"]["years"][y]
        need(old["extra_eu_kg"] == tot[y]["kg"] and old["extra_eu_eur"] == tot[y]["eur"],
             f"the Comext download of 13 December no longer equals the figures transcribed on 29 November for {y}")
    monthly = m["monthly_by_importer_and_origin"]
    ytd = {}
    for y in ("2025", "2026"):
        rows = [r for r in monthly if r["period"][:4] == y and r["period"][5:] <= "09"]
        kg = sum(r["kg"] for r in rows)
        need(kg == sum(v["kg"] for p, v in m["monthly_totals"].items() if p[:4] == y and p[5:] <= "09") or abs(
            kg - sum(v["kg"] for p, v in m["monthly_totals"].items() if p[:4] == y and p[5:] <= "09")) <= 100 * len(rows),
             "monthly member-state rows no longer add to the monthly totals")
        cn = sum(r["kg"] for r in rows if r["origin"] == "CN")
        cn_eur = sum(r["eur"] for r in rows if r["origin"] == "CN")
        tm = {p: v for p, v in m["monthly_totals"].items() if p[:4] == y and p[5:] <= "09"}
        xm = {p: v for p, v in m["export_monthly_totals"].items() if p[:4] == y and p[5:] <= "09"}
        ytd[y] = {"kg": sum(v["kg"] for v in tm.values()), "eur": sum(v["eur"] for v in tm.values()), "cn_kg": cn, "cn_eur": cn_eur,
                  "x_kg": sum(v["kg"] for v in xm.values()), "x_eur": sum(v["eur"] for v in xm.values())}
        ytd[y]["cn_share"] = cn / kg
    years = {}
    for y in EU_YEARS:
        cn = by_origin[y].get("CN", {"kg": 0, "eur": 0})
        x = m["export_totals"][y]
        years[y] = {"kg": tot[y]["kg"], "eur": tot[y]["eur"], "cn_kg": cn["kg"], "cn_eur": cn["eur"], "cn_share": cn["kg"] / tot[y]["kg"],
                    "unit_value": tot[y]["eur"] / tot[y]["kg"], "x_kg": x["kg"], "x_eur": x["eur"],
                    "shares": {name(k): v["kg"] / tot[y]["kg"] for k, v in by_origin[y].items()},
                    "top": sorted(((name(k), v["kg"]) for k, v in by_origin[y].items()), key=lambda kv: -kv[1])[:3]}
    wr = o["81129940"]
    for y in wr["annual_totals"]:
        years[y]["w_kg"], years[y]["w_eur"] = wr["annual_totals"][y]["kg"], wr["annual_totals"][y]["eur"]
        years[y]["wx_kg"], years[y]["wx_eur"] = wr["export_totals"][y]["kg"], wr["export_totals"][y]["eur"]
    # member states (from the monthly records; January to September for 2026)
    ms = defaultdict(lambda: defaultdict(lambda: {"kg": 0, "cn": 0}))
    for r in monthly:
        key = r["period"][:4] if r["period"][:4] != "2026" else "2026ytd"
        ms[r["importer"]][key]["kg"] += r["kg"]
        if r["origin"] == "CN":
            ms[r["importer"]][key]["cn"] += r["kg"]
    shown = [k for k in ("BE", "DE", "RO", "FR", "NL", "IE") if max(v["kg"] for v in ms[k].values()) >= 300]
    need(shown == ["BE", "DE", "RO", "FR", "NL", "IE"], "the member states that reach 0.3 tonnes in a year have changed")
    others = [k for k in ms if k not in shown]
    need(all(max(v["kg"] for v in ms[k].values()) < 300 for k in others), "a pooled member state now reaches 0.3 tonnes")
    # monthly China-origin imports by member state around the controls
    episode = {}
    for p in EPISODE_MONTHS:
        rows = [r for r in monthly if r["period"] == p]
        episode[p] = {"BE": sum(r["kg"] for r in rows if r["origin"] == "CN" and r["importer"] == "BE"),
                      "DE": sum(r["kg"] for r in rows if r["origin"] == "CN" and r["importer"] == "DE"),
                      "other_ms": sum(r["kg"] for r in rows if r["origin"] == "CN" and r["importer"] not in ("BE", "DE")),
                      "other_origins": sum(r["kg"] for r in rows if r["origin"] != "CN")}
        episode[p]["cn"] = episode[p]["BE"] + episode[p]["DE"] + episode[p]["other_ms"]
    # exports by destination
    xdest = defaultdict(lambda: defaultdict(int))
    for r in m["exports_by_destination"]:
        xdest[r["period"]][r["destination"]] += r["kg"]
    for r in wr["exports_by_destination"]:
        xdest[r["period"]][r["destination"]] += r["kg"]
    xval = defaultdict(lambda: defaultdict(int))
    for r in m["exports_by_destination"] + wr["exports_by_destination"]:
        xval[r["period"]][r["destination"]] += r["eur"]
    us_share_x = {y: xval[y]["US"] / sum(xval[y].values()) for y in ("2024", "2025")}

    def high_value(rows, y, key):
        return sum(r[key] for r in rows if r["period"] == y and r["kg"] and r["eur"] / r["kg"] >= OXIDE_THRESHOLDS["central"])
    low_x = {y: sorted(((name(r["destination"]), r["kg"], r["eur"] / r["kg"]) for r in wr["exports_by_destination"]
                        if r["period"] == y and r["kg"] >= 1000 and r["eur"] / r["kg"] < 500), key=lambda t: -t[1]) for y in ("2025",)}
    # balance of the two germanium metal lines
    bal = {y: {"imp_kg": years[y]["kg"] + years[y]["w_kg"], "imp_eur": years[y]["eur"] + years[y]["w_eur"],
               "exp_kg": years[y]["x_kg"] + years[y]["wx_kg"], "exp_eur": years[y]["x_eur"] + years[y]["wx_eur"],
               "imp_kg_hv": high_value(m["annual_by_origin"], y, "kg") + high_value(wr["annual_by_origin"], y, "kg"),
               "exp_kg_hv": high_value(m["exports_by_destination"], y, "kg") + high_value(wr["exports_by_destination"], y, "kg")} for y in MS_YEARS}
    # other lines
    sc = o["81129221"]["annual_totals"]
    ox = o["28256000"]["cells"]
    oxide = {}
    for y in MS_YEARS:
        rows = [r for r in ox if r["period"] == y]
        oxide[y] = {"kg": sum(r["kg"] for r in rows), "eur": sum(r["eur"] for r in rows)}
        for k, th in OXIDE_THRESHOLDS.items():
            sel = [r for r in rows if r["kg"] and r["eur"] / r["kg"] >= th]
            oxide[y][k] = sum(r["kg"] for r in sel)
        sel = [r for r in rows if r["kg"] and r["eur"] / r["kg"] >= OXIDE_THRESHOLDS["central"]]
        oxide[y]["central_eur"] = sum(r["eur"] for r in sel)
        oxide[y]["ge"] = oxide[y]["central"] * DIOXIDE_GE
        oxide[y]["main"] = sorted(sel, key=lambda r: -r["kg"])[:3]
    # PRODCOM
    pc = defaultdict(dict)
    for r in prodcom["rows"]:
        pc[(r["code"], r["year"])][r["country"]] = r
    prod = {}
    for y in EU_YEARS:
        ge, ga = pc[("24453079", y)], pc[("24453073", y)]
        eu = ge["EU27_2020"]
        need(eu["kg_flag"] == "R" and eu["eur_flag"] == "R", f"the EU germanium production figure for {y} is no longer rounded by Eurostat")
        need(ge["BE"]["kg_flag"] == "C", f"Belgium's germanium production for {y} is no longer confidential")
        de, de_ga = ge.get("DE"), ga.get("DE")
        prod[y] = {"eu_kg": eu["kg"], "eu_base": eu["kg_rounding_base"], "eu_eur": eu["eur"], "eu_eur_base": eu["eur_rounding_base"],
                   "de_kg": de["kg"], "de_eur": de["eur"], "de_flag": de["kg_flag"],
                   "same_as_gallium": bool(de_ga and de_ga.get("kg") == de["kg"] and de_ga.get("eur") == de["eur"]),
                   "gallium_flag": de_ga["kg_flag"] if de_ga else None,
                   "confidential": sorted(c for c, v in ge.items() if v["kg_flag"] == "C")}
    need([y for y in EU_YEARS if prod[y]["same_as_gallium"]] == ["2023", "2024", "2025"],
         "the German production figures no longer repeat under the gallium code in exactly 2023 to 2025")
    need(all(prod[y]["de_eur"] / prod[y]["de_kg"] < 100 for y in EU_YEARS), "Germany's germanium value per kilogram is no longer under EUR 100")
    # register
    pl = plants["plants"]
    need(sum(1 for p in pl if not p["output"].startswith(("not published", "none")) and "t of germanium" not in p["output"]) == 0,
         "a register row now carries an output figure that the text does not report")
    need([p["key"] for p in pl if "Strategic project" in p["stage"]] == ["gepeto", "regain", "tdm"], "the strategic projects in the register have changed")

    c = {
        "years": years, "ytd": ytd, "ms": {k: dict(v) for k, v in ms.items()}, "ms_shown": shown, "episode": episode,
        "us_share_exports": us_share_x, "low_value_exports": low_x, "balance": bal, "xdest": {y: dict(v) for y, v in xdest.items()},
        "scrap_line": sc, "oxide": oxide, "prodcom": prod,
    }
    # checks on sentences
    need(0.885 <= years["2024"]["cn_share"] < 0.895 and 0.525 <= years["2025"]["cn_share"] < 0.535, "China's EU shares no longer read 89% and 53%")
    need(0.575 <= ytd["2026"]["cn_share"] < 0.585, "China's share of EU imports in January to September 2026 no longer rounds to 58%")
    need(ms["BE"]["2024"]["cn"] > 15000 and ms["BE"]["2025"]["cn"] < 2500 and ms["BE"]["2026ytd"]["cn"] < 250, "Belgium's China-origin imports no longer read as stated")
    need(abs(ms["DE"]["2024"]["cn"] - ms["DE"]["2025"]["cn"]) < 200, "Germany's China-origin imports no longer held level from 2024 to 2025")
    need(bal["2025"]["exp_eur"] > 1.4 * bal["2025"]["imp_eur"], "EU exports of germanium metal no longer exceed imports by value in 2025 by the margin stated")
    need(abs(bal["2025"]["exp_kg_hv"] / bal["2025"]["imp_kg_hv"] - 1) < 0.05, "EU exports and imports at EUR 500 a kilogram or more are no longer about equal by mass in 2025")
    need(bal["2024"]["exp_kg"] < bal["2024"]["imp_kg"] and bal["2024"]["exp_eur"] < bal["2024"]["imp_eur"], "the EU no longer imported more germanium than it exported in 2024")
    need([d for d, _, _ in low_x["2025"]] == ["Hong Kong", "China"], "the low-value wrought exports of 2025 no longer went to Hong Kong and China")
    need(ytd["2026"]["x_kg"] > ytd["2026"]["kg"], "EU exports of unwrought germanium in January to September 2026 no longer exceed imports")
    need(us_share_x["2024"] > 0.7 and us_share_x["2025"] > 0.5 and xval["2025"]["US"] == max(xval["2025"].values()),
         "the United States is no longer the main destination of EU germanium exports by value")
    need(episode["2023-08"]["cn"] > 1000 and episode["2023-09"]["cn"] < 10, "the September 2023 gap is no longer in the EU record")
    need(episode["2023-09"]["BE"] == 0 and episode["2023-11"]["BE"] == 0 and episode["2023-12"]["BE"] > 1000, "Belgium's monthly China-origin record around the 2023 control has changed")
    need(all(oxide[y]["central"] < 1000 for y in MS_YEARS) and oxide["2025"]["low"] < 20000, "the oxide-line estimate no longer stays under one tonne at the central threshold")
    need(oxide["2025"]["eur"] / oxide["2025"]["kg"] < 10, "the oxide line no longer averages under EUR 10 a kilogram")
    need(sc["2023"]["kg"] > 1_000_000 and sc["2023"]["eur"] / sc["2023"]["kg"] < 2, "the scrap-basket line no longer shows the low-value 2023 bulk")
    need(prod["2025"]["eu_kg"] == 27000 and prod["2025"]["eu_base"] == 9000, "the EU production figure for 2025 is no longer 27 tonnes rounded to a base of 9")
    return c


# ---------------------------------------------------------------- the earlier evidence, extended

def evaluate(inputs, eu_trade=None, prodcom=None, plants=None):
    eu_trade = eu_trade or load(EU_TRADE)
    prodcom = prodcom or load(PRODCOM)
    plants = plants or load(PLANTS)
    pr = inputs["production"]
    ur = pr["usgs_refinery"]["years"]
    usgs = {}
    for y, r in ur.items():
        rows = r["China"] + r["Russia"] + r["Other"]
        need(abs(rows / r["world"] - 1) <= 0.015, f"the USGS country rows for {y} do not add to the published world total")
        usgs[y] = {"china": r["China"], "world": r["world"], "china_share": r["China"] / rows}
    bgs = {y: {"china": r["China"], "recorded": sum(r.values()), "china_share": r["China"] / sum(r.values()),
               "us": r["United States"], "russia": r["Russia"]} for y, r in pr["bgs"]["years"].items()}
    bgs_2123 = sum(bgs[y]["china"] for y in ("2021", "2022", "2023")) / sum(bgs[y]["recorded"] for y in ("2021", "2022", "2023"))
    ec = pr["ec_crm_2023"]
    cs = pr["china_company_statements"]
    companies_2023 = sum(v["2023"] for k, v in cs.items() if k != "source")
    companies_2022 = sum(v["2022"] for k, v in cs.items() if k != "source")
    lo, hi = pr["usgs_refinery"]["world_range_2023_kg"]
    o22 = pr["usgs_ofr_2022_primary"]
    need(sum(o22["production_t"].values()) == o22["total_t"] and o22["total_t"] - o22["production_t"]["China"] == o22["outside_china_t"],
         "the USGS 2022 country rows no longer add to its total")
    need(sum(v for k, v in o22["capacity_t"].items() if k != "Ukraine") == o22["total_capacity_t"],
         "the USGS 2022 capacity rows, Ukraine's 1 t left out as in its total, no longer add to its total")
    ofr = {"china_share_2022": o22["production_t"]["China"] / o22["total_t"],
           "china_capacity_share_2022": o22["capacity_t"]["China"] / o22["total_capacity_t"],
           "china_share_2023": pr["usgs_ofr_2023_china"]["china_t"] / pr["usgs_ofr_2023_china"]["assumed_world_t"]}
    need(abs(ofr["china_share_2023"] - pr["usgs_ofr_2023_china"]["china_share"]) < 0.005, "the USGS 2023 China share no longer equals 154 of an assumed 200 tonnes")

    ce = inputs["china_exports"]
    jas = ce["jan_sep"]
    exports = {"fall_2023_2025": 1 - jas["2025"] / jas["2023"], "fall_2023_2024": 1 - jas["2024"] / jas["2023"],
               "full_2023": ce["full_year"]["2023"], "full_2022": ce["full_year"]["2022"]}

    usm = inputs["us_census_metal"]["years"]
    us = {}
    for y in US_YEARS:
        kg, usd = us_filtered(usm[y])
        tk, tu = sum(kg.values()), sum(usd.values())
        us[y] = {"kg": tk, "usd": tu, "unit_value": tu / tk, "china_share": kg.get("China", 0) / tk, "china_kg": kg.get("China", 0),
                 "shares": {c: v / tk for c, v in kg.items()}, "kg_by_country": kg, "top": sorted(kg.items(), key=lambda kv: -kv[1])[:3],
                 "raw_kg": usm[y]["kg"], "excluded_kg": usm[y]["kg"] - tk, "months": usm[y]["months"]}
    period = ("2021", "2022", "2023", "2024")
    ptot = sum(us[y]["kg"] for y in period)
    usgs_src = inputs["usgs_us"]["import_sources_metal_2021_2024"]
    reproduced = {c: sum(us[y]["shares"].get(c, 0) * us[y]["kg"] for y in period) / ptot for c in usgs_src if c != "Other"}
    raw_china_2124 = sum(usm[y]["by_country_kg"].get("China", 0) for y in period) / sum(usm[y]["kg"] for y in period)
    usgs_tot = inputs["usgs_us"]["imports_metal_kg"]
    totals_gap = {y: us[y]["kg"] / usgs_tot[y] - 1 for y in period}
    monthly = inputs["us_census_metal"]["china_monthly_kg"]
    mon = {"oct_dec_2023": sum(v for m, v in monthly.items() if "2023-10" <= m <= "2023-12"),
           "aug_2023": monthly["2023-08"],
           "jan_apr_2025": sum(v for m, v in monthly.items() if "2025-01" <= m <= "2025-04"),
           "may_oct_2025": sum(v for m, v in monthly.items() if "2025-05" <= m <= "2025-10"),
           "nov_2025_may_2026": sum(v for m, v in monthly.items() if "2025-11" <= m <= "2026-05"),
           "jun_aug_2026": sum(v for m, v in monthly.items() if "2026-06" <= m <= "2026-08")}
    basket = inputs["us_census_basket_8112_92_2024"]
    b_usd = sum(v["usd"] for v in basket.values())
    b_kg = sum(v["kg"] for v in basket.values())
    ge_lines = ("8112926000", "8112926500")
    us_basket = {"value_share": sum(basket[l]["usd"] for l in ge_lines) / b_usd, "weight_share": sum(basket[l]["kg"] for l in ge_lines) / b_kg}
    geo2 = inputs["us_census_geo2"]["2026"]
    low = {c: v for c, v in geo2["by_country_kg"].items() if v and geo2["by_country_usd"][c] / v < 100}
    geo2_r = {"usd": geo2["usd"], "canada_value_share": geo2["by_country_usd"]["Canada"] / geo2["usd"],
              "china_value_share": geo2["by_country_usd"].get("China", 0) / geo2["usd"],
              "low_value_kg": sum(low.values()), "low_value_countries": sorted(low, key=lambda c: -low[c])[:4]}

    eu = evaluate_eu(inputs, eu_trade, prodcom, plants)
    ey = eu["years"]
    eb = inputs["eu_comext"]["basket_811292_extra_eu"]["2024"]
    eu_basket = {"value_share": ey["2024"]["eur"] / eb["eur"], "weight_share": ey["2024"]["kg"] / eb["kg"]}

    trade = load(TRADE)
    t24 = trade["years_data"]["2024"]["811292"]
    basket_world = {"world_usd": t24["world_usd"], "leader": t24["exporters"][0]["name"], "leader_share": t24["exporters"][0]["share"],
                    "exporters": [(e["name"], e["share"]) for e in t24["exporters"][:6]]}
    c = inputs["controls"]
    ecp = inputs["atlas_export_controls_page"]
    prices = inputs["usgs_us"]["price_metal_usd_kg"]
    us_debe_2024 = us["2024"]["kg_by_country"]["Germany"] + us["2024"]["kg_by_country"]["Belgium"]

    checks = [
        (0.675 <= usgs["2020"]["china_share"] < 0.685, "USGS's 2020 estimate no longer gives China 68%"),
        (0.855 <= ofr["china_share_2022"] < 0.865, "USGS's 2022 primary estimate no longer gives China 86%"),
        (0.935 <= bgs["2024"]["china_share"] < 0.945, "the BGS 2024 figure no longer gives China 94% of the recorded rows"),
        (abs(bgs_2123 - ecp["bgs_germanium_share_2021_2023"]) < 0.005, "the BGS share for 2021-23 no longer matches the export-controls study"),
        (all(set(pr["bgs"]["years"][y]) == {"China", "Russia", "United States"} for y in BGS_YEARS), "BGS now records more than three countries"),
        (0.165 <= us["2024"]["china_share"] < 0.175, "China's share of US germanium metal imports in 2024 no longer rounds to 17%"),
        ([k for k, _ in us["2024"]["top"][:2]] == ["Germany", "Belgium"] and (us["2024"]["shares"]["Germany"] + us["2024"]["shares"]["Belgium"]) > 0.75,
         "Germany and Belgium are no longer the two largest origins of US germanium metal imports in 2024"),
        (ey["2024"]["top"][0][0] == "China", "China is no longer the EU's largest supplier of unwrought germanium in 2024"),
        (all(abs(reproduced[k] - usgs_src[k]) < 0.015 for k in reproduced), "the filtered Census records no longer reproduce the USGS metal import sources for 2021-24"),
        (all(abs(g) < 0.03 for g in totals_gap.values()), "the filtered Census totals are no longer within 3% of the USGS import figures for 2021-24"),
        (raw_china_2124 > 0.5, "the unfiltered Census share of China for 2021-24 is no longer above half"),
        (companies_2023 > lo and companies_2023 < bgs["2023"]["china"] * 1000, "the two Chinese company statements no longer sit between the USGS lower bound and the BGS figure"),
        (0.78 < exports["fall_2023_2025"] < 0.8, "China's January-September exports no longer fell by about four-fifths from 2023 to 2025"),
        (mon["aug_2023"] > 1000 and mon["oct_dec_2023"] > 0 and mon["jan_apr_2025"] > 1000, "the US monthly record of China-origin germanium no longer reads as stated"),
        (mon["nov_2025_may_2026"] < 200 and mon["jun_aug_2026"] > 700, "the US record of China-origin germanium after the suspension no longer reads as stated"),
        (ey["2022"]["cn_kg"] > ey["2023"]["cn_kg"] < ey["2024"]["cn_kg"] > ey["2025"]["cn_kg"], "EU imports from China no longer fall, rise and fall as described"),
        (us_basket["value_share"] < 0.5 and eu_basket["value_share"] < 0.25 and eu_basket["weight_share"] < 0.02, "germanium's share of the basket no longer reads as stated"),
        (geo2_r["canada_value_share"] > 0.9 and geo2_r["low_value_kg"] > 150000, "the US germanium dioxide line no longer reads as stated"),
        (basket_world["leader"] == "China" and 0.28 < basket_world["leader_share"] < 0.3, "the basket's leading exporter by value has changed"),
        (us["2026"]["unit_value"] > us["2025"]["unit_value"] > us["2024"]["unit_value"] > us["2023"]["unit_value"], "US unit values no longer rise year by year"),
        (prices["2025"] / prices["2023"] > 2.9, "the USGS European price no longer nearly tripled from 2023 to 2025"),
        (c["no59"]["from"] == "2026-11-28" and c["no72"]["until"] == "2026-11-27", "the suspension notices no longer join without a gap"),
        (len(c["no23"]["germanium_items"]) == 6, "Announcement No. 23 no longer lists six germanium items"),
        (us["2025"]["china_kg"] > 1000, "US records no longer show over a tonne of China-origin germanium metal in 2025"),
        (us_debe_2024 > 1.4 * (eu["xdest"]["2024"]["US"]), "US records of German and Belgian origin no longer exceed EU exports to the United States by the margin stated"),
    ]
    for ok, message in checks:
        need(ok, message)
    return {"usgs_refinery": usgs, "bgs": bgs, "bgs_china_share_2021_2023": bgs_2123, "usgs_ofr": ofr,
            "ec_processing_china_share_2016_2020": ec["global_supply"]["China"], "ec_eu_sourcing_china_2016_2020": ec["eu_sourcing"]["China"],
            "china_companies_2023_kg": companies_2023, "china_companies_2022_kg": companies_2022,
            "china_exports": exports, "us_metal_imports": us, "us_import_sources_reproduced_2021_2024": reproduced, "us_raw_china_share_2021_2024": raw_china_2124,
            "us_totals_gap_vs_usgs": totals_gap, "us_china_monthly": mon, "us_basket_2024": us_basket, "us_germanium_dioxide_2026": geo2_r,
            "us_de_be_2024_kg": us_debe_2024, "eu": eu, "eu_basket_2024": eu_basket, "basket_world_2024": basket_world}


# ---------------------------------------------------------------- rendering

def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_eu(r):
    """EU imports (China and other origins) and exports of unwrought germanium, by year, tonnes."""
    ey, ytd = r["eu"]["years"], r["eu"]["ytd"]
    rows = [(y, ey[y]["cn_kg"], ey[y]["kg"] - ey[y]["cn_kg"], ey[y]["x_kg"]) for y in EU_YEARS]
    rows.append(("2026, Jan-Sep", ytd["2026"]["cn_kg"], ytd["2026"]["kg"] - ytd["2026"]["cn_kg"], ytd["2026"]["x_kg"]))
    left, plot, bar, gap = 108, 330, 11, 30
    scale = plot / 22000
    y = 26
    body = [f'<rect x="{left}" y="4" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="13" fill="{INK}">Imports, China origin</text>'
            f'<rect x="{left + 150}" y="4" width="10" height="10" fill="{TEAL}"/><text x="{left + 164}" y="13" fill="{INK}">Imports, other origins</text>'
            f'<rect x="{left + 310}" y="4" width="10" height="10" fill="{AMBER}"/><text x="{left + 324}" y="13" fill="{INK}">Exports</text>']
    for label, cn, other, x in rows:
        wc, wo, wx = cn * scale, other * scale, x * scale
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(label)}</text>')
        body.append(f'<rect x="{left}" y="{y}" width="{wc:.1f}" height="{bar}" fill="{NAVY}"><title>{escape(label)}: imports of China origin {cn / 1000:.1f} t</title></rect>')
        body.append(f'<rect x="{left + wc:.1f}" y="{y}" width="{max(wo, 0.5):.1f}" height="{bar}" fill="{TEAL}"><title>{escape(label)}: imports of other origins {other / 1000:.1f} t</title></rect>')
        body.append(f'<text x="{left + wc + wo + 5:.1f}" y="{y + 9}" fill="{INK}">{(cn + other) / 1000:.1f}</text>')
        body.append(f'<rect x="{left}" y="{y + bar + 2}" width="{wx:.1f}" height="{bar}" fill="{AMBER}"><title>{escape(label)}: exports {x / 1000:.1f} t</title></rect>')
        body.append(f'<text x="{left + wx + 5:.1f}" y="{y + 2 * bar + 1}" fill="{INK}">{x / 1000:.1f}</text>')
        y += gap
    body.insert(0, f'<line x1="{left}" x2="{left}" y1="22" y2="{y - 2}" stroke="{RULE}"/>')
    return (f'<svg viewBox="0 0 500 {y + 4}" role="img" aria-label="EU imports and exports of unwrought germanium, tonnes, by year" '
            f'style="{FONT};font-size:12px">' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    q = {k: escape(v, quote=False) for k, v in inputs["quotes"].items()}
    pr, c, uu, ce = inputs["production"], inputs["controls"], inputs["usgs_us"], inputs["china_exports"]
    us, ug, bg = r["us_metal_imports"], r["usgs_refinery"], r["bgs"]
    e = r["eu"]
    ey, ytd = e["years"], e["ytd"]
    ec = pr["ec_crm_2023"]
    cs = pr["china_company_statements"]
    ur = pr["usgs_refinery"]
    o22, o23, iea = pr["usgs_ofr_2022_primary"], pr["usgs_ofr_2023_china"], pr["iea_2025"]
    plants = load(PLANTS)

    # production estimates
    est_rows = []
    for y in ("2019", "2020"):
        rec = ur["years"][y]
        est_rows.append(row(f"USGS, {y}", ["refinery output, estimated, primary and secondary", f'{tonnes(rec["China"])}',
                                                   f'Russia {tonnes(rec["Russia"], 0)}, others {tonnes(rec["Other"], 0)} (Belgium, Canada, Germany and others)',
                                                   pct(ug[y]["china_share"])], numeric=False))
    w21 = ur["withdrawn_2021"]
    est_rows.append(row("USGS, 2021", ["first estimated in the 2022 summary, later “not available”", f'{tonnes(w21["China"])}',
                                               f'Russia {tonnes(w21["Russia"], 0)}, others {tonnes(w21["Other"], 0)}', "withdrawn"], numeric=False))
    others22 = ", ".join(f"{k} {v}" for k, v in o22["production_t"].items() if k != "China" and v)
    est_rows.append(row("USGS Open-File Report, 2022", ["primary production only, estimated; secondary output left out", f'{o22["production_t"]["China"]:.1f}',
                                                        f'{others22}; Finland and Ukraine 0', pct(r["usgs_ofr"]["china_share_2022"])], numeric=False))
    est_rows.append(row("USGS Open-File Report, 2023", ["refined output, China only; world total assumed at 200 t, carried from 2020", f'{o23["china_t"]:.1f}',
                                                        "no rows for other countries", pct(o23["china_share"])], numeric=False))
    est_rows.append(row("USGS summary and yearbook, 2023", ["world output from industry reports, no country figures", "not given",
                                                            f'world {tonnes(ur["world_range_2023_kg"][0], 0)} to {tonnes(ur["world_range_2023_kg"][1], 0)}', "not given"], numeric=False))
    for y in ("2021", "2022", "2023", "2024"):
        est_rows.append(row(f"BGS, {y}", ["production of germanium metal; rows for three countries", f'{bg[y]["china"]:.1f}',
                                          f'Russia {bg[y]["russia"]}, United States {bg[y]["us"]}; none for other countries', pct(bg[y]["china_share"])], numeric=False))
    est_rows.append(row("IEA, 2025", ["share of refining", "not given", "—", pct(iea["china_refining_share"])], numeric=False))
    est_rows.append(row("European Commission, 2016 to 2020", ["processing, five-year average", "not given",
                                                               ", ".join(f"{k} {pct(v)}" for k, v in list(ec["global_supply"].items())[1:]),
                                                               pct(ec["global_supply"]["China"])], numeric=False))
    est_rows.append(row("Chinese industry estimate, 2021", ["germanium metal, China only (Antaike, reported by USGS)", tonnes(pr["antaike_china_2021_kg"]), "—", "—"], numeric=False))
    est_rows.append(row("Two Chinese producers, 2023", ["germanium in products, company statements reported by USGS",
                                                        tonnes(r["china_companies_2023_kg"]), "—", "—"], numeric=False))

    # EU annual table
    eu_rows = []
    for y in EU_YEARS:
        v = ey[y]
        eu_rows.append(row(y, [tonnes(v["kg"]), pct(v["cn_share"]), f'{v["unit_value"]:,.0f}', tonnes(v["x_kg"]),
                               tonnes(v["w_kg"]) if "w_kg" in v else "—", tonnes(v["wx_kg"]) if "wx_kg" in v else "—"]))
    for y in ("2025", "2026"):
        v = ytd[y]
        eu_rows.append(row(f"{y}, January to September", [tonnes(v["kg"]), pct(v["cn_share"]), f'{v["eur"] / v["kg"]:,.0f}', tonnes(v["x_kg"]), "—", "—"]))

    # member states
    ms_rows = []
    cols = list(MS_YEARS) + ["2026ytd"]
    for k in e["ms_shown"]:
        d = e["ms"][k]
        ms_rows.append(row(name(k), [f'{t1(d.get(cc, {}).get("kg", 0))} ({t1(d.get(cc, {}).get("cn", 0))})' for cc in cols]))
    pooled = {cc: {"kg": sum(e["ms"][k].get(cc, {}).get("kg", 0) for k in e["ms"] if k not in e["ms_shown"]),
                   "cn": sum(e["ms"][k].get(cc, {}).get("cn", 0) for k in e["ms"] if k not in e["ms_shown"])} for cc in cols}
    ms_rows.append(row("Other member states", [f'{t1(pooled[cc]["kg"])} ({t1(pooled[cc]["cn"])})' for cc in cols]))

    # episode months
    ep_rows = []
    for p in EPISODE_MONTHS:
        v = e["episode"][p]
        ep_rows.append(row(month_label(p), [f'{v["BE"]:,}', f'{v["DE"]:,}', f'{v["other_ms"]:,}', f'{v["other_origins"]:,}']))

    # PRODCOM
    pc_rows = []
    for y in EU_YEARS:
        v = e["prodcom"][y]
        ga = "identical" if v["same_as_gallium"] else ("flagged unreliable" if v["gallium_flag"] == "U" else "not published")
        pc_rows.append(row(y, [f'{v["eu_kg"] / 1000:,.0f} (base {v["eu_base"] / 1000:,.0f})', f'{v["eu_eur"] / 1e6:,.0f}',
                               f'{v["de_kg"] / 1000:,.1f}', f'{v["de_eur"] / v["de_kg"]:,.0f}', ga, ", ".join(name(x) for x in v["confidential"])]))

    # register
    reg_rows = []
    for p in plants["plants"]:
        links = " ".join(f'<a href="{escape(plants["sources"][s]["url"], quote=True)}">[{i + 1}]</a>' for i, s in enumerate(p["sources"]))
        cells = [p["place"], p["stage"], p["status"], p["capacity"], p["output"], p["inputs"], p["class"]]
        reg_rows.append(f'<tr><th scope="row">{escape(p["operator"])}</th>' + "".join(f"<td>{escape(x)}</td>" for x in cells) + f"<td>{links}</td></tr>")

    # customs lines
    lines_note = {"8112 92 95": f'{tonnes(ey["2025"]["kg"])} t imported, {tonnes(ey["2025"]["x_kg"])} t exported',
                  "8112 99 40": f'{tonnes(ey["2025"]["w_kg"])} t imported, {tonnes(ey["2025"]["wx_kg"])} t exported',
                  "8112 92 21": f'{tonnes(e["scrap_line"]["2025"]["kg"])} t imported, all five metals',
                  "2825 60 00": f'{e["oxide"]["2025"]["kg"] / 1e6:,.1f} thousand t imported at EUR {e["oxide"]["2025"]["eur"] / e["oxide"]["2025"]["kg"]:.1f} a kilogram',
                  "2827 39 85": "not read here; see the fibre-optics study", "3818 00 90": "not read here"}
    line_rows = "\n".join(f'<tr><th scope="row">CN {escape(l["code"])}</th><td>{escape(l["legal"])}</td><td>{escape(l["holds"])}</td><td>{escape(lines_note[l["code"]])}</td></tr>'
                          for l in inputs["cn_lines"])

    # parameters and statements
    par_rows = "\n".join(f'<tr><th scope="row">{escape(p["name"])}</th><td>{escape(p["value"])}</td><td>{escape(p["scope"])}</td><td>{escape(p["class"])}</td>'
                         f'<td><a href="{escape(src[p["source"]]["url"], quote=True)}">{escape(src[p["source"]]["title"].split(",")[0])}</a></td></tr>'
                         for p in inputs["parameters"])
    def date_text(dd):
        if len(dd) == 4:
            return dd
        yy, mm, day = dd.split("-")
        return f"{int(day)} {MONTH[mm]} {yy}"
    st_items = "\n".join(f'    <li><b>{escape(date_text(s["date"]))}</b>, {escape(s["who"])} ({escape(s["class"])}): “{escape(s["quote"])}” '
                         f'<a href="{escape(src[s["source"]]["url"], quote=True)}">Source</a>.</li>' for s in sorted(inputs["statements"], key=lambda s: s["date"]))

    # US tables (kept)
    series_rows = []
    for y in US_YEARS:
        u = us[y]
        v = ey.get(y)
        label = y if y != "2026" else "2026, January to September"
        price = uu["price_metal_usd_kg"].get(y)
        eu_t = tonnes(v["kg"]) if v else tonnes(ytd["2026"]["kg"])
        eu_c = pct(v["cn_share"]) if v else pct(ytd["2026"]["cn_share"])
        series_rows.append(row(label, [eu_t, eu_c, tonnes(u["kg"]), pct(u["china_share"]), f'{u["unit_value"]:,.0f}', f"{price:,}" if price else "—"]))

    def others(shares, n=2, skip="China"):
        top = sorted(((k, v) for k, v in shares.items() if k != skip), key=lambda kv: -kv[1])[:n]
        return ", ".join(f"{k} {pct(v)}" for k, v in top)

    market_rows = [
        row("United States", ["US Census, three ten-digit metal lines, by weight", "2024", f'{tonnes(us["2024"]["kg"])} t', pct(us["2024"]["china_share"]), others(us["2024"]["shares"])]),
        row("European Union", ["Eurostat, CN 8112 92 95, by weight, imports from outside the EU", "2024", f'{tonnes(ey["2024"]["kg"])} t',
                               pct(ey["2024"]["cn_share"]), others(ey["2024"]["shares"])]),
        row("European Union, all sourcing", ["European Commission, own output plus imports, five-year average", "2016 to 2020", "not given",
                                             pct(ec["eu_sourcing"]["China"]), ", ".join(f"{k} {pct(v)}" for k, v in list(ec["eu_sourcing"].items())[1:])]),
        row("Japan", ["not opened", "—", "—", "—", "—"]),
        row("South Korea", ["not opened", "—", "—", "—", "—"]),
        row("India", ["not opened", "—", "—", "—", "—"]),
        row("China", ["own producer", "—", "—", "own producer", "—"]),
    ]
    items = c["no23"]["germanium_items"]
    item_rows = "\n".join(f'<tr><td lang="zh">{escape(i["zh"])}</td><td>{escape(i["en"])}</td><td>{escape(", ".join(i["codes"]))}</td></tr>' for i in items)

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code in tr["codes"]:
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'Other metals of heading 81.12, unwrought, powders, waste and scrap ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead,
                 inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(x)}</td>" for x in cells) + "</tr>")

    bw = r["basket_world_2024"]
    hubs = [(i + 1, n) for i, (n, _) in enumerate(bw["exporters"]) if n in ("Singapore", "China, Hong Kong SAR")]
    ordinal = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth"}
    re_exporters = " ".join(f'{"Hong Kong" if n == "China, Hong Kong SAR" else n}, the {ordinal[i]} exporter of the basket by value in {tyear}, '
                            f'is named as a producer of none of its metals in the germanium sources read here.' for i, n in hubs)
    mon = r["us_china_monthly"]
    ex = r["china_exports"]
    g2 = r["us_germanium_dioxide_2026"]
    d23 = ce["destinations_2023"]
    bal = e["balance"]
    ox = e["oxide"]["2025"]
    tg = inputs["eu_targets"]
    pcl = e["prodcom"]
    ep = e["episode"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": BYLINE_DATE[0], "date_text": BYLINE_DATE[1],
        "chart_eu": chart_eu(r), "est_rows": "\n".join(est_rows), "series_rows": "\n".join(series_rows), "market_rows": "\n".join(market_rows),
        "eu_rows": "\n".join(eu_rows), "ms_rows": "\n".join(ms_rows), "ep_rows": "\n".join(ep_rows), "pc_rows": "\n".join(pc_rows),
        "reg_rows": "\n".join(reg_rows), "line_rows": line_rows, "par_rows": par_rows, "st_items": st_items,
        "item_rows": item_rows, "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # production
        "usgs20": pct(ug["2020"]["china_share"]), "usgs20_cn": f'{ur["years"]["2020"]["China"] / 1000:g}', "usgs20_w": tonnes(ur["years"]["2020"]["world"], 0),
        "ofr22": pct(r["usgs_ofr"]["china_share_2022"]), "ofr22_cn": f'{o22["production_t"]["China"]}', "ofr22_w": f'{o22["total_t"]}',
        "ofr22_out": f'{o22["outside_china_t"]}', "ofr22_cap": f'{o22["total_capacity_t"]}', "ofr22_cap_cn": f'{o22["capacity_t"]["China"]}',
        "ofr22_be": f'{o22["production_t"]["Belgium"]}', "ofr22_be_cap": f'{o22["capacity_t"]["Belgium"]}', "ofr22_fi_cap": f'{o22["capacity_t"]["Finland"]}',
        "ofr23": pct(o23["china_share"]), "ofr23_cn": f'{o23["china_t"]}', "ofr23_cap": f'{o23["china_capacity_t"]}', "iea25": pct(iea["china_refining_share"]),
        "korea_zinc_t": f'{iea["korea_zinc_planned_capacity_t"]}',
        "bgs24": pct(bg["2024"]["china_share"]), "bgs24_cn": f'{bg["2024"]["china"]:.0f}', "bgs21_cn": f'{bg["2021"]["china"]:.0f}', "bgs20_cn": f'{bg["2020"]["china"]:.0f}',
        "bgs23_cn": f'{bg["2023"]["china"]:.0f}',
        "bgs24_us": f'{bg["2024"]["us"]}', "bgs24_ru": f'{bg["2024"]["russia"]}', "bgs2123": pct(r["bgs_china_share_2021_2023"]),
        "bgs_note": escape(pr["bgs"]["note_2018_2021"]),
        "ec_cn": pct(ec["global_supply"]["China"]), "ec_eu": pct(ec["eu_share_of_global_processing"]), "ec_src_cn": pct(ec["eu_sourcing"]["China"]),
        "ec_src_be": pct(ec["eu_sourcing"]["Belgium"]), "ec_src_de": pct(ec["eu_sourcing"]["Germany"]), "ec_ir": pct(ec["import_reliance"]), "ec_eol": pct(ec["eol_rir"]),
        "co23": tonnes(r["china_companies_2023_kg"]), "co22": tonnes(r["china_companies_2022_kg"]),
        "chihong_cap": tonnes(cs["Yunnan Chihong Zinc and Germanium"]["capacity_kg_yr"], 0),
        "ru_cap1": tonnes(pr["russia_capacity_kg_yr"]["Germanium and Applications"], 0), "ru_cap2": tonnes(pr["russia_capacity_kg_yr"]["JSC Germanium"], 0),
        "scrap30": pct(pr["scrap_share_2020"]),
        # China's exports
        "ex23": tonnes(ex["full_2023"]), "ex22": tonnes(ex["full_2022"]), "ex18": tonnes(ce["full_year"]["2018"]),
        "jas23_old": tonnes(ce["jan_sep_2023_earlier_estimate"]), "ex_fall": pct(ex["fall_2023_2025"]),
        "d23": ", ".join(f"{k} {pct(v)}" for k, v in d23.items()),
        # US
        "us_cn": pct(us["2024"]["china_share"]), "us_t": tonnes(us["2024"]["kg"]), "us_de": pct(us["2024"]["shares"]["Germany"]),
        "us_be": pct(us["2024"]["shares"]["Belgium"]), "us_cn_23": pct(us["2023"]["china_share"]),
        "us_t_25": tonnes(us["2025"]["kg"]), "us_t_26": tonnes(us["2026"]["kg"]),
        "us_uv_23": f'{us["2023"]["unit_value"]:,.0f}', "us_uv_26": f'{us["2026"]["unit_value"]:,.0f}',
        "us_top26": listing([n for n, _ in us["2026"]["top"]]),
        "rep_cn": pct(r["us_import_sources_reproduced_2021_2024"]["China"]), "rep_be": pct(r["us_import_sources_reproduced_2021_2024"]["Belgium"]),
        "rep_de": pct(r["us_import_sources_reproduced_2021_2024"]["Germany"]), "raw_cn": pct(r["us_raw_china_share_2021_2024"]),
        "usgs_cn": pct(uu["import_sources_metal_2021_2024"]["China"]), "usgs_be": pct(uu["import_sources_metal_2021_2024"]["Belgium"]),
        "usgs_de": pct(uu["import_sources_metal_2021_2024"]["Germany"]),
        "comb_be": pct(uu["import_sources_combined_2021_2024"]["Belgium"]), "comb_cn": pct(uu["import_sources_combined_2021_2024"]["China"]),
        "comb_ca": pct(uu["import_sources_combined_2021_2024"]["Canada"]), "comb_de": pct(uu["import_sources_combined_2021_2024"]["Germany"]),
        "ox_be": pct(uu["import_sources_dioxide_2021_2024"]["Belgium"]), "ox_ca": pct(uu["import_sources_dioxide_2021_2024"]["Canada"]),
        "excl_21": tonnes(us["2021"]["excluded_kg"]), "raw_21": tonnes(us["2021"]["raw_kg"]),
        "lowv": f'{inputs["us_census_metal"]["low_value_threshold_usd_per_kg"]:,}',
        "mon_aug23": f'{mon["aug_2023"]:,}', "mon_oct_dec23": f'{mon["oct_dec_2023"]:,}', "mon_25a": f'{mon["jan_apr_2025"]:,}', "mon_25b": f'{mon["may_oct_2025"]:,}',
        "mon_lull": f'{mon["nov_2025_may_2026"]:,}', "mon_26": f'{mon["jun_aug_2026"]:,}', "us_cn_kg_25": f'{us["2025"]["china_kg"]:,}',
        "us_debe_24": tonnes(r["us_de_be_2024_kg"]), "eu_x_us_24": tonnes(e["xdest"]["2024"]["US"]),
        "p_m_23": f'{uu["price_metal_usd_kg"]["2023"]:,}', "p_m_24": f'{uu["price_metal_usd_kg"]["2024"]:,}', "p_m_25": f'{uu["price_metal_usd_kg"]["2025"]:,}',
        "p_o_23": f'{uu["price_dioxide_usd_kg"]["2023"]:,}', "p_o_25": f'{uu["price_dioxide_usd_kg"]["2025"]:,}',
        "p_jan25": f'{uu["price_metal_usd_kg_2025_jan_oct"][0]:,}', "p_oct25": f'{uu["price_metal_usd_kg_2025_jan_oct"][1]:,}',
        "stock_disp": f'{uu["stockpile_fy2025"]["potential_disposals_gross_kg"]:,}',
        "usgs_imp_25": tonnes(uu["imports_metal_kg"]["2025"], 0),
        "g2_m": f'{g2["usd"] / 1e6:,.0f}', "g2_ca": pct(g2["canada_value_share"]), "g2_low_t": tonnes(g2["low_value_kg"], 0),
        "g2_low_c": listing([n for n in g2["low_value_countries"]]), "g2_cn": pct(g2["china_value_share"], 1),
        "us_basket": pct(r["us_basket_2024"]["value_share"]), "us_basket_w": pct(r["us_basket_2024"]["weight_share"], 1),
        "eu_basket": pct(r["eu_basket_2024"]["value_share"]), "eu_basket_w": pct(r["eu_basket_2024"]["weight_share"], 1),
        "basket_usd": f'{bw["world_usd"] / 1e6:,.0f}', "basket_cn": pct(bw["leader_share"]), "re_exporters": re_exporters,
        # EU
        "eu_t_24": tonnes(ey["2024"]["kg"]), "eu_t_25": tonnes(ey["2025"]["kg"]), "eu_t_26": tonnes(ytd["2026"]["kg"]),
        "eu_cn_24": pct(ey["2024"]["cn_share"]), "eu_cn_25": pct(ey["2025"]["cn_share"]), "eu_cn_26": pct(ytd["2026"]["cn_share"]),
        "eu_cn_23": pct(ey["2023"]["cn_share"]), "eu_cn_19": pct(ey["2019"]["cn_share"]),
        "eu_cn_22_t": tonnes(ey["2022"]["cn_kg"]), "eu_cn_23_t": tonnes(ey["2023"]["cn_kg"]), "eu_cn_24_t": tonnes(ey["2024"]["cn_kg"]), "eu_cn_25_t": tonnes(ey["2025"]["cn_kg"]),
        "eu_uv_23": f'{ey["2023"]["unit_value"]:,.0f}', "eu_uv_25": f'{ey["2025"]["unit_value"]:,.0f}', "eu_uv_26": f'{ytd["2026"]["eur"] / ytd["2026"]["kg"]:,.0f}',
        "eu_others_25": listing([f"{k} ({pct(v)})" for k, v in sorted(((k, v) for k, v in ey["2025"]["shares"].items() if k != "China"), key=lambda kv: -kv[1])[:2]]).replace("United States", "the United States"),
        "be_cn_24": tonnes(e["ms"]["BE"]["2024"]["cn"]), "be_cn_25": tonnes(e["ms"]["BE"]["2025"]["cn"]), "be_cn_26": f'{e["ms"]["BE"]["2026ytd"]["cn"]:,}',
        "be_t_24": tonnes(e["ms"]["BE"]["2024"]["kg"]), "be_t_25": tonnes(e["ms"]["BE"]["2025"]["kg"]),
        "de_cn_24": tonnes(e["ms"]["DE"]["2024"]["cn"]), "de_cn_25": tonnes(e["ms"]["DE"]["2025"]["cn"]), "de_cn_26": tonnes(e["ms"]["DE"]["2026ytd"]["cn"]),
        "x_t_25": tonnes(ey["2025"]["x_kg"]), "wx_t_25": tonnes(ey["2025"]["wx_kg"]), "w_t_25": tonnes(ey["2025"]["w_kg"]),
        "bal_x_25": tonnes(bal["2025"]["exp_kg"]), "bal_m_25": tonnes(bal["2025"]["imp_kg"]),
        "bal_x_eur_25": f'{bal["2025"]["exp_eur"] / 1e6:,.1f}', "bal_m_eur_25": f'{bal["2025"]["imp_eur"] / 1e6:,.1f}',
        "bal_x_24": tonnes(bal["2024"]["exp_kg"]), "bal_m_24": tonnes(bal["2024"]["imp_kg"]),
        "bal_x_hv_25": tonnes(bal["2025"]["exp_kg_hv"]), "bal_m_hv_25": tonnes(bal["2025"]["imp_kg_hv"]),
        "lowx_25": listing([f"{tonnes(kg)} tonnes to {d} at EUR {uv:,.0f} a kilogram" for d, kg, uv in e["low_value_exports"]["2025"]]),
        "x_t_26": tonnes(ytd["2026"]["x_kg"]), "x_eur_26": f'{ytd["2026"]["x_eur"] / 1e6:,.1f}', "m_eur_26": f'{ytd["2026"]["eur"] / 1e6:,.1f}',
        "x_us_24": pct(e["us_share_exports"]["2024"]), "x_us_25": pct(e["us_share_exports"]["2025"]),
        "ep_aug23": f'{ep["2023-08"]["cn"]:,}', "ep_sep23": f'{ep["2023-09"]["cn"]:,}', "ep_dec23_be": f'{ep["2023-12"]["BE"]:,}',
        "ep_apr25": f'{ep["2025-04"]["cn"]:,}', "ep_may25_o": f'{ep["2025-05"]["other_origins"]:,}', "ep_jun25_o": f'{ep["2025-06"]["other_origins"]:,}',
        "pc_eu_25": f'{pcl["2025"]["eu_kg"] / 1000:,.0f}', "pc_base_25": f'{pcl["2025"]["eu_base"] / 1000:,.0f}', "pc_eur_25": f'{pcl["2025"]["eu_eur"] / 1e6:,.0f}',
        "pc_de_25": f'{pcl["2025"]["de_kg"]:,}', "pc_de_eur_25": f'{pcl["2025"]["de_eur"]:,}', "pc_de_uv_25": f'{pcl["2025"]["de_eur"] / pcl["2025"]["de_kg"]:,.0f}',
        "ox_t_25": f'{ox["kg"] / 1e6:,.1f}', "ox_uv_25": f'{ox["eur"] / ox["kg"]:.1f}', "ox_c_25": tonnes(ox["central"]), "ox_ge_25": tonnes(ox["ge"]),
        "ox_lo_25": tonnes(ox["high"]), "ox_hi_25": tonnes(ox["low"]), "ox_main_25": listing([f'{name(x["origin"])} {x["kg"]:,} kg' for x in ox["main"]]),
        "sc_23_t": f'{e["scrap_line"]["2023"]["kg"] / 1e6:,.1f}', "sc_23_uv": f'{e["scrap_line"]["2023"]["eur"] / e["scrap_line"]["2023"]["kg"]:.1f}',
        "sc_25_t": tonnes(e["scrap_line"]["2025"]["kg"]),
        "tg_25": pct(tg["resourceeu"]["dependency_single_third_country_2025"]), "tg_30": pct(tg["resourceeu"]["projected_2030_with_projects"]),
        "tg_rmsp": pct(tg["rmsp"]["eu_dependency_processing"]), "q_rmsp": escape(tg["rmsp"]["quote"]),
        # controls
        "no23_purpose": escape(c["no23"]["purpose_clause"]), "no23_purpose_en": escape(c["no23"]["purpose_clause_en"]),
        "no23_clause": escape(c["no23"]["licence_clause"]), "no23_clause_en": escape(c["no23"]["licence_clause_en"]),
        "no23_force": escape(c["no23"]["in_force_clause"]),
        "no46_c1": escape(c["no46"]["clause1"]), "no46_c1_en": escape(c["no46"]["clause1_en"].rstrip(".;")),
        "no46_c2": escape(c["no46"]["clause2"]), "no46_c2_en": escape(c["no46"]["clause2_en"].rstrip(".;")),
        "no72": escape(c["no72"]["text"]), "no72_en": escape(c["no72"]["text_en"].rstrip(".;")), "no59": escape(c["no59"]["text"]), "no59_en": escape(c["no59"]["text_en"].rstrip(".;")),
        "ec_bgs": pct(inputs["atlas_export_controls_page"]["bgs_germanium_share_2021_2023"]),
        "ec_comb_cn": pct(inputs["atlas_export_controls_page"]["eu_china_share_before_combined"]),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: v for k, v in q.items()})
    labels = {"mcs2026_germanium": "USGS, germanium, 2026 edition", "mcs2025_germanium": "USGS, germanium, 2025 edition",
              "mcs2024_germanium": "USGS, germanium, 2024 edition", "mcs2023_germanium": "USGS, germanium, 2023 edition",
              "mcs2022_germanium": "USGS, germanium, 2022 edition", "myb2023_germanium": "USGS Minerals Yearbook 2023, germanium",
              "myb2021_germanium": "USGS Minerals Yearbook 2021, germanium", "myb2020_germanium": "USGS Minerals Yearbook 2020, germanium",
              "bgs_wms": "British Geological Survey, World Mineral Statistics", "ec_crm_2023": "European Commission, critical raw materials study 2023",
              "mofcom_2023_23": "MOFCOM and GAC, Announcement 2023 No. 23", "mofcom_2024_46": "MOFCOM, Announcement 2024 No. 46",
              "mofcom_2025_72": "MOFCOM, Announcement 2025 No. 72", "mofcom_2026_59": "MOFCOM, Announcement 2026 No. 59",
              "mofcom_2026_list": "MOFCOM, 2026 announcements", "census": "US Census Bureau", "comext": "Eurostat Comext",
              "wco_2017_ch81": "WCO, HS 2017, Chapter 81", "wco_2022_ch81": "WCO, HS 2022, Chapter 81", "baci": "CEPII BACI V202601",
              "ofr_2024_1057": "USGS Open-File Report 2024-1057", "ofr_2026_1018": "USGS Open-File Report 2026-1018", "iea_gcmo_2026": "IEA, Global Critical Minerals Outlook 2026",
              "cn_2026": "Combined Nomenclature 2026", "prodcom": "Eurostat PRODCOM", "usgs_be": "USGS Minerals Yearbook 2024, Belgium",
              "usgs_de": "USGS Minerals Yearbook 2024, Germany", "crma_2025": "European Commission, strategic projects, March 2025",
              "crma_2026": "European Commission, strategic projects, October 2026", "ec_resourceeu": "European Commission, RESourceEU factsheet",
              "ec_rmsp_ge": "European Commission, germanium factsheet", "umicore_projects": "Umicore, 26 March 2025", "umicore_sourcing": "Umicore, germanium sourcing",
              "umicore_stl": "Umicore, 8 May 2024", "umicore_cmd": "Umicore, Capital Markets Day 2025", "umicore_fy2025_call": "Umicore, results call of 20 February 2026",
              "umicore_ar2025": "Umicore, annual report 2025", "umicore_hy2026": "Umicore, half-year results 2026", "trafigura": "Trafigura, 7 May 2026",
              "gtk": "Geological surveys of Finland and Sweden", "fivenplus_aif": "5N Plus, Annual Information Form 2025", "esa_2022": "European Space Agency, 2022",
              "capmad_2026": "CapMad (press), 31 July 2026"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    leftover = re.findall(r"\$[a-z_]+\b", page)
    need(not leftover, f"unfilled template names {leftover[:5]}")
    return page


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    bg, ug, ey, u = results["bgs"], results["usgs_refinery"], results["eu"]["years"], results["us_metal_imports"]
    lo, hi = inputs["production"]["usgs_refinery"]["world_range_2023_kg"]
    data = {
        "title": "Germanium", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Germanium metal and compounds (fibre optics, infrared optics, space solar cells)",
            "stage": "By-product recovery from zinc residues and coal ash, and refining",
            "mechanism": "byproduct",
            "physics": (f'Recovered from zinc-refining residues and coal fly ash. Most producers do not publish output: USGS puts world output at '
                        f'{lo / 1000:.0f} to {hi / 1000:.0f} t in 2023, from industry reports, and primary output at '
                        f'{inputs["production"]["usgs_ofr_2022_primary"]["total_t"]} t in 2022 with a high degree of uncertainty. In 2023 two Chinese producers '
                        f'reported {results["china_companies_2023_kg"] / 1000:.1f} t of germanium in products (company statements)'),
            "holder": "China",
            "share": (f'Estimates of output: {pct(ug["2020"]["china_share"])} (USGS, 2020, primary and secondary) to {pct(bg["2024"]["china_share"])} '
                      f'(BGS, 2024, three countries recorded); {pct(results["usgs_ofr"]["china_share_2022"])} of primary output (USGS, 2022); '
                      f'{pct(ey["2024"]["cn_share"])} of EU and {pct(u["2024"]["china_share"])} of US germanium metal imports by weight (2024)'),
            "control": "Licence required since 1 Aug 2023; US refusal in principle suspended to 27 Jan 2027",
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    page = render(inputs, results)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=lambda x: dict(x)) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    b = results["eu"]["balance"]["2025"]
    print("wrote germanium_chain.json and germanium-chain.html: China %s of EU imports in 2024, %s in 2025; EU exports EUR %.1f million against imports EUR %.1f million in 2025"
          % (pct(ey["2024"]["cn_share"]), pct(ey["2025"]["cn_share"]), b["exp_eur"] / 1e6, b["imp_eur"] / 1e6))


if __name__ == "__main__":
    build()
