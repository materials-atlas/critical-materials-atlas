"""Build the static tungsten study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 Nov 2026), article.html.in,
out/tungsten_tonnage.json (trade by weight and six markets' suppliers, written by extract_tonnage.py),
out/tungsten_eu_monthly.json (EU monthly imports by CN8 line, written by fetch_eu_monthly.py) and
out/tungsten_trade.json (trade by value, written by extract_baci.py). No network access. Run from the repository root:
    python tungsten-chain/record_tungsten.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TONNAGE = HERE / "out" / "tungsten_tonnage.json"
EU = HERE / "out" / "tungsten_eu_monthly.json"
TRADE = HERE / "out" / "tungsten_trade.json"
OUT = HERE / "out" / "tungsten_chain.json"
ARTICLE = HERE / "tungsten-chain.html"

TITLE = "Tungsten: China mines four-fifths; the EU exports concentrate and scrap and buys its intermediates from China and Vietnam"
DECK = ("On USGS estimates China produced 82% of mined tungsten in 2024 and bought 45% of the concentrate that was traded. By weight it shipped "
        "a quarter of traded tungstates and 41% of unwrought tungsten. Its export licence of 4 February 2025 covers APT, "
        "oxides, carbide and some solid tungsten, not concentrate, powder or ferrotungsten.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
TABLE_KEYS = ("ore", "tungstates", "carbides_basket", "ferrotungsten", "powder", "unwrought", "tool_tips")
SHORT = {"ore": "Concentrate", "tungstates": "Tungstates (APT)", "carbides_basket": "Carbides (basket)", "ferrotungsten": "Ferrotungsten",
         "powder": "Tungsten powder", "unwrought": "Unwrought tungsten", "tool_tips": "Carbide or cermet tool tips"}
CONTROLLED = {"ore": "no", "tungstates": "APT, yes", "carbides_basket": "tungsten carbide, yes", "ferrotungsten": "no",
              "powder": "no", "unwrought": "in part", "tool_tips": "no"}
EU_LINES = ("ore", "tungstates", "oxides", "carbides", "ferrotungsten", "powder", "unwrought", "inserts")
EU_LABEL = {"ore": "Ores and concentrates", "tungstates": "Tungstates", "oxides": "Tungsten oxides and hydroxides",
            "carbides": "Carbides of tungsten", "ferrotungsten": "Ferrotungsten", "powder": "Tungsten powders",
            "unwrought": "Unwrought tungsten", "inserts": "Indexable inserts of sintered carbide or cermets"}
EU_CONTROLLED = {"ore": "no", "tungstates": "APT", "oxides": "yes", "carbides": "yes", "ferrotungsten": "no", "powder": "no",
                 "unwrought": "in part", "inserts": "no"}
# the windows of the atlas's export-controls study: the 24 months before announcement, months 7-12 after entry into force
WINDOWS = {"before": ("2023-02", "2025-01"), "months_7_12": ("2025-09", "2026-02"), "latest": ("2026-04", "2026-09")}
EU_NAMES = {"VN": "Vietnam", "US": "United States", "IL": "Israel", "KR": "South Korea", "CH": "Switzerland", "ZA": "South Africa",
            "GB": "United Kingdom", "CN": "China", "TW": "Taiwan", "HK": "Hong Kong", "RU": "Russia"}
HUBS = ("Netherlands", "Belgium", "Singapore", "Hong Kong")
HISTORY = (("mcs2006", 2005), ("mcs2011", 2010), ("mcs2016", 2015), ("mcs2021", 2020), ("mcs2024", 2022), ("mcs2025", 2023),
           ("mcs2026", 2024), ("mcs2026", 2025))
NAVY, TEAL, AMBER, GREY, INK, MUT, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#667179", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def tonnes(x, step=100):
    return f"{round(x / step) * step:,.0f}"


def listing(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def the(name):
    return "the " + name if name in ("Philippines", "Netherlands", "United States", "United Kingdom") else name


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def edition(inputs, ed, year):
    t = inputs["mine_production"][ed]
    i = t["years"].index(year)
    return {"china": t["rows"]["China"][i], "world": t["world"][i], "share": t["rows"]["China"][i] / t["world"][i],
            "estimate": year in t.get("estimated", []), "rows": {k: v[i] for k, v in t["rows"].items()}}


def eu_windows(eu):
    out = {}
    for key in EU_LINES:
        line = eu["lines"][key]
        months, parts = line["months"], line["partners"]
        rec = {"cn8": line["cn8"], "label": line["label"]}
        for w, (a, b) in WINDOWS.items():
            idx = [i for i, m in enumerate(months) if a <= m <= b]
            n = len(idx)

            def mean(p, f):
                s = parts.get(p, {}).get(f)
                return sum(s[i] for i in idx) / n if s else 0.0

            tot_t, cn_t = mean("EXT_EU", "kg") / 1000, mean("CN", "kg") / 1000
            tot_e, cn_e = mean("EXT_EU", "eur"), mean("CN", "eur")
            others = {p: mean(p, "kg") / 1000 for p in parts if p not in ("EXT_EU",)}
            top = sorted(others.items(), key=lambda kv: -kv[1])[:3]
            top = [(EU_NAMES.get(p, parts[p]["name"].split(" (")[0]), v) for p, v in top]
            rec[w] = {"months": n, "total_t": tot_t, "china_t": cn_t, "china_share": cn_t / tot_t if tot_t else None,
                      "unit_value_eur_kg": tot_e / (tot_t * 1000) if tot_t else None,
                      "china_unit_value_eur_kg": cn_e / (cn_t * 1000) if cn_t else None,
                      "top": [(name, v / tot_t if tot_t else None) for name, v in top],
                      "partner_share": {p: v / tot_t for p, v in others.items() if tot_t and v}}
        # the calendar year 2024, for comparison with the material profile
        idx = [i for i, m in enumerate(months) if m.startswith("2024-")]
        tot_q = sum(parts["EXT_EU"]["kg"][i] for i in idx)
        tot_v = sum(parts["EXT_EU"]["eur"][i] for i in idx)
        rec["year_2024"] = {"total_t": tot_q / 1000, "total_eur": tot_v,
                            "value_shares": {EU_NAMES.get(p, parts[p]["name"].split(" (")[0]): sum(parts[p]["eur"][i] for i in idx) / tot_v for p in parts if p != "EXT_EU"},
                            "china_tonnage_share": sum(parts.get("CN", {"kg": [0] * len(months)})["kg"][i] for i in idx) / tot_q}
        rec["last_month"] = max(m for i, m in enumerate(months) if parts["EXT_EU"]["kg"][i] or parts["EXT_EU"]["eur"][i])
        out[key] = rec
    return out


def evaluate(inputs):
    mp = inputs["mine_production"]
    for ed, t in mp.items():
        if ed.startswith("_"):
            continue
        for i, y in enumerate(t["years"]):
            s = sum(v[i] for v in t["rows"].values())
            if abs(s / t["world"][i] - 1) > 0.01:
                raise SystemExit(f"{ed} {y}: the country rows ({s:,}) do not add to the published world total ({t['world'][i]:,})")
    now, est = edition(inputs, "mcs2026", 2024), edition(inputs, "mcs2026", 2025)
    ranked = sorted((k for k in now["rows"] if k != "Other countries"), key=now["rows"].get, reverse=True)
    history = [{"edition": ed, "year": y, **{k: v for k, v in edition(inputs, ed, y).items() if k != "rows"}} for ed, y in HISTORY]
    revisions = {"2023": {"first": edition(inputs, "mcs2024", 2023), "second": edition(inputs, "mcs2025", 2023)},
                 "2024": {"first": edition(inputs, "mcs2025", 2024), "second": edition(inputs, "mcs2026", 2024)}}
    bgs = inputs["bgs_2024"]["rows"]
    bgs_total = sum(bgs.values())
    res = inputs["reserves_mcs2026"]
    myb = inputs["myb2021"]
    mine = {"china_2024": now["share"], "china_t_2024": now["china"], "world_2024": now["world"], "leader_2024": ranked[0],
            "second_2024": ranked[1], "second_share_2024": now["rows"][ranked[1]] / now["world"],
            "china_2025": est["share"], "world_2025": est["world"], "kazakhstan_2025": est["rows"]["Kazakhstan"],
            "bgs_total_2024": bgs_total, "bgs_china_2024": bgs["China"] / bgs_total, "bgs_vietnam_t": bgs["Vietnam"],
            "usgs_vietnam_t": now["rows"]["Vietnam"], "myb_china_2021": myb["china_2021_t"] / myb["world_2021_t"],
            "reserves_china_max_share": res["rows"]["China"] / res["world_floor"], "history": history,
            "revisions": {y: {k: {"china": v["china"], "world": v["world"], "share": v["share"]} for k, v in r.items()} for y, r in revisions.items()}}

    tn = load(TONNAGE)
    year, base = str(tn["years"][-1]), str(tn["market_years"][0])
    by = tn["by_year"]
    trade = {}
    for key in TABLE_KEYS + ("oxides_basket", "wire", "scrap", "other_wrought"):
        cur, old = by[year][key], by[base][key]
        label = ("Tool plates, tips and the like of sintered carbide or cermets (basket)" if key == "tool_tips"
                 else tn["products"][key]["label"])   # 13 Dec 2026: the line holds tungsten-free cermets too
        rec = {"code": tn["products"][key]["code"], "label": label, "basket": tn["products"][key].get("basket", False) or key == "tool_tips",
               "world_t": cur["world"]["tonnes"], "world_usd": cur["world"]["usd_thousand"] * 1000,
               "leader": cur["world"]["top"][0]["name"], "leader_share": cur["world"]["top"][0]["share"],
               "top_exporters": [(t["name"], t["share"]) for t in cur["world"]["top"]],
               "top_importers": [(t["name"], t["share"]) for t in cur["importers"]],
               "china_export": cur["china_export_share"], "china_export_value": cur["china_export_share_value"],
               "china_import": cur["china_import_share"], "china_export_base": old["china_export_share"],
               "china_series": {y: by[y][key]["china_export_share"] for y in by}}
        if "markets" in cur:
            rec["markets"] = {m: {"tonnes": cur["markets"][m]["tonnes"], "from_china": None if m == "China" else cur["markets"][m]["share_from_china"],
                                  "largest": cur["markets"][m]["top"][0]["name"] if cur["markets"][m]["top"] else None,
                                  "largest_share": cur["markets"][m]["top"][0]["share"] if cur["markets"][m]["top"] else None}
                              for m in MARKETS}
        trade[key] = rec
    conv = inputs["myb2021"]["concentrate_conversion"]
    w_per_t = conv["grade_wo3"] * inputs["myb2021"]["wo3_tungsten_fraction"]
    ore = by[year]["ore"]
    modelled = {"tungsten_per_tonne_concentrate": w_per_t, "usgs_ratio": conv["tungsten_t"] / conv["gross_t"],
                "world_ore_trade_w_t": ore["world"]["tonnes"] * w_per_t, "share_of_mine_output": ore["world"]["tonnes"] * w_per_t / now["world"],
                "china_ore_imports_w_t": ore["china_imports_t"] * w_per_t, "china_imports_over_china_mine": ore["china_imports_t"] * w_per_t / now["china"],
                "check_2021_modelled_t": by["2021"]["ore"]["china_imports_t"] * w_per_t, "check_2021_usgs_t": myb["china_imports_2021_t"],
                "china_ore_suppliers": [(t["name"], t["share"]) for t in ore["china_ore_suppliers"]["top"]]}
    eu = eu_windows(load(EU))

    t, m = trade, mine
    tu, fw, uw, pw, cb, tt = (t[k] for k in ("tungstates", "ferrotungsten", "unwrought", "powder", "carbides_basket", "tool_tips"))
    checks = [
        (m["leader_2024"] == "China" and round(100 * m["china_2024"]) == 82, "China's share of 2024 mine output is no longer 82% (USGS 2026)"),
        (round(100 * m["china_2025"]) == 79 and m["kazakhstan_2025"] > 0, "the 2025 estimate no longer reads 79% with Kazakhstan producing"),
        (round(100 * m["bgs_china_2024"]) == 78 and m["bgs_vietnam_t"] > m["usgs_vietnam_t"], "the BGS contrast for 2024 has changed"),
        (all(0.785 <= h["share"] <= 0.92 for h in m["history"]), "a USGS edition puts China outside 79% to 92%: the 'four-fifths or more' sentence is wrong"),
        (round(100 * m["revisions"]["2023"]["first"]["share"]) == 81 and round(100 * m["revisions"]["2023"]["second"]["share"]) == 83,
         "the 2023 revision sentence no longer matches the editions"),
        (m["reserves_china_max_share"] < 0.54, "China's share of reserves is no longer at most 53%"),
        (t["ore"]["china_export"] < 0.02 and t["ore"]["china_import"] > 0.4 and t["ore"]["top_importers"][0][0] == "China",
         "China is no longer a negligible exporter and the largest importer of traded concentrate"),
        (tu["leader"] == "Taiwan" and tu["china_export"] < 0.3 and tu["china_export_value"] > tu["china_export"], "the tungstates reading has changed"),
        (fw["leader"] == "China" and fw["china_export"] > 0.55 and 0.35 < uw["china_export"] < 0.45 and uw["china_export_value"] > 0.6,
         "the ferrotungsten or unwrought-tungsten shares in the text no longer match"),
        (pw["china_export"] < 0.3 and cb["leader"] == "China" and 0.4 < cb["china_export"] < 0.45, "the powder or carbide shares have changed"),
        (all(t[k]["china_export"] < m["china_2024"] for k in TABLE_KEYS), "China's export share of a traded form now exceeds its mine share"),
        (tt["china_export"] > 2 * tt["china_export_value"], "China's share of cermet tool tips is no longer far higher by weight than by value"),
        (fw["markets"]["Japan"]["from_china"] > 0.99 and fw["markets"]["South Korea"]["from_china"] > 0.99 and fw["markets"]["United States"]["from_china"] < 0.1,
         "the ferrotungsten reading for Japan, South Korea and the United States has changed"),
        (uw["markets"]["United States"]["from_china"] > 0.85 and uw["markets"]["Japan"]["from_china"] > 0.95 and uw["markets"]["European Union"]["largest"] != "China",
         "the unwrought-tungsten reading by market has changed"),
        (tu["markets"]["South Korea"]["largest"] == "Taiwan" and tu["markets"]["Japan"]["largest"] == "China", "the tungstates reading by market has changed"),
        (abs(modelled["check_2021_modelled_t"] / modelled["check_2021_usgs_t"] - 1) < 0.05, "the concentrate conversion no longer reproduces the USGS 2021 import figure"),
        (abs(modelled["usgs_ratio"] - w_per_t) < 0.005, "the 65% WO3 conversion no longer matches the USGS ratio"),
        (eu["tungstates"]["months_7_12"]["china_share"] > eu["tungstates"]["before"]["china_share"] and
         eu["tungstates"]["months_7_12"]["total_t"] < eu["tungstates"]["before"]["total_t"], "the EU tungstates reading has changed"),
        (eu["oxides"]["months_7_12"]["china_t"] < eu["oxides"]["before"]["china_t"] and eu["powder"]["months_7_12"]["china_t"] < eu["powder"]["before"]["china_t"]
         and eu["carbides"]["months_7_12"]["china_t"] < eu["carbides"]["before"]["china_t"], "EU imports of oxides, powder or carbide from China no longer fell"),
        (eu["ferrotungsten"]["months_7_12"]["china_t"] > eu["ferrotungsten"]["before"]["china_t"], "EU ferrotungsten from China no longer rose"),
        (all(eu[k]["latest"]["unit_value_eur_kg"] > 2 * eu[k]["before"]["unit_value_eur_kg"] for k in ("tungstates", "oxides", "carbides", "ferrotungsten", "powder", "unwrought")),
         "the unit value of an EU intermediate line no longer more than doubled"),
        (eu["inserts"]["latest"]["unit_value_eur_kg"] < 1.2 * eu["inserts"]["before"]["unit_value_eur_kg"], "the unit value of EU insert imports moved by 20% or more"),
        (abs(100 * eu["unwrought"]["year_2024"]["value_shares"]["China"] - inputs["atlas_pages"]["profile"]["eu_810194_2024"]["china_value"]) < 0.5 and
         abs(100 * eu["unwrought"]["year_2024"]["china_tonnage_share"] - inputs["atlas_pages"]["profile"]["eu_810194_2024"]["china_tonnes"]) < 0.5,
         "the EU unwrought-tungsten figures no longer agree with the material profile"),
        (all(eu[k]["last_month"] == "2026-09" for k in EU_LINES), "the EU record now ends in a month other than September 2026: update the dates in the text"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("tungsten page text no longer matches the data: " + message)
    e = europe(inputs)
    europe_checks(inputs, eu, e)
    # the concentrate model at the grade of Austria's own concentrate (13 December 2026)
    lo = content_factors(inputs)["ore"][1]
    modelled["low_grade_factor"] = lo
    modelled["world_ore_trade_w_t_low"] = ore["world"]["tonnes"] * lo
    modelled["share_of_mine_output_low"] = ore["world"]["tonnes"] * lo / now["world"]
    if not modelled["share_of_mine_output"] < 0.25:
        raise SystemExit("tungsten page: traded concentrate now holds a quarter or more of mine output at the USGS grade")
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "trade_by_weight": trade, "modelled_concentrate": modelled, "eu": eu,
            "europe": e}


# ---------------------------------------------------------------------------------------------------------------
# Europe's own record (added 13 December 2026): data/ tables written by fetch_tungsten_eu.py from Eurostat
# ---------------------------------------------------------------------------------------------------------------
DATA = HERE / "data"
EU_YEAR, EU_PREV = "2025", "2024"
LINE = {  # CN8 -> (key, short label); the order is the order of the tables
    "26110000": ("ore", "Ores and concentrates"), "28418000": ("tungstates", "Tungstates"),
    "28259040": ("oxides", "Tungsten oxides and hydroxides"), "28499030": ("carbide", "Tungsten carbide"),
    "72028000": ("ferrotungsten", "Ferrotungsten"), "81011000": ("powder", "Tungsten powders"),
    "81019400": ("unwrought", "Unwrought tungsten"), "81019600": ("wire", "Tungsten wire"),
    "81019910": ("bars_plates", "Bars, rods, plates, sheets, foil"), "81019990": ("articles", "Other articles of tungsten"),
    "81019700": ("scrap", "Waste and scrap"), "82090020": ("inserts", "Indexable inserts of carbide or cermet"),
    "82090080": ("tips_other", "Other carbide or cermet tips and plates"),
}
KEY2CN = {k: c for c, (k, _) in LINE.items()}
TOOLS = {"82071300": "Rock-drilling and earth-boring tools", "82075050": "Metal-drilling tools", "82077010": "Milling tools",
         "82078011": "Turning tools", "82079071": "Other tools for working metal",
         "72281020": "High-speed steel bars, hot-rolled", "72281050": "High-speed steel bars, forged",
         "72281090": "High-speed steel bars, cold-finished"}
MEMBER_WINDOWS = WINDOWS  # the same windows as the 29 November table
PRODCOM_ROWS = (("ore", "Tungsten ores and concentrates"), ("tungstates", "Tungstates"), ("oxides", "Tungsten oxides and hydroxides"),
                ("carbide", "Carbides of tungsten"), ("ferrotungsten", "Ferrotungsten"),
                ("powder_unwrought", "Tungsten powder and unwrought tungsten"), ("wrought", "Wrought tungsten and articles"),
                ("inserts", "Indexable inserts of sintered carbide or cermet"), ("tips_other", "Other sintered carbide or cermet tips"))


def read_csv(name):
    import csv
    with (DATA / name).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["kg"], r["eur"] = int(r["kg"]), int(r["eur"])
    return rows


def content_factors(inputs):
    """Tungsten per tonne of product, by form: (central, low, high, basis). Modelled where a range is given."""
    c, m = inputs["europe"]["content"], inputs["europe"]["usgs_mine_w"]
    at_grade = m["Austria"][-1] / m["austria_concentrate_gross"][-1]
    wc = c["atomic_weight_w"] / (c["atomic_weight_w"] + c["atomic_weight_c"])
    apt = c["apt_wo3_min"] * c["wo3_w"]
    aw = {k: c["atomic_weight_" + k] for k in ("w", "h", "n", "o", "na")}
    amt = 12 * aw["w"] / (6 * aw["n"] + 26 * aw["h"] + 12 * aw["w"] + 40 * aw["o"])          # (NH4)6H2W12O40
    nat = aw["w"] / (2 * aw["na"] + aw["w"] + 6 * aw["o"] + 4 * aw["h"])                      # Na2WO4.2H2O
    return {
        "ore": (c["usgs_concentrate_convention"], at_grade, c["usgs_concentrate_convention"],
                f"USGS convention ({c['usgs_concentrate_convention']:.1%}); low end: Austria's 2024 concentrate, {at_grade:.0%} (USGS)"),
        "tungstates": (apt, apt, apt, f"APT at the 88.5% WO3 minimum of the price quotation x 79.3% ({apt:.1%}); other tungstates "
                       f"hold more (anhydrous ammonium metatungstate, {amt:.0%}) or less (sodium tungstate dihydrate, {nat:.0%}), "
                       f"from standard atomic weights"),
        "oxides": (c["wo3_w"], c["wo3_w"], c["wo3_w"], "WO3, 79.3% tungsten (USGS)"),
        "carbide": (wc, wc, wc, f"WC from standard atomic weights ({wc:.1%})"),
        "ferrotungsten": (c["usgs_ferrotungsten"], c["ferrotungsten_low"], c["ferrotungsten_high"], "USGS 80%; industry association 75 to 85%"),
        "powder": (1.0, c["usgs_wrought"], 1.0, "metal; low end the USGS 95% convention"),
        "unwrought": (1.0, c["usgs_wrought"], 1.0, "metal and sintered bars; low end the USGS 95% convention"),
        "wire": (c["usgs_wrought"], c["usgs_wrought"], c["usgs_wrought"], "USGS convention, 95%"),
        "bars_plates": (c["usgs_wrought"], c["usgs_wrought"], c["usgs_wrought"], "USGS convention, 95%"),
        "articles": (c["usgs_other_articles"], c["usgs_other_articles"], c["usgs_other_articles"], "USGS convention, 80%"),
    }


def window_mean(rows, a, b, months):
    idx = [mo for mo in months if a <= mo <= b]
    return sum(rows.get(mo, 0) for mo in idx) / len(idx) if idx else 0.0


def europe(inputs):
    ann, mon = read_csv("eu_annual.csv"), read_csv("eu_monthly.csv")
    mem, mexp, mm, intra = read_csv("eu_members_annual.csv"), read_csv("eu_members_exports.csv"), read_csv("eu_members_monthly.csv"), read_csv("eu_intra_trade.csv")
    prod = load(DATA / "prodcom.json")
    out = {"year": int(EU_YEAR), "lines": {}, "tools": {}}

    def agg(rows, code, period, flow=None, field="origin"):
        res = {}
        for r in rows:
            if r["cn8"] == code and r.get("year", r.get("month")) == period and (flow is None or r["flow"] == flow):
                res[r[field]] = res.get(r[field], [0, 0])
                res[r[field]][0] += r["kg"]
                res[r[field]][1] += r["eur"]
        return res

    def describe(code, year):
        imp, exp = agg(ann, code, year, "import"), agg(ann, code, year, "export")
        ti, te = imp.get("Extra-EU total", [0, 0]), exp.get("Extra-EU total", [0, 0])
        named = sorted(((k, v[0]) for k, v in imp.items() if k not in ("Extra-EU total", "Other origins")), key=lambda kv: -kv[1])
        dest = sorted(((k, v[0]) for k, v in exp.items() if k not in ("Extra-EU total", "Other origins")), key=lambda kv: -kv[1])
        rec = {"imports_kg": ti[0], "imports_eur": ti[1], "exports_kg": te[0], "exports_eur": te[1], "net_kg": ti[0] - te[0],
               "uv_import": ti[1] / ti[0] if ti[0] else None, "uv_export": te[1] / te[0] if te[0] else None,
               "china_share": imp.get("China", [0, 0])[0] / ti[0] if ti[0] else 0.0,
               "china_share_value": imp.get("China", [0, 0])[1] / ti[1] if ti[1] else 0.0,
               "origins": [(k, v / ti[0]) for k, v in named[:3]] if ti[0] else [],
               "destinations": [(k, v / te[0]) for k, v in dest[:3]] if te[0] else [],
               "origin_kg": {k: v for k, v in named}}
        return rec

    for code, (key, label) in LINE.items():
        rec = {"cn8": code, "label": label, EU_YEAR: describe(code, EU_YEAR), EU_PREV: describe(code, EU_PREV),
               "series": {str(y): describe(code, str(y)) for y in range(2019, 2026)}}
        ms = {}
        for r in mem:
            if r["cn8"] == code and r["year"] == EU_YEAR and r["origin"] == "Extra-EU total":
                ms[r["importer"]] = ms.get(r["importer"], 0) + r["kg"]
        tot = sum(ms.values())
        rec["members"] = sorted(((k, v / tot) for k, v in ms.items()), key=lambda kv: -kv[1])[:3] if tot else []
        rec["members_sum_kg"] = tot
        # Jan-Sep of the latest two years
        js = {}
        for yy in (EU_YEAR, "2026"):
            rows = [r for r in mon if r["cn8"] == code and r["month"][:4] == yy and r["month"][5:] <= "09"]
            t = sum(r["kg"] for r in rows if r["origin"] == "Extra-EU total")
            e = sum(r["eur"] for r in rows if r["origin"] == "Extra-EU total")
            cn = sum(r["kg"] for r in rows if r["origin"] == "China")
            js[yy] = {"kg": t, "eur": e, "china_share": cn / t if t else 0.0, "uv": e / t if t else None}
        rec["jan_sep"] = js
        out["lines"][key] = rec
    for code, label in TOOLS.items():
        out["tools"][code] = {"label": label, EU_YEAR: describe(code, EU_YEAR)}
    # members' exports of ore, scrap and inserts in the latest year
    ex = {}
    for r in mexp:
        if r["year"] == EU_YEAR and r["destination"] != "Extra-EU total":
            d = ex.setdefault(r["cn8"], {}).setdefault(r["exporter"], {"kg": 0, "dest": {}})
            d["kg"] += r["kg"]
            d["dest"][r["destination"]] = d["dest"].get(r["destination"], 0) + r["kg"]
    out["member_exports"] = {LINE[c][0]: sorted(((k, v["kg"], sorted(v["dest"].items(), key=lambda kv: -kv[1])[:2]) for k, v in d.items()),
                                                key=lambda t: -t[1]) for c, d in ex.items()}
    out["intra"] = [(r["cn8"], r["year"], r["importer"], r["origin"], r["kg"], r["eur"]) for r in intra]
    # mine output in the EU (USGS) and content (Modelled)
    mw = inputs["europe"]["usgs_mine_w"]
    out["mine_w"] = {str(y): sum(mw[c][i] for c in ("Austria", "Portugal", "Spain")) for i, y in enumerate(mw["years"])}
    fac = content_factors(inputs)
    cont, totals = {}, {"imports": [0.0, 0.0, 0.0], "exports": [0.0, 0.0, 0.0]}
    for key, (cen, lo, hi, basis) in fac.items():
        y = out["lines"][key][EU_YEAR]
        cont[key] = {"factor": cen, "low": lo, "high": hi, "basis": basis,
                     "imports_w_t": y["imports_kg"] / 1000 * cen, "exports_w_t": y["exports_kg"] / 1000 * cen,
                     "imports_w_range": (y["imports_kg"] / 1000 * lo, y["imports_kg"] / 1000 * hi),
                     "exports_w_range": (y["exports_kg"] / 1000 * lo, y["exports_kg"] / 1000 * hi)}
        for flow in ("imports", "exports"):
            kg = y[flow + "_kg"] / 1000
            totals[flow][0] += kg * cen
            totals[flow][1] += kg * lo
            totals[flow][2] += kg * hi
    out["content"] = cont
    out["content_totals"] = totals
    # the largest one-at-a-time swing of net imports: each range moved alone from the central factors
    net_c = totals["imports"][0] - totals["exports"][0]
    swings = {}
    for key, v in cont.items():
        y = out["lines"][key][EU_YEAR]
        net_kg = (y["imports_kg"] - y["exports_kg"]) / 1000
        swings[key] = (net_c + net_kg * (v["low"] - v["factor"]), net_c + net_kg * (v["high"] - v["factor"]))
    out["net_w_central"] = net_c
    out["net_w_swings"] = swings
    # PRODCOM
    pr = {}
    for key, label in PRODCOM_ROWS:
        p = prod["products"][key]
        years = {}
        for y, cells in p["years"].items():
            eu = cells.get("EU27_2020", {})
            pub = {c: v.get("PRODQNT") for c, v in cells.items() if c not in ("EU27_2020", "EU28") and v.get("PRODQNT")}
            conf = sorted(c for c, v in cells.items() if c not in ("EU27_2020", "EU28") and v.get("PQNTFLAG") == ":C")
            mflags = {c: v.get("PQNTFLAG") for c, v in cells.items() if c in pub}
            years[y] = {"qty_kg": eu.get("PRODQNT"), "flag": eu.get("PQNTFLAG"), "base": eu.get("PQNTBASE"), "value_eur": eu.get("PRODVAL"),
                        "value_flag": eu.get("PVALFLAG"), "published": pub, "member_flags": mflags, "confidential": conf}
        pr[key] = {"label": label, "codes": p["codes"], "years": years}
    out["prodcom"] = pr
    # monthly series and quarterly unit values (all extra-EU origins)
    months = sorted({r["month"] for r in mon})
    out["last_month"] = months[-1]
    q = {}
    for key in ("tungstates", "oxides", "carbide", "powder", "ferrotungsten", "unwrought", "scrap", "ore"):
        code = KEY2CN[key]
        tot = {}
        for r in mon:
            if r["cn8"] == code and r["origin"] == "Extra-EU total" and r["month"] >= "2023-01":
                qq = r["month"][:4] + "-Q" + str((int(r["month"][5:]) - 1) // 3 + 1)
                t = tot.setdefault(qq, [0, 0])
                t[0] += r["kg"]
                t[1] += r["eur"]
        q[key] = {k: {"kg": v[0], "eur": v[1], "uv": v[1] / v[0] if v[0] else None} for k, v in sorted(tot.items())}
    out["quarterly"] = q
    # member states in the episode windows: imports by origin (China, Vietnam, United States, all extra-EU)
    epi = {}
    ep_months = sorted({r["month"] for r in mm})
    for key in ("tungstates", "oxides", "carbide", "powder"):
        code = KEY2CN[key]
        series = {}
        for r in mm:
            if r["cn8"] == code:
                series.setdefault((r["importer"], r["origin"]), {})
                series[(r["importer"], r["origin"])][r["month"]] = series[(r["importer"], r["origin"])].get(r["month"], 0) + r["kg"]
        res = {}
        for (imp, org), s in series.items():
            res.setdefault(imp, {})[org] = {w: window_mean(s, a, b, ep_months) / 1000 for w, (a, b) in MEMBER_WINDOWS.items()}
        epi[key] = res
    out["episode_members"] = epi
    return out


def europe_checks(inputs, eu_old, e):
    """Stop the build when a sentence about Europe's record no longer matches the data."""
    L = e["lines"]
    y = EU_YEAR
    # the 29 November monthly file and the 13 December tables must agree on the calendar year 2024
    for old, key in (("ore", "ore"), ("tungstates", "tungstates"), ("oxides", "oxides"), ("carbides", "carbide"),
                     ("ferrotungsten", "ferrotungsten"), ("powder", "powder"), ("unwrought", "unwrought")):
        if abs(eu_old[old]["year_2024"]["total_t"] * 1000 - L[key][EU_PREV]["imports_kg"]) > 2:
            raise SystemExit(f"tungsten page: the two Eurostat downloads disagree on 2024 imports of {key}")
    checks = [
        (L["ore"][y]["exports_kg"] > 10 * L["ore"][y]["imports_kg"], "the EU no longer exports far more concentrate than it imports"),
        (L["tungstates"][y]["china_share"] > 0.8 and L["tungstates"][EU_PREV]["china_share"] < 0.4 and L["tungstates"][EU_PREV]["origins"][0][0] == "Vietnam",
         "the tungstates reading (Vietnam first in 2024, China above 80% in 2025) has changed"),
        (L["oxides"][y]["origins"][0][0] == "Vietnam", "Vietnam is no longer the first origin of EU tungsten oxides"),
        (L["scrap"][y]["imports_kg"] > L["scrap"][y]["exports_kg"] > 4_000_000 and L["scrap"][y]["destinations"][0][0] == "United States",
         "the scrap reading (both flows above 4,000 t, the United States first destination) has changed"),
        (L["scrap"]["members"][0][0] == "Germany", "Germany no longer records most EU scrap imports"),
        (L["scrap"][y]["china_share"] < 0.01, "China's share of EU scrap imports is no longer under 1%"),
        (L["inserts"][y]["exports_eur"] > L["inserts"][y]["imports_eur"] and L["inserts"][y]["origins"][0][0] == "Japan",
         "the indexable-insert reading (EU exports more by value; Japan first origin) has changed"),
        (L["tips_other"][y]["china_share"] > 0.75, "China's share of other carbide tips is no longer above 75%"),
        (e["content_totals"]["imports"][0] > e["content_totals"]["exports"][0], "the EU is no longer a net importer of tungsten in the converted forms"),
        (all(L[k]["jan_sep"]["2026"]["uv"] > 2.5 * L[k]["jan_sep"][y]["uv"] for k in ("tungstates", "oxides", "carbide", "powder", "scrap")),
         "an intermediate line's unit value no longer rose more than 2.5 times between January-September 2025 and 2026"),
        (e["last_month"] == "2026-09", "the EU monthly record now ends in a month other than September 2026"),
        (L["ferrotungsten"]["members"][0][0] == "Netherlands", "the Netherlands no longer records most ferrotungsten imports"),
    ]
    for ok, msg in checks:
        if not ok:
            raise SystemExit("tungsten page text no longer matches the data: " + msg)
    # every member-state table sums to the EU total within a kilogram per member state
    for key, rec in L.items():
        if rec["members_sum_kg"] and abs(rec["members_sum_kg"] - rec[y]["imports_kg"]) > 27 + 0.01 * rec[y]["imports_kg"]:
            raise SystemExit(f"tungsten page: member states do not add up to the EU total for {key}")


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def _bar(x, y, w, h, fill, tip, r=3):
    w = max(w, 1.0)
    r = min(r, w / 2, h / 2)
    d = f"M{x:.1f} {y:.1f}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(tip)}</title></path>'


def chart_shares(r):
    """China's share at each point of the chain in 2024: mine output, exports of each traded form by weight, imports of concentrate."""
    m, t = r["mine"], r["trade_by_weight"]
    rows = [("Mined output, USGS", m["china_2024"], NAVY, "Tungsten mined in 2024, USGS 2026 edition"),
            ("Mined output, BGS", m["bgs_china_2024"], NAVY, "Tungsten mined in 2024, BGS, sum of country rows")]
    rows += [(f'{SHORT[k]} ({t[k]["code"]})', t[k]["china_export"], TEAL, f'World exports by weight in {r["trade_year"]}') for k in TABLE_KEYS]
    rows += [("Concentrate imports (261100)", t["ore"]["china_import"], AMBER, f'World imports by weight in {r["trade_year"]}')]
    left, plot, bar, step = 210, 270, 15, 22
    body, y = [], 8
    for label, v, colour, what in rows:
        w = max(v * plot, 1.0)
        body.append(f'<text x="{left - 8}" y="{y + 12}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    + _bar(left, y, w, bar, colour, f"{what}, {label}: China {pct(v, 1)}")
                    + f'<text x="{left + w + 6:.1f}" y="{y + 12}" fill="{INK}">{pct(v)}</text>')
        y += step
    head = (f'<svg viewBox="0 0 540 {y + 6}" role="img" aria-label="China\'s share of tungsten mine output, of exports of seven traded forms and of concentrate imports, 2024" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="4" y2="{y}" stroke="{RULE}"/>')
    return head + "".join(body) + "</svg>"


def chart_quarterly(e):
    """EU import unit values by quarter, all origins outside the EU, euros a kilogram (2023 Q1 to the latest quarter)."""
    series = [("tungstates", "Tungstates", NAVY), ("oxides", "Tungsten oxides", TEAL), ("carbide", "Tungsten carbide", AMBER),
              ("scrap", "Waste and scrap", GREY)]
    qs = sorted(e["quarterly"]["tungstates"])
    vmax = max(e["quarterly"][k][q]["uv"] for k, _, _ in series for q in qs)
    top = 50 * (int(vmax // 50) + 1)
    left, right, y0, y1, w = 46, 150, 16, 236, 560
    xs = {q: left + i * (w - left - right) / (len(qs) - 1) for i, q in enumerate(qs)}
    ys = lambda v: y1 - (y1 - y0) * v / top
    parts = [f'<svg viewBox="0 0 {w} {y1 + 34}" role="img" aria-label="EU import unit values of four tungsten lines by quarter, 2023 to 2026" style="{FONT};font-size:12px">']
    for g in range(0, top + 1, 50):
        parts.append(f'<line x1="{left}" x2="{w - right}" y1="{ys(g):.1f}" y2="{ys(g):.1f}" stroke="{RULE}"/>'
                     f'<text x="{left - 6}" y="{ys(g) + 4:.1f}" text-anchor="end" fill="{MUT}">{g}</text>')
    for q in qs:
        if q.endswith("Q1"):
            parts.append(f'<text x="{xs[q]:.1f}" y="{y1 + 18}" text-anchor="middle" fill="{MUT}">{q[:4]}</text>')
    x_ctrl = xs["2025-Q1"]
    parts.append(f'<line x1="{x_ctrl:.1f}" x2="{x_ctrl:.1f}" y1="{y0}" y2="{y1}" stroke="{MUT}" stroke-dasharray="3 3"/>'
                 f'<text x="{x_ctrl + 4:.1f}" y="{y0 + 10}" fill="{MUT}">Control, 4 Feb 2025</text>')
    for k, label, colour in series:
        pts = [(xs[q], ys(e["quarterly"][k][q]["uv"])) for q in qs]
        parts.append(f'<polyline fill="none" stroke="{colour}" stroke-width="2.2" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>')
        for q, (x, y) in zip(qs, pts):
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{colour}"><title>{escape(label)}, {q}: EUR {e["quarterly"][k][q]["uv"]:.1f} a kilogram</title></circle>')
        lx, ly = pts[-1]
        parts.append(f'<text x="{lx + 6:.1f}" y="{ly + 4:.1f}" fill="{colour}">{escape(label)} {e["quarterly"][k][qs[-1]]["uv"]:.0f}</text>')
    return "".join(parts) + "</svg>"


SRC_SHORT = {"usgs_at": "USGS Austria", "usgs_pt": "USGS Portugal", "usgs_es": "USGS Spain", "almonty_mda": "Almonty",
             "eqr_q3": "EQ Resources", "wbh": "WBH", "hcs": "H.C. Starck", "tikomet": "Tikomet", "prodcom": "PRODCOM",
             "crma_2025": "Commission 2025", "crma_2026": "Commission 2026"}


def render_europe(inputs, r):
    """Placeholders for the sections added on 13 December 2026."""
    e, ex = r["europe"], inputs["europe"]
    L, y, yp = e["lines"], EU_YEAR, EU_PREV
    src = inputs["sources"]
    t0 = lambda kg: f"{kg / 1000:,.0f}"
    t1 = lambda kg: f"{kg / 1000:,.1f}"
    v = {}

    def orig(rec, n=2):
        return "; ".join(f"{k} {pct(s)}" for k, s in rec["origins"][:n]) or "none"

    rows = []
    for code, (key, label) in LINE.items():
        a = L[key][y]
        mem = L[key]["members"][0] if L[key]["members"] else ("-", 0)
        rows.append(row(f"{label} ({code[:4]} {code[4:6]} {code[6:]})",
                        [t0(a["imports_kg"]), f'{a["imports_eur"] / 1e6:,.1f}', f'{a["uv_import"]:,.0f}', pct(a["china_share"]), orig(a),
                         f"{mem[0]} {pct(mem[1])}", t0(a["exports_kg"]), t0(a["net_kg"])]))
    v["eu_trade_rows"] = "\n".join(rows)
    c = e["content"]
    rows = []
    for key, rec in c.items():
        a = L[key][y]
        rng = "" if rec["low"] == rec["high"] else f' (range {rec["low"]:.2f} to {rec["high"]:.2f})'
        rows.append(row(f'{LINE[KEY2CN[key]][1]}', [f'{rec["factor"]:.3f}{rng}', rec["basis"], t0(rec["imports_w_t"] * 1000), t0(rec["exports_w_t"] * 1000),
                                                    t0((rec["imports_w_t"] - rec["exports_w_t"]) * 1000)]))
    tot = e["content_totals"]
    rows.append(row("Ten forms together", ["", "Modelled, central factors", t0(tot["imports"][0] * 1000), t0(tot["exports"][0] * 1000),
                                           t0(e["net_w_central"] * 1000)]))
    v["content_rows"] = "\n".join(rows)
    sw = e["net_w_swings"]
    lo, hi = min(min(s) for s in sw.values()), max(max(s) for s in sw.values())
    if max(sw, key=lambda k: max(sw[k])) != "ore":
        raise SystemExit("tungsten page: the concentrate grade is no longer the factor that moves net imports most")
    v.update({"net_w": tonnes(e["net_w_central"]), "net_w_lo": tonnes(lo), "net_w_hi": tonnes(hi),
              "imp_w": tonnes(tot["imports"][0]), "exp_w": tonnes(tot["exports"][0]),
              "ore_exp_w": tonnes(c["ore"]["exports_w_t"]), "ore_exp_w_lo": tonnes(c["ore"]["exports_w_range"][0]),
              "ore_grade_lo": pct(c["ore"]["low"]), "mine_eu_2024": f'{e["mine_w"]["2024"]:,}', "mine_eu_2020": f'{e["mine_w"]["2020"]:,}',
              "mine_at": f'{ex["usgs_mine_w"]["Austria"][-1]:,}', "mine_pt": f'{ex["usgs_mine_w"]["Portugal"][-1]:,}', "mine_es": f'{ex["usgs_mine_w"]["Spain"][-1]:,}',
              "at_gross": f'{ex["usgs_mine_w"]["austria_concentrate_gross"][-1]:,}'})
    # lines
    o, tu, ox, cb, fw, pw, uw, sc, ins, tip = (L[k] for k in ("ore", "tungstates", "oxides", "carbide", "ferrotungsten", "powder", "unwrought", "scrap", "inserts", "tips_other"))
    me = e["member_exports"]
    ore_exp = me["ore"]
    v.update({
        "eu_year": y, "eu_prev": yp, "eu_last": "September 2026",
        "ore_imp": t0(o[y]["imports_kg"]), "ore_exp": t0(o[y]["exports_kg"]), "ore_exp_uv": f'{o[y]["uv_export"]:.1f}',
        "ore_dest": f'{o[y]["destinations"][0][0]} took {pct(o[y]["destinations"][0][1])} and {the(o[y]["destinations"][1][0])} {pct(o[y]["destinations"][1][1])}',
        "ore_exporters": listing(f"{n} ({t0(kg)} t)" for n, kg, _ in ore_exp[:3]),
        "ore_fr_dest": ore_exp[0][2][0][0],
        "tu_t": t0(tu[y]["imports_kg"]), "eu_tu_cn": pct(tu[y]["china_share"]), "tu_cn_prev": pct(tu[yp]["china_share"]),
        "tu_vn_prev": pct(dict(tu[yp]["origins"]).get("Vietnam", 0)), "tu_vn": pct(dict(tu[y]["origins"]).get("Vietnam", 0)),
        "tu_mem": listing(f"{the(k)} ({pct(s)})" for k, s in tu["members"][:3]),
        "eu_ox_t": t0(ox[y]["imports_kg"]), "ox_vn": pct(ox[y]["origins"][0][1]), "ox_cn": pct(ox[y]["china_share"]),
        "cb_t": t0(cb[y]["imports_kg"]), "eu_cb_cn": pct(cb[y]["china_share"]), "cb_mem": f'{cb["members"][0][0]} ({pct(cb["members"][0][1])})',
        "fw_t": t0(fw[y]["imports_kg"]), "eu_fw_cn": pct(fw[y]["china_share"]), "fw_nl": pct(fw["members"][0][1]),
        "pw_t": t0(pw[y]["imports_kg"]), "pw_us": pct(pw[y]["origins"][0][1]), "eu_pw_cn": pct(pw[y]["china_share"]),
        "sc_imp": t0(sc[y]["imports_kg"]), "sc_exp": t0(sc[y]["exports_kg"]), "sc_de": pct(sc["members"][0][1]),
        "sc_us_dest": pct(sc[y]["destinations"][0][1]), "sc_cn": pct(sc[y]["china_share"], 1),
        "sc_orig": listing(f"{the(k)} ({pct(s)})" for k, s in sc[y]["origins"][:3]),
        "sc_exporters": listing(f"{n} {pct(kg / sc[y]['exports_kg'])}" for n, kg, _ in me["scrap"][:2]),
        "ins_imp_eur": f'{ins[y]["imports_eur"] / 1e6:,.0f}', "ins_exp_eur": f'{ins[y]["exports_eur"] / 1e6:,.0f}',
        "ins_imp": t0(ins[y]["imports_kg"]), "ins_exp": t0(ins[y]["exports_kg"]), "ins_orig": orig(ins[y], 3),
        "ins_uv_imp": f'{ins[y]["uv_import"]:.0f}', "ins_uv_exp": f'{ins[y]["uv_export"]:.0f}',
        "tip_cn": pct(tip[y]["china_share"]), "tip_imp": t0(tip[y]["imports_kg"]), "tip_exp": t0(tip[y]["exports_kg"]),
    })
    nlpt = next(x for x in e["intra"] if x[:4] == ("26110000", "2024", "Netherlands", "Portugal"))
    extra_in = read_csv("eu_members_annual.csv")

    def ore_in(country):   # all recorded ore arriving in a member state in the EU year: from other members and from outside
        intra_kg = sum(x[4] for x in e["intra"] if x[0] == "26110000" and str(x[1]) == str(y) and x[2] == country)
        extra_kg = sum(float(rw["kg"]) for rw in extra_in if rw["cn8"] == "26110000" and str(rw["year"]) == str(y)
                       and rw["importer"] == country and rw["origin"] == "Extra-EU total")
        return intra_kg + extra_kg
    ore_out = {n: kg for n, kg, _ in ore_exp}
    for cty in ("France", "Belgium"):
        if not ore_in(cty) < 0.1 * ore_out.get(cty, 0):
            raise SystemExit(f"tungsten page: {cty}'s recorded ore arrivals are no longer small beside its ore exports")
    v.update({"fr_ore_in": t0(ore_in("France")), "be_ore_in": t0(ore_in("Belgium"))})
    v.update({"nl_pt_t": t0(nlpt[4]), "nl_pt_uv": f"{nlpt[5] / nlpt[4]:.2f}", "ore_exp_uv_prev": f'{o[yp]["uv_export"]:.2f}'})
    non_mining = sum(kg for n, kg, _ in ore_exp if n not in ("Austria", "Portugal", "Spain"))
    intermediates = sum(L[k][y]["imports_kg"] for k in ("tungstates", "oxides", "carbide", "ferrotungsten", "powder", "unwrought"))
    tools_imp = sum(rec[y]["imports_eur"] for cc, rec in e["tools"].items() if cc.startswith("8207"))
    tools_exp = sum(rec[y]["exports_eur"] for cc, rec in e["tools"].items() if cc.startswith("8207"))
    if not (non_mining > 0.5 * o[y]["exports_kg"] and 0.8 < sc[y]["imports_kg"] / intermediates < 1.2 and tools_exp > tools_imp
            and nlpt[5] / nlpt[4] < 0.5 * o[yp]["uv_export"] and ore_exp[0][0] == "France"):
        raise SystemExit("tungsten page: a sentence on ore exporters, scrap against intermediates, tools or the Dutch ore flow no longer holds")
    # unit values, January to September
    js = lambda k: L[k]["jan_sep"]
    v.update({f"js_{k}_{p}": f'{js(k)[yy]["uv"]:.0f}' for k in ("tungstates", "oxides", "carbide", "powder", "scrap", "ferrotungsten")
              for p, yy in (("a", y), ("b", "2026"))})
    v.update({"js_tu_t_a": t0(js("tungstates")[y]["kg"]), "js_tu_t_b": t0(js("tungstates")["2026"]["kg"]),
              "js_cb_t_a": t0(js("carbide")[y]["kg"]), "js_cb_t_b": t0(js("carbide")["2026"]["kg"]),
              "js_cb_cn_b": pct(js("carbide")["2026"]["china_share"]), "js_sc_t_a": t0(js("scrap")[y]["kg"]), "js_sc_t_b": t0(js("scrap")["2026"]["kg"])})
    # cross-check: euros per kilogram of tungsten in tungstates (at APT grade) and in oxides, 2024
    f = content_factors(inputs)
    per_w_tu = tu[yp]["uv_import"] / f["tungstates"][0]
    per_w_ox = ox[yp]["uv_import"] / f["oxides"][0]
    v.update({"pw_tu": f"{per_w_tu:.1f}", "pw_ox": f"{per_w_ox:.1f}", "uv_tu_prev": f'{tu[yp]["uv_import"]:.1f}', "uv_ox_prev": f'{ox[yp]["uv_import"]:.1f}'})
    if abs(per_w_tu / per_w_ox - 1) > 0.05:
        raise SystemExit("tungsten page: tungstates and oxides no longer cost the same per kilogram of tungsten within 5% (2024)")
    # prices: the company-quoted European APT series against the EU unit value of tungstates
    mb = ex["apt_price_mb"]["quarters"]
    qmap = {"03": "Q1", "06": "Q2", "09": "Q3", "12": "Q4"}
    qe = e["quarterly"]
    rows = []
    for k in sorted(set(qe["tungstates"]) | {f"{q[:4]}-{qmap[q[5:]]}" for q in mb}):
        mbk = next((p for qq, p in mb.items() if f"{qq[:4]}-{qmap[qq[5:]]}" == k), None)
        cells = [f"{mbk:,}" if mbk else "not printed"] + [f'{qe[x][k]["uv"]:.1f}' if k in qe[x] else "-" for x in ("tungstates", "oxides", "carbide", "scrap")]
        rows.append(row(k.replace("-", " "), cells))
    v["price_rows"] = "\n".join(rows)
    apt_q4_24, apt_q4_25 = mb["2024-12"], mb["2025-12"]
    v.update({"apt_q4_24": f"{apt_q4_24:,}", "apt_q4_25": f"{apt_q4_25:,}", "apt_mar26": f'{ex["apt_price_mb"]["point_2026_03_13"]:,}',
              "apt_fm_jun26": f'{ex["apt_price_fastmarkets"]["usd_mtu"]:,}', "apt_fm_jun25": f'{ex["apt_price_fastmarkets"]["year_before"]:,}',
              "apt_ratio": f'{ex["apt_price_mb"]["point_2026_03_13"] / apt_q4_24:.1f}',
              "tu_q4_24": f'{qe["tungstates"]["2024-Q4"]["uv"]:.1f}', "tu_q2_26": f'{qe["tungstates"]["2026-Q2"]["uv"]:.1f}',
              "tu_ratio": f'{qe["tungstates"]["2026-Q2"]["uv"] / qe["tungstates"]["2024-Q4"]["uv"]:.1f}',
              "q_mb_2025": escape(ex["apt_price_mb"]["quote_jan_2025"], quote=False), "q_mb_controls": escape(ex["apt_price_mb"]["quote_controls"], quote=False),
              "q_fm": escape(ex["apt_price_fastmarkets"]["quote"], quote=False), "apt_spec": escape(ex["content"]["apt_spec_text"], quote=False)})
    if not (3 < ex["apt_price_mb"]["point_2026_03_13"] / apt_q4_24 < 10 and 3 < qe["tungstates"]["2026-Q2"]["uv"] / qe["tungstates"]["2024-Q4"]["uv"] < 10):
        raise SystemExit("tungsten page: the APT quotation or the EU tungstates unit value no longer rose between three and ten times")
    v.update({"apt_q3_ratio": f'{mb["2025-09"] / apt_q4_24:.1f}',
              "tu_q3_ratio": f'{qe["tungstates"]["2025-Q3"]["uv"] / qe["tungstates"]["2024-Q4"]["uv"]:.1f}'})
    if not qe["tungstates"]["2025-Q4"]["uv"] / qe["tungstates"]["2024-Q4"]["uv"] > 1.5:
        raise SystemExit("tungsten page: the EU tungstates unit value no longer caught up in the fourth quarter of 2025")
    if not mb["2025-09"] / apt_q4_24 > qe["tungstates"]["2025-Q3"]["uv"] / qe["tungstates"]["2024-Q4"]["uv"]:
        raise SystemExit("tungsten page: the APT quotation no longer rose before the EU unit value of tungstates")
    if not (1.5 < js("ferrotungsten")["2026"]["uv"] / js("ferrotungsten")[y]["uv"] < 2.5):
        raise SystemExit("tungsten page: ferrotungsten no longer rose by less than the listed lines")
    if not qe["scrap"]["2026-Q2"]["uv"] > 3 * qe["scrap"]["2024-Q4"]["uv"]:
        raise SystemExit("tungsten page: the unit value of scrap no longer rose with the listed lines")
    v["chart_quarterly"] = chart_quarterly(e)
    # member states in the episode windows
    epi = e["episode_members"]
    # rule, stated in the caption: the twelve largest changes by importing member state and named origin, measured as the
    # larger of the two later windows' differences from the mean before
    cand = []
    for key, mem in epi.items():
        for imp, orgs in mem.items():
            for org, w in orgs.items():
                if org == "Extra-EU total" or not isinstance(w, dict):
                    continue
                cand.append((max(abs(w.get("months_7_12", 0) - w.get("before", 0)), abs(w.get("latest", 0) - w.get("before", 0))), key, imp, org))
    cand.sort(key=lambda c: (-c[0], c[1], c[2], c[3]))
    sel = tuple((k, i, o) for _, k, i, o in cand[:12])
    for need in (("tungstates", "Netherlands", "Vietnam"), ("tungstates", "Belgium", "China"), ("oxides", "Czechia", "United States"),
                 ("oxides", "Germany", "Vietnam"), ("carbide", "Germany", "China"), ("powder", "Germany", "United States")):
        if need not in sel:
            raise SystemExit(f"tungsten page: {need} is no longer among the twelve largest changes the prose describes")
    rows = []
    for key, imp, org in sel:
        d = epi[key][imp].get(org, {})
        lab = "all origins outside the EU" if org == "Extra-EU total" else org
        rows.append(row(f"{LINE[KEY2CN[key]][1]}: {imp}, from {lab}", [f'{d.get(w, 0):,.1f}' for w in ("before", "months_7_12", "latest")]))
    v["member_rows"] = "\n".join(rows)
    g = lambda key, imp, org, w: epi[key][imp].get(org, {}).get(w, 0)
    v.update({"nl_vn_b": f'{g("tungstates", "Netherlands", "Vietnam", "before"):.0f}', "be_cn_b": f'{g("tungstates", "Belgium", "China", "before"):.0f}',
              "be_cn_p": f'{g("tungstates", "Belgium", "China", "months_7_12"):.0f}', "be_cn_l": f'{g("tungstates", "Belgium", "China", "latest"):.0f}',
              "de_cb_b": f'{g("carbide", "Germany", "China", "before"):.0f}', "de_cb_l": f'{g("carbide", "Germany", "China", "latest"):.0f}',
              "cz_ox_b": f'{g("oxides", "Czechia", "United States", "before"):.0f}', "de_ox_vn_l": f'{g("oxides", "Germany", "Vietnam", "latest"):.0f}',
              "de_pw_us_p": f'{g("powder", "Germany", "United States", "months_7_12"):.0f}', "de_pw_us_b": f'{g("powder", "Germany", "United States", "before"):.0f}'})
    if not (g("tungstates", "Netherlands", "Vietnam", "latest") < 1 < g("tungstates", "Netherlands", "Vietnam", "before")
            and g("carbide", "Germany", "China", "latest") < 0.5 * g("carbide", "Germany", "China", "before")
            and g("oxides", "Czechia", "United States", "latest") < 1):
        raise SystemExit("tungsten page: the member-state reading of the episode has changed")
    # PRODCOM
    MEMB = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
    names = {"AT": "Austria", "DE": "Germany", "IT": "Italy", "ES": "Spain", "SE": "Sweden", "FR": "France", "PL": "Poland", "IE": "Ireland",
             "SK": "Slovakia", "DK": "Denmark", "RO": "Romania", "FI": "Finland", "BE": "Belgium", "CZ": "Czechia", "PT": "Portugal", "HU": "Hungary", "NL": "Netherlands"}
    flagword = {":R": "rounded", ":E": "estimate", ":C": "confidential", ":U": "low reliability"}
    rows = []
    for key, p in e["prodcom"].items():
        cells = []
        for yy in ("2024", "2025"):
            a = p["years"].get(yy, {})
            q = a.get("qty_kg")
            cells.append(f'{q / 1000:,.0f} t ({flagword.get(a.get("flag"), "published")})' if q else "not published")
        a = p["years"]["2025"]
        mf = a.get("member_flags", {})
        pub = [f"{names.get(cc, cc)} {q / 1000:,.0f} t" + (f" ({flagword[mf[cc]]})" if mf.get(cc) in flagword else "")
               for cc, q in sorted(a["published"].items(), key=lambda kv: -kv[1]) if cc in MEMB and q >= 1000]
        conf = [names.get(cc, cc) for cc in a["confidential"] if cc in MEMB]
        cells += ["; ".join(pub) or "none", ", ".join(conf) or "none"]
        rows.append(row(p["label"], cells, numeric=False))
    v["prodcom_rows"] = "\n".join(rows)
    pp = e["prodcom"]
    if pp["carbide"]["years"]["2025"].get("member_flags", {}).get("DE") != ":E":
        raise SystemExit("tungsten page: Germany's 2025 carbide figure is no longer flagged as an estimate")
    v.update({"pr_pw_at": f'{pp["powder_unwrought"]["years"]["2025"]["published"]["AT"] / 1000:,.0f}',
              "pr_pw_eu": f'{pp["powder_unwrought"]["years"]["2025"]["qty_kg"] / 1000:,.0f}',
              "pr_cb_de": f'{pp["carbide"]["years"]["2025"]["published"]["DE"] / 1000:,.0f}',
              "pr_cb_eu": f'{pp["carbide"]["years"]["2025"]["qty_kg"] / 1000:,.0f}',
              "pr_tu_de_24": f'{pp["tungstates"]["years"]["2024"]["published"]["DE"] / 1000:,.0f}',
              "pr_ins_eu": f'{pp["inserts"]["years"]["2025"]["qty_kg"] / 1000:,.0f}',
              "pr_ins_eur": f'{pp["inserts"]["years"]["2025"]["value_eur"] / 1e9:,.2f}'})
    if pp["wrought"]["years"]["2025"]["published"].get("DE") != pp["powder_unwrought"]["years"]["2025"]["published"].get("DE"):
        raise SystemExit("tungsten page: Germany's two PRODCOM tungsten figures are no longer identical; revise the note on them")
    # plants
    rows = []
    for p in ex["plants"]:
        links = "; ".join(f'<a href="{escape(src[s]["url"], quote=True)}">{escape(SRC_SHORT.get(s, s))}</a>' for s in p["sources"])
        rows.append(f'<tr><th scope="row">{escape(p["operator"])}</th><td>{escape(p["place"])}</td><td>{escape(p["stage"])}</td><td>{escape(p["status"])}</td>'
                    f'<td>{escape(p["capacity"])}</td><td>{escape(p["output"])}</td><td>{escape(p["inputs"])}</td><td>{links}</td></tr>')
    v["plant_rows"] = "\n".join(rows)
    co = ex["company"]
    v.update({"q_hcs_cap": escape(co["hcs_capacity"], quote=False), "q_hcs_feed": escape(co["hcs_feed"], quote=False),
              "q_hcs_done": escape(co["hcs_completion"], quote=False), "q_wbh": escape(co["wbh_feed"], quote=False),
              "q_pan": escape(co["almonty_panasqueira"], quote=False), "q_ls": escape(co["almonty_los_santos"], quote=False),
              "q_eqr_rec": escape(co["eqr_q3_recovery_text"], quote=False),
              "eqr_q3_w": f'{co["eqr_q3_mtu"] * co["mtu_kg_wo3"] / 1000 * ex["content"]["wo3_w"]:,.0f}', "eqr_q3_mtu": f'{co["eqr_q3_mtu"]:,}',
              "eqr_q2_mtu": f'{co["eqr_q2_mtu"]:,}', "eqr_grade": f'{co["eqr_q3_feed_grade_wo3_pct"]}', "eqr_rec": f'{co["eqr_q3_recovery_pct"]}',
              "q_usgs_at": escape(ex["usgs_quotes"]["austria"], quote=False), "q_usgs_pt": escape(ex["usgs_quotes"]["portugal"], quote=False)})
    # Commission 2023 study
    ec = ex["ec2023"]
    v.update({"ec_ir_ext": pct(ec["import_reliance_extraction"]), "ec_ir_proc": pct(ec["import_reliance_processing"]),
              "ec_eol": pct(ec["eol_rir"]), "ec_cn_proc": pct(ec["global_processing"]["China"]),
              "ec_src": listing(f"{k} {pct(s)}" for k, s in ec["eu_sourcing_processing"].items()),
              "q_ec_fn34": escape(ec["footnote_34"], quote=False), "q_ec_eol_def": escape(ec["eol_rir_definition"], quote=False),
              "q_ec_extract": "3% of tungsten in Austria, Portugal and Spain",
              "ec_enduse": listing(f"{k.lower()} {pct(s)}" for k, s in ec["end_use"].items()),
              "q_itia_flow": escape(ex["itia_circular"]["flows"], quote=False), "q_itia_new": escape(ex["itia_circular"]["new_scrap"], quote=False),
              "q_itia_ins": escape(ex["itia_circular"]["inserts"], quote=False)})
    # tools and steel: what the lines miss
    rows = []
    for code, rec in e["tools"].items():
        a = rec[y]
        rows.append(row(f'{rec["label"]} ({code[:4]} {code[4:6]} {code[6:]})',
                        [t0(a["imports_kg"]), f'{a["imports_eur"] / 1e6:,.0f}', pct(a["china_share"]), t0(a["exports_kg"]), f'{a["exports_eur"] / 1e6:,.0f}']))
    v["tools_rows"] = "\n".join(rows)
    sg = ex["content"]["straight_grade_wc"] * f["carbide"][0]
    v.update({"sg_factor": f"{sg:.3f}", "ins_w_imp_max": tonnes(ins[y]["imports_kg"] / 1000 * sg), "ins_w_exp_max": tonnes(ins[y]["exports_kg"] / 1000 * sg),
              "q_sg": escape(ex["content"]["straight_grade_text"], quote=False),
              "tools_imp_eur": f'{sum(rec[y]["imports_eur"] for cc, rec in e["tools"].items() if cc.startswith("8207")) / 1e6:,.0f}',
              "tools_exp_eur": f'{sum(rec[y]["exports_eur"] for cc, rec in e["tools"].items() if cc.startswith("8207")) / 1e6:,.0f}',
              "hss_imp": t0(sum(rec[y]["imports_kg"] for cc, rec in e["tools"].items() if cc.startswith("7228"))),
              "hss_exp": t0(sum(rec[y]["exports_kg"] for cc, rec in e["tools"].items() if cc.startswith("7228")))})
    # findings checks for the sentences in the list
    if not (e["mine_w"]["2024"] > 2000 and tot["imports"][0] > tot["exports"][0] and lo > 1000 and hi < 3500):
        raise SystemExit("tungsten page: the EU content balance no longer reads as stated in the findings")
    return v


def render(inputs, r):
    src, m, t, mo, eu = inputs["sources"], r["mine"], r["trade_by_weight"], r["modelled_concentrate"], r["eu"]
    ut, my, it, c = inputs["usgs_text"], inputs["myb2021"], inputs["itia"], inputs["controls"]

    def q(text):
        return escape(text, quote=False)

    hist_rows = []
    for h in m["history"]:
        ed = h["edition"].replace("mcs", "")
        hist_rows.append(row(str(h["year"]), [ed, f'{h["china"]:,}', f'{h["world"]:,}', pct(h["share"])]))
    yr, by = r["trade_year"], r["base_year"]

    def world_cells(k):
        x = t[k]
        lead = "China" if x["leader"] == "China" else f'{x["leader"]} {pct(x["leader_share"])}'
        sm = lambda v: pct(v, 1) if 0 < v < 0.01 else pct(v)   # a share under 1% keeps one decimal (0.5%, not 0%)
        return [f'{x["world_t"]:,.0f}', lead, sm(x["china_export"]), sm(x["china_export_value"]), sm(x["china_export_base"]),
                sm(x["china_import"]), CONTROLLED[k]]
    world_rows = [row(f'{t[k]["label"]} ({t[k]["code"]})', world_cells(k)) for k in TABLE_KEYS]

    def cell(x, market):
        mk = x["markets"][market]
        if mk["from_china"] is None:
            return "own exporter"
        text = pct(mk["from_china"])
        if mk["largest"] and mk["largest"] != "China":
            text += f' ({mk["largest"]} {pct(mk["largest_share"])})'
        return text
    market_rows = [row(f'{SHORT[k]} ({t[k]["code"]})', [cell(t[k], mk) for mk in MARKETS]) for k in TABLE_KEYS]

    def eu_cells(k):
        e = eu[k]
        b, p, l = e["before"], e["months_7_12"], e["latest"]
        f1 = lambda v: f"{v:,.1f}"
        return [EU_CONTROLLED[k], f'{f1(b["china_t"])} / {f1(p["china_t"])} / {f1(l["china_t"])}',
                f'{f1(b["total_t"])} / {f1(p["total_t"])} / {f1(l["total_t"])}',
                f'{pct(b["china_share"])} / {pct(p["china_share"])} / {pct(l["china_share"])}',
                f'{b["unit_value_eur_kg"]:.0f} / {p["unit_value_eur_kg"]:.0f} / {l["unit_value_eur_kg"]:.0f}']
    eu_rows = [row(f'{EU_LABEL[k]} ({eu[k]["cn8"]})', eu_cells(k)) for k in EU_LINES]

    items = c["no10"]["items"]
    item_rows = "\n".join(
        f'<tr><th scope="row">{escape(i["entry"])}</th><td>{escape(i["en"])}</td><td>{escape(", ".join(i["cn_codes"]) or "—")}</td>'
        f'<td>{escape(i["hs6"] or "—")}</td></tr>' for i in items)

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        name = {"Viet Nam": "Vietnam", "Bolivia (Plurinational State of)": "Bolivia", "USA": "United States"}.get(top["name"], top["name"]) if top else None
        lead = f'{name} · {top["share"]:.0%}' if top else "not available"
        own = {"261100": "Tungsten ores and concentrates", "284180": "Tungstates, including APT", "810194": "Unwrought tungsten"}
        cells = (f'{own.get(code, info["title"])} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(x)}</td>" for x in cells) + "</tr>")

    fu = it["first_use"]
    tu, fw, uw, pw, cb, tt, ore = (t[k] for k in ("tungstates", "ferrotungsten", "unwrought", "powder", "carbides_basket", "tool_tips", "ore"))
    ox, sc, ow = t["oxides_basket"], t["scrap"], t["other_wrought"]
    rv = m["revisions"]
    e_t, e_o, e_c, e_f, e_p, e_u, e_i = (eu[k] for k in ("tungstates", "oxides", "carbides", "ferrotungsten", "powder", "unwrought", "inserts"))
    ratio = lambda k: eu[k]["latest"]["unit_value_eur_kg"] / eu[k]["before"]["unit_value_eur_kg"]
    vn_t = next(s for n, s in e_t["before"]["top"] if n.startswith("Viet")) if any(n.startswith("Viet") for n, _ in e_t["before"]["top"]) else 0
    hubs = [(n, s) for n, s in fw["top_exporters"] if n in HUBS]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": yr, "base_year": by,
        "cn_2024": pct(m["china_2024"]), "cn_t_2024": f'{m["china_t_2024"]:,}', "world_2024": f'{m["world_2024"]:,}',
        "second_2024": m["second_2024"], "second_share_2024": pct(m["second_share_2024"]),
        "cn_2025": pct(m["china_2025"]), "world_2025": f'{m["world_2025"]:,}', "kz_2025": f'{m["kazakhstan_2025"]:,}',
        "bgs_cn": pct(m["bgs_china_2024"]), "bgs_total": tonnes(m["bgs_total_2024"]), "bgs_vn": f'{m["bgs_vietnam_t"]:,}', "usgs_vn": f'{m["usgs_vietnam_t"]:,}',
        "myb21": pct(m["myb_china_2021"]), "hist_rows": "\n".join(hist_rows),
        "rev23_first": pct(rv["2023"]["first"]["share"]), "rev23_second": pct(rv["2023"]["second"]["share"]),
        "rev23_cn_first": f'{rv["2023"]["first"]["china"]:,}', "rev23_cn_second": f'{rv["2023"]["second"]["china"]:,}',
        "rev24_world_first": f'{rv["2024"]["first"]["world"]:,}', "rev24_world_second": f'{rv["2024"]["second"]["world"]:,}',
        "res_cn": f'{inputs["reserves_mcs2026"]["rows"]["China"]:,}', "res_world": inputs["reserves_mcs2026"]["world_text"],
        "res_share": pct(m["reserves_china_max_share"]),
        "q_outside": q(ut["outside_china_2024"]), "q_kz": q(ut["kazakhstan"]), "q_russia": q(ut["russia_revision"]),
        "q_china_2025": q(ut["china_2025"]), "q_controls_prices": q(ut["controls_and_prices"]), "q_prices": q(ut["prices"]),
        "q_us_end_use": q(ut["us_end_use"]), "q_us_no_mine": q(ut["us_no_mine"]), "q_sub_reduce": q(ut["substitutes_reduce"]),
        "q_sub_cost": q(ut["substitutes_cost"]), "q_sub_armour": q(ut["substitutes_armour"]), "q_us_recycling": q(ut["us_recycling"]),
        "us_src_cn": pct(ut["us_import_sources_2021_24"]["China"]), "us_src_de": pct(ut["us_import_sources_2021_24"]["Germany"]),
        "q_myb_consumption": q(my["china_consumption"]), "q_myb_apt": q(my["apt_to_carbide"]), "q_myb_licences": q(my["export_licences"]),
        "myb_imp21": f'{my["china_imports_2021_t"]:,}',
        "fu_carbide": pct(fu["Tungsten carbide products"]), "fu_steel": pct(fu["Steels and superalloys"]), "fu_metal": pct(fu["Tungsten metal products"]),
        "fu_chem": pct(fu["Chemicals and others"]), "q_apt": q(it["apt_precursor"]), "q_fw_feed": q(it["ferrotungsten_feed"]),
        "q_fw_content": q(it["ferrotungsten_content"]), "q_heavy": q(it["heavy_alloys"]), "q_recycling": q(it["recycling"]),
        "q_recycling_def": q(it["recycling_definition"]), "q_enduse_cn": q(it["end_use_china"]),
        "chart_shares": chart_shares(r), "world_rows": "\n".join(world_rows), "market_rows": "\n".join(market_rows),
        "ore_cn_x": pct(ore["china_export"], 1), "ore_cn_m": pct(ore["china_import"]), "ore_world_t": tonnes(ore["world_t"]),
        "ore_leader": ore["leader"], "ore_leader_share": pct(ore["leader_share"]),
        "ore_sup": listing(f"{n} ({pct(s)})" for n, s in mo["china_ore_suppliers"][:3]),
        "ore_w": tonnes(mo["world_ore_trade_w_t"]), "ore_w_share": pct(mo["share_of_mine_output"]),
        "cn_ore_w": tonnes(mo["china_ore_imports_w_t"]), "cn_ore_w_share": pct(mo["china_imports_over_china_mine"]),
        "chk21_model": tonnes(mo["check_2021_modelled_t"], 10), "chk21_usgs": f'{mo["check_2021_usgs_t"]:,}', "w_per_t": f'{mo["tungsten_per_tonne_concentrate"]:.3f}',
        "tu_cn": pct(tu["china_export"]), "tu_cn_v": pct(tu["china_export_value"]), "tu_leader": tu["leader"], "tu_leader_share": pct(tu["leader_share"]),
        "tu_cn_2017": pct(tu["china_series"]["2017"]), "tu_cn_m": pct(tu["china_import"]),
        "tu_2nd": f'{the(tu["top_exporters"][2][0])} ({pct(tu["top_exporters"][2][1])})', "tu_3rd": f'{the(tu["top_exporters"][3][0])} ({pct(tu["top_exporters"][3][1])})',
        "cb_cn": pct(cb["china_export"]), "fw_cn": pct(fw["china_export"]), "fw_cn_base": pct(fw["china_export_base"]), "pw_cn": pct(pw["china_export"]),
        "uw_cn": pct(uw["china_export"]), "uw_cn_v": pct(uw["china_export_value"]), "tt_cn": pct(tt["china_export"]), "tt_cn_v": pct(tt["china_export_value"]),
        "fw_hubs": listing(pct(s) for n, s in hubs if n in ("Netherlands", "Belgium")),
        "ox_t": tonnes(ox["world_t"], 1000), "ox_uv": f'{ox["world_usd"] / ox["world_t"]:,.0f}', "tu_uv": f'{tu["world_usd"] / tu["world_t"]:,.0f}',
        "ow_brunei": pct(dict(ow["top_exporters"]).get("Brunei", 0)), "sc_brunei": pct(dict(sc["top_exporters"]).get("Brunei", 0)),
        "jp_fw": pct(fw["markets"]["Japan"]["from_china"]), "kr_fw": pct(fw["markets"]["South Korea"]["from_china"]),
        "us_fw": pct(fw["markets"]["United States"]["from_china"]), "us_fw_largest": fw["markets"]["United States"]["largest"],
        "us_uw": pct(uw["markets"]["United States"]["from_china"]), "jp_uw": pct(uw["markets"]["Japan"]["from_china"]),
        "us_pw": pct(pw["markets"]["United States"]["from_china"]), "kr_cb": pct(cb["markets"]["South Korea"]["from_china"]),
        "us_tu": pct(tu["markets"]["United States"]["from_china"]), "kr_tu_largest": tu["markets"]["South Korea"]["largest"],
        "kr_tu_largest_share": pct(tu["markets"]["South Korea"]["largest_share"]), "eu_fw": pct(fw["markets"]["European Union"]["from_china"]),
        "eu_uw_baci": pct(uw["markets"]["European Union"]["from_china"]), "eu_uw_baci_t": f'{uw["markets"]["European Union"]["tonnes"]:,.0f}',
        "eu_uw_baci_largest": uw["markets"]["European Union"]["largest"],
        "eu_tu_baci": pct(tu["markets"]["European Union"]["from_china"]),
        "eu_uw_comext_t": f'{e_u["year_2024"]["total_t"]:,.0f}', "eu_uw_comext_cn": pct(e_u["year_2024"]["china_tonnage_share"]),
        "eu_uw_comext_cn_v": pct(e_u["year_2024"]["value_shares"]["China"]), "eu_uw_comext_gb_v": pct(e_u["year_2024"]["value_shares"]["United Kingdom"]),
        "eu_rows": "\n".join(eu_rows), "item_rows": item_rows,
        "e_t_cn_b": f'{e_t["before"]["china_t"]:.0f}', "e_t_cn_p": f'{e_t["months_7_12"]["china_t"]:.0f}', "e_t_tot_b": f'{e_t["before"]["total_t"]:.0f}',
        "e_t_tot_p": f'{e_t["months_7_12"]["total_t"]:.0f}', "e_t_sh_b": pct(e_t["before"]["china_share"]), "e_t_sh_p": pct(e_t["months_7_12"]["china_share"]),
        "e_t_vn_b": pct(vn_t), "e_t_vn_p": (pct(e_t["months_7_12"]["partner_share"]["VN"], 1) if e_t["months_7_12"]["partner_share"].get("VN", 0) >= 0.0005 else "almost none"), "e_t_vn_l": pct(e_t["latest"]["partner_share"].get("VN", 0)), "e_o_cn_b": f'{e_o["before"]["china_t"]:.0f}', "e_o_cn_p": f'{e_o["months_7_12"]["china_t"]:.0f}',
        "e_p_cn_b": f'{e_p["before"]["china_t"]:.1f}', "e_p_cn_p": f'{e_p["months_7_12"]["china_t"]:.1f}',
        "e_c_cn_b": f'{e_c["before"]["china_t"]:.0f}', "e_c_cn_p": f'{e_c["months_7_12"]["china_t"]:.0f}', "e_c_cn_l": f'{e_c["latest"]["china_t"]:.0f}',
        "e_f_cn_b": f'{e_f["before"]["china_t"]:.0f}', "e_f_cn_p": f'{e_f["months_7_12"]["china_t"]:.0f}',
        "r_t": f'{ratio("tungstates"):.1f}', "r_o": f'{ratio("oxides"):.1f}', "r_c": f'{ratio("carbides"):.1f}', "r_f": f'{ratio("ferrotungsten"):.1f}',
        "r_p": f'{ratio("powder"):.1f}', "r_u": f'{ratio("unwrought"):.1f}', "r_i": f'{ratio("inserts"):.2f}',
        "e_t_uv_b": f'{e_t["before"]["unit_value_eur_kg"]:.0f}', "e_t_uv_l": f'{e_t["latest"]["unit_value_eur_kg"]:.0f}',
        "zh_1c117d": q(c["no10"]["quote_1c117d"]), "zh_powder": q(c["no10"]["quote_powder_excluded"]), "en_powder": q(c["no10"]["quote_powder_excluded_en"]),
        "zh_effective": q(c["no10"]["effective"]), "en_effective": q(c["no10"]["effective_en"]), "zh_46_1": q(c["no46"]["clause1"]), "en_46_1": q(c["no46"]["clause1_en"]),
        "zh_46_2": q(c["no46"]["clause2"]), "en_46_2": q(c["no46"]["clause2_en"]), "zh_59": q(c["no59_2026"]["text"]), "zh_58": q(c["no58_2026"]["text"]),
        "zh_jp": q(c["no1_2026"]["text"]), "en_jp": q(c["no1_2026"]["text_en"]), "zh_68": q(c["no68_2025"]["purpose"]), "en_68": q(c["no68_2025"]["purpose_en"]),
        "zh_68_thr": q(c["no68_2025"]["new_producer_threshold"]), "en_68_thr": q(c["no68_2025"]["new_producer_threshold_en"]),
        "pr_cn_ref": inputs["atlas_pages"]["profile"]["refined_china"], "pr_res": inputs["atlas_pages"]["profile"]["reserves_china"],
        "pr_rec": inputs["atlas_pages"]["profile"]["recycling"], "pr_x": inputs["atlas_pages"]["profile"]["top_exporter_810194_value_2024"],
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, tungsten, 2026 edition", "mcs2025": "USGS, tungsten, 2025 edition", "mcs2024": "USGS, tungsten, 2024 edition",
              "mcs2021": "USGS, tungsten, 2021 edition", "mcs2016": "USGS, tungsten, 2016 edition", "mcs2011": "USGS, tungsten, 2011 edition", "mcs2006": "USGS, tungsten, 2006 edition",
              "myb2021": "USGS Minerals Yearbook 2021, tungsten", "bgs_wms": "BGS World Mineral Statistics",
              "mofcom_2025_10": "MOFCOM and GAC, Announcement 2025 No. 10", "mofcom_2024_46": "MOFCOM, Announcement 2024 No. 46",
              "mofcom_2025_72": "MOFCOM, Announcement 2025 No. 72", "mofcom_2026_59": "MOFCOM, Announcement 2026 No. 59",
              "mofcom_2025_70": "MOFCOM and GAC, Announcement 2025 No. 70", "mofcom_2026_58": "MOFCOM and GAC, Announcement 2026 No. 58",
              "mofcom_2026_1": "MOFCOM, Announcement 2026 No. 1", "mofcom_2025_68": "MOFCOM, Announcement 2025 No. 68",
              "mofcom_list_2025": "MOFCOM, 2025 announcements", "mofcom_list_2026": "MOFCOM, 2026 announcements",
              "itia_uses": "International Tungsten Industry Association, applications", "itia_intermediates": "International Tungsten Industry Association, intermediates",
              "itia_supply": "International Tungsten Industry Association, supply", "wco_ch26": "WCO, HS 2017, Chapter 26", "wco_ch28": "WCO, HS 2017, Chapter 28",
              "wco_ch72": "WCO, HS 2017, Chapter 72", "wco_ch81": "WCO, HS 2017, Chapter 81", "wco_ch82": "WCO, HS 2017, Chapter 82", "baci": "CEPII BACI V202601",
              "comext": "Eurostat Comext", "atlas_profile": "Atlas tungsten profile", "atlas_export_controls": "Atlas export-controls study",
              "comext_2026": "Eurostat Comext, DS-045409", "prodcom": "Eurostat PRODCOM", "cn_2026": "Eurostat, Combined Nomenclature",
              "ec_crm_2023": "European Commission, critical raw materials study 2023", "usgs_at": "USGS Minerals Yearbook 2024, Austria",
              "usgs_pt": "USGS Minerals Yearbook 2024, Portugal", "usgs_es": "USGS Minerals Yearbook 2024, Spain",
              "almonty_mda": "Almonty, MD&A for 2025", "eqr_q2": "EQ Resources, quarter to 30 June 2026", "eqr_q3": "EQ Resources, quarter to 30 September 2026",
              "hcs": "H.C. Starck Tungsten, 30 July 2026", "wbh": "Wolfram Bergbau und Hütten, products", "tikomet": "Tikomet release",
              "crma_2025": "European Commission, strategic projects, 25 March 2025", "crma_2026": "European Commission, strategic projects, 9 October 2026",
              "ciaaw": "IUPAC CIAAW, atomic weights"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    ev = render_europe(inputs, r)
    clash = sorted(set(ev) & set(values))
    if clash:
        raise SystemExit("tungsten page: placeholders defined twice: " + ", ".join(clash))
    values.update(ev)
    values.update({"ore_w_lo": tonnes(mo["world_ore_trade_w_t_low"]), "ore_w_share_lo": pct(mo["share_of_mine_output_low"]),
                   "w_lo_factor": f'{mo["low_grade_factor"]:.2f}'})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m, t = results["mine"], results["trade_by_weight"]
    data = {
        "title": "Tungsten chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Carbide tools · defence", "stage": "Mining; APT, oxides and carbide under export licence", "mechanism": "capability",
            "physics": (f"China produced about four-fifths of tungsten in every USGS edition read from 2006 to 2026 and bought "
                        f"{pct(t['ore']['china_import'])} of traded concentrate in {results['trade_year']}. Hardmetal (tungsten carbide) takes "
                        f"about {pct(inputs['itia']['first_use']['Tungsten carbide products'])} of world first use (industry association). "
                        "No public source read gives a world share of APT or carbide output. "
                        f"The EU mined {results['europe']['mine_w']['2024']:,} t of tungsten in 2024 (USGS) and in {EU_YEAR} took "
                        f"{pct(results['europe']['lines']['tungstates'][EU_YEAR]['china_share'])} of its tungstates imports by mass from China (Eurostat)"),
            "holder": "China",
            "share": (f'{pct(m["china_2024"])} of tungsten mined (2024, USGS); by weight {pct(t["tungstates"]["china_export"])} of traded tungstates, '
                      f'{pct(t["carbides_basket"]["china_export"])} of the carbide basket and {pct(t["ferrotungsten"]["china_export"])} of ferrotungsten (2024)'),
            "control": "Export licence from 4 Feb 2025 (MOFCOM/GAC 2025 No. 10)", "conf": "estimate",
        },
        "related": [{"href": "../export-controls", "label": "Export-controls study"}, {"href": "../profile-tungsten", "label": "Tungsten profile"},
                    {"href": "../defence-chain/defence-chain", "label": "Defence chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote tungsten_chain.json and tungsten-chain.html: China %s of tungsten mined (2024); by weight %s of tungstates, %s of ferrotungsten exports"
          % (pct(m["china_2024"]), pct(t["tungstates"]["china_export"]), pct(t["ferrotungsten"]["china_export"])))


if __name__ == "__main__":
    build()
