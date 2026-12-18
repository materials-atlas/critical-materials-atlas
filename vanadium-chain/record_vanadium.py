"""Build the static vanadium study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations, transcribed and checked 28 November and 16 December 2026),
article.html.in, the tables in data/ (EU trade and production from Eurostat, written by pull_vanadium_tables.py; plants,
sourcing links, conversion factors, legal events, company records and EU reference figures transcribed from saved
documents), out/vanadium_exposure.json (world trade by weight and each market's suppliers, written by
extract_exposure.py) and out/vanadium_trade.json (world trade by value). No network access. Run from the repository root:
    python vanadium-chain/record_vanadium.py
"""
from __future__ import annotations

import csv
from html import escape
import json
from pathlib import Path
from string import Template
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import europe_tables as et  # noqa: E402

INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "vanadium_exposure.json"
TRADE = HERE / "out" / "vanadium_trade.json"
OUT = HERE / "out" / "vanadium_chain.json"
ARTICLE = HERE / "vanadium-chain.html"
DATA = HERE / "data"

TITLE = "The EU makes its own ferrovanadium from imported oxide, 70% of it Russian in 2025, by mass"
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
COUNTRIES = ("China", "Russia", "South Africa", "Brazil")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
FEV_CONTENT = (0.45, 0.80)      # the grades USGS gives for ferrovanadium: "either 45%-to-50% or 80% vanadium"
NAVY, TEAL, AMBER, INK, GREY, RULE = "#15323a", "#0e7c74", "#b7791f", "#1a1f24", "#aab5ba", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
PLAIN = {"Russian Federation": "Russia", "Czech Republic": "Czechia", "Rep. of Korea": "South Korea", "USA": "United States"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
LINE_LABEL = {"oxide": "Vanadium oxides and hydroxides", "fev": "Ferro-vanadium", "slag_v": "Steelmaking waste for vanadium extraction",
              "ores": "Niobium, tantalum or vanadium ores", "vmetal": "Unwrought vanadium and powders", "scrap": "Waste and scrap of six metals",
              "articles": "Articles of gallium, indium, vanadium", "vanadates": "Zincates and vanadates", "carbides": "Carbides of six elements",
              "nitrides": "Hydrides; nitrides", "residues": "Other slag, ash and residues", "pig_iron": "Alloy pig iron with 0.5% to 1% vanadium"}
LINE_ORDER = ("oxide", "fev", "slag_v", "vmetal", "ores", "vanadates", "carbides", "nitrides", "scrap", "articles", "residues", "pig_iron")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def t(x):
    return f"{round(x):,}"


def row(label, cells):
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f'<td class="n">{escape(str(c))}</td>' for c in cells) + "</tr>")


def cells_row(cells, numeric=()):
    out = []
    for i, c in enumerate(cells):
        if i == 0:
            out.append(f'<th scope="row">{c}</th>')
        else:
            out.append(f'<td class="n">{c}</td>' if i in numeric else f"<td>{c}</td>")
    return "<tr>" + "".join(out) + "</tr>"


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

    # world trade by weight (BACI)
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

    # Austria, the Netherlands and Turkey: the routes the world record shows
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
              "turkey_oxide_exports_t": tr_x["tonnes"], "turkey_oxide_from_russia_t": tr_from_ru, "czechia_oxide_from_turkey_t": cz_from_tr,
              "russia_oxide_to_china_t": {y: next((s["tonnes"] for s in by[y]["oxides"]["exports_of"]["Russia"]["top"] if s["name"] == "China"), 0)
                                          for y in ("2022", "2023")}}
    nz = next(e for e in by[base]["ferrovanadium"]["world"]["exporters"] if e["name"] == "New Zealand")
    nz19 = {"tonnes": nz["tonnes"], "usd_per_tonne": nz["usd_per_tonne"], "world_usd_per_tonne": by[base]["ferrovanadium"]["world"]["usd_per_tonne"],
            "world_t": by[base]["ferrovanadium"]["world"]["tonnes"], "share": nz["share"],
            "to_switzerland_t": next(s["tonnes"] for s in by[base]["ferrovanadium"]["exports_of"]["New Zealand"]["top"] if s["name"] == "Switzerland")}
    nz19["world_without_t"] = nz19["world_t"] - nz19["tonnes"]
    sa22 = by["2022"]["oxides"]["world"]
    sa22x = next(e for e in sa22["exporters"] if e["name"] == "South Africa")
    anomalies = {"nz_2019": nz19, "oxides_2022_world_t": sa22["tonnes"], "sa_oxides_2022_t": sa22x["tonnes"], "sa_oxides_2022_usd_per_tonne": sa22x["usd_per_tonne"],
                 "mozambique_oxides_2022_t": next(i["tonnes"] for i in sa22["importers"] if i["name"] == "Mozambique")}

    # the EU's own record (Eurostat, plants, links, factors)
    eu_ox_b, eu_fv_b = ox["markets"]["European Union"], fv["markets"]["European Union"]
    baci_ox = {"t": eu_ox_b["tonnes"], "ru": eu_ox_b["share_from"]["Russia"], "ru_t": next(s["tonnes"] for s in eu_ox_b["suppliers"] if s["name"] == "Russia"),
               "br_t": next(s["tonnes"] for s in eu_ox_b["suppliers"] if s["name"] == "Brazil"),
               "tr_t": next((s["tonnes"] for s in eu_ox_b["suppliers"] if s["name"] == "Turkey"), 0)}
    E = et.evaluate(mine["2024"]["shares"], baci_ox, {"t": eu_fv_b["tonnes"]})

    us_fv = fv["markets"]["United States"]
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
        (ox["markets"]["China"]["share_from"]["Russia"] > 0.99, "China no longer buys almost all its oxide from Russia"),
        (fv["markets"]["Japan"]["largest"] == "China" and fv["markets"]["South Korea"]["largest"] == "China"
         and fv["markets"]["Japan"]["share_from"]["China"] > 0.55 and fv["markets"]["South Korea"]["share_from"]["China"] > 0.7,
         "Japan and South Korea no longer buy most of their ferrovanadium from China"),
        ([s["name"] for s in us_fv["suppliers"][:2]] == ["Canada", "Czechia"] and us_fv["share_from"]["China"] < 0.01,
         "the United States' ferrovanadium suppliers have changed"),
        (fv["markets"]["India"]["largest"] == "South Korea", "India's largest ferrovanadium supplier has changed"),
        (routes["russia_oxide_to_china_t"]["2023"] > 4 * routes["russia_oxide_to_china_t"]["2022"], "Russia's oxide exports to China no longer rose steeply in 2023"),
        (0.07 < china["share_of_output"][0] and china["share_of_output"][1] < 0.12, "China's exports in contained vanadium have left the range the page gives"),
        (nz19["usd_per_tonne"] < 0.1 * nz19["world_usd_per_tonne"] and nz19["share"] > 0.2, "the 2019 New Zealand reading has changed"),
        (routes["austria_top"] == "Netherlands" and routes["austria_oxide_from_nl_t"] / routes["austria_oxide_imports_t"] > 0.95,
         "Austria no longer buys its oxide almost wholly through the Netherlands"),
        (0.6 < mine["2019"]["shares"]["China"] < 0.7 and 0.66 < mine["2023"]["shares"]["China"] < 0.68, "the yearbook shares for China have changed"),
        (china["value_share_both"] > inputs["ofr_china"]["china_export_share_by_value_pct"] / 100, "China's 2024 value share is no longer above the USGS 2020-2023 average"),
        # BACI against the EU's own declarations, 2024
        (abs(baci_ox["ru_t"] - E["oxide"]["2024"]["t"] * E["oxide"]["2024"]["ru_mass"]) < 5, "BACI's and Eurostat's Russian oxide tonnage for 2024 no longer agree"),
        (baci_ox["t"] > E["oxide"]["2024"]["t"] + 3000 and baci_ox["br_t"] > 2 * E["oxide"]["2024"]["br_mass"] * E["oxide"]["2024"]["t"] and baci_ox["tr_t"] > 1000,
         "the BACI note (Brazil and Türkiye tonnage added) no longer holds"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("vanadium page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "revision": revision, "vanitec": vanitec,
            "trade_by_weight": trade, "china_exports": china, "routes": routes, "anomalies": anomalies, "baci_eu_oxide_2024": baci_ox,
            "europe": E}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2, h / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_markets(trade):
    """Share of each market's imports from one supplier: ferrovanadium from China, oxides from Russia."""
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
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of each market\'s imports bought from China (ferrovanadium) and Russia (oxides)" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_czechia(E):
    """Czechia: Russian oxide in (Eurostat) and the plant's output (company), by year."""
    left, plot, h, gap, step = 52, 330, 11, 2, 34
    years = [str(y) for y in range(2019, 2026)]
    out = {}
    for y in years:
        r = E["czv_output"].get(int(y), {})
        out[y] = (r.get("t_fev"), "t of ferrovanadium") if y >= "2023" else (r.get("t_vanadium"), "t of vanadium")
    top = max(max(E["oxide"][y]["cz_ru_t"] for y in years), max(v for v, _ in out.values() if v))
    body, y = [], 30
    body.append(f'<rect x="{left}" y="6" width="11" height="11" rx="2" fill="{NAVY}"/><text x="{left + 16}" y="16" fill="{INK}">Oxide from Russia (customs)</text>'
                f'<rect x="{left + 220}" y="6" width="11" height="11" rx="2" fill="{TEAL}"/><text x="{left + 236}" y="16" fill="{INK}">Plant output (company)</text>')
    for yr in years:
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{yr}</text>')
        ru = E["oxide"][yr]["cz_ru_t"]
        w = ru / top * plot
        body.append(bar(left, y, w, h, NAVY, f"Czechia {yr}: {t(ru)} t of vanadium oxide imported from Russia"))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 10}" fill="{INK}" font-size="11.5">{t(ru)}</text>')
        v, unit = out[yr]
        yy = y + h + gap
        if v:
            w = v / top * plot
            body.append(bar(left, yy, w, h, TEAL, f"Czech Vanadium {yr}: {t(v)} {unit}"))
            body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{yy + 10}" fill="{INK}" font-size="11.5">{t(v)} {unit}</text>')
        else:
            body.append(f'<text x="{left + 6}" y="{yy + 10}" fill="{INK}" font-size="11.5">output not read</text>')
        y += step
    return (f'<svg viewBox="0 0 540 {y + 2}" role="img" aria-label="Czechia: vanadium oxide imported from Russia and the plant output, 2019 to 2025" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="26" y2="{y - 4}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_monthly(E):
    """Czechia's monthly oxide imports from Russia, January 2022 onwards."""
    s = {m: v for m, v in E["cz_monthly"]["series"].items() if m >= "2022-01"}
    months = sorted(s)
    left, top_pad, h = 40, 14, 150
    w_bar, gap = 8, 2
    top = max(s.values())
    body = []
    for i, m in enumerate(months):
        x = left + i * (w_bar + gap)
        v = s[m]
        hh = v / top * h
        if v > 0:
            body.append(bar(x, top_pad + h - hh, w_bar, max(hh, 1), NAVY, f"{m}: {t(v)} t of vanadium oxide from Russia into Czechia"))
        else:
            body.append(f'<path d="M{x} {top_pad + h - 2}h{w_bar}v2h-{w_bar}z" fill="{AMBER}"><title>{m}: none</title></path>')
        if m.endswith("-01"):
            body.append(f'<text x="{x}" y="{top_pad + h + 16}" fill="{INK}">{m[:4]}</text>')
    for v in (500, 1000):
        yy = top_pad + h - v / top * h
        body.append(f'<line x1="{left}" x2="{left + len(months) * (w_bar + gap)}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{RULE}"/>'
                    f'<text x="{left - 6}" y="{yy + 4:.1f}" fill="{INK}" text-anchor="end">{v:,}</text>')
    zx = left + months.index("2023-05") * (w_bar + gap)
    body.append(f'<text x="{zx - 4}" y="{top_pad + h - 8}" fill="{AMBER}" font-size="11.5">none, May to August 2023</text>')
    width = left + len(months) * (w_bar + gap) + 10
    return (f'<svg viewBox="0 0 {width} {top_pad + h + 24}" role="img" aria-label="Czechia monthly imports of vanadium oxide from Russia, tonnes" '
            f'style="{FONT};font-size:12px">' + "".join(body) + "</svg>")


def europe_values(inputs, r, src):
    """Every Europe value and table of the page."""
    E = r["europe"]
    L = E["lines"]
    last = et.LAST
    ox, fv = E["oxide"], E["fev"]
    cr = load(DATA / "code_resolution.json")
    cf = load(DATA / "content_factors.json")
    ref = load(DATA / "eu_reference.json")
    rec = load(DATA / "company_records.json")
    links = load(DATA / "sourcing_links.json")
    V = {}

    def origins(k, y=last, n=3):
        d = L[k][y]
        tot = d["kg"]
        return "; ".join(f"{escape(o)} {pct(v[0] / tot)}" for o, v in d["origins"][:n] if tot) or "none"

    rows = []
    for k in LINE_ORDER:
        d = L[k][last]
        line = next(x for x in cr["lines"] if x["key"] == k)
        small = d["kg"] < 1000
        rows.append(cells_row([escape(line["cn8"]), escape(LINE_LABEL[k]), "under 1" if small else t(d["kg"] / 1000), f'{d["eur"] / 1e6:,.1f}',
                               "—" if small or not d["eur_per_kg"] else f'{d["eur_per_kg"]:,.2f}', t(d["exp_kg"] / 1000), "—" if small else origins(k)], numeric=(2, 3, 4, 5)))
    V["lines_table"] = "\n".join(rows)
    srows = []
    for y in et.YEARS:
        srows.append(cells_row([y, t(ox[y]["t"]), pct(ox[y]["ru_mass"]), pct(ox[y]["ru_value"]), pct(ox[y]["hidden_mass"]), t(fv[y]["t"]), t(fv[y]["exp_t"])],
                               numeric=(1, 2, 3, 4, 5, 6)))
    V["series_table"] = "\n".join(srows)
    V["ox_sentence"] = (f"In {last} the EU imported {t(ox[last]['t'])} tonnes of vanadium oxides and hydroxides from outside the EU, worth EUR {ox[last]['meur']:,.0f} million; "
                        f"{pct(ox[last]['ru_mass'])} of the mass and {pct(ox[last]['ru_value'])} of the value came from Russia, {pct(ox[last]['br_mass'])} of the mass from Brazil, "
                        f"{pct(ox[last]['za_mass'])} from South Africa and {pct(ox[last]['cn_mass'])} from China. Russia's share by mass was between "
                        f"{pct(min(ox[y]['ru_mass'] for y in et.YEARS))} and {pct(max(ox[y]['ru_mass'] for y in et.YEARS))} in every year from 2019; in 2021 a further "
                        f"{pct(ox['2021']['hidden_mass'])} was declared with its origin withheld. Russian oxide was cheaper per kilogram than the average, so its share by value is lower.")
    V["fev_sentence"] = (f"the EU exported {t(fv[last]['exp_t'])} tonnes of ferrovanadium to outside the EU in {last} and imported {t(fv[last]['t'])}, "
                         f"{pct(fv[last]['za'])} from South Africa, {pct(fv[last]['kr'])} from South Korea and {pct(fv[last]['cn'])} from China. "
                         f"In 2023 and 2024 the balance turned: exports fell to {t(fv['2023']['exp_t'])} and {t(fv['2024']['exp_t'])} tonnes while imports were "
                         f"{t(fv['2023']['t'])} and {t(fv['2024']['t'])}. Russia supplied under 1% by mass of the EU's ferrovanadium imports from outside the EU in every year from 2019 to {last}. These are the same Eurostat figures as in the "
                         f'<a href="../steel-alloys-chain/steel-alloys-chain">steel alloying metals note</a>.')
    ru_tot = sum(ox[y]["t"] * ox[y]["ru_mass"] for y in et.YEARS)
    cz_tot = sum(ox[y]["cz_ru_t"] for y in et.YEARS)
    V["cz_ru_share"] = f"{100 * cz_tot / ru_tot:.2f}%"
    V["cz_ru_other"] = f"the rest, {t(ru_tot - cz_tot)} tonnes, in the Netherlands in 2022"
    nl22 = E["oxide"]["2022"]["t"] * E["oxide"]["2022"]["ru_mass"] - E["oxide"]["2022"]["cz_ru_t"]
    if abs((ru_tot - cz_tot) - nl22) > 1 or ru_tot - cz_tot > 50:
        raise SystemExit("vanadium page text no longer matches the data: Russian oxide outside Czechia is no longer the 2022 Dutch entry")
    if abs(ox[last]["cz_ru_t"] - ox[last]["t"] * ox[last]["ru_mass"]) > 1:
        raise SystemExit("vanadium page text no longer matches the data: not all Russian oxide of the last year was declared in Czechia")
    V["cz_ext25"] = t(ox[last]["cz_ext_t"])
    V["nl_ox25"] = t(ox[last]["nl_ext_t"])
    nl = {}
    with (DATA / "eu_imports_by_member_state.csv").open(encoding="utf-8") as f:
        for x in csv.DictReader(f):
            if x["cn8"] == et.CN["oxide"] and x["year"] == last and x["importer"] == "Netherlands" and x["origin"] != et.TOT and x["origin"] != "Intra-EU total":
                nl[x["origin"]] = int(x["kg"])
    top_nl = sorted(nl.items(), key=lambda z: -z[1])[:3]
    V["nl_ox_origins"] = ", ".join(f"{o} {t(k / 1000)}" for o, k in top_nl)
    if top_nl[0][0] != "Brazil" or top_nl[1][0] != "South Africa":
        raise SystemExit("vanadium page text no longer matches the data: the Netherlands' oxide origins have changed")
    V["nl_fev_s"] = pct(fv[last]["nl_ext_t"] / fv[last]["t"])
    pc = E["prodcom"]
    V["pc_fev25"] = t(pc["24101265"]["years"][last]["q_t"])
    y25 = pc["24101265"]["years"][last]
    if sorted(y25["conf"]) != ["AT", "CZ", "FR", "LV", "SE"] or sorted(n for n, _ in y25["pub"]) != ["Slovakia", "Spain"]:
        raise SystemExit("vanadium page text no longer matches the data: the PRODCOM member states for ferro-vanadium have changed")
    V["pc_small"] = ", ".join(f"{n} {q:,.0f} t" for n, q in sorted(y25["pub"])) + f" in {last}"
    V["pc_ox24"] = t(pc["20121960"]["years"]["2024"]["q_t"])
    V["pc_ox24_base"] = t(pc["20121960"]["years"]["2024"]["base_t"])
    yrs = [y for y in et.YEARS]
    V["pc_head"] = "".join(f'<th scope="col" class="n">{y}</th>' for y in yrs)

    def pcell(code, y):
        v = pc[code]["years"].get(y)
        if not v or v["q_t"] is None:
            return "not published"
        flag = (v["flag"] or "").replace(":", "")
        if flag == "R":
            return f'{t(v["q_t"])} R ({t(v["base_t"])})'
        return f'{t(v["q_t"])}{" " + flag if flag else ""}'
    V["prodcom_table"] = "\n".join(cells_row([escape(pc[c]["label"])] + [pcell(c, y) for y in yrs], numeric=tuple(range(1, len(yrs) + 1)))
                                   for c in ("24101265", "20121960"))
    b = r["baci_eu_oxide_2024"]
    V.update({"baci_ox24": t(b["t"]), "baci_ox24_ru": pct(b["ru"]), "cx_ox24": t(ox["2024"]["t"]), "cx_ox24_ru": pct(ox["2024"]["ru_mass"])})

    # customs table
    crow = []
    for k in ("oxide", "fev", "slag_v", "slag_old", "ores", "residues", "vmetal", "scrap", "articles", "vanadates", "carbides", "nitrides", "pig_iron"):
        x = next(z for z in cr["lines"] if z["key"] == k)
        crow.append(cells_row([escape(x["cn8"]), f'{escape(x["cn8_text"])}<br><span class="cls">Valid {escape(x["cn8_valid"])}</span>', escape(x["taric10"]),
                               escape(x["us_hts10"]), escape(x["japan"]), escape(x["china"]), f'{escape(x["mixes"])}. <span class="cls">{escape(x["used"])}</span>']))
    V["customs_table"] = "\n".join(crow)

    # conversion steps
    srow = []
    for s in cf["steps"]:
        if "value" in s:
            fct = pct(s["value"], 1)
        elif "low" in s:
            fct = f'{pct(s["low"])} to {pct(s["high"])}'
        elif "values" in s:
            fct = "; ".join(f"{k} {pct(v, 1)}" for k, v in s["values"].items())
        else:
            fct = pct(s["value_v_t"] / s["value_fev_t"], 1)
        source = cf["sources"][s["source"]]
        srow.append(cells_row([escape(s["step"]), fct, escape(s["basis"]), f'{escape(s["class"])}. <a href="{escape(source["url"], quote=True)}">{escape(source["title"])}</a>'], numeric=(1,)))
    V["steps_table"] = "\n".join(srow)
    c = E["contained"]
    g = c[last]["fev_grades"]
    V.update({"uv_za": f'{g["South Africa"]["eur_kg"]:.2f}', "uv_kr": f'{g["South Korea"]["eur_kg"]:.2f}', "uv_cn": f'{g["China"]["eur_kg"]:.2f}',
              "g_kr": pct(g["South Korea"]["grade"]), "g_cn": pct(g["China"]["grade"])})
    if max(g, key=lambda n: g[n]["eur_kg"]) != "South Africa":
        raise SystemExit("vanadium page text no longer matches the data: South African ferrovanadium is no longer the dearest per kilogram")
    czv23 = next(s for s in cf["steps"] if s["step"].startswith("Ferrovanadium made in Czechia"))
    V["czv_grade"] = pct(czv23["value_v_t"] / czv23["value_fev_t"])
    V["us_all"] = pct(next(s for s in cf["steps"] if s["step"].startswith("Ferrovanadium content of US"))["values"]["all origins"], 1)
    if (czv23["value_v_t"], czv23["value_fev_t"]) != (2456, 3073):
        raise SystemExit("vanadium page text no longer matches the data: the Czech 2023 output figures in the text have changed")
    crows = []
    for y in ("2019", "2023", "2024", last):
        k = c[y]
        crows.append(cells_row([y, f'{t(k["oxide_t"][0])} to {t(k["oxide_t"][1])}', f'{t(k["fev_t"][0])} to {t(k["fev_t"][1])} ({t(k["fev_signal_t"])})',
                                f'{t(k["slag_t"][0])} to {t(k["slag_t"][1])}' if k["slag_t"][1] >= 1 else "—", t(k["vmetal_t"]),
                                f'{t(k["total_t"][0])} to {t(k["total_t"][1])}', f'{pct(k["russia_share"][0])} to {pct(k["russia_share"][1])}'], numeric=(1, 2, 3, 4, 5, 6)))
    V["content_table"] = "\n".join(crows)
    V.update({"ru_v_lo": pct(c[last]["russia_share"][0]), "ru_v_hi": pct(c[last]["russia_share"][1]), "ox_ru25": pct(ox[last]["ru_mass"]),
              "ru23_lo": pct(c["2023"]["russia_share"][0]), "ru23_hi": pct(c["2023"]["russia_share"][1]),
              "c_lo": t(round(c[last]["total_t"][0], -2)), "c_hi": t(round(c[last]["total_t"][1], -2)),
              "ru24_lo": pct(c["2024"]["russia_share"][0]), "ru24_hi": pct(c["2024"]["russia_share"][1]),
              "ru_slag24_lo": t(round(c["2024"]["russia_slag_t"][0], -1)), "ru_slag24_hi": t(round(c["2024"]["russia_slag_t"][1], -1))})
    if not (0.40 < c["2024"]["russia_share"][0] < 0.50 and c[last]["russia_slag_t"][1] < 1 and c["2023"]["russia_slag_t"][1] < 1):
        raise SystemExit("vanadium page text no longer matches the data: Russian slag is no longer a 2024-only addition to Russia's share")

    # three layers and links
    trow = []
    for x in E["three_layers"]:
        l3 = x["layer3"]
        trow.append(cells_row([f'{escape(x["stage"])}<br><span class="cls">{escape(x["line"])}</span>',
                               f'{escape(x["layer1"]["text"])} <span class="cls">({escape(x["layer1"]["class"])}; {escape(x["layer1"]["source"])})</span>',
                               f'{escape(x["layer2"]["text"])} <span class="cls">({escape(x["layer2"]["class"])})</span>',
                               f'{l3["links"]} links; {l3["named"]} name a seller, origin or owner; {l3["russia"]} name Russia, {l3["china"]} name China']))
    V["three_table"] = "\n".join(trow)
    LL = [x for x in links["links"] if x["europe"]]
    V["n_links"], V["n_links_eu"] = str(E["links_total"]), str(E["links_europe"])
    V["n_china_eu"] = {1: "one", 2: "two", 3: "three"}.get(sum(1 for x in LL if x["china"]), str(sum(1 for x in LL if x["china"])))
    if sum(1 for x in LL if x["china"]) != 2:
        raise SystemExit("vanadium page text no longer matches the data: the count of European links naming China is no longer two")
    so = [x for x in LL if x["stage"] in ("slag, ore and residues", "vanadium oxide")]
    V["n_ru_so"], V["n_cn_so"] = str(sum(1 for x in so if x["russia"])), str(sum(1 for x in so if x["china"]))
    lrow = []
    for x in LL:
        s = links["sources"][x["source"]]
        title = escape(s["title"])
        src_html = f'<a href="{escape(s["url"], quote=True)}">{title}</a>' if s.get("url") else title
        lrow.append(cells_row([escape(x["buyer"]), f'{escape(x["seller"])} ({escape(x["seller_country"])})', escape(x["product"]), escape(x["relation"]),
                               escape(x["period"]), escape(x["class"]), src_html]))
    V["links_table"] = "\n".join(lrow)

    # plants
    prow = []
    with (DATA / "plants.csv").open(encoding="utf-8") as f:
        for p in csv.DictReader(f):
            cap = p["capacity"] + (f' <span class="cls">({escape(p["capacity_basis"])})</span>' if p["capacity_basis"] else "")
            outp = p["output"] + (f' <span class="cls">({escape(p["output_basis"])})</span>' if p["output_basis"] else "")
            prow.append(cells_row([f'{escape(p["operator"])}, {escape(p["place"])} ({escape(p["country"])})', escape(p["stage"]), escape(p["status"]),
                                   cap, outp, escape(p["feed"]), escape(p["class"])]))
    V["plants_table"] = "\n".join(prow)
    sl = E["slag"]
    V.update({"at_ru19": t(sl["austria_ru_t"]["2019"]), "at_ru22": t(sl["austria_ru_t"]["2022"]), "slag24": t(sl["v"]["2024"]["t"])})

    # episode
    cz = rec["czech_vanadium"]
    out = {o["year"]: o for o in cz["output"]}
    q = lambda s: escape(s, quote=False)  # noqa: E731
    cm = E["cz_monthly"]
    lm = cm["last_month"]
    V.update({"q_stop": q(cz["stoppage_2023"]["quote"]), "q_stop_en": q(cz["stoppage_2023"]["translation"]),
              "q_short": q(cz["shortage_2023"]["quote"]), "q_short_en": q(cz["shortage_2023"]["translation"]),
              "q_summer": q(cz["summer_shutdown_length"]["quote"]), "q_summer_en": q(cz["summer_shutdown_length"]["translation"]),
              "cz23": t(out[2023]["t_fev"]), "cz24": t(out[2024]["t_fev"]), "cz25": t(out[2025]["t_fev"]),
              "fev_exp23": t(fv["2023"]["exp_t"]), "fev_imp23": t(fv["2023"]["t"]),
              "last_month_name": MONTHS[int(lm[5:]) - 1], "last_month_year": lm[:4], "last_month_label": f'{MONTHS[int(lm[5:]) - 1]} {lm[:4]}',
              "cz_ytd": t(cm["ytd_t"]), "cz_prev": t(cm["prev_ytd_t"]), "chart_monthly": chart_monthly(E), "chart_czechia": chart_czechia(E)})
    zeros = [m for m, v in cm["series"].items() if v == 0]
    if zeros != ["2023-05", "2023-06", "2023-07", "2023-08"]:
        raise SystemExit("vanadium page text no longer matches the data: the months without Russian oxide in Czechia are no longer May to August 2023 only")
    if not (out[2024]["t_fev"] > out[2023]["t_fev"] and out[2025]["t_fev"] > out[2024]["t_fev"]):
        raise SystemExit("vanadium page text no longer matches the data: the Czech output recovery has changed")

    # goods
    G = E["goods"]
    gi = next(x for x in cf["goods"] if x["key"] == "steel")["inputs"]
    V.update({"vt25c": t(gi["consumption_t"]), "steel_share": pct(gi["steel_share"]), "crude_mt": f'{gi["crude_steel_t"] / 1e6:,.1f}',
              "f_c": f'{G["steel"]["factor_kg_t"][1]:.3f}', "gyear": G["year"]})
    tf = next(x for x in cf["goods"] if x["key"] == "tool")
    hf = next(x for x in cf["goods"] if x["key"] == "hss")
    if tf["low"] != 0 or hf["low"] != 0:
        raise SystemExit("vanadium page text no longer matches the data: the tool and high-speed steel low ends are no longer zero")
    grow = [cells_row(["Steel other than tool and high-speed steel", "CN 7206 to 7229, 7301 to 7306, less the lines below", f'{G["steel"]["t"] / 1000:,.0f}',
                       f'{G["steel"]["factor_kg_t"][0]:.3f} to {G["steel"]["factor_kg_t"][2]:.3f} kg per tonne (world average)',
                       " / ".join(t(v) for v in G["steel"]["v_t"])], numeric=(2, 4)),
            cells_row(["Tool steel", "CN 7224 10 10, 7224 90 02, 7225 30 10, 7225 40 12, 7226 91 20, 7228 30 20, 7228 40 10, 7228 50 20, 7228 60 20", f'{G["tool"]["t"] / 1000:,.1f}',
                       f'{pct(tf["low"], 2)} to {pct(tf["high"], 2)}, central {pct(tf["central"], 2)} (low: the EU definition admits tool steel without vanadium; central and high: H13 composition limits)',
                       " / ".join(t(v) for v in G["tool"]["v_t"])], numeric=(2, 4)),
            cells_row(["High-speed steel", "CN 7226 20 00, 7227 10 00, 7228 10", f'{G["hss"]["t"] / 1000:,.1f}',
                       f'{pct(hf["low"], 2)} to {pct(hf["high"], 2)} (low: the EU definition admits high-speed steel without vanadium; central and high: HS6-5-2C typical analysis)',
                       " / ".join(t(v) for v in G["hss"]["v_t"])], numeric=(2, 4)),
            cells_row(["Titanium articles", "CN 8108 90", f'{G["titanium"]["t"] / 1000:,.1f}', "upper bound only: 4% if all were Ti-6Al-4V",
                       f'at most {t(G["titanium"]["v_upper_t"])}, not in the total'], numeric=(2,))]
    V["goods_table"] = "\n".join(grow)
    V.update({"g_total": t(round(G["total_v_t"][1], -2)), "g_total_lo": t(round(G["oat"]["steel_factor"][0], -2)), "g_total_hi": t(round(G["oat"]["steel_factor"][1], -2)),
              "g_cn_s": pct(G["steel"]["china_share"]),
              "g_tool_lo": t(round(G["oat"]["tool_hss_grades"][0], -2)), "g_tool_hi": t(round(G["oat"]["tool_hss_grades"][1], -2))})
    V["nofactor_table"] = "\n".join(cells_row([escape(v["label"]), escape(v["codes"]), f'{v["t"] / 1000:,.1f}' if "t" in v else "not measured", escape(v["why"])], numeric=(2,))
                                    for v in G["no_factor"].values())

    # cross-check with the EU reference sources
    sc, rm, crm = ref["scrreen2"], ref["rmis"], ref["crm2023"]
    x = E["xcheck"]
    p20 = pc["24101265"]["years"]["2020"]
    xr = [
        ("EU oxide imports, 2019", f'{t(x["oxide_2019_t"][0])} t (SCRREEN, Eurostat 2020)', f'{t(x["oxide_2019_t"][1])} t', "Agree."),
        ("EU oxide imports, 2021", f'{t(x["oxide_2021_t"][0])} t (SCRREEN)', f'{t(x["oxide_2021_t"][1])} t', "Within 1%; Eurostat revises past months."),
        ("EU ferrovanadium imports, 2021", f'{t(x["fev_2021_t"][0])} t (SCRREEN)', f'{t(x["fev_2021_t"][1])} t', "Agree within 0.2%."),
        ("Russia's share of EU oxide imports, 2021", "about 70% (SCRREEN)", f'{pct(x["oxide_2021_ru"][1])} by mass, with {pct(x["oxide_2021_ru"][2])} of undisclosed origin',
         "Close; the factsheet does not say how it treated the undisclosed origin."),
        ("EU processing-stage suppliers", "Russia 44%, South Korea 17%, South Africa 16%, China 12%, Brazil 7%, 2016-2020 average (SCRREEN)",
         f'Oxide {last}: Russia {pct(ox[last]["ru_mass"])}; ferrovanadium {last}: South Africa {pct(fv[last]["za"])}, South Korea {pct(fv[last]["kr"])}, China {pct(fv[last]["cn"])}',
         "Different scope: the factsheet pools oxide, ferrovanadium and metal over five years; this note keeps the lines apart."),
        ("EU import reliance, processing", "100% (SCRREEN tables) and 46.3% for 2010-2020 (SCRREEN text); not calculable (2023 study)",
         "not computed: the EU makes ferrovanadium from imported oxide and exports more alloy than it imports in most years",
         "The reference sources disagree with each other; the figure depends on whether the oxide and the alloy are pooled."),
        ("EU ferrovanadium output, 2020", f'{t(rm["eu_fev_2020_t"]["EU"])} t: Austria {t(rm["eu_fev_2020_t"]["Austria"])}, Czechia {t(rm["eu_fev_2020_t"]["Czechia"])} (RMIS)',
         f'{t(p20["q_t"])} t, Eurostat estimate; the Czech plant reports {t(out[2020]["t_vanadium"])} t of vanadium',
         "Differ: RMIS sums producer estimates for two plants; PRODCOM is sold production of all reporting firms, estimated where confidential."),
        ("EU vanadium consumption", "about 12,900 t a year, 2016-2020, about 15% of world consumption (SCRREEN)",
         f'Modelled vanadium in imports of vanadium products: {t(c["2019"]["total_t"][0])} to {t(c["2019"]["total_t"][1])} t in 2019, {t(c[last]["total_t"][0])} to {t(c[last]["total_t"][1])} t in {last}',
         "Same order. Imports less exports of the alloy, plus recycled and domestic feed, would be needed for consumption."),
        ("End-of-life recycling input rate", "1% (RMIS, MSA 2016), 2% (SCRREEN, 2012-2016), 6% (SCRREEN citing a 2021 paper)", "not measured here",
         "The sources differ by method and year; all are low."),
        ("Global feed by source", "slag 73%, primary 17%, secondary 10%, 2021 (RMIS)", "slag 59%, primary 26%, secondary 15% (industry association)",
         "Differ by source and year; both put steelmaking slag first."),
        ("World mine share of China", f'{pct(rm["primary_shares"]["China"])} (RMIS, year not given); 62% (2023 study)', f'{pct(r["mine"]["2024"]["shares"]["China"])} in 2024 (USGS)',
         "Different years and editions; USGS revised China's 2024 figure upward."),
        ("EU ferrovanadium imports, value, 2025", f'EUR {x["rmis_fev_imports_2025_meur"][0]:.2f} million (RMIS)', f'EUR {x["rmis_fev_imports_2025_meur"][1]:.2f} million',
         "Agree within 0.3%; different Eurostat updates."),
        ("EU oxide imports, value, 2025", f'EUR {x["rmis_oxide_imports_2025_meur"][0]:.2f} million (RMIS)', f'EUR {x["rmis_oxide_imports_2025_meur"][1]:.2f} million', "Agree."),
    ]
    V["xcheck_table"] = "\n".join(cells_row([escape(a), escape(b_), escape(c_), escape(d_)]) for a, b_, c_, d_ in xr)
    msa = sc["msa_2012_2016_t"]
    V.update({"msa_pri": t(msa["C.1.2 imports of primary material"]), "msa_proc": t(msa["D.1.3 imports of processed material"]),
              "msa_eol": t(msa["E.1.6 end-of-life products collected"]), "msa_rec": t(msa["G.1.2 secondary material from post-consumer recycling sent to processing"])})
    if abs(x["oxide_2019_t"][0] - x["oxide_2019_t"][1]) > 5 or abs(x["rmis_oxide_imports_2025_meur"][0] - x["rmis_oxide_imports_2025_meur"][1]) > 0.1:
        raise SystemExit("vanadium page text no longer matches the data: an 'Agree' in the reference cross-check no longer holds")
    if abs(x["fev_2021_t"][0] / x["fev_2021_t"][1] - 1) > 0.002 or abs(x["oxide_2021_t"][0] / x["oxide_2021_t"][1] - 1) > 0.01:
        raise SystemExit("vanadium page text no longer matches the data: the 2021 cross-check margins no longer hold")
    return V


def findings(r, V):
    E = r["europe"]
    last = et.LAST
    ox, fv, c, G = E["oxide"], E["fev"], E["contained"][last], E["goods"]
    pc = E["prodcom"]["24101265"]["years"][last]["q_t"]
    items = [
        f'<strong>The EU makes ferrovanadium and buys the feed.</strong> EU sold production of ferrovanadium was {t(pc)} tonnes in {last} (Eurostat estimate); in {last} the EU exported {t(fv[last]["exp_t"])} tonnes to outside the EU and imported {t(fv[last]["t"])}. Its main vanadium import is oxide: {t(ox[last]["t"])} tonnes in {last}. <span class="cls">Official statistics; tonnes of product.</span>',
        f'<strong>Russia supplies the oxide, through one member state.</strong> {pct(ox[last]["ru_mass"])} of the EU\'s oxide imports by mass ({pct(ox[last]["ru_value"])} by value) came from Russia in {last}, and every tonne of it was declared in Czechia, where Czech Vanadium turns oxide into ferrovanadium. The EU\'s import ban on Russian goods covers ferro-alloys and, since April 2026, steelmaking slag, and excepts the oxide line. <span class="cls">Official statistics; legal text.</span>',
        f'<strong>In vanadium content Russia\'s share is lower than in mass.</strong> On stated grade scenarios Russian oxide carried {V["ru_v_lo"]} to {V["ru_v_hi"]} of the vanadium in the EU\'s {last} imports of oxide, ferrovanadium, vanadium slag and vanadium metal, which carried {V["c_lo"]} to {V["c_hi"]} tonnes of vanadium in all; lines that mix vanadium with other elements are not converted. <span class="cls">Modelled.</span>',
        f'<strong>A real stop, in 2023.</strong> Czechia imported no Russian oxide from May to August 2023; the company reports a several-month stoppage while the import of its main raw material went once more through approval on the Russian side, its ferrovanadium output fell to {V["cz23"]} tonnes, and the EU imported more ferrovanadium than it exported in 2023 and 2024. Russian oxide flows resumed and in January to {V["last_month_name"]} {V["last_month_year"]} were above the same months of the year before. <span class="cls">Official statistics; company statements.</span>',
        f'<strong>China leads production, not the EU\'s supply.</strong> China had {pct(r["mine"]["2024"]["shares"]["China"])} of world mine output in 2024 (USGS) and {pct(load(DATA / "eu_reference.json")["rmis"]["fev_shares"]["China"])} of ferrovanadium output (JRC, 2020 by its totals), but {pct(fv[last]["cn"])} of the EU\'s ferrovanadium imports and {pct(ox[last]["cn_mass"])} of its oxide imports by mass in {last}; {V["n_china_eu"]} of {V["n_links_eu"]} documented sourcing links for plants in Europe name China. <span class="cls">Official statistics; official database; documents.</span>',
        f'<strong>Steel brings vanadium in too.</strong> Imported steel carried roughly {V["g_total"]} tonnes of vanadium in {G["year"]}, {V["g_tool_lo"]} to {V["g_total_hi"] if G["oat"]["steel_factor"][1] > G["oat"]["tool_hss_grades"][1] else V["g_tool_hi"]} as one factor moves at a time; it rests on a world-average factor and on one tool-steel grade, so it is an order of magnitude, not a measurement of the steel the EU buys. <span class="cls">Modelled.</span>',
        f'<strong>The customs lines can now follow slag, but not grade.</strong> Since 2023 the EU has a line for steelmaking waste suitable for vanadium extraction: it shows {V["slag24"]} tonnes from Russia in 2024, declared in Germany, and under one tonne in 2023 and in {last}. No EU line separates pentoxide from other oxides or one ferrovanadium grade from another; the US and China split out pentoxide, China splits ferrovanadium at 75% vanadium, and the US records the vanadium contained in each. <span class="cls">Legal texts; official statistics.</span>',
    ]
    return "\n".join(f"    <li>{x}</li>" for x in items)


def answer(r, V):
    E = r["europe"]
    last = et.LAST
    ox, fv = E["oxide"], E["fev"]
    return (f'The EU makes its own ferrovanadium, about {V["pc_fev25"]} tonnes in {last} on Eurostat\'s estimate, in plants that include two in Austria and Czechia, '
            f'and it imports the feed: {t(ox[last]["t"])} tonnes of vanadium oxide in {last}. '
            f'{pct(ox[last]["ru_mass"])} of that oxide by mass came from Russia, all declared in Czechia, and on stated grade scenarios Russia\'s oxide carried '
            f'{V["ru_v_lo"]} to {V["ru_v_hi"]} of the vanadium in the EU\'s imports of oxide, ferrovanadium, vanadium slag and metal (Modelled). '
            f'China, with {pct(r["mine"]["2024"]["shares"]["China"])} of world mine output, supplied {pct(fv[last]["cn"])} of the EU\'s ferrovanadium imports and '
            f'{pct(ox[last]["cn_mass"])} of its oxide, so the EU\'s documented dependence on a single supplier runs through Russia and the oxide, not through China.')


def render(inputs, r):
    src = inputs["sources"]
    mine, rev, vt, trade, cn, rt, an = (r[k] for k in ("mine", "revision", "vanitec", "trade_by_weight", "china_exports", "routes", "anomalies"))
    fv, ox = trade["ferrovanadium"], trade["oxides"]
    us, va, eu, nea, ofr, bush = (inputs[k] for k in ("usgs", "vanitec", "eu", "nea", "ofr_china", "bushveld"))
    ty = str(r["trade_year"])

    def q(text):
        return escape(text, quote=False)

    years = ("2019", "2023", "2024", "2025")
    prod_rows = [row(c, [f'{t(mine[y]["rows"][c])} ({pct(mine[y]["shares"][c])})' for y in years]) for c in COUNTRIES]
    prod_rows.append(row("World total", [t(mine[y]["world"]) for y in years]))
    exp_rows = []
    for tr in (fv, ox):
        for e in tr["exporters"][:6]:
            exp_rows.append(f'<tr><th scope="row">{escape(tr["label"])}</th><td>{escape(PLAIN.get(e["name"], "Türkiye" if e["name"] == "Turkey" else e["name"]))}</td>'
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
    V = europe_values(inputs, r, src)
    values = {
        "title": escape(TITLE), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": ty, "base_year": r["base_year"], "last": et.LAST,
        "prod_rows": "\n".join(prod_rows), "exp_rows": "\n".join(exp_rows), "market_rows": "\n".join(market_rows),
        "chart_markets": chart_markets(trade), "trade_rows": "\n".join(trade_rows), "value_year": vyear,
        "cn24": pct(mine["2024"]["shares"]["China"]), "ru24": pct(mine["2024"]["shares"]["Russia"]), "za24_s": pct(mine["2024"]["shares"]["South Africa"]),
        "br24": pct(mine["2024"]["shares"]["Brazil"]), "cn19": pct(mine["2019"]["shares"]["China"]), "cn23": pct(mine["2023"]["shares"]["China"]),
        "za19_s": pct(mine["2019"]["shares"]["South Africa"]),
        "za24": t(mine["2024"]["rows"]["South Africa"]), "za25": t(mine["2025"]["rows"]["South Africa"]),
        "cn25": pct(mine["2025"]["shares"]["China"]), "cn25b": pct(mine["2025"]["china_share_of_row_sum"]), "sum25": t(mine["2025"]["row_sum"]),
        "w25": t(mine["2025"]["world"]), "w24": t(mine["2024"]["world"]), "cn24_t": t(mine["2024"]["rows"]["China"]),
        "rev_first": t(rev["first_china"]), "rev_first_w": t(rev["first_world"]), "rev_first_s": pct(rev["first_share"]),
        "rev_q": q(inputs["mine_production"]["mcs2026"]["revision"]),
        "myb_scope": q(inputs["mine_production"]["myb2023_table7"]["scope"]), "myb_ru": q(inputs["mine_production"]["myb2023_table7"]["russia_note"]),
        "vt24": t(vt["2024"]["production"]), "vt25": t(vt["2025"]["production"]), "vtc25": t(vt["2025"]["consumption"]),
        "vt_gap24": t(vt["2024"]["over_usgs"]), "vt_gap25": t(vt["2025"]["over_usgs"]),
        "us_sec": t(us["us_secondary_2025_t"]),
        "q_coproduct": q(us["coproduct"]), "q_steel_dep": q(us["steel_dependence"]), "q_us_use": q(us["us_use"]), "q_brazil": q(us["brazil_tariff"]),
        "q_vrfb": q(us["vrfb_challenges"]), "q_inter": q(us["interchangeable"]), "q_aero": q(us["aerospace"]), "q_resources": q(us["resources"]),
        "q_us_fev": q(us["us_import_sources_fev"]), "q_us_v2o5": q(us["us_import_sources_v2o5"]),
        "v_slag": pct(va["split"]["steelmaking_slag"]), "v_primary": pct(va["split"]["primary_mines"]), "v_secondary": pct(va["split"]["secondary"]),
        "v_st22": pct(va["storage_2022_share"], 1), "v_fb23": pct(va["flow_battery_2023_share"], 1), "v_cn_fb": pct(va["china_share_of_flow_battery_vanadium_2023"]),
        "q_v_china": q(va["china_storage_share_text"]),
        "nea_gw": f'{nea["end_2025"]["flow_gw"]:.2f}', "nea_gwh": f'{nea["end_2025"]["flow_gwh"]:.1f}', "nea_share": pct(nea["end_2025"]["flow_share"], 1),
        "nea_li": pct(nea["end_2025"]["lithium_share"], 1), "nea_24": pct(nea["end_2024_flow_share"], 1),
        "q_bushveld": q(bush["july_2026"]), "bush_from": bush["business_rescue_from"], "bush_plan": bush["plan_adopted"],
        "fv_t": t(fv["tonnes"]), "ox_t": t(ox["tonnes"]), "fv_1": pct(fv["exporters"][0]["share"]), "fv_2": pct(fv["exporters"][1]["share"]),
        "fv_3": pct(fv["exporters"][2]["share"]), "ox_1": pct(ox["exporters"][0]["share"]), "ox_2n": ox["exporters"][1]["name"], "ox_2": pct(ox["exporters"][1]["share"]),
        "ox_3n": ox["exporters"][2]["name"], "ox_3": pct(ox["exporters"][2]["share"]), "ox_4n": ox["exporters"][3]["name"], "ox_4": pct(ox["exporters"][3]["share"]),
        "fv_eu1": pct(next(e["share"] for e in fv["eu_as_one"]["exporters"] if e["name"] == "European Union")),
        "fv_cn1": pct(next(e["share"] for e in fv["eu_as_one"]["exporters"] if e["name"] == "China")),
        "cn_fv_t": t(cn["fev_t"]), "cn_ox_t": t(cn["oxide_t"]), "cn_fv_s": pct(cn["fev_share"]), "cn_ox_s": pct(cn["oxide_share"]),
        "cn_c_lo": t(round(cn["contained_t"][0], -2)), "cn_c_hi": t(round(cn["contained_t"][1], -2)), "cn_o_lo": pct(cn["share_of_output"][0]), "cn_o_hi": pct(cn["share_of_output"][1]),
        "cn_val": pct(cn["value_share_both"]), "ofr_share": f'{ofr["china_export_share_by_value_pct"]}%', "ofr_mined": f'{ofr["china_mined_share_2023_pct"]}%',
        "q_ofr": q(ofr["quote"]), "fev_lo": pct(FEV_CONTENT[0]), "fev_hi": pct(FEV_CONTENT[1]), "v2o5": pct(us["v2o5_to_v"]),
        "cn_ox_imp": t(oxm["China"]["tonnes"]), "cn_ox_ru": pct(oxm["China"]["share_from"]["Russia"]),
        "cn_fv_imp": t(fvm["China"]["tonnes"]), "cn_fv_ru": pct(fvm["China"]["share_from"]["Russia"]),
        "jp_fv_cn": pct(fvm["Japan"]["share_from"]["China"]), "kr_fv_cn": pct(fvm["South Korea"]["share_from"]["China"]),
        "kr_ox_cn": pct(oxm["South Korea"]["share_from"]["China"]), "jp_ox_kr": pct(supplier(oxm["Japan"], "South Korea")["share"]),
        "in_fv_kr": pct(supplier(fvm["India"], "South Korea")["share"]), "in_fv_jp": pct(supplier(fvm["India"], "Japan")["share"]),
        "us_fv_ca": pct(supplier(usf, "Canada")["share"]), "us_fv_cz": pct(supplier(usf, "Czechia")["share"]), "us_fv_at": pct(supplier(usf, "Austria")["share"]),
        "us_fv_t": t(usf["tonnes"]), "us_ox_za": pct(oxm["United States"]["share_from"]["South Africa"]), "us_ox_br": pct(oxm["United States"]["share_from"]["Brazil"]),
        "us23_cz_usd": f'{us23["Czechia"]["usd"] / 1e6:.1f}', "us23_tot": t(us23["Total"]["gross_kg"] / 1000), "q_us23_fn": q(inputs["us_imports_2023"]["czechia_footnote"]),
        "at_ox": t(rt["austria_oxide_imports_t"]), "at_nl": t(rt["austria_oxide_from_nl_t"]), "nl_br": t(rt["nl_oxide_from_brazil_t"]),
        "nl_fx": t(rt["nl_fev_exports_t"]), "nl_ox": t(rt["nl_oxide_exports_t"]),
        "tr_x": t(rt["turkey_oxide_exports_t"]), "tr_ru": t(rt["turkey_oxide_from_russia_t"]), "cz_tr": t(rt["czechia_oxide_from_turkey_t"]),
        "nz_t": t(nz["tonnes"]), "nz_s": pct(nz["share"]), "nz_uv": t(nz["usd_per_tonne"]), "fv19_uv": t(nz["world_usd_per_tonne"]),
        "nz_ch": t(nz["to_switzerland_t"]), "fv19_t": t(nz["world_t"]), "fv19_wo": t(nz["world_without_t"]),
        "ox22_t": t(an["oxides_2022_world_t"]), "za_ox22": t(an["sa_oxides_2022_t"]), "za_ox22_uv": t(an["sa_oxides_2022_usd_per_tonne"]),
        "mz_ox22": t(an["mozambique_oxides_2022_t"]), "ru_cn22": t(rt["russia_oxide_to_china_t"]["2022"]), "ru_cn23": t(rt["russia_oxide_to_china_t"]["2023"]),
        "eu_ann_2825": q(eu["annex_xxi_2825"]),
        "fev_cn25": pct(r["europe"]["fev"][et.LAST]["cn"]), "ox_cn25": pct(r["europe"]["oxide"][et.LAST]["cn_mass"]),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update(V)
    values["findings"] = findings(r, V)
    values["answer"] = answer(r, V)
    labels = {"mcs2026": "USGS, vanadium, 2026 edition", "mcs2025": "USGS, vanadium, 2025 edition", "myb2023": "USGS Minerals Yearbook 2023, vanadium",
              "ofr_china": "USGS Open-File Report 2026-1018", "vanitec_stats": "Vanitec, production and consumption statistics",
              "vanitec_making": "Vanitec, Making vanadium", "vanitec_2022": "Vanitec, press release of 1 June 2023", "vanitec_esc": "Vanitec, flow-battery factsheet",
              "vanitec_china": "Vanitec, 5 March 2026", "nea2026": "National Energy Administration of China, storage report 2026",
              "czech_ar2023": "Czech Vanadium, annual report 2023", "czech_ar2024": "Czech Vanadium, annual report 2024", "czech_ar2025": "Czech Vanadium, annual report 2025",
              "treibacher": "Treibacher Industrie, Company", "bushveld": "Bushveld Vametco Alloys, update report of 31 July 2026",
              "eu833": "Council Regulation (EU) No 833/2014, consolidated", "eu2023_2878": "Council Regulation (EU) 2023/2878", "eu2026_506": "Council Regulation (EU) 2026/506", "eu_crma": "Regulation (EU) 2024/1252",
              "scrreen2": "SCRREEN2 vanadium factsheet", "baci": "CEPII BACI V202601", "steel_note": "Steel alloying metals note",
              "comext": "Eurostat Comext DS-045409", "prodcom": "Eurostat PRODCOM", "rmis": "JRC Raw Materials Information System", "crm2023": "European Commission, CRM study 2023",
              "ec_m4494": "European Commission, case COMP/M.4494", "bis_232": "US Department of Commerce, Section 232 report on vanadium",
              "usgs_myb2024_at": "USGS Minerals Yearbook 2024, Austria", "usgs_myb2024_cz": "USGS Minerals Yearbook 2024, Czechia",
              "worldsteel": "worldsteel, 23 January 2026", "obu_13343": "Oberste-Beulmann, 1.3343 data sheet", "cindas_h13": "CINDAS, H-13", "cn_ch72": "EU Combined Nomenclature, Chapter 72 notes",
              "tariffs": "Customs schedules (EU, US, Japan, China)"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    html = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    if "$" in html.replace("USD", ""):
        raise SystemExit("vanadium page: an unfilled placeholder is left in the page")
    return html


def deck(r):
    m, E = r["mine"], r["europe"]
    last = et.LAST
    ty = r["trade_year"]
    return (f'China produced {pct(m["2024"]["shares"]["China"])} of the world\'s vanadium from ores and steelmaking slag in 2024, on USGS estimates, and '
            f'exported {pct(r["china_exports"]["fev_share"])} of the ferrovanadium traded that year by weight. Russia supplied {pct(E["oxide"][last]["ru_mass"])} by mass '
            f'of the vanadium oxide the EU imported in {last}, all of it declared in Czechia. In {ty} Russia supplied {pct(r["trade_by_weight"]["oxides"]["markets"]["China"]["share_from"]["Russia"])} '
            f'of China\'s oxide imports by weight, Japan and South Korea bought most of their ferrovanadium from China, and the United States bought most of its own from Canada and Czechia.')


def three_layers_block(r):
    E = r["europe"]
    return {"definitions": {
                "layer1": "share of world production of the stage held by the leading countries, with stage, year, unit and source",
                "layer2": "share of EU-27 imports from outside the EU, by declared origin, under the customs line that holds the good; mass and value; Eurostat Comext",
                "layer3": "documented sourcing links of buyers with plants in the EU or the European Economic Area: links recorded, links that name a seller, origin or owner, links that name Russia, links that name China (data/sourcing_links.json)"},
            "rows": E["three_layers"], "links_file": "data/sourcing_links.json", "links": E["links_total"], "links_buyers_in_europe": E["links_europe"],
            "russia_share_of_vanadium_in_eu_imports_modelled": {et.LAST: E["contained"][et.LAST]["russia_share"]}}


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m, fv = results["mine"], results["trade_by_weight"]["ferrovanadium"]
    E = results["europe"]
    data = {
        "title": "Vanadium chain", "h1": TITLE, "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Steel alloying and flow batteries", "stage": "Recovery", "mechanism": "byproduct", "secondary": "capability", "research": True,
            "physics": ("About three-fifths of vanadium comes from the slag of steelworks that smelt titanomagnetite ore, mainly in China and Russia; "
                        "the oxide is turned into ferrovanadium, partly in countries that mine none"),
            "holder": "China",
            "share": (f'{pct(m["2024"]["shares"]["China"])} of mine output (2024, USGS; {pct(m["2025"]["shares"]["China"])} estimated for 2025); '
                      f'{pct(fv["exporters"][1]["share"]) if fv["exporters"][1]["name"] == "China" else "n/a"} of ferrovanadium trade by weight; '
                      f'Russia {pct(E["oxide"][et.LAST]["ru_mass"])} of EU oxide imports by mass ({et.LAST}, Eurostat)'),
            "control": "—", "conf": "estimate",
        },
        "three_layers": three_layers_block(results),
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    html = render(inputs, results)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(html, encoding="utf-8", newline="\n")
    print("wrote vanadium_chain.json and vanadium-chain.html: China %s of mine output (2024); Russia %s of EU oxide imports by mass (%s); "
          "Russian oxide %s to %s of the vanadium in EU imports (Modelled)" % (
              pct(m["2024"]["shares"]["China"]), pct(E["oxide"][et.LAST]["ru_mass"]), et.LAST,
              pct(E["contained"][et.LAST]["russia_share"][0]), pct(E["contained"][et.LAST]["russia_share"][1])))


if __name__ == "__main__":
    build()
