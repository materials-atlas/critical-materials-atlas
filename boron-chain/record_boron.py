"""Build the static boron study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, World Mining Data, BGS, European Commission and company figures and quotations,
transcribed and checked on 29 Nov 2026), article.html.in, out/boron_exposure.json (borate trade by weight and value
and each market's suppliers, written by extract_exposure.py), out/boron_trade.json (trade by value, written earlier by
extract_baci.py and not rewritten) and, for one consistency check, ../out/mined_shares.json. No network access.
Run from the repository root:
    python boron-chain/record_boron.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "boron_exposure.json"
TRADE = HERE / "out" / "boron_trade.json"
MINED = HERE.parent / "out" / "mined_shares.json"
OUT = HERE / "out" / "boron_chain.json"
ARTICLE = HERE / "boron-chain.html"

TITLE = ("Turkey and the United States shipped 91% of refined borax exports by value in 2024; "
         "national output figures are in units that cannot be added")
DECK = ("World Mining Data, the source the atlas uses, puts Türkiye at 45% of 2024 boron mineral output by weight, but its "
        "Turkish row is refined borate products and its US row an estimate, because USGS withholds US output; USGS itself "
        "prints countries as different products and gives no world total. Trade is counted in one unit: the EU bought 90% of "
        "its refined borax from Turkey by value in 2024, Japan 68% from the United States, and China, the largest buyer, "
        "66% from Turkey and 34% from the United States.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
USGS_ORDER = ("Turkey", "Chile", "Bolivia", "China", "Peru", "Argentina", "Russia", "Germany", "United States")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
COUNTRY_WORDS = ("Turkey", "Türkiye", "United States", "Bolivia", "Chile", "China", "Peru", "Argentina", "Russia", "Germany",
                 "Kazakhstan", "Iran", "Serbia", "Japan", "India", "South Korea", "Netherlands", "Austria", "Luxembourg", "EU")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    if x is None:
        return "own exporter"
    if 0 < x < 0.005:
        return "under 1%"
    return pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def kt(x):
    return f"{x / 1000:,.0f}"


def evaluate(inputs):
    uw, yb, wmd, bgs, eti, rio, us = (inputs[k] for k in ("usgs_world", "yearbook", "wmd", "bgs", "eti_maden", "rio_tinto", "salient_us"))

    # World Mining Data: shares of the tonnes it lists (rows of different products, see the page)
    w_years = [str(y) for y in wmd["years"]]
    wmd_share = {}
    for i, y in enumerate(w_years):
        total = wmd["total"][i]
        if abs(sum(v[i] for v in wmd["rows"].values()) - total) > 1:
            raise SystemExit(f"boron: World Mining Data rows for {y} do not add to its total")
        wmd_share[y] = {c: v[i] / total for c, v in wmd["rows"].items()}
    w24 = wmd_share["2024"]
    store = {d["c"]: d["v"] for d in load(MINED)["materials"]["boron"]["mined"]}
    source = load(MINED)["materials"]["boron"]["source"]

    bgs24 = bgs["rows_2024"]
    bgs_total = sum(bgs24.values())
    bgs_share = {c: v / bgs_total for c, v in bgs24.items()}

    # Eti Maden's reserve table against the USGS reserve column
    rt = eti["reserves_table"]
    eti_rows = {("United States" if k == "USA" else k): v for k, v in rt["rows"].items()}
    eti_turkey_share = rt["rows"]["Turkey"] / rt["total"]
    usgs_res = uw["mcs2026"]["reserves"]
    usgs_res_listed = sum(usgs_res.values())

    turkey_records = {
        "2023": {"USGS summary 2024 (refined borates)": uw["mcs2024"]["Turkey"][1], "USGS summary 2025 (refined borates)": uw["mcs2025"]["Turkey"][0],
                 "USGS yearbook 2023 (refined borates)": yb["turkey"]["refined borates"][4], "WMD (boron minerals)": wmd["rows"]["Turkey"][3] / 1000,
                 "BGS (borates)": bgs["rows_2023"]["Turkey"] / 1000},
        "2024": {"USGS summary 2025 (refined borates)": uw["mcs2025"]["Turkey"][1], "USGS summary 2026 (refined borates)": uw["mcs2026"]["rows"]["Turkey"]["values"][0],
                 "WMD (boron minerals)": wmd["rows"]["Turkey"][4] / 1000, "BGS (borates)": bgs24["Turkey"] / 1000,
                 "Eti Maden, company statement (refined boron products produced)": eti["sr2024"]["refined_products_produced_mt"] * 1000}}

    unit_value = us["import_unit_value_usd_t"]
    uv_rise = unit_value[2] / unit_value[0] - 1
    uv_fall = unit_value[4] / unit_value[2] - 1

    # trade
    ex = load(EXPOSURE)
    ty, by = str(ex["years"][-1]), str(ex["years"][0])
    now, then = ex["by_year"][ty], ex["by_year"][by]
    trade = {"year": int(ty), "base_year": int(by), "groups": {}}
    for g in ("natural", "boric", "borax", "other_borates", "perborates"):
        rec = now[g]
        wv, ww = rec["world"]["by_value"], rec["world"]["by_weight"]
        leader = rec["leader_by_value"]
        markets = {}
        for m in MARKETS:
            mv, mw = rec["markets"][m]["by_value"], rec["markets"][m]["by_weight"]
            own = m == leader
            markets[m] = {"value_kusd": mv["total"], "tonnes": mw["total"],
                          "from_leader_value": None if own else mv["named"].get(leader, 0.0),
                          "from_leader_weight": None if own else mw["named"].get(leader, 0.0),
                          "named_value": mv["named"], "named_weight": mw["named"],
                          "largest_value": mv["top"][0]["name"], "largest_value_share": mv["top"][0]["share"]}
        trade["groups"][g] = {"label": ex["groups"][g]["label"], "codes": ex["groups"][g]["codes"], "leader_by_value": leader,
                              "leader_by_weight": ww["top"][0]["name"],
                              "world_kusd": wv["total"], "world_tonnes": ww["total"], "exporters_value": wv["named"], "exporters_weight": ww["named"],
                              "top_value": wv["top"], "top_weight": ww["top"], "importers_value": rec["importers"]["by_value"]["named"],
                              "importers_top_value": rec["importers"]["by_value"]["top"], "usd_per_t": rec["world"]["usd_per_t"],
                              "base_exporters_value": then[g]["world"]["by_value"]["named"], "markets": markets,
                              "us_exports_t": rec["destinations"]["United States"]["total"], "turkey_exports_t": rec["destinations"]["Turkey"]["total"]}
    bx, nat, bor = (trade["groups"][k] for k in ("borax", "natural", "boric"))
    bxv, bxw = bx["exporters_value"], bx["exporters_weight"]
    mk = bx["markets"]

    checks = [
        (round(100 * w24["Turkey"]) == 45 and store.get("TR") == 45 and source == "World Mining Data",
         "Türkiye's 2024 share no longer reads 45%, or differs from out/mined_shares.json (World Mining Data, 2024)"),
        (round(100 * w24["United States"]) == 25 == store.get("US"), "the United States' 2024 share no longer reads 25% or differs from the store"),
        (round(100 * w24["Bolivia"]) == 7 and round(100 * w24["Peru"]) == 7, "Bolivia's or Peru's 2024 share is no longer 7%"),
        (sorted(w24, key=w24.get, reverse=True)[:2] == ["Turkey", "United States"], "the first two rows of the 2024 table have changed"),
        (abs(wmd["rows"]["Turkey"][4] / (eti["sr2024"]["refined_products_produced_mt"] * 1e6) - 1) < 0.005,
         "World Mining Data's Turkish row no longer matches Eti Maden's refined products"),
        (round(100 * bgs_share["Turkey"]) == 44, "Turkey's share of the BGS rows is no longer 44%"),
        (uw["mcs2025"]["Turkey"][1] == 3000 and uw["mcs2026"]["rows"]["Turkey"]["values"][0] == 1800, "the two USGS editions' 2024 figures for Turkey have changed"),
        (min(turkey_records["2024"].values()) == 1800 and max(turkey_records["2024"].values()) == 3000
         and 1 - uw["mcs2026"]["rows"]["Turkey"]["values"][0] / uw["mcs2025"]["Turkey"][1] > 1 / 3,
         "Turkey's 2024 records no longer range from 1,800 to 3,000 thousand tonnes, or the USGS revision is no longer over a third"),
        (uw["mcs2023"]["reserves_turkey"] == 1200000 and uw["mcs2024"]["reserves_turkey"] == 950000, "Turkey's reserve revision has changed"),
        (all(eti_rows[c] == usgs_res[c] for c in usgs_res), "Eti Maden's reserve rows no longer equal the USGS reserve column"),
        (sum(rt["rows"].values()) == rt["total"] and round(100 * eti_turkey_share) == 73, "Eti Maden's reserve table no longer adds up to Turkey 73%"),
        (round(100 * uv_rise) == 54 and round(100 * uv_fall) == -11, "the US import unit values no longer rise 54% and fall 11%"),
        (bx["leader_by_value"] == "Turkey" and round(100 * bxv["Turkey"]) == 61 and round(100 * bxv["United States"]) == 30
         and round(100 * (bxv["Turkey"] + bxv["United States"])) == 91, "refined borax exports by value no longer read Turkey 61%, United States 30%, together 91%"),
        (round(100 * bxw["Turkey"]) == 66 and round(100 * bxw["United States"]) == 27 and round(100 * (bxw["Turkey"] + bxw["United States"])) == 93,
         "refined borax exports by weight no longer read 66%, 27% and 93%"),
        (round(100 * bx["base_exporters_value"]["Turkey"]) == 52 and round(100 * bx["base_exporters_value"]["United States"]) == 35,
         "the 2019 refined borax shares no longer read 52% and 35%"),
        (bx["world_kusd"] > bor["world_kusd"] > nat["world_kusd"], "refined borax is no longer the largest line by value"),
        (nat["leader_by_value"] == "Turkey" and round(100 * nat["exporters_value"]["Turkey"]) == 57 and round(100 * nat["exporters_value"]["Bolivia"]) == 23
         and round(100 * nat["exporters_value"]["Argentina"]) == 7, "natural borate exporters by value have changed"),
        (bor["leader_by_value"] == "United States" and round(100 * bor["exporters_value"]["United States"]) == 33
         and round(100 * bor["exporters_value"]["Turkey"]) == 22 and round(100 * bor["exporters_value"]["Chile"]) == 12
         and round(100 * bor["exporters_value"]["Russia"]) == 10, "boric acid exporters by value have changed"),
        (all(trade["groups"][g]["importers_top_value"][0]["name"] == "China" for g in ("borax", "boric", "natural"))
         and round(100 * bx["importers_value"]["China"]) == 43, "China is no longer the largest buyer of each line, or its refined borax share changed"),
        (round(100 * mk["European Union"]["from_leader_value"]) == 90 and round(100 * mk["United States"]["from_leader_value"]) == 97
         and round(100 * mk["China"]["from_leader_value"]) == 66 and round(100 * mk["China"]["named_value"]["United States"]) == 34
         and round(100 * mk["India"]["from_leader_value"]) == 53 and round(100 * mk["India"]["named_value"]["United States"]) == 46
         and round(100 * mk["South Korea"]["from_leader_value"]) == 62 and round(100 * mk["Japan"]["named_value"]["United States"]) == 68
         and mk["Japan"]["largest_value"] == "United States", "the refined borax suppliers of the six markets have changed"),
        (round(100 * nat["markets"]["European Union"]["from_leader_value"]) == 98 and round(100 * nat["markets"]["Japan"]["from_leader_value"]) == 99
         and round(100 * nat["markets"]["China"]["from_leader_value"]) == 93 and round(100 * nat["markets"]["United States"]["from_leader_value"]) == 71,
         "the natural borate suppliers of the markets have changed"),
        (round(100 * bor["markets"]["South Korea"]["from_leader_value"]) == 72 and round(100 * bor["markets"]["Japan"]["from_leader_value"]) == 56
         and round(100 * bor["markets"]["European Union"]["from_leader_value"]) == 47 and round(100 * bor["markets"]["China"]["from_leader_value"]) == 43
         and round(100 * bor["markets"]["China"]["named_value"]["Russia"]) == 29 and round(100 * bor["markets"]["China"]["named_value"]["Turkey"]) == 3,
         "the boric acid suppliers of the markets have changed"),
        (abs(bor["us_exports_t"] / 1000 - us["exports"]["boric acid"][3]) / us["exports"]["boric acid"][3] < 0.02,
         "BACI and USGS no longer agree on US boric acid exports"),
        (bx["us_exports_t"] / 1000 < 0.85 * us["exports"]["refined borax"][3], "BACI's US refined borax exports no longer fall well short of USGS's"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("boron page text no longer matches the data: " + message)
    return {"wmd_shares": wmd_share, "store_check": {"source": source, "TR": store.get("TR"), "US": store.get("US")},
            "bgs_shares_2024": bgs_share, "eti_reserve_share_turkey": eti_turkey_share, "usgs_reserves_listed_sum": usgs_res_listed,
            "turkey_records_kt": turkey_records, "us_import_unit_value_change": {"2021_2023": uv_rise, "2023_2025": uv_fall}, "trade": trade}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_markets(trade):
    """Share of each market's refined borax imports, by value, from Turkey (navy) and the United States (teal)."""
    bx = trade["groups"]["borax"]
    left, plot, h = 118, 300, 12
    body, y = [], 4
    for m in MARKETS:
        rec = bx["markets"][m]
        body.append(f'<text x="{left - 8}" y="{y + 19}" fill="{INK}" text-anchor="end">{escape(m)}</text>')
        for name, fill, v in (("Turkey", NAVY, rec["named_value"]["Turkey"]),
                              ("United States", TEAL, None if m == "United States" else rec["named_value"]["United States"])):
            if v is None:
                body.append(f'<text x="{left + 6}" y="{y + 10}" fill="{INK}">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, fill, f"{m}: {v:.0%} of its refined borax imports by value came from {name} in {trade['year']}"))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 10}" fill="{INK}">{v:.0%}</text>')
            y += h + 2
        y += 10
    legend = (f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 15}" y="{y + 9}" fill="{INK}">from Turkey</text>'
              f'<rect x="{left + 110}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 125}" y="{y + 9}" fill="{INK}">from the United States</text>')
    return (f'<svg viewBox="0 0 520 {y + 16}" role="img" aria-label="Share of refined borax imports from Turkey and the United States, by market, {trade["year"]}" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + legend + "</svg>")


def chart_turkey(records):
    """Turkey's 2024 output in each record, thousand tonnes of product."""
    left, plot, h, step, scale = 250, 220, 14, 22, 3200.0
    body, y = [], 4
    for label, v in records["2024"].items():
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label.split(" (")[0])}</text>')
        w = v / scale * plot
        fill = AMBER if label.startswith("Eti") else NAVY
        body.append(bar(left, y, w, h, fill, f"{label}: {v:,.0f} thousand tonnes in 2024"))
        body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:,.0f}</text>')
        y += step
    return (f'<svg viewBox="0 0 560 {y + 4}" role="img" aria-label="Turkey 2024 output in five records, thousand tonnes" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, boron, 2026 edition", "mcs2025": "USGS, boron, 2025 edition", "mcs2024": "USGS, boron, 2024 edition",
          "mcs2023": "USGS, boron, 2023 edition", "myb2023": "USGS Minerals Yearbook 2023, boron tables", "myb2019": "USGS Minerals Yearbook 2019, boron",
          "wmd": "World Mining Data 2026, table 6.4", "bgs": "BGS World Mineral Statistics, borates", "eti_world": "Eti Maden, Boron in the world",
          "eti_turkey": "Eti Maden, Boron in Turkey", "eti_sr2024": "Eti Maden, 2024 Sustainability Report", "rio_ar2024": "Rio Tinto, Annual Report 2024",
          "rio_borates": "Rio Tinto, Borates", "ec_crm": "European Commission, Critical raw materials", "baci": "CEPII BACI V202601"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    uw, yb, wmd, bgs, eti, rio, us = (inputs[k] for k in ("usgs_world", "yearbook", "wmd", "bgs", "eti_maden", "rio_tinto", "salient_us"))
    t = r["trade"]
    bx, nat, bor = (t["groups"][k] for k in ("borax", "natural", "boric"))
    ws = r["wmd_shares"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    m26 = uw["mcs2026"]["rows"]
    wmd_i = wmd["years"].index(2024)
    prod_rows = []
    for c in USGS_ORDER:
        rec = m26[c]
        v24, v25 = rec["values"]
        wv = wmd["rows"].get(c, [None] * 5)[wmd_i]
        bv = bgs["rows_2024"].get(c)
        prod_rows.append(row(c, [rec["basis"], "withheld" if v24 is None else f"{v24:,}", "withheld" if v25 is None else f"{v25:,}",
                                 "not listed" if wv is None else kt(wv), "not listed" if bv is None else kt(bv),
                                 "not listed" if wv is None else pct_cell(ws["2024"][c]),
                                 f'{uw["mcs2026"]["reserves"][c]:,}' if c in uw["mcs2026"]["reserves"] else "not available"]))
    for c in ("Kazakhstan", "Iran"):
        prod_rows.append(row(c, ["not listed", "not listed", "not listed", kt(wmd["rows"][c][wmd_i]), kt(bgs["rows_2024"][c]),
                                 pct_cell(ws["2024"][c]) if wmd["rows"][c][wmd_i] else "0%", "not available"]))
    prod_rows.append(row("Total", ["", "not calculated", "not calculated", kt(wmd["total"][wmd_i]), kt(sum(bgs["rows_2024"].values())), "100%", "not calculated"]))

    history_rows = [row(c, [pct_cell(ws[str(y)][c]) for y in wmd["years"]]) for c in ("Turkey", "United States", "Bolivia", "Chile", "Peru", "China")]
    history_rows.append(row("Total, thousand tonnes", [kt(v) for v in wmd["total"]]))

    rec_rows = []
    labels = list(dict.fromkeys(list(r["turkey_records_kt"]["2023"]) + list(r["turkey_records_kt"]["2024"])))
    for lab in labels:
        cells = []
        for y in ("2023", "2024"):
            v = r["turkey_records_kt"][y].get(lab)
            cells.append("not in this edition" if v is None else f"{v:,.0f}")
        rec_rows.append(row(lab, cells))

    def g_row(key):
        g = t["groups"][key]
        tv, tw = g["top_value"], g["top_weight"]
        return row(f'{g["label"]} ({", ".join(g["codes"])})',
                   [f'{g["world_kusd"] / 1000:,.0f}', f'{g["world_tonnes"] / 1000:,.0f}',
                    f'{tv[0]["name"]} {pct(tv[0]["share"])}, {tv[1]["name"]} {pct(tv[1]["share"])}',
                    f'{tw[0]["name"]} {pct(tw[0]["share"])}, {tw[1]["name"]} {pct(tw[1]["share"])}',
                    f'{g["leader_by_value"]} {pct(g["base_exporters_value"][g["leader_by_value"]])}'])
    group_rows = [g_row(k) for k in ("borax", "boric", "natural", "other_borates", "perborates")]

    def m_cells(g, m):
        x = g["markets"][m]
        lead = g["leader_by_value"]
        other = "United States" if lead == "Turkey" else "Turkey"
        oth = None if m == other else x["named_value"].get(other, 0.0)
        return [f'{x["value_kusd"] / 1000:,.0f}', pct_cell(x["from_leader_value"]), pct_cell(x["from_leader_weight"]), pct_cell(oth),
                f'{x["largest_value"]} {pct(x["largest_value_share"])}']
    borax_rows = [row(m, m_cells(bx, m)) for m in MARKETS]
    natural_rows = [row(m, [f'{nat["markets"][m]["value_kusd"] / 1000:,.0f}', pct_cell(nat["markets"][m]["from_leader_value"]),
                            f'{nat["markets"][m]["largest_value"]} {pct(nat["markets"][m]["largest_value_share"])}']) for m in MARKETS]
    boric_rows = [row(m, [f'{bor["markets"][m]["value_kusd"] / 1000:,.0f}', pct_cell(bor["markets"][m]["from_leader_value"]),
                          pct_cell(bor["markets"][m]["named_value"].get("Turkey", 0.0)),
                          f'{bor["markets"][m]["largest_value"]} {pct(bor["markets"][m]["largest_value_share"])}']) for m in MARKETS]

    us_rows = []
    for lab, series in (("Imports, refined borax", us["imports"]["refined borax"]), ("Imports, boric acid", us["imports"]["boric acid"]),
                        ("Imports, colemanite", us["imports"]["colemanite"]), ("Imports, ulexite", us["imports"]["ulexite"]),
                        ("Exports, refined borax", us["exports"]["refined borax"]), ("Exports, boric acid", us["exports"]["boric acid"])):
        us_rows.append(row(lab + ", thousand tonnes", series))
    us_rows.append(row("Average unit value of imports, US$ per tonne", us["import_unit_value_usd_t"]))

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = item["exporters"][0]
        name = "Turkey" if top["iso"] == "TR" else ("United States" if top["iso"] == "US" else top["name"])
        title = "Natural borates and concentrates" if code == "252800" else "Boron oxides and boric acids"
        cells = (f"{title} ({code})", f'USD {item["world_usd"] / 1e6:,.0f} million', f'{name} · {top["share"]:.0%}', inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    bxv, bxw = bx["exporters_value"], bx["exporters_weight"]
    mb = bx["markets"]
    b2 = yb["b2o3_percent"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": t["year"], "base_year": t["base_year"], "value_year": tyear,
        "chart_markets": chart_markets(t), "chart_turkey": chart_turkey(r["turkey_records_kt"]),
        "prod_rows": "\n".join(prod_rows), "history_rows": "\n".join(history_rows), "records_rows": "\n".join(rec_rows),
        "group_rows": "\n".join(group_rows), "borax_rows": "\n".join(borax_rows), "natural_rows": "\n".join(natural_rows),
        "boric_rows": "\n".join(boric_rows), "us_rows": "\n".join(us_rows), "trade_rows": "\n".join(trade_rows),
        # output
        "tr24_usgs": f'{m26["Turkey"]["values"][0]:,}', "tr25_usgs": f'{m26["Turkey"]["values"][1]:,}', "tr24_mcs25": f'{uw["mcs2025"]["Turkey"][1]:,}',
        "tr23_mcs25": f'{uw["mcs2025"]["Turkey"][0]:,}', "tr23_mcs24": f'{uw["mcs2024"]["Turkey"][1]:,}',
        "w_tr": pct(ws["2024"]["Turkey"]), "w_us": pct(ws["2024"]["United States"]), "w_bo": pct(ws["2024"]["Bolivia"]), "w_pe": pct(ws["2024"]["Peru"]),
        "w_tr23": pct(ws["2023"]["Turkey"]), "w_tr21": pct(ws["2021"]["Turkey"]),
        "w_tr_t": f'{wmd["rows"]["Turkey"][wmd_i]:,}', "w_us_t": f'{wmd["rows"]["United States"][wmd_i]:,}', "w_cn_t": f'{wmd["rows"]["China"][wmd_i]:,}',
        "b_tr_t": f'{bgs["rows_2024"]["Turkey"]:,}', "b_us_t": f'{bgs["rows_2024"]["United States"]:,}', "b_tr": pct(r["bgs_shares_2024"]["Turkey"]),
        "b_cn_t": f'{bgs["rows_2024"]["China"]:,}', "usgs_cn24": m26["China"]["values"][0],
        "eti_prod": eti["sr2024"]["refined_products_produced_mt"], "eti_sales": eti["sr2024"]["sales_mt"], "eti_usd": eti["sr2024"]["sales_usd_bn"],
        "eti_mkt": pct(eti["sr2024"]["market_share"]), "eti_cap": pct(eti["sr2024"]["capacity_share"]),
        "rio24": rio["borates_kt_b2o3"]["2024"], "rio23": rio["borates_kt_b2o3"]["2023"], "rio_cap": f'{rio["refinery_capacity_t_b2o3"]:,}',
        "rio_res": rio["ore_reserves_mt_b2o3"],
        "b2_col": b2["colemanite"], "b2_ker": b2["kernite"], "b2_tin": b2["tincal"], "b2_ulx": b2["ulexite"], "b2_dat": b2["datolite"],
        # reserves
        "res_tr": f'{uw["mcs2026"]["reserves"]["Turkey"]:,}', "res_us": f'{uw["mcs2026"]["reserves"]["United States"]:,}',
        "res_ru": f'{uw["mcs2026"]["reserves"]["Russia"]:,}', "res_cl": f'{uw["mcs2026"]["reserves"]["Chile"]:,}',
        "res_cn": f'{uw["mcs2026"]["reserves"]["China"]:,}', "res_pe": f'{uw["mcs2026"]["reserves"]["Peru"]:,}',
        "res_tr23": f'{uw["mcs2023"]["reserves_turkey"]:,}', "eti_others": f'{eti["reserves_table"]["rows"]["Others"]:,}',
        "eti_total": f'{eti["reserves_table"]["total"]:,}', "eti_res": pct(r["eti_reserve_share_turkey"]),
        # trade
        "bx_val": f'{bx["world_kusd"] / 1000:,.0f}', "bor_val": f'{bor["world_kusd"] / 1000:,.0f}', "nat_val": f'{nat["world_kusd"] / 1000:,.0f}',
        "bx_t": f'{bx["world_tonnes"] / 1000:,.0f}', "nat_t": f'{nat["world_tonnes"] / 1000:,.0f}', "bor_t": f'{bor["world_tonnes"] / 1000:,.0f}',
        "bx_tr": pct(bxv["Turkey"]), "bx_us": pct(bxv["United States"]), "bx_trus": pct(bxv["Turkey"] + bxv["United States"]),
        "bx_tr_w": pct(bxw["Turkey"]), "bx_us_w": pct(bxw["United States"]), "bx_trus_w": pct(bxw["Turkey"] + bxw["United States"]),
        "bx_tr19": pct(bx["base_exporters_value"]["Turkey"]), "bx_us19": pct(bx["base_exporters_value"]["United States"]),
        "nat_tr": pct(nat["exporters_value"]["Turkey"]), "nat_bo": pct(nat["exporters_value"]["Bolivia"]), "nat_ar": pct(nat["exporters_value"]["Argentina"]),
        "nat_bo_w": pct(nat["exporters_weight"]["Bolivia"]), "nat_tr_w": pct(nat["exporters_weight"]["Turkey"]),
        "bor_us": pct(bor["exporters_value"]["United States"]), "bor_tr": pct(bor["exporters_value"]["Turkey"]), "bor_cl": pct(bor["exporters_value"]["Chile"]),
        "bor_ru": pct(bor["exporters_value"]["Russia"]),
        "hub_at": pct(nat["exporters_value"]["Austria"]), "hub_lu": pct(nat["exporters_value"]["Luxembourg"]), "hub_nl": pct(bxv["Netherlands"]),
        "cn_bx": pct(bx["importers_value"]["China"]), "cn_bor": pct(bor["importers_value"]["China"]), "cn_nat": pct(nat["importers_value"]["China"]),
        "uv_bx_tr": f'{bx["usd_per_t"]["Turkey"]:,.0f}', "uv_bx_us": f'{bx["usd_per_t"]["United States"]:,.0f}',
        "baci_us_bor": f'{bor["us_exports_t"] / 1000:,.0f}', "baci_us_bx": f'{bx["us_exports_t"] / 1000:,.0f}',
        "usgs_us_bor24": us["exports"]["boric acid"][3], "usgs_us_bx24": us["exports"]["refined borax"][3],
        # markets
        "mb_eu": pct(mb["European Union"]["from_leader_value"]), "mb_us": pct(mb["United States"]["from_leader_value"]),
        "mb_cn": pct(mb["China"]["from_leader_value"]), "mb_cn_us": pct(mb["China"]["named_value"]["United States"]),
        "mb_in": pct(mb["India"]["from_leader_value"]), "mb_in_us": pct(mb["India"]["named_value"]["United States"]),
        "mb_kr": pct(mb["South Korea"]["from_leader_value"]), "mb_kr_us": pct(mb["South Korea"]["named_value"]["United States"]),
        "mb_jp_us": pct(mb["Japan"]["named_value"]["United States"]), "mb_jp": pct(mb["Japan"]["from_leader_value"]),
        "mb_eu_us": pct(mb["European Union"]["named_value"]["United States"]),
        "mn_eu": pct(nat["markets"]["European Union"]["from_leader_value"]), "mn_jp": pct(nat["markets"]["Japan"]["from_leader_value"]),
        "mn_cn": pct(nat["markets"]["China"]["from_leader_value"]), "mn_in": pct(nat["markets"]["India"]["from_leader_value"]),
        "mn_kr": pct(nat["markets"]["South Korea"]["from_leader_value"]), "mn_us": pct(nat["markets"]["United States"]["from_leader_value"]),
        "mo_kr": pct(bor["markets"]["South Korea"]["from_leader_value"]), "mo_jp": pct(bor["markets"]["Japan"]["from_leader_value"]),
        "mo_eu": pct(bor["markets"]["European Union"]["from_leader_value"]), "mo_cn": pct(bor["markets"]["China"]["from_leader_value"]),
        "mo_in": pct(bor["markets"]["India"]["from_leader_value"]), "mo_cn_ru": pct(bor["markets"]["China"]["named_value"]["Russia"]),
        "mo_cn_cl": pct(bor["markets"]["China"]["named_value"]["Chile"]), "mo_cn_tr": pct(bor["markets"]["China"]["named_value"]["Turkey"]),
        "mo_eu_tr": pct(bor["markets"]["European Union"]["named_value"]["Turkey"]),
        # United States
        "us_imp_bx24": us["imports"]["refined borax"][3], "us_exp_bx24": us["exports"]["refined borax"][3], "us_exp_bor24": us["exports"]["boric acid"][3],
        "us_imp_bor24": us["imports"]["boric acid"][3],
        "is_tr": pct(us["import_sources_2021_24"]["Turkey"]), "is_bo": pct(us["import_sources_2021_24"]["Bolivia"]),
        "uv21": unit(us, 0), "uv23": unit(us, 2), "uv25": unit(us, 4), "uv_rise": pct(r["us_import_unit_value_change"]["2021_2023"]),
        "uv_fall": pct(-r["us_import_unit_value_change"]["2023_2025"]), "emp25": f'{us["employment"][4]:,}',
        # uses and projects
        "u_glass": pct(inputs["uses_2019"]["glass"]), "u_agri": pct(inputs["uses_2019"]["agriculture"]), "u_cer": pct(inputs["uses_2019"]["ceramics"]),
        "u_det": pct(inputs["uses_2019"]["detergents and soaps"]),
        "jadar": f'{inputs["projects"]["jadar_boric_acid_t_per_year"]:,}', "nevada": f'{inputs["projects"]["nevada_boric_acid_t_per_year"]:,}',
        "granular": f'{inputs["projects"]["turkey_granular_capacity_t"]:,}',
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def unit(us, i):
    return f'{us["import_unit_value_usd_t"][i]:,}'


MINE_WORD = re.compile(r"\bmin(e|es|ed|ing)\b", re.I)


def page_checks(page):
    """No unfilled field; none of the words or dashes the house style excludes outside quotations; and every sentence that
    holds a percentage and a mining word gives Turkey's 2024 share of the atlas's store (45%) and nothing else, because a
    site check reads such a sentence as the top miner's share."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("boron page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    own = re.sub(r"“[^”]*”", " ", body)          # the page's own words, quotations removed
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "the world’s", "—", "–", "chokepoint", "duopoly"):
        if word in own.lower():
            raise SystemExit(f"boron page uses a word or dash the house style excludes: {word}")
    for sent in re.split(r"(?<=[.;!?])\s", body):
        if "%" not in sent or not MINE_WORD.search(sent):
            continue
        shares = re.findall(r"(\d{1,3}(?:\.\d+)?)\s?%", sent)
        named = [c for c in COUNTRY_WORDS if re.search(r"\b" + re.escape(c) + r"\b", sent)]
        if named and (set(shares) != {"45"} or not ({"Turkey", "Türkiye"} & set(named))):
            raise SystemExit("boron page has a sentence with a country, a share and a mining word that is not Türkiye's 45%: " + sent[:240])


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    page = render(inputs, results)
    page_checks(page)
    t = results["trade"]
    bx = t["groups"]["borax"]
    w = results["wmd_shares"]["2024"]
    data = {
        "title": "Boron chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Glass, fibreglass, ceramics and fertiliser (borates)", "stage": "Borate mining and refining", "mechanism": "geological",
            "physics": ("Economic borate deposits are tied to volcanic activity and arid climates (USGS): the Mojave Desert, the Alpide belt through "
                        "Turkey, and the Andes. Countries report output as different products (refined borates, ulexite, crude ore, boric oxide "
                        "equivalent) and USGS withholds US output, so no world total exists in one unit; boron is sold on its B2O3 content"),
            "holder": "Turkey (state producer Eti Maden) and the United States",
            "share": (f'Türkiye {pct(w["Turkey"])} and the United States {pct(w["United States"])} of the boron mineral tonnage World Mining Data lists for 2024 '
                      f'(tonnes of product on national bases; the US row is an estimate); Turkey {pct(bx["exporters_value"]["Turkey"])} and the United States '
                      f'{pct(bx["exporters_value"]["United States"])} of {t["year"]} refined borax exports by value (BACI, HS 2840.11 and 2840.19)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../magnet-chain/magnet-chain", "label": "Rare-earth magnet chain"},
                    {"href": "../phosphate-food-chain/phosphate-food-chain", "label": "Phosphate / food chain"},
                    {"href": "../lithium-chain/lithium-chain", "label": "Lithium chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote boron_chain.json and boron-chain.html: Türkiye %s of 2024 boron mineral tonnage (World Mining Data); refined borax %d: Turkey %s, United States %s by value"
          % (pct(w["Turkey"]), t["year"], pct(bx["exporters_value"]["Turkey"]), pct(bx["exporters_value"]["United States"])))


if __name__ == "__main__":
    build()
