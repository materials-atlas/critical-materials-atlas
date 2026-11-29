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

TITLE = "China mines four-fifths of tungsten but ships a minority of the traded intermediates"
DECK = ("China produced 82% of mined tungsten in 2024 and bought 45% of the concentrate that was traded. By weight it shipped "
        "a quarter of traded tungstates and 41% of unwrought tungsten. Its export licence of 4 February 2025 covers APT, "
        "oxides, carbide and some solid tungsten, not concentrate, powder or ferrotungsten.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
TABLE_KEYS = ("ore", "tungstates", "carbides_basket", "ferrotungsten", "powder", "unwrought", "tool_tips")
SHORT = {"ore": "Concentrate", "tungstates": "Tungstates (APT)", "carbides_basket": "Carbides (basket)", "ferrotungsten": "Ferrotungsten",
         "powder": "Tungsten powder", "unwrought": "Unwrought tungsten", "tool_tips": "Cermet tool tips"}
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
        rec = {"code": tn["products"][key]["code"], "label": tn["products"][key]["label"], "basket": tn["products"][key].get("basket", False),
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
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "trade_by_weight": trade, "modelled_concentrate": modelled, "eu": eu}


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
        return [f'{x["world_t"]:,.0f}', lead, pct(x["china_export"]), pct(x["china_export_value"]), pct(x["china_export_base"]),
                pct(x["china_import"]), CONTROLLED[k]]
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
              "comext": "Eurostat Comext", "atlas_profile": "Atlas tungsten profile", "atlas_export_controls": "Atlas export-controls study"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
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
                        "No public source read gives a world share of APT or carbide output"),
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
