"""Build the battery study from the records in data/ and the source figures in evidence_inputs.json.

Reads: evidence_inputs.json, data/*.csv and data/*.json (customs, production, plants, content, qualification,
Chinese measures), article.html.in, filed_2026-11-24.html.in with filed_2026-11-24_inputs.json and
followup_inputs.json (the filed release and its model), out/battery_trade.json (world trade appendix).
Writes: battery-chain.html and out/battery_chain.json. Offline. Stops with a plain message when a sentence of the
page would no longer match the numbers.
"""
from __future__ import annotations

import csv
import json
from html import escape
from pathlib import Path
from string import Template

from replacement_followup import calculate_followup
from replacement_model import calculate

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
TITLE = "When can battery factories replace disrupted inputs?"
DECK = ("Battery ingredients change with the chemistry. Usable stocks, approved suppliers "
        "and access to upstream materials determine how long a factory can keep producing.")
NAVY, TEAL, AMBER, GREY, INK, MUT, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#667179", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
NINE = "2026-01..09"
TRADE_NOTES = {
    "850760": "Lithium-ion accumulators can include cells, modules and packs across applications. The archive reports values from 2017.",
    "283691": "Lithium carbonate, all grades and uses. The export record gives no battery-grade split or mine origin.",
}
COUNTRY = {
    "CN": "China", "KR": "Korea", "JP": "Japan", "US": "United States", "MG": "Madagascar", "NO": "Norway",
    "MZ": "Mozambique", "CL": "Chile", "AR": "Argentina", "AU": "Australia", "RU": "Russia", "ZA": "South Africa",
    "SG": "Singapore", "PH": "Philippines", "TR": "Türkiye", "XS": "Serbia", "GB": "United Kingdom", "BR": "Brazil",
    "IN": "India", "MY": "Malaysia", "CH": "Switzerland", "TW": "Taiwan", "ID": "Indonesia", "CD": "DR Congo",
    "CA": "Canada", "VN": "Vietnam", "TH": "Thailand", "UA": "Ukraine", "MX": "Mexico", "QZ": "not specified",
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
    "DK": "Denmark", "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece", "HR": "Croatia",
    "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia",
    "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SE": "Sweden",
    "SI": "Slovenia", "SK": "Slovakia",
}


# ------------------------------------------------------------------------------------------------ functions
def stop(message):
    raise SystemExit("battery-chain: " + message)


def need(condition, message):
    if not condition:
        stop(message)


def load(path):
    return json.loads((HERE / path).read_text(encoding="utf-8"))


def table(name):
    with open(DATA / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def num(text):
    return float(text) if text not in ("", None) else None


def pct(share, places=1):
    return f"{share * 100:.{places}f}%"


def fmt(amount, places=0):
    return f"{amount:,.{places}f}"


def change(new, old, places=1):
    c = new / old - 1
    return ("+" if c >= 0 else "−") + f"{abs(c) * 100:.{places}f}%"


def moved(new, old, places=1):
    c = new / old - 1
    return f"{abs(c) * 100:.{places}f}% {'higher' if c >= 0 else 'lower'}"


def tr(first, cells, numeric=None):
    numeric = numeric or set()
    out = "".join(f'<td class="n">{c}</td>' if i in numeric else f"<td>{c}</td>" for i, c in enumerate(cells))
    return f'<tr><th scope="row">{first}</th>{out}</tr>'


def name(code):
    return COUNTRY.get(code, code)


def months_between(a, b):
    ya, ma = int(a[:4]), int(a[5:7])
    yb, mb = int(b[:4]), int(b[5:7])
    return (yb - ya) * 12 + mb - ma


def svg(width, height, label):
    return [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label, quote=True)}" style="{FONT};font-size:12px">']


# ------------------------------------------------------------------------------------------------ records
class Records:
    def __init__(self):
        self.annual = {}
        for r in table("customs_annual.csv"):
            for k in ("months", "kg", "eur", "china_kg", "china_eur", "origin_1_kg", "origin_2_kg", "origin_3_kg"):
                r[k] = int(r[k]) if r[k] else 0
            self.annual[(r["line"], r["period"])] = r
        self.monthly = {}
        for r in table("customs_monthly.csv"):
            self.monthly[(r["line"], r["month"])] = {k: int(r[k]) for k in ("kg", "eur", "china_kg", "china_eur")}
        self.importers = table("importers.csv")
        self.imon = table("importers_monthly.csv")
        self.goods = table("goods_with_batteries.csv")
        self.prodcom = table("prodcom.csv")

    def a(self, line, period):
        need((line, period) in self.annual, f"no customs record for {line} {period}")
        return self.annual[(line, period)]

    def china(self, line, period, by="kg"):
        r = self.a(line, period)
        return r["china_" + by] / r[by]

    def origins(self, line, period):
        r = self.a(line, period)
        return [(r[f"origin_{i}"], r[f"origin_{i}_kg"] / r["kg"]) for i in (1, 2, 3) if r[f"origin_{i}"]]

    def members(self, line, period):
        rows = [r for r in self.importers if r["line"] == line and r["period"] == period]
        listed = sum(int(r["kg"]) for r in rows)
        total = self.a(line, period)["kg"]          # EU total: the lithium lines list the ten leading members only
        need(0 < listed <= total * 1.002 + 1000, f"member-state record for {line} {period} does not fit the EU total")
        china = sum(int(r["china_kg"] or 0) for r in rows)
        ranked = sorted(rows, key=lambda r: -int(r["kg"]))
        shares = [(r["importer"], int(r["kg"]) / total) for r in ranked]
        cn_ranked = sorted(rows, key=lambda r: -int(r["china_kg"] or 0))
        cn_lead = (cn_ranked[0]["importer"], int(cn_ranked[0]["china_kg"] or 0) / china) if china else None
        return total, shares, cn_lead

    def window(self, line, first, last, key="china_kg", lines=None):
        total = 0
        for (l, m), r in self.monthly.items():
            if (l == line or (lines and l in lines)) and first <= m <= last:
                total += r[key]
        return total

    def member_window(self, line, first, last, importer=None):
        total = 0
        for r in self.imon:
            if r["line"] == line and first <= r["month"] <= last and (importer is None or r["importer"] == importer):
                total += int(r["china_kg"])
        return total

    def good(self, line, year, scope):
        for r in self.goods:
            if r["line"] == line and r["year"] == year and r["origin_scope"] == scope:
                return r
        stop(f"no goods record for {line} {year} {scope}")


# ------------------------------------------------------------------------------------------------ charts
def bar_label(share):
    if 0 < share < 0.005:
        return "under 1%"
    if 0.99 < share < 1:
        return pct(share)
    return pct(share, 0)


def chart_china_share(rows):
    left, top, bar_h, gap, plot_w = 250, 22, 16, 7, 270
    height = top + len(rows) * (bar_h + gap) + 26
    out = svg(560, height, "China's share of the mass imported by the EU, by customs line")
    out.append(f'<rect x="4" y="4" width="12" height="10" fill="{NAVY}"/><text x="21" y="13" fill="{INK}">2025</text>'
               f'<rect x="70" y="4" width="12" height="10" fill="{TEAL}"/><text x="87" y="13" fill="{INK}">January to September 2026 (lines created in 2026)</text>')
    for tick in (0, 0.25, 0.5, 0.75, 1.0):
        x = left + plot_w * tick
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{height - 22}" stroke="{RULE}"/>'
                   f'<text x="{x:.1f}" y="{height - 8}" fill="{MUT}" text-anchor="middle" font-size="11">{tick * 100:.0f}%</text>')
    for i, (label, share, period, tonnes) in enumerate(rows):
        y = top + i * (bar_h + gap)
        colour = TEAL if period == NINE else NAVY
        w = plot_w * share
        period_text = "January to September 2026" if period == NINE else period
        out.append(f'<text x="{left - 6}" y="{y + 12}" fill="{INK}" text-anchor="end" font-size="11">{escape(label)}</text>'
                   f'<rect x="{left}" y="{y}" width="{max(w, 0.8):.1f}" height="{bar_h}" fill="{colour}">'
                   f'<title>{escape(label)}, {period_text}: {pct(share)} of {fmt(tonnes)} tonnes from China</title></rect>'
                   f'<text x="{left + w + 4:.1f}" y="{y + 12}" fill="{INK}" font-size="11">{bar_label(share)}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_li(points):
    left, top, plot_w, plot_h = 44, 20, 480, 150
    high = max(p[1] for p in points) * 1.15
    out = svg(560, top + plot_h + 50, "Lithium-ion accumulators imported by the EU, thousand tonnes by year, with value and value per kilogram")
    step = plot_w / len(points)
    for tick in range(0, int(high / 500) + 1):
        y = top + plot_h * (1 - tick * 500 / high)
        out.append(f'<line x1="{left}" x2="{left + plot_w}" y1="{y:.1f}" y2="{y:.1f}" stroke="{RULE}"/>'
                   f'<text x="{left - 5}" y="{y + 4:.1f}" fill="{MUT}" text-anchor="end" font-size="11">{tick * 500}</text>')
    for i, (label, kt, eur_bn, eur_kg, partial) in enumerate(points):
        h = plot_h * kt / high
        x = left + i * step + 10
        w = step - 20
        colour = GREY if partial else TEAL
        out.append(f'<rect x="{x:.1f}" y="{top + plot_h - h:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{colour}">'
                   f'<title>{label}: {fmt(kt)} thousand tonnes, EUR {eur_bn:.1f} billion, EUR {eur_kg:.2f} per kg</title></rect>'
                   f'<text x="{x + w / 2:.1f}" y="{top + plot_h - h - 4:.1f}" fill="{INK}" text-anchor="middle" font-size="11">{fmt(kt)}</text>'
                   f'<text x="{x + w / 2:.1f}" y="{top + plot_h + 14}" fill="{INK}" text-anchor="middle" font-size="11">{label}</text>'
                   f'<text x="{x + w / 2:.1f}" y="{top + plot_h + 28}" fill="{MUT}" text-anchor="middle" font-size="11">EUR {eur_bn:.1f} bn</text>'
                   f'<text x="{x + w / 2:.1f}" y="{top + plot_h + 42}" fill="{MUT}" text-anchor="middle" font-size="11">EUR {eur_kg:.2f}/kg</text>')
    out.append("</svg>")
    return "".join(out)


def chart_episode(series, marks):
    left, top, plot_w, plot_h = 40, 26, 505, 170
    high = max(t for _, _, t in series) * 1.1
    n = len(series)
    out = svg(560, top + plot_h + 34, "EU imports of artificial graphite from China and from all origins, by month, thousand tonnes")
    out.append(f'<line x1="4" x2="22" y1="9" y2="9" stroke="{TEAL}" stroke-width="2.2"/><text x="27" y="13" fill="{INK}" font-size="11">From China</text>'
               f'<line x1="110" x2="128" y1="9" y2="9" stroke="{GREY}" stroke-width="1.8"/><text x="133" y="13" fill="{INK}" font-size="11">All origins</text>'
               f'<line x1="220" x2="238" y1="9" y2="9" stroke="{AMBER}" stroke-width="1.4" stroke-dasharray="4 3"/><text x="243" y="13" fill="{INK}" font-size="11">Dates of the Chinese measures</text>')

    def fx(i):
        return left + plot_w * i / (n - 1)

    def fy(v):
        return top + plot_h * (1 - v / high)

    for tick in range(0, int(high / 5) + 1, 1):
        if tick % 1 == 0:
            v = tick * 5
            out.append(f'<line x1="{left}" x2="{left + plot_w}" y1="{fy(v):.1f}" y2="{fy(v):.1f}" stroke="{RULE}"/>'
                       f'<text x="{left - 5}" y="{fy(v) + 4:.1f}" fill="{MUT}" text-anchor="end" font-size="11">{v}</text>')
    for i, (month, _, _) in enumerate(series):
        if month.endswith("-01"):
            out.append(f'<text x="{fx(i):.1f}" y="{top + plot_h + 14}" fill="{MUT}" text-anchor="start" font-size="11">{month[:4]}</text>')
    for month, label in marks:
        i = [m for m, _, _ in series].index(month)
        out.append(f'<line x1="{fx(i):.1f}" x2="{fx(i):.1f}" y1="{top}" y2="{top + plot_h}" stroke="{AMBER}" stroke-width="1.4" stroke-dasharray="4 3"><title>{escape(label)}</title></line>')
    for colour, idx, width in ((GREY, 2, 1.6), (TEAL, 1, 2.2)):
        pts = " ".join(f"{fx(i):.1f},{fy(s[idx]):.1f}" for i, s in enumerate(series))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="{width}"/>')
        for i, s in enumerate(series):
            what = "from China" if idx == 1 else "from all origins"
            out.append(f'<circle cx="{fx(i):.1f}" cy="{fy(s[idx]):.1f}" r="2.2" fill="{colour}"><title>{s[0]}: {s[idx]:.1f} thousand tonnes {what}</title></circle>')
    out.append(f'<text x="{left}" y="{top + plot_h + 30}" fill="{MUT}" font-size="11">Thousand tonnes a month. 2026: lines 3801 10 10 and 3801 10 90 added together.</text></svg>')
    return "".join(out)


# ------------------------------------------------------------------------------------------------ sections
def evaluate(inputs, rec, plants, practice):
    v = {}
    src = inputs["sources"]

    def cite(key, label=None):
        need(key in src, f"source {key} is not in evidence_inputs.json")
        if label is None:
            label = src[key]["title"].split(",")[0]
            if len(src[key]["vintage"]) <= 20:
                label += ", " + src[key]["vintage"]
        return f'<a href="#source-{key}">{escape(label)}</a>'

    def base(amount, unit):
        """A Eurostat rounding base, in a unit that does not print as zero."""
        amount = float(amount)
        if unit == "pieces":
            return f"{amount / 1e6:,.0f} million" if amount >= 1e6 else f"{amount:,.0f}"
        if unit == "t":
            return f"{amount / 1000:,.0f} t" if amount >= 1000 else f"{amount:,.0f} kg"
        return f"{amount / 1e6:,.0f}" if amount >= 1e6 else f"{amount / 1e6:,.2f}".rstrip("0").rstrip(".")

    # --- lithium-ion accumulators
    li = {y: rec.a("85076000", y) for y in ("2022", "2023", "2024", "2025", NINE)}
    v["li_t_2025"] = fmt(li["2025"]["kg"] / 1000)
    v["li_eur_2025"] = f'{li["2025"]["eur"] / 1e9:.1f}'
    v["li_cn_kg_2025"] = pct(rec.china("85076000", "2025"))
    v["li_cn_eur_2025"] = pct(rec.china("85076000", "2025", "eur"))
    mass_ratio = li["2025"]["kg"] / li["2022"]["kg"]
    value_ratio = li["2025"]["eur"] / li["2022"]["eur"]
    need(mass_ratio > value_ratio + 0.5, "the accumulator line no longer grew much faster in mass than in value")
    v["li_mass_ratio"], v["li_value_ratio"] = f"{mass_ratio:.1f}", f"{value_ratio:.1f}"
    eurkg = {y: li[y]["eur"] / li[y]["kg"] for y in li}
    need(eurkg["2025"] < eurkg["2022"], "the value per kilogram of accumulators no longer fell")
    v["li_eurkg_2022"], v["li_eurkg_2025"] = f'{eurkg["2022"]:.2f}', f'{eurkg["2025"]:.2f}'
    total, shares, _ = rec.members("85076000", "2025")
    need([s[0] for s in shares[:2]] == ["DE", "NL"], "Germany and the Netherlands are no longer the two leading declarants of accumulators")
    v["li_de_2025"], v["li_nl_2025"] = pct(shares[0][1]), pct(shares[1][1])
    v["li_t_2026"] = fmt(li[NINE]["kg"] / 1000)
    same_2025 = rec.window("85076000", "2025-01", "2025-09", "kg")
    c = li[NINE]["kg"] / same_2025 - 1
    v["li_2026_vs_2025"] = f"{abs(c) * 100:.0f}% {'more than' if c > 0 else 'less than'}"
    v["li_cn_kg_2026"] = pct(rec.china("85076000", NINE))

    # --- production (PRODCOM)
    def prod(code, year):
        rows = [r for r in rec.prodcom if r["code"] == code and r["year"] == year]
        need(len(rows) >= 1, f"no PRODCOM row {code} {year}")
        return rows[0]

    p25 = prod("27202430", "2025")
    v["pc_li_2025"] = f'{float(p25["eu27_value_eur"]) / 1e9:.0f}'
    v["pc_li_2025_base"] = f'{float(p25["value_base"]) / 1e9:.0f}'
    pub = {m.split(":")[0]: float(m.split(":")[1]) for m in p25["members_published_value"].split(";") if m.split(":")[1]}
    v["pc_hu_2025"], v["pc_de_2025"] = f'{pub["HU"] / 1e9:.2f}', f'{pub["DE"] / 1e9:.2f}'
    need("PL" in p25["members_confidential"].split(";"), "Poland is no longer confidential in PRODCOM 2025")
    need(float(p25["eu27_value_eur"]) < li["2025"]["eur"], "EU sold production of accumulators no longer below imports")
    lfp25 = prod("20134281", "2025")
    v["pc_lfp_2025"] = f'{float(lfp25["eu27_quantity"]) / 1e6:.0f}'
    v["pc_lfp_2025_base"] = f'{float(lfp25["quantity_base"]) / 1e6:.0f}'

    # --- cathode lines
    nmc = rec.a("28419040", NINE)
    v["nmc_t"], v["nmc_eur"] = fmt(nmc["kg"] / 1000), fmt(nmc["eur"] / 1e6)
    org = dict(rec.origins("28419040", NINE))
    need([o for o, _ in rec.origins("28419040", NINE)] == ["CN", "KR", "JP"], "NMC origins are no longer China, Korea, Japan in that order")
    v["nmc_cn"], v["nmc_kr"], v["nmc_jp"] = pct(org["CN"]), pct(org["KR"]), pct(org["JP"])
    _, shares, cn_lead = rec.members("28419040", NINE)
    need([s[0] for s in shares[:2]] == ["PL", "HU"], "Poland and Hungary are no longer the leading declarants of NMC")
    v["nmc_pl"], v["nmc_hu"] = pct(shares[0][1]), pct(shares[1][1])
    need(shares[0][1] + shares[1][1] > 0.5, "Poland and Hungary no longer declare most NMC")
    lfp = rec.a("28429020", NINE)
    v["lfp_t"], v["lfp_cn"] = fmt(lfp["kg"] / 1000), pct(rec.china("28429020", NINE))
    need(lfp["kg"] < 0.05 * nmc["kg"], "direct LFP imports are no longer small beside NMC")
    nmc_share = nmc["kg"] / (nmc["kg"] + rec.a("28419070", NINE)["kg"])
    lfp_share = lfp["kg"] / (lfp["kg"] + rec.a("28429070", NINE)["kg"])
    need(lfp_share < 0.1, "the LFP line is no longer a small part of its old basket")
    v["nmc_share_of_basket"], v["lfp_share_of_basket"] = pct(nmc_share), pct(lfp_share)
    basket25 = rec.a("28419085", "2025")
    v["basket_nmc_2025"] = fmt(basket25["kg"] / 1000)
    v["nmc_2025_est"] = fmt(round(basket25["kg"] / 1000 * nmc_share, -2))
    v["basket_nmc_eurkg"] = f'{basket25["eur"] / basket25["kg"]:.2f}'
    aug = rec.monthly[("28429020", "2026-08")]["kg"]
    need(aug / lfp["kg"] > 0.5, "LFP imports are no longer concentrated in August 2026")
    v["lfp_aug_share"] = pct(aug / lfp["kg"], 0)

    # --- graphite lines
    ag10 = rec.a("38011010", NINE)
    ag90 = rec.a("38011090", NINE)
    v["ag10_t"], v["ag10_cn"] = fmt(ag10["kg"] / 1000), pct(rec.china("38011010", NINE))
    _, shares, _ = rec.members("38011010", NINE)
    need(shares[0][0] == "PL" and shares[0][1] > 0.5, "Poland no longer declares most low-ash graphite powder")
    v["ag10_pl"] = pct(shares[0][1])
    v["ag10_share"] = pct(ag10["kg"] / (ag10["kg"] + ag90["kg"]))
    v["ag90_cn"] = pct(rec.china("38011090", NINE))
    ag25 = rec.a("38011000", "2025")
    v["ag_t_2025"], v["ag_cn_2025"] = fmt(ag25["kg"] / 1000), pct(rec.china("38011000", "2025"))
    v["ag_eurkg_2025"] = f'{ag25["eur"] / ag25["kg"]:.2f}'

    # --- import tables
    lines = {l["code"]: l for l in inputs["lines"]}

    def origin_text(code, period):
        return "; ".join(f"{name(o)} {pct(s)}" for o, s in rec.origins(code, period))

    rows25 = []
    for code in ("85076000", "28419085", "28429080", "38011000", "25041000", "28369100", "28252000", "28332400", "28332930", "28269080", "74101100"):
        r = rec.a(code, "2025")
        rows25.append(tr(f'{code[:4]} {code[4:6]} {code[6:]} · {escape(lines[code]["name"])}',
                         [escape(lines[code]["holds"]), fmt(r["kg"] / 1000), fmt(r["eur"] / 1e6, 1), f'{r["eur"] / r["kg"]:.2f}',
                          pct(r["china_kg"] / r["kg"]), pct(r["china_eur"] / r["eur"]), origin_text(code, "2025")], {1, 2, 3, 4, 5}))
    v["imports_2025"] = "\n".join(rows25)
    rows26 = []
    for code in ("28419040", "28419070", "28429020", "28429070", "38011010", "38011090"):
        r = rec.a(code, NINE)
        rows26.append(tr(f'{code[:4]} {code[4:6]} {code[6:]} · {escape(lines[code]["name"])}',
                         [escape(lines[code]["holds"]), fmt(r["kg"] / 1000), fmt(r["eur"] / 1e6, 1), f'{r["eur"] / r["kg"]:.2f}',
                          pct(r["china_kg"] / r["kg"]), origin_text(code, NINE)], {1, 2, 3, 4}))
    v["imports_2026"] = "\n".join(rows26)
    short = {"85076000": "Lithium-ion accumulators", "28419085": "Basket that held NMC", "28429080": "Basket that held LFP",
             "38011000": "Artificial graphite", "25041000": "Natural graphite", "28369100": "Lithium carbonate",
             "28252000": "Lithium hydroxide", "28332400": "Nickel sulphate", "28269080": "Fluorine salts (LiPF6 basket)",
             "74101100": "Copper foil", "28419040": "NMC cathode material", "28429020": "LFP cathode material",
             "38011010": "Low-ash graphite powders", "38011090": "Other artificial graphite"}
    bars = []
    for code in ("85076000", "28419085", "28429080", "38011000", "25041000", "28369100", "28252000", "28332400", "28269080", "74101100"):
        r = rec.a(code, "2025")
        bars.append((short[code], r["china_kg"] / r["kg"], "2025", r["china_kg"] / 1000))
    for code in ("28419040", "28429020", "38011010", "38011090"):
        r = rec.a(code, NINE)
        bars.append((short[code], r["china_kg"] / r["kg"], NINE, r["china_kg"] / 1000))
    v["chart_china_share"] = chart_china_share(bars)
    v["chart_li"] = chart_li([(y if y != NINE else "2026, 9 months", li[y]["kg"] / 1e6, li[y]["eur"] / 1e9, eurkg[y], y == NINE)
                              for y in ("2022", "2023", "2024", "2025", NINE)])

    imp_rows = []
    for code, period in (("85076000", "2025"), ("85076000", NINE), ("28419085", "2025"), ("28419040", NINE), ("28429020", NINE),
                         ("38011000", "2025"), ("38011010", NINE), ("38011090", NINE), ("25041000", "2025"),
                         ("28369100", "2025"), ("28252000", "2025"), ("74101100", "2025")):
        total, shares, cn_lead = rec.members(code, period)
        cells = [f"{name(s)} {pct(x)}" for s, x in shares[:3]]
        cells.append(f"{name(cn_lead[0])} {pct(cn_lead[1])}" if cn_lead else "not split in the data")
        imp_rows.append(tr(f'{code[:4]} {code[4:6]} {code[6:]} · {escape(lines[code]["name"])}',
                           ["January to September 2026" if period == NINE else period] + cells))
    v["importer_rows"] = "\n".join(imp_rows)
    v["no_line"] = " ".join(escape(x) for x in inputs["no_line"])

    # --- PRODCOM table
    show = [("27202350", ("2022", "2023", "2024")), ("27202430", ("2025",)), ("20134281", ("2023", "2024", "2025")),
            ("20134351", ("2024", "2025")), ("20121955", ("2024",)), ("20132500", ("2025",)),
            ("23991400", ("2024", "2025")), ("08992910", ("2024",)), ("08992310", ("2025",))]
    prows = []
    for code, years in show:
        for year in years:
            r = prod(code, year)
            q = r["eu27_quantity"]
            if r["unit"] == "p/st":
                qtext = f"{float(q) / 1e6:,.0f} million pieces" if q else "not published"
                if q and r["quantity_flag"] == ":R":
                    qtext += f' R ({base(r["quantity_base"], "pieces")})'
                elif q and r["quantity_flag"] == ":E":
                    qtext += " E"
            elif q not in ("", None):
                qtext = f"{float(q) / 1000:,.0f} t"
                if r["quantity_flag"] == ":R":
                    qtext += f' R ({base(r["quantity_base"], "t")})'
                elif r["quantity_flag"] == ":E":
                    qtext += " E"
            else:
                qtext = "not published"
            val = f'{float(r["eu27_value_eur"]) / 1e6:,.0f}'
            if r["value_flag"] == ":R":
                val += f' R ({base(r["value_base"], "eur")})' if r["value_base"] not in ("", "0") else " R"
            elif r["value_flag"] == ":E":
                val += " E"
            pubs = [(m.split(":")[0], float(m.split(":")[1])) for m in r["members_published_value"].split(";") if m and m.split(":")[1]]
            pubs = sorted(pubs, key=lambda x: -x[1])[:3]
            prows.append(tr(f'{escape(r["label"])} ({code})', [year, qtext, val,
                            ", ".join(f"{name(c)} {x / 1e6:,.0f}" for c, x in pubs) or "none",
                            ", ".join(name(c) for c in r["members_confidential"].split(";") if c) or "none"], {1, 2}))
    v["prodcom_rows"] = "\n".join(prows)

    # --- plants
    cells = plants["cells"]
    operating = [c for c in cells if c["state_class"] == "operating"]
    with_cap = [c for c in operating if c["capacity_gwh"]]
    v["cells_operating"], v["cells_with_capacity"] = str(len(operating)), str(len(with_cap))
    words = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split()
    v["cells_operating_word"] = words[len(operating)].capitalize()
    v["cells_without_capacity"] = str(len(operating) - len(with_cap))
    cap_sum = sum(c["capacity_gwh"] for c in with_cap)
    v["cap_sum"] = f"{cap_sum:,.1f}".rstrip("0").rstrip(".")
    by_state = {}
    for c in with_cap:
        by_state[c["state"]] = by_state.get(c["state"], 0) + c["capacity_gwh"]
    top2 = sorted(by_state, key=lambda s: -by_state[s])[:2]
    need(set(top2) == {"PL", "HU"}, "Poland and Hungary no longer hold the largest stated operating cell capacity")
    wro = next(c for c in cells if c["place"] == "Wroclaw")
    need(wro["capacity_gwh"] == 70, "Wroclaw capacity changed: the findings say 70 GWh")
    fill = {"nmc_pl": v["nmc_pl"], "ag10_pl": v["ag10_pl"]}
    crow = []
    for c in cells:
        status = f'{escape(c["status"])} ({c["status_date"]}; {escape(c["status_class"])})'
        cap = escape(c["capacity_text"]) + (f' ({escape(c["capacity_class"])})' if c["capacity_class"] else "") if c["capacity_text"] else "not stated"
        outp = f'{escape(c["output"])} ({escape(c["output_class"])})' if c["output"] else "not published"
        crow.append(tr(f'{escape(c["operator"])}, {escape(c["place"])} ({name(c["state"])})',
                       [status, cap, outp, escape(c["inputs"].format(**fill)) or "not stated", " · ".join(cite(k) for k in c["sources"])]))
    v["cell_rows"] = "\n".join(crow)
    mrow = []
    for m in plants["materials"]:
        mrow.append(tr(f'{escape(m["operator"])}, {escape(m["place"])} ({name(m["state"])})',
                       [escape(m["stage"]), f'{escape(m["status"])} ({m["status_date"]}; {escape(m["status_class"])})',
                        escape(m["capacity"]) or "not stated", escape("; ".join(x for x in (m["output"], m["inputs"]) if x)) or "not stated",
                        " · ".join(cite(k) for k in m["sources"])]))
    v["material_rows"] = "\n".join(mrow)
    v["hu_cam_t"] = fmt(sum(m["capacity_t"] for m in plants["materials"] if m["state"] == "HU" and m["capacity_t"]))
    sk = next(c for c in cells if c["place"] == "Komarom (plant 2)")
    need("36.4%" in sk["output"], "the SK On average utilisation is no longer 36.4% in the register")
    v["skon_avg"] = "36.4%"
    rw = inputs["rwth_2026"]
    v["rwth_announced"], v["rwth_asian"] = fmt(rw["announced_gwh"]), fmt(rw["asian_led_gwh"])
    v["rwth_low"], v["rwth_high"] = fmt(rw["operating_or_building_low_gwh"]), fmt(rw["operating_or_building_high_gwh"])

    # --- content per kWh
    content = {c["key"]: c for c in practice["content"]}
    k = {}
    for key in ("greet2020_nmc811", "greet2020_lfp"):
        c = content[key]
        k[key] = (c["cam_kg"] / c["energy_kwh"], c["graphite_kg"] / c["energy_kwh"])
    for key in ("greet2023_nmc811", "greet2023_lfp"):
        c = content[key]
        k[key] = (c["cam_share"] / (c["wh_per_kg"] / 1000), c["graphite_share"] / (c["wh_per_kg"] / 1000))
    c = content["id3_teardown"]
    k["id3_teardown"] = (c["cathode_coating_g"] / c["energy_wh"], c["anode_coating_g"] / c["energy_wh"])
    v["g20_nmc_cam"], v["g20_lfp_cam"] = f'{k["greet2020_nmc811"][0]:.3f}', f'{k["greet2020_lfp"][0]:.3f}'
    v["g23_nmc_cam"], v["g23_lfp_cam"] = f'{k["greet2023_nmc811"][0]:.3f}', f'{k["greet2023_lfp"][0]:.3f}'
    v["g23_nmc_gr"] = f'{k["greet2023_nmc811"][1]:.3f}'
    v["id3_cam"], v["id3_an"] = f'{k["id3_teardown"][0]:.2f}', f'{k["id3_teardown"][1]:.2f}'
    d_nmc = k["greet2023_nmc811"][0] / k["greet2020_nmc811"][0] - 1
    d_lfp = k["greet2023_lfp"][0] / k["greet2020_lfp"][0] - 1
    need(abs(d_nmc) < 0.01, "the 2023 update no longer 'leaves' NMC811 cathode content unchanged")
    need(d_lfp < 0, "the 2023 update no longer lowers LFP cathode content")
    v["g23_vs_g20_nmc"] = change(k["greet2023_nmc811"][0], k["greet2020_nmc811"][0])
    v["g23_vs_g20_lfp"] = change(k["greet2023_lfp"][0], k["greet2020_lfp"][0])
    need(k["id3_teardown"][0] > k["greet2023_nmc811"][0], "the measured cell no longer holds more cathode coating than the design value")
    yields = practice["yields"]
    near = [y["cell_yield"] for y in yields if y["year"] in (2023, 2026)]
    y_low, y_high = min(near), max(near)
    v["y_low"], v["y_high"] = pct(y_low, 0), pct(y_high, 0)
    v["yield_uplift_low"], v["yield_uplift_high"] = pct(1 / y_high - 1), pct(1 / y_low - 1)
    ny = [y["cell_yield"] for y in yields if y["chemistry"] == "NMC" and y["year"] in (2023, 2026)]
    ly = [y["cell_yield"] for y in yields if y["chemistry"] == "LFP" and y["year"] in (2023, 2026)]
    nmc_y = (k["greet2020_nmc811"][0] / max(ny), k["greet2020_nmc811"][0] / min(ny))
    lfp_y = (k["greet2020_lfp"][0] / max(ly), k["greet2020_lfp"][0] / min(ly))
    v["y_nmc_range"] = f"{nmc_y[0]:.2f} to {nmc_y[1]:.2f}"
    v["y_lfp_range"] = f"{lfp_y[0]:.2f} to {lfp_y[1]:.2f}"
    crow = [
        tr("Argonne GREET 2020, NMC811", ["70.6 kWh car pack, design", f'{k["greet2020_nmc811"][0]:.3f}', f'{k["greet2020_nmc811"][1]:.3f}', "model; used in the release of 24 November 2026; " + cite("recipe", "GREET 2020")], {1, 2}),
        tr("Argonne GREET 2020, LFP", ["70.6 kWh car pack, design", f'{k["greet2020_lfp"][0]:.3f}', f'{k["greet2020_lfp"][1]:.3f}', "model; used in the release of 24 November 2026; " + cite("recipe", "GREET 2020")], {1, 2}),
        tr("Argonne GREET 2023, NMC811", ["300-mile car pack, design (25.02% and 17.51% of pack mass at 196.4 Wh/kg)", f'{k["greet2023_nmc811"][0]:.3f}', f'{k["greet2023_nmc811"][1]:.3f}', "model; " + cite("greet2023", "GREET 2023")], {1, 2}),
        tr("Argonne GREET 2023, LFP", ["300-mile car pack, design (27.80% and 14.32% of pack mass at 144.0 Wh/kg)", f'{k["greet2023_lfp"][0]:.3f}', f'{k["greet2023_lfp"][1]:.3f}', "model; " + cite("greet2023", "GREET 2023")], {1, 2}),
        tr("Volkswagen ID.3 cell, measured", ["one pouch cell: 481.4 g cathode coating, 352.2 g anode coating, 295.4 Wh", f'{k["id3_teardown"][0]:.3f}', f'{k["id3_teardown"][1]:.3f}', "measurement; coatings include binder and conductive additive; " + cite("teardown_id3", "teardown, 2022")], {1, 2}),
        tr("GREET 2020 divided by cell yield, NMC811", [f"yields of {pct(min(ny), 0)} to {pct(max(ny), 0)} (2023 and 2026)", v["y_nmc_range"], f'{k["greet2020_nmc811"][1] / max(ny):.2f} to {k["greet2020_nmc811"][1] / min(ny):.2f}', "Modelled; yields are cost-model inputs; " + cite("batpac2024", "ANL/CSE-24/1")], {1, 2}),
        tr("GREET 2020 divided by cell yield, LFP", [f"yields of {pct(min(ly), 0)} to {pct(max(ly), 0)} (2023 and 2026)", v["y_lfp_range"], f'{k["greet2020_lfp"][1] / max(ly):.2f} to {k["greet2020_lfp"][1] / min(ly):.2f}', "Modelled; yields are cost-model inputs; " + cite("batpac2024", "ANL/CSE-24/1")], {1, 2}),
    ]
    v["content_rows"] = "\n".join(crow)

    # --- qualification
    qrows = []
    spans = {}
    for case in practice["qualification"]:
        for e in case["events"]:
            qrows.append(tr(escape(case["case"]), [e["date"], escape(e["what"]), escape(e["class"]), cite(e["source"])]))
        if case.get("start"):
            spans[case["case"]] = months_between(case["start"], case["last"])
    v["qual_rows"] = "\n".join(qrows)
    nov = spans["NOVONIX synthetic graphite for Panasonic Energy"]
    syr = spans["Syrah natural graphite (Vidalia) for Tesla"]
    basf = spans["BASF Schwarzheide cathode material for CATL"]
    need(nov >= 24 and syr >= 24, "a graphite qualification span is no longer two years or more")
    need(min(spans.values()) == basf and max(spans.values()) == syr, "the shortest and longest recorded spans changed")
    v["novonix_months"], v["syrah_months"] = str(nov), str(syr)
    v["qual_min"], v["qual_max"] = str(basf), str(syr)

    # --- Chinese measures
    v["measure_rows"] = "\n".join(
        tr(escape(m["name"]) + " (" + cite(m["source"], "text") + ")", [m["announced"], m["in_force"], escape(m["items"]), escape(m["status"])])
        for m in practice["china_measures"])

    # --- episode
    ag = "38011000"
    sn22, sn23 = rec.window(ag, "2022-09", "2022-11"), rec.window(ag, "2023-09", "2023-11")
    dm22, dm23 = rec.window(ag, "2022-12", "2023-05"), rec.window(ag, "2023-12", "2024-05")
    need(sn23 < sn22, "Chinese artificial graphite was no longer falling before the rule applied")
    need(dm23 < dm22, "Chinese artificial graphite no longer fell in the six months after the rule")
    v["ep_sepnov"], v["ep_decmay"] = moved(sn23, sn22), moved(dm23, dm22)
    shares = [rec.monthly[(ag, m)]["china_kg"] / rec.monthly[(ag, m)]["kg"]
              for m in ("2023-12", "2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-06", "2024-07", "2024-08")]
    v["ep_share_min"], v["ep_share_max"] = pct(min(shares)), pct(max(shares))
    y23, y24 = rec.a(ag, "2023"), rec.a(ag, "2024")
    v["ep_year"] = moved(y24["china_kg"], y23["china_kg"])
    v["ep_2023_t"], v["ep_2024_t"] = fmt(y23["china_kg"] / 1000), fmt(y24["china_kg"] / 1000)
    need(y24["kg"] < y23["kg"], "imports of artificial graphite from all origins no longer fell in 2024")
    v["ep_all_year"] = f'{abs(y24["kg"] / y23["kg"] - 1) * 100:.1f}%'
    uv = {y: rec.a(ag, y)["china_eur"] / rec.a(ag, y)["china_kg"] for y in ("2023", "2024", "2025")}
    need(uv["2025"] < uv["2024"] < uv["2023"], "the unit value of Chinese artificial graphite no longer fell each year")
    v["ep_uv_2023"], v["ep_uv_2024"], v["ep_uv_2025"] = f'{uv["2023"]:.2f}', f'{uv["2024"]:.2f}', f'{uv["2025"]:.2f}'
    nat = "25041000"
    n22, n23 = rec.window(nat, "2022-12", "2023-05"), rec.window(nat, "2023-12", "2024-05")
    need(n23 > n22, "Chinese natural graphite no longer rose in December 2023 to May 2024")
    v["ep_nat_decmay"] = moved(n23, n22)
    v["ep_nat_jan"] = fmt(rec.monthly[(nat, "2024-01")]["china_kg"] / 1000)
    v["ep_nat_mar"] = fmt(rec.monthly[(nat, "2024-03")]["china_kg"] / 1000)
    erows = []
    for state in ("PL", "HU", "DE", None):
        a1, a2 = rec.member_window(ag, "2022-09", "2022-11", state), rec.member_window(ag, "2023-09", "2023-11", state)
        b1, b2 = rec.member_window(ag, "2022-12", "2023-05", state), rec.member_window(ag, "2023-12", "2024-05", state)
        if state is None:
            need(abs(a2 - sn23) <= 0.02 * sn23 and abs(b2 - dm23) <= 0.02 * dm23, "member-state sums no longer match the EU series")
        erows.append(tr(name(state) if state else "EU-27, all member states",
                        [fmt(a1 / 1000), fmt(a2 / 1000), change(a2, a1, 0), fmt(b1 / 1000), fmt(b2 / 1000), change(b2, b1, 0)], {0, 1, 2, 3, 4, 5}))
    v["episode_rows"] = "\n".join(erows)
    series = []
    for (l, m), r in sorted(rec.monthly.items()):
        if l == ag and m <= "2025-12":
            series.append((m, r["china_kg"] / 1e6, r["kg"] / 1e6))
    for m in sorted({m for (l, m) in rec.monthly if l == "38011010"}):
        a, b = rec.monthly[("38011010", m)], rec.monthly[("38011090", m)]
        series.append((m, (a["china_kg"] + b["china_kg"]) / 1e6, (a["kg"] + b["kg"]) / 1e6))
    v["chart_episode"] = chart_episode(series, [("2023-10", "20 October 2023: graphite licensing announced"),
                                                ("2023-12", "1 December 2023: graphite licensing applies"),
                                                ("2025-10", "9 October 2025: Announcement 2025 No. 58, suspended before it applied")])

    # --- batteries inside goods (Modelled)
    emb = inputs["embedded"]
    bev, bev_cn = rec.good(emb["bev_line"], "2025", "all"), rec.good(emb["bev_line"], "2025", "CN")
    phev, phev_cn = rec.good(emb["phev_line"], "2025", "all"), rec.good(emb["phev_line"], "2025", "CN")
    gwh = lambda units, kwh: int(units) * kwh / 1e6
    b, p = emb["bev_kwh"], emb["phev_kwh"]
    v["bev_units"], v["bev_cn_units"] = fmt(int(bev["units"])), fmt(int(bev_cn["units"]))
    v["bev_gwh_low"], v["bev_gwh_high"] = f'{gwh(bev["units"], b["low"]):.1f}', f'{gwh(bev["units"], b["high"]):.1f}'
    v["bev_cn_gwh_low"], v["bev_cn_gwh_high"] = f'{gwh(bev_cn["units"], b["low"]):.1f}', f'{gwh(bev_cn["units"], b["high"]):.1f}'
    whs = [w["value"] for w in emb["accumulator_wh_per_kg"]]
    acc_kg, acc_cn_kg = li["2025"]["kg"], li["2025"]["china_kg"]
    v["acc_gwh_low"], v["acc_gwh_high"] = fmt(acc_kg * min(whs) / 1e9), fmt(acc_kg * max(whs) / 1e9)
    erow = [
        tr("New battery-electric cars (8703 80 10)", [fmt(int(bev["units"])) + " units", fmt(int(bev_cn["units"])) + " units",
            f'{b["low"]} to {b["high"]} kWh a car: {escape(b["low_basis"])}; {escape(b["high_basis"])} ' + cite("iea_batteries"),
            f'{v["bev_gwh_low"]} to {v["bev_gwh_high"]}', f'{v["bev_cn_gwh_low"]} to {v["bev_cn_gwh_high"]}'], {0, 1, 3, 4}),
        tr("New petrol plug-in hybrid cars (8703 60 10)", [fmt(int(phev["units"])) + " units", fmt(int(phev_cn["units"])) + " units",
            f'{p["low"]} to {p["high"]} kWh a car: {escape(p["low_basis"])}; {escape(p["high_basis"])} ' + cite("iea_batteries"),
            f'{gwh(phev["units"], p["low"]):.1f} to {gwh(phev["units"], p["high"]):.1f}',
            f'{gwh(phev_cn["units"], p["low"]):.1f} to {gwh(phev_cn["units"], p["high"]):.1f}'], {0, 1, 3, 4}),
        tr("Lithium-ion accumulators (8507 60 00)", [fmt(acc_kg / 1000) + " t", fmt(acc_cn_kg / 1000) + " t",
            f'{min(whs):.1f} to {max(whs):.1f} Wh per kg: ' + "; ".join(f'{w["value"]:.1f} {escape(w["basis"])}' for w in emb["accumulator_wh_per_kg"]),
            f'{v["acc_gwh_low"]} to {v["acc_gwh_high"]}', f'{fmt(acc_cn_kg * min(whs) / 1e9)} to {fmt(acc_cn_kg * max(whs) / 1e9)}'], {0, 1, 3, 4}),
    ]
    v["embedded_rows"] = "\n".join(erow)
    iea = inputs["iea_2026"]
    v["iea_eu_share"], v["iea_twh"] = iea["eu_share_of_global_ev_deployment"], f'{iea["global_ev_deployment_twh"]:.1f}'
    v["iea_eu_gwh"] = f'{iea["global_ev_deployment_twh"] * iea["eu_share_low"] * 1000:.0f} to {iea["global_ev_deployment_twh"] * iea["eu_share_high"] * 1000:.0f}'
    v["iea_components_quote"] = escape(iea["components_quote"])
    v["nmc_gwh_low"] = f'{nmc["kg"] / k["id3_teardown"][0] / 1e6:.1f}'
    v["nmc_gwh_high"] = f'{nmc["kg"] / k["greet2023_nmc811"][0] / 1e6:.1f}'
    v["ag10_gwh_low"] = f'{ag10["kg"] / k["id3_teardown"][1] / 1e6:.1f}'
    v["ag10_gwh_high"] = f'{ag10["kg"] / k["greet2023_nmc811"][1] / 1e6:.1f}'
    v["ebike_units"] = fmt(int(rec.good("87116010", "2025", "all")["units"]))

    # --- IEA tables kept from the earlier release
    v["production"] = "\n".join(tr(escape(i["step"]), [i["year"], escape(i["share"]), escape(i["scope"])]) for i in inputs["production_crosswalk"])
    v["chemistry"] = "\n".join(tr(escape(i["family"]), [i["year"], escape(i["cathode_material"]), escape(i["cells"])]) for i in inputs["chemistry_crosswalk"])
    return v


def trade_rows(trade):
    year = trade["years"][-1]
    annual = trade["years_data"][str(year)]
    for code, item in trade["codes"].items():
        record = annual[code]
        top = next(iter(record["exporters"]), None)
        usd = "$" + fmt(record["world_usd"] / 1e9, 1) + " billion" if record["world_usd"] else "—"
        cells = "".join(f"<td>{escape(str(x))}</td>" for x in (usd, f'{top["name"]} · {top["share"]:.0%}' if top else "—", TRADE_NOTES[code]))
        yield f'<tr data-trade-code="{code}"><th scope="row">{escape(item["title"])} (HS {code})</th>{cells}</tr>'


def filed_text(filed_model):
    text = (HERE / "filed_2026-11-24.html.in").read_text(encoding="utf-8").rstrip("\n")
    traced = filed_model["cases"]["traced"]
    need(abs(traced["NMC811"]["horizon_loss_fraction"] - 0.2325) < 1e-9 and abs(traced["LFP"]["horizon_loss_fraction"] - 0.38) < 1e-9,
         "the filed model no longer reproduces the filed losses of 23.25% and 38%")
    need("Across the full period, NMC811 loses 23.25% and LFP loses 38%." in text, "the filed text was altered")
    return text.replace("<h3", "<h4").replace("</h3>", "</h4>").replace("<h2", "<h3").replace("</h2>", "</h3>")


def build():
    inputs = load("evidence_inputs.json")
    plants = load("data/plants.json")
    practice = load("data/practice.json")
    rec = Records()
    v = evaluate(inputs, rec, plants, practice)

    filed_inputs = load("filed_2026-11-24_inputs.json")
    filed_model = calculate(filed_inputs)
    filed_addendum = calculate_followup(filed_inputs, filed_model, load("followup_inputs.json"))
    v["filed"] = filed_text(filed_model)

    trade = load("out/battery_trade.json")
    v["trade_year"] = str(trade["years"][-1])
    v["trade_rows"] = "\n".join(trade_rows(trade))
    sources = inputs["sources"]
    v["sources"] = "\n".join(
        f'<li id="source-{key}">' + (f'<a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a>' if s["url"] else escape(s["title"]))
        + f' · {escape(s["vintage"])} · {escape(s["kind"])}</li>' for key, s in sources.items())
    v.update({"title": escape(TITLE), "deck": escape(DECK), "version": inputs["version"]})

    html = Template((HERE / "article.html.in").read_text(encoding="utf-8")).substitute(v)
    need("${" not in html, "the page has an unfilled placeholder")
    for word in ("stranglehold", "weaponis", "crisis"):
        need(word not in html.lower(), f"the page uses the word {word}")
    results = {key: value for key, value in v.items() if not key.startswith(("chart_", "filed", "sources")) and not key.endswith("_rows")
               and key not in ("imports_2025", "imports_2026", "production", "chemistry", "no_line", "trade_rows")}
    record = {
        "title": "Lithium-ion battery chain",
        "h1": TITLE,
        "deck": DECK,
        "published": True,
        "version": inputs["version"],
        "sources": {k: {"title": s["title"], "url": s["url"]} for k, s in sources.items()},
        "chokepoint": {
            "product": "Battery cells",
            "stage": "Cathode and anode materials",
            "mechanism": "capability",
            "research": True,
            "physics": "Qualified active materials feed chemistry-specific cell lines. Supply is concentrated by production location.",
            "holder": "China",
            "share": "About 85% of cathode and over 90% of anode output for electric car batteries (2025)",
            "control": "—",
            "conf": "estimate",
        },
        "results": results,
        "filed_2026_11_24": {"model": filed_model, "review_addendum": filed_addendum},
        "trade_display_boundaries": TRADE_NOTES,
    }
    (HERE / "out" / "battery_chain.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (HERE / "battery-chain.html").write_text(html, encoding="utf-8", newline="\n")
    return record, html


if __name__ == "__main__":
    build()
    print("battery-chain: written battery-chain.html and out/battery_chain.json")
