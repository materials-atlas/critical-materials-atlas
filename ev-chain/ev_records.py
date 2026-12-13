"""Calculations of the EV study on the records in ev-chain/data. Imported by record_ev.py; no side effects.

Every function returns plain numbers. Nothing here downloads or writes.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
BEV, PHEV, HEV, BODIES = "87038010", "87036010", "87034010", "87071010"
DIESEL_HEV, DIESEL_PHEV = "87035000", "87037000"
LIGHT_BELOW_KG = 700          # member-month cells averaging less than this per unit: not cars
CAR_FROM_KG = 1200            # cells averaging at least this per unit: passenger cars
THRESHOLD_TESTS = ((600, 1400), (800, 1000))
WINDOWS = {
    "ip": ("2022-10", "2023-09", "October 2022 to September 2023 (the Commission's investigation period)"),
    "pre": ("2023-07", "2024-06", "July 2023 to June 2024 (the 12 months before the provisional duty)"),
    "post1": ("2024-11", "2025-10", "November 2024 to October 2025 (the first 12 months of the definitive duty)"),
    "post2": ("2025-10", "2026-09", "October 2025 to September 2026 (the latest 12 months)"),
}


MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December")


def month_name(month):
    """'2025-07' -> 'July 2025'."""
    year, number = month.split("-")
    return f"{MONTH_NAMES[int(number) - 1]} {year}"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def read_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def add(a, b):
    return [x + y for x, y in zip(a, b)]


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def months_between(months, first, last):
    return [i for i, m in enumerate(months) if first <= m <= last]


def period_index(months, period):
    if period in WINDOWS:
        first, last, _ = WINDOWS[period]
    elif period == "2026":
        first, last = "2026-01", "2026-09"
    else:
        first, last = f"{period}-01", f"{period}-12"
    return months_between(months, first, last)


def classify_cell(cell, light_below=LIGHT_BELOW_KG, car_from=CAR_FROM_KG):
    units, kg, _ = cell
    if units <= 0:
        return "no_units"
    mass = kg / units
    if mass < light_below:
        return "light"
    if mass >= car_from:
        return "car"
    return "mixed"


def member_cells(comext, code, partner, index):
    """Yield [units, kg, eur] cells of one month.

    CN and EXT: each member state's monthly cell for China or for all extra-EU origins.
    OTHER: on lines published by origin, each origin's EU-27 monthly cell (every origin but China),
    so that one origin's light vehicles are not pooled with another origin's cars; on other lines,
    each member state's extra-EU cell less its China cell.
    """
    if partner == "OTHER" and code in comext.get("origin_monthly", {}):
        for origin, series in comext["origin_monthly"][code].items():
            if origin == "CN":
                continue
            for i in index:
                cell = series[i]
                if cell and (cell[0] or cell[1] or cell[2]):
                    yield origin, i, cell
        return
    for member, series in comext["member_monthly"][code].items():
        for i in index:
            ext = series.get("EXT", [None] * len(comext["months"]))[i]
            cn = series.get("CN", [None] * len(comext["months"]))[i]
            if partner == "CN":
                cell = cn
            elif partner == "EXT":
                cell = ext
            else:
                if ext is None:
                    continue
                cell = sub(ext, cn) if cn else ext
            if cell and (cell[0] or cell[1] or cell[2]):
                yield member, i, cell


def split_by_mass(comext, code, partner, period, light_below=LIGHT_BELOW_KG, car_from=CAR_FROM_KG):
    """Units, kg and euros of a line in a period, split by the mean mass per unit of each member-month cell."""
    index = period_index(comext["months"], period)
    out = {k: [0, 0, 0] for k in ("light", "mixed", "car", "no_units")}
    for _, _, cell in member_cells(comext, code, partner, index):
        kind = classify_cell(cell, light_below, car_from)
        out[kind] = add(out[kind], cell)
    out["total"] = add(add(out["light"], out["mixed"]), add(out["car"], out["no_units"]))
    return out


def eu_total(comext, code, partner, period):
    """EU-27 published monthly total over a period ([units, kg, eur]); None when a month is missing."""
    total = [0, 0, 0]
    for i in period_index(comext["months"], period):
        cell = comext["eu_monthly"][code][partner][i]
        if cell is None:
            return None
        total = add(total, cell)
    return total


def monthly_series(comext, code, partner, kind=None):
    """Monthly units of one partner; with kind, only cells of that mass class."""
    out = []
    for i, _ in enumerate(comext["months"]):
        units = 0
        seen = False
        for _, _, cell in member_cells(comext, code, partner, [i]):
            seen = True
            if kind is None or classify_cell(cell) == kind:
                units += cell[0]
        out.append(units if seen else None)
    return out


def monthly_class_cells(comext, code, partner, kind):
    out = []
    for i, _ in enumerate(comext["months"]):
        total = [0, 0, 0]
        for _, _, cell in member_cells(comext, code, partner, [i]):
            if classify_cell(cell) == kind:
                total = add(total, cell)
        out.append(total)
    return out


def by_member(comext, code, partner, period, kind=None):
    index = period_index(comext["months"], period)
    out = {}
    for member, _, cell in member_cells(comext, code, partner, index):
        if kind is None or classify_cell(cell) == kind:
            out[member] = add(out.get(member, [0, 0, 0]), cell)
    return out


def registrations(regs, energy, geo, year):
    return regs["rows"].get(energy, {}).get(geo, {}).get(str(year))


def quota_china(evidence):
    return sum(row["units"] for row in evidence["safeguard_quota_china"]["quarters"])
