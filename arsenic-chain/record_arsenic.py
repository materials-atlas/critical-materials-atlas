"""Build the static arsenic study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, BGS, World Mining Data, European Commission, US Census and Eurostat records and
quotations, transcribed and checked on 29 November 2026), article.html.in, out/arsenic_exposure.json (trade by weight
and value and each market's suppliers, written by extract_exposure.py), out/arsenic_trade.json (trade by value,
written earlier by the shared extractor) and, read only, ../out/data.json (the atlas store's arsenic row, to keep
the two consistent). No network access. Run from the repository root:
    python arsenic-chain/record_arsenic.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "arsenic_exposure.json"
TRADE = HERE / "out" / "arsenic_trade.json"
STORE = HERE.parent / "out" / "data.json"
OUT = HERE / "out" / "arsenic_chain.json"
ARTICLE = HERE / "arsenic-chain.html"

MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
TOL = 0.025         # USGS rounds its world totals; country rows must add to them within 2.5%
NAVY, TEAL, INK, RULE = "#15323a", "#0e7c74", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def share(x):
    """A market share for the page: a share that rounds to 100% but is not all is printed as over 99%."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def t(x):
    return f"{round(x):,}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def column(table, year, label):
    """One year of a USGS production table, after checking that the listed rows add to the printed world total."""
    i = table["years"].index(year)
    rows = {k: v[i] for k, v in table["rows"].items()}
    world = table["world"][i]
    if abs(sum(rows.values()) / world - 1) > TOL:
        raise SystemExit(f"arsenic {label} {year}: the USGS country rows do not add to the published world total")
    return {"rows": rows, "world": world, "china": rows["China"], "peru": rows.get("Peru"),
            "china_share": rows["China"] / world, "peru_share": rows["Peru"] / world if rows.get("Peru") else None}


def evaluate(inputs):
    prod = inputs["production"]
    for key in ("mcs2026", "mcs2025", "mcs2024", "mcs2023", "mcs2022", "mcs2021", "mcs2020", "myb2019", "myb2021", "myb2022", "myb2023", "myb2024"):
        for y in prod[key]["years"]:
            column(prod[key], y, key)
    c24, c25 = column(prod["mcs2026"], "2024", "MCS 2026"), column(prod["mcs2026"], "2025", "MCS 2026")
    cap = prod["mcs2026"]["capacity_2025"]
    cap_world = prod["mcs2026"]["world_capacity_2025"]
    if abs(sum(cap.values()) / cap_world - 1) > TOL:
        raise SystemExit("arsenic: the USGS capacity rows do not add to the published world capacity")
    first24 = column(prod["mcs2025"], "2024", "MCS 2025")

    # China's and Peru's shares as first published (the latest year of each summary) and in the latest tables
    series = []
    for y in YEARS:
        f = column(prod[prod["first_published"][y]], y, prod["first_published"][y])
        lt = column(prod[prod["latest"][y]], y, prod["latest"][y])
        series.append({"year": y, "first_source": prod["first_published"][y], "first": f, "latest_source": prod["latest"][y], "latest": lt})
    china_values = sorted({v for key in prod if isinstance(prod[key], dict) and "rows" in prod[key] for v in prod[key]["rows"]["China"]})

    # the other two agencies
    bgs_rows = inputs["production_bgs"]["rows"]
    bgs = {y: {"total": sum(r.values()), "peru": r["Peru"], "china": r["China"], "peru_share": r["Peru"] / sum(r.values()),
               "china_share": r["China"] / sum(r.values())} for y, r in bgs_rows.items()}
    wmd = inputs["production_wmd"]
    for i, y in enumerate(wmd["years"]):
        if abs(sum(v[i] for v in wmd["rows"].values()) - wmd["world"][i]) > 2:
            raise SystemExit(f"arsenic: World Mining Data rows for {y} do not add to its total")
    wi = wmd["years"].index("2024")
    wmd24 = {"peru": wmd["rows"]["Peru"][wi], "china": wmd["rows"]["China"][wi], "world": wmd["world"][wi],
             "peru_share": wmd["rows"]["Peru"][wi] / wmd["world"][wi], "china_share": wmd["rows"]["China"][wi] / wmd["world"][wi]}

    # the atlas store, read only
    store = next(m for m in load(STORE)["materials"] if m["label"] == "arsenic")
    st = {"mined_top": store["mined"][0], "refined_top": store["refined"][0], "eu_china_value": store["china_val"], "eu_china_qty": store["china_qty"],
          "year": store["year"]}

    # trade by weight and value, HS 280480
    ex = load(EXPOSURE)
    years = [str(y) for y in ex["years"]]
    last = years[-1]
    by = ex["by_year"]
    now = by[last]
    leader = now["world_leader"]
    trade_years = {y: {"world_t": by[y]["world"]["tonnes"], "world_usd": by[y]["world"]["usd"],
                       "china_t": by[y]["exporters_all"].get("China", 0.0),
                       "china_share": next((x["share"] for x in by[y]["world"]["top"] if x["name"] == "China"), 0.0),
                       "china_value_share": next((x["value_share"] for x in by[y]["world"]["top_by_value"] if x["name"] == "China"), 0.0)} for y in years}
    markets = {}
    for market in MARKETS:
        rec = now["markets"][market]
        own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
        top = rec["top"][0] if rec["top"] else None
        markets[market] = {"tonnes": rec["tonnes"], "usd": rec["usd"], "from_world_leader": None if own else rec["share_from_world_leader"],
                           "from_china": None if market == "China" else rec["share_from_china"],
                           "from_china_value": None if market == "China" else rec["value_share_from_china"],
                           "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                           "suppliers": {x["name"]: x["share"] for x in rec["top"]},
                           "suppliers_by_value": {x["name"]: x["value_share"] for x in rec["top_by_value"]}}
    exporters = {x["name"]: x for x in now["world"]["top"]}
    by_value = {x["name"]: x for x in now["world"]["top_by_value"]}
    importers = dict((x["name"], x["share"]) for x in now["world"]["importers"])
    basket = ex["basket_by_year"]

    # US and EU customs records
    usc = inputs["us_census"]
    met, tri, acid, wafers = usc["2804800000"]["years"], usc["2811291000"]["years"], usc["2811191000"]["years"], usc["3818000010"]["years"]

    def kshare(rec, c):
        return rec["by_country_kg"].get(c, 0) / rec["kg"] if rec["kg"] else 0.0

    eu = inputs["eu_comext"]
    eum, eut = eu["28048000"]["years"], eu["28112910"]["years"]
    eu_metal = {y: {"t": r["extra_eu_kg"] / 1000, "eur": r["extra_eu_eur"], "china_kg_share": r["by_partner_kg"].get("China", 0) / r["extra_eu_kg"],
                    "china_eur_share": r["by_partner_eur"].get("China", 0) / r["extra_eu_eur"]} for y, r in eum.items()}
    eu24 = eum[last]
    jp_eur_kg = eu24["by_partner_eur"]["Japan"] / eu24["by_partner_kg"]["Japan"]
    cn_eur_kg = eu24["by_partner_eur"]["China"] / eu24["by_partner_kg"]["China"]
    eu_tri = {y: {"t": r["extra_eu_kg"] / 1000, "morocco_t": r["by_partner_kg"].get("Morocco", 0) / 1000,
                  "morocco_share": r["by_partner_kg"].get("Morocco", 0) / r["extra_eu_kg"], "us_t": r["by_partner_kg"].get("United States", 0) / 1000}
              for y, r in eut.items()}
    us_value_24 = met[last]["usd"] + tri[last]["usd"] + acid[last]["usd"]
    ec = inputs["ec2023"]
    us = inputs["united_states"]

    r = {"trade_year": int(last), "years": [int(y) for y in years], "mcs2026_2024": c24, "mcs2026_2025": c25, "mcs2025_2024": first24,
         "capacity_2025": cap, "world_capacity_2025": cap_world, "use_of_capacity_2025": c25["world"] / cap_world,
         "series": series, "china_values_all_tables": china_values, "bgs": bgs, "wmd_2024": wmd24, "atlas_store": st,
         "trade_by_year": trade_years, "markets": markets, "importers": importers, "china_exports": now["china_exports"],
         "eu27_exports_outside_eu_t": now["eu27_exports_outside_eu"], "flows_without_weight": now["world"]["flows_without_weight"],
         "value_without_weight": now["world"]["value_without_weight"],
         "exporters": {k: {kk: v[kk] for kk in ("share", "tonnes", "value_share", "usd_per_kg")} for k, v in exporters.items()},
         "exporters_by_value": {k: {kk: v[kk] for kk in ("value_share", "tonnes", "usd_per_kg")} for k, v in by_value.items()},
         "basket": basket,
         "us_census": {"metal_china_share": {y: kshare(met[y], "China") for y in met}, "trioxide_shares": {y: {c: kshare(tri[y], c) for c in ("China", "South Korea", "Belgium", "Morocco")} for y in tri},
                       "metal_unit_values_last": {c: met[last]["by_country_usd"][c] / met[last]["by_country_kg"][c] for c in ("China", "Japan", "Germany")},
                       "arsenic_lines_usd_last": us_value_24, "wafers_usd": {y: wafers[y]["usd"] for y in wafers}},
         "eu_metal": eu_metal, "eu_metal_unit_values_last": {"Japan": jp_eur_kg, "China": cn_eur_kg}, "eu_trioxide_line": eu_tri}

    sr = {s["year"]: s for s in series}
    us_cn_baci = markets["United States"]["suppliers"]["China"] * markets["United States"]["tonnes"]
    peru_basket = max(basket[y]["producers_exports_t"]["Peru"] for y in basket)
    checks = [
        (round(100 * c24["peru_share"]) == 50 and round(100 * c25["peru_share"]) == 49 and round(100 * c24["china_share"]) == 38
         and round(100 * c25["china_share"]) == 39, "Peru's 50% and 49% or China's 38% and 39% no longer follow from the USGS 2026 table"),
        (china_values == [24000, 25000], "China's figure is no longer 24,000 or 25,000 t in every USGS table read"),
        (all(s["first"]["peru"] is None for s in series if s["year"] in ("2019", "2020")) and all(s["first"]["peru"] for s in series if s["year"] >= "2021"),
         "Peru is no longer absent from the first estimates for 2019 and 2020 and present from 2021"),
        (round(100 * sr["2019"]["first"]["china_share"]) == 73 and round(100 * sr["2020"]["first"]["china_share"]) == 75
         and round(100 * sr["2019"]["latest"]["china_share"]) == 36 and round(100 * sr["2020"]["latest"]["china_share"]) == 46,
         "the first and latest 2019 and 2020 shares for China have changed"),
        (all(0.35 <= s["latest"]["china_share"] <= 0.47 for s in series), "China's share in the latest tables has left the 36% to 46% range described"),
        (sr["2020"]["latest"]["peru"] < 0.75 * prod["mcs2022"]["rows"]["Peru"][0] and sr["2024"]["latest"]["peru"] > sr["2024"]["first"]["peru"],
         "the revisions to Peru's 2020 and 2024 figures no longer run in the directions described"),
        (round(100 * wmd24["peru_share"]) == 51 and st["mined_top"] == {"c": "PE", "v": 51}, "World Mining Data's Peru share or the atlas store's 51% has changed"),
        (round(100 * bgs["2024"]["peru_share"]) == st["refined_top"]["v"] == 50 and st["refined_top"]["c"] == "PE", "the BGS share no longer equals the atlas store's 50%"),
        (wmd24["peru"] == bgs["2024"]["peru"] and all(bgs_rows[y]["Peru"] == wmd["rows"]["Peru"][wmd["years"].index(y)] for y in ("2020", "2022", "2023", "2024")),
         "World Mining Data's Peru figures no longer equal BGS's white arsenic figures"),
        (leader == "China" and 0.8 < trade_years[last]["china_share"] < 0.82 and 0.32 < trade_years[last]["china_value_share"] < 0.34,
         "China's 81% by weight and 33% by value of HS 280480 exports have changed"),
        (all(trade_years[y]["china_share"] > 0.5 for y in years), "China is no longer above half of HS 280480 exports by weight in every year"),
        (exporters["Japan"]["usd_per_kg"] > 50 * exporters["China"]["usd_per_kg"] and by_value["Germany"]["usd_per_kg"] > 100,
         "Japan's and Germany's average customs values are no longer far above China's"),
        (share(markets["United States"]["from_china"]) == share(markets["Japan"]["from_china"]) == "95%"
         and all(share(markets[k]["from_china"]) == "over 99%" for k in ("South Korea", "India")),
         "the United States and Japan no longer bought 95%, or South Korea and India over 99%, by weight from China"),
        (0.6 < markets["European Union"]["from_china"] < 0.7 and markets["European Union"]["suppliers"].get("Malaysia", 0) > 0.3,
         "BACI's EU figures (China about two-thirds, Malaysia about a third) have changed"),
        ("Malaysia" not in eum[last]["by_partner_kg"] and eu_metal[last]["china_kg_share"] > 0.995, "Eurostat's EU record now shows Malaysia, or China below 99.5%"),
        (abs(100 * eu_metal[last]["china_eur_share"] - st["eu_china_value"]) < 0.05 and abs(100 * eu_metal[last]["china_kg_share"] - st["eu_china_qty"]) < 0.05,
         "the Eurostat shares no longer match the atlas store's 85.9% and 99.8%"),
        (markets["Japan"]["suppliers_by_value"].get("Germany", 0) > 0.8, "Germany no longer has over 80% of Japan's arsenic imports by value"),
        (abs(us_cn_baci / (met[last]["by_country_kg"]["China"] / 1000) - 1) < 0.05, "BACI's US imports from China no longer match the Census record within 5%"),
        (abs(tri[last]["by_country_kg"]["China"] / 1000 - 3980) < 5 and abs(tri[last]["kg"] / 1000 - 5550) < 5, "the Census trioxide record no longer matches the 2024 yearbook table"),
        (kshare(tri["2025"], "China") > 0.8 and tri["2025"]["by_country_kg"].get("Morocco", 0) == 0 and kshare(tri["2020"], "Morocco") > 0.3,
         "the US trioxide supplier pattern (China over 80% in 2025, Morocco from over 30% in 2020 to none) has changed"),
        (peru_basket < 5, "Peru now records exports under HS 281129"),
        (basket[last]["world_t"] > 4 * c24["world"] and basket[last]["us_imports_from_china_t"] > 4 * tri[last]["by_country_kg"]["China"] / 1000,
         "the basket is no longer several times world trioxide output or US trioxide imports from China"),
        (0.5 < eu_tri[last]["morocco_share"] < 0.65 and eu_tri["2025"]["morocco_share"] > 0.9, "Morocco's share of the EU trioxide line has changed"),
        (wafers[last]["usd"] > 10 * us_value_24, "US imports of doped GaAs wafers are no longer over ten times the arsenic lines by value"),
        (ec["annex1"]["eu_sourcing"]["Belgium"] != ec["annex8_eu_sourcing_processing"]["Belgium"], "the Commission's annexes no longer disagree"),
        (us["net_import_reliance"][-1] == 1.0 and us["imports_total_t"][3] != us["myb2024_total_2024_t"], "the US reliance or the two 2024 import totals have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("arsenic page text no longer matches the data: " + message)
    return r


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_series(r):
    """China's share of world arsenic trioxide output, as first published and in the latest USGS tables."""
    left, plot, bar, gap, step, head = 52, 380, 12, 2, 32, 26
    body, y = [], 4
    body.append(f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{y + 9}" fill="{INK}">as first published</text>'
                f'<rect x="{left + 140}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 154}" y="{y + 9}" fill="{INK}">latest USGS table</text>')
    y += head
    for s in r["series"]:
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{s["year"]}</text>')
        for i, (v, colour, lab) in enumerate(((s["first"]["china_share"], NAVY, "as first published"), (s["latest"]["china_share"], TEAL, "latest USGS table"))):
            w = max(v * plot, 1.0)
            yy = y + i * (bar + gap)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{s["year"]}, {lab}: China {pct(v)} '
                        f'of world arsenic trioxide output</title></rect><text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{pct(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share of world arsenic trioxide output, as first published and in the latest USGS tables, 2019 to 2025" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="{head}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_markets(r):
    """Share of each market's HS 280480 imports bought from China, by weight and by value, last year."""
    left, plot, bar, gap, step, head = 118, 300, 12, 2, 32, 26
    last = r["trade_year"]
    body, y = [], 4
    body.append(f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{y + 9}" fill="{INK}">by weight</text>'
                f'<rect x="{left + 90}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 104}" y="{y + 9}" fill="{INK}">by value</text>')
    y += head
    for market in MARKETS[:-1]:
        m = r["markets"][market]
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
        for i, (v, colour, lab) in enumerate(((m["from_china"], NAVY, "by weight"), (m["from_china_value"], TEAL, "by value"))):
            w = max(v * plot, 1.0)
            yy = y + i * (bar + gap)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(market)}, {last}: {share(v)} '
                        f'of arsenic imports (HS 280480) from China, {lab}</title></rect><text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{share(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Share of each market\'s arsenic imports bought from China, by weight and by value, {last}" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="{head}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def title(r):
    return (f'Arsenic: Peru produced {pct(r["mcs2026_2024"]["peru_share"])} of arsenic trioxide in 2024, and China shipped '
            f'{pct(r["trade_by_year"][str(r["trade_year"])]["china_share"])} of traded arsenic metal by weight')


def deck(r):
    c24, ty, m = r["mcs2026_2024"], r["trade_by_year"][str(r["trade_year"])], r["markets"]
    first19 = r["series"][0]["first"]["china_share"]
    return (f'USGS estimates put Peru at {pct(c24["peru_share"])} and China at {pct(c24["china_share"])} of the {t(c24["world"])} tonnes of arsenic trioxide '
            f'produced in 2024. China\'s figure is an estimate that has stayed at 24,000 or 25,000 tonnes in every USGS table read, and the fall in its share '
            f'from {pct(first19)} came from adding Peru to the count. No agency reports arsenic metal output by country. In {r["trade_year"]} China supplied '
            f'{pct(ty["china_share"])} of world exports of arsenic metal by weight and {pct(ty["china_value_share"])} by value; the United States and Japan '
            f'bought {share(m["United States"]["from_china"])} of their arsenic metal by weight from China, and South Korea and India over 99%.')


def render(inputs, r):
    src, q0, ctl, cls, ec, us = inputs["sources"], inputs["quotes"], inputs["controls"], inputs["classification"], inputs["ec2023"], inputs["united_states"]
    c24, c25, f24, cap = r["mcs2026_2024"], r["mcs2026_2025"], r["mcs2025_2024"], r["capacity_2025"]
    last = r["trade_year"]
    ty, m, ex, xv = r["trade_by_year"], r["markets"], r["exporters"], r["exporters_by_value"]
    usc, eu_m, eu_t, bk = r["us_census"], r["eu_metal"], r["eu_trioxide_line"], r["basket"]
    census = inputs["us_census"]

    def q(key):
        return escape(q0[key], quote=False)

    order = ["Peru", "China", "Morocco", "Belgium", "Russia", "Japan"]
    prod_rows = []
    for c in order:
        a, b = c24["rows"][c], c25["rows"][c]
        prod_rows.append(row(c, [t(a), pct(a / c24["world"], 1 if a / c24["world"] < 0.01 else 0), t(b) if b else "none",
                                 pct(b / c25["world"], 1 if b / c25["world"] < 0.01 else 0) if b else "none", t(cap[c]), t(f24["rows"][c])]))
    prod_rows.append(row("World (USGS, rounded)", [t(c24["world"]), "100%", t(c25["world"]), "100%", t(r["world_capacity_2025"]), t(f24["world"])]))
    label = {"mcs2020": "Summaries 2020", "mcs2021": "Summaries 2021", "mcs2022": "Summaries 2022", "mcs2023": "Summaries 2023", "mcs2024": "Summaries 2024",
             "mcs2025": "Summaries 2025", "mcs2026": "Summaries 2026", "myb2023": "Yearbook 2023 tables", "myb2024": "Yearbook 2024 tables"}
    series_rows = [row(s["year"], [label[s["first_source"]], "not listed" if s["first"]["peru"] is None else t(s["first"]["peru"]), t(s["first"]["world"]),
                                   pct(s["first"]["china_share"]), label[s["latest_source"]], t(s["latest"]["peru"]), t(s["latest"]["world"]),
                                   pct(s["latest"]["china_share"])]) for s in r["series"]]
    bgs, wmd = r["bgs"], r["wmd_2024"]
    stage_rows = [
        row("USGS, Summaries 2026", ["Arsenic trioxide, gross weight, all estimates", "2024", pct(c24["peru_share"]), pct(c24["china_share"]), f'{t(c24["world"])} t, rounded world total'], numeric=False),
        row("British Geological Survey", ["White arsenic (arsenic trioxide)", "2024", pct(bgs["2024"]["peru_share"]), pct(bgs["2024"]["china_share"]), f'{t(bgs["2024"]["total"])} t, sum of listed countries'], numeric=False),
        row("World Mining Data 2026", ["Not stated", "2024", pct(wmd["peru_share"]), pct(wmd["china_share"]), f'{t(wmd["world"])} t, the sheet\'s total'], numeric=False),
        row("European Commission, 2023 study", ["Processing", "2016-2020", pct(ec["annex7_global_processing"]["Peru"]), pct(ec["annex7_global_processing"]["China"]), "annexes 1 and 7, shares of global supply"], numeric=False),
    ]

    def cell(market):
        x = m[market]
        if x["from_world_leader"] is None:
            return "own exporter"
        text = share(x["from_world_leader"])
        if x["largest_supplier"] != "China":
            text += f' ({x["largest_supplier"]} {share(x["largest_supplier_share"])})'
        return text

    exposure_rows = [row("Arsenic (HS 280480)", [t(ty[str(last)]["world_t"]), f'China {pct(ty[str(last)]["china_share"])}'] + [cell(k) for k in MARKETS])]
    tonnes_rows = [row(y, [t(ty[str(y)]["world_t"]), t(ty[str(y)]["china_t"]), pct(ty[str(y)]["china_share"]), f'{ty[str(y)]["world_usd"] / 1e6:,.1f}',
                           pct(ty[str(y)]["china_value_share"])]) for y in r["years"]]

    def cyear(line, y):
        return census[line]["years"][str(y)]
    us_rows = []
    for y in ("2020", "2023", "2024", "2025"):
        g = cyear("2811291000", y)
        cs = r["us_census"]["trioxide_shares"][y]
        us_rows.append(row(y, [t(g["kg"] / 1000), pct(cs["China"]), pct(cs["South Korea"]) if cs["South Korea"] else "none", pct(cs["Belgium"]),
                               pct(cs["Morocco"], 1 if 0 < cs["Morocco"] < 0.01 else 0) if cs["Morocco"] else "none",
                               t(cyear("2804800000", y)["kg"] / 1000), pct(r["us_census"]["metal_china_share"][y])]))
    eu_rows = [row(y, [t(eu_m[y]["t"]), share(eu_m[y]["china_kg_share"]), pct(eu_m[y]["china_eur_share"]), t(eu_t[y]["t"]), t(eu_t[y]["morocco_t"]),
                       share(eu_t[y]["morocco_share"])]) for y in ("2019", "2021", "2023", "2024", "2025")]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    fmt = {"us_t": t(ex["United States"]["tonnes"]), "last": last}
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead_v = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'Arsenic ({code})', f'USD {item["world_usd"] / 1e6:,.1f} million', lead_v, inputs["trade_boundaries"][code].format(**fmt))
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    sr = {s["year"]: s for s in r["series"]}
    cnx = ", ".join(f'{x["name"]} {pct(x["share"])}' for x in r["china_exports"]["top"][:3])
    uy = us["years"]
    src26 = us["import_sources_2021_2024"]
    values = {
        "title": escape(title(r)), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": last,
        "prod_rows": "\n".join(prod_rows), "series_rows": "\n".join(series_rows), "stage_rows": "\n".join(stage_rows),
        "exposure_rows": "\n".join(exposure_rows), "tonnes_rows": "\n".join(tonnes_rows), "us_rows": "\n".join(us_rows), "eu_rows": "\n".join(eu_rows),
        "chart_series": chart_series(r), "chart_markets": chart_markets(r),
        "pe24": pct(c24["peru_share"]), "pe25": pct(c25["peru_share"]), "cn24": pct(c24["china_share"]), "cn25": pct(c25["china_share"]),
        "ma24": pct(c24["rows"]["Morocco"] / c24["world"]), "pe24_t": t(c24["peru"]), "pe25_t": t(c25["peru"]), "w24": t(c24["world"]), "w25": t(c25["world"]),
        "cn_t": t(c24["china"]), "ma24_t": t(c24["rows"]["Morocco"]), "ma25_t": t(c25["rows"]["Morocco"]),
        "pe24_first": t(f24["rows"]["Peru"]), "w24_first": t(f24["world"]), "cap_w": t(r["world_capacity_2025"]), "cap_pe": t(cap["Peru"]), "cap_cn": t(cap["China"]),
        "cap_ru": t(cap["Russia"]), "cap_use": pct(r["use_of_capacity_2025"]),
        "f19": pct(sr["2019"]["first"]["china_share"]), "f20": pct(sr["2020"]["first"]["china_share"]), "f21": pct(sr["2021"]["first"]["china_share"]),
        "f19_w": t(sr["2019"]["first"]["world"]), "l19": pct(sr["2019"]["latest"]["china_share"]), "l19_w": t(sr["2019"]["latest"]["world"]),
        "l19_pe": t(sr["2019"]["latest"]["peru"]), "l20": pct(sr["2020"]["latest"]["china_share"]),
        "pe20_first": t(sr["2020"]["first"]["peru"]) if sr["2020"]["first"]["peru"] else "", "pe20_mcs22": t(inputs["production"]["mcs2022"]["rows"]["Peru"][0]),
        "pe20_latest": t(sr["2020"]["latest"]["peru"]), "pe21_first": t(sr["2021"]["first"]["peru"]), "pe21_myb23": t(inputs["production"]["myb2023"]["rows"]["Peru"][2]), "pe21_latest": t(sr["2021"]["latest"]["peru"]),
        "l_lo": pct(min(s["latest"]["china_share"] for s in r["series"])), "l_hi": pct(max(s["latest"]["china_share"] for s in r["series"])),
        "q_peru_absent": q("peru_absent"), "q_leaders_2022": q("leaders_2022"), "q_chile_mexico": q("chile_mexico"), "q_leaders": q("leaders"),
        "q_estimated": q("estimated"), "q_metal_nodata": q("metal_nodata"), "q_reduction": q("reduction"), "q_metal_leader": q("metal_leader"),
        "q_residues": q("residues"), "q_hosts": q("hosts"), "q_china_ore": q("china_ore"), "q_morocco": q("morocco"), "q_reserves": q("reserves"),
        "q_ec_byproduct": q("ec_byproduct"), "q_high_purity": q("high_purity"), "q_gaas_uses": q("gaas_uses"), "q_noise": q("noise"),
        "q_gaas_shares": q("gaas_shares"), "q_no_subs": q("no_subs"), "q_gan": q("gan"), "q_gaas_value": q("gaas_value"),
        "q_us_none": q("us_none"), "q_us_use": q("us_use"), "q_cca": q("cca"), "q_cca_acid": q("cca_acid"), "q_metal_uses": q("metal_uses"),
        "q_import_value": q("import_value"), "q_us_exports": q("us_exports"), "q_us_imports_2025": q("us_imports_2025"), "q_no_recovery": q("no_recovery"),
        "q_ec_critical": q("ec_critical"), "q_ec_belgium": q("ec_belgium"),
        "bgs_pe24": pct(bgs["2024"]["peru_share"]), "bgs_cn24": pct(bgs["2024"]["china_share"]), "bgs_w24": t(bgs["2024"]["total"]),
        "bgs_pe19": t(bgs["2019"]["peru"]), "bgs_cn19": pct(bgs["2019"]["china_share"]), "bgs_pe24_t": t(bgs["2024"]["peru"]),
        "wmd_pe24": pct(wmd["peru_share"]), "wmd_w24": t(wmd["world"]), "wmd_cn24": pct(wmd["china_share"]),
        "store_mined": f'{r["atlas_store"]["mined_top"]["v"]}%', "store_refined": f'{r["atlas_store"]["refined_top"]["v"]}%',
        "ec_cn": pct(ec["annex1"]["global"]["China"]), "ec_pe": pct(ec["annex1"]["global"]["Peru"]), "ec_ma": pct(ec["annex1"]["global"]["Morocco"]),
        "ec_a1_be": pct(ec["annex1"]["eu_sourcing"]["Belgium"]), "ec_a1_cn": pct(ec["annex1"]["eu_sourcing"]["China"]),
        "ec_a8_uk": pct(ec["annex8_eu_sourcing_processing"]["United Kingdom"]), "ec_a8_be": pct(ec["annex8_eu_sourcing_processing"]["Belgium"]),
        "ec_a8_cn": pct(ec["annex8_eu_sourcing_processing"]["China"]), "ec_a8_ma": pct(ec["annex8_eu_sourcing_processing"]["Morocco"]),
        "ec_ir": pct(ec["annex1"]["import_reliance"]), "ec_eol": pct(ec["annex1"]["eol_rir"]), "ec_sr": ec["annex2"]["supply_risk"], "ec_ei": ec["annex2"]["economic_importance"],
        "x_w_t": t(ty[str(last)]["world_t"]), "x_w_usd": f'{ty[str(last)]["world_usd"] / 1e6:.1f}', "x_cn_w": pct(ty[str(last)]["china_share"]),
        "x_cn_v": pct(ty[str(last)]["china_value_share"]), "x_cn_t": t(ty[str(last)]["china_t"]), "x_cn19": pct(ty["2019"]["china_share"]),
        "uv_cn": f'{ex["China"]["usd_per_kg"]:.2f}', "uv_jp": f'{ex["Japan"]["usd_per_kg"]:.0f}', "uv_de": f'{xv["Germany"]["usd_per_kg"]:.0f}',
        "uv_fr": f'{xv["France"]["usd_per_kg"]:.0f}', "jp_t": t(ex["Japan"]["tonnes"]), "jp_v": pct(ex["Japan"]["value_share"]), "de_t": f'{xv["Germany"]["tonnes"]:.1f}',
        "de_v": pct(xv["Germany"]["value_share"]), "fr_v": pct(xv["France"]["value_share"]),
        "my_x": pct(ex["Malaysia"]["share"]), "be_x": pct(ex["Belgium"]["share"]), "us_x": pct(ex["United States"]["share"]), "us_x_t": t(ex["United States"]["tonnes"]),
        "nl_x": pct(ex["Netherlands"]["share"]), "eu_x_t": t(r["eu27_exports_outside_eu_t"]),
        "imp_in": pct(r["importers"]["India"]), "imp_us": pct(r["importers"]["United States"]), "cnx": cnx,
        "nw_flows": pct(r["flows_without_weight"]), "nw_value": pct(r["value_without_weight"], 1),
        "m_us": share(m["United States"]["from_china"]), "m_us_v": pct(m["United States"]["from_china_value"]), "m_us_t": t(m["United States"]["tonnes"]),
        "m_jp": share(m["Japan"]["from_china"]), "m_jp_de_v": pct(m["Japan"]["suppliers_by_value"]["Germany"]), "m_jp_t": t(m["Japan"]["tonnes"]),
        "m_kr": share(m["South Korea"]["from_china"]), "m_in": share(m["India"]["from_china"]), "m_in_t": t(m["India"]["tonnes"]),
        "m_eu": pct(m["European Union"]["from_china"]), "m_eu_my": pct(m["European Union"]["suppliers"]["Malaysia"]), "m_eu_t": t(m["European Union"]["tonnes"]),
        "eu_t24": t(eu_m[str(last)]["t"]), "eu_cn_kg24": share(eu_m[str(last)]["china_kg_share"]), "eu_cn_eur24": pct(eu_m[str(last)]["china_eur_share"]),
        "eu_cn_eur24_1": pct(eu_m[str(last)]["china_eur_share"], 1), "eu_cn_kg24_1": pct(eu_m[str(last)]["china_kg_share"], 1),
        "eu_uv_cn": f'{r["eu_metal_unit_values_last"]["China"]:.1f}', "eu_uv_jp": f'{r["eu_metal_unit_values_last"]["Japan"]:.0f}',
        "eu_jp_kg": t(inputs["eu_comext"]["28048000"]["years"][str(last)]["by_partner_kg"]["Japan"]),
        "eut24": t(eu_t[str(last)]["t"]), "eut24_ma": t(eu_t[str(last)]["morocco_t"]), "eut24_ma_s": pct(eu_t[str(last)]["morocco_share"]),
        "eut24_us": t(eu_t[str(last)]["us_t"]), "eut25_ma_s": pct(eu_t["2025"]["morocco_share"]), "eut25_ma": t(eu_t["2025"]["morocco_t"]),
        "bk_w_t": t(bk[str(last)]["world_t"]), "bk_ratio": f'{bk[str(last)]["world_t"] / c24["world"]:.0f}', "bk_cn_us": t(bk[str(last)]["us_imports_from_china_t"]),
        "bk_ma": t(bk[str(last)]["producers_exports_t"]["Morocco"]), "bk_cn_x": t(bk[str(last)]["producers_exports_t"]["China"]),
        "tri24_t": t(cyear("2811291000", last)["kg"] / 1000), "tri24_cn_t": t(cyear("2811291000", last)["by_country_kg"]["China"] / 1000),
        "tri24_cn": pct(usc["trioxide_shares"][str(last)]["China"]), "tri24_kr": pct(usc["trioxide_shares"][str(last)]["South Korea"]),
        "tri24_kr_t": t(cyear("2811291000", last)["by_country_kg"]["South Korea"] / 1000),
        "tri24_be": pct(usc["trioxide_shares"][str(last)]["Belgium"]), "tri25_cn": pct(usc["trioxide_shares"]["2025"]["China"]),
        "tri20_ma": pct(usc["trioxide_shares"]["2020"]["Morocco"]), "tri20_ma_t": t(cyear("2811291000", 2020)["by_country_kg"]["Morocco"] / 1000),
        "tri24_ma_t": t(cyear("2811291000", last)["by_country_kg"]["Morocco"] / 1000),
        "met24_t": t(cyear("2804800000", last)["kg"] / 1000), "met24_cn": pct(usc["metal_china_share"][str(last)], 1), "met25_cn": pct(usc["metal_china_share"]["2025"]),
        "met24_cn_t": t(cyear("2804800000", last)["by_country_kg"]["China"] / 1000),
        "uvus_cn": f'{usc["metal_unit_values_last"]["China"]:.2f}', "uvus_jp": f'{usc["metal_unit_values_last"]["Japan"]:.0f}', "uvus_de": f'{usc["metal_unit_values_last"]["Germany"]:.0f}',
        "acid24_t": t(cyear("2811191000", last)["kg"] / 1000),
        "wf24": f'{usc["wafers_usd"][str(last)] / 1e6:.0f}', "as_lines24": f'{usc["arsenic_lines_usd_last"] / 1e6:.0f}',
        "us_nir": pct(us["net_import_reliance"][-1]), "us_met24": t(us["imports_metal_t"][uy.index("2024")]), "us_cmp24": t(us["imports_compounds_t"][uy.index("2024")]),
        "us_tot24": t(us["imports_total_t"][uy.index("2024")]), "us_tot24_myb": t(us["myb2024_total_2024_t"]), "us_tot25": t(us["imports_total_t"][uy.index("2025")]),
        "us_p24": f'{us["price_usd_lb"][uy.index("2024")]:.2f}', "us_p25": f'{us["price_usd_lb"][uy.index("2025")]:.2f}',
        "us_src_tri": ", ".join(f'{k} {pct(v)}' for k, v in src26["arsenic_trioxide"].items() if k != "other"),
        "us_src_met": ", ".join(f'{k} {pct(v)}' for k, v in src26["arsenic_metal"].items() if k != "other"),
        "us_src_all": ", ".join(f'{k} {pct(v)}' for k, v in src26["all_forms"].items() if k != "other"),
        "q23_gaas": escape(ctl["no23_gaas_zh"], quote=False), "q23_gaas_en": escape(ctl["no23_gaas_en"], quote=False),
        "q23_ingaas": escape(ctl["no23_ingaas_zh"], quote=False), "q23_ingaas_en": escape(ctl["no23_ingaas_en"], quote=False),
        "q23_lic": escape(ctl["no23_licence_zh"], quote=False), "q23_lic_en": escape(ctl["no23_licence_en"], quote=False),
        "q46_2": escape(ctl["no46_clause2_zh"], quote=False), "q46_2_en": escape(ctl["no46_clause2_en"], quote=False),
        "q59": escape(ctl["no59_zh"], quote=False), "q59_en": escape(ctl["no59_en"], quote=False),
        "hs_note8": escape(cls["ch28_note8"], quote=False),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels_src = {"mcs2026": "USGS, arsenic, 2026 edition", "mcs2025": "USGS, arsenic, 2025 edition", "mcs2024": "USGS, arsenic, 2024 edition",
                  "mcs2022": "USGS, arsenic, 2022 edition", "mcs2021": "USGS, arsenic, 2021 edition", "mcs2020": "USGS, arsenic, 2020 edition",
                  "myb2019": "USGS Minerals Yearbook 2019 tables", "myb2021": "USGS Minerals Yearbook 2021, arsenic", "myb2023": "USGS Minerals Yearbook 2023 tables",
                  "myb2024": "USGS Minerals Yearbook 2024 tables", "mcs2026_gallium": "USGS, gallium, 2026 edition", "bgs": "British Geological Survey",
                  "wmd": "World Mining Data 2026", "ec2023": "European Commission, 2023 study", "mofcom_2023_23": "Announcement 2023 No. 23",
                  "mofcom_2024_46": "Announcement 2024 No. 46", "mofcom_2025_72": "Announcement 2025 No. 72", "mofcom_2026_59": "Announcement 2026 No. 59",
                  "mofcom_2025_10": "Announcement 2025 No. 10", "wco_ch28": "HS 2017, chapter 28", "wco_ch38": "HS 2017, chapter 38",
                  "census": "US Census Bureau", "comext": "Eurostat Comext", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels_src.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    c24, ty = results["mcs2026_2024"], results["trade_by_year"]
    last = str(results["trade_year"])
    data = {
        "title": "Arsenic chain", "h1": title(results), "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Gallium arsenide · alloys · wood preservatives", "stage": "Arsenic trioxide recovery (by-product); arsenic metal",
            "mechanism": "byproduct",
            "physics": ("Arsenic is recovered as arsenic trioxide from copper, gold and lead smelting and from cobalt-arsenide ore, and output is counted only as trioxide. "
                        "China's figure is a USGS estimate that has stayed at 24,000 or 25,000 t since 2015; no agency reports arsenic metal output by country, and trade records show China as the main exporter of the metal"),
            "holder": "Peru · China (trioxide); China (metal exports)",
            "share": (f'Peru {pct(c24["peru_share"])}, China {pct(c24["china_share"])} of arsenic trioxide output (2024, USGS estimates); '
                      f'China {pct(ty[last]["china_share"])} of HS 280480 arsenic exports by weight ({last}, BACI)'),
            "control": "None found on arsenic itself; gallium arsenide needs a Chinese export licence (Announcement 2023 No. 23)",
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote arsenic_chain.json and arsenic-chain.html: Peru %s and China %s of arsenic trioxide (2024), China %s of HS 280480 exports by weight (%s)"
          % (pct(c24["peru_share"]), pct(c24["china_share"]), pct(ty[last]["china_share"]), last))


if __name__ == "__main__":
    build()
