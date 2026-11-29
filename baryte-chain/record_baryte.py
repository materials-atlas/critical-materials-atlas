"""Build the static baryte study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, World Mining Data, BGS, Indian Bureau of Mines, European Commission and US
Federal Register figures and quotations, transcribed and checked on 29 Nov 2026), article.html.in,
out/baryte_exposure.json (baryte trade by weight and value and each market's suppliers, written by
extract_exposure.py), out/baryte_trade.json (trade by value, written earlier by extract_baci.py and not rewritten)
and, for one consistency check, ../out/mined_shares.json. No network access. Run from the repository root:
    python baryte-chain/record_baryte.py
"""
from __future__ import annotations

from html import escape, unescape
import json
from pathlib import Path
import re
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "baryte_exposure.json"
TRADE = HERE / "out" / "baryte_trade.json"
MINED = HERE.parent / "out" / "mined_shares.json"
OUT = HERE / "out" / "baryte_chain.json"
ARTICLE = HERE / "baryte-chain.html"

TITLE = ("India's 32% of 2024 baryte output is a USGS estimate; the United States buys mostly from India, "
         "the EU from Morocco and China, and Japan and South Korea from China")
DECK = ("USGS puts India at 32% of 2024 baryte output outside the United States, but India's Bureau of Mines has not collected "
        "national figures since baryte became a minor mineral in 2015, and World Mining Data and BGS put China first with Laos "
        "close behind India. Trade in natural barium sulphate (HS 251110) is counted in one unit: in 2024 India shipped 29% of "
        "world exports by weight, the United States bought 34% of its imports from India, the EU 46% from Morocco, and Japan "
        "and South Korea over 95% from China, all by weight.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
OUTPUT_ORDER = ("India", "China", "Laos", "Morocco", "Kazakhstan", "Mexico", "Iran", "Turkey", "Russia", "Pakistan", "United States")
EXPORTERS = ("India", "China", "Morocco", "Laos", "Turkey", "Mexico", "Vietnam", "Kazakhstan", "Netherlands")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
COUNTRY_WORDS = ("India", "China", "Morocco", "Laos", "Kazakhstan", "Mexico", "Iran", "Turkey", "Türkiye", "Russia", "Pakistan",
                 "United States", "Saudi Arabia", "Vietnam", "Thailand", "Netherlands", "Japan", "South Korea", "EU", "Bulgaria",
                 "Germany", "Slovakia", "Canada", "Norway", "Argentina")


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
    uw, yb, wmd, bgs, ibm, ec, us = (inputs[k] for k in ("usgs_world", "yearbook", "wmd", "bgs", "ibm", "ec", "salient_us"))

    # USGS 2026: each country's 2024 figure over the published, rounded world total, which excludes the United States
    m26 = uw["mcs2026"]
    tot24, tot25 = m26["world_total_rounded"]
    listed24 = sum(r["values"][0] for c, r in m26["rows"].items() if r["values"][0] is not None)
    listed25 = sum(r["values"][1] for c, r in m26["rows"].items() if r["values"][1] is not None)
    if abs(listed24 - tot24) / tot24 > 0.01 or abs(listed25 - tot25) / tot25 > 0.01:
        raise SystemExit("baryte: the USGS 2026 country rows no longer add to the rounded world totals")
    usgs = {c: r["values"][0] / tot24 for c, r in m26["rows"].items() if r["values"][0] is not None and c != "Other countries"}
    usgs25 = {c: r["values"][1] / tot25 for c, r in m26["rows"].items() if r["values"][1] is not None and c != "Other countries"}
    m25 = uw["mcs2025"]
    revisions = {c: {"mcs2025": v[1], "mcs2026": m26["rows"][c]["values"][0]} for c, v in m25["rows"].items()}
    revisions["World total"] = {"mcs2025": m25["world_total_rounded"][1], "mcs2026": tot24}

    store = load(MINED)["materials"]["baryte"]
    store_top = store["mined"][0]

    # World Mining Data and BGS: each country's 2024 tonnes over the table's own total (both include the United States)
    wi = wmd["years"].index(2024)
    if abs(sum(v[wi] for v in wmd["rows"].values()) - wmd["total"][wi]) > 1:
        raise SystemExit("baryte: World Mining Data rows for 2024 do not add to its total")
    wmd_sh = {c: v[wi] / wmd["total"][wi] for c, v in wmd["rows"].items()}
    bgs_total = sum(bgs["rows_2024"].values())
    bgs_sh = {c: v / bgs_total for c, v in bgs["rows_2024"].items()}
    india_t = {"USGS": m26["rows"]["India"]["values"][0] * 1000, "World Mining Data": wmd["rows"]["India"][wi], "BGS": bgs["rows_2024"]["India"]}
    laos_t = {"USGS": m26["rows"]["Laos"]["values"][0] * 1000, "World Mining Data": wmd["rows"]["Laos"][wi], "BGS": bgs["rows_2024"]["Laos"]}
    rank = {"USGS": sorted(usgs, key=usgs.get, reverse=True)[:3], "World Mining Data": sorted(wmd_sh, key=wmd_sh.get, reverse=True)[:3],
            "BGS": sorted(bgs_sh, key=bgs_sh.get, reverse=True)[:3]}

    # US records: crude and ground (USGS yearbook table 6, 2023)
    ui = yb["us_imports_2023"]
    us_records = {"crude_share_general": ui["general"]["crude"]["total"] / ui["general"]["grand_total"],
                  "ground_share_consumption": ui["for_consumption"]["ground"]["total"] / ui["for_consumption"]["grand_total"],
                  "india_share_general": ui["general"]["crude"]["India"] / ui["general"]["grand_total"]}

    # trade
    ex = load(EXPOSURE)
    ty, by = "2024", "2019"
    now, then = ex["by_year"][ty]["baryte"], ex["by_year"][by]["baryte"]
    w, w19 = now["world"], then["world"]
    ev, ew, ew19, ev19 = w["by_value"]["named"], w["by_weight_screened"]["named"], w19["by_weight_screened"]["named"], w19["by_value"]["named"]
    leader = w["by_weight_screened"]["top"][0]["name"]
    markets = {}
    for m in MARKETS:
        rec = now["markets"][m]
        own = m == leader
        markets[m] = {"tonnes": rec["by_weight"]["total"], "value_kusd": rec["by_value"]["total"],
                      "from_leader_weight": None if own else rec["by_weight"]["named"].get(leader, 0.0),
                      "from_leader_value": None if own else rec["by_value"]["named"].get(leader, 0.0),
                      "named_weight": {c: rec["by_weight"]["named"].get(c, 0.0) for c in ("India", "China", "Morocco", "Laos", "Mexico", "Turkey", "Vietnam")},
                      "named_value": {c: rec["by_value"]["named"].get(c, 0.0) for c in ("India", "China", "Morocco", "Laos", "Mexico", "Turkey")},
                      "top_weight": rec["by_weight"]["top"][:2], "top_value": rec["by_value"]["top"][:2]}
    exports_t = ex["series"][ty]["baryte"]["exporters_t_screened"]
    exp_over_out = {c: {"exports_t": exports_t[c],
                        "usgs": exports_t[c] / (m26["rows"][c]["values"][0] * 1000),
                        "wmd": exports_t[c] / wmd["rows"][c][wi], "bgs": exports_t[c] / bgs["rows_2024"][c]}
                    for c in ("India", "China", "Morocco", "Laos")}
    series = {y: {"world_t": s["baryte"]["world_tonnes_screened"], "world_kusd": s["baryte"]["world_kusd"],
                  "china_t": s["baryte"]["exporters_t_screened"]["China"], "india_t": s["baryte"]["exporters_t_screened"]["India"],
                  "laos_t": s["baryte"]["exporters_t_screened"]["Laos"], "us_imports_t": s["baryte"]["us_imports_t"]}
              for y, s in ex["series"].items()}
    trade = {"year": int(ty), "base_year": int(by), "leader_by_weight": leader, "leader_by_value": w["by_value"]["top"][0]["name"],
             "world_kusd": w["by_value"]["total"], "world_t": w["by_weight"]["total"], "world_t_screened": w["by_weight_screened"]["total"],
             "world_kusd_base": w19["by_value"]["total"], "world_t_screened_base": w19["by_weight_screened"]["total"],
             "screen": w["screen"], "exporters_value": ev, "exporters_weight": ew, "exporters_value_base": ev19, "exporters_weight_base": ew19,
             "importers_weight": now["importers"]["by_weight_screened"]["named"], "importers_value": now["importers"]["by_value"]["named"],
             "importers_top_weight": now["importers"]["by_weight_screened"]["top"][:3],
             "usd_per_t": w["usd_per_t"], "usd_per_t_all": w["usd_per_t_all"], "markets": markets,
             "destinations": {c: now["destinations"][c] for c in ("India", "China", "Morocco", "Laos", "Netherlands")},
             "exports_over_output": exp_over_out, "series": series,
             "witherite_kusd": ex["by_year"][ty]["witherite"]["world"]["by_value"]["total"],
             "precipitated_kusd": ex["by_year"][ty]["precipitated"]["world"]["by_value"]["total"],
             "precipitated_top": ex["by_year"][ty]["precipitated"]["world"]["by_value"]["top"][:3]}
    mk = markets
    s = series
    sal = us

    checks = [
        (store_top["c"] == "IN" and store_top["v"] == 32 and store["source"] == "USGS Mineral Commodity Summaries"
         and store["detail"] == {"edition": 2026, "year": 2024} and round(100 * usgs["India"]) == 32,
         "India's 2024 share no longer reads 32%, or differs from out/mined_shares.json (USGS MCS 2026, 2024)"),
        (sorted(usgs, key=usgs.get, reverse=True)[:3] == ["India", "China", "Morocco"] and round(100 * usgs["China"]) == 26
         and round(100 * usgs["Morocco"]) == 12 and round(100 * usgs["Laos"]) == 3, "the USGS 2024 order or shares (India, China 26%, Morocco 12%, Laos 3%) changed"),
        (round(100 * usgs25["India"]) == 34, "India's 2025 USGS share is no longer 34%"),
        (rank["World Mining Data"] == ["China", "India", "Laos"] and rank["BGS"] == ["China", "India", "Laos"],
         "World Mining Data or BGS no longer rank China, India, Laos"),
        (round(100 * wmd_sh["China"]) == 22 and round(100 * wmd_sh["India"]) == 19 and round(100 * wmd_sh["Laos"]) == 16
         and round(100 * bgs_sh["China"]) == 24 and round(100 * bgs_sh["India"]) == 17 and round(100 * bgs_sh["Laos"]) == 17,
         "World Mining Data or BGS 2024 shares changed"),
        (min(india_t.values()) == 1500000 and max(india_t.values()) == 2600000, "India's 2024 figures no longer range from 1.5 to 2.6 million tonnes"),
        (round(laos_t["World Mining Data"] / laos_t["USGS"]) == 6, "Laos's World Mining Data figure is no longer about six times the USGS figure"),
        (all(yb["rows"]["India"]["estimated"]) and all(yb["rows"]["China"]["estimated"]), "the yearbook no longer marks every India and China figure as estimated"),
        (wmd["data_source_2024"]["India"] == "e" and "India" in bgs["estimates_2024"], "World Mining Data or BGS no longer mark India as an estimate"),
        (revisions["Laos"] == {"mcs2025": 300, "mcs2026": 250} and revisions["Mexico"] == {"mcs2025": 330, "mcs2026": 244}
         and revisions["India"]["mcs2025"] == revisions["India"]["mcs2026"] == 2600, "the 2025 to 2026 USGS revisions changed"),
        (round(ibm["reserves_2015_t"] / 1e6) == uw["mcs2026"]["reserves"]["India"] / 1000, "USGS India reserves no longer equal IBM's 2015 reserves"),
        (ibm["andhra_pradesh"]["2021-22"] is None and ibm["andhra_pradesh"]["2019-20"] > yb["rows"]["India"]["values"][0],
         "the Andhra Pradesh figures no longer stop at 2020-21 or no longer exceed the USGS 2019 estimate"),
        (round(100 * us_records["crude_share_general"]) == 87 and round(100 * us_records["ground_share_consumption"]) == 58
         and round(100 * us_records["india_share_general"]) == 48, "the 2023 US crude and ground import shares changed"),
        (leader == "India" and round(100 * ew["India"]) == 29 and round(100 * ew["Morocco"]) == 16 and round(100 * ew["Laos"]) == 14
         and round(100 * ew["China"]) == 13, "2024 exports by weight no longer read India 29%, Morocco 16%, Laos 14%, China 13%"),
        (round(100 * ev["India"]) == 18 and round(100 * ev["China"]) == 18 and round(100 * ev["Morocco"]) == 15 and round(100 * ev["Laos"]) == 11,
         "2024 exports by value no longer read India 18%, China 18%, Morocco 15%, Laos 11%"),
        (round(100 * ew19["India"]) == 31 and round(100 * ew19["China"]) == 17 and round(100 * ew19["Laos"]) == 7
         and round(100 * ev19["China"]) == 22 and round(100 * ev19["India"]) == 21, "the 2019 export shares changed"),
        (w["screen"]["largest"][0]["exporter"] == "United States" and w["screen"]["largest"][0]["importer"] == "Canada"
         and round(100 * w["screen"]["tonnes_share_left_out"]) == 13 and w["screen"]["value_share_left_out"] < 0.01,
         "the weight screen no longer removes the US to Canada flow (13% of tonnes, under 1% of value)"),
        (round(100 * trade["importers_weight"]["United States"]) == 32 and round(100 * trade["importers_weight"]["Saudi Arabia"]) == 17
         and [x["name"] for x in trade["importers_top_weight"][:2]] == ["United States", "Saudi Arabia"], "the two largest importers by weight changed"),
        (round(100 * mk["United States"]["from_leader_weight"]) == 34 and round(100 * mk["United States"]["named_weight"]["Morocco"]) == 17
         and round(100 * mk["United States"]["named_weight"]["China"]) == 16 and round(100 * mk["United States"]["named_weight"]["Mexico"]) == 13
         and round(100 * mk["United States"]["named_weight"]["Vietnam"]) == 8 and round(100 * mk["United States"]["from_leader_value"]) == 23,
         "the US suppliers changed"),
        (round(100 * mk["European Union"]["named_weight"]["Morocco"]) == 46 and round(100 * mk["European Union"]["named_weight"]["China"]) == 40
         and round(100 * mk["European Union"]["named_weight"]["Turkey"]) == 10 and round(100 * mk["European Union"]["named_value"]["China"]) == 56
         and mk["European Union"]["from_leader_weight"] < 0.005, "the EU suppliers changed"),
        (round(100 * mk["Japan"]["named_weight"]["China"]) == 97 and round(100 * mk["South Korea"]["named_weight"]["China"]) == 95
         and round(100 * mk["South Korea"]["from_leader_weight"]) == 4 and mk["Japan"]["from_leader_weight"] < 0.005, "the Japanese or Korean suppliers changed"),
        (mk["India"]["from_leader_weight"] is None and round(100 * mk["India"]["named_weight"]["China"]) == 70
         and round(100 * mk["China"]["named_weight"]["Laos"]) == 80, "the Indian or Chinese suppliers changed"),
        (round(100 * exp_over_out["India"]["usgs"]) == 69 and exp_over_out["India"]["bgs"] > 1 and exp_over_out["Morocco"]["usgs"] > 1
         and round(exp_over_out["Laos"]["usgs"], 1) == 3.4 and round(100 * exp_over_out["Laos"]["wmd"]) == 57 and round(100 * exp_over_out["China"]["usgs"]) == 39,
         "exports over output no longer read as printed"),
        (s["2017"]["china_t"] > 2 * s["2024"]["china_t"] and s["2017"]["laos_t"] * 10 < s["2024"]["laos_t"], "China's or Laos's export series changed direction"),
        (m26["rows"]["China"]["values"][0] * 1000 == wmd["rows"]["China"][wi] == bgs["rows_2024"]["China"] == 2100000, "the three records no longer agree on China's 2,100 thousand tonnes"),
        (wmd["data_source_2024"]["China"] == "r" and "China" in bgs["estimates_2024"], "China's 2024 figure is no longer reported in World Mining Data and estimated in BGS"),
        (bgs["rows_2024"]["Laos"] == wmd["rows"]["Laos"][wi] and bgs["rows_2024"]["Morocco"] == wmd["rows"]["Morocco"][wi], "BGS and World Mining Data no longer print the same Laos and Morocco figures"),
        (abs(s["2024"]["us_imports_t"] / 1000 / sal["imports_general"][3] - 1) < 0.15 and s["2024"]["us_imports_t"] / 1000 > sal["imports_for_consumption"][3],
         "BACI and USGS no longer agree within 15% on US imports in 2024"),
        (trade["usd_per_t"]["India"] < trade["usd_per_t"]["Morocco"] < trade["usd_per_t"]["China"], "the order of unit values changed"),
        (trade["witherite_kusd"] < 5000, "witherite trade is no longer under US$5 million"),
        (round(100 * mk["United States"]["tonnes"] / 1000 / sal["imports_general"][3]) == 111, "the BACI over USGS US import ratio changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("baryte page text no longer matches the data: " + message)
    return {"usgs_shares_2024": usgs, "usgs_shares_2025": usgs25, "usgs_listed_sum_2024": listed24, "usgs_revisions_2024": revisions,
            "store_check": {"source": store["source"], "detail": store["detail"], "top": store_top},
            "wmd_shares_2024": wmd_sh, "bgs_shares_2024": bgs_sh, "bgs_listed_total_2024": bgs_total, "india_2024_t": india_t, "laos_2024_t": laos_t,
            "rank_2024": rank, "us_import_records_2023": us_records, "trade": trade}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_output(r):
    """Each country's 2024 share of baryte output in three records (USGS navy, World Mining Data teal, BGS amber)."""
    left, plot, h = 96, 360, 11
    body, y = [], 4
    recs = (("USGS", NAVY, r["usgs_shares_2024"]), ("World Mining Data", TEAL, r["wmd_shares_2024"]), ("BGS", AMBER, r["bgs_shares_2024"]))
    for c in ("India", "China", "Laos", "Morocco", "Kazakhstan", "Mexico"):
        body.append(f'<text x="{left - 8}" y="{y + 19}" fill="{INK}" text-anchor="end">{escape(c)}</text>')
        for name, fill, sh in recs:
            v = sh[c]
            wd = v / 0.36 * plot
            body.append(bar(left, y, wd, h, fill, f"{c}: {v:.0%} of 2024 baryte output in the {name} table"))
            body.append(f'<text x="{left + max(wd, 1) + 6:.1f}" y="{y + 9.5}" fill="{INK}">{v:.0%}</text>')
            y += h + 2
        y += 9
    lx = left
    legend = []
    for name, fill, _ in recs:
        legend.append(f'<rect x="{lx}" y="{y}" width="10" height="10" fill="{fill}"/><text x="{lx + 15}" y="{y + 9}" fill="{INK}">{escape(name)}</text>')
        lx += 30 + 7.2 * len(name)
    return (f'<svg viewBox="0 0 520 {y + 16}" role="img" aria-label="Share of 2024 baryte output in three records, six countries" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "".join(legend) + "</svg>")


def chart_markets(t):
    """Share of each market's baryte imports by weight from India (navy), China (teal) and Morocco (amber)."""
    left, plot, h = 118, 300, 10
    body, y = [], 4
    sup = (("India", NAVY), ("China", TEAL), ("Morocco", AMBER))
    for m in MARKETS:
        rec = t["markets"][m]
        body.append(f'<text x="{left - 8}" y="{y + 17}" fill="{INK}" text-anchor="end">{escape(m)}</text>')
        for name, fill in sup:
            if m == name:
                body.append(f'<text x="{left + 6}" y="{y + 9}" fill="{INK}">own exporter</text>')
            else:
                v = rec["named_weight"][name]
                wd = max(v * plot, 1.0)
                body.append(bar(left, y, wd, h, fill, f"{m}: {v:.0%} of its baryte imports by weight came from {name} in {t['year']}"))
                body.append(f'<text x="{left + wd + 6:.1f}" y="{y + 9}" fill="{INK}">{pct_cell(v)}</text>')
            y += h + 2
        y += 10
    lx = left
    legend = []
    for name, fill in sup:
        legend.append(f'<rect x="{lx}" y="{y}" width="10" height="10" fill="{fill}"/><text x="{lx + 15}" y="{y + 9}" fill="{INK}">from {escape(name)}</text>')
        lx += 100
    return (f'<svg viewBox="0 0 520 {y + 16}" role="img" aria-label="Share of baryte imports by weight from India, China and Morocco, by market, {t["year"]}" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "".join(legend) + "</svg>")


LABELS = {"mcs2026": "USGS, barite, 2026 edition", "mcs2025": "USGS, barite, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, barite",
          "myb2023": "USGS Minerals Yearbook 2023, barite tables", "wmd": "World Mining Data 2026, table 6.4", "bgs": "BGS World Mineral Statistics, barytes",
          "ibm2022": "Indian Bureau of Mines, Indian Minerals Yearbook 2022, barytes", "ibm2021": "Indian Bureau of Mines, Indian Minerals Yearbook 2021, barytes",
          "ec_study": "European Commission, Study on the Critical Raw Materials for the EU 2023", "ec_crm": "European Commission, Critical raw materials",
          "us_list": "Final 2025 List of Critical Minerals", "baci": "CEPII BACI V202601"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    uw, yb, wmd, bgs, ibm, ec, us = (inputs[k] for k in ("usgs_world", "yearbook", "wmd", "bgs", "ibm", "ec", "salient_us"))
    t = r["trade"]
    m26 = uw["mcs2026"]
    wi = wmd["years"].index(2024)
    us_sh, w_sh, b_sh = r["usgs_shares_2024"], r["wmd_shares_2024"], r["bgs_shares_2024"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    prod_rows = []
    for c in OUTPUT_ORDER:
        rec = m26["rows"][c]
        v24, v25 = rec["values"]
        if c == "United States":
            u24, u25, us24 = "withheld", "withheld", "not included"
        else:
            u24 = f"{v24:,}" + (" (reported)" if rec.get("reported_2024") else "")
            u25, us24 = f"{v25:,}", pct_cell(us_sh[c])
        prod_rows.append(row(c, [u24, u25, us24, kt(wmd["rows"][c][wi]), pct_cell(w_sh[c]), kt(bgs["rows_2024"][c]), pct_cell(b_sh[c])]))
    prod_rows.append(row("Total", [f'{m26["world_total_rounded"][0]:,} (excludes the United States)', f'{m26["world_total_rounded"][1]:,}', "100%",
                                   kt(wmd["total"][wi]), "100%", kt(r["bgs_listed_total_2024"]), "100%"]))

    yb_rows = []
    for c in ("India", "China", "Morocco", "Kazakhstan", "Laos", "Mexico"):
        rec = yb["rows"][c]
        yb_rows.append(row(c, [f"{v / 1000:,.0f}" + (" e" if e else "") for v, e in zip(rec["values"], rec["estimated"])]))
    yb_rows.append(row("World total (excludes the United States)", [f"{v / 1000:,.0f}" for v in yb["world_total"]]))

    rev_rows = [row(c, [f'{v["mcs2025"]:,}', f'{v["mcs2026"]:,}']) for c, v in r["usgs_revisions_2024"].items() if v["mcs2025"] != v["mcs2026"] or c == "India"]

    ev, ew, ev19, ew19 = t["exporters_value"], t["exporters_weight"], t["exporters_value_base"], t["exporters_weight_base"]
    exp_rows = [row(c, [pct_cell(ew19[c]), pct_cell(ew[c]), pct_cell(ev19[c]), pct_cell(ev[c]), f'{t["usd_per_t"][c]:,.0f}']) for c in EXPORTERS]
    exp_rows.append(row("World", [f'{t["world_t_screened_base"] / 1e6:,.2f} Mt', f'{t["world_t_screened"] / 1e6:,.2f} Mt',
                                  f'US$ {t["world_kusd_base"] / 1000:,.0f} million', f'US$ {t["world_kusd"] / 1000:,.0f} million', f'{t["usd_per_t_all"]:,.0f}']))

    eo = t["exports_over_output"]
    eo_rows = [row(c, [kt(eo[c]["exports_t"]), pct(eo[c]["usgs"]), pct(eo[c]["wmd"]), pct(eo[c]["bgs"])]) for c in ("India", "China", "Morocco", "Laos")]

    def top2(lst):
        return ", ".join(f'{x["name"]} {pct(x["share"])}' for x in lst)
    mk_rows = []
    for m in MARKETS:
        x = t["markets"][m]
        mk_rows.append(row(m, [kt(x["tonnes"]), f'{x["value_kusd"] / 1000:,.0f}', pct_cell(x["from_leader_weight"]), pct_cell(x["from_leader_value"]),
                               top2(x["top_weight"])]))

    us_rows = []
    for lab, key in (("Ground and crushed, sold or used by processors", "ground_and_crushed"), ("Imports for consumption", "imports_for_consumption"),
                     ("General imports", "imports_general"), ("Exports", "exports")):
        us_rows.append(row(lab + ", thousand tonnes", [f"{v:,}" for v in us[key]]))
    us_rows.append(row("Average unit value, ground, ex-works, US$ per tonne", us["unit_value_ground_usd_t"]))
    us_rows.append(row("Employment, mine and mill", us["employment"]))

    ui = yb["us_imports_2023"]
    crude_rows = [row("General imports", [kt(ui["general"]["crude"]["total"]), kt(ui["general"]["ground"]["total"]), kt(ui["general"]["other_sulfates_total"]), kt(ui["general"]["grand_total"])]),
                  row("Imports for consumption", [kt(ui["for_consumption"]["crude"]["total"]), kt(ui["for_consumption"]["ground"]["total"]),
                                                  kt(ui["for_consumption"]["other_sulfates_total"]), kt(ui["for_consumption"]["grand_total"])])]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code in tr["codes"]:
        item = tr["years_data"][str(tyear)][code]
        top = item["exporters"][0]
        title = "Natural barium sulphate, baryte" if code == "251110" else "Natural barium carbonate, witherite"
        cells = (f"{title} ({code})", f'USD {item["world_usd"] / 1e6:,.1f} million' if item["world_usd"] < 1e7 else f'USD {item["world_usd"] / 1e6:,.0f} million',
                 f'{top["name"]} · {top["share"]:.0%}', inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    mk = t["markets"]
    sc = t["screen"]["largest"][0]
    ser = t["series"]
    ap = ibm["andhra_pradesh"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": t["year"], "base_year": t["base_year"], "value_year": tyear,
        "chart_output": chart_output(r), "chart_markets": chart_markets(t),
        "prod_rows": "\n".join(prod_rows), "yb_rows": "\n".join(yb_rows), "rev_rows": "\n".join(rev_rows), "exp_rows": "\n".join(exp_rows),
        "eo_rows": "\n".join(eo_rows), "mk_rows": "\n".join(mk_rows), "us_rows": "\n".join(us_rows), "crude_rows": "\n".join(crude_rows),
        "trade_rows": "\n".join(trade_rows),
        # output
        "u_in": pct(us_sh["India"]), "u_cn": pct(us_sh["China"]), "u_ma": pct(us_sh["Morocco"]), "u_la": pct(us_sh["Laos"]), "u_kz": pct(us_sh["Kazakhstan"]),
        "u_in25": pct(r["usgs_shares_2025"]["India"]),
        "u_in_t": f'{m26["rows"]["India"]["values"][0]:,}', "u_cn_t": f'{m26["rows"]["China"]["values"][0]:,}', "u_la_t": f'{m26["rows"]["Laos"]["values"][0]:,}',
        "u_ma_t": f'{m26["rows"]["Morocco"]["values"][0]:,}', "u_tot": f'{m26["world_total_rounded"][0]:,}', "u_tot25": f'{m26["world_total_rounded"][1]:,}',
        "u_in25_t": f'{m26["rows"]["India"]["values"][1]:,}',
        "w_cn": pct(w_sh["China"]), "w_in": pct(w_sh["India"]), "w_la": pct(w_sh["Laos"]), "w_us": pct(w_sh["United States"]),
        "w_in_t": f'{wmd["rows"]["India"][wi]:,}', "w_la_t": f'{wmd["rows"]["Laos"][wi]:,}', "w_us_t": f'{wmd["rows"]["United States"][wi]:,}',
        "w_tot": f'{wmd["total"][wi]:,}',
        "b_cn": pct(b_sh["China"]), "b_in": pct(b_sh["India"]), "b_la": pct(b_sh["Laos"]), "b_in_t": f'{bgs["rows_2024"]["India"]:,}',
        "b_la_t": f'{bgs["rows_2024"]["Laos"]:,}', "b_us_t": f'{bgs["rows_2024"]["United States"]:,}',
        "la_ratio": f'{r["laos_2024_t"]["World Mining Data"] / r["laos_2024_t"]["USGS"]:.0f}',
        "ap1819": f'{ap["2018-19"]:,}', "ap1920": f'{ap["2019-20"]:,}', "ap2021": f'{ap["2020-21"]:,}',
        "yb_in19": f'{yb["rows"]["India"]["values"][0]:,}', "yb_in20": f'{yb["rows"]["India"]["values"][1]:,}',
        "ibm_res": f'{ibm["reserves_2015_t"]:,}', "ibm_resources": f'{ibm["resources_2015_t"]:,}', "usgs_res_in": f'{m26["reserves"]["India"]:,}',
        "res_cn": f'{m26["reserves"]["China"]:,}', "res_ir": f'{m26["reserves"]["Iran"]:,}', "res_kz": f'{m26["reserves"]["Kazakhstan"]:,}',
        "res_tr": f'{m26["reserves"]["Turkey"]:,}', "res_ru": f'{m26["reserves"]["Russia"]:,}',
        "ec_cn": f'{ec["global_supply_annex"]["China"]}%', "ec_in": f'{ec["global_supply_annex"]["India"]}%', "ec_ma": f'{ec["global_supply_annex"]["Morocco"]}%',
        "ec_t5": f'{ec["global_supply_table5_china"]}%', "ec_eu_cn": f'{ec["eu_sourcing_annex"]["China"]}%', "ec_eu_ma": f'{ec["eu_sourcing_annex"]["Morocco"]}%',
        "ec_eu_bg": f'{ec["eu_sourcing_annex"]["Bulgaria"]}%', "ec_eu_de": f'{ec["eu_sourcing_annex"]["Germany"]}%', "ec_t6": f'{ec["eu_sourcing_table6_china"]}%',
        "ec_ir": f'{ec["import_reliance"]}%', "ec_fill": f'{ec["applications"]["Filler in rubbers, plastics, paints and paper"]}%',
        "ec_drill": f'{ec["applications"]["Weighting agent in oil and gas well drilling fluids"]}%', "ec_chem": f'{ec["applications"]["Chemical industry"]}%',
        "ec_rad": f'{ec["applications"]["Radioactive radiation absorber"]}%',
        # trade
        "x_in_w": pct(ew["India"]), "x_ma_w": pct(ew["Morocco"]), "x_la_w": pct(ew["Laos"]), "x_cn_w": pct(ew["China"]),
        "x_in_v": pct(ev["India"]), "x_cn_v": pct(ev["China"]), "x_ma_v": pct(ev["Morocco"]), "x_la_v": pct(ev["Laos"]), "x_nl_v": pct(ev["Netherlands"]),
        "x_in_w19": pct(ew19["India"]), "x_cn_w19": pct(ew19["China"]), "x_la_w19": pct(ew19["Laos"]), "x_cn_v19": pct(ev19["China"]), "x_in_v19": pct(ev19["India"]),
        "x_val": f'{t["world_kusd"] / 1000:,.0f}', "x_t": f'{t["world_t_screened"] / 1e6:,.1f}', "x_t_all": f'{t["world_t"] / 1e6:,.1f}',
        "sc_t": f'{sc["tonnes"]:,.0f}', "sc_usd": f'{sc["kusd"] / 1000:,.1f}', "sc_uv": f'{sc["usd_per_t"]:,.0f}',
        "sc_tshare": pct(t["screen"]["tonnes_share_left_out"]),
        "i_us_w": pct(t["importers_weight"]["United States"]), "i_sa_w": pct(t["importers_weight"]["Saudi Arabia"]),
        "uv_in": f'{t["usd_per_t"]["India"]:,.0f}', "uv_ma": f'{t["usd_per_t"]["Morocco"]:,.0f}', "uv_cn": f'{t["usd_per_t"]["China"]:,.0f}',
        "uv_la": f'{t["usd_per_t"]["Laos"]:,.0f}', "uv_nl": f'{t["usd_per_t"]["Netherlands"]:,.0f}',
        "d_in_us": pct(t["destinations"]["India"]["named"]["United States"]), "d_in_sa": pct(t["destinations"]["India"]["named"]["Saudi Arabia"]),
        "d_la_sa": pct(t["destinations"]["Laos"]["named"]["Saudi Arabia"]), "d_la_us": pct(t["destinations"]["Laos"]["named"]["United States"]),
        "d_la_th": pct(t["destinations"]["Laos"]["named"]["Thailand"]), "d_nl_no": pct(t["destinations"]["Netherlands"]["named"]["Norway"]),
        "eo_in": pct(t["exports_over_output"]["India"]["usgs"]), "eo_la": f'{t["exports_over_output"]["Laos"]["usgs"]:.1f}',
        "eo_la_w": pct(t["exports_over_output"]["Laos"]["wmd"]), "eo_in_b": pct(t["exports_over_output"]["India"]["bgs"]),
        "eo_ma": pct(t["exports_over_output"]["Morocco"]["usgs"]), "eo_cn": pct(t["exports_over_output"]["China"]["usgs"]),
        "la_x_t": kt(t["exports_over_output"]["Laos"]["exports_t"]), "in_x_t": kt(t["exports_over_output"]["India"]["exports_t"]),
        "cn17": kt(ser["2017"]["china_t"]), "cn24": kt(ser["2024"]["china_t"]), "la17": kt(ser["2017"]["laos_t"]), "la24": kt(ser["2024"]["laos_t"]),
        "sc_n": {1: "one flow", 2: "two flows", 3: "three flows", 4: "four flows"}.get(t["screen"]["flows_left_out"], f'{t["screen"]["flows_left_out"]} flows'),
        "sc_floor": f'{t["screen"]["usd_per_t_below"]:,.0f}',
        "with_val": f'{t["witherite_kusd"] / 1000:,.1f}', "prec_val": f'{t["precipitated_kusd"] / 1000:,.0f}',
        # markets
        "m_us_in": pct(mk["United States"]["from_leader_weight"]), "m_us_in_v": pct(mk["United States"]["from_leader_value"]),
        "m_us_ma": pct(mk["United States"]["named_weight"]["Morocco"]), "m_us_cn": pct(mk["United States"]["named_weight"]["China"]),
        "m_us_mx": pct(mk["United States"]["named_weight"]["Mexico"]), "m_us_vn": pct(mk["United States"]["named_weight"]["Vietnam"]),
        "m_us_la": pct(mk["United States"]["named_weight"]["Laos"]),
        "m_eu_ma": pct(mk["European Union"]["named_weight"]["Morocco"]), "m_eu_cn": pct(mk["European Union"]["named_weight"]["China"]),
        "m_eu_tr": pct(mk["European Union"]["named_weight"]["Turkey"]), "m_eu_cn_v": pct(mk["European Union"]["named_value"]["China"]),
        "m_eu_ma_v": pct(mk["European Union"]["named_value"]["Morocco"]),
        "m_jp_cn": pct(mk["Japan"]["named_weight"]["China"]), "m_kr_cn": pct(mk["South Korea"]["named_weight"]["China"]),
        "m_kr_in": pct(mk["South Korea"]["named_weight"]["India"]), "m_in_cn": pct(mk["India"]["named_weight"]["China"]),
        "m_cn_la": pct(mk["China"]["named_weight"]["Laos"]), "m_in_t": kt(mk["India"]["tonnes"]), "m_cn_t": kt(mk["China"]["tonnes"]),
        "m_us_t": kt(mk["United States"]["tonnes"]), "m_eu_t": kt(mk["European Union"]["tonnes"]),
        "baci_us_ratio": pct(mk["United States"]["tonnes"] / 1000 / us["imports_general"][3] - 1),
        # United States
        "us_gen24": f'{us["imports_general"][3]:,}', "us_con24": f'{us["imports_for_consumption"][3]:,}', "us_exp24": us["exports"][3],
        "us_grd25": f'{us["ground_and_crushed"][4]:,}', "us_uv24": us["unit_value_ground_usd_t"][3],
        "is_in": pct(us["import_sources_2021_24"]["India"]), "is_cn": pct(us["import_sources_2021_24"]["China"]),
        "is_ma": pct(us["import_sources_2021_24"]["Morocco"]), "is_mx": pct(us["import_sources_2021_24"]["Mexico"]),
        "cr_share": pct(r["us_import_records_2023"]["crude_share_general"]), "gr_share": pct(r["us_import_records_2023"]["ground_share_consumption"]),
        "in_gen23": pct(r["us_import_records_2023"]["india_share_general"]), "tariff": us["tariff_crude_usd_t"],
        "rig_w24": f'{us["rig_count_world_ex_us"][0]:,}', "rig_w25": f'{us["rig_count_world_ex_us"][1]:,}', "rig_us24": us["rig_count_us"][0], "rig_us25": us["rig_count_us"][1],
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


MINE_WORD = re.compile(r"\bmin(e|es|ed|ing)\b", re.I)
SITE_GAP = r"[^.%/→·|]{0,30}?"


def page_checks(page):
    """No unfilled field; none of the words or dashes the house style excludes outside quotations; every sentence of the
    page's own words (quotations removed) that holds a country, a percentage and a mining word gives India's 32% of 2024 and
    nothing else; and the site's own reading (a country, then a share, then a mining word) finds no India share but 32%."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("baryte page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"</(h1|h2|p|td|th|li|caption|figcaption)>", " . ", body)   # a block ends a sentence
    body = unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)))
    own = re.sub(r"“[^”]*”", " ", body)          # the page's own words, quotations removed
    own = own.replace("Bureau of Mines", "Bureau").replace("World Mining Data", "WMD")   # names of an agency and a source, not statements about output
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "the world’s", "—", "–", "chokepoint", "invisible", "utterly"):
        if word in own.lower():
            raise SystemExit(f"baryte page uses a word or dash the house style excludes: {word}")
    for sent in re.split(r"(?<=[.;!?])\s", own):
        if "%" not in sent or not MINE_WORD.search(sent):
            continue
        shares = re.findall(r"(\d{1,3}(?:\.\d+)?)\s?%", sent)
        named = [c for c in COUNTRY_WORDS if re.search(r"\b" + re.escape(c) + r"\b", sent)]
        if named and (set(shares) != {"32"} or named != ["India"]):
            raise SystemExit("baryte page has a sentence with a country, a share and a mining word that is not India's 32%: " + sent[:240])
    full = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    full = unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", full)))
    rx = (r"\bIndia\b" + SITE_GAP + r"(~|about |around |roughly )?\b(\d{1,3}(?:\.\d+)?)\s?%" + SITE_GAP
          + r"\b(?:of\s+)?(?:the\s+)?(?:world\S*\s+|global\s+)?(?:\w+\s+)?(?:mine|mining|mined)\b")
    for sent in re.split(r"(?<=[.;!?])\s", full):
        sl = sent.lower()
        if "%" in sl and MINE_WORD.search(sl) and re.search(r"\b(baryte|barite)\b", sl):
            for m in re.finditer(rx, sent):
                if abs(float(m.group(2)) - 32) > 0.5:
                    raise SystemExit("baryte page would fail the site's top-miner reading: " + sent[:240])


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    page = render(inputs, results)
    page_checks(page)
    t = results["trade"]
    u = results["usgs_shares_2024"]
    mk = t["markets"]
    data = {
        "title": "Baryte chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Oil and gas drilling fluids (baryte as weighting agent)", "stage": "Baryte production and export", "mechanism": "diffuse",
            "physics": ("Baryte (barium sulphate) is ground to American Petroleum Institute specifications (specific gravity 4.2, or 4.1 under "
                        "the 2010 alternate) and used as the weighting agent in drilling fluids; USGS finds no large-scale alternatives. It is "
                        "a low-priced bulk mineral, and USGS puts transport at about 30% of its final cost"),
            "holder": "India, China, Morocco and Laos (output and exports)",
            "share": (f'India {pct(u["India"])} of 2024 output outside the United States (USGS estimate; World Mining Data and BGS put China first at '
                      f'{pct(results["wmd_shares_2024"]["China"])} and {pct(results["bgs_shares_2024"]["China"])}); India {pct(t["exporters_weight"]["India"])} '
                      f'of {t["year"]} world exports of HS 251110 by weight and {pct(t["exporters_value"]["India"])} by value (BACI); by weight the United '
                      f'States bought {pct(mk["United States"]["from_leader_weight"])} of its imports from India, the EU {pct(mk["European Union"]["named_weight"]["Morocco"])} '
                      f'from Morocco, Japan {pct(mk["Japan"]["named_weight"]["China"])} and South Korea {pct(mk["South Korea"]["named_weight"]["China"])} from China'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../strontium-chain/strontium-chain", "label": "Strontium chain"},
                    {"href": "../sulfur-chain/sulfur-chain", "label": "Sulfur / sulfuric-acid chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote baryte_chain.json and baryte-chain.html: India %s of 2024 output (USGS, excl. US); exports %d India %s by weight, %s by value"
          % (pct(u["India"]), t["year"], pct(t["exporters_weight"]["India"]), pct(t["exporters_value"]["India"])))


if __name__ == "__main__":
    build()
