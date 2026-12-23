"""Magnets inside imported goods (Modelled): calculations of the revision of 16 December 2026.

Read by record_magnet.py. Everything is computed from tables in data/ written by fetch_comext_goods.py
(Eurostat Comext, units and declared mass by customs line, origin and member state) and from
data/goods_factors.json (magnet mass per unit or per tonne, each with its source). Nothing here downloads.

Three kinds of mass are kept apart throughout:
  line mass     declared net mass of a customs line (whole magnets and blanks, or whole goods)
  magnet mass   mass of rare-earth magnets (iron, boron and coating included)
  element mass  mass of rare-earth elements inside the magnets
"""

from __future__ import annotations

import json
from collections import defaultdict

from chain_data import DATA, num, table

ALL, CHINA, OTHER = "all outside the EU", "CN", "other"
MAGNET_LINE, OLD_MAGNET_LINE = "85051110", "85051100"
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
ELECTRIFIED = ("bev", "phev", "hev")


def load_factors():
    return json.loads((DATA / "goods_factors.json").read_text(encoding="utf-8"))


def period_label(period):
    """'2026-01 to 2026-10' as 'January to October 2026'; a year stays a year."""
    if " to " not in period:
        return period
    first, last = period.split(" to ")
    return f"{MONTH_NAMES[int(first[5:]) - 1]} to {MONTH_NAMES[int(last[5:]) - 1]} {last[:4]}"


def load_imports():
    """{good: {period: {cn8: {origin: {"units", "kg", "eur"}}}}} with empty cells as None."""
    cube = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
    for row in table("goods_imports.csv"):
        cube[row["good"]][row["period"]][row["cn8"]][row["origin"]] = {
            key: (float(row[key]) if row[key] != "" else None) for key in ("units", "kg", "eur")}
    return cube


def cleaned_units(origins, minimum):
    """Units of one car line by origin, after the rule for implausible counts.

    Where an origin's units average under `minimum` kg each (or have a mass and no count), the count is replaced
    by mass divided by the average mass of the other origins' units of the same line and period.
    """
    good_kg = good_units = 0.0
    for name, cell in origins.items():
        if name == ALL:
            continue
        units, kg = cell["units"] or 0.0, cell["kg"] or 0.0
        if units > 0 and kg / units >= minimum:
            good_kg, good_units = good_kg + kg, good_units + units
    average = good_kg / good_units if good_units else None
    out = {}
    for name, cell in origins.items():
        if name == ALL:
            continue
        units, kg = cell["units"] or 0.0, cell["kg"] or 0.0
        if kg > 0 and (units == 0 or kg / units < minimum) and average:
            units = kg / average
        out[name] = units
    return out


def line_average(origins, minimum):
    """Average mass per unit of one line over the origins whose own average is plausible."""
    kg = units = 0.0
    for name, cell in origins.items():
        if name != ALL and (cell["units"] or 0) > 0 and (cell["kg"] or 0) / cell["units"] >= minimum:
            kg, units = kg + cell["kg"], units + cell["units"]
    return kg / units if units else None


def month_cleaned_units(months, year_before, minimum, good, cn8, log, skip=()):
    """Units of one car line over the months of the latest year, checked month by month.

    `months` is {month: {origin: cell}}, `year_before` the same line by origin in the last full year. A month's
    count for an origin is replaced by its mass over a reference mass per unit when the units average under
    `minimum` kg each, or under half of the reference. The reference is that origin's own average of the year
    before, or the line's average of that year where the origin has none that is plausible.
    """
    fallback = line_average(year_before, minimum)
    total = china = 0.0
    for month, origins in sorted(months.items()):
        for name, cell in origins.items():
            if name == ALL or name in skip:
                continue
            units, kg = cell["units"] or 0.0, cell["kg"] or 0.0
            before = year_before.get(name)
            own = before["kg"] / before["units"] if before and (before["units"] or 0) > 0 and (before["kg"] or 0) / before["units"] >= minimum else None
            reference = own or fallback
            if kg > 0 and reference and (units == 0 or kg / units < minimum or kg / units < 0.5 * reference):
                used = kg / reference
                if abs(units - used) > 1000:
                    log.append({"good": good, "cn8": cn8, "month": month, "origin": name, "units_declared": units, "tonnes": kg / 1000,
                                "kg_per_unit_declared": kg / units if units else None, "units_used": used, "reference_kg_per_unit": reference})
                units = used
            total += units
            china += units if name == CHINA else 0.0
    return total, china


def series_by_mass(rows, kg_per_unit):
    """China's monthly units of one good, counted by mass. `kg_per_unit` maps a year to the mass per unit used for it."""
    return {month: rows[month]["kg_china"] / kg_per_unit[month[:4]] for month in sorted(rows)}


def china_cells(cells, minimum):
    """Member-state cells of one good and year for China: the mass per unit of the cells heavy enough to be that good, and what the others hold."""
    heavy_kg = heavy_units = light_kg = light_units = 0.0
    for cell in cells.values():
        if cell["units"] > 0 and cell["kg"] / cell["units"] >= minimum:
            heavy_kg, heavy_units = heavy_kg + cell["kg"], heavy_units + cell["units"]
        else:
            light_kg, light_units = light_kg + cell["kg"], light_units + cell["units"]
    return {"kg_per_unit": heavy_kg / heavy_units if heavy_units else None, "units": heavy_units + light_units, "light_units": light_units,
            "light_t": light_kg / 1000, "light_kg_per_unit": light_kg / light_units if light_units else None}


def counts(cube, good, period, clean=None, china_kg_per_unit=None):
    """Units and tonnes of one good in one period: all origins outside the EU, and China.

    With `clean`, counts of origins other than China follow the rule for implausible counts. With
    `china_kg_per_unit`, units declared from China are counted by mass: declared mass over that mass per unit.
    """
    out = {"units": 0.0, "units_china": 0.0, "t": 0.0, "t_china": 0.0, "eur": 0.0, "raw_units": 0.0, "has_units": False}
    for cn8, origins in cube[good].get(period, {}).items():
        total = origins.get(ALL)
        if not total:
            continue
        china = origins.get(CHINA, {"units": 0.0, "kg": 0.0, "eur": 0.0})
        out["t"] += (total["kg"] or 0.0) / 1000
        out["t_china"] += (china["kg"] or 0.0) / 1000
        out["eur"] += total["eur"] or 0.0
        if total["units"] is not None:
            out["has_units"] = True
            out["raw_units"] += total["units"]
            if clean and china_kg_per_unit:
                units = cleaned_units({name: cell for name, cell in origins.items() if name != CHINA}, clean)
                from_china = (china["kg"] or 0.0) / china_kg_per_unit
                out["units"] += sum(units.values()) + from_china
                out["units_china"] += from_china
            elif clean:
                units = cleaned_units(origins, clean)
                out["units"] += sum(units.values())
                out["units_china"] += units.get(CHINA, 0.0)
            else:
                out["units"] += total["units"]
                out["units_china"] += china["units"] or 0.0
    return out


def magnet_tonnes(spec, count, origin=""):
    """Magnet mass in tonnes for one factor: units x kg x share, or declared tonnes x tonnes per tonne."""
    suffix = "_china" if origin == "china" else ""
    if spec["basis"] == "units":
        return count["units" + suffix] * spec["kg"] * spec["share"] / 1000
    return count["t" + suffix] * spec["per_tonne"]


def variants(good):
    """The central factor and each alternative as a complete factor (an alternative changes what it names)."""
    central = {key: good.get(key) for key in ("basis", "kg", "share", "per_tonne")}
    out = [("central", central)]
    for alt in good.get("alts", []):
        changed = dict(central)
        changed.update({key: alt[key] for key in ("basis", "kg", "share", "per_tonne") if key in alt})
        if changed["basis"] == "units" and changed.get("share") is None:
            changed["share"] = 1.0
        out.append((alt["label"], changed))
    return out


def good_result(good, count):
    runs = [(label, magnet_tonnes(spec, count), magnet_tonnes(spec, count, "china")) for label, spec in variants(good)]
    central, china = runs[0][1], runs[0][2]
    return {
        "magnet_t": central, "magnet_china_t": china,
        "low": min(run[1] for run in runs), "high": max(run[1] for run in runs),
        "china_low": min(run[2] for run in runs), "china_high": max(run[2] for run in runs),
        "alternatives": [{"label": label, "magnet_t": value, "magnet_china_t": from_china} for label, value, from_china in runs[1:]],
        "units": count["units"], "units_china": count["units_china"], "raw_units": count["raw_units"], "has_units": count["has_units"],
        "import_t": count["t"], "import_china_t": count["t_china"], "import_eur": count["eur"],
        "china_share": (count["units_china"] / count["units"] if good["basis"] == "units" and count["units"]
                        else count["t_china"] / count["t"] if count["t"] else 0.0),
    }


def total_of(rows):
    """Sum of goods with the two ranges: one assumption changed, and every factor low or high together."""
    central = sum(row["magnet_t"] for row in rows)
    china = sum(row["magnet_china_t"] for row in rows)
    return {
        "central": central, "china": china,
        "one_low": central + min([row["low"] - row["magnet_t"] for row in rows] + [0.0]),
        "one_high": central + max([row["high"] - row["magnet_t"] for row in rows] + [0.0]),
        "all_low": sum(row["low"] for row in rows), "all_high": sum(row["high"] for row in rows),
        "china_one_low": china + min([row["china_low"] - row["magnet_china_t"] for row in rows] + [0.0]),
        "china_one_high": china + max([row["china_high"] - row["magnet_china_t"] for row in rows] + [0.0]),
    }


def evaluate(base):
    """`base` is the result of record_magnet.evaluate (the magnet line in the vintage filed on the page)."""
    factors = load_factors()
    meta = json.loads((DATA / "goods_meta.json").read_text(encoding="utf-8"))
    cube = load_imports()
    lines = table("goods_lines.csv")
    clean_keys, minimum = set(factors["car_cleaning"]["keys"]), factors["car_cleaning"]["min_kg_per_unit"]
    periods = sorted({period for good in cube.values() for period in good})
    years = [period for period in periods if " to " not in period]
    latest = next(period for period in periods if " to " in period)
    share = factors["rare_earth_share_of_ndfeb"]
    detail = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
    for row in table("goods_latest_months.csv"):
        detail[row["good"]][row["cn8"]][row["month"]][row["origin"]] = {key: (float(row[key]) if row[key] != "" else None) for key in ("units", "kg", "eur")}
    replaced = []
    cell_minimum = factors["car_cleaning"]["china_cell_min_kg"]
    car_cells = defaultdict(lambda: defaultdict(dict))
    for row in table("goods_cars_memberstates.csv"):
        if row["origin"] == "China":
            car_cells[row["good"]][row["period"]][row["importer"]] = {"units": num(row["units"]), "kg": num(row["kg"])}
    china_check, china_mass = {}, {}
    for key in clean_keys:
        china_check[key], china_mass[key] = {}, {}
        for year_ in years:
            check = china_cells(car_cells[key].get(year_, {}), cell_minimum)
            if check["kg_per_unit"] is None:        # no cell from China heavy enough: the mass per unit of all origins of that year
                lines_ = cube[key].get(year_, {})
                kg_ = sum((cell["kg"] or 0.0) for origins in lines_.values() for name, cell in origins.items() if name != ALL and (cell["units"] or 0) > 0 and (cell["kg"] or 0) / cell["units"] >= minimum)
                units_ = sum(cell["units"] for origins in lines_.values() for name, cell in origins.items() if name != ALL and (cell["units"] or 0) > 0 and (cell["kg"] or 0) / cell["units"] >= minimum)
                check["kg_per_unit"] = kg_ / units_
                check["fallback"] = True
            china_check[key][year_] = check
            china_mass[key][year_] = check["kg_per_unit"]
        china_mass[key][latest[:4]] = china_mass[key][years[-1]]

    # every line: the named origins and "other" add up to the published total from outside the EU
    for good, by_period in cube.items():
        for period, by_line in by_period.items():
            for cn8, origins in by_line.items():
                if ALL not in origins:
                    continue
                parts = sum((cell["kg"] or 0.0) for name, cell in origins.items() if name != ALL)
                if abs(parts - (origins[ALL]["kg"] or 0.0)) > 1000 + 0.001 * (origins[ALL]["kg"] or 0.0):
                    raise SystemExit(f"magnet study: origins of {cn8} in {period} no longer add up to the total from outside the EU")

    goods, by_key = {}, {good["key"]: good for good in factors["goods"]}
    for good in factors["goods"]:
        key = good["key"]
        if key not in cube:
            raise SystemExit(f"magnet study: no import data for {key}")
        rows = {}
        for period in periods:
            if key in clean_keys:
                count = counts(cube, key, period, minimum, china_mass[key][period[:4]])
                if period == latest:                            # provisional months of the other origins: checked one by one
                    units = [month_cleaned_units(detail[key][cn8], cube[key].get(years[-1], {}).get(cn8, {}), minimum, key, cn8, replaced, skip=(CHINA,))
                             for cn8 in cube[key][period] if cn8 in detail[key]]
                    count["units"] = sum(pair[0] for pair in units) + count["units_china"]
            else:
                count = counts(cube, key, period)
            if good["basis"] == "units" and not count["has_units"] and count["t"] > 0:
                raise SystemExit(f"magnet study: {key} has a factor per unit but customs publish no count in {period}")
            rows[period] = good_result(good, count)
        goods[key] = {"label": good["label"], "group": good["group"], "lines": good["lines"], "basis": good["basis"],
                      "first_year": min((period for period in years if rows[period]["import_t"] > 0), default=None), "by_period": rows}

    totals = {}
    for period in periods:
        g1 = [goods[key]["by_period"][period] for key in goods if goods[key]["group"] == 1]
        g2 = [goods[key]["by_period"][period] for key in goods if goods[key]["group"] == 2]
        totals[period] = {"group1": total_of(g1), "group2": total_of(g2), "all": total_of(g1 + g2)}
        electrified = [goods[key]["by_period"][period] for key in ELECTRIFIED]
        totals[period]["electrified_cars"] = {
            "units": sum(row["units"] for row in electrified), "units_china": sum(row["units_china"] for row in electrified),
            "magnet_t": sum(row["magnet_t"] for row in electrified), "magnet_china_t": sum(row["magnet_china_t"] for row in electrified),
            "magnet_china_low": sum(row["china_low"] for row in electrified), "magnet_china_high": sum(row["china_high"] for row in electrified)}

    # the magnet line itself, in the same update of the dataset as the goods
    declared = {}
    for period in periods:
        cell = cube["magnets"].get(period, {}).get(MAGNET_LINE, {})
        old = cube["magnets"].get(period, {}).get(OLD_MAGNET_LINE, {})
        if ALL in cell and (cell[ALL]["kg"] or 0) > 0:
            declared[period] = {"line": "CN 8505 11 10", "t": cell[ALL]["kg"] / 1000, "china_t": (cell.get(CHINA, {}).get("kg") or 0.0) / 1000}
        elif ALL in old:
            declared[period] = {"line": "CN 8505 11 00, all metal magnets", "t": old[ALL]["kg"] / 1000, "china_t": (old.get(CHINA, {}).get("kg") or 0.0) / 1000}

    # the wind scenario and the goods without a factor
    scenario = factors["scenario"]
    wind = {period: good_result(scenario, counts(cube, "wind", period)) for period in periods}
    walls = []
    for wall in factors["walls"]:
        row = {"keys": wall["keys"], "label": wall["label"], "lines": wall["lines"], "why": wall["why"], "tried": wall["tried"], "by_period": {}}
        for period in periods:
            parts = [counts(cube, key, period) for key in wall["keys"]]
            count = {field: sum(part[field] for part in parts) for field in ("units", "units_china", "t", "t_china", "eur", "raw_units")}
            item = {"import_t": count["t"], "import_china_t": count["t_china"], "units": count["units"], "has_units": all(part["has_units"] for part in parts)}
            if wall.get("illustration"):
                spec = {"basis": "mass", "share": 1.0, **wall["illustration"]}
                item["illustration_t"] = magnet_tonnes(spec, count)
                item["illustration_china_t"] = magnet_tonnes(spec, count, "china")
            row["by_period"][period] = item
        row["illustration_label"] = wall["illustration"]["label"] if wall.get("illustration") else None
        walls.append(row)

    # member states, 2025: where the goods were declared
    year = years[-1]
    state_rows = defaultdict(lambda: defaultdict(dict))
    for row in table("goods_memberstates.csv"):
        if row["period"] == year:
            state_rows[row["importer"]][row["good"]][row["origin"]] = {key: num(row[key]) for key in ("units", "kg")}
    states = {}
    for importer, by_good in state_rows.items():
        total = china = 0.0
        for key, good in by_key.items():
            if key not in by_good or ALL not in by_good[key]:
                continue
            eu = goods[key]["by_period"][year]
            average = eu["import_t"] * 1000 / eu["units"] if eu["units"] else None
            count = {}
            everything, china_cell = by_good[key].get(ALL, {"units": 0.0, "kg": 0.0}), by_good[key].get("China", {"units": 0.0, "kg": 0.0})
            if key in clean_keys:                               # China by mass; the other origins by the rule for implausible counts
                from_china = china_cell["kg"] / china_mass[key][year]
                rest_units, rest_kg = everything["units"] - china_cell["units"], everything["kg"] - china_cell["kg"]
                if average and rest_kg > 0 and (rest_units <= 0 or rest_kg / rest_units < minimum):
                    rest_units = rest_kg / average
                count = {"units": from_china + max(rest_units, 0.0), "units_china": from_china}
            else:
                count = {"units": everything["units"], "units_china": china_cell["units"]}
            count["t"], count["t_china"] = everything["kg"] / 1000, china_cell["kg"] / 1000
            total += magnet_tonnes(good, count)
            china += magnet_tonnes(good, count, "china")
        states[importer] = {"magnet_t": total, "magnet_china_t": china}

    # month by month, for the goods whose series is kept
    monthly = defaultdict(dict)
    for row in table("goods_monthly.csv"):
        monthly[row["good"]][row["month"]] = {key: num(row[key]) for key in ("units", "units_china", "kg", "kg_china")}
    months = sorted(monthly["bev"])
    cleaned = {key: series_by_mass(monthly[key], china_mass[key]) for key in ELECTRIFIED}
    anomalies = []
    for key in clean_keys:                                    # months in which the declared count from China cannot be cars
        for cn8, by_month in detail[key].items():
            for month, origins in by_month.items():
                cell = origins.get(CHINA)
                if cell and (cell["units"] or 0) > 10000 and (cell["kg"] or 0) / cell["units"] < 0.5 * china_mass[key][month[:4]]:
                    anomalies.append({"good": key, "cn8": cn8, "month": month, "units_declared": cell["units"], "tonnes": cell["kg"] / 1000,
                                      "kg_per_unit_declared": cell["kg"] / cell["units"], "units_by_mass": cell["kg"] / china_mass[key][month[:4]]})
    car_series = []
    for month in months:
        tonnes = sum(cleaned[key].get(month, 0.0) * by_key[key]["kg"] * by_key[key]["share"] / 1000 for key in ELECTRIFIED)
        units = sum(cleaned[key].get(month, 0.0) for key in ELECTRIFIED)
        car_series.append({"month": month, "units_china": units, "magnet_china_t": tonnes})

    result = {
        "updated": meta["updated"][-1][:10] if meta.get("updated") else None, "last_month": meta["last_month"],
        "periods": periods, "years": years, "latest": latest, "latest_label": period_label(latest), "reference_year": year,
        "goods": goods, "totals": totals, "declared_same_update": declared, "wind_scenario": wind, "walls": walls,
        "member_states": states, "car_series": car_series,
        "replaced_counts_latest_months": sorted(replaced, key=lambda item: -abs(item["units_declared"] - item["units_used"])),
        "china_car_cells": china_check, "china_unit_anomalies_latest_months": sorted(anomalies, key=lambda item: -item["units_declared"]),
        "rare_earth_share": share, "lines": len(lines), "lines_with_unit_count": sum(1 for row in lines if row["unit_count_published"] == "yes"),
        # the customs lines of the goods that carry a factor, and those of them with import mass in at least one period
        "lines_of_goods": sum(1 for row in lines if row["good"] in goods),
        "lines_of_goods_with_data": sum(1 for row in lines if row["good"] in goods and any(
            (origins.get(ALL, {}).get("kg") or 0) > 0 for by_line in cube[row["good"]].values() for cn8, origins in by_line.items() if cn8 == row["cn8"])),
    }

    # ---- derived comparisons used in the text
    ref = totals[year]
    filed_total, filed_china = base["imports_t"][year]["total_t"], base["imports_t"][year]["china_t"]
    same_total, same_china = declared[year]["t"], declared[year]["china_t"]     # the magnet line in the update the goods come from
    order = sorted(goods, key=lambda key: -goods[key]["by_period"][year]["magnet_t"])
    order_china = sorted(goods, key=lambda key: -goods[key]["by_period"][year]["magnet_china_t"])
    result["comparison"] = {
        "year": year, "declared_t": filed_total, "declared_china_t": filed_china,
        "declared_t_new_update": declared[year]["t"], "declared_china_t_new_update": declared[year]["china_t"],
        "inside_over_declared": ref["all"]["central"] / filed_total,
        "inside_over_declared_range": [ref["all"]["one_low"] / filed_total, ref["all"]["one_high"] / filed_total],
        "group1_over_declared": ref["group1"]["central"] / filed_total,
        "china_share_inside": ref["all"]["china"] / ref["all"]["central"],
        "china_share_group1": ref["group1"]["china"] / ref["group1"]["central"],
        "china_share_declared": filed_china / filed_total,
        "china_inside_share_of_china_total": ref["all"]["china"] / (ref["all"]["china"] + filed_china),
        "china_inside_share_of_china_total_range": [ref["all"]["china_one_low"] / (ref["all"]["china_one_low"] + filed_china),
                                                    ref["all"]["china_one_high"] / (ref["all"]["china_one_high"] + filed_china)],
        # the same comparisons on the magnet line of the goods' own update, used where the two stand side by side
        "same_update": {
            "declared_t": same_total, "declared_china_t": same_china,
            "inside_over_declared": ref["all"]["central"] / same_total,
            "group1_over_declared": ref["group1"]["central"] / same_total,
            "china_group1_inside_share_of_china_total": ref["group1"]["china"] / (ref["group1"]["china"] + same_china),
            "china_inside_share_of_china_total": ref["all"]["china"] / (ref["all"]["china"] + same_china),
            "china_inside_share_of_china_total_range": [ref["all"]["china_one_low"] / (ref["all"]["china_one_low"] + same_china),
                                                        ref["all"]["china_one_high"] / (ref["all"]["china_one_high"] + same_china)],
        },
        "order": order, "order_china": order_china,
        "rare_earth_t": ref["all"]["central"] * share["central"],
        "rare_earth_range_t": [ref["all"]["one_low"] * share["central"], ref["all"]["one_high"] * share["central"]],
        "rare_earth_china_t": ref["all"]["china"] * share["central"],
    }
    wall_t = sum(wall["by_period"][year]["import_t"] for wall in walls)
    wall_china_t = sum(wall["by_period"][year]["import_china_t"] for wall in walls)
    motor_walls = [wall for wall in walls if any(key.startswith("motor") or key == "generator" for key in wall["keys"])]
    result["wall_total"] = {"import_t": wall_t, "import_china_t": wall_china_t, "per_1pct_t": wall_t / 100, "per_1pct_china_t": wall_china_t / 100,
                            "groups": len(walls), "motors_and_parts_groups": len(motor_walls),
                            "motors_and_parts_t": sum(wall["by_period"][year]["import_t"] for wall in motor_walls)}

    # ---- checks: each guards a sentence of the page
    first, cars = years[0], {period: totals[period]["electrified_cars"] for period in periods}
    comparison = result["comparison"]
    checks = (
        (abs(declared[year]["t"] - filed_total) / filed_total < 0.002, "the magnet line of the new Comext update differs from the filed series by more than 0.2% in the reference year"),
        (0 < ref["group1"]["central"] < ref["all"]["central"], "the two groups of goods no longer add up as described"),
        (ref["all"]["one_low"] < ref["all"]["central"] < ref["all"]["one_high"] and ref["all"]["all_low"] <= ref["all"]["one_low"] and ref["all"]["one_high"] <= ref["all"]["all_high"],
         "the ranges of the modelled mass inside goods are no longer nested"),
        (comparison["china_share_inside"] < comparison["china_share_declared"], "China's share inside goods is no longer below its share of declared magnets"),
        (cars[years[-1]]["units_china"] > cars[first]["units_china"] * 3, "electrified cars declared from China are no longer several times their 2019 count"),
        (wall_t > 1e6, "the goods without a factor are no longer more than a million tonnes"),
        (len(motor_walls) == 2 and result["wall_total"]["motors_and_parts_t"] > wall_t / 2,
         "motors and motor parts are no longer two groups holding more than half of the goods without a factor"),
        (all(round(100 * comparison[key]) == round(100 * comparison["same_update"][key]) for key in ("inside_over_declared", "group1_over_declared", "china_inside_share_of_china_total")),
         "a share of the declared magnet line no longer rounds to the same per cent on the two updates of the dataset"),
        (all(goods[key]["by_period"][year]["magnet_t"] > 0 for key in goods), "a good with a factor has no modelled mass in the reference year"),
        (meta["last_month"] == latest.split(" to ")[1], "the latest months of the goods table do not end with the dataset's last month"),
    )
    for ok, message in checks:
        if not ok:
            raise SystemExit("magnet page text no longer matches the data: " + message)
    return result
