"""Build the static tellurium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, British Geological Survey, European Commission, IEA and Fraunhofer ISE figures and
quotations, company statements, the Chinese export-control text, and the US Census and Eurostat records for the
tellurium tariff lines, transcribed and checked on 29 November 2026), article.html.in, out/tellurium_trade.json
(trade by value for the HS 280450 basket, written by an earlier extract and left unchanged) and out/tellurium_exposure.json
(the basket by value and weight and six markets' suppliers, written by extract_exposure.py). No network access. Run
from the repository root:
    python tellurium-chain/record_tellurium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "tellurium_trade.json"
EXPOSURE = HERE / "out" / "tellurium_exposure.json"
OUT = HERE / "out" / "tellurium_chain.json"
ARTICLE = HERE / "tellurium-chain.html"

TITLE = ("China made 76% of estimated refined tellurium in 2024 and 45% of refined copper; by value the EU bought "
         "tellurium mainly from China and Canada, the United States from Canada")
DECK = ("Tellurium is recovered from the slimes of copper refining, and USGS estimates refinery output, not mine output. "
        "Its summaries put China at 53% of output for 2022 and 80% for 2025, but its revised figures give China 76% for 2022, "
        "so most of that rise is a revision. By weight, China supplied 36% of the tellurium the EU imported in 2024 and 1% of "
        "the much smaller amount the United States imported.")
YEARS_REV = ("2019", "2020", "2021", "2022", "2023", "2024")
EU_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
US_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
TELLURIUM_PRICED_EUR_KG = 50.0   # partners whose shipments average above this are priced near the Rotterdam price USGS reports


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def t(kg, places=1):
    return f"{kg / 1000:,.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def listing(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def evaluate(inputs):
    pr = inputs["production"]
    m26 = pr["mcs2026"]
    rows24, rows25 = m26["refinery"]["2024"], m26["refinery"]["2025"]
    s24, s25 = sum(rows24.values()), sum(rows25.values())
    refined = {"2024": {"rows_t": s24, "china_share": rows24["China"] / s24, "shares": {k: v / s24 for k, v in rows24.items()}},
               "2025": {"rows_t": s25, "china_share": rows25["China"] / s25, "shares": {k: v / s25 for k, v in rows25.items()}},
               "capacity_china_share": m26["capacity"]["China"] / m26["capacity"]["world"]}
    # first estimates (next January's summary) against the latest series (2023 yearbook tables; 2026 summary for 2024)
    t7 = pr["myb2023_table7_kg"]
    rev = {}
    for y in YEARS_REV:
        fe = pr["first_estimates"][y]
        f_rows = sum(fe["rows"].values())
        if y == "2024":
            l_cn, l_w = rows24["China"], s24
        else:
            l_cn, l_w = t7["rows"]["China"][y] / 1000, t7["total"][y] / 1000
        rev[y] = {"first_edition": fe["edition"], "first_china": fe["rows"]["China"], "first_world": f_rows, "first_share": fe["rows"]["China"] / f_rows,
                  "latest_china": l_cn, "latest_world": l_w, "latest_share": l_cn / l_w, "china_ratio": l_cn / fe["rows"]["China"],
                  "stated_first_share": fe.get("china_share_stated")}
    ratios_2023 = [rev[y]["china_ratio"] for y in ("2020", "2021", "2022", "2023")]
    bgs = pr["bgs"]["years"]
    bgs24 = {"total": sum(bgs["2024"].values()), "china_share": bgs["2024"]["China"] / sum(bgs["2024"].values())}
    bgs_same = all(bgs[y]["China"] == (t7["rows"]["China"][y] / 1000 if y != "2024" else rows24["China"]) for y in bgs)
    ec = pr["ec_crm_2023"]

    cu = inputs["copper"]
    cu24 = cu["refined_2024"]
    copper = {k: v / cu["world_refined_2024"] for k, v in cu24.items()}
    ew = {k: v["electrowon"] / v["total"] for k, v in cu["refinery_2022_t"].items() if k != "note"}
    secondary_2022 = cu["refinery_2022_t"]["World"]["secondary"] / cu["refinery_2022_t"]["World"]["total"]

    uses = inputs["uses"]
    sol = inputs["solar"]
    fr = sol["fraunhofer_production_2025_gwp"]
    thin_share = fr["Thin film"] / fr["Total"]

    # US Census, tellurium line
    uc = inputs["us_census"]
    us = {}
    for y in US_YEARS:
        r = uc["tellurium"][y]
        kg = r["by_country_kg"]
        us[y] = {"kg": r["kg"], "usd": r["usd"], "unit_value": r["usd"] / r["kg"], "months": r["months"],
                 "china_share": kg.get("China", 0) / r["kg"], "china_kg": kg.get("China", 0),
                 "shares": {c: v / r["kg"] for c, v in kg.items()}, "top": sorted(kg.items(), key=lambda kv: -kv[1])[:3]}
    period = ("2021", "2022", "2023", "2024")
    ptot = sum(uc["tellurium"][y]["kg"] for y in period)
    usgs_src = inputs["usgs_us"]["import_sources_2021_2024"]
    reproduced = {c: sum(uc["tellurium"][y]["by_country_kg"].get(c, 0) for y in period) / ptot for c in usgs_src if c != "Other"}
    totals_gap_t = {y: uc["tellurium"][y]["kg"] / 1000 - inputs["usgs_us"]["imports_t"][y] for y in period}
    b24 = uc["boron"]["2024"]
    us_basket = {"tellurium_value_share": uc["tellurium"]["2024"]["usd"] / (uc["tellurium"]["2024"]["usd"] + b24["usd"]),
                 "boron_germany_share_kg": b24["by_country_kg"].get("Germany", 0) / b24["kg"],
                 "tellurium_germany_kg": uc["tellurium"]["2024"]["by_country_kg"].get("Germany", 0)}
    cm = uc["tellurium_china_monthly_kg"]
    us_cn_months = {"2025": {m: v for m, v in cm.items() if m.startswith("2025")}, "2026": {m: v for m, v in cm.items() if m.startswith("2026")}}

    # Eurostat, tellurium line, imports from outside the EU
    ei = inputs["eu_comext"]
    eu = {}
    for y in EU_YEARS:
        r = ei["tellurium"][y]
        kg, eur = r["by_partner_kg"], r["by_partner_eur"]
        priced = sum(v for c, v in kg.items() if v and eur.get(c, 0) / v >= TELLURIUM_PRICED_EUR_KG)
        eu[y] = {"kg": r["extra_eu_kg"], "eur": r["extra_eu_eur"], "unit_value": r["extra_eu_eur"] / r["extra_eu_kg"],
                 "china_share": kg.get("China", 0) / r["extra_eu_kg"], "china_value_share": eur.get("China", 0) / r["extra_eu_eur"],
                 "shares": {c: v / r["extra_eu_kg"] for c, v in kg.items()}, "value_shares": {c: v / r["extra_eu_eur"] for c, v in eur.items()},
                 "unit_values": {c: eur.get(c, 0) / v for c, v in kg.items() if v}, "kg_by_partner": kg,
                 "top": sorted(kg.items(), key=lambda kv: -kv[1])[:3], "priced_kg": priced,
                 "exports_kg": ei["tellurium_exports_extra_eu"][y]["extra_eu_kg"], "exports_eur": ei["tellurium_exports_extra_eu"][y]["extra_eu_eur"]}
    eu_basket = {"tellurium_value_share": ei["tellurium"]["2024"]["extra_eu_eur"] / ei["basket_2024"]["extra_eu_eur"],
                 "tellurium_weight_share": ei["tellurium"]["2024"]["extra_eu_kg"] / ei["basket_2024"]["extra_eu_kg"]}
    de_share = ei["germany_2024_from_outside_eu"]["kg"] / ei["tellurium"]["2024"]["extra_eu_kg"]
    fall = {c: 1 - eu["2025"]["kg_by_partner"].get(c, 0) / eu["2024"]["kg_by_partner"][c] for c in ("China", "Canada", "Philippines")}
    fall["total"] = 1 - eu["2025"]["kg"] / eu["2024"]["kg"]
    uv_change = {c: eu["2025"]["unit_values"][c] / eu["2024"]["unit_values"][c] - 1 for c in ("China", "Canada")}
    net_importer = all(eu[y]["eur"] > eu[y]["exports_eur"] for y in EU_YEARS) and ei["tellurium"]["2018"]["extra_eu_eur"] > ei["tellurium_exports_extra_eu"]["2018"]["extra_eu_eur"]
    eu_1720 = {"imp_lo": min(ei["tellurium"][y]["extra_eu_eur"] for y in ("2017", "2018", "2019", "2020")),
               "imp_hi": max(ei["tellurium"][y]["extra_eu_eur"] for y in ("2017", "2018", "2019", "2020")),
               "exp_lo": min(ei["tellurium_exports_extra_eu"][y]["extra_eu_eur"] for y in ("2017", "2018", "2019", "2020")),
               "exp_hi": max(ei["tellurium_exports_extra_eu"][y]["extra_eu_eur"] for y in ("2017", "2018", "2019", "2020"))}

    # BACI basket (trade by value, frozen) and exposure (value and weight)
    trade = load(TRADE)
    ex = load(EXPOSURE)
    e24 = ex["by_year"]["2024"]
    t24 = trade["years_data"]["2024"]["280450"]
    basket = {"world_usd": t24["world_usd"], "leader": e24["world_leader_by_value"], "leader_share": e24["world_exporters_by_value"]["top"][0]["share"],
              "exporters": [(x["name"], x["share"]) for x in e24["world_exporters_by_value"]["top"][:6]],
              "low_t": ex["series"]["2024"]["tonnes_below_low_unit_value"], "world_t": ex["series"]["2024"]["world_tonnes"],
              "canada": e24["partners"]["Canada"], "singapore": e24["partners"]["Singapore"], "hong_kong": e24["partners"]["Hong Kong"],
              "markets": e24["markets"], "us_germany_value_share": e24["markets"]["United States"]["suppliers_by_value"]["named"]["Germany"]}

    checks = [
        (0.755 <= refined["2024"]["china_share"] < 0.765, "China's share of USGS refinery rows in 2024 no longer rounds to 76%"),
        (0.775 <= refined["2025"]["china_share"] < 0.785, "China's share of USGS refinery rows in 2025 no longer rounds to 78%"),
        (abs(s24 - m26["world_rounded"]["2024"]) <= 1 and abs(s25 - m26["world_rounded"]["2025"]) <= 50, "the USGS rows no longer add to its world totals"),
        (all(abs(rev[y]["first_share"] - rev[y]["stated_first_share"]) < 0.015 for y in rev if rev[y]["stated_first_share"]), "the first-estimate shares no longer match USGS's stated shares"),
        (all(abs(sum(inputs["production"]["myb2023_table7_kg"]["rows"][c][y] for c in t7["rows"]) / t7["total"][y] - 1) < 0.01 for y in t7["total"]),
         "the 2023 yearbook rows no longer add to its totals"),
        (1.65 < min(ratios_2023) < 1.75 and 1.9 < max(ratios_2023) < 2.0, "the revisions of China's 2020-23 figures no longer run from two-thirds to nearly double"),
        (rev["2022"]["first_share"] < 0.55 and rev["2022"]["latest_share"] > 0.75, "the 2022 revision no longer moves China from about half to three-quarters"),
        (all(0.7 <= rev[y]["latest_share"] < 0.78 for y in ("2020", "2021", "2022", "2023", "2024")), "the revised series no longer stays between 70% and 78% from 2020"),
        (bgs_same, "BGS's China figures no longer equal USGS's"),
        (0.445 <= copper["China"] < 0.455, "China's share of refined copper in 2024 no longer rounds to 45%"),
        (refined["2024"]["shares"]["Japan"] > copper["Japan"] and refined["2024"]["shares"]["Russia"] > copper["Russia"], "Japan and Russia no longer hold more of tellurium than of refined copper"),
        ("Chile" not in rows24 and "Congo (Kinshasa)" not in rows24, "Chile or the DR Congo now has a tellurium row"),
        (ew["Congo (Kinshasa)"] > 0.985 and 0.655 <= ew["Chile"] < 0.665 and 0.165 <= ew["World"] < 0.175 and 0.16 <= secondary_2022 < 0.17,
         "the electrowon and secondary shares of refined copper in 2022 no longer read as stated"),
        (rev["2022"]["stated_first_share"] == 0.53 and m26["china_share_stated_2025"] == 0.80 and 0.755 <= rev["2022"]["latest_share"] < 0.765,
         "the deck's 53%, 80% and 76% no longer match"),
        (uses["2025"]["shares"]["Solar power cells"] == 0.70 and uses["2023"]["shares"]["Solar power cells"] == 0.40, "USGS's solar end-use estimates changed"),
        (0.02 <= thin_share < 0.03, "thin film is no longer 2 to 3% of PV production in the Fraunhofer figures"),
        (all(abs(reproduced[c] - usgs_src[c]) < 0.01 for c in reproduced), "the Census records no longer reproduce the USGS import sources for 2021-24"),
        (all(abs(g) < 1 for g in totals_gap_t.values()), "the Census totals are no longer within a tonne of USGS's imports for 2021-24"),
        (0.705 <= us["2024"]["shares"]["Canada"] < 0.725 and 0.01 <= us["2024"]["china_share"] < 0.02, "US imports in 2024 no longer read Canada 71%, China 1%"),
        (0.125 <= us["2025"]["china_share"] < 0.135 and us["2025"]["china_kg"] > 20 * us["2024"]["china_kg"], "US imports of Chinese origin in 2025 no longer read as stated"),
        (us["2026"]["kg"] > us["2025"]["kg"] > us["2024"]["kg"], "US imports no longer rise from 2024 to 2026"),
        (0.195 <= us_basket["tellurium_value_share"] < 0.205 and us_basket["tellurium_germany_kg"] == 0, "the US basket composition no longer reads as stated"),
        (0.685 <= basket["us_germany_value_share"] < 0.695, "Germany's share of US basket imports in BACI no longer rounds to 69%"),
        (0.355 <= eu["2024"]["china_share"] < 0.365 and 0.465 <= eu["2024"]["china_value_share"] < 0.475, "China's share of EU tellurium imports in 2024 no longer reads 36% by weight and 47% by value"),
        ([k for k, _ in eu["2024"]["top"]] == ["China", "Philippines", "Canada"], "the EU's three largest suppliers by weight in 2024 changed"),
        (eu["2024"]["unit_values"]["Philippines"] < 25 and eu["2024"]["unit_values"]["China"] > 70, "the EU unit values no longer separate the Philippines from China"),
        (0.955 <= eu_basket["tellurium_value_share"] < 0.965, "tellurium's share of the EU basket by value no longer rounds to 96%"),
        (0.95 <= de_share < 0.96, "Germany's share of EU tellurium imports no longer rounds to 95%"),
        (0.6 < fall["total"] < 0.62 and all(fall[c] > 0.4 for c in ("China", "Canada", "Philippines")), "EU imports in 2025 no longer fell by about three-fifths, from every main supplier"),
        (eu["2022"]["priced_kg"] / 1000 > rev["2022"]["latest_world"], "the EU's tellurium-priced imports of 2022 no longer exceed the revised world estimate"),
        (net_importer, "EU imports of the line no longer exceed its exports by value in every year from 2018"),
        (basket["leader"] == "China" and 0.305 <= basket["leader_share"] < 0.315, "the basket's leading exporter by value in 2024 changed"),
        (basket["canada"]["exports_tonnes"] > 10 * rows24["Canada"] and basket["canada"]["origins_by_weight"].get("China", 0) > 300,
         "Canada's basket trade no longer reads as stated"),
        (sorted(eu["2024"]["value_shares"], key=lambda k: -eu["2024"]["value_shares"][k])[:2] == ["China", "Canada"]
         and max(uc["tellurium"]["2024"]["by_country_usd"], key=uc["tellurium"]["2024"]["by_country_usd"].get) == "Canada"
         and uc["tellurium"]["2024"]["by_country_usd"]["Canada"] / uc["tellurium"]["2024"]["usd"] > 0.7, "the heading's suppliers by value no longer hold"),
        (inputs["controls"]["no10"]["date"] == "2025-02-04" and len(inputs["controls"]["no10"]["tellurium_items"]) == 5, "the announcement's date or tellurium items changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("tellurium page text no longer matches the data: " + message)
    return {"refined": refined, "revisions": rev, "bgs_2024": bgs24, "bgs_china_equals_usgs": bgs_same, "copper_refined_shares_2024": copper,
            "electrowon_share_of_refined_copper_2022": ew, "secondary_share_of_refined_copper_2022": secondary_2022, "thin_film_share_2025": thin_share, "us_tellurium_imports": us, "us_import_sources_reproduced_2021_2024": reproduced,
            "us_totals_gap_t": totals_gap_t, "us_basket_2024": us_basket, "us_china_origin_months": us_cn_months, "eu_tellurium_imports": eu,
            "eu_basket_2024": eu_basket, "eu_germany_share_2024": de_share, "eu_fall_2025": fall, "eu_unit_value_change_2025": uv_change,
            "eu_2017_2020_eur": eu_1720, "basket_2024": basket, "ec_china_processing_2016_2020": ec["global_supply"]["China"]}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bars(rows, aria, width=520, left=232, plot=250):
    bar, step, y = 14, 24, 8
    body = [f'<line x1="{left}" x2="{left}" y1="4" y2="{8 + step * len(rows)}" stroke="{RULE}"/>']
    for label, v, colour, basis in rows:
        w = max(v * plot, 1.0)
        rr = min(3, w / 2)
        d = f"M{left} {y}h{w - rr:.1f}a{rr} {rr} 0 0 1 {rr} {rr}v{bar - 2 * rr:.1f}a{rr} {rr} 0 0 1 -{rr} {rr}h-{w - rr:.1f}z"
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    f'<path d="{d}" fill="{colour}"><title>{escape(label)}: {v:.0%} ({escape(basis)})</title></path>'
                    f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
        y += step
    return (f'<svg viewBox="0 0 {width} {y + 4}" role="img" aria-label="{escape(aria)}" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_shares(r, inputs):
    rows = [
        ("Refined tellurium, 2024 (USGS)", r["refined"]["2024"]["china_share"], NAVY, "share of the country rows USGS estimates"),
        ("Refined tellurium, 2025 (USGS)", r["refined"]["2025"]["china_share"], NAVY, "share of the country rows; USGS states 80% of its rounded total"),
        ("Refining, 2025 (IEA)", inputs["production"]["iea_2025_china_share_of_refining"], NAVY, "IEA market share"),
        ("Processing, 2016-20 (EC)", r["ec_china_processing_2016_2020"], NAVY, "European Commission study, five-year average"),
        ("Refined copper, 2024 (USGS)", r["copper_refined_shares_2024"]["China"], AMBER, "copper, for comparison"),
        ("EU tellurium imports, 2024, value", r["eu_tellurium_imports"]["2024"]["china_value_share"], TEAL, "Eurostat, CN 2804 50 90"),
        ("EU tellurium imports, 2024, weight", r["eu_tellurium_imports"]["2024"]["china_share"], TEAL, "Eurostat, CN 2804 50 90"),
        ("US tellurium imports, 2025, weight", r["us_tellurium_imports"]["2025"]["china_share"], TEAL, "US Census, HTS 2804.50.0020"),
        ("US tellurium imports, 2024, weight", r["us_tellurium_imports"]["2024"]["china_share"], TEAL, "US Census, HTS 2804.50.0020"),
        ("HS 280450 basket exports, 2024", r["basket_2024"]["leader_share"], GREY, "BACI, by value, boron and tellurium together"),
    ]
    return bars(rows, "China's share of tellurium by measure")


def chart_revisions(r):
    """China's output as first published and as now revised, tonnes, grouped by year."""
    rev = r["revisions"]
    left, top, h, gap, bw = 44, 10, 150, 64, 22
    vmax = 800
    body = []
    for tick in (0, 200, 400, 600, 800):
        yy = top + h - tick / vmax * h
        body.append(f'<line x1="{left}" x2="{left + gap * len(YEARS_REV)}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{RULE}"/>'
                    f'<text x="{left - 6}" y="{yy + 4:.1f}" fill="{INK}" text-anchor="end">{tick}</text>')
    for i, y in enumerate(YEARS_REV):
        x0 = left + 10 + i * gap
        for j, (key, colour, lab) in enumerate((("first_china", GREY, "first published"), ("latest_china", NAVY, "latest"))):
            v = rev[y][key]
            hh = v / vmax * h
            x = x0 + j * (bw + 2)
            body.append(f'<rect x="{x}" y="{top + h - hh:.1f}" width="{bw}" height="{hh:.1f}" fill="{colour}">'
                        f'<title>{y}, {lab}: {v:,.0f} t</title></rect>'
                        f'<text x="{x + bw / 2}" y="{top + h - hh - 3:.1f}" fill="{INK}" text-anchor="middle" font-size="10.5">{v:,.0f}</text>')
        body.append(f'<text x="{x0 + bw + 1}" y="{top + h + 16}" fill="{INK}" text-anchor="middle">{y}</text>')
    lx = left + 10
    body.append(f'<rect x="{lx}" y="{top + h + 28}" width="12" height="10" fill="{GREY}"/><text x="{lx + 16}" y="{top + h + 37}" fill="{INK}">first published, next January</text>'
                f'<rect x="{lx + 210}" y="{top + h + 28}" width="12" height="10" fill="{NAVY}"/><text x="{lx + 226}" y="{top + h + 37}" fill="{INK}">latest USGS figure</text>')
    return (f'<svg viewBox="0 0 {left + gap * len(YEARS_REV) + 10} {top + h + 46}" role="img" aria-label="China\'s refined tellurium output, first estimate and latest, tonnes" '
            f'style="{FONT};font-size:12px">' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    q = {k: escape(v, quote=False) for k, v in inputs["quotes"].items()}
    pr, c, uu = inputs["production"], inputs["controls"]["no10"], inputs["usgs_us"]
    m26 = pr["mcs2026"]
    ref, rev, us, eu, bk = r["refined"], r["revisions"], r["us_tellurium_imports"], r["eu_tellurium_imports"], r["basket_2024"]
    cu = r["copper_refined_shares_2024"]
    ec = pr["ec_crm_2023"]

    prod_rows = []
    order = sorted(m26["refinery"]["2024"], key=lambda k: -m26["refinery"]["2024"][k])
    bgs24 = pr["bgs"]["years"]["2024"]
    for k in order:
        label = "Sweden (concentrate)" if k == "Sweden" else k
        prod_rows.append(row(label, [f'{m26["refinery"]["2024"][k]:,}', pct(ref["2024"]["shares"][k]), f'{m26["refinery"]["2025"][k]:,}',
                                     f'{m26["capacity"][k]:,}', f'{bgs24.get(k, "—")}']))
    prod_rows.append(row("United States (copper telluride)", ["withheld", "—", "withheld", "withheld", f'{bgs24["United States"]}']))
    prod_rows.append(row("Total of the rows", [f'{ref["2024"]["rows_t"]:,}', "100%", f'{ref["2025"]["rows_t"]:,}', f'{m26["capacity"]["world"]:,}', f'{r["bgs_2024"]["total"]:,}']))

    rev_rows = []
    ed = {"mcs2020": "2020", "mcs2021": "2021", "mcs2022": "2022", "mcs2023": "2023", "mcs2024": "2024", "mcs2025": "2025", "mcs2026": "2026"}
    for y in YEARS_REV:
        v = rev[y]
        latest_src = "2023 yearbook" if y != "2024" else "2026 summary"
        rev_rows.append(row(y, [f'{v["first_china"]:,.0f} of {v["first_world"]:,.0f} ({ed[v["first_edition"]]} summary)', pct(v["first_share"]),
                                f'{v["latest_china"]:,.0f} of {v["latest_world"]:,.0f} ({latest_src})', pct(v["latest_share"])]))

    use_rows = []
    for y in ("2023", "2024", "2025"):
        s = inputs["uses"][y]["shares"]
        solar = s["Solar power cells"]
        thermo = s.get("Thermoelectric devices", s.get("Thermoelectric production"))
        other = 1 - solar - thermo - s["Metallurgy"]
        use_rows.append(row(y, [pct(solar), pct(thermo), pct(s["Metallurgy"]), pct(other), f'{ed[inputs["uses"][y]["edition"]]} summary']))

    def others(shares, skip=("China",), n=2):
        top = sorted(((k, v) for k, v in shares.items() if k not in skip), key=lambda kv: -kv[1])[:n]
        return ", ".join(f"{k} {pct(v)}" for k, v in top)

    mk = bk["markets"]

    def basket_row(name):
        m = mk[name]
        return row(name, ["BACI, HS 280450 basket (boron and tellurium), by value; national line not opened", "2024", f'US$ {m["kusd"] / 1000:,.1f} million',
                          pct(m["share_from_world_leader_by_value"]), others({x["name"]: x["share"] for x in m["suppliers_by_value"]["top"]})])

    market_rows = [
        row("United States", ["US Census, HTS 2804.50.0020 (tellurium), by weight", "2024", f'{t(us["2024"]["kg"])} t', pct(us["2024"]["china_share"]), others(us["2024"]["shares"])]),
        row("European Union", ["Eurostat, CN 2804 50 90 (tellurium), by weight, imports from outside the EU", "2024", f'{t(eu["2024"]["kg"], 0)} t',
                               pct(eu["2024"]["china_share"]), others(eu["2024"]["shares"])]),
        basket_row("Japan"), basket_row("South Korea"), basket_row("India"),
        row("China", ["own exporter: the leading producer and the basket's leading exporter by value", "—", "—", "own exporter", "—"]),
    ]

    eu_rows = []
    for y in EU_YEARS:
        e = eu[y]
        eu_rows.append(row(y, [t(e["kg"], 0), f'{e["eur"] / 1e6:,.1f}', f'{t(e["kg_by_partner"].get("China", 0), 0)}', pct(e["china_share"]), pct(e["china_value_share"]),
                               f'{t(e["kg_by_partner"].get("Canada", 0), 0)}', f'{t(e["kg_by_partner"].get("Philippines", 0), 0)}', f'{e["unit_values"].get("Philippines", 0):,.0f}',
                               f'{t(e["exports_kg"], 0)}', f'{e["exports_eur"] / 1e6:,.1f}']))
    us_rows = []
    for y in US_YEARS:
        u = us[y]
        label = y if y != "2026" else "2026, January to September"
        us_rows.append(row(label, [t(u["kg"]), pct(u["shares"].get("Canada", 0)), pct(u["china_share"]), listing([k for k, _ in u["top"]]), f'{u["unit_value"]:,.0f}',
                                   f'{uu["price_usd_kg"]["United States"][y]:,.2f}'.rstrip("0").rstrip(".") if y in uu["price_usd_kg"]["United States"] else "—"]))

    item_rows = "\n".join(f'<tr><td>{escape(i["id"])}</td><td lang="zh">{escape(i["zh"])}</td><td>{escape(i["en"])}</td><td>{escape(", ".join(i["codes"]) or "—")}</td></tr>'
                          for i in c["tellurium_items"])

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code in tr["codes"]:
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f"Boron and tellurium ({code})", f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(x)}</td>" for x in cells) + "</tr>")

    rv = rev
    ratios = [rv[y]["china_ratio"] for y in ("2020", "2021", "2022", "2023")]
    cn_m25 = r["us_china_origin_months"]["2025"]
    cn_m26 = r["us_china_origin_months"]["2026"]
    months = {"01": "January", "02": "February", "03": "March", "04": "April", "05": "May", "06": "June", "07": "July", "08": "August",
              "09": "September", "10": "October", "11": "November", "12": "December"}
    big = lambda d: listing([months[m[5:]] for m, v in sorted(d.items()) if v >= 900])
    can = bk["canada"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"],
        "chart_shares": chart_shares(r, inputs), "chart_revisions": chart_revisions(r),
        "prod_rows": "\n".join(prod_rows), "rev_rows": "\n".join(rev_rows), "use_rows": "\n".join(use_rows), "market_rows": "\n".join(market_rows),
        "eu_rows": "\n".join(eu_rows), "us_rows": "\n".join(us_rows), "item_rows": item_rows, "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "cn24": pct(ref["2024"]["china_share"]), "cn25": pct(ref["2025"]["china_share"]), "cn24_t": f'{m26["refinery"]["2024"]["China"]:,}',
        "cn25_t": f'{m26["refinery"]["2025"]["China"]:,}', "w24": f'{ref["2024"]["rows_t"]:,}', "w25": f'{m26["world_rounded"]["2025"]:,}',
        "cap_cn": pct(ref["capacity_china_share"]), "cap_cn_t": f'{m26["capacity"]["China"]:,}', "cap_w": f'{m26["capacity"]["world"]:,}',
        "jp24": pct(ref["2024"]["shares"]["Japan"]), "ru24": pct(ref["2024"]["shares"]["Russia"]), "ca24": pct(ref["2024"]["shares"]["Canada"]),
        "ca24_t": f'{m26["refinery"]["2024"]["Canada"]}', "se24_t": f'{m26["refinery"]["2024"]["Sweden"]}',
        "excluded": listing(m26["possible_producers_not_estimated"]),
        "iea25": pct(pr["iea_2025_china_share_of_refining"]), "ec_cn": pct(ec["global_supply"]["China"]), "ec_kr": pct(ec["global_supply"]["South Korea"]),
        "ec_jp": pct(ec["global_supply"]["Japan"]), "ec_be": pct(ec["global_supply"]["Belgium"]), "ec_de": pct(ec["global_supply"]["Germany"]),
        "ec_se": pct(ec["global_supply"]["Sweden"]),
        "ec_src": ", ".join(f"{k} {pct(v)}" for k, v in list(ec["eu_sourcing"].items())[:5]), "ec_eol": pct(ec["eol_rir"]),
        "ec_sr": f'{ec["supply_risk"]}', "ec_ei": f'{ec["economic_importance"]}', "ec_sr_t": f'{ec["thresholds"]["supply_risk"]:.1f}',
        "bgs_us": f'{pr["bgs"]["years"]["2024"]["United States"]}', "bgs_cn": pct(r["bgs_2024"]["china_share"]),
        "f22_cn": f'{rv["2022"]["first_china"]:.0f}', "f22_s": pct(rv["2022"]["first_share"]), "l22_cn": f'{rv["2022"]["latest_china"]:.0f}',
        "l22_s": pct(rv["2022"]["latest_share"]), "f22_w": f'{rv["2022"]["first_world"]:.0f}', "l22_w": f'{rv["2022"]["latest_world"]:.0f}',
        "f23_cn": f'{rv["2023"]["first_china"]:.0f}', "l23_cn": f'{rv["2023"]["latest_china"]:.0f}', "f23_s": pct(rv["2023"]["first_share"]),
        "f19_s": pct(rv["2019"]["first_share"]), "l20_s": pct(rv["2020"]["latest_share"]),
        "rev_lo": pct(min(ratios) - 1), "rev_hi": pct(max(ratios) - 1),
        "myb22_cn": f'{pr["myb2022_table7_kg"]["China"]["2022"] / 1000:.0f}', "myb22_w": f'{pr["myb2022_table7_kg"]["total"]["2022"] / 1000:.0f}',
        "cons22": f'{pr["china_consumption_antaike_kg"]["2022"] / 1000:.0f}',
        "cu_cn": pct(cu["China"]), "cu_jp": pct(cu["Japan"]), "cu_ru": pct(cu["Russia"]), "cu_ca": pct(cu["Canada"]), "cu_cl": pct(cu["Chile"]),
        "cu_cd": pct(cu["Congo (Kinshasa)"]), "ew_cd": pct(r["electrowon_share_of_refined_copper_2022"]["Congo (Kinshasa)"]),
        "ew_cl": pct(r["electrowon_share_of_refined_copper_2022"]["Chile"]), "ew_w": pct(r["electrowon_share_of_refined_copper_2022"]["World"]),
        "sec_w": pct(r["secondary_share_of_refined_copper_2022"]),
        "thin": pct(r["thin_film_share_2025"], 1), "fr_tf": f'{inputs["solar"]["fraunhofer_production_2025_gwp"]["Thin film"]}',
        "fr_tot": f'{inputs["solar"]["fraunhofer_production_2025_gwp"]["Total"]}', "fs22": f'{inputs["solar"]["first_solar_produced_gw"]["2022"]}',
        "fs25": f'{inputs["solar"]["first_solar_produced_gw"]["2025"]}',
        "us_t24": t(us["2024"]["kg"]), "us_ca24": pct(us["2024"]["shares"]["Canada"]), "us_be24": pct(us["2024"]["shares"]["Belgium"]),
        "us_cn24": pct(us["2024"]["china_share"]), "us_cn24_kg": f'{us["2024"]["china_kg"]:,}', "us_t25": t(us["2025"]["kg"]),
        "us_cn25": pct(us["2025"]["china_share"]), "us_cn25_kg": f'{us["2025"]["china_kg"]:,}', "us_t26": t(us["2026"]["kg"]),
        "us_ca26": pct(us["2026"]["shares"]["Canada"]), "us_ph25": pct(us["2025"]["shares"]["Philippines"]), "us_ca25": pct(us["2025"]["shares"]["Canada"]),
        "us_uv24": f'{us["2024"]["unit_value"]:,.0f}', "us_uv25": f'{us["2025"]["unit_value"]:,.0f}',
        "cn_m25": big(cn_m25), "cn_m26": big(cn_m26), "us_t18": t(inputs["us_census"]["tellurium"]["2018"]["kg"], 0),
        "rep_ca": pct(r["us_import_sources_reproduced_2021_2024"]["Canada"]), "rep_ph": pct(r["us_import_sources_reproduced_2021_2024"]["Philippines"]),
        "rep_jp": pct(r["us_import_sources_reproduced_2021_2024"]["Japan"]), "rep_de": pct(r["us_import_sources_reproduced_2021_2024"]["Germany"]),
        "usgs_ca": pct(uu["import_sources_2021_2024"]["Canada"]), "usgs_ph": pct(uu["import_sources_2021_2024"]["Philippines"]),
        "usgs_jp": pct(uu["import_sources_2021_2024"]["Japan"]), "usgs_de": pct(uu["import_sources_2021_2024"]["Germany"]),
        "usgs_imp25": f'{uu["imports_t"]["2025"]}', "kenn": f'{uu["kennecott_capacity_t_yr"]}',
        "us_te_share": pct(r["us_basket_2024"]["tellurium_value_share"]), "us_b_de": pct(r["us_basket_2024"]["boron_germany_share_kg"]),
        "bk_us_de": pct(bk["us_germany_value_share"]),
        "eu_t24": t(eu["2024"]["kg"], 0), "eu_m24": f'{eu["2024"]["eur"] / 1e6:,.1f}', "eu_cn24": pct(eu["2024"]["china_share"]),
        "eu_cnv24": pct(eu["2024"]["china_value_share"]), "eu_ca24": pct(eu["2024"]["shares"]["Canada"]), "eu_cav24": pct(eu["2024"]["value_shares"]["Canada"]),
        "eu_ph24": pct(eu["2024"]["shares"]["Philippines"]), "eu_phv24": pct(eu["2024"]["value_shares"]["Philippines"]),
        "eu_uv_ph": f'{eu["2024"]["unit_values"]["Philippines"]:,.0f}', "eu_uv_cn": f'{eu["2024"]["unit_values"]["China"]:,.0f}',
        "eu_uv_ca": f'{eu["2024"]["unit_values"]["Canada"]:,.0f}', "eu_de": pct(r["eu_germany_share_2024"]),
        "eu_te_share": pct(r["eu_basket_2024"]["tellurium_value_share"]),
        "eu_t25": t(eu["2025"]["kg"], 0), "eu_fall": pct(r["eu_fall_2025"]["total"]), "eu_fall_cn": pct(r["eu_fall_2025"]["China"]),
        "eu_fall_ca": pct(r["eu_fall_2025"]["Canada"]), "eu_fall_ph": pct(r["eu_fall_2025"]["Philippines"]), "eu_cn25": pct(eu["2025"]["china_share"]),
        "eu_uv_cn25": f'{eu["2025"]["unit_values"]["China"]:,.0f}', "eu_uv_ca25": f'{eu["2025"]["unit_values"]["Canada"]:,.0f}',
        "eu_t22": t(eu["2022"]["kg"], 0), "eu_priced22": t(eu["2022"]["priced_kg"], 0), "eu_priced24": t(eu["2024"]["priced_kg"], 0),
        "eu_cn22": t(eu["2022"]["kg_by_partner"]["China"], 0), "priced": f'{TELLURIUM_PRICED_EUR_KG:.0f}',
        "eu_x24": t(eu["2024"]["exports_kg"], 0), "eu_xm24": f'{eu["2024"]["exports_eur"] / 1e6:,.1f}',
        "eu1720_lo": f'{r["eu_2017_2020_eur"]["imp_lo"] / 1e6:,.0f}', "eu1720_hi": f'{r["eu_2017_2020_eur"]["imp_hi"] / 1e6:,.0f}',
        "eux1720_lo": f'{r["eu_2017_2020_eur"]["exp_lo"] / 1e6:,.0f}', "eux1720_hi": f'{r["eu_2017_2020_eur"]["exp_hi"] / 1e6:,.0f}',
        "p_eu24": f'{uu["price_usd_kg"]["Europe"]["2024"]}', "p_eu25": f'{uu["price_usd_kg"]["Europe"]["2025"]}', "p_eu22": f'{uu["price_usd_kg"]["Europe"]["2022"]:.2f}',
        "bk_usd": f'{bk["world_usd"] / 1e6:,.0f}', "bk_cn": pct(bk["leader_share"]), "bk_ca": pct(dict(bk["exporters"])["Canada"]),
        "bk_sg": pct(dict(bk["exporters"])["Singapore"]), "bk_low": f'{bk["low_t"]:,.0f}', "bk_wt": f'{bk["world_t"]:,.0f}',
        "can_x": f'{can["exports_tonnes"]:,.0f}', "can_m": f'{can["imports_tonnes"]:,.0f}', "can_cn": f'{can["origins_by_weight"]["China"]:,.0f}',
        "can_de": f'{can["destinations_by_weight"]["Germany"]:,.0f}', "sg_x": f'{bk["singapore"]["exports_tonnes"]:,.0f}', "hk_m": f'{bk["hong_kong"]["imports_tonnes"]:,.0f}',
        "no10_purpose": escape(c["purpose_clause"]), "no10_purpose_en": escape(c["purpose_clause_en"]), "no10_b": escape(c["item_b_heading"]),
        "no10_clause": escape(c["licence_clause"]), "no10_clause_en": escape(c["licence_clause_en"]), "no10_force": escape(c["in_force_clause"]),
        "lat_lo": pct(min(rv[y]["latest_share"] for y in ("2020", "2021", "2022", "2023", "2024"))),
        "lat_hi": pct(max(rv[y]["latest_share"] for y in ("2020", "2021", "2022", "2023", "2024"))),
        "reserves": f'{pr["reserves_mcs2025_t"]:,}', "no10_force_en": escape(c["in_force_clause_en"]),
        "eu_x_dest": listing([("the " + k if k == "Philippines" else k) for k in list(inputs["eu_comext"]["tellurium_exports_extra_eu"]["2024"]["top_partners"])[:2]]),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: v for k, v in q.items()})
    labels = {"mcs2026": "USGS, tellurium, 2026 edition", "mcs2025": "USGS, tellurium, 2025 edition", "mcs2024": "USGS, tellurium, 2024 edition",
              "mcs2023": "USGS, tellurium, 2023 edition", "mcs2022": "USGS, tellurium, 2022 edition", "mcs2021": "USGS, tellurium, 2021 edition",
              "mcs2020": "USGS, tellurium, 2020 edition", "myb2022": "USGS Minerals Yearbook 2022, selenium and tellurium",
              "myb2023": "USGS Minerals Yearbook 2023, tables", "mcs2026_copper": "USGS, copper, 2026 edition", "myb2022_copper": "USGS Minerals Yearbook 2022, copper",
              "bgs_wms": "British Geological Survey, World Mineral Statistics", "ec_crm_2023": "European Commission, critical raw materials study 2023",
              "iea2026": "IEA, Global Critical Minerals Outlook 2026", "fraunhofer": "Fraunhofer ISE, Photovoltaics Report", "first_solar_10k": "First Solar, annual report 2025",
              "mofcom_2025_10": "MOFCOM and GAC, Announcement 2025 No. 10", "mofcom_2026_list": "MOFCOM, 2026 announcements", "census": "US Census Bureau",
              "comext": "Eurostat Comext", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    ref, eu, us = results["refined"], results["eu_tellurium_imports"], results["us_tellurium_imports"]
    data = {
        "title": "Tellurium", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Tellurium metal and compounds (cadmium telluride thin-film solar, bismuth telluride thermoelectrics, metallurgy)",
            "stage": "Recovery from copper anode slimes and refining",
            "mechanism": "byproduct",
            "physics": ("Recovered mainly from the slimes of electrolytic copper refining; USGS writes that more than 90% has come from anode slimes. "
                        f'USGS estimates world refinery output at {ref["2024"]["rows_t"]:,} t in 2024, excluding the United States and several countries it cannot estimate, '
                        f"and has raised its China figures for 2020-23 by {pct(min(results['revisions'][y]['china_ratio'] for y in ('2020', '2021', '2022', '2023')) - 1)} "
                        f"to {pct(max(results['revisions'][y]['china_ratio'] for y in ('2020', '2021', '2022', '2023')) - 1)} since first publishing them"),
            "holder": "China",
            "share": (f'{pct(ref["2024"]["china_share"])} of estimated refined output in 2024 (USGS; {pct(inputs["production"]["iea_2025_china_share_of_refining"])} of refining in 2025, IEA); '
                      f'{pct(eu["2024"]["china_share"])} of EU tellurium imports by weight and {pct(us["2024"]["china_share"])} of US imports (2024)'),
            "control": "Licence required since 4 Feb 2025 (MOFCOM/GAC 2025 No. 10): metal, CdTe, CZT and MCT products, technology",
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote tellurium_chain.json and tellurium-chain.html: China %s of refined tellurium (USGS 2024); %s of EU and %s of US imports by weight (2024)"
          % (pct(ref["2024"]["china_share"]), pct(eu["2024"]["china_share"]), pct(us["2024"]["china_share"])))


if __name__ == "__main__":
    build()
