"""Europe's own vanadium record for the vanadium study: tables read from data/, computed, checked.

Imported by record_vanadium.py; run on its own it only prints a summary. Reads only files in data/ (written by
pull_vanadium_tables.py from Eurostat downloads, or transcribed from saved documents). No network access.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
YEARS = [str(y) for y in range(2019, 2026)]
LAST = "2025"
CN = {"oxide": "28253000", "fev": "72029200", "slag_v": "26190095", "slag_old": "26190090", "slag_other": "26190097",
      "ores": "26159000", "vmetal": "81129291", "scrap": "81129221", "articles": "81129970", "vanadates": "28419030",
      "carbides": "28499050", "nitrides": "28500020", "residues": "26209995", "pig_iron": "72015010"}
TOT = "Extra-EU total"
HIDDEN = "Not specified (commercial or military reasons)"
TOOL = ["72241010", "72249002", "72253010", "72254012", "72269120", "72283020", "72284010", "72285020", "72286020"]
HSS = ["722620", "722710", "722810"]
STEEL_HEADINGS = [str(h) for h in range(7206, 7230)] + [str(h) for h in range(7301, 7307)]


def stop(msg):
    raise SystemExit("vanadium page text no longer matches the data: " + msg)


def read_csv(name):
    path = DATA / name
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def table(rows, key, part):
    out = defaultdict(dict)
    for r in rows:
        out[(r[key], r["year"])][r[part]] = (int(r["kg"]), int(r["eur"]))
    return out


def share(d, name, i=0):
    tot = d.get(TOT, (0, 0))[i]
    return d.get(name, (0, 0))[i] / tot if tot else 0.0


def ranked(d, i=0):
    return sorted(((o, v) for o, v in d.items() if o != TOT), key=lambda x: -x[1][i])


def evaluate(mine_2024, baci_eu_oxide, baci_eu_fev):
    imp = table(read_csv("eu_imports_by_origin.csv"), "cn8", "origin")
    exp = table(read_csv("eu_exports_by_destination.csv"), "cn8", "destination")
    mem = defaultdict(lambda: defaultdict(dict))
    for r in read_csv("eu_imports_by_member_state.csv"):
        mem[(r["cn8"], r["year"])][r["importer"]][r["origin"]] = (int(r["kg"]), int(r["eur"]))
    # the published extra-EU total must equal the sum of the named origins
    for (cn8, y), d in imp.items():
        named = sum(v[0] for o, v in d.items() if o != TOT)
        # Eurostat's partner QV ("not specified") can hold intra-EU as well as extra-EU trade
        slack = d.get("Not specified", (0, 0))[0]
        if TOT in d and not (-max(2000, 0.001 * d[TOT][0]) <= named - d[TOT][0] <= slack + max(2000, 0.001 * d[TOT][0])):
            stop(f"Eurostat origins of {cn8} in {y} do not add to the extra-EU total")

    def line(key, y):
        d = imp.get((CN[key], y), {})
        e = exp.get((CN[key], y), {})
        kg, eur = d.get(TOT, (0, 0))
        return {"kg": kg, "eur": eur, "eur_per_kg": eur / kg if kg else None, "exp_kg": e.get(TOT, (0, 0))[0],
                "exp_eur": e.get(TOT, (0, 0))[1], "origins": ranked(d), "d": d}

    lines = {k: {y: line(k, y) for y in YEARS} for k in CN}

    # oxide and ferrovanadium series
    ox, fv = lines["oxide"], lines["fev"]
    oxide = {y: {"t": ox[y]["kg"] / 1000, "meur": ox[y]["eur"] / 1e6, "eur_kg": ox[y]["eur_per_kg"],
                 "ru_mass": share(ox[y]["d"], "Russia"), "ru_value": share(ox[y]["d"], "Russia", 1),
                 "cn_mass": share(ox[y]["d"], "China"), "hidden_mass": share(ox[y]["d"], HIDDEN),
                 "br_mass": share(ox[y]["d"], "Brazil"), "za_mass": share(ox[y]["d"], "South Africa"),
                 "cz_ru_t": mem[(CN["oxide"], y)].get("Czechia", {}).get("Russia", (0, 0))[0] / 1000,
                 "cz_ext_t": mem[(CN["oxide"], y)].get("Czechia", {}).get(TOT, (0, 0))[0] / 1000,
                 "nl_ext_t": mem[(CN["oxide"], y)].get("Netherlands", {}).get(TOT, (0, 0))[0] / 1000} for y in YEARS}
    ru_importers = {y: sorted(m for m, o in mem[(CN["oxide"], y)].items() if o.get("Russia", (0, 0))[0] > 50_000) for y in YEARS}
    fev = {y: {"t": fv[y]["kg"] / 1000, "meur": fv[y]["eur"] / 1e6, "eur_kg": fv[y]["eur_per_kg"], "exp_t": fv[y]["exp_kg"] / 1000,
               "exp_meur": fv[y]["exp_eur"] / 1e6, "za": share(fv[y]["d"], "South Africa"), "kr": share(fv[y]["d"], "South Korea"),
               "cn": share(fv[y]["d"], "China"), "ru": share(fv[y]["d"], "Russia"), "hidden": share(fv[y]["d"], HIDDEN),
               "nl_ext_t": mem[(CN["fev"], y)].get("Netherlands", {}).get(TOT, (0, 0))[0] / 1000} for y in YEARS}
    slag = {"v": {y: {"t": lines["slag_v"][y]["kg"] / 1000, "meur": lines["slag_v"][y]["eur"] / 1e6,
                      "ru": share(lines["slag_v"][y]["d"], "Russia"),
                      "de_ru_t": mem[(CN["slag_v"], y)].get("Germany", {}).get("Russia", (0, 0))[0] / 1000} for y in ("2023", "2024", "2025")},
            "austria_ru_t": {y: mem[(CN["slag_old"], y)].get("Austria", {}).get("Russia", (0, 0))[0] / 1000 for y in ("2019", "2020", "2021", "2022")},
            "old_t": {y: lines["slag_old"][y]["kg"] / 1000 for y in ("2019", "2020", "2021", "2022")}}

    # PRODCOM
    pc = load("prodcom.json")["products"]
    prodcom = {}
    for code in ("24101265", "20121960"):
        p = pc.get(code, {"label": "", "years": {}})
        prodcom[code] = {"label": p["label"], "years": {y: {"q_t": (v["eu27"] or {}).get("quantity", 0) / 1000 if v["eu27"] and v["eu27"]["quantity"] is not None else None,
                                                           "flag": (v["eu27"] or {}).get("quantity_flag"), "base_t": ((v["eu27"] or {}).get("quantity_rounding_base") or 0) / 1000,
                                                           "conf": v["members_confidential"], "pub": [(m["name"], m["quantity"] / 1000) for m in v["members_published"]]}
                                                   for y, v in sorted(p["years"].items())}}

    # content of 2025 imports (Modelled)
    cf = load("content_factors.json")
    steps = {s["step"]: s for s in cf["steps"]}
    p5, t3 = steps["Vanadium pentoxide, V2O5, to vanadium"]["value"], steps["Vanadium trioxide, V2O3, to vanadium"]["value"]
    flo, fhi = cf["fev_scenarios"]["low"], cf["fev_scenarios"]["high"]
    slo, shi = steps["Vanadium slag"]["low"], steps["Vanadium slag"]["high"]

    def content(y):
        o, f = lines["oxide"][y], lines["fev"][y]
        ox_kg = o["kg"]
        ru_ox = o["d"].get("Russia", (0, 0))[0]
        # unit-value grade signal for ferrovanadium, origins with at least 5% of the mass
        main = [(n, v) for n, v in f["origins"] if v[0] >= 0.05 * f["kg"] and n != HIDDEN]
        uv = {n: v[1] / v[0] for n, v in main}
        top = max(uv.values())
        grade = {n: min(fhi, max(flo, fhi * u / top)) for n, u in uv.items()}
        rest_kg = f["kg"] - sum(v[0] for _, v in main)
        fev_signal = sum(v[0] * grade[n] for n, v in main) + rest_kg * (flo + fhi) / 2
        vm = lines["vmetal"][y]["kg"]
        sl = lines["slag_v"][y]["kg"] if y >= "2023" else 0
        low = ox_kg * p5 + f["kg"] * flo + vm + sl * slo
        high = ox_kg * t3 + f["kg"] * fhi + vm + sl * shi
        ru_slag = lines["slag_v"][y]["d"].get("Russia", (0, 0))[0] if y >= "2023" else 0
        ru_high = (ru_ox * t3 + ru_slag * shi) / (ox_kg * t3 + f["kg"] * flo + vm + sl * shi) if ox_kg else 0
        # lowest Russian share: every Russian tonne (oxide as pentoxide, slag at 9%) at its lowest content, everything else at its highest
        ru_low = (ru_ox * p5 + ru_slag * slo) / (ru_ox * p5 + ru_slag * slo + (ox_kg - ru_ox) * t3 + f["kg"] * fhi + vm + (sl - ru_slag) * shi) if ox_kg else 0
        return {"oxide_t": [ox_kg * p5 / 1000, ox_kg * t3 / 1000], "fev_t": [f["kg"] * flo / 1000, f["kg"] * fhi / 1000],
                "fev_signal_t": fev_signal / 1000, "fev_grades": {n: {"eur_kg": uv[n], "grade": grade[n], "kg": dict(main)[n][0]} for n in uv},
                "vmetal_t": vm / 1000, "slag_t": [sl * slo / 1000, sl * shi / 1000], "total_t": [low / 1000, high / 1000],
                "russia_share": [ru_low, ru_high], "russia_slag_t": [ru_slag * slo / 1000, ru_slag * shi / 1000], "china_t": [(o["d"].get("China", (0, 0))[0] * p5 + f["d"].get("China", (0, 0))[0] * flo) / 1000,
                                                                                 (o["d"].get("China", (0, 0))[0] * t3 + f["d"].get("China", (0, 0))[0] * fhi) / 1000],
                "exp_fev_t": [f["exp_kg"] * flo / 1000, f["exp_kg"] * fhi / 1000]}

    contained = {y: content(y) for y in ("2019", "2023", "2024", LAST)}

    # vanadium inside goods (Modelled)
    goods_rows = read_csv("eu_goods_imports.csv")
    goods = None
    if goods_rows:
        g = defaultdict(lambda: defaultdict(lambda: [0, 0]))
        for r in goods_rows:
            g[(r["code"], r["year"])][r["origin"]] = [int(r["kg"]), int(r["eur"])]

        def mass(code, y, origin=TOT):
            return g.get((code, y), {}).get(origin, [0, 0])[0]
        st = next(x for x in cf["goods"] if x["key"] == "steel")["inputs"]
        f_c = st["consumption_t"] * st["steel_share"] / st["crude_steel_t"]
        f_lo = min(st["consumption_alt_t"] * st["steel_share"], st["consumption_t"] * st["steel_share"]) / st["crude_steel_t"]
        f_hi = max(st["consumption_t"] * st["steel_share_alt"], st["consumption_t"] * st["steel_share"]) / st["crude_steel_t"]
        tool = next(x for x in cf["goods"] if x["key"] == "tool")
        hss = next(x for x in cf["goods"] if x["key"] == "hss")
        ti = next(x for x in cf["goods"] if x["key"] == "titanium")
        y = LAST
        tool_kg = sum(mass(c, y) for c in TOOL)
        hss_kg = sum(mass(c, y) for c in HSS)
        steel_all = sum(mass(h, y) for h in STEEL_HEADINGS)
        steel_kg = steel_all - tool_kg - hss_kg
        steel_cn = sum(mass(h, y, "China") for h in STEEL_HEADINGS) - sum(mass(c, y, "China") for c in TOOL + HSS)
        steel_ru = sum(mass(h, y, "Russia") for h in STEEL_HEADINGS)
        missing = [h for h in STEEL_HEADINGS if (h, y) not in g]
        ti_kg = mass("810890", y)
        none = {x["key"]: {"label": x["label"], "codes": x["codes"], "why": x["why"]} for x in cf["no_factor"]}
        none["catalysts"]["t"] = mass("381519", y) / 1000
        none["titanium_unwrought"]["t"] = mass("810820", y) / 1000
        none["flow_batteries"]["t"] = mass("850780", y) / 1000
        goods = {"year": y, "missing_headings": missing,
                 "steel": {"t": steel_kg / 1000, "factor_kg_t": [f_lo * 1000, f_c * 1000, f_hi * 1000], "v_t": [steel_kg * f_lo / 1000, steel_kg * f_c / 1000, steel_kg * f_hi / 1000],
                           "china_t": steel_cn / 1000, "china_share": steel_cn / steel_kg if steel_kg else 0, "russia_t": steel_ru / 1000},
                 "tool": {"t": tool_kg / 1000, "v_t": [tool_kg * tool["low"] / 1000, tool_kg * tool["central"] / 1000, tool_kg * tool["high"] / 1000]},
                 "hss": {"t": hss_kg / 1000, "v_t": [hss_kg * hss["low"] / 1000, hss_kg * hss["central"] / 1000, hss_kg * hss["high"] / 1000]},
                 "titanium": {"t": ti_kg / 1000, "v_upper_t": ti_kg * ti["upper"] / 1000},
                 "no_factor": none}
        goods["total_v_t"] = [goods["steel"]["v_t"][i] + goods["tool"]["v_t"][i] + goods["hss"]["v_t"][i] for i in range(3)]
        # one-at-a-time: the steel factor moves alone, then the tool/HSS grades move alone
        goods["oat"] = {"steel_factor": [goods["steel"]["v_t"][0] + goods["tool"]["v_t"][1] + goods["hss"]["v_t"][1],
                                         goods["steel"]["v_t"][2] + goods["tool"]["v_t"][1] + goods["hss"]["v_t"][1]],
                        "tool_hss_grades": [goods["steel"]["v_t"][1] + goods["tool"]["v_t"][0] + goods["hss"]["v_t"][0],
                                            goods["steel"]["v_t"][1] + goods["tool"]["v_t"][2] + goods["hss"]["v_t"][2]]}

    # monthly: Czechia's oxide imports from Russia
    monthly = defaultdict(int)
    months_seen = set()
    for r in read_csv("eu_imports_monthly.csv"):
        if r["cn8"] == CN["oxide"]:
            months_seen.add(r["month"])
            if r["importer"] == "Czechia" and r["origin"] == "Russia":
                monthly[r["month"]] = int(r["kg"])
    cz_monthly = None
    if months_seen:
        allm = sorted(months_seen)
        zero_2023 = [m for m in allm if m.startswith("2023") and monthly.get(m, 0) == 0]
        last_m = allm[-1]
        ytd = [m for m in allm if m.startswith(last_m[:4])]
        prev = [f"{int(last_m[:4]) - 1}{m[4:]}" for m in ytd]
        cz_monthly = {"series": {m: monthly.get(m, 0) / 1000 for m in allm}, "zero_2023": zero_2023, "last_month": last_m,
                      "ytd_t": sum(monthly.get(m, 0) for m in ytd) / 1000, "prev_ytd_t": sum(monthly.get(m, 0) for m in prev) / 1000, "n_ytd": len(ytd)}

    # Czech plant: oxide in (Eurostat) against ferrovanadium out (company)
    rec = load("company_records.json")
    czv = {r["year"]: r for r in rec["czech_vanadium"]["output"]}

    # sourcing links and three layers
    links = load("sourcing_links.json")
    L = links["links"]

    def count(stage):
        s = [l for l in L if l["stage"] == stage and l["europe"]]
        named = [l for l in s if l["seller"] not in ("none named", "not named") and not l["seller"].startswith("none named")
                 and l["relation"] not in ("origin not stated", "customers not named")]
        return {"links": len(s), "named": len(named), "russia": sum(1 for l in s if l["russia"]), "china": sum(1 for l in s if l["china"]),
                "classes": sorted({l["class"] for l in s})}
    lay3 = {st: count(st) for st in ("slag, ore and residues", "vanadium oxide", "ferrovanadium", "other vanadium products")}
    ref = load("eu_reference.json")
    r = ref["rmis"]
    o25, f25 = lines["oxide"][LAST], lines["fev"][LAST]
    three = [
        {"stage": "Slag, ore and residues", "line": "CN 2619 00 95 (from 2023); 2615 90 00",
         "layer1": {"text": f"China {mine_2024['China']:.0%}, Russia {mine_2024['Russia']:.0%} of mine and slag output, tonnes of vanadium content, 2024", "class": "official statistic (estimate)", "source": "USGS 2026"},
         "layer2": {"text": f"{slag['v']['2024']['t']:,.0f} t in 2024, {slag['v']['2024']['ru']:.0%} from Russia, all declared in Germany; under one tonne in 2025", "class": "official statistic"},
         "layer3": lay3["slag, ore and residues"]},
        {"stage": "Vanadium oxide", "line": "CN 2825 30 00",
         "layer1": {"text": f"China {r['refined_shares']['China']:.0%}, South Africa {r['refined_shares']['South Africa']:.0%}, EU {r['refined_shares']['EU']:.0%}, Russia {r['refined_shares']['Russia']:.0%} of refined vanadium (year not given); oxide output by country not published", "class": "official database (JRC)", "source": "RMIS"},
         "layer2": {"text": f"Russia {oxide[LAST]['ru_mass']:.0%} by mass, {oxide[LAST]['ru_value']:.0%} by value; China {oxide[LAST]['cn_mass']:.0%}; {LAST}", "class": "official statistic"},
         "layer3": lay3["vanadium oxide"]},
        {"stage": "Ferrovanadium", "line": "CN 7202 92 00",
         "layer1": {"text": f"China {r['fev_shares']['China']:.0%}, EU {r['fev_shares']['EU']:.0%}, Russia {r['fev_shares']['Russia']:.0%} of output, gross weight, 2020 (the year matches the JRC's own totals; the shares carry none)", "class": "official database (JRC)", "source": "RMIS"},
         "layer2": {"text": f"South Africa {fev[LAST]['za']:.0%}, South Korea {fev[LAST]['kr']:.0%}, China {fev[LAST]['cn']:.0%} by mass, {LAST}; the EU exported {fev[LAST]['exp_t']:,.0f} t against {fev[LAST]['t']:,.0f} t imported", "class": "official statistic"},
         "layer3": lay3["ferrovanadium"]},
    ]

    # cross-check with the EU reference sources
    sc = ref["scrreen2"]
    xcheck = {"oxide_2019_t": [sc["oxide_2019"]["imports_t"], oxide["2019"]["t"]], "oxide_2021_t": [sc["oxide_imports_2021_t"], oxide["2021"]["t"]],
              "fev_2021_t": [sc["fev_imports_2021_t"], fev["2021"]["t"]], "oxide_2021_ru": [0.70, oxide["2021"]["ru_mass"], oxide["2021"]["hidden_mass"]],
              "rmis_fev_imports_2025_meur": [r["trade_2025_meur"]["fev_imports"], fev[LAST]["meur"]],
              "rmis_oxide_imports_2025_meur": [r["trade_2025_meur"]["oxide_imports"], oxide[LAST]["meur"]],
              "rmis_fev_2020_t": [r["eu_fev_2020_t"]["EU"], prodcom["24101265"]["years"]["2020"]["q_t"]],
              "consumption_t": [sc["eu_total_consumption"]["value_t"], contained["2019"]["total_t"]],
              "baci_oxide_2024": baci_eu_oxide, "baci_fev_2024": baci_eu_fev, "comext_oxide_2024_t": oxide["2024"]["t"], "comext_oxide_2024_ru": oxide["2024"]["ru_mass"],
              "comext_fev_2024_t": fev["2024"]["t"]}

    E = {"lines": {k: {y: {kk: vv for kk, vv in v.items() if kk != "d"} for y, v in lines[k].items()} for k in lines},
         "oxide": oxide, "oxide_russia_importers": ru_importers, "fev": fev, "slag": slag, "prodcom": prodcom, "contained": contained,
         "goods": goods, "cz_monthly": cz_monthly, "czv_output": czv, "three_layers": three, "links_total": len(L),
         "links_europe": sum(1 for l in L if l["europe"]), "xcheck": xcheck}
    checks(E)
    return E


def checks(E):
    ox, fv, sl, c = E["oxide"], E["fev"], E["slag"], E["contained"][LAST]
    tests = [
        (0.65 < ox[LAST]["ru_mass"] < 0.75, "Russia's share of EU oxide imports by mass is no longer about 70%"),
        (ox[LAST]["ru_value"] < ox[LAST]["ru_mass"], "Russian oxide is no longer cheaper per kilogram than the EU average"),
        (all(ox[y]["ru_mass"] > 0.55 for y in YEARS), "Russia's oxide share fell below 55% in some year"),
        (all(E["oxide_russia_importers"][y] == ["Czechia"] for y in YEARS), "Russian oxide is now declared in a member state other than Czechia"),
        (abs(ox[LAST]["cz_ru_t"] - ox[LAST]["cz_ext_t"]) < 1, "Czechia's extra-EU oxide imports are no longer all from Russia"),
        (ox["2021"]["hidden_mass"] > 0.25, "the 2021 oxide imports of undisclosed origin are no longer above a quarter"),
        (fv[LAST]["exp_t"] > fv[LAST]["t"] and fv["2023"]["exp_t"] < fv["2023"]["t"] and fv["2024"]["exp_t"] < fv["2024"]["t"],
         "the EU's ferrovanadium trade no longer turned from net imports in 2023-2024 to net exports in 2025"),
        ([o for o, _ in E["lines"]["fev"][LAST]["origins"][:3]] == ["South Africa", "South Korea", "China"], "the three leading ferrovanadium origins have changed"),
        (fv[LAST]["nl_ext_t"] / fv[LAST]["t"] > 0.85, "the Netherlands no longer declares most extra-EU ferrovanadium"),
        (all(fv[y]["ru"] < 0.01 for y in YEARS), "Russia now supplies ferrovanadium to the EU"),
        (sl["v"]["2024"]["ru"] > 0.99 and sl["v"]["2025"]["t"] < 1 and sl["v"]["2023"]["t"] < 1 and abs(sl["v"]["2024"]["de_ru_t"] - sl["v"]["2024"]["t"]) < 15,
         "the vanadium-slag line no longer shows one Russian year declared in Germany"),
        (sl["austria_ru_t"]["2019"] > 40000 and sl["austria_ru_t"]["2022"] < 10000, "Austria's Russian slag series has changed"),
        (0.45 < c["russia_share"][0] and c["russia_share"][1] < 0.60, "Russia's share of the vanadium in EU imports left the 45% to 60% band"),
        (E["prodcom"]["24101265"]["years"][LAST]["q_t"] > E["fev"][LAST]["t"], "EU ferrovanadium output is no longer above imports"),
    ]
    if E["cz_monthly"]:
        z = E["cz_monthly"]["zero_2023"]
        tests.append((z == ["2023-05", "2023-06", "2023-07", "2023-08"], "Czechia's months without Russian oxide in 2023 are no longer May to August"))
        tests.append((E["cz_monthly"]["ytd_t"] > E["cz_monthly"]["prev_ytd_t"], "Czech imports of Russian oxide in 2026 are no longer above the same months of 2025"))
    if E["goods"]:
        g = E["goods"]
        tests.append((not g["missing_headings"], "steel headings missing from the goods file: " + ", ".join(g["missing_headings"])))
    for ok, msg in tests:
        if not ok:
            stop(msg)


if __name__ == "__main__":
    print("europe_tables: imported by record_vanadium.py")
