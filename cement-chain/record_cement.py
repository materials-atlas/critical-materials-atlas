"""Builder of the cement study: reads the study's data files, computes every figure the page prints, stops with a plain
message when a sentence of the page would no longer match the numbers, and writes out/cement_chain.json and
cement-chain.html from article.html.in. Offline; run from the repository root:

    python cement-chain/record_cement.py
"""
from __future__ import annotations

from collections import defaultdict
import csv
from html import escape
import json
from pathlib import Path
import re
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "out" / "cement_chain.json"
TRADE = HERE / "out" / "cement_trade.json"
ARTICLE = HERE / "cement-chain.html"
TEMPLATE = HERE / "article.html.in"
INPUTS = HERE / "evidence_inputs.json"

Y, Y0 = "2025", "2019"
YEARS = [str(y) for y in range(2019, 2026)]
EU = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
GROUPS = {
    "clinker": ["25231000"], "grey": ["25232900"], "white": ["25232100"], "aluminous": ["25233000"], "other_hydraulic": ["25239000"],
    "slag": ["26180000"], "ash": ["26219000"], "gypsum": ["25201000"], "plaster": ["25202000"], "limestone": ["25210000"],
    "petcoke": ["27131100"], "concrete_goods": ["68101110", "68101190", "68101900", "68109100", "68109900"],
    "fibre_cement": ["68114000", "68118100", "68118200", "68118900"], "mortars": ["38245010", "38245090"], "additives": ["38244000"],
}
GROUPS["cement_all"] = GROUPS["clinker"] + GROUPS["grey"] + GROUPS["white"] + GROUPS["aluminous"] + GROUPS["other_hydraulic"]
GROUPS["cements"] = GROUPS["grey"] + GROUPS["white"] + GROUPS["aluminous"] + GROUPS["other_hydraulic"]
LABEL = {"clinker": "Cement clinker (2523 10 00)", "grey": "Grey Portland cement (2523 29 00)", "white": "White Portland cement (2523 21 00)",
         "aluminous": "Aluminous cement (2523 30 00)", "other_hydraulic": "Other hydraulic cements (2523 90 00)",
         "cement_all": "Clinker and all cements (heading 2523)", "slag": "Granulated blast-furnace slag (2618 00 00)",
         "ash": "Other slag and ash, fly ash included (2621 90 00)", "gypsum": "Gypsum and anhydrite (2520 10 00)",
         "plaster": "Plasters (2520 20 00)", "limestone": "Limestone for lime or cement (2521 00 00)",
         "petcoke": "Petroleum coke, not calcined (2713 11 00)", "concrete_goods": "Articles of cement or concrete (6810)",
         "fibre_cement": "Fibre-cement articles (6811)", "mortars": "Mortars and concrete ready to pour (3824 50)",
         "additives": "Prepared additives for cements (3824 40 00)", "cements": "Cements other than clinker (2523 21 to 2523 90)"}
NAMES = {"TR": "Türkiye", "DZ": "Algeria", "EG": "Egypt", "MA": "Morocco", "TN": "Tunisia", "UA": "Ukraine", "SA": "Saudi Arabia",
         "CO": "Colombia", "BA": "Bosnia and Herzegovina", "AL": "Albania", "NO": "Norway", "CH": "Switzerland", "VN": "Viet Nam",
         "BY": "Belarus", "RU": "Russia", "GB": "United Kingdom", "JP": "Japan", "CN": "China", "ID": "Indonesia", "IN": "India",
         "US": "United States", "MX": "Mexico", "MK": "North Macedonia", "XS": "Serbia", "BR": "Brazil", "OM": "Oman", "IL": "Israel",
         "AE": "United Arab Emirates", "MD": "Moldova", "ME": "Montenegro", "XK": "Kosovo", "LB": "Lebanon", "KR": "South Korea",
         "TW": "Taiwan", "PK": "Pakistan", "TH": "Thailand", "MY": "Malaysia", "VE": "Venezuela", "AR": "Argentina", "CA": "Canada",
         "ZA": "South Africa", "DO": "Dominican Republic", "KZ": "Kazakhstan", "PA": "Panama", "GE": "Georgia",
         "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark",
         "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece", "HR": "Croatia", "HU": "Hungary",
         "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands",
         "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia"}
MONTHS = "January February March April May June July August September October November December".split()


# ------------------------------------------------------------------------------------------------ helpers
def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rows(name):
    with open(DATA / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def name(c):
    return NAMES.get(c, c)


def pct(x, places=0):
    v = 100 * x
    if 0 < v < 0.5 and places == 0:
        return "under 1%"
    return f"{v:.{places}f}%"


def mt(t, places=2):
    return f"{t / 1e6:,.{places}f}"


def kt(t):
    return f"{t / 1e3:,.0f}"


def num(x, places=0):
    return f"{x:,.{places}f}"


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def month_text(ym):
    y, m = ym.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def fdate(text):
    t = str(text)[:10]
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", t)
    if m:
        return f"{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    m = re.match(r"(\d{4})-(\d{2})$", t[:7]) if len(t) >= 7 else None
    if m:
        return f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    return str(text)


def acc_date(text):
    """Registry dates as printed (01-SEP-2026, 21-FEB-22) -> 1 September 2026."""
    m = re.match(r"(\d{2})-([A-Z]{3})-(\d{2,4})$", text.strip().upper())
    if not m:
        return text
    mon = [x[:3].upper() for x in MONTHS].index(m.group(2)) + 1
    year = m.group(3) if len(m.group(3)) == 4 else "20" + m.group(3)
    return f"{int(m.group(1))} {MONTHS[mon - 1]} {year}"


def wrap(label, caption, head, body):
    """A table wrapped for phones, with a caption that says the question it answers."""
    num_cls = ' class="n"'
    ths = "".join(f'<th scope="col"{num_cls if n else ""}>{escape(h)}</th>' for h, n in head)
    return (f'  <div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label, quote=True)}">\n'
            f'    <table>\n      <caption>{caption}</caption>\n      <thead><tr>{ths}</tr></thead>\n      <tbody>\n'
            + "\n".join(body) + "\n      </tbody>\n    </table>\n  </div>")


def tr_row(cells, numeric=()):
    out = []
    for i, c in enumerate(cells):
        if i == 0:
            out.append(f'<th scope="row">{c}</th>')
        else:
            out.append(f'<td class="n">{c}</td>' if i in numeric else f"<td>{c}</td>")
    return "        <tr>" + "".join(out) + "</tr>"


# ------------------------------------------------------------------------------------------------ trade record
class Trade:
    def __init__(self):
        self.by = defaultdict(lambda: [0.0, 0.0])
        for r in rows("eu_trade_annual.csv"):
            self.by[(r["code"], r["flow"], r["year"], r["country"])] = [fnum(r["kg"]) / 1000, fnum(r["eur"])]
        self.tot = defaultdict(lambda: [0.0, 0.0])
        for r in rows("eu_totals_annual.csv"):
            self.tot[(r["code"], r["flow"], r["year"], r["scope"])] = [fnum(r["kg"]) / 1000, fnum(r["eur"])]
        self.mon = defaultdict(float)
        self.months = set()
        for r in rows("eu_monthly.csv"):
            self.mon[(r["month"], r["code"], r["origin"])] += fnum(r["kg"]) / 1000
            self.months.add(r["month"])
        self.mem = defaultdict(float)
        for r in rows("eu_members_annual.csv"):
            self.mem[(r["year"], r["member"], r["code"], r["flow"], r["country"])] += fnum(r["kg"]) / 1000
        self.meta = load(DATA / "eurostat_meta.json")
        self.last_month = self.meta["last_month"]

    def tonnes(self, g, flow, y, scope="outside the EU"):
        return sum(self.tot[(c, flow, y, scope)][0] for c in GROUPS[g])

    def value(self, g, flow, y):
        return sum(self.tot[(c, flow, y, "outside the EU")][1] for c in GROUPS[g])

    def listed(self, g, flow, y):
        d = defaultdict(lambda: [0.0, 0.0])
        for (c, f, yy, ctry), (t, v) in self.by.items():
            if c in GROUPS[g] and f == flow and yy == y:
                d[ctry][0] += t
                d[ctry][1] += v
        return d

    def origins(self, g, flow, y, n=None):
        d = self.listed(g, flow, y)
        total = sum(t for t, _ in d.values())
        out = sorted(((c, t, t / total if total else 0.0, v) for c, (t, v) in d.items() if t > 0), key=lambda x: -x[1])
        return out[:n] if n else out

    def share(self, g, flow, y, c):
        d = self.listed(g, flow, y)
        total = sum(t for t, _ in d.values())
        return d[c][0] / total if total else 0.0

    def uv(self, g, y, c, flow="imports"):
        t, v = self.listed(g, flow, y)[c]
        return v / t if t else None

    def span(self, g, origin, first, last):
        return sum(t for (m, c, o), t in self.mon.items() if c in GROUPS[g] and o == origin and first <= m <= last)

    def month(self, g, m, origin="outside the EU"):
        return sum(self.mon[(m, c, origin)] for c in GROUPS[g])

    def members(self, g, flow, y):
        d = defaultdict(float)
        for (yy, mem, c, f, ctry), t in self.mem.items():
            if yy == y and c in GROUPS[g] and f == flow and len(ctry) == 2 and ctry not in EU and ctry not in ("QR", "QV", "QY"):
                d[mem] += t
        return sorted(d.items(), key=lambda x: -x[1])


# ------------------------------------------------------------------------------------------------ evaluate
def evaluate():
    inp = load(INPUTS)
    docs = load(DATA / "documents.json")["documents"]
    src = {**docs, **inp["sources"]}
    tr = Trade()
    plants = load(DATA / "plants_documents.json")
    own = load(DATA / "ownership.json")
    links = load(DATA / "sourcing_links.json")
    carbon = load(DATA / "carbon_rules.json")
    refs = load(DATA / "references.json")
    lines = load(DATA / "customs_lines.json")
    ets = rows("ets_installations.csv")
    prod = rows("prodcom.csv")
    R = {"inputs": inp, "src": src, "trade": tr, "plants": plants, "own": own, "links": links, "carbon": carbon, "refs": refs,
         "lines": lines, "ets": ets, "prodcom": prod}

    # world production (USGS)
    u = inp["usgs_cement"]
    world = u["production"]["World total (rounded)"][1]
    R["usgs_share"] = {k: v[1] / world for k, v in u["production"].items() if not k.startswith("World")}
    capw = u["clinker_capacity"]["World total (rounded)"][1]
    R["usgs_cap_share"] = {k: v[1] / capw for k, v in u["clinker_capacity"].items() if not k.startswith("World")}

    # PRODCOM
    P = defaultdict(dict)
    for r in prod:
        if r["geo"] == "EU27_2020":
            P[(r["code"], r["indicator"])][r["year"]] = (fnum(r["value"]) / 1000, r["flag"])
    R["P"] = P
    R["cement_prod"] = {y: P[("23511210", "sold production quantity")][y][0] + P[("23511290", "sold production quantity")][y][0]
                        for y in YEARS if y in P[("23511210", "sold production quantity")]}

    # EU ETS register (activity codes 29 and 6)
    tot = {y: sum(fnum(r[f"ve_{y}"]) for r in ets) for y in YEARS[:-1]}
    tot[Y] = sum(fnum(r["ve_2025_best"]) for r in ets)
    tot["2025_april"] = sum(fnum(r["ve_2025"]) for r in ets)
    R["ets_total"] = tot
    R["ets_emitting"] = {y: sum(1 for r in ets if fnum(r[f"ve_{y}"]) > 0) for y in YEARS[:-1]}
    R["ets_emitting"][Y] = sum(1 for r in ets if fnum(r["ve_2025_best"]) > 0)
    R["ets_stopped"] = [r for r in ets if fnum(r["ve_2019"]) > 0 and fnum(r["ve_2025_best"]) == 0]
    R["ets_fa_2025"] = sum(fnum(r["fa_2025"]) for r in ets)
    R["ets_meta"] = load(DATA / "ets_meta.json")
    R["ets_lime_named"] = [r for r in ets if r["name_suggests_lime_flag"].strip()]
    R["ets_derived"] = [r for r in ets if r["ve_2025_best_source"].startswith("inference")]
    bycty = defaultdict(lambda: {"n": 0, "e19": 0, "e25": 0, "v19": 0.0, "v24": 0.0, "v25": 0.0})
    for r in ets:
        b = bycty[r["country"]]
        b["n"] += 1
        b["e19"] += fnum(r["ve_2019"]) > 0
        b["e25"] += fnum(r["ve_2025_best"]) > 0
        b["v19"] += fnum(r["ve_2019"])
        b["v24"] += fnum(r["ve_2024"])
        b["v25"] += fnum(r["ve_2025_best"])
    R["ets_by_country"] = dict(bycty)

    # CBAM: Modelled charge per tonne at default values
    dv = {(d["iso"], d["cn"].replace(" ", "")): d for d in carbon["default_values"]}
    R["dv"] = dv
    price = next(p["value"] for p in carbon["prices"] if "Q3 2026" in str(p.get("year")) and p.get("value"))
    R["cbam_price_q3"] = price
    R["cbam_bench"] = 0.666

    def charge(iso, cn, markup=0.10, factor=0.975):
        rec = dv.get((iso, cn))
        if rec is None or rec.get("value") is None:
            rec = dv[("OTHER", cn)]
        e = rec["value"] * (1 + markup)
        net = e - factor * R["cbam_bench"]
        return {"default": rec["value"], "with_markup": e, "net": net, "eur": net * price, "own_value": (iso, cn) in dv and dv[(iso, cn)].get("value") is not None}
    R["charge"] = charge
    checks(R)
    doc_checks(R)
    return R


# ------------------------------------------------------------------------------------------------ checks
def checks(R):
    tr = R["trade"]

    def stop(msg):
        raise SystemExit("cement-chain: " + msg)
    # the listed origins add up to Eurostat's own totals
    for g in ("clinker", "grey", "white", "slag", "gypsum", "petcoke"):
        for y in (Y0, Y):
            listed = sum(t for _, t, _, _ in tr.origins(g, "imports", y))
            if abs(listed - tr.tonnes(g, "imports", y)) > max(1.0, 0.002 * listed):
                stop(f"origins of {g} in {y} no longer add to Eurostat's total")
    clk_net0 = tr.tonnes("clinker", "imports", Y0) - tr.tonnes("clinker", "exports", Y0)
    clk_net = tr.tonnes("clinker", "imports", Y) - tr.tonnes("clinker", "exports", Y)
    if not (clk_net0 < 0 < clk_net):
        stop("the EU is no longer shown as a net exporter of clinker in 2019 and a net importer in 2025; edit the answer.")
    top3 = [c for c, _, _, _ in tr.origins("clinker", "imports", Y, 3)]
    if top3 != ["TR", "DZ", "EG"]:
        stop(f"Türkiye, Algeria and Egypt are no longer the first three origins of clinker in {Y}: {top3}")
    if [c for c, _, _, _ in tr.origins("grey", "imports", Y, 3)] != ["TR", "UA", "TN"]:
        stop("Türkiye, Ukraine and Tunisia are no longer the first three origins of grey cement.")
    if tr.origins("slag", "imports", Y, 1)[0][0] != "CN" or tr.listed("slag", "imports", Y0)["CN"][0] > 10:
        stop("China is no longer the first origin of granulated slag in 2025, or it shipped more than 10 tonnes in 2019.")
    if tr.tonnes("slag", "imports", Y) < 5 * tr.tonnes("slag", "imports", Y0):
        stop("slag imports no longer grew fivefold between 2019 and 2025.")
    last = tr.last_month
    if last != "2026-10":
        stop("the monthly record now ends in " + last + "; edit the months named in the text.")
    a, b = tr.span("clinker", "outside the EU", "2025-01", "2025-10"), tr.span("clinker", "outside the EU", "2026-01", "2026-10")
    if not b < 0.75 * a:
        stop("clinker imports of January to October 2026 are no longer a quarter or more below those of 2025.")
    months = sorted(tr.months)
    clk = {m: tr.month("clinker", m) for m in months}
    if max(clk, key=clk.get) != "2025-12":
        stop("December 2025 is no longer the largest month of clinker imports in the record.")
    if min((v, m) for m, v in clk.items() if m >= "2021-01")[1] != "2026-01":
        stop("January 2026 is no longer the smallest month of clinker imports since 2021.")
    if sum(tr.month("cement_all", m, "BY") for m in months if m >= "2022-07") > 0:
        stop("imports of cement from Belarus recorded after June 2022.")
    if sum(tr.month("cement_all", m, "RU") for m in months if m >= "2022-08") > 1.0:
        stop("more than one tonne of cement from Russia recorded after July 2022.")
    if tr.share("grey", "imports", Y0, "BY") < 0.15:
        stop("Belarus no longer had 15% or more of grey cement imports in 2019.")
    t = R["ets_total"]
    if not (t["2024"] < t["2019"] and R["cement_prod"]["2024"] < R["cement_prod"]["2019"]):
        stop("verified emissions or cement output no longer fell between 2019 and 2024.")
    if (t["2019"] - t["2024"]) / t["2019"] <= (R["cement_prod"]["2019"] - R["cement_prod"]["2024"]) / R["cement_prod"]["2019"]:
        stop("verified emissions no longer fell faster than cement output between 2019 and 2024.")
    if len(R["ets"]) != 259 or len(R["ets_stopped"]) != 15:
        stop("the register no longer holds 259 records, 15 of which stopped reporting emissions.")
    if not 0.40 < R["usgs_share"]["China"] < 0.50:
        stop("China's share of world cement production has left the band the text gives.")
    tr_charge = R["charge"]("TR", "2523100090")["eur"]
    if not tr_charge > tr.uv("clinker", Y, "TR"):
        stop("the Modelled charge on Turkish clinker no longer exceeds its customs value per tonne of 2025.")
    for v in R["own"]["verdicts"]:
        if not v["verdict"].split(" (")[0] in ("independent", "not independent", "cannot be settled"):
            stop("a control verdict outside the three words: " + v["verdict"])
    for L in R["links"]["links"]:
        if L["source"] not in R["src"]:
            stop("a sourcing link cites an unlisted document: " + L["id"])
    for k, q in R["inputs"]["quotes"].items():
        if q["source"] not in R["src"]:
            stop("a quotation cites an unlisted document: " + k)
    if R["ets_fa_2025"] <= R["ets_total"][Y]:
        stop("free allocation of 2025 no longer exceeds the verified emissions of 2025; edit the carbon section.")


def doc_checks(R):
    """Figures that the template prints from documents: each is read again here from the data file that holds it."""
    def stop(msg):
        raise SystemExit("cement-chain: a figure of the text no longer matches its record: " + msg)
    refs, carbon, plants = R["refs"], R["carbon"], R["plants"]

    def val(section, key, field="source"):
        for r in section:
            if r.get(field) == key or key in str(r.get("fact", "")):
                return r
        stop(key)
    scm = refs["scm"]
    want = {0: 17.5e6, 1: 17.8e6, 2: 19.6e6, 3: 20.0e6, 8: 25741000, 9: 1881000, 10: 1936000, 11: 4638000}
    for i, v in want.items():
        if abs((scm[i]["value"] or 0) - v) > 1:
            stop(f"slag or fly ash record {i}")
    if "500 000 tons" not in scm[18]["quote"] or "September 2026" not in scm[17]["quote"]:
        stop("calcined clay statements")
    bm = {r["fact"]: r["value"] for r in carbon["ets"] if r.get("value") is not None}
    if bm.get("EU ETS product benchmark, grey cement clinker, 2021-2025") != 0.693 or bm.get("EU ETS product benchmark, grey cement clinker, 2026-2030") != 0.656:
        stop("ETS benchmarks")
    if not any(r.get("value") == 73.43 for r in carbon["prices"]):
        stop("auction price of 2025")
    if not any(r.get("value") == 0.666 and "clinker" in r["fact"] for r in carbon["cbam"]):
        stop("CBAM benchmark")
    marks = [r for r in carbon["cbam"] if "mark-up shall be 10 % for the year 2026, 20 % for the year 2027 and 30 %" in str(r.get("quote"))]
    if not marks:
        stop("mark-ups")
    sanc = " ".join(r["fact"] for r in carbon["sanctions"])
    for t in ("until 10 July 2022", "until 4 June 2022", "petroleum coke (CN 2713"):
        if t not in sanc:
            stop("sanctions: " + t)
    groups = {g["group"].split(" (")[0]: g for g in plants["groups"]}
    c = groups["Cementir Holding"]["eu_capacity"]
    if (c["DK_grey_mt"], c["DK_white_mt"], c["BE_grey_mt"]) != (2.1, 0.85, 2.3) or groups["Votorantim Cimentos"]["eu_capacity"]["ES_mt"] != 6:
        stop("group capacities")
    if "72% utilization" not in groups["CRH"]["eu_capacity"]["utilisation_note"]:
        stop("CRH utilisation")
    assoc = " ".join(f'{a["fact"]} {a.get("locator", "")}' for a in plants["association"])
    if "Turkey 42.9%" not in assoc:
        stop("association's share of Türkiye")
    rf = refs["references"]
    if [rf[i]["value"] for i in (0, 1, 2, 5, 6, 7, 10, 17)] != [0.3, 3.6, 0.6, 0, 0, 1, 32, 19]:
        stop("reference sources")
    pr = refs["practice"]
    if (pr[3]["value"], pr[9]["value"], pr[11]["value"], pr[20]["value"]) != (0.71, 75, 15, 56):
        stop("practice parameters")
    pc = {r["geo"]: r for r in R["prodcom"] if r["code"] == "23511100" and r["indicator"] == "total production quantity" and r["year"] in ("2021", "2024")}


# ------------------------------------------------------------------------------------------------ chart
def chart_months(R):
    tr = R["trade"]
    ms = [m for m in sorted(tr.months) if m >= "2025-01"]
    vals = [tr.month("clinker", m) for m in ms]
    top = max(vals)
    W, H, left, base = 720, 300, 44, 250
    bw = (W - left - 10) / len(ms)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="ct cd"><title id="ct">EU-27 imports of cement clinker from outside the EU by month, January 2025 to {month_text(ms[-1])}</title>'
           f'<desc id="cd">Thousand tonnes of clinker by month; December 2025 is the largest month and January 2026 the smallest.</desc>']
    for i, (m, v) in enumerate(zip(ms, vals)):
        h = (base - 40) * v / top
        x = left + i * bw
        col = "#15323a" if m < "2026-01" else "#0e7c74"
        out.append(f'<rect x="{x + 2:.1f}" y="{base - h:.1f}" width="{bw - 4:.1f}" height="{h:.1f}" fill="{col}"><title>{month_text(m)}: {kt(v)} thousand tonnes</title></rect>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{base - h - 4:.1f}" font-size="10" text-anchor="middle" fill="#1a1f24">{kt(v)}</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{base + 14}" font-size="10" text-anchor="middle" fill="#1a1f24">{MONTHS[int(m[5:]) - 1][:3]}</text>')
    out.append(f'<line x1="{left}" y1="{base}" x2="{W - 8}" y2="{base}" stroke="#aab5ba"/>')
    out.append(f'<text x="{left}" y="{base + 32}" font-size="11" fill="#1a1f24">2025 (navy)</text><text x="{left + 12 * bw}" y="{base + 32}" font-size="11" fill="#1a1f24">2026 (teal), definitive period of the carbon border charge</text>')
    out.append(f'<text x="4" y="14" font-size="11" fill="#1a1f24">thousand tonnes</text></svg>')
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------ render
def render(R):
    inp, tr, src = R["inputs"], R["trade"], R["src"]
    V = {"title": escape(inp["title"]), "deck": escape(inp["deck"]), "date": inp["date"], "date_text": fdate(inp["date"]),
         "comext_update": fdate(tr.meta["updated"][0][:10]), "last_month_text": month_text(tr.last_month), "y": Y}

    def cite(*keys):
        parts = []
        for k in keys:
            s = src[k]
            parts.append(f'<a href="{escape(s["url"], quote=True)}">{escape(s.get("publisher") or s["title"])}</a>')
        return '<span class="cls">(' + "; ".join(parts) + ")</span>"

    # ---- headline numbers
    imp = {g: {y: tr.tonnes(g, "imports", y) for y in YEARS} for g in GROUPS}
    exp = {g: {y: tr.tonnes(g, "exports", y) for y in YEARS} for g in GROUPS}
    cp = R["cement_prod"]
    clk_o = tr.origins("clinker", "imports", Y)
    grey_o = tr.origins("grey", "imports", Y)
    slag_o = tr.origins("slag", "imports", Y)
    V.update({
        "cem_prod_2024": mt(cp["2024"], 1), "cem_prod_2019": mt(cp["2019"], 1), "cem_prod_2025": mt(cp["2025"], 1),
        "imp_2523_y": mt(imp["cement_all"][Y], 1), "imp_2523_0": mt(imp["cement_all"][Y0], 1),
        "exp_2523_y": mt(exp["cement_all"][Y], 1),
        "clk_imp_0": mt(imp["clinker"][Y0]), "clk_imp_y": mt(imp["clinker"][Y]), "clk_exp_0": mt(exp["clinker"][Y0]), "clk_exp_y": mt(exp["clinker"][Y]),
        "clk_net_0": mt(exp["clinker"][Y0] - imp["clinker"][Y0], 1), "clk_net_y": mt(imp["clinker"][Y] - exp["clinker"][Y], 1),
        "clk_top3": pct(sum(s for _, _, s, _ in clk_o[:3])), "clk_tr": pct(clk_o[0][2]), "clk_dz": pct(clk_o[1][2]), "clk_eg": pct(clk_o[2][2]),
        "grey_imp_0": mt(imp["grey"][Y0]), "grey_imp_y": mt(imp["grey"][Y]), "grey_exp_y": mt(exp["grey"][Y]), "grey_exp_0": mt(exp["grey"][Y0]),
        "grey_tr": pct(grey_o[0][2]), "grey_ua": pct(grey_o[1][2]), "grey_tn": pct(grey_o[2][2]),
        "slag_0": mt(imp["slag"][Y0]), "slag_y": mt(imp["slag"][Y]), "slag_cn": pct(slag_o[0][2]), "slag_jp": pct(slag_o[1][2]),
        "slag_tr": pct(slag_o[2][2]), "slag_id": pct(slag_o[3][2]), "slag_x": f"{imp['slag'][Y] / imp['slag'][Y0]:.1f}",
        "slag_cn_kt": kt(slag_o[0][1]), "slag_cn_uv": num(tr.uv("slag", Y, "CN")), "slag_jp_uv": num(tr.uv("slag", Y, "JP")),
        "slag_exp_y": mt(exp["slag"][Y]), "slag_cn_0": num(tr.listed("slag", "imports", Y0)["CN"][0]),
    })
    ets = R["ets_total"]
    V["ets_0"], V["ets_24"], V["ets_y"] = mt(ets["2019"], 1), mt(ets["2024"], 1), mt(ets[Y], 1)
    V["ets_fall"] = pct((ets["2019"] - ets["2024"]) / ets["2019"])
    V["prod_fall"] = pct((cp["2019"] - cp["2024"]) / cp["2019"])
    V["ets_n"] = str(len(R["ets"]))
    V["ets_e0"], V["ets_ey"] = str(R["ets_emitting"]["2019"]), str(R["ets_emitting"][Y])
    V["ets_stopped_n"] = str(len(R["ets_stopped"]))
    V["ets_april"] = mt(ets["2025_april"], 1)
    V["ets_derived_n"] = str(len(R["ets_derived"]))
    V["ets_lime_n"] = str(len(R["ets_lime_named"]))
    V["ets_lime_mt"] = mt(sum(fnum(r["ve_2025_best"]) for r in R["ets_lime_named"]), 2)
    V["ets_fa_y"] = mt(R["ets_fa_2025"], 1)
    fa24 = R["ets_meta"]["free_allocation"]
    V["ets_per_t_0"] = f'{ets["2019"] / cp["2019"]:.2f}'
    V["ets_per_t_24"] = f'{ets["2024"] / cp["2024"]:.2f}'

    # ---- episode: carbon border charge
    jo = lambda g, y, o="outside the EU": tr.span(g, o, f"{y}-01", f"{y}-10")
    V["clk_jo_25"], V["clk_jo_26"] = mt(jo("clinker", 2025)), mt(jo("clinker", 2026))
    V["clk_jo_ch"] = pct((jo("clinker", 2025) - jo("clinker", 2026)) / jo("clinker", 2025))
    V["grey_jo_25"], V["grey_jo_26"] = mt(jo("grey", 2025)), mt(jo("grey", 2026))
    V["grey_jo_ch"] = pct((jo("grey", 2025) - jo("grey", 2026)) / jo("grey", 2025))
    V["slag_jo_25"], V["slag_jo_26"] = mt(jo("slag", 2025)), mt(jo("slag", 2026))
    V["slag_jo_ch"] = pct((jo("slag", 2025) - jo("slag", 2026)) / jo("slag", 2025))
    V["white_jo_ch"] = pct((jo("white", 2025) - jo("white", 2026)) / jo("white", 2025))
    V["dec25"], V["jan26"] = kt(tr.month("clinker", "2025-12")), kt(tr.month("clinker", "2026-01"))
    V["avg25"] = kt(sum(tr.month("clinker", f"2025-{m:02d}") for m in range(1, 12)) / 11)
    V["chart_months"] = chart_months(R)
    ep = []
    for o in ("TR", "DZ", "EG", "UA", "MA", "TN", "SA", "CN"):
        a, b = jo("clinker", 2025, o), jo("clinker", 2026, o)
        c, d = jo("grey", 2025, o), jo("grey", 2026, o)
        if max(a, b, c, d) < 20000:
            continue
        ep.append(tr_row([name(o), kt(a), kt(b), kt(c), kt(d)], numeric=(1, 2, 3, 4)))
    ep.append(tr_row(["All origins outside the EU", kt(jo("clinker", 2025)), kt(jo("clinker", 2026)), kt(jo("grey", 2025)), kt(jo("grey", 2026))], numeric=(1, 2, 3, 4)))
    V["t_episode"] = wrap("Clinker and grey cement imports by origin before and under the carbon border charge",
                          f"Question: from which origins did clinker and grey cement imports fall once the definitive period began? EU-27 imports from outside the EU, thousand tonnes of goods, January to October of 2025 and of 2026; origins shipping 20,000 tonnes or more in one of the four cells. Eurostat, update of {V['comext_update']}.",
                          [("Origin", False), ("Clinker, Jan-Oct 2025", True), ("Clinker, Jan-Oct 2026", True), ("Grey cement, Jan-Oct 2025", True), ("Grey cement, Jan-Oct 2026", True)], ep)
    V["clk_tr_jo"] = f'{kt(jo("clinker", 2025, "TR"))} to {kt(jo("clinker", 2026, "TR"))}'
    V["clk_eg_jo"] = f'{kt(jo("clinker", 2025, "EG"))} to {kt(jo("clinker", 2026, "EG"))}'
    V["clk_dz_jo"] = f'{kt(jo("clinker", 2025, "DZ"))} to {kt(jo("clinker", 2026, "DZ"))}'
    if not (jo("grey", 2026, "TR") > jo("grey", 2025, "TR") and jo("grey", 2026, "UA") < jo("grey", 2025, "UA")):
        raise SystemExit("cement-chain: Turkish grey cement no longer rose and Ukrainian no longer fell in January to October 2026; edit the episode paragraph.")
    V["grey_tr_jo"] = f'{kt(jo("grey", 2025, "TR"))} to {kt(jo("grey", 2026, "TR"))}'
    V["grey_ua_jo"] = f'{kt(jo("grey", 2025, "UA"))} to {kt(jo("grey", 2026, "UA"))}'
    V["slag_cn_jo"] = f'{kt(jo("slag", 2025, "CN"))} to {kt(jo("slag", 2026, "CN"))}'

    # ---- sanctions episode
    V["by_grey_0"] = pct(tr.share("grey", "imports", Y0, "BY"))
    V["by_grey_kt0"] = kt(tr.listed("grey", "imports", Y0)["BY"][0])
    V["ru_grey_0"] = pct(tr.share("grey", "imports", Y0, "RU"), 1)
    V["ua_grey_0"] = pct(tr.share("grey", "imports", Y0, "UA"))
    V["ua_grey_kt_0"] = kt(tr.listed("grey", "imports", Y0)["UA"][0])
    V["ua_grey_kt_y"] = kt(tr.listed("grey", "imports", Y)["UA"][0])
    V["tn_grey_0"] = pct(tr.share("grey", "imports", Y0, "TN"))
    V["ru_after_kg"] = num(1000 * sum(tr.month("cement_all", m, "RU") for m in sorted(tr.months) if m >= "2022-08"))
    V["by_last"] = month_text(max(m for m in tr.months if tr.month("cement_all", m, "BY") > 0))

    # ---- annual trade table
    def yrow(label, g):
        cells = [label] + [mt(imp[g][y]) for y in ("2019", "2021", "2023", "2024", Y)] + [mt(exp[g][y]) for y in ("2019", Y)]
        return tr_row(cells, numeric=tuple(range(1, 8)))
    body = [yrow(LABEL[g], g) for g in ("clinker", "grey", "white", "aluminous", "other_hydraulic", "slag", "ash", "gypsum", "limestone", "petcoke")]
    V["t_annual"] = wrap("EU trade in the cement chain by year",
                         f"Question: how much of each product of the chain does the EU buy from and sell to countries outside the EU, and how has it changed since 2019? EU-27 imports (five years) and exports (two years) with countries outside the EU, million tonnes of goods. Eurostat Comext, update of {V['comext_update']}.",
                         [("Product (CN line)", False), ("Imports 2019", True), ("Imports 2021", True), ("Imports 2023", True), ("Imports 2024", True), (f"Imports {Y}", True), ("Exports 2019", True), (f"Exports {Y}", True)], body)

    # ---- origins with unit values
    def orow(g, k=6):
        out = []
        for c, t, s, v in tr.origins(g, "imports", Y, k):
            out.append(tr_row([escape(LABEL[g].split(" (")[0]), name(c), kt(t), pct(s, 1), num(v / t)], numeric=(2, 3, 4)))
        return out
    body = orow("clinker") + orow("grey") + orow("white", 4) + orow("slag") + orow("ash", 3) + orow("gypsum", 3) + orow("petcoke", 2)
    V["t_origins"] = wrap("Origins of EU imports with value per tonne",
                          f"Question: who ships each product to the EU, and at what value per tonne? EU-27 imports from outside the EU in {Y}: thousand tonnes of goods, share of the mass of EU imports of that product from outside the EU, and customs value per tonne in euros (a signal of grade, form and freight, not a price). Eurostat Comext.",
                          [("Product", False), ("Origin", False), ("Thousand tonnes", True), ("Share of the mass of imports", True), ("Euros per tonne", True)], body)
    V["uv_clk_tr"], V["uv_clk_dz"], V["uv_clk_eg"] = num(tr.uv("clinker", Y, "TR")), num(tr.uv("clinker", Y, "DZ")), num(tr.uv("clinker", Y, "EG"))
    V["uv_grey_tr"], V["uv_white_tr"] = num(tr.uv("grey", Y, "TR")), num(tr.uv("white", Y, "TR"))
    V["uv_white_all"] = num(tr.value("white", "imports", Y) / imp["white"][Y])
    V["uv_grey_all"] = num(tr.value("grey", "imports", Y) / imp["grey"][Y])
    V["uv_clk_all"] = num(tr.value("clinker", "imports", Y) / imp["clinker"][Y])
    V["uv_alu_all"] = num(tr.value("aluminous", "imports", Y) / imp["aluminous"][Y])

    # ---- cross-check with the association's summary of the same Eurostat record
    tr_share_all = tr.share("cement_all", "imports", Y, "TR")
    V["tr_all"] = pct(tr_share_all, 1)
    V["ua_all"] = pct(tr.share("cement_all", "imports", Y, "UA"), 1)
    V["dz_all"] = pct(tr.share("cement_all", "imports", Y, "DZ"), 1)
    V["eg_all"] = pct(tr.share("cement_all", "imports", Y, "EG"), 1)

    # ---- member states
    mem = defaultdict(float)
    for g in ("clinker", "cements"):
        for m, t in tr.members(g, "imports", Y):
            mem[(g, m)] += t
    ms = sorted({m for (_, m) in mem}, key=lambda m: -(mem[("clinker", m)] + mem[("cements", m)]))
    total_c, total_k = imp["clinker"][Y], imp["cements"][Y]
    body = [tr_row([name(m), kt(mem[("clinker", m)]), pct(mem[("clinker", m)] / total_c), kt(mem[("cements", m)]), pct(mem[("cements", m)] / total_k)], numeric=(1, 2, 3, 4)) for m in ms[:10]]
    V["t_members"] = wrap("Member states importing clinker and cement from outside the EU",
                          f"Question: where in the EU do clinker and cement from outside the EU land? Imports of each member state from countries outside the EU in {Y}, thousand tonnes of goods and share of the mass of EU-27 imports of that product from outside the EU; the ten largest. Eurostat Comext.",
                          [("Member state", False), ("Clinker, thousand tonnes", True), ("Share of EU clinker imports", True), ("Cements, thousand tonnes", True), ("Share of EU cement imports", True)], body)
    def three(g):
        top = [name(m) for m, _ in sorted(((m, mem[(g, m)]) for m in ms), key=lambda x: -x[1])[:3]]
        return f"{top[0]}, {top[1]} and {top[2]}"
    V["mem_top_clk"], V["mem_top_cem"] = three("clinker"), three("cements")

    # ---- three layers
    us = R["usgs_share"]
    links = R["links"]["links"]

    def nl(stage):
        return sum(1 for L in links if stage in L["stage"])
    g = inp["usgs_gypsum"]["production"]
    gw = g["World total (rounded)"]
    lay = [
        ("Limestone (2521 00 00)", "Not tabulated by country for cement-grade stone (USGS refers to its lime and crushed stone chapters).",
         f'{mt(imp["limestone"][Y])} million tonnes imported and {mt(exp["limestone"][Y])} million exported in {Y}; the EU critical raw materials study of 2023 gives an import reliance of 0% for limestone.', "0"),
        ("Clinker (2523 10 00)", f'China {pct(R["usgs_cap_share"]["China"])}, India {pct(R["usgs_cap_share"]["India"])}, Viet Nam {pct(R["usgs_cap_share"]["Vietnam"])} and Türkiye {pct(R["usgs_cap_share"]["Turkey"], 1)} of world clinker capacity, 2025 (USGS estimate)',
         f'Türkiye {V["clk_tr"]}, Algeria {V["clk_dz"]}, Egypt {V["clk_eg"]}; China {pct(tr.share("clinker", "imports", Y, "CN"))}', str(nl("clinker"))),
        ("Grey and other cements (2523 21 to 2523 90)", f'China {pct(us["China"])}, India {pct(us["India"])}, Viet Nam {pct(us["Vietnam"], 1)} and Türkiye {pct(us["Turkey"], 1)} of world cement production, 2025 (USGS estimate)',
         f'Grey cement: Türkiye {V["grey_tr"]}, Ukraine {V["grey_ua"]}, Tunisia {V["grey_tn"]}; China {pct(tr.share("grey", "imports", Y, "CN"))}', str(nl("cement"))),
        ("Granulated blast-furnace slag (2618 00 00)", f'Not published by country; world iron slag {inp["usgs_slag"]["world_iron_slag_2025_mt"][0]} to {inp["usgs_slag"]["world_iron_slag_2025_mt"][1]} million tonnes in 2025 (USGS estimate)',
         f'China {V["slag_cn"]}, Japan {V["slag_jp"]}, Türkiye {V["slag_tr"]}, Indonesia {V["slag_id"]}', str(nl("slag"))),
        ("Natural gypsum (2520 10 00)", f'Iran {pct(g["Iran"] / gw)}, Oman {pct(g["Oman"] / gw)}, China {pct(g["China"] / gw, 1)}, Spain {pct(g["Spain"] / gw, 1)} of world mine production, 2025 (USGS estimate)',
         f'Morocco {pct(tr.share("gypsum", "imports", Y, "MA"))}, United Kingdom {pct(tr.share("gypsum", "imports", Y, "GB"))}, Türkiye {pct(tr.share("gypsum", "imports", Y, "TR"))}', str(nl("gypsum"))),
        ("Petroleum coke for kilns (2713 11 00)", "Not tabulated by USGS.", f'United States {pct(tr.share("petcoke", "imports", Y, "US"))}', str(nl("fuels"))),
    ]
    R["three_layers"] = {"year": Y, "rows": [{"stage": a, "layer1_world": b, "layer2_eu_imports": c, "layer3_links": int(d)} for a, b, c, d in lay]}
    V["t_layers"] = wrap("World production, EU imports and documented links by stage",
                         f"Question: at each stage of the chain, does the concentration of world production reach the EU? Layer 1: shares of world production or capacity with year, unit and source; layer 2: shares of the mass of EU-27 imports from outside the EU in {Y} by declared origin (Eurostat); layer 3: number of statements in documents that name a seller, a buyer or an owner (the sourcing links file).",
                         [("Stage and customs line", False), ("Layer 1: share of world production", False), (f"Layer 2: share of EU imports, {Y}", False), ("Layer 3: documented links", True)],
                         [tr_row([escape(a), escape(b), escape(c), d], numeric=(3,)) for a, b, c, d in lay])
    V["cn_cem_share"] = pct(us["China"])
    V["cn_cap_share"] = pct(R["usgs_cap_share"]["China"])
    V["cn_2523_share"] = pct(tr.share("cement_all", "imports", Y, "CN"))
    V["eu_world_share"] = pct(cp["2024"] / (inp["usgs_cement"]["production"]["World total (rounded)"][0] * 1000), 1)

    # ---- links table
    body = []
    for L in links:
        q = escape(L["quote"]) + (f' <span class="cls">[{escape(L["translation"])}]</span>' if L.get("translation") else "")
        body.append(tr_row([escape(L["stage"]), escape(L["buyer"]), f'{escape(L["seller"])} ({escape(L["seller_country"])})',
                            f'{escape(L["relation"])}; {escape(L["period"])}; {escape(L["share"])}',
                            f'“{q}” {cite(L["source"])} <span class="cls">{escape(L["class"])}</span>']))
    V["t_links"] = wrap("Documented sourcing links of the cement chain",
                        "Question: which named seller is documented as supplying or owning which named buyer in the EU? One row for each statement: stage, buyer, seller or owner with its country, the relation with its period and volume as stated, and the words of the document with its class. A row is a statement, not a volume; a percentage in a row is a share of the firm or of the quantity that the row names.",
                        [("Stage", False), ("Buyer or owned firm", False), ("Seller or owner", False), ("Relation, period, volume", False), ("Document and class", False)], body)
    V["n_links"] = str(len(links))
    V["n_links_named_eu_buyer"] = str(sum(1 for L in links if L["europe"] and not L["buyer"].startswith("none named")))
    V["n_links_tr"] = str(sum(1 for L in links if "Türkiye" in L["seller_country"]))
    V["n_links_silent"] = str(sum(1 for L in links if L["relation"] == "customers not named"))

    # ---- ownership
    own = R["own"]
    body = []
    for o in own["owners"]:
        if o["country"] not in ("TR", "EG", "DZ", "MA", "TN", "UA"):
            continue
        sh = "sold" if o.get("share_pct") == 0 else ("not stated" if o.get("share_pct") is None else f'{o["share_pct"]:g}% of the firm')
        body.append(tr_row([name(o["country"]), escape(o["company"]), escape(o["owner"]), sh, "yes" if o.get("eu_group") else "no",
                            f'{escape(fdate(o.get("date", "")))} {cite(o["source"])}']))
    V["t_owners"] = wrap("Owners of plants in the countries that ship clinker and cement to the EU",
                         "Question: who owns the plants in the origins that ship clinker and cement to the EU? One row for each holding stated in the owner's or the company's own document: the country of the plant, the company, its owner, the owner's share of the firm, whether the owner is a group that also runs cement plants in the EU, and the date of the document.",
                         [("Country", False), ("Company", False), ("Owner", False), ("Owner's share of the firm", False), ("Group with EU plants", False), ("Date and document", False)], body)
    body = []
    for v in own["verdicts"]:
        body.append(tr_row([name(v["origin"]), escape(v["verdict"]), escape(v["basis"]), escape(v["would_settle"])]))
    V["t_verdicts"] = wrap("Control verdict by origin",
                           "Question: is the supply that each origin ships to the EU independent of the groups that own the EU's own plants? One verdict per origin from the documents read: independent, not independent, or cannot be settled, with what the verdict rests on and the document that would settle it. A percentage in a row is a share of the firm, or of the exports, that the row names.",
                           [("Origin", False), ("Verdict", False), ("What it rests on", False), ("Document that would settle it", False)], body)
    ex = {(e["country"], e["company"][:18], e["year"]): e for e in own["exports"]}
    tr_exp_cimsa = next(e for e in own["exports"] if e["source"] == "cimsa_4q25" and e.get("value"))["value"]
    tr_exp_tuik = next(e for e in own["exports"] if e["source"] == "akcansa_iar25" and e.get("value") and e["value"] > 1e7)["value"]
    eu_from_tr = tr.listed("cement_all", "imports", Y)["TR"][0]
    V["tr_exports_mt"] = f"{tr_exp_cimsa:.1f}"
    V["tr_exports_tuik"] = mt(tr_exp_tuik, 2)
    V["eu_from_tr"] = mt(eu_from_tr, 2)
    V["eu_share_tr_exports"] = pct(eu_from_tr / (tr_exp_cimsa * 1e6))
    eg_exp = next(e for e in own["exports"] if e["country"] == "EG" and e.get("value") and e["value"] > 1e6)["value"]
    eu_from_eg = tr.listed("cement_all", "imports", Y)["EG"][0]
    V["eg_exports_mt"] = mt(eg_exp, 0)
    V["eu_from_eg"] = mt(eu_from_eg, 2)
    V["eu_share_eg_exports"] = pct(eu_from_eg / eg_exp)
    V["eu_from_dz"] = mt(tr.listed("cement_all", "imports", Y)["DZ"][0], 2)
    V["eu_from_dz_24"] = mt(tr.listed("cement_all", "imports", "2024")["DZ"][0], 2)

    # ---- plants: ETS register
    byc = R["ets_by_country"]
    body = [tr_row([name(c), str(b["n"]), str(b["e19"]), str(b["e25"]), mt(b["v19"]), mt(b["v24"]), mt(b["v25"])], numeric=(1, 2, 3, 4, 5, 6))
            for c, b in sorted(byc.items(), key=lambda x: -x[1]["v24"])]
    body.append(tr_row(["EU-27", V["ets_n"], V["ets_e0"], V["ets_ey"], mt(ets["2019"]), mt(ets["2024"]), mt(ets[Y])], numeric=(1, 2, 3, 4, 5, 6)))
    V["t_ets"] = wrap("EU ETS cement clinker installations by member state",
                      f"Question: how many kilns does each member state have on the official register, and how many still emit? Installations of the EU Emissions Trading System whose main activity is the production of cement clinker (code 29, with the older code 6 that mixes cement clinker and lime), with the number of records, the number with verified emissions above zero in 2019 and in {Y}, and verified emissions in million tonnes of CO2-equivalent. Union Registry files of April and October 2026; {Y} completed from the October compliance file for {V['ets_derived_n']} installations missing from the April file.",
                      [("Member state", False), ("Records", True), ("Emitting 2019", True), (f"Emitting {Y}", True), ("Verified emissions 2019", True), ("2024", True), (Y, True)], body)
    docs_events = {"1091": ("Beffes", "production stopped January 2025, closed November 2025"),
                   "1061": ("Villiers-au-Bouin", "production stopped January 2025, closed November 2025"),
                   "111": ("Hannover", "clinker production ceased in 2025")}
    body = []
    for r in sorted(R["ets_stopped"], key=lambda r: (r["country"], r["installation_name"])):
        doc = docs_events.get(r["installation_id"])
        last_year = max((y for y in YEARS if fnum(r.get(f"ve_{y}", 0)) > 0), default="")
        acc = r["account_closure_compliance_2025_file"] or r["account_closure"]
        acc = "open" if acc.startswith("OPEN") else ("closed " + acc_date(acc) if acc else "not in the October file")
        body.append(tr_row([name(r["country"]), escape(r["installation_name"]), escape(r["operator"]), kt(fnum(r["ve_2019"])), last_year, escape(acc),
                            escape(f"{doc[0]}: {doc[1]} (company statement; matched by name and operator)") if doc else "registry record only"], numeric=(3,)))
    V["t_stopped"] = wrap("Kilns that stopped reporting emissions between 2019 and 2025",
                          f"Question: which kilns on the register emitted in 2019 and no longer in {Y}? Records with verified emissions in 2019 and none in {Y}: thousand tonnes of CO2-equivalent in 2019, the last year with emissions above zero, the state of the registry account, and what a company document says where one was read.",
                          [("Member state", False), ("Installation, as printed", False), ("Operator", False), ("Emissions 2019, kt", True), ("Last year above zero", False), ("Registry account", False), ("Document", False)], body)
    ev = []
    E = {r["installation_id"]: r for r in R["ets"]}
    match = {"Beffes": "1091", "Villiers-au-Bouin": "1061", "Hanover": "111", "Geseke": "89"}
    for e in R["plants"]["events"]:
        keys = [(k, v) for k, v in match.items() if k in e["site"]]
        reg = "; ".join(f'{k}: {kt(fnum(E[v]["ve_2024"]))} kt in 2024, {kt(fnum(E[v]["ve_2025_best"]))} kt in {Y}' for k, v in keys)
        ev.append(tr_row([escape(fdate(e["date"])), name(e["country"]), escape(e["site"]), escape(e["event"]), reg or "not matched",
                          f'{cite(e["source"])} <span class="cls">{escape(e["class"])}</span>']))
    V["t_events"] = wrap("Dated events at EU cement plants",
                         "Question: which closures, cuts, sales and new kilns do company documents record since 2019, and does the emissions register agree? One row for each event, with the date, the plant, what the document says, the verified emissions of the matching installation where it was matched by name and operator, and the document with its class. A percentage in a row is a share of the firm or of the quantity that the row names.",
                         [("Date", False), ("Member state", False), ("Plant", False), ("Event", False), ("Register, CO2-equivalent", False), ("Document", False)], ev)
    # projects (Commission's fact sheets only, one row a project)
    pr = [p for p in R["plants"]["projects"] if p["source"].startswith("if_fiche")]
    st = defaultdict(lambda: [0, 0.0])
    body = []
    for p in sorted(pr, key=lambda p: (p["status"], p["country"])):
        st[p["status"]][0] += 1
        st[p["status"]][1] += p.get("co2_t_per_year") or 0
        body.append(tr_row([name(p["country"]), escape(p["site"]), escape(p["operator"]), escape(p["project"]), escape(p["funding"]),
                            "not stated" if not p.get("co2_t_per_year") else kt(p["co2_t_per_year"]), escape(p["status"]), cite(p["source"])]))
    V["t_projects"] = wrap("Innovation Fund projects at EU cement plants",
                           "Question: which carbon capture and low-clinker projects at EU cement plants have public funding, and how far are they? One row for each project in the Commission's fact sheets: plant, operator, project, call, the capture capacity in thousand tonnes of CO2 a year where the sheet states it, and its status (a running grant is counted as announced: a grant is not a built plant; a terminated grant as cancelled).",
                           [("Member state", False), ("Plant", False), ("Operator", False), ("Project", False), ("Call and status in the Commission's table", False), ("Capture, kt CO2 a year", False), ("Status", False), ("Document", False)], body)
    V["n_projects"] = str(len(pr))
    V["n_proj_announced"] = str(st["announced"][0])
    V["n_proj_cancelled"] = str(st["cancelled"][0])
    gz = next(p for p in R["plants"]["projects"] if p["source"] == "hm_pr_2026_10_22")
    V["gezero_date"] = fdate(gz["status_date"])
    # capacity published by groups against output (scope against scope)
    groups = {g["group"].split(" (")[0]: g for g in R["plants"]["groups"]}
    bz = groups["Buzzi"]
    cap, outp = bz["eu_capacity"]["by_segment_mt"], bz["eu_output"]
    seg = {"IT": "Italy", "DE_LU_NL": "Germany, Luxembourg and the Netherlands", "PL": "Poland", "CZ_SK": "Czechia and Slovakia"}
    body = []
    for k, lab in seg.items():
        o = outp[k]["2025"] / 1000
        body.append(tr_row([lab, f"{cap[k]:.1f}", f"{o:.2f}", pct(o / cap[k])], numeric=(1, 2, 3)))
    V["t_buzzi"] = wrap("One group's cement capacity against its cement output",
                        "Question: how far is stated capacity from output, when both come from the same company and the same scope? Buzzi's cement production capacity (million tonnes a year, as printed, basis not further defined) and its cement production in 2025 (million tonnes), by segment, and output as a share of that capacity. Company statement.",
                        [("Segment", False), ("Capacity, Mt a year", True), ("Output 2025, Mt", True), ("Output as a share of capacity", True)], body)
    V["bz_it_util"] = pct(outp["IT"]["2025"] / 1000 / cap["IT"])
    hm = groups["Heidelberg Materials"]["eu_capacity"]
    V["hm_eu_cap"] = f'{hm["eu27_sum_computed"]:.1f}'
    V["vicat_fr"] = f'{groups["Vicat"]["eu_capacity"]["FR_mt"]:.1f}'
    V["crh_util"] = "72%"
    # association figures
    assoc = {a["fact"]: a for a in R["plants"]["association"]}
    V["ce_prod_ar"] = mt(assoc["EU-27 cement production 2024 (activity report)"]["value"], 1)
    V["ce_prod_kf"] = mt(assoc["EU-27 cement production 2024 (key facts leaflet)"]["value"], 1)
    V["ce_cons"] = mt(assoc["EU-27 cement consumption 2024"]["value"], 1)
    V["ce_plants"] = str(int(assoc["Number of cement plants in the EU-27 (count; association cites International Cement Review and EU ETS as source)"]["value"]))
    V["ce_imp"] = mt(assoc["EU-27 imports of cement + clinker 2025 (Eurostat via association)"]["value"], 1)

    # ---- reconciliation table
    P = R["P"]
    body = []
    for y in ("2019", "2021", "2022", "2023", "2024", Y):
        clinker_pc = P[("23511100", "total production quantity")].get(y, (0, ""))[0]
        body.append(tr_row([y, mt(cp[y], 1) if y in cp else "", mt(ets[y], 1), str(R["ets_emitting"][y]), mt(clinker_pc, 1),
                            mt(imp["clinker"][y] - exp["clinker"][y], 2), f'{ets[y] / cp[y]:.2f}' if y in cp else ""], numeric=(1, 2, 3, 4, 5, 6)))
    V["t_recon"] = wrap("Cement output, kiln emissions and clinker trade by year",
                        f"Question: do the EU's cement output, the emissions of its kilns and its clinker trade move together? EU-27 sold production of cement (Portland and other hydraulic, PRODCOM, million tonnes; {Y} partly rounded by Eurostat), verified emissions of the clinker installations (million tonnes of CO2-equivalent; {Y} completed from the compliance file), installations emitting, PRODCOM's total production of clinker (million tonnes; eight member states confidential, see below), net imports of clinker from outside the EU (million tonnes; negative is net exports) and verified emissions per tonne of cement sold (tonnes of CO2-equivalent, a division across two scopes).",
                        [("Year", False), ("Cement sold, Mt", True), ("Kiln emissions, Mt CO2e", True), ("Installations emitting", True), ("Clinker, PRODCOM, Mt", True), ("Net clinker imports, Mt", True), ("Emissions per tonne of cement", True)], body)
    V["pc_clk_24"] = mt(P[("23511100", "total production quantity")]["2024"][0], 1)
    V["pc_clk_ratio"] = pct(P[("23511100", "total production quantity")]["2024"][0] / cp["2024"])

    # ---- carbon rules
    cb = R["carbon"]
    fac = [r for r in cb["cbam"] if str(r.get("unit", "")).startswith("percent of free allocation")]
    fac = [r for r in sorted(fac, key=lambda r: str(r["year"])) if r["value"]]
    V["cbam_factors"] = f'{fac[0]["value"]:g}% of the benchmark allocation in {fac[0]["year"]}, then ' + ", ".join(f'{r["value"]:g}% in {r["year"]}' for r in fac[1:])
    ch = R["charge"]
    body = []
    for o in ("TR", "DZ", "EG", "UA", "TN", "MA", "BA", "AL", "GB"):
        c1 = ch(o, "2523100090")
        c2 = ch(o, "25232900")
        uvc = tr.uv("clinker", Y, o) if tr.listed("clinker", "imports", Y)[o][0] >= 20000 else None
        body.append(tr_row([name(o) + ("" if c1["own_value"] else " (no own value: “other countries”)"), f'{c1["default"]:.2f}', f'{c1["net"]:.2f}', num(c1["eur"]),
                            num(uvc) if uvc else "under 20,000 t imported", f'{c2["default"]:.2f}', num(c2["eur"])], numeric=(1, 2, 3, 4, 5, 6)))
    V["t_cbam"] = wrap("Modelled carbon border charge per tonne by origin",
                       f"Question: what would the carbon border charge add per tonne of grey clinker and grey Portland cement in 2026 if the importer used the default values? Modelled: the legal default value (tonnes of CO2-equivalent per tonne of good, direct and indirect, before the 10% mark-up of 2026), the certificates per tonne after the mark-up less the free-allocation adjustment (97.5% of the CBAM benchmark of 0.666 tonne per tonne), the cost at the certificate price of the third quarter of 2026 (EUR {R['cbam_price_q3']:.2f} per tonne of CO2-equivalent), and the customs value per tonne of the origin's clinker in {Y}. An importer who declares verified actual emissions pays on those instead.",
                       [("Origin", False), ("Clinker default value", True), ("Certificates per tonne", True), ("Charge, EUR per tonne of clinker", True), (f"Customs value of clinker {Y}, EUR per tonne", True), ("Grey cement default value", True), ("Charge, EUR per tonne of cement", True)], body)
    c_tr = ch("TR", "2523100090")
    V["cbam_tr_eur"], V["cbam_tr_dv"] = num(c_tr["eur"]), f'{c_tr["default"]:.2f}'
    V["cbam_eg_eur"], V["cbam_dz_eur"] = num(ch("EG", "2523100090")["eur"]), num(ch("DZ", "2523100090")["eur"])
    V["cbam_tn_eur"] = num(ch("TN", "2523100090")["eur"])
    V["cbam_tr_2030"] = num((c_tr["default"] * 1.30 - 0.515 * 0.666) * R["cbam_price_q3"])
    V["cbam_price"] = f'{R["cbam_price_q3"]:.2f}'
    V["fa_value_25"] = num(0.693 * 73.43, 1)

    # ---- inside goods (Modelled)
    f = inp["factors"]
    goods = [("concrete_goods", f["concrete_goods_kg_cement_per_t"]["low"] / 1000, f["concrete_goods_kg_cement_per_t"]["central"] / 1000, f["concrete_goods_kg_cement_per_t"]["high"] / 1000),
             ("fibre_cement", f["fibre_cement_share"]["low"], f["fibre_cement_share"]["central"], f["fibre_cement_share"]["high"]),
             ("mortars", f["mortar_share"]["low"], f["mortar_share"]["central"], f["mortar_share"]["high"])]
    body = []
    tot_in = [0.0, 0.0, 0.0]
    tot_out = [0.0, 0.0, 0.0]
    for g, lo, ce, hi in goods:
        i, e = imp[g][Y], exp[g][Y]
        for k, fct in enumerate((lo, ce, hi)):
            tot_in[k] += i * fct
            tot_out[k] += e * fct
        body.append(tr_row([escape(LABEL[g]), kt(i), kt(e), f"{lo:.3f} / {ce:.3f} / {hi:.3f}", f"{kt(i * lo)} / {kt(i * ce)} / {kt(i * hi)}", f"{kt(e * lo)} / {kt(e * ce)} / {kt(e * hi)}"], numeric=(1, 2)))
    body.append(tr_row(["Total", kt(sum(imp[g][Y] for g, *_ in goods)), kt(sum(exp[g][Y] for g, *_ in goods)), "",
                        " / ".join(kt(x) for x in tot_in), " / ".join(kt(x) for x in tot_out)], numeric=(1, 2)))
    V["t_inside"] = wrap("Cement inside imported and exported goods",
                         f"Question: how much cement enters and leaves the EU inside goods made of cement, beside cement itself? Modelled: EU-27 trade with countries outside the EU in {Y} (thousand tonnes of goods), the tonnes of cement per tonne of goods on low, central and high sourced factors, and the cement inside, thousand tonnes, on each factor (one factor changed at a time).",
                         [("Goods (CN)", False), ("Imports, kt", True), ("Exports, kt", True), ("Cement per tonne of goods: low / central / high", False), ("Cement in imports, kt", False), ("Cement in exports, kt", False)], body)
    V["in_lo"], V["in_ce"], V["in_hi"] = kt(tot_in[0]), kt(tot_in[1]), kt(tot_in[2])
    V["out_ce"] = kt(tot_out[1])
    V["in_vs_direct"] = pct(tot_in[1] / imp["cements"][Y], 1)
    ck = f["clinker_in_cement"]
    cem_imp = imp["cements"][Y]
    V["clk_in_cem_lo"], V["clk_in_cem_mid"], V["clk_in_cem_hi"] = mt(cem_imp * ck["world_2022"]), mt(cem_imp * ck["europe_2021"]), mt(cem_imp * ck["cem1_min"])
    V["cem_imp_y"] = mt(cem_imp)
    V["clk_total_lo"] = mt(imp["clinker"][Y] + cem_imp * ck["world_2022"], 1)
    V["clk_total_hi"] = mt(imp["clinker"][Y] + cem_imp * ck["cem1_min"], 1)

    # ---- customs lines
    want = ["25231000", "25232100", "25232900", "25233000", "25239000", "26180000", "26219000", "25201000", "25210000", "27131100", "68109100", "68114000", "38245010"]
    mixes = {"25231000": "Grey and white clinker; TARIC splits it at ten digits (white 2523 10 00 10, other 2523 10 00 90), as the CBAM default values do.",
             "25232100": "White cement of any strength class.", "25232900": "Every grey cement: CEM I to CEM V of every strength class; no national schedule read splits it.",
             "25233000": "Calcium aluminate cements.", "25239000": "Slag cement, supersulphate and other hydraulic cements; TARIC splits it at ten digits.",
             "26180000": "Granulated slag of blast furnaces and of steel furnaces alike; no split by reactivity or glass content.",
             "26219000": "Fly ash of coal plants together with every other slag and ash not elsewhere specified.",
             "25201000": "Natural gypsum and anhydrite; synthetic gypsum from flue-gas desulphurisation is not separated.",
             "25210000": "Limestone for lime and for cement together.", "27131100": "Fuel-grade and anode-grade green coke together.",
             "68109100": "Prefabricated structural components of any cement content.", "68114000": "Asbestos-cement articles (banned in the EU).",
             "38245010": "Concrete ready to pour, any binder."}
    L = {l["cn"].replace(" ", ""): l for l in R["lines"]["lines"]}
    body = []
    for c in want:
        l = L[c]
        txt = l["text"].split("|")
        desc = (txt[1].strip() if len(txt) > 1 else l["text"]).strip("– ")
        parent = {"25232900": "Portland cement: ", "26219000": "Other slag and ash: ", "27131100": "Petroleum coke: ",
                  "68114000": "Articles of asbestos-cement, of cellulose fibre-cement or the like: ", "25233000": "", "38245010": "Non-refractory mortars and concretes: "}
        desc = parent.get(c, "") + desc
        duty = (txt[2].strip() if len(txt) > 2 else "").replace(",", ".")
        body.append(tr_row([f"{c[:4]} {c[4:6]} {c[6:]}", escape(desc), escape(duty), "yes" if c.startswith("2523") else "no", escape(mixes[c])]))
    V["t_lines"] = wrap("Customs lines used and what they mix",
                        "Question: what does each customs line hold, and where does it still mix grades or uses? The Combined Nomenclature of 2026 (description as printed, conventional duty in per cent of value), whether the carbon border charge covers the line, and what the line mixes.",
                        [("CN code", False), ("Legal text", False), ("Duty, % of value", False), ("Carbon border charge", False), ("What the line mixes", False)], body)

    # ---- reference sources
    rf = {r["fact"][:40]: r for r in R["refs"]["references"]}
    V["crm_lime_sr"] = "0.3"
    V["crm_lime_ei"] = "3.6"
    V["crm_gyp_sr"] = "0.6"
    V["gyp_ma"] = pct(tr.share("gypsum", "imports", Y, "MA"))
    V["lime_net"] = mt(exp["limestone"][Y] - imp["limestone"][Y], 2)
    lime_prod = R["P"][("08112050", "sold production quantity")]["2024"][0]
    V["lime_prod_24"] = mt(lime_prod, 0)
    V["gyp_prod_24"] = mt(R["P"][("08112030", "sold production quantity")]["2024"][0], 1)
    V["gyp_net_y"] = mt(exp["gypsum"][Y] - imp["gypsum"][Y], 1)

    # ---- quotes
    Q = {k: escape(q["text"]) for k, q in inp["quotes"].items()}
    for k, q in inp["quotes"].items():
        V["q_" + k] = Q[k]
        V["s_" + k] = cite(q["source"])
    V["s_comext"] = cite("comext")
    V["s_prodcom"] = cite("prodcom")
    V["s_usgs"] = cite("usgs_mcs2026_cement")
    V["s_usgs_slag"] = cite("usgs_mcs2026_slag")
    V["s_ets"] = cite("ve2025")
    V["q_usgs_slag"] = escape(inp["usgs_slag"]["quote_imports"])

    # ---- findings and what it means
    F = [
        ("Official statistic.", f'The EU made {V["cem_prod_2024"]} million tonnes of cement in 2024 (sold production) and imported {V["imp_2523_y"]} million tonnes of clinker and cement from outside the EU in {Y}, up from {V["imp_2523_0"]} million in 2019; it exported {V["exp_2523_y"]} million.'),
        ("Official statistic.", f'Clinker changed side: the EU exported {V["clk_net_0"]} million tonnes more than it imported in 2019 and imported {V["clk_net_y"]} million more than it exported in {Y}. Türkiye ({V["clk_tr"]}), Algeria ({V["clk_dz"]}) and Egypt ({V["clk_eg"]}) shipped {V["clk_top3"]} of the mass of clinker imported in {Y}.'),
        ("Official statistic; industry association statement.", f'Imports of granulated blast-furnace slag, the largest substitute for clinker, rose {V["slag_x"]} times from 2019 to {Y}, to {V["slag_y"]} million tonnes; China, which shipped {V["slag_cn_0"]} tonnes in 2019, was the first origin in {Y} with {V["slag_cn"]} of the mass. EU blast furnaces made 17.8 million tonnes of blast-furnace slag in {Y}, against 19.6 million in 2024 (the steel slag association).'),
        ("Official statistic.", f'In the first ten months under the definitive carbon border charge, clinker imports were {V["clk_jo_26"]} million tonnes against {V["clk_jo_25"]} million in the same months of 2025, {V["clk_jo_ch"]} less; December 2025 was the largest month of the record ({V["dec25"]} thousand tonnes) and January 2026 the smallest since 2021 ({V["jan26"]} thousand). Grey cement fell {V["grey_jo_ch"]} and slag {V["slag_jo_ch"]}. The record shows the timing, not the reason.'),
        ("Official register.", f'Of the {V["ets_n"]} records of clinker kilns on the EU emissions register, {V["ets_e0"]} emitted in 2019 and {V["ets_ey"]} in {Y}; their verified emissions fell {V["ets_fall"]} from 2019 to 2024, while cement output fell {V["prod_fall"]}. Free allocation in {Y} ({V["ets_fa_y"]} million allowances) exceeded the verified emissions of {Y} ({V["ets_y"]} million tonnes).'),
        ("Legal text; Modelled.", f'Türkiye, the first origin, has no default value of its own in the implementing act, so its clinker takes the value for other countries ({V["cbam_tr_dv"]} tonnes of CO2-equivalent per tonne); at that value the charge in 2026 is Modelled at about EUR {V["cbam_tr_eur"]} per tonne of clinker, more than the customs value of Turkish clinker in {Y} (EUR {V["uv_clk_tr"]} per tonne).'),
        ("Company statements.", f'Groups that run EU plants own many of the exporting plants: in Egypt, plants of Heidelberg Materials, Holcim, Titan, Vicat and Cementir; in Türkiye, of Vicat and Cementir, and Akcansa, where Heidelberg Materials holds 79.44% since 18 June 2026; in Algeria, two plants of Holcim. OYAK Cimento, a Turkish exporter with its own terminal in Romania, is controlled through a holding owned 60% by TCC of Taiwan and 40% by OYAK; TCC also owns Cimpor in Portugal.'),
        ("Documents read.", f'{V["n_links"]} documented links name a seller, buyer or owner; {V["n_links_named_eu_buyer"]} name a buyer or owned plant inside the EU, and {V["n_links_silent"]} record that the seller names no customer. No company document read states how much clinker it ships to the EU.'),
        ("Modelled.", f'Cement inside imported concrete, fibre-cement and mortar goods is Modelled at {V["in_ce"]} thousand tonnes in {Y} (from {V["in_lo"]} to {V["in_hi"]} on the low and high factors), {V["in_vs_direct"]} of the mass of cement imported as cement. The material inside goods is small here: the large hidden flow is the clinker inside imported cement, {V["clk_in_cem_lo"]} to {V["clk_in_cem_hi"]} million tonnes on three clinker shares.'),
    ]
    V["findings"] = "\n".join(f"    <li><strong>{escape(a)}</strong> {b}</li>" for a, b in F)
    M = [
        ("Official statistic.", f'The EU still makes the cement it uses, but a growing part of the clinker in it is made outside: net clinker imports went from minus {V["clk_net_0"]} to plus {V["clk_net_y"]} million tonnes in six years, landing mainly in {V["mem_top_clk"]}.'),
        ("Official statistic; industry association statement.", f'The supply that is shrinking inside the EU is slag: EU production fell from 19.6 to 17.8 million tonnes in one year while imports reached {V["slag_y"]} million, and the largest new origin is China. A plan to cut clinker in cement with more slag rests in part on imports.'),
        ("Legal text; Modelled.", f'The carbon border charge falls hardest, at default values, on the origin that ships most: Türkiye has no default value of its own. Where an importer declares actual emissions, the charge is lower or higher; the declarations are not public.'),
        ("Company statements.", "Declared origin is not the same as independent supply: in Egypt five groups that also make cement in the EU own exporting plants, and in Morocco the two groups that hold the plants read (Heidelberg Materials and, in a joint venture, Holcim) also make cement in the EU. Egypt's verdict cannot be settled because no plant publishes its exports to the EU; Morocco's is not independent."),
        ("Official register; company statements.", f'Kilns are closing in the EU ({V["ets_stopped_n"]} records stopped reporting emissions since 2019) while the projects that would keep clinker in the EU with carbon capture are grants, not plants: {V["n_proj_announced"]} running grants and {V["n_proj_cancelled"]} terminated in the Commission\'s fact sheets.'),
        ("Official statistic.", f'China is not the EU\'s cement supplier ({V["cn_2523_share"]} of the mass of clinker and cement imports in {Y}) although it makes {V["cn_cem_share"]} of the world\'s cement; its role is in slag.'),
    ]
    V["means"] = "\n".join(f'    <li>{b} <span class="cls">{escape(a)}</span></li>' for a, b in M)

    # ---- frozen world trade by value
    trj = load(TRADE)
    tyear = trj["years"][-1]
    trows = []
    bound = {"252310": "Clinker; world trade at six digits, re-exports counted again.", "252329": "Grey Portland cement; trade between EU member states counted."}
    for code, info in trj["codes"].items():
        item = trj["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%} of the value of world exports' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, bound.get(code, ""))
        trows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")
    V["trade_rows"] = "\n".join(trows)
    V["value_year"] = str(tyear)
    used = set()
    for k in list(inp["sources"]) + [q["source"] for q in inp["quotes"].values()] + [L["source"] for L in links] + [o["source"] for o in own["owners"]] + [p["source"] for p in pr] + [e["source"] for e in R["plants"]["events"]]:
        used.add(k)
    used |= {"usgs_mcs2026_cement", "usgs_mcs2026_gypsum", "usgs_mcs2026_slag", "ve2025", "cbam_reg", "cbam_dv_corr", "cbam_fa", "ets_bm_2021", "ets_bm_2026", "ets_dir_959", "cbam_price", "crm2023", "scrreen_gypsum", "scrreen_limestone", "cn2026", "sanc_ru_576", "iea_nze_cement", "gcca_gnr", "ermco_2023", "buzzi_hl2025", "cmr2026"}
    V["references"] = "\n".join(f'    <li><a href="{escape(src[k]["url"], quote=True)}">{escape(src[k]["title"])}</a>, {escape(src[k].get("publisher", ""))}'
                                + (f', {escape(fdate(src[k]["date"]))}' if str(src[k].get("date", ""))[:4].isdigit() else "")
                                + f' <span class="cls">{escape(src[k]["class"])}</span></li>' for k in sorted(used) if k in src and src[k].get("url"))
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(V)
    page_checks(page)
    return page


DENOMINATOR = re.compile(r"\bof\b|share|fell|less|lower|down|duty|mark-up|factor|minimum|clinker|rate", re.I)


def page_checks(page):
    """The built page has no unfilled name, no bare percentage and no em-dash in running text."""
    left = re.findall(r"\$[a-z_][a-z_0-9]*", page)
    if left:
        raise SystemExit("cement-chain: unfilled names in the page: " + ", ".join(sorted(set(left))[:8]))
    body = page.split("<article>", 1)[1].split("</article>", 1)[0]
    body = re.sub(r"(?s)<svg.*?</svg>", " ", body)
    for tab in re.findall(r"(?s)<table>.*?</table>", body):
        cap = re.search(r"(?s)<caption>(.*?)</caption>", tab)
        cells = re.sub(r"(?s)<caption>.*?</caption>", "", tab)
        cells = re.sub(r'(?s)<tbody id="trade-body">.*?</tbody>', "", cells)
        if "%" in re.sub(r"<[^>]+>", " ", cells) and not (cap and re.search(r"shares? of|% of|per cent of|mark-up", cap.group(1), re.I)):
            raise SystemExit("cement-chain: a table holds percentages and its caption does not say what they are a share of: "
                             + (cap.group(1)[:80] if cap else "no caption"))
    text = re.sub(r"(?s)<table>.*?</table>", " ", body)
    text = re.sub(r'(?s)<ul class="refs">.*?</ul>', " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    bare = [" ".join(s.split())[:160] for s in re.split(r"(?<=[.:;])\s+", text) if re.search(r"\d\s?%", s) and not DENOMINATOR.search(s)]
    if bare:
        raise SystemExit("cement-chain: a percentage without its denominator: " + " | ".join(bare))
    if " — " in re.sub(r"(?s)<h1>.*?</h1>|<title>.*?</title>|<meta[^>]*>", "", page):
        raise SystemExit("cement-chain: an em-dash in running text.")
    if page.count("<table") != page.count("</table>"):
        raise SystemExit("cement-chain: unbalanced tables.")


# ------------------------------------------------------------------------------------------------ build
def build():
    R = evaluate()
    page = render(R)
    tr, inp = R["trade"], R["inputs"]
    clk_o = tr.origins("clinker", "imports", Y, 3)
    data = {
        "title": "Cement chain", "h1": inp["title"], "deck": inp["deck"], "published": True, "version": inp["date"],
        "question": "Where does the European Union depend on supply from outside for its cement, and what has changed since the carbon border charge began on 1 January 2026?",
        "chokepoint": {
            "product": "Concrete", "stage": "Kiln (local)", "mechanism": "diffuse",
            "physics": (f"Cement is still made where it is used: the EU sold {mt(R['cement_prod']['2024'], 1)} million tonnes in 2024 (PRODCOM) and imported "
                        f"{mt(tr.tonnes('cement_all', 'imports', Y), 1)} million tonnes of clinker and cement from outside the EU in {Y} (Eurostat). "
                        f"The kiln stage is moving out: net clinker imports went from {mt(tr.tonnes('clinker', 'imports', Y0) - tr.tonnes('clinker', 'exports', Y0), 1)} to "
                        f"{mt(tr.tonnes('clinker', 'imports', Y) - tr.tonnes('clinker', 'exports', Y), 1)} million tonnes between 2019 and {Y}, and slag imports from "
                        f"{mt(tr.tonnes('slag', 'imports', Y0), 1)} to {mt(tr.tonnes('slag', 'imports', Y), 1)} million"),
            "holder": "Türkiye, Algeria and Egypt (the EU's clinker imports) · China (world cement and the EU's slag imports)",
            "share": (f"{', '.join(f'{name(c)} {pct(s)}' for c, _, s, _ in clk_o)} of the mass of EU-27 clinker imports from outside the EU ({Y}, Eurostat); "
                      f"China {pct(R['usgs_share']['China'])} of world cement production (2025, USGS estimate) and {pct(tr.share('slag', 'imports', Y, 'CN'))} of the mass of EU slag imports ({Y}, Eurostat)"),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../steel-chain/steel-chain", "label": "Primary / green-steel chain"},
                    {"href": "../aluminium-chain/aluminium-chain", "label": "Aluminium chain"},
                    {"href": "../ammonia-chain/ammonia-chain", "label": "Ammonia / nitrogen chain"}],
        "sources": inp["sources"], "documents": "data/documents.json",
        "three_layers": R["three_layers"],
        "results": {
            "year": Y, "comext_update": tr.meta["updated"], "last_month": tr.last_month,
            "imports_t": {g: {y: round(tr.tonnes(g, "imports", y)) for y in YEARS} for g in GROUPS},
            "exports_t": {g: {y: round(tr.tonnes(g, "exports", y)) for y in YEARS} for g in GROUPS},
            "origins": {g: [[c, round(t), round(s, 4)] for c, t, s, _ in tr.origins(g, "imports", Y, 8)] for g in ("clinker", "grey", "white", "slag", "ash", "gypsum", "petcoke")},
            "jan_oct_t": {g: {y: round(tr.span(g, "outside the EU", f"{y}-01", f"{y}-10")) for y in ("2024", "2025", "2026")} for g in ("clinker", "grey", "white", "slag")},
            "cement_sold_production_t": {y: round(v) for y, v in R["cement_prod"].items()},
            "ets": {"records": len(R["ets"]), "emitting": R["ets_emitting"], "verified_emissions_t": {k: round(v) for k, v in R["ets_total"].items()},
                    "stopped_2019_2025": [r["installation_id"] + " " + r["country"] for r in R["ets_stopped"]], "free_allocation_2025": round(R["ets_fa_2025"])},
            "cbam_modelled_eur_per_t_2026": {"label": "Modelled at default values, Q3 2026 certificate price",
                                             **{o: round(R["charge"](o, "2523100090")["eur"], 1) for o in ("TR", "DZ", "EG", "UA", "TN", "MA")}},
        },
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote cement_chain.json and cement-chain.html: clinker imports {mt(tr.tonnes('clinker', 'imports', Y))} Mt in {Y} "
          f"({', '.join(f'{c} {pct(s)}' for c, _, s, _ in clk_o)}), slag {mt(tr.tonnes('slag', 'imports', Y))} Mt")


if __name__ == "__main__":
    build()
