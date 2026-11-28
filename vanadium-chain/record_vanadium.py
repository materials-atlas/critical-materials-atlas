"""Build the static vanadium study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 28 Nov 2026), article.html.in,
out/vanadium_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py) and
out/vanadium_trade.json (trade by value, written by extract_baci.py). No network access. Run from the repository root:
    python vanadium-chain/record_vanadium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "vanadium_exposure.json"
TRADE = HERE / "out" / "vanadium_trade.json"
OUT = HERE / "out" / "vanadium_chain.json"
ARTICLE = HERE / "vanadium-chain.html"

TITLE = "China mines most vanadium and uses most of it at home; each importer's supply runs through different countries"
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
COUNTRIES = ("China", "Russia", "South Africa", "Brazil")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
FEV_CONTENT = (0.45, 0.80)      # the grades USGS gives for ferrovanadium: "either 45%-to-50% or 80% vanadium"
NAVY, TEAL, INK, GREY, RULE = "#15323a", "#0e7c74", "#1a1f24", "#aab5ba", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
PLAIN = {"Russian Federation": "Russia", "Czech Republic": "Czechia", "Rep. of Korea": "South Korea", "USA": "United States"}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def t(x):
    return f"{round(x):,}"


def row(label, cells):
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f'<td class="n">{escape(str(c))}</td>' for c in cells) + "</tr>")


def supplier(rec, name):
    return next((s for s in rec["suppliers"] if s["name"] == name), None)


def evaluate(inputs):
    # production: USGS annual summaries for 2024 and 2025, the yearbook for 2019 to 2023
    mp = inputs["mine_production"]
    m26 = mp["mcs2026"]
    mine = {}
    for i, year in enumerate(m26["years"]):
        rows = {c: v[i] for c, v in m26["rows"].items()}
        world = m26["world_rounded"][i]
        mine[str(year)] = {"rows": rows, "world": world, "row_sum": sum(rows.values()),
                           "shares": {c: v / world for c, v in rows.items()}}
    myb = mp["myb2023_table7"]
    for i, year in enumerate(myb["years"]):
        rows = {c: v[i] for c, v in myb["rows"].items()}
        world = myb["world"][i]
        if abs(sum(rows.values()) / world - 1) > 0.01:
            raise SystemExit(f"vanadium {year}: the yearbook country rows do not add to its world total")
        mine[str(year)] = {"rows": rows, "world": world, "row_sum": sum(rows.values()), "shares": {c: v / world for c, v in rows.items()}}
    if abs(mine["2024"]["row_sum"] / mine["2024"]["world"] - 1) > 0.01:
        raise SystemExit("vanadium 2024: the USGS country rows do not add to the published world total")
    first = mp["mcs2025_first_estimate_2024"]
    revision = {"first_china": first["China"], "first_world": first["World"], "first_share": first["China"] / first["World"],
                "later_china": mine["2024"]["rows"]["China"], "later_world": mine["2024"]["world"], "later_share": mine["2024"]["shares"]["China"]}
    m25 = mine["2025"]
    m25["china_share_of_row_sum"] = m25["rows"]["China"] / m25["row_sum"]
    vt = inputs["vanitec_totals"]
    vanitec = {y: {"production": vt["production"][y], "consumption": vt["consumption"][y],
                   "over_usgs": vt["production"][y] - mine[y]["world"]} for y in ("2024", "2025")}

    # trade by weight
    exposure = load(EXPOSURE)
    year, base = str(exposure["years"][-1]), str(exposure["years"][0])
    trade = {}
    for key in ("ferrovanadium", "oxides"):
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        world = now["world"]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            own = market == now["world_leader"] or (market == "European Union" and now["world_leader"] in EU_MEMBERS)
            top = rec["suppliers"][0]
            markets[market] = {"tonnes": rec["tonnes"], "largest": top["name"], "largest_share": top["share"],
                               "from_leader": None if own else rec["share_from_world_leader"],
                               "share_from": rec["share_from"], "suppliers": rec["suppliers"]}
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "tonnes": world["tonnes"], "usd": world["usd"], "usd_per_tonne": world["usd_per_tonne"],
                      "leader": now["world_leader"], "leader_share": world["exporters"][0]["share"],
                      "exporters": world["exporters"], "importers": world["importers"], "markets": markets,
                      "eu_as_one": now["world_with_eu_as_one"], "base_tonnes": then["world"]["tonnes"],
                      "base_exporters": then["world"]["exporters"]}
    fv, ox = trade["ferrovanadium"], trade["oxides"]
    by = exposure["by_year"]

    # China: what its exports under the two codes carry, against its own mine output (modelled)
    cfv = next(e for e in fv["exporters"] if e["name"] == "China")
    cox = next(e for e in ox["exporters"] if e["name"] == "China")
    v2o5 = inputs["usgs"]["v2o5_to_v"]
    cn_out = mine[year]["rows"]["China"]
    china = {"fev_t": cfv["tonnes"], "oxide_t": cox["tonnes"], "fev_share": cfv["share"], "oxide_share": cox["share"],
             "contained_t": [cfv["tonnes"] * FEV_CONTENT[0] + cox["tonnes"] * v2o5, cfv["tonnes"] * FEV_CONTENT[1] + cox["tonnes"] * v2o5]}
    china["share_of_output"] = [c / cn_out for c in china["contained_t"]]
    china["value_share_both"] = ((cfv["value_share"] * fv["usd"] + cox["value_share"] * ox["usd"]) / (fv["usd"] + ox["usd"]))

    # Czechia: oxide in, ferrovanadium out, by year
    czech = {}
    for y in map(str, exposure["years"]):
        oi = by[y]["oxides"]["imports_of"]["Czechia"]
        ru = next((s["tonnes"] for s in oi["top"] if s["name"] == "Russia"), 0)
        czech[y] = {"oxide_imports_t": oi["tonnes"], "oxide_from_russia_t": ru,
                    "fev_exports_t": by[y]["ferrovanadium"]["exports_of"]["Czechia"]["tonnes"],
                    "russia_oxide_exports_t": by[y]["oxides"]["exports_of"]["Russia"]["tonnes"],
                    "russia_oxide_to_china_t": next((s["tonnes"] for s in by[y]["oxides"]["exports_of"]["Russia"]["top"] if s["name"] == "China"), 0)}
    # Austria, the Netherlands and Turkey: the routes the record shows
    ox24 = by[year]["oxides"]
    at_imp = ox24["imports_of"]["Austria"]
    nl_imp = ox24["imports_of"]["Netherlands"]
    tr_x = next(e for e in ox["exporters"] if e["name"] == "Turkey")
    tr_from_ru = next(s["tonnes"] for s in ox24["exports_of"]["Russia"]["top"] if s["name"] == "Turkey")
    cz_from_tr = next(s["tonnes"] for s in ox24["imports_of"]["Czechia"]["top"] if s["name"] == "Turkey")
    routes = {"austria_oxide_imports_t": at_imp["tonnes"], "austria_oxide_from_nl_t": at_imp["top"][0]["tonnes"], "austria_top": at_imp["top"][0]["name"],
              "nl_oxide_from_brazil_t": next(s["tonnes"] for s in nl_imp["top"] if s["name"] == "Brazil"), "nl_oxide_imports_t": nl_imp["tonnes"],
              "nl_fev_exports_t": next(e["tonnes"] for e in fv["exporters"] if e["name"] == "Netherlands"),
              "nl_oxide_exports_t": next(e["tonnes"] for e in ox["exporters"] if e["name"] == "Netherlands"),
              "turkey_oxide_exports_t": tr_x["tonnes"], "turkey_oxide_from_russia_t": tr_from_ru, "czechia_oxide_from_turkey_t": cz_from_tr}
    # 2019: New Zealand's tonnage under the ferrovanadium code
    nz = next(e for e in by[base]["ferrovanadium"]["world"]["exporters"] if e["name"] == "New Zealand")
    nz19 = {"tonnes": nz["tonnes"], "usd_per_tonne": nz["usd_per_tonne"], "world_usd_per_tonne": by[base]["ferrovanadium"]["world"]["usd_per_tonne"],
            "world_t": by[base]["ferrovanadium"]["world"]["tonnes"], "share": nz["share"],
            "to_switzerland_t": next(s["tonnes"] for s in by[base]["ferrovanadium"]["exports_of"]["New Zealand"]["top"] if s["name"] == "Switzerland")}
    nz19["world_without_t"] = nz19["world_t"] - nz19["tonnes"]
    sa22 = by["2022"]["oxides"]["world"]
    sa22x = next(e for e in sa22["exporters"] if e["name"] == "South Africa")
    anomalies = {"nz_2019": nz19, "oxides_2022_world_t": sa22["tonnes"], "sa_oxides_2022_t": sa22x["tonnes"], "sa_oxides_2022_usd_per_tonne": sa22x["usd_per_tonne"],
                 "mozambique_oxides_2022_t": next(i["tonnes"] for i in sa22["importers"] if i["name"] == "Mozambique")}

    us_fv = fv["markets"]["United States"]
    eu_fv, eu_ox = fv["markets"]["European Union"], ox["markets"]["European Union"]
    cz24 = czech[year]
    m24 = mine[year]
    checks = [
        (max(m24["shares"], key=m24["shares"].get) == "China" and 0.70 < m24["shares"]["China"] < 0.72
         and sorted(m24["shares"], key=m24["shares"].get, reverse=True)[1] == "Russia", "China's 2024 share is no longer 71%, or Russia is no longer second"),
        (0.74 < m25["shares"]["China"] < 0.76 and m25["row_sum"] / m25["world"] > 1.02,
         "the 2025 sentence (China 75% of a rounded total that its rows exceed) no longer holds"),
        (m25["rows"]["South Africa"] < 0.7 * m24["rows"]["South Africa"], "South Africa's 2025 estimate no longer falls by more than 30%"),
        (abs(revision["first_share"] - 0.70) < 0.005 and revision["later_china"] - revision["first_china"] == 14000, "the revision sentence no longer matches the two editions"),
        (all(v["over_usgs"] > 0 for v in vanitec.values()), "the industry association's totals are no longer above the USGS totals"),
        ([e["name"] for e in fv["exporters"][:3]] == ["Austria", "China", "Czechia"], "the three leading ferrovanadium exporters have changed"),
        (ox["leader"] == "Russia" and 0.28 < ox["leader_share"] < 0.31, "Russia is no longer the leading oxide exporter at about 29%"),
        (0.45 < eu_ox["share_from"]["Russia"] < 0.5 and eu_fv["share_from"]["Russia"] < 0.01, "the EU's Russian oxide and alloy shares no longer read as the page states"),
        (ox["markets"]["China"]["share_from"]["Russia"] > 0.99, "China no longer buys almost all its oxide from Russia"),
        (fv["markets"]["Japan"]["largest"] == "China" and fv["markets"]["South Korea"]["largest"] == "China"
         and fv["markets"]["Japan"]["share_from"]["China"] > 0.55 and fv["markets"]["South Korea"]["share_from"]["China"] > 0.7,
         "Japan and South Korea no longer buy most of their ferrovanadium from China"),
        ([s["name"] for s in us_fv["suppliers"][:2]] == ["Canada", "Czechia"] and us_fv["share_from"]["China"] < 0.01,
         "the United States' ferrovanadium suppliers have changed"),
        (eu_fv["largest"] == "South Africa" and fv["markets"]["India"]["largest"] == "South Korea", "the EU's or India's largest ferrovanadium supplier has changed"),
        (cz24["oxide_from_russia_t"] / cz24["oxide_imports_t"] > 0.75 and czech["2023"]["oxide_from_russia_t"] < 0.5 * czech["2022"]["oxide_from_russia_t"]
         and min(czech, key=lambda y: czech[y]["fev_exports_t"]) == "2023", "the Czech oxide and ferrovanadium sequence has changed"),
        (czech["2023"]["russia_oxide_to_china_t"] > czech["2023"]["oxide_from_russia_t"], "Russia's oxide no longer went more to China than to Czechia in 2023"),
        (0.07 < china["share_of_output"][0] and china["share_of_output"][1] < 0.12, "China's exports in contained vanadium have left the range the page gives"),
        (nz19["usd_per_tonne"] < 0.1 * nz19["world_usd_per_tonne"] and nz19["share"] > 0.2, "the 2019 New Zealand reading has changed"),
        (routes["austria_top"] == "Netherlands" and routes["austria_oxide_from_nl_t"] / routes["austria_oxide_imports_t"] > 0.95,
         "Austria no longer buys its oxide almost wholly through the Netherlands"),
        (0.6 < mine["2019"]["shares"]["China"] < 0.7 and 0.66 < mine["2023"]["shares"]["China"] < 0.68, "the yearbook shares for China have changed"),
        (china["value_share_both"] > inputs["ofr_china"]["china_export_share_by_value_pct"] / 100, "China's 2024 value share is no longer above the USGS 2020-2023 average"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("vanadium page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "revision": revision, "vanitec": vanitec,
            "trade_by_weight": trade, "china_exports": china, "czechia": czech, "routes": routes, "anomalies": anomalies}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2, h / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_markets(trade):
    """Share of each market's 2024 imports from one supplier: ferrovanadium from China, oxides from Russia."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key, source in (("ferrovanadium", "China"), ("oxides", "Russia")):
        tr = trade[key]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(tr["label"])}: share bought from {source}</text>')
        y += head
        for market in MARKETS:
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if market == source:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}">own exporter</text>')
            else:
                v = tr["markets"][market]["share_from"][source]
                body.append(bar(left, y, v * plot, h, TEAL if key == "ferrovanadium" else NAVY,
                                f"{market}: {pct(v)} of {tr['label'].lower()} imports from {source}, by weight"))
                body.append(f'<text x="{left + max(v * plot, 1) + 6:.1f}" y="{y + 11}" fill="{INK}">{pct(v)}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of each market\'s imports bought from China (ferrovanadium) and Russia (oxides), 2024" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_czechia(czech):
    """Czechia: vanadium oxide imported from Russia and ferrovanadium exported, by year, tonnes."""
    left, plot, h, gap, step = 52, 360, 11, 2, 34
    top = max(max(v["oxide_from_russia_t"], v["fev_exports_t"]) for v in czech.values())
    body, y = [], 30
    body.append(f'<rect x="{left}" y="6" width="11" height="11" rx="2" fill="{NAVY}"/><text x="{left + 16}" y="16" fill="{INK}">Oxide imported from Russia</text>'
                f'<rect x="{left + 210}" y="6" width="11" height="11" rx="2" fill="{TEAL}"/><text x="{left + 226}" y="16" fill="{INK}">Ferrovanadium exported</text>')
    for yr, v in czech.items():
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{yr}</text>')
        for i, (k, fill, lab) in enumerate((("oxide_from_russia_t", NAVY, "vanadium oxide imported from Russia"), ("fev_exports_t", TEAL, "ferrovanadium exported"))):
            w = v[k] / top * plot
            yy = y + i * (h + gap)
            body.append(bar(left, yy, w, h, fill, f"Czechia {yr}: {t(v[k])} t of {lab}"))
            body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{yy + 10}" fill="{INK}" font-size="11.5">{t(v[k])}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 2}" role="img" aria-label="Czechia: vanadium oxide imported from Russia and ferrovanadium exported, tonnes, 2019 to 2024" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="26" y2="{y - 4}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    mine, rev, vt, trade, cn, cz, rt, an = (r[k] for k in ("mine", "revision", "vanitec", "trade_by_weight", "china_exports", "czechia", "routes", "anomalies"))
    fv, ox = trade["ferrovanadium"], trade["oxides"]
    us, va, ci, eu, nea, ofr, bush = (inputs[k] for k in ("usgs", "vanitec", "czechia", "eu", "nea", "ofr_china", "bushveld"))
    ty = str(r["trade_year"])

    def q(text):
        return escape(text, quote=False)

    years = ("2019", "2023", "2024", "2025")
    prod_rows = [row(c, [f'{t(mine[y]["rows"][c])} ({pct(mine[y]["shares"][c])})' for y in years]) for c in COUNTRIES]
    prod_rows.append(row("World total", [t(mine[y]["world"]) for y in years]))

    exp_rows = []
    for tr in (fv, ox):
        for e in tr["exporters"][:6]:
            exp_rows.append(f'<tr><th scope="row">{escape(tr["label"])}</th><td>{escape(e["name"])}</td>'
                            f'<td class="n">{t(e["tonnes"])}</td><td class="n">{pct(e["share"])}</td><td class="n">{pct(e["value_share"])}</td>'
                            f'<td class="n">{t(e["usd_per_tonne"])}</td></tr>')

    market_rows = []
    for m in MARKETS:
        a, b = fv["markets"][m], ox["markets"][m]
        market_rows.append(row(m, [t(a["tonnes"]), f'{a["largest"]} {pct(a["largest_share"])}', "own exporter" if a["from_leader"] is None else pct(a["from_leader"]),
                                   "own exporter" if m == "China" else pct(a["share_from"]["China"]), t(b["tonnes"]), f'{b["largest"]} {pct(b["largest_share"])}',
                                   "own exporter" if b["from_leader"] is None else pct(b["from_leader"])]))

    tr_val = load(TRADE)
    vyear = tr_val["years"][-1]
    trade_rows = []
    for code, info in tr_val["codes"].items():
        item = tr_val["years_data"][str(vyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{PLAIN.get(top["name"], top["name"])} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    fvm, oxm = fv["markets"], ox["markets"]
    usf = fvm["United States"]
    us23 = inputs["us_imports_2023"]["ferrovanadium"]
    nz = an["nz_2019"]
    values = {
        "title": escape(TITLE), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": ty, "base_year": r["base_year"],
        "prod_rows": "\n".join(prod_rows), "exp_rows": "\n".join(exp_rows), "market_rows": "\n".join(market_rows),
        "chart_markets": chart_markets(trade), "chart_czechia": chart_czechia(cz), "trade_rows": "\n".join(trade_rows), "value_year": vyear,
        "cn24": pct(mine["2024"]["shares"]["China"]), "ru24": pct(mine["2024"]["shares"]["Russia"]), "za24_s": pct(mine["2024"]["shares"]["South Africa"]),
        "br24": pct(mine["2024"]["shares"]["Brazil"]), "cn19": pct(mine["2019"]["shares"]["China"]), "cn23": pct(mine["2023"]["shares"]["China"]),
        "za19_s": pct(mine["2019"]["shares"]["South Africa"]), "za25_s": pct(mine["2025"]["shares"]["South Africa"]),
        "za24": t(mine["2024"]["rows"]["South Africa"]), "za25": t(mine["2025"]["rows"]["South Africa"]),
        "cn25": pct(mine["2025"]["shares"]["China"]), "cn25b": pct(mine["2025"]["china_share_of_row_sum"]), "sum25": t(mine["2025"]["row_sum"]),
        "w25": t(mine["2025"]["world"]), "w24": t(mine["2024"]["world"]), "cn24_t": t(mine["2024"]["rows"]["China"]),
        "rev_first": t(rev["first_china"]), "rev_first_w": t(rev["first_world"]), "rev_first_s": pct(rev["first_share"]),
        "rev_q": q(inputs["mine_production"]["mcs2026"]["revision"]),
        "myb_scope": q(inputs["mine_production"]["myb2023_table7"]["scope"]), "myb_ru": q(inputs["mine_production"]["myb2023_table7"]["russia_note"]),
        "vt24": t(vt["2024"]["production"]), "vt25": t(vt["2025"]["production"]), "vtc25": t(vt["2025"]["consumption"]),
        "vt_gap24": t(vt["2024"]["over_usgs"]), "vt_gap25": t(vt["2025"]["over_usgs"]),
        "us_sec": t(us["us_secondary_2025_t"]), "us_nir": f'{us["us_net_import_reliance_2025_pct"]}%',
        "q_coproduct": q(us["coproduct"]), "q_steel_dep": q(us["steel_dependence"]), "q_us_use": q(us["us_use"]), "q_brazil": q(us["brazil_tariff"]),
        "q_vrfb": q(us["vrfb_challenges"]), "q_inter": q(us["interchangeable"]), "q_aero": q(us["aerospace"]), "q_resources": q(us["resources"]),
        "q_us_fev": q(us["us_import_sources_fev"]), "q_us_v2o5": q(us["us_import_sources_v2o5"]),
        "v_slag": pct(va["split"]["steelmaking_slag"]), "v_primary": pct(va["split"]["primary_mines"]), "v_secondary": pct(va["split"]["secondary"]),
        "v_st22": pct(va["storage_2022_share"], 1), "v_fb23": pct(va["flow_battery_2023_share"], 1), "v_cn_fb": pct(va["china_share_of_flow_battery_vanadium_2023"]),
        "q_v_china": q(va["china_storage_share_text"]), "q_nz": q(inputs["nzsteel"]), "q_treibacher": q(inputs["treibacher"]),
        "nea_gw": f'{nea["end_2025"]["flow_gw"]:.2f}', "nea_gwh": f'{nea["end_2025"]["flow_gwh"]:.1f}', "nea_share": pct(nea["end_2025"]["flow_share"], 1),
        "nea_li": pct(nea["end_2025"]["lithium_share"], 1), "nea_24": pct(nea["end_2024_flow_share"], 1),
        "q_bushveld": q(bush["july_2026"]), "bush_from": bush["business_rescue_from"], "bush_plan": bush["plan_adopted"],
        "fv_t": t(fv["tonnes"]), "ox_t": t(ox["tonnes"]), "fv_1": pct(fv["exporters"][0]["share"]), "fv_2": pct(fv["exporters"][1]["share"]),
        "fv_3": pct(fv["exporters"][2]["share"]), "ox_1": pct(ox["exporters"][0]["share"]), "ox_2n": ox["exporters"][1]["name"], "ox_2": pct(ox["exporters"][1]["share"]),
        "ox_3n": ox["exporters"][2]["name"], "ox_3": pct(ox["exporters"][2]["share"]), "ox_4n": ox["exporters"][3]["name"], "ox_4": pct(ox["exporters"][3]["share"]),
        "fv_eu1": pct(next(e["share"] for e in fv["eu_as_one"]["exporters"] if e["name"] == "European Union")),
        "fv_cn1": pct(next(e["share"] for e in fv["eu_as_one"]["exporters"] if e["name"] == "China")),
        "fv_intra": t(fv["eu_as_one"]["trade_between_eu_members_tonnes"]),
        "cn_fv_t": t(cn["fev_t"]), "cn_ox_t": t(cn["oxide_t"]), "cn_fv_s": pct(cn["fev_share"]), "cn_ox_s": pct(cn["oxide_share"]),
        "cn_c_lo": t(round(cn["contained_t"][0], -2)), "cn_c_hi": t(round(cn["contained_t"][1], -2)), "cn_o_lo": pct(cn["share_of_output"][0]), "cn_o_hi": pct(cn["share_of_output"][1]),
        "cn_val": pct(cn["value_share_both"]), "ofr_share": f'{ofr["china_export_share_by_value_pct"]}%', "ofr_mined": f'{ofr["china_mined_share_2023_pct"]}%',
        "q_ofr": q(ofr["quote"]), "fev_lo": pct(FEV_CONTENT[0]), "fev_hi": pct(FEV_CONTENT[1]), "v2o5": pct(us["v2o5_to_v"]),
        "cn_ox_imp": t(oxm["China"]["tonnes"]), "cn_ox_ru": pct(oxm["China"]["share_from"]["Russia"]),
        "cn_fv_imp": t(fvm["China"]["tonnes"]), "cn_fv_ru": pct(fvm["China"]["share_from"]["Russia"]),
        "eu_ox_ru": pct(oxm["European Union"]["share_from"]["Russia"]), "eu_ox_br": pct(oxm["European Union"]["share_from"]["Brazil"]),
        "eu_ox_t": t(oxm["European Union"]["tonnes"]), "eu_ox_ru_t": t(next(s["tonnes"] for s in oxm["European Union"]["suppliers"] if s["name"] == "Russia")),
        "eu_fv_ru_t": t(round(fvm["European Union"]["share_from"]["Russia"] * fvm["European Union"]["tonnes"])),
        "eu_fv_za": pct(fvm["European Union"]["share_from"]["South Africa"]), "eu_fv_kr": pct(supplier(fvm["European Union"], "South Korea")["share"]),
        "eu_fv_cn": pct(fvm["European Union"]["share_from"]["China"]), "eu_fv_t": t(fvm["European Union"]["tonnes"]),
        "jp_fv_cn": pct(fvm["Japan"]["share_from"]["China"]), "kr_fv_cn": pct(fvm["South Korea"]["share_from"]["China"]),
        "kr_ox_cn": pct(oxm["South Korea"]["share_from"]["China"]), "jp_ox_kr": pct(supplier(oxm["Japan"], "South Korea")["share"]),
        "in_fv_kr": pct(supplier(fvm["India"], "South Korea")["share"]), "in_fv_jp": pct(supplier(fvm["India"], "Japan")["share"]),
        "us_fv_ca": pct(supplier(usf, "Canada")["share"]), "us_fv_cz": pct(supplier(usf, "Czechia")["share"]), "us_fv_at": pct(supplier(usf, "Austria")["share"]),
        "us_fv_t": t(usf["tonnes"]), "us_ox_za": pct(oxm["United States"]["share_from"]["South Africa"]), "us_ox_br": pct(oxm["United States"]["share_from"]["Brazil"]),
        "us23_cz_usd": f'{us23["Czechia"]["usd"] / 1e6:.1f}', "us23_total_usd": f'{us23["Total"]["usd"] / 1e6:.1f}', "us23_total_t": t(us23["Total"]["gross_kg"] / 1000),
        "q_us23_fn": q(inputs["us_imports_2023"]["czechia_footnote"]),
        "q_cz_usgs": q(ci["usgs_myb2023"]), "q_cz_about": q(ci["company_about"]),
        "cz23": t(ci["fev_output_t"]["2023"]), "cz24": t(ci["fev_output_t"]["2024"]), "cz25": t(ci["fev_output_t"]["2025"]),
        "cz_ox24": t(cz[ty]["oxide_imports_t"]), "cz_ru24": t(cz[ty]["oxide_from_russia_t"]), "cz_ru24_s": pct(cz[ty]["oxide_from_russia_t"] / cz[ty]["oxide_imports_t"]),
        "cz_ru22": t(cz["2022"]["oxide_from_russia_t"]), "cz_ru23": t(cz["2023"]["oxide_from_russia_t"]), "ru_cn23": t(cz["2023"]["russia_oxide_to_china_t"]),
        "ru_cn22": t(cz["2022"]["russia_oxide_to_china_t"]), "cz_fx23": t(cz["2023"]["fev_exports_t"]), "cz_fx24": t(cz[ty]["fev_exports_t"]),
        "cz_fx22": t(cz["2022"]["fev_exports_t"]),
        "at_ox": t(rt["austria_oxide_imports_t"]), "at_nl": t(rt["austria_oxide_from_nl_t"]), "nl_br": t(rt["nl_oxide_from_brazil_t"]),
        "nl_fx": t(rt["nl_fev_exports_t"]), "nl_ox": t(rt["nl_oxide_exports_t"]),
        "tr_x": t(rt["turkey_oxide_exports_t"]), "tr_ru": t(rt["turkey_oxide_from_russia_t"]), "cz_tr": t(rt["czechia_oxide_from_turkey_t"]),
        "nz_t": t(nz["tonnes"]), "nz_s": pct(nz["share"]), "nz_uv": t(nz["usd_per_tonne"]), "fv19_uv": t(nz["world_usd_per_tonne"]),
        "nz_ch": t(nz["to_switzerland_t"]), "fv19_t": t(nz["world_t"]), "fv19_wo": t(nz["world_without_t"]),
        "ox22_t": t(an["oxides_2022_world_t"]), "za_ox22": t(an["sa_oxides_2022_t"]), "za_ox22_uv": t(an["sa_oxides_2022_usd_per_tonne"]),
        "mz_ox22": t(an["mozambique_oxides_2022_t"]),
        "eu_ann_2825": q(eu["annex_xxi_2825"]), "sc_ru": pct(inputs["scrreen2"]["eu_sourcing_processed"]["Russia"]),
        "sc_cn_proc": pct(inputs["scrreen2"]["global_processing"]["China"]),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, vanadium, 2026 edition", "mcs2025": "USGS, vanadium, 2025 edition", "myb2023": "USGS Minerals Yearbook 2023, vanadium",
              "ofr_china": "USGS Open-File Report 2026-1018", "vanitec_stats": "Vanitec, production and consumption statistics",
              "vanitec_making": "Vanitec, Making vanadium", "vanitec_2022": "Vanitec, press release of 1 June 2023", "vanitec_esc": "Vanitec, flow-battery factsheet",
              "vanitec_china": "Vanitec, 5 March 2026", "nea2026": "National Energy Administration of China, storage report 2026",
              "czech_ar2024": "Czech Vanadium, annual report 2024", "czech_ar2025": "Czech Vanadium, annual report 2025", "czech_about": "Czech Vanadium, About us",
              "treibacher": "Treibacher Industrie, Company", "nzsteel": "New Zealand Steel, Iron making", "bushveld": "Bushveld Vametco Alloys, update report of 31 July 2026",
              "eu833": "Council Regulation (EU) No 833/2014, consolidated", "eu2023_2878": "Council Regulation (EU) 2023/2878", "eu_crma": "Regulation (EU) 2024/1252",
              "scrreen2": "SCRREEN2 vanadium factsheet", "wco_ch26": "WCO, HS 2017, Chapter 26", "baci": "CEPII BACI V202601",
              "steel_note": "Steel alloying metals note"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def deck(r):
    m, fv, ox = r["mine"], r["trade_by_weight"]["ferrovanadium"], r["trade_by_weight"]["oxides"]
    return (f'China produced {pct(m["2024"]["shares"]["China"])} of world mine output of vanadium in 2024, on USGS figures, and '
            f'{pct(r["china_exports"]["fev_share"])} of the ferrovanadium traded. Russia supplied {pct(ox["markets"]["European Union"]["share_from"]["Russia"])} '
            f'of the vanadium oxide the EU imported and {pct(ox["markets"]["China"]["share_from"]["Russia"])} of China\'s; Japan and South Korea '
            f'bought most of their ferrovanadium from China, and the United States bought from Canada and Czechia.')


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m, fv = results["mine"], results["trade_by_weight"]["ferrovanadium"]
    data = {
        "title": "Vanadium chain", "h1": TITLE, "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Steel alloying and flow batteries", "stage": "Recovery", "mechanism": "byproduct", "secondary": "capability", "research": True,
            "physics": ("About three-fifths of vanadium comes from the slag of steelworks that smelt titanomagnetite ore, mainly in China and Russia; "
                        "the oxide is turned into ferrovanadium, partly in countries that mine none"),
            "holder": "China",
            "share": (f'{pct(m["2024"]["shares"]["China"])} of mine output (2024, USGS; {pct(m["2025"]["shares"]["China"])} estimated for 2025); '
                      f'{pct(fv["exporters"][1]["share"]) if fv["exporters"][1]["name"] == "China" else "n/a"} of ferrovanadium trade by weight'),
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote vanadium_chain.json and vanadium-chain.html: China %s of mine output (2024); Austria, China, Czechia lead ferrovanadium trade; "
          "Russia %s of EU oxide imports" % (pct(m["2024"]["shares"]["China"]), pct(results["trade_by_weight"]["oxides"]["markets"]["European Union"]["share_from"]["Russia"])))


if __name__ == "__main__":
    build()
