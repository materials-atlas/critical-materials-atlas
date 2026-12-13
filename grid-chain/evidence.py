"""Records added on 13 December 2026: Europe's own imports and output, the customs lines, plants, makers, lead
times, the electrical-steel safeguard episode and the steel inside imported transformers.

Imported by record_grid.py; reads only files in grid-chain/ (data/ and evidence_inputs.json). Every number is
computed here from those files, and `evaluate` stops with a plain message when a sentence on the page would no longer
match. Only the estimate of steel inside imported transformers is Modelled; it is labelled so on the page.
"""
from __future__ import annotations

import csv
import json
import re
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
NAVY, TEAL, AMBER, GREY, INK, MUT, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#667179", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
YEARS = ("2022", "2023", "2024", "2025")
MEMBER_NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark",
    "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece", "HR": "Croatia", "HU": "Hungary",
    "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia"}
ORIGIN_NAMES = {"CN": "China", "TR": "Türkiye", "XS": "Serbia", "IN": "India", "VN": "Viet Nam", "EG": "Egypt",
                "KR": "South Korea", "JP": "Japan", "AE": "United Arab Emirates", "CH": "Switzerland", "BR": "Brazil",
                "US": "United States", "NO": "Norway", "UA": "Ukraine", "RU": "Russia"}
US_EU = {"Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Czech Republic", "Denmark", "Estonia", "Finland",
         "France", "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta",
         "Netherlands", "Poland", "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden"}
US_NAMES = {"Korea, South": "South Korea"}
NUMBER_WORDS = {5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}
EXPOSURE_LABELS = {"transformers": "Liquid-dielectric transformers", "goes": "Grain-oriented electrical steel",
                   "cables": "Insulated conductors above 1,000 V", "switchgear": "Switchgear above 1,000 V",
                   "switchboards": "Switchboards above 1,000 V", "inverters": "Inverters above 7.5 kVA",
                   "meters": "Electricity meters"}


def jload(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def cload(name):
    with open(DATA / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def fail(message):
    raise SystemExit("grid-chain text no longer matches the data: " + message)


def pct(x, places=0):
    return "—" if x is None else f"{100 * x:.{places}f}%"


def meur(x, places=0):
    return f"{x / 1e6:,.{places}f}"


def kt(kg, places=1):
    return f"{kg / 1e6:,.{places}f}"


def row(label, cells, cls=None):
    c = f' class="{cls}"' if cls else ""
    return f'<tr{c}><th scope="row">{escape(str(label))}</th>' + "".join(f"<td>{escape(str(x))}</td>" for x in cells) + "</tr>"


def link(url, text):
    return f'<a href="{escape(url, quote=True)}">{escape(text)}</a>'


# --------------------------------------------------------------------------------------------------- EU imports

def eu_trade(layer, members):
    bands = {"transformers_small": "650 kVA or less (8504 21)", "transformers_medium": "above 650 kVA to 10 MVA (8504 22)",
             "transformers_large": "above 10 MVA (8504 23)"}
    out = {"bands": {}}
    for key, label in bands.items():
        p = layer["products"][key]
        origins = {o["origin"]: o for o in p["imports"]["origins"]}
        out["bands"][key] = {
            "label": label,
            "imports": {y: p["imports"]["years"][y]["eur"] for y in YEARS},
            "exports": {y: p["exports"]["years"][y]["eur"] for y in YEARS},
            "items": {y: p["imports"]["years"][y]["su"] for y in YEARS},
            "kg": {y: p["imports"]["years"][y]["kg"] for y in YEARS},
            "china": {y: origins["CN"]["share_eur"][y] for y in YEARS},
            "turkiye": {y: origins["TR"]["share_eur"][y] for y in YEARS},
        }
    large = layer["products"]["transformers_large"]
    rows_ = []
    for o in large["imports"]["origins"]:
        if o["eur"]["2025"] < 5e6:
            continue
        rows_.append({"origin": o["origin"], "name": ORIGIN_NAMES.get(o["origin"], o["name"]), "eur": o["eur"],
                      "share": o["share_eur"]["2025"], "kg": o["kg"]["2025"], "items": o["su"]["2025"],
                      "eur_per_kg": o["eur"]["2025"] / o["kg"]["2025"]})
    out["large_origins"] = rows_
    total = large["imports"]["years"]["2025"]
    out["large_total_2025"] = total
    # importing member states, 2025
    imp = members["products"]["large"]["importers"]
    mrows = []
    for m, o in imp.items():
        t = o.get("EXT_EU27_2020", {}).get("2025")
        if not t or not t["eur"]:
            continue
        cn = o.get("CN", {}).get("2025", {"eur": 0, "kg": 0, "su": 0})
        tr = o.get("TR", {}).get("2025", {"eur": 0, "kg": 0, "su": 0})
        mrows.append({"member": m, "name": MEMBER_NAMES[m], "eur": t["eur"], "kg": t["kg"], "items": t["su"],
                      "china": cn["eur"] / t["eur"], "turkiye": tr["eur"] / t["eur"], "cn_kg": cn["kg"], "cn_items": cn["su"]})
    mrows.sort(key=lambda r: -r["eur"])
    if abs(sum(r["eur"] for r in mrows) - total["eur"]) > 1000:
        fail("the member-state rows no longer add to the EU total for transformers above 10 MVA")
    out["large_members"] = mrows
    return out


def items_check(trade, prodcom_units_2025, us):
    total = trade["large_total_2025"]
    china = next(r for r in trade["large_origins"] if r["origin"] == "CN")
    korea = next((r for r in trade["large_origins"] if r["origin"] == "KR"), None)
    spain = next(r for r in trade["large_members"] if r["member"] == "ES")
    res = {
        "eu_items": total["su"], "eu_kg_per_item": total["kg"] / total["su"],
        "china_items": china["items"], "china_kg_per_item": china["kg"] / china["items"],
        "spain_cn_items": spain["cn_items"], "spain_cn_kg_per_item": spain["cn_kg"] / spain["cn_items"],
        "prodcom_units": prodcom_units_2025,
        "us_kg_per_item_41": us["kg_per_item_2026"]["8504230041"], "us_kg_per_item_80": us["kg_per_item_2026"]["8504230080"],
    }
    if korea and korea["items"]:
        res["korea_kg_per_item"] = korea["kg"] / korea["items"]
    if not (res["eu_items"] > 10 * prodcom_units_2025 and res["china_kg_per_item"] < 5000 and res["spain_cn_kg_per_item"] < 1000):
        fail("the declared item counts for transformers above 10 MVA no longer look implausible as unit counts")
    if not res["us_kg_per_item_41"] > 5 * res["eu_kg_per_item"]:
        fail("the US mass per item in the 10 to 60 MVA band is no longer far above the EU figure")
    return res


# ---------------------------------------------------------------------------------------------- PRODCOM by member

def prodcom(pm):
    new, old = pm["new_list"]["values"], pm["previous_list"]["values"]
    code = "27114180"
    years_old = ("2019", "2020", "2021", "2022", "2023", "2024")
    table = {}
    for rep, ys in old[code].items():
        for y in years_old:
            v = ys.get(y, {})
            table.setdefault(rep, {})[y] = v
    for rep, ys in new[code].items():
        table.setdefault(rep, {})["2025"] = ys.get("2025", {})
    eu = table["EU27_2020"]
    members = []
    for rep, ys in table.items():
        if rep == "EU27_2020":
            continue
        v25 = ys.get("2025", {})
        if not any((ys.get(y, {}) or {}).get("PRODVAL") for y in ys) and not any((ys.get(y, {}) or {}).get("PVALFLAG") == ":C" for y in ys):
            continue
        members.append({"member": rep, "name": MEMBER_NAMES[rep], "years": ys,
                        "v2025": v25.get("PRODVAL") or 0, "c2025": v25.get("PVALFLAG") == ":C"})
    members.sort(key=lambda r: (-r["v2025"], r["name"]))
    published = [m for m in members if m["v2025"]]
    withheld = [m for m in members if m["c2025"]]
    res = {"eu": eu, "members": members, "published_2025": published, "withheld_2025": withheld,
           "published_value_2025": sum(m["v2025"] for m in published),
           "published_units_2025": sum(int(m["years"]["2025"].get("PRODQNT") or 0) for m in published),
           "eu_value_2025": eu["2025"]["PRODVAL"], "eu_units_2025": int(eu["2025"]["PRODQNT"]),
           "germany_croatia_2025": sum(m["v2025"] for m in published if m["member"] in ("DE", "HR"))}
    if (eu["2019"].get("PQNTBASE"), eu["2020"].get("PQNTBASE")) != (20000, 7000):
        fail("the rounding bases of the EU unit counts for 2019 and 2020 have changed")
    if not (res["germany_croatia_2025"] / res["eu_value_2025"] > 0.30 and len(withheld) >= 5):
        fail("the PRODCOM member-state picture for transformers above 10 MVA has changed")
    return res


# ----------------------------------------------------------------------------------------------------- US imports

def us_imports(rows):
    out = {"years": {}, "kg_per_item_2026": {}}
    for code in ("8504230041", "8504230045", "8504230080"):
        sel = [r for r in rows if r["hts10"] == code and r["year"] == "2026"]
        items = sum(int(r["units"]) for r in sel if int(r["kg"]) > 0)
        kg = sum(int(r["kg"]) for r in sel)
        out["kg_per_item_2026"][code] = kg / items
        out["last_month_2026"] = sel[0]["last_month"]
    for y in range(2019, 2027):
        sel = [r for r in rows if r["hts10"] == "8504230080" and int(r["year"]) == y]
        units = sum(int(r["units"]) for r in sel)
        usd = sum(int(r["usd"]) for r in sel)
        eu = [r for r in sel if r["origin"] in US_EU]
        by = {}
        for r in sel:
            by[r["origin"]] = by.get(r["origin"], 0) + int(r["units"])
        out["years"][str(y)] = {"units": units, "usd": usd, "eu_units": sum(int(r["units"]) for r in eu),
                                "eu_usd": sum(int(r["usd"]) for r in eu), "by_origin": by,
                                "months": int(sel[0]["months"]) if sel else 0}
    o25 = out["years"]["2025"]["by_origin"]
    out["top_2025"] = sorted(o25.items(), key=lambda kv: -kv[1])[:6]
    eu25 = {k: v for k, v in o25.items() if k in US_EU}
    out["eu_top_2025"] = sorted(eu25.items(), key=lambda kv: -kv[1])[:5]
    y = out["years"]
    if (y["2019"]["units"], y["2025"]["units"]) != (617, 2268):
        fail("the US counts above 100 MVA are no longer 617 (2019) and 2,268 (2025)")
    if not (y["2019"]["eu_usd"] / y["2019"]["usd"] > 0.5 > y["2025"]["eu_usd"] / y["2025"]["usd"] > 0.25):
        fail("the EU member states' share of US imports above 100 MVA has left the stated range")
    return out


# ------------------------------------------------------------------------------------------------- steel and cores

def steel(layer, members, ev, quotas, monthly):
    goes, cores = layer["products"]["goes"], layer["products"]["cores"]
    o = {x["origin"]: x for x in goes["imports"]["origins"]}
    uv = {k: o[k]["eur"]["2025"] / o[k]["kg"]["2025"] * 1000 for k in ("CN", "JP", "KR")}
    total25 = goes["imports"]["years"]["2025"]
    res = {"goes_2025": total25, "goes_uv": uv, "goes_origins": [
        {"origin": k, "name": ORIGIN_NAMES[k], "eur": o[k]["eur"]["2025"], "kg": o[k]["kg"]["2025"],
         "share_kg": o[k]["share_kg"]["2025"], "share_eur": o[k]["share_eur"]["2025"], "eur_t": uv.get(k) or o[k]["eur"]["2025"] / o[k]["kg"]["2025"] * 1000}
        for k in ("CN", "JP", "KR", "BR", "US")]}
    co = {x["origin"]: x for x in cores["imports"]["origins"]}
    res["cores_2025"] = cores["imports"]["years"]["2025"]
    res["cores_origins"] = [{"origin": k, "name": ORIGIN_NAMES[k], "kg": co[k]["kg"]["2025"], "eur": co[k]["eur"]["2025"],
                             "share_kg": co[k]["share_kg"]["2025"], "share_kg_2022": co[k]["share_kg"]["2022"]}
                            for k in ("TR", "CN", "AE", "JP", "CH", "IN")]
    imp = members["products"]["cores"]["importers"]
    crow = []
    for m, oo in imp.items():
        t = oo.get("EXT_EU27_2020", {}).get("2025")
        if not t or not t["kg"]:
            continue
        crow.append({"member": m, "name": MEMBER_NAMES[m], "kg": t["kg"], "eur": t["eur"],
                     "tr": oo.get("TR", {}).get("2025", {"kg": 0})["kg"] / t["kg"],
                     "cn": oo.get("CN", {}).get("2025", {"kg": 0})["kg"] / t["kg"]})
    crow.sort(key=lambda r: -r["kg"])
    res["cores_members"] = crow
    gimp = members["products"]["goes"]["importers"]
    grow = []
    for m, oo in gimp.items():
        t = oo.get("EXT_EU27_2020", {}).get("2025")
        if not t or not t["kg"]:
            continue
        grow.append({"member": m, "name": MEMBER_NAMES[m], "kg": t["kg"], "eur": t["eur"],
                     "cn": oo.get("CN", {}).get("2025", {"kg": 0})["kg"] / t["kg"]})
    grow.sort(key=lambda r: -r["kg"])
    res["goes_members"] = grow
    # thresholds against unit values
    th = {t["band"]: t for t in ev["regulation"]["thresholds_eur_t"]}
    res["threshold_mid"] = th["core loss above 0.7 and not above 0.9 W/kg"]["in_quota"]
    res["threshold_high"] = th["core loss not higher than 0.7 W/kg"]["in_quota"]
    # monthly (episode)
    m = monthly["products"]
    eu = m["goes"]["importers"]["EU27_2020"]
    months = sorted(eu["EXT_EU27_2020"])
    h1 = [x for x in months if x.startswith("2026-0") and int(x[5:]) <= 6]
    res["goes_h1_2026_kg"] = sum(eu["EXT_EU27_2020"][x]["kg"] for x in h1)
    res["goes_june_2026_kg"] = eu["EXT_EU27_2020"]["2026-06"]["kg"]
    res["goes_june_2026_cn_kg"] = eu["CN"]["2026-06"]["kg"]
    res["goes_may_2026_kg"] = eu["EXT_EU27_2020"]["2026-05"]["kg"]
    res["last_month"] = months[-1]
    sp = ev["stalprodukt_h1_2026"]
    if abs(res["goes_h1_2026_kg"] / 1e6 - sp["eu_goes_imports_h1_2026_kt"]) > 0.5 or abs(res["goes_june_2026_kg"] / 1e6 - sp["june_2026_kt"]) > 0.2:
        fail("Comext no longer matches the Union producer's statement on first-half 2026 imports")
    q = {r["Order number"]: r for r in quotas}
    res["quotas"] = [{"order": k, "origin": r["Origin"], "initial_t": float(r["initial_kg"]) / 1000, "balance_t": float(r["balance_kg"]) / 1000,
                      "used": 1 - float(r["balance_kg"]) / float(r["initial_kg"]), "exhausted": r["Exhaustion date"],
                      "product": "Grain-oriented steel" if "7225" in r["Associated TARIC codes"] else "Laminations and cores"}
                     for k, r in sorted(q.items())]
    china_cores = next(x for x in res["quotas"] if x["order"] == "090540")
    if not (china_cores["balance_t"] == 0 and china_cores["exhausted"] == "30-11-2026"):
        fail("the China quota for laminations and cores is no longer recorded as exhausted on 30 November 2026")
    if not uv["JP"] > 1.3 * uv["CN"]:
        fail("Japanese grain-oriented steel no longer enters at a much higher value per tonne than Chinese")
    if not (o["CN"]["share_kg"]["2025"] > 0.6 and co["TR"]["share_kg"]["2025"] > 0.5):
        fail("China's share of steel tonnes or Türkiye's share of core tonnes has changed")
    return res


def quarterly(monthly, product, origins):
    eu = monthly["products"][product]["importers"]["EU27_2020"]
    months = sorted(eu["EXT_EU27_2020"])
    out = []
    for y in (2024, 2025, 2026):
        for qn in range(4):
            ms = [f"{y}-{3 * qn + k + 1:02d}" for k in range(3)]
            if not all(m in eu["EXT_EU27_2020"] for m in ms):
                continue
            tot = sum(eu["EXT_EU27_2020"][m]["kg"] for m in ms)
            parts = {o: sum(eu.get(o, {}).get(m, {"kg": 0})["kg"] for m in ms) for o in origins}
            out.append({"label": f"Q{qn + 1} {y}", "total": tot, **parts})
    return out


def chart_quarters(series, origins, colours, names, title, events):
    left, top, width, height, bar = 44, 34, 560, 190, 34
    step = width / len(series)
    peak = max(s["total"] for s in series)
    scale = height / (peak * 1.12)
    body = []
    for i, s in enumerate(series):
        x = left + i * step + (step - bar) / 2
        y0 = top + height
        stack = [(o, s[o]) for o in origins] + [("other", s["total"] - sum(s[o] for o in origins))]
        for o, v in stack:
            h = v * scale
            if h <= 0:
                continue
            y0 -= h
            body.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bar}" height="{max(h - 1.5, 0.5):.1f}" fill="{colours[o]}">'
                        f'<title>{escape(s["label"])}: {escape(names[o])} {v / 1e6:,.1f} thousand tonnes</title></rect>')
        body.append(f'<text x="{x + bar / 2:.1f}" y="{y0 - 4:.1f}" text-anchor="middle" fill="{INK}">{s["total"] / 1e6:,.0f}</text>')
        body.append(f'<text x="{x + bar / 2:.1f}" y="{top + height + 14}" text-anchor="middle" fill="{MUT}" font-size="10">{escape(s["label"].replace(" 20", " ’"))}</text>')
    for k, (label, quarter, note) in enumerate(events):   # a dashed line at the end of the quarter in which the event fell
        i = next(j for j, s in enumerate(series) if s["label"] == quarter)
        x = left + (i + 1) * step
        y = 11 + 13 * k                                     # one text row per event, written to the left of its line
        body.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y - 9}" y2="{top + height}" stroke="{NAVY}" stroke-dasharray="3 3" opacity=".55"><title>{escape(note)}</title></line>')
        body.append(f'<text x="{x - 4:.1f}" y="{y}" fill="{NAVY}" font-size="10" text-anchor="end">{escape(label)}</text>')
    legend = []
    lx = left
    for o in list(origins) + ["other"]:
        legend.append(f'<rect x="{lx}" y="{top + height + 26}" width="10" height="10" fill="{colours[o]}"/>'
                      f'<text x="{lx + 14}" y="{top + height + 35}" fill="{INK}">{escape(names[o])}</text>')
        lx += 14 + 8 * len(names[o]) + 18
    return (f'<svg viewBox="0 0 {left + width + 10} {top + height + 44}" role="img" aria-label="{escape(title, quote=True)}" style="{FONT};font-size:11.5px">'
            f'<line x1="{left}" x2="{left + width}" y1="{top + height}" y2="{top + height}" stroke="{RULE}"/>' + "".join(body) + "".join(legend) + "</svg>")


def chart_us(us):
    left, plot, bar, step = 74, 380, 16, 24
    years = [str(y) for y in range(2019, 2026)]
    peak = max(us["years"][y]["units"] for y in years)
    out, y = [], 8
    for yr in years:
        d = us["years"][yr]
        we, wo = d["eu_units"] / peak * plot, (d["units"] - d["eu_units"]) / peak * plot
        out.append(f'<text x="{left - 8}" y="{y + 12}" text-anchor="end" fill="{INK}">{yr}</text>'
                   f'<rect x="{left}" y="{y}" width="{max(we - 1, 0.5):.1f}" height="{bar}" fill="{TEAL}"><title>{yr}: {d["eu_units"]:,} items from EU member states</title></rect>'
                   f'<rect x="{left + we:.1f}" y="{y}" width="{max(wo, 0.5):.1f}" height="{bar}" fill="{GREY}"><title>{yr}: {d["units"] - d["eu_units"]:,} items from other origins</title></rect>'
                   f'<text x="{left + we + wo + 6:.1f}" y="{y + 12}" fill="{INK}">{d["units"]:,} items, USD {d["usd"] / 1e9:.2f} bn</text>')
        y += step
    legend = (f'<rect x="{left}" y="{y + 4}" width="10" height="10" fill="{TEAL}"/><text x="{left + 14}" y="{y + 13}" fill="{INK}">From EU member states</text>'
              f'<rect x="{left + 170}" y="{y + 4}" width="10" height="10" fill="{GREY}"/><text x="{left + 184}" y="{y + 13}" fill="{INK}">From other origins</text>')
    return (f'<svg viewBox="0 0 640 {y + 22}" role="img" aria-label="US imports of liquid-dielectric transformers above 100,000 kVA, declared items by year" style="{FONT};font-size:12px">'
            + "".join(out) + legend + "</svg>")


# --------------------------------------------------------------------------------------------- exposure, 2025

def exposure_2025(inputs, filed):
    t, prod = inputs["trade"], inputs["production"]["values"]
    out = {}
    for key, spec in inputs["components"].items():
        s = t[key]["sums"]

        def g(flow, partner, year):
            return s.get(f"{flow}|{partner}|VALUE_IN_EUROS|{year}", 0)
        row_ = {}
        for year in ("2024", "2025"):
            imports = g("1", "EXT_EU27_2020", year) - g("1", "GB", year) - g("1", "XI", year)
            exports = g("2", "EXT_EU27_2020", year) - g("2", "GB", year) - g("2", "XI", year)
            row_[year] = {"imports": imports, "exports": exports, "china": g("1", "CN", year)}
        codes = spec["prodcom"]
        vals = [prod.get(c, {}).get("EU27_2020", {}).get("2025", {}) for c in codes]
        if all(v.get("PRODVAL") for v in vals):
            p = sum(v["PRODVAL"] for v in vals)
            flags = sorted({v.get("PVALFLAG") for v in vals if v.get("PVALFLAG")})
            base = sum(v.get("PVALBASE") or 0 for v in vals)
            r25 = row_["2025"]
            supply = p + r25["imports"] - r25["exports"]
            out[key] = {"label": EXPOSURE_LABELS[key], "production": p, "flags": flags, "rounding_base": base,
                        **r25, "supply": supply, "share_imports": r25["china"] / r25["imports"],
                        "share_supply": r25["china"] / supply,
                        "share_supply_2024": filed["components"][key]["published_share"],
                        "share_imports_2024": filed["components"][key]["share_of_imports"]}
        else:
            out[key] = {"label": EXPOSURE_LABELS[key], "missing": [c for c, v in zip(codes, vals) if not v.get("PRODVAL")],
                        "share_imports": row_["2025"]["china"] / row_["2025"]["imports"],
                        "share_imports_2024": filed["components"][key]["share_of_imports"]}
        # 2024 reproduction check against the filed figures
        r24 = row_["2024"]
        f24 = filed["components"][key]["recorded_2024_meur"]
        if abs(r24["imports"] / 1e6 - f24["imports_meur"]) > 0.2 or abs(r24["china"] / 1e6 - f24["imports_from_china_meur"]) > 0.2:
            fail(f"the 2024 Comext pull no longer reproduces the filed exposure figures for {key}")
    tr = out["transformers"]
    if not (tr["share_supply"] > tr["share_supply_2024"] and out["goes"]["share_supply"] > out["goes"]["share_supply_2024"]):
        fail("China's 2025 share of transformer or steel supply is no longer above its 2024 level")
    if "missing" not in out["inverters"]:
        fail("inverter production for 2025 is now published; add it to the 2025 table")
    return out


# --------------------------------------------------------------------------------------- steel inside transformers

def embedded(trade, ev):
    f = ev["factors"]
    value = trade["large_total_2025"]["eur"]
    rate = f["usd_per_eur_2025"]
    lo_p, hi_p = f["usd_per_mva"]
    lo_k, hi_k = f["goes_kg_per_mva"]
    mid_p, mid_k = (lo_p + hi_p) / 2, (lo_k + hi_k) / 2

    def goes_t(price, kg):
        return value / (price / rate) * kg / 1000
    central = goes_t(mid_p, mid_k)
    res = {"value": value, "mva": value / (mid_p / rate), "central_t": central,
           "price_range_t": sorted([goes_t(lo_p, mid_k), goes_t(hi_p, mid_k)]),
           "kg_range_t": [goes_t(mid_p, lo_k), goes_t(mid_p, hi_k)],
           "mass_per_mva_t": trade["large_total_2025"]["kg"] / (value / (mid_p / rate)) / 1000,
           "china_value_share": next(r["share"] for r in trade["large_origins"] if r["origin"] == "CN")}
    res["all_range_t"] = [goes_t(hi_p, lo_k), goes_t(lo_p, hi_k)]
    if not (res["kg_range_t"][0] < central < res["kg_range_t"][1] and res["price_range_t"][0] < central < res["price_range_t"][1]):
        fail("the Modelled steel estimate is not inside its one-at-a-time range")
    return res


# ------------------------------------------------------------------------------------------------- makers added

def lead_number(text):
    m = re.match(r"\s*([0-9][0-9,]*\.?[0-9]*)", text or "")
    return float(m.group(1).replace(",", "")) if m else None


INDIA = (  # company, fiscal year, label, how the company describes the backlog basis
    ("Transformers and Rectifiers (India) Ltd", "FY2025-26 (31 Mar 2026)", "Transformers and Rectifiers (India), whole company"),
    ("Hitachi Energy India", "FY2025-26 (31 Mar 2026)", "Hitachi Energy India, whole company (includes direct-current links)"),
    ("CG Power", "FY2025-26 (31 Mar 2026)", "CG Power and Industrial Solutions, Power Systems"),
    ("Siemens Energy India", "FY2026 (30 Sep 2026; also the latest quarter to Sep 2026)", "Siemens Energy India, Power Transmission"),
    ("Voltamp", "FY2025-26 (31 Mar 2026)", "Voltamp Transformers, whole company"),
)


def makers(rows):
    def pick(company, year):
        hit = [r for r in rows if r["company"].startswith(company) and r["fiscal_year"] == year]
        if len(hit) != 1:
            fail(f"expected one register row for {company} {year}, found {len(hit)}")
        return hit[0]
    india = []
    for company, year, label in INDIA:
        r = pick(company, year)
        b, v = lead_number(r["backlog"]), lead_number(r["revenue"])
        india.append({"label": label, "year": year.split(" (")[0], "backlog": b, "revenue": v, "unit": r["backlog_unit"],
                      "ratio": b / v, "capacity": r["capacity_stated"], "capacity_unit": r["capacity_unit"], "url": r["url"],
                      "document": r["document"], "page": r["page"]})
    astor = {y: pick("Astor", y) for y in ("2024", "2025", "9M 2026 (to 30.09.2026)")}
    china = {}
    for company, key in (("TBEA", "tbea"), ("China XD", "xd")):
        rev = [r for r in rows if r["company"].startswith(company) and r["fiscal_year"] in ("2021", "2025")
               and ("变压器" in r["segment"] or "电气设备产品" in r["segment"]) and "orders" not in r["segment"]]
        china[key] = {r["fiscal_year"]: r for r in rev}
    korea = {}
    for company in ("HD Hyundai Electric", "Hyosung Heavy Industries", "LS ELECTRIC"):
        korea[company] = {y: pick(company, y) for y in ("2021", "2025")}
    ratios = [x["ratio"] for x in india]
    if not (0.4 < min(ratios) < 1.0 and 3.0 < max(ratios) < 4.0):
        fail("the Indian makers' backlog ratios have left the stated range")
    return {"india": india, "astor": astor, "china": china, "korea": korea, "india_range": [min(ratios), max(ratios)]}


# ------------------------------------------------------------------------------------------------- html blocks

def html_bands(trade):
    out = []
    for key, b in trade["bands"].items():
        out.append(row(b["label"], [f'{meur(b["imports"]["2022"])} → {meur(b["imports"]["2025"])}',
                                    f'{meur(b["exports"]["2022"])} → {meur(b["exports"]["2025"])}',
                                    f'{pct(b["china"]["2022"])} → {pct(b["china"]["2025"])}',
                                    f'{pct(b["turkiye"]["2022"])} → {pct(b["turkiye"]["2025"])}']))
    return "\n".join(out)


def html_large_origins(trade):
    out = []
    for r in trade["large_origins"]:
        out.append(row(r["name"], [meur(r["eur"]["2022"]), meur(r["eur"]["2025"]), pct(r["share"]), f'{r["kg"] / 1000:,.0f}',
                                   f'{r["eur_per_kg"]:.1f}', f'{r["items"]:,}', f'{r["kg"] / r["items"] / 1000:,.1f}' if r["items"] else "—"]))
    t = trade["large_total_2025"]
    out.append(row("All origins outside the EU", [meur(trade["bands"]["transformers_large"]["imports"]["2022"]), meur(t["eur"]), "100%",
                                                    f'{t["kg"] / 1000:,.0f}', f'{t["eur"] / t["kg"]:.1f}', f'{t["su"]:,}', f'{t["kg"] / t["su"] / 1000:,.1f}'], "total"))
    return "\n".join(out)


def html_large_members(trade, n=10):
    return "\n".join(row(r["name"], [meur(r["eur"], 1), pct(r["china"]), pct(r["turkiye"]), f'{r["kg"] / 1000:,.0f}',
                                     f'{r["items"]:,}'])
                     for r in trade["large_members"][:n])


def html_prodcom(pc):
    years = ("2019", "2021", "2023", "2024", "2025")
    out = []

    def cell(v):
        if not v:
            return "—"
        if v.get("PVALFLAG") == ":C":
            return "withheld"
        val = v.get("PRODVAL")
        if val is None:
            return "—"
        q = v.get("PRODQNT")
        units = (f' · {int(q):,} units' + (f' (rounding base {int(v.get("PQNTBASE") or 0):,})' if v.get("PQNTFLAG") == ":R" else "")) if q and v.get("PQNTFLAG") != ":C" else ""
        flag = " (rounded)" if v.get("PVALFLAG") == ":R" else (" (estimate)" if v.get("PVALFLAG") == ":E" else "")
        return f'{val / 1e6:,.0f}{flag}{units}'
    for m in pc["members"]:
        out.append(row(m["name"], [cell(m["years"].get(y)) for y in years]))
    out.append(row("EU", [cell(pc["eu"].get(y)) for y in years], "total"))
    return "\n".join(out)


def html_us_origins(us):
    y = us["years"]["2025"]
    return ", ".join(f'{escape(US_NAMES.get(k, k))} {v:,}' for k, v in us["top_2025"]) + f', of {y["units"]:,} in all'


def html_goes_origins(st):
    out = []
    for r in st["goes_origins"]:
        out.append(row(r["name"], [f'{r["kg"] / 1000:,.0f}', pct(r["share_kg"]), meur(r["eur"], 1), f'{r["eur_t"]:,.0f}']))
    g = st["goes_2025"]
    out.append(row("All origins outside the EU", [f'{g["kg"] / 1000:,.0f}', "100%", meur(g["eur"], 1), f'{g["eur"] / g["kg"] * 1000:,.0f}'], "total"))
    return "\n".join(out)


def html_cores(st):
    out = [row(r["name"], [f'{r["kg"] / 1e6:,.1f}', pct(r["share_kg_2022"]), pct(r["share_kg"])]) for r in st["cores_origins"]]
    c = st["cores_2025"]
    out.append(row("All origins outside the EU", [f'{c["kg"] / 1e6:,.1f}', "100%", "100%"], "total"))
    return "\n".join(out)


def html_member_steel(st, n=6):
    return "\n".join(row(r["name"], [f'{r["kg"] / 1e6:,.1f}', pct(r["tr"]), pct(r["cn"])]) for r in st["cores_members"][:n])


def html_member_goes(st, n=6):
    return "\n".join(row(r["name"], [f'{r["kg"] / 1e6:,.1f}', pct(r["cn"])]) for r in st["goes_members"][:n])


def html_quotas(st):
    return "\n".join(row(f'{q["product"]}, {q["origin"]}', [f'{q["initial_t"]:,.0f}', f'{q["initial_t"] - q["balance_t"]:,.0f}', pct(q["used"]),
                                                               ("exhausted " + q["exhausted"].replace("-", ".")) if q["exhausted"] else "open"])
                     for q in st["quotas"])


def html_thresholds(ev):
    return "\n".join(row(t["band"], [t["taric"], f'{t["in_quota"]:,}' if isinstance(t["in_quota"], int) else t["in_quota"].replace("2800", "2,800").replace("3400", "3,400"),
                                     f'{t["out_of_quota"]:,}']) for t in ev["regulation"]["thresholds_eur_t"])


def html_exposure(ex):
    out = []
    for key, r in ex.items():
        if "missing" in r:
            out.append(row(r["label"], [pct(r["share_imports_2024"], 1), pct(r["share_imports"], 1), pct(r["share_supply_2024"] if False else None, 1),
                                        "not published: PRODCOM code " + ", ".join(r["missing"]) + " has no 2025 figure"]))
            continue
        flag = ""
        if ":R" in r["flags"]:
            flag = " (production rounded)"
        elif ":E" in r["flags"]:
            flag = " (production partly estimated)"
        out.append(row(r["label"], [pct(r["share_imports_2024"], 1), pct(r["share_imports"], 1), pct(r["share_supply_2024"], 1), pct(r["share_supply"], 1) + flag]))
    return "\n".join(out)


def short_operator(text):
    return re.sub(r"\s*\(renamed[^)]*\)", "", text).replace("KONCAR", "KONČAR").strip()


def with_unit(stated, unit):
    if not stated:
        return ""
    extra = [u.strip() for u in unit.split(";") if u.strip() and u.strip().split("/")[0].split()[0] not in stated]
    return stated + (" " + "; ".join(extra) if extra else "")


PLANT_SKIP = ("Wollsdorf", "service plant", "SBG Neumark", "(output)")


def html_plants(plants):
    out = []
    for p in sorted(plants, key=lambda r: (r["country_iso2"], r["operator"], r["plant"])):
        if any(s in p["plant"] for s in PLANT_SKIP):
            continue
        rating = " / ".join(x for x in (f'{p["max_mva"]} MVA' if p["max_mva"] else "", f'{p["max_kv"]} kV' if p["max_kv"] and "not stated" not in p["max_kv"] else "") if x) or "not stated"
        cap = with_unit(p["capacity_stated"], p["capacity_unit"]) + (f' (stated {p["capacity_date"][:4]})' if p["capacity_stated"] and p["capacity_date"][:4].isdigit() else "")
        out_ = with_unit(p["output_stated"], p["output_unit"]) + (f' ({p["output_year"]})' if p["output_stated"] and p["output_year"] else "")
        exp = ""
        if p["expansion_announced"]:
            exp = f'Announced {p["expansion_announced"]}: {p["expansion_capacity_added"]}'
            if p["expansion_investment"] and "not stated" not in p["expansion_investment"]:
                exp += f'; {p["expansion_investment"]}'
            if p["expansion_planned_completion"]:
                exp += f'; due {p["expansion_planned_completion"]}'
            exp += f'. Completion record: {re.sub(r" ?[(][^()]*[.]html[)]", "", p["expansion_completion_record"])}'
        status = p["status"]
        place = (p["town"] + ", " if p["town"] else "town not stated, ") + MEMBER_NAMES.get(p["country_iso2"], p["country_iso2"])
        out.append(f'<tr><th scope="row">{escape(short_operator(p["operator"]))}<br><span class="note">{escape(place)}</span></th>'
                   f'<td>{escape(rating)}</td><td>{escape(status)}</td><td>{escape(cap) or "not published"}</td><td>{escape(out_) or "not published"}</td>'
                   f'<td>{escape(exp) or "none found"}</td><td>{link(p["url"], (p["class"].split(";")[0].split("(")[0].strip() or "source").lower())}</td></tr>')
    return "\n".join(out)


EPISODE_ROWS = ("TenneT (Robert Kuik", "Stadtwerke Oranienburg", "50Hertz (in the four", "Ofgem (Annual Performance Report, Electr",
                "Ofgem (Annual Performance Report ET", "ACM (Autoriteit", "Landelijk Actieprogramma", "TenneT (draft investment", "ACER (PCI/PMI",
                "National Grid / Tata Steel")
PROCUREMENT_ROWS = ("50Hertz Transmission and Elia", "Amprion / GE Vernova", "TenneT framework with", "Terna (TED", "Energinet / Siemens Energy",
                    "E.ON / Hitachi Energy", "APG (with", "CRE (deliberation 2026-22 on RTE's SDDR", "Fingrid (TED", "Enedis / Hitachi Energy")


def pick_rows(rows, keys):
    out = []
    for k in keys:
        hit = [r for r in rows if r["body"].startswith(k)]
        if not hit:
            fail(f"the dated record '{k}' is missing from data/episodes.csv")
        out.append(hit[0])
    return out


def clean_tag(text):
    return re.sub(r"^\[[^\]]*\]\s*", "", text)


def quote_part(q):
    original, _, english = q.partition("||")
    english = english.replace("English translation (ours):", "").strip()
    if "of the Italian title" in english:          # a notice written mostly in English; only its title is Italian
        return original.strip(), ""
    return original.strip(), english


def html_episodes(rows, keys):
    out = []
    for r in pick_rows(rows, keys):
        original, english = quote_part(r["quote"])
        q = f'“{escape(english)}” (translated here)' if english else f'“{escape(original)}”'
        if len(q) > 420:
            q = q[:400].rsplit(" ", 1)[0] + " …”"
        delay = r["delay_months_stated"] if r["delay_months_stated"] not in ("n/a", "") else "—"
        out.append(f'<tr><th scope="row">{escape(r["date"])}<br><span class="note">{escape(r["country_iso2"])}</span></th>'
                   f'<td>{escape(r["body"].split(" (")[0])}: {escape(r["project_or_scope"])}</td><td>{escape(clean_tag(r["what_happened"]))}</td>'
                   f'<td>{escape(delay)}</td><td>{q} {link(r["url"], r["class"].split("(")[0].strip())}</td></tr>')
    return "\n".join(out)


LEAD_ROWS = (("power transformer", "Europe (27 ENTSO-E T"), ("power transformer (order 2025", "Europe"), ("phase-shifting", "Europe"),
             ("HVDC converter transformer", "Europe"), ("large power transformer", "US"), ("large power transformer (order to receipt)", "US"),
             ("bushings and on-load", "US"), ("large power transformer", "global (IEA"))


def html_lead(rows):
    out, used = [], set()
    for eq, region in LEAD_ROWS:
        hit = [r for r in rows if r["equipment"].startswith(eq) and r["region"].startswith(region) and id(r) not in used]
        if not hit:
            fail(f"lead-time record {eq} / {region} missing")
        r = hit[0]
        used.add(id(r))
        lo, hi = r["lead_time_low"], r["lead_time_high"]
        span = (f"{lo} to {hi}" if lo and hi and lo != hi else (lo or hi or "—")) + (f' {r["unit"]}' if (lo or hi) else "")
        if lo and not hi:
            span = f'at least {lo} {r["unit"]}'
        if hi and not lo:
            span = f'up to {hi} {r["unit"]}'
        out.append(f'<tr><th scope="row">{escape(r["region"].split(" (")[0])}<br><span class="note">{escape(r["statement_date"])}</span></th>'
                   f'<td>{escape(r["equipment"])}{(" " + escape(r["rating"])) if r["rating"] else ""}</td><td>{escape(span)}</td>'
                   f'<td>“{escape(r["quote"])}” {link(r["url"], r["body"].split(" (")[0] + ", " + r["page"])}</td></tr>')
    return "\n".join(out)


def html_makers(mk):
    out = []
    for r in mk["india"]:
        cap = f'{r["capacity"]} {r["capacity_unit"]}'.strip() if r["capacity"] else "not stated"
        urls = [u.strip() for u in r["url"].split(" | ") if u.strip()]
        links = link(urls[0], "filing") if len(urls) == 1 else ", ".join(link(u, f"filing {i}") for i, u in enumerate(urls, 1))
        out.append(f'<tr><th scope="row">{escape(r["label"])}</th><td>{escape(r["year"])}</td><td>{r["backlog"]:,.1f} {escape(r["unit"])}</td>'
                   f'<td>{r["revenue"]:,.1f}</td><td>{r["ratio"]:.1f}</td><td>{escape(cap)}</td><td>{links}</td></tr>')
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------- entry points

TRANSLATIONS = {"Thyssen-Krupp ogłosił początk": ("At the start of the year Thyssen-Krupp announced a halt to production "
                                                  "at its plant in France until September 2026.")}


def isbergues(steel_rows):
    keep = []
    for r in steel_rows:
        if (r["town"] in ("Isbergues", "Gelsenkirchen") or "temporarily ceased" in r["quote"]) and r["quote"] and \
                r["status_date"] in ("2025-12-11", "2026-03-26", "2026-08-28", "2026-09-18", "2026-09-21", "2026-12-08"):
            keep.append(r)
    keep = [r for r in keep if not r["quote"].startswith("The GOES producers")]
    seen, out = set(), []
    for r in sorted(keep, key=lambda r: r["status_date"]):
        if (r["status_date"], r["quote"][:40]) in seen:
            continue
        seen.add((r["status_date"], r["quote"][:40]))
        out.append(r)
    dates = [r["status_date"] for r in out]
    for need in ("2025-12-11", "2026-03-26", "2026-09-18", "2026-09-21", "2026-12-08"):
        if need not in dates:
            fail(f"the Isbergues record of {need} is missing")
    return out


def evaluate():
    ev = json.loads((HERE / "evidence_inputs.json").read_text(encoding="utf-8"))
    layer, members, monthly = jload("eu_layer_grid.json"), jload("comext_member_origin.json"), jload("comext_monthly_members.json")
    filed = jload("filed_inputs.json")
    trade = eu_trade(layer, members)
    pc = prodcom(jload("prodcom_members.json"))
    us = us_imports(cload("us_large_transformers.csv"))
    items = items_check(trade, pc["eu_units_2025"], us)
    st = steel(layer, members, ev, cload("tariff_quotas.csv"), monthly)
    ex = exposure_2025(jload("exposure_inputs_2025.json"), filed["exposure_2024"])
    emb = embedded(trade, ev)
    mk = makers(cload("makers_added.csv"))
    timeline = isbergues(cload("steel_plants.csv"))
    large = trade["bands"]["transformers_large"]
    net = {y: large["imports"][y] - large["exports"][y] for y in YEARS}
    if not (net["2024"] < net["2025"] < 0):
        fail("the EU is no longer a net exporter above 10 MVA in 2025, or the gap did not narrow from 2024")
    cn, trk = large["china"]["2025"], large["turkiye"]["2025"]
    if not (cn > 0.5 and 0.3 < trk < cn):
        fail("China and Türkiye no longer hold the stated shares of EU imports above 10 MVA in 2025")
    summary = {
        "eu_imports_above_10mva_eur": large["imports"], "eu_exports_above_10mva_eur": large["exports"],
        "china_share_value_2025": cn, "turkiye_share_value_2025": trk,
        "declared_items_2025": items["eu_items"], "prodcom_units_2025": pc["eu_units_2025"],
        "us_above_100mva_items": {y: v["units"] for y, v in us["years"].items()},
        "us_above_100mva_usd": {y: v["usd"] for y, v in us["years"].items()},
        "exposure_2025": {k: {kk: vv for kk, vv in v.items() if kk.startswith("share") or kk == "missing"} for k, v in ex.items()},
        "goes_unit_value_2025_eur_t": st["goes_uv"],
        "embedded_goes_2025_t_modelled": {"central": emb["central_t"], "kg_per_mva_range": emb["kg_range_t"], "price_range": emb["price_range_t"]},
    }
    return {"ev": ev, "trade": trade, "pc": pc, "us": us, "items": items, "st": st, "ex": ex, "emb": emb, "mk": mk,
            "timeline": timeline, "net": net, "summary": summary, "china_large_2025": cn, "turkiye_large_2025": trk,
            "plants": cload("plants_transformers.csv"), "episodes": cload("episodes.csv"), "lead": cload("lead_times.csv"),
            "monthly": monthly}


def nice_date(iso):
    names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    y, m, d = iso.split("-")
    return f"{int(d)} {names[int(m) - 1]} {y}"


def month_name(ym):
    return nice_date(ym + "-01").split(" ", 1)[1]


def template_values(r):
    ev, trade, pc, us, items, st, ex, emb, mk = (r[k] for k in ("ev", "trade", "pc", "us", "items", "st", "ex", "emb", "mk"))
    large = trade["bands"]["transformers_large"]
    usy = us["years"]
    goes_q = quarterly(r["monthly"], "goes", ("CN",))
    cores_q = quarterly(r["monthly"], "cores", ("TR", "CN"))
    events = [("Investigation opened 27 March 2026", "Q1 2026", "Safeguard investigation opened 27 March 2026"),
              ("Measure 25 September 2026", "Q3 2026", "Provisional measure in force 25 September 2026")]
    colours = {"CN": TEAL, "TR": AMBER, "JP": NAVY, "other": GREY}
    names = {"CN": "China", "TR": "Türkiye", "JP": "Japan", "other": "Other origins"}
    def speaker(t):
        if "competitor" in t["class"]:
            return "Stalprodukt, a competing Union producer, half-year report", next((v for k, v in TRANSLATIONS.items() if t["quote"].startswith(k)), None)
        if "regulator" in t["class"]:
            return "Implementing Regulation (EU) 2026/2133, recital 88", None
        if "annual report" in t["class"]:
            return "thyssenkrupp AG, annual report 2025/2026", None
        return "thyssenkrupp Steel, press release", None
    items_ = []
    for t in r["timeline"]:
        who, english = speaker(t)
        page = re.sub(r"\s*\(.*", "", t["page"]) if t["page"] and t["page"] != "html" else ""
        tail = f' (translated here: “{escape(english)}”)' if english else ""
        items_.append(f'<li><b>{escape(nice_date(t["status_date"]))}.</b> {escape(who)}: “{escape(t["quote"])}”{tail} '
                      f'{link(t["url"], "Source" + (", p. " + page if page else ""))}.</li>')
    timeline = "\n".join(items_)
    sp, reg = ev["stalprodukt_h1_2026"], ev["regulation"]
    quota = {q["order"]: q for q in st["quotas"]}
    cores = {x["origin"]: x for x in st["cores_origins"]}
    goes_o = {x["origin"]: x for x in st["goes_origins"]}
    cmem = {x["member"]: x for x in st["cores_members"]}
    gmem = {x["member"]: x for x in st["goes_members"]}
    lmem = {x["member"]: x for x in trade["large_members"]}
    tx, gx = ex["transformers"], ex["goes"]
    astor = mk["astor"]
    tbea, xd, kr = mk["china"]["tbea"], mk["china"]["xd"], mk["korea"]
    pub = {m["member"]: m for m in pc["published_2025"]}

    def per_unit(m):
        return f'{pub[m]["v2025"] / int(pub[m]["years"]["2025"]["PRODQNT"]) / 1e6:.2f}'

    def num(text):
        return float(str(text).replace(",", ""))
    spt, mkt, fac = ev["steel_plants_text"], ev["makers_text"], ev["factors"]
    kpt = next(p for p in r["plants"] if p["plant"].endswith("(output)"))
    linz = next(p for p in r["plants"] if p["plant"] == "Linz transformer plant")
    done = [p for p in r["plants"] if p["expansion_completion_record"].startswith("completed") and "Wollsdorf" not in p["plant"]]
    if not {p["town"] for p in done} >= {"Bad Honnef", "Lodz"}:
        fail("the completion records for Bad Honnef and Łódź are missing from the plant register")
    completions = "Hitachi Energy inaugurated its Bad Honnef expansion on 12 November 2026, and ZREW opened its new Łódź plant on 5 November 2026"
    for needle in ("2026-11-12", "2026-11-05"):
        if not any(needle in p["expansion_completion_record"] + p["status_date"] for p in done):
            fail("a completion date stated on the page is not in the plant register")
    for needle in ("31.3.2029", "14/04/2026"):
        if not any(needle in e["quote"] + e["what_happened"] for e in r["episodes"]):
            fail("the Fingrid order and delivery dates stated on the page are not in the records")
    quarters = quarterly(r["monthly"], "goes", ())
    if max(quarters, key=lambda q: q["total"])["label"] != "Q2 2026":
        fail("the second quarter of 2026 is no longer the highest quarter of steel imports shown")
    eu_m = r["monthly"]["products"]["goes"]["importers"]["EU27_2020"]["EXT_EU27_2020"]
    if max(eu_m, key=lambda m: eu_m[m]["kg"]) != "2026-06":
        fail("June 2026 is no longer the highest month of steel imports shown")
    bands = trade["bands"]
    growth = {k: b["imports"]["2025"] / b["imports"]["2022"] for k, b in bands.items()}
    if max(growth, key=growth.get) != "transformers_large" or min(growth.values()) <= 1:
        fail("imports no longer rose in every size band, fastest above 10 MVA")
    india = next(o for o in trade["large_origins"] if o["origin"] == "IN")["share"]
    extra = {
        "reg_opened": reg["investigation_opened"], "china_unlisted": ", ".join(mkt["china_not_listed"]),
        "large_in": pct(india, 1),
        "reg_slc_quote": escape(reg["slc_relocation_quote"]),
        "sp_cap": f'{spt["stalprodukt_capacity_t"]:,}', "sp_s25": f'{spt["stalprodukt_sales_t"]["2025"]:,}',
        "sp_s24": f'{spt["stalprodukt_sales_t"]["2024"]:,}', "sp_hib": pct(spt["stalprodukt_hib_h1_2026"]),
        "tk_grade": escape(spt["tk_best_grade"]), "tk_quote": escape(spt["tk_share_quote"]),
        "kpt_rev": f'{int(kpt["output_stated"].split()[0].replace(".", "")) / 1000:,.1f}', "linz_units": escape(linz["output_stated"].split(" (")[0]),
        "completions": completions,
        "tbea_out_quote": escape(mkt["tbea_output_quote"]), "tbea_out_tr": escape(mkt["tbea_output_translation"]),
        "xd_out": f'{mkt["xd_output_2025_kva"] / 1e6:,.0f}', "astor_eu": pct(mkt["astor_eu_export_share_2025"], 1),
        "lpt_usd_lo": f'{fac["usd_per_mva"][0] * 100 / 1e6:.1f}', "lpt_usd_hi": f'{fac["usd_per_mva"][1] * 100 / 1e6:.1f}',
        "lpt_t_lo": str(fac["lpt_weight_t"][0]), "lpt_t_hi": str(fac["lpt_weight_t"][1]),
    }
    return extra | {
        "large_2022": meur(large["imports"]["2022"]), "large_2025": meur(large["imports"]["2025"]),
        "large_cn": pct(large["china"]["2025"]), "large_tr": pct(large["turkiye"]["2025"]),
        "large_cn_2022": pct(large["china"]["2022"]), "large_tr_2022": pct(large["turkiye"]["2022"]),
        "large_exp_2025": meur(large["exports"]["2025"]), "large_exp_2024": meur(large["exports"]["2024"]),
        "net_2024": meur(-r["net"]["2024"]), "net_2025": meur(-r["net"]["2025"]),
        "band_rows": html_bands(trade), "large_origin_rows": html_large_origins(trade), "large_member_rows": html_large_members(trade),
        "es_large": meur(lmem["ES"]["eur"]), "es_cn": pct(lmem["ES"]["china"]), "gr_cn": pct(lmem["GR"]["china"]),
        "ro_cn": pct(lmem["RO"]["china"]), "pl_tr_large": pct(lmem["PL"]["turkiye"]),
        "medium_2025": meur(trade["bands"]["transformers_medium"]["imports"]["2025"]),
        "medium_cn": pct(trade["bands"]["transformers_medium"]["china"]["2025"]),
        "medium_tr": pct(trade["bands"]["transformers_medium"]["turkiye"]["2025"]),
        "items_eu": f'{items["eu_items"]:,}', "items_kg": f'{items["eu_kg_per_item"] / 1000:.1f}', "items_cn": f'{items["china_items"]:,}',
        "items_cn_kg": f'{items["china_kg_per_item"] / 1000:.1f}', "items_es_n": f'{items["spain_cn_items"]:,}',
        "items_es_kg": f'{items["spain_cn_kg_per_item"]:,.0f}', "items_kr_kg": f'{items.get("korea_kg_per_item", 0) / 1000:,.0f}',
        "us41_kg": f'{items["us_kg_per_item_41"] / 1000:.0f}', "us80_kg": f'{items["us_kg_per_item_80"] / 1000:.0f}',
        "us_last_month": month_name(us["last_month_2026"]),
        "lpt_weight_quote": escape(ev["factors"]["lpt_weight_quote"]),
        "pc_rows": html_prodcom(pc), "pc_value_2025": f'{pc["eu_value_2025"] / 1e9:.2f}', "pc_units_2025": f'{pc["eu_units_2025"]:,}',
        "pc_published_share": pct(pc["published_value_2025"] / pc["eu_value_2025"]),
        "pc_withheld": ", ".join(m["name"] for m in pc["withheld_2025"]), "pc_withheld_n": NUMBER_WORDS.get(len(pc["withheld_2025"]), str(len(pc["withheld_2025"]))),
        "pc_dehr": pct(pc["germany_croatia_2025"] / pc["eu_value_2025"]),
        "pc_de_per_unit": per_unit("DE"), "pc_hr_per_unit": per_unit("HR"), "pc_it_per_unit": per_unit("IT"),
        "us_chart": chart_us(us), "us_2019": f'{usy["2019"]["units"]:,}', "us_2025": f'{usy["2025"]["units"]:,}',
        "us_usd_2019": f'{usy["2019"]["usd"] / 1e9:.2f}', "us_usd_2025": f'{usy["2025"]["usd"] / 1e9:.2f}',
        "us_eu_share_2019": pct(usy["2019"]["eu_usd"] / usy["2019"]["usd"]), "us_eu_share_2025": pct(usy["2025"]["eu_usd"] / usy["2025"]["usd"]),
        "us_eu_items_2025": f'{usy["2025"]["eu_units"]:,}', "us_eu_usd_2025": f'{usy["2025"]["eu_usd"] / 1e9:.2f}',
        "us_per_item_2025": f'{usy["2025"]["usd"] / usy["2025"]["units"] / 1e6:.2f}',
        "us_top": html_us_origins(us), "us_eu_top": ", ".join(f"{escape(k)} {v}" for k, v in us["eu_top_2025"]),
        "goes_origin_rows": html_goes_origins(st), "goes_uv_cn": f'{st["goes_uv"]["CN"]:,.0f}', "goes_uv_jp": f'{st["goes_uv"]["JP"]:,.0f}',
        "goes_uv_kr": f'{st["goes_uv"]["KR"]:,.0f}', "goes_cn_kg_share": pct(goes_o["CN"]["share_kg"]),
        "goes_jp_kg_share": pct(goes_o["JP"]["share_kg"]), "goes_kt_2025": f'{st["goes_2025"]["kg"] / 1e6:,.1f}',
        "th_mid": f'{st["threshold_mid"]:,}', "th_high": f'{st["threshold_high"]:,}',
        "threshold_rows": html_thresholds(ev), "goes_member_rows": html_member_goes(st),
        "it_goes_share": pct(gmem["IT"]["kg"] / st["goes_2025"]["kg"]), "it_goes_cn": pct(gmem["IT"]["cn"]),
        "cores_rows": html_cores(st), "cores_member_rows": html_member_steel(st), "cores_kt_2025": f'{st["cores_2025"]["kg"] / 1e6:,.1f}',
        "cores_tr": pct(cores["TR"]["share_kg"]), "cores_tr_2022": pct(cores["TR"]["share_kg_2022"]), "cores_ae": pct(cores["AE"]["share_kg"]),
        "cores_ae_2022": pct(cores["AE"]["share_kg_2022"]), "cores_cn": pct(cores["CN"]["share_kg"]), "pl_cores_tr": pct(cmem["PL"]["tr"]),
        "reg_grade_quote": escape(reg["grade_bands_quote"]), "reg_price_quote": escape(reg["prices_per_grade_quote"]),
        "reg_supply_quote": escape(reg["theoretical_supply_quote"]), "reg_stop_quote": escape(reg["plant_stop_quote"]),
        "reg_cost_quote": escape(reg["goes_cost_share_quote"]), "reg_core_quote": escape(reg["cores_in_transformers_quote"]),
        "reg_core_duty": f'{reg["cores_in_transformers_eur_per_t"]:,}', "reg_import_price_2025": f'{reg["import_price_goes_eur_t"]["2025"]:,}',
        "reg_union_price_2025": f'{reg["union_sale_price_goes_eur_t"]["2025"]:,}', "reg_producers_quote": escape(reg["producers_quote"]),
        "goes_chart": chart_quarters(goes_q, ("CN",), colours, names, "EU imports of grain-oriented electrical steel by quarter, thousand tonnes", events),
        "cores_chart": chart_quarters(cores_q, ("TR", "CN"), colours, names, "EU imports of steel laminations and cores by quarter, thousand tonnes", events),
        "june_kt": f'{st["goes_june_2026_kg"] / 1e6:.1f}', "june_cn_kt": f'{st["goes_june_2026_cn_kg"] / 1e6:.1f}',
        "may_kt": f'{st["goes_may_2026_kg"] / 1e6:.1f}', "h1_kt": f'{st["goes_h1_2026_kg"] / 1e6:.1f}',
        "sp_h1": f'{sp["eu_goes_imports_h1_2026_kt"]:.1f}', "sp_quote": escape(sp["quote"]), "sp_translation": escape(sp["translation"]),
        "monthly_last": month_name(st["last_month"]),
        "quota_rows": html_quotas(st), "cores_cn_quota": f'{quota["090540"]["initial_t"]:,.0f}', "goes_cn_used": pct(quota["090535"]["used"]),
        "goes_jp_used": pct(quota["090536"]["used"]), "tr_used": pct(quota["090539"]["used"]),
        "isbergues_timeline": timeline,
        "episode_rows": html_episodes(r["episodes"], EPISODE_ROWS), "procurement_rows": html_episodes(r["episodes"], PROCUREMENT_ROWS),
        "lead_rows": html_lead(r["lead"]),
        "exposure_rows": html_exposure(ex), "ex_tr_imp": pct(tx["share_imports"], 1), "ex_tr_sup": pct(tx["share_supply"], 1),
        "ex_tr_sup24": pct(tx["share_supply_2024"], 1), "ex_goes_imp": pct(gx["share_imports"], 1), "ex_goes_sup": pct(gx["share_supply"], 1),
        "ex_goes_sup24": pct(gx["share_supply_2024"], 1), "ex_goes_base": f'{gx["rounding_base"] / 1e6:,.0f}',
        "ex_inv_missing": ", ".join(ex["inverters"]["missing"]),
        "emb_value": meur(emb["value"]), "emb_mva": f'{round(emb["mva"], -2):,.0f}', "emb_central": f'{emb["central_t"] / 1000:,.1f}',
        "emb_kg_lo": f'{emb["kg_range_t"][0] / 1000:,.1f}', "emb_kg_hi": f'{emb["kg_range_t"][1] / 1000:,.1f}',
        "emb_p_lo": f'{emb["price_range_t"][0] / 1000:,.1f}', "emb_p_hi": f'{emb["price_range_t"][1] / 1000:,.1f}',
        "emb_share_direct": pct(emb["central_t"] * 1000 / st["goes_2025"]["kg"]), "emb_mass_per_mva": f'{emb["mass_per_mva_t"]:.2f}',
        "emb_china": f'{emb["central_t"] * emb["china_value_share"] / 1000:,.1f}',
        "f_kg_lo": str(ev["factors"]["goes_kg_per_mva"][0]), "f_kg_hi": str(ev["factors"]["goes_kg_per_mva"][1]),
        "f_p_lo": f'{ev["factors"]["usd_per_mva"][0]:,}', "f_p_hi": f'{ev["factors"]["usd_per_mva"][1]:,}',
        "f_rate": f'{ev["factors"]["usd_per_eur_2025"]:.2f}', "f_kg_quote": escape(ev["factors"]["goes_kg_per_mva_quote"]),
        "plant_rows": html_plants(r["plants"]),
        "india_rows": html_makers(mk), "india_lo": f'{mk["india_range"][0]:.1f}', "india_hi": f'{mk["india_range"][1]:.1f}',
        "astor_2024": astor["2024"]["backlog"], "astor_2025": astor["2025"]["backlog"], "astor_9m": astor["9M 2026 (to 30.09.2026)"]["backlog"],
        "astor_rev_2025": f'{num(astor["2025"]["revenue"]):,.0f}', "astor_url": escape(astor["2025"]["url"], quote=True),
        "astor_cap": f'{num(astor["2025"]["capacity_stated"]):,.0f}',
        "tbea_2021": f'{num(tbea["2021"]["revenue"]) / 1e5:,.1f}', "tbea_2025": f'{num(tbea["2025"]["revenue"]) / 1e5:,.1f}',
        "tbea_url": escape(tbea["2025"]["url"], quote=True),
        "xd_2021": f'{num(xd["2021"]["revenue"]) / 1e9:,.1f}', "xd_2025": f'{num(xd["2025"]["revenue"]) / 1e5:,.1f}',
        "xd_url": escape(xd["2025"]["url"], quote=True),
        "hd_eu_2021": f'{num(kr["HD Hyundai Electric"]["2021"]["revenue"]) / 1000:,.0f}', "hd_eu_2025": f'{num(kr["HD Hyundai Electric"]["2025"]["revenue"]) / 1000:,.0f}',
        "hy_eu_2021": f'{num(kr["Hyosung Heavy Industries"]["2021"]["revenue"]) / 1000:,.0f}', "hy_eu_2025": f'{num(kr["Hyosung Heavy Industries"]["2025"]["revenue"]) / 1000:,.0f}',
        "ls_eu_2021": f'{num(kr["LS ELECTRIC"]["2021"]["revenue"]) / 1000:,.0f}', "ls_eu_2025": f'{num(kr["LS ELECTRIC"]["2025"]["revenue"]) / 1000:,.0f}',
        "hd_url": escape(kr["HD Hyundai Electric"]["2025"]["url"], quote=True), "hy_url": escape(kr["Hyosung Heavy Industries"]["2025"]["url"], quote=True),
        "ls_url": escape(kr["LS ELECTRIC"]["2025"]["url"], quote=True),
    }
