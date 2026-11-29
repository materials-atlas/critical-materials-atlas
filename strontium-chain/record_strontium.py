"""Build the static strontium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, BGS, IGME and European Commission figures and quotations, transcribed and checked on
29 November 2026), article.html.in, out/strontium_exposure.json (trade by weight and value and each market's suppliers,
written by extract_exposure.py), out/strontium_trade.json (trade by value, written earlier by extract_baci.py and not
rewritten) and, for one consistency check, ../out/mined_shares.json. No network access. Run from the repository root:
    python strontium-chain/record_strontium.py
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
EXPOSURE = HERE / "out" / "strontium_exposure.json"
TRADE = HERE / "out" / "strontium_trade.json"
MINED = HERE.parent / "out" / "mined_shares.json"
OUT = HERE / "out" / "strontium_chain.json"
ARTICLE = HERE / "strontium-chain.html"

TITLE = ("Iran's share of 2024 celestite output is 58% or 50% depending on the record, and an estimate in both; "
         "Germany ships 63% of strontium carbonate by value")
DECK = ("BGS World Mineral Statistics, the source the atlas uses for strontium, gives Iran 58% of the strontium minerals it lists "
        "for 2024, on its own estimate of 300,000 tonnes; USGS gives Iran 200,000 tonnes and 50%, also an estimate. Celestite, the "
        "ore, travels inside a customs basket and cannot be followed in trade. Strontium carbonate (HS 283692) can: in 2024 Germany, "
        "which neither record lists as a producer for that year, shipped 63% of it by value, Mexico 16% and Iran under 1%.")
OLD_TITLE = "The cheap magnet's metal — and the red in every firework"
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
ORDER = ("Iran", "Spain", "China", "Mexico", "Turkey", "Argentina")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
COUNTRY_WORDS = ("Iran", "China", "Spain", "Mexico", "Turkey", "Türkiye", "Argentina", "Germany", "United States", "Japan", "South Korea",
                 "India", "Taiwan", "Italy", "Tajikistan", "Morocco", "Pakistan", "EU", "European Union")
# the atlas's stored top-miner fact for strontium (BGS World Mineral Statistics, 2024): the one share a sentence may tie to mining
TOP_MINER, TOP_MINER_SHARE = "Iran", "58"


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


def num(x):
    return f"{x:,.0f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def evaluate(inputs):
    bgs, us, igme, sal = inputs["bgs"], inputs["usgs"], inputs["igme_spain"], inputs["salient_us"]

    # BGS: each country's tonnes over the sum of the countries it lists, by year
    b_years = [str(y) for y in bgs["years"]]
    bgs_share, bgs_total = {}, {}
    for i, y in enumerate(b_years):
        tot = sum(v[i] for v in bgs["rows"].values())
        bgs_total[y] = tot
        bgs_share[y] = {c: v[i] / tot for c, v in bgs["rows"].items()}
    hist_share = {}
    for y, rows in bgs["history"].items():
        tot = sum(rows.values())
        hist_share[y] = {c: v / tot for c, v in rows.items()}
    for y in b_years:
        hist_share[y] = bgs_share[y]
    b24 = bgs_share["2024"]
    store = load(MINED)["materials"]["strontium"]
    store_v = {d["c"]: d["v"] for d in store["mined"]}

    # USGS 2026 summary: shares of its 2024 rows, and the two editions' 2024 totals
    m26 = us["mcs2026"]
    rows24 = {c: v[0] for c, v in m26["rows"].items()}
    usgs_sum24 = sum(rows24.values())
    u24 = {c: v / usgs_sum24 for c, v in rows24.items()}
    m25 = us["mcs2025"]
    rows24_m25 = {c: v[1] for c, v in m25["rows"].items()}
    u24_m25 = {c: v / sum(rows24_m25.values()) for c, v in rows24_m25.items()}
    y24 = us["myb2024"]
    myb24_sum = sum(v[4] for v in y24["rows"].values())

    # Spain: which basis each record uses (IGME gives concentrate and SrSO4 content)
    iy = [str(y) for y in igme["years"]]
    spain_basis = {}
    for y, conc, cont in zip(iy, igme["celestine_t"], igme["srso4_content_t"]):
        usgs_v = None
        if y in ("2020", "2021"):
            usgs_v = y24["rows"]["Spain"][y24["years"].index(int(y))]
        elif y == "2019":
            usgs_v = us["myb2023"]["rows"]["Spain"][0]
        bgs_v = bgs["rows"]["Spain"][b_years.index(y)] if y in b_years else bgs["history"].get(y, {}).get("Spain")
        spain_basis[y] = {"igme_concentrate": conc, "igme_srso4": cont, "bgs": bgs_v, "usgs": usgs_v}

    # Iran: every 2024 figure
    iran_2024 = {"BGS (estimate, Iranian year to 20 March 2025)": bgs["rows"]["Iran"][4],
                 "USGS summary 2026 (estimate)": m26["rows"]["Iran"][0],
                 "USGS yearbook 2024 tables (estimate)": y24["rows"]["Iran"][4],
                 "USGS yearbook 2024, Iran chapter": us["iran_chapter"]["celestite"][4]}

    # trade
    ex = load(EXPOSURE)
    ty, by = str(ex["years"][-1]), str(ex["years"][0])
    now, then = ex["by_year"][ty], ex["by_year"][by]
    trade = {"year": int(ty), "base_year": int(by), "groups": {}}
    for g in ("carbonate", "basket", "oxides"):
        rec = now[g]
        wv, ww = rec["world"]["by_value"], rec["world"]["by_weight"]
        leader = rec["leader_by_value"]
        markets = {}
        for m in MARKETS:
            mv, mw = rec["markets"][m]["by_value"], rec["markets"][m]["by_weight"]
            own = (m == leader) or (m == "European Union" and leader in ("Germany", "Spain", "Italy"))
            markets[m] = {"value_kusd": mv["total"], "tonnes": mw["total"],
                          "from_leader_value": None if own else mv["named"].get(leader, 0.0),
                          "from_leader_weight": None if own else mw["named"].get(leader, 0.0),
                          "named_value": mv["named"], "named_weight": mw["named"],
                          "largest_value": mv["top"][0]["name"] if mv["top"] else None,
                          "largest_value_share": mv["top"][0]["share"] if mv["top"] else None}
        trade["groups"][g] = {"label": ex["groups"][g]["label"], "codes": ex["groups"][g]["codes"], "leader_by_value": leader,
                              "leader_by_weight": ww["top"][0]["name"], "world_kusd": wv["total"], "world_tonnes": ww["total"],
                              "exporters_value": wv["named"], "exporters_weight": ww["named"], "top_value": wv["top"], "top_weight": ww["top"],
                              "importers_value": rec["importers"]["by_value"]["named"], "importers_weight": rec["importers"]["by_weight"]["named"],
                              "importers_top_value": rec["importers"]["by_value"]["top"], "usd_per_t": rec["world"]["usd_per_t"],
                              "base_exporters_value": then[g]["world"]["by_value"]["named"], "markets": markets,
                              "destinations": {e: {"tonnes": d["by_weight"]["total"], "by_weight": d["by_weight"]["named"]}
                                               for e, d in rec["destinations"].items()}}
    series = ex["series"]
    trade["iran_basket_t"] = {y: s["basket"]["exporters_t"]["Iran"] for y, s in series.items()}
    trade["iran_basket_to_china_t"] = {y: s["basket"]["iran_to_china_t"] for y, s in series.items()}
    trade["carbonate_world_t"] = {y: s["carbonate"]["world_tonnes"] for y, s in series.items()}
    ca, ba, ox = (trade["groups"][k] for k in ("carbonate", "basket", "oxides"))
    cv, cw = ca["exporters_value"], ca["exporters_weight"]
    mk = ca["markets"]
    mex_basket_to_us = ba["destinations"]["Mexico"]["tonnes"] * ba["destinations"]["Mexico"]["by_weight"]["United States"]
    spain_basket_to_de = ba["destinations"]["Spain"]["by_weight"]["Germany"]
    usi = inputs["us_imports_2024_kg"]
    census_us_carb_t = usi["carbonate"]["total"] / 1000
    baci_us_carb_t = mk["United States"]["tonnes"]
    iran_carb_t = ca["destinations"]["Iran"]["tonnes"]

    checks = [
        (store["source"] == "BGS World Mineral Statistics" and store_v.get("IR") == 58 and round(100 * b24["Iran"]) == 58,
         "Iran's 2024 BGS share no longer reads 58%, or differs from out/mined_shares.json"),
        (all(round(100 * b24[c]) == store_v.get(k) for c, k in (("China", "CN"), ("Spain", "ES"), ("Mexico", "MX"), ("Turkey", "TR"))),
         "China, Spain, Mexico or Turkey no longer match the store's 2024 shares"),
        (bgs["rows"]["Iran"][4] == 300000 and bgs["flags"]["Iran"][4] == "e" and bgs["flags"]["Mexico"][4] == "e" and bgs["flags"]["Spain"][4] == "",
         "the BGS flags for 2024 have changed (Iran and Mexico estimates, Spain reported)"),
        (abs(usgs_sum24 - m26["world_total"][0]) <= 1000 and round(100 * u24["Iran"]) == 50 and round(100 * u24["Spain"]) == 25
         and round(100 * u24["China"]) == 20, "the USGS 2026 table no longer gives Iran 50%, Spain 25% and China 20% of 2024"),
        (us["iran_chapter"]["celestite"][4] == 250000 and us["iran_chapter"]["flags"][4] == "",
         "the Iran chapter's 2024 celestite figure has changed"),
        (m25["world_total"][1] - m26["world_total"][0] == 110000 and m25["rows"]["Spain"][1] == 200000 and m26["rows"]["Spain"][0] == 100000,
         "the two USGS editions' 2024 totals no longer differ by 110,000 t, or Spain's revision changed"),
        (min(iran_2024.values()) == 200000 and max(iran_2024.values()) == 300000, "Iran's 2024 figures no longer range from 200,000 to 300,000 t"),
        (us["myb2019"]["rows"]["Iran"][4] == 37000 and us["myb2023"]["rows"]["Iran"][0] == 129040 == bgs["history"]["2019"]["Iran"],
         "Iran's 2019 figure in the two USGS yearbooks has changed"),
        (all(abs(spain_basis[y]["usgs"] / spain_basis[y]["igme_srso4"] - 1) < 0.01 and spain_basis[y]["bgs"] == spain_basis[y]["igme_concentrate"]
             for y in ("2019", "2020", "2021")),
         "USGS no longer matches IGME's SrSO4 content for Spain, or BGS its concentrate tonnage, in 2019 to 2021"),
        (bgs["rows"]["Mexico"][4] / y24["rows"]["Mexico"][4] > 2.5 and all(b > u for b, u in zip(bgs["rows"]["Mexico"], y24["rows"]["Mexico"])),
         "BGS no longer records more Mexican output than USGS in every year 2020 to 2024"),
        (ca["leader_by_value"] == "Germany" and round(100 * cv["Germany"]) == 63 and round(100 * cv["Mexico"]) == 16
         and round(100 * cv["China"]) == 10 and round(100 * cv["Spain"]) == 7 and cv["Iran"] < 0.01,
         "strontium carbonate exporters by value no longer read Germany 63%, Mexico 16%, China 10%, Spain 7%, Iran under 1%"),
        (round(100 * cw["Germany"]) == 62 and round(100 * cw["Mexico"]) == 21 and round(100 * cw["Iran"]) == 1,
         "strontium carbonate exporters by weight have changed"),
        (round(100 * ca["base_exporters_value"]["Germany"]) == 61 and round(100 * ca["base_exporters_value"]["Mexico"]) == 27,
         "the 2019 carbonate shares no longer read Germany 61%, Mexico 27%"),
        (ca["importers_top_value"][0]["name"] == "China" and round(100 * ca["importers_value"]["China"]) == 22
         and round(100 * ca["importers_value"]["South Korea"]) == 19 and round(100 * ca["importers_weight"]["China"]) == 32,
         "the carbonate importers have changed"),
        (round(100 * mk["United States"]["from_leader_value"]) == 68 and round(100 * mk["United States"]["named_value"]["Mexico"]) == 28
         and round(100 * mk["Japan"]["from_leader_value"]) == 58 and round(100 * mk["Japan"]["named_value"]["China"]) == 21
         and round(100 * mk["Japan"]["named_value"]["Spain"]) == 18 and round(100 * mk["South Korea"]["from_leader_value"]) == 60
         and round(100 * mk["India"]["from_leader_value"]) == 49 and round(100 * mk["China"]["from_leader_value"]) == 47
         and round(100 * mk["China"]["named_value"]["Mexico"]) == 46 and round(100 * mk["China"]["named_weight"]["Mexico"]) == 51
         and mk["European Union"]["from_leader_value"] is None and mk["European Union"]["largest_value"] == "Japan",
         "the carbonate suppliers of the six markets have changed"),
        (round(100 * ca["destinations"]["Mexico"]["by_weight"]["China"]) == 77, "Mexico's carbonate no longer goes 77% to China by weight"),
        (ox["leader_by_value"] == "China" and round(100 * ox["exporters_value"]["China"]) == 77 and round(100 * ox["exporters_weight"]["China"]) == 89,
         "the strontium-or-barium oxides line no longer reads China 77% by value, 89% by weight"),
        (trade["iran_basket_t"]["2022"] > 500000 and trade["iran_basket_t"]["2023"] < 10000 and trade["iran_basket_t"]["2024"] < 10000
         and trade["iran_basket_to_china_t"]["2024"] / trade["iran_basket_t"]["2024"] > 0.99,
         "Iran's recorded basket exports no longer fall from over 500 kt in 2022 to under 10 kt"),
        (mex_basket_to_us > 1000 * usi["celestite"]["total"] / 1000, "the basket from Mexico to the US is no longer far larger than recorded US celestite imports"),
        (round(100 * spain_basket_to_de) == 58, "Spain's basket exports no longer go 58% to Germany by weight"),
        (abs(baci_us_carb_t / census_us_carb_t - 1) < 0.03, "BACI and the US Census no longer agree on US carbonate imports"),
        (800 < iran_carb_t < 1000 and round(100 * ca["destinations"]["Iran"]["by_weight"]["China"]) == 77,
         "Iran's carbonate exports in BACI no longer read about 860 t, 77% to China"),
        (sal["end_use"]["drilling fluids"] == 0.65 and sal["import_sources_2021_24"]["compounds"]["Germany"] == 0.51,
         "the US end-use or import-source figures have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("strontium page text no longer matches the data: " + message)
    return {"bgs_shares": bgs_share, "bgs_totals": bgs_total, "bgs_history_shares": hist_share,
            "store_check": {"source": store["source"], "IR": store_v.get("IR")},
            "usgs_2026_shares_2024": u24, "usgs_2026_rows_sum_2024": usgs_sum24, "usgs_2025_edition_shares_2024": u24_m25,
            "usgs_yearbook_2024_sum": myb24_sum, "iran_2024_records_t": iran_2024, "spain_basis": spain_basis,
            "mexico_basket_to_us_t": mex_basket_to_us, "census_us_carbonate_t": census_us_carb_t, "baci_us_carbonate_t": baci_us_carb_t,
            "trade": trade}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_output(inputs):
    """2024 output by country in each record, thousand tonnes gross weight."""
    bgs, us = inputs["bgs"], inputs["usgs"]
    series = (("BGS", NAVY, lambda c: bgs["rows"].get(c, [None] * 5)[4]),
              ("USGS summary 2026", TEAL, lambda c: us["mcs2026"]["rows"].get(c, [None])[0]),
              ("USGS summary 2025", GREY, lambda c: us["mcs2025"]["rows"].get(c, [None, None])[1]),
              ("USGS Iran chapter", AMBER, lambda c: us["iran_chapter"]["celestite"][4] if c == "Iran" else None))
    left, plot, h, scale = 86, 330, 11, 320000.0
    body, y = [], 4
    for c in ("Iran", "Spain", "China", "Mexico", "Turkey"):
        body.append(f'<text x="{left - 8}" y="{y + 12}" fill="{INK}" text-anchor="end">{escape(c)}</text>')
        for name, fill, get in series:
            v = get(c)
            if v is None:
                if name in ("BGS", "USGS summary 2026"):
                    body.append(f'<text x="{left + 6}" y="{y + 9}" fill="{INK}" font-size="11">not listed in {escape(name)}</text>')
                    y += h + 2
                continue
            w = v / scale * plot
            body.append(bar(left, y, w, h, fill, f"{c}, 2024, {name}: {v:,.0f} tonnes"))
            body.append(f'<text x="{left + max(w, 1) + 5:.1f}" y="{y + 9}" fill="{INK}" font-size="11">{v / 1000:,.0f}</text>')
            y += h + 2
        y += 9
    lx, legend = left, []
    for name, fill, _ in series:
        legend.append(f'<rect x="{lx}" y="{y}" width="10" height="10" fill="{fill}"/><text x="{lx + 14}" y="{y + 9}" fill="{INK}" font-size="11">{escape(name)}</text>')
        lx += 14 + 7 * len(name) + 14
    return (f'<svg viewBox="0 0 560 {y + 16}" role="img" aria-label="Celestite output by country in 2024, thousand tonnes, in four records" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "".join(legend) + "</svg>")


def chart_markets(trade):
    """Share of each market's strontium carbonate imports, by value, from Germany (navy) and Mexico (teal)."""
    ca = trade["groups"]["carbonate"]
    left, plot, h = 118, 300, 12
    body, y = [], 4
    for m in MARKETS:
        rec = ca["markets"][m]
        body.append(f'<text x="{left - 8}" y="{y + 19}" fill="{INK}" text-anchor="end">{escape(m)}</text>')
        for name, fill, v in (("Germany", NAVY, rec["from_leader_value"]), ("Mexico", TEAL, rec["named_value"]["Mexico"])):
            if v is None:
                body.append(f'<text x="{left + 6}" y="{y + 10}" fill="{INK}">own exporter (contains Germany)</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, fill, f"{m}: {pct_cell(v)} of its strontium carbonate imports by value came from {name} in {trade['year']}"))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 10}" fill="{INK}">{pct_cell(v)}</text>')
            y += h + 2
        y += 10
    legend = (f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 15}" y="{y + 9}" fill="{INK}">from Germany</text>'
              f'<rect x="{left + 120}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 135}" y="{y + 9}" fill="{INK}">from Mexico</text>')
    return (f'<svg viewBox="0 0 520 {y + 16}" role="img" aria-label="Share of strontium carbonate imports from Germany and Mexico, by market, {trade["year"]}" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + legend + "</svg>")


LABELS = {"mcs2026": "USGS, strontium, 2026 edition", "mcs2025": "USGS, strontium, 2025 edition", "mcs2024": "USGS, strontium, 2024 edition",
          "mcs2023": "USGS, strontium, 2023 edition", "myb2024": "USGS Minerals Yearbook 2024, strontium tables",
          "myb2023": "USGS Minerals Yearbook 2023, strontium tables", "myb2019": "USGS Minerals Yearbook 2019, strontium",
          "myb_iran2024": "USGS Minerals Yearbook 2024, Iran", "bgs": "BGS World Mineral Statistics, strontium minerals",
          "igme": "IGME, Panorama Minero, Estroncio 2021", "ec_crm": "European Commission, Critical raw materials", "baci": "CEPII BACI V202601"}


def flagged(v, f):
    if v is None:
        return "not listed"
    return f"{v:,.0f}{(' ' + f) if f else ''}"


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    bgs, us, igme, sal, usi = inputs["bgs"], inputs["usgs"], inputs["igme_spain"], inputs["salient_us"], inputs["us_imports_2024_kg"]
    t = r["trade"]
    ca, ba, ox = (t["groups"][k] for k in ("carbonate", "basket", "oxides"))
    b24, u24 = r["bgs_shares"]["2024"], r["usgs_2026_shares_2024"]
    m26, m25, y24 = us["mcs2026"], us["mcs2025"], us["myb2024"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    # output table, 2024
    prod_rows = []
    for c in ORDER:
        bv, bf = bgs["rows"][c][4], bgs["flags"][c][4]
        uv = m26["rows"].get(c)
        u25 = m25["rows"].get(c)
        prod_rows.append(row(c, [flagged(bv, bf), pct_cell(b24[c]) if bv else "0%",
                                 "not listed" if uv is None else (f"{uv[0]:,} (reported)" if c == "Mexico" else f"{uv[0]:,} e"),
                                 "not listed" if uv is None else pct_cell(u24[c]),
                                 "not listed" if u25 is None else f"{u25[1]:,} e",
                                 "not listed" if uv is None else f"{uv[1]:,} e",
                                 f'{m26["reserves"][c]:,}' if c in m26["reserves"] else ("not listed" if uv is None else "not available")]))
    prod_rows.append(row("United States", ["not listed", "", "0", "0%", "not listed", "0", "not available"]))
    prod_rows.append(row("Total", [num(r["bgs_totals"]["2024"]), "100%", f'{m26["world_total"][0]:,} (rounded)', "",
                                   f'{m25["world_total"][1]:,} (rounded)', f'{m26["world_total"][1]:,} (rounded)', "Large"]))

    # each country, 2020 to 2024, in the two records
    rec_rows = []
    for c in ("Iran", "Spain", "China", "Mexico", "Turkey"):
        rec_rows.append(row(f"{c}, BGS", [flagged(v, f) for v, f in zip(bgs["rows"][c], bgs["flags"][c])]))
        if c in y24["rows"]:
            rec_rows.append(row(f"{c}, USGS", [flagged(v, f) for v, f in zip(y24["rows"][c], y24["flags"][c])]))
        else:
            rec_rows.append(row(f"{c}, USGS", ["not listed"] * 5))
    rec_rows.append(row("Total, BGS", [num(r["bgs_totals"][str(y)]) for y in bgs["years"]]))
    rec_rows.append(row("Total, USGS", [num(v) for v in y24["total"]]))

    # Iran in each record
    my19, my23 = us["myb2019"], us["myb2023"]
    ic = us["iran_chapter"]
    iran_rows = [
        row("BGS", [flagged(bgs["history"][str(y)]["Iran"], "") for y in (2016, 2017, 2018, 2019)]
            + [flagged(v, f) for v, f in zip(bgs["rows"]["Iran"], bgs["flags"]["Iran"])]),
        row("USGS yearbook 2019 (data to April 2020)", [flagged(v, f) for v, f in zip(my19["rows"]["Iran"][1:], my19["flags_iran"][1:])] + ["not in this edition"] * 5),
        row("USGS yearbook 2023 tables", ["not in this edition"] * 3 + [f'{my23["rows"]["Iran"][0]:,}', f'{my23["rows"]["Iran"][1]:,} r']
            + [f"{v:,} e" for v in my23["rows"]["Iran"][2:]] + ["not in this edition"]),
        row("USGS yearbook 2024 tables", ["not in this edition"] * 4 + [flagged(v, f) for v, f in zip(y24["rows"]["Iran"], y24["flags"]["Iran"])]),
        row("USGS yearbook 2024, Iran chapter", ["not in this edition"] * 4 + [flagged(v, f) for v, f in zip(ic["celestite"], ic["flags"])]),
    ]

    # Spain: the two bases
    sp_rows = []
    for y, d in r["spain_basis"].items():
        if y < "2019":
            continue
        sp_rows.append(row(y, [num(d["igme_concentrate"]), f'{igme["srso4_percent"][igme["years"].index(int(y))]}%', num(d["igme_srso4"]),
                               num(d["bgs"]), num(d["usgs"])]))

    # BGS shares over time
    hs = r["bgs_history_shares"]
    hyears = ["2000", "2005", "2010", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024"]
    hist_rows = [row(c, ["not listed" if c not in hs[y] else (pct_cell(hs[y][c]) if hs[y][c] else "0%") for y in hyears]) for c in ("Iran", "Spain", "China", "Mexico", "Turkey")]

    # trade by line
    def g_row(g):
        tv, tw = g["top_value"], g["top_weight"]
        return row(f'{g["label"]} ({", ".join(g["codes"])})',
                   [f'{g["world_kusd"] / 1000:,.0f}', f'{g["world_tonnes"] / 1000:,.0f}',
                    f'{tv[0]["name"]} {pct(tv[0]["share"])}, {tv[1]["name"]} {pct(tv[1]["share"])}',
                    f'{tw[0]["name"]} {pct(tw[0]["share"])}, {tw[1]["name"]} {pct(tw[1]["share"])}',
                    f'{g["leader_by_value"]} {pct(g["base_exporters_value"][g["leader_by_value"]])}'])
    group_rows = [g_row(ca), g_row(ox), g_row(ba)]

    carb_rows = []
    for m in MARKETS:
        x = ca["markets"][m]
        carb_rows.append(row(m, [f'{x["value_kusd"] / 1000:,.1f}', pct_cell(x["from_leader_value"]), pct_cell(x["from_leader_weight"]),
                                 pct_cell(x["named_value"]["Mexico"]), pct_cell(x["named_value"]["China"]), pct_cell(x["named_value"]["Spain"]),
                                 f'{x["largest_value"]} {pct(x["largest_value_share"])}']))
    ox_rows = []
    for m in MARKETS:
        x = ox["markets"][m]
        ox_rows.append(row(m, [f'{x["value_kusd"] / 1000:,.1f}', pct_cell(x["from_leader_value"]), f'{x["largest_value"]} {pct(x["largest_value_share"])}']))

    fmt = lambda xs: [f"{x:,}" for x in xs]
    us_rows = [row("Imports, celestite, strontium content", fmt(sal["imports_celestite"])),
               row("Imports, strontium compounds, strontium content", fmt(sal["imports_compounds"])),
               row("Exports, strontium carbonate, strontium content", fmt(sal["exports_compounds"])),
               row("Apparent consumption, strontium content", fmt(sal["apparent_consumption"])),
               row("Average unit value of celestite imports, US$ per tonne", fmt(sal["celestite_unit_value_usd_t"])),
               row("Net import reliance, % of apparent consumption", sal["net_import_reliance_percent"])]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = item["exporters"][0]
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', f'{top["name"]} · {top["share"]:.0%}', inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    cv, cw, up = ca["exporters_value"], ca["exporters_weight"], ca["usd_per_t"]
    mk = ca["markets"]
    sb = r["spain_basis"]
    ib, ibc = t["iran_basket_t"], t["iran_basket_to_china_t"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": t["year"], "base_year": t["base_year"], "value_year": tyear,
        "chart_output": chart_output(inputs), "chart_markets": chart_markets(t),
        "prod_rows": "\n".join(prod_rows), "rec_rows": "\n".join(rec_rows), "iran_rows": "\n".join(iran_rows), "spain_rows": "\n".join(sp_rows),
        "hist_rows": "\n".join(hist_rows), "group_rows": "\n".join(group_rows), "carb_rows": "\n".join(carb_rows), "ox_rows": "\n".join(ox_rows),
        "us_rows": "\n".join(us_rows), "trade_rows": "\n".join(trade_rows),
        # output
        "b_ir": pct(b24["Iran"]), "b_cn": pct(b24["China"]), "b_es": pct(b24["Spain"]), "b_mx": pct(b24["Mexico"]), "b_tr": pct(b24["Turkey"]),
        "b_total": num(r["bgs_totals"]["2024"]), "b_ir_t": num(bgs["rows"]["Iran"][4]), "b_es_t": num(bgs["rows"]["Spain"][4]),
        "b_mx_t": num(bgs["rows"]["Mexico"][4]), "b_tr_t": num(bgs["rows"]["Turkey"][4]), "b_tr23_t": num(bgs["rows"]["Turkey"][3]),
        "b_ir23_t": num(bgs["rows"]["Iran"][3]), "b_ir21_t": num(bgs["rows"]["Iran"][1]),
        "u_ir": pct(u24["Iran"]), "u_es": pct(u24["Spain"]), "u_cn": pct(u24["China"]), "u_mx": pct(u24["Mexico"]),
        "u_ir_t": f'{m26["rows"]["Iran"][0]:,}', "u_ir25_t": f'{m26["rows"]["Iran"][1]:,}', "u_es_t": f'{m26["rows"]["Spain"][0]:,}',
        "u_mx_t": f'{m26["rows"]["Mexico"][0]:,}', "u_mx_myb": f'{y24["rows"]["Mexico"][4]:,}', "u_total24": f'{m26["world_total"][0]:,}',
        "u_total25": f'{m26["world_total"][1]:,}', "m25_total24": f'{m25["world_total"][1]:,}', "m25_es24": f'{m25["rows"]["Spain"][1]:,}',
        "m25_ir_share": pct(r["usgs_2025_edition_shares_2024"]["Iran"]), "tot_gap": f'{m25["world_total"][1] - m26["world_total"][0]:,}',
        "u_es23": f'{y24["rows"]["Spain"][3]:,}', "m25_es23": f'{m25["rows"]["Spain"][0]:,}',
        "ic_ir24": f'{us["iran_chapter"]["celestite"][4]:,}', "my19_ir19": f'{my19["rows"]["Iran"][4]:,}', "my23_ir19": f'{my23["rows"]["Iran"][0]:,}',
        "my19_total19": f'{my19["total"][4]:,}', "my23_total19": f'{my23["total"][0]:,}',
        "res_ir": f'{m26["reserves"]["Iran"]:,}', "res_ir_old": f'{m25["reserves_iran"]:,}', "res_cn": f'{m26["reserves"]["China"]:,}',
        "sp_ops": {2: "two", 3: "three"}.get(igme["operations"], str(igme["operations"])), "mx_ratio": f'{bgs["rows"]["Mexico"][4] / y24["rows"]["Mexico"][4]:.1f}',
        "sp19_c": num(sb["2019"]["igme_concentrate"]), "sp19_s": num(sb["2019"]["igme_srso4"]), "sp19_u": num(sb["2019"]["usgs"]),
        "sp21_c": num(sb["2021"]["igme_concentrate"]), "sp21_s": num(sb["2021"]["igme_srso4"]), "sp21_u": num(sb["2021"]["usgs"]),
        "sp_exp18": num(igme["exports_t"]["2018"]), "sp_exp19": num(igme["exports_t"]["2019"]), "sp_exp20": num(igme["exports_t"]["2020"]),
        "h_cn10": pct(r["bgs_history_shares"]["2010"]["China"]), "h_es00": pct(r["bgs_history_shares"]["2000"]["Spain"]),
        "h_mx00": pct(r["bgs_history_shares"]["2000"]["Mexico"]), "h_ir16": pct(r["bgs_history_shares"]["2016"]["Iran"]),
        # trade
        "c_val": f'{ca["world_kusd"] / 1000:,.0f}', "c_t": f'{ca["world_tonnes"] / 1000:,.1f}',
        "c_de": pct(cv["Germany"]), "c_mx": pct(cv["Mexico"]), "c_cn": pct(cv["China"]), "c_es": pct(cv["Spain"]), "c_ir": pct(cv["Iran"], 1),
        "c_de_w": pct(cw["Germany"]), "c_mx_w": pct(cw["Mexico"]), "c_cn_w": pct(cw["China"]), "c_es_w": pct(cw["Spain"]), "c_ir_w": pct(cw["Iran"]),
        "c_de19": pct(ca["base_exporters_value"]["Germany"]), "c_mx19": pct(ca["base_exporters_value"]["Mexico"]),
        "ci_cn": pct(ca["importers_value"]["China"]), "ci_kr": pct(ca["importers_value"]["South Korea"]), "ci_jp": pct(ca["importers_value"]["Japan"]),
        "ci_us": pct(ca["importers_value"]["United States"]), "ci_tw": pct(ca["importers_value"]["Taiwan"]), "ci_cn_w": pct(ca["importers_weight"]["China"]),
        "up_de": f'{up["Germany"]:,.0f}', "up_mx": f'{up["Mexico"]:,.0f}', "up_cn": f'{up["China"]:,.0f}', "up_es": f'{up["Spain"]:,.0f}', "up_ir": f'{up["Iran"]:,.0f}',
        "mx_to_cn": pct(ca["destinations"]["Mexico"]["by_weight"]["China"]), "es_to_kr": pct(ca["destinations"]["Spain"]["by_weight"]["South Korea"]),
        "es_to_jp": pct(ca["destinations"]["Spain"]["by_weight"]["Japan"]),
        "ir_c_t": num(ca["destinations"]["Iran"]["tonnes"]), "ir_c_cn": pct(ca["destinations"]["Iran"]["by_weight"]["China"]),
        "ir_c_in": pct(ca["destinations"]["Iran"]["by_weight"]["India"]),
        "ox_val": f'{ox["world_kusd"] / 1000:,.0f}', "ox_cn": pct(ox["exporters_value"]["China"]), "ox_cn_w": pct(ox["exporters_weight"]["China"]),
        "ox_jp": pct(ox["markets"]["Japan"]["from_leader_value"]), "ox_kr": pct(ox["markets"]["South Korea"]["from_leader_value"]),
        "ox_us": pct(ox["markets"]["United States"]["from_leader_value"]), "ox_eu": pct(ox["markets"]["European Union"]["from_leader_value"]),
        "bk_val": f'{ba["world_kusd"] / 1e6:,.1f}', "bk_t": f'{ba["world_tonnes"] / 1e6:,.1f}', "bk_lead": ba["leader_by_value"],
        "bk_lead_s": pct(ba["exporters_value"][ba["leader_by_value"]]) if ba["leader_by_value"] in ba["exporters_value"] else pct(ba["top_value"][0]["share"]),
        "bk_ir22": num(ib["2022"] / 1000), "bk_ir23": num(ib["2023"] / 1000), "bk_ir24": num(ib["2024"] / 1000),
        "bk_ir22_cn": num(ibc["2022"] / 1000), "bk_ir19": num(ib["2019"] / 1000),
        "bk_mx_us": num(r["mexico_basket_to_us_t"]), "bk_es_de": pct(ba["destinations"]["Spain"]["by_weight"]["Germany"]),
        "bk_es_t": num(ba["destinations"]["Spain"]["tonnes"] / 1000), "us_cel_t": num(usi["celestite"]["total"] / 1000), "us_cel_mx": num(usi["celestite"]["Mexico"] / 1000),
        # markets
        "mk_us_de": pct(mk["United States"]["from_leader_value"]), "mk_us_mx": pct(mk["United States"]["named_value"]["Mexico"]),
        "mk_jp_de": pct(mk["Japan"]["from_leader_value"]), "mk_jp_cn": pct(mk["Japan"]["named_value"]["China"]), "mk_jp_es": pct(mk["Japan"]["named_value"]["Spain"]),
        "mk_kr_de": pct(mk["South Korea"]["from_leader_value"]), "mk_kr_es": pct(mk["South Korea"]["named_value"]["Spain"]),
        "mk_kr_cn": pct(mk["South Korea"]["named_value"]["China"]),
        "mk_in_de": pct(mk["India"]["from_leader_value"]), "mk_in_cn": pct(mk["India"]["named_value"]["China"]), "mk_in_ir": pct(mk["India"]["named_value"]["Iran"]),
        "mk_cn_de": pct(mk["China"]["from_leader_value"]), "mk_cn_mx": pct(mk["China"]["named_value"]["Mexico"]), "mk_cn_mx_w": pct(mk["China"]["named_weight"]["Mexico"]),
        "mk_eu_val": f'{mk["European Union"]["value_kusd"] / 1000:,.1f}', "mk_eu_jp": pct(mk["European Union"]["named_value"]["Japan"]),
        # United States
        "census_carb": num(r["census_us_carbonate_t"]), "baci_carb": num(r["baci_us_carbonate_t"]), "census_carb_de": num(usi["carbonate"]["Germany"] / 1000),
        "census_carb_mx": num(usi["carbonate"]["Mexico"] / 1000),
        "is_de": pct(sal["import_sources_2021_24"]["compounds"]["Germany"]), "is_mx": pct(sal["import_sources_2021_24"]["compounds"]["Mexico"]),
        "cel24": f'{sal["imports_celestite"][3]:,}', "cel25": f'{sal["imports_celestite"][4]:,}', "cel22": f'{sal["imports_celestite"][1]:,}',
        "uv24": f'{sal["celestite_unit_value_usd_t"][3]:,}', "uv25": f'{sal["celestite_unit_value_usd_t"][4]:,}',
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


MINE_WORD = re.compile(r"\bmin(e|es|ed|ing)\b", re.I)


def page_checks(page):
    """No unfilled field; none of the words or dashes the house style excludes outside quotations; and every sentence that
    holds a percentage, a country and a mining word gives Iran's 2024 share of the atlas's store (58%) and nothing else,
    because a site check reads such a sentence as the top miner's share."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("strontium page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    own = re.sub(r"“[^”]*”", " ", body).replace(OLD_TITLE, " ")
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "the world’s", "—", "–", "chokepoint", "monopoly"):
        if word in own.lower():
            raise SystemExit(f"strontium page uses a word or dash the house style excludes: {word}")
    head = re.search(r"<head>.*?</head>", page, flags=re.S).group(0)
    if "the world's" in head.lower() or "—" in head:
        raise SystemExit("strontium page head uses an excluded word or dash")
    whole = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)))
    for sent in re.split(r"(?<=[.;!?])\s", whole):
        if "%" not in sent or not MINE_WORD.search(sent):
            continue
        shares = set(re.findall(r"(\d{1,3}(?:\.\d+)?)\s?%", sent))
        named = [c for c in COUNTRY_WORDS if re.search(r"\b" + re.escape(c) + r"\b", sent)]
        if named and (shares != {TOP_MINER_SHARE} or TOP_MINER not in named):
            raise SystemExit("strontium page has a sentence with a country, a share and a mining word that is not Iran's 58%: " + sent[:240])


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    page = render(inputs, results)
    page_checks(page)
    t = results["trade"]
    ca = t["groups"]["carbonate"]
    b24, u24 = results["bgs_shares"]["2024"], results["usgs_2026_shares_2024"]
    data = {
        "title": "Strontium chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Ferrite magnets, pyrotechnics and drilling fluids (celestite and strontium carbonate)",
            "stage": "Mine (celestite)", "mechanism": "geological",
            "physics": ("Celestite (strontium sulphate) is the ore. USGS writes that large high-grade deposits occur throughout the world but that "
                        "active operations were mainly in China, Iran, Mexico and Spain; many large deposits are uneconomic because of barium and "
                        "calcium impurities, and most producers need at least 90% strontium sulphate. Output is recorded in gross weight on "
                        "different bases (BGS counts Spain as concentrate, USGS close to its strontium sulphate content), and Iran's 2024 figure "
                        "is an estimate in every record"),
            "holder": "Iran (celestite output, on estimates); Germany (strontium carbonate exports)",
            "share": (f'Iran {pct(b24["Iran"])} of the strontium minerals BGS lists for 2024 (BGS estimate of 300,000 t) and {pct(u24["Iran"])} on '
                      f'USGS (estimate of 200,000 t); Germany {pct(ca["exporters_value"]["Germany"])} of {t["year"]} strontium carbonate exports by value '
                      f'(BACI, HS 283692)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../magnet-chain/magnet-chain", "label": "Rare-earth magnet chain"},
                    {"href": "../baryte-chain/baryte-chain", "label": "Baryte chain"},
                    {"href": "../boron-chain/boron-chain", "label": "Boron chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote strontium_chain.json and strontium-chain.html: Iran %s of 2024 strontium minerals (BGS), %s (USGS); carbonate %d: Germany %s by value"
          % (pct(b24["Iran"]), pct(u24["Iran"]), t["year"], pct(ca["exporters_value"]["Germany"])))


if __name__ == "__main__":
    build()
