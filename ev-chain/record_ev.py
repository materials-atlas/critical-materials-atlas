"""Build the electric-vehicle study and its record from data files in this folder.

Reads   evidence_inputs.json            figures and quotations transcribed from the sources
        data/comext_ev.json             Eurostat Comext cells: member-state months, EU-27 months, origins
        data/registrations.json         Eurostat road_eqr_carpda, new passenger cars by motor energy
        data/prodcom_ev.json            EU sold production and extra-EU exports (copied from the shared layer)
        data/plants.csv                 plant register, from company documents
        data/linked_assembly.csv        assembly linked to Chinese owners or kits, and EU brands made in China
        data/statements.csv             dated statements, quoted exactly
        out/ev_trade.json               world trade by value (BACI), unchanged
        article.html.in                 the page text
        filed_2026-11-24.html.in        the page as filed on 24 and 25 November 2026, kept verbatim
Writes  out/ev_chain.json and ev-chain.html

Nothing here downloads. Every share, sum and ratio on the page is computed below, and the build
stops with a plain message when a sentence of the page would no longer match the numbers.
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path
from string import Template

import ev_records as R

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
FILED = HERE / "filed_2026-11-24.html.in"
RECORD = OUT / "ev_chain.json"
ARTICLE = HERE / "ev-chain.html"
REVISION = "2026-12-13"
REVISION_TEXT = "13 December 2026"
YEARS = ("2022", "2023", "2024", "2025", "2026")
YEAR_LABEL = {"2026": "Jan to Sep 2026"}
NAVY, TEAL, AMBER, GREY, INK = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
MEMBER_NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
    "DK": "Denmark", "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece",
    "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg",
    "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
    "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia",
}
ORIGIN_NAMES = {"US": "United States", "KR": "South Korea", "GB": "United Kingdom"}
SHORT = {
    "vw_zwickau": "Volkswagen, Zwickau", "vw_emden": "Volkswagen, Emden", "vw_dresden": "Volkswagen, Dresden",
    "vw_app550": "Volkswagen, APP550", "audi_report_2025": "Audi Report 2025", "skoda_report_2025": "Skoda Annual Report 2025",
    "porsche_report_2025": "Porsche report 2025", "seat_martorell": "SEAT, 3 June 2026", "bmw_report_2025": "BMW Group Report 2025",
    "bmw_edrive": "BMW, 2021", "bmw_ix3": "BMW iX3 press kit", "mercedes_production": "Mercedes-Benz production",
    "tesla_berlin": "Teslarati (trade press)", "ford_cologne": "Ford, 1 December 2026", "renault_urd_2025": "Renault 2025 URD",
    "stellantis_tychy": "Stellantis, Tychy", "stellantis_opel": "Opel, 2025", "volvo_ghent": "Volvo Cars, 25 April 2025",
    "hyundai_nosovice": "Hyundai, HMMC", "kia_zilina": "Kia, 26 March 2026", "iea_trade": "IEA",
    "mintur_chery": "Spanish Ministry of Industry", "magna_xpeng": "Automotive Logistics (trade press)",
    "stellantis_b10": "Stellantis, 16 October 2026", "byd_szeged": "CnEVPost (trade press)",
    "reg_2024_2754": "Regulation (EU) 2024/2754", "dec_2026_328": "Decision (EU) 2026/328",
}
TRADE_BOUNDARIES = {
    "870380": "Finished cars powered solely by an electric motor. Excludes plug-in hybrids. No origin for the parts inside the car is recorded here.",
    "850760": "Lithium-ion accumulators across end uses. Includes cells, modules and packs. EV end use and the origin of upstream inputs cannot be isolated.",
}
CHOKEPOINT = {
    "product": "Electric vehicles",
    "stage": "Potential assembly and component constraints",
    "mechanism": "capability",
    "physics": "Assembly and key components are concentrated. A binding stage depends on usable capacity, the vehicle design and the disruption.",
    "holder": "China (output)",
    "share": "Roughly 70% of electric-car output (2025)",
    "control": "—",
    "conf": "estimate",
    "research": True,
}


# ---------------------------------------------------------------- formatting

def n(value):
    return f"{value:,.0f}"


def pct(part, whole, places=1):
    return f"{100 * part / whole:.{places}f}%"


def eur(value):
    return f"€{value:,.0f}"


def row(label, cells, attrs=""):
    data = "".join(f'<td class="n">{cell}</td>' for cell in cells)
    return f'<tr{attrs}><th scope="row">{label}</th>{data}</tr>'


def text_row(label, cells):
    data = "".join(f"<td>{cell}</td>" for cell in cells)
    return f'<tr><th scope="row">{label}</th>{data}</tr>'


def link(sources, key, label=None):
    source = sources[key]
    return f'<a href="{escape(source["url"], quote=True)}">{escape(label or source["title"])}</a>'


def links(sources, keys):
    return " · ".join(link(sources, k, SHORT.get(k)) for k in keys.split(";") if k)


def per_unit(cell, index):
    return cell[index] / cell[0] if cell[0] else 0


def fail(message):
    raise SystemExit(f"ev study: {message}")


# ---------------------------------------------------------------- evaluation

def evaluate(inputs, comext, regs, prodcom):
    res = {}
    months = comext["months"]

    # 1. Member-state cells add up to the published EU-27 totals.
    for code in (R.BEV, R.PHEV, R.HEV):
        for partner in ("CN", "EXT"):
            for period in YEARS:
                if code == R.HEV and period == "2022":
                    continue
                eu = R.eu_total(comext, code, partner, period)
                members = R.split_by_mass(comext, code, partner, period)["total"]
                if eu is None or eu[0] != members[0] or abs(eu[2] - members[2]) > 2:
                    fail(f"member-state cells do not add up to the EU-27 total for {code} {partner} {period}")
    for code in (R.BEV, R.PHEV, R.HEV):
        for year in ("2023", "2024", "2025"):
            origin = comext["annual_origin"][code][year]["EXT_EU27_2020"]
            monthly = R.eu_total(comext, code, "EXT", year)
            if origin[0] != monthly[0]:
                fail(f"annual and monthly extra-EU counts differ for {code} {year}")

    # 2. What the battery-electric line holds, by mean mass per unit of each member-month cell.
    split = {p: {y: R.split_by_mass(comext, R.BEV, p, y) for y in YEARS + ("ip", "pre", "post1", "post2")}
             for p in ("CN", "OTHER", "EXT")}
    res["split"] = split
    tests = {}
    for lo, hi in R.THRESHOLD_TESTS:
        tests[f"{lo}-{hi}"] = {y: R.split_by_mass(comext, R.BEV, "CN", y, lo, hi) for y in ("2025", "2026")}
    res["threshold_tests"] = tests
    res["light_floor"] = {y: split["CN"][y]["light"][0] - split["CN"][y]["light"][1] / per_unit(split["CN"][y]["car"], 1)
                          for y in YEARS}
    if not res["light_floor"]["2025"] > 0.75 * split["CN"]["2025"]["light"][0]:
        fail("the mass bound on cars hidden in light cells no longer leaves most light units as light vehicles")
    cn25 = split["CN"]["2025"]
    light_share_25 = cn25["light"][0] / cn25["total"][0]
    if not 0.15 <= light_share_25 <= 0.30:
        fail("the light-vehicle share of China-origin units in 2025 is no longer about a fifth")
    if per_unit(cn25["light"], 1) > 400:
        fail("the light cells of 2025 no longer average under 400 kg a unit")
    for case in tests.values():
        share = case["2025"]["light"][0] / case["2025"]["total"][0]
        if not 0.15 <= share <= 0.30:
            fail("a threshold test moves the light share out of the stated range")
    # Light cells by member state, 2025
    light_members = R.by_member(comext, R.BEV, "CN", "2025", "light")
    res["light_members_2025"] = dict(sorted(light_members.items(), key=lambda kv: -kv[1][0]))

    # 3. Units and value side by side, car-mass cells.
    side = {}
    for y in YEARS:
        cn, other = split["CN"][y]["car"], split["OTHER"][y]["car"]
        side[y] = {
            "cn": cn, "other": other,
            "share_units": cn[0] / (cn[0] + other[0]), "share_value": cn[2] / (cn[2] + other[2]),
            "line_share_units": split["CN"][y]["total"][0] / split["EXT"][y]["total"][0],
            "line_share_value": split["CN"][y]["total"][2] / split["EXT"][y]["total"][2],
        }
        if side[y]["share_value"] >= side[y]["share_units"]:
            fail(f"China's value share is no longer below its unit share in {y}")
    res["side"] = side
    if round(100 * side["2025"]["line_share_units"], 1) != 59.2 or round(100 * side["2025"]["line_share_value"], 1) != 42.9:
        fail("the line shares of 2025 no longer match the filed 59.2% and 42.9%")

    # 4. Origins of the line, 2025.
    origins = comext["annual_origin"][R.BEV]["2025"]
    ext = origins["EXT_EU27_2020"]
    res["origins_2025"] = [(code, cell) for code, cell in origins.items() if code != "EXT_EU27_2020" and cell][:10]
    res["origins_ext_2025"] = ext
    res["origins_ytd"] = comext["jan_sep_2026_origin"][R.BEV]

    # 5. Registrations, like with like.
    reg = {y: R.registrations(regs, "ELC", "EU27_2020", y) for y in ("2022", "2023", "2024", "2025")}
    res["registrations"] = reg
    res["per100"] = {y: {"car": 100 * split["CN"][y]["car"][0] / reg[y],
                         "car_mixed": 100 * (split["CN"][y]["car"][0] + split["CN"][y]["mixed"][0]) / reg[y],
                         "line": 100 * split["CN"][y]["total"][0] / reg[y]} for y in reg}
    if not res["per100"]["2025"]["car"] < res["per100"]["2024"]["car"]:
        fail("China-origin car-mass arrivals per 100 registrations no longer fell from 2024 to 2025")

    # 6. Europe's own output and exports.
    bev = prodcom["products"]["bev"]
    eu_prod = {}
    for item in bev["production"]:
        for year, cell in item["years"].items():
            eu_prod[year] = {"q": cell["eu27"]["quantity"], "flag": cell["eu27"]["quantity_flag"],
                             "base": cell["eu27"]["quantity_rounding_base"], "code": item["code"],
                             "members": cell["members_published"]}
    if eu_prod["2024"]["q"] != 1629320:
        fail("PRODCOM sold production of 2024 is no longer 1,629,320")
    res["prodcom"] = eu_prod
    m25 = [m for m in eu_prod["2025"]["members"] if m["quantity"]]
    res["prodcom_members_2025"] = sorted(m25, key=lambda m: -m["quantity"])
    res["prodcom_members_sum_2025"] = sum(m["quantity"] for m in m25)
    phev = prodcom["products"]["phev"]
    res["prodcom_phev_2025"] = [i for i in phev["production"] if "2025" in i["years"]][0]["years"]["2025"]["eu27"]
    res["exports"] = bev["exports"]
    res["export_destinations"] = bev["export_destinations"]

    # 7. The record of the duty: windows.
    win = {}
    for key in ("ip", "pre", "post1", "post2"):
        cn_car, oth_car = split["CN"][key]["car"], split["OTHER"][key]["car"]
        win[key] = {
            "cn_car": cn_car, "other_car": oth_car, "share": cn_car[0] / (cn_car[0] + oth_car[0]),
            "cn_light": split["CN"][key]["light"], "cn_total": split["CN"][key]["total"],
            "phev_cn": R.split_by_mass(comext, R.PHEV, "CN", key)["total"],
            "hev_cn": R.split_by_mass(comext, R.HEV, "CN", key)["total"] if key != "ip" else None,
        }
    res["windows"] = win
    if not (win["post1"]["cn_car"][0] < win["pre"]["cn_car"][0] < win["post2"]["cn_car"][0]):
        fail("China-origin car-mass arrivals no longer fell after the duty and then rose above the earlier level")
    if not (per_unit(win["pre"]["cn_car"], 2) > per_unit(win["post1"]["cn_car"], 2) > per_unit(win["post2"]["cn_car"], 2)):
        fail("the declared value per China-origin car no longer fell window by window")
    if not (win["pre"]["phev_cn"][0] < win["post1"]["phev_cn"][0] < win["post2"]["phev_cn"][0]):
        fail("China-origin petrol plug-in hybrid arrivals no longer rose window by window")
    members = {}
    for key in ("pre", "post1", "post2"):
        for member, cell in R.by_member(comext, R.BEV, "CN", key, "car").items():
            members.setdefault(member, {})[key] = cell
    res["members"] = dict(sorted(members.items(), key=lambda kv: -kv[1].get("pre", [0])[0]))
    phev_members = {}
    for key in ("pre", "post2"):
        for member, cell in R.by_member(comext, R.PHEV, "CN", key).items():
            phev_members.setdefault(member, {})[key] = cell
    res["phev_members"] = dict(sorted(phev_members.items(), key=lambda kv: -kv[1].get("post2", [0])[0]))

    # Monthly series for the chart.
    res["series"] = {
        "bev_car": [c[0] for c in R.monthly_class_cells(comext, R.BEV, "CN", "car")],
        "bev_light": [c[0] for c in R.monthly_class_cells(comext, R.BEV, "CN", "light")],
        "phev": [c[0] if c else None for c in comext["eu_monthly"][R.PHEV]["CN"]],
        "hev": [c[0] if c else None for c in comext["eu_monthly"][R.HEV]["CN"]],
        "bev_car_value": [per_unit(c, 2) for c in R.monthly_class_cells(comext, R.BEV, "CN", "car")],
    }

    # 8. The hybrid quota against recent arrivals.
    q = inputs["safeguard"]["quota_quarters_china"]
    if sum(units for _, units in q) != 191780:
        fail("China's quarterly quotas no longer add up to 191,780")
    recent = [i for i, m in enumerate(months) if "2026-07" <= m <= "2026-09"]
    hyb = {}
    for code in (R.HEV, R.PHEV, R.DIESEL_HEV, R.DIESEL_PHEV):
        hyb[code] = [comext["eu_monthly"][code]["CN"][i][0] for i in recent]
    res["quota"] = {"quarters": q, "recent_months": [months[i] for i in recent], "lines": hyb,
                    "petrol_sum": sum(hyb[R.HEV]) + sum(hyb[R.PHEV]),
                    "diesel_sum": sum(hyb[R.DIESEL_HEV]) + sum(hyb[R.DIESEL_PHEV])}
    if not res["quota"]["petrol_sum"] > 2 * q[0][1]:
        fail("China-origin petrol hybrid arrivals of July to September 2026 are no longer more than twice the first quarterly quota")

    # 9. Bodies for industrial assembly from China.
    bodies, bodies_year, bodies_light = {}, {}, {}
    for member, series in comext["member_monthly"][R.BODIES].items():
        for i, cell in enumerate(series.get("CN", [])):
            if not cell or not cell[0]:
                continue
            year = months[i][:4]
            slot = bodies.setdefault(member, {}).setdefault(year, {"all": [0, 0, 0], "outliers": []})
            slot["all"] = R.add(slot["all"], cell)
            if cell[1] / cell[0] < 200:
                slot["outliers"].append((months[i], cell))
                bodies_light[(member, year)] = R.add(bodies_light.get((member, year), [0, 0, 0]), cell)
            else:
                bodies_year[year] = R.add(bodies_year.get(year, [0, 0, 0]), cell)
    res["bodies"] = bodies
    res["bodies_year"] = bodies_year
    res["bodies_light"] = bodies_light
    if not (bodies_year["2023"][0] < 1000 and bodies_year.get("2024", [0])[0] < 1000):
        fail("bodies from China in cells of 200 kg or more a unit are no longer below 1,000 a year in 2023 and 2024")
    es_may = [c for m, c in bodies["ES"]["2026"]["outliers"] if m == "2026-05"]
    if not es_may or es_may[0][0] != 37716:
        fail("the Spanish cell of May 2026 under the bodies line is no longer 37,716 units")
    if bodies["AT"]["2026"]["all"][0] != 39850 or bodies["AT"]["2025"]["all"][0] != 7176:
        fail("Austria's imports of bodies from China no longer match 7,176 and 39,850")

    # 10. Modelled contents of the China-origin car-mass imports of 2025.
    units_bev = split["CN"]["2025"]["car"][0]
    units_phev = R.split_by_mass(comext, R.PHEV, "CN", "2025")["car"][0]
    kwh, pkwh = inputs["iea"]["bev_kwh"], inputs["iea"]["phev_kwh"]
    mag = inputs["magnets"]
    res["modelled"] = {
        "units_bev": units_bev, "units_phev": units_phev,
        "gwh": {k: units_bev * kwh[k] / 1e6 for k in ("low", "central", "high")},
        "gwh_phev": {k: units_phev * pkwh[k] / 1e6 for k in ("low", "central")},
        "magnets_central": (units_bev * mag["pm_share_bev"]["central"] + units_phev) * mag["kg_per_motor"]["central"] / 1000,
        "magnets_kg_low": (units_bev * mag["pm_share_bev"]["central"] + units_phev) * mag["kg_per_motor"]["low"] / 1000,
        "magnets_kg_high": (units_bev * mag["pm_share_bev"]["central"] + units_phev) * mag["kg_per_motor"]["high"] / 1000,
        "magnets_share_high": (units_bev * mag["pm_share_bev"]["high"] + units_phev) * mag["kg_per_motor"]["central"] / 1000,
    }

    # 11. The Commission's counts against today's Comext cells.
    res["commission_ip"] = inputs["cvd"]["ip_imports_china"]
    if abs(split["CN"]["ip"]["car"][0] - res["commission_ip"]["member_state_customs"]) > 15000:
        fail("car-mass China-origin cells of the investigation period no longer come close to the Commission's member-state count")
    return res


# ---------------------------------------------------------------- charts

def line_chart(res, months):
    series = res["series"]
    width, height, left, right, top, bottom = 760, 320, 58, 120, 18, 40
    plot_w, plot_h = width - left - right, height - top - bottom
    peak = max(v for key in ("bev_car", "bev_light", "phev", "hev") for v in series[key] if v)
    top_value = ((peak // 10000) + 1) * 10000
    def x(i):
        return left + plot_w * i / (len(months) - 1)
    def y(v):
        return top + plot_h * (1 - v / top_value)
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-labelledby="chart1-title" style="{FONT};font-size:11px">',
             '<title id="chart1-title">China-origin arrivals by month under four customs lines, January 2022 to September 2026</title>']
    for tick in range(0, top_value + 1, 20000):
        parts.append(f'<line x1="{left}" x2="{left + plot_w}" y1="{y(tick):.1f}" y2="{y(tick):.1f}" stroke="#e3e8ea"/>')
        parts.append(f'<text x="{left - 6}" y="{y(tick) + 4:.1f}" text-anchor="end" fill="{INK}">{tick // 1000}k</text>')
    for i, m in enumerate(months):
        if m.endswith("-01"):
            parts.append(f'<text x="{x(i):.1f}" y="{height - bottom + 16}" text-anchor="middle" fill="{INK}">{m[:4]}</text>')
    events = (("2024-07", "provisional duty"), ("2024-11", "definitive duty"), ("2026-02", "undertaking"))
    for m, label in events:
        i = months.index(m)
        parts.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{top}" y2="{top + plot_h}" stroke="{GREY}" stroke-dasharray="4 3"/>')
        parts.append(f'<text x="{x(i) + 3:.1f}" y="{top + 10}" fill="{INK}" font-size="10">{label}</text>')
    styles = (("bev_car", TEAL, "Battery-electric, car-mass cells"), ("phev", NAVY, "Petrol plug-in hybrid"),
              ("hev", AMBER, "Petrol hybrid, not plugged in"), ("bev_light", GREY, "Battery-electric line, light cells"))
    for key, colour, label in styles:
        points = [(i, v) for i, v in enumerate(series[key]) if v is not None and not (key == "hev" and months[i] < "2023-01")]
        path = " ".join(f"{'M' if k == 0 else 'L'}{x(i):.1f},{y(v):.1f}" for k, (i, v) in enumerate(points))
        parts.append(f'<path d="{path}" fill="none" stroke="{colour}" stroke-width="2"/>')
        for i, v in points:
            parts.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="2.2" fill="{colour}"><title>{label}, {months[i]}: {n(v)} units</title></circle>')
        last_i, last_v = points[-1]
        parts.append(f'<text x="{x(last_i) + 6:.1f}" y="{y(last_v) + 4:.1f}" fill="{colour}" font-weight="600">{n(last_v)}</text>')
    parts.append("</svg>")
    legend = " ".join(f'<span style="color:{c};font-weight:600">&#9632;</span> {label}' for _, c, label in styles)
    return "\n".join(parts), legend


def share_chart(res):
    side = res["side"]
    width, row_h, left, top = 760, 22, 130, 8
    height = top + len(YEARS) * (2 * row_h + 10) + 10
    plot_w = width - left - 70
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-labelledby="chart2-title" style="{FONT};font-size:11px">',
             "<title id=\"chart2-title\">China's share of extra-EU battery-electric cars of car mass, by units and by value</title>"]
    yy = top
    for year in YEARS:
        label = YEAR_LABEL.get(year, year)
        parts.append(f'<text x="{left - 8}" y="{yy + row_h + 4}" text-anchor="end" fill="{INK}">{label}</text>')
        for key, colour, name in (("share_units", TEAL, "units"), ("share_value", NAVY, "value")):
            value = side[year][key]
            w = plot_w * value
            parts.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{row_h - 4}" fill="{colour}"><title>{label}, share of {name}: {100 * value:.1f}%</title></rect>')
            parts.append(f'<text x="{left + w + 5:.1f}" y="{yy + row_h - 8}" fill="{INK}">{100 * value:.1f}% of {name}</text>')
            yy += row_h
        yy += 10
    parts.append("</svg>")
    return "\n".join(parts)


# ---------------------------------------------------------------- rendering

def render(inputs, comext, regs, prodcom, res, trade):
    S = inputs["sources"]
    months = comext["months"]
    v = {}
    sp = res["split"]
    cn25, cn26 = sp["CN"]["2025"], sp["CN"]["2026"]
    v["revision"] = REVISION
    v["revision_text"] = REVISION_TEXT
    v["comext_updated"] = comext["updated"][:10]
    v["cn_text"] = escape(inputs["cn_line"]["text"])
    v["cvd_product"] = escape(inputs["cvd"]["product_quote"])
    v["recital_714"] = escape(inputs["cvd"]["recital_714"])
    v["recital_736"] = escape(inputs["cvd"]["recital_736"])

    # Line content table
    rows = []
    for y in YEARS:
        c = sp["CN"][y]
        rows.append(row(YEAR_LABEL.get(y, y), [
            n(c["total"][0]), f'{n(c["light"][0])} <span class="note">({n(per_unit(c["light"], 1))} kg, {eur(per_unit(c["light"], 2))})</span>',
            n(c["mixed"][0]), f'{n(c["car"][0])} <span class="note">({n(per_unit(c["car"], 1))} kg, {eur(per_unit(c["car"], 2))})</span>',
            pct(c["light"][0], c["total"][0])]))
    v["holds_rows"] = "\n".join(rows)
    rows = []
    for y in YEARS:
        c = sp["OTHER"][y]
        rows.append(row(YEAR_LABEL.get(y, y), [
            n(c["total"][0]), f'{n(c["light"][0])} <span class="note">({n(per_unit(c["light"], 1))} kg)</span>',
            n(c["mixed"][0]), n(c["car"][0]), pct(c["light"][0], c["total"][0])]))
    v["holds_other_rows"] = "\n".join(rows)
    v["cn25_total"] = n(cn25["total"][0])
    v["cn25_light"] = n(cn25["light"][0])
    v["cn25_light_share"] = pct(cn25["light"][0], cn25["total"][0], 0)
    v["cn25_light_kg"] = n(per_unit(cn25["light"], 1))
    v["cn25_light_eur"] = eur(per_unit(cn25["light"], 2))
    v["cn25_mixed"] = n(cn25["mixed"][0])
    v["cn25_car"] = n(cn25["car"][0])
    v["cn25_car_kg"] = n(per_unit(cn25["car"], 1))
    v["cn25_light_floor"] = n(res["light_floor"]["2025"])
    v["cn25_hidden"] = n(cn25["light"][0] - res["light_floor"]["2025"])
    v["cn26_light"] = n(cn26["light"][0])
    v["cn26_total"] = n(cn26["total"][0])
    v["cn26_light_share"] = pct(cn26["light"][0], cn26["total"][0], 0)
    t1, t2 = res["threshold_tests"]["600-1400"]["2025"], res["threshold_tests"]["800-1000"]["2025"]
    v["test_light_low"] = n(min(t1["light"][0], t2["light"][0]))
    v["test_light_high"] = n(max(t1["light"][0], t2["light"][0]))
    v["test_car_low"] = n(min(t1["car"][0], t2["car"][0]))
    v["test_car_high"] = n(max(t1["car"][0], t2["car"][0]))
    lm = res["light_members_2025"]
    top_light = list(lm.items())[:4]
    v["light_members"] = ", ".join(f'{MEMBER_NAMES[m]} {n(c[0])} ({n(per_unit(c, 1))} kg)' for m, c in top_light)
    ip = sp["CN"]["ip"]
    cip = res["commission_ip"]
    v["ip_total"] = n(ip["total"][0])
    v["ip_light"] = n(ip["light"][0])
    v["ip_mixed"] = n(ip["mixed"][0])
    v["ip_car"] = n(ip["car"][0])
    v["c_ip_eurostat"] = n(cip["eurostat"])
    v["c_ip_ms"] = n(cip["member_state_customs"])
    v["c_ip_surv"] = n(cip["surveillance"])
    li = inputs["light_vehicles"]
    v["ami_kg"] = n(li["ami_mass_kg"])
    v["micro_kg"] = f'{li["microlino_mass_kg"][0]} to {li["microlino_mass_kg"][1]}'
    v["kenitra_quote"] = escape(li["kenitra_quote"])

    # Origins
    ext = res["origins_ext_2025"]
    names = comext["origin_names"]
    rows = []
    for code, cell in res["origins_2025"][:9]:
        ytd = res["origins_ytd"].get(code, [0, 0, 0])
        rows.append(row(escape(ORIGIN_NAMES.get(code, names.get(code, code))), [n(cell[0]), pct(cell[0], ext[0]), pct(cell[2], ext[2]),
                                                       n(per_unit(cell, 1)), eur(per_unit(cell, 2)), n(ytd[0])]))
    ytd_ext = R.eu_total(comext, R.BEV, "EXT", "2026")
    rows.append(row("All origins outside the EU", [n(ext[0]), "100%", "100%", n(per_unit(ext, 1)), eur(per_unit(ext, 2)),
                                                 n(ytd_ext[0])]))
    v["origin_rows"] = "\n".join(rows)
    ma = dict(res["origins_2025"]).get("MA")
    if ma is None:
        fail("Morocco is no longer among the ten largest origins of 2025")
    v["ma_units"] = n(ma[0])
    v["ma_kg"] = n(per_unit(ma, 1))

    # Units and value side by side
    rows = []
    for y in YEARS:
        s = res["side"][y]
        rows.append(row(YEAR_LABEL.get(y, y), [
            n(s["cn"][0]), n(s["other"][0]), f'{100 * s["share_units"]:.1f}%', f'{100 * s["share_value"]:.1f}%',
            eur(per_unit(s["cn"], 2)), eur(per_unit(s["other"], 2)),
            f'{100 * s["line_share_units"]:.1f}% / {100 * s["line_share_value"]:.1f}%']))
    v["side_rows"] = "\n".join(rows)
    s25 = res["side"]["2025"]
    v["s25_units"] = f'{100 * s25["share_units"]:.1f}%'
    v["s25_value"] = f'{100 * s25["share_value"]:.1f}%'
    v["s25_cn_eur"] = eur(per_unit(s25["cn"], 2))
    v["s25_other_eur"] = eur(per_unit(s25["other"], 2))
    v["s25_line_units"] = f'{100 * s25["line_share_units"]:.1f}%'
    v["s25_line_value"] = f'{100 * s25["line_share_value"]:.1f}%'
    s26 = res["side"]["2026"]
    v["s26_units"] = f'{100 * s26["share_units"]:.1f}%'
    v["s26_value"] = f'{100 * s26["share_value"]:.1f}%'
    v["share_chart"] = share_chart(res)

    # Registrations
    rows = []
    for y in ("2022", "2023", "2024", "2025"):
        p = res["per100"][y]
        rows.append(row(y, [n(res["registrations"][y]), n(sp["CN"][y]["car"][0]), f'{p["car"]:.1f}',
                            f'{p["car_mixed"]:.1f}', f'{p["line"]:.1f}']))
    v["reg_rows"] = "\n".join(rows)
    v["reg25"] = n(res["registrations"]["2025"])
    v["per100_25"] = f'{res["per100"]["2025"]["car"]:.1f}'
    v["per100_24"] = f'{res["per100"]["2024"]["car"]:.1f}'
    v["per100_line_25"] = f'{res["per100"]["2025"]["line"]:.1f}'
    v["per100_line_24"] = f'{res["per100"]["2024"]["line"]:.1f}'
    cvd = inputs["cvd"]
    v["c_reg"] = n(cvd["ip_registrations_after_import_china"])
    v["c_reg_share"] = cvd["ip_registration_share"].replace(",", ".").replace(" %", "%")
    b = cvd["ip_breakdown"]
    v["c_jv"] = b["eu_maker_joint_ventures"].replace(",", ".").replace(" %", "%")
    v["c_tesla"] = b["tesla"].replace(",", ".").replace(" %", "%")
    v["c_other"] = b["all_other"].replace(",", ".").replace(" %", "%")
    v["c_q2"] = cvd["q2_2024_all_other"].replace(",", ".").replace(" %", "%")
    v["recital_997"] = escape(cvd["recital_997"])
    v["recital_717"] = escape(cvd["recital_717"])
    v["iea_brands"] = escape(inputs["iea"]["brands"])
    v["iea_imports"] = escape(inputs["iea"]["eu_imports"])

    # Production
    pr = res["prodcom"]
    rows = []
    for y in sorted(pr):
        p = pr[y]
        flag = {":E": "estimate", ":R": f'rounded to {n(p["base"])}' if p["base"] else "rounded"}.get(p["flag"], "")
        rows.append(row(y, [n(p["q"]), flag]))
    v["prodcom_rows"] = "\n".join(rows)
    v["prod25"] = n(pr["2025"]["q"])
    v["prod24"] = n(pr["2024"]["q"])
    v["prod23"] = n(pr["2023"]["q"])
    mem = res["prodcom_members_2025"]
    v["prod_members_25"] = ", ".join(f'{MEMBER_NAMES[m["country"]]} {n(m["quantity"])}' for m in mem if m["quantity"] >= 1000)
    v["prod_members_rest"] = n(pr["2025"]["q"] - res["prodcom_members_sum_2025"])
    de = [m for m in mem if m["country"] == "DE"][0]["quantity"]
    v["prod_de_share"] = pct(de, pr["2025"]["q"], 0)
    ph = res["prodcom_phev_2025"]
    v["prod_phev_25"] = n(ph["quantity"])
    v["prod_phev_base"] = n(ph["quantity_rounding_base"])
    ex = res["exports"]
    rows = []
    for y in ("2022", "2023", "2024", "2025"):
        imp = sp["EXT"][y]["total"]
        rows.append(row(y, [n(ex[y]["su"]), n(imp[0]), n(ex[y]["su"] - imp[0]),
                            f'{ex[y]["eur"] / 1e9:.1f}', f'{imp[2] / 1e9:.1f}']))
    v["trade_rows"] = "\n".join(rows)
    v["exp25"] = n(ex["2025"]["su"])
    v["imp25"] = n(sp["EXT"]["2025"]["total"][0])
    dest = res["export_destinations"]["rows"][:3]
    v["export_dest"] = ", ".join(f'{escape(d["name"])} {n(d["su"])} ({100 * d["share"]:.0f}%)' for d in dest)
    v["c_prod"] = n(cvd["ip_production"])
    v["c_cap"] = n(cvd["ip_capacity"])
    v["c_util"] = pct(cvd["ip_production"], cvd["ip_capacity"], 0)
    v["c_prodcom_then"] = n(cvd["prodcom_2023_then"])
    v["recital_1057"] = escape(cvd["recital_1057"])
    v["iea_eu_output"] = escape(inputs["iea"]["eu_output"])
    v["iea_eu_owners"] = escape(inputs["iea"]["eu_output_owners"])
    plants = R.read_csv("plants.csv")
    rows = []
    for p in plants:
        src = links(S, p["sources"])
        out = escape(p["output"]) + (f' <span class="note">({escape(p["output_scope"])}; {escape(p["output_class"])})</span>' if p["output_scope"] else "")
        rows.append(text_row(f'{escape(p["place"])} <span class="note">({escape(p["country"])})</span>',
                             [escape(p["brand"]), escape(p["bev_models"]), escape(p["status"]), out, escape(p["supply"]), src]))
    v["plant_rows"] = "\n".join(rows)
    v["plant_count"] = str(len(plants))
    published = [p for p in plants if p["output_class"] == "company statement"]
    v["plant_published"] = str(len(published))
    bmw = inputs["bmw"]
    v["bmw_elec_25"] = n(bmw["all_electric_2025"])
    v["bmw_elec_24"] = n(bmw["all_electric_2024"])
    mo = inputs["motors"]
    v["renault_quote"] = escape(mo["renault_quote"])
    v["cleon"] = n(mo["renault_cleon_2025"])
    v["bmw_gen5_quote"] = escape(mo["bmw_gen5_quote"])
    v["bmw_gen6_quote"] = escape(mo["bmw_gen6_quote"])
    v["vw_quote"] = escape(mo["vw_app550_quote"])

    # Linked assembly
    rows = []
    for a in R.read_csv("linked_assembly.csv"):
        src = links(S, a["sources"])
        rows.append(text_row(escape(a["company"]), [f'{escape(a["place"])}, {escape(a["country"])}', escape(a["date"]),
                                                     escape(a["what_the_source_says"]), escape(a["class"]), src]))
    v["linked_rows"] = "\n".join(rows)

    # Bodies
    rows = []
    for member in ("AT", "ES"):
        for year in ("2025", "2026"):
            slot = res["bodies"][member][year]
            cell = slot["all"]
            for _, odd in slot["outliers"]:
                cell = R.sub(cell, odd)
            rows.append(row(f'{MEMBER_NAMES[member]}, {YEAR_LABEL.get(year, year)}',
                            [n(cell[0]), n(cell[1] / 1000), eur(per_unit(cell, 2))]))
    v["bodies_rows"] = "\n".join(rows)
    es26 = res["bodies"]["ES"]["2026"]
    may = [c for m, c in es26["outliers"] if m == "2026-05"][0]
    v["es_may_units"] = n(may[0])
    v["es_may_kg"] = n(per_unit(may, 1))
    v["es26_without"] = n(es26["all"][0] - may[0])
    by = res["bodies_year"]
    v["bodies_23"], v["bodies_24"] = n(by["2023"][0]), n(by.get("2024", [0])[0])
    v["bodies_25"], v["bodies_26"] = n(by["2025"][0]), n(by["2026"][0])
    se = res["bodies_light"].get(("SE", "2025"))
    if not se:
        fail("Sweden's light cells of 2025 under the bodies line are gone")
    v["se_units"], v["se_kg"] = n(se[0]), n(se[1])
    v["at25"] = n(res["bodies"]["AT"]["2025"]["all"][0])
    v["at26"] = n(res["bodies"]["AT"]["2026"]["all"][0])
    v["es25"] = n(res["bodies"]["ES"]["2025"]["all"][0])
    v["es26"] = n(es26["all"][0])
    first_at = min(m for m, c in zip(months, comext["member_monthly"][R.BODIES]["AT"]["CN"]) if c and c[0])
    v["at_first"] = R.month_name(first_at)
    v["es_from"] = "July 2025"

    # Episode windows
    w = res["windows"]
    rows = []
    for key in ("ip", "pre", "post1", "post2"):
        x = w[key]
        hev = n(x["hev_cn"][0]) if x["hev_cn"] else "not fetched"
        rows.append(row(escape(R.WINDOWS[key][2]), [
            n(x["cn_car"][0]), eur(per_unit(x["cn_car"], 2)), n(x["other_car"][0]), f'{100 * x["share"]:.1f}%',
            n(x["cn_light"][0]), n(x["phev_cn"][0]), eur(per_unit(x["phev_cn"], 2)), hev]))
    v["window_rows"] = "\n".join(rows)
    for key in ("pre", "post1", "post2"):
        v[f"w_{key}_car"] = n(w[key]["cn_car"][0])
        v[f"w_{key}_eur"] = eur(per_unit(w[key]["cn_car"], 2))
        v[f"w_{key}_other"] = n(w[key]["other_car"][0])
        v[f"w_{key}_share"] = f'{100 * w[key]["share"]:.1f}%'
        v[f"w_{key}_phev"] = n(w[key]["phev_cn"][0])
        v[f"w_{key}_hev"] = n(w[key]["hev_cn"][0])
    v["w_drop"] = pct(w["pre"]["cn_car"][0] - w["post1"]["cn_car"][0], w["pre"]["cn_car"][0], 0)
    rows = []
    shown = list(res["members"].items())[:10]
    for member, cells in shown:
        pre, p1, p2 = (cells.get(k, [0, 0, 0]) for k in ("pre", "post1", "post2"))
        rows.append(row(MEMBER_NAMES[member], [n(pre[0]), n(p1[0]), n(p2[0]),
                                               f'{100 * (p1[0] - pre[0]) / pre[0]:+.0f}%' if pre[0] else "",
                                               eur(per_unit(p2, 2))]))
    totals = [sum(c.get(k, [0])[0] for c in res["members"].values()) for k in ("pre", "post1", "post2")]
    rows.append(row("EU-27", [n(totals[0]), n(totals[1]), n(totals[2]), f'{100 * (totals[1] - totals[0]) / totals[0]:+.0f}%', ""]))
    if totals != [w["pre"]["cn_car"][0], w["post1"]["cn_car"][0], w["post2"]["cn_car"][0]]:
        fail("the member-state table no longer adds up to the EU-27 window totals")
    v["member_rows"] = "\n".join(rows)
    be = res["members"]["BE"]
    v["be_pre"] = n(be["pre"][0])
    v["be_post1"] = n(be["post1"][0])
    v["be_post2"] = n(be["post2"][0])
    rows = []
    for member, cells in list(res["phev_members"].items())[:6]:
        pre, p2 = cells.get("pre", [0, 0, 0]), cells.get("post2", [0, 0, 0])
        rows.append(row(MEMBER_NAMES[member], [n(pre[0]), n(p2[0])]))
    v["phev_member_rows"] = "\n".join(rows)
    chart, legend = line_chart(res, months)
    v["line_chart"] = chart
    v["line_legend"] = legend
    sg = inputs["safeguard"]
    v["recital_25"] = escape(sg["recital_25"])
    ch = sg["china_hybrids"]
    v["sg_cn23"], v["sg_cn24"], v["sg_cn25"], v["sg_cnmrp"] = (n(ch[k]) for k in ("2023", "2024", "2025", "July 2025 to June 2026"))
    t6 = sg["china_bev_table_6"]
    v["t6_23"], v["t6_24"], v["t6_25"] = n(t6["2023"]), n(t6["2024"]), n(t6["2025"])
    v["line23"] = n(sp["CN"]["2023"]["total"][0])
    v["line24"] = n(sp["CN"]["2024"]["total"][0])
    v["line25"] = n(sp["CN"]["2025"]["total"][0])
    v["car23"] = n(sp["CN"]["2023"]["car"][0])
    v["car24"] = n(sp["CN"]["2024"]["car"][0])
    v["sg_scope"] = escape(sg["scope_quote"])
    v["sg_taric"] = escape(sg["taric"])
    v["quota_rule"] = escape(sg["quota_rule_quote"])
    v["beyond_quota"] = escape(sg["beyond_quota_quote"])
    q = res["quota"]
    v["quota_q1"] = n(q["quarters"][0][1])
    v["quota_q2"] = n(q["quarters"][1][1])
    v["quota_q3"] = n(q["quarters"][2][1])
    v["quota_total"] = n(sum(u for _, u in q["quarters"]))
    rows = []
    labels_lines = {R.HEV: "Petrol hybrid not plugged in, new (8703 40 10)", R.PHEV: "Petrol plug-in hybrid, new (8703 60 10)",
                    R.DIESEL_HEV: "Diesel hybrid not plugged in, new and used (8703 50 00)",
                    R.DIESEL_PHEV: "Diesel plug-in hybrid, new and used (8703 70 00)"}
    for code, label in labels_lines.items():
        vals = q["lines"][code]
        rows.append(row(label, [n(x) for x in vals] + [n(sum(vals))]))
    v["quota_rows"] = "\n".join(rows)
    v["quota_petrol"] = n(q["petrol_sum"])
    v["quota_multiple"] = f'{q["petrol_sum"] / q["quarters"][0][1]:.1f}'
    v["all23"] = n(sg["all_origins_2023"])
    v["allmrp"] = n(sg["all_origins_mrp"])

    # Statements
    rows = []
    for s in R.read_csv("statements.csv"):
        quote = escape(s["quote"])
        gloss = f'<br><span class="note">English gloss: {escape(s["english_gloss"])}</span>' if s["english_gloss"] else ""
        speaker = escape(s["speaker"]) + (' <span class="note">(industry association)</span>' if s["speaker_class"] == "industry association" and "association" not in s["speaker"].lower() else "")
        rows.append(text_row(escape(s["date"]), [speaker, f'<a href="{escape(s["url"], quote=True)}">{escape(s["document"])}</a>',
                                                 f"“{quote}”{gloss}"]))
    v["statement_rows"] = "\n".join(rows)

    # Modelled
    md = res["modelled"]
    v["m_units_bev"] = n(md["units_bev"])
    v["m_units_phev"] = n(md["units_phev"])
    v["m_gwh_c"] = f'{md["gwh"]["central"]:.1f}'
    v["m_gwh_l"] = f'{md["gwh"]["low"]:.1f}'
    v["m_gwh_h"] = f'{md["gwh"]["high"]:.1f}'
    v["m_gwh_p_l"] = f'{md["gwh_phev"]["low"]:.1f}'
    v["m_gwh_p_c"] = f'{md["gwh_phev"]["central"]:.1f}'
    v["m_mag_c"] = n(md["magnets_central"])
    v["m_mag_l"] = n(md["magnets_kg_low"])
    v["m_mag_h"] = n(md["magnets_kg_high"])
    v["m_mag_s"] = n(md["magnets_share_high"])
    v["iea_sizes"] = escape(inputs["iea"]["battery_sizes"])
    v["iea_world"] = escape(inputs["iea"]["world"])
    v["iea_stages"] = escape(inputs["iea"]["stages"])
    u = inputs["undertaking"]
    v["und_r7"] = escape(u["recital_7"])
    v["und_r9"] = escape(u["recital_9"])
    v["und_330"] = escape(u["reg_2026_330_recital_9"])

    # Trade appendix (unchanged boundaries)
    trade_year = str(trade["years"][-1])
    rows = []
    for code, item in trade["codes"].items():
        metrics = trade["years_data"][trade_year][code]
        leader = metrics["exporters"][0]
        rows.append(f'<tr data-trade-code="{code}"><th scope="row">{escape(item["title"])} (HS {code})</th>'
                    f'<td>${metrics["world_usd"] / 1e9:.1f}B</td><td>{escape(leader["name"])} · {leader["share"]:.0%}</td>'
                    f'<td>{escape(TRADE_BOUNDARIES[code])}</td></tr>')
    v["trade_year"] = trade_year
    v["trade_rows_baci"] = "\n".join(rows)
    v["filed"] = FILED.read_text(encoding="utf-8")
    for key in S:
        v[f"u_{key}"] = escape(S[key]["url"], quote=True)
    return v


def build():
    inputs = json.loads(INPUTS.read_text(encoding="utf-8"))
    comext = R.load("comext_ev.json")
    regs = R.load("registrations.json")
    prodcom = R.load("prodcom_ev.json")
    trade = json.loads((OUT / "ev_trade.json").read_text(encoding="utf-8"))
    res = evaluate(inputs, comext, regs, prodcom)
    values = render(inputs, comext, regs, prodcom, res, trade)
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    if "${" in page:
        fail("the page still holds an unfilled placeholder")
    sp = res["split"]
    record = {
        "title": "Electric-vehicle supply depends on where cars and parts are made",
        "revision": REVISION,
        "published": True,
        "chokepoint": CHOKEPOINT,
        "sources": inputs["sources"],
        "line_content": {
            "basis": "CN 8703 80 10, EU-27 imports from outside the EU; member-state monthly cells classified by mean net mass per unit",
            "light_below_kg": R.LIGHT_BELOW_KG, "car_from_kg": R.CAR_FROM_KG,
            "cell": comext["cell"],
            "china": {y: sp["CN"][y] for y in YEARS}, "other_origins": {y: sp["OTHER"][y] for y in YEARS},
            "threshold_tests": res["threshold_tests"],
        },
        "units_and_value": res["side"],
        "registrations_per_100": res["per100"],
        "windows": {k: {kk: vv for kk, vv in w.items()} for k, w in res["windows"].items()},
        "window_definitions": {k: v[2] for k, v in R.WINDOWS.items()},
        "quota": res["quota"],
        "modelled": res["modelled"],
        "filed_record": "out/ev_chain_filed_2026-11-24.json",
        "baci_trade": {"boundary": TRADE_BOUNDARIES, "snapshot": "ev_trade.json"},
    }
    OUT.mkdir(exist_ok=True)
    RECORD.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("Wrote EV study and evidence")
    return res


if __name__ == "__main__":
    build()
