"""Download EU-27 imports of goods that can carry rare-earth magnets (Eurostat Comext, dataset DS-045409).

Uses the network, so the site build never calls it. No key or account is needed.
Usage, from the repository root:

    python magnet-chain/fetch_comext_goods.py [--raw FOLDER] [--only KEY[,KEY...]]

`--raw FOLDER` keeps each response as received (outside this repository) and reuses it on a second run.
The script writes four small tables to `magnet-chain/data/`:

    goods_lines.csv          one row per customs line: good, CN8 code, Eurostat's description, unit published or not
    goods_imports.csv        EU-27 imports from outside the EU by line, period and declared origin
                             (years 2019 to 2025 and the months of 2026 summed); the eight largest origins of
                             each line and period are named, the rest are one row "other"
    goods_monthly.csv        for the goods in MONTHLY_KEYS, by month from January 2019: all origins outside the EU, and China
    goods_memberstates.csv   by good and member state of declaration, 2024 and 2025: all origins outside the EU, and China
    goods_latest_months.csv  for the four groups of cars, the months of the latest year by line and declared origin
                             (provisional monthly unit counts are checked month by month by the builder)
    goods_cars_memberstates.csv  for the four groups of cars, each member state's cell for China and for all origins
                             outside the EU, 2019 to 2025 (cells too light to be cars are set aside by the builder)

Columns: `units` is the supplementary quantity where the line has one (number of items), `kg` is declared
net mass, `eur` is customs value. A missing cell stays empty; it is never written as zero.
"""

from __future__ import annotations

import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
INDICATORS = ("QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY", "VALUE_IN_EUROS")
EU = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
EXTRA_EU = "EXT_EU27_2020"
INTRA_SPECIAL = {"QR", "QV", "QY"}
YEARS = tuple(str(year) for year in range(2019, 2026))
LAST_YEAR = 2026
MONTHS_LAST = tuple(f"{LAST_YEAR}-{month:02d}" for month in range(1, 13))
MONTHS_ALL = tuple(f"{year}-{month:02d}" for year in range(2019, LAST_YEAR + 1) for month in range(1, 13))
TOP = 8
# goods for which the month-by-month series from January 2019 is also kept (the request is slow)
MONTHLY_KEYS = ("magnets", "bev", "phev", "hev", "ebike", "two_wheel", "aircon", "tools")
# goods whose months of the latest year are also kept by line and origin
MONTH_DETAIL_KEYS = ("bev", "phev", "hev", "ice")

# good key -> (label, customs lines). Eight-digit codes are CN8 lines; six-digit codes are HS6 headings used
# where only mass is needed. Lines replaced during the period are listed with the line that came before.
GOODS = {
    # the magnets themselves, in the same update of the dataset, for the comparison with goods;
    # 8505 11 00 was the single line for all metal magnets until the end of 2022
    "magnets": ("Rare-earth magnets declared as magnets", ["85051110", "85051100"]),
    "bev": ("Battery-electric cars", ["87038010", "87038090"]),
    "phev": ("Plug-in hybrid cars", ["87036010", "87036090", "87037000"]),
    "hev": ("Hybrid cars, not plug-in", ["87034010", "87034090", "87035000"]),
    "ice": ("Cars with a combustion engine only", [
        "87032110", "87032190", "87032210", "87032290", "87032311", "87032319", "87032390", "87032410", "87032490",
        "87033110", "87033190", "87033211", "87033219", "87033290", "87033311", "87033319", "87033390"]),
    "ebus": ("Battery-electric buses", ["87024000"]),
    "etruck": ("Battery-electric goods vehicles", ["87046000"]),
    "ebike": ("Pedal-assist electric bicycles", ["87116010"]),
    "two_wheel": ("Other electric two-wheelers", ["87116090"]),
    "traction": ("AC traction motors over 75 kW", ["85015350"]),
    "wind": ("Wind generating sets", ["85023100"]),
    "hdd": ("Hard disk drives", ["84717050"]),
    "laptop": ("Portable computers", ["84713000"]),
    "desktop": ("Desktop computers", ["84714100", "84714900"]),
    "phone": ("Smartphones", ["85171300", "85171200"]),
    "speaker": ("Loudspeakers", ["85182100", "85182200", "85182900"]),
    "headphone": ("Headphones and earphones", ["85183000"]),
    "fridge": ("Household refrigerators", ["84181020", "84181080", "84182110", "84182151", "84182159", "84182191", "84182199"]),
    "washer": ("Household washing machines", ["84501111", "84501119", "84501190"]),
    "dryer": ("Household tumble dryers", ["84512100"]),
    "dishwasher": ("Household dishwashers", ["84221100"]),
    "vacuum": ("Vacuum cleaners", ["85081100", "85081900", "85086000"]),
    "aircon": ("Room air conditioners", ["84151010", "84151090"]),
    "aircon_other": ("Other air-conditioning machines", ["84158100", "84158200", "84158300"]),
    "heatpump": ("Heat pumps", ["84186100"]),
    "compressor": ("Refrigeration compressors", ["84143020", "84143081", "84143089"]),
    "tools": ("Electric hand tools", [
        "84672110", "84672191", "84672199", "84672210", "84672230", "84672290", "84672920", "84672951",
        "84672953", "84672959", "84672970", "84672980", "84672985"]),
    "robot": ("Industrial robots", ["84795000"]),
    "drone": ("Drones", ["88062110", "88062190", "88062210", "88062290", "88062300", "88062400", "88062900"]),
    "lift": ("Electric lifts", ["84281020"]),
    # household fans carry the factor of a compilation for household fans; the other fan lines (fans for IT equipment,
    # axial, centrifugal and other fans) have no factor and are kept apart (split on 23 December 2026)
    "fan": ("Household fans", ["84145100"]),
    "fan_other": ("Fans other than household fans", ["84145915", "84145925", "84145935", "84145995"]),
    "circulator": ("Glandless circulation pumps", ["84137030"]),
    "motor_dc_small": ("DC motors up to 37.5 W", ["85011099"]),
    "motor_other_small": ("Other motors up to 37.5 W", ["85011010", "85011091", "85011093"]),
    "motor_universal": ("Universal motors over 37.5 W", ["85012000"]),
    "motor_dc_750w": ("DC motors 37.5 W to 750 W", ["85013100"]),
    "motor_dc_75kw": ("DC motors 750 W to 75 kW", ["85013200"]),
    "motor_dc_large": ("DC motors over 75 kW", ["85013300", "85013400"]),
    "motor_ac_single": ("AC single-phase motors", ["85014020", "85014080"]),
    "motor_ac_750w": ("AC multi-phase motors up to 750 W", ["85015100"]),
    "motor_ac_75kw": ("AC multi-phase motors 750 W to 75 kW", ["85015220", "85015230", "85015290"]),
    "motor_ac_large": ("AC multi-phase motors over 75 kW, except traction", ["85015381", "85015394", "85015399"]),
    "generator": ("AC generators", ["85016120", "85016180", "85016200", "85016300", "85016400"]),
    "motor_parts": ("Parts of motors and generators", ["850300"]),
}


def fetch(name, raw, **params):
    """One request. With `raw`, the response is kept as received and reused."""
    query = urlencode({"format": "JSON", "lang": "EN", **params}, doseq=True)
    url = f"{API}?{query}"
    target = raw / f"{name}.json" if raw else None
    if target and target.exists():
        return json.loads(target.read_bytes())
    for attempt in range(8):
        try:
            with urlopen(url, timeout=240) as response:
                body = response.read()
            break
        except Exception as error:      # report and retry; a failed request never becomes data
            print("  retry", name, repr(error)[:100], flush=True)
            time.sleep(3 + 5 * attempt)
    else:
        print("  FAILED", name, flush=True)
        return None
    if target:
        target.write_bytes(body)
        (raw / f"{name}.url.txt").write_text(url + "\n", encoding="utf-8")
    time.sleep(0.5)
    return json.loads(body)


def fetch_states(key, raw, common):
    """Imports by member state: one request, or three smaller ones where the single request was not saved."""
    single = raw / f"{key}_memberstates.json" if raw else None
    if single and single.exists():
        return [json.loads(single.read_bytes())]
    parts = []
    for start in range(0, len(EU), 9):
        part = fetch(f"{key}_memberstates_{start // 9 + 1}", raw, freq="A", reporter=EU[start:start + 9], time=("2024", "2025"),
                     partner=["CN", EXTRA_EU], **common)
        if part is None:
            return None
        parts.append(part)
    return parts


def cells(dataset):
    """Yield (coordinates, value) for every published observation."""
    if not dataset or not dataset.get("value"):
        return
    ids, sizes = dataset["id"], dataset["size"]
    labels = [{i: c for c, i in dataset["dimension"][d]["category"]["index"].items()} for d in ids]
    for position, value in dataset["value"].items():
        index, coords = int(position), []
        for size, lab in reversed(list(zip(sizes, labels))):
            index, offset = divmod(index, size)
            coords.append(lab[offset])
        yield dict(zip(ids, reversed(coords))), value


def pivot(dataset, keys):
    """{key tuple: {"kg":..., "units":..., "eur":...}} with only the cells that were published."""
    out = defaultdict(dict)
    for c, value in cells(dataset):
        field = {"QUANTITY_IN_100KG": "kg", "SUPPLEMENTARY_QUANTITY": "units", "VALUE_IN_EUROS": "eur"}[c["indicators"]]
        out[tuple(c[k] for k in keys)][field] = round(float(value) * 100) if field == "kg" else int(round(float(value)))
    return out


def text(value):
    return "" if value is None else str(value)


def main(argv):
    raw = Path(argv[argv.index("--raw") + 1]) if "--raw" in argv else None
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    if raw:
        raw.mkdir(parents=True, exist_ok=True)
    lines, imports, monthly, states, detail, car_states, updated, last_months = [], [], [], [], [], [], set(), set()
    for key, (label, codes) in GOODS.items():
        if only and key not in only:
            continue
        common = dict(flow="1", product=codes, indicators=INDICATORS)
        annual = fetch(f"{key}_annual", raw, freq="A", reporter="EU27_2020", time=YEARS, **common)
        latest = fetch(f"{key}_months{LAST_YEAR}", raw, freq="M", reporter="EU27_2020", time=MONTHS_LAST, **common)
        series = fetch(f"{key}_monthly_cn_extra", raw, freq="M", reporter="EU27_2020", time=MONTHS_ALL,
                       partner=["CN", EXTRA_EU], **common) if key in MONTHLY_KEYS else {"value": {}, "dimension": {"product": {"category": {}}}}
        by_state = fetch_states(key, raw, common)
        if None in (annual, latest, series, by_state):
            print("INCOMPLETE", key, flush=True)
            continue
        for d in [annual, latest, series] + by_state:
            updated.add(d.get("updated"))
        names = {}
        for d in (annual, latest, series):
            names.update(d["dimension"]["product"]["category"].get("label", {}))
        # by line, period and origin; the months of the latest year are summed
        cube = defaultdict(lambda: defaultdict(dict))
        for (product, period, partner), row in pivot(annual, ("product", "time", "partner")).items():
            cube[product, period][partner] = row
        months_seen = sorted({period for (_, period, partner) in pivot(latest, ("product", "time", "partner")) if partner == EXTRA_EU})
        last_months.update(months_seen[-1:])
        ytd = f"{months_seen[0]} to {months_seen[-1]}" if months_seen else ""
        for (product, period, partner), row in sorted(pivot(latest, ("product", "time", "partner")).items()):
            if product not in codes:
                continue
            if key in MONTH_DETAIL_KEYS and row.get("kg") and (partner == EXTRA_EU or (len(partner) == 2 and partner not in EU and partner not in INTRA_SPECIAL)):
                detail.append([key, product, period, "all outside the EU" if partner == EXTRA_EU else partner, text(row.get("units")), text(row.get("kg")), text(row.get("eur"))])
            cell = cube[product, ytd].setdefault(partner, {})
            for field, value in row.items():
                cell[field] = cell.get(field, 0) + value
        for code in codes:
            periods = sorted(period for (product, period) in cube if product == code)
            has_units = any("units" in cube[code, period].get(EXTRA_EU, {}) for period in periods)
            lines.append([key, label, code, names.get(code, ""), "yes" if has_units else "no", periods[0] if periods else "", periods[-1] if periods else ""])
            for period in periods:
                partners = cube[code, period]
                total = partners.get(EXTRA_EU)
                if not total:
                    continue
                named = {p: r for p, r in partners.items() if len(p) == 2 and p not in EU and p not in INTRA_SPECIAL}
                rank = sorted(named, key=lambda p: -(named[p].get("units", 0) if has_units else named[p].get("kg", 0)))
                keep = rank[:TOP] if "CN" in rank[:TOP] or "CN" not in named else rank[:TOP - 1] + ["CN"]
                imports.append([key, code, period, "all outside the EU", text(total.get("units")), text(total.get("kg")), text(total.get("eur"))])
                rest = {"units": 0, "kg": 0, "eur": 0}
                for partner in rank:
                    row = named[partner]
                    if partner in keep:
                        imports.append([key, code, period, partner, text(row.get("units")), text(row.get("kg")), text(row.get("eur"))])
                    else:
                        for field in rest:
                            rest[field] += row.get(field, 0)
                imports.append([key, code, period, "other", text(rest["units"]) if has_units else "", text(rest["kg"]), text(rest["eur"])])
        # monthly, summed over the lines of the good
        month_sum = defaultdict(lambda: defaultdict(lambda: {"units": 0, "kg": 0, "eur": 0, "n": 0}))
        for (product, period, partner), row in pivot(series, ("product", "time", "partner")).items():
            if product not in codes:
                continue
            cell = month_sum[period][partner]
            cell["n"] += 1
            for field, value in row.items():
                cell[field] += value
        for period in sorted(month_sum):
            a, c = month_sum[period].get(EXTRA_EU), month_sum[period].get("CN", {"units": 0, "kg": 0, "eur": 0})
            if a:
                monthly.append([key, period, a["units"], c["units"], a["kg"], c["kg"], a["eur"], c["eur"]])
        # member states, summed over the lines of the good
        state_sum = defaultdict(lambda: {"units": 0, "kg": 0, "eur": 0})
        for part in by_state:
            for (reporter, period, partner, product), row in pivot(part, ("reporter", "time", "partner", "product")).items():
                if product not in codes:
                    continue
                cell = state_sum[reporter, period, partner]
                for field, value in row.items():
                    cell[field] += value
        for (reporter, period, partner), row in sorted(state_sum.items()):
            states.append([key, reporter, period, "China" if partner == "CN" else "all outside the EU", row["units"], row["kg"], row["eur"]])
        if key in MONTH_DETAIL_KEYS:
            cells_by_state = defaultdict(lambda: {"units": 0, "kg": 0, "eur": 0})
            for start in range(0, len(EU), 9):
                part = fetch(f"{key}_memberstates_years_{start // 9 + 1}", raw, freq="A", reporter=EU[start:start + 9], time=YEARS,
                             partner=["CN", EXTRA_EU], **common)
                if part is None:
                    raise SystemExit(f"member-state cells of {key} could not be fetched")
                for (reporter, period, partner, product), row in pivot(part, ("reporter", "time", "partner", "product")).items():
                    if product in codes:
                        cell = cells_by_state[reporter, period, partner]
                        for field, value in row.items():
                            cell[field] += value
            for (reporter, period, partner), row in sorted(cells_by_state.items()):
                car_states.append([key, reporter, period, "China" if partner == "CN" else "all outside the EU", row["units"], row["kg"], row["eur"]])
        print(key, "lines", len(codes), "latest months", ytd, flush=True)

    def write(name, header, rows):
        with open(DATA / name, "w", newline="", encoding="utf-8") as handle:
            w = csv.writer(handle, lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)
        print("Wrote", name, len(rows), "rows", flush=True)

    if only:
        print("Partial run (--only): tables not written.")
        return
    write("goods_lines.csv", ["good", "label", "cn8", "eurostat_description", "unit_count_published", "first_period", "last_period"], lines)
    write("goods_imports.csv", ["good", "cn8", "period", "origin", "units", "kg", "eur"], imports)
    write("goods_monthly.csv", ["good", "month", "units", "units_china", "kg", "kg_china", "eur", "eur_china"], monthly)
    write("goods_memberstates.csv", ["good", "importer", "period", "origin", "units", "kg", "eur"], states)
    write("goods_latest_months.csv", ["good", "cn8", "month", "origin", "units", "kg", "eur"], detail)
    write("goods_cars_memberstates.csv", ["good", "importer", "period", "origin", "units", "kg", "eur"], car_states)
    (DATA / "goods_meta.json").write_text(json.dumps({
        "dataset": "Eurostat Comext DS-045409", "updated": sorted(u for u in updated if u),
        "last_month": max(last_months) if last_months else None, "reporter": "EU27_2020 and the 27 member states",
        "flow": "1 (imports)", "script": "fetch_comext_goods.py"}, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
