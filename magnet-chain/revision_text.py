"""Page fragments of the revision of 16 December 2026.

Read by record_magnet.py. Builds, from the results of the builder and from evidence_inputs.json: the answer in
three sentences, the findings, the section on magnets inside imported goods, the chain of conversions from line
mass to rare-earth mass, the comparison of samarium-cobalt with NdFeB, Europe's chain stage by stage, the dated
record of the two Estonian plants, and the section on grades. Every number is computed; nothing here downloads.
"""

from __future__ import annotations

from html import escape
import json

from chain_data import AMBER, DATA, FONT, GREY, INK, MEMBER_NAMES, NAVY, TEAL, bar_chart, cells, day, num, pct, t, table
from goods_model import load_factors, period_label

STATES = {**MEMBER_NAMES, "IE": "Ireland", "SE": "Sweden", "PT": "Portugal", "FI": "Finland", "GR": "Greece", "BG": "Bulgaria", "HR": "Croatia",
          "LT": "Lithuania", "LV": "Latvia", "EE": "Estonia", "LU": "Luxembourg", "CY": "Cyprus", "MT": "Malta"}
OXIDE_METAL_SHARE = 2 * 144.24 / (2 * 144.24 + 3 * 16.0)       # neodymium in neodymium oxide, from atomic masses


def tn(value):
    """Tonnes for a table cell: one decimal under ten tonnes."""
    return f"{value:,.1f}" if abs(value) < 10 else f"{value:,.0f}"


def hundreds(value):
    return t(round(value, -2))


WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve",
         13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen"}
SM_IN_OXIDE = 2 * 150.36 / (2 * 150.36 + 3 * 16.0)             # samarium in samarium oxide, from atomic masses


def million(value):
    return f"{value / 1e6:.2f}"


def spaced(code):
    return " ".join([code[:4], code[4:6], code[6:]]).strip()


# ---------------------------------------------------------------- charts

def stacked_chart(rows, label, names=("in goods declared from China", "in goods of other origins")):
    """Horizontal bars in two parts. rows: (label, first part, second part)."""
    width, left, bar_h, gap, top = 640, 150, 18, 10, 8
    peak = max(a + b for _, a, b in rows)
    scale = (width - left - 90) / peak
    out = [f'<svg viewBox="0 0 {width} {top + len(rows) * (bar_h + gap)}" role="img" aria-label="{escape(label)}" style="{FONT};font-size:12px">']
    for i, (name, first, second) in enumerate(rows):
        y = top + i * (bar_h + gap)
        out.append(f'<text x="{left - 8}" y="{y + 13}" text-anchor="end" fill="{INK}">{escape(name)}</text>')
        out.append(f'<rect x="{left}" y="{y}" width="{max(first * scale, 0.5):.1f}" height="{bar_h}" fill="{TEAL}"><title>{escape(name)}, {names[0]}: {first:,.0f} t</title></rect>')
        out.append(f'<rect x="{left + first * scale:.1f}" y="{y}" width="{max(second * scale, 0.5):.1f}" height="{bar_h}" fill="{GREY}"><title>{escape(name)}, {names[1]}: {second:,.0f} t</title></rect>')
        out.append(f'<text x="{left + (first + second) * scale + 6:.1f}" y="{y + 13}" fill="{INK}">{first + second:,.0f} t</text>')
    out.append("</svg>")
    return "".join(out)


def line_chart(points, label, unit="t"):
    """One line over months. points: (month 'YYYY-MM', value)."""
    width, height, left, right, top, bottom = 640, 220, 46, 16, 12, 28
    peak = max(value for _, value in points) or 1.0
    step = (width - left - right) / (len(points) - 1)
    scale = (height - top - bottom) / peak

    def xy(i, value):
        return f"{left + i * step:.1f},{height - bottom - value * scale:.1f}"

    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}" style="{FONT};font-size:12px">']
    for fraction in (0, 0.5, 1.0):
        y = height - bottom - peak * fraction * scale
        out.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" stroke="{GREY}" stroke-width="0.5"/>')
        out.append(f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end" fill="{INK}">{peak * fraction:,.0f}</text>')
    for i, (month, _) in enumerate(points):
        if month.endswith("-01"):
            out.append(f'<text x="{left + i * step:.1f}" y="{height - 8}" text-anchor="middle" fill="{INK}">{month[:4]}</text>')
    out.append(f'<polyline fill="none" stroke="{TEAL}" stroke-width="2" points="{" ".join(xy(i, value) for i, (_, value) in enumerate(points))}"/>')
    best = max(range(len(points)), key=lambda i: points[i][1])
    for i in (best, len(points) - 1):
        month, value = points[i]
        x, y = xy(i, value).split(",")
        out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{NAVY}"><title>{month}: {value:,.0f} {unit}</title></circle>')
        out.append(f'<text x="{float(x) - 6:.1f}" y="{float(y) - 6:.1f}" text-anchor="end" fill="{INK}">{value:,.0f} {unit}</text>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- the answer

def answer(inputs, r):
    """The three sentences the page opens with. Also written to the record."""
    imports, table_ = r["imports_t"], r["imports_by_origin"]
    goods, chain = r["goods"], r["chain"]
    year = goods["reference_year"]
    g1, g2 = goods["totals"][year]["group1"], goods["totals"][year]["group2"]
    top2_key = max((key for key in goods["goods"] if goods["goods"][key]["group"] == 2), key=lambda key: goods["goods"][key]["by_period"][year]["magnet_t"])
    top2, top2_name = goods["goods"][top2_key]["by_period"][year], goods["goods"][top2_key]["label"].split(" (")[0].lower()
    el = chain["elements"]["2025"]["central"]
    rare = sum(el[e] for e in ("Nd", "Pr", "Dy", "Tb", "Sm"))
    europe = chain["europe_chain"]
    sold = europe["magnets_sold"]
    wall = goods["wall_total"]
    return [
        (f'In 2025 the EU imported {t(imports["2025"]["total_t"])} tonnes of rare-earth magnets declared as magnets, {pct(table_["2025"]["china_share"])} of that '
         f'mass with China as declared origin; the figure is the mass of whole magnets and blanks, which holds about {hundreds(rare)} tonnes of rare-earth '
         f'elements (Modelled).'),
        (f'Inside imported goods a model finds a further {hundreds(g1["central"])} tonnes of magnets on factors from official bodies, peer-reviewed studies or '
         f'measurements ({hundreds(g1["one_low"])} to {hundreds(g1["one_high"])} when one assumption is changed; Modelled) and {hundreds(g2["central"])} tonnes more on weaker factors, '
         f'{hundreds(top2["magnet_t"])} of them in {top2_name} on a single source, while the magnets inside {WORDS[wall["groups"]]} further groups of goods cannot be '
         f'estimated from public records: {million(wall["import_t"])} million tonnes of goods in {year}, {million(wall["motors_and_parts_t"])} million of them electric motors '
         f'other than traction motors, generators and their parts.'),
        (f'Europe makes little at each stage: Estonia sold {t(europe["estonia_compounds"]["2025"]["t"])} tonnes of rare-earth compounds in 2025 from a feed that its owner '
         f'calls mostly Russian and says it is ending (customs record none from Russia in {month_label(r["feed"]["last_month"])}), the statistics hold no usable figure for rare-earth metal '
         f'or alloy, and sold production of metal magnets of all kinds was about {t(round(europe["eu_2025_without_hungary_t"], -1))} tonnes without one implausible member-state entry '
         f'({t(sold["DE"]["2025"]["t"])} in Germany), against net imports of about '
         f'{hundreds(chain["exports_2025"]["net_imports_t"])} tonnes under the rare-earth magnet line.'),
    ]


# ---------------------------------------------------------------- everything else

def render(inputs, r, link, values):
    goods, chain = r["goods"], r["chain"]
    factors = load_factors()
    by_key = {good["key"]: good for good in factors["goods"]}
    year, latest = goods["reference_year"], goods["latest"]
    totals, comparison = goods["totals"], goods["comparison"]
    ref = totals[year]
    imports = r["imports_t"]
    out = {}
    first, second, third = answer(inputs, r)
    out.update(answer_1=escape(first), answer_2=escape(second), answer_3=escape(third))

    def s(*keys):
        return " · ".join(link(key) for key in keys)

    # ---- the goods table
    def spread(key):
        row = goods["goods"][key]["by_period"][year]
        return {"width": row["high"] - row["low"], "ratio": row["high"] / row["magnet_t"], "rise": row["high"] - row["magnet_t"]}

    widest_t = max(goods["goods"], key=lambda key: spread(key)["width"])
    widest_ratio = max(goods["goods"], key=lambda key: spread(key)["ratio"])
    widest_rise_g1 = max((key for key in goods["goods"] if goods["goods"][key]["group"] == 1), key=lambda key: spread(key)["rise"])
    if not (widest_ratio == "speaker" and widest_rise_g1 == "speaker" and widest_t != "speaker"):
        raise SystemExit("magnet page text no longer matches the data: the loudspeakers' alternative is no longer the widest range relative to its central figure "
                         "and the largest rise of group 1, with another good widest in tonnes")
    speaker, speaker_alt = goods["goods"]["speaker"]["by_period"][year], by_key["speaker"]["alts"][0]
    widest_row = goods["goods"][widest_t]["by_period"][year]
    extra_notes = {"speaker": (
        f' The alternative, {1000 * speaker_alt["kg"]:.0f} g in {pct(speaker_alt["share"], 0)} of the units counted, gives {t(speaker["high"])} tonnes against {tn(speaker["magnet_t"])}, '
        f'{speaker["high"] / speaker["magnet_t"]:.0f} times as much: the widest range of the table relative to its central figure, and the largest rise in tonnes in group 1 '
        f'({t(speaker["high"] - speaker["magnet_t"])} tonnes). In tonnes the widest range of the table is that of {goods["goods"][widest_t]["label"].split(" (")[0].lower()}, '
        f'{t(widest_row["low"])} to {t(widest_row["high"])}.')}

    def good_row(key):
        good, spec = goods["goods"][key], by_key[key]
        row = good["by_period"][year]
        imported = f'{t(row["units"])} units' if spec["basis"] == "units" else f'{t(row["import_t"])} t'
        note = f'<br><span class="note">{escape(spec["limit"])}{escape(extra_notes.get(key, ""))}</span>' if spec.get("limit") else ""
        return (f'<tr><th scope="row">{escape(good["label"])}<br><span class="note">{escape(good["lines"])}</span></th><td class="n">{imported}</td>'
                f'<td class="n">{pct(row["china_share"], 0)}</td><td>{escape(spec["factor_text"])}</td><td class="n">{tn(row["magnet_t"])}</td><td class="n">{100 * row["magnet_t"] / row["import_t"]:.2f}%</td>'
                f'<td class="n">{tn(row["low"])} to {tn(row["high"])}</td><td class="n">{tn(row["magnet_china_t"])}</td>'
                f'<td class="wide">{escape(spec["evidence_class"])}. {s(*spec["sources"])}, {escape(spec["where"])}.{note}</td></tr>')

    def total_row(label, block, strong=False):
        mark = ("<strong>", "</strong>") if strong else ("", "")
        return (f'<tr><th scope="row">{label}</th><td></td><td class="n">{pct(block["china"] / block["central"], 0)} of the magnet mass</td><td></td>'
                f'<td class="n">{mark[0]}{t(block["central"])}{mark[1]}</td><td></td><td class="n">{t(block["one_low"])} to {t(block["one_high"])}, one assumption changed</td>'
                f'<td class="n">{t(block["china"])}</td><td>All factors low to all high: {t(block["all_low"])} to {t(block["all_high"])}</td></tr>')

    order = comparison["order"]
    group1 = [key for key in order if goods["goods"][key]["group"] == 1]
    group2 = [key for key in order if goods["goods"][key]["group"] == 2]
    rows = ['<tr><th scope="row" colspan="9">Group 1: a factor for that good from an official body, a peer-reviewed study or a measurement</th></tr>']
    rows += [good_row(key) for key in group1] + [total_row("Group 1, sum", ref["group1"])]
    rows.append('<tr><th scope="row" colspan="9">Group 2: a factor transferred from another good, an assumption, or a model input from industry press</th></tr>')
    rows += [good_row(key) for key in group2] + [total_row("Group 2, sum", ref["group2"]), total_row("Both groups", ref["all"], strong=True)]

    chart_rows = [(goods["goods"][key]["label"].split(" (")[0], goods["goods"][key]["by_period"][year]["magnet_t"], TEAL if goods["goods"][key]["group"] == 1 else NAVY) for key in order]
    whiskers = {i: (goods["goods"][key]["by_period"][year]["low"], goods["goods"][key]["by_period"][year]["high"]) for i, key in enumerate(order)}
    g1, g2 = ref["group1"], ref["group2"]
    same = comparison["same_update"]
    ebike = goods["goods"]["ebike"]["by_period"][year]
    top2 = goods["goods"][group2[0]]["by_period"][year]
    top2_name = goods["goods"][group2[0]]["label"].split(" (")[0].lower()
    top_china = [goods["goods"][key] for key in comparison["order_china"][:3]]
    cars = totals[year]["electrified_cars"]

    def name(good):
        label = good["label"].split(" (")[0]
        return label if label.startswith("AC ") else label[0].lower() + label[1:]

    def listing(items):
        return ", ".join(items[:-1]) + " and " + items[-1]

    out.update(
        good_rows="\n".join(rows), n_goods=len(goods["goods"]), n_lines=goods["lines_of_goods_with_data"], n_lines_all=goods["lines"], ref_year=year,
        goods_vintage=day(goods["updated"]), goods_last_month=period_label(f'{goods["last_month"]} to {goods["last_month"]}').split(" to ")[-1],
        declared_new=t(comparison["declared_t_new_update"]),
        chart_goods=bar_chart(chart_rows, f"Modelled magnet mass inside EU imports in {year}, by good, tonnes", left=250, width=680, whiskers=whiskers),
        lead_summary=(
            f'<strong>Group 1.</strong> For {year} the model puts {t(g1["central"])} tonnes of magnets inside the goods whose factor comes from an official body, a peer-reviewed study or a measurement. '
            f'Changing one good\'s factor at a time moves that between {t(g1["one_low"])} and {t(g1["one_high"])} tonnes; every factor low or every factor high together gives {t(g1["all_low"])} to {t(g1["all_high"])}, '
            f'the widest reading and not a likely one. It is {pct(same["group1_over_declared"], 0)} of the {t(same["declared_t"])} tonnes of line mass declared as magnets in {year} in the same update of the customs data, and '
            f'{pct(g1["china"] / g1["central"], 0)} of it is in goods declared from China. <strong>Group 2.</strong> The goods whose factor is transferred, assumed or taken from industry press add '
            f'{t(g2["central"])} tonnes ({t(g2["one_low"])} to {t(g2["one_high"])} with one assumption changed), {pct(g2["china"] / g2["central"], 0)} of it in goods declared from China. '
            f'{t(top2["magnet_t"])} of those tonnes are magnets inside {top2_name}, on the model inputs of one price reporter for China\'s output; that is {100 * top2["magnet_t"] / top2["import_t"]:.1f}% of the '
            f'{t(top2["import_t"])} tonnes of {top2_name} imported in {year}, against {100 * ebike["magnet_t"] / ebike["import_t"]:.1f}% for pedal-assist electric bicycles on their factor, and no second source was found to test that. '
            f'<strong>Together</strong> the two groups come to {t(ref["all"]["central"])} tonnes ({t(ref["all"]["one_low"])} to {t(ref["all"]["one_high"])}), '
            f'{pct(same["inside_over_declared"], 0)} of the declared line mass, or about {t(round(comparison["rare_earth_t"], -1))} tonnes of rare-earth mass at 30% rare earths '
            f'({t(round(g1["central"] * goods["rare_earth_share"]["central"], -1))} in group 1). The table gives, for each good, the magnets as a share of its declared mass, so that a factor can be judged against the good it is applied to.'),
        lead_top=(
            f'<strong>Which goods carry most.</strong> In group 1: {listing([escape(name(goods["goods"][key])) + " (" + t(goods["goods"][key]["by_period"][year]["magnet_t"]) + " tonnes)" for key in group1[:3]])}. '
            f'Cars with an electric drive motor, battery-electric, plug-in and hybrid together, hold {t(cars["magnet_t"])} tonnes, {t(cars["magnet_china_t"])} of them in cars declared from China. '
            f'In group 2: {listing([escape(name(goods["goods"][key])) + " (" + t(goods["goods"][key]["by_period"][year]["magnet_t"]) + " tonnes)" for key in group2[:3]])}. '
            f'<strong>Most from China:</strong> {listing([escape(name(good)) + " (" + t(good["by_period"][year]["magnet_china_t"]) + " tonnes)" for good in top_china])}. '
            f'<strong>Declared from China, as magnets and inside goods.</strong> {t(same["declared_china_t"])} tonnes of line mass arrived as magnets declared from China in {year}. Inside goods declared from China the model finds '
            f'{t(g1["china"])} tonnes of magnets in group 1 and {t(g2["china"])} in group 2. Of the sum of the two flows declared from China in {year}, the part inside goods is '
            f'{pct(same["china_group1_inside_share_of_china_total"], 0)} with group 1 alone ({t(g1["china"])} of {t(g1["china"] + same["declared_china_t"])} tonnes) and '
            f'{pct(same["china_inside_share_of_china_total"], 0)} with both groups ({t(ref["all"]["china"])} of {t(ref["all"]["china"] + same["declared_china_t"])} tonnes; '
            f'{pct(same["china_inside_share_of_china_total_range"][0], 0)} to {pct(same["china_inside_share_of_china_total_range"][1], 0)} when one assumption is changed). '
            f'The origin is the declared origin of the magnet in the first flow and of the good in the second: where the magnets inside a good were made is not recorded. '
            f'The goods without a factor are in neither share.'),
    )

    # ---- by period
    declared = goods["declared_same_update"]
    share = goods["rare_earth_share"]["central"]
    period_rows = []
    for period in goods["periods"]:
        block, item = totals[period], declared.get(period)
        old_line = item and "8505 11 00" in item["line"]
        shown = (f'{t(item["t"])}{" (all metal magnets)" if old_line else ""}', t(item["china_t"])) if item else ("no data", "no data")
        period_rows.append(cells(period_label(period), [shown[0], shown[1], t(block["group1"]["central"]), t(block["all"]["central"]), t(block["all"]["china"]),
                                                        f'{t(block["all"]["one_low"])} to {t(block["all"]["one_high"])}', t(block["all"]["central"] * share)]))
    years = goods["years"]
    first_year = years[0]
    cars_first, cars_last, cars_latest = totals[first_year]["electrified_cars"], totals[year]["electrified_cars"], totals[latest]["electrified_cars"]
    series = goods["car_series"]
    peak = max(series, key=lambda item: item["magnet_china_t"])
    check = goods["china_car_cells"]["bev"][year]
    anomalies = goods["china_unit_anomalies_latest_months"]
    anomaly_text = ""
    if anomalies:
        item = anomalies[0]
        month_name = period_label(item["month"] + " to " + item["month"]).split(" to ")[-1]
        anomaly_text = (f' Counting by mass also sets aside errors in provisional months: the record of {month_name} shows {t(item["units_declared"])} units declared as '
                        f'{escape(name(goods["goods"][item["good"]]))} from China, at an average of {t(item["kg_per_unit_declared"])} kg a unit; their declared mass of '
                        f'{t(item["tonnes"])} tonnes, divided by the {year} mass per car of that line, {t(item["tonnes"] * 1000 / item["units_by_mass"])} kg, is {t(item["units_by_mass"])} cars.')
    if not (0.1 < check["light_units"] / check["units"] < 0.3 and check["light_kg_per_unit"] < 400):
        raise SystemExit("magnet page text no longer matches the data: the units from China in cells too light to be cars are no longer about a fifth of the battery-electric line")
    # the rise in goods declared from China, first year to reference year: cars together, and the good with the largest rise
    def rise_of(key):
        return goods["goods"][key]["by_period"][year]["magnet_china_t"] - goods["goods"][key]["by_period"][first_year]["magnet_china_t"]

    china_rise = ref["all"]["china"] - totals[first_year]["all"]["china"]
    cars_rise = cars_last["magnet_china_t"] - cars_first["magnet_china_t"]
    top_rise = max(goods["goods"], key=rise_of)
    car_mass_keys = [key for key in ("bev", "phev", "hev", "ice") if key in goods["china_car_cells"]]
    if not (china_rise > 0 and top_rise not in ("bev", "phev", "hev") and rise_of(top_rise) > cars_rise > 0 and (cars_rise + rise_of(top_rise)) / china_rise > 0.5
            and cars_latest["magnet_china_t"] > cars_last["magnet_china_t"]):
        raise SystemExit("magnet page text no longer matches the data: cars and the good with the largest rise no longer carry most of the rise from China, "
                         "or the cars of the latest months no longer exceed the whole reference year")
    states = sorted(((code, item) for code, item in goods["member_states"].items()), key=lambda pair: -pair[1]["magnet_t"])
    eu_states = sum(item["magnet_t"] for _, item in states)
    state_rows = [cells(STATES.get(code, code), [t(item["magnet_t"]), t(item["magnet_china_t"]), pct(item["magnet_t"] / eu_states, 0)]) for code, item in states[:10]]
    out.update(
        period_rows="\n".join(period_rows),
        chart_years=stacked_chart([(period_label(period) if " to " not in period else period_label(period).replace("January to ", "Jan to "),
                                    totals[period]["all"]["china"], totals[period]["all"]["central"] - totals[period]["all"]["china"]) for period in goods["periods"]],
                                  "Modelled magnet mass inside imported goods by year and origin of the good, tonnes"),
        lead_time=(
            f'The Modelled mass inside goods was {t(totals[first_year]["all"]["central"])} tonnes in {first_year} and {t(ref["all"]["central"])} in {year}; the part in goods '
            f'declared from China went from {t(totals[first_year]["all"]["china"])} to {t(ref["all"]["china"])} tonnes, from {pct(totals[first_year]["all"]["china"] / totals[first_year]["all"]["central"], 0)} '
            f'to {pct(comparison["china_share_inside"], 0)} of the total. In {period_label(latest)} it was {t(totals[latest]["all"]["central"])} tonnes, {t(totals[latest]["all"]["china"])} of them '
            f'in goods from China, beside {t(declared[latest]["t"])} tonnes of line mass declared as magnets in the same months. The factors are held constant over the years, so the '
            f'series moves only with the number and origin of goods imported; magnets per unit also changed over those years and that is not in it.'),
        chart_cars=line_chart([(item["month"], item["magnet_china_t"]) for item in series], "Modelled magnet mass in electrified cars declared from China, by month, tonnes"),
        lead_cars=(
            f'Cars and {escape(name(goods["goods"][top_rise]))} carry most of the rise. In goods declared from China the Modelled magnet mass went from '
            f'{t(totals[first_year]["all"]["china"])} tonnes in {first_year} to {t(ref["all"]["china"])} in {year}, {t(china_rise)} tonnes more: {t(cars_rise)} of that rise is in '
            f'battery-electric, plug-in hybrid and hybrid cars, whose magnets went from {t(cars_first["magnet_china_t"])} to {t(cars_last["magnet_china_t"])} tonnes, and '
            f'{t(rise_of(top_rise))} in {escape(name(goods["goods"][top_rise]))}, the largest rise of any one good. In {period_label(latest)} the cars alone held '
            f'{t(cars_latest["magnet_china_t"])} tonnes of magnets ({t(cars_latest["magnet_china_low"])} to {t(cars_latest["magnet_china_high"])} on the alternative factors), '
            f'more than in the whole of {year}. Counted by mass (the first rule below), these cars declared from China were {t(cars_first["units_china"])} in {first_year}, '
            f'{t(cars_last["units_china"])} in {year} and {t(cars_latest["units_china"])} in {period_label(latest)}. The highest month so far is '
            f'{period_label(peak["month"] + " to " + peak["month"]).split(" to ")[-1]}, with {t(peak["units_china"])} cars and {t(peak["magnet_china_t"])} tonnes. '
            f'Car counts carry two rules of this note. {escape(factors["car_cleaning"]["rule_china"])} In {year}, {t(check["light_units"])} of the {t(check["units"])} units declared from China '
            f'under the lines for battery-electric cars sat in member-state cells that averaged {t(check["light_kg_per_unit"])} kg a unit, too light to be cars; '
            f'<a href="../ev-chain/ev-chain">the study of electric vehicles</a> finds the same on monthly cells. The mass per car used for China in {year} is that of each line: '
            f'{listing([t(goods["china_car_cells"][key][year]["kg_per_unit"]) + " kg for " + escape(name(goods["goods"][key])) for key in car_mass_keys])}.{anomaly_text} '
            f'{escape(factors["car_cleaning"]["rule"])} That second rule mainly affects used cars declared from the United Kingdom.'),
        state_goods_rows="\n".join(state_rows),
        lead_states=(
            f'{listing([STATES.get(code, code) for code, _ in states[:3]])} declare {pct(sum(item["magnet_t"] for _, item in states[:3]) / eu_states, 0)} of the Modelled mass. '
            f'Ports of entry weigh on this table: goods declared in one member state are often used in another. The rows of all member states sum to {t(eu_states)} tonnes; '
            f'the EU figure above is {t(ref["all"]["central"])}, the difference coming from the rule for implausible car counts, which is applied to each member state separately.'),
    )

    # ---- step 1 of the method: which goods are taken by count and which by mass
    counted = {}
    for row in table("goods_lines.csv"):
        counted.setdefault(row["good"], []).append(row["unit_count_published"] == "yes")
    by_units = [key for key in order if by_key[key]["basis"] == "units"]
    by_mass = [key for key in order if by_key[key]["basis"] == "mass"]
    mass_with_count = [key for key in by_mass if all(counted[key])]
    mass_without_count = [key for key in by_mass if not any(counted[key])]
    if len(by_units) + len(by_mass) != len(goods["goods"]) or len(mass_with_count) + len(mass_without_count) != len(by_mass) or not all(any(counted[key]) for key in by_units):
        raise SystemExit("magnet page text no longer matches the data: the goods no longer divide into those taken by count and those taken by mass as step 1 says")

    def word(items):
        return WORDS.get(len(items), str(len(items)))

    out["step_imports"] = (
        f'Take the imports of each customs line from outside the EU, by declared origin: the number of units for the {word(by_units)} goods whose factor is a '
        f'magnet mass per unit, the declared mass for the {word(by_mass)} goods whose factor is a magnet mass per tonne of the good. '
        f'{word(mass_with_count).capitalize()} of those {word(by_mass)} have a unit count in customs data and are taken by mass because their source gives '
        f'the magnet content per kilogram of product ({listing([escape(name(goods["goods"][key])) for key in mass_with_count])}); for the other {word(mass_without_count)} '
        f'customs publish no count ({listing([escape(name(goods["goods"][key])) for key in mass_without_count])}).')

    # ---- goods without a factor
    wall_rows = []
    for wall in sorted(goods["walls"], key=lambda entry: -entry["by_period"][year]["import_t"]):
        item = wall["by_period"][year]
        picture = (f'{escape(wall["illustration_label"][0].upper() + wall["illustration_label"][1:])}: {t(round(item["illustration_t"], -1))} tonnes of magnets, '
                   f'{t(round(item["illustration_china_t"], -1))} of them in goods from China') if wall["illustration_label"] else "None: no figure to build one on"
        wall_rows.append(f'<tr><th scope="row">{escape(wall["label"])}<br><span class="note">{escape(wall["lines"])}</span></th><td class="n">{t(item["import_t"])}</td>'
                         f'<td class="n">{t(item["import_china_t"])}</td><td class="wide">{escape(wall["why"])}<br><span class="note">Tried: {escape(wall["tried"])}</span></td><td>{picture}</td></tr>')
    wall = goods["wall_total"]
    concentration = factors["motor_concentration"]
    adoption = factors["industrial_motor_adoption"]
    ranked = sorted(goods["walls"], key=lambda entry: -entry["by_period"][year]["import_t"])
    motor_groups = [entry for entry in ranked if any(key.startswith("motor") or key == "generator" for key in entry["keys"])]
    other_groups = [entry for entry in ranked if entry not in motor_groups]
    others_t = sum(entry["by_period"][year]["import_t"] for entry in other_groups)
    if ranked[:2] != motor_groups or abs(wall["motors_and_parts_t"] + others_t - wall["import_t"]) > 1e-6:
        raise SystemExit("magnet page text no longer matches the data: motors and their parts are no longer the two largest groups of goods without a factor")
    servo = factors["servo"]
    wind = goods["wind_scenario"][year]
    wind_alt = {alt["label"]: alt for alt in wind["alternatives"]}
    china_mix = next(alt for label, alt in wind_alt.items() if label.startswith("China's mix"))
    out.update(
        wall_rows="\n".join(wall_rows), wall_mt=million(wall["import_t"]), wall_groups=WORDS[wall["groups"]], wall_motors_mt=million(wall["motors_and_parts_t"]),
        wall_intro=(
            f'These goods weighed {wall["import_t"] / 1e6:.2f} million tonnes in {year}, {wall["import_china_t"] / 1e6:.2f} million of them declared from China. '
            f'The search for a factor is described in each row. Where a published figure allows an illustration of scale, the last column gives it with its condition.'),
        wall_text=(
            f'Each 1% of magnet content in that mass would be about {t(round(wall["per_1pct_t"], -2))} tonnes of magnets, {t(round(wall["per_1pct_china_t"], -2))} of them in goods declared from China, '
            f'which is why this block could exceed everything else on the page. The evidence found points to a low share for motors as a whole and does not fix it. '
            f'A compilation of product data puts the neodymium in industrial machines and motors at {100 * concentration["nd_per_g_product"]:.4f}% of their mass, '
            f'which is {100 * concentration["nd_per_g_product"] / concentration["nd_share_of_component"]:.3f}% as magnets; the table uses it for its illustration. '
            f'An official report of 2025 applies “a {pct(adoption["value"], 0)} adoption rate” to the number of industrial motors of 20 to 200 kW placed on the EU market and takes it from estimates of experts '
            f'reported by a think-tank; a traction motor in the same report holds {factors["motor_magnet_share"]["magnet_kg"]:g} kg of magnets in {factors["motor_magnet_share"]["motor_kg"]:g} kg, '
            f'{pct(factors["motor_magnet_share"]["magnet_kg"] / factors["motor_magnet_share"]["motor_kg"])} of its mass. <span class="conf estimate">Modelled</span> If the motors with magnets '
            f'weighed as much as the others and held that share, {pct(adoption["value"], 0)} of motors would put magnets at '
            f'{100 * adoption["value"] * factors["motor_magnet_share"]["magnet_kg"] / factors["motor_magnet_share"]["motor_kg"]:.3f}% of motor mass. A German study of 2014 found, from interviews with makers, '
            f'{servo["kg_low"]:g} to {servo["kg_high"]:g} kg of NdFeB in a servo motor, {servo["kg_average"]:g} kg on average, and put Europe\'s output of such motors at '
            f'{servo["europe_units_2012_million"][0]:g} to {servo["europe_units_2012_million"][1]:g} million in 2012; that is '
            f'{t(servo["europe_units_2012_million"][0] * servo["kg_average"] * 1000)} to {t(servo["europe_units_2012_million"][1] * servo["kg_average"] * 1000)} tonnes of magnets a year in servo motors made in Europe '
            f'(a multiplication of the study\'s two figures). Customs do not single out servo motors. What would close the gap is a count of motors by magnet type; no public record holds one. '
            f'{s("vannielen2023")}, printed p. 53 · {s("jrc2025_motors")}, p. 65 and p. 76 · {s("oeko2014")}, p. 40 and p. 42.'),
        wind_text=(
            f'{t(wind["import_t"])} tonnes of sets were imported in {year}, {pct(wind["china_share"], 0)} of that mass from China. The declared tonnes are divided by 158 tonnes of turbine per MW and '
            f'multiplied by 141 kg of magnets per MW, an average over drivetrain types in a US assessment of the world market: {t(wind["magnet_t"])} tonnes of magnets. '
            f'If no imported set had magnets the figure is zero; if every set were direct drive it is {t(wind["high"])}; on the mix that one price reporter assumes for China\'s installations of 2025 '
            f'it is {t(china_mix["magnet_t"])}. The drivetrain mix of imported sets is not published, and customs do not say whether towers are in the declared mass. It is left out of every total. '
            f'{s("jrc2020_wind", "doe2023", "smm2026_model")}.'),
    )
    bench = inputs["embedded_benchmarks"]
    eu13, eu10, us = bench["eu_2013"], bench["eu_2010"], bench["us"]
    finished_magnets = eu13["finished_products_nd_t"] * eu13["share_in_magnet_applications"]
    semi_magnets = eu13["semi_finished_nd_t"] * eu13["share_in_magnets"]
    inside_2010 = eu10["inside_applications_nd_t"] + eu10["in_parts_nd_t"]
    needed = (same["declared_t"] - ref["all"]["central"]) / wall["import_t"]
    ratio_2013, ratio_2010 = finished_magnets / semi_magnets, inside_2010 / eu10["as_magnets_nd_t"]
    if not (ratio_2013 < 0.5 and ratio_2010 > 1):
        raise SystemExit("magnet page text no longer matches the data: the two EU accounts no longer put the flow inside goods below and above the flow of magnets")
    if goods["goods"]["traction"]["group"] != 2 or goods["goods"]["traction"]["label"] != "AC traction motors over 75 kW":
        raise SystemExit("magnet page text no longer matches the data: AC traction motors over 75 kW are no longer the motors of group 2")
    if not 0 < needed < 0.05:
        raise SystemExit("magnet page text no longer matches the data: the magnet content at which the two flows would be equal is no longer a fraction of a per cent to a few per cent")
    out["bench_text"] = (
        f'On the goods that can be estimated, no. The Modelled magnet mass inside goods is {pct(same["group1_over_declared"], 0)} of the {t(same["declared_t"])} tonnes of line mass declared as magnets in {year} '
        f'on the firmer factors, and {pct(same["inside_over_declared"], 0)} with the weaker ones added. Whether the whole flow inside goods is the larger one turns on the goods without a factor. '
        f'<span class="conf estimate">Modelled</span> Their {wall["import_t"] / 1e6:.2f} million tonnes would have to hold {pct(needed, 2)} of magnets by mass on average for the two flows to be equal. '
        f'A drive motor of an electric car holds {pct(factors["motor_magnet_share"]["magnet_kg"] / factors["motor_magnet_share"]["motor_kg"])} in the Joint Research Centre\'s model, and the compilation used above '
        f'puts industrial machines and motors at {100 * concentration["nd_per_g_product"] / concentration["nd_share_of_component"]:.3f}%. The first figure is above the threshold and the second far below it, so the records opened do not settle the question. '
        f'Three earlier accounts looked at it from the side of use. The Commission\'s material system analysis for 2013 found: “{escape(eu13["quote_finished"])}”, beside '
        f'“{escape(eu13["quote_semi"])}” in imported semi-finished products. That is about {t(round(finished_magnets, -1))} tonnes of neodymium arriving in magnet applications inside finished products against about '
        f'{t(round(semi_magnets, -1))} as magnets, a ratio of {ratio_2013:.1f}; its authors rate the reliability of that part of their account as low (p. {eu13["reliability_page"]}). '
        f'A study of the EU in 2010 found {t(eu10["inside_applications_nd_t"])} tonnes of neodymium entering inside applications and, read from its flow diagram, {t(eu10["in_parts_nd_t"])} tonnes inside parts and '
        f'{t(eu10["as_magnets_nd_t"])} as magnets: {t(inside_2010)} tonnes inside goods and parts against {t(eu10["as_magnets_nd_t"])} in magnets, a ratio of {ratio_2010:.2f}. For the United States, the Department of Commerce put total demand at about '
        f'{t(us["demand_2020_tons"])} tons in 2020 against about {t(us["direct_imports_2021_tons"])} tons imported as sintered magnets in 2021, wrote that “{escape(us["quote_majority"])}”, and reported that a defence agency “{escape(us["quote"])}”. '
        f'The three accounts count tonnes of neodymium or of magnets as their sources define them, for other years and product mixes, and each gives its own measure: the flow inside goods is {ratio_2013:.1f} times the flow of magnets '
        f'in the first and {ratio_2010:.2f} times in the second; the third gives no ratio of the two flows: it states that the embedded part is the majority of US demand and relays an estimate of '
        f'{us["embedded_share_of_essential_civilian_demand"]:.0%} for essential civilian demand. '
        f'The model here puts the magnets inside goods in {year} at {pct(same["group1_over_declared"], 0)} of the {t(same["declared_t"])} tonnes of line mass declared as magnets with group 1 alone '
        f'and {pct(same["inside_over_declared"], 0)} with both groups; AC traction motors over 75 kW are in group 2, and the other electric motors, generators and their parts, which have no factor, are in neither. '
        f'That is of the order of the first account and cannot exclude the other two. '
        f'{s("msa2015")}, p. {eu13["page"]} · {s("guyonnet2015")}, p. {eu10["page"]} of the manuscript · {s("commerce232")}, p. {us["page"]}.')

    line_rows = []
    labels = {key: good["label"] for key, good in goods["goods"].items()}
    labels.update({"magnets": "Magnets declared as magnets", "wind": "Wind generating sets (scenario)"})
    for row in table("goods_lines.csv"):
        label = labels.get(row["good"], row["label"] + " (no factor)")
        span = f'{row["first_period"]} to {period_label(row["last_period"])}' if row["first_period"] else "no data"
        line_rows.append(f'<tr><th scope="row">{escape(label)}</th><td>{spaced(row["cn8"])}</td><td>{escape(row["eurostat_description"])}</td><td>{row["unit_count_published"]}</td><td>{span}</td></tr>')
    out["line_rows"] = "\n".join(line_rows)

    # ---- findings
    el = chain["elements"]["2025"]
    central, ranges = el["central"], el["range"]
    rare = sum(central[e] for e in ("Nd", "Pr", "Dy", "Tb", "Sm"))
    europe = chain["europe_chain"]
    sold = europe["magnets_sold"]
    shipped = chain["exports_2025"]
    status = inputs["estonia_status"]
    accounts = status["accounts"]
    rate_record = next(record for record in status["records"] if record["date"] == "2026-11-10")
    rate_what, rate_words = "substantially a light rare earth separation facility", "at about 50 percent capacity"
    type_ev = inputs["type_evidence"]
    w18, w20 = inputs["world_output"]["world_2018"], inputs["world_output"]["world_2020"]

    def re_total(world):
        return world["sintered_ndfeb_t"] + world["bonded_ndfeb_t"] + world["smco_t"]

    def re_value(world):
        return world["value_musd"]["ndfeb"] + world["value_musd"]["bonded"] + world["value_musd"]["smco"]

    mass18, mass20 = w18["smco_t"] / re_total(w18), w20["smco_t"] / re_total(w20)
    value18, value20 = w18["value_musd"]["smco"] / re_value(w18), w20["value_musd"]["smco"] / re_value(w20)
    prices = type_ev["prices_usd_per_kg_2020"]
    raw = type_ev["raw_material_prices"]
    cobalt_kg = [value * raw["lb_per_kg"] for value in raw["cobalt_usd_per_lb"]]
    cobalt = type_ev["cobalt_share_of_smco"]
    years_raw = raw["years"]
    if not (mass20 < 0.03 and mass18 < 0.03 and value20 < 0.04 and prices["smco"] > prices["ndfeb"] and max(raw["samarium_oxide_usd_per_kg"]) < min(raw["neodymium_oxide_usd_per_kg"]) / 10):
        raise SystemExit("magnet page text no longer matches the data: the comparison of samarium-cobalt with NdFeB no longer reads as stated")
    # raw materials in one kilogram of magnet: content times the annual price, lowest content at the lowest price to highest at the highest
    sm_share = chain["element_inputs"]["sm_share_of_smco_mass"]
    light_share = (chain["elements"]["2025"]["central"]["Nd"] + chain["elements"]["2025"]["central"]["Pr"]) / chain["elements"]["2025"]["ndfeb_t"]
    cobalt_cost = [cobalt["low"] * min(cobalt_kg), cobalt["high"] * max(cobalt_kg)]
    samarium_cost = [sm_share["low"] / SM_IN_OXIDE * min(raw["samarium_oxide_usd_per_kg"]), sm_share["high"] / SM_IN_OXIDE * max(raw["samarium_oxide_usd_per_kg"])]
    light_cost = [light_share / OXIDE_METAL_SHARE * min(raw["neodymium_oxide_usd_per_kg"]), light_share / OXIDE_METAL_SHARE * max(raw["neodymium_oxide_usd_per_kg"])]
    if not (samarium_cost[1] < 2 and cobalt_cost[0] / (cobalt_cost[0] + samarium_cost[1]) > 0.9 and light_cost[0] < cobalt_cost[1] and cobalt_cost[0] < light_cost[1]
            and 0.5 < light_cost[0] / cobalt_cost[0] < 2 and 0.5 < light_cost[1] / cobalt_cost[1] < 2):
        raise SystemExit("magnet page text no longer matches the data: the cost of cobalt, samarium and neodymium in a kilogram of magnet no longer compares as stated")
    out.update(
        find_declared=(
            f'The EU-27 imported {values["t2025"]} tonnes of line mass under CN 8505 11 10 in 2025, {values["cn2025_share"]} of it with China as declared origin. Exports were '
            f'{t(shipped["t"])} tonnes, so net imports were about {hundreds(shipped["net_imports_t"])} tonnes. In {period_label(latest)} the line mass was {t(declared[latest]["t"])} tonnes, '
            f'{pct(declared[latest]["china_t"] / declared[latest]["t"])} of it from China.'),
        find_inside=(
            f'On factors from official bodies, peer-reviewed studies or measurements, {len(group1)} goods brought in about {hundreds(g1["central"])} tonnes of magnets in {year} '
            f'({hundreds(g1["one_low"])} to {hundreds(g1["one_high"])} when one assumption is changed), {pct(comparison["group1_over_declared"], 0)} of the declared line mass; the largest are '
            f'{listing([name(goods["goods"][key]) for key in group1[:3]])}. On weaker factors, transferred from another good, assumed or taken from industry press, {len(group2)} more goods add about '
            f'{hundreds(g2["central"])} tonnes ({hundreds(g2["one_low"])} to {hundreds(g2["one_high"])}), of which {hundreds(top2["magnet_t"])} in {top2_name} on a single source. '
            f'Both groups together are {pct(comparison["inside_over_declared"], 0)} of the declared line mass.'),
        find_china=(
            f'{values["cn_reference"]} tonnes of line mass arrived from China as magnets in {year}. Inside goods declared from China the model finds about {hundreds(g1["china"])} tonnes of magnets on the firmer factors '
            f'and {hundreds(g2["china"])} on the weaker ones. China\'s share is {pct(comparison["china_share_declared"])} of the declared magnets, {pct(g1["china"] / g1["central"], 0)} of the first group and '
            f'{pct(g2["china"] / g2["central"], 0)} of the second; for goods it is the origin of the good, not of the magnet.'),
        find_wall=(
            f'{WORDS[wall["groups"]].capitalize()} groups of goods, {million(wall["import_t"])} million tonnes in {year}, {million(wall["import_china_t"])} million of them declared from China: '
            f'electric motors and generators other than traction motors ({million(motor_groups[0]["by_period"][year]["import_t"])} million tonnes), their parts '
            f'({million(motor_groups[1]["by_period"][year]["import_t"])} million), and {listing([entry["label"][0].lower() + entry["label"][1:] for entry in other_groups])} '
            f'({million(others_t)} million together). No source gives the share that carries rare-earth magnets. Each 1% of magnet content would be about '
            f'{t(round(wall["per_1pct_t"], -2))} tonnes.'),
        find_content=(
            f'The {values["t2025"]} tonnes of line mass hold about {hundreds(rare)} tonnes of rare-earth elements: {hundreds(central["Nd"])} of neodymium '
            f'({hundreds(ranges["Nd"][0])} to {hundreds(ranges["Nd"][1])}), {hundreds(central["Pr"])} of praseodymium, {t(round(central["Dy"], -1))} of dysprosium '
            f'({t(round(ranges["Dy"][0], -1))} to {t(round(ranges["Dy"][1], -1))}), {t(round(central["Tb"], -1))} of terbium and {t(round(central["Sm"], -1))} of samarium. '
            f'The rest is mostly iron. <a href="#elements">The chain of conversions</a> is one table.'),
        find_types=(
            f'Samarium-cobalt is the smaller and the dearer type. In the one world estimate found it was {pct(mass20)} of rare-earth magnets by mass and {pct(value20)} by value in 2020; '
            f'China\'s association put it at {values["china_mix_low"]} to {values["china_mix_high"]} of output in 2021 and early 2022. The magnet averaged USD {prices["smco"]} per kilogram '
            f'against USD {prices["ndfeb"]} for NdFeB in 2020. Samarium oxide is cheap, USD {min(raw["samarium_oxide_usd_per_kg"]):.2f} to {max(raw["samarium_oxide_usd_per_kg"]):.2f} per kilogram '
            f'in {years_raw[0]} to {years_raw[-1]}. At the prices of those years a kilogram of the magnet holds USD {cobalt_cost[0]:.0f} to {cobalt_cost[1]:.0f} of cobalt '
            f'(cobalt is {pct(cobalt["low"], 0)} to {pct(cobalt["high"], 0)} of the mass of the magnet) and USD {samarium_cost[0]:.1f} to {samarium_cost[1]:.1f} of samarium, priced as the oxide that holds it (Modelled). Samarium-cobalt is the older type, and the one the IEA calls ideal for high-temperature uses in aerospace and defence. '
            f'For the EU line the estimate stays at about {values["type_central"]} of the mass ({values["type_low"]} to {values["type_high"]}); customs will separate the types from January 2027.'),
        find_chain=(
            f'Separation: Estonia sold {t(europe["estonia_compounds"]["2025"]["t"])} tonnes of rare-earth compounds in 2025 ({t(europe["estonia_compounds"]["2024"]["t"])} in 2024), '
            f'and its owner wrote in 2022 that most of the feed of the Sillamäe plant came from a Russian supplier; Russia supplied {t(r["feed"]["russia_by_year"]["2025"]["russia_t"])} tonnes, '
            f'{pct(r["feed"]["russia_by_year"]["2025"]["russia_share"])}, of the rare-earth compounds that Estonia imported from outside the EU in 2025. Metal: no usable production figure and no commercial plant; Estonia imported {values["metal26"]} tonnes of rare-earth metal '
            f'in January to September 2026, {values["metal26_vn"]} of them declared from Viet Nam. Alloy: melted inside two magnet plants, with no tonnage published. Magnets: sold production of metal magnets '
            f'of all kinds was {t(sold["DE"]["2025"]["t"])} tonnes in Germany, {t(sold["FI"]["2025"]["t"])} in Finland and {sold["EE"]["2025"]["t"]:.1f} in Estonia in 2025. '
            f'The EU exported {t(shipped["t"])} tonnes of rare-earth magnets, {pct(shipped["destinations"][0]["t"] / shipped["t"], 0)} of it to the United States.'),
        find_estonia=(
            f'The magnet plant at Narva sold mainly samples in 2025 and announced commercial production on 14 September 2026. The owner of the separation plant at Sillamäe announced the end of its Russian feed, '
            f'with slow-downs, intermittent stoppages and a partial idling of the light rare-earth lines; its chief executive said on {day(rate_record["date"])} that the plant, “{escape(rate_what)}”, was running '
            f'“{escape(rate_words)}”. '
            f'Both companies were in the business register without tax debt on {day(status["read_on"])}, the one at Sillamäe with {accounts["employees_q3_2026"]["silmet"]} employees '
            f'in the third quarter and the one at Narva with {accounts["employees_q3_2026"]["narva"]}. No record opened states that either plant has closed. '
            f'No EU act opened bans the import of rare-earth compounds from Russia or lists the supplier; Estonia\'s customs record shows none from Russia in '
            f'{month_label(r["feed"]["last_month"])}, the first month without since June 2023. The owner names no seller of the metal that the Narva plant melts.'),
    )
    if rate_words not in rate_record["quote"] or rate_what not in rate_record["quote"] or "chief executive" not in rate_record["body"]:
        raise SystemExit("magnet page text no longer matches the data: the statement on the rate of the Sillamäe plant is no longer the chief executive's of 10 November 2026")

    # ---- the chain of conversions
    mi = chain["element_inputs"]
    line_t = imports["2025"]["total_t"]
    ndfeb_t, smco_t = el["ndfeb_t"], el["smco_t"]
    heavy = central["Dy"] + central["Tb"]
    light = central["Nd"] + central["Pr"]
    heavy_shares = [(change["Dy"] + change["Tb"]) / ndfeb_t for change in el["changes"] if not change["key"].startswith(("smco", "coating", "re_"))]
    smco, total_re, sm = mi["smco_mass_share"], mi["ndfeb_total_rare_earth_share"], mi["sm_share_of_smco_mass"]
    comp = inputs["composition"]
    conversion = [
        ("1. Declared line mass, CN 8505 11 10, 2025", "None", t(line_t), "Line mass: magnets and blanks as declared, with iron, boron, cobalt and coating",
         f'{link("comext")}. Official statistic.'),
        ("2. Less coating and housings", f'{pct(mi["non_alloy_share_of_declared_mass"]["central"], 0)} (up to {pct(mi["non_alloy_share_of_declared_mass"]["alt"], 0)})', t(line_t),
         "Magnet mass, both types", f'One maker\'s data sheet gives nickel coating as under 9% of a magnet; no figure exists for housings. {link("vac_sds_ndfeb")}. Company statement; the central case takes off nothing.'),
        ("3. Split by magnet type", f'NdFeB {pct(1 - smco["central"], 0)} of magnet mass ({pct(1 - smco["high"], 0)} to {pct(1 - smco["low"], 0)}); samarium-cobalt {pct(smco["central"], 0)} of magnet mass ({pct(smco["low"], 0)} to {pct(smco["high"], 0)})',
         f'NdFeB {t(ndfeb_t)}; samarium-cobalt {t(smco_t)}', "Magnet mass by type", 'Estimate from the records of other markets (<a href="#contents">next section</a>). No EU record separates the types before 2027.'),
        ("4. Rare earths in the NdFeB magnets", f'{pct(total_re["central"], 0)} ({pct(total_re["low"], 0)} to {pct(total_re["high"], 0)})', t(ndfeb_t * total_re["central"]),
         "Rare-earth mass, all rare earths in NdFeB. The other 70% of the magnet's mass is iron, about 1% boron and small additions",
         f'“{escape(comp["ndfeb_total_doe_quote"])}” {link("doe")}, p. {comp["ndfeb_total_doe_page"]}. Official report; the range is a maker\'s data sheet.'),
        ("5. Of which dysprosium and terbium", f'{pct(heavy / ndfeb_t)} of NdFeB magnet mass ({pct(min(heavy_shares))} to {pct(max(heavy_shares))})', t(heavy), "Rare-earth mass, dysprosium plus terbium",
         f'Modelled: grade by application ({link("doe")}, Table 4), EU application mix of 2020 ({link("ceps2022")}), less the saving from grain-boundary diffusion (two company statements). The widest step of the chain.'),
        ("6. Of which neodymium and praseodymium", f'{pct(total_re["central"], 0)} less step 5: {pct(light / ndfeb_t)} of NdFeB magnet mass', t(light), "Rare-earth mass, neodymium plus praseodymium", "Follows from steps 4 and 5."),
        ("7. Praseodymium, and neodymium", f'Praseodymium {pct(mi["pr_share_of_nd_plus_pr"]["central"], 0)} of the two', f'Praseodymium {t(central["Pr"])}; neodymium {t(central["Nd"])}', "Rare-earth mass by element",
         f'“the typical 3:1 of didymium”, {link("doe")}, p. 78. Official report. Held fixed in every run.'),
        ("8. Terbium, and dysprosium", f'Terbium {pct(mi["tb_share_of_dy_plus_tb"]["central"])} of the two ({pct(mi["tb_share_of_dy_plus_tb"]["alt"])} in an older source)', f'Terbium {t(central["Tb"])}; dysprosium {t(central["Dy"])}',
         "Rare-earth mass by element", f'World demand for the two elements in magnets in 2024, measured on a chart of the {link("iea_gcmo2025")}, p. 166. Official report, read from a chart.'),
        ("9. Samarium in the samarium-cobalt magnets", f'{pct(sm["central"], 0)} ({pct(sm["low"], 0)} to {pct(sm["high"], 0)})', t(central["Sm"]),
         f'Rare-earth mass, samarium. Cobalt is {pct(cobalt["low"], 0)} to {pct(cobalt["high"], 0)} of such a magnet', f'{link("vac_sds_smco5")} · {link("vac_sds_sm2co17")}. Company statements.'),
        ("All rare earths in the line", f'{pct(rare / line_t)} of line mass', t(rare), "Rare-earth mass, five elements", "Sum of steps 7 to 9."),
    ]
    out.update(
        conversion_rows="\n".join(f'<tr><th scope="row">{step}</th><td>{factor}</td><td class="n">{result}</td><td>{what}</td><td class="wide">{source}</td></tr>'
                                  for step, factor, result, what, source in conversion),
        ndfeb_share=pct(1 - smco["central"], 0), light_share=pct(light / ndfeb_t),
    )

    # ---- the two magnet types
    china = {(row["year"], row["period"], row["type"]): num(row["tonnes"]) for row in table("china_output_by_type.csv")}

    def china_row(label, key_year, key_period):
        nd, bonded, smco_t_ = china[key_year, key_period, "sintered NdFeB"], china[key_year, key_period, "bonded NdFeB"], china[key_year, key_period, "Sm-Co"]
        return cells(label, [t(nd), t(bonded), t(smco_t_), "not given", pct(smco_t_ / (nd + bonded + smco_t_)), "not found"])

    output_rows = [
        cells("World, 2018 (one paper's estimate)", [t(w18["sintered_ndfeb_t"]), t(w18["bonded_ndfeb_t"]), t(w18["smco_t"]), t(w18["ferrite_t"]), pct(mass18), pct(value18)]),
        cells("World, 2020 (one paper's estimate)", [t(w20["sintered_ndfeb_t"]), t(w20["bonded_ndfeb_t"]), t(w20["smco_t"]), t(w20["ferrite_t"]), pct(mass20), pct(value20)]),
        china_row("China, 2021 (association)", "2021", "FY"), china_row("China, first quarter of 2022 (ministry notice)", "2022", "Q1"),
    ]
    quotes = {item["key"]: item["quote"] for item in type_ev["quotes"]}
    price_rows = [
        cells("Samarium-cobalt magnet", [prices["smco"]] + ["no figure"] * 5), cells("NdFeB magnet, not bonded", [prices["ndfeb"]] + ["no figure"] * 5),
        cells("Samarium oxide, 99.5% minimum, USD per kg", ["no figure"] + [f"{value:.2f}" for value in raw["samarium_oxide_usd_per_kg"]]),
        cells("Neodymium oxide, 99.5% minimum, USD per kg", ["no figure"] + [f"{value:.0f}" for value in raw["neodymium_oxide_usd_per_kg"]]),
        cells("Cobalt, US spot, cathode, USD per kg", ["no figure"] + [f"{value:.0f}" for value in cobalt_kg]),
    ]
    sm_world = type_ev["samarium_world_output_t"]
    bound = sorted(sm_world["value"] / share_ for share_ in (0.25, 0.36))
    cn_lines = {code: text for code, text in type_ev["cn2027"]["lines"]}
    out.update(
        output_rows="\n".join(output_rows), price_rows="\n".join(price_rows),
        types_quantity=(
            f'By mass, samarium-cobalt was {pct(mass18)} of the rare-earth magnets made in the world in 2018 and {pct(mass20)} in 2020 in the one estimate found, and '
            f'{values["china_mix_low"]} to {values["china_mix_high"]} of China\'s output in 2021 and early 2022. By value it was {pct(value18)} of the rare-earth magnets made in the world in 2018 and {pct(value20)} in 2020. '
            f'Ferrite magnets, which hold no rare earths, are about four fifths of all permanent magnets by mass. The IEA writes: “{escape(quotes["iea_share"])}” '
            f'The world table is one author\'s estimate, which the paper attributes to a conference talk of 2019, and not a statistic. No output by type was found for a year after 2022, '
            f'and none at all for Europe, Japan or the United States.'),
        types_price=(
            f'Per kilogram the samarium-cobalt magnet is the dearer of the two: USD {prices["smco"]} against USD {prices["ndfeb"]} in 2020. The Commission wrote in 2020: '
            f'“{escape(quotes["ec_twice"])}” An EU-funded factsheet says of NdFeB: “{escape(quotes["scrreen_cheaper"])}” The element itself is cheap. Samarium oxide averaged '
            f'USD {min(raw["samarium_oxide_usd_per_kg"]):.2f} to {max(raw["samarium_oxide_usd_per_kg"]):.2f} per kilogram in {years_raw[0]} to {years_raw[-1]}, neodymium oxide '
            f'USD {min(raw["neodymium_oxide_usd_per_kg"]):.0f} to {max(raw["neodymium_oxide_usd_per_kg"]):.0f}. Cobalt is {pct(cobalt["low"], 0)} to '
            f'{pct(cobalt["high"], 0)} of the magnet\'s mass in one maker\'s data sheets and cost USD {min(cobalt_kg):.0f} to {max(cobalt_kg):.0f} per kilogram in the same years. '
            f'<span class="conf estimate">Modelled</span> Content times price, from the lowest content at the lowest annual price to the highest at the highest: a kilogram of samarium-cobalt magnet holds '
            f'USD {cobalt_cost[0]:.0f} to {cobalt_cost[1]:.0f} of cobalt and USD {samarium_cost[0]:.1f} to {samarium_cost[1]:.1f} of samarium bought as oxide ({pct(sm_share["low"], 0)} to {pct(sm_share["high"], 0)} samarium; '
            f'oxide is {pct(SM_IN_OXIDE, 0)} samarium by mass, from atomic masses). The same arithmetic for NdFeB, with its {pct(light_share)} of neodymium and praseodymium both priced as neodymium oxide and '
            f'dysprosium and terbium left out, gives USD {light_cost[0]:.0f} to {light_cost[1]:.0f}. Cobalt is thus more than nine tenths of the cost of the two elements that name the samarium-cobalt magnet, '
            f'and that cost is of the same order as the cost of the neodymium and praseodymium in an NdFeB magnet.'),
        types_verdict=(
            f'On every record opened, samarium-cobalt is the smaller type by a wide margin, about 2% of the rare-earth magnets made in the world by mass, and the dearer per kilogram, '
            f'although samarium oxide costs a few dollars a kilogram. It is the older type, the IEA calls it ideal for high-temperature uses in aerospace and defence, and it was most of what '
            f'the United States still made in 2022. The Modelled {t(round(central["Sm"], -1))} tonnes of samarium in the EU\'s magnet imports follow from those shares: '
            f'{pct(smco["central"], 0)} of {t(line_t)} tonnes of line mass, at {pct(sm["central"], 0)} samarium.'),
        q_history_1975=escape(quotes["history_1975"]), q_history_1984=escape(quotes["history_1984"]), q_vac_1973=escape(quotes["vac_1973"]),
        q_doe_us=escape(quotes["doe_us"]), q_two_major=escape(quotes["two_major"]), q_erecon_sm=escape(quotes["erecon_sm"]),
        sm_world=t(sm_world["value"]), nd_world=t(sm_world["neodymium"]), smco_bound_low=t(round(bound[0], -2)), smco_bound_high=t(round(bound[1], -2)),
        world_ndfeb=t(w20["sintered_ndfeb_t"] + w20["bonded_ndfeb_t"]),
        cn2027_20=escape(cn_lines["8505 11 20"]), cn2027_30=escape(cn_lines["8505 11 30"]), japan_china=escape(type_ev["japan_china"]) + " " + s("japan_tariff") + ".",
    )

    # ---- Europe's chain, one thread
    es = europe["estonia_compounds"]
    russia = europe["russia"]
    grade = europe["magnet_grade_metal_latest"]
    ceiling = es["2025"]["light_t"] * OXIDE_METAL_SHARE
    thread = [
        ("Separation: ore concentrate or mixed compounds to single oxides",
         f'Estonia: {t(es["2025"]["t"])} tonnes of rare-earth compounds sold in 2025 ({t(es["2024"]["t"])} in 2024), of which {t(es["2025"]["light_t"])} tonnes compounds of lanthanum, '
         f'praseodymium, neodymium or samarium. France: confidential in the statistics; the operator at La Rochelle publishes no tonnage.',
         f'Estonia imported {t(russia["2025"]["import_t"])} tonnes of rare-earth compounds from Russia in 2025, {pct(russia["2025"]["share_of_weight"], 0)} of its imports of such compounds by weight. '
         f'The plant\'s owner announced in October 2026 that this supply will end.',
         f'Estonia exported {t(russia["2025"]["export_all_t"])} tonnes of rare-earth compounds in 2025 (customs record). The records opened do not show a European metal maker among the buyers.'),
        ("Metal: oxide to metal",
         f'No usable figure. The statistics print about {europe["eu_metal_by_code_t"]["2025"]["20132310"]:.0f} tonnes for the EU under each of three metal codes in 2025; no commercial plant was identified.',
         "Not applicable.",
         f'Metal is imported: {grade["eu_t"]:.0f} tonnes entered the EU under the three customs lines for magnet-grade metal in January to September 2026, '
         f'{grade["estonia_t"]:.0f} of them in Estonia, most of that declared from Viet Nam. Customs do not name the importer.'),
        ("Alloy: metal to NdFeB or samarium-cobalt alloy",
         "No statistic: magnet alloy has no production code and no customs line of its own. Two sites describe melting and strip casting inside a magnet plant, at Hanau and at Narva (company statements). No tonnage is published.",
         "Narva: bought metal; the owner does not name the sellers, and the one binding supply link on record that names the plant is for dysprosium and terbium oxides (term sheet of 31 August 2026, no delivery documented). Hanau: after export restrictions on alloy, oxides from European and US suppliers processed by intermediaries (acquirer's filing).",
         "The same companies' own sintering lines; Hanau also supplies base material to the group's plants in Slovakia, China and Malaysia."),
        ("Magnets: alloy to sintered or bonded magnets",
         f'Metal magnets of all kinds, sold production of 2025: Germany {t(sold["DE"]["2025"]["t"])} tonnes, France {t(sold["FR"]["2025"]["t"])} (estimated), Finland {t(sold["FI"]["2025"]["t"])}, '
         f'Estonia {sold["EE"]["2025"]["t"]:.1f}; EU-27 about {t(round(europe["eu_2025_without_hungary_t"], -1))} without an implausible Hungarian entry of {t(europe["hungary_2025"]["t"])} tonnes. Rare-earth magnets are a part of this that the statistics do not separate.',
         "Alloy melted in-house or bought; its origin is not published.",
         f'The EU exported {t(shipped["t"])} tonnes of line mass under the rare-earth magnet line in 2025, {pct(shipped["destinations"][0]["t"] / shipped["t"], 0)} of it to the United States. '
         f'Net imports were about {hundreds(shipped["net_imports_t"])} tonnes.'),
    ]
    out.update(
        thread_rows="\n".join(f'<tr><th scope="row">{stage}</th><td class="wide">{made}</td><td class="wide">{source}</td><td class="wide">{buyer}</td></tr>' for stage, made, source, buyer in thread),
        thread_text=(
            f'Read down the table, the thread is cut at the second step. Rare earths are separated in the EU and leave the plants as compounds. The new Estonian magnet plant melts bought metal, and its owner '
            f'does not name who sells it (<a href="#narva-feed">the sourcing links on record</a>); Estonia\'s customs record shows {values["metal26"]} tonnes of rare-earth metal imported in January to September 2026, {values["metal26_vn"]} of them declared from Viet Nam, '
            f'and does not name the importer. No record opened shows Estonian or French oxide becoming metal in Europe. The tonnages are also far apart. <span class="conf estimate">Modelled</span> Even if all {t(es["2025"]["light_t"])} tonnes of the '
            f'light group sold in Estonia in 2025 were neodymium-praseodymium oxide, which the statistics do not say, they would hold about {t(round(ceiling, -1))} tonnes of rare-earth metal '
            f'(oxide is {pct(OXIDE_METAL_SHARE, 0)} metal by mass, from atomic masses), against about {hundreds(light)} tonnes of neodymium and praseodymium in the magnets imported under the customs line in 2025. '
            f'The upstream supply of rare earths, and the same Estonian series split by element group, are in <a href="../rare-earths-chain/rare-earths-chain#industry">the rare-earths study</a>.'),
    )

    # ---- the Estonian plants
    status_rows = []
    for record in status["records"]:
        words = (escape(record["text"]) + " " if record["text"] else "") + (f'“{escape(record["quote"])}”' if record["quote"] else "")
        if record.get("quote_language"):
            words += f' <span class="note">({record["quote_language"]}, from the management report)</span>'
        status_rows.append(f'<tr><th scope="row">{day(record["date"])}</th><td>{escape(record["plant"])}</td><td>{escape(record["body"])}<br><span class="note">{link(record["source"])}</span></td><td class="wide">{words.strip()}</td></tr>')
    out.update(
        status_read=day(status["read_on"]), status_rows="\n".join(status_rows),
        estonia_text=(
            f'The owner\'s releases and filings, the Estonian business register with the two companies\' accounts, the public broadcaster and the Commission\'s decision on strategic projects '
            f'were opened on {day(status["read_on"])}. The owner\'s latest release is dated {day(status["latest_owner_release"])}.'),
        estonia_verdict=(
            f'<strong>Sillamäe.</strong> The plant sold rare-earth products worth EUR {accounts["silmet_rare_earth_sales_eur"]["2024"] / 1e6:.1f} million in 2024 and EUR '
            f'{accounts["silmet_rare_earth_sales_eur"]["2025"] / 1e6:.1f} million in 2025, out of total sales of EUR {accounts["silmet_sales_eur"]["2024"] / 1e6:.1f} and '
            f'{accounts["silmet_sales_eur"]["2025"] / 1e6:.1f} million; most of the rest is rare metals, which at this plant are niobium and tantalum. Its owner announced on 13 October 2026 that “{escape(status["quotes"]["silmet_end"])}”, '
            f'with slow-downs and intermittent stoppages of the light rare-earth lines, and on 9 November that parts of the plant will be idled while lines are reconfigured. On 10 November its chief executive told investors: “{escape(rate_record["quote"])}” '
            f'Whether the light rare-earth lines are running today is not documented. <strong>Narva.</strong> The magnet plant was under construction in 2024, opened in September 2025 and sold mainly samples that year '
            f'(sales of EUR {accounts["narva_sales_eur"]["2025"] / 1e6:.1f} million; {sold["EE"]["2025"]["t"]:.1f} tonnes of metal magnets in Estonia\'s production statistics). Commercial production was announced on 14 September 2026 '
            f'and the owner called the plant “ramping” on 9 November. <strong>Both.</strong> On {day(status["read_on"])} both companies were entered in the business register without tax debt, the one at '
            f'Sillamäe with {accounts["employees_q3_2026"]["silmet"]} employees in the third quarter of 2026 and the one at Narva with {accounts["employees_q3_2026"]["narva"]}. Estonia closed its road crossings to Russia on 1 December 2026; '
            f'the broadcaster reported that rail freight continued. {escape(status["not_found"])}'),
    )

    # ---- the plant register
    plants = inputs["plants"]
    eu_plants = [plant for plant in plants if plant["eu"]]
    scale = inputs["official_scale"]
    out["plants_text"] = (
        f'The register has {len(plants)} rows, {len(eu_plants)} of them in the EU-27. It keeps published capacity apart from published output, and the output column is nearly empty: '
        f'no operator publishes a tonnage of magnets, alloy or separated oxide made. Two EU sites separate rare earths today, at Sillamäe and La Rochelle, and a demonstration plant in Sweden began testing in November 2026. '
        f'No commercial plant makes rare-earth metal in the EU; the Commission writes: “{escape(scale["commission_metal_quote"])}” One plant makes metal and alloy at Ellesmere Port in the United Kingdom. '
        f'Four older EU plants sinter NdFeB and publish no output, at Hanau, Ulvila, Ljubljana and Schramberg, and the plant at Narva is ramping. The Joint Research Centre gave the scale in 2023, before Narva opened: '
        f'“{escape(scale["jrc_quote"])}” (p. 53). Changes dated after 4 December 2026 are in the register: a memorandum of 15 December 2026, not binding, to add about 1,000 tonnes a year of magnets in Germany by the end of 2029; '
        f'two projects outside the EU named strategic projects on 8 December; a site for magnets and assemblies opened at Korntal-Münchingen in Germany on 9 December. One planned magnet plant in Germany was cancelled according to a news agency. '
        f'{s("ec_ree_factsheet", "jrc2023", "efr_mou", "ec_c2026_9950")}.')

    # ---- the steps between a mine and an alloy
    steps = inputs["mine_to_alloy"]["steps"]
    out["mine_steps"] = (
        "A statement that a mine supplies alloy or metal covers several industries. The steps between ore and a samarium-cobalt or NdFeB alloy, each as a source describes it: "
        + " ".join(f'<strong>{i}. {escape(step["step"])}.</strong> “{escape(step["quote"])}” ({link(step["source"])}{", p. " + str(step["page"]) if step["page"] else ""}).'
                   for i, step in enumerate(steps, 1))
        + " Pressing, sintering and machining of the magnet follow. Where a row of the table above names a mine, a refinery or a country and no more, the steps in between are not established.")

    # ---- grades
    grades = inputs["grades"]
    assoc = grades["association_prices"]

    def mid(pair):
        return (pair[0] + pair[1]) / 2

    def span(pair):
        return f'{pair[0]:,.1f} to {pair[1]:,.1f}' if pair[1] < 1000 else f'{pair[0]:,.0f} to {pair[1]:,.0f}'

    pair_rows = [cells(item["product"], [item["low_grade"], span(item["low"]), item["high_grade"], span(item["high"]), f'{mid(item["high"]) / mid(item["low"]):.1f}']) for item in assoc["pairs"]]
    single = {item["product"]: item for item in assoc["single"]}
    blanks = grades["blank_prices"]["grades"]
    base = (blanks[0][1] + blanks[0][2]) / 2
    blank_rows = [cells(name_, [low, high, f'{(low + high) / 2 / base:.2f}']) for name_, low, high in blanks]
    doe_rows = grades["doe_grades"]["rows"]

    def listing_doe(items):
        return ", ".join(items[:-1]) + " and " + items[-1]
    ratios = [mid(item["high"]) / mid(item["low"]) for item in assoc["pairs"]]
    out.update(
        grades_customs=escape(grades["customs"]), grades_date=day(assoc["date"]), grade_pair_rows="\n".join(pair_rows),
        grades_pairs_text=(
            f'On that date the purer grade cost {ratios[0]:.1f} times the standard one for lanthanum oxide, {ratios[1]:.1f} times for cerium oxide and {ratios[2]:.1f} times for gadolinium oxide. '
            f'For the magnet rare earths the table prints one grade each, so no spread by purity can be read from it: praseodymium-neodymium oxide {span(single["Praseodymium-neodymium oxide"]["price"])} yuan per kilogram, '
            f'dysprosium oxide {span(single["Dysprosium oxide"]["price"])}, terbium oxide {span(single["Terbium oxide"]["price"])}, samarium oxide {span(single["Samarium oxide"]["price"])}. '
            f'The step from oxide to metal moves price more than purity does: samarium metal is quoted at {span(single["Samarium metal"]["price"])} yuan per kilogram, '
            f'{mid(single["Samarium metal"]["price"]) / mid(single["Samarium oxide"]["price"]):.1f} times the oxide, and neodymium metal at {span(single["Neodymium metal"]["price"])} against '
            f'{span(single["Neodymium oxide"]["price"])} for the oxide. Price reporters define each price by a specification; one defines its praseodymium-neodymium oxide as “{escape(grades["price_definition"]["quote"])}”.'),
        blank_date=day(grades["blank_prices"]["date"]), blank_rows="\n".join(blank_rows),
        grades_blank_text=(
            f'The highest of the four grades quoted that day cost {(blanks[-1][1] + blanks[-1][2]) / 2 / base:.1f} times the lowest. The four differ in coercivity class and energy product, and two contain cerium, '
            f'so this is a ladder of commercial grades and not a test of one variable. China\'s national standard sorts sintered NdFeB by coercivity: magnets “{escape(grades["grade_system"]["quote"])}”. '
            f'The US Department of Energy\'s table gives the dysprosium content that goes with each class, in per cent of the weight of the magnet: '
            f'{listing_doe([f"{row[2]} for " + ("grades with no suffix" if row[0] == "no suffix" else row[0]) for row in doe_rows])}. '
            f'It is that table which the chain of conversions above uses.'),
        grades_makers=escape(grades["makers"]["carester"]) + " " + escape(grades["makers"]["lcm"]),
        grades_wall=(
            f'{escape(grades["not_retrieved"])} The statistics used on this page carry one trace of grade, the value per kilogram: in 2025 Estonia sold compounds of lanthanum, praseodymium, neodymium or samarium at '
            f'EUR {values["es25_light_price"]} per kilogram and cerium compounds at EUR {values["es25_ce_price"]}. Which impurities a buyer accepts, and what they cost to remove, is not in any record opened.'),
    )
    out.update(render_feed(inputs, r["feed"], link))
    return out


# ---------------------------------------------------------------- the feed of the two Estonian plants (23 December 2026)
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def month_label(period):
    return f"{MONTH_NAMES[int(period[5:]) - 1]} {period[:4]}"


def feed(inputs):
    """Figures of the sections on the feed of Sillamäe and Narva, from data/estonia_feed_*.csv. The checks guard the sentences."""
    meta = json.loads((DATA / "estonia_feed_meta.json").read_text(encoding="utf-8"))
    monthly, annual = table("estonia_feed_monthly.csv"), table("estonia_feed_annual.csv")
    last = meta["last_month"]
    year_now = last[:4]

    def tonnes(product, partner, first, final=None):
        final = final or last
        return sum(num(row["kg"]) for row in monthly if row["product"] == product and row["partner"] == partner and first <= row["period"] <= final) / 1000

    def euros(product, partner, first, final):
        return sum(num(row["eur"]) for row in monthly if row["product"] == product and row["partner"] == partner and first <= row["period"] <= final)

    def yearly(product, partner, year):
        return sum(num(row["kg"]) for row in annual if row["product"] == product and row["partner"] == partner and row["year"] == year) / 1000

    months = [f"{year}-{month:02d}" for year in range(2022, int(year_now) + 1) for month in range(1, 13) if f"{year}-{month:02d}" <= last]
    russia = {period: 0.0 for period in months}
    for row in monthly:
        if row["product"] == "2846" and row["partner"] == "RU" and row["period"] in russia:
            russia[row["period"]] = num(row["kg"]) / 1000
    years = {}
    for year in sorted({period[:4] for period in months}):
        first, final = f"{year}-01", f"{year}-12"
        years[year] = {"russia_t": tonnes("2846", "RU", first, final), "russia_cerium_t": tonnes("28461000", "RU", first, final),
                       "extra_eu_t": tonnes("2846", "EXT_EU27_2020", first, final), "russia_eur": euros("2846", "RU", first, final)}
        years[year]["russia_share"] = years[year]["russia_t"] / years[year]["extra_eu_t"]
    without = [period for period in months if russia[period] == 0]
    with_import = [period for period in months if russia[period] > 0]
    first_now = f"{year_now}-01"
    metal = {code: tonnes("280530", code, first_now) for code in ("WORLD", "EXT_EU27_2020", "VN", "TH", "CN", "JP")}
    metal_lines = {(code, partner): tonnes(code, partner, first_now) for code in ("28053010", "28053029", "28053031") for partner in ("VN", "TH", "CN")}
    vn_lots = [(row["period"], num(row["kg"]) / 1000) for row in monthly
               if row["product"] == "28053010" and row["partner"] == "VN" and row["period"] >= first_now and num(row["kg"]) > 0]
    ferro_china = {year: {"t": tonnes("72029980", "CN", f"{year}-01", f"{year}-12"), "eur": euros("72029980", "CN", f"{year}-01", f"{year}-12")}
                   for year in ("2024", "2025", year_now)}
    magnets_china = tonnes("85051110", "CN", first_now)
    others = {code: tonnes("2846", code, first_now) for code in ("NO", "BR", "CN", "MY", "JP", "US")}
    other_total = years[year_now]["extra_eu_t"] - years[year_now]["russia_t"]
    malaysia_compounds = {year: yearly("2846", "MY", year) for year in [str(y) for y in range(2017, 2026)]}
    malaysia_compounds[year_now] = tonnes("2846", "MY", first_now)
    us_compounds = {year: yearly("2846", "US", year) for year in ("2021", "2022", "2023", "2024", "2025")}
    us_since = max(tonnes("2846", "US", f"{year}-01", f"{year}-12") for year in ("2024", "2025", year_now))
    metal_my_au = (sum(yearly("280530", code, str(year)) for code in ("MY", "AU") for year in range(2017, 2026))
                   + sum(tonnes("280530", code, "2024-01") for code in ("MY", "AU")))
    result = {
        "comext_update": meta["updated"][:10], "last_month": last, "russia_by_month": russia, "russia_by_year": years,
        "months_without_russia": without, "last_month_with_russia": with_import[-1], "last_lot_t": russia[with_import[-1]],
        "smallest_lot_before_t": min(russia[period] for period in with_import[:-1]),
        "metal_latest": metal, "metal_lines_latest": {f"{code} {partner}": value for (code, partner), value in metal_lines.items()},
        "viet_nam_lots": vn_lots, "ferro_alloy_line_china": ferro_china, "magnet_line_china_latest_t": magnets_china,
        "other_compounds_latest": others, "other_compounds_latest_t": other_total,
        "malaysia_compounds": malaysia_compounds, "us_compounds": us_compounds, "us_compounds_since_2024_max_t": us_since,
        "metal_from_malaysia_or_australia_t": metal_my_au,
    }
    checks = (
        (meta["updated"].startswith("2026-12-16") and last == "2026-10", "the feed tables are no longer the Comext update of 16 December 2026, to October 2026"),
        (without == ["2023-06", "2026-10"], "the months without imports of compounds from Russia are no longer June 2023 and October 2026"),
        (result["last_month_with_russia"] == "2026-09" and round(result["last_lot_t"], 1) == 59.4, "the last lot from Russia is no longer 59.4 tonnes in September 2026"),
        (result["last_lot_t"] < result["smallest_lot_before_t"], "the September 2026 lot is no longer the smallest since January 2022"),
        (all(abs(item["russia_t"] - item["russia_cerium_t"]) < 0.001 for item in years.values()), "imports from Russia are no longer all declared as cerium compounds"),
        (all(item["russia_share"] > 0.9 for item in years.values()), "Russia no longer supplies nine tenths or more of the weight in every year"),
        ([round(years[year]["russia_t"]) for year in ("2022", "2023", "2024", "2025", "2026")] == [4511, 4026, 3676, 3918, 2257],
         "the yearly imports from Russia are no longer 4,511, 4,026, 3,676, 3,918 and 2,257 tonnes"),
        (round(metal["WORLD"], 1) == 123.1 and round(metal["VN"], 1) == 112.0 and round(metal["TH"], 1) == 8.0 and round(metal["CN"], 1) == 2.5,
         "Estonia's rare-earth metal imports of January to October 2026 are no longer 123.1 t, 112.0 from Viet Nam, 8.0 from Thailand and 2.5 from China"),
        (round(metal_lines[("28053010", "VN")], 1) == 112.0 and round(metal_lines[("28053031", "CN")], 1) == 2.5 and round(metal_lines[("28053029", "TH")], 1) == 8.0,
         "the lines of the metal imports are no longer interalloys from Viet Nam, Gd-Tb-Dy from China and Pr-Nd-Sm from Thailand"),
        ([round(ferro_china[year]["t"], 1) for year in ("2024", "2025", "2026")] == [19.0, 11.0, 30.0], "the ferro-alloy line from China is no longer 19, 11 and 30 tonnes"),
        (metal_my_au == 0 and round(malaysia_compounds["2019"]) == 504 and max(v for k, v in malaysia_compounds.items() if k != "2019") < 0.2,
         "the record of Malaysia and Australia is no longer 504 t of compounds in 2019, under 0.2 t a year since and no metal"),
        ([round(us_compounds[year], 1) for year in ("2021", "2022", "2023")] == [254.5, 196.0, 331.6] and us_since < 0.1,
         "US-declared compounds are no longer 254.5, 196.0 and 331.6 t in 2021 to 2023 and under 0.1 t a year since"),
        (round(other_total) == 70 and round(others["NO"], 1) == 46.2 and round(others["BR"], 1) == 20.8,
         "compounds of other origins in 2026 are no longer 70 t, 46.2 from Norway and 20.8 from Brazil"),
    )
    for ok, message in checks:
        if not ok:
            raise SystemExit("magnet page text no longer matches the data: " + message)
    return result


def render_feed(inputs, f, link):
    """Fragments of the two sections added on 23 December 2026."""
    def s(*keys):
        return " · ".join(link(key) for key in keys)

    data = inputs["feed_2026_12_23"]
    silmet, narva = data["silmet"], data["narva"]
    law, years, now = silmet["law"], f["russia_by_year"], f["last_month"][:4]
    last_name = month_label(f["last_month"])
    last_month_only = MONTH_NAMES[int(f["last_month"][5:]) - 1]
    statement_rows = "\n".join(
        f'<tr><th scope="row">{day(item["date"])}</th><td>{escape(item["who"])}<br><span class="note">{link(item["source"])}</span></td>'
        f'<td class="wide">“{escape(item["quote"])}”</td></tr>' for item in silmet["statements"])
    month_rows = []
    for year, item in years.items():
        values = []
        for month in range(1, 13):
            period = f"{year}-{month:02d}"
            values.append(("0" if f["russia_by_month"][period] == 0 else tn(f["russia_by_month"][period])) if period in f["russia_by_month"] else "n.p.")
        label = year if year != now else f"{year}, to {last_month_only}"
        month_rows.append(cells(label, values + [t(item["russia_t"]), t(item["extra_eu_t"]), pct(item["russia_share"], 1)]))
    vn = f["viet_nam_lots"]
    metal = f["metal_latest"]
    ferro = f["ferro_alloy_line_china"]
    us = f["us_compounds"]
    links = narva["links"]
    meteoric = next(item for item in links if item["source"] == "neo_meteoric_2024")
    status_words = {
        "neo_efr_2021": (f'Definitive supply agreement; deliveries documented. Estonia\'s customs record shows rare-earth compounds declared from the United States of '
                         f'{tn(us["2021"])} tonnes in 2021, {tn(us["2022"])} in 2022 and {tn(us["2023"])} in 2023, and under 0.1 tonne a year from 2024. '
                         f'None of the {narva["energy_fuels_titles_read"]} news releases of the US company listed from 23 February 2024 to 21 December 2026 names the owner, '
                         f'Sillamäe or Estonia in its title.'),
        "neo_meteoric_2024": (f'Non-binding memorandum. The project company\'s scheme booklet of 17 December 2026: “{escape(meteoric["later"]["quote"])}” (p. {meteoric["later"]["page"]}). '
                              f'The project company is being acquired by Lynas under a binding scheme implementation deed of 1 October 2026.'),
    }
    link_rows = []
    for item in links:
        status = status_words.get(item["source"], escape(item["status"]) + ".")
        keys = [item["source"]] + ([item["later"]["source"], "mei_lynas_2026"] if item.get("later") else []) + (["efr_releases", "comext"] if item["source"] == "neo_efr_2021" else [])
        link_rows.append(
            f'<tr><th scope="row">{escape(item["seller"])}</th><td>{escape(item["to"])}</td><td class="n">{day(item["date"])}</td>'
            f'<td class="wide">{escape(item["product"])}; {escape(item["quantity"])}<br><span class="note">“{escape(item["quote"])}”</span></td>'
            f'<td class="wide">{status}</td><td><span class="note">{s(*keys)}</span></td></tr>')
    lynas, china, thai = narva["lynas"], narva["china"], narva["thailand"]
    extra_rows = [
        ("Lynas Rare Earths (Australia; refinery in Malaysia)", "Not stated for either plant",
         f'The owner writes of its separation business: “{escape(lynas["aif"]["quote"])}” (p. {lynas["aif"]["page"]}). The section on Lynas\'s customers in the filing of '
         f'17 December 2026 reads: “{escape(lynas["booklet"]["quote"])}” (p. {lynas["booklet"]["page"]}); it names no buyer in Estonia.',
         f'No document opened links Lynas to Narva. Customs: no rare-earth metal declared from Malaysia or Australia in any year from 2017 to {last_name}; '
         f'rare-earth compounds from Malaysia {t(f["malaysia_compounds"]["2019"])} tonnes in 2019 and under 0.2 tonne a year since.', ["neo_aif", "mei_booklet", "comext"]),
        ("GQD Special Material (Thailand), 20% owned by the owner", "The owner's bonded-magnet business in Thailand",
         f'Metal made under toll from neodymium oxide of the Sillamäe plant: “{escape(thai["quote"])}” (p. {thai["page"]}).',
         "Stated for the plant in Thailand, not for Narva.", ["neo_aif"]),
        ("The owner's plants and holdings in China", "Not stated for Narva",
         f'{escape(china["plants"])}. “{escape(china["tianjin"]["quote"])}” (p. {china["tianjin"]["page"]}). “{escape(china["jamr"]["quote"])}” (p. {china["jamr"]["page"]}).',
         "No document opened states that these supply Narva, or that they do not.", ["neo_aif"]),
    ]
    for seller, to, what, status, keys in extra_rows:
        link_rows.append(f'<tr><th scope="row">{escape(seller)}</th><td>{escape(to)}</td><td></td><td class="wide">{what}</td>'
                         f'<td class="wide">{status}</td><td><span class="note">{s(*keys)}</span></td></tr>')
    funding = narva["funding"]
    rosatom = next(item for item in silmet["statements"] if "Rosatom" in item["quote"])
    representation = next(item for item in silmet["statements"] if item["who"].startswith("Estonia's representation"))
    pledge = next(item for item in silmet["statements"] if item["source"] == "err_20261014")
    return {
        "feed_read": day(data["read_on"]),
        "russia_update_note": (
            f'The update of {day(f["comext_update"])} adds {last_name}: no rare-earth compounds from Russia, the first month without since June 2023, so imports from Russia in '
            f'January to {last_name} stay at {t(years[now]["russia_t"])} tonnes (<a href="#silmet-feed">the feed of the Sillamäe plant</a>, below).'),
        "silmet_feed_text": (
            f'<strong>What the plant takes from Russia.</strong> Its owner called the supplier in 2021 “our long-time Russian supplier” and wrote in 2022 that it supplied most of the plant\'s rare-earth feed (above). '
            f'The public broadcaster names the Solikamsk Magnesium Plant (the dated record above) and wrote on 10 October 2026: “{escape(rosatom["quote"])}” '
            f'In Estonia\'s customs record every tonne of rare-earth compounds declared from Russia from January 2022 to {last_name} falls under one line, CN 2846 10 00, cerium compounds: '
            f'{t(years["2025"]["russia_t"])} tonnes of compounds in 2025, {pct(years["2025"]["russia_share"])} of the {t(years["2025"]["extra_eu_t"])} tonnes of rare-earth compounds that Estonia imported '
            f'from outside the EU that year. The record gives no rare-earth content and names no importer; the link to the plant rests on the owner\'s statements. {s("neo_efr_2021", "err_20261010", "comext")}.'),
        "silmet_law_text": (
            f'<strong>The law.</strong> Council Regulation (EU) No 833/2014 bans the import from Russia of the goods listed in its Annex {law["import_annex"]}: “{escape(law["article_3i"])}” '
            f'In the consolidated text of {day(law["consolidated_833"])} that annex lists no line of heading 2846 (rare-earth compounds) and none of heading 2805 (rare-earth metals); heading 2846 appears in the regulation '
            f'only in Annex {law["export_annex_with_2846"]}, the goods that may not be sold or exported to Russia (Article 3k). The amending regulation of 17 December 2026 adds no rare-earth line. '
            f'The supplier is not on the EU\'s asset-freeze list: no entity named for magnesium appears in Regulation (EU) No 269/2014 as consolidated on {day(law["consolidated_269"])} '
            f'or in the listings of 14 and 17 December 2026; the one Solikamsk company on that list, listed since 23 October 2025, is a different plant, ‘Solikamsk Plant Ural’. '
            f'The public broadcaster reported on 8 October 2026 that the supplier had been taken out of the proposed sanctions package at Estonia\'s request, and Estonia\'s representation in Brussels said that '
            f'“{escape(representation["quote"])}”. <strong>So EU law sets no end date and no wind-down period for this supply on {day(data["read_on"])}.</strong> '
            f'The dates on record are political and commercial: the pledge, reported by the press on 14 October 2026, that “{escape(pledge["quote"].rstrip("."))}”, and the foreign minister\'s target of early 2027 '
            f'(the table below). {s("reg833_cons", "reg2026_2846", "reg269_cons", "err_20261008")}.'),
        "silmet_statement_rows": statement_rows,
        "silmet_month_rows": "\n".join(month_rows),
        "silmet_month_caption": (
            f'Estonia, imports of rare-earth compounds (HS 2846) declared from Russia, tonnes of compounds as declared, by month. The last three columns give the year\'s total from Russia, '
            f'Estonia\'s imports of the same compounds from all origins outside the EU, and Russia\'s share of that weight. n.p.: not yet published. '
            f'Eurostat Comext, update of {day(f["comext_update"])}.'),
        "silmet_record_text": (
            f'Imports from Russia were {t(years["2022"]["russia_t"])} tonnes of compounds in 2022, {t(years["2023"]["russia_t"])} in 2023, {t(years["2024"]["russia_t"])} in 2024, '
            f'{t(years["2025"]["russia_t"])} in 2025 and {t(years[now]["russia_t"])} in January to {last_name}. Every month from January 2022 to September 2026 has a lot except June 2023. '
            f'The last lot recorded is that of September 2026, {tn(f["last_lot_t"])} tonnes, the smallest since January 2022. <strong>{last_name} has none, the first month without since June 2023.</strong> '
            f'{last_name} is the latest month published; November and December 2026 are not yet published, so the record cannot yet show whether the supply has ended. '
            f'In January to {last_name} Estonia imported {t(f["other_compounds_latest_t"])} tonnes of rare-earth compounds from other origins outside the EU, '
            f'{tn(f["other_compounds_latest"]["NO"])} from Norway, {tn(f["other_compounds_latest"]["BR"])} from Brazil and {tn(f["other_compounds_latest"]["CN"])} from China; customs do not name the importer, '
            f'and no source opened ties these lots to the plant. <a href="data/estonia_feed_monthly.csv">Monthly table</a>.'),
        "silmet_funding_text": (
            f'<strong>EU funding and a deadline.</strong> On 9 October 2026 Estonia\'s foreign ministry headed a release “European funding for Silmet must include a deadline to end its dependence on Russian raw materials”. '
            f'The Commission\'s decision of the same day that names Silmet 2.0 a strategic project sets no condition on the origin of the plant\'s feed; the word Russia does not appear in the decision or its annex. '
            f'The Innovation Fund grant of up to EUR {funding["innovation_fund_eur_m"]} million is for the owner\'s Estonian project as a whole, separation, metal and magnets. The owner wrote: '
            f'“{escape(funding["innovation_fund"]["quote"])}” The timetable provides for “{escape(funding["innovation_fund_signature"])}”, and “{escape(funding["terms_public"]["quote"])}” '
            f'No grant agreement or decision opened states a deadline for the Russian feed. {s("vm_20261009", "ec_c2026_8051", "neo_fund", "err_20261019")}.'),
        "narva_feed_text": (
            f'The plant at Narva casts alloy from rare-earth metal and sinters magnets (the plant register below). No commercial plant making rare-earth metal was identified in Estonia, so the metal is bought, and the owner does not name '
            f'who sells it. In July 2023 the owner wrote: “{escape(narva["construction_2023"]["quote"])}” Oxide is not metal, and the step between them is not done in Estonia today; the owner\'s Innovation Fund project '
            f'of October 2026 would add it. The table gives every link on record that names a seller, what the documents say it covers, and its status on {day(data["read_on"])}. {s("neo_build_2023")}.'),
        "narva_link_rows": "\n".join(link_rows),
        "narva_record_text": (
            f'<strong>The customs record.</strong> In January to {last_name} Estonia imported {tn(metal["WORLD"])} tonnes of rare-earth metal from all origins: {tn(metal["VN"])} declared from Viet Nam, '
            f'{pct(metal["VN"] / metal["WORLD"], 0)} of the total, all under CN 2805 30 10, intermixtures or interalloys of rare-earth metals, in {WORDS[len(vn)]} lots '
            f'({", ".join(f"{tn(value)} in {MONTH_NAMES[int(period[5:]) - 1]}" for period, value in vn)}); {tn(metal["TH"])} from Thailand under the line for praseodymium, neodymium and samarium; '
            f'{tn(metal["CN"])} from China under the line for gadolinium, terbium and dysprosium; {tn(metal["JP"])} from Japan. Customs do not name the importer or the seller; the only user of such metal in Estonia '
            f'identified in the sources opened is the plant at Narva. Under the ferro-alloy line CN 7202 99 80, where magnet alloy would be declared among many other ferro-alloys, Estonia imported from China '
            f'{tn(ferro["2024"]["t"])} tonnes in 2024, {tn(ferro["2025"]["t"])} in 2025 and {tn(ferro[now]["t"])} in January to {last_name}, worth EUR {ferro[now]["eur"] / 1e6:.2f} million; the line does not say what they are. '
            f'This is an observation, not an identification. <a href="data/estonia_feed_monthly.csv">Monthly table</a> · {s("comext")}.'),
        "narva_funding_text": (
            f'<strong>EU funding for Narva.</strong> The plant was built with a grant from Estonia under the EU\'s Just Transition Fund: the owner announced in November 2022 that it had been '
            f'“{escape(funding["jtf_2022"]["quote"])}”, and wrote in March 2026 that the grant covers {pct(funding["jtf_rate"], 0)} of eligible costs and that its terms '
            f'“{escape(funding["jtf_terms"]["quote"])}” (p. {funding["jtf_terms"]["page"]}). The Innovation Fund grant of October 2026 would fund an extension of the plant. No document opened, the grant decision itself '
            f'not among them, states a condition on the origin of the plant\'s feed. {s("neo_jtf_2022", "neo_aif", "neo_fund")}.'),
        "narva_verdict": (
            f'<strong>Ownership and control of Narva\'s feed: {narva["verdict"].lower()}.</strong> The plant belongs to Neo Performance Materials, listed in Toronto, which wrote in March 2026: '
            f'“{escape(narva["owner"]["quote"])}” (p. {narva["owner"]["page"]}). Its feed is another matter. No link on record covers metal or alloy, the input the plant melts. The links stated for Narva are for oxides and carbonates, '
            f'and the one binding among them covers dysprosium and terbium oxides from a plant still being built, with no delivery documented. The metal Estonia imports is declared mostly from Viet Nam, by sellers the record does not name, '
            f'and who owns them is not established. The owner has plants in China and does not state whether they supply Narva. A company at Ganzhou mentioned in this connection is not among the subsidiaries '
            f'or plants listed in the owner\'s annual information forms for 2024 and 2025. What would settle it: {escape(narva["settle_with"])}. {s("neo_aif")}.'),
    }
