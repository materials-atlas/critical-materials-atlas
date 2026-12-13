"""Build the phosphate evidence note from files in this folder. Offline; standard library only.

Reads evidence_inputs.json, data/*.csv (see data/README.md), usgs_2025.csv, out/phosphate_trade.json and the two
templates article.html.in and filed_2026-11-25.html.in. Writes out/phosphate_chain.json and phosphate-food-chain.html.
Every sentence that states a direction, a rank or a range is checked against the numbers; a mismatch stops the
build with SystemExit and a plain message.
"""
import csv
import json
from collections import defaultdict
from html import escape
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "out"
DATE = "2026-12-13"
DATE_TEXT = "13 December 2026"
TITLE = "Phosphorus entering the EU, 2019 to 2025: rock, acid, fertiliser and Europe's own plants"
DECK = ("Morocco leads in reported phosphate-rock reserves and China in mining. Europe mines little phosphate of its own: "
        "most of the phosphorus entering the EU arrives as rock and acid processed in EU plants, not as finished fertiliser.")
P_IN_P2O5 = 2 * 30.973761998 / (2 * 30.973761998 + 5 * 15.999)
YEARS = [str(y) for y in range(2017, 2026)]
BAL_YEARS = [str(y) for y in range(2019, 2026)]
MEMBERS = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
           "DK": "Denmark", "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece",
           "EL": "Greece", "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania",
           "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal",
           "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia"}
ORIGIN_NAMES = {"RU": "Russia", "US": "United States", "XS": "Serbia", "TR": "Türkiye", "SY": "Syria",
                "ZA": "South Africa", "IL": "Israel", "NO": "Norway", "BY": "Belarus", "CH": "Switzerland",
                "GB": "United Kingdom", "LB": "Lebanon"}
NAVY, TEAL, AMBER, GREY, INK = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"
PRODCOM_CODES = {"phosphoric_acid": "20132455", "superphosphates": "20154100", "dap": "20157200", "map": "20157300",
                 "npk": "20157100", "rock": "08911100"}
# Kept as filed on 25 November 2026 (keys and mechanism unchanged; the site-wide map reads this block).
CHOKEPOINT = {
    "product": "Phosphate fertilizer", "stage": "Reserve concentration", "mechanism": "geological",
    "physics": "Reserves, mine output and fertilizer origins differ. The binding stage remains untested.",
    "holder": "Morocco (USGS reserves)", "share": "68.5% of reserves; binding stage not established", "control": "—",
    "conf": "snapshot", "research": True,
}
LEGACY_BOUNDS = {
    "251010": "Unground natural phosphates. Ground material is under 251020.",
    "310530": "DAP. The series measures trade value.",
    "310540": "MAP and specified MAP–DAP mixtures. Grades vary.",
    "310420": "Potassium chloride. Comparator for potassium.",
    "280470": "Elemental phosphorus. Separate industrial product.",
}


# ----------------------------------------------------------------------------------------------- inputs
def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def fnum(x):
    return float(x) if x not in ("", None) else None


def load():
    I = json.loads((HERE / "evidence_inputs.json").read_text(encoding="utf-8"))
    d = {"I": I}
    d["lines"] = {(r["cn8"], r["year"], r["flow"]): {"kg": int(r["kg"]), "eur": int(r["eur"]),
                                                      "p2o5": fnum(r["kg_p2o5_measured"])}
                  for r in read_csv(DATA / "lines_annual.csv")}
    orig = defaultdict(list)
    for r in read_csv(DATA / "origins_annual.csv"):
        orig[(r["cn8"], r["year"])].append({"origin": r["origin"], "kg": int(r["kg"]), "eur": int(r["eur"]),
                                            "p2o5": fnum(r["kg_p2o5_measured"])})
    d["origins"] = orig
    imp = defaultdict(float)
    imp_p = defaultdict(float)
    for r in read_csv(DATA / "importers_annual.csv"):
        imp[(r["cn8"], r["year"], r["importer"], r["origin"])] += int(r["kg"])
        if r["kg_p2o5_measured"]:
            imp_p[(r["cn8"], r["year"], r["importer"], r["origin"])] += float(r["kg_p2o5_measured"])
    d["imp"], d["imp_p"] = imp, imp_p
    mon = defaultdict(float)
    for r in read_csv(DATA / "monthly_imports.csv"):
        mon[(r["cn8"], r["month"], r["origin"])] += int(r["kg"])
    d["mon"] = mon
    d["months"] = sorted({k[1] for k in mon})
    d["prices"] = read_csv(DATA / "prices_monthly.csv")
    d["fao"] = {(r["area"], r["element"], r["year"]): (float(r["t_p2o5"]), r["flag"])
                for r in read_csv(DATA / "faostat_p2o5_eu.csv")}
    d["use"] = {(r["member"], r["year"]): (float(r["t_p"]), r["flag"]) for r in read_csv(DATA / "farm_use_members.csv")}
    d["prodcom"] = {(r["code"], r["year"], r["area"]): r for r in read_csv(DATA / "prodcom.csv")}
    grades = defaultdict(dict)
    for r in read_csv(DATA / "rock_grades_usgs.csv"):
        if r["pct_p2o5"]:
            grades[r["country"]][int(r["year"])] = {"gross": fnum(r["gross_kt"]), "p2o5": fnum(r["p2o5_kt"]),
                                                    "pct": float(r["pct_p2o5"]), "flag": r["p2o5_flag"]}
    d["grades"] = grades
    labels = {r["code"]: r["label"] for r in read_csv(DATA / "origin_labels.csv")}
    d["labels"] = labels
    return d


# ----------------------------------------------------------------------------------------------- functions
def name(code, d):
    if code in ORIGIN_NAMES:
        return ORIGIN_NAMES[code]
    if code in MEMBERS:
        return MEMBERS[code]
    return d["labels"].get(code, code).split(" (")[0]


def kt(kg, dp=0):
    return f"{kg / 1e6:,.{dp}f}"


def pct(x, dp=1):
    return f"{100 * x:.{dp}f}%"


def tr(head, *cells, cls="n"):
    return (f'<tr><th scope="row">{head}</th>'
            + "".join(f'<td class="{cls}">{c}</td>' for c in cells) + "</tr>")


def table(aria, caption, head, body, extra=""):
    num = ' class="n"'
    th = "".join(f'<th scope="col"{num if i else ""}>{h}</th>' for i, h in enumerate(head))
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(aria)}"{extra}>\n<table>\n'
            f"<caption>{caption}</caption>\n<thead><tr>{th}</tr></thead>\n<tbody>\n" + "\n".join(body)
            + "\n</tbody></table>\n</div>")


def src(d, key, text=None):
    s = d["I"]["sources"][key]
    return f'<a href="{escape(s["url"])}">{escape(text or s["title"])}</a>'


def q(text):
    return f"“{escape(text)}”"


def check(cond, message):
    if not cond:
        raise SystemExit("phosphate build stopped: " + message)


# ----------------------------------------------------------------------------------------------- nutrient content
def rock_grade(d, origin, year):
    """USGS national P2O5 grade of the declared origin (latest year not after `year`), else FAO 30%."""
    country = d["I"]["usgs_country_for_origin"].get(origin)
    g = d["grades"].get(country)
    if not g:
        return d["I"]["fao_default_p2o5"]["rock"], False
    ys = [y for y in g if y <= int(year)] or [min(g)]
    return g[max(ys)]["pct"] / 100, True


def line_p2o5(d, code, year, flow="import", mode="central"):
    """kg P2O5 for one CN8 line and year. Measured where Comext carries kg P2O5; otherwise Modelled."""
    I = d["I"]
    rec = d["lines"].get((code, year, flow))
    if not rec:
        return 0.0
    if code in I["measured_p2o5_lines"]:
        return rec["p2o5"] or 0.0
    stage = I["lines"][code]["stage"]
    if stage == "rock":
        if flow == "export" or mode == "fao":
            return rec["kg"] * I["fao_default_p2o5"]["rock"]
        return sum(o["kg"] * rock_grade(d, o["origin"], year)[0] for o in d["origins"][(code, year)])
    f = I["fao_default_p2o5"][code]
    rng = I["one_at_a_time_ranges"].get(code)
    if rng and mode == "low":
        f = rng[0]
    if rng and mode == "high":
        f = rng[1]
    return rec["kg"] * f


def stage_codes(d, stage):
    return [c for c, v in d["I"]["lines"].items() if v["stage"] == stage]


def stage_p2o5(d, stage, year, flow="import", mode="central"):
    return sum(line_p2o5(d, c, year, flow, mode) for c in stage_codes(d, stage))


def finland_mine(d, year):
    g = d["grades"]["Finland, apatite, concentrates"].get(int(year))
    return g["p2o5"] if g else None


# ----------------------------------------------------------------------------------------------- evaluate
def evaluate(d):
    I = d["I"]
    R = {}
    # 1. lines by year (product), with P2O5 in 2024
    R["lines"] = {}
    for code in I["lines"]:
        R["lines"][code] = {y: d["lines"].get((code, y, "import"), {"kg": 0, "eur": 0, "p2o5": None}) for y in YEARS}

    # 2. nutrient balance
    bal = {}
    for y in BAL_YEARS:
        row = {"mine": finland_mine(d, y)}
        for st in ("rock", "acid", "fert"):
            row[st] = stage_p2o5(d, st, y) / 1e6
            row[st + "_exp"] = stage_p2o5(d, st, y, "export") / 1e6
        row["fert_low"] = stage_p2o5(d, "fert", y, mode="low") / 1e6
        row["fert_high"] = stage_p2o5(d, "fert", y, mode="high") / 1e6
        row["rock_fao"] = stage_p2o5(d, "rock", y, mode="fao") / 1e6
        row["imports"] = row["rock"] + row["acid"] + row["fert"]
        row["finished_share"] = row["fert"] / row["imports"]
        if row["mine"] is not None:
            m = row["mine"]
            row["outside"] = row["imports"] / (m + row["imports"])
            alt = [(row["rock_fao"] + row["acid"] + row["fert_low"]), (row["rock"] + row["acid"] + row["fert_high"]),
                   (row["rock_fao"] + row["acid"] + row["fert_high"]), (row["rock"] + row["acid"] + row["fert_low"])]
            row["outside_lo"] = min(a / (m + a) for a in alt)
            row["outside_hi"] = max(a / (m + a) for a in alt)
            row["rock_dep"] = row["rock"] / (m + row["rock"] - row["rock_exp"])
        bal[y] = row
    R["bal"] = bal
    known = [y for y in BAL_YEARS if bal[y]["mine"] is not None]
    R["mine_years"] = known
    mines = [bal[y]["mine"] for y in known]
    R["mine_min"], R["mine_max"] = min(mines), max(mines)
    for y in BAL_YEARS:
        if bal[y]["mine"] is None:   # Modelled bracket: Finland at its 2019-2023 low and high
            imp = bal[y]["imports"]
            bal[y]["outside_if"] = (imp / (R["mine_max"] + imp), imp / (R["mine_min"] + imp))
    outs = [bal[y]["outside"] for y in known]
    R["out_min"], R["out_max"] = min(outs), max(outs)
    fs = [bal[y]["finished_share"] for y in BAL_YEARS]
    R["fs_min"], R["fs_max"] = min(fs), max(fs)

    # 3. FAOSTAT, extra-EU trade
    fao = {}
    for y in ("2020", "2021", "2022", "2023", "2024"):
        prod = d["fao"][("European Union (27)", "production", y)][0]
        imp = d["fao"][("European Union (27) (excluding intra-trade)", "import", y)][0]
        exp = d["fao"][("European Union (27) (excluding intra-trade)", "export", y)][0]
        use = d["fao"][("European Union (27)", "agri_use", y)][0]
        sup = prod + imp - exp
        fao[y] = {"prod": prod / 1e3, "imp": imp / 1e3, "exp": exp / 1e3, "supply": sup / 1e3, "use": use / 1e3,
                  "ratio": (imp - exp) / sup, "flags": d["fao"][("European Union (27)", "production", y)][1]}
    R["fao"] = fao
    R["fao_use"] = {y: d["fao"][("European Union (27)", "agri_use", y)][0] / 1e3 for y in BAL_YEARS[:-1]}

    # 4. "Other finished" in 2024
    of = []
    for code in I["other_finished_lines"]:
        rec = d["lines"][(code, "2024", "import")]
        os_ = sorted(d["origins"][(code, "2024")], key=lambda o: -o["kg"])
        of.append({"code": code, "kg": rec["kg"], "eur": rec["eur"], "top": os_[:2],
                   "ru": sum(o["kg"] for o in os_ if o["origin"] == "RU"),
                   "p2o5": line_p2o5(d, code, "2024"), "measured": code in I["measured_p2o5_lines"]})
    R["of"] = of
    R["of_kg"] = sum(r["kg"] for r in of)
    R["of_ru"] = sum(r["ru"] for r in of) / R["of_kg"]
    R["of_p2o5"] = sum(r["p2o5"] for r in of)

    # 5. rock lines and origins
    def tops(code, y, n=3):
        tot = d["lines"][(code, y, "import")]["kg"]
        os_ = sorted(d["origins"][(code, y)], key=lambda o: -o["kg"])[:n]
        return [(o["origin"], o["kg"], o["kg"] / tot) for o in os_]
    R["tops"] = tops
    # rock P2O5 vs tonnes for Russia
    rk = {}
    for y in BAL_YEARS:
        kg = sum(o["kg"] for c in stage_codes(d, "rock") for o in d["origins"][(c, y)])
        ru = sum(o["kg"] for c in stage_codes(d, "rock") for o in d["origins"][(c, y)] if o["origin"] == "RU")
        p = sum(o["kg"] * rock_grade(d, o["origin"], y)[0] for c in stage_codes(d, "rock") for o in d["origins"][(c, y)])
        rup = sum(o["kg"] * rock_grade(d, "RU", y)[0] for c in stage_codes(d, "rock") for o in d["origins"][(c, y)]
                  if o["origin"] == "RU")
        rk[y] = {"kg": kg, "ru_share_kg": ru / kg, "ru_share_p2o5": rup / p, "grade": p / kg}
    R["rock"] = rk

    # 6. origin shares in P2O5, all three stages
    osh = {}
    for y in ("2019", "2021", "2022", "2023", "2025"):
        acc = defaultdict(float)
        for code, v in I["lines"].items():
            if v["stage"] not in ("rock", "acid", "fert"):
                continue
            for o in d["origins"][(code, y)]:
                if code in I["measured_p2o5_lines"]:
                    acc[o["origin"]] += o["p2o5"] or 0
                elif v["stage"] == "rock":
                    acc[o["origin"]] += o["kg"] * rock_grade(d, o["origin"], y)[0]
                else:
                    acc[o["origin"]] += o["kg"] * I["fao_default_p2o5"][code]
        tot = sum(acc.values())
        osh[y] = {k: v / tot for k, v in acc.items()}
        osh[y]["_total"] = tot
    R["osh"] = osh

    # 7. importers
    def member_rock(m, y, origin="ALL_EXTRA_EU"):
        return sum(d["imp"].get((c, y, m, origin), 0) for c in stage_codes(d, "rock"))
    R["member_rock"] = member_rock
    mem = sorted(MEMBERS_COMEXT(), key=lambda m: -(member_rock(m, "2021") + member_rock(m, "2019")))
    R["rock_members"] = [m for m in mem if member_rock(m, "2021") + member_rock(m, "2019") + member_rock(m, "2025") > 0][:9]
    R["acid_members_2024"] = sorted(((m, d["imp_p"].get(("28092000", "2024", m, "ALL_EXTRA_EU"), 0)) for m in MEMBERS_COMEXT()),
                                    key=lambda t: -t[1])[:5]
    R["dap_members_2024"] = sorted(((m, d["imp"].get(("31053000", "2024", m, "ALL_EXTRA_EU"), 0)) for m in MEMBERS_COMEXT()),
                                   key=lambda t: -t[1])[:5]
    lt = {y: {"all": member_rock("LT", y), "ru": member_rock("LT", y, "RU"),
              "unground": d["imp"].get(("25101000", y, "LT", "ALL_EXTRA_EU"), 0)} for y in BAL_YEARS}
    R["lt"] = lt

    # 8. production statistics
    def pc(product, y, area):
        r = d["prodcom"].get((PRODCOM_CODES[product], y, area))
        if not r or not r["quantity"]:
            return None
        return {"q": float(r["quantity"]), "flag": r["flag"].replace(":", ""), "base": r["rounding_base"],
                "conf": r["confidential_members"]}
    R["pc"] = pc

    # 9. measured content
    meas = {}
    for code in I["measured_p2o5_lines"]:
        shares = {y: d["lines"][(code, y, "import")]["p2o5"] / d["lines"][(code, y, "import")]["kg"]
                  for y in YEARS if d["lines"].get((code, y, "import"), {}).get("p2o5")}
        by_origin = sorted(((o["origin"], o["kg"], (o["p2o5"] or 0) / o["kg"]) for o in d["origins"][(code, "2024")]
                            if o["kg"] > 5e6 and o["p2o5"]), key=lambda t: -t[1])
        meas[code] = {"shares": shares, "by_origin": by_origin}
    R["meas"] = meas

    # 10. episode
    pr = {r["month"]: r for r in d["prices"]}
    R["pr"] = pr
    ep = [r for r in d["prices"] if "2021-01" <= r["month"] <= "2023-12"]
    R["dap_peak"] = max(ep, key=lambda r: float(r["dap_usd_t"]))
    R["rock_peak"] = max(ep, key=lambda r: float(r["phosphate_rock_usd_t"]))
    R["rock_flat"] = [r["month"] for r in d["prices"] if float(r["phosphate_rock_usd_t"]) == 152.5]

    def half(code, h, origin):
        y, part = h[:4], h[4:]
        months = [f"{y}-{m:02d}" for m in (range(1, 7) if part == "H1" else range(7, 13))]
        return sum(d["mon"].get((code, m, origin), 0) for m in months)
    R["half"] = half
    R["halves"] = [f"{y}H{h}" for y in ("2021", "2022", "2023") for h in (1, 2)]
    R["mon"] = lambda code, m, o: d["mon"].get((code, m, o), 0)

    # farm use, Eurostat: the 25 members reporting in every year (Cyprus and Malta left out)
    use_m = [m for m in MEMBERS_EUROSTAT() if m not in ("CY", "MT")]
    usum = {}
    for y in ("2019", "2020", "2021", "2022", "2023", "2024"):
        vals = [d["use"].get((m, y)) for m in use_m]
        check(all(v is not None for v in vals), f"Eurostat fertiliser use is missing a member state in {y}")
        usum[y] = {"t": sum(v[0] for v in vals), "flagged": sum(1 for v in vals if v[1])}
    R["usum"] = usum
    R["use_members"] = use_m
    falls = sorted(((m, d["use"][(m, "2021")][0] - d["use"][(m, "2023")][0]) for m in use_m), key=lambda t: -t[1])
    R["use_falls"] = falls[:3]

    # 11. feed phosphates
    R["feed"] = {y: (d["lines"][("28352500", y, "import")]["kg"] + d["lines"][("28352600", y, "import")]["kg"])
                 for y in BAL_YEARS}

    # 12. measures
    R["measures"] = I["measures"]
    run_checks(d, R)
    return R


def MEMBERS_COMEXT():
    return [m for m in MEMBERS if m != "EL"]


def MEMBERS_EUROSTAT():
    return [m for m in MEMBERS if m != "GR"]


# ----------------------------------------------------------------------------------------------- checks
def run_checks(d, R):
    bal, I = R["bal"], d["I"]
    # findings and balance sentences
    check(R["mine_years"] == ["2019", "2020", "2021", "2022", "2023"],
          "Finland's P2O5 output is no longer exactly 2019-2023 in the USGS table; rewrite the balance sentences")
    check(0.86 < R["out_min"] and R["out_max"] < 0.93, f"share mined outside the EU is now {R['out_min']:.3f}-{R['out_max']:.3f}")
    check(round(100 * R["out_min"]) == 87 and round(100 * R["out_max"]) == 92, "the 87% to 92% sentence no longer matches")
    check(f"{100 * R['fs_min']:.1f}" == "38.5" and f"{100 * R['fs_max']:.1f}" == "49.2",
          "finished share of imported P2O5 is no longer 38.5% to 49.2%")
    for y in R["mine_years"]:
        check(bal[y]["rock"] > bal[y]["mine"], f"{y}: rock imports no longer exceed Finland's mine output")
    check(f"{100 * R['fao']['2024']['ratio']:.1f}" == "38.8", "FAOSTAT 2024 net-import ratio is no longer 38.8%")
    check(f"{100 * R['fao']['2023']['ratio']:.1f}" == "30.9", "FAOSTAT 2023 net-import ratio is no longer 30.9%")
    for y in ("2020", "2021", "2022", "2023"):
        check(R["fao"][y]["prod"] > bal[y]["mine"] * 2, f"{y}: FAOSTAT production is no longer far above Finland's mine")
    # other finished reproduces the filed row
    check(round(R["of_kg"] / 1e6, 1) == 2930.0 and f"{100 * R['of_ru']:.1f}" == "42.8",
          "the six 'Other finished' lines no longer add to 2,930 kt with Russia at 42.8%")
    # rock line origins
    t21u, t21g = R["tops"]("25101000", "2021"), R["tops"]("25102000", "2021")
    check(t21u[0][0] == "DZ" and t21g[0][0] == "RU", "2021 rock leaders are no longer Algeria (unground) and Russia (ground)")
    check(R["lt"]["2021"]["unground"] == 0, "Lithuania imported unground rock in 2021; the sentence says ground only")
    for y in BAL_YEARS:
        check(R["rock"][y]["ru_share_p2o5"] > R["rock"][y]["ru_share_kg"] or R["rock"][y]["ru_share_kg"] == 0,
              f"{y}: Russia's share of rock is not higher in P2O5 than in tonnes")
    # episode directions
    check(R["dap_peak"]["month"] == "2022-04", "DAP price peak is no longer April 2022")
    check(R["rock_peak"]["month"] == "2023-09", "rock price peak is no longer September 2023")
    check(bal["2022"]["imports"] < bal["2021"]["imports"] and bal["2023"]["imports"] < bal["2022"]["imports"],
          "P2O5 imports no longer fall in 2022 and 2023")
    check(d["lines"][("31053000", "2022", "import")]["kg"] < 0.5 * d["lines"][("31053000", "2021", "import")]["kg"],
          "DAP imports no longer more than halved in 2022")
    by = R["half"]("31052090", "2021H1", "BY")
    check(by > 2e8 and all(R["half"]("31052090", h, "BY") == 0 for h in ("2022H2", "2023H1", "2023H2")),
          "Belarus NPK (N<=10%) series no longer runs from >200 kt in H1 2021 to zero from H2 2022")
    check(R["lt"]["2023"]["ru"] == 0 and R["lt"]["2022"]["ru"] < R["lt"]["2021"]["ru"] / 5,
          "Russian rock to Lithuania no longer falls to zero in 2023")
    check(R["mon"]("31052010", "2025-06", "RU") > 20 * R["mon"]("31052010", "2025-07", "RU"),
          "Russian NPK (N>10%) no longer drops between June and July 2025")
    for y in ("2022", "2023"):
        check(R["fao_use"][y] < R["fao_use"]["2021"], f"FAOSTAT farm use in {y} is no longer below 2021")
        check(R["usum"][y]["t"] < R["usum"]["2021"]["t"], f"Eurostat farm use in {y} is no longer below 2021")
    check([m for m, _ in R["use_falls"]] == ["ES", "FR", "DE"], "the three largest falls in farm use are no longer Spain, France, Germany")
    # the legal record: no EU measure touched the core lines before 2025/1227
    for m in R["measures"]:
        hits = [c for c in m["lines"] if any(c.startswith(k) for k in I["core_lines"]["codes"])]
        if m["date"] < "2025-07-01":
            check(not hits, f"{m['doc']} lists a core phosphate line: {hits}")
        check(bool(hits) == m["touches_core"], f"{m['doc']}: touches_core flag disagrees with its lines")
    # measured content against FAO defaults
    s = R["meas"]["31031100"]["shares"]
    check(min(s.values()) > 0.40 and max(s.values()) < 0.50, "measured content of superphosphates >=35% left 40%-50%")
    s = R["meas"]["31039000"]["shares"]
    check(min(s.values()) > 0.20, "measured content of other phosphatic fertilisers is no longer above the FAO 20%")
    s = R["meas"]["28092000"]["shares"]
    check(0.54 < min(s.values()) and max(s.values()) < 0.59, "measured content of acid left 54%-59%")
    # plants: Lithuanian DAP output against capacity
    lt_dap = [R["pc"]("dap", y, "LT")["q"] for y in BAL_YEARS]
    check(max(lt_dap) < 1e9, "Lithuanian DAP output exceeds the stated 1 Mt capacity")
    check(R["pc"]("dap", "2023", "LT")["q"] == min(lt_dap), "Lithuanian DAP output is no longer lowest in 2023")
    # sentences on lines, origins and importers
    big = [c for c, v in I["lines"].items() if v["stage"] != "other"
           and sum(d["lines"][(c, y, "import")]["kg"] for y in BAL_YEARS) / len(BAL_YEARS) > 3e8]
    spread = {c: max(d["lines"][(c, y, "import")]["kg"] for y in BAL_YEARS) / min(d["lines"][(c, y, "import")]["kg"] for y in BAL_YEARS) for c in big}
    check(min(spread, key=spread.get) == "28092000", "phosphoric acid is no longer the large line that varied least")
    ev = {c: d["lines"][(c, "2024", "import")]["eur"] / d["lines"][(c, "2024", "import")]["kg"] for c in I["lines"] if I["lines"][c]["stage"] in ("rock", "acid", "fert")}
    check(max(ev[c] for c in stage_codes(d, "rock")) < min(v for c, v in ev.items() if I["lines"][c]["stage"] != "rock"),
          "the rock lines no longer have the lowest unit value in 2024")
    g21 = {m: d["imp"].get(("25102000", "2021", m, "ALL_EXTRA_EU"), 0) for m in MEMBERS_COMEXT()}
    check(max(g21, key=g21.get) == "LT", "Lithuania is no longer the largest importer of ground rock in 2021")
    check(all(R["lt"][y]["unground"] == 0 for y in BAL_YEARS), "Lithuania imported unground rock in 2019-2025")
    tops = lambda c: [o for o, _, _ in R["tops"](c, "2024")]
    check(tops("31052010") == ["RU", "NO", "MA"] and tops("31055100")[0] == "SA" and tops("31056000")[0] == "XS",
          "the leading origins of the 'Other finished' lines changed")
    s = R["meas"]["31031100"]["shares"]
    check(min(s.values()) <= I["fao_default_p2o5"]["31031100"] <= max(s.values()), "FAO's 46% is outside the measured range")
    lt_d = [R["pc"]("dap", y, "LT")["q"] for y in ("2021", "2022", "2023", "2024", "2025")]
    lt_r = [R["lt"][y]["all"] for y in ("2021", "2022", "2023", "2024", "2025")]
    check(all((lt_d[i + 1] - lt_d[i]) * (lt_r[i + 1] - lt_r[i]) > 0 for i in range(4)),
          "Lithuanian DAP output and rock imports no longer rise and fall together in 2021-2025")
    for m in R["measures"]:
        check("310559" not in m["lines"] or m["date"] >= "2025-07-01", f"{m['doc']} now names 3105 59")
    flat = R["rock_flat"]
    check(len(flat) == 30 and flat[0] == "2023-12" and flat[-1] == "2026-05", "the flat run of the rock price series changed")
    # ranges
    for y in BAL_YEARS:
        b = bal[y]
        check(b["fert_low"] <= b["fert"] <= b["fert_high"], f"{y}: finished P2O5 is outside its own range")


# ----------------------------------------------------------------------------------------------- charts
def svg_open(w, h, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="system-ui, sans-serif" font-size="12">')


def svg_inflow(R):
    w, h, left, top, bottom = 660, 330, 56, 34, 40
    ph = h - top - bottom
    years = BAL_YEARS
    vmax = 5000
    bw = 52
    gap = (w - left - 20 - bw * len(years)) / (len(years) - 1)
    parts = [svg_open(w, h, "New P2O5 entering the EU by stage, 2019 to 2025")]
    for v in range(0, vmax + 1, 1000):
        yy = top + ph - ph * v / vmax
        parts.append(f'<line x1="{left}" x2="{w - 10}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#e3e8ea"/>'
                     f'<text x="{left - 6}" y="{yy + 4:.1f}" text-anchor="end" fill="{INK}">{v:,}</text>')
    segs = [("mine", "EU mine (Finland)", NAVY), ("rock", "Rock imports", TEAL), ("acid", "Acid imports", AMBER),
            ("fert", "Finished fertiliser imports", GREY)]
    for i, y in enumerate(years):
        b = R["bal"][y]
        x = left + i * (bw + gap)
        base = 0
        for key, lab, col in segs:
            v = b[key] or 0
            if not v:
                continue
            y0 = top + ph - ph * (base + v) / vmax
            hh = ph * v / vmax
            parts.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bw}" height="{hh:.1f}" fill="{col}">'
                         f'<title>{y}, {lab}: {v:,.0f} thousand tonnes P2O5</title></rect>')
            base += v
        parts.append(f'<text x="{x + bw / 2:.1f}" y="{top + ph - ph * base / vmax - 5:.1f}" text-anchor="middle" '
                     f'fill="{INK}">{base:,.0f}</text>')
        lab = y if b["mine"] is not None else f"{y}*"
        parts.append(f'<text x="{x + bw / 2:.1f}" y="{h - bottom + 16}" text-anchor="middle" fill="{INK}">{lab}</text>')
    lx = left
    for key, lab, col in segs:
        parts.append(f'<rect x="{lx}" y="8" width="11" height="11" fill="{col}"/><text x="{lx + 15}" y="18" fill="{INK}">{lab}</text>')
        lx += 15 + 7.2 * len(lab) + 16
    parts.append(f'<text x="{left}" y="{h - 6}" fill="{INK}">Thousand tonnes P2O5. * Finland\'s mine output not in the USGS table for these years.</text>')
    return "".join(parts) + "</svg>"


def svg_prices(d, R):
    rows = [r for r in d["prices"] if r["month"] >= "2019-01"]
    w, h, left, top, bottom = 660, 300, 50, 30, 36
    ph, pw = h - top - bottom, w - left - 16
    vmax = 1000
    n = len(rows)
    x = lambda i: left + pw * i / (n - 1)
    y = lambda v: top + ph - ph * v / vmax
    parts = [svg_open(w, h, "World Bank monthly prices of DAP and phosphate rock, January 2019 to the latest month")]
    for v in range(0, vmax + 1, 200):
        parts.append(f'<line x1="{left}" x2="{w - 10}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#e3e8ea"/>'
                     f'<text x="{left - 6}" y="{y(v) + 4:.1f}" text-anchor="end" fill="{INK}">{v}</text>')
    for i, r in enumerate(rows):
        if r["month"].endswith("-01"):
            parts.append(f'<text x="{x(i):.1f}" y="{h - bottom + 16}" text-anchor="middle" fill="{INK}">{r["month"][:4]}</text>')
    for key, col, lab in (("dap_usd_t", NAVY, "DAP, f.o.b. US Gulf"), ("phosphate_rock_usd_t", TEAL, "Phosphate rock, f.o.b. North Africa")):
        pts = " ".join(f"{x(i):.1f},{y(float(r[key])):.1f}" for i, r in enumerate(rows))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"><title>{lab}</title></polyline>')
        for i, r in enumerate(rows):
            parts.append(f'<circle cx="{x(i):.1f}" cy="{y(float(r[key])):.1f}" r="2.2" fill="{col}">'
                         f'<title>{lab}, {r["month"]}: {float(r[key]):,.1f} USD per tonne</title></circle>')
    for key, col, peak in (("dap_usd_t", NAVY, R["dap_peak"]), ("phosphate_rock_usd_t", TEAL, R["rock_peak"])):
        i = [r["month"] for r in rows].index(peak["month"])
        parts.append(f'<text x="{x(i) + 5:.1f}" y="{y(float(peak[key])) - 6:.1f}" fill="{col}">{float(peak[key]):,.1f} ({peak["month"]})</text>')
    last = rows[-1]
    for key, col, dy in (("dap_usd_t", NAVY, -7), ("phosphate_rock_usd_t", TEAL, 16)):
        parts.append(f'<text x="{x(n - 1) - 4:.1f}" y="{y(float(last[key])) + dy:.1f}" text-anchor="end" fill="{col}">{float(last[key]):,.1f}</text>')
    parts.append(f'<rect x="{left}" y="6" width="11" height="11" fill="{NAVY}"/><text x="{left + 15}" y="16" fill="{INK}">DAP, f.o.b. US Gulf</text>'
                 f'<rect x="{left + 160}" y="6" width="11" height="11" fill="{TEAL}"/><text x="{left + 175}" y="16" fill="{INK}">Phosphate rock, f.o.b. North Africa</text>'
                 f'<text x="{w - 10}" y="16" text-anchor="end" fill="{INK}">USD per tonne</text>')
    return "".join(parts) + "</svg>"


def svg_lithuania(R):
    w, h, left, top, bottom = 660, 300, 56, 34, 36
    ph = h - top - bottom
    vmax = 2000
    years = BAL_YEARS
    group = (w - left - 10) / len(years)
    bw = 26
    parts = [svg_open(w, h, "Lithuania: rock imports from outside the EU and DAP sold production, 2019 to 2025")]
    for v in range(0, vmax + 1, 500):
        yy = top + ph - ph * v / vmax
        parts.append(f'<line x1="{left}" x2="{w - 10}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#e3e8ea"/>'
                     f'<text x="{left - 6}" y="{yy + 4:.1f}" text-anchor="end" fill="{INK}">{v:,}</text>')
    for i, y in enumerate(years):
        x0 = left + i * group + (group - 2 * bw - 4) / 2
        ru = R["lt"][y]["ru"] / 1e6
        oth = (R["lt"][y]["all"] - R["lt"][y]["ru"]) / 1e6
        dap = R["pc"]("dap", y, "LT")["q"] / 1e6
        yb = top + ph
        for v, col, lab in ((ru, NAVY, "rock from Russia"), (oth, TEAL, "rock from other origins")):
            if v > 0:
                parts.append(f'<rect x="{x0:.1f}" y="{yb - ph * v / vmax:.1f}" width="{bw}" height="{ph * v / vmax:.1f}" fill="{col}">'
                             f'<title>{y}, {lab}: {v:,.0f} thousand tonnes</title></rect>')
                yb -= ph * v / vmax
        parts.append(f'<text x="{x0 + bw / 2:.1f}" y="{yb - 5:.1f}" text-anchor="middle" fill="{INK}">{ru + oth:,.0f}</text>')
        x1 = x0 + bw + 4
        parts.append(f'<rect x="{x1:.1f}" y="{top + ph - ph * dap / vmax:.1f}" width="{bw}" height="{ph * dap / vmax:.1f}" fill="{AMBER}">'
                     f'<title>{y}, DAP sold production: {dap:,.1f} thousand tonnes</title></rect>'
                     f'<text x="{x1 + bw / 2:.1f}" y="{top + ph - ph * dap / vmax - 5:.1f}" text-anchor="middle" fill="{INK}">{dap:,.0f}</text>')
        parts.append(f'<text x="{x0 + bw + 2:.1f}" y="{h - bottom + 16}" text-anchor="middle" fill="{INK}">{y}</text>')
    lx = left
    for col, lab in ((NAVY, "Rock imports from Russia"), (TEAL, "Rock imports, other origins"), (AMBER, "DAP sold production")):
        parts.append(f'<rect x="{lx}" y="8" width="11" height="11" fill="{col}"/><text x="{lx + 15}" y="18" fill="{INK}">{lab}</text>')
        lx += 15 + 7.0 * len(lab) + 14
    parts.append(f'<text x="{left}" y="{h - 4}" fill="{INK}">Thousand tonnes of product.</text>')
    return "".join(parts) + "</svg>"


def svg_reserves(up):
    labels = ["Morocco", "China", "United States", "Russia", "Jordan"]
    rows = {r["country"]: r for r in up["rows"]}
    w, h, left = 660, 250, 110
    pw = w - left - 60
    parts = [svg_open(w, h, "Shares of reported phosphate-rock reserves and of 2025 mine output, five countries")]
    parts.append(f'<rect x="{left}" y="6" width="11" height="11" fill="{TEAL}"/><text x="{left + 15}" y="16" fill="{INK}">Reported reserves</text>'
                 f'<rect x="{left + 150}" y="6" width="11" height="11" fill="{NAVY}"/><text x="{left + 165}" y="16" fill="{INK}">2025 mine output</text>')
    for i, c in enumerate(labels):
        y0 = 30 + i * 42
        parts.append(f'<text x="{left - 8}" y="{y0 + 18}" text-anchor="end" fill="{INK}">{c}</text>')
        for j, (key, col, lab) in enumerate((("reserves_share", TEAL, "reserves"), ("production_2025_share", NAVY, "2025 mine output"))):
            v = rows[c][key]
            ww = pw * v / 0.8
            yy = y0 + j * 17
            parts.append(f'<rect x="{left}" y="{yy}" width="{ww:.1f}" height="15" fill="{col}"><title>{c}, {lab}: {v:.1%}</title></rect>'
                         f'<text x="{left + ww + 5:.1f}" y="{yy + 12}" fill="{INK}">{v:.1%}</text>')
    parts.append(f'<text x="{left}" y="{h - 4}" fill="{INK}">Share of the rounded USGS world totals (reserves 73 billion tonnes; 2025 output 250 million tonnes).</text>')
    return "".join(parts) + "</svg>"


def figure(svg, caption):
    return f'<figure class="plot"><div class="plot-wrap">{svg}</div><figcaption class="note">{caption}</figcaption></figure>'


# ----------------------------------------------------------------------------------------------- upstream (kept)
def upstream():
    rows = [{k: int(v) if k.endswith("_kt") else v for k, v in r.items()} for r in read_csv(HERE / "usgs_2025.csv")]
    world = next(r for r in rows if r["kind"] == "total")
    countries = [r for r in rows if r["kind"] == "named"]
    other = next(r for r in rows if r["kind"] == "other")
    values = {}
    for field in ("reserves_kt", "production_2025_kt"):
        named = [r[field] for r in countries]
        summed = sum(named) + other[field]
        hhi = sum((v / summed) ** 2 for v in named) * 10000
        values[field] = {"published_total_kt": world[field], "row_total_kt": summed, "other_kt": other[field],
                         "hhi_points": [hhi, hhi + (other[field] / summed) ** 2 * 10000]}
    for r in countries:
        for field in ("reserves_kt", "production_2025_kt"):
            r[field.removesuffix("_kt") + "_share"] = r[field] / world[field]
    return {"rows": rows, "summary": values}


def hhi_label(bounds):
    low, high = (round(n) for n in bounds)
    return f"{low:,}" if low == high else f"{low:,} to {high:,}"


# ----------------------------------------------------------------------------------------------- render
def render(d, R, up, trade):
    I, bal, V = d["I"], R["bal"], {}
    S = lambda key, text=None: src(d, key, text)
    st = I["statements"]
    V.update(title=TITLE, deck=escape(DECK), date=DATE, date_text=DATE_TEXT)
    for k in I["sources"]:
        V["u_" + k] = escape(I["sources"][k]["url"])
    V["s_comext"], V["s_prodcom"], V["s_fao"] = S("comext", "Eurostat Comext"), S("prodcom", "Eurostat PRODCOM"), S("faostat", "FAOSTAT")
    V["s_faonote"], V["s_usgs_myb"] = S("faostat_method", "FAOSTAT methodological note (July 2025), p. 4"), S("usgs_myb_tables", "USGS Minerals Yearbook 2023, Table 10")
    V["s_wb"], V["s_use"], V["s_bref"] = S("worldbank", "World Bank Pink Sheet"), S("eurostat_use", "Eurostat, consumption of inorganic fertilisers"), S("bref", "European Commission BREF (2007), Table 5.1, p. 213")
    V["s_su"] = S("comext_su", "Comext supplementary units")

    # --- findings numbers
    b19, b21, b22, b23, b24, b25 = (bal[y] for y in ("2019", "2021", "2022", "2023", "2024", "2025"))
    V["out_min"], V["out_max"] = f"{100 * R['out_min']:.0f}%", f"{100 * R['out_max']:.0f}%"
    V["mine_min"], V["mine_max"] = f"{R['mine_min']:,.0f}", f"{R['mine_max']:,.0f}"
    V["fs_min"], V["fs_max"] = f"{100 * R['fs_min']:.1f}%", f"{100 * R['fs_max']:.1f}%"
    V["fao24_ratio"], V["fao23_ratio"] = pct(R["fao"]["2024"]["ratio"]), pct(R["fao"]["2023"]["ratio"])
    V["fao24_prod"] = f"{R['fao']['2024']['prod']:,.0f}"
    V["fao23_prod"] = f"{R['fao']['2023']['prod']:,.0f}"
    V["mine23"] = f"{b23['mine']:,.0f}"
    V["imp19"], V["imp21"], V["imp22"], V["imp23"], V["imp24"] = (f"{b['imports']:,.0f}" for b in (b19, b21, b22, b23, b24))
    V["out24_lo"], V["out24_hi"] = (f"{100 * v:.0f}%" for v in b24["outside_if"])
    V["rockdep_19"], V["rockdep_23"] = pct(b19["rock_dep"], 0), pct(b23["rock_dep"], 0)
    V["scrreen_rel"] = f"{st['scrreen_reliance_pct']}%"
    L = lambda c, y: d["lines"][(c, y, "import")]
    V["rk24_u"], V["rk24_g"] = kt(L("25101000", "2024")["kg"]), kt(L("25102000", "2024")["kg"])
    V["rk24"] = kt(L("25101000", "2024")["kg"] + L("25102000", "2024")["kg"])
    V["acid24_p"] = kt(L("28092000", "2024")["p2o5"])
    V["acid24_kg"] = kt(L("28092000", "2024")["kg"])
    V["dap21"], V["dap22"], V["dap24"] = kt(L("31053000", "2021")["kg"]), kt(L("31053000", "2022")["kg"]), kt(L("31053000", "2024")["kg"])
    V["of_kg"], V["of_ru"], V["of_p2o5"] = f"{R['of_kg'] / 1e6:,.1f}", pct(R["of_ru"]), kt(R["of_p2o5"])
    pc = R["pc"]
    ltd = {y: pc("dap", y, "LT")["q"] for y in BAL_YEARS}
    V["lt_dap_list"] = ", ".join(f"{ltd[y] / 1e6:,.0f} ({y})" for y in BAL_YEARS)
    V["lt_dap19"], V["lt_dap23"], V["lt_dap25"] = (kt(ltd[y]) for y in ("2019", "2023", "2025"))
    acid = {y: pc("phosphoric_acid", y, "EU27") for y in BAL_YEARS}
    V["eu_acid19"] = kt(acid["2019"]["q"], 1)
    V["eu_acid25"], V["eu_acid25_base"] = kt(acid["2025"]["q"]), kt(float(acid["2025"]["base"]))
    pr, dp, rp = R["pr"], R["dap_peak"], R["rock_peak"]
    last = d["prices"][-1]
    V["dap_jan21"], V["dap_peak"], V["dap_jun23"], V["dap_last"] = pr["2021-01"]["dap_usd_t"], f"{float(dp['dap_usd_t']):,.0f}", pr["2023-06"]["dap_usd_t"], last["dap_usd_t"]
    V["rock_jan21"], V["rock_peak"], V["rock_dec23"], V["rock_last"] = pr["2021-01"]["phosphate_rock_usd_t"], rp["phosphate_rock_usd_t"], pr["2023-12"]["phosphate_rock_usd_t"], last["phosphate_rock_usd_t"]
    V["last_month"] = month_text(last["month"])
    V["flat_from"], V["flat_to"], V["flat_n"] = month_text(R["rock_flat"][0]), month_text(R["rock_flat"][-1]), len(R["rock_flat"])
    fu = R["fao_use"]
    V["fu21"], V["fu22"], V["fu23"], V["fu24"] = (f"{fu[y]:,.0f}" for y in ("2021", "2022", "2023", "2024"))
    us = R["usum"]
    V["eu21"], V["eu22"], V["eu23"], V["eu24"] = (f"{us[y]['t'] / 1e3:,.0f}" for y in ("2021", "2022", "2023", "2024"))
    V["n_use"] = len(R["use_members"])
    V["use_falls"] = "; ".join(f"{MEMBERS[m]} {d['use'][(m, '2021')][0] / 1e3:,.0f} to {d['use'][(m, '2023')][0] / 1e3:,.0f} thousand tonnes P"
                               for m, _ in R["use_falls"])
    V["q_com_imports"], V["q_com_origins"], V["q_com_dap"] = q(st["com_import_shares"]), q(st["com_origins"]), q(st["com_dap_price"])
    V["q_fertecon_idle"], V["q_fertecon_embedded"] = q(st["fertecon_idling"]), q(st["fertecon_embedded"])
    V["q_scrreen_fert"], V["q_scrreen_feed"], V["q_scrreen_chem"] = q(st["scrreen_fert"]), q(st["scrreen_feed"]), q(st["scrreen_chem"])
    V["q_iea_ppa"], V["q_iea_china"], V["q_jrc"] = q(st["iea_ppa"]), q(st["iea_china"]), q(st["jrc_battery"])
    V["q_fao"] = q(I["fao_quote"])
    V["q_bref"] = q(I["bref_quote"])
    pl = I["plants"]
    V["q_yara_only"], V["q_yara_only_en"] = q(pl["siilinjarvi"]["quote_only_mine"]), escape(pl["siilinjarvi"]["quote_only_mine_en"])
    V["q_fertecon_mine"], V["q_collapse"] = q(pl["siilinjarvi"]["fertecon_quote"]), q(pl["siilinjarvi"]["quote_collapse"])
    V["q_estonia"], V["q_projects"] = q(pl["estonia"]["quote"]), q(pl["projects"]["quote"])
    V["usgs_note"] = escape(I["usgs_country_note"])

    # --- balance table and chart
    body = []
    for y in BAL_YEARS:
        b = bal[y]
        mine = f"{b['mine']:,.0f}" if b["mine"] is not None else "not in table"
        outside = (f"{100 * b['outside']:.1f}% ({100 * b['outside_lo']:.1f} to {100 * b['outside_hi']:.1f})" if b["mine"] is not None
                   else f"<span class=\"note\">Modelled</span> {100 * b['outside_if'][0]:.0f}% to {100 * b['outside_if'][1]:.0f}%")
        body.append(tr(y, mine, f"{b['rock']:,.0f}", f"{b['acid']:,.0f}",
                       f"{b['fert']:,.0f} <span class=\"note\">({b['fert_low']:,.0f} to {b['fert_high']:,.0f})</span>",
                       f"{b['imports']:,.0f}", pct(b["finished_share"], 0), outside,
                       f"{b['rock_exp'] + b['acid_exp'] + b['fert_exp']:,.0f}"))
    V["balance_table"] = table("New P2O5 entering the EU by stage",
        "Question: how much phosphorus entered the EU economy, and in what form? EU-27, thousand tonnes of P2O5, imports from outside the EU and the EU's own mine. "
        "Acid and three fertiliser lines are measured by customs in kg P2O5; rock and the other fertiliser lines are Modelled (rock at the USGS grade of the declared origin, fertilisers at FAO default factors; range for one factor at a time in brackets). "
        "The share mined outside the EU is imports at the three stages divided by imports plus Finland's mine output; its range combines the rock and fertiliser alternatives.",
        ["Year", "EU mine (Finland, USGS)", "Rock", "Acid (measured)", "Finished fertilisers", "All imports", "Finished share of imports", "Share mined outside the EU", "Exports, three stages"],
        body)
    V["chart_inflow"] = figure(svg_inflow(R), "Imports from outside the EU by stage and the output of the EU's one mine, thousand tonnes of P2O5. "
                               "Rock and most finished fertiliser are Modelled conversions; acid is measured. Values at the bar tops are the totals. "
                               + S("comext", "Eurostat Comext") + " · " + S("usgs_myb_tables", "USGS Minerals Yearbook 2023, Table 10") + ".")
    fb = []
    for y, f in R["fao"].items():
        mine = f"{bal[y]['mine']:,.0f}" if bal[y]["mine"] is not None else "not in table"
        fb.append(tr(y, f"{f['prod']:,.0f}", mine, f"{f['imp']:,.0f}", f"{f['exp']:,.0f}", f"{f['supply']:,.0f}",
                     f"{f['use']:,.0f}", pct(f["ratio"]), f"{100 * bal[y]['outside']:.1f}%" if bal[y]["mine"] is not None else "n/a"))
    V["fao_table"] = table("FAOSTAT balance against the stage balance",
        "Question: why does FAOSTAT give a much lower import share? EU-27, thousand tonnes of P2O5. FAOSTAT production and agricultural use are for the EU-27; its imports and exports exclude trade between member states. "
        "Every production, import and export value is flagged E (estimate) by FAOSTAT; agricultural use is flagged A.",
        ["Year", "FAOSTAT production", "EU mine (Finland, USGS)", "FAOSTAT imports", "FAOSTAT exports", "Apparent supply", "Agricultural use", "Net imports / apparent supply", "Share mined outside the EU (this page)"], fb)

    # --- lines table
    ly = ["2019", "2021", "2022", "2023", "2024", "2025"]
    body = []
    for code, v in I["lines"].items():
        if v["stage"] == "other":
            continue
        cells = [kt(R["lines"][code][y]["kg"]) for y in ly]
        p24 = line_p2o5(d, code, "2024")
        cls = "measured" if code in I["measured_p2o5_lines"] else ("Modelled, USGS grade of origin" if v["stage"] == "rock" else f"Modelled, FAO {100 * I['fao_default_p2o5'][code]:.0f}%")
        eurt = R["lines"][code]["2024"]["eur"] / R["lines"][code]["2024"]["kg"] * 1000
        body.append(tr(f"{escape(v['label'])} <span class=\"note\">{code[:4]} {code[4:6]} {code[6:]}</span>", *cells, f"{eurt:,.0f}",
                       f"{p24 / 1e6:,.0f} <span class=\"note\">{cls}</span>"))
    V["lines_table"] = table("EU imports by customs line", "Question: what does the EU import at each stage, and how did each line move? EU-27 imports from outside the EU, thousand tonnes of product, with the 2024 unit value and the 2024 P2O5 content.",
                             ["Customs line"] + ly + ["Euro per tonne, 2024", "Thousand tonnes P2O5, 2024"], body)

    # --- rock lines
    rb = []
    for code in ("25101000", "25102000"):
        for y in ("2019", "2021", "2023", "2024", "2025"):
            t = R["tops"](code, y)
            rb.append(tr(f"{I['lines'][code]['label']}, {y}", kt(L(code, y)["kg"]),
                         "; ".join(f"{name(o, d)} {pct(s)}" for o, _, s in t), cls="n"))
    V["rock_table"] = table("Origins of the two rock lines", "Question: do the two rock lines come from the same places? EU-27 imports from outside the EU, thousand tonnes of product, and the three largest declared origins by mass.",
                            ["Line and year", "Thousand tonnes", "Three largest origins"], rb)
    t21u, t21g = R["tops"]("25101000", "2021"), R["tops"]("25102000", "2021")
    V["r21u_lead"], V["r21u_share"] = name(t21u[0][0], d), pct(t21u[0][2])
    V["r21g_lead"], V["r21g_share"] = name(t21g[0][0], d), pct(t21g[0][2])
    lb = [sum(o["kg"] for o in d["origins"][("25101000", y)] if o["origin"] == "LB") / L("25101000", y)["kg"] for y in ("2022", "2023", "2024")]
    V["lb_lo"], V["lb_hi"] = pct(min(lb), 0), pct(max(lb), 0)
    V["rk21_u"], V["rk21_g"] = kt(L("25101000", "2021")["kg"]), kt(L("25102000", "2021")["kg"])
    V["ru_rock_kg"], V["ru_rock_p"] = pct(R["rock"]["2024"]["ru_share_kg"]), pct(R["rock"]["2024"]["ru_share_p2o5"])
    V["rock_grade24"] = pct(R["rock"]["2024"]["grade"])
    V["rock24_p_usgs"], V["rock24_p_fao"] = f"{b24['rock']:,.0f}", f"{b24['rock_fao']:,.0f}"

    # --- origin shares in P2O5
    os_ = R["osh"]
    order = ["MA", "RU", "IL", "DZ", "EG", "NO", "TN", "BY", "ZA", "SN", "JO", "LB"]
    yrs = ["2019", "2021", "2022", "2023", "2025"]
    body = [tr(name(o, d), *(pct(os_[y].get(o, 0)) for y in yrs)) for o in order]
    body.append(tr("Total, thousand tonnes P2O5", *(f"{os_[y]['_total'] / 1e6:,.0f}" for y in yrs)))
    V["origin_p_table"] = table("Origins of imported P2O5", "Question: from which countries does the EU's imported phosphorus come once rock, acid and fertiliser are put on one basis? Share of P2O5 imported from outside the EU at the three stages (Modelled conversion; acid and heading 3103 measured). Declared origin of the good, not of the rock inside it.",
                                ["Declared origin"] + yrs, body)
    V["ma19"], V["ru19"], V["ma22"], V["ru22"], V["ma25"], V["ru25"] = (pct(os_[y][o], 0) for y in ("2019", "2022", "2025") for o in ("MA", "RU"))

    # --- member states
    rm = R["rock_members"]
    body = []
    for m in rm:
        cells = []
        for y in ("2019", "2021", "2023", "2025"):
            a, r = R["member_rock"](m, y), R["member_rock"](m, y, "RU")
            cells.append(f"{a / 1e6:,.0f}" + (f" <span class=\"note\">(Russia {r / 1e6:,.0f})</span>" if r >= 5e5 else ""))
        body.append(tr(MEMBERS[m], *cells))
    V["rock_members_table"] = table("Rock imports by member state", "Question: which member states take the rock, and how much of it came from Russia? Both rock lines, imports from outside the EU, thousand tonnes of product; Russian origin in brackets.",
                                    ["Importing member state", "2019", "2021", "2023", "2025"], body)
    V["acid_members"] = "; ".join(f"{MEMBERS[m]} {v / 1e6:,.0f}" for m, v in R["acid_members_2024"])
    V["dap_members"] = "; ".join(f"{MEMBERS[m]} {v / 1e6:,.0f}" for m, v in R["dap_members_2024"])
    lt = R["lt"]
    V["lt_rock19"], V["lt_rock21"], V["lt_rock22"], V["lt_rock23"], V["lt_rock25"] = (kt(lt[y]["all"]) for y in ("2019", "2021", "2022", "2023", "2025"))
    V["lt_ru21"], V["lt_ru22"], V["lt_ru23"], V["lt_ru25"] = (kt(lt[y]["ru"]) for y in ("2021", "2022", "2023", "2025"))
    V["pl_rock19"], V["pl_rock21"] = kt(R["member_rock"]("PL", "2019")), kt(R["member_rock"]("PL", "2021"))

    # --- other finished
    body = []
    for r in R["of"]:
        top = "; ".join(f"{name(o['origin'], d)} {pct(o['kg'] / r['kg'])}" for o in r["top"])
        conv = "measured" if r["measured"] else f"FAO default {100 * I['fao_default_p2o5'][r['code']]:.0f}%"
        rng = I["one_at_a_time_ranges"].get(r["code"])
        rtxt = f" (range {100 * rng[0]:.0f}% to {100 * rng[1]:.0f}%)" if rng else ""
        body.append(tr(f"{escape(I['lines'][r['code']]['label'])} <span class=\"note\">{r['code'][:4]} {r['code'][4:6]} {r['code'][6:]}</span>",
                       kt(r["kg"], 1), f"{r['eur'] / r['kg'] * 1000:,.0f}", top, pct(r["ru"] / r["kg"]),
                       f"{r['p2o5'] / 1e6:,.1f} <span class=\"note\">{conv}{rtxt}</span>"))
    body.append(tr("The six lines together", f"{R['of_kg'] / 1e6:,.1f}", "", "", pct(R["of_ru"]), f"{R['of_p2o5'] / 1e6:,.0f} <span class=\"note\">Modelled</span>"))
    V["of_table"] = table("The six lines of the filed 'Other finished' row", "Question: what was inside the 2,930 thousand tonnes filed as one row? EU-27 imports from outside the EU, 2024. Thousand tonnes of product, unit value, the two largest declared origins, Russia's share, and P2O5.",
                          ["Customs line", "Thousand tonnes", "Euro per tonne", "Two largest origins", "Russia", "Thousand tonnes P2O5"], body)
    shares_ru = [r["ru"] / r["kg"] for r in R["of"]]
    V["of_ru_min"] = "under 1%" if min(shares_ru) < 0.01 else pct(min(shares_ru), 0)
    V["of_ru_max"] = pct(max(shares_ru), 0)
    npk_hi = next(r for r in R["of"] if r["code"] == "31052010")
    V["npk_hi_kg"], V["npk_hi_share"] = kt(npk_hi["kg"]), pct(npk_hi["kg"] / R["of_kg"], 0)
    V["of_measured"] = kt(next(r for r in R["of"] if r["code"] == "31039000")["p2o5"], 1)

    # --- measured content
    body = []
    for code in I["measured_p2o5_lines"]:
        m = R["meas"][code]
        sh = m["shares"]
        fao = I["fao_default_p2o5"].get(code)
        origin_txt = "; ".join(f"{name(o, d)} {100 * s:.1f}%" for o, _, s in m["by_origin"][:4]) or "no origin above 5 kt"
        body.append(tr(escape(I["lines"][code]["label"]), f"{100 * min(sh.values()):.1f}% to {100 * max(sh.values()):.1f}%",
                       f"{100 * sh['2024']:.1f}%", origin_txt, f"{100 * fao:.0f}%" if fao else "none (not a fertiliser line)",
                       (f"{100 * (sh['2024'] - fao):+.1f}" if fao else "")))
    V["meas_table"] = table("Measured P2O5 content against FAO defaults", "Question: how close are the default factors to what customs measures? Kilograms of P2O5 per kilogram of product declared at import, EU-27 from outside the EU. The range covers 2017 to 2025; origins with more than 5 thousand tonnes in 2024.",
                            ["Customs line", "EU range, 2017 to 2025", "EU, 2024", "By declared origin, 2024", "FAO default", "2024 minus FAO, points"], body)
    ssp = dict((o, s) for o, _, s in R["meas"]["31031100"]["by_origin"])
    V["ssp_ma"], V["ssp_il"] = f"{100 * ssp['MA']:.1f}%", f"{100 * ssp['IL']:.1f}%"
    op = R["meas"]["31039000"]["shares"]
    V["op_min"], V["op_max"] = f"{100 * min(op.values()):.0f}%", f"{100 * max(op.values()):.0f}%"
    # rock grades
    body, allg = [], []
    for o in ("MA", "RU", "DZ", "EG", "IL", "JO", "TN", "SN", "TG", "ZA", "US"):
        g = d["grades"].get(I["usgs_country_for_origin"][o], {})
        vals = [g[y]["pct"] for y in range(2019, 2024) if y in g]
        usgs = (f"{min(vals):.1f}%" if min(vals) == max(vals) else f"{min(vals):.1f}% to {max(vals):.1f}%") if vals else "not given"
        allg += vals + [b for _, b in I["bref_rock_p2o5"].get(o, [])]
        bref = "; ".join(f"{a} {b:.1f}%" for a, b in I["bref_rock_p2o5"].get(o, [])) or ""
        body.append(tr(name(o, d), usgs, bref, cls=""))
    V["grade_lo"], V["grade_hi"] = f"{min(allg):.0f}%", f"{max(allg):.0f}%"
    V["grade_table"] = table("P2O5 grade of phosphate rock by country", "Question: what conversion factor does the rock of each origin call for? Per cent P2O5 by weight. USGS: national P2O5 content divided by gross output, 2019 to 2023, official estimates. BREF 2007, Table 5.2: typical composition of named rocks, “based on past analysis”.",
                             ["Origin", "USGS national grade, 2019 to 2023", "BREF 2007, named rock"], body)

    # --- plants
    sj = pl["siilinjarvi"]
    fin = {y: R["bal"][y]["mine"] for y in R["mine_years"]}
    fin_gross = {y: d["grades"]["Finland, apatite, concentrates"][int(y)]["gross"] for y in R["mine_years"]}
    fi_acid = {y: pc("phosphoric_acid", y, "FI") for y in BAL_YEARS}
    reg = [
        ("Siilinjärvi, Finland. Yara Suomi (Yara International)", "Mine and apatite concentrate",
         f"Operating. Wall collapse reported 8 April 2026, {q(pl['siilinjarvi']['quote_collapse'])} (press); restart date not found. {S('siilinjarvi_collapse', 'Mining Metal News')}",
         f"{sj['capacity_apatite_t']:,} t of apatite a year (company statement). {S('yara_notice', 'Yara, Avviisi 1/2026')}",
         "; ".join(f"{fin_gross[y]:,.0f} kt gross, {fin[y]:,.0f} kt P2O5 ({y})" for y in ("2021", "2022", "2023")) + f" (official estimate). {S('usgs_myb_tables', 'USGS')}",
         "Own ore."),
        ("Siilinjärvi, Finland. Yara Suomi", "Phosphoric acid",
         "Operating (company notice, 2026).",
         f"{sj['capacity_acid_t']:,} t of phosphoric acid a year, basis not stated (company statement). BREF 2007: 300 kt P2O5.",
         "Finland's sold production, kt P2O5: " + "; ".join(f"{fi_acid[y]['q'] / 1e6:,.1f} ({y})" for y in ("2019", "2021", "2022", "2023", "2024", "2025"))
         + f" (official). Sold production leaves out acid used on site. Attribution to this plant is an inference: no other Finnish acid plant was found. {S('prodcom', 'PRODCOM 20132455')}",
         "Own apatite."),
        ("Siilinjärvi, Finland. Yara Suomi", "Fertilisers", "Operating (company notice, 2026).",
         f"{sj['capacity_fertiliser_t']:,} t of fertilisers a year (company statement).", "Not published for the site.", "Own acid."),
        ("Kėdainiai, Lithuania. AB Lifosa (EuroChem Group AG, per USGS)", "Acid, DAP, MAP, feed phosphate",
         f"Accounts frozen in March 2022 after its indirect owner was listed under EU sanctions; operations suspended on 10 April 2022 ({q(pl['lifosa']['suspended_quote'])}); resumed by August 2022 (press). Idle from May 2023 to June 2024: {q(pl['lifosa']['idle_quote'])} ({escape(pl['lifosa']['idle_quote_en'])}). "
         f"August 2026: {q(pl['lifosa']['argus_quote'])}; {q(pl['lifosa']['argus_caveat'])} 15 October 2026: {q(pl['lifosa']['working_quote'])} ({escape(pl['lifosa']['working_quote_en'])}). "
         f"{S('lrt_2022_08', 'LRT, 8 August 2022')} · {S('argus_lifosa', 'Argus, 7 August 2026')} · {S('lrt_2026_10', 'LRT, 15 October 2026')}",
         f"{q(pl['lifosa']['capacity_quote'])} (press). Company: {q(pl['lifosa']['company_quote'])} (all products). USGS: {pl['lifosa']['usgs_capacity_t']:,} t, estimated. BREF 2007: acid 350 kt P2O5. {S('lifosa_site', 'Lifosa')} · {S('usgs_lithuania', 'USGS 2024, Lithuania')}",
         "Lithuania's sold production of DAP, kt: " + escape(V["lt_dap_list"]) + f" (official; Lifosa is the one Lithuanian DAP plant in the sources opened, an inference). {S('prodcom', 'PRODCOM 20157200')}",
         f"Imported rock: Lithuania took {V['lt_rock21']} kt of rock from outside the EU in 2021, {V['lt_ru21']} kt of it Russian; {V['lt_rock23']} kt in 2023, none Russian; {V['lt_rock25']} kt in 2025, {V['lt_ru25']} kt Russian."),
        ("Engis, Belgium. Prayon (shareholders OCP and Wallonie Entreprendre)", "Purified phosphoric acid, phosphate salts",
         f"Operating. {q(pl['prayon']['quote'])} (company statement). {S('prayon', 'Prayon')}",
         "BREF 2007: Prayon SA 180 kt P2O5 (site not named).", "Not published.", "Not published in the sources opened."),
        ("Vlissingen, Netherlands. Thermphos", "Elemental phosphorus, thermal acid",
         f"Closed. {q(pl['thermphos']['quote'])} (press, 21 November 2012). {S('thermphos', 'DutchNews')}",
         "BREF 2007: 155 kt P2O5 (thermal acid).", "None since 2012.", ""),
        ("Loon-Plage, France. Aliphos (EcoPhos)", "Feed phosphates",
         f"In liquidation, summer 2020: {q(pl['aliphos']['quote'])} (press). {S('aliphos', 'Le Journal des Entreprises')}", "Not published.", "None.", ""),
        ("Estonia (phosphorite)", "Mine project",
         f"Not developed. Ministry, 2026: {q(pl['estonia']['quote'])}. {S('estonia', 'Estonian Ministry of Climate')}", "", "", ""),
        ("Sokli (Finland), LKAB (Sweden)", "Mine and recovery projects",
         f"Planned or studied. {q(pl['projects']['quote'])} (consultancy, 2025). {S('fertecon', 'Fertecon')}", "", "", ""),
    ]
    V["register_table"] = table("Register of the EU's phosphate mine and plants",
        "Question: what does Europe make from phosphate rock, where, and how much? Operator, stage, status with dates, capacity as stated and output where published. Capacity and output are kept in separate columns; the class of each figure is given.",
        ["Site and operator", "Stage", "Status", "Capacity (as stated)", "Output", "Input origin"],
        [tr(a, b, c, e, f, g, cls="") for a, b, c, e, f, g in reg])
    bref = I["bref_acid_plants"]
    bb = [tr(MEMBERS[r["country"]], escape(r["company"]), r["process"], f"{r['kt_p2o5']:,}", escape(r["today"]), cls="") for r in bref]
    V["bref_table"] = table("Phosphoric acid plants listed in 2007", "Question: which acid plants did the 2007 EU reference document list, and what is known of them now? Capacity in thousand tonnes P2O5 a year as printed; status today from the sources opened.",
                            ["Country", "Company (as printed)", "Process", "Capacity", "Status today"], bb)
    V["bref_n"], V["bref_closed"] = len(bref), sum(1 for r in bref if r["closed_2007"])
    V["bref_total"] = f"{sum(r['kt_p2o5'] for r in bref):,}"
    V["bref_open_total"] = f"{sum(r['kt_p2o5'] for r in bref if not r['closed_2007']):,}"
    V["bref_unknown"] = sum(1 for r in bref if r["today"].startswith("Not established"))
    V["bref_rest"] = sum(1 for r in bref if not r["closed_2007"])
    V["bref_status_known"] = sum(1 for r in bref if not r["closed_2007"] and not r["today"].startswith("Not established"))
    # production statistics table
    rows_pc = [("Phosphoric acid, kt P2O5", "phosphoric_acid", "EU27"), ("of which Finland", "phosphoric_acid", "FI"),
               ("Superphosphates, kt P2O5", "superphosphates", "EU27"), ("DAP, kt product", "dap", "EU27"),
               ("of which Lithuania", "dap", "LT"), ("MAP, kt product", "map", "EU27"), ("of which Lithuania", "map", "LT"),
               ("NPK, kt product", "npk", "EU27")]
    body = []
    for lab, prod, area in rows_pc:
        cells = []
        for y in BAL_YEARS:
            v = pc(prod, y, area)
            if v is None:
                cells.append("c")
                continue
            note = ""
            if v["flag"] == "R" and v["base"]:
                note = f" <span class=\"note\">±{float(v['base']) / 1e6:,.0f}</span>"
            elif v["flag"] == "E":
                note = " <span class=\"note\">e</span>"
            cells.append(f"{v['q'] / 1e6:,.0f}{note}")
        body.append(tr(lab, *cells))
    V["prodcom_table"] = table("EU sold production of phosphate products", "Question: what did EU plants sell, year by year? Eurostat PRODCOM sold production. EU totals with a ± are rounded by Eurostat to the base shown because member states are confidential; e is an estimate; c is confidential. Sold production leaves out what a plant uses itself, such as acid turned into fertiliser on the same site.",
                               ["Product"] + BAL_YEARS, body)
    V["chart_lt"] = figure(svg_lithuania(R), "Lithuania's rock imports from outside the EU, by Russian and other declared origin, beside Lithuania's sold production of DAP. Thousand tonnes of product. "
                           + S("comext", "Eurostat Comext") + " · " + S("prodcom", "Eurostat PRODCOM") + ".")
    rock_pc = {y: pc("rock", y, "EU27") for y in ("2019", "2024")}
    V["pc_rock19"], V["pc_rock24"] = kt(rock_pc["2019"]["q"]), kt(rock_pc["2024"]["q"])
    V["pc_rock_fi19"] = kt(pc("rock", "2019", "FI")["q"])

    # --- episode
    V["chart_prices"] = figure(svg_prices(d, R), "Monthly prices, USD per tonne, nominal. The DAP series is a spot price f.o.b. US Gulf and the rock series f.o.b. North Africa; neither is a European delivered price. "
                               + S("worldbank", "World Bank Pink Sheet") + ", file updated 2 December 2026.")
    body = []
    for m in I["measures"]:
        body.append(tr(date_text(m["date"]), f"{escape(m['who'])}: {escape(m['what'])}. {S(m['source'], m['doc'])}",
                       escape(", ".join(fmt_code(c) for c in m["lines"]) or "none at EU import"), q(m["quote"]), cls=""))
    V["measures_table"] = table("Measures on fertiliser trade, 2021 to 2025", "Question: which phosphate lines did each measure cover? Legal texts; the Russian resolution is an exporter-side quota.",
                                ["Date", "Measure", "CN lines covered at EU import", "Text"], body)
    V["q_ru_1910"], V["q_2025_last"] = q(I["measures"][1]["quote"]), q(I["measures"][-1]["quote_2"])
    V["china1"], V["china2"] = q(I["china"][0]["quote"]), q(I["china"][1]["quote"])
    V["s_china1"], V["s_china2"] = S("china_2021_07", "World Fertilizer (Reuters), 30 July 2021"), S("china_2022_07", "The Poultry Site (Reuters), 15 July 2022")
    body = []
    for h in R["halves"]:
        tot, ma, ru = (R["half"]("31053000", h, o) for o in ("ALL_EXTRA_EU", "MA", "RU"))
        body.append(tr(h.replace("H", " H"), kt(tot), kt(ma), kt(ru), kt(tot - ma - ru)))
    V["dap_half_table"] = table("DAP imports by half-year and origin", "Question: what happened to DAP imports during the episode, and from where? EU-27 imports from outside the EU, thousand tonnes of product.",
                                ["Half-year", "All origins", "Morocco", "Russia", "Other origins"], body)
    V["by_npk_21h1"] = kt(R["half"]("31052090", "2021H1", "BY"))
    V["by_npk_22h1"] = kt(R["half"]("31052090", "2022H1", "BY"))
    V["by_np_21"], V["by_np_22"], V["by_np_23"] = (kt(sum(o["kg"] for o in d["origins"][("31055900", y)] if o["origin"] == "BY")) for y in ("2021", "2022", "2023"))
    V["ru_npk_jun25"], V["ru_npk_jul25"] = kt(R["mon"]("31052010", "2025-06", "RU")), kt(R["mon"]("31052010", "2025-07", "RU"), 1)
    ru_dap26 = sum(R["mon"]("31053000", f"2026-{m:02d}", "RU") for m in range(1, 7))
    V["ru_dap25"] = kt(sum(o["kg"] for o in d["origins"][("31053000", "2025")] if o["origin"] == "RU"))
    V["ru_dap26h1"] = kt(ru_dap26, 1)
    V["dap_half_lo"] = min(R["halves"], key=lambda h: R["half"]("31053000", h, "ALL_EXTRA_EU")).replace("H", " H")
    body = []
    for y in ("2019", "2020", "2021", "2022", "2023", "2024"):
        body.append(tr(y, f"{R['fao_use'][y]:,.0f}", f"{us[y]['t'] / 1e3:,.0f}", f"{us[y]['t'] / P_IN_P2O5 / 1e3:,.0f}", str(us[y]["flagged"])))
    V["use_table"] = table("Mineral phosphate fertiliser used on farms", "Question: did farms use less phosphate during the episode? FAOSTAT agricultural use for the EU-27 (thousand tonnes P2O5, flagged A) and Eurostat consumption of inorganic fertilisers summed over 25 member states that report every year (Cyprus and Malta left out), thousand tonnes P and the same converted to P2O5.",
                           ["Year", "FAOSTAT, kt P2O5", "Eurostat, kt P", "Eurostat, kt P2O5", "Member states with a flagged value"], body)

    # --- beyond
    V["feed_list"] = ", ".join(f"{R['feed'][y] / 1e6:,.0f} ({y})" for y in ("2019", "2021", "2022", "2023", "2024", "2025"))
    rng = {y: (bal[y]["fert_low"], bal[y]["fert_high"], bal[y]["fert"]) for y in ("2021", "2024")}
    V["fr21"] = f"{rng['2021'][2]:,.0f} ({rng['2021'][0]:,.0f} to {rng['2021'][1]:,.0f})"
    V["fr24"] = f"{rng['2024'][2]:,.0f} ({rng['2024'][0]:,.0f} to {rng['2024'][1]:,.0f})"
    cuts = [1 - bal[y]["rock_fao"] / bal[y]["rock"] for y in BAL_YEARS]
    V["fao_rock_lo"], V["fao_rock_hi"] = pct(min(cuts), 0), pct(max(cuts), 0)
    move = max(max(bal[y]["outside_hi"] - bal[y]["outside"], bal[y]["outside"] - bal[y]["outside_lo"]) for y in R["mine_years"])
    V["out_move"] = f"{100 * move:.1f}"
    gr = lambda c: [d["grades"][c][y]["pct"] for y in range(2019, 2024)]
    V["ru_grade"] = f"{min(gr('Russia')):.0f}% to {max(gr('Russia')):.0f}%"
    V["ma_grade"] = f"{min(gr('Morocco')):.0f}% to {max(gr('Morocco')):.0f}%"

    # --- upstream (kept)
    places = {row["country"]: row for row in up["rows"] if row["kind"] == "named"}
    ma, cn = places["Morocco"], places["China"]
    V.update(ma_reserve=pct(ma["reserves_share"]), ma_mine=pct(ma["production_2025_share"]), cn_mine=pct(cn["production_2025_share"]),
             cn_reserve=pct(cn["reserves_share"]), reserve_hhi=hhi_label(up["summary"]["reserves_kt"]["hhi_points"]),
             mine_hhi=hhi_label(up["summary"]["production_2025_kt"]["hhi_points"]))
    V["mine_rows"] = "\n".join(
        f'<tr><th scope="row">{escape(r["country"])}</th><td class="n">{r["reserves_kt"] / 1000:,.2f}</td><td class="n">{r["reserves_share"]:.1%}</td>'
        f'<td class="n">{r["production_2025_kt"] / 1000:,.2f}</td><td class="n">{r["production_2025_share"]:.1%}</td></tr>'
        for r in sorted(places.values(), key=lambda r: -r["reserves_kt"]))
    V["chart_reserves"] = figure(svg_reserves(up), "Shares use the rounded USGS world totals. The figure shows five countries; the table gives all named countries. " + S("usgs", "USGS, Phosphate Rock") + ".")
    # BACI appendix (kept)
    latest = str(trade["years"][-1])
    trows = []
    for code, row in trade["years_data"][latest].items():
        lead = row["exporters"][0]
        trows.append(f'<tr data-trade-code="{code}"><th scope="row">{escape(trade["codes"][code]["title"])} ({code})</th>'
                     f'<td>USD {row["world_usd"] / 1e6:,.1f}m</td><td>{escape(lead["name"])} · {lead["share"]:.1%}</td><td>{escape(LEGACY_BOUNDS[code])}</td></tr>')
    V["trade_rows"], V["trade_year"] = "\n".join(trows), latest
    V["filed"] = (HERE / "filed_2026-11-25.html.in").read_text(encoding="utf-8")
    html = Template((HERE / "article.html.in").read_text(encoding="utf-8")).substitute(V)
    check("$" not in html.replace("US$", "").replace("$(", ""), "an unfilled $name is left in the page")
    return html


def month_text(m):
    names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    return f"{names[int(m[5:7]) - 1]} {m[:4]}"


def date_text(s):
    return f"{int(s[8:10])} {month_text(s[:7])}"


def fmt_code(c):
    ex = c.startswith("ex")
    c = c[2:] if ex else c
    return ("ex " if ex else "") + f"{c[:4]} {c[4:6]}".strip()


# ----------------------------------------------------------------------------------------------- build
def evidence_json(d, R, up, trade):
    bal ={y: {k: (round(v, 1) if isinstance(v, float) and k not in ("outside", "outside_lo", "outside_hi", "finished_share", "rock_dep") else
                   (round(v, 4) if isinstance(v, float) else v)) for k, v in b.items() if k != "outside_if"} for y, b in R["bal"].items()}
    for y, b in R["bal"].items():
        if "outside_if" in b:
            bal[y]["outside_modelled_bracket"] = [round(v, 4) for v in b["outside_if"]]
    latest = str(trade["years"][-1])
    return {
        "title": TITLE, "h1": TITLE, "deck": DECK, "published": True, "version": DATE,
        "chokepoint": dict(CHOKEPOINT),
        "sources": {k: v["url"] for k, v in d["I"]["sources"].items()},
        "units": "thousand tonnes P2O5 unless stated; Modelled where not measured by customs",
        "nutrient_balance_eu27": bal,
        "share_mined_outside_eu_2019_2023": [round(R["out_min"], 4), round(R["out_max"], 4)],
        "finished_share_of_imported_p2o5": [round(R["fs_min"], 4), round(R["fs_max"], 4)],
        "faostat_extra_eu": {y: {k: (round(v, 4) if k == "ratio" else (round(v, 1) if isinstance(v, float) else v)) for k, v in f.items()} for y, f in R["fao"].items()},
        "other_finished_2024": [{"cn8": r["code"], "kt": round(r["kg"] / 1e6, 1), "russia_share": round(r["ru"] / r["kg"], 4),
                                 "kt_p2o5": round(r["p2o5"] / 1e6, 1), "p2o5_measured": r["measured"]} for r in R["of"]],
        "origin_shares_p2o5": {y: {k: round(v, 4) for k, v in s.items() if k != "_total" and v >= 0.01} for y, s in R["osh"].items()},
        "lithuania": {y: {"rock_kt": round(v["all"] / 1e6, 1), "rock_from_russia_kt": round(v["ru"] / 1e6, 1),
                          "dap_sold_production_kt": round(R["pc"]("dap", y, "LT")["q"] / 1e6, 1)} for y, v in R["lt"].items()},
        "measures": d["I"]["measures"],
        "upstream": up,
        "baci_legacy": {"year": int(latest), "products": trade["years_data"][latest]},
        "superseded": {"date": "2026-11-25", "note": "The filed note's DAP scenario, product-group table and FAOSTAT ratio are kept on the page as a dated archive."},
    }


def build():
    d = load()
    R = evaluate(d)
    up = upstream()
    trade = json.loads((OUT / "phosphate_trade.json").read_text(encoding="utf-8"))
    html = render(d, R, up, trade)
    ev = evidence_json(d, R, up, trade)
    (OUT / "phosphate_chain.json").write_text(json.dumps(ev, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (HERE / "phosphate-food-chain.html").write_text(html, encoding="utf-8", newline="\n")
    print(f"wrote phosphate_chain.json and phosphate-food-chain.html: {100 * R['out_min']:.0f}% to {100 * R['out_max']:.0f}% "
          f"of new P2O5 mined outside the EU (2019-2023, Modelled); FAOSTAT net-import ratio {100 * R['fao']['2024']['ratio']:.1f}% (2024)")


if __name__ == "__main__":
    build()
