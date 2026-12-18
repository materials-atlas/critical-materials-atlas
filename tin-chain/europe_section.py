"""Europe's own record of tin, for the tin study: EU trade by origin and member state, EU output, the plants, what the
customs lines hold, tin inside imported goods (Modelled), the 2024 Indonesian licence delay as seen in EU imports, the
three layers (world production, EU imports, documented sourcing links) and the cross-check against the two EU
reference sources.

Helper module of record_tin.py. It reads only files in tin-chain/data (written by fetch_comext_bulk_tin.py and
fetch_tin_eu.py, and the transcribed europe_inputs.json and sourcing_links.json); no network. Every number the page
prints from these files is computed here, and `checks()` stops the build with a plain message when a sentence of the
page would no longer match. Run alone it prints a short summary and writes nothing.
"""
from __future__ import annotations

import csv
from html import escape
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
YEARS = ["2019", "2020", "2021", "2022", "2023", "2024", "2025"]
Y, Y0 = "2025", "2019"
NAVY, TEAL, AMBER, GREY, INK = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
LINES = {
    "26090000": "Tin ores and concentrates", "26209940": "Slag, ash and residues containing mainly tin",
    "80011000": "Unwrought tin, not alloyed", "80012000": "Unwrought tin alloys", "80020000": "Tin waste and scrap",
    "80030000": "Tin bars, rods, profiles and wire", "80070080": "Other articles of tin", "28273910": "Tin chlorides",
}


# ------------------------------------------------------------------ loading

def _csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def load():
    annual = {}
    for r in _csv("eu_annual.csv"):
        annual.setdefault((r["cn8"], r["period"], r["flow"]), {})[r["origin"]] = (int(r["kg"]), int(r["eur"]))
    members = {}
    for r in _csv("eu_members_annual.csv"):
        members.setdefault((r["cn8"], r["period"]), {}).setdefault(r["importer"], {})[r["origin"]] = (int(r["kg"]), int(r["eur"]))
    exporters = {}
    for r in _csv("eu_members_exports.csv"):
        exporters.setdefault((r["cn8"], r["period"]), {}).setdefault(r["exporter"], {})[r["destination"]] = (int(r["kg"]), int(r["eur"]))
    intra = {}
    for r in _csv("eu_intra_trade.csv"):
        intra[(r["cn8"], r["period"], r["importer"], r["origin"])] = (int(r["kg"]), int(r["eur"]))
    monthly = {}
    for r in _csv("eu_monthly.csv"):
        monthly.setdefault((r["cn8"], r["month"]), {})[r["origin"]] = (int(r["kg"]), int(r["eur"]))
    mm = {}
    for r in _csv("eu_members_monthly.csv"):
        mm.setdefault(r["month"], {}).setdefault(r["importer"], {})[r["origin"]] = (int(r["kg"]), int(r["eur"]))
    proc = {}
    for r in _csv("eu_procedure.csv"):
        key = (r["cn8"], r["period"], r["procedure"])
        proc[key] = proc.get(key, 0) + int(r["kg"])
    return {"annual": annual, "members": members, "exporters": exporters, "intra": intra, "monthly": monthly, "mm": mm,
            "proc": proc, "prodcom": json.loads((DATA / "prodcom.json").read_text(encoding="utf-8")),
            "meta": json.loads((DATA / "comext_meta.json").read_text(encoding="utf-8")),
            "x": json.loads((DATA / "europe_inputs.json").read_text(encoding="utf-8")),
            "links": json.loads((DATA / "sourcing_links.json").read_text(encoding="utf-8"))}


# ------------------------------------------------------------------ helpers

def tot(d, code, per, flow="import"):
    rec = d["annual"].get((code, per, flow), {})
    return rec.get("Extra-EU total", (0, 0))


def origin_shares(d, code, per, flow="import"):
    rec = d["annual"].get((code, per, flow), {})
    kg, eur = rec.get("Extra-EU total", (0, 0))
    out = {o: {"kg": v[0], "eur": v[1], "share": v[0] / kg if kg else 0, "share_value": v[1] / eur if eur else 0,
               "unit_value": v[1] / v[0] if v[0] else None}
           for o, v in rec.items() if o != "Extra-EU total"}
    return kg, eur, dict(sorted(out.items(), key=lambda x: -x[1]["kg"]))


def member_totals(d, code, per):
    rec = d["members"].get((code, per), {})
    return {m: o.get("Extra-EU total", (0, 0))[0] for m, o in rec.items()}


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pc(x):
    """Share for tables: one decimal below 10%."""
    if x is None:
        return "not available"
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if (x < 0.1 or 0.99 < x < 1) else pct(x)


def t(kg):
    return f"{kg / 1000:,.0f}"


def row(label, cells):
    return (f'<tr><th scope="row">{escape(str(label))}</th>' + "".join(f'<td class="n">{escape(str(c))}</td>' for c in cells)
            + "</tr>")


def table(caption, aria, head, rows, first="Item"):
    hs = "".join(f'<th scope="col">{escape(h)}</th>' for h in head)
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(aria, quote=True)}"><table>'
            f'<caption>{caption}</caption><thead><tr><th scope="col">{escape(first)}</th>{hs}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def prodcom_q(d, key, year, reporter="EU27_2020"):
    cell = d["prodcom"]["products"].get(key, {}).get("years", {}).get(year, {}).get(reporter, {})
    return cell.get("PRODQNT"), cell.get("PQNTFLAG"), cell.get("PQNTBASE")


# ------------------------------------------------------------------ evaluation

def evaluate(d):
    x = d["x"]
    r = {}
    # 1. balance of refined tin: PRODCOM output + imports - exports (all 8001 10 / 24.43.13.30, kg)
    bal = {}
    for y in YEARS:
        q, flag, base = prodcom_q(d, "unwrought", y)
        imp, exp_ = tot(d, "80011000", y)[0], tot(d, "80011000", y, "export")[0]
        app = q + imp - exp_
        bal[y] = {"production_kg": q, "flag": flag, "rounding_base_kg": base, "imports_kg": imp, "exports_kg": exp_,
                  "apparent_kg": app, "net_import_reliance": (imp - exp_) / app, "own_share": q / app}
    r["balance"] = bal
    rm = x["rmis"]["refined_by_member_t"]
    r["rmis_vs_prodcom"] = {y: {"rmis_t": sum(rm[y].values()), "prodcom_t": bal[y]["production_kg"] / 1000}
                            for y in ("2019", "2020", "2021")}
    # 2. origins of refined tin
    ori = {}
    for per in YEARS + [p for (c, p, f) in d["annual"] if c == "80011000" and "-" in p][:1]:
        kg, eur, sh = origin_shares(d, "80011000", per)
        ori[per] = {"kg": kg, "eur": eur, "unit_value": eur / kg, "origins": sh}
    r["origins"] = ori
    r["partial_period"] = [p for p in ori if "-" in p][0]
    # concentration: largest origin share, HHI by mass
    r["largest"] = {p: max(((o, v["share"]) for o, v in ori[p]["origins"].items() if o != "Other origins"), key=lambda z: z[1])
                    for p in ori}
    r["hhi"] = {p: sum(v["share"] ** 2 for o, v in ori[p]["origins"].items() if o != "Other origins") for p in ori}
    # 3. member states importing refined tin
    mt = member_totals(d, "80011000", Y)
    mtot = sum(mt.values())
    r["members_2025"] = {m: {"kg": v, "share": v / mtot,
                             "top": max(((o, k[0]) for o, k in d["members"][("80011000", Y)][m].items()
                                         if o not in ("Extra-EU total", "Other origins")), key=lambda z: z[1], default=(None, 0))}
                         for m, v in sorted(mt.items(), key=lambda z: -z[1])}
    # 4. procedures: share of refined tin imported under inward processing
    ip = sum(v for (c, p, pr), v in d["proc"].items() if c == "80011000" and pr == "inward_processing")
    alltin = sum(v for (c, p, pr), v in d["proc"].items() if c == "80011000")
    r["inward_processing_share_all_years"] = ip / alltin
    # 5. other tin lines in 2025
    other = {}
    for code in LINES:
        kg, eur, sh = origin_shares(d, code, Y)
        ex = tot(d, code, Y, "export")[0]
        mt_ = member_totals(d, code, Y)
        lead_m = max(mt_.items(), key=lambda z: z[1]) if mt_ else (None, 0)
        lead_o = next((o for o in sh if o != "Other origins"), None)
        other[code] = {"imports_kg": kg, "exports_kg": ex, "eur": eur, "unit_value": eur / kg if kg else None,
                       "lead_origin": lead_o, "lead_origin_share": sh[lead_o]["share"] if lead_o else None,
                       "lead_member": lead_m[0], "lead_member_share": lead_m[1] / sum(mt_.values()) if mt_ else None}
    r["lines_2025"] = other
    # intra-EU links visible in trade
    def intra(code, per, imp, org):
        return d["intra"].get((code, per, imp, org), (0, 0))[0]
    r["spain_to_belgium_alloys"] = {y: intra("80012000", y, "Belgium", "Spain") for y in YEARS}
    r["poland_ore_from_peru"] = {y: d["members"].get(("26090000", y), {}).get("Poland", {}).get("Peru", (0, 0))[0] for y in YEARS}
    r["poland_alloys_from_uae"] = {y: d["members"].get(("80012000", y), {}).get("Poland", {}).get("United Arab Emirates", (0, 0))[0]
                                   for y in YEARS}
    r["residues_from_us"] = {y: sum(o.get("United States", (0, 0))[0] for o in d["members"].get(("26209940", y), {}).values())
                             for y in YEARS}
    # 6. grade signal: unit values of 8001 20 by origin against 8001 10
    alloys = {}
    for per in ("2019", "2022", Y):
        kg, eur, sh = origin_shares(d, "80012000", per)
        uv_tin = ori[per]["unit_value"]
        alloys[per] = {"kg": kg, "uv_tin": uv_tin,
                       "origins": {o: {"share": v["share"], "unit_value": v["unit_value"], "ratio": v["unit_value"] / uv_tin}
                                   for o, v in list(sh.items())[:6] if v["kg"] > 0}}
    r["alloy_grades"] = alloys
    # 7. tin content of the tin lines (Modelled), 2025
    sc = x["scrreen"]
    uv = ori[Y]["unit_value"]
    al = r["alloy_grades"][Y]
    low_uv = sum(v["share"] for v in al["origins"].values() if v["ratio"] < 0.5)
    content = {
        "80011000": {"low": 0.99, "high": 1.0, "basis": "legal minimum of 99% tin (chapter 80 subheading note); unit values by origin within a narrow band"},
        "80012000": {"low": sc["solder_tinlead_tin"], "high": sc["solder_leadfree_tin"],
                     "basis": "tin-lead solder 60% tin to lead-free solder 95% tin (SCRREEN); tin predominates by legal definition"},
        "26090000": {"low": 0.40, "high": sc["concentrate_tin"],
                     "basis": "about 70% tin for a cassiterite concentrate (SCRREEN, citing Geoscience Australia); low case 40%, an assumption"},
    }
    tin_in = {}
    for code, c in content.items():
        kg = tot(d, code, Y)[0]
        tin_in[code] = {"line_kg": kg, "tin_low_kg": kg * c["low"], "tin_high_kg": kg * c["high"], **c}
    r["content"] = tin_in
    r["alloy_low_value_share"] = low_uv
    # 8. tin inside goods (Modelled), 2025, one input at a time
    pv = x["pv"]
    pv_low = pv["topcon_tin_share_laminate"] * pv["topcon_unframed_kg_m2"] / pv["topcon_framed_kg_m2"]
    pv_high = pv["perc_tin_share_laminate"] * pv["perc_unframed_kg_m2"] / pv["perc_framed_kg_m2"]
    tp_low, tp_high = sc["tinplate_tin"]
    goods = []

    def good(name, codes, low, high, source, cls, note=""):
        imp = sum(tot(d, c, Y)[0] for c in codes)
        exp_ = sum(tot(d, c, Y, "export")[0] for c in codes)
        cn = sum(d["annual"].get((c, Y, "import"), {}).get("China", (0, 0))[0] for c in codes)
        goods.append({"good": name, "codes": codes, "imports_kg": imp, "exports_kg": exp_, "china_share": cn / imp if imp else 0,
                      "low": low, "high": high, "tin_imp_low_kg": imp * low, "tin_imp_high_kg": imp * high,
                      "tin_exp_low_kg": exp_ * low, "tin_exp_high_kg": exp_ * high, "source": source, "class": cls, "note": note})

    good("Photovoltaic modules", ["85414300"], pv_low, pv_high, "iea_pvps_lci",
         "life-cycle inventory", "TOPCon glass-glass (low) to PERC glass-foil (high), framed module mass")
    good("Tinplate, flat-rolled, under 0.5 mm, 600 mm or wider", ["72101220"], tp_low, tp_high, "scrreen",
         "literature range quoted by an EU project", "average tin content of tinned steel sheet, 0.5% to 2%")
    good("Other tinned flat-rolled steel (thick, other, narrow, varnished)", ["72101100", "72101280", "72121010", "72121090",
                                                                             "72107010", "72124020"],
         0.0, tp_high, "scrreen", "range: no tin (chromium-coated lines share the code) to the tinplate maximum",
         "the varnished lines also hold chromium-coated steel")
    # solder lines: only rows priced like tin solder are counted
    for code, name in (("83113000", "Cored wire and coated rods for soldering, brazing or welding"),
                       ("38101000", "Soldering pastes and powders, and pickling preparations")):
        kg, eur, sh = origin_shares(d, code, Y)
        solder_kg = sum(v["kg"] for o, v in sh.items() if v["unit_value"] and v["unit_value"] >= 0.5 * uv)
        exp_kg = tot(d, code, Y, "export")[0]
        cn = sh.get("China", {"kg": 0})["kg"]
        low = sc["solder_tinlead_tin"] * (0.875 if code == "38101000" else 1.0)
        high = sc["solder_leadfree_tin"] * (0.901 if code == "38101000" else 1.0)
        goods.append({"good": name, "codes": [code], "imports_kg": kg, "exports_kg": exp_kg, "china_share": cn / kg if kg else 0,
                      "low": low * solder_kg / kg, "high": high * solder_kg / kg,
                      "tin_imp_low_kg": solder_kg * low, "tin_imp_high_kg": solder_kg * high,
                      "tin_exp_low_kg": 0, "tin_exp_high_kg": 0, "solder_priced_kg": solder_kg,
                      "source": "scrreen", "class": "unit-value split (Modelled) and solder grades (SCRREEN)",
                      "note": f"only origins whose unit value is at least half that of refined tin ({uv:.1f} EUR/kg) are counted as solder"
                              + ("; metal content 87.5% to 90.1% (TARIC 3810 10 00 10)" if code == "38101000" else "")})
    r["goods"] = goods
    nofactor = []
    for name, codes in (("Lead-acid batteries", ["85071020", "85071080", "85072020", "85072080"]),
                        ("Printed circuits (bare boards)", ["85340011", "85340019", "85340090"]),
                        ("Bronze, unwrought (copper-tin alloys)", ["74032200"]),
                        ("Bronze strip", ["74093100", "74093900"]),
                        ("Steel cans closed by soldering or crimping", ["73102111", "73102119", "73102191", "73102199"])):
        imp = sum(tot(d, c, Y)[0] for c in codes)
        exp_ = sum(tot(d, c, Y, "export")[0] for c in codes)
        nofactor.append({"good": name, "codes": codes, "imports_kg": imp, "exports_kg": exp_})
    r["no_factor"] = nofactor
    gl = sum(g["tin_imp_low_kg"] for g in goods)
    gh = sum(g["tin_imp_high_kg"] for g in goods)
    r["goods_total"] = {"imports_low_kg": gl, "imports_high_kg": gh,
                        "exports_low_kg": sum(g["tin_exp_low_kg"] for g in goods),
                        "exports_high_kg": sum(g["tin_exp_high_kg"] for g in goods),
                        "refined_imports_kg": tot(d, "80011000", Y)[0]}
    for g in goods:   # solder rows priced like tin solder exclude China's low-priced rows, so China's tin there is counted as nil
        g["china_tin_share"] = 0.0 if "solder_priced_kg" in g else g["china_share"]
    r["goods_china"] = {"low_kg": sum(g["tin_imp_low_kg"] * g["china_tin_share"] for g in goods),
                        "high_kg": sum(g["tin_imp_high_kg"] * g["china_tin_share"] for g in goods)}
    r["intra_refined"] = {(o, i): d["intra"].get(("80011000", Y, i, o), (0, 0))[0]
                          for o, i in (("Netherlands", "Germany"), ("Belgium", "Germany"), ("Belgium", "France"), ("Netherlands", "France"))}
    r["pv"] = next(g for g in goods if g["codes"] == ["85414300"])
    r["tinplate"] = next(g for g in goods if g["codes"] == ["72101220"])
    # 9. the 2024 episode: Indonesian refined tin in EU imports, monthly
    months = [m for (c, m) in d["monthly"] if c == "80011000" and "2023-07" <= m <= "2024-12"]
    ep = {}
    for m in sorted(months):
        rec = d["monthly"][("80011000", m)]
        total = rec["Extra-EU total"][0]
        idn = rec.get("Indonesia", (0, 0))
        ep[m] = {"total_kg": total, "indonesia_kg": idn[0], "indonesia_share": idn[0] / total,
                 "unit_value_total": rec["Extra-EU total"][1] / total}
    r["episode"] = ep
    base = ["2023-07", "2023-08", "2023-09", "2023-10", "2023-11"]
    trough = ["2024-03", "2024-04"]
    r["episode_base_indonesia_kg"] = sum(ep[m]["indonesia_kg"] for m in base) / len(base)
    r["episode_trough_indonesia_kg"] = sum(ep[m]["indonesia_kg"] for m in trough) / len(trough)
    r["episode_base_total_kg"] = sum(ep[m]["total_kg"] for m in base) / len(base)
    r["episode_trough_total_kg"] = sum(ep[m]["total_kg"] for m in trough) / len(trough)
    rise = {}
    for m in base + trough:
        for o, v in d["monthly"][("80011000", m)].items():
            if o in ("Extra-EU total", "Indonesia", "Other origins"):
                continue
            rise.setdefault(o, [0, 0])
            rise[o][0 if m in base else 1] += v[0]
    r["episode_rise"] = sorted(((o, v[1] / len(trough) - v[0] / len(base)) for o, v in rise.items()), key=lambda z: -z[1])[:3]
    nl = {m: d["mm"].get(m, {}).get("Netherlands", {}).get("Indonesia", (0, 0))[0] for m in base + trough}
    r["episode_nl"] = {"base_kg": sum(nl[m] for m in base) / len(base), "trough_kg": sum(nl[m] for m in trough) / len(trough)}
    # 10. three layers
    usgs_smelter_cn = None  # filled by record_tin.py from the world section
    r["layers_eu"] = {
        "concentrate": {"imports_kg": tot(d, "26090000", Y)[0], "lead": other["26090000"]["lead_origin"],
                        "lead_share": other["26090000"]["lead_origin_share"]},
        "refined": {"china": ori[Y]["origins"].get("China", {}).get("share"), "china_value": ori[Y]["origins"].get("China", {}).get("share_value"),
                    "lead": r["largest"][Y][0], "lead_share": r["largest"][Y][1]},
        "alloys": {"lead": other["80012000"]["lead_origin"], "lead_share": other["80012000"]["lead_origin_share"],
                   "china": origin_shares(d, "80012000", Y)[2].get("China", {}).get("share", 0)},
        "tinplate": {"china": r["tinplate"]["china_share"]},
        "pv": {"china": r["pv"]["china_share"]},
    }
    links = d["links"]["links"]
    def lc(stage):
        ls = [l for l in links if l["stage"] == stage and l["europe"]]
        return {"links": len(ls), "named": sum(1 for l in ls if l["seller_country"] != "not stated"),
                "china": sum(1 for l in ls if l["china"] and l["relation"] != "ownership"),
                "china_owner": sum(1 for l in ls if l["china"] and l["relation"] == "ownership")}
    r["layer3"] = {s: lc(s) for s in ("concentrate", "refined tin", "tin alloys and solder", "tinplate")}
    r["links_total"] = len(links)
    r["links_europe"] = sum(1 for l in links if l["europe"])
    r["links_by_class"] = {}
    for l in links:
        r["links_by_class"][l["class"]] = r["links_by_class"].get(l["class"], 0) + 1
    nk = x["nokia_2022"]
    r["nokia"] = {"total": nk["tin_smelters"], "china": nk["by_country"]["China"], "indonesia": nk["by_country"]["Indonesia"],
                  "eu": len(nk["eu_smelters"])}
    # 11. reference sources
    r["scrreen_check"] = {"apparent_2019_t": bal["2019"]["apparent_kg"] / 1000, "scrreen_t": x["scrreen"]["apparent_consumption_refined_t"],
                          "reliance_2019": bal["2019"]["net_import_reliance"], "scrreen_reliance": x["scrreen"]["import_reliance"],
                          "indonesia_2019_20": (ori["2019"]["origins"]["Indonesia"]["kg"] + ori["2020"]["origins"]["Indonesia"]["kg"])
                          / (ori["2019"]["kg"] + ori["2020"]["kg"])}
    return r


# ------------------------------------------------------------------ checks

def checks(d, r):
    b, o, x = r["balance"], r["origins"], d["x"]
    tests = [
        (b[Y]["production_kg"] == 15_000_000 and b[Y]["flag"] == ":R", "PRODCOM EU output of unwrought tin in 2025 is no longer a rounded 15,000 t"),
        (round(b[Y]["imports_kg"] / 1e6, 1) == 29.3 and round(b["2019"]["imports_kg"] / 1e6, 1) == 39.5,
         "EU imports of refined tin no longer read 39.5 kt (2019) and 29.3 kt (2025)"),
        (round(100 * b[Y]["net_import_reliance"]) == 61 and round(100 * b["2019"]["net_import_reliance"]) == 71,
         "the EU net import reliance for refined tin no longer reads 71% (2019) and 61% (2025)"),
        (all(abs(v["rmis_t"] / v["prodcom_t"] - 1) < 0.02 for v in r["rmis_vs_prodcom"].values()),
         "RMIS and PRODCOM no longer agree within 2% on EU refined output 2019 to 2021"),
        (r["largest"][Y] [0] == "Indonesia" and round(100 * r["largest"][Y][1]) == 26, "Indonesia is no longer the largest origin with 26% in 2025"),
        (round(100 * o[Y]["origins"]["China"]["share"]) == 13 and round(100 * o["2019"]["origins"]["China"]["share"]) == 6,
         "China's share of EU refined tin imports no longer reads 6% (2019) and 13% (2025)"),
        (round(100 * o["2019"]["origins"]["Indonesia"]["share"]) == 32 and r["largest"]["2024"][0] == "Brazil",
         "Indonesia's 2019 share or the 2024 leader (Brazil) has changed"),
        (max(v["share"] for k, v in o[Y]["origins"].items() if k != "Other origins") < 0.30, "an origin now holds 30% or more in 2025"),
        (list(r["members_2025"])[0] == "Netherlands" and round(100 * r["members_2025"]["Netherlands"]["share"]) == 40,
         "the Netherlands no longer take 40% of EU refined tin imports in 2025"),
        (r["inward_processing_share_all_years"] < 0.005, "inward processing is no longer negligible for refined tin"),
        (r["lines_2025"]["26090000"]["imports_kg"] < 500_000 and r["lines_2025"]["26090000"]["lead_origin"] == "Peru"
         and r["lines_2025"]["26090000"]["lead_member"] == "Poland", "EU ore imports no longer read under 500 t, from Peru, into Poland"),
        (r["spain_to_belgium_alloys"][Y] > 5_000_000, "arrivals of tin alloys in Belgium from Spain are no longer above 5,000 t"),
        (r["poland_alloys_from_uae"][Y] > 500_000, "Polish imports of tin alloys from the UAE are no longer above 500 t"),
        (r["alloy_grades"]["2019"]["origins"]["Indonesia"]["ratio"] < 0.15, "Indonesian tin alloys of 2019 are no longer priced under 15% of refined tin"),
        (round(r["pv"]["china_share"], 2) == 0.99, "China no longer supplies 99% of EU photovoltaic module imports by mass"),
        (r["goods_total"]["imports_low_kg"] > 0.1 * r["goods_total"]["refined_imports_kg"],
         "the low estimate of tin inside imported goods is no longer above a tenth of refined tin imports"),
        (r["pv"]["tin_imp_high_kg"] > r["tinplate"]["tin_imp_low_kg"], "the PV high case is no longer above the tinplate low case"),
        (r["episode"]["2024-04"]["indonesia_kg"] < 100_000 and r["episode"]["2024-03"]["indonesia_kg"] < 300_000,
         "EU imports from Indonesia no longer fell below 300 t in March and 100 t in April 2024"),
        (r["episode_trough_total_kg"] > 0.9 * r["episode_base_total_kg"], "total EU imports no longer held within 10% during the trough"),
        (all(max(v["share"] for k, v in o[p]["origins"].items() if k != "Other origins") < 0.30 for p in ("2023", "2024", "2025", r["partial_period"])),
         "an origin held 30% or more in a year from 2023"),
        (r["goods_china"]["low_kg"] > 0.5 * r["goods_total"]["imports_low_kg"] and r["goods_china"]["high_kg"] > 0.5 * r["goods_total"]["imports_high_kg"],
         "goods from China no longer carry more than half of the estimated tin inside goods"),
        (r["intra_refined"][("Netherlands", "Germany")] > 3_000_000 and r["intra_refined"][("Belgium", "Germany")] > 3_000_000,
         "onward shipments of refined tin from the Netherlands and Belgium to Germany are no longer above 3,000 t each"),
        (abs(r["pv"]["imports_kg"] / 1000 / x["sister_checks"]["solar_chain_pv_2025_t"] - 1) < 0.001
         and round(r["pv"]["china_share"], 3) == x["sister_checks"]["solar_chain_cn_share_mass_2025"],
         "EU imports of PV modules no longer agree within 0.1% with the solar study"),
        (sum(1 for k, v in o[Y]["origins"].items() if k != "Other origins" and v["share"] >= 0.05) >= 5,
         "fewer than five origins now hold 5% or more of EU refined tin imports in 2025 (the answer says at least five)"),
        (r["episode"]["2024-04"]["total_kg"] > r["episode_trough_total_kg"],
         "April 2024 alone is no longer above the March-April average (the episode sentence gives both)"),
        (r["tinplate"]["exports_kg"] > r["tinplate"]["imports_kg"], "the EU no longer exports more wide tinplate than it imports"),
        (sum(x["rmis"]["refined_by_member_t"]["2021"].values()) > 0
         and (x["rmis"]["refined_by_member_t"]["2021"]["Belgium"] + x["rmis"]["refined_by_member_t"]["2021"]["Poland"])
         / sum(x["rmis"]["refined_by_member_t"]["2021"].values()) > 0.99,
         "RMIS no longer puts more than 99% of EU refined tin output of 2021 in Belgium and Poland"),
        (r["tinplate"]["tin_imp_high_kg"] > r["pv"]["tin_imp_high_kg"] and r["tinplate"]["tin_imp_low_kg"] > r["pv"]["tin_imp_low_kg"],
         "tinplate no longer carries more tin than PV modules in both cases"),
        (r["nokia"] == {"total": 81, "china": 14, "indonesia": 30, "eu": 4}, "the Nokia smelter counts have changed"),
        (x["tinplate_case"]["china_share"]["IP"] == 0.234, "the tinplate case share has changed"),
        (abs(r["scrreen_check"]["apparent_2019_t"] / r["scrreen_check"]["scrreen_t"] - 1) < 0.05,
         "2019 apparent consumption is no longer within 5% of the SCRREEN 2016-2020 average"),
    ]
    for ok, msg in tests:
        if not ok:
            raise SystemExit("tin page (Europe section) no longer matches the data: " + msg)


# ------------------------------------------------------------------ rendering

def chart_origins(r):
    """Stacked bars: EU-27 imports of refined tin by origin, 2019 to 2025, thousand tonnes."""
    order = ["Indonesia", "Brazil", "Peru", "Bolivia", "China", "Thailand", "Malaysia"]
    cols = {"Indonesia": NAVY, "China": AMBER, "Brazil": TEAL, "Peru": "#4f8f8a", "Bolivia": "#7fb0ab", "Thailand": "#8a9da3",
            "Malaysia": "#c3cdd0", "Other": GREY}
    W, H, left, top, bw, gap = 640, 300, 44, 18, 54, 22
    scale = 220 / 40000
    parts = []
    for i, y in enumerate(YEARS):
        x0 = left + i * (bw + gap)
        o = r["origins"][y]["origins"]
        yb = top + 220
        rest = r["origins"][y]["kg"]
        for name in order + ["Other"]:
            kg = o.get(name, {}).get("kg", 0) if name != "Other" else rest
            if name != "Other":
                rest -= kg
            h = kg / 1000 * scale * 1000 / 1000
            h = kg * scale / 1000
            if h <= 0:
                continue
            yb -= h
            parts.append(f'<rect x="{x0}" y="{yb:.1f}" width="{bw}" height="{h:.1f}" fill="{cols[name]}"><title>{y}, {escape(name)}: '
                         f'{kg / 1000:,.0f} t ({pct(kg / r["origins"][y]["kg"])})</title></rect>')
        parts.append(f'<text x="{x0 + bw / 2}" y="{yb - 4:.1f}" text-anchor="middle" font-size="11" fill="{INK}">{r["origins"][y]["kg"] / 1e6:.1f}</text>')
        parts.append(f'<text x="{x0 + bw / 2}" y="{top + 236}" text-anchor="middle" font-size="11" fill="{INK}">{y}</text>')
    legend = "".join(f'<rect x="{left + i * 82}" y="{H - 30}" width="10" height="10" fill="{cols[n]}"/>'
                     f'<text x="{left + i * 82 + 14}" y="{H - 21}" font-size="11" fill="{INK}">{n}</text>'
                     for i, n in enumerate(order + ["Other"]))
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="EU-27 imports of refined tin by origin, 2019 to 2025" style="{FONT};width:100%;height:auto">'
            + "".join(parts) + legend + "</svg>")


def chart_episode(r):
    W, H, left, top = 640, 240, 44, 16
    ms = sorted(r["episode"])
    bw = (W - left - 10) / len(ms) - 4
    scale = 170 / 3000
    parts = []
    for i, m in enumerate(ms):
        e = r["episode"][m]
        x0 = left + i * (bw + 4)
        ht = e["total_kg"] / 1000 * scale
        hi = e["indonesia_kg"] / 1000 * scale
        parts.append(f'<rect x="{x0:.1f}" y="{top + 170 - ht:.1f}" width="{bw:.1f}" height="{ht:.1f}" fill="{GREY}"><title>{m}: all origins '
                     f'{e["total_kg"] / 1000:,.0f} t</title></rect>')
        parts.append(f'<rect x="{x0:.1f}" y="{top + 170 - hi:.1f}" width="{bw:.1f}" height="{hi:.1f}" fill="{AMBER if m in ("2024-03", "2024-04") else NAVY}">'
                     f'<title>{m}: Indonesia {e["indonesia_kg"] / 1000:,.0f} t ({pct(e["indonesia_share"])})</title></rect>')
        parts.append(f'<text x="{x0 + bw / 2:.1f}" y="{top + 170 - hi - 3:.1f}" text-anchor="middle" font-size="9" fill="{INK}">{e["indonesia_kg"] / 1000:,.0f}</text>')
        if m.endswith(("-01", "-07")):
            parts.append(f'<text x="{x0:.1f}" y="{top + 186}" font-size="10" fill="{INK}">{m}</text>')
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="EU-27 monthly imports of refined tin, all origins and from Indonesia, July 2023 to December 2024" '
            f'style="{FONT};width:100%;height:auto">' + "".join(parts)
            + f'<rect x="{left}" y="{H - 28}" width="10" height="10" fill="{GREY}"/><text x="{left + 14}" y="{H - 19}" font-size="11" fill="{INK}">All origins</text>'
            + f'<rect x="{left + 110}" y="{H - 28}" width="10" height="10" fill="{NAVY}"/><text x="{left + 124}" y="{H - 19}" font-size="11" fill="{INK}">Indonesia (tonnes printed)</text>'
            + "</svg>")


def render(d, r, world):
    """world: figures from the world section of record_tin.py (USGS shares). Returns template values."""
    x, b, o = d["x"], r["balance"], r["origins"]
    sc, rm = x["scrreen"], x["rmis"]
    pp = r["partial_period"]
    v = {}
    # --- balance table
    rows = []
    for y in YEARS:
        e = b[y]
        prod = f'{e["production_kg"] / 1000:,.0f}' + (" (rounded)" if e["flag"] == ":R" else " (estimate)" if e["flag"] == ":E" else "")
        rows.append(row(y, [prod, t(e["imports_kg"]), t(e["exports_kg"]), t(e["apparent_kg"]), pct(e["net_import_reliance"]),
                            pct(e["own_share"])]))
    v["eu_balance_table"] = table(
        "Question: how much refined tin does the EU make, buy and sell? Tonnes of metal (unwrought tin, not alloyed, at least 99% tin). "
        "Output: PRODCOM 24.43.13.30, sold production; from 2023 Eurostat prints a round figure with the flag R and a rounding base of "
        "5,000 t, marked rounded. Imports and exports: Comext CN 8001 10 00, trade with countries outside the EU-27. Apparent use = output + "
        "imports - exports; net import reliance = (imports - exports) / apparent use. Stocks are not known.",
        "EU balance of refined tin", ["Output, t", "Imports, t", "Exports, t", "Apparent use, t", "Net import reliance", "Own output, share of use"],
        rows, "Year")
    v["eu_prod_25"] = f'{b[Y]["production_kg"] / 1000:,.0f}'
    v["eu_prod_19"] = f'{b["2019"]["production_kg"] / 1000:,.0f}'
    v["eu_imp_19"] = f'{b["2019"]["imports_kg"] / 1e6:.1f}'
    v["eu_imp_25"] = f'{b[Y]["imports_kg"] / 1e6:.1f}'
    v["eu_exp_25"] = f'{b[Y]["exports_kg"] / 1e6:.1f}'
    v["eu_app_25"] = f'{b[Y]["apparent_kg"] / 1e6:.0f}'
    v["eu_app_19"] = f'{b["2019"]["apparent_kg"] / 1e6:.1f}'
    v["eu_nir_19"] = pct(b["2019"]["net_import_reliance"])
    v["eu_nir_25"] = pct(b[Y]["net_import_reliance"])
    net = b[Y]["imports_kg"] - b[Y]["exports_kg"]
    v["eu_nir_25_lo"] = pct(net / (net + b[Y]["production_kg"] + 5_000_000))
    v["eu_nir_25_hi"] = pct(net / (net + b[Y]["production_kg"] - 5_000_000))
    v["eu_own_25"] = pct(b[Y]["own_share"])
    # --- origins table
    names = ["Indonesia", "Brazil", "Peru", "Bolivia", "China", "Thailand", "Malaysia", "DR Congo", "United Kingdom"]
    pers = ["2019", "2022", "2024", "2025", pp]
    orow = []
    for n in names:
        orow.append(row(n, [pc(o[p]["origins"].get(n, {}).get("share", 0)) for p in pers]
                        + [f'{o[Y]["origins"][n]["unit_value"]:.1f}' if n in o[Y]["origins"] and o[Y]["origins"][n]["kg"] else "-"]))
    orow.append(row("All origins, t", [t(o[p]["kg"]) for p in pers] + [f'{o[Y]["unit_value"]:.1f}']))
    v["eu_origins_table"] = table(
        f"Question: which countries does the EU depend on for refined tin, and has that changed? Share of EU-27 imports from outside the "
        f"EU by mass, by declared origin (the country where the metal was smelted). Comext, CN 8001 10 00. Last column: unit value in "
        f"2025, euros per kg; the values sit in a narrow band, as a line of near-pure metal should. The 2026 column covers "
        f"January to October. The United Kingdom is counted outside the EU for 2019 too.",
        "EU imports of refined tin by origin", pers[:-1] + ["2026, Jan-Oct", "EUR/kg, 2025"], orow, "Origin")
    v["eu_origins_chart"] = chart_origins(r)
    for n, k in (("Indonesia", "id"), ("China", "cn"), ("Brazil", "br"), ("Peru", "pe"), ("Bolivia", "bo")):
        v[f"eu_{k}_25"] = pct(o[Y]["origins"][n]["share"])
        v[f"eu_{k}_19"] = pct(o["2019"]["origins"][n]["share"])
    v["eu_br_24"] = pct(o["2024"]["origins"]["Brazil"]["share"])
    v["eu_bo_24"] = pct(o["2024"]["origins"]["Bolivia"]["share"])
    v["eu_n5_25"] = str(sum(1 for k, e in o[Y]["origins"].items() if k != "Other origins" and e["share"] >= 0.05))
    rm21 = x["rmis"]["refined_by_member_t"]["2021"]
    v["eu_rmis_bepl_share"] = pct((rm21["Belgium"] + rm21["Poland"]) / sum(rm21.values()), 1)
    v["eu_prod_lo"] = f'{(b[Y]["production_kg"] - 5_000_000) / 1000:,.0f}'
    v["eu_prod_hi"] = f'{(b[Y]["production_kg"] + 5_000_000) / 1000:,.0f}'
    v["eu_id_24"] = pct(o["2024"]["origins"]["Indonesia"]["share"])
    v["eu_cn_val_25"] = pct(o[Y]["origins"]["China"]["share_value"])
    v["eu_uv_25"] = f'{o[Y]["unit_value"]:.1f}'
    v["eu_uv_26"] = f'{o[pp]["unit_value"]:.1f}'
    v["eu_pp"] = "January to October 2026"
    v["eu_hhi_25"] = f'{r["hhi"][Y]:.2f}'
    mem = r["members_2025"]
    mrows = [row(m, [pct(e["share"]), t(e["kg"]), f'{e["top"][0]} ({t(e["top"][1])} t)']) for m, e in list(mem.items())[:8]]
    v["eu_members_table"] = table(
        "Question: where in the EU does imported refined tin land? Member states' imports of CN 8001 10 00 from outside the EU in 2025: "
        "share of the EU-27 total by mass, tonnes, and the largest declared origin. A member state of entry is not always the country of use; "
        "the next column of the trade record, arrivals between member states, shows metal moving on (for example from the Netherlands and "
        "Belgium to Germany).", "EU imports of refined tin by member state", ["Share", "Tonnes", "Largest origin"], mrows, "Member state")
    v["eu_nl_25"] = pct(mem["Netherlands"]["share"])
    v["eu_nl_de"] = t(r["intra_refined"][("Netherlands", "Germany")])
    v["eu_be_de"] = t(r["intra_refined"][("Belgium", "Germany")])
    v["eu_ip_text"] = ("No refined tin was recorded under inward processing from January 2019 to October 2026."
                       if r["inward_processing_share_all_years"] == 0 else
                       f'Almost no refined tin entered under inward processing ({pc(r["inward_processing_share_all_years"])} of the mass, 2019 to 2026).')
    # --- other lines
    lrows = []
    for code, name in LINES.items():
        e = r["lines_2025"][code]
        lrows.append(row(f"{code[:4]} {code[4:6]} {code[6:]} {name}",
                         [t(e["imports_kg"]), t(e["exports_kg"]), f'{e["lead_origin"]} {pc(e["lead_origin_share"])}' if e["lead_origin"] else "-",
                          f'{e["lead_member"]} {pc(e["lead_member_share"])}' if e["lead_member"] else "-",
                          f'{e["unit_value"]:.1f}' if e["unit_value"] else "-"]))
    v["eu_lines_table"] = table(
        "Question: in which form does tin enter and leave the EU? Every tin customs line, 2025, trade with countries outside the EU-27: "
        "tonnes of the goods as declared (gross concentrate, alloy, scrap or residue, not tin content), largest origin and importing member "
        "state by mass, and unit value in euros per kg, a signal of grade.", "EU trade in tin lines, 2025",
        ["Imports, t", "Exports, t", "Largest origin", "Largest importer", "EUR/kg"], lrows, "CN line")
    v["eu_ore_25"] = t(r["lines_2025"]["26090000"]["imports_kg"])
    v["eu_ore_pe"] = pct(r["lines_2025"]["26090000"]["lead_origin_share"])
    v["eu_es_be_alloys"] = t(r["spain_to_belgium_alloys"][Y])
    v["eu_pl_uae"] = t(r["poland_alloys_from_uae"][Y])
    v["eu_pl_pe_ore"] = t(r["poland_ore_from_peru"][Y])
    v["eu_res_us"] = t(r["residues_from_us"][Y])
    v["eu_res_25"] = t(r["lines_2025"]["26209940"]["imports_kg"])
    v["eu_alloys_25"] = t(r["lines_2025"]["80012000"]["imports_kg"])
    # --- grade signal for alloys
    ag = r["alloy_grades"]
    grow = []
    for per in ("2019", "2022", Y):
        for name, e in ag[per]["origins"].items():
            if name == "Other origins":
                continue
            grow.append(row(f"{per}, {name}", [pc(e["share"]), f'{e["unit_value"]:.1f}', pct(e["ratio"])]))
    v["eu_alloy_grade_table"] = table(
        "Question: does the tin alloy line hold one grade? EU-27 imports of CN 8001 20 00 by origin: share by mass, unit value in euros per "
        "kg, and that unit value as a share of the unit value of refined tin imported in the same year. A tin-lead or tin-silver alloy is "
        "priced by its metals, so a ratio far below the tin content of any solder (60% to 95% tin) marks goods that are not tin-rich alloy "
        "as declared. This is a labelled grade signal, not a measurement.", "Unit values of tin alloy imports", ["Share of mass", "EUR/kg",
                                                                                                                   "Ratio to refined tin"],
        grow, "Year and origin")
    v["eu_id_alloy_19_ratio"] = pct(ag["2019"]["origins"]["Indonesia"]["ratio"])
    v["eu_id_alloy_19_share"] = pct(ag["2019"]["origins"]["Indonesia"]["share"])
    v["eu_id_alloy_19_uv"] = f'{ag["2019"]["origins"]["Indonesia"]["unit_value"]:.2f}'
    v["eu_ref_uv_19"] = f'{r["origins"]["2019"]["unit_value"]:.2f}'
    # --- content table (weight is not content)
    crow = []
    for code, e in r["content"].items():
        crow.append(row(f"{code[:4]} {code[4:6]} {code[6:]}", [t(e["line_kg"]), f'{pct(e["low"])} to {pct(e["high"])}',
                                                              f'{t(e["tin_low_kg"])} to {t(e["tin_high_kg"])}', e["basis"]]))
    v["eu_content_table"] = table(
        "Question: how much tin do the imported tin lines carry? Modelled. Step 1: mass of the customs line (Comext, 2025, imports from "
        "outside the EU). Step 2: tin share of that mass, as a range of stated grades. Step 3: product of the two. One input moves at a time.",
        "Tin content of the tin lines", ["Line mass, t", "Tin share (scenarios)", "Tin, t", "Source and class of the share"], crow, "CN line")
    # --- goods
    grows = []
    for g in r["goods"]:
        grows.append(row(g["good"], [t(g["imports_kg"]), pc(g["china_share"]), f'{100 * g["low"]:.3g}% to {100 * g["high"]:.3g}%',
                                     f'{t(g["tin_imp_low_kg"])} to {t(g["tin_imp_high_kg"])}',
                                     (f'{t(g["tin_exp_low_kg"])} to {t(g["tin_exp_high_kg"])}' if g["exports_kg"] and g["tin_exp_high_kg"] else "not estimated"),
                                     g["note"]]))
    gt = r["goods_total"]
    grows.append(row("Total of the goods with a sourced factor", ["", "", "", f'{t(gt["imports_low_kg"])} to {t(gt["imports_high_kg"])}',
                                                                  f'{t(gt["exports_low_kg"])} to {t(gt["exports_high_kg"])}', ""]))
    v["eu_goods_table"] = table(
        "Question: how much tin enters the EU inside goods, beside the metal itself? Modelled, 2025. Mass of the goods imported from outside "
        "the EU (Comext), China's share of that mass, the tin share of the goods' mass (a range from the sources named in the notes), and "
        "the tin carried in imports and in exports. Each range moves one input; the totals add the low and the high cases.",
        "Tin inside imported goods", ["Imports, t", "China's share", "Tin share of mass", "Tin in imports, t", "Tin in exports, t", "Basis"],
        grows, "Good")
    nrows = [row(n["good"], [t(n["imports_kg"]), t(n["exports_kg"]), ", ".join(c[:4] + " " + c[4:6] + " " + c[6:] for c in n["codes"])])
             for n in r["no_factor"]]
    v["eu_nofactor_table"] = table(
        "Question: which goods carry tin into the EU without a sourced conversion factor? Imports and exports from and to outside the EU-27, "
        "2025, tonnes of goods. No source opened gives tin per kilogram of these goods as sold, so no tin is estimated for them.",
        "Goods without a sourced tin factor", ["Imports, t", "Exports, t", "CN lines"], nrows, "Good")
    v["eu_goods_low"] = t(gt["imports_low_kg"])
    v["eu_goods_high"] = t(gt["imports_high_kg"])
    v["eu_goods_share_low"] = pct(gt["imports_low_kg"] / gt["refined_imports_kg"])
    v["eu_goods_share_high"] = pct(gt["imports_high_kg"] / gt["refined_imports_kg"])
    v["eu_goods_cn_low"] = pct(r["goods_china"]["low_kg"] / gt["imports_low_kg"])
    v["eu_goods_cn_high"] = pct(r["goods_china"]["high_kg"] / gt["imports_high_kg"])
    v["eu_pv_low"] = t(r["pv"]["tin_imp_low_kg"])
    v["eu_pv_high"] = t(r["pv"]["tin_imp_high_kg"])
    v["eu_pv_mass"] = f'{r["pv"]["imports_kg"] / 1e9:.2f}'
    v["eu_pv_cn"] = pct(r["pv"]["china_share"])
    v["eu_pv_f_low"] = f'{100 * r["pv"]["low"]:.3f}%'
    v["eu_pv_f_high"] = f'{100 * r["pv"]["high"]:.3f}%'
    sc_ = x["sister_checks"]
    v["eu_pv_solar"] = f'{sc_["solar_chain_pv_2025_t"]:,.0f}'
    v["eu_pv_t"] = t(r["pv"]["imports_kg"])
    v["eu_tp_imp"] = t(r["tinplate"]["imports_kg"])
    v["eu_tp_exp"] = t(r["tinplate"]["exports_kg"])
    v["eu_tp_cn"] = pct(r["tinplate"]["china_share"])
    v["eu_tp_low"] = t(r["tinplate"]["tin_imp_low_kg"])
    v["eu_tp_high"] = t(r["tinplate"]["tin_imp_high_kg"])
    v["eu_tp_exp_low"] = t(r["tinplate"]["tin_exp_low_kg"])
    v["eu_tp_exp_high"] = t(r["tinplate"]["tin_exp_high_kg"])
    v["eu_tp_net_low"] = t(r["tinplate"]["tin_exp_low_kg"] - r["tinplate"]["tin_imp_low_kg"])
    v["eu_tp_net_high"] = t(r["tinplate"]["tin_exp_high_kg"] - r["tinplate"]["tin_imp_high_kg"])
    th = x["reg_2017_821"]["thresholds_kg"]
    v["eu_th_ore"], v["eu_th_unw"] = f'{th["2609 00 00"] / 1000:g}', f'{th["8001"] / 1000:g}'
    v["eu_th_chl"], v["eu_th_bars"], v["eu_th_art"] = f'{th["2827 39 10"] / 1000:g}', f'{th["8003 00 00"] / 1000:g}', f'{th["8007 00"] / 1000:g}'
    # --- episode
    v["eu_episode_chart"] = chart_episode(r)
    erow = [row(m, [t(e["total_kg"]), t(e["indonesia_kg"]), pct(e["indonesia_share"]), f'{e["unit_value_total"]:.1f}'])
            for m, e in r["episode"].items() if "2023-10" <= m <= "2024-08"]
    v["eu_episode_table"] = table(
        "Question: what happened to EU supply when Indonesia's refined tin exports stopped in January and February 2024? EU-27 monthly imports "
        "of CN 8001 10 00 from outside the EU: all origins, Indonesia, Indonesia's share, and the unit value of all imports in euros per kg.",
        "EU monthly imports of refined tin, October 2023 to August 2024", ["All origins, t", "Indonesia, t", "Indonesia's share", "EUR/kg"],
        erow, "Month")
    v["eu_ep_base_id"] = t(r["episode_base_indonesia_kg"])
    v["eu_ep_trough_id"] = t(r["episode_trough_indonesia_kg"])
    v["eu_ep_apr_id"] = t(r["episode"]["2024-04"]["indonesia_kg"])
    v["eu_ep_apr_share"] = pct(r["episode"]["2024-04"]["indonesia_share"])
    v["eu_ep_base_tot"] = t(r["episode_base_total_kg"])
    v["eu_ep_trough_tot"] = t(r["episode_trough_total_kg"])
    v["eu_ep_tot_change"] = pct(abs(r["episode_trough_total_kg"] / r["episode_base_total_kg"] - 1))
    v["eu_ep_apr_tot"] = t(r["episode"]["2024-04"]["total_kg"])
    v["eu_ep_rise"] = ", ".join(f"{o} (+{kg / 1000:,.0f} t a month)" for o, kg in r["episode_rise"])
    v["eu_ep_nl_base"] = t(r["episode_nl"]["base_kg"])
    v["eu_ep_nl_trough"] = t(r["episode_nl"]["trough_kg"])
    # --- three layers
    L = r["layers_eu"]
    l3 = r["layer3"]

    def l3s(stage, what):
        e = l3[stage]
        return (f'{e["links"]} link{"s" if e["links"] != 1 else ""}, {e["named"]} naming a seller or origin, '
                f'{e["china"]} naming China. {what}')
    tl = [
        ("Ore and concentrate (CN 2609 00 00)", f'China {pct(world["mine_cn"])} of mine output, 2024 (USGS, tonnes of tin)',
         f'{t(L["concentrate"]["imports_kg"])} t gross imported in 2025, {L["concentrate"]["lead"]} {pc(L["concentrate"]["lead_share"])}; China none',
         l3s("concentrate", "The EU refines from scrap and residues; one link (Peru to Poland) is read from trade only.")),
        ("Refined tin (CN 8001 10 00)", f'China {pct(world["smelter_cn"])} of smelter output, 2023 (USGS); {pct(rm["world_refined_shares"]["China"])} on the RMIS dashboard',
         f'China {pct(L["refined"]["china"])} by mass, {pct(L["refined"]["china_value"])} by value, 2025; largest origin {L["refined"]["lead"]} {pct(L["refined"]["lead_share"])}',
         l3s("refined tin", f'Nokia lists {r["nokia"]["china"]} Chinese and {r["nokia"]["indonesia"]} Indonesian smelters among {r["nokia"]["total"]} (2022); '
                            "the EU refiners name secondary inputs; no tinplate maker names its tin supplier.")),
        ("Tin alloys and solder (CN 8001 20 00)", "not found in the sources opened",
         f'{L["alloys"]["lead"]} {pct(L["alloys"]["lead_share"])} by mass, China {pc(L["alloys"]["china"])}, 2025',
         l3s("tin alloys and solder", "Aurubis moves solder alloy from Berango to Beerse; Fenix's Dubai sister company matches Poland's imports from the UAE.")),
        ("Tinplate (CN 7210 12 20)", "not found in the sources opened",
         f'China {pct(L["tinplate"]["china"])} of imports by mass, 2025; China {pct(x["tinplate_case"]["china_share"]["IP"], 1)} of Union consumption, April 2023 to March 2024 (regulator\'s finding)',
         l3s("tinplate", "Three Union producers hold over 80% of Union output (regulator's finding).")),
        ("Photovoltaic modules, tin in solder and ribbon (CN 8541 43 00)", "not found in the sources opened",
         f'China {pct(L["pv"]["china"])} of imports by mass, 2025', "No link documented."),
    ]
    v["eu_layers_table"] = table(
        "Question: is concentration in world production the same thing as the EU's dependence? Three layers for each stage: (1) the leading "
        "share of world production, with year and basis; (2) the share of EU-27 imports from outside the EU, by declared origin; "
        "(3) documented sourcing links of buyers with plants in the EU, from data/sourcing_links.json, each with a class of evidence.",
        "Three layers of tin dependence", ["(1) World production", "(2) EU imports", "(3) Documented links"],
        [row(a, [b_, c, d_]) for a, b_, c, d_ in tl], "Stage")
    # --- links table
    lrows2 = []
    for l in d["links"]["links"]:
        lrows2.append(row(l["buyer"], [l["buyer_country"], l["seller"], l["seller_country"], l["relation"], l["period"], l["class"]]))
    v["eu_links_table"] = table(
        "Question: who in Europe is documented as buying tin from whom? Every link recorded, with the relation and the class of evidence. "
        "Quotations and locators are in data/sourcing_links.json.", "Documented sourcing links",
        ["Buyer country", "Seller, origin or owner", "Seller country", "Relation", "Period", "Class"], lrows2, "Buyer")
    v["eu_links_n"] = str(r["links_total"])
    v["eu_links_eu"] = str(r["links_europe"])
    cls = {}
    for l in d["links"]["links"]:
        cls[l["class"]] = cls.get(l["class"], 0) + 1
    v["eu_links_company"], v["eu_links_reg"] = str(cls.get("company statement", 0)), str(cls.get("regulator's finding", 0))
    v["eu_links_off"], v["eu_links_inf"] = str(cls.get("official statement", 0)), str(cls.get("inference from trade", 0))
    v["eu_nokia_total"] = str(r["nokia"]["total"])
    v["eu_nokia_cn"] = str(r["nokia"]["china"])
    v["eu_nokia_id"] = str(r["nokia"]["indonesia"])
    # --- plant register
    au, fx, rmr = x["aurubis"], x["fenix"], x["rmis"]["refined_by_member_t"]
    prow = [
        row("Aurubis Beerse, Belgium", ["Secondary smelting and tin refining (vacuum distillation)", "operating",
                                        f'Group tin sales {au["tin_sales_t"]["2024/25"]:,} t (FY 2024/25), {au["tin_sales_t"]["2023/24"]:,} t (FY 2023/24)',
                                        f'Belgium {rmr["2021"]["Belgium"]:,} t refined (2021, RMIS)', "secondary raw materials (company statement)"]),
        row("Aurubis Berango, Spain", ["Smelting to black copper; lead-tin solder alloy sent to Beerse", "operating", "not published",
                                       f'Spain {rmr["2021"]["Spain"]:,} t refined (2021, RMIS)', "lead-tin bearing materials (company statement)"]),
        row("Fenix Metals, Chmielów, Poland", ["Tin recycling and refining; tin and solder alloys", "operating since 2004", "not published",
                                               f'Poland {rmr["2021"]["Poland"]:,} t refined (2021, RMIS)', "exclusively secondary materials (company statement)"]),
        row("CRM Synergies, Spain", ["Tin smelter named in a buyer's smelter list", "listed in 2022", "not published", "-", "not documented"]),
        row("Mines in Spain and Portugal", ["Tin in concentrate", "operating", "-",
                                            f'{sum(x["rmis"]["mine_by_member_t"]["2021"].values()):,} t of tin (2021, RMIS)', "-"]),
    ]
    v["eu_plants_table"] = table(
        "Question: what does the EU make itself, and from what? Plants that refine tin in the EU as named in the sources opened: activity, "
        "status, output where the company publishes it (Aurubis publishes sales volumes, not plant output), country output from RMIS, and "
        "the inputs the company states. PRODCOM shows confidential tin output also in Germany and France, from firms not named in any "
        "source opened.", "EU tin plants", ["Activity", "Status", "Company figure", "Country output", "Inputs"], prow, "Plant")
    v["eu_au_25"] = f'{au["tin_sales_t"]["2024/25"]:,}'
    v["eu_au_24"] = f'{au["tin_sales_t"]["2023/24"]:,}'
    v["eu_rmis_be_21"] = f'{rmr["2021"]["Belgium"]:,}'
    v["eu_rmis_pl_21"] = f'{rmr["2021"]["Poland"]:,}'
    v["eu_rmis_21"] = f'{sum(rmr["2021"].values()):,}'
    v["eu_prodcom_21"] = f'{b["2021"]["production_kg"] / 1000:,.0f}'
    # --- reference cross-check
    s = r["scrreen_check"]
    xrow = [
        row("EU apparent use of refined tin", [f'{sc["apparent_consumption_refined_t"]:,} t, 2016-2020 average (SCRREEN)', "-",
                                               f'{s["apparent_2019_t"]:,.0f} t (2019), {b[Y]["apparent_kg"] / 1000:,.0f} t (2025)',
                                               "agree for 2019; use fell after 2022"]),
        row("Import reliance", [f'{pct(sc["import_reliance"], 1)} (2008-2020); {pct(sc["import_reliance_table"])} in Table 1', f'{pct(x["rmis"]["import_reliance"])}',
                                f'{pct(s["reliance_2019"])} (2019), {pct(b[Y]["net_import_reliance"])} (2025)',
                                "close for 2019; lower since, as imports fell faster than output"]),
        row("EU refined output", [f'{sc["eu_refined_production_kt"][0]}-{sc["eu_refined_production_kt"][1]} kt (2016-2020), from non-primary resources',
                                  f'{sum(rmr["2021"].values()):,} t (2021): Belgium, Poland, Spain',
                                  f'{b["2021"]["production_kg"] / 1000:,.0f} t (2021, PRODCOM); about 15,000 t (2025)', "agree within 2% for 2019 to 2021"]),
        row("Largest EU supplier", [f'Indonesia {pct(sc["eu_suppliers"]["Indonesia"])}, Peru {pct(sc["eu_suppliers"]["Peru"])}, Malaysia {pct(sc["eu_suppliers"]["Malaysia"])} (2016-2020)',
                                    f'Indonesia {pct(x["rmis"]["eu_sourcing_refined"]["Indonesia"])}, Belgium {pct(x["rmis"]["eu_sourcing_refined"]["Belgium"])}, Peru {pct(x["rmis"]["eu_sourcing_refined"]["Peru"])} (year not stated; includes EU output)',
                                    f'Indonesia {pct(s["indonesia_2019_20"])} (2019-2020), {pct(o[Y]["origins"]["Indonesia"]["share"])} (2025)',
                                    "differ by period and base: SCRREEN averages 2016-2020, RMIS counts EU output as a source"]),
        row("Uses (shares of tin use)", ["solders 47%, chemicals 18%, tinplate 13%, lead-acid batteries 6%, copper alloys 6%",
                                   "solder 48%, chemicals 17%, tinplate 12%, other 9%, lead-acid 7%", "not measured", "the two agree within 1 to 2 points; neither table states whether its base is the EU or the world"]),
        row("Recycling", [f'end-of-life recycling input rate {pct(sc["eol_rir"], 1)} (2016, industry figure); end-of-life recycling rate 65% for tinplate, 40% for solder in electronics',
                          f'recycling input rate {pct(x["rmis"]["rir_ita_2020"])} (world, 2020); end-of-life recycling rate {pct(x["rmis"]["eol_rr_graedel_2020"])}; end-of-life input rate {pct(x["rmis"]["eol_rir_jrc"])} (JRC estimate)',
                          "EU refined output is from secondary materials (company statements); its share of EU apparent use was " + pct(b[Y]["own_share"]) + " in 2025",
                          "the sources differ by definition: the 11% counts post-consumer scrap only, the 33% all recycled input"]),
        row("Material system analysis", ["-", "none for tin in the RMIS list", "-", "no flow model to compare"]),
    ]
    v["eu_reference_table"] = table(
        "Question: do the EU's own reference sources agree with this page? SCRREEN factsheet (2023) and the JRC Raw Materials Information "
        "System, read 16 December 2026, against the figures computed here.", "Cross-check with SCRREEN and RMIS",
        ["SCRREEN", "RMIS", "This page", "Reading"], xrow, "Figure")
    # --- codes table
    cd = x["codes"]
    code_rows = [
        row("2609 00", ["2609 00 00", "2609 00 00 00", "2609.00.0000 (a second quantity unit, CTN, beside tonnes)", "2609.00-000", "2609.0000",
                        "mixes grades of concentrate; no schedule splits it by grade"]),
        row("8001 10", ["8001 10 00", "8001 10 00 00", "8001.10.0000", "8001.10-000", "8001.1000", "one product: at least 99% tin"]),
        row("8001 20", ["8001 20 00", "8001 20 00 00", "8001.20.0010 / .0050 / .0090 (lead 5% or less; 5-25%; 25% or more)",
                        "8001.20-000", "8001.2010 babbitt; .2021 solder, lead under 0.1%; .2029 other solder; .2090 other",
                        "mixes solders by lead content and bearing alloys; the EU does not split it"]),
        row("8311 30", ["8311 30 00", "8311 30 00 00", "not opened", "8311.30-000", "not opened",
                        "mixes tin solder wire with brazing and welding rods"]),
        row("3810 10", ["3810 10 00", "3810 10 00 10 (tin or zinc solder paste, 87.5-90.1% metal) / 90", "3810.10.0000", "not opened", "not opened",
                        "mixes solder pastes with pickling preparations; only a suspension subdivision splits it"]),
        row("2620 99", ["2620 99 40 (containing mainly tin)", "2620 99 40 00", "2620.99.8500 and others (no tin line)", "not opened", "not opened",
                        "residues of varying tin content"]),
    ]
    v["eu_codes_table"] = table(
        "Question: what does each customs line hold, and does any national schedule split it further? From the six-digit heading to the "
        "finest national line, with the legal text as opened on 16 December 2026.", "Customs lines from HS6 to national lines",
        ["EU CN8", "EU TARIC10", "US HTS10", "Japan 9-digit", "China 10-digit", "What the finest line still mixes"], code_rows, "HS6")
    v["eu_cn_export_duty"] = f'{pct(cd["cn_2609_export_duty"]["statutory"])}'
    v["eu_cn_export_duty_26"] = f'{pct(cd["cn_2609_export_duty"]["interim_2026"])}'
    q = {"eu_q_au_secondary": x["aurubis"]["quote_secondary"], "eu_q_au_berango": x["aurubis"]["quote_berango"],
         "eu_q_au_rmap": x["aurubis"]["quote_rmap"], "eu_q_fx_secondary": x["fenix"]["quote_secondary"],
         "eu_q_ch80": x["codes"]["chapter80_note"], "eu_q_ch80_alloys": x["codes"]["chapter80_alloys"]}
    v.update({k: escape(val, quote=False) for k, val in q.items()})
    src = x["sources"]
    for key, label in (("aurubis_ar", "Aurubis, Annual Report 2024/25"), ("aurubis_lca", "Aurubis, Life Cycle Assessment of Aurubis Tin, 2024"),
                       ("fenix_dd", "Fenix Metals, Due Diligence Report, 26 May 2026"), ("rmis", "JRC, Raw Materials Information System, tin"),
                       ("prodcom", "Eurostat PRODCOM"), ("taric", "Combined Nomenclature, chapter 80 notes"), ("us_hts", "US Census, HTS import codes 2026"),
                       ("jp_tariff", "Japan Customs tariff, chapter 80"), ("cn_tariff", "China Customs Tariff 2026"),
                       ("iea_pvps_lci", "IEA PVPS, Life Cycle Inventories of PV Systems, 2026"), ("scrreen", "SCRREEN2 factsheet, tin"),
                       ("tk_packaging", "thyssenkrupp Rasselstein, product range"), ("nokia_cmr", "Nokia, Conflict Minerals Report 2022"),
                       ("eu_2025_81", "Regulation (EU) 2025/81"), ("paih_luna", "PAIH, LuNa Smelter"), ("eu_2017_821", "Regulation (EU) 2017/821"),
                       ("comext", "Eurostat Comext bulk files")):
        short = {"aurubis_ar": "aurubis_ar", "aurubis_lca": "aurubis_lca", "fenix_dd": "fenix_dd", "rmis": "rmis", "prodcom": "prodcom",
                 "taric": "taric", "us_hts": "us_hts", "jp_tariff": "jp", "cn_tariff": "cn", "iea_pvps_lci": "iea_pvps", "scrreen": "scrreen",
                 "tk_packaging": "tk", "nokia_cmr": "nokia", "eu_2025_81": "2025_81", "paih_luna": "paih", "eu_2017_821": "2017_821",
                 "comext": "comext"}[key]
        v["s_eu_" + short] = f'<a href="{escape(src[key]["url"], quote=True)}">{escape(label)}</a>.'
    v["eu_comext_vintage"] = d["x"]["sources"]["comext"]["vintage"]
    v["eu_prodcom_vintage"] = d["x"]["sources"]["prodcom"]["vintage"]
    return v


def json_block(d, r, world):
    L = r["layers_eu"]
    return {
        "definitions": {
            "layer1": "leading share of world production of the stage, with year, unit and denominator",
            "layer2": "share of EU-27 imports from outside the EU by declared origin, under the customs line that holds the good",
            "layer3": "documented sourcing links of buyers with plants in the EU (data/sourcing_links.json), counted by stage",
        },
        "rows": [
            {"stage": "Concentrate", "line": "CN 2609 00 00",
             "layer1": {"country": "China", "share": world["mine_cn"], "year": 2024, "basis": "tonnes of tin mined", "source": "USGS MCS 2026"},
             "layer2": {"imports_kg": L["concentrate"]["imports_kg"], "leading_origin": L["concentrate"]["lead"],
                        "leading_share_mass": L["concentrate"]["lead_share"], "year": 2025, "china_share_mass": 0.0},
             "layer3": r["layer3"]["concentrate"]},
            {"stage": "Refined tin", "line": "CN 8001 10 00",
             "layer1": {"country": "China", "share": world["smelter_cn"], "year": 2023, "basis": "tonnes of tin smelted, primary and secondary",
                        "source": "USGS Minerals Yearbook 2023"},
             "layer2": {"country": "China", "share_mass": L["refined"]["china"], "share_value": L["refined"]["china_value"],
                        "leading_origin": L["refined"]["lead"], "leading_share_mass": L["refined"]["lead_share"], "year": 2025},
             "layer3": {**r["layer3"]["refined tin"], "nokia_2022": r["nokia"]}},
            {"stage": "Tin alloys and solder", "line": "CN 8001 20 00",
             "layer1": None,
             "layer2": {"leading_origin": L["alloys"]["lead"], "leading_share_mass": L["alloys"]["lead_share"], "china_share_mass": L["alloys"]["china"], "year": 2025},
             "layer3": r["layer3"]["tin alloys and solder"]},
            {"stage": "Tinplate", "line": "CN 7210 12 20",
             "layer1": None,
             "layer2": {"country": "China", "share_mass": L["tinplate"]["china"], "year": 2025,
                        "regulator_share_of_consumption": d["x"]["tinplate_case"]["china_share"]["IP"], "regulator_period": "April 2023 to March 2024"},
             "layer3": r["layer3"]["tinplate"]},
            {"stage": "Photovoltaic modules (tin inside)", "line": "CN 8541 43 00",
             "layer1": None, "layer2": {"country": "China", "share_mass": L["pv"]["china"], "year": 2025}, "layer3": {"links": 0}},
        ],
        "links_file": "data/sourcing_links.json", "links": r["links_total"], "links_buyers_in_europe": r["links_europe"],
        "links_by_class": r["links_by_class"],
    }


if __name__ == "__main__":
    d = load()
    r = evaluate(d)
    checks(d, r)
    print("Europe section: EU imports of refined tin %.1f kt in 2025, largest origin %s %s, China %s; net import reliance %s"
          % (r["balance"][Y]["imports_kg"] / 1e6, r["largest"][Y][0], pct(r["largest"][Y][1]),
             pct(r["origins"][Y]["origins"]["China"]["share"]), pct(r["balance"][Y]["net_import_reliance"])))
