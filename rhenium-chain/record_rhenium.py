"""Build the static rhenium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS tables and quotations, company statements, US customs records by ten-digit line and
the 2024 UN Comtrade records for the two HS 2022 rhenium lines, transcribed and checked on 29 November 2026),
article.html.in, and out/rhenium_trade.json (trade by value for the HS 2017 basket 811299, written earlier by the shared
BACI extractor and not re-run). No network access. Run from the repository root:
    python rhenium-chain/record_rhenium.py
"""
from __future__ import annotations

from collections import Counter
from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "rhenium_trade.json"
OUT = HERE / "out" / "rhenium_chain.json"
ARTICLE = HERE / "rhenium-chain.html"

TITLE = "Chile and China recover three-fifths of primary rhenium; trade in it is recorded only in part"
DECK = ("USGS puts Chile at 36% and China at 25% of the 79,800 kilograms of primary rhenium recovered in 2024, after raising "
        "its estimate for China almost fourfold. Recycling added an estimated 20,000 to 25,000 kilograms in 2025. Customs codes have "
        "separated rhenium only since 2022, and exporters' and importers' records of the same trade disagree.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
LB_KG = 0.45359237
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    if x is None:
        return "—"
    if 0 < x < 0.01 and places == 0:
        return "under 1%"
    return f"{100 * x:.{places}f}%"


def kg(v):
    return f"{round(v):,}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def ranked_shares(counter):
    total = sum(counter.values())
    return total, [(k, v, v / total) for k, v in counter.most_common()] if total else []


def evaluate(inputs):
    po = inputs["primary_output"]
    primary = {}
    for year in ("2024", "2025"):
        rows, world = po[year]["rows"], po[year]["world"]
        if abs(sum(rows.values()) / world - 1) > 0.01:
            raise SystemExit(f"rhenium {year}: the country rows do not add to the published world total")
        ranked = sorted(rows, key=rows.get, reverse=True)
        primary[year] = {"world": world, "ranked": [(k, rows[k], rows[k] / world) for k in ranked],
                         "top_two_share": (rows[ranked[0]] + rows[ranked[1]]) / world}
    p24 = po["2024"]["rows"]
    w24 = po["2024"]["world"]
    first = inputs["first_estimate_of_2024"]
    if abs(sum(first["rows"].values()) / first["world"] - 1) > 0.01:
        raise SystemExit("rhenium: the first estimate of 2024 does not add to its published world total")
    revision = {"world_first": first["world"], "world_revised": w24, "world_change": w24 / first["world"] - 1,
                "china_first": first["rows"]["China"], "china_revised": p24["China"], "china_ratio": p24["China"] / first["rows"]["China"],
                "china_share_first": first["rows"]["China"] / first["world"], "china_share_revised": p24["China"] / w24,
                "changed": {c: (first["rows"][c], p24[c]) for c in p24 if first["rows"][c] != p24[c]}}
    smelter = inputs["recovery"]["smelter_route_countries_fs"]
    smelter_share = sum(p24[c] for c in smelter) / w24

    sec = inputs["secondary"]
    w25 = po["2025"]["world"]
    secondary = {"to_primary_2025": [sec["global_2025_kg"][0] / w25, sec["global_2025_kg"][1] / w25],
                 "to_primary_2024": sec["global_2024_kg"] / w24}
    molymet_kg = inputs["recovery"]["molymet_sales_thousand_lb_2025"] * 1000 * LB_KG

    # US customs records (Census), by ten-digit line
    us = inputs["united_states"]
    imp = inputs["us_customs"]["imports"]
    unw, other, apr = imp["8112415000"], imp["8112490000"], imp["2841902000"]

    def lead(rec):
        total, ranked = ranked_shares(Counter(rec["by_country_kg"]))
        return ranked

    census = {}
    for y in ("2022", "2023", "2024", "2025"):
        census[y] = {"unwrought_kg": unw[y]["total_kg"], "unwrought_suppliers": lead(unw[y]),
                     "other_kg": other[y]["total_kg"], "other_suppliers": lead(other[y]),
                     "apr_kg": apr[y]["total_kg"], "apr_suppliers": lead(apr[y]),
                     "metal_lines_kg": unw[y]["total_kg"] + other[y]["total_kg"],
                     "chile_metal_kg": unw[y]["by_country_kg"].get("Chile", 0) + other[y]["by_country_kg"].get("Chile", 0),
                     "chile_metal_usd": unw[y]["by_country_usd"].get("Chile", 0) + other[y]["by_country_usd"].get("Chile", 0)}
    usgs_2025_unwrought = us["imports_unwrought_and_powders"][us["years"].index(2025)]
    usgs_2024_unwrought = us["imports_unwrought_and_powders"][us["years"].index(2024)]

    # UN Comtrade 2024: importers' records of the two HS 2022 rhenium lines
    rt = inputs["reported_trade"]
    rows = [r for code in ("811241", "811249") for r in rt["importer_rows_2024"][code]]
    by_partner_kg, by_partner_usd, by_reporter_kg = Counter(), Counter(), Counter()
    for reporter, partner, q, v, _ in rows:
        by_partner_kg[partner] += q or 0
        by_partner_usd[partner] += v or 0
        by_reporter_kg[reporter] += q or 0
    total_kg, exporters = ranked_shares(by_partner_kg)
    total_usd, exporters_usd = ranked_shares(by_partner_usd)
    est_kg = sum(q or 0 for _, _, q, _, e in rows if e)
    leader = exporters[0][0]
    markets = {}
    for market in MARKETS:
        if market == "European Union":
            sel = [r for r in rows if r[0] in EU_MEMBERS and r[1] not in EU_MEMBERS]
            reporters = sorted({r[0] for r in sel})
        else:
            sel = [r for r in rows if r[0] == market]
            reporters = [market] if sel else []
        c = Counter()
        for r in sel:
            c[r[1]] += r[2] or 0
        t, ranked = ranked_shares(c)
        own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
        markets[market] = {"kg": t, "suppliers": [(k, s) for k, _, s in ranked[:4]],
                           "from_leader": None if own else (c.get(leader, 0) / t if t else None),
                           "largest": ranked[0][0] if ranked else None, "largest_share": ranked[0][2] if ranked else None,
                           "reporters": reporters}
    lowvalue = [(r[0], r[1], r[2], r[3]) for r in rows if r[2] and r[2] >= 1000 and r[3] / r[2] < 200]
    chile_us_declared = rt["chile_declared_exports"]["2024"]["811249"]["United States"][0] + \
        rt["chile_declared_exports"]["2024"]["811241"].get("United States", [0, 0])[0]
    chile_us_declared_usd = rt["chile_declared_exports"]["2024"]["811249"]["United States"][1] + \
        rt["chile_declared_exports"]["2024"]["811241"].get("United States", [0, 0])[1]
    chile_us_declared_2023 = rt["chile_declared_exports"]["2023"]["811249"]["United States"][0] + \
        rt["chile_declared_exports"]["2023"]["811241"].get("United States", [0, 0])[0]
    reported = {"year": 2024, "total_kg": total_kg, "total_usd": total_usd, "exporters": exporters[:8], "exporters_by_value": exporters_usd[:8],
                "leader": leader, "importers": ranked_shares(by_reporter_kg)[1][:8], "estimated_weight_share": est_kg / total_kg,
                "n_reporters": len({r[0] for r in rows}), "markets": markets, "low_unit_value_rows": lowvalue,
                "wrought_usd": sum(r[3] for r in rt["importer_rows_2024"]["811249"]),
                "chile_declared_to_us_kg": chile_us_declared, "chile_declared_to_us_usd": chile_us_declared_usd,
                "chile_declared_to_us_kg_2023": chile_us_declared_2023,
                "declared_exports": {code: sorted(((k, v[0]) for k, v in rt["declared_exports_to_world_2024"][code].items() if v[0]), key=lambda kv: -kv[1])[:6]
                                     for code in ("811241", "811249")}}

    # the old page's basket, by value (BACI, HS 2017)
    tr = load(TRADE)
    ty = str(tr["years"][-1])
    basket = tr["years_data"][ty]["811299"]
    basket_lead = basket["exporters"][0]
    basket_info = {"year": int(ty), "world_usd": basket["world_usd"], "leader": basket_lead["name"], "leader_share": basket_lead["share"]}

    ex = census["2025"]
    checks = [
        (primary["2024"]["ranked"][0][0] == "Chile" and primary["2024"]["ranked"][1][0] == "China"
         and primary["2025"]["ranked"][0][0] == "Chile" and primary["2025"]["ranked"][1][0] == "China",
         "Chile and China are no longer the two largest sources of primary rhenium"),
        (0.355 <= p24["Chile"] / w24 < 0.365 and 0.245 <= p24["China"] / w24 < 0.255, "Chile's 36% or China's 25% for 2024 has changed"),
        (0.605 <= primary["2024"]["top_two_share"] < 0.615, "the two largest sources no longer hold three-fifths (61%) of 2024 output"),
        (revision["china_ratio"] > 3.5 and 0.285 <= revision["world_change"] < 0.295, "the revision of the 2024 estimate is no longer 'almost fourfold' for China or 29% for the world"),
        (0.135 <= smelter_share < 0.145, "Poland and Kazakhstan no longer hold 14% of 2024 output"),
        (0.245 <= secondary["to_primary_2025"][0] < 0.255 and 0.305 <= secondary["to_primary_2025"][1] < 0.315,
         "secondary output no longer equals 25% to 31% of primary output"),
        (us["net_import_reliance_pct"][-2:] == [68, 75], "US net import reliance for 2024 or 2025 has changed"),
        (census["2024"]["unwrought_suppliers"][0][0] == "Canada" and census["2024"]["unwrought_suppliers"][0][2] > 0.6
         and ex["unwrought_suppliers"][0][0] == "Canada" and ex["unwrought_suppliers"][0][2] > 0.6,
         "Canada no longer supplies more than 60% of US imports of unwrought rhenium in 2024 and 2025"),
        (ex["other_suppliers"][0][0] == "Chile" and ex["other_suppliers"][0][2] > 0.9, "Chile no longer supplies over 90% of the US 8112.49 line in 2025"),
        (ex["metal_lines_kg"] > 2 * usgs_2025_unwrought, "the full-year customs total for 2025 is no longer more than twice the USGS estimate"),
        (reported["chile_declared_to_us_kg"] > 4 * census["2024"]["chile_metal_kg"],
         "Chile's declared exports to the United States are no longer more than four times what US customs recorded from Chile"),
        (leader == "Canada" and 0.33 <= exporters[0][2] < 0.35 and [k for k, _, _ in exporters[:3]] == ["Canada", "Chile", "Germany"],
         "Canada, Chile and Germany are no longer the three leading suppliers in importers' 2024 records"),
        (reported["importers"][0][0] == "United States" and 0.625 <= reported["importers"][0][2] < 0.635, "the United States no longer recorded 63% of 2024 imports"),
        ([markets[m]["largest"] for m in MARKETS] == ["Canada", "United States", "Poland", "Chile", "Poland", "United States"],
         "a market's largest supplier named on the page has changed"),
        (all(markets[m]["kg"] < 2000 for m in ("Japan", "South Korea", "India", "China")), "an Asian market now records more than 2,000 kg"),
        (basket_info["leader"] == "Brazil" and "Brazil" not in p24, "the old basket's leading exporter is no longer Brazil, a country without rhenium output"),
        (reported["wrought_usd"] / basket_info["world_usd"] < 0.01, "rhenium articles are no longer under 1% of the old basket's value"),
        (any(r[0] == "United States" and r[1] == "Chile" for r in lowvalue), "the low-value Chile record in US imports has gone"),
        (sum(inputs["us_customs"]["monthly_2025_8112490000_chile_kg"].values()) == ex["other_suppliers"][0][1]
         and sum(1 for v in inputs["us_customs"]["monthly_2025_8112490000_chile_kg"].values() if v) >= 11,
         "the monthly records from Chile no longer add to the annual figure, or no longer cover eleven months"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("rhenium page text no longer matches the data: " + message)
    return {"primary": primary, "revision": revision, "smelter_route_share_2024": smelter_share, "secondary": secondary,
            "molymet_sales_kg_2025": molymet_kg, "us_census": census, "usgs_us_unwrought_imports": {"2024": usgs_2024_unwrought, "2025": usgs_2025_unwrought},
            "reported_trade_2024": reported, "basket_811299": basket_info}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_revision(inputs, r):
    """Primary output by country, 2024: USGS first estimate (grey) and revised figure (navy), kilograms."""
    rev = inputs["primary_output"]["2024"]["rows"]
    first = inputs["first_estimate_of_2024"]["rows"]
    countries = sorted(rev, key=rev.get, reverse=True)
    left, plot, bar, gap, step = 120, 300, 11, 2, 30
    top = max(max(rev.values()), max(first.values()))
    body, y = [], 8

    def path(x, y0, w, h):
        rr = min(3, w / 2, h / 2)
        return f"M{x} {y0}h{w - rr:.1f}a{rr} {rr} 0 0 1 {rr} {rr}v{h - 2 * rr:.1f}a{rr} {rr} 0 0 1 -{rr} {rr}h-{w - rr:.1f}z"

    for c in countries:
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(c)}</text>')
        for v, colour, lab, dy in ((first[c], GREY, "first estimate (2025 edition)", 0), (rev[c], NAVY, "revised (2026 edition)", bar + gap)):
            w = max(v / top * plot, 1.0)
            body.append(f'<path d="{path(left, y + dy, w, bar)}" fill="{colour}"><title>{escape(c)}, 2024, {lab}: {kg(v)} kg</title></path>'
                        f'<text x="{left + w + 6:.1f}" y="{y + dy + 9.5}" fill="{INK}" font-size="11">{kg(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Primary rhenium output by country, 2024: USGS first estimate and revised figure, kilograms" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="4" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    po, rec, sec, use, us = (inputs[k] for k in ("primary_output", "recovery", "secondary", "uses", "united_states"))
    hs = inputs["hs_codes"]
    p, rv, rt, cs = r["primary"], r["revision"], r["reported_trade_2024"], r["us_census"]

    def q(text):
        return escape(text, quote=False)

    p25 = po["2025"]["rows"]
    first = inputs["first_estimate_of_2024"]["rows"]
    primary_rows = [row(c, [kg(v), pct(s), kg(p25[c]), kg(first[c])]) for c, v, s in p["2024"]["ranked"]]

    def sup(ranked, n=3):
        return ", ".join(f"{k} {pct(s)}" for k, _, s in ranked[:n])

    us_rows = []
    for y in ("2022", "2023", "2024", "2025"):
        c = cs[y]
        us_rows.append(row(y, [kg(c["unwrought_kg"]), sup(c["unwrought_suppliers"]), kg(c["other_kg"]), sup(c["other_suppliers"], 2),
                               kg(c["apr_kg"]), sup(c["apr_suppliers"])]))
    yrs = us["years"]
    usgs_rows = [row(y, [kg(us["production"][i]), kg(us["imports_unwrought_and_powders"][i]), kg(us["imports_apr"][i]), kg(us["exports"][i]),
                         kg(us["apparent_consumption"][i]), f'{us["net_import_reliance_pct"][i]}%']) for i, y in enumerate(yrs)]
    ex_rows = [row(k, [kg(v), pct(s), pct(dict((a, c) for a, _, c in rt["exporters_by_value"]).get(k))]) for k, v, s in rt["exporters"][:6]]

    def cell(m):
        mk = rt["markets"][m]
        if not mk["kg"]:
            return "none recorded"
        text = "own exporter" if mk["from_leader"] is None else ("none" if mk["from_leader"] == 0 else pct(mk["from_leader"]))
        if mk["largest"] != rt["leader"]:
            text += f' ({mk["largest"]} {pct(mk["largest_share"])})'
        return text
    market_rows = [row("Imports recorded, kg", [kg(rt["markets"][m]["kg"]) for m in MARKETS]),
                   row(f'Share from {rt["leader"]}', [cell(m) for m in MARKETS])]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'Other articles of seven minor metals, incl. rhenium ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead,
                 inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    i24, i25 = yrs.index(2024), yrs.index(2025)
    isrc = us["import_sources_2021_2024"]
    m = rt["markets"]
    low = next(x for x in rt["low_unit_value_rows"] if x[0] == "United States" and x[1] == "Chile")
    eu_rep = m["European Union"]["reporters"]
    c24, c25 = cs["2024"], cs["2025"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"],
        "primary_rows": "\n".join(primary_rows), "world_2024": kg(po["2024"]["world"]), "world_2025": kg(po["2025"]["world"]),
        "first_world": kg(rv["world_first"]), "chart_revision": chart_revision(inputs, r),
        "cl_24": pct(p["2024"]["ranked"][0][2]), "cn_24": pct(p["2024"]["ranked"][1][2]), "top2_24": pct(p["2024"]["top_two_share"]),
        "cl_25": pct(p["2025"]["ranked"][0][2]), "cl_24_kg": kg(po["2024"]["rows"]["Chile"]), "cn_24_kg": kg(po["2024"]["rows"]["China"]),
        "cn_first_kg": kg(rv["china_first"]), "cn_first_share": pct(rv["china_share_first"]), "world_change": pct(rv["world_change"]),
        "uz_first": kg(first["Uzbekistan"]), "uz_rev": kg(po["2024"]["rows"]["Uzbekistan"]), "kz_first": kg(first["Kazakhstan"]),
        "kz_rev": kg(po["2024"]["rows"]["Kazakhstan"]), "us_first": kg(first["United States"]), "us_rev": kg(po["2024"]["rows"]["United States"]),
        "pl_kz": pct(r["smelter_route_share_2024"]), "pl_24": pct(po["2024"]["rows"]["Poland"] / po["2024"]["world"]),
        "us_24": pct(po["2024"]["rows"]["United States"] / po["2024"]["world"]),
        "q_basis": q(po["basis_footnote"]), "q_chile_fn": q(po["chile_footnote"]), "q_revision": q(po["revision_note"]), "q_world25": q(po["world_2025_quote"]),
        "q_first_world": q(inputs["first_estimate_of_2024"]["quote"]), "q_us_fn": q(po["us_footnote"]),
        "q_porphyry": q(rec["porphyry"]), "q_byproduct": q(rec["byproduct_fs"]), "q_rarity": q(rec["rarity_fs"]), "q_roasting": q(rec["roasting_myb"]),
        "q_us_2025": q(rec["us_2025"]), "q_sedimentary": q(rec["sedimentary"]), "q_mx_pe": q(rec["mexico_peru_myb"]),
        "q_china_prov": q(rec["china_myb"]), "q_china_basis": q(rec["china_basis_myb"]), "q_molymet_2019": q(rec["molymet_capacity_myb"]),
        "codelco_t": rec["codelco_molyb_t_per_year"], "molymet_cap_en": q(rec["molymet_share_capacity_en"]),
        "molymet_kg": kg(round(r["molymet_sales_kg_2025"], -2)), "molymet_klb": rec["molymet_sales_thousand_lb_2025"],
        "q_kghm_own": q(rec["kghm_own"]), "q_apr_form": q(rec["apr_form_fs"]),
        "oth25_cl_months": sum(1 for v in inputs["us_customs"]["monthly_2025_8112490000_chile_kg"].values() if v), "q_kghm_bp": q(rec["kghm_byproduct"]), "q_contracts": q(rec["long_term_contracts_myb"]),
        "q_sec25": q(sec["global_2025_quote"]), "q_sec24": q(sec["global_2024_quote"]), "q_sec19": q(sec["global_2019_quote"]),
        "q_sec_leaders": q(sec["leaders_2025"]), "q_superalloy_rec": q(sec["superalloy_recycling"]), "q_closed": q(sec["catalyst_closed_loop"]),
        "q_rec_price": q(sec["recycler_price"]), "q_scrap": q(sec["scrap_content_myb"]),
        "sec_lo": pct(r["secondary"]["to_primary_2025"][0]), "sec_hi": pct(r["secondary"]["to_primary_2025"][1]),
        "sec_24": pct(r["secondary"]["to_primary_2024"]),
        "us_cap_lo": kg(sec["us_capacity_kg_per_year_2024"][0]), "us_cap_hi": kg(sec["us_capacity_kg_per_year_2024"][1]),
        "q_us_uses": q(use["us_end_uses"]), "q_high_temp": q(use["high_temperature"]), "q_blades": q(use["blades_myb"]),
        "q_content": q(use["superalloy_content_fs"]), "q_world_sa": q(use["world_superalloys_fs"]), "q_world19": q(use["world_2019_quote"]),
        "world19_kg": kg(use["world_2019_consumption_kg"]), "q_cat_sub": q(use["catalyst_substitute"]), "q_critical": q(use["critical_list"]),
        "usgs_rows": "\n".join(usgs_rows), "us_rows": "\n".join(us_rows),
        "nir_24": us["net_import_reliance_pct"][i24], "nir_25": us["net_import_reliance_pct"][i25],
        "price_m_24": kg(us["price_metal_usd_per_kg"][i24]), "price_m_25": kg(us["price_metal_usd_per_kg"][i25]),
        "price_a_24": kg(us["price_apr_usd_per_kg"][i24]), "price_a_25": kg(us["price_apr_usd_per_kg"][i25]),
        "is_cl": pct(isrc["total"]["Chile"]), "is_ca": pct(isrc["total"]["Canada"]), "is_de": pct(isrc["total"]["Germany"]), "is_pl": pct(isrc["total"]["Poland"]),
        "is_m_cl": pct(isrc["rhenium metal"]["Chile"]), "q_imports_fn": q(us["imports_footnote"]), "q_rely": q(us["rely"]),
        "q_unw25": q(us["unwrought_2025_quote"]), "apr_content": pct(us["apr_content"], 2),
        "unw24_kg": kg(c24["unwrought_kg"]), "unw24_ca": pct(c24["unwrought_suppliers"][0][2]), "unw25_ca": pct(c25["unwrought_suppliers"][0][2]),
        "unw24_cl": pct(dict((a, s) for a, _, s in c24["unwrought_suppliers"])["Chile"]),
        "unw22_cl": pct(dict((a, s) for a, _, s in cs["2022"]["unwrought_suppliers"])["Chile"]),
        "oth25_kg": kg(c25["other_kg"]), "oth25_cl_kg": kg(dict((a, v) for a, v, _ in c25["other_suppliers"])["Chile"]),
        "oth25_cl_usd": f'{inputs["us_customs"]["imports"]["8112490000"]["2025"]["by_country_usd"]["Chile"] / 1e6:,.1f}',
        "metal25_kg": kg(c25["metal_lines_kg"]), "usgs25_unw": kg(r["usgs_us_unwrought_imports"]["2025"]),
        "metal24_kg": kg(c24["metal_lines_kg"]), "usgs24_unw": kg(r["usgs_us_unwrought_imports"]["2024"]),
        "cl_us_decl": kg(rt["chile_declared_to_us_kg"]), "cl_us_decl_usd": f'{rt["chile_declared_to_us_usd"] / 1e6:,.1f}',
        "cl_us_decl_23": kg(rt["chile_declared_to_us_kg_2023"]),
        "cl_us_rec": kg(c24["chile_metal_kg"]), "cl_us_rec_usd": f'{c24["chile_metal_usd"] / 1e6:,.2f}',
        "cl_us_rec_23": kg(cs["2023"]["chile_metal_kg"]),
        "rt_total": kg(rt["total_kg"]), "rt_usd": f'{rt["total_usd"] / 1e6:,.0f}', "rt_n": rt["n_reporters"], "rt_est": pct(rt["estimated_weight_share"]),
        "rt_lead": pct(rt["exporters"][0][2]), "rt_cl": pct(rt["exporters"][1][2]), "rt_de": pct(rt["exporters"][2][2]),
        "rt_us_imp": pct(rt["importers"][0][2]), "ex_rows": "\n".join(ex_rows), "market_rows": "\n".join(market_rows),
        "ca_decl": kg(dict(rt["declared_exports"]["811241"])["Canada"]),
        "low_kg": kg(low[2]), "low_usd_per_kg": kg(low[3] / low[2]),
        "us_mk_ca": pct(m["United States"]["from_leader"]), "us_mk_cl": pct(dict(m["United States"]["suppliers"])["Chile"]),
        "eu_mk_kg": kg(m["European Union"]["kg"]), "eu_mk_us": pct(m["European Union"]["largest_share"]), "eu_mk_ca": pct(m["European Union"]["from_leader"]),
        "eu_n": len(eu_rep), "jp_kg": kg(m["Japan"]["kg"]), "jp_pl": pct(m["Japan"]["largest_share"]),
        "jp_de": pct(dict(m["Japan"]["suppliers"])["Germany"]), "kr_kg": kg(m["South Korea"]["kg"]), "kr_cl": pct(m["South Korea"]["largest_share"]),
        "in_kg": kg(m["India"]["kg"]), "in_pl": pct(m["India"]["largest_share"]), "cn_kg": kg(m["China"]["kg"]), "cn_us": pct(m["China"]["largest_share"]),
        "cn_de": pct(dict(m["China"]["suppliers"])["Germany"]),
        "hs_41": q(inputs["hs_codes"]["811241"]), "hs_49": q(inputs["hs_codes"]["811249"]), "hs_92_17": q(hs["811292_hs2017"]),
        "hs_99_17": q(hs["811299_hs2017"]), "hs_92_22": q(hs["811292_hs2022"]), "hs_2841": q(hs["284190"]),
        "basket_usd": f'{r["basket_811299"]["world_usd"] / 1e6:,.0f}', "basket_lead": r["basket_811299"]["leader"],
        "basket_share": pct(r["basket_811299"]["leader_share"]), "basket_year": r["basket_811299"]["year"],
        "wrought_usd": f'{rt["wrought_usd"] / 1e6:,.1f}',
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs_rhenium": "USGS, rhenium, 2026 edition", "mcs2025_rhenium": "USGS, rhenium, 2025 edition",
              "myb2019": "USGS Minerals Yearbook 2019, rhenium", "fs2014": "USGS Fact Sheet 2014-3101",
              "molymet_ar": "Molymet, 2025 annual report", "kghm_rhenium": "KGHM, rhenium",
              "census": "US Census Bureau trade records", "comtrade": "UN Comtrade", "comtrade_h6": "UN Comtrade code lists", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    p, rt = results["primary"], results["reported_trade_2024"]
    lo, hi = results["secondary"]["to_primary_2025"]
    data = {
        "title": "Rhenium chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Nickel superalloys for turbine blades · platinum-rhenium reforming catalysts",
            "stage": "Recovery at molybdenum roasters and copper smelters",
            "mechanism": "byproduct",
            "physics": ("Recovered from the flue gases of roasting molybdenite concentrate from porphyry copper ores, and from copper smelter "
                        f"residues of sediment-hosted ores in Poland and Kazakhstan ({pct(results['smelter_route_share_2024'])} of 2024 output). "
                        "USGS's figure for Chile includes residues from Belgium, Mexico and Peru; one company states it holds about 70% of world "
                        "rhenium processing capacity. Recycling of superalloy scrap adds output equal to a quarter to nearly a third of primary output"),
            "holder": "Chile · China",
            "share": (f'Chile {pct(p["2024"]["ranked"][0][2])} and China {pct(p["2024"]["ranked"][1][2])} of primary output (2024, USGS, kilograms of rhenium); '
                      f'secondary output equal to {pct(lo)} to {pct(hi)} of primary output (2025, industry estimate cited by USGS)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../aerospace-chain/aerospace-chain", "label": "Civil aero-engine study"},
                    {"href": "../molybdenum-chain/molybdenum-chain", "label": "Molybdenum chain"},
                    {"href": "../copper-chain/copper-chain", "label": "Copper chain"},
                    {"href": "../defence-chain/defence-chain", "label": "Defence chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote rhenium_chain.json and rhenium-chain.html: Chile %s and China %s of primary output (2024); %s leads importers' 2024 records with %s"
          % (pct(p["2024"]["ranked"][0][2]), pct(p["2024"]["ranked"][1][2]), rt["leader"], pct(rt["exporters"][0][2])))


if __name__ == "__main__":
    build()
