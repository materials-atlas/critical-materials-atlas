"""Build the static molybdenum study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 Nov 2026), article.html.in,
out/molybdenum_tonnage.json (trade by weight, each market's suppliers and named countries' trade, written by
extract_trade.py), out/molybdenum_trade.json (trade by value, written by extract_baci.py) and, read only, the
published steel alloying metals study (../steel-alloys-chain/out/steel_chain.json), whose ferromolybdenum figures
this page repeats and must agree with. No network access. Run from the repository root:
    python molybdenum-chain/record_molybdenum.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TONNAGE = HERE / "out" / "molybdenum_tonnage.json"
TRADE = HERE / "out" / "molybdenum_trade.json"
STEEL = HERE.parent / "steel-alloys-chain" / "out" / "steel_chain.json"
OUT = HERE / "out" / "molybdenum_chain.json"
ARTICLE = HERE / "molybdenum-chain.html"

TITLE = "China mines the most molybdenum and imports the most concentrate; traded ferromolybdenum comes from elsewhere"
DECK = ("USGS puts China at 39% of molybdenum mine output in 2024, and two industry sources put it higher. "
        "In 2024 China also took 26% of traded unroasted concentrate, by weight, while South Korea, which mines almost none, "
        "shipped 28% of traded ferromolybdenum.")
LB_T = 453.59237 / 1000          # tonnes per thousand lb; a million lb is 453.6 tonnes
PRODUCTS = ("concentrate", "roasted", "ferromolybdenum", "oxides", "molybdates", "powder", "unwrought", "scrap")
MARKET_PRODUCTS = ("concentrate", "roasted", "ferromolybdenum", "oxides", "unwrought", "powder")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 500                       # a market importing fewer tonnes than this is marked in the table
NAVY, TEAL, AMBER, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    if x is None:
        return "—"
    if 0 < x < 0.01 and places == 0:
        return "under 1%"
    return f"{100 * x:.{places}f}%"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def evaluate(inputs):
    mp = inputs["mine_production"]
    mine = {}
    for year in ("2024", "2025"):
        table = mp[year]
        rows, world = table["rows"], table["world"]
        if abs(sum(rows.values()) / world - 1) > 0.01:
            raise SystemExit(f"molybdenum {year}: the country rows do not add to the published world total")
        ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
        mine[year] = {"world": world, "ranked": [(k, rows[k], rows[k] / world) for k in ranked],
                      "top_five_share": sum(rows[k] for k in ranked[:5]) / world,
                      "byproduct_only_t": world - rows["China"] - rows["United States"],
                      "byproduct_only_share": (world - rows["China"] - rows["United States"]) / world}
    m24 = mp["2024"]["rows"]
    w24 = mp["2024"]["world"]
    first = inputs["first_estimate_of_2024"]

    # Modelled: world by-product share in 2024 under two stated assumptions (see the page)
    bp = inputs["byproduct"]
    us_bp = bp["us_split_2019"]["byproduct"]
    low = (mine["2024"]["byproduct_only_t"] + us_bp * m24["United States"]) / w24
    high = low + 0.5 * m24["China"] / w24
    imoa_world_2024_t = sum(inputs["industry_estimates"]["imoa_chart_readings_million_lb"]["production"]["2024"].values()) * LB_T * 1000
    low_on_imoa_total = (mine["2024"]["byproduct_only_t"] + us_bp * m24["United States"]) / imoa_world_2024_t
    byproduct = {"only_byproduct_countries_share_2024": mine["2024"]["byproduct_only_share"],
                 "only_byproduct_countries_t_2024": mine["2024"]["byproduct_only_t"],
                 "americas_share_of_byproduct_only_countries": sum(m24[c] for c in ("Peru", "Chile", "Mexico", "Canada")) / mine["2024"]["byproduct_only_t"],
                 "modelled_world_byproduct_share_2024": [low, high],
                 "modelled_lower_end_on_industry_total_2024": low_on_imoa_total,
                 "assumptions": "US split of 2019 (70% by-product) applied to 2024; China's by-product output between none and half of its total"}

    ie = inputs["industry_estimates"]
    rd = ie["imoa_chart_readings_million_lb"]
    imoa = {}
    for year in ("2024", "2025"):
        prod, use = rd["production"][year], rd["use"][year]
        imoa[year] = {"world_t": sum(prod.values()) * LB_T * 1000, "china_t": prod["China"] * LB_T * 1000,
                      "china_share": prod["China"] / sum(prod.values()),
                      "use_world_t": sum(use.values()) * LB_T * 1000, "use_china_t": use["China"] * LB_T * 1000,
                      "use_china_share": use["China"] / sum(use.values())}
    an = ie["antaike_via_cmoc_2025"]
    antaike = {"china_share": an["china_output_kt"] / an["world_output_kt"], "china_use_share": an["china_consumption_kt"] / an["world_consumption_kt"]}
    fu = ie["first_use_2025"]
    uses = {"steels": fu["Engineering steels"] + fu["Stainless steels"] + fu["Tool steels"],
            "steels_and_foundries": fu["Engineering steels"] + fu["Stainless steels"] + fu["Tool steels"] + fu["Foundries"]}
    china_gap_t = [imoa["2024"]["china_t"] - m24["China"], an["china_output_kt"] * 1000 - mp["2025"]["rows"]["China"]]

    # trade by weight
    tn = load(TONNAGE)
    year, base = str(tn["years"][-1]), str(tn["years"][0])
    trade = {}
    for key in PRODUCTS:
        now = tn["by_year"][year][key]
        world, imp = now["world"], now["importers"]
        leader = now["world_leader"]
        cn_x = next((t["share"] for t in world["top"] if t["name"] == "China"), None)
        cn_m = next((t["share"] for t in imp["top"] if t["name"] == "China"), None)
        named = tn["named_countries"][year]["China"][key]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
            top = rec["top"][0] if rec["top"] else None
            markets[market] = {"tonnes": rec["tonnes"], "from_world_leader": None if own else rec["share_from_world_leader"],
                               "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                               "suppliers": [(t["name"], t["share"]) for t in rec["top"]]}
        trade[key] = {"label": tn["products"][key]["label"], "stage": tn["products"][key]["stage"], "codes": tn["products"][key]["codes"],
                      "world_tonnes": world["tonnes"], "leader": leader, "leader_share": world["top"][0]["share"],
                      "top_exporters": [(t["name"], t["share"]) for t in world["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in imp["top"]],
                      "china_export_share": named["exports_t"] / world["tonnes"], "china_import_share": named["imports_t"] / world["tonnes"],
                      "china_exports_t": named["exports_t"], "china_imports_t": named["imports_t"], "markets": markets}
        if cn_x is not None and abs(cn_x - trade[key]["china_export_share"]) > 0.001:
            raise SystemExit(f"{key}: China's export share differs between the two blocks of the tonnage file")
    nc, ncb = tn["named_countries"][year], tn["named_countries"][base]
    sup = tn["suppliers_of_named_importers"]["countries"]

    def share_of(rec, name):
        return next((t["share"] for t in rec["top"] if t["name"] == name), 0.0)

    flows = {
        "china_conc_imports_t": {base: ncb["China"]["concentrate"]["imports_t"], year: nc["China"]["concentrate"]["imports_t"]},
        "china_conc_from": [(t["name"], t["share"]) for t in sup["China"]["concentrate"]["top"]],
        "chile_conc_imports_t": nc["Chile"]["concentrate"]["imports_t"], "chile_conc_from_peru": share_of(sup["Chile"]["concentrate"], "Peru"),
        "chile_share_of_conc_imports": nc["Chile"]["concentrate"]["imports_t"] / trade["concentrate"]["world_tonnes"],
        "korea_conc_imports_t": nc["South Korea"]["concentrate"]["imports_t"], "korea_roasted_imports_t": nc["South Korea"]["roasted"]["imports_t"],
        "korea_femo_exports_t": nc["South Korea"]["ferromolybdenum"]["exports_t"],
        "korea_roasted_from": [(t["name"], t["share"]) for t in sup["South Korea"]["roasted"]["top"]],
        "nl_conc_imports_t": nc["Netherlands"]["concentrate"]["imports_t"], "nl_conc_from_us": share_of(sup["Netherlands"]["concentrate"], "United States"),
        "nl_roasted_exports_t": nc["Netherlands"]["roasted"]["exports_t"],
        "uk_roasted_imports_t": nc["United Kingdom"]["roasted"]["imports_t"], "uk_roasted_from_us": share_of(sup["United Kingdom"]["roasted"], "United States"),
        "uk_femo_exports_t": nc["United Kingdom"]["ferromolybdenum"]["exports_t"],
        "belgium_conc_imports_t": nc["Belgium"]["concentrate"]["imports_t"], "belgium_femo_exports_t": nc["Belgium"]["ferromolybdenum"]["exports_t"],
    }
    # the molybdenum content of US imports of unroasted concentrate in 2023, applied to Australia's recorded exports
    c23 = inputs["processing"]["us_imports_2023_content"]
    unroasted_content = c23["unroasted_mo_t"] / c23["unroasted_gross_t"]
    aus_x = next(t["tonnes"] for t in tn["by_year"][year]["concentrate"]["world"]["top"] if t["name"] == "Australia")
    flows["australia_conc_exports_t"] = aus_x
    flows["australia_mo_in_exports_over_mine"] = aus_x * unroasted_content / m24["Australia"]
    flows["unroasted_content_us_2023"] = unroasted_content
    flows["roasted_content_us_2023"] = c23["roasted_mo_t"] / c23["roasted_gross_t"]

    # the published steel study: its ferromolybdenum figures must be the same as this page's
    steel = load(STEEL)["results"]
    sf = steel["trade_by_weight"]["ferromolybdenum"]
    fm = trade["ferromolybdenum"]
    if (sf["leader"], round(sf["leader_share"], 4), sf["world_tonnes"]) != (fm["leader"], round(fm["leader_share"], 4), fm["world_tonnes"]):
        raise SystemExit("ferromolybdenum trade no longer matches the steel alloying metals study")
    if abs(steel["mine_2024"]["molybdenum"]["leader_share"] - m24["China"] / w24) > 1e-9:
        raise SystemExit("China's 2024 mine share no longer matches the steel alloying metals study")
    sc = steel["contained_metal_2024"]["ferromolybdenum"]
    steel_contained = {"contained_t": sc["contained_t"], "contained_over_mine_output": sc["contained_over_mine_output"],
                       "leader_contained_share": sc["exporters"][0]["contained_share"], "measured_share": sc["share_of_tonnage_with_measured_content"]}

    # ferromolybdenum exporters among the eight largest that mined under 1,000 tonnes in 2024 (none, for countries USGS does not list)
    femo_nonmining = [(n, s) for n, s in trade["ferromolybdenum"]["top_exporters"] if m24.get(n, 0) < 1000]
    flows["femo_nonmining_top8"] = femo_nonmining
    flows["femo_nonmining_top8_share"] = sum(s for _, s in femo_nonmining)
    cn24 = m24["China"] / w24
    tr, cc, ro, un, pw = trade["ferromolybdenum"], trade["concentrate"], trade["roasted"], trade["unwrought"], trade["powder"]
    checks = [
        (mine["2024"]["ranked"][0][0] == "China" and 0.385 <= cn24 < 0.395, "China's share of 2024 mine output is no longer 39%"),
        (first["China"] / first["world"] > cn24, "the first USGS estimate of China's 2024 output is no longer higher than the revised one"),
        (0.475 <= mine["2024"]["byproduct_only_share"] < 0.485, "the share of countries with by-product output only is no longer 48%"),
        (0.5 < low < high, "the modelled by-product share no longer starts above one half"),
        (byproduct["americas_share_of_byproduct_only_countries"] > 0.5, "most by-product-only output is no longer in the Americas"),
        (low_on_imoa_total >= 0.495, "on the industry total the lower end of the by-product range has fallen below one half"),
        (mine["2025"]["top_five_share"] > 0.895, "the five largest producers no longer hold 90% of the 2025 estimate"),
        (imoa["2024"]["china_share"] - cn24 > 0.04 and antaike["china_share"] - mp["2025"]["rows"]["China"] / mp["2025"]["world"] > 0.04,
         "the industry figures for China are no longer clearly higher than the USGS ones"),
        (min(china_gap_t) > m24["Mexico"], "the gap between the estimates of China's output is no longer larger than Mexico's output"),
        (abs(sum(rd["use"]["2025"].values()) / ie["imoa_use_2025_printed"]["million_lb"] - 1) < 0.015,
         "the chart readings no longer reproduce the association's printed total for 2025 use"),
        (all(imoa[y]["use_china_t"] > imoa[y]["china_t"] for y in ("2024", "2025")) and an["china_consumption_kt"] > an["china_output_kt"],
         "China no longer uses more molybdenum than it produces on the industry figures"),
        (abs(sum(fu.values()) - 1) < 0.005, "the first-use shares do not add to 100%"),
        (cc["leader"] == "Peru" and cc["top_importers"][0][0] == "China" and 0.255 <= cc["china_import_share"] < 0.265,
         "Peru no longer leads concentrate exports, or China's 26% of concentrate imports has changed"),
        (flows["china_conc_imports_t"][year] > 3 * flows["china_conc_imports_t"][base], "China's concentrate imports no longer rose more than threefold"),
        (cc["china_export_share"] < 0.01 and tr["china_export_share"] < 0.05 and ro["china_export_share"] < 0.1,
         "China's export shares of concentrate, roasted concentrate or ferromolybdenum have risen past the page's wording"),
        (tr["leader"] == "South Korea" and 0.275 <= tr["leader_share"] < 0.285 and m24["South Korea"] / w24 < 0.005,
         "South Korea's 28% of ferromolybdenum exports, or its small mine output, has changed"),
        (ro["leader"] == "Chile" and [n for n, _ in ro["top_exporters"][:3]] == ["Chile", "United States", "Netherlands"],
         "the three leading exporters of roasted concentrate have changed"),
        (flows["chile_conc_from_peru"] > 0.8 and flows["nl_conc_from_us"] > 0.7 and flows["uk_roasted_from_us"] > 0.8,
         "the supplier shares quoted for Chile, the Netherlands or the United Kingdom have changed"),
        (un["leader"] == "China" and un["leader_share"] > 0.6 and un["markets"]["Japan"]["from_world_leader"] > 0.95
         and un["markets"]["India"]["from_world_leader"] > 0.95, "China's lead in unwrought molybdenum metal has changed"),
        (pw["leader"] == "Germany" and pw["top_exporters"][1][0] == "China" and pw["markets"]["United States"]["largest_supplier"] == "China"
         and pw["markets"]["United States"]["largest_supplier_share"] > 0.8, "the molybdenum powder reading has changed"),
        (len(femo_nonmining) == 6 and len(trade["ferromolybdenum"]["top_exporters"]) == 8 and flows["femo_nonmining_top8_share"] > 0.5,
         "six of the eight largest ferromolybdenum exporters no longer mine little or none"),
        (flows["australia_mo_in_exports_over_mine"] > 3, "Australia's recorded concentrate exports no longer exceed three times its mine output in content"),
        (tr["markets"]["United States"]["largest_supplier"] == "Chile" and cc["markets"]["United States"]["largest_supplier"] == "Peru"
         and ro["markets"]["Japan"]["largest_supplier"] == "Chile" and tr["markets"]["India"]["largest_supplier"] == "Thailand",
         "the largest suppliers named for the United States, Japan or India have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("molybdenum page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "byproduct": byproduct, "industry": {"imoa": imoa, "antaike": antaike},
            "china_estimate_gap_t": china_gap_t, "first_use": uses, "trade_by_weight": trade, "flows": flows, "steel_contained_ferromolybdenum": steel_contained}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_china(r):
    """China's share at each stage, 2024: output and use (navy), exports (teal), imports (amber)."""
    t, imoa = r["trade_by_weight"], r["industry"]["imoa"]["2024"]
    items = [("Mine output, USGS", r["mine"]["2024"]["ranked"][0][2], NAVY),
             ("Output, association chart", imoa["china_share"], NAVY),
             ("Use, association chart", imoa["use_china_share"], NAVY),
             ("Exports: concentrate", t["concentrate"]["china_export_share"], TEAL),
             ("Exports: roasted concentrate", t["roasted"]["china_export_share"], TEAL),
             ("Exports: ferromolybdenum", t["ferromolybdenum"]["china_export_share"], TEAL),
             ("Exports: oxides", t["oxides"]["china_export_share"], TEAL),
             ("Exports: powder", t["powder"]["china_export_share"], TEAL),
             ("Exports: unwrought metal", t["unwrought"]["china_export_share"], TEAL),
             ("Imports: concentrate", t["concentrate"]["china_import_share"], AMBER),
             ("Imports: ferromolybdenum", t["ferromolybdenum"]["china_import_share"], AMBER)]
    left, plot, bar, step = 190, 280, 14, 21
    body, y = [], 8
    for label, v, colour in items:
        w = max(v * plot, 1.0)
        rr = min(3, w / 2)
        d = f"M{left} {y}h{w - rr:.1f}a{rr} {rr} 0 0 1 {rr} {rr}v{bar - 2 * rr:.1f}a{rr} {rr} 0 0 1 -{rr} {rr}h-{w - rr:.1f}z"
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    f'<path d="{d}" fill="{colour}"><title>{escape(label)}: China {pct(v)}, 2024</title></path>'
                    f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{escape(pct(v))}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share of molybdenum output, use, exports and imports, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="4" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    mp, bp, ie, pr, us, ex, un, usa = (inputs[k] for k in ("mine_production", "byproduct", "industry_estimates", "processing", "uses",
                                                          "export_control", "uses", "united_states"))
    mine, t, fl, imoa, an = r["mine"], r["trade_by_weight"], r["flows"], r["industry"]["imoa"], ie["antaike_via_cmoc_2025"]
    y, b = r["trade_year"], r["base_year"]

    def q(text):
        return escape(text, quote=False)

    def kt(v):
        return f"{v / 1000:,.0f}"

    m24, m25 = mp["2024"]["rows"], mp["2025"]["rows"]
    mine_rows = [row(c, [f"{v:,}", pct(s), f"{m25[c]:,}"]) for c, v, s in mine["2024"]["ranked"] if v >= 1000]
    small = [c for c, v, s in mine["2024"]["ranked"] if v < 1000]
    first = inputs["first_estimate_of_2024"]
    est = [("USGS, 2026 edition", "2024", m24["China"], mp["2024"]["world"], m24["China"] / mp["2024"]["world"], False),
           ("USGS, 2025 edition (first estimate)", "2024", first["China"], first["world"], first["China"] / first["world"], False),
           ("Industry association, read from its chart", "2024", imoa["2024"]["china_t"], imoa["2024"]["world_t"], imoa["2024"]["china_share"], True),
           ("USGS, 2026 edition (estimate)", "2025", m25["China"], mp["2025"]["world"], m25["China"] / mp["2025"]["world"], False),
           ("Industry association, read from its chart", "2025", imoa["2025"]["china_t"], imoa["2025"]["world_t"], imoa["2025"]["china_share"], True),
           ("Chinese consultancy, quoted in a company report", "2025", an["china_output_kt"] * 1000, an["world_output_kt"] * 1000,
            r["industry"]["antaike"]["china_share"], True)]
    est_rows = [row(s, [yr, ("about " if approx else "") + f"{round(c, -3):,.0f}", ("about " if approx else "") + f"{round(w, -3):,.0f}",
                        ("about " if approx else "") + pct(sh)]) for s, yr, c, w, sh, approx in est]

    def cell(p, market):
        m = p["markets"][market]
        if m["largest_supplier"] is None:
            return "none recorded"
        text = "own exporter" if m["from_world_leader"] is None else pct(m["from_world_leader"])
        if m["largest_supplier"] != p["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        if m["tonnes"] < SMALL:
            text += " †"
        return text

    product_rows = [row(t[k]["label"], [kt(t[k]["world_tonnes"]) if t[k]["world_tonnes"] >= 10000 else f'{t[k]["world_tonnes"] / 1000:,.1f}',
                                        f'{t[k]["top_exporters"][0][0]} {pct(t[k]["top_exporters"][0][1])}',
                                        f'{t[k]["top_exporters"][1][0]} {pct(t[k]["top_exporters"][1][1])}',
                                        pct(t[k]["china_export_share"]), pct(t[k]["china_import_share"])]) for k in PRODUCTS]
    market_rows = [row(t[k]["label"], [f'{t[k]["leader"]} {pct(t[k]["leader_share"])}'] + [cell(t[k], m) for m in MARKETS]) for k in MARKET_PRODUCTS]
    fu = ie["first_use_2025"]
    use_rows = [row(k, [pct(v)]) for k, v in sorted(fu.items(), key=lambda kv: -kv[1])]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"].replace("Rep. of Korea", "South Korea")} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    def span(pair, f):
        a, c = f(pair[0]), f(pair[1])
        return a if a == c else f"{a} to {c}"

    cc, ro, fm, ox, mb, pw, unw = (t[k] for k in ("concentrate", "roasted", "ferromolybdenum", "oxides", "molybdates", "powder", "unwrought"))
    kr_from = dict(fl["korea_roasted_from"])
    nl_rank = [n for n, _ in ro["top_exporters"]].index("Netherlands") + 1
    sc = r["steel_contained_ferromolybdenum"]
    am = next(s for n, s in fm["top_exporters"] if n == "Armenia")
    uk = next(s for n, s in fm["top_exporters"] if n == "United Kingdom")
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": y, "base_year": b,
        "mine_rows": "\n".join(mine_rows), "small_producers": escape(", ".join(small)), "est_rows": "\n".join(est_rows),
        "product_rows": "\n".join(product_rows), "market_rows": "\n".join(market_rows), "use_rows": "\n".join(use_rows),
        "chart_china": chart_china(r), "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "q_roasted_grade": q(pr["roasted_grade"]), "q_to_femo": q(pr["to_ferromolybdenum"]), "q_femo_grade": q(pr["ferromolybdenum_grade"]),
        "q_to_chem": q(pr["to_chemicals"]), "q_rhenium": q(pr["rhenium"]), "q_marketed": q(pr["marketed"]), "q_us_roasting": q(pr["us_roasting"]),
        "q_nl": q(pr["netherlands"]), "q_mox_use": q(pr["mox_use_us_2019"]),
        "femo_nonmining": pct(fl["femo_nonmining_top8_share"]), "bp_low_imoa": pct(r["byproduct"]["modelled_lower_end_on_industry_total_2024"]), "q_armenia": q(pr["armenia_2019"]),
        "cn_mine": pct(mine["2024"]["ranked"][0][2]), "world_2024": f'{mp["2024"]["world"]:,}', "world_2025": f'{mp["2025"]["world"]:,}',
        "cn_2024_t": f'{m24["China"]:,}', "cn_2025_t": f'{m25["China"]:,}', "first_cn": f'{first["China"]:,}', "first_world": f'{first["world"]:,}',
        "top5_2025": pct(mine["2025"]["top_five_share"]), "q_top5": q(mp["top_five_2025_quote"]), "q_revision": q(mp["revision_note"]),
        "imoa_cn_2024_kt": kt(imoa["2024"]["china_t"]), "imoa_world_2024_kt": kt(imoa["2024"]["world_t"]), "imoa_cn_share_2024": pct(imoa["2024"]["china_share"]),
        "imoa_cn_share_2025": pct(imoa["2025"]["china_share"]), "an_cn_kt": an["china_output_kt"], "an_world_kt": an["world_output_kt"],
        "an_cn_share": pct(r["industry"]["antaike"]["china_share"]), "gap_lo": kt(min(r["china_estimate_gap_t"])), "gap_hi": kt(max(r["china_estimate_gap_t"])),
        "mx_t": f'{m24["Mexico"]:,}', "q_cn_incons": q(bp["china_inconsistent_2019"]), "q_imoa_basis": q(ie["imoa_basis"]), "q_imoa_use_basis": q(ie["imoa_use_basis"]),
        "q_classes": q(bp["usgs_classes"]), "q_coproduct": q(bp["imoa_coproduct"]), "q_byproduct": q(bp["usgs_2026"]),
        "bp_only": pct(r["byproduct"]["only_byproduct_countries_share_2024"]), "bp_only_t": f'{r["byproduct"]["only_byproduct_countries_t_2024"]:,}',
        "bp_americas": pct(r["byproduct"]["americas_share_of_byproduct_only_countries"]),
        "q_us_mines": q(bp["us_mines_2025"]), "us_bp": pct(bp["us_split_2019"]["byproduct"]), "q_china_primary": q(bp["china_2019"]),
        "q_cmoc_primary": q(bp["cmoc_primary"]), "q_cmoc_capacity": q(bp["cmoc_capacity"]), "q_chile": q(bp["chile_2019"]), "q_resources": q(bp["resources_2026"]),
        "cmoc_t": f'{bp["cmoc_output_t"]["2025"]:,}',
        "bp_low": pct(r["byproduct"]["modelled_world_byproduct_share_2024"][0]), "bp_high": pct(r["byproduct"]["modelled_world_byproduct_share_2024"][1]),
        "conc_t": kt(cc["world_tonnes"]), "conc_lead": pct(cc["leader_share"]), "cn_conc_imp": pct(cc["china_import_share"]),
        "cn_conc_x": pct(cc["china_export_share"]), "cn_roast_x": pct(ro["china_export_share"]), "cn_femo_x": pct(fm["china_export_share"]),
        "cn_unw_x": pct(unw["china_export_share"]), "unw_t": f'{unw["world_tonnes"]:,}',
        "cl_conc_imp": pct(fl["chile_share_of_conc_imports"]), "cl_conc_imp_t": f'{fl["chile_conc_imports_t"]:,}', "cl_from_pe": pct(fl["chile_conc_from_peru"]),
        "roast_lead": pct(ro["leader_share"]), "roast_us": pct(ro["top_exporters"][1][1]), "nl_roast": pct(ro["top_exporters"][2][1]),
        "nl_rank": {1: "first", 2: "second", 3: "third"}[nl_rank], "nl_conc_imp_t": f'{fl["nl_conc_imports_t"]:,}', "nl_from_us": pct(fl["nl_conc_from_us"]),
        "be_conc_imp_t": f'{fl["belgium_conc_imports_t"]:,}', "be_femo_x_t": f'{fl["belgium_femo_exports_t"]:,}',
        "kr_mine_t": f'{m24["South Korea"]:,}', "femo_lead": pct(fm["leader_share"]), "kr_femo_x_t": f'{fl["korea_femo_exports_t"]:,}',
        "kr_conc_imp_t": f'{fl["korea_conc_imports_t"]:,}', "kr_roast_imp_t": f'{fl["korea_roasted_imports_t"]:,}',
        "kr_roast_mx": pct(kr_from["Mexico"]), "kr_roast_cn": pct(kr_from["China"]), "kr_roast_cl": pct(kr_from["Chile"]),
        "uk_femo": pct(uk), "uk_roast_imp_t": f'{fl["uk_roasted_imports_t"]:,}', "uk_from_us": pct(fl["uk_roasted_from_us"]), "am_femo": pct(am),
        "femo_t": kt(fm["world_tonnes"]), "kr_cont": span(sc["leader_contained_share"], pct), "femo_cont": span(sc["contained_t"], kt),
        "femo_cont_mine": span(sc["contained_over_mine_output"], pct),
        "ox_lead": pct(ox["leader_share"]), "mb_lead": pct(mb["leader_share"]),
        "us_conc_pe": pct(cc["markets"]["United States"]["largest_supplier_share"]), "us_roast_mx": pct(ro["markets"]["United States"]["largest_supplier_share"]),
        "us_femo_cl": pct(fm["markets"]["United States"]["largest_supplier_share"]), "us_femo_kr": pct(fm["markets"]["United States"]["from_world_leader"]),
        "us_is_femo_cl": pct(usa["import_sources_2021_2024"]["ferromolybdenum"]["Chile"]), "us_is_conc_pe": pct(usa["import_sources_2021_2024"]["ore_and_concentrates"]["Peru"]),
        "eu_femo_kr": pct(fm["markets"]["European Union"]["from_world_leader"]),
        "eu_femo_uk": pct(dict(fm["markets"]["European Union"]["suppliers"])["United Kingdom"]),
        "eu_conc_us": pct(cc["markets"]["European Union"]["largest_supplier_share"]),
        "jp_roast_t": f'{ro["markets"]["Japan"]["tonnes"]:,}', "jp_roast_cl": pct(ro["markets"]["Japan"]["from_world_leader"]),
        "in_femo_th": pct(fm["markets"]["India"]["largest_supplier_share"]), "in_roast_cl": pct(ro["markets"]["India"]["from_world_leader"]),
        "cn_conc_pe": pct(cc["markets"]["China"]["from_world_leader"]), "cn_femo_kr": pct(fm["markets"]["China"]["from_world_leader"]),
        "cn_femo_imp_t": f'{fm["china_imports_t"]:,}',
        "jp_unw": pct(unw["markets"]["Japan"]["from_world_leader"]), "in_unw": pct(unw["markets"]["India"]["from_world_leader"]),
        "us_unw": pct(unw["markets"]["United States"]["from_world_leader"]), "eu_unw": pct(unw["markets"]["European Union"]["from_world_leader"]),
        "imoa_cn_use_2024": pct(imoa["2024"]["use_china_share"]), "imoa_cn_use_2025": pct(imoa["2025"]["use_china_share"]),
        "an_cn_use": pct(r["industry"]["antaike"]["china_use_share"]), "an_cn_use_kt": an["china_consumption_kt"],
        "cn_conc_imp_base": f'{fl["china_conc_imports_t"][str(b)]:,}', "cn_conc_imp_now": f'{fl["china_conc_imports_t"][str(y)]:,}',
        "cn_conc_from": escape(", ".join(f"{n} {pct(s)}" for n, s in fl["china_conc_from"][:4])),
        "q_diverted": q(an["diverted"]),
        "ctrl_item": q(ex["item_in_english"]), "q_usgs_ctrl": q(ex["usgs"]),
        "pw_t": f'{pw["world_tonnes"]:,}', "pw_de": pct(pw["leader_share"]), "pw_cn": pct(pw["china_export_share"]),
        "us_pw_cn": pct(pw["markets"]["United States"]["largest_supplier_share"]), "us_pw_t": f'{pw["markets"]["United States"]["tonnes"]:,}',
        "jp_pw_cn": pct(dict(pw["markets"]["Japan"]["suppliers"])["China"]), "jp_pw_t": f'{pw["markets"]["Japan"]["tonnes"]:,}',
        "steels": pct(r["first_use"]["steels"]), "steels_foundries": pct(r["first_use"]["steels_and_foundries"]), "foundries": pct(fu["Foundries"]),
        "chem": pct(fu["Chemicals"]), "mo_met": pct(fu["Mo-metals"]), "ni_alloys": pct(fu["Nickel alloys"]),
        "use_t": f'{ie["imoa_use_2025_printed"]["tonnes"]:,}', "ss_lo": f'{un["type_316L_mo_pct"][0]:.1f}', "ss_hi": f'{un["type_316L_mo_pct"][1]:.1f}',
        "q_hds": q(us["hds"]), "q_cat_share": q(us["catalyst_share_of_chemicals"]), "q_cat_us": q(us["catalysts_us_2019"]), "q_uses": q(us["usgs_uses"]),
        "q_sub": q(us["substitute"]), "q_rec": q(us["recycling_us"]),
        "unroasted_content": pct(fl["unroasted_content_us_2023"]), "roasted_content": pct(fl["roasted_content_us_2023"]),
        "aus_x_t": f'{round(fl["australia_conc_exports_t"], -2):,.0f}', "aus_mine_t": f'{m24["Australia"]:,}',
        "aus_ratio": f'{fl["australia_mo_in_exports_over_mine"]:.0f}',
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs_molybdenum": "USGS, molybdenum, 2026 edition", "mcs2025_molybdenum": "USGS, molybdenum, 2025 edition",
              "myb2019": "USGS Minerals Yearbook 2019, molybdenum", "myb2023": "USGS Minerals Yearbook 2023, molybdenum tables",
              "imoa_processing": "International Molybdenum Association, processing", "imoa_mining": "International Molybdenum Association, mining",
              "imoa_market": "International Molybdenum Association, market information", "cmoc_ar": "CMOC, 2025 Annual Report",
              "cmoc_esg": "CMOC, 2025 ESG Report", "mofcom": "Ministry of Commerce of China, Announcement 2025 No. 10",
              "cliffs_316": "Cleveland-Cliffs, 316L data bulletin", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m, t, imoa = results["mine"], results["trade_by_weight"], results["industry"]["imoa"]
    lo, hi = results["byproduct"]["modelled_world_byproduct_share_2024"]
    data = {
        "title": "Molybdenum chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Alloy and stainless steels · refinery catalysts", "stage": "Mining (copper by-product and primary mines)", "mechanism": "byproduct",
            "physics": (f"On USGS figures more than half of mine output is a by-product of copper mines, mostly in the Americas (modelled {pct(lo)} to {pct(hi)}, 2024). "
                        "China, the largest producer, mines mostly primary deposits and is the largest importer of concentrate; traded roasted "
                        "concentrate and ferromolybdenum come mostly from other countries"),
            "holder": "China",
            "share": (f'{pct(m["2024"]["ranked"][0][2])} of mine output (2024, USGS); about {pct(imoa["2024"]["china_share"])} of output on industry association figures; '
                      f'{pct(t["concentrate"]["china_import_share"])} of traded concentrate imported and {pct(t["unwrought"]["china_export_share"])} of '
                      f'unwrought metal exported (2024, by weight)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../steel-alloys-chain/steel-alloys-chain", "label": "Steel alloying metals"},
                    {"href": "../copper-chain/copper-chain", "label": "Copper chain"},
                    {"href": "../rhenium-chain/rhenium-chain", "label": "Rhenium chain"},
                    {"href": "../sulfur-chain/sulfur-chain", "label": "Sulfur chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote molybdenum_chain.json and molybdenum-chain.html: China %s of mine output (2024), %s of concentrate imports; "
          "South Korea %s of ferromolybdenum exports"
          % (pct(m["2024"]["ranked"][0][2]), pct(t["concentrate"]["china_import_share"]), pct(t["ferromolybdenum"]["leader_share"])))


if __name__ == "__main__":
    build()
