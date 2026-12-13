"""Build the static rare-earths study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, BGS, IEA and European Commission figures and quotations, China's import records
from UN Comtrade, and the Chinese export-control texts, transcribed and checked 29 Nov 2026), article.html.in,
out/rare_earths_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/rare_earths_trade.json (trade by value, written earlier by the shared extractor and left unchanged) and, read
only, the atlas's export-controls results in ../out/export_controls_origins.json. No network access. Run from the
repository root:
    python rare-earths-chain/record_rare_earths.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "rare_earths_exposure.json"
TRADE = HERE / "out" / "rare_earths_trade.json"
CONTROLS_STUDY = HERE.parent / "out" / "export_controls_origins.json"
OUT = HERE / "out" / "rare_earths_chain.json"
ARTICLE = HERE / "rare-earths-chain.html"

TITLE = "Rare earths: China's share is larger in refining than in mining; EU imports of praseodymium and neodymium compounds came mainly from Malaysia in 2025"
PRODUCTS = ("metals", "cerium", "compounds")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
SMALL = 50          # a market buying fewer tonnes than this gets no share in the table
LARGE = 1000        # markets buying more than this are summarised in the deck
PLACE = {"Burma": "Myanmar"}
MINE_ROWS = ("China", "United States", "Australia", "Burma", "Russia", "India", "Thailand", "Madagascar", "Brazil", "Nigeria", "Vietnam", "Malaysia", "Other")
HUBS = ("Hong Kong", "Singapore", "Netherlands", "Belgium")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def share(x):
    """A share for the page: one that rounds to 100% but is not all is printed as over 99%."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def t(x):
    return f"{x:,.0f}"


def small(x):
    """A table share: under half a percent is printed as under 1%."""
    return "under 1%" if x < 0.005 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def listing(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def market_names(markets):
    return listing([("the " + m) if m in ("United States", "European Union") else m for m in markets])


def evaluate(inputs):
    mp = inputs["mine_production"]

    def edition(key):
        ed = mp[key]
        out = {}
        for i, year in enumerate(ed["years"]):
            rows = {k: v[i] for k, v in ed["rows"].items()}
            world = ed["world"][i]
            if abs(sum(rows.values()) / world - 1) > 0.015:
                raise SystemExit(f"rare earths {key} {year}: the USGS country rows do not add to the published world total")
            out[year] = {"world": world, "rows": rows, "share": {k: v / world for k, v in rows.items()}}
        return out

    m26, m25 = edition("mcs2026"), edition("mcs2025")
    revision_2024 = {c: [m25["2024"]["rows"][c], m26["2024"]["rows"][c]] for c in m26["2024"]["rows"] if c in m25["2024"]["rows"]}
    bgs = {}
    for year in ("2023", "2024"):
        rows = inputs["mine_production_bgs"][year]
        total = sum(rows.values())
        bgs[year] = {"total": total, "china": rows["China"] / total, "myanmar": rows["Myanmar"] / total, "rows": rows}
    myb = {"china_2018": mp["china_series_myb2022"]["2018"], "world_2018": mp["world_series_myb2022"]["2018"]}
    myb["china_share_2018"] = myb["china_2018"] / myb["world_2018"]
    quota = mp["china_quota_2023"]
    quota_r = {"ion_adsorption_share": quota["ion_adsorption"] / quota["mining"], "light_share": quota["light"] / quota["mining"]}

    # Myanmar: USGS and BGS estimates against China's recorded imports from Myanmar (HS 284690, product weight)
    ci = inputs["china_imports_comtrade"]
    burma = mp["burma_series"]
    mm = {}
    for year, usgs in (("2023", burma["mcs2025"]["2023"]), ("2024", burma["mcs2026"]["2024"]), ("2025", burma["mcs2026"]["2025"])):
        gross = ci["284690"][year]["partners_t"]["Myanmar"]
        mm[year] = {"usgs": usgs, "china_recorded_t": gross, "usd": ci["284690"][year]["myanmar_usd"], "usgs_over_gross": usgs / gross,
                    "bgs": bgs[year]["rows"]["Myanmar"] if year in bgs else None,
                    "share_of_china_284690": gross / ci["284690"][year]["world_t"]}
    china_imp = {code: {y: dict(v, shares={p: q / (v.get("world_t") or v.get("total_t")) for p, q in v.get("partners_t", {}).items()})
                        for y, v in ci[code].items()} for code in ("284690", "261220", "280530")}
    ore = ci["25309020"]
    china_imp["25309020"] = {y: dict(v, us_share=v["united_states_t"] / v["total_t"]) for y, v in ore.items()}

    # trade by weight, BACI
    ex = load(EXPOSURE)
    years = [str(y) for y in ex["years"]]
    last, base = years[-1], years[0]
    trade = {}
    for key in ex["products"]:
        now = ex["by_year"][last][key]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            top = rec["top"][0] if rec["top"] else None
            markets[market] = {"tonnes": rec["tonnes"], "from_china": None if market == "China" else rec["share_from_china"],
                               "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                               "suppliers": {x["name"]: x["share"] for x in rec["top"]}}
        w = now["world"]
        trade[key] = {"label": ex["products"][key]["label"], "codes": ex["products"][key]["codes"], "world_tonnes": w["tonnes"], "world_usd": w["usd"],
                      "leader": now["world_leader"], "leader_share": w["top"][0]["share"],
                      "top_exporters": [(x["name"], x["share"]) for x in w["top"]], "top_importers": [(x["name"], x["share"]) for x in w["importers"]],
                      "value_shares": {k: v / w["usd"] for k, v in w["usd_by_exporter"].items()},
                      "china_share_by_year": {y: next((x["share"] for x in ex["by_year"][y][key]["world"]["top"] if x["name"] == "China"), 0.0) for y in years},
                      "eu_suppliers_by_year": {y: {x["name"]: x["share"] for x in ex["by_year"][y][key]["markets"]["European Union"]["top"]} for y in years},
                      "china_exports": now["china_exports"], "feed_destinations": now["feed_destinations"], "markets": markets,
                      "flows_without_weight": w["flows_without_weight"]}
    cm = trade["compounds"]
    big = [m for m in MARKETS[:-1] if cm["markets"][m]["tonnes"] > LARGE]
    big_range = (min(cm["markets"][m]["from_china"] for m in big), max(cm["markets"][m]["from_china"] for m in big))
    met = trade["metals"]
    metals_uv = {c: met["value_shares"][c] * met["world_usd"] / (dict(met["top_exporters"])[c] * met["world_tonnes"]) / 1000 for c in ("China", "Vietnam")}
    hubs = {k: [(n, s) for n, s in trade[k]["top_exporters"] if n in HUBS] for k in trade}

    iea, ec, us = inputs["iea"], inputs["ec2023"], inputs["united_states"]
    m24 = iea["magnet_ree_2024"]
    ecs_all = load(CONTROLS_STUDY)["controls"]
    c4r, c4 = ecs_all["C4r"], ecs_all["C4"]
    study = {"china_share_bgs": c4["comparison"]["china_share_world_production"]["rare_earths"],
             "china_share_wmd": c4["comparison"]["china_share_world_production_wmd"]["rare_earths"],
             "hree_china_share_eu_pre": c4r["comparison"]["china_share_eu_imports_pre"], "hree_china_t_month": c4r["china_t_month"],
             "hree_others_t_month": c4r["others_t_month"], "hree_unit_value_multiple": c4r["comparison"]["unit_value_multiple"]}
    ctl = inputs["controls"]
    p26 = m26["2024"]["share"]
    checks = [
        (round(100 * p26["China"]) == 71 and round(100 * m26["2025"]["share"]["China"]) == 69, "China's share of USGS world mine output is no longer 71% (2024) and 69% (2025)"),
        (round(100 * p26["United States"]) == 12 and round(100 * p26["Australia"]) == 8 and round(100 * p26["Burma"]) == 7, "the US, Australian or Myanmar 2024 shares have changed"),
        (revision_2024["Thailand"] == [13000, 2100] and revision_2024["Nigeria"] == [13000, 1500] and revision_2024["Burma"] == [31000, 27000]
         and revision_2024["Australia"] == [13000, 29000], "the 2024 revisions between the 2025 and 2026 editions no longer read as stated"),
        (abs(mm["2023"]["bgs"] - mm["2023"]["china_recorded_t"]) < 100 and abs(mm["2024"]["bgs"] - mm["2024"]["china_recorded_t"]) < 100,
         "BGS's Myanmar figures no longer match China's recorded gross imports from Myanmar to the nearest hundred tonnes"),
        (all(0.5 < mm[y]["usgs_over_gross"] < 0.65 for y in mm), "USGS's Myanmar estimates are no longer 55-61% of China's recorded gross imports"),
        (mm["2023"]["china_recorded_t"] > mm["2024"]["china_recorded_t"] > mm["2025"]["china_recorded_t"], "China's recorded imports from Myanmar no longer fall year by year 2023-2025"),
        (ci["284690"]["2024"]["partners_t"]["Malaysia"] + ci["284690"]["2024"]["partners_t"]["Laos"] > 0.5 * (ci["284690"]["2024"]["world_t"] - mm["2024"]["china_recorded_t"]),
         "Malaysia and Laos no longer supply most of China's non-Myanmar 284690 imports"),
        (round(100 * mm["2024"]["share_of_china_284690"]) == 60, "Myanmar's share of China's 284690 imports in 2024 is no longer 60%"),
        (china_imp["25309020"]["2024"]["us_share"] > 0.98 and china_imp["25309020"]["2025"]["united_states_t"] < 0.5 * china_imp["25309020"]["2024"]["united_states_t"],
         "China's recorded ore imports from the United States no longer fell by more than half in 2025"),
        (us["exports_ores_and_compounds"]["2025"] < 0.5 * us["exports_ores_and_compounds"]["2024"], "USGS's US export estimate no longer fell by more than half in 2025"),
        (m24["refined_china"] - m24["mined_china"] > 0.3, "the IEA's refined and mined shares for magnet rare earths no longer differ by more than 30 points"),
        (cm["leader"] == "Myanmar" and round(100 * cm["leader_share"]) == 34 and round(100 * cm["china_share_by_year"][last]) == 22,
         "Myanmar 34% and China 22% of world 284690 exports by weight have changed"),
        (round(100 * cm["markets"]["China"]["suppliers"]["Myanmar"]) == 60 and cm["markets"]["China"]["largest_supplier"] == "Myanmar",
         "Myanmar is no longer 60% of China's 284690 imports in BACI"),
        (big_range[0] >= 0.7 and big_range[1] <= 0.93 and sorted(big) == sorted(["United States", "European Union", "Japan", "South Korea"]),
         "the four large markets no longer buy 72% to 92% of their 284690 from China"),
        (met["leader"] == "China" and round(100 * met["leader_share"]) == 64 and met["value_shares"]["Vietnam"] > 0.5 > met["value_shares"]["China"],
         "the metals reading (China 64% by weight, Vietnam over half by value) has changed"),
        (metals_uv["Vietnam"] > 4 * metals_uv["China"], "Vietnam's metal unit value is no longer more than four times China's"),
        (met["markets"]["Japan"]["tonnes"] / met["world_tonnes"] > 0.6 and met["markets"]["Japan"]["suppliers"]["Vietnam"] > 0.3, "Japan's metal imports no longer read as stated"),
        (trade["cerium"]["markets"]["European Union"]["largest_supplier"] == "Russia", "Russia is no longer the EU's largest supplier of cerium compounds"),
        (trade["thorium_ores"]["markets"]["China"]["tonnes"] / trade["thorium_ores"]["world_tonnes"] > 0.999, "China no longer takes nearly all traded thorium ores"),
        (ctl["no70"]["until"] == "2026-11-10" and ctl["no2658"]["from"] == "2026-11-11", "the suspension notices no longer join without a gap"),
        (1.9 < m26["2024"]["rows"]["China"] / myb["china_2018"] < 2.4 and 1.9 < m26["2024"]["world"] / myb["world_2018"] < 2.4,
         "China's and world output no longer roughly doubled from 2018 to 2024"),
        (round(100 * quota_r["ion_adsorption_share"]) == 8, "the ion-adsorption share of China's 2023 mining quota is no longer 8%"),
        (ec["global_china"]["HREE"] == 1.0 and ec["global_china"]["LREE"] == 0.85, "the Commission's processing shares have changed"),
        (round(100 * study["china_share_bgs"]) == 70 and round(100 * study["hree_china_share_eu_pre"]) == 25, "the export-controls study's rare-earth figures have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("rare-earths page text no longer matches the data: " + message)
    eu = europe(inputs)
    ann = load(DATA / "comext_annual_eu.json")["by_line"]

    def cx(codes, year, partner):
        return sum(ann[c].get(year, {}).get("imports", {}).get(partner, {}).get("kg", 0) for c in codes) / 1000

    def baci_t(year, key, partner):
        m = ex["by_year"][year][key]["markets"]["European Union"]
        return m["tonnes"] * {x["name"]: x["share"] for x in m["top"]}.get(partner, 0)
    b19 = ex["by_year"]["2019"]["compounds"]["markets"]["European Union"]
    comparison = {"baci_eu19_ru_share": {x["name"]: x["share"] for x in b19["top"]}.get("Russia", 0),
                  "baci_eu24_cn": ex["by_year"]["2024"]["compounds"]["markets"]["European Union"]["share_from_china"],
                  "baci_ru19": baci_t("2019", "compounds", "Russia"), "baci_ru19_ce": baci_t("2019", "cerium", "Russia"),
                  "cx_eu19_ru": cx(OTHER_CPD, "2019", "RU"), "cx_ru19_ce": cx(("28461000",), "2019", "RU"),
                  "baci_my24": baci_t("2024", "compounds", "Malaysia"), "cx_my24": cx(OTHER_CPD, "2024", "MY"),
                  "oc_cn24": eu["totals"]["2024"]["other_compounds"]["cn_w"]}
    europe_checks(eu, {"controls_study": study, "comext_vs_baci": comparison})
    return {"trade_year": int(last), "europe": eu, "comext_vs_baci": comparison, "base_year": int(base), "years": [int(y) for y in years], "mine_mcs2026": m26, "mine_mcs2025": m25,
            "revision_2024": revision_2024, "bgs": bgs, "myb2022": myb, "quota_2023": quota_r, "myanmar": mm, "china_imports": china_imp,
            "trade_by_weight": trade, "compounds_large_markets": big, "compounds_large_market_range": big_range, "metals_unit_value_usd_per_kg": metals_uv,
            "hubs_among_exporters": hubs, "controls_study": study}


# --- Europe's own record (Eurostat Comext and PRODCOM, files in data/) -------------------------------------------

DATA = HERE / "data"
YEAR = "2025"           # latest full year in Comext and PRODCOM
FIRST = "2019"
GROUPS = (  # key, label, CN8 lines in force in 2025, lines of 2019-2022 covering the same goods (or None)
    ("ores", "Rare-earth ores (bastnaesite, xenotime and similar)", ("25309050",)),
    ("ce_cpd", "Cerium compounds", ("28461000",)),
    ("la_cpd", "Lanthanum compounds", ("28469040",)),
    ("prndsm_cpd", "Praseodymium, neodymium and samarium compounds", ("28469050",)),
    ("gdtbdy_cpd", "Gadolinium, terbium and dysprosium compounds", ("28469060",)),
    ("euy_cpd", "Europium, holmium, erbium, thulium, ytterbium, lutetium and yttrium compounds", ("28469070",)),
    ("sc_cpd", "Scandium compounds", ("28469030",)),
    ("mix_cpd", "Compounds of mixtures of rare earths", ("28469090",)),
    ("alloys", "Intermixtures and interalloys of rare-earth metals", ("28053010",)),
    ("cela_met", "Cerium and lanthanum metal", ("28053021",)),
    ("prndsm_met", "Praseodymium, neodymium and samarium metal", ("28053029",)),
    ("gdtbdy_met", "Gadolinium, terbium and dysprosium metal", ("28053031",)),
    ("euy_met", "Europium, holmium, erbium, thulium, ytterbium, lutetium and yttrium metal", ("28053039",)),
    ("sc_met", "Scandium metal", ("28053040",)),
    ("low_met", "Rare-earth metals of purity under 95%", ("28053080",)),
)
COMPOUNDS = tuple(c for _, _, cs in GROUPS for c in cs if c.startswith("2846")) + ("28469010", "28469020")
METALS = tuple(c for _, _, cs in GROUPS for c in cs if c.startswith("2805")) + ("28053020", "28053030")
OTHER_CPD = tuple(c for c in COMPOUNDS if c.startswith("28469"))
PERIODS = (("before", "2023-04", "2025-03", "24 months to March 2025"),
           ("licences", "2025-04", "2025-10", "April to October 2025"),
           ("suspension", "2025-11", "2026-04", "November 2025 to April 2026"),
           ("latest", "2026-05", "2026-09", "May to September 2026"))
EPISODE_LINES = (("gdtbdy_cpd", ("28469060",)), ("gdtbdy_met", ("28053031",)), ("euy_cpd", ("28469070",)),
                 ("prndsm_cpd", ("28469050",)), ("prndsm_met", ("28053029",)), ("sc", ("28469030", "28053040")))
EU_LINES = {"Samarium": "2805 30 29; 2846 90 50", "Gadolinium": "2805 30 31; 2846 90 60", "Terbium": "2805 30 31; 2846 90 60",
            "Dysprosium": "2805 30 31; 2846 90 60", "Lutetium": "2805 30 39; 2846 90 70", "Scandium": "2805 30 40; 2846 90 30",
            "Yttrium": "2805 30 39; 2846 90 70"}
MS_NAMES = {"AT": "Austria", "BE": "Belgium", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "EE": "Estonia", "ES": "Spain",
            "FI": "Finland", "FR": "France", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "NL": "the Netherlands", "PL": "Poland",
            "PT": "Portugal", "SI": "Slovenia", "SK": "Slovakia", "SE": "Sweden", "LT": "Lithuania", "BG": "Bulgaria", "RO": "Romania",
            "GR": "Greece", "CY": "Cyprus", "HR": "Croatia", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta"}
CONTAINER_LINES = (("85075000", "Nickel-metal hydride batteries", "lanthanum"),
                   ("32065000", "Luminophores (phosphors)", "europium, terbium, yttrium"),
                   ("84213200", "Catalytic converters and particulate filters", "cerium"))


def months(first, last):
    y, m = (int(p) for p in first.split("-"))
    out = []
    while f"{y}-{m:02d}" <= last:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def europe(inputs):
    ann = load(DATA / "comext_annual_eu.json")["by_line"]
    mst = load(DATA / "comext_annual_member_states.json")["by_line"]
    mon = load(DATA / "comext_monthly_eu.json")
    names = mon["partner_names"]
    mon = mon["by_line"]
    mms = load(DATA / "comext_monthly_member_states.json")["by_line"]
    pc = load(DATA / "prodcom_rare_earths.json")["by_code"]
    plants = load(DATA / "plants.json")["plants"]

    def flow(codes, year, partner="_extra_eu", direction="imports"):
        kg = eur = 0
        for c in codes:
            rec = ann.get(c, {}).get(year, {}).get(direction, {}).get(partner)
            if rec:
                kg, eur = kg + rec["kg"], eur + rec["eur"]
        return {"kg": kg, "eur": eur}

    def origins(codes, year, direction="imports"):
        out = {}
        for c in codes:
            for p, rec in ann.get(c, {}).get(year, {}).get(direction, {}).items():
                if not p.startswith("_"):
                    o = out.setdefault(p, {"kg": 0, "eur": 0})
                    o["kg"] += rec["kg"]
                    o["eur"] += rec["eur"]
        return dict(sorted(out.items(), key=lambda x: -x[1]["kg"]))

    def name(code):
        n = names.get(code, code).split(" (")[0]
        return {"Korea, Republic of": "South Korea", "Russian Federation": "Russia", "Viet Nam": "Vietnam"}.get(n, "Laos" if code == "LA" else n)

    groups = {}
    for key, label, codes in GROUPS:
        imp, exp = flow(codes, YEAR), flow(codes, YEAR, direction="exports")
        org = origins(codes, YEAR)
        cn = org.get("CN", {"kg": 0, "eur": 0})
        others = [(p, v) for p, v in org.items() if p != "CN"]
        top_other = others[0] if others else None
        top_val = max(org.items(), key=lambda x: x[1]["eur"]) if org else None
        groups[key] = {"label": label, "codes": codes, "t": imp["kg"] / 1000, "eur_m": imp["eur"] / 1e6, "eur_kg": imp["eur"] / imp["kg"] if imp["kg"] else None,
                       "cn_w": cn["kg"] / imp["kg"] if imp["kg"] else 0, "cn_v": cn["eur"] / imp["eur"] if imp["eur"] else 0,
                       "other": (name(top_other[0]), top_other[1]["kg"] / imp["kg"]) if top_other and imp["kg"] else None,
                       "top_by_value": (name(top_val[0]), top_val[1]["eur"] / imp["eur"]) if top_val and imp["eur"] else None,
                       "exp_t": exp["kg"] / 1000, "exp_eur_m": exp["eur"] / 1e6,
                       "origins": {name(p): {"t": v["kg"] / 1000, "eur_m": v["eur"] / 1e6} for p, v in list(org.items())[:6]}}

    def total(codes, year):
        imp = flow(codes, year)
        cn = flow(codes, year, "CN")
        return {"t": imp["kg"] / 1000, "eur_m": imp["eur"] / 1e6, "cn_w": cn["kg"] / imp["kg"], "cn_v": cn["eur"] / imp["eur"],
                "exp_t": flow(codes, year, direction="exports")["kg"] / 1000, "exp_eur_m": flow(codes, year, direction="exports")["eur"] / 1e6}

    totals = {y: {"compounds": total(COMPOUNDS, y), "other_compounds": total(OTHER_CPD, y), "metals": total(METALS, y), "cerium": total(("28461000",), y)}
              for y in ("2019", "2022", "2024", YEAR)}
    ce_org = {y: origins(("28461000",), y) for y in ("2019", "2022", YEAR)}
    cerium_partners = {y: {name(p): v["kg"] / sum(x["kg"] for x in ce_org[y].values()) for p, v in list(ce_org[y].items())[:3]} for y in ce_org}

    # member states, 2025: the three largest importers from outside the EU for each main group
    def ms_rows(codes, year=YEAR, direction="imports", n=3):
        rows = {}
        for c in codes:
            for st, v in mst.get(c, {}).get(year, {}).items():
                r = rows.setdefault(st, {"kg": 0, "eur": 0, "partners": {}})
                for p, a in v[direction].items():
                    if p == "_extra_eu":
                        r["kg"] += a["kg"]
                        r["eur"] += a["eur"]
                    elif not p.startswith("_"):
                        q = r["partners"].setdefault(p, {"kg": 0, "eur": 0})
                        q["kg"] += a["kg"]
                        q["eur"] += a["eur"]
        out = []
        for st, r in sorted(rows.items(), key=lambda x: -x[1]["kg"])[:n]:
            if not r["kg"]:
                continue
            ext = {p: q for p, q in r["partners"].items() if p not in MS_NAMES}
            top = max(ext.items(), key=lambda x: x[1]["kg"]) if ext else None
            out.append({"state": st, "name": MS_NAMES.get(st, st), "t": r["kg"] / 1000, "eur_m": r["eur"] / 1e6,
                        "eur_kg": r["eur"] / r["kg"], "top": (name(top[0]), top[1]["kg"] / r["kg"], top[1]["eur"] / top[1]["kg"] if top[1]["kg"] else 0) if top else None})
        return out

    members = {key: ms_rows(codes) for key, _, codes in GROUPS if key in ("ce_cpd", "la_cpd", "prndsm_cpd", "gdtbdy_cpd", "euy_cpd", "alloys")}

    def ms_flow(state, codes, year, partner, direction="imports"):
        kg = eur = 0
        for c in codes:
            a = mst.get(c, {}).get(year, {}).get(state, {}).get(direction, {}).get(partner)
            if a:
                kg, eur = kg + a["kg"], eur + a["eur"]
        return {"t": kg / 1000, "eur_m": eur / 1e6}

    # Estonia: Sillamae's feed and output
    years = [str(y) for y in range(2019, 2026)]
    ee = {}
    for y in years:
        ru = ms_flow("EE", COMPOUNDS, y, "RU")
        ext = ms_flow("EE", COMPOUNDS, y, "_extra_eu")
        xru = ms_flow("EE", COMPOUNDS, y, "RU", "exports")
        xall = {k: ms_flow("EE", COMPOUNDS, y, "_extra_eu", "exports")[k] + ms_flow("EE", COMPOUNDS, y, "_intra_eu", "exports")[k] for k in ("t", "eur_m")}
        prod = {code: pc[code]["by_year"].get(y, {}).get("EE", {}) for code in ("20136510", "20136520", "20136550", "20136585")}
        ee[y] = {"ru_t": ru["t"], "ru_eur_m": ru["eur_m"], "ru_share": ru["t"] / ext["t"] if ext["t"] else None, "exp_ru_t": xru["t"],
                 "exp_t": xall["t"], "exp_eur_m": xall["eur_m"],
                 "prod_ce_t": prod["20136510"].get("PRODQNT", 0) / 1000, "prod_ce_eur_m": prod["20136510"].get("PRODVAL", 0) / 1e6,
                 "prod_lpns_t": prod["20136520"].get("PRODQNT", 0) / 1000, "prod_lpns_eur_m": prod["20136520"].get("PRODVAL", 0) / 1e6,
                 "prod_flags": [prod[c].get("PQNTFLAG") for c in prod if prod[c].get("PQNTFLAG")]}
    ee_2026 = sum(mms["28461000"].get(m, {}).get("EE", {}).get("RU", {}).get("kg", 0) for m in months("2026-01", "2026-09")) / 1000
    ee_2026_months = sum(1 for m in months("2026-01", "2026-09") if mms["28461000"].get(m, {}).get("EE", {}).get("RU", {}).get("kg", 0) > 0)
    ee_last_month = mms["28461000"].get("2026-09", {}).get("EE", {}).get("RU", {}).get("kg", 0) / 1000
    ee_other_lines = sum(ms_flow("EE", COMPOUNDS, y, "RU")["t"] - ms_flow("EE", ("28461000",), y, "RU")["t"] for y in years)

    # France: cerium compounds in and out
    fr = {}
    for y in ("2022", "2023", "2024", YEAR):
        my, cn = ms_flow("FR", ("28461000",), y, "MY"), ms_flow("FR", ("28461000",), y, "CN")
        out = ms_flow("FR", ("28461000",), y, "_extra_eu", "exports")
        jp, kr = ms_flow("FR", ("28461000",), y, "JP", "exports"), ms_flow("FR", ("28461000",), y, "KR", "exports")
        fr[y] = {"in_t": my["t"] + cn["t"], "in_eur_m": my["eur_m"] + cn["eur_m"], "my_t": my["t"], "cn_t": cn["t"],
                 "out_t": out["t"], "out_eur_m": out["eur_m"], "jpkr_t": jp["t"] + kr["t"]}
        fr[y]["in_eur_kg"] = 1000 * fr[y]["in_eur_m"] / fr[y]["in_t"]
        fr[y]["out_eur_kg"] = 1000 * fr[y]["out_eur_m"] / fr[y]["out_t"]

    # PRODCOM: EU totals and the countries that publish
    prodcom = {}
    for code in ("20136510", "20136520", "20136550", "20136585", "20132310", "20132311", "38322903"):
        rec = pc[code]
        prodcom[code] = {"label": rec["label"], "eu": {y: {"t": v.get("PRODQNT", 0) / 1000 if v.get("PRODQNT") is not None else None, "eur_m": (v.get("PRODVAL") or 0) / 1e6,
                                                          "flag": v.get("PQNTFLAG") or v.get("PVALFLAG")}
                                                      for y, v in ((y, rec["by_year"][y].get("EU27_2020", {})) for y in rec["by_year"])},
                         "fr_flag": {y: rec["by_year"][y].get("FR", {}).get("PQNTFLAG") for y in rec["by_year"]},
                         "fr_t": {y: rec["by_year"][y].get("FR", {}).get("PRODQNT") for y in rec["by_year"]}}

    # The April 2025 licences in the monthly record
    episode = {}
    for key, codes in EPISODE_LINES:
        per = {}
        for pk, a, b, _ in PERIODS:
            ms_ = months(a, b)
            cn_kg = sum(mon.get(c, {}).get(m, {}).get("CN", {}).get("kg", 0) for c in codes for m in ms_)
            cn_eur = sum(mon.get(c, {}).get(m, {}).get("CN", {}).get("eur", 0) for c in codes for m in ms_)
            ext_kg = sum(mon.get(c, {}).get(m, {}).get("_extra_eu", {}).get("kg", 0) for c in codes for m in ms_)
            per[pk] = {"months": len(ms_), "cn_t_month": cn_kg / 1000 / len(ms_), "cn_eur_kg": cn_eur / cn_kg if cn_kg else None,
                       "other_t_month": (ext_kg - cn_kg) / 1000 / len(ms_), "cn_share": cn_kg / ext_kg if ext_kg else None}
        episode[key] = per
    gd = "28469060"
    monthly_gd = [{"month": m, "cn_t": mon[gd].get(m, {}).get("CN", {}).get("kg", 0) / 1000,
                   "other_t": (mon[gd].get(m, {}).get("_extra_eu", {}).get("kg", 0) - mon[gd].get(m, {}).get("CN", {}).get("kg", 0)) / 1000,
                   "cn_eur_kg": (mon[gd].get(m, {}).get("CN", {}).get("eur", 0) / mon[gd][m]["CN"]["kg"]) if mon[gd].get(m, {}).get("CN", {}).get("kg") else None}
                  for m in months("2024-01", "2026-09")]
    nl = {pk: sum(mms[gd].get(m, {}).get("NL", {}).get("CN", {}).get("kg", 0) for m in months(a, b)) / 1000 for pk, a, b, _ in PERIODS}
    de = {pk: sum(mms[gd].get(m, {}).get("DE", {}).get("CN", {}).get("kg", 0) for m in months(a, b)) / 1000 for pk, a, b, _ in PERIODS}
    nl_last = max(m for m in months("2024-01", "2026-09") if mms[gd].get(m, {}).get("NL", {}).get("CN", {}).get("kg", 0) >= 1000)
    si = {y: sum(mms["28053029"].get(m, {}).get("SI", {}).get("CN", {}).get("kg", 0) for m in months(f"{y}-01", f"{y}-12" if y != "2026" else "2026-09")) / 1000
          for y in ("2024", "2025", "2026")}
    si_eur_kg = {y: (sum(mms["28053029"].get(m, {}).get("SI", {}).get("CN", {}).get("eur", 0) for m in months(f"{y}-01", f"{y}-12" if y != "2026" else "2026-09"))
                     / (si[y] * 1000)) if si[y] else None for y in si}
    euy_years = {y: flow(("28469070",), y, "CN")["kg"] / 1000 for y in ("2023", "2024", YEAR)}
    euy_uv = {y: flow(("28469070",), y, "CN")["eur"] / flow(("28469070",), y, "CN")["kg"] for y in ("2024", YEAR)}
    # the same windows as the export-controls study, for its two lines together
    ec_lines = ("28053031", "28469060")
    ec_pre, ec_post = months("2023-04", "2025-03"), months("2025-11", "2026-04")
    ec = {"cn_pre": sum(mon[c].get(m, {}).get("CN", {}).get("kg", 0) for c in ec_lines for m in ec_pre) / 1000 / 24,
          "cn_post": sum(mon[c].get(m, {}).get("CN", {}).get("kg", 0) for c in ec_lines for m in ec_post) / 1000 / 6}

    containers = {}
    for code, label, what in CONTAINER_LINES:
        imp, cn = flow((code,), YEAR), flow((code,), YEAR, "CN")
        top = next(iter(origins((code,), YEAR).items()))
        containers[code] = {"label": label, "what": what, "t": imp["kg"] / 1000, "eur_m": imp["eur"] / 1e6, "cn_w": cn["kg"] / imp["kg"],
                            "top": (name(top[0]), top[1]["kg"] / imp["kg"])}
    gtd_in, gtd_out = ms_flow("FR", ("28469060",), YEAR, "_extra_eu"), ms_flow("FR", ("28469060",), YEAR, "_extra_eu", "exports")
    france_gdtbdy = {"imp_t": gtd_in["t"], "imp_eur_kg": 1000 * gtd_in["eur_m"] / gtd_in["t"], "exp_t": gtd_out["t"], "exp_eur_kg": 1000 * gtd_out["eur_m"] / gtd_out["t"],
                     "exp_us_t": ms_flow("FR", ("28469060",), YEAR, "US", "exports")["t"], "imp_jp_t": ms_flow("FR", ("28469060",), YEAR, "JP")["t"]}
    ore_be = ms_flow("BE", ("25309050",), YEAR, "_extra_eu")["t"] / (flow(("25309050",), YEAR)["kg"] / 1000)
    return {"year": YEAR, "groups": groups, "france_gdtbdy": france_gdtbdy, "ore_belgium_share": ore_be, "totals": totals, "cerium_partners": cerium_partners, "members": members, "estonia": ee,
            "estonia_2026_ru_t": ee_2026, "estonia_2026_months": ee_2026_months, "estonia_2026_09_t": ee_last_month,
            "estonia_ru_other_lines_t": ee_other_lines, "france": fr, "prodcom": prodcom,
            "episode": episode, "monthly_gdtbdy": monthly_gd, "gdtbdy_nl": nl, "gdtbdy_de": de, "gdtbdy_nl_last_month": nl_last,
            "slovenia_prndsm_metal_cn": si, "slovenia_eur_kg": si_eur_kg, "euy_from_china_t": euy_years, "euy_from_china_eur_kg": euy_uv,
            "export_controls_windows": ec, "containers": containers, "plants": plants}


def europe_checks(e, r):
    """Each sentence of the EU sections that states a result in words is tied to a test here."""
    g, t = e["groups"], e["totals"]
    ee, fr, ep, pc = e["estonia"], e["france"], e["episode"], e["prodcom"]
    ex = load(EXPOSURE)
    b19 = ex["by_year"]["2019"]["compounds"]["markets"]["European Union"]
    b19_ru = dict((x["name"], x["share"]) for x in b19["top"]).get("Russia", 0) * b19["tonnes"]
    c = r["comext_vs_baci"]
    others_by_group = {}
    for code in ("20136510", "20136520", "20136550", "20136585"):
        for y, rec in load(DATA / "prodcom_rare_earths.json")["by_code"][code]["by_year"].items():
            for st, v in rec.items():
                if st in MS_NAMES and st != "EE" and v.get("PRODQNT") and not v.get("PQNTFLAG"):
                    others_by_group.setdefault((st, y), set()).add(v["PRODQNT"])
    metal_ms = [st for code in ("20132310", "20132311") for y, rec in load(DATA / "prodcom_rare_earths.json")["by_code"][code]["by_year"].items()
                for st, v in rec.items() if st in MS_NAMES and v.get("PRODQNT") and not v.get("PQNTFLAG")]
    gd = ep["gdtbdy_cpd"]
    y = ep["euy_cpd"]
    checks = [
        (t[YEAR]["compounds"]["exp_eur_m"] > t[YEAR]["compounds"]["eur_m"] and t[YEAR]["compounds"]["exp_t"] < 0.5 * t[YEAR]["compounds"]["t"],
         "EU exports of compounds no longer exceed imports by value while being under half by weight"),
        (t[YEAR]["metals"]["cn_w"] > 0.9 and 0.3 < t[YEAR]["compounds"]["cn_w"] < 0.5 and t[YEAR]["compounds"]["cn_v"] < t[YEAR]["compounds"]["cn_w"],
         "China's shares of EU compound and metal imports no longer read as stated"),
        (g["la_cpd"]["cn_w"] > 0.95 and g["euy_cpd"]["cn_w"] > 0.9 and g["prndsm_cpd"]["cn_w"] < 0.2 and g["prndsm_cpd"]["other"][0] == "Malaysia"
         and g["gdtbdy_cpd"]["cn_w"] < 0.5 and g["gdtbdy_cpd"]["other"][0] == "Japan", "the element-group contrasts no longer read as stated"),
        (g["alloys"]["eur_kg"] < 10 and g["cela_met"]["eur_kg"] < 10 and g["prndsm_met"]["t"] < 50 and g["gdtbdy_met"]["t"] < 5, "the metal lines no longer read as stated"),
        (g["gdtbdy_cpd"]["top_by_value"][0] == "Norway" and 0.45 < g["gdtbdy_cpd"]["top_by_value"][1] < 0.55 and e["members"]["gdtbdy_cpd"][2]["state"] == "IE",
         "the Norway-to-Ireland flow no longer carries about half of the value of 2846 90 60"),
        (g["la_cpd"]["eur_kg"] < 3 and g["prndsm_cpd"]["eur_kg"] > 40, "lanthanum is no longer the cheap line and Pr/Nd/Sm the dear one"),
        (e["cerium_partners"]["2019"].get("Russia", 0) > 0.7 and list(e["cerium_partners"][YEAR])[:3] == ["Russia", "Malaysia", "China"],
         "the cerium suppliers no longer read as stated"),
        ([m["state"] for m in e["members"]["ce_cpd"][:2]] == ["FR", "EE"] and e["members"]["ce_cpd"][1]["top"][0] == "Russia" and e["members"]["ce_cpd"][0]["top"][0] == "Malaysia",
         "France and Estonia are no longer the two cerium importers, from Malaysia and Russia"),
        ({m["state"] for m in e["members"]["la_cpd"][:2]} == {"DE", "NL"} and e["members"]["alloys"][0]["state"] == "ES" and e["members"]["alloys"][0]["eur_kg"] < 6,
         "lanthanum no longer goes to Germany and the Netherlands, or interalloys to Spain at a low price"),
        (all(len(v) == 1 for v in others_by_group.values()) and not metal_ms,
         "a member state other than Estonia now publishes compound output that differs by group, or one publishes metal output"),
        (all(pc[k]["fr_flag"].get(YEAR) == ":C" or not pc[k]["fr_t"].get(YEAR) for k in ("20136510", "20136550")), "France's PRODCOM figures are no longer confidential"),
        (all(v["eu"][yy]["flag"] in (":E", ":R") and v["eu"][yy]["t"] <= 3.1 for k, v in pc.items() if k in ("20132310", "20132311") for yy in v["eu"]),
         "PRODCOM's EU metal totals are no longer small rounded or estimated figures"),
        (ee[YEAR]["ru_share"] > 0.99 and e["estonia_2026_months"] == 9 and e["estonia_ru_other_lines_t"] < 50
         and all(ee[yy]["exp_ru_t"] == 0 for yy in ("2024", YEAR)) and ee["2023"]["exp_ru_t"] > 0, "Estonia's Russian feed or its exports to Russia no longer read as stated"),
        (ee["2022"]["prod_lpns_t"] > ee["2024"]["prod_lpns_t"] and not any(ee[yy]["prod_flags"] for yy in ee), "Estonia's sold production no longer reads as stated"),
        (fr[YEAR]["in_eur_kg"] < 1.5 and fr[YEAR]["out_eur_kg"] > 10 * fr[YEAR]["in_eur_kg"] and fr[YEAR]["jpkr_t"] / fr[YEAR]["out_t"] > 0.9,
         "France's cerium trade no longer reads as cheap in, dear out to Japan and Korea"),
        (gd["suspension"]["cn_t_month"] < gd["before"]["cn_t_month"] < gd["latest"]["cn_t_month"] and gd["suspension"]["cn_eur_kg"] > 3 * gd["before"]["cn_eur_kg"]
         and gd["latest"]["cn_eur_kg"] < 2 * gd["before"]["cn_eur_kg"] and gd["suspension"]["other_t_month"] < gd["before"]["other_t_month"],
         "the gadolinium-terbium-dysprosium sequence no longer reads as stated"),
        (e["gdtbdy_nl"]["before"] > 50 and e["gdtbdy_nl"]["latest"] < 1 and e["gdtbdy_nl_last_month"] == "2025-07" and e["gdtbdy_de"]["latest"] > 3 * e["gdtbdy_de"]["suspension"],
         "the Dutch and German lots no longer read as stated"),
        (y["before"]["cn_t_month"] < y["licences"]["cn_t_month"] < y["latest"]["cn_t_month"] and y["before"]["cn_eur_kg"] < y["latest"]["cn_eur_kg"],
         "the yttrium group from China no longer rose in tonnes and value per kilogram"),
        (round(e["export_controls_windows"]["cn_pre"], 2) == r["controls_study"]["hree_china_t_month"][0]
         and round(e["export_controls_windows"]["cn_post"], 2) == r["controls_study"]["hree_china_t_month"][1],
         "this note's figures for the export-controls study's windows no longer equal that study's"),
        (e["slovenia_prndsm_metal_cn"]["2025"] < 1 < e["slovenia_prndsm_metal_cn"]["2026"] < e["slovenia_prndsm_metal_cn"]["2024"] and e["slovenia_eur_kg"]["2024"] < 20,
         "Slovenia's Pr/Nd/Sm metal series no longer reads as stated"),
        (abs(e["containers"]["84213200"]["t"] - 18302.719) < 0.01 and abs(e["containers"]["84213200"]["top"][1] - 0.529) < 0.001,
         "the catalytic-converter line no longer equals the platinum-group study's 18,303 t and 52.9% South Africa for 2025"),
        (c["baci_ru19"] > 4000 and c["cx_eu19_ru"] < 10 and abs(c["baci_ru19_ce"] - c["cx_ru19_ce"]) < 100 and c["baci_my24"] > 5 * c["cx_my24"]
         and c["oc_cn24"] > c["baci_eu24_cn"], "the BACI and Comext records no longer disagree as stated"),
        (g["ores"]["eur_kg"] < 1 and e["ore_belgium_share"] > 0.75, "the ore line no longer reads as stated"),
        (g["gdtbdy_cpd"]["eur_kg"] == max(v["eur_kg"] for k, v in g.items() if k.endswith("_cpd") and v["eur_kg"] and v["t"] > 5),
         "gadolinium, terbium and dysprosium compounds are no longer the dearest compound line per kilogram"),
        ([p for p in g["gdtbdy_cpd"]["origins"] if p != "China"][:2] == ["Japan", "Norway"]
         and all(ep["gdtbdy_cpd"][k]["other_t_month"] < ep["gdtbdy_cpd"]["before"]["other_t_month"] for k in ("licences", "suspension", "latest")),
         "other origins of 2846 90 60 are no longer mainly Japan and Norway, or no longer fell"),
        (e["france_gdtbdy"]["exp_us_t"] > 0.5 * e["france_gdtbdy"]["exp_t"] and e["france_gdtbdy"]["imp_jp_t"] > 0.5 * e["france_gdtbdy"]["imp_t"],
         "France's Gd/Tb/Dy compound trade no longer goes mostly to the United States and comes mostly from Japan"),
        (ee["2023"]["exp_ru_t"] > 0 and ee["2024"]["exp_ru_t"] == 0 and ee[YEAR]["exp_ru_t"] == 0, "Estonia's exports to Russia no longer read as stated"),
        (e["members"]["ce_cpd"][0]["t"] + e["members"]["ce_cpd"][1]["t"] > 0.9 * g["ce_cpd"]["t"], "France and Estonia no longer take almost all cerium compounds"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("rare-earths page text no longer matches the EU data: " + message)


def chart_groups(e):
    """China's share of EU imports by weight and by value, per line with over 20 tonnes."""
    rows = [(v["label"], v["cn_w"], v["cn_v"]) for k, v in e["groups"].items() if v["t"] > 20]
    left, plot, bar, gap, step = 300, 220, 9, 2, 30
    y = 8
    body = [f'<line x1="{left}" x2="{left}" y1="4" y2="{8 + step * len(rows)}" stroke="{RULE}"/>']
    for label, w, v in rows:
        short = label.replace("Europium, holmium, erbium, thulium, ytterbium, lutetium and yttrium", "Eu, Ho, Er, Tm, Yb, Lu, Y") \
                     .replace("Gadolinium, terbium and dysprosium", "Gd, Tb, Dy").replace("Praseodymium, neodymium and samarium", "Pr, Nd, Sm") \
                     .replace("Rare-earth ores (bastnaesite, xenotime and similar)", "Rare-earth ores").replace("Intermixtures and interalloys of rare-earth metals", "Interalloys") \
                     .replace("Compounds of mixtures of rare earths", "Mixtures, compounds")
        body.append(f'<text x="{left - 8}" y="{y + 12}" fill="{INK}" text-anchor="end">{escape(short)}</text>')
        for val, colour, what, dy in ((w, NAVY, "by weight", 0), (v, TEAL, "by value", bar + gap)):
            width = max(val * plot, 1.0)
            body.append(f'<rect x="{left}" y="{y + dy}" width="{width:.1f}" height="{bar}" fill="{colour}"><title>{escape(label)}: China {val:.0%} {what}</title></rect>'
                        f'<text x="{left + width + 5:.1f}" y="{y + dy + 8}" fill="{INK}" font-size="10.5">{val:.0%}</text>')
        y += step
    return (f'<svg viewBox="0 0 560 {y + 4}" role="img" aria-label="China\'s share of EU rare-earth imports by line, by weight and by value" '
            f'style="{FONT};font-size:12px">' + "".join(body) + "</svg>")


def chart_episode(e):
    """Monthly EU imports of CN 2846 90 60 from China and from other origins, stacked."""
    data = e["monthly_gdtbdy"]
    top = max(d["cn_t"] + d["other_t"] for d in data)
    scale = 160 / top
    left, width, base = 34, 14, 186
    body = [f'<line x1="{left}" x2="{left + width * len(data) + 4}" y1="{base}" y2="{base}" stroke="{RULE}"/>']
    for tick in (10, 20, 30, 40):
        if tick < top:
            yy = base - tick * scale
            body.append(f'<line x1="{left}" x2="{left + width * len(data) + 4}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{RULE}" stroke-dasharray="2 3"/>'
                        f'<text x="{left - 4}" y="{yy + 4:.1f}" fill="{INK}" text-anchor="end" font-size="10">{tick}</text>')
    for i, d in enumerate(data):
        x = left + 4 + i * width
        hc, ho = d["cn_t"] * scale, d["other_t"] * scale
        uv = f', EUR {d["cn_eur_kg"]:,.0f} per kg' if d["cn_eur_kg"] else ""
        body.append(f'<rect x="{x}" y="{base - hc:.1f}" width="{width - 3}" height="{hc:.1f}" fill="{NAVY}"><title>{d["month"]}: from China {d["cn_t"]:.1f} t{uv}</title></rect>'
                    f'<rect x="{x}" y="{base - hc - ho:.1f}" width="{width - 3}" height="{ho:.1f}" fill="{GREY}"><title>{d["month"]}: from other origins {d["other_t"]:.1f} t</title></rect>')
        if d["month"] == "2025-04":
            body.append(f'<line x1="{x - 1}" x2="{x - 1}" y1="14" y2="{base}" stroke="{AMBER}" stroke-width="2"><title>4 April 2025: licence requirement</title></line>'
                        f'<text x="{x + 2}" y="12" fill="{AMBER}" font-size="10">April 2025</text>')
        if d["month"].endswith("-01"):
            body.append(f'<text x="{x}" y="{base + 14}" fill="{INK}" font-size="10">{d["month"][:4]}</text>')
    body.append(f'<text x="{left - 4}" y="10" fill="{INK}" text-anchor="end" font-size="10">t</text>')
    return (f'<svg viewBox="0 0 {left + width * len(data) + 10} 206" role="img" aria-label="EU monthly imports of gadolinium, terbium and dysprosium compounds" '
            f'style="{FONT};font-size:12px">' + "".join(body) + "</svg>")


def one(x, places=1):
    return f"{x:,.{places}f}"


def render_europe(inputs, r):
    e = r["europe"]
    g, t, ee, fr, ep, pc = e["groups"], e["totals"], e["estonia"], e["france"], e["episode"], e["prodcom"]
    q = {p["id"]: p["quotes"] for p in e["plants"]}
    eq = inputs["europe"]["quotes"]
    cn8 = inputs["europe"]["cn8_legal_text"]
    v = {"eu_year": YEAR, "chart_groups": chart_groups(e), "chart_episode": chart_episode(e)}

    def cell_other(gr):
        return f'{gr["other"][0]} {small(gr["other"][1])}' if gr["other"] else "none"

    rows = []
    for key, label, codes in GROUPS:
        gr = g[key]
        code = " ".join((codes[0][:4], codes[0][4:6], codes[0][6:]))
        rows.append(f'<tr><th scope="row">{escape(label)} ({code})</th><td class="n">{tt(gr["t"])}</td><td class="n">{one(gr["eur_m"], 2)}</td>'
                    f'<td class="n">{kgv(gr["eur_kg"]) if gr["eur_kg"] else "-"}</td><td class="n">{share(gr["cn_w"])}</td><td class="n">{share(gr["cn_v"])}</td>'
                    f'<td>{escape(cell_other(gr))}</td><td class="n">{tt(gr["exp_t"])}</td><td class="n">{one(gr["exp_eur_m"], 2)}</td></tr>')
    tc, tm = t[YEAR]["compounds"], t[YEAR]["metals"]
    rows.append(f'<tr><th scope="row">All compounds</th><td class="n">{t_or(tc["t"])}</td><td class="n">{one(tc["eur_m"])}</td><td class="n">{one(1000 * tc["eur_m"] / tc["t"])}</td>'
                f'<td class="n">{pct(tc["cn_w"])}</td><td class="n">{pct(tc["cn_v"])}</td><td></td><td class="n">{t_or(tc["exp_t"])}</td><td class="n">{one(tc["exp_eur_m"])}</td></tr>')
    rows.append(f'<tr><th scope="row">All metals</th><td class="n">{t_or(tm["t"])}</td><td class="n">{one(tm["eur_m"])}</td><td class="n">{one(1000 * tm["eur_m"] / tm["t"])}</td>'
                f'<td class="n">{pct(tm["cn_w"])}</td><td class="n">{pct(tm["cn_v"])}</td><td></td><td class="n">{t_or(tm["exp_t"])}</td><td class="n">{one(tm["exp_eur_m"])}</td></tr>')
    v["eu_group_rows"] = "\n".join(rows)

    labels = {"ce_cpd": "Cerium compounds", "la_cpd": "Lanthanum compounds", "prndsm_cpd": "Pr, Nd, Sm compounds",
              "gdtbdy_cpd": "Gd, Tb, Dy compounds", "euy_cpd": "Eu to Y compounds", "alloys": "Interalloys"}
    mrows = []
    for key, lab in labels.items():
        cells = []
        for m in e["members"][key]:
            top = f'; {m["top"][0]} {share(m["top"][1])}, EUR {one(m["top"][2])}/kg' if m["top"] else ""
            cells.append(f'<td>{escape(m["name"][0].upper() + m["name"][1:])} {t_or(m["t"])} t{escape(top)}</td>')
        mrows.append(f'<tr><th scope="row">{escape(lab)}</th>' + "".join(cells) + "</tr>")
    v["member_rows"] = "\n".join(mrows)

    mixes = {"25309050": "Ores of every grade; the record does not show the rare-earth content",
             "26122010": "Monazite with thorium-rich ores", "26122090": "Other thorium ores",
             "28053010": "Mischmetal and every alloy of rare earths with each other",
             "28053021": "Two light metals", "28053029": "Neodymium and praseodymium with samarium (licensed by China since April 2025)",
             "28053031": "Three metals of different prices", "28053039": "Seven named elements: Eu, Ho, Er, Tm, Yb, Lu, Y",
             "28053040": "One element", "28053080": "Any element below 95% purity",
             "28461000": "Every cerium compound, from oxide to carbonate", "28469040": "One element, every compound",
             "28469050": "Neodymium and praseodymium with samarium", "28469060": "Three elements; inorganic and organic compounds",
             "28469070": "Seven named elements: Eu, Ho, Er, Tm, Yb, Lu, Y", "28469030": "One element", "28469090": "Mixed compounds of any rare earths"}
    crow = []
    for code, text in mixes.items():
        recs = cn8[code]
        rec = recs[-1]
        crow.append(f'<tr><th scope="row">{code[:4]} {code[4:6]} {code[6:]}</th><td>{escape(rec["text"])}</td><td>from {rec["from"][:4]}'
                    f'{"" if rec["to"].startswith("2500") else " to " + rec["to"][:4]}</td><td>{escape(text)}</td></tr>')
    v["cn8_rows"] = "\n".join(crow)

    prow = []
    for p in e["plants"]:
        prow.append(f'<tr><th scope="row">{escape(p["operator"])}, {escape(p["place"])}</th><td>{escape(p["stage"])}</td><td>{escape(p["status"])}</td>'
                    f'<td>{escape(p["capacity"])}</td><td>{escape(p["output"])}</td><td>{escape(p["inputs"])}</td></tr>')
    v["plant_rows"] = "\n".join(prow)

    def pcell(code, yy, who="eu"):
        if who == "EE":
            rec = load(DATA / "prodcom_rare_earths.json")["by_code"][code]["by_year"].get(yy, {}).get("EE", {})
            return f'{t_or(rec.get("PRODQNT", 0) / 1000)} ({one(rec.get("PRODVAL", 0) / 1e6)})'
        rec = pc[code]["eu"].get(yy)
        if not rec or rec["t"] is None:
            return "-"
        return f'{t_or(rec["t"])} ({one(rec["eur_m"])}){" " + rec["flag"].strip(":") if rec["flag"] else ""}'
    prow = []
    for yy in [str(x) for x in range(2019, 2026)]:
        prow.append(f'<tr><th scope="row">{yy}</th>' + "".join(f'<td class="n">{pcell(c, yy, w)}</td>' for c, w in
                    (("20136510", "EE"), ("20136520", "EE"), ("20136510", "eu"), ("20136520", "eu"), ("20136550", "eu"), ("20136585", "eu"))) + "</tr>")
    v["prodcom_rows"] = "\n".join(prow)

    erow = []
    for yy in [str(x) for x in range(2019, 2026)]:
        d = ee[yy]
        erow.append(f'<tr><th scope="row">{yy}</th><td class="n">{t_or(d["ru_t"])}</td><td class="n">{one(d["ru_eur_m"])}</td><td class="n">{share(d["ru_share"])}</td>'
                    f'<td class="n">{t_or(d["exp_ru_t"])}</td><td class="n">{t_or(d["exp_t"])}</td><td class="n">{one(d["exp_eur_m"])}</td>'
                    f'<td class="n">{t_or(d["prod_ce_t"] + d["prod_lpns_t"])}</td></tr>')
    erow.append(f'<tr><th scope="row">2026, January to September</th><td class="n">{t_or(e["estonia_2026_ru_t"])}</td><td class="n">-</td><td class="n">-</td>'
                f'<td class="n">-</td><td class="n">-</td><td class="n">-</td><td class="n">not yet published</td></tr>')
    v["estonia_rows"] = "\n".join(erow)

    frow = []
    for yy in ("2022", "2023", "2024", YEAR):
        d = fr[yy]
        frow.append(f'<tr><th scope="row">{yy}</th><td class="n">{t_or(d["my_t"])}</td><td class="n">{t_or(d["cn_t"])}</td><td class="n">{d["in_eur_kg"]:.2f}</td>'
                    f'<td class="n">{t_or(d["out_t"])}</td><td class="n">{d["out_eur_kg"]:.2f}</td><td class="n">{pct(d["jpkr_t"] / d["out_t"])}</td></tr>')
    v["france_rows"] = "\n".join(frow)

    names = {"gdtbdy_cpd": "Gd, Tb, Dy compounds (2846 90 60)", "gdtbdy_met": "Gd, Tb, Dy metal (2805 30 31)",
             "euy_cpd": "Eu to Y compounds, holds Lu and Y (2846 90 70)", "prndsm_cpd": "Pr, Nd, Sm compounds (2846 90 50)",
             "prndsm_met": "Pr, Nd, Sm metal (2805 30 29)"}
    erows = []
    for key, lab in names.items():
        cells = []
        for pk, *_ in PERIODS:
            d = ep[key][pk]
            uv = f'EUR {d["cn_eur_kg"]:,.0f}/kg' if d["cn_eur_kg"] else "-"
            cells.append(f'<td class="n">{d["cn_t_month"]:.2f} t, {uv}; others {d["other_t_month"]:.2f} t</td>')
        erows.append(f'<tr><th scope="row">{escape(lab)}</th>' + "".join(cells) + "</tr>")
    v["episode_rows"] = "\n".join(erows)

    crow = []
    for code, c in e["containers"].items():
        crow.append(f'<tr><th scope="row">{escape(c["label"])} ({code[:4]} {code[4:6]} {code[6:]})</th><td>{escape(c["what"])}</td><td class="n">{t_or(c["t"])}</td>'
                    f'<td class="n">{one(c["eur_m"])}</td><td>{escape(c["top"][0])} {pct(c["top"][1])}</td></tr>')
    v["container_rows"] = "\n".join(crow)

    ie = next(m for m in e["members"]["gdtbdy_cpd"] if m["state"] == "IE")
    es_alloy = next(m for m in e["members"]["alloys"] if m["state"] == "ES")
    ee_alloy = next(m for m in e["members"]["alloys"] if m["state"] == "EE")
    ce_fr = next(m for m in e["members"]["ce_cpd"] if m["state"] == "FR")
    ce_ee = next(m for m in e["members"]["ce_cpd"] if m["state"] == "EE")
    cp = e["cerium_partners"]
    c = r["comext_vs_baci"]
    gtd = e["france_gdtbdy"]
    yp = inputs["europe"]["yttrium_price_usd_kg_fob_china"]
    v.update({
        "eu_cpd_t": t_or(tc["t"]), "eu_cpd_eur": one(tc["eur_m"]), "eu_met_t": t_or(tm["t"]), "eu_met_eur": one(tm["eur_m"]),
        "eu_cpd_cnw": pct(tc["cn_w"]), "eu_cpd_cnv": pct(tc["cn_v"]), "eu_met_cnw": pct(tm["cn_w"]), "eu_cpd_xt": t_or(tc["exp_t"]), "eu_cpd_xeur": one(tc["exp_eur_m"]),
        "g_la_cn": pct(g["la_cpd"]["cn_w"]), "g_euy_cn": pct(g["euy_cpd"]["cn_w"]), "g_pns_cn": pct(g["prndsm_cpd"]["cn_w"]), "g_gtd_cn": pct(g["gdtbdy_cpd"]["cn_w"]),
        "g_pns_other": f'{g["prndsm_cpd"]["other"][0]} {pct(g["prndsm_cpd"]["other"][1])}', "g_gtd_other": f'{g["gdtbdy_cpd"]["other"][0]} {pct(g["gdtbdy_cpd"]["other"][1])}',
        "ce_ru25": pct(cp[YEAR]["Russia"]), "ce_my25": pct(cp[YEAR]["Malaysia"]), "ce_cn25": pct(cp[YEAR]["China"]), "ce_ru19": pct(cp["2019"]["Russia"]), "ce_my19": pct(cp["2019"]["Malaysia"]),
        "ee_ce25": t_or(ee[YEAR]["prod_ce_t"]), "ee_lpns25": t_or(ee[YEAR]["prod_lpns_t"]), "ee_lpns22": t_or(ee["2022"]["prod_lpns_t"]),
        "ee_lpns22_eur": one(ee["2022"]["prod_lpns_eur_m"]), "ee_lpns24": t_or(ee["2024"]["prod_lpns_t"]),
        "ee_ru25": t_or(ee[YEAR]["ru_t"]), "ee_ru_share25": share(ee[YEAR]["ru_share"]), "ee_ru26": t_or(e["estonia_2026_ru_t"]), "ee_ru_sep26": t_or(e["estonia_2026_09_t"]),
        "ee_ru_other": t_or(e["estonia_ru_other_lines_t"]), "ee_ru_kg25": one(ce_ee["top"][2], 2),
        "fr_in25": t_or(fr[YEAR]["in_t"]), "fr_in_kg25": f'{fr[YEAR]["in_eur_kg"]:.2f}', "fr_out25": t_or(fr[YEAR]["out_t"]), "fr_out_kg25": f'{fr[YEAR]["out_eur_kg"]:.2f}',
        "fr_jpkr25": pct(fr[YEAR]["jpkr_t"] / fr[YEAR]["out_t"]), "fr_my_kg25": one(ce_fr["top"][2], 2),
        "fr_gtd_xt": t_or(gtd["exp_t"]), "fr_gtd_xkg": t_or(gtd["exp_eur_kg"]), "fr_gtd_t": t_or(gtd["imp_t"]), "fr_gtd_kg": t_or(gtd["imp_eur_kg"]),
        "ep_g_before": one(ep["gdtbdy_cpd"]["before"]["cn_t_month"]), "ep_g_before_kg": t_or(ep["gdtbdy_cpd"]["before"]["cn_eur_kg"]),
        "ep_g_susp": one(ep["gdtbdy_cpd"]["suspension"]["cn_t_month"]), "ep_g_susp_kg": t_or(ep["gdtbdy_cpd"]["suspension"]["cn_eur_kg"]),
        "ep_g_latest": one(ep["gdtbdy_cpd"]["latest"]["cn_t_month"]), "ep_g_latest_kg": t_or(ep["gdtbdy_cpd"]["latest"]["cn_eur_kg"]),
        "ep_y_before": one(ep["euy_cpd"]["before"]["cn_t_month"]), "ep_y_latest": one(ep["euy_cpd"]["latest"]["cn_t_month"]),
        "ep_y_before_kg": t_or(ep["euy_cpd"]["before"]["cn_eur_kg"]), "ep_y_latest_kg": t_or(ep["euy_cpd"]["latest"]["cn_eur_kg"]),
        "alloys_t": t_or(g["alloys"]["t"]), "alloys_kg": one(g["alloys"]["eur_kg"]), "alloys_cn": pct(g["alloys"]["cn_w"]),
        "cela_t": t_or(g["cela_met"]["t"]), "cela_kg": one(g["cela_met"]["eur_kg"]), "cela_cn": share(g["cela_met"]["cn_w"]),
        "pnsm_t": one(g["prndsm_met"]["t"]), "gtdm_t": one(g["gdtbdy_met"]["t"]),
        "la_kg": one(g["la_cpd"]["eur_kg"]), "pns_kg": t_or(g["prndsm_cpd"]["eur_kg"]),
        "ie_eur": one(ie["eur_m"]), "ie_t": one(ie["t"]), "ie_kg": t_or(ie["eur_kg"]),
        "t19_cpd": t_or(t["2019"]["compounds"]["t"]), "t22_cpd": t_or(t["2022"]["compounds"]["t"]), "t24_cpd": t_or(t["2024"]["compounds"]["t"]),
        "oc_cn19": pct(t["2019"]["other_compounds"]["cn_w"]), "oc_cn22": pct(t["2022"]["other_compounds"]["cn_w"]),
        "oc_cn24": pct(t["2024"]["other_compounds"]["cn_w"]), "oc_cn25": pct(t[YEAR]["other_compounds"]["cn_w"]),
        "baci_eu19_ru": pct(c["baci_eu19_ru_share"]), "baci_eu24_cn": pct(c["baci_eu24_cn"]), "cx_eu19_ru": one(c["cx_eu19_ru"]),
        "baci_ru19": t_or(c["baci_ru19"]), "baci_ru19_ce": t_or(c["baci_ru19_ce"]), "cx_ru19_ce": t_or(c["cx_ru19_ce"]),
        "baci_my24": t_or(c["baci_my24"]), "cx_my24": t_or(c["cx_my24"]),
        "es_alloy_kg": one(es_alloy["eur_kg"]), "ee_alloy_kg": t_or(ee_alloy["eur_kg"]),
        "ore_t": t_or(g["ores"]["t"]), "ore_kg": f'{g["ores"]["eur_kg"]:.2f}', "ore_be": pct(e["ore_belgium_share"]),
        "met_pc": "about 2 to 3", "nl_before": one(e["gdtbdy_nl"]["before"]), "nl_latest": "under 0.1" if e["gdtbdy_nl"]["latest"] < 0.05 else one(e["gdtbdy_nl"]["latest"]),
        "nl_last": month_name(e["gdtbdy_nl_last_month"]), "de_latest": one(e["gdtbdy_de"]["latest"]), "de_susp": one(e["gdtbdy_de"]["suspension"]),
        "ec_pre": f'{e["export_controls_windows"]["cn_pre"]:.2f}', "ec_post": f'{e["export_controls_windows"]["cn_post"]:.2f}',
        "si24": one(e["slovenia_prndsm_metal_cn"]["2024"]), "si25": one(e["slovenia_prndsm_metal_cn"]["2025"]), "si26": one(e["slovenia_prndsm_metal_cn"]["2026"]),
        "si_kg24": one(e["slovenia_eur_kg"]["2024"]),
        "y_p24": str(yp["Y2O3"][yp["years"].index("2024")]), "y_p25": str(yp["Y2O3"][yp["years"].index("2025")]),
        "q_factsheet_dependence": escape(eq["factsheet_dependence"]["text"], quote=False), "q_factsheet_demand": escape(eq["factsheet_demand"]["text"], quote=False),
        "q_usgs_y_controls": escape(eq["usgs_y_controls"]["text"], quote=False), "q_usgs_y_price": escape(eq["usgs_y_price"]["text"], quote=False),
        "q_usgs_y_basis": escape(eq["usgs_y_price_basis"]["text"], quote=False), "q_wco_2805": escape(eq["wco_2805"]["text"], quote=False),
        "q_iea_codes": escape(eq["iea_codes"]["text"], quote=False),
        "q_lkab_nomining": escape(q["lkab"][2]["text"], quote=False), "q_neo_russia": escape(q["silmet"][1]["text"], quote=False),
        "q_neo_50": escape(q["silmet"][2]["text"], quote=False),
        "q_neo_hree": escape(q["silmet"][3]["text"], quote=False), "q_solvay_line": escape(q["la_rochelle"][0]["text"], quote=False),
        "q_solvay_30": escape(q["la_rochelle"][1]["text"], quote=False), "q_solvay_4000": escape(q["la_rochelle"][2]["text"], quote=False),
        "q_reetec_720": escape(q["reetec"][0]["text"], quote=False), "q_reetec_2024": escape(q["reetec"][1]["text"], quote=False),
        "q_reetec_home": escape(q["reetec"][2]["text"], quote=False), "pnsm_kg": t_or(g["prndsm_met"]["eur_kg"]), "ee_xru23": t_or(ee["2023"]["exp_ru_t"]),
        "q_caremag_start": escape(q["caremag"][0]["text"], quote=False), "q_caremag_cap": escape(q["caremag"][1]["text"], quote=False),
        "q_caremag_japan": escape(q["caremag"][2]["text"], quote=False), "q_lcm_samarium": escape(q["lcm"][0]["text"], quote=False),
    })
    return v


def t_or(x):
    return f"{x:,.0f}"


def tt(x):
    """Tonnes for a table: one decimal under 10 t."""
    return f"{x:,.1f}" if x < 10 else f"{x:,.0f}"


def kgv(x):
    """EUR per kg for a table: two decimals under 1, one under 100, none above."""
    return f"{x:.2f}" if x < 1 else f"{x:,.1f}" if x < 100 else f"{x:,.0f}"


def month_name(ym):
    names = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
    return f"{names[int(ym[5:]) - 1]} {ym[:4]}"


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_shares(inputs, r):
    """China's share at each stage, labelled by measure and source; trade bars by weight."""
    iea, ec = inputs["iea"]["magnet_ree_2024"], inputs["ec2023"]["global_china"]
    tr = r["trade_by_weight"]
    rows = [
        ("Mine output, all rare earths, 2024", r["mine_mcs2026"]["2024"]["share"]["China"], NAVY, "USGS, oxide equivalent"),
        ("Mine output, magnet rare earths, 2024", iea["mined_china"], NAVY, "IEA, Nd, Pr, Dy and Tb"),
        ("Refined magnet rare earths, 2024", iea["refined_china"], NAVY, "IEA, Nd, Pr, Dy and Tb"),
        ("Processing, light rare earths, 2016-20", ec["LREE"], NAVY, "European Commission"),
        ("Processing, heavy rare earths, 2016-20", ec["HREE"], NAVY, "European Commission"),
        ("Exports of metals (280530), 2024", tr["metals"]["china_share_by_year"][str(r["trade_year"])], TEAL, "BACI, by weight"),
        ("Exports of compounds (284690), 2024", tr["compounds"]["china_share_by_year"][str(r["trade_year"])], TEAL, "BACI, by weight"),
    ]
    left, plot, bar, step = 236, 240, 14, 24
    y = 8
    body = [f'<line x1="{left}" x2="{left}" y1="4" y2="{8 + step * len(rows)}" stroke="{RULE}"/>']
    for label, v, colour, basis in rows:
        w = max(v * plot, 1.0)
        rr = min(3, w / 2)
        d = f"M{left} {y}h{w - rr:.1f}a{rr} {rr} 0 0 1 {rr} {rr}v{bar - 2 * rr:.1f}a{rr} {rr} 0 0 1 -{rr} {rr}h-{w - rr:.1f}z"
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    f'<path d="{d}" fill="{colour}"><title>{escape(label)}: China {v:.0%} ({escape(basis)})</title></path>'
                    f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
        y += step
    return (f'<svg viewBox="0 0 540 {y + 4}" role="img" aria-label="China\'s share of rare earths, by stage and measure" '
            f'style="{FONT};font-size:12.5px">' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    q = {k: escape(v, quote=False) for k, v in inputs["quotes"].items()}
    mp, iea, ec, us, ctl = inputs["mine_production"], inputs["iea"], inputs["ec2023"], inputs["united_states"], inputs["controls"]
    m26, m25, rev, bgs, mm, ci = r["mine_mcs2026"], r["mine_mcs2025"], r["revision_2024"], r["bgs"], r["myanmar"], r["china_imports"]
    tr = r["trade_by_weight"]
    last, base = r["trade_year"], r["base_year"]
    est = set(mp["mcs2026"]["estimated_from_china_imports"])

    mine_rows = []
    for c in MINE_ROWS:
        name = PLACE.get(c, c) + (" *" if c in est else "")
        b = inputs["mine_production_bgs"]["2024"].get(PLACE.get(c, c))
        mine_rows.append(row(name, [t(m26["2024"]["rows"][c]), small(m26["2024"]["share"][c]), t(m26["2025"]["rows"][c]), small(m26["2025"]["share"][c]),
                                    t(m25["2024"]["rows"][c]), t(b) if b is not None else "not listed"]))
    mine_rows.append(row("World", [t(m26["2024"]["world"]), "100%", t(m26["2025"]["world"]), "100%", t(m25["2024"]["world"]), f'{t(bgs["2024"]["total"])} (sum)']))

    m24 = iea["magnet_ree_2024"]
    stage = [
        ("Mine", "All rare earths, oxide equivalent, share of the USGS world total", "2024", pct(m26["2024"]["share"]["China"]), "USGS, 2026 edition"),
        ("Mine", "All rare earths, oxide equivalent, share of the USGS world total", "2025", pct(m26["2025"]["share"]["China"]), "USGS, 2026 edition"),
        ("Mine", "Magnet rare earths (neodymium, praseodymium, dysprosium, terbium)", "2024", pct(m24["mined_china"]), "IEA, April 2026"),
        ("Mine", "Heavy magnet rare earths, China and Myanmar together", "2024", f'about {pct(m24["myanmar_china_heavy_mined"])} with Myanmar', "IEA, April 2026"),
        ("Separation and refining", "Refined magnet rare earths", "2024", pct(m24["refined_china"]), "IEA, April 2026"),
        ("Separation and refining", "All rare-earth refining, share of the top supplier (not named)", "2025", pct(iea["refining_top_supplier"]["2025"]), "IEA, July 2026"),
        ("Processing", "Light rare earths (Commission list)", "2016-2020", pct(ec["global_china"]["LREE"]), "European Commission, 2023"),
        ("Processing", "Heavy rare earths (Commission list)", "2016-2020", pct(ec["global_china"]["HREE"]), "European Commission, 2023"),
        ("Metals", "Exports of rare-earth metals (280530), by weight", str(last), pct(tr["metals"]["china_share_by_year"][str(last)]), "BACI"),
        ("Metals", "Exports of rare-earth metals (280530), by value", str(last), pct(tr["metals"]["value_shares"]["China"]), "BACI"),
        ("Compounds", "Exports of other rare-earth compounds (284690), by weight", str(last), pct(tr["compounds"]["china_share_by_year"][str(last)]), "BACI"),
        ("Magnets", "Sintered permanent magnets (see the magnet study)", "2024", pct(m24["sintered_magnets_china"]), "IEA, April 2026"),
    ]
    stage_rows = "\n".join(f'<tr><th scope="row">{escape(a)}</th><td>{escape(b)}</td><td class="n">{escape(c)}</td><td class="n">{escape(d)}</td><td>{escape(e)}</td></tr>'
                           for a, b, c, d, e in stage)

    myanmar_rows = []
    for y in ("2023", "2024", "2025"):
        x = mm[y]
        u25 = mp["burma_series"]["mcs2025"].get(y)
        u26 = mp["burma_series"]["mcs2026"].get(y)
        myanmar_rows.append(row(y, [t(u25) if u25 else "—", t(u26) if u26 else "—", t(x["bgs"]) if x["bgs"] else "not yet published", t(x["china_recorded_t"]),
                                    f'{x["usd"] / 1e6:,.0f}', pct(x["usgs_over_gross"])]))

    def sup(rec, n=3):
        return ", ".join(f"{k} {pct(v)}" for k, v in list(rec["shares"].items())[:n])

    names = {"284690": "Other rare-earth compounds (284690)", "25309020": "Rare-earth ores, China's tariff line (25309020)",
             "261220": "Thorium ores and concentrates (261220)", "280530": "Rare-earth metals (280530)"}
    imp_rows = []
    for code in ("284690", "25309020", "261220", "280530"):
        rec = ci[code]
        if code == "25309020":
            cells = [t(rec[y]["total_t"]) for y in ("2023", "2024", "2025")] + [f'United States {pct(rec["2025"]["us_share"])}']
        else:
            cells = [t(rec[y]["world_t"]) for y in ("2023", "2024", "2025")] + [sup(rec["2025"])]
        imp_rows.append(f'<tr><th scope="row">{escape(names[code])}</th>' + "".join(f'<td class="n">{escape(c)}</td>' for c in cells[:3])
                        + f"<td>{escape(cells[3])}</td></tr>")

    def cell(key, market):
        m = tr[key]["markets"][market]
        if market == "China":
            return f'{m["largest_supplier"]} {share(m["largest_supplier_share"])}' if m["tonnes"] >= SMALL else f"under {SMALL} t"
        if m["tonnes"] < SMALL:
            return f"under {SMALL} t"
        text = share(m["from_china"])
        if m["largest_supplier"] != "China":
            text += f' ({m["largest_supplier"]} {share(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{tr[k]["label"]} ({", ".join(tr[k]["codes"])})', [t(tr[k]["world_tonnes"]), f'{tr[k]["leader"]} {pct(tr[k]["leader_share"])}']
                         + [f'{t(tr[k]["markets"][m]["tonnes"])} t · {cell(k, m)}' for m in MARKETS]) for k in PRODUCTS]

    items = ctl["no18"]["items"]
    def magnet(text):
        if not text:
            return "—"
        zh, en = text.split(" (", 1)
        return f'<span lang="zh">{escape(zh)}</span> ({escape(en)}'

    item_rows = "\n".join(f'<tr><td>{escape(i["code"])}</td><td><span lang="zh">{escape(i["zh"])}</span> {escape(i["en"])}</td><td>{escape(i["metal_ref"])}</td>'
                          f'<td>{escape(i["oxide_ref"])}</td><td>{magnet(i["magnet"])}</td><td>{EU_LINES[i["en"]]}</td></tr>' for i in items)

    trv = load(TRADE)
    tyear = trv["years"][-1]
    trade_rows = []
    for code, info in trv["codes"].items():
        item = trv["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        title = {"280530": "Rare-earth metals, scandium and yttrium", "284690": "Other rare-earth compounds"}.get(code, info["title"])
        cells = (f'{title} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    cm, met, ce, th = tr["compounds"], tr["metals"], tr["cerium"], tr["thorium_ores"]
    eu_b, eu_l = cm["eu_suppliers_by_year"][str(base)], cm["eu_suppliers_by_year"]
    eu_cn = [eu_l[str(y)]["China"] for y in r["years"][1:]]
    s26 = m26["2024"]["share"]
    study = r["controls_study"]
    hubs = sorted({n for k in r["hubs_among_exporters"] for n, _ in r["hubs_among_exporters"][k]})
    big = r["compounds_large_markets"]
    lo, hi = r["compounds_large_market_range"]
    values = {
        "title": escape(TITLE), "deck": escape(deck(inputs, r)), "date": inputs["version"], "trade_year": last, "base_year": base,
        "chart_shares": chart_shares(inputs, r), "stage_rows": stage_rows, "mine_rows": "\n".join(mine_rows), "myanmar_rows": "\n".join(myanmar_rows),
        "china_imp_rows": "\n".join(imp_rows), "exposure_rows": "\n".join(exposure_rows), "item_rows": item_rows,
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # mine
        "w24": t(m26["2024"]["world"]), "w25": t(m26["2025"]["world"]), "cn_t": t(m26["2024"]["rows"]["China"]),
        "cn24": pct(s26["China"]), "cn25": pct(m26["2025"]["share"]["China"]), "us24": pct(s26["United States"]), "au24": pct(s26["Australia"]),
        "mm24": pct(s26["Burma"]), "us24_t": t(m26["2024"]["rows"]["United States"]), "us25_t": t(m26["2025"]["rows"]["United States"]),
        "rev_th": f'{t(rev["Thailand"][0])} to {t(rev["Thailand"][1])}', "rev_ng": f'{t(rev["Nigeria"][0])} to {t(rev["Nigeria"][1])}',
        "rev_mm": f'{t(rev["Burma"][0])} to {t(rev["Burma"][1])}', "rev_au": f'{t(rev["Australia"][0])} to {t(rev["Australia"][1])}',
        "q_revision": escape(mp["revision_quote"]), "fn_quota": escape(mp["mcs2025"]["china_footnote"]), "fn_myb": escape(mp["myb2022_china_footnote"]),
        "fn12": escape(mp["mcs2026"]["footnote_12"]), "q_quota23": escape(mp["china_quota_2023_quote"]), "q_quota25": escape(mp["china_quota_2025_quote"]),
        "quota_ion": pct(r["quota_2023"]["ion_adsorption_share"]),
        "cn18_t": t(r["myb2022"]["china_2018"]), "w18_t": t(r["myb2022"]["world_2018"]), "cn18": pct(r["myb2022"]["china_share_2018"]),
        "bgs_cn24": pct(bgs["2024"]["china"]), "bgs_mm24": pct(bgs["2024"]["myanmar"]), "bgs_total24": t(bgs["2024"]["total"]),
        "n_est": str(len(est)),
        # IEA, EC
        "iea_mined": pct(m24["mined_china"]), "iea_refined": pct(m24["refined_china"]), "iea_gap": f'{round(100 * (m24["refined_china"] - m24["mined_china"]))}',
        "iea_top3_mine": pct(m24["mined_top3"]), "iea_mm_dytb": pct(m24["myanmar_dy_tb_mined_over"]), "iea_83": pct(m24["myanmar_china_heavy_mined"]), "iea_76": pct(m24["myanmar_china_light_mined"]), "iea_top3_ref": pct(m24["refined_top3"]), "iea_magnets": pct(m24["sintered_magnets_china"]),
        "iea_ref25": pct(iea["refining_top_supplier"]["2025"]), "iea_ref35": pct(iea["refining_top_supplier"]["2035_projected"]),
        "iea_refiners": listing(iea["ex_china_refiners"]),
        "ec_l": pct(ec["global_china"]["LREE"]), "ec_h": pct(ec["global_china"]["HREE"]), "ec_lree": escape(ec["lree"].lower()), "ec_hree": escape(ec["hree"].lower()),
        # Myanmar
        "mm23_g": t(mm["2023"]["china_recorded_t"]), "mm24_g": t(mm["2024"]["china_recorded_t"]), "mm25_g": t(mm["2025"]["china_recorded_t"]),
        "mm23_bgs": t(mm["2023"]["bgs"]), "mm24_bgs": t(mm["2024"]["bgs"]), "mm23_u": t(mm["2023"]["usgs"]), "mm24_u": t(mm["2024"]["usgs"]), "mm25_u": t(mm["2025"]["usgs"]),
        "mm_ratio_lo": pct(min(x["usgs_over_gross"] for x in mm.values())), "mm_ratio_hi": pct(max(x["usgs_over_gross"] for x in mm.values())),
        "mm_cn_share24": pct(mm["2024"]["share_of_china_284690"]), "mm_cn_share23": pct(mm["2023"]["share_of_china_284690"]),
        "mm_cn_share25": pct(mm["2025"]["share_of_china_284690"]),
        "mm16": t(mp["burma_series"]["myb2020"]["2016"]), "mm20_old": t(mp["burma_series"]["myb2020"]["2020"]), "mm20_new": t(mp["burma_series"]["myb2022"]["2020"]),
        "mm22": t(mp["burma_series"]["myb2022"]["2022"]),
        "la24": t(ci["284690"]["2024"]["partners_t"]["Laos"]), "la25": t(ci["284690"]["2025"]["partners_t"]["Laos"]),
        # China's imports
        "ci_c24": t(ci["284690"]["2024"]["world_t"]), "ci_my24": pct(ci["284690"]["2024"]["shares"]["Malaysia"]), "ci_la24": pct(ci["284690"]["2024"]["shares"]["Laos"]),
        "ci_ore24": t(ci["25309020"]["2024"]["total_t"]), "ci_ore_us24": pct(ci["25309020"]["2024"]["us_share"]),
        "ci_ore_us24_t": t(ci["25309020"]["2024"]["united_states_t"]), "ci_ore_us25_t": t(ci["25309020"]["2025"]["united_states_t"]),
        "ci_th24": t(ci["261220"]["2024"]["world_t"]), "ci_th25": t(ci["261220"]["2025"]["world_t"]),
        "us_x24": t(us["exports_ores_and_compounds"]["2024"]), "us_x25": t(us["exports_ores_and_compounds"]["2025"]),
        "cn_imp_share": pct(cm["markets"]["China"]["tonnes"] / cm["world_tonnes"]), "cn_imp_t": t(cm["markets"]["China"]["tonnes"]),
        "cn_exp_t": t(cm["china_exports"]["tonnes"]), "cn_exp_dest": listing([x["name"] for x in cm["china_exports"]["top"][:3]]),
        "th_t": t(th["world_tonnes"]), "th_lead": f'{th["top_exporters"][0][0]} ({pct(th["top_exporters"][0][1])}) and {th["top_exporters"][1][0]} ({pct(th["top_exporters"][1][1])})',
        "th_cn": share(th["markets"]["China"]["tonnes"] / th["world_tonnes"]),
        # trade by weight
        "cm_t": t(cm["world_tonnes"]), "cm_mm": pct(cm["leader_share"]), "cm_cn": pct(cm["china_share_by_year"][str(last)]),
        "cm_cn_base": pct(cm["china_share_by_year"][str(base)]), "cm_my": pct(dict(cm["top_exporters"])["Malaysia"]), "cm_la": pct(dict(cm["top_exporters"])["Laos"]),
        "cm_cn_mm": pct(cm["markets"]["China"]["suppliers"]["Myanmar"]),
        "big_markets": market_names(big), "big_lo": pct(lo), "big_hi": pct(hi),
        "cm_us": pct(cm["markets"]["United States"]["from_china"]), "cm_eu": pct(cm["markets"]["European Union"]["from_china"]),
        "cm_jp": pct(cm["markets"]["Japan"]["from_china"]), "cm_kr": pct(cm["markets"]["South Korea"]["from_china"]),
        "cm_in": pct(cm["markets"]["India"]["from_china"]), "cm_in_t": t(cm["markets"]["India"]["tonnes"]),
        "eu_ru_base": pct(eu_b.get("Russia", 0)), "eu_cn_base": pct(eu_b.get("China", 0)), "eu_cn_lo": pct(min(eu_cn)), "eu_cn_hi": pct(max(eu_cn)),
        "met_t": t(met["world_tonnes"]), "met_cn": pct(met["leader_share"]), "met_vn": pct(dict(met["top_exporters"])["Vietnam"]),
        "met_cn_base": pct(met["china_share_by_year"][str(base)]),
        "met_v_vn": pct(met["value_shares"]["Vietnam"]), "met_v_cn": pct(met["value_shares"]["China"]),
        "met_uv_cn": f'{r["metals_unit_value_usd_per_kg"]["China"]:.0f}', "met_uv_vn": f'{r["metals_unit_value_usd_per_kg"]["Vietnam"]:.0f}',
        "met_jp_take": pct(met["markets"]["Japan"]["tonnes"] / met["world_tonnes"]), "met_jp_cn": pct(met["markets"]["Japan"]["from_china"]),
        "met_jp_vn": pct(met["markets"]["Japan"]["suppliers"]["Vietnam"]), "met_eu_cn": pct(met["markets"]["European Union"]["from_china"]),
        "met_cn_imp_vn": pct(met["markets"]["China"]["suppliers"]["Vietnam"]),
        "ce_t": t(ce["world_tonnes"]), "ce_cn": pct(ce["leader_share"]), "ce_eu_ru": pct(ce["markets"]["European Union"]["suppliers"]["Russia"]),
        "ce_eu_my": pct(ce["markets"]["European Union"]["suppliers"]["Malaysia"]), "ce_eu_cn": pct(ce["markets"]["European Union"]["from_china"]),
        "noweight": pct(max(tr[k]["flows_without_weight"] for k in PRODUCTS)),
        "hubs": (lambda text: text[0].upper() + text[1:])(listing([("the " + h) if h in ("Netherlands",) else h for h in hubs])
                                                          + " appear among the exporters by weight and may ship goods made elsewhere.") if hubs else "",
        # US
        "us_nir24": pct(us["net_import_reliance_compounds_metals"]["2024"]), "us_nir25": pct(us["net_import_reliance_compounds_metals"]["2025"]),
        "us_src": ", ".join(f"{c} {pct(v)}" for c, v in us["import_sources_2021_2024"].items()),
        "us_cm24": t(us["compounds_and_metals_production"]["2024"]), "us_cm25": t(us["compounds_and_metals_production"]["2025"]),
        "us_imp24": t(us["imports_compounds"]["2024"]), "us_imp25": t(us["imports_compounds"]["2025"]),
        "us_heavy": "; ".join(f"{k.lower()}, {v}" for k, v in us["heavy_import_sources_2021_2024"].items()),
        "us_y_cn": pct(us["yttrium_import_sources_2021_2024"]["China"]),
        # controls
        "no18_title": escape(ctl["no18"]["title_zh"]), "no18_title_en": escape(ctl["no18"]["title_en"]),
        "no18_lic": escape(ctl["no18"]["licence_zh"]), "no18_lic_en": escape(ctl["no18"]["licence_en"]),
        "no18_force": escape(ctl["no18"]["force_zh"]), "no18_force_en": escape(ctl["no18"]["force_en"]),
        "no18_mag": escape(ctl["no18"]["magnet_note_zh"]), "no18_mag_en": escape(ctl["no18"]["magnet_note_en"]),
        "no57_el": listing([f'{e["en"]} (<span lang="zh">{e["zh"]}</span>)' for e in ctl["no57"]["elements"]]),
        "no57_force": escape(ctl["no57"]["force_zh"]), "no57_force_en": escape(ctl["no57"]["force_en"]),
        "no56_title": escape(ctl["no56"]["title_zh"]), "no56_title_en": escape(ctl["no56"]["title_en"]),
        "no56_ore": escape(ctl["no56"]["ore_item_zh"]), "no56_ore_en": escape(ctl["no56"]["ore_item_en"]),
        "no56_kinds": "、".join(ctl["no56"]["ore_kinds_zh"]),
        "no61_thr": escape(ctl["no61"]["threshold_zh"]), "no61_thr_en": escape(ctl["no61"]["threshold_en"]),
        "no61_force": escape(ctl["no61"]["force_zh"]), "no61_force_en": escape(ctl["no61"]["force_en"]),
        "no62_scope": escape(ctl["no62"]["scope_zh"]), "no62_scope_en": escape(ctl["no62"]["scope_en"]),
        "no70": escape(ctl["no70"]["text_zh"]), "no70_en": escape(ctl["no70"]["text_en"]),
        "no2658": escape(ctl["no2658"]["text_zh"]), "no2658_en": escape(ctl["no2658"]["text_en"]),
        # export-controls study
        "ec_bgs": pct(study["china_share_bgs"]), "ec_wmd": pct(study["china_share_wmd"]), "ec_hree_cn": pct(study["hree_china_share_eu_pre"]),
        "ec_hree_pre": f'{study["hree_china_t_month"][0]:.1f}', "ec_hree_post": f'{study["hree_china_t_month"][1]:.1f}',
        "ec_hree_uv": f'{study["hree_unit_value_multiple"]:.1f}',
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: v for k, v in q.items()})
    values.update(render_europe(inputs, r))
    labels = {"mcs2026": "USGS, rare earths, 2026 edition", "mcs2026_heavy": "USGS, heavy rare earths, 2026 edition", "mcs2026_yttrium": "USGS, yttrium, 2026 edition",
              "mcs2025": "USGS, rare earths, 2025 edition", "mcs2024": "USGS, rare earths, 2024 edition", "myb2022": "USGS Minerals Yearbook 2022, rare-earth tables",
              "myb2020": "USGS Minerals Yearbook 2020, rare earths", "bgs": "British Geological Survey", "iea_ree": "IEA, Rare Earth Elements, April 2026",
              "iea_news": "IEA, 16 July 2026", "ec2023": "European Commission, 2023", "mofcom18": "Announcement 2025 No. 18", "mofcom55": "No. 55",
              "mofcom56": "No. 56", "mofcom57": "No. 57", "mofcom58": "No. 58", "mofcom61": "No. 61", "mofcom62": "No. 62", "mofcom70": "Announcement 2025 No. 70",
              "mofcom2658": "Announcement 2026 No. 58", "mofcom_list": "Ministry of Commerce, 2026 announcements", "comtrade": "UN Comtrade, China's imports",
              "tariff_db": "China tariff line 25309020", "wco28": "WCO, HS 2017, Chapter 28", "wco26": "WCO, HS 2017, Chapter 26", "wco25": "WCO, HS 2017, Chapter 25",
              "wco85": "WCO, HS 2017, Chapter 85", "baci": "CEPII BACI V202601",
              "comext": "Eurostat Comext", "prodcom": "Eurostat PRODCOM", "cn_txt": "Eurostat, Combined Nomenclature texts", "wco2022": "WCO, HS 2022, Chapter 28",
              "ec_factsheet": "European Commission, rare earths factsheet", "lkab_2026": "LKAB, 4 February 2026", "lkab_sp": "LKAB, Strategic Projects page",
              "neo_q3mda2026": "Neo, MD&A, third quarter 2026", "neo_q3call2026": "Neo, call of 10 November 2026", "neo_pr_hree": "Neo, 10 April 2026",
              "neo_pr_carester": "Neo, 31 August 2026", "solvay_2025": "Solvay, 8 April 2025", "solvay_2022": "Solvay, 16 September 2022",
              "carester_2025": "Carester, 17 March 2025", "reetec_2022": "REEtec, 8 November 2022", "reetec_home": "REEtec, home page",
              "usar_10q": "USA Rare Earth, Form 10-Q, third quarter 2026"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def deck(inputs, r):
    e = r["europe"]
    tc, g = e["totals"][YEAR]["compounds"], e["groups"]
    m26, iea = r["mine_mcs2026"]["2024"], inputs["iea"]["magnet_ree_2024"]
    return (f'In {YEAR} the EU imported {t_or(tc["t"])} tonnes of rare-earth compounds; China supplied {pct(tc["cn_w"])} by weight, from '
            f'{pct(g["la_cpd"]["cn_w"])} of lanthanum compounds to {pct(g["prndsm_cpd"]["cn_w"])} of praseodymium, neodymium and samarium compounds. '
            "Of Europe's own separation, only Estonia's sold production is published by element group; the Estonian plant took most of its feed from Russia, still arriving in September 2026, and its owner announced in October 2026 that it will end that sourcing. "
            f"In 2024, on USGS figures in tonnes of oxide, China's share of world mine output was {pct(m26['share']['China'])}; on the IEA's, its share of refined magnet rare earths was {pct(iea['refined_china'])}.")


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m26, iea, ec = results["mine_mcs2026"]["2024"], inputs["iea"]["magnet_ree_2024"], inputs["ec2023"]["global_china"]
    data = {
        "title": "Rare earths chain", "h1": TITLE, "deck": deck(inputs, results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Separated rare-earth oxides and metals (magnets, catalysts, phosphors, polishing)", "stage": "Separation", "mechanism": "capability",
            "physics": ("Mixed concentrates are separated into single-element oxides in solvent-extraction stages; heavy rare earths need, in some cases, up to "
                        "40 times more stages than light ones (IEA). China's share of refined magnet rare earths exceeds its share of their mined output, and it "
                        "imports feed recorded from Myanmar, Malaysia, Laos and the United States"),
            "holder": "China",
            "share": (f'{pct(iea["refined_china"])} of refined magnet rare earths (IEA, 2024); {pct(ec["LREE"])} of light and {pct(ec["HREE"])} of heavy '
                      f'rare-earth processing (European Commission, 2016-2020); {pct(m26["share"]["China"])} of mine output (USGS, 2024)'),
            "control": "Licences for seven medium and heavy rare earths since 4 Apr 2025; October 2025 controls suspended to 10 Jan 2027",
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote rare_earths_chain.json and rare-earths-chain.html: China %s of mine output (2024, USGS), %s of refined magnet rare earths (IEA); "
          "Myanmar %s of China's 284690 imports"
          % (pct(m26["share"]["China"]), pct(iea["refined_china"]), pct(results["myanmar"]["2024"]["share_of_china_284690"])))


if __name__ == "__main__":
    build()
