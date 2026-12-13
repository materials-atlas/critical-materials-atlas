"""Build the static antimony study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 Nov 2026), article.html.in,
out/antimony_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/antimony_trade.json (trade by value, written earlier by the shared extractor) and, read only, the atlas's
export-controls results in ../out/export_controls_origins.json. No network access. Run from the repository root:
    python antimony-chain/record_antimony.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "antimony_exposure.json"
TRADE = HERE / "out" / "antimony_trade.json"
CONTROLS_STUDY = HERE.parent / "out" / "export_controls_origins.json"
OUT = HERE / "out" / "antimony_chain.json"
ARTICLE = HERE / "antimony-chain.html"
DATA = HERE / "data"
EU_TRADE = DATA / "eu_trade.json"            # Eurostat Comext, written by pull_antimony_tables.py
EU_MONTHLY = DATA / "eu_monthly.csv"
PRODCOM = DATA / "prodcom.json"
PLANTS = DATA / "plants.json"                # transcribed by hand, 13 December 2026
PARAMS = DATA / "parameters.json"            # transcribed by hand, 13 December 2026
METAL, OXIDE, ORE, SULPHIDE, LEAD = "81101000", "28258000", "26171000", "28309011", "78019100"
EU_FORMS = ((METAL, "Unwrought antimony and powders (CN 8110 10 00)"), (OXIDE, "Antimony oxides (CN 2825 80 00)"),
            (ORE, "Antimony ores and concentrates (CN 2617 10 00)"), (SULPHIDE, "Sulphides of calcium, of antimony or of iron (CN 2830 90 11)"),
            (LEAD, "Unwrought lead with antimony as the main other element (CN 7801 91 00)"))
EU_YEARS = ("2019", "2022", "2023", "2024", "2025", "2026")
ISO = {"CN": "China", "TJ": "Tajikistan", "VN": "Vietnam", "MM": "Myanmar", "TH": "Thailand", "TR": "Turkey", "KR": "South Korea", "BO": "Bolivia",
       "US": "United States", "OM": "Oman", "BR": "Brazil", "BA": "Bosnia and Herzegovina", "GB": "United Kingdom", "MX": "Mexico", "PK": "Pakistan",
       "UA": "Ukraine", "KZ": "Kazakhstan", "MY": "Malaysia", "IN": "India", "CM": "Cameroon", "BE": "Belgium", "FR": "France", "NL": "Netherlands",
       "ES": "Spain", "IT": "Italy", "DE": "Germany", "SI": "Slovenia", "PL": "Poland", "AT": "Austria", "CZ": "Czechia", "BG": "Bulgaria", "GR": "Greece",
       "PT": "Portugal", "SE": "Sweden"}
GREY = "#aab5ba"
WORDS = {5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}

TITLE = "Antimony: the EU makes its own oxide; its metal came mostly from Tajikistan in 2025, and China's share fell below 1%"
PRODUCTS = ("ore", "oxide", "unwrought", "articles", "scrap")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 50          # a market buying fewer tonnes than this gets no share in the table
NAVY, TEAL, AMBER, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
PLACE = {"Burma": "Myanmar"}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_s(x):
    """A table share: under 2% keeps one decimal, so a table never shows 2% where the prose says under 2%."""
    return pct(x, 1) if 0 < x < 0.02 else pct(x)


def share(x):
    """A market share for the page: a share that rounds to 100% but is not all is printed as over 99%."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def evaluate(inputs):
    # mine output, USGS 2026 edition: the country rows must add to the published world totals
    mp = inputs["mine_production"]
    mine = {}
    for i, year in enumerate(mp["years"]):
        rows = {PLACE.get(k, k): v[i] for k, v in mp["rows"].items()}
        world = mp["world"][i]
        if abs(sum(rows.values()) / world - 1) > 0.01:
            raise SystemExit(f"antimony {year}: the USGS country rows do not add to the published world total")
        ranked = sorted(rows, key=rows.get, reverse=True)
        mine[year] = {"world": world, "rows": rows, "ranked": ranked[:6], "share": {c: rows[c] / world for c in ranked[:6]}}
    m25 = inputs["mine_production_mcs2025"]
    revision = {"china_2024": [m25["rows"]["China"][1], mp["rows"]["China"][0]], "russia_2024": [m25["rows"]["Russia"][1], mp["rows"]["Russia"][0]],
                "tajikistan_2024": [m25["rows"]["Tajikistan"][1], mp["rows"]["Tajikistan"][0]], "world_2024": [m25["world"][1], mp["world"][0]],
                "china_share_2023_mcs2025": m25["rows"]["China"][0] / m25["world"][0], "china_share_2024_mcs2025": m25["rows"]["China"][1] / m25["world"][1]}
    bgs = {}
    for year in ("2000", "2024"):
        rows = inputs["mine_production_bgs"][year]
        total = sum(rows.values())
        bgs[year] = {"total": total, "china": rows["China"] / total, "tajikistan": rows["Tajikistan"] / total, "russia": rows["Russia"] / total,
                     "rows": rows}
    long_run = [dict(r, china_share=r["china"] / r["world"], others=r["world"] - r["china"]) for r in inputs["mine_long_run_usgs"]["rows"]]

    # trade by weight
    ex = load(EXPOSURE)
    years = [str(y) for y in ex["years"]]
    last, base = years[-1], years[0]
    trade = {}
    for key in PRODUCTS:
        now = ex["by_year"][last][key]
        leader = now["world_leader"]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
            top = rec["top"][0] if rec["top"] else None
            markets[market] = {"tonnes": rec["tonnes"], "own": own,
                               "from_world_leader": None if own else (rec["share_from_world_leader"] or 0.0),
                               "from_china": None if market == "China" else rec["share_from_china"],
                               "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                               "suppliers": {t["name"]: t["share"] for t in rec["top"]}}
        trade[key] = {"label": ex["products"][key]["label"], "codes": ex["products"][key]["codes"], "world_tonnes": now["world"]["tonnes"],
                      "world_usd": now["world"]["usd"], "leader": leader, "leader_share": now["world"]["top"][0]["share"],
                      "top_exporters": [(t["name"], t["share"]) for t in now["world"]["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["world"]["importers"]],
                      "china_share_by_year": {y: next((t["share"] for t in ex["by_year"][y][key]["world"]["top"] if t["name"] == "China"), 0.0) for y in years},
                      "world_tonnes_by_year": {y: ex["by_year"][y][key]["world"]["tonnes"] for y in years},
                      "markets": markets}
    ore_now, ore_base = ex["by_year"][last], ex["by_year"][base]
    exp_share = dict(trade["ore"]["top_exporters"])
    imp_share = dict(trade["ore"]["top_importers"])
    ore = {"thailand_import_share": imp_share.get("Thailand", 0.0), "thailand_export_share": exp_share.get("Thailand", 0.0),
           "myanmar_to_thailand_share": next(t["share"] for t in ore_now["ore_destinations"]["Myanmar"]["top"] if t["name"] == "Thailand"),
           "tajikistan_to_china_base": ore_base["ore_destinations"]["Tajikistan"]["share_to_china"],
           "tajikistan_ore_t": [ore_base["ore_destinations"]["Tajikistan"]["tonnes"], ore_now["ore_destinations"]["Tajikistan"]["tonnes"]],
           "russia_ore_t": [ore_base["ore_destinations"]["Russia"]["tonnes"], ore_now["ore_destinations"]["Russia"]["tonnes"]],
           "china_ore_imports_t": [ore_base["china_ore_suppliers"]["tonnes"], ore_now["china_ore_suppliers"]["tonnes"]],
           "china_ore_suppliers": [(t["name"], t["share"]) for t in ore_now["china_ore_suppliers"]["top"][:4]],
           "china_ore_suppliers_base": [(t["name"], t["share"]) for t in ore_base["china_ore_suppliers"]["top"][:3]]}
    unw = ex["by_year"][last]["unwrought"]["world"]["top"]
    tj_unw = {y: next((t["tonnes"] for t in ex["by_year"][y]["unwrought"]["world"]["top"] if t["name"] == "Tajikistan"), 0) for y in years}

    # the atlas's export-controls study, read only, to keep the two pages consistent
    ecs = load(CONTROLS_STUDY)["controls"]["C5"]
    cmp_ = ecs["comparison"]
    study = {"china_share_eu_imports_pre": cmp_["china_share_eu_imports_pre"], "china_t_month": ecs["china_t_month"],
             "unit_value_multiple": cmp_["unit_value_multiple"], "china_share_bgs": cmp_["china_share_world_production"]["antimony"],
             "china_share_wmd": cmp_["china_share_world_production_wmd"]["antimony"], "china_share_usgs": cmp_["china_share_usgs_mcs2025"]["share"],
             "usgs_china_t": cmp_["china_share_usgs_mcs2025"]["china_t"], "usgs_world_t": cmp_["china_share_usgs_mcs2025"]["world_t"]}

    us = inputs["united_states"]
    pr = inputs["prices"]
    pi = inputs["processing"]
    uses = inputs["uses"]["ec2023_eu"]
    ox, uw = trade["oxide"], trade["unwrought"]
    m24, m25s = mine["2024"], mine["2025"]
    checks = [
        (m24["ranked"][:2] == ["China", "Russia"] and m24["rows"]["China"] == m24["rows"]["Russia"] and round(100 * m24["share"]["China"]) == 34,
         "China and Russia no longer tie at 34% of 2024 mine output"),
        (m25s["ranked"][:3] == ["China", "Russia", "Tajikistan"] and round(100 * m25s["share"]["China"]) == 36,
         "the 2025 order or China's 36% has changed"),
        (revision["china_2024"] == [60000, 40000] and revision["russia_2024"] == [13000, 40000], "the 2024 revision figures have changed"),
        (abs(revision["china_2024"][1] / revision["china_2024"][0] - 2 / 3) < 0.01 and 2.9 < revision["russia_2024"][1] / revision["russia_2024"][0] < 3.2,
         "the 2026 edition no longer cuts China's 2024 estimate by a third and triples Russia's"),
        (lr_both(long_run), "China's share no longer fell both through its own fall and through growth elsewhere"),
        (abs(study["china_share_usgs"] - m25["rows"]["China"][0] / m25["world"][0]) < 0.001 and study["usgs_china_t"] == m25["rows"]["China"][0],
         "the export-controls study no longer uses the USGS 2025-edition figure for 2023 transcribed here"),
        (round(100 * bgs["2000"]["china"]) == 84 and round(100 * bgs["2024"]["china"]) == 43, "the BGS shares for China in 2000 and 2024 have changed"),
        (long_run[1]["china"] > 3 * long_run[3]["china"] and long_run[3]["others"] > 4 * long_run[1]["others"],
         "the long-run fall in China's output and rise elsewhere no longer read as the page states"),
        (ox["leader"] == "China" and 0.465 <= ox["leader_share"] < 0.475, "China's 47% of traded oxide has changed"),
        (all(ox["markets"][m]["from_china"] >= 0.8 for m in ("South Korea", "Japan", "India")) and ox["markets"]["South Korea"]["from_china"] > 0.99,
         "South Korea, Japan and India no longer buy 80% or more of their oxide from China"),
        (0.45 < ox["markets"]["United States"]["from_china"] < 0.55 and 0.5 < ox["markets"]["European Union"]["from_china"] < 0.6
         and ox["markets"]["United States"]["largest_supplier"] == "China",
         "the oxide shares for the United States and the EU have left the range described"),
        ([n for n, _ in ox["top_exporters"][:3]] == ["China", "Belgium", "France"], "Belgium and France are no longer second and third in oxide exports"),
        (uw["leader"] == "Tajikistan" and uw["china_share_by_year"][base] > 0.4 and uw["china_share_by_year"][last] < 0.15
         and uw["china_share_by_year"][base] > uw["china_share_by_year"]["2022"] > uw["china_share_by_year"]["2023"] > uw["china_share_by_year"][last],
         "China's share of unwrought antimony exports no longer falls year by year from 2019 to 2024, or Tajikistan no longer leads"),
        (uw["markets"]["European Union"]["from_world_leader"] > 0.65 and uw["markets"]["European Union"]["from_china"] < 0.1,
         "the EU no longer buys most of its unwrought antimony from Tajikistan"),
        (tj_unw[last] > 3 * tj_unw[base], "Tajikistan's unwrought exports no longer rose more than threefold"),
        (trade["ore"]["leader"] == "Myanmar" and ore["thailand_import_share"] > 0.3 and ore["thailand_export_share"] > 0.25 and ore["myanmar_to_thailand_share"] > 0.8,
         "the Myanmar-Thailand ore reading has changed"),
        (ore["tajikistan_to_china_base"] == 1.0 and ore["tajikistan_ore_t"][1] < 0.3 * ore["tajikistan_ore_t"][0], "Tajikistan's ore exports no longer read as described"),
        (ore["russia_ore_t"][1] < 0.06 * ore["russia_ore_t"][0], "Russia's recorded ore exports no longer fell below 6% of their 2019 level"),
        (ore["china_ore_suppliers"][0][0] == "Thailand" and ore["china_ore_suppliers_base"][0][0] == "Tajikistan", "China's leading ore suppliers have changed"),
        (round(100 * study["china_share_eu_imports_pre"]) == 11 and study["china_t_month"][1] < 0.05 * study["china_t_month"][0],
         "the export-controls study's EU figures have changed"),
        (ox["markets"]["United States"]["from_china"] < us["import_sources_2021_2024"]["oxide"]["China"], "BACI's 2024 US oxide share from China is no longer below the USGS 2021-2024 figure"),
        (pr["annual"]["2025"] > 2 * pr["annual"]["2024"], "the 2025 price is no longer more than double 2024"),
        (abs(sum(uses.values()) - 1) < 0.005, "the EU end-use shares do not add to 100%"),
        (pi["ec2023_processing_2016_2020"]["China"] < inputs["processing"]["ec2023_extraction_2016_2020"]["China"],
         "the Commission's processing share for China is no longer below its extraction share"),
        (pi["china_refinery_metal_t"]["2023"] > m25["world"][0], "USGS's China refinery figure no longer exceeds world mine output"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("antimony page text no longer matches the data: " + message)
    return {"trade_year": int(last), "base_year": int(base), "years": [int(y) for y in years], "mine": mine, "revision": revision, "bgs": bgs,
            "long_run": long_run, "trade_by_weight": trade, "ore": ore, "tajikistan_unwrought_t": tj_unw, "controls_study": study}


def quarter(month):
    y, m = month.split("-")
    return f"{y} Q{(int(m) - 1) // 3 + 1}"


def europe(r):
    """EU imports, exports and output from Eurostat, the plant register, the quarterly record and the checks on them."""
    import csv
    tr = load(EU_TRADE)
    lines = tr["lines"]
    par = load(PARAMS)

    def year_rec(code, y):
        v = lines[code]["imports"][y]
        cn = v["origins"].get("CN", {"kg": 0})["kg"]
        lead = next(iter(v["origins"].items()), (None, {"kg": 0}))
        return {"t": v["kg"] / 1000, "eur": v["eur"], "cn_t": cn / 1000, "cn": cn / v["kg"] if v["kg"] else 0.0,
                "uv": v["eur"] / v["kg"] if v["kg"] else None, "months": v["months"],
                "lead": lead[0], "lead_share": lead[1]["kg"] / v["kg"] if v["kg"] else 0.0,
                "origins": {k: o["kg"] / v["kg"] for k, o in v["origins"].items()} if v["kg"] else {}}
    forms = {code: {y: year_rec(code, y) for y in lines[code]["imports"]} for code, _ in EU_FORMS}
    exports = {code: {y: {"t": v["kg"] / 1000, "eur": v["eur"], "uv": v["eur"] / v["kg"] if v["kg"] else None,
                          "dest": list(v["destinations"])[:3]} for y, v in lines[code]["exports"].items()} for code, _ in EU_FORMS}
    last_month = tr["last_month"]

    def members(code, year, flow):
        rows = []
        for m, years in lines[code]["members"].items():
            rec = years.get(year)
            if not rec:
                continue
            if flow == "imports":
                imp = rec["imports"]
                if not imp["kg"]:
                    continue
                lead = next(iter(imp["origins"].items()), (None, 0))
                rows.append({"member": m, "t": imp["kg"] / 1000, "uv": imp["eur"] / imp["kg"], "lead": lead[0], "lead_share": lead[1] / imp["kg"],
                             "cn": imp["origins"].get("CN", 0) / imp["kg"]})
            elif rec["exports"]["kg"]:
                rows.append({"member": m, "t": rec["exports"]["kg"] / 1000, "uv": rec["exports"]["eur"] / rec["exports"]["kg"]})
        return sorted(rows, key=lambda x: -x["t"])
    metal_members = members(METAL, "2025", "imports")
    oxide_exporters = members(OXIDE, "2025", "exports")
    oxide_importers = members(OXIDE, "2025", "imports")
    china_metal_by_member = {m: {y: lines[METAL]["members"].get(m, {}).get(y, {"imports": {"origins": {}}})["imports"]["origins"].get("CN", 0) / 1000
                                 for y in ("2019", "2023", "2025")} for m in ("BE", "FR", "NL", "ES")}

    # PRODCOM sold production
    pc = {(p["dataset"], p["code"]): p for p in load(PRODCOM)["products"]}
    oxide_prod = {}
    for (ds, code) in (("DS-059358", "20121975"), ("DS-059367", "20121307")):
        for y, reps in pc[(ds, code)]["years"].items():
            eu = reps["EU27_2020"]
            oxide_prod[y] = {"t": eu["quantity"] / 1000, "flag": (eu["quantity_flag"] or "").strip(":"), "base_t": (eu["quantity_base"] or 0) / 1000,
                             "eur": eu["value_eur"], "confidential": sorted(k for k, v in reps.items() if k != "EU27_2020" and "C" in (v["quantity_flag"] or "")),
                             "published": {k: v["quantity"] / 1000 for k, v in reps.items() if k != "EU27_2020" and v["quantity"]}}
    metal_prod = {}
    for (ds, code) in (("DS-059358", "24453045"), ("DS-059367", "24453045")):
        for y, reps in pc[(ds, code)]["years"].items():
            eu = reps["EU27_2020"]
            metal_prod[y] = {"t": eu["quantity"] / 1000, "flag": (eu["quantity_flag"] or "").strip(":"), "base_t": (eu["quantity_base"] or 0) / 1000,
                             "eur": eu["value_eur"]}
    ore_prod = {y: reps for (ds, code), p in pc.items() if code in ("07291945", "07290945") for y, reps in p["years"].items()}

    # quarterly record from the monthly file
    quarters = {}
    with EU_MONTHLY.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["cn8"] not in (METAL, OXIDE) or row["month"] < "2023-01":
                continue
            q = quarters.setdefault(row["cn8"], {}).setdefault(quarter(row["month"]), {"kg": 0, "eur": 0, "cn_kg": 0, "months": set()})
            q["kg"] += int(row["kg"])
            q["eur"] += int(row["eur"])
            q["months"].add(row["month"])
            if row["origin"] == "CN":
                q["cn_kg"] += int(row["kg"])
    quarterly = {code: {k: {"t": v["kg"] / 1000, "cn_t": v["cn_kg"] / 1000, "cn": v["cn_kg"] / v["kg"], "uv": v["eur"] / v["kg"], "months": len(v["months"])}
                        for k, v in sorted(qs.items())} for code, qs in quarters.items()}
    if any(v["months"] != 3 for qs in quarterly.values() for v in qs.values()):
        raise SystemExit("antimony: a quarter in the monthly file does not have three months")
    mq = quarterly[METAL]
    peak = max(mq, key=lambda k: mq[k]["uv"])
    first, last_q = next(iter(mq)), list(mq)[-1]

    # Modelled: antimony in the EU's oxide output against net metal imports; antimony carried in antimonial lead
    sb_ox = par["oxide_sb"]["value"]
    net_metal_24 = forms[METAL]["2024"]["t"] - exports[METAL]["2024"]["t"]
    balance = {"oxide_t": oxide_prod["2024"]["t"], "oxide_sb_t": oxide_prod["2024"]["t"] * sb_ox, "net_metal_t": net_metal_24,
               "ratio": oxide_prod["2024"]["t"] * sb_ox / net_metal_24}
    lead_t = forms[LEAD]["2025"]["t"]
    al = par["antimonial_lead_sb"]
    lead_sb = {"t": lead_t, "low": lead_t * al["low"], "high": lead_t * al["high"]}

    out = {"forms": forms, "exports": exports, "metal_members": metal_members, "oxide_exporters": oxide_exporters, "oxide_importers": oxide_importers,
           "china_metal_by_member": china_metal_by_member, "oxide_prod": oxide_prod, "metal_prod": metal_prod, "quarterly": quarterly, "peak": peak,
           "first_q": first, "last_q": last_q, "balance": balance, "lead_sb": lead_sb, "last_month": last_month, "updated": lines[METAL]["updated"]}

    m, o, x = forms[METAL], forms[OXIDE], exports[OXIDE]
    baci_eu_ox = r["trade_by_weight"]["oxide"]["markets"]["European Union"]["from_china"]
    baci_eu_tj = r["trade_by_weight"]["unwrought"]["markets"]["European Union"]["from_world_leader"]
    checks = [
        (m["2019"]["cn"] > 0.4 and m["2025"]["cn"] < 0.01 and m["2026"]["cn"] < 0.01, "China's share of EU metal imports no longer goes from over 40% (2019) to under 1% (2025, 2026)"),
        (m["2025"]["lead"] == "TJ" and m["2024"]["lead"] == "TJ" and m["2019"]["lead"] == "CN", "the leading origin of EU metal imports has changed"),
        (all(x[y]["t"] > o[y]["t"] for y in x) and x["2025"]["t"] > 3 * o["2025"]["t"], "the EU no longer exports more antimony oxide than it imports, or the 2025 ratio fell below three"),
        ([e["member"] for e in oxide_exporters[:2]] == ["BE", "FR"], "Belgium and France are no longer the two largest exporters of oxide"),
        (0.575 <= o["2024"]["cn"] < 0.585 and 0.365 <= o["2025"]["cn"] < 0.375, "China's share of EU oxide imports is no longer 58% (2024) and 37% (2025)"),
        (round(100 * baci_eu_ox) != round(100 * o["2024"]["cn"]), "BACI and Comext now agree on China's 2024 share of EU oxide imports: rewrite the sentence on the two sources"),
        (round(100 * baci_eu_tj) != round(100 * m["2024"]["origins"]["TJ"]), "BACI and Comext now agree on Tajikistan's 2024 share of EU metal imports"),
        (not oxide_prod["2024"]["flag"] and oxide_prod["2025"]["flag"] == "R" and sorted(oxide_prod["2024"]["confidential"])[:3] == ["BE", "ES", "FR"],
         "the PRODCOM oxide figures or their flags have changed"),
        (oxide_prod["2025"]["confidential"] == ["BE"] and "FR" in oxide_prod["2025"]["published"] and "ES" not in oxide_prod["2025"]["published"]
         and all({"BE", "ES", "FR"} <= set(oxide_prod[y]["confidential"]) for y in ("2019", "2020", "2021", "2022", "2023", "2024")),
         "the sentence on confidential oxide producers (Belgium 2025; Belgium, Spain, France 2019-2024) no longer matches PRODCOM"),
        (all(v["t"] > 15000 for v in oxide_prod.values()), "EU sold production of antimony oxides fell below 15,000 t in a year"),
        (all(v["t"] < 200 for y, v in metal_prod.items() if y != "2024") and metal_prod["2024"]["flag"] == "R" and metal_prod["2024"]["t"] < 1500,
         "PRODCOM unwrought antimony output no longer reads as described (under 200 t a year, 2024 rounded)"),
        (all(not (v["quantity"] or v["value_eur"]) for reps in ore_prod.values() for v in reps.values()), "PRODCOM now reports antimony ore output in the EU"),
        (peak == "2025 Q3" and mq[last_q]["uv"] < 0.5 * mq[peak]["uv"] and mq[first]["uv"] < 0.25 * mq[peak]["uv"],
         "the quarterly unit value of EU metal imports no longer peaks in 2025 Q3 at more than four times early 2023 and twice the last quarter"),
        (min(v["t"] for v in mq.values()) > 3000 and max(v["t"] for v in mq.values()) < 6500, "quarterly EU metal imports left the 3,000 to 6,500 t range described"),
        (all(mq[k]["cn"] < 0.02 for k in mq if k >= "2025 Q1"), "China's share of EU metal imports rose above 2% in a quarter since 2025"),
        (mq["2024 Q2"]["cn"] < 0.05 and mq["2023 Q1"]["cn"] > 0.2, "China's share of EU metal imports no longer falls from over 20% (2023 Q1) to under 5% (2024 Q2)"),
        (quarterly[OXIDE][last_q]["cn"] > 0.25, "China's share of EU oxide imports in the last quarter is no longer above a quarter"),
        (0.8 < balance["ratio"] < 1.0, "the Modelled oxide-to-metal balance left the range described"),
        (all(china_metal_by_member[k]["2025"] < 60 for k in china_metal_by_member)
         and all(china_metal_by_member[k]["2019"] > 1000 for k in ("BE", "FR", "NL")), "China-origin metal by member state no longer reads as described"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("antimony page text no longer matches the European data: " + message)
    return out


def fmt_t(t):
    return f"{t:,.0f}"


def chart_quarters(q):
    """Quarterly EU imports of unwrought antimony: China-origin and other tonnes, with the unit value at the bar end."""
    left, plot, bar, step, head = 64, 260, 12, 18, 22
    top = max(v["t"] for v in q.values())
    body = [f'<rect x="{left}" y="4" width="10" height="10" fill="{AMBER}"/><text x="{left + 14}" y="13" fill="{INK}">China</text>'
            f'<rect x="{left + 70}" y="4" width="10" height="10" fill="{TEAL}"/><text x="{left + 84}" y="13" fill="{INK}">Other origins</text>']
    y = head
    for k, v in q.items():
        wc, wo = v["cn_t"] / top * plot, (v["t"] - v["cn_t"]) / top * plot
        body.append(f'<text x="{left - 6}" y="{y + 10}" fill="{INK}" text-anchor="end">{escape(k)}</text>')
        body.append(f'<rect x="{left}" y="{y}" width="{wc:.1f}" height="{bar}" fill="{AMBER}"><title>{escape(k)}: {fmt_t(v["cn_t"])} t from China</title></rect>')
        body.append(f'<rect x="{left + wc:.1f}" y="{y}" width="{wo:.1f}" height="{bar}" fill="{TEAL}"><title>{escape(k)}: {fmt_t(v["t"] - v["cn_t"])} t from other origins</title></rect>')
        body.append(f'<text x="{left + wc + wo + 6:.1f}" y="{y + 10}" fill="{INK}">{fmt_t(v["t"])} t · EUR {v["uv"]:.1f}/kg</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="EU imports of unwrought antimony by quarter, China and other origins, with unit value" '
            f'style="{FONT};font-size:12px"><line x1="{left}" x2="{left}" y1="{head - 2}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def lr_both(long_run):
    """Between 2010 and 2024, holding either China's or everyone else's output at its 2010 level still lowers China's share by a large margin."""
    a, b = long_run[1], long_run[3]
    only_china = b["china"] / (b["china"] + a["others"])
    only_others = a["china"] / (a["china"] + b["others"])
    return a["china_share"] - only_china > 0.15 and a["china_share"] - only_others > 0.15


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_china(trade):
    """Share of each market's imports bought from China, oxide and unwrought metal, last year."""
    left, plot, bar, gap, step, head = 118, 300, 12, 2, 32, 26
    body, y = [], 4
    body.append(f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{y + 9}" fill="{INK}">Antimony oxides (282580)</text>'
                f'<rect x="{left + 190}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 204}" y="{y + 9}" fill="{INK}">Unwrought (811010)</text>')
    y += head
    for market in MARKETS[:-1]:
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
        for i, (key, colour) in enumerate((("oxide", NAVY), ("unwrought", TEAL))):
            v = trade[key]["markets"][market]["from_china"] or 0.0
            w = max(v * plot, 1.0)
            yy = y + i * (bar + gap)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(market)}: {share(v)} of '
                        f'{escape(trade[key]["label"].lower())} imports from China</title></rect>'
                        f'<text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{share(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Share of each market\'s antimony imports bought from China, by weight" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="{head}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    mine, rev, bgs, trade, ore, study = r["mine"], r["revision"], r["bgs"], r["trade_by_weight"], r["ore"], r["controls_study"]
    pi, ctl, us, pr, uses = inputs["processing"], inputs["controls"], inputs["united_states"], inputs["prices"], inputs["uses"]
    last, base = r["trade_year"], r["base_year"]

    def q(text):
        return escape(text, quote=False)

    m24, m25 = mine["2024"], mine["2025"]
    bgs24 = inputs["mine_production_bgs"]["2024"]
    mine_rows = []
    for c in ("China", "Russia", "Tajikistan", "Bolivia", "Myanmar", "Turkey"):
        b = bgs24.get(c)
        mine_rows.append(row(c, [f'{m24["rows"][c]:,}', pct(m24["rows"][c] / m24["world"]), f'{m25["rows"][c]:,}', pct(m25["rows"][c] / m25["world"]),
                                 f'{b:,}' if b is not None else "—"]))
    mine_rows.append(row("World", [f'{m24["world"]:,}', "100%", f'{m25["world"]:,}', "100%", f'{bgs["2024"]["total"]:,}']))
    long_rows = [row(lr["year"], [f'{lr["china"]:,}', f'{lr["world"]:,}', pct(lr["china_share"]), f'{lr["others"]:,}', src[lr["source"]]["title"].replace("USGS ", "")])
                 for lr in r["long_run"]]

    def cell(t, market):
        m = t["markets"][market]
        if m["own"]:
            return "own exporter"
        if m["tonnes"] < SMALL:
            return f'under {SMALL} t'
        text = share(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {share(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{trade[k]["label"]} ({", ".join(trade[k]["codes"])})', [f'{trade[k]["world_tonnes"]:,}', f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [cell(trade[k], m) for m in MARKETS]) for k in PRODUCTS]
    china_rows = [row(trade[k]["label"], [pct(trade[k]["china_share_by_year"][str(y)]) for y in r["years"]]) for k in ("oxide", "unwrought")]
    proc = pi["ec2023_processing_2016_2020"]
    proc_text = ", ".join(f"{c} {pct(v)}" for c, v in list(proc.items())[:4])
    item_rows = "\n".join(f'<tr><td lang="zh">{escape(it["zh"])}</td><td>{escape(it["en"])}</td><td>{escape(it["codes"])}</td></tr>' for it in ctl["no33"]["items"])

    tr = load(TRADE)
    tyear = tr["years"][-1]
    ux = trade["unwrought"]
    fmt = {"cn_base": pct(ux["china_share_by_year"][str(base)]), "cn_last": pct(ux["china_share_by_year"][str(last)]), "base": base, "last": last, "leader": ux["leader"]}
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        title = {"811010": "Unwrought antimony; powders", "282580": "Antimony oxides"}.get(code, info["title"])
        cells = (f'{title} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code].format(**fmt))
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ox, uw, orr, ar = trade["oxide"], trade["unwrought"], trade["ore"], trade["articles"]
    lr = {x["year"]: x for x in r["long_run"]}
    values = {
        "title": escape(TITLE), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": last, "base_year": base,
        "mine_rows": "\n".join(mine_rows), "long_rows": "\n".join(long_rows), "exposure_rows": "\n".join(exposure_rows), "china_rows": "\n".join(china_rows),
        "chart_china": chart_china(trade), "item_rows": item_rows,
        "cn24": pct(m24["share"]["China"]), "ru24": pct(m24["share"]["Russia"]), "tj24": pct(m24["share"]["Tajikistan"]),
        "cn25": pct(m25["share"]["China"]), "ru25": pct(m25["share"]["Russia"]), "tj25": pct(m25["share"]["Tajikistan"]),
        "w24": f'{m24["world"]:,}', "w25": f'{m25["world"]:,}',
        "rev_cn_old": f'{rev["china_2024"][0]:,}', "rev_cn_new": f'{rev["china_2024"][1]:,}', "rev_ru_old": f'{rev["russia_2024"][0]:,}',
        "rev_ru_new": f'{rev["russia_2024"][1]:,}', "rev_w_old": f'{rev["world_2024"][0]:,}', "rev_cn_share_old": pct(rev["china_share_2024_mcs2025"]),
        "rev_text": q(inputs["mine_production"]["revision_text"]),
        "bgs_cn00": pct(bgs["2000"]["china"]), "bgs_cn24": pct(bgs["2024"]["china"]), "bgs_tj24": pct(bgs["2024"]["tajikistan"]), "bgs_ru24": pct(bgs["2024"]["russia"]),
        "bgs_ru24_t": f'{bgs24["Russia"]:,}', "bgs_tj24_t": f'{bgs24["Tajikistan"]:,}',
        "lr10_cn": f'{lr[2010]["china"]:,}', "lr24_cn": f'{lr[2024]["china"]:,}', "lr10_oth": f'{lr[2010]["others"]:,}', "lr24_oth": f'{lr[2024]["others"]:,}',
        "lr10_w": f'{lr[2010]["world"]:,}', "lr22_w": f'{lr[2022]["world"]:,}',
        "ru22_myb": f'{inputs["mine_long_run_usgs"]["russia_2022_myb_antimony_t"]:,}', "ru22_cty": f'{inputs["mine_long_run_usgs"]["russia_2022_myb_country_t"]:,}',
        "polyus22": f'{inputs["mine_long_run_usgs"]["polyus_2022_t_in_concentrate"]:,}', "polyus20": f'{inputs["mine_long_run_usgs"]["polyus_2020_t_in_concentrate"]:,}',
        "olimpiada": f'{inputs["mine_long_run_usgs"]["olimpiada_capacity_t"]:,}',
        "ec_bgs": pct(study["china_share_bgs"]), "ec_wmd": pct(study["china_share_wmd"]), "ec_usgs": pct(study["china_share_usgs"]),
        "ec_eu_cn": pct(study["china_share_eu_imports_pre"]), "ec_cn_pre": f'{study["china_t_month"][0]:.0f}', "ec_cn_post": f'{study["china_t_month"][1]:.1f}',
        "ec_uv": f'{study["unit_value_multiple"]:.1f}',
        "q_usgs_china": q(pi["usgs_china_quote"]), "q_usgs_feed": q(pi["usgs_feedstock_quote"]),
        "cn_ref23": f'{pi["china_refinery_metal_t"]["2023"]:,}', "w23_mine": f'{inputs["mine_production_mcs2025"]["world"][0]:,}',
        "cn_unw_x22": f'{pi["china_exports_unwrought_t"]["2022"]:,}', "cn_unw_x23": f'{pi["china_exports_unwrought_t"]["2023"]:,}',
        "proc_text": proc_text, "proc_cn": pct(proc["China"], 1), "extr_cn": pct(pi["ec2023_extraction_2016_2020"]["China"], 1),
        "q_ec_nodata": q(pi["ec2020_no_data_quote"]), "q_ec_reexport": q(pi["ec2020_reexport_quote"]), "ec20_cn": pct(pi["ec2020_china_exported_share_2012_2016"]),
        "eu_src_tr": pct(pi["ec2023_eu_sourcing_extraction"]["Turkey"]), "eu_src_bo": pct(pi["ec2023_eu_sourcing_extraction"]["Bolivia"]),
        "eu_src_cn": pct(pi["ec2023_eu_sourcing_extraction"]["China"]), "eu_eol": pct(pi["ec2023_eu_eol_rir"]),
        "q_tj_ore": q(pi["tajikistan_ore_quote"]), "tj_fr": pct(pi["tajikistan_metal_partners_2023"]["France"]), "tj_be": pct(pi["tajikistan_metal_partners_2023"]["Belgium"]),
        "tj_metal_usd": pi["tajikistan_metal_exports_usd_m"]["2023"], "tj_ore_usd": pi["tajikistan_ore_exports_usd_m"]["2023"], "q_talco": q(pi["talco_plant"]),
        "q_oman": q(pi["ec2020_oman_plant"]), "q_byproduct": q(pi["usgs_byproduct_quote"]), "q_ec_eu_oxide": q(pi["ec2020_eu_oxide_quote"]), "oman_us": f'{pi["us_imports_unwrought_oman_2022_t_gross"]:,}',
        "ox_t": f'{ox["world_tonnes"]:,}', "ox_cn": pct(ox["leader_share"]), "ox_be": pct(dict(ox["top_exporters"])["Belgium"]), "ox_fr": pct(dict(ox["top_exporters"])["France"]),
        "ox_kr": share(ox["markets"]["South Korea"]["from_china"]), "ox_jp": pct(ox["markets"]["Japan"]["from_china"]), "ox_in": pct(ox["markets"]["India"]["from_china"]),
        "ox_us": pct(ox["markets"]["United States"]["from_china"]), "ox_eu": pct(ox["markets"]["European Union"]["from_china"]),
        "ox_us_t": f'{ox["markets"]["United States"]["tonnes"]:,}', "ox_us_take": pct(ox["markets"]["United States"]["tonnes"] / ox["world_tonnes"]),
        "ox_us_be": pct(ox["markets"]["United States"]["suppliers"]["Belgium"]),
        "ox_cn_base": pct(ox["china_share_by_year"][str(base)]), "ox_eu_kr": pct(ox["markets"]["European Union"]["suppliers"]["South Korea"]),
        "uw_t": f'{uw["world_tonnes"]:,}', "uw_tj": pct(uw["leader_share"]), "uw_cn_base": pct(uw["china_share_by_year"][str(base)]),
        "uw_cn_22": pct(uw["china_share_by_year"]["2022"]), "uw_cn_23": pct(uw["china_share_by_year"]["2023"]), "uw_cn": pct(uw["china_share_by_year"][str(last)]),
        "uw_2": f'{uw["top_exporters"][1][0]} ({pct(uw["top_exporters"][1][1])})', "uw_3": f'{uw["top_exporters"][2][0]} ({pct(uw["top_exporters"][2][1])})',
        "uw_eu_tj": pct(uw["markets"]["European Union"]["from_world_leader"]), "uw_eu_cn": pct(uw["markets"]["European Union"]["from_china"]),
        "uw_eu_take": pct(uw["markets"]["European Union"]["tonnes"] / uw["world_tonnes"]),
        "uw_jp_cn": pct(uw["markets"]["Japan"]["from_china"]), "uw_kr_cn": pct(uw["markets"]["South Korea"]["from_china"]),
        "uw_us_lead": f'{uw["markets"]["United States"]["largest_supplier"]} ({pct(uw["markets"]["United States"]["largest_supplier_share"])})',
        "tj_unw_base": f'{r["tajikistan_unwrought_t"][str(base)]:,}', "tj_unw": f'{r["tajikistan_unwrought_t"][str(last)]:,}',
        "ore_t": f'{orr["world_tonnes"]:,}', "ore_t_base": f'{orr["world_tonnes_by_year"][str(base)]:,}', "ore_mm": pct(orr["leader_share"]),
        "ore_th_x": pct(ore["thailand_export_share"]), "ore_th_m": pct(ore["thailand_import_share"]), "ore_mm_th": pct(ore["myanmar_to_thailand_share"]),
        "ore_cn_m": f'{ore["china_ore_imports_t"][1]:,}', "ore_cn_m_base": f'{ore["china_ore_imports_t"][0]:,}',
        "ore_cn_sup": ", ".join(f"{n} {pct(s)}" for n, s in ore["china_ore_suppliers"]),
        "ore_cn_sup_base": ", ".join(f"{n} {pct(s)}" for n, s in ore["china_ore_suppliers_base"]),
        "tj_ore_base": f'{ore["tajikistan_ore_t"][0]:,}', "tj_ore": f'{ore["tajikistan_ore_t"][1]:,}',
        "ru_ore_base": f'{ore["russia_ore_t"][0]:,}', "ru_ore": f'{ore["russia_ore_t"][1]:,}',
        "ore_eu_tr": pct(orr["markets"]["European Union"]["largest_supplier_share"]), "ore_us_mx": pct(orr["markets"]["United States"]["largest_supplier_share"]),
        "ar_lead": f'{ar["leader"]} ({pct(ar["leader_share"])})', "ar_2": f'{ar["top_exporters"][1][0]} ({pct(ar["top_exporters"][1][1])})',
        "q33_oxide": q(ctl["no33"]["oxide_quote"]), "q33_oxide_en": q(ctl["no33"]["oxide_quote_en"]), "q33_force": q(ctl["no33"]["in_force_quote"]),
        "q46_1": q(ctl["no46"]["clause1_quote"]), "q46_1_en": q(ctl["no46"]["clause1_en"]), "q46_2": q(ctl["no46"]["clause2_quote"]),
        "q46_2_en": q(ctl["no46"]["clause2_en"]), "q46_eff": q(ctl["no46"]["effective_quote"]),
        "q72": q(ctl["no72"]["quote"]), "q72_en": q(ctl["no72"]["en"]), "q59": q(ctl["no59"]["quote"]), "q59_en": q(ctl["no59"]["en"]),
        "q_usgs_scope": q(ctl["usgs_2025_scope_quote"]),
        "q_price": q(pr["monthly_quote"]), "p24": f'{pr["annual"]["2024"]:.2f}', "p25": f'{pr["annual"]["2025"]:g}', "p23": f'{pr["annual"]["2023"]:.2f}',
        "p_jun25": f'{pr["june_2025"]:.2f}', "p_nov25": f'{pr["november_2025"]:.2f}',
        "us_fr": pct(us["end_use_2025"]["metal products, including flame retardants"]), "us_lead": pct(us["end_use_2025"]["antimonial lead and ammunition"]),
        "us_nonmetal": pct(us["end_use_2025"]["nonmetal products, including ceramics and glass and rubber products"]),
        "us24_lead": pct(us["end_use_2024_mcs2025"]["antimonial lead and ammunition"]), "us24_fr": pct(us["end_use_2024_mcs2025"]["flame retardants"]),
        "us_nir24": pct(us["net_import_reliance"]["2024"]), "us_nir25": pct(us["net_import_reliance"]["2025"]),
        "us_ox_src": ", ".join(f"{c} {pct(v)}" for c, v in us["import_sources_2021_2024"]["oxide"].items()),
        "us_uw_src": ", ".join(f"{c} {pct(v)}" for c, v in us["import_sources_2021_2024"]["unwrought"].items()),
        "us_all_cn": pct(us["import_sources_2021_2024"]["metal_and_oxide"]["China"]), "us_ore_mx": pct(us["import_sources_2021_2024"]["ore"]["Mexico"]),
        "us_ox24": f'{us["oxide_imports_t_sb"]["2024"]:,}', "us_ox25": f'{us["oxide_imports_t_sb"]["2025"]:,}',
        "us_ac24": f'{us["apparent_consumption_t"]["2024"]:,}', "us_ac25": f'{us["apparent_consumption_t"]["2025"]:,}',
        "us_rec": pct(us["recycling_share_2025"]), "q_us_mine": q(us["mine_2025_quote"]), "us_stock": f'{us["stockpile_fy2025_acquisitions_t"]:,}',
        "eu_fr": pct(uses["ec2023_eu"]["Flame retardants"]), "eu_lab": pct(uses["ec2023_eu"]["Lead-acid batteries"]), "eu_alloy": pct(uses["ec2023_eu"]["Lead alloys"]),
        "eu_plast": pct(uses["ec2023_eu"]["Plastics (catalysts and stabilisers)"]), "eu_glass": pct(uses["ec2023_eu"]["Glass and ceramics"]),
        "q_outlook": q(uses["usgs_outlook_quote"]), "ox_sb": pct(uses["usgs_oxide_sb_content"]), "q_subs": q(uses["usgs_substitutes_quote"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, antimony, 2026 edition", "mcs2025": "USGS, antimony, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, antimony",
              "myb2010": "USGS Minerals Yearbook 2010, antimony", "myb2004": "USGS Minerals Yearbook 2004, antimony",
              "myb3_china": "USGS Minerals Yearbook 2023, China", "myb3_tajikistan": "USGS Minerals Yearbook 2023, Tajikistan",
              "myb3_russia": "USGS Minerals Yearbook 2022, Russia", "myb3_burma": "USGS Minerals Yearbook 2019, Burma", "bgs": "British Geological Survey",
              "ec2023": "European Commission, 2023", "ec2020": "European Commission, 2020 factsheet", "mofcom33": "Announcement 2024 No. 33",
              "mofcom46": "Announcement 2024 No. 46", "mofcom72": "Announcement 2025 No. 72", "mofcom59": "Announcement 2026 No. 59", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    values.update(europe_values(inputs, r))
    labels2 = {"comext": "Eurostat Comext", "prodcom": "Eurostat PRODCOM", "cn": "Eurostat, Combined Nomenclature texts", "myb2019": "USGS Minerals Yearbook 2019, antimony",
               "usgs_outlook": "USGS World Minerals Outlook, 2026", "usgs_circular": "USGS Circular 1196-Q", "ec2020_docs": "European Commission, 2020 factsheet",
               "reach_csr": "chemical safety report, 2014", "pet_review": "Carneado and others, 2023", "msa2015": "material-flow study, 2015",
               "msa2023": "material-flow update, 2023", "campine_2024_08": "Campine, 21 August 2024", "campine_ar2025": "Campine annual report 2025",
               "campine_h1_2026": "Campine, 1 September 2026", "plants_crma": "European Commission, strategic projects"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels2.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def europe_values(inputs, r):
    e = r["europe"]
    par = load(PARAMS)
    plants = load(PLANTS)
    f, x, q = e["forms"], e["exports"], e["quarterly"]
    m, o = f[METAL], f[OXIDE]
    mq, oq = q[METAL], q[OXIDE]

    def cell(rec, ex=False):
        if ex:
            return f'{fmt_t(rec["t"])} t<br><small>EUR {rec["uv"]:.1f}/kg</small>'
        return f'{fmt_t(rec["t"])} t<br><small>{pct_s(rec["cn"])} China; EUR {rec["uv"]:.1f}/kg</small>'
    form_rows = []
    for code, label in EU_FORMS:
        form_rows.append(f'<tr><th scope="row">{escape(label)}</th>' + "".join(f'<td class="n">{cell(f[code][y])}</td>' for y in EU_YEARS) + "</tr>")
    form_rows.append('<tr><th scope="row">Antimony oxides, exports to outside the EU</th>' + "".join(
        f'<td class="n">{cell(x[OXIDE][y], ex=True)}</td>' if y in x[OXIDE] else '<td class="n">not yet published</td>' for y in EU_YEARS) + "</tr>")
    member_rows = [row(ISO.get(r_["member"], r_["member"]), [fmt_t(r_["t"]), f'{ISO.get(r_["lead"], r_["lead"])} {pct(r_["lead_share"])}', pct(r_["cn"]), f'{r_["uv"]:.1f}'])
                   for r_ in e["metal_members"][:5]]
    prod_rows = []
    for y, v in sorted(e["oxide_prod"].items()):
        flag = {"R": f'rounded, within {fmt_t(v["base_t"])} t', "": "none"}.get(v["flag"], v["flag"])
        prod_rows.append(row(y, [fmt_t(v["t"]), f'{v["eur"] / (v["t"] * 1000):.1f}', flag, ", ".join(ISO.get(c, c) for c in v["confidential"]) or "none"]))
    src = plants["sources"]
    plant_rows = []
    for p in plants["plants"]:
        links = " ".join(f'<a href="{escape(src[s]["url"], quote=True)}">{escape(src[s]["title"])}</a>.' for s in p["sources"])
        plant_rows.append(f'<tr><th scope="row">{escape(p["operator"])}<br><small>{escape(p["place"])}</small></th><td>{escape(p["stage"])}</td><td>{escape(p["status"])}</td>'
                          f'<td>{escape(p["capacity"])}</td><td>{escape(p["output"])}</td><td>{escape(p["feed"])} {links}</td></tr>')
    qrows = [row(k, [fmt_t(v["t"]), pct_s(v["cn"]), f'{v["uv"]:.1f}', fmt_t(oq[k]["t"]), pct_s(oq[k]["cn"]), f'{oq[k]["uv"]:.1f}']) for k, v in mq.items()]
    if not all(v["cn"] < 0.02 for k, v in mq.items() if k >= "2025 Q1"):
        raise SystemExit("antimony page: China's quarterly share of EU metal imports is no longer under 2% in every quarter since 2025")
    oxx = {r_["member"]: r_["t"] for r_ in e["oxide_exporters"]}
    oxm = {r_["member"]: r_["t"] for r_ in e["oxide_importers"]}
    cbm = e["china_metal_by_member"]
    mp = e["metal_prod"]
    lines = load(EU_TRADE)["lines"]
    om22 = lines[METAL]["imports"]["2022"]["origins"].get("OM", {"kg": 0})["kg"] / 1000
    second = list(m["2025"]["origins"].items())
    ep = par["episode"]
    bal, ls = e["balance"], e["lead_sb"]
    sul = f[SULPHIDE]["2025"]
    scrap_art = sum(lines[c]["imports"]["2025"]["kg"] for c in ("81102000", "81109000")) / 1000
    w25 = r["mine"]["2025"]["world"]
    cap = par["world_mine_capacity_2025"]["value_t"]
    us = inputs["us_ore_imports_2019"]
    return {
        "date_text": "13 December 2026",
        "eu_form_rows": "\n".join(form_rows), "metal_member_rows": "\n".join(member_rows), "prodcom_rows": "\n".join(prod_rows),
        "plant_rows": "\n".join(plant_rows), "quarter_rows": "\n".join(qrows), "chart_quarters": chart_quarters(mq),
        "n_plants": len([p for p in plants["plants"] if "not confirmed" not in p["operator"]]),
        "n_plants_word": WORDS[len([p for p in plants["plants"] if "not confirmed" not in p["operator"]])],
        "m_cn23": pct(m["2023"]["cn"]),
        "it_ore_share25": pct(lines[ORE]["members"]["IT"]["2025"]["imports"]["kg"] / lines[ORE]["imports"]["2025"]["kg"]),
        "top4_share": pct(sum(r_["t"] for r_ in e["metal_members"] if r_["member"] in ("NL", "FR", "BE", "ES")) / m["2025"]["t"]),
        "absent_text": escape(" ".join(plants["absent"])),
        "ox_prod24": fmt_t(e["oxide_prod"]["2024"]["t"]), "ox_prod25": fmt_t(e["oxide_prod"]["2025"]["t"]), "ox_prod25_base": fmt_t(e["oxide_prod"]["2025"]["base_t"]),
        "ox_x25": fmt_t(x[OXIDE]["2025"]["t"]), "ox_m25": fmt_t(o["2025"]["t"]), "ox_m24": fmt_t(o["2024"]["t"]),
        "ox_cn24": pct(o["2024"]["cn"]), "ox_cn25": pct(o["2025"]["cn"]),
        "m_t19": fmt_t(m["2019"]["t"]), "m_t25": fmt_t(m["2025"]["t"]), "m_cn19": pct(m["2019"]["cn"]), "m_cn22": pct(m["2022"]["cn"]), "m_cn24": pct(m["2024"]["cn"]),
        "m_cn25": "under 1%" if m["2025"]["cn"] < 0.01 else pct(m["2025"]["cn"]), "m_tj25": pct(m["2025"]["origins"]["TJ"]), "m_tj24": pct(m["2024"]["origins"]["TJ"]),
        "m_2_25": f'{ISO[second[1][0]]} {pct(second[1][1])}',
        "m_3_25": f'{ISO[second[2][0]]} {pct(second[2][1])}',
        "m_uv19": f'{m["2019"]["uv"]:.1f}', "m_uv25": f'{m["2025"]["uv"]:.1f}', "ore_t25": fmt_t(f[ORE]["2025"]["t"]),
        "be_cn19": fmt_t(cbm["BE"]["2019"]), "be_cn23": fmt_t(cbm["BE"]["2023"]), "be_cn25": fmt_t(cbm["BE"]["2025"]),
        "fr_cn19": fmt_t(cbm["FR"]["2019"]), "fr_cn23": fmt_t(cbm["FR"]["2023"]), "fr_cn25": fmt_t(cbm["FR"]["2025"]),
        "nl_cn19": fmt_t(cbm["NL"]["2019"]), "nl_cn23": fmt_t(cbm["NL"]["2023"]), "nl_cn25": fmt_t(cbm["NL"]["2025"]),
        "be_ox_x": fmt_t(oxx["BE"]), "fr_ox_x": fmt_t(oxx["FR"]), "es_ox_x": fmt_t(oxx["ES"]),
        "ox_x_uv25": f'{x[OXIDE]["2025"]["uv"]:.1f}', "ox_m_uv25": f'{o["2025"]["uv"]:.1f}', "it_ox_share": pct(oxm["IT"] / o["2025"]["t"]),
        "fr_ox25": fmt_t(e["oxide_prod"]["2025"]["published"]["FR"]),
        "mp_lo": fmt_small(min(v["t"] for y, v in mp.items() if y != "2024")),
        "mp_hi": fmt_small(max(v["t"] for y, v in mp.items() if y != "2024")), "mp_uv19": f'{mp["2019"]["eur"] / (mp["2019"]["t"] * 1000):.0f}',
        "mp24": fmt_t(mp["2024"]["t"]), "mp24_base": fmt_t(mp["2024"]["base_t"]),
        "bal_ox": fmt_t(bal["oxide_t"]), "bal_sb": f'{round(bal["oxide_sb_t"], -2):,.0f}', "bal_metal": fmt_t(bal["net_metal_t"]), "bal_ratio": pct(bal["ratio"]),
        "baci_eu_ox": pct(r["trade_by_weight"]["oxide"]["markets"]["European Union"]["from_china"]),
        "baci_eu_tj": pct(r["trade_by_weight"]["unwrought"]["markets"]["European Union"]["from_world_leader"]),
        "sul_t25": fmt_t(sul["t"]), "sul_uv25": f'{sul["uv"]:.1f}', "scrap_art_t25": fmt_t(scrap_art),
        "us_ore_sb": fmt_t(us["sb_t"]), "us_ore_gross": fmt_t(us["gross_t"]),
        "lead_t": fmt_t(ls["t"]), "lead_lo": fmt_t(ls["low"]), "lead_hi": fmt_t(ls["high"]),
        "lead_grid_lo": fmt_t(ls["t"] * 0.01), "lead_grid_hi": fmt_t(ls["t"] * 0.03), "lead_hi_share": pct(ls["high"] / m["2025"]["t"]),
        "q_min": fmt_t(min(v["t"] for v in mq.values())), "q_max": fmt_t(max(v["t"] for v in mq.values())),
        "q_first": e["first_q"], "q_peak": e["peak"], "q_last": e["last_q"],
        "q_uv_first": f'{mq[e["first_q"]]["uv"]:.1f}', "q_uv_peak": f'{mq[e["peak"]]["uv"]:.1f}', "q_uv_last": f'{mq[e["last_q"]]["uv"]:.1f}',
        "q_cn_24q2": pct(mq["2024 Q2"]["cn"]), "q_uv_24q2": f'{mq["2024 Q2"]["uv"]:.1f}', "q_ox_cn_last": pct(oq[e["last_q"]]["cn"]),
        "q_campine_24": escape(ep["campine_2024_08"]["quote"], quote=False), "q_campine_prices": escape(ep["campine_prices_2025"]["quote"], quote=False),
        "q_campine_shift": escape(ep["campine_shift"]["quote"], quote=False), "q_campine_h126": escape(ep["campine_h1_2026"]["quote"], quote=False),
        "q_usgs_spot": escape(ep["usgs_spot"]["quote"], quote=False), "q_capacity": escape(par["world_mine_capacity_2025"]["quote"] + ".", quote=False),
        "cap_use": pct(w25 / cap), "w25": f"{w25:,}",
        "q_msa_finished": escape(par["finished_goods_2012"]["quote"], quote=False), "q_msa_batteries": escape(par["finished_goods_2012"]["quote_batteries"], quote=False),
        "q_msa_eolrr_def": escape(par["recycling"]["eolrr_definition"], quote=False), "om_eu22": fmt_t(om22),
    }


def fmt_small(t):
    """Tonnes below a few thousand, printed to the tonne."""
    return f"{t:,.0f}" if t >= 1 else f"{t:.1f}"


def deck(r):
    m24, ox, uw = r["mine"]["2024"], r["trade_by_weight"]["oxide"], r["trade_by_weight"]["unwrought"]
    return (f'Of the antimony mined in 2024, China and Russia each had {pct(m24["share"]["China"])} on USGS estimates. '
            f'China sold {pct(ox["leader_share"])} of the antimony oxide traded that year, by weight, and South Korea, Japan and India bought '
            f'{pct(min(ox["markets"][m]["from_china"] for m in ("South Korea", "Japan", "India")))} or more of theirs from China. '
            f'In unwrought metal China\'s share of exports fell from {pct(uw["china_share_by_year"][str(r["base_year"])])} in {r["base_year"]} to '
            f'{pct(uw["china_share_by_year"][str(r["trade_year"])])} in {r["trade_year"]}, when the EU bought {pct(uw["markets"]["European Union"]["from_world_leader"])} '
            f'of its unwrought-metal imports from outside the EU, by weight, from Tajikistan.')


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    results["europe"] = europe(results)
    m24, ox = results["mine"]["2024"], results["trade_by_weight"]["oxide"]
    data = {
        "title": "Antimony chain", "h1": TITLE, "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Flame retardant · munitions", "stage": "Refining (oxide)", "mechanism": "capability",
            "physics": ("Antimony is mined in China, Russia, Tajikistan and Myanmar, and China has imported ore from the other three for processing. "
                        "No source publishes refined output by country; in traded antimony oxide, the form used with flame retardants, China is the largest seller. "
                        "The EU converts imported metal into oxide and exports more oxide than it imports (Eurostat)"),
            "holder": "China",
            "share": (f'{pct(ox["leader_share"])} of antimony oxide exports by weight ({results["trade_year"]}, BACI); '
                      f'{pct(m24["share"]["China"])} of mine output (2024, USGS), level with Russia'),
            "control": "Export licences from 15 Sep 2024; ban in principle on the US suspended to 27 Jan 2027",
            # "estimate" until the source ledger carries the quoted rows; the basis note gives them
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote antimony_chain.json and antimony-chain.html: China %s of mine output (2024), %s of oxide trade, %s of unwrought trade (%d)"
          % (pct(m24["share"]["China"]), pct(ox["leader_share"]), pct(results["trade_by_weight"]["unwrought"]["china_share_by_year"][str(results["trade_year"])]),
             results["trade_year"]))


if __name__ == "__main__":
    build()
