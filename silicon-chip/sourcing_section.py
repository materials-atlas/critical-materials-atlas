"""The sourcing section of the silicon-to-chip page: from concentration to documented sourcing.

Imported by record_semiconductor.py; it does nothing when run on its own. Reads only files of this study:
  data/sourcing_links.json        documented firm-to-firm links (buyer, seller, product, period, class, source)
  data/sourcing_evidence.json     trade-remedy texts, producers' specifications, technical reports
  data/silicon_trade_monthly.json EU-27 and member-state imports of silicon by origin, month and customs procedure
  data/mirror_exports.json        exports of silicon from Norway and Brazil by destination
  data/code_resolution.json       the finest public split of each customs line in five schedules
evaluate() computes the figures and stops (SystemExit, plain message) when a sentence of the page would no
longer match them; page_values() returns the names the template fills.
"""
from __future__ import annotations

from html import escape
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LINKS = os.path.join(HERE, "data", "sourcing_links.json")
EVIDENCE = os.path.join(HERE, "data", "sourcing_evidence.json")
TRADE_M = os.path.join(HERE, "data", "silicon_trade_monthly.json")
MIRROR = os.path.join(HERE, "data", "mirror_exports.json")
CODES = os.path.join(HERE, "data", "code_resolution.json")

SI, POLY = "28046900", "28046100"
EU27 = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
NAMES = {"NO": "Norway", "CN": "China", "BR": "Brazil", "AO": "Angola", "AU": "Australia", "IS": "Iceland", "MY": "Malaysia",
         "KZ": "Kazakhstan", "BA": "Bosnia and Herzegovina", "RU": "Russia", "US": "United States", "JP": "Japan",
         "GB": "United Kingdom", "ZA": "South Africa", "LA": "Laos", "TH": "Thailand", "IN": "India", "KR": "South Korea",
         "TW": "Taiwan", "CA": "Canada", "CH": "Switzerland", "DE": "Germany", "NL": "Netherlands", "IT": "Italy", "ES": "Spain",
         "FR": "France", "BE": "Belgium", "SE": "Sweden", "FI": "Finland", "PL": "Poland", "HR": "Croatia", "SI": "Slovenia",
         "AT": "Austria", "DK": "Denmark", "LU": "Luxembourg", "CZ": "Czechia", "HU": "Hungary", "RO": "Romania", "GR": "Greece",
         "PT": "Portugal", "SK": "Slovakia", "BG": "Bulgaria", "IE": "Ireland", "EE": "Estonia", "LV": "Latvia", "LT": "Lithuania",
         "MX": "Mexico", "SG": "Singapore", "QA": "Qatar", "AE": "United Arab Emirates", "TR": "Türkiye", "VN": "Vietnam", "UA": "Ukraine", "EG": "Egypt"}
BRAZIL_EU = {"Alemanha": "DE", "Países Baixos (Holanda)": "NL", "Polônia": "PL", "Itália": "IT", "Bélgica": "BE", "Espanha": "ES",
             "Luxemburgo": "LU", "Croácia": "HR", "França": "FR", "Eslovênia": "SI", "Romênia": "RO", "Suécia": "SE",
             "Eslováquia": "SK", "Irlanda": "IE", "Dinamarca": "DK", "Portugal": "PT", "Áustria": "AT", "Finlândia": "FI",
             "Grécia": "GR", "Hungria": "HU", "Tcheca, República": "CZ", "Bulgária": "BG", "Estônia": "EE", "Letônia": "LV",
             "Lituânia": "LT", "Malta": "MT", "Chipre": "CY"}
BRAZIL_NAMES = {"Estados Unidos": "United States", "Reino Unido": "United Kingdom", "Japão": "Japan", "Canadá": "Canada",
                "Malásia": "Malaysia", "Tailândia": "Thailand", "China": "China", "Emirados Árabes Unidos": "United Arab Emirates",
                "Coreia do Sul": "South Korea", "Argentina": "Argentina"}
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
NAVY, TEAL, AMBER, GREY, TEXT = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"
NAMED = ("purchase", "supply contract", "internal supply", "ownership", "origin statement")


def name(code):
    return NAMES.get(code, code)


def load():
    out = []
    for path in (LINKS, EVIDENCE, TRADE_M, MIRROR, CODES):
        with open(path, encoding="utf-8") as f:
            out.append(json.load(f))
    return tuple(out)


def stop(msg):
    raise SystemExit("silicon page, sourcing section: " + msg)


def t(kg, digits=None):
    v = kg / 1000
    if digits is None:
        digits = 0 if abs(v) >= 100 else 1
    return f"{v:,.{digits}f}"


def pc(x, digits=1):
    return f"{100 * x:.{digits}f}%"


def share(a, b):
    return a / b if b else 0.0


def listing(pairs):
    """'the Netherlands (28,368 t), Italy (20,407 t) and Spain (5,264 t)'."""
    parts = [f"{'the ' if k == 'NL' else ''}{name(k)} ({v} t)" for k, v in pairs]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def month_label(m):
    return f"{MONTH_NAMES[int(m[5:7]) - 1]} {m[:4]}"


# ---------------------------------------------------------------- evaluation
def evaluate(links, ev, tm, mirror, codes, eu_trade, usgs_cn_share):
    S = {"links": links, "ev": ev, "codes": codes}
    months = tm["months"]
    if tm["months_missing"]:
        stop("the monthly trade table has missing months: " + ", ".join(tm["months_missing"][:6]))
    n = len(months)
    rep = tm["importers_reporting_imports"]
    # The last month is kept only if as many importers report as in a usual month.
    usual = sorted(rep[m] for m in months[-13:-1])[len(months[-13:-1]) // 2]
    last = n - 1
    while last > 0 and rep.get(months[last], 0) < usual - 2:
        last -= 1
    S["months"], S["last_month"] = months, months[last]
    # Arrivals from other member states are published later than imports from outside the EU.
    arr = tm["importers_reporting_arrivals"]
    usual_a = sorted(arr.get(m, 0) for m in months[-13:-1])[len(months[-13:-1]) // 2]
    last_a = last
    while last_a > 0 and arr.get(months[last_a], 0) < usual_a - 2:
        last_a -= 1
    S["last_arrival_month"] = months[last_a]
    S["first_month"] = months[0]
    years = sorted({m[:4] for m in months[:last + 1]})
    full_years = [y for y in years if all(f"{y}-{k:02d}" in months[:last + 1] for k in range(1, 13))]
    ytd_year = years[-1] if years[-1] not in full_years else None
    S["full_years"], S["ytd_year"] = full_years, ytd_year
    S["ytd_label"] = (f"January to {MONTH_NAMES[int(months[last][5:7]) - 1]} {ytd_year}" if ytd_year else "")

    def ysum(arr, year):
        return sum(v for i, (m, v) in enumerate(zip(months, arr)) if m.startswith(year) and i <= last)

    zero = [0] * n
    periods = full_years + ([ytd_year] if ytd_year else [])

    def line_tables(code):
        L = tm["lines"][code]
        eu = {}
        for y in periods:
            row = {"total_kg": 0, "total_eur": 0, "by_origin": {}, "ip_kg": 0}
            for o, procs in L["eu"].items():
                kg = sum(ysum(p["kg"], y) for p in procs.values())
                eur = sum(ysum(p["eur"], y) for p in procs.values())
                ip = ysum(procs.get("inward_processing", {"kg": zero})["kg"], y)
                if kg or eur:
                    row["by_origin"][o] = {"kg": kg, "eur": eur, "ip_kg": ip}
                row["total_kg"] += kg
                row["total_eur"] += eur
                row["ip_kg"] += ip
            eu[y] = row
        members = {}
        for imp, origins in L["members"].items():
            members[imp] = {}
            for y in periods:
                row = {"total_kg": 0, "by_origin": {}}
                for o, e in origins.items():
                    kg = ysum(e["kg"], y)
                    ip = ysum(e.get("inward_processing_kg", zero), y)
                    if kg:
                        row["by_origin"][o] = {"kg": kg, "ip_kg": ip}
                    row["total_kg"] += kg
                members[imp][y] = row
        def asum(arr_, year):
            return sum(v for i, (m, v) in enumerate(zip(months, arr_)) if m.startswith(year) and i <= last_a)
        intra = {imp: {y: {src: asum(kg, y) for src, kg in arr_.items() if asum(kg, y)} for y in periods}
                 for imp, arr_ in L["intra_arrivals"].items()}
        return eu, members, intra

    S["si_eu"], S["si_members"], S["si_intra"] = line_tables(SI)
    S["poly_eu"], S["poly_members"], _ = line_tables(POLY)
    S["periods"] = periods
    ly = full_years[-1]                       # last full year
    S["ly"] = ly
    eu_ly = S["si_eu"][ly]
    # Cross-check against the annual table of the page (dissemination database).
    ref = eu_trade["annual"][SI].get(ly, {}).get("imports", {}).get("kg")
    if ref and abs(eu_ly["total_kg"] - ref) / ref > 0.01:
        stop(f"the monthly files give {eu_ly['total_kg']} kg of silicon-metal imports in {ly} and the annual table {ref} kg")
    S["si_ref_gap"] = (eu_ly["total_kg"] - ref) / ref if ref else None
    # The monthly files and the annual table are two readings of one record. Before the last full year they must agree
    # to the kilogram; in the last full year the gap must be the revision recorded in sourcing_evidence.json.
    for y in full_years[:-1]:
        a = eu_trade["annual"][SI].get(y, {}).get("imports", {}).get("kg")
        if a is not None and a != S["si_eu"][y]["total_kg"]:
            stop(f"the monthly files give {S['si_eu'][y]['total_kg']} kg of silicon-metal imports in {y} and the annual table {a} kg")
    rev = ev["figures"]["comext_revision_2025"]
    S["si_ref_gap_kg"] = eu_ly["total_kg"] - ref if ref else 0
    if ly != "2025" or sum(rev["kg_by_origin"].values()) != rev["kg_total"] or rev["kg_total"] != S["si_ref_gap_kg"]:
        stop(f"the gap between the monthly files and the annual table for {ly} ({S['si_ref_gap_kg']} kg) is not the revision recorded "
             "in sourcing_evidence.json (comext_revision_2025)")
    part = eu_trade["annual"][SI][ly]["imports"]["by_partner"]
    for o, kg in rev["kg_by_origin"].items():
        if o in part and eu_ly["by_origin"][o]["kg"] - part[o]["kg"] != kg:
            stop(f"the recorded revision for {o} no longer matches the two readings")
    S["revision"] = rev
    de = S["si_members"]["DE"]
    S["de"] = de

    def osh(row, o):
        return share(row["by_origin"].get(o, {"kg": 0})["kg"], row["total_kg"])

    S["osh"] = osh
    # Monthly series for the charts
    Ls = tm["lines"][SI]

    def mser(origins_dict, o):
        e = origins_dict.get(o)
        return e["kg"][:last + 1] if e else zero[:last + 1]
    de_o = Ls["members"]["DE"]
    de_tot = [sum(e["kg"][i] for e in de_o.values()) for i in range(last + 1)]
    S["de_monthly"] = {"NO": mser(de_o, "NO"), "CN": mser(de_o, "CN"), "BR": mser(de_o, "BR"), "total": de_tot}
    eu_cn = Ls["eu"].get("CN", {})
    S["eu_cn_monthly"] = {
        "normal": [sum(p["kg"][i] for k, p in eu_cn.items() if k != "inward_processing") for i in range(last + 1)],
        "ip": [eu_cn.get("inward_processing", {"kg": zero})["kg"][i] for i in range(last + 1)],
    }
    # Who receives the China-origin metal
    S["cn_by_member"] = {y: sorted(((imp, S["si_members"][imp][y]["by_origin"].get("CN", {"kg": 0})["kg"]) for imp in S["si_members"]),
                                    key=lambda x: -x[1]) for y in periods}
    S["de_cn_peak"] = max(((y, de[y]["by_origin"].get("CN", {"kg": 0})["kg"]) for y in full_years), key=lambda x: x[1])
    S["de_cn_end_2022_kg"] = sum(v for m, v in zip(months, mser(de_o, "CN")) if m in ("2022-11", "2022-12"))
    de_cn_ip = de_o.get("CN", {}).get("inward_processing_kg", zero)[:last + 1]
    ip_months = [m for m, v in zip(months, de_cn_ip) if v]
    S["de_cn_last_ip_month"] = ip_months[-1] if ip_months else None
    S["de_cn_low"] = min(((y, de[y]["by_origin"].get("CN", {"kg": 0})["kg"]) for y in full_years), key=lambda x: x[1])
    # The Commission's investigation period, July 2020 to June 2021, from the monthly files
    rip = [i for i, m in enumerate(months) if "2020-07" <= m <= "2021-06"]
    cn_eu = Ls["eu"].get("CN", {})
    S["rip"] = {
        "cn_kg": sum(sum(p["kg"][i] for i in rip) for p in cn_eu.values()),
        "cn_ip_kg": sum(cn_eu.get("inward_processing", {"kg": zero})["kg"][i] for i in rip),
        "cn_other_kg": sum(sum(p["kg"][i] for i in rip) for k, p in cn_eu.items() if k != "inward_processing"),
        "no_kg": sum(sum(p["kg"][i] for i in rip) for p in Ls["eu"].get("NO", {}).values()),
        "de_cn_ip_kg": sum(de_o.get("CN", {}).get("inward_processing_kg", zero)[i] for i in rip),
        "ip_cn_by_member": {imp: sum(d["CN"].get("inward_processing_kg", zero)[i] for i in rip)
                            for imp, d in Ls["members"].items() if "CN" in d and sum(d["CN"].get("inward_processing_kg", zero)[i] for i in rip)},
    }
    # Mirror: Norway and Brazil
    no = mirror["norway"]["lines"][SI]
    nm = no["months"]

    def nsum(arr, year, to=None):
        return sum(v for m, v in zip(nm, arr) if m.startswith(year) and (to is None or m <= to))
    S["norway"] = {}
    for y in periods:
        cap = months[last] if y == ytd_year else None
        dest = {d: nsum(e["kg"], y, cap) for d, e in no["by_destination"].items()}
        tot = sum(dest.values())
        S["norway"][y] = {"total_kg": tot, "de_kg": dest.get("DE", 0), "nl_kg": dest.get("NL", 0),
                          "eu_kg": sum(v for d, v in dest.items() if d in EU27), "by_destination": {d: v for d, v in dest.items() if v}}
    br = mirror["brazil"]["lines"][SI]
    bm = br["months"]
    S["brazil"] = {}
    for y in periods:
        cap = months[last] if y == ytd_year else None
        dest = {d: sum(v for m, v in zip(bm, e["kg"]) if m.startswith(y) and (cap is None or m <= cap)) for d, e in br["by_destination"].items()}
        tot = sum(dest.values())
        S["brazil"][y] = {"total_kg": tot, "de_kg": dest.get("Alemanha", 0), "eu_kg": sum(v for d, v in dest.items() if d in BRAZIL_EU),
                          "us_kg": dest.get("Estados Unidos", 0), "gb_kg": dest.get("Reino Unido", 0)}
    # Links
    L = links["links"]
    by_id = {l["id"]: l for l in L}
    S["by_id"] = by_id
    for l in L:
        if l["source"] not in links["sources"]:
            stop("a link cites a source that is not in sourcing_links.json: " + l["id"])
        base = l["class"].split(" (")[0]
        if base not in links["definitions"]["classes"]:
            stop("a link has a class that is not defined: " + l["id"])
        if not l["quote"].strip():
            stop("a link has no quotation: " + l["id"])
    stages = ("quartz", "silicon metal", "polysilicon", "wafers")
    S["stage_counts"] = {}
    for s in stages:
        e = [l for l in L if l["stage"] == s and l["europe"]]
        S["stage_counts"][s] = {
            "links": len(e), "named": sum(1 for l in e if l["relation"] in NAMED),
            "china_supply": sum(1 for l in e if l["china"] and l["relation"] != "ownership"),
            "china_owner": sum(1 for l in e if l["china"] and l["relation"] == "ownership"),
        }
    S["n_links"], S["n_sources"] = len(L), len(links["sources"])
    S["n_europe"] = sum(1 for l in L if l["europe"])
    S["n_china"] = sum(1 for l in L if l["china"])
    # Wacker: the share of its own smelter, as stated year by year
    holla = [by_id[i] for i in ("wacker-holla-2010", "wacker-holla-2016", "wacker-holla-2017", "wacker-holla-2019", "wacker-holla-2021",
                                "wacker-holla-2022-sites", "wacker-holla-2022", "wacker-holla-2025")]
    S["holla"] = holla
    # The regulator's bound for July 2020 to June 2021
    rv = ev["figures"]["eu_investigation_2022"]
    ip_cn = rv["of_which_inward_processing_t"]["investigation_period"]
    all_cn = rv["imports_from_china_t"]["investigation_period"]
    S["bound_t"] = min(ip_cn / 2, all_cn / 3)
    S["ip_cn_rip"], S["all_cn_rip"] = ip_cn, all_cn
    # Modelled: the bound against the Group's requirement implied by the 2021 annual report (70,000 t = 25 to 30%)
    S["need_low_t"], S["need_high_t"] = 70000 / 0.30, 70000 / 0.25
    S["model_low"], S["model_high"] = S["bound_t"] / S["need_high_t"], S["bound_t"] / S["need_low_t"]
    S["usgs_cn_share"] = usgs_cn_share
    check(S)
    return S


def check(S):
    ly, de, eu = S["ly"], S["de"], S["si_eu"]
    osh = S["osh"]
    for y in S["full_years"]:
        top = max(de[y]["by_origin"].items(), key=lambda x: x[1]["kg"])[0]
        if top != "NO":
            stop(f"Norway is not the leading origin of Germany's silicon-metal imports in {y}")
        if max(eu[y]["by_origin"].items(), key=lambda x: x[1]["kg"])[0] != "NO":
            stop(f"Norway is not the leading origin of EU silicon-metal imports in {y}")
    if not osh(de[ly], "CN") < 0.02:
        stop("China-origin metal is no longer under 2% of Germany's direct imports in the last full year")
    if not osh(eu[ly], "CN") > 0.15:
        stop("China's share of EU silicon-metal imports is no longer above 15% in the last full year")
    cn_, no_ = eu[ly]["by_origin"]["CN"], eu[ly]["by_origin"]["NO"]
    if not cn_["eur"] / cn_["kg"] < 0.8 * no_["eur"] / no_["kg"]:
        stop("China-origin silicon metal is no longer declared at a value per kg well below Norwegian metal")
    if S["cn_by_member"][ly][0][0] != "NL":
        stop("the Netherlands is no longer the member state that clears most China-origin silicon metal")
    if not (S["de_cn_peak"][1] > 5_000_000 and de[ly]["by_origin"].get("CN", {"kg": 0})["kg"] < 0.2 * S["de_cn_peak"][1]):
        stop("Germany's China-origin imports no longer fall from a peak above 5,000 t to under a fifth of it")
    first = S["full_years"][0]
    if S["de_cn_peak"][0] != first or not 0.2 < osh(de[first], "CN") < 0.3:
        stop("China-origin metal is no longer between 20 and 30% of Germany's direct imports in the first year of the series")
    pk = de[first]["by_origin"]["CN"]
    if pk["ip_kg"] / pk["kg"] < 0.95:
        stop("Germany's China-origin imports of the first year are no longer almost all under inward processing")
    if S["de_cn_end_2022_kg"] > 100_000:
        stop("Germany's direct imports of Chinese origin no longer fall away in the last months of 2022")
    if not (S["de_cn_last_ip_month"] or "").startswith("2022"):
        stop("the last month in which Chinese silicon metal entered Germany under inward processing is no longer in 2022")
    low_year = S["de_cn_low"][0]
    seq = [de[y]["by_origin"].get("CN", {"kg": 0})["kg"] for y in S["full_years"] if y <= low_year]
    if low_year <= "2022" or any(b >= a for a, b in zip(seq, seq[1:])):
        stop("Germany's direct imports of Chinese origin no longer fall every year from the first year of the series to their lowest year")
    for y in S["periods"]:
        if y >= "2023" and de[y]["by_origin"].get("CN", {"kg": 0})["kg"] > 1_000_000:
            stop(f"Germany's direct imports of Chinese origin are no longer under 1,000 t in {y}")
    # The monthly files must reproduce the regulation's Table 3 and Table 5 for July 2020 to June 2021.
    rv = S["ev"]["figures"]["eu_investigation_2022"]
    for got, want, what in ((S["rip"]["cn_kg"] / 1000, rv["imports_from_china_t"]["investigation_period"], "imports from China"),
                            (S["rip"]["cn_ip_kg"] / 1000, rv["of_which_inward_processing_t"]["investigation_period"], "imports from China under inward processing"),
                            (S["rip"]["no_kg"] / 1000, rv["imports_from_norway_t"]["investigation_period"], "imports from Norway")):
        if abs(got - want) / want > 0.005:
            stop(f"the monthly files give {got:,.0f} t for {what} in July 2020 to June 2021 and the regulation {want:,} t")
    # The regulation prints the duty-paid part and the inward-processing part rounded up to the tonne, and their sum.
    if rv["of_which_duty_paid_t"]["investigation_period"] + rv["of_which_inward_processing_t"]["investigation_period"] != rv["imports_from_china_t"]["investigation_period"]:
        stop("the regulation's total for China is no longer the sum of its duty-paid and inward-processing parts")
    for got, want, what in ((S["rip"]["cn_other_kg"], rv["of_which_duty_paid_t"]["investigation_period"], "outside inward processing"),
                            (S["rip"]["cn_ip_kg"], rv["of_which_inward_processing_t"]["investigation_period"], "under inward processing")):
        if math.ceil(got / 1000) != want:
            stop(f"the monthly files' imports from China {what} in July 2020 to June 2021, rounded up to the tonne, are no longer the regulation's {want:,} t")
    if not S["rip"]["de_cn_ip_kg"] / 1000 < S["bound_t"]:
        stop("Germany's inward-processing imports from China in July 2020 to June 2021 are no longer under the regulator's bound")
    nl_first = S["si_members"]["NL"][first]["by_origin"].get("CN", {"kg": 0})["kg"]
    nl_ly = S["si_members"]["NL"][ly]["by_origin"].get("CN", {"kg": 0, "ip_kg": 0})
    if not (nl_ly["kg"] > 5 * max(nl_first, 1_000_000) and nl_ly["ip_kg"] < 0.05 * nl_ly["kg"]):
        stop("the Netherlands' China-origin imports are no longer far above the first year and almost all outside inward processing")
    if not S["si_intra"]["DE"][ly].get("NL", 0) < S["si_intra"]["DE"][first].get("NL", 0):
        stop("Germany's arrivals from the Netherlands are no longer lower in the last full year than in the first")
    if abs(S["bound_t"] - 8885.5) > 0.6:
        stop("the regulator's bound is no longer half of 17,771 t")
    if not (0.03 < S["model_low"] < S["model_high"] < 0.04):
        stop("the Modelled share of the bound in Wacker's requirement is outside 3 to 4%")
    c = S["stage_counts"]
    if c["polysilicon"]["china_supply"] or c["wafers"]["china_supply"] or c["quartz"]["china_supply"]:
        stop("a link for a buyer in Europe at the quartz, polysilicon or wafer stage now names a Chinese seller or origin")
    if c["silicon metal"]["china_supply"] != 3:
        stop("the count of silicon-metal links for buyers in Europe that name China is no longer three")
    for i in ("wacker-holla-not-poly-2018", "wpna-norway-2026", "hemlock-blend-2026", "eusmet-bound-2021", "wacker-hoshine-2020",
              "siltronic-wacker", "elkem-owner", "okmetic-owner"):
        if i not in S["by_id"]:
            stop("a link the text relies on is missing: " + i)
    n = S["norway"][ly]
    if not n["de_kg"] > de[ly]["by_origin"]["NO"]["kg"]:
        stop("Norway no longer reports more silicon metal sent to Germany than Germany records as imported from Norway")
    ev = S["ev"]
    for q in ev["quotes"].values():
        if q["source"] not in ev["sources"]:
            stop("a quotation of the sourcing evidence cites an unknown source")
    f = ev["figures"]
    if f["usitc_purchasers"]["2026"]["polysilicon"] != 4 or f["usitc_purchasers"]["2021"]["chemical_or_polysilicon"] != 4:
        stop("the purchaser counts of the US reports changed")
    counted = [p for p in f["plant_statements"] if p.get("counted", True)]
    if len(counted) != 5 or len({p["company"].split(" (")[0] for p in counted}) != 4 or len({p["country"] for p in counted}) != 4 \
            or [p["plant"] for p in f["plant_statements"] if not p.get("counted", True)] != ["Holla"]:
        stop("the count of plants that state a polysilicon or electronics use for their own metal is no longer 5 plants, 4 companies, "
             "4 countries, with Holla listed outside the count")
    cases = f["usitc_cases"]
    if [c["publication"] for c in cases] != ["4773", "5180", "5220", "5720", "5774"] or any(c["source"] not in ev["sources"] for c in cases):
        stop("the list of the US Commission's determinations changed")
    china = f["usitc_us_imports_stcs"]["2018_2020"]
    if not all(china["china"][y] / china["all_sources"][y] < 0.003 for y in ("2018", "2019", "2020")):
        stop("China's share of US silicon-metal imports in 2018-2020 is no longer under 0.3%")


# ---------------------------------------------------------------- html helpers
def table(caption, head, rows, numeric=()):
    num = ' class="n"'
    th = "".join(f'<th scope="col"{num if i in numeric else ""}>{h}</th>' for i, h in enumerate(head))
    return (f'<div class="table-wrap"><table><caption>{caption}</caption><thead><tr>{th}</tr></thead>'
            f"<tbody>\n" + "\n".join(rows) + "\n</tbody></table></div>")


def td(v, cls=""):
    return f'<td class="{cls}">{v}</td>' if cls else f"<td>{v}</td>"


def src(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"])}">{escape(label or s["title"])}</a>'


def inner(text):
    """A quotation inside a quotation takes single marks; the data files keep the source's own marks."""
    return text.replace("“", "‘").replace("”", "’")


def quote(ev, key):
    q = ev["quotes"][key]
    text = f"“{escape(inner(q['text']))}”"
    if q.get("translation"):
        text += f" ({escape(q['translation'])})"
    return text + f' ({src(ev["sources"], q["source"])}, {escape(q["locator"])})'


def link_rows(S, ids, with_quote=True):
    rows = []
    sources = S["links"]["sources"]
    for i in ids:
        l = S["by_id"][i]
        q = f'“{escape(inner(l["quote"]))}”'
        if l.get("translation"):
            q += f' <span class="sub">Translation: {escape(l["translation"])}</span>'
        if l.get("note"):
            q += f' <span class="sub">{escape(l["note"])}</span>'
        rows.append(f'<tr><th scope="row">{escape(l["buyer"])}<br><span class="sub">{escape(l["buyer_country"])}</span></th>'
                    f'<td>{escape(l["seller"])}<br><span class="sub">{escape(l["seller_country"])}</span></td>'
                    f'<td>{escape(l["product"])}<br><span class="sub">{escape(l["period"])}</span></td>'
                    f'<td>{escape(l["share"])}</td>'
                    + (f"<td>{q}</td>" if with_quote else "")
                    + f'<td>{escape(l["class"])}; {src(sources, l["source"])}, {escape(l["locator"])}</td></tr>')
    return rows


LINK_HEAD = ["Buyer", "Seller or origin", "Product and period", "Share or volume stated", "Words of the source", "Class and source"]


# ---------------------------------------------------------------- charts
def stacked_months(title, months, series, colours, labels, width=680, height=230):
    """Stacked monthly bars in tonnes. series: list of lists (kg); a <title> on each bar."""
    left, right, top, bottom = 44, 10, 26, 30
    n = len(months)
    totals = [sum(s[i] for s in series) / 1000 for i in range(n)]
    vmax = max(totals) or 1
    step = 5000 if vmax > 15000 else (2000 if vmax > 6000 else 1000)
    ymax = (int(vmax / step) + 1) * step
    pw, ph = width - left - right, height - top - bottom
    bw = pw / n
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}" xmlns="http://www.w3.org/2000/svg">']
    for k in range(0, ymax + 1, step):
        y = top + ph - k / ymax * ph
        out.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" stroke="#e6e9e8"/>'
                   f'<text x="{left - 5}" y="{y + 3:.1f}" text-anchor="end" font-size="9" fill="{TEXT}">{k:,}</text>')
    for i, m in enumerate(months):
        x = left + i * bw
        base = 0.0
        for s, colour, lab in zip(series, colours, labels):
            v = s[i] / 1000
            if v <= 0:
                continue
            h = v / ymax * ph
            y = top + ph - base - h
            out.append(f'<rect x="{x + 0.4:.1f}" y="{y:.1f}" width="{max(bw - 0.8, 0.8):.1f}" height="{h:.1f}" fill="{colour}">'
                       f'<title>{m}: {lab} {v:,.0f} t</title></rect>')
            base += h
        if m.endswith("-01"):
            out.append(f'<text x="{x:.1f}" y="{height - 12}" font-size="9" fill="{TEXT}">{m[:4]}</text>')
    x = left
    for colour, lab in zip(colours, labels):
        out.append(f'<rect x="{x}" y="6" width="10" height="10" fill="{colour}"/><text x="{x + 14}" y="15" font-size="10" fill="{TEXT}">{escape(lab)}</text>')
        x += 24 + 6.2 * len(lab)
    out.append(f'<text x="{width - right}" y="15" text-anchor="end" font-size="9" fill="{TEXT}">tonnes a month</text>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- tables
def eu_year_table(S):
    rows = []
    for y in S["periods"]:
        r = S["si_eu"][y]
        cn = r["by_origin"].get("CN", {"kg": 0, "ip_kg": 0})
        no = r["by_origin"].get("NO", {"kg": 0})
        br = r["by_origin"].get("BR", {"kg": 0, "ip_kg": 0})
        lab = y if y != S["ytd_year"] else S["ytd_label"]
        rows.append(f'<tr><th scope="row">{lab}</th>{td(t(r["total_kg"]), "n")}{td(t(no["kg"]), "n")}{td(pc(share(no["kg"], r["total_kg"])), "n")}'
                    f'{td(t(cn["kg"]), "n")}{td(pc(share(cn["kg"], r["total_kg"])), "n")}{td(pc(share(cn["ip_kg"], cn["kg"])), "n")}'
                    f'{td(t(br["kg"]), "n")}{td(pc(share(r["ip_kg"], r["total_kg"])), "n")}</tr>')
    return table("EU-27 imports of silicon metal (CN 2804 69 00) from outside the EU. How much is declared of Chinese origin, and under which customs procedure? "
                 "Tonnes; shares of the year's import mass; inward processing suspends the customs and anti-dumping duties when the product made from the metal is exported. "
                 "Eurostat Comext monthly files, summed.",
                 ["Period", "All origins t", "Norway t", "Norway share", "China t", "China share", "Of China-origin mass, under inward processing",
                  "Brazil t", "Of all imports, under inward processing"], rows, numeric=range(1, 9))


def de_year_table(S):
    rows = []
    for y in S["periods"]:
        r = S["de"][y]
        g = lambda o: r["by_origin"].get(o, {"kg": 0, "ip_kg": 0})
        other = r["total_kg"] - sum(g(o)["kg"] for o in ("NO", "BR", "AU", "CN"))
        intra = sum(S["si_intra"].get("DE", {}).get(y, {}).values())
        lab = y if y != S["ytd_year"] else S["ytd_label"]
        rows.append(f'<tr><th scope="row">{lab}</th>{td(t(r["total_kg"]), "n")}{td(t(g("NO")["kg"]), "n")}{td(pc(share(g("NO")["kg"], r["total_kg"])), "n")}'
                    f'{td(t(g("BR")["kg"]), "n")}{td(t(g("AU")["kg"]), "n")}{td(t(g("CN")["kg"]), "n")}{td(pc(share(g("CN")["kg"], r["total_kg"])), "n")}'
                    f'{td(pc(share(g("CN")["ip_kg"], g("CN")["kg"])) if g("CN")["kg"] else "–", "n")}{td(t(other), "n")}{td(t(intra), "n")}</tr>')
    late = ""
    if S["ytd_year"] and S["last_arrival_month"] != S["last_month"]:
        late = f" Arrivals are published later: the last row counts them to {month_label(S['last_arrival_month'])}."
    return table("Germany's imports of silicon metal (CN 2804 69 00). Where does the metal that Germany clears come from? "
                 "Tonnes by declared origin for imports from outside the EU; the last column is arrivals from other member states, whose origin the record does not give. "
                 "Eurostat Comext monthly files, summed." + late,
                 ["Period", "From outside the EU t", "Norway t", "Norway share", "Brazil t", "Australia t", "China t", "China share",
                  "Of China-origin mass, under inward processing", "Other origins t", "Arrivals from other member states t"], rows, numeric=range(1, 11))


def member_table(S, top=8):
    y = S["ly"]
    eu = S["si_eu"][y]
    cn_total = eu["by_origin"]["CN"]["kg"]
    order = sorted(S["si_members"], key=lambda k: -S["si_members"][k][y]["total_kg"])[:top]
    rows = []
    for imp in order:
        r = S["si_members"][imp][y]
        cn = r["by_origin"].get("CN", {"kg": 0})["kg"]
        no = r["by_origin"].get("NO", {"kg": 0})["kg"]
        rows.append(f'<tr><th scope="row">{name(imp)}</th>{td(t(r["total_kg"]), "n")}{td(pc(share(r["total_kg"], eu["total_kg"])), "n")}'
                    f'{td(t(no), "n")}{td(t(cn), "n")}{td(pc(share(cn, r["total_kg"])), "n")}{td(pc(share(cn, cn_total)), "n")}</tr>')
    return table(f"Importing member states, {y}. Which member states clear the China-origin metal? "
                 "Tonnes from outside the EU; the member state is where the customs declaration is lodged, which need not be where the metal is used. Eurostat Comext.",
                 ["Importing member state", "All origins t", "Share of EU imports", "From Norway t", "From China t",
                  "China share of the member state's imports", "Share of the EU's China-origin imports"], rows, numeric=range(1, 7))


def intra_table(S):
    y = S["ly"]
    arr = S["si_intra"].get("DE", {}).get(y, {})
    tot = sum(arr.values())
    rows = []
    for srcm, kg in sorted(arr.items(), key=lambda x: -x[1])[:5]:
        m = S["si_members"].get(srcm, {}).get(y, {"total_kg": 0, "by_origin": {}})
        cn = m["by_origin"].get("CN", {"kg": 0})["kg"]
        no = m["by_origin"].get("NO", {"kg": 0})["kg"]
        rows.append(f'<tr><th scope="row">{name(srcm)}</th>{td(t(kg), "n")}{td(pc(share(kg, tot)), "n")}'
                    f'{td(t(m["total_kg"]), "n")}{td(t(no), "n")}{td(t(cn), "n")}</tr>')
    return table(f"Germany's arrivals of silicon metal from other member states, {y}, and what those member states imported from outside the EU. "
                 "Could China-origin metal reach Germany through another member state? The record gives the member state of consignment, not the origin. "
                 "Tonnes. Eurostat Comext.",
                 ["Member state of consignment", "Arrivals in Germany t", "Share of Germany's arrivals", "That member state's imports from outside the EU t",
                  "of which from Norway t", "of which from China t"], rows, numeric=range(1, 6))


def mirror_table(S):
    rows = []
    for y in S["periods"]:
        n_ = S["norway"][y]
        d = S["de"][y]["by_origin"].get("NO", {"kg": 0})["kg"]
        e = S["si_eu"][y]["by_origin"].get("NO", {"kg": 0})["kg"]
        b = S["brazil"][y]
        db = S["de"][y]["by_origin"].get("BR", {"kg": 0})["kg"]
        lab = y if y != S["ytd_year"] else S["ytd_label"]
        rows.append(f'<tr><th scope="row">{lab}</th>{td(t(n_["total_kg"]), "n")}{td(t(n_["de_kg"]), "n")}{td(t(d), "n")}'
                    f'{td(t(n_["eu_kg"]), "n")}{td(t(e), "n")}{td(t(b["total_kg"]), "n")}{td(t(b["de_kg"]), "n")}{td(t(db), "n")}{td(t(b["us_kg"]), "n")}</tr>')
    return table("Mirror records. Do the exporters' statistics tell the same story as the importers'? Tonnes of silicon under 99.99%. "
                 "Norway: Statistics Norway, exports by country of destination. Brazil: Comex Stat, exports of NCM 2804.69.00. EU and Germany: Eurostat Comext, imports by declared origin.",
                 ["Period", "Norway: exports, all destinations", "Norway: exports to Germany", "Germany: imports of Norwegian origin",
                  "Norway: exports to EU members", "EU-27: imports of Norwegian origin", "Brazil: exports, all destinations",
                  "Brazil: exports to Germany", "Germany: imports of Brazilian origin", "Brazil: exports to the United States"], rows, numeric=range(1, 10))


def unit_value_table(S):
    y = S["ly"]
    rows = []
    for code, lab in ((SI, "Silicon metal, CN 2804 69 00"), (POLY, "Polysilicon, CN 2804 61 00")):
        r = (S["si_eu"] if code == SI else S["poly_eu"])[y]
        for o, e in sorted(r["by_origin"].items(), key=lambda x: -x[1]["kg"]):
            if e["kg"] < (3_000_000 if code == SI else 20_000):
                continue
            uv = f"{e['eur'] / e['kg']:,.2f}"
            rows.append(f'<tr><th scope="row">{lab}<br><span class="sub">{name(o)}</span></th>{td(t(e["kg"]), "n")}'
                        f'{td(pc(share(e["kg"], r["total_kg"])), "n")}{td(uv, "n")}</tr>')
        uv = f"{r['total_eur'] / r['total_kg']:,.2f}"
        rows.append(f'<tr><th scope="row">{lab}<br><span class="sub">All origins</span></th>{td(t(r["total_kg"]), "n")}{td("100%", "n")}'
                    f'{td(uv, "n")}</tr>')
    return table(f"Declared value per kg by origin, EU-27 imports from outside the EU, {y}. Does the spread of unit values point to different grades inside one line? "
                 "A signal of grade and of contract terms, not a measurement of grade. Origins above 3,000 t (silicon metal) or 20 t (polysilicon). Eurostat Comext.",
                 ["Line and declared origin", "Tonnes", "Share of mass", "EUR per kg"], rows, numeric=(1, 2, 3))


def holla_table(S):
    rows = []
    sources = S["links"]["sources"]
    for l in S["holla"]:
        rows.append(f'<tr><th scope="row">{escape(l["period"])}</th><td>{escape(l["share"])}</td><td>{escape(l["buyer"])}</td>'
                    f'<td>“{escape(l["quote"])}”</td><td>{escape(l["class"])}; {src(sources, l["source"])}, {escape(l["locator"])}</td></tr>')
    return table("Wacker's own smelter at Holla, Norway, as a share of its silicon-metal need. What share does the company state, and for which denominator? "
                 "Company statements, in order of date.",
                 ["Date of the statement", "Share or volume stated", "Denominator", "Words of the source", "Class and source"], rows)


def three_layer(S, R):
    """Rows of the three-layer table, also written to the evidence JSON."""
    ly = S["ly"]
    eu = S["si_eu"][ly]
    c = S["stage_counts"]
    osh = S["osh"]
    poly = R["poly"]["2025"]
    rows = [
        {"stage": "Silicon metal", "line": "CN 2804 69 00",
         "layer1": {"country": "China", "share": round(S["usgs_cn_share"], 3), "year": 2024, "basis": "tonnes of silicon metal produced, world total excluding the United States",
                    "class": "official statistic (estimate)", "source": "USGS Mineral Commodity Summaries 2026"},
         "layer2": {"country": "China", "share_mass": round(osh(eu, "CN"), 4), "share_value": round(share(eu["by_origin"]["CN"]["eur"], eu["total_eur"]), 4),
                    "leading_origin": "Norway", "leading_share_mass": round(osh(eu, "NO"), 4), "year": int(ly),
                    "basis": "EU-27 imports from outside the EU, net mass and statistical value, declared origin", "class": "official statistic",
                    "germany_share_mass": round(osh(S["de"][ly], "CN"), 4),
                    "germany_share_mass_first_year": round(osh(S["de"][S["full_years"][0]], "CN"), 4), "first_year": int(S["full_years"][0])},
         "layer3": dict(c["silicon metal"], what="Wacker: a quarter to a third from its own smelter in Norway (company statements, 2010 to 2022); "
                        f"Wacker and Evonik together under {S['bound_t']:,.0f} t of Chinese origin in July 2020 to June 2021 (regulator's finding); the rest is not documented by origin. "
                        "The customs record adds what no document says: Chinese metal entered Germany under inward processing until 2022")},
        {"stage": "Polysilicon", "line": "CN 2804 61 00",
         "layer1": {"country": "Germany and the United States", "share": 0.65, "china_share_upper_bound": 0.10, "year": "period not stated",
                    "basis": "semiconductor-grade market; all grades together are a different market, in which solar grade is most of the tonnage",
                    "class": "estimate (OECD, citing an industry report)", "source": "OECD (2026)"},
         "layer2": {"country": "China", "share_mass": round(R["poly_cn_share"], 4), "share_value": round(R["poly_cn_share_value"], 4), "year": 2025,
                    "basis": "EU-27 imports from outside the EU; the line holds every grade, and the EU exports more than it imports", "class": "official statistic",
                    "imports_kg": poly["kg"], "exports_kg": R["polyx"]["2025"]["kg"]},
         "layer3": dict(c["polysilicon"], what="Siltronic buys most of its polysilicon from Wacker (company statement); Topsil's suppliers are often in the EU and the United States; "
                        "GlobalWafers and Okmetic name no supplier")},
        {"stage": "Wafers (doped silicon other than photovoltaic)", "line": "CN 3818 00 19",
         "layer1": {"country": "Japan", "share": 0.56, "china_share_upper_bound": 0.05, "year": 2021,
                    "basis": "market share by the makers' headquarters, not production by country", "class": "official study", "source": "The White House (2021)"},
         "layer2": {"country": "China", "share_mass": round(R["other_cn"], 4), "share_value": round(R["other_cn_value"], 4),
                    "leading_origin": "Japan", "leading_share_mass": round(R["other_jp"], 4), "year": "January to September 2026",
                    "basis": "EU-27 imports from outside the EU", "class": "official statistic"},
         "layer3": dict(c["wafers"], what="Soitec names Shin-Etsu Handotai of Japan as a strategic supplier; GlobalFoundries has supply agreements with Soitec; "
                        "Okmetic's owner is a Chinese group (control, not supply)")},
    ]
    return rows


def three_layer_table(S, R):
    rows = []
    for r in three_layer(S, R):
        l1, l2, l3 = r["layer1"], r["layer2"], r["layer3"]
        if r["stage"] == "Silicon metal":
            a = f'China {pc(l1["share"], 0)} of 2024 output<br><span class="sub">{l1["basis"]}; {l1["class"]}</span>'
            b = (f'China {pc(l2["share_mass"])} of mass, {pc(l2["share_value"])} of value, {l2["year"]}; Norway {pc(l2["leading_share_mass"])} of mass'
                 f'<br><span class="sub">Germany alone: China {pc(l2["germany_share_mass"])} of mass, against {pc(l2["germany_share_mass_first_year"])} in {l2["first_year"]}. {l2["class"]}</span>')
        elif r["stage"] == "Polysilicon":
            a = (f'Electronic grade: Germany and the United States about 65%, China under 10%'
                 f'<br><span class="sub">{l1["basis"]}; {l1["class"]}</span>')
            b = (f'China {pc(l2["share_mass"])} of mass, {pc(l2["share_value"])} of value, {l2["year"]}'
                 f'<br><span class="sub">{l2["basis"]}. {l2["class"]}</span>')
        else:
            a = (f'Japan 56% by headquarters, China under 5%<br><span class="sub">{l1["basis"]}; {l1["class"]}, 2021. No production statistic by country was found</span>')
            b = (f'Japan {pc(l2["leading_share_mass"])} of mass; China {pc(l2["share_mass"])} of mass, {pc(l2["share_value"])} of value, {l2["year"]}'
                 f'<br><span class="sub">{l2["class"]}</span>')
        cnt = (f'{l3["links"]} links; {l3["named"]} name a seller, origin or owner; {l3["china_supply"]} name a Chinese seller or origin; '
               f'{l3["china_owner"]} a Chinese owner')
        rows.append(f'<tr><th scope="row">{escape(r["stage"])}<br><span class="sub">{r["line"]}</span></th><td>{a}</td><td>{b}</td>'
                    f'<td>{cnt}</td><td>{escape(l3["what"])}</td></tr>')
    return table("Three layers for silicon. Does the share of world production carry through to what Europe imports and to what its firms say they buy? "
                 "Layer 1: where the stage is made. Layer 2: what the EU's customs record. Layer 3: the documented links of buyers with plants in Europe.",
                 ["Stage and customs line", "Layer 1: share of world production", "Layer 2: share of EU imports", "Layer 3: documented links, buyers in Europe",
                  "What the links document"], rows)


def usitc_cases_table(ev):
    s = ev["sources"]
    rows = []
    for c in ev["figures"]["usitc_cases"]:
        orders = "; ".join(f'<a href="{escape(o["url"])}">{escape(o["label"])}</a>' for o in c["orders"]) or "none"
        if c.get("orders_note"):
            orders += "; " + escape(c["orders_note"])
        rows.append(f'<tr><th scope="row">{src(s, c["source"], "Publication " + c["publication"])}<br><span class="sub">{escape(c["date"])}</span></th>'
                    f'<td>{escape(c["countries"])}</td><td>{escape(c["outcome"])}<br><span class="sub">{escape(c["locator"])}</span></td><td>{orders}</td></tr>')
    return table("The US International Trade Commission's final determinations on silicon metal since 2017. Which countries did each cover, and what did it decide? "
                 "Regulator's findings, from the determinations page of each publication. The last column gives the duty orders that the US Department of Commerce "
                 "published after each determination, with the date of the Federal Register.",
                 ["Publication and date", "Countries covered", "What the Commission determined", "Duty orders that followed"], rows)


def us_purchasers_table(ev):
    f = ev["figures"]["usitc_purchasers"]
    a, b = f["2021"], f["2026"]
    s = ev["sources"]
    rows = [
        f'<tr><th scope="row">Purchasers that answered</th><td>{a["responding"]}: {a["secondary_aluminium"]} secondary aluminium, {a["primary_aluminium"]} primary aluminium, '
        f'{a["chemical_or_polysilicon"]} chemical (silicones or polysilicon), {a["other"]} other</td>'
        f'<td>{b["responding"]}: {b["secondary_aluminium"]} secondary aluminium, {b["polysilicon"]} polysilicon, {b["chemical"]} chemical, '
        f'{b["primary_aluminium"]} primary aluminium, {b["distributor"]} distributor, {b["other"]} other</td></tr>',
        f'<tr><th scope="row">Require suppliers to qualify</th><td>{a["require_qualification"]}</td><td>{b["require_qualification"]}, with over 90% of reported purchases</td></tr>',
        f'<tr><th scope="row">Time to qualify a new supplier</th><td>chemical purchasers {a["qualification_chemical"]}; metallurgical purchasers {a["qualification_metallurgical"]}</td>'
        f'<td>{b["qualification_range"]}; most often {b["qualification_most_common"]}; not split by type of purchaser</td></tr>',
        f'<tr><th scope="row">Substitution between sources</th><td>high for metallurgical uses; “low” for chemical uses (staff)</td>'
        f'<td>high “when controlling for specifications”; lower for chemical and polysilicon uses; {b["single_source_grades"]}</td></tr>',
        f'<tr><th scope="row">Changed suppliers</th><td>14 of 20 metallurgical and 3 of 4 chemical purchasers since January 2018</td><td>{b["changed_suppliers"]}</td></tr>',
        f'<tr><th scope="row">Shares of shipments by end use; consumption; named purchasers</th><td>confidential (printed as ***)</td><td>confidential (printed as ***)</td></tr>',
    ]
    return table("What purchasers of silicon metal told the US International Trade Commission. Do buyers for chemical and polysilicon uses switch suppliers as easily as aluminium makers? "
                 f"Purchaser questionnaires in two final investigations: {src(s, 'usitc_5180', 'Publication 5180')}, PDF pp. 66, 80, 87 and 89, and "
                 f"{src(s, 'usitc_5720', 'Publication 5720')}, PDF pp. 120, 132, 133, 136 and 137. The record of Publication 5720 covers all five countries "
                 f"investigated in 2025 and 2026; the determination on Australia and Norway ({src(s, 'usitc_5774', 'Publication 5774')}) was made on the same record.",
                 ["Question", "Publication 5180, April 2021 (period 2018 to 2020)", "Publication 5720, April 2026 (period January 2022 to September 2025)"], rows)


def us_imports_table(ev):
    f = ev["figures"]["usitc_us_imports_stcs"]
    a, b = f["2018_2020"], f["2022_2024"]
    years = ["2018", "2019", "2020", "2022", "2023", "2024"]

    def cellv(key, y):
        d = a if y in ("2018", "2019", "2020") else b
        v = d.get(key)
        if isinstance(v, dict):
            return f"{v[y]:,}"
        return "not a line" if key == "china" else "–"
    rows = []
    for key, lab in (("all_sources", "All sources"), ("brazil", "Brazil"), ("canada", "Canada"), ("norway", "Norway"), ("china", "China")):
        rows.append(f'<tr><th scope="row">{lab}</th>' + "".join(td(cellv(key, y), "n") for y in years) + "</tr>")
    tot = a["all_sources"]
    rows.append('<tr><th scope="row">China, share of all sources</th>' + "".join(td(pc(a["china"][y] / tot[y]), "n") for y in ("2018", "2019", "2020"))
                + td("–", "n") * 3 + "</tr>")
    return table("US imports of silicon metal by source. Is Chinese silicon metal in the US market at all? Short tons of contained silicon, as printed by the Commission from official "
                 "import statistics. The United States has had an anti-dumping order on Chinese silicon metal since 1991. 2021 is not in either report.",
                 ["Source"] + years, rows, numeric=range(1, 7))


def eu_ad_table(ev):
    f = ev["figures"]["eu_investigation_2022"]
    s = ev["sources"]

    def rng(v):
        return f"{v[0]:,} to {v[1]:,}" if isinstance(v, list) else f"{v:,}"
    cols = ["2018", "2019", "2020", "investigation_period"]
    rows = []
    for key, lab in (("union_consumption_t", "Union consumption (range)"), ("imports_from_china_t", "Imports from China"),
                     ("of_which_inward_processing_t", "of which under inward processing"), ("imports_from_norway_t", "Imports from Norway"),
                     ("imports_from_brazil_t", "Imports from Brazil"), ("imports_from_malaysia_t", "Imports from Malaysia"),
                     ("imports_all_except_china_t", "Imports from all countries but China")):
        rows.append(f'<tr><th scope="row">{lab}<br><span class="sub">{f[key]["locator"]}</span></th>' + "".join(td(rng(f[key][c]), "n") for c in cols) + "</tr>")
    return table("The Union market for silicon metal as the Commission found it in its last completed investigation. How large were Chinese imports beside the others? Tonnes. "
                 f"{src(s, 'reg_2022_1394')}; Union consumption is published as a range.",
                 ["Measure", "2018", "2019", "2020", "July 2020 to June 2021"], rows, numeric=range(1, 5))


def grade_table(ev):
    s = ev["sources"]
    rows = []
    for g in ev["figures"]["grade_rows"]:
        rows.append(f'<tr><th scope="row">{escape(g["what"])}</th>{td(g["si_min"] or "–", "n")}{td(g["fe_max"] or "–", "n")}{td(g["al_max"] or "–", "n")}'
                    f'{td(g["ca_max"] or "–", "n")}<td>{escape(g["b"])}</td><td>{escape(g["p"])}</td><td>{escape(g["use"])}</td>'
                    f'<td>{escape(g["class"])}; {src(s, g["source"])}, {escape(g["locator"])}</td></tr>')
    return table("Published limits for silicon metal. Which impurities do the public grades control? Per cent by weight unless stated; "
                 "ppm is parts per million by weight. No published grade found carries a boron limit set for polysilicon.",
                 ["Grade or description", "Silicon, minimum", "Iron, maximum", "Aluminium, maximum", "Calcium, maximum", "Boron", "Phosphorus", "Stated use", "Class and source"],
                 rows, numeric=(1, 2, 3, 4))


def plant_table(ev):
    s = ev["sources"]
    rows = []
    for p in ev["figures"]["plant_statements"]:
        rows.append(f'<tr><th scope="row">{escape(p["company"])}, {escape(p["plant"])}<br><span class="sub">{escape(p["country"])}</span></th>'
                    f'<td>“{escape(p["statement"])}”</td><td>{escape(p["strength"])}</td><td>{src(s, p["source"])}</td></tr>')
    return table("Smelters that publicly state a polysilicon, electronics or semiconductor use for their silicon. How many say they make the grade? "
                 "A count of statements found in this search on 16 December 2026, not a census of plants able or qualified to supply; no Chinese producer's page could be opened. "
                 "Five plants are counted; Holla is listed and not counted, for the reason in its row.",
                 ["Company and plant", "Words of the source", "What the statement says", "Source"], rows)


def codes_table(codes):
    rows = []
    for line in codes["summary"]:
        first = True
        for sc in line["schedules"]:
            head = (f'<th scope="row" rowspan="{len(line["schedules"])}">{escape(line["line"])}<br><span class="sub">{escape(line["label"])}</span></th>' if first else "")
            first = False
            rows.append(f'<tr>{head}<td>{escape(sc["schedule"])}</td><td>{escape(sc["codes"])}</td><td>{escape(sc["separates"])}</td>'
                        f'<td>{escape(sc["still_mixes"]) or "–"}</td><td>{escape(sc["class"])}</td></tr>')
    return table("The finest public split of each customs line the study uses. Where does a line still mix purities, grades, sizes or uses? "
                 "Schedules for 2026, read on 16 December 2026; the full rows with the legal texts are in data/code_resolution.json.",
                 ["Line", "Schedule", "Finest codes", "What the codes separate", "What they still mix", "Class"], rows)


# ---------------------------------------------------------------- page values
def page_values(S, R):
    ev, links, codes = S["ev"], S["links"], S["codes"]
    ly, de, eu, osh = S["ly"], S["de"], S["si_eu"], S["osh"]
    V = {}
    d, e = de[ly], eu[ly]
    g = lambda row, o: row["by_origin"].get(o, {"kg": 0, "ip_kg": 0})
    V["src_ly"] = ly
    V["src_first_month"] = month_label(S["first_month"])
    V["src_last_month"] = month_label(S["last_month"])
    V["src_ytd_label"] = S["ytd_label"]
    V["src_de_t"] = t(d["total_kg"])
    V["src_de_no_t"], V["src_de_no"] = t(g(d, "NO")["kg"]), pc(osh(d, "NO"))
    V["src_de_br_t"], V["src_de_br"] = t(g(d, "BR")["kg"]), pc(osh(d, "BR"))
    V["src_de_au_t"], V["src_de_au"] = t(g(d, "AU")["kg"]), pc(osh(d, "AU"))
    V["src_de_cn_t"], V["src_de_cn"] = t(g(d, "CN")["kg"], 0), pc(osh(d, "CN"))
    V["src_de_cn_peak_year"], V["src_de_cn_peak_t"] = S["de_cn_peak"][0], t(S["de_cn_peak"][1])
    pk = de[S["de_cn_peak"][0]]["by_origin"]["CN"]
    V["src_de_cn_peak_ip"] = pc(share(pk["ip_kg"], pk["kg"]))
    V["src_de_cn_first"] = pc(osh(de[S["full_years"][0]], "CN"))
    V["src_de_cn_first_t"] = t(g(de[S["full_years"][0]], "CN")["kg"])
    V["src_de_cn_2022_t"] = t(g(de["2022"], "CN")["kg"])
    V["src_rip_de_ip_t"] = t(S["rip"]["de_cn_ip_kg"])
    V["src_rip_de_ip_share"] = pc(share(S["rip"]["de_cn_ip_kg"], S["rip"]["cn_ip_kg"]), 0)
    V["src_rip_cn_t"], V["src_rip_cn_ip_t"] = t(S["rip"]["cn_kg"]), t(S["rip"]["cn_ip_kg"])
    V["src_rip_cn_t1"], V["src_rip_cn_ip_t1"], V["src_rip_cn_dp_t1"] = t(S["rip"]["cn_kg"], 1), t(S["rip"]["cn_ip_kg"], 1), t(S["rip"]["cn_other_kg"], 1)
    V["src_dp_cn_rip"] = f"{S['ev']['figures']['eu_investigation_2022']['of_which_duty_paid_t']['investigation_period']:,}"
    V["src_de_cn_ip_end"] = month_label(S["de_cn_last_ip_month"])
    V["src_de_cn_2022_ip_t"] = t(g(de["2022"], "CN")["ip_kg"])
    V["src_de_cn_low_year"], V["src_de_cn_low_t"] = S["de_cn_low"][0], t(S["de_cn_low"][1], 0)
    since = [f"{t(g(de[y], 'CN')['kg'], 0)} in {y}" for y in S["full_years"] if y >= "2023"]
    if S["ytd_year"]:
        since.append(f"{t(g(de[S['ytd_year']], 'CN')['kg'], 0)} in {S['ytd_label']}")
    V["src_de_cn_since"] = ", ".join(since[:-1]) + " and " + since[-1]
    # The note under the EU table says that the two readings give the same shares to one decimal.
    if pc(osh(e, "NO")) != pc(R["si_no_share"]) or pc(osh(e, "CN")) != pc(R["si_cn_share"]):
        stop("Norway's or China's share of the last full year is no longer the same to one decimal in the monthly files and the annual table")
    rev = S["revision"]
    V["src_ref_gap_t"] = t(S["si_ref_gap_kg"], 0)
    V["src_ref_months"] = (", ".join(MONTH_NAMES[int(m[5:7]) - 1] for m in rev["months_revised"][:-1])
                           + " and " + MONTH_NAMES[int(rev["months_revised"][-1][5:7]) - 1] + " " + rev["months_revised"][-1][:4])
    V["src_ref_origins"] = ", ".join(f"{'the ' if o == 'US' else ''}{name(o)} {'+' if kg > 0 else '−'}{abs(kg):,}"
                                     for o, kg in sorted(rev["kg_by_origin"].items(), key=lambda x: -abs(x[1])))
    V["src_first_agree_year"], V["src_last_agree_year"] = S["full_years"][0], S["full_years"][-2]
    V["src_rip_it_ip_t"] = t(S["rip"]["ip_cn_by_member"].get("IT", 0))
    V["src_model19_low"] = pc(g(de[S["full_years"][0]], "CN")["kg"] / 1000 / S["need_high_t"], 0)
    V["src_model19_high"] = pc(g(de[S["full_years"][0]], "CN")["kg"] / 1000 / S["need_low_t"], 0)
    nl = S["si_members"]["NL"]
    V["src_nl_cn_first_t"] = t(g(nl[S["full_years"][0]], "CN")["kg"], 0)
    V["src_nl_cn_t"], V["src_nl_cn_ip_t"] = t(g(nl[ly], "CN")["kg"]), t(g(nl[ly], "CN")["ip_kg"], 0)
    V["src_de_from_nl_first_t"] = t(S["si_intra"]["DE"][S["full_years"][0]].get("NL", 0))
    V["src_de_from_nl_t"] = t(S["si_intra"]["DE"][ly].get("NL", 0))
    V["src_de_cn_by_year"] = ", ".join(f"{t(g(de[y], 'CN')['kg'], 0)} t in {y}" for y in S["full_years"])
    V["src_de_intra_t"] = t(sum(S["si_intra"]["DE"][ly].values()))
    top_intra = sorted(S["si_intra"]["DE"][ly].items(), key=lambda x: -x[1])[:3]
    V["src_de_intra_top"] = listing([(k, t(v)) for k, v in top_intra])
    V["src_eu_t"] = t(e["total_kg"])
    V["src_eu_cn_t"], V["src_eu_cn"] = t(g(e, "CN")["kg"]), pc(osh(e, "CN"))
    V["src_eu_no"] = pc(osh(e, "NO"))
    V["src_uv_cn"] = f"{g(e, 'CN')['eur'] / g(e, 'CN')['kg']:.2f}"
    V["src_uv_no"] = f"{g(e, 'NO')['eur'] / g(e, 'NO')['kg']:.2f}"
    V["src_uv_br"] = f"{g(e, 'BR')['eur'] / g(e, 'BR')['kg']:.2f}"
    V["src_eu_cn_ip"] = pc(share(g(e, "CN")["ip_kg"], g(e, "CN")["kg"]))
    first = S["full_years"][0]
    V["src_first_year"] = first
    V["src_eu_cn_first"], V["src_eu_cn_first_t"] = pc(osh(eu[first], "CN")), t(g(eu[first], "CN")["kg"])
    V["src_eu_cn_ip_first"] = pc(share(g(eu[first], "CN")["ip_kg"], g(eu[first], "CN")["kg"]), 0)
    V["src_eu_ip_origins"] = listing([(o, t(v["ip_kg"])) for o, v in sorted(e["by_origin"].items(), key=lambda x: -x[1]["ip_kg"])[:3] if v["ip_kg"]])
    cnm = S["cn_by_member"][ly]
    V["src_cn_members"] = listing([(k, t(v)) for k, v in cnm[:4]])
    V["src_cn_members_share"] = pc(share(sum(v for _, v in cnm[:2]), g(e, "CN")["kg"]), 0)
    if S["ytd_year"]:
        dy, ey = de[S["ytd_year"]], eu[S["ytd_year"]]
        V["src_de_cn_ytd_t"], V["src_de_ytd_t"] = t(g(dy, "CN")["kg"], 0), t(dy["total_kg"])
        V["src_eu_cn_ytd"], V["src_eu_cn_ytd_t"] = pc(osh(ey, "CN")), t(g(ey, "CN")["kg"])
    n_ = S["norway"][ly]
    V["src_no_exports_t"], V["src_no_to_de_t"] = t(n_["total_kg"]), t(n_["de_kg"])
    V["src_no_to_de"] = pc(share(n_["de_kg"], n_["total_kg"]))
    V["src_no_to_nl_t"] = t(n_["nl_kg"])
    V["src_no_gap_t"] = t(n_["de_kg"] - g(d, "NO")["kg"])
    b_ = S["brazil"][ly]
    V["src_br_exports_t"], V["src_br_to_de_t"], V["src_br_to_us_t"], V["src_br_to_gb_t"] = t(b_["total_kg"]), t(b_["de_kg"]), t(b_["us_kg"]), t(b_["gb_kg"])
    # the regulator's bound and the Modelled share
    V["src_bound_t"] = f"{S['bound_t']:,.0f}"
    V["src_ip_cn_rip"], V["src_all_cn_rip"] = f"{S['ip_cn_rip']:,}", f"{S['all_cn_rip']:,}"
    V["src_need_low_kt"], V["src_need_high_kt"] = f"{S['need_low_t'] / 1000:,.0f}", f"{S['need_high_t'] / 1000:,.0f}"
    V["src_model_low"], V["src_model_high"] = pc(S["model_low"]), pc(S["model_high"])
    # links
    c = S["stage_counts"]
    V["src_n_links"], V["src_n_sources"] = str(S["n_links"]), str(S["n_sources"])
    V["src_n_europe"] = str(S["n_europe"])
    V["src_si_links"], V["src_si_named"] = str(c["silicon metal"]["links"]), str(c["silicon metal"]["named"])
    # tables and charts
    V["src_three_layer_table"] = three_layer_table(S, R)
    V["src_holla_table"] = holla_table(S)
    V["src_wacker_rest_table"] = table(
        "The part Wacker buys. Which sellers or origins are documented for it? Every link found, with its class.",
        LINK_HEAD, link_rows(S, ["wacker-worldwide-2022", "wacker-contracts-2025", "wacker-pocking", "eusmet-china-2021", "eusmet-bound-2021",
                                 "wacker-hoshine-2019", "wacker-hoshine-2020", "wacker-holla-not-poly-2018", "wpna-norway-2026", "wpna-domestic-2026"]))
    V["src_poly_makers_table"] = table(
        "The other makers of electronic-grade polysilicon outside China. Is the origin of their silicon metal documented? "
        "No document read states a source for Tokuyama, for OCI's plant at Gunsan or for SUMCO's own polysilicon plants.",
        LINK_HEAD, link_rows(S, ["hemlock-mgsi", "hemlock-blend-2026", "dow-brazil-blend-2018", "us-low-boron-sources-2026", "rec-mgs",
                                 "oci-malaysia-mgsi", "shinetsu-simcoa"]))
    V["src_wafer_makers_table"] = table(
        "Wafer makers and their polysilicon. Which polysilicon suppliers do they name? Makers in Europe first.",
        LINK_HEAD, link_rows(S, ["siltronic-wacker", "siltronic-other", "siltronic-wacker-commitment", "topsil-poly", "globalwafers-poly", "okmetic-owner",
                                 "soitec-seh", "gf-soitec-2017", "sumco-hps", "sumco-poly", "sksiltron-oci", "hemlock-owners"]))
    V["src_metal_makers_table"] = table(
        "Silicon-metal makers outside China and what they say of their customers. Who sells to chemical and polysilicon users?",
        LINK_HEAD, link_rows(S, ["elkem-internal", "elkem-customers", "elkem-thamshavn-uses", "elkem-owner", "dow-ferroglobe", "dow-alloy",
                                 "ferroglobe-customers", "pcc-germany", "simcoa-exports", "rec-missilicon"]))
    V["src_eu_year_table"] = eu_year_table(S)
    V["src_de_year_table"] = de_year_table(S)
    V["src_member_table"] = member_table(S)
    V["src_intra_table"] = intra_table(S)
    V["src_mirror_table"] = mirror_table(S)
    V["src_uv_table"] = unit_value_table(S)
    m = S["months"][:S["months"].index(S["last_month"]) + 1]
    dm = S["de_monthly"]
    other = [dm["total"][i] - dm["NO"][i] - dm["BR"][i] - dm["CN"][i] for i in range(len(m))]
    V["src_de_chart"] = stacked_months("Germany's monthly imports of silicon metal by declared origin", m,
                                       [dm["NO"], dm["BR"], other, dm["CN"]], [TEAL, GREY, "#d5dbde", NAVY], ["Norway", "Brazil", "Other origins", "China"])
    ec = S["eu_cn_monthly"]
    V["src_eu_cn_chart"] = stacked_months("EU-27 monthly imports of silicon metal of Chinese declared origin, by customs procedure", m,
                                          [ec["normal"], ec["ip"]], [NAVY, AMBER], ["Duty paid or other procedure", "Inward processing"])
    V["src_us_purchasers_table"] = us_purchasers_table(ev)
    V["src_usitc_cases_table"] = usitc_cases_table(ev)
    p18 = ev["figures"]["usitc_purchasers"]["2018"]
    V["src_qual_2018_most"], V["src_qual_2018_range"] = p18["qualification_most"], p18["qualification_range"]
    V["src_us_imports_table"] = us_imports_table(ev)
    V["src_eu_ad_table"] = eu_ad_table(ev)
    V["src_grade_table"] = grade_table(ev)
    V["src_plant_table"] = plant_table(ev)
    V["src_codes_table"] = codes_table(codes)
    V["src_verdicts"] = "\n".join(f"<li><strong>{escape(v['question'])}.</strong> {escape(v['answer'])}</li>" for v in codes["verdicts"])
    for k in ev["quotes"]:
        V["srcq_" + k] = quote(ev, k)
        V["srct_" + k] = f"“{escape(inner(ev['quotes'][k]['text']))}”"      # the words alone, where the source follows in the sentence
    f = ev["figures"]
    m_ = f["eu_measure"]
    V["src_eu_rate"], V["src_eu_rate_datong"] = f"{m_['rate_all_other_companies_pct']}%", f"{m_['rate_datong_jinneng_pct']}%"
    V["src_eu_first"], V["src_eu_in_force"], V["src_eu_expiry"] = m_["first_measure"], m_["in_force_from"], m_["expiry_notified"]
    V["src_eu_interim_opened"], V["src_eu_interim_requested"], V["src_eu_interim_period"] = m_["interim_opened"], m_["interim_requested"], m_["interim_period"]
    V["src_eu_registration"] = m_["registration_from"]
    V["src_eu_duty_si"] = f"{m_['conventional_duty_2804_69_00_pct']}%"
    V["src_reg_2022"] = src(ev["sources"], "reg_2022_1394", "Implementing Regulation (EU) 2022/1394")
    V["src_reg_2010"] = src(ev["sources"], "reg_2010_467", "Implementing Regulation (EU) No 467/2010")
    V["src_reg_2016"] = src(ev["sources"], "reg_2016_1077", "Implementing Regulation (EU) 2016/1077")
    V["src_reg_1990"] = src(ev["sources"], "reg_1990_2200", "Regulation (EEC) No 2200/90")
    V["src_notice_interim"] = src(ev["sources"], "notice_c_2026_4547", "notice C/2026/4547")
    V["src_notice_expiry"] = src(ev["sources"], "notice_c_2026_6045", "notice C/2026/6045")
    V["src_reg_registration"] = src(ev["sources"], "reg_2026_2346", "Implementing Regulation (EU) 2026/2346")
    V["src_reg_safeguard"] = src(ev["sources"], "reg_2025_2351", "Implementing Regulation (EU) 2025/2351")
    hp = f["usitc_high_purity_2024"]
    V["src_us_hp_share"], V["src_us_hp_def"] = f"{hp['high_purity_share_pct']}%", hp["definition"]
    wx = f["usitc_world_exports_2024"]
    V["src_world_exp_cn"], V["src_world_exp_no"], V["src_world_exp_br"] = f"{wx['china_share_pct']}%", f"{wx['norway_share_pct']}%", f"{wx['brazil_share_pct']}%"
    sp = f["silicon_per_tonne_polysilicon"]
    V["src_si_per_poly"] = f"{sp['low']} to {sp['high']}"
    V["src_gfex_report"] = src(ev["sources"], "gfex_report", "Guangzhou Futures Exchange spot market report")
    V["src_usitc_4773"] = src(ev["sources"], "usitc_4773", "Publication 4773")
    V["src_usitc_5180"] = src(ev["sources"], "usitc_5180", "Publication 5180")
    V["src_usitc_5720"] = src(ev["sources"], "usitc_5720", "Publication 5720")
    V["src_usitc_5774"] = src(ev["sources"], "usitc_5774", "Publication 5774")
    return V


def json_block(S, R):
    """The block written to out/semiconductor_chain.json: the pilot of a three-layer measure."""
    return {
        "definitions": {
            "layer1": "share of world production of the stage held by the leading country (and by China where it is not the leader), with stage, year, unit and denominator",
            "layer2": "share of EU-27 imports from outside the EU, by declared origin, under the customs line that holds the good; mass and value; what the line mixes is stated",
            "layer3": "documented sourcing links of buyers with plants in the EU or the European Economic Area: links recorded, links that name a seller, origin or owner, "
                      "links that name a Chinese seller or origin, links that name a Chinese owner; each link carries a class of evidence (data/sourcing_links.json)",
        },
        "rows": three_layer(S, R),
        "links_file": "data/sourcing_links.json", "links": S["n_links"], "links_buyers_in_europe": S["n_europe"],
        "wacker": {"own_smelter_share_stated": "a quarter to a third (company statements, 2010 to 2022); no share stated for 2023 to 2025",
                   "regulator_bound_china_t_jul2020_jun2021": round(S["bound_t"]),
                   "modelled_share_of_group_requirement": [round(S["model_low"], 4), round(S["model_high"], 4)],
                   "germany_china_origin_imports_kg": {y: S["de"][y]["by_origin"].get("CN", {"kg": 0})["kg"] for y in S["periods"]}},
    }
