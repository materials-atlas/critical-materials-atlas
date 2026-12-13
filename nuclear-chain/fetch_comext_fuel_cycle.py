"""Refresh the fuel-cycle customs tables of the nuclear study from Eurostat Comext (DS-045409).

Downloads from Eurostat, so the site build never calls it. No key or account is needed.
Usage, from the repository root:

    python nuclear-chain/fetch_comext_fuel_cycle.py [--from-dir DIRECTORY] [--save-dir DIRECTORY]

`--from-dir` reads responses saved earlier by `--save-dir` (file names `<code>_<A|M>_<flow>.json`)
instead of downloading them again. Raw responses are never written into the repository.

It writes `data/comext_fuel_cycle.json`: for six CN8 lines, annual imports 2019 to 2025 and exports,
by declared origin, by importing member state and, for Russian origin and for fuel elements, by both;
and monthly imports from January 2022 by importing member state for Russian origin. Net mass in
kilograms, value in euros, and the line's supplementary quantity (kilograms of uranium for natural
uranium, grams of fissile isotopes for enriched uranium and fuel elements).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

OUT = Path(__file__).with_name("data") / "comext_fuel_cycle.json"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
EU = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
CODES = {
    "26121090": "Uranium ores and concentrates (other than ores and pitchblende above 5% uranium)",
    "28441030": "Natural uranium, worked",
    "28441090": "Compounds of natural uranium; alloys, dispersions, ceramic products and mixtures (excl. ferro-uranium)",
    "28442035": "Uranium enriched in U 235 and its compounds; alloys, dispersions, ceramic products and mixtures (excl. ferro-uranium)",
    "28443019": "Uranium depleted in U 235; alloys, dispersions, ceramic products and mixtures (excl. cermets)",
    "84013000": "Fuel elements (cartridges), non-irradiated, in casing with handling fixtures, for nuclear reactors",
}
INDICATORS = {"QUANTITY_IN_100KG": "kg", "VALUE_IN_EUROS": "eur", "SUPPLEMENTARY_QUANTITY": "su"}
YEARS = [str(year) for year in range(2019, 2026)]
MONTHS = [f"{y}-{m:02d}" for y in range(2022, 2027) for m in range(1, 13) if (y, m) <= (2026, 9)]
EXTRA, INTRA = "EXT_EU27_2020", "INT_EU27_2020"
VVER_IMPORTERS = ("BG", "CZ", "FI", "HU", "SK")


def query(code, freq, flow):
    if freq == "A":
        periods = [str(year) for year in range(2015, 2026)]
    else:
        periods = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13) if (y, m) <= (2026, 9)]
    return f"{API}?" + urlencode({"format": "JSON", "lang": "EN", "freq": freq, "reporter": EU + ["EU27_2020"],
                                  "flow": flow, "product": code, "indicators": list(INDICATORS),
                                  "time": periods}, doseq=True)


def response(code, freq, flow, from_dir, save_dir):
    name = f"{code}_{freq}_{flow}.json"
    if from_dir:
        return json.loads((Path(from_dir) / name).read_bytes())
    with urlopen(query(code, freq, flow), timeout=180) as handle:
        raw = handle.read()
    if save_dir:
        Path(save_dir).mkdir(parents=True, exist_ok=True)
        (Path(save_dir) / name).write_bytes(raw)
    return json.loads(raw)


def cells(dataset):
    """Published cells keyed by (importer, counterpart, period) -> {kg, eur, su}. Flagged cells are refused."""
    if dataset.get("status"):
        raise SystemExit("Eurostat flags some observations; read them before using the tables")
    sizes = dataset["size"]
    dims = [{i: c for c, i in dataset["dimension"][d]["category"]["index"].items()} for d in dataset["id"]]
    out = {}
    for position, value in dataset["value"].items():
        index = int(position)
        coords = []
        for size, labels in reversed(list(zip(sizes, dims))):
            index, offset = divmod(index, size)
            coords.append(labels[offset])
        row = dict(zip(dataset["id"], reversed(coords)))
        unit = INDICATORS[row["indicators"]]
        key = (row["reporter"], row["partner"], row["time"])
        out.setdefault(key, {"kg": 0, "eur": 0, "su": None})
        out[key][unit] = round(value * 100) if unit == "kg" else value
    return out, dataset["updated"]


def named(code):
    return len(code) == 2 and code not in EU and code not in {"QR", "QV", "QY", "QW", "QS", "QX", "QZ"}


def series(table, importer, counterpart, periods):
    return {p: table[importer, counterpart, p] for p in periods if (importer, counterpart, p) in table}


def build(from_dir=None, save_dir=None):
    result = {"dataset": "Eurostat Comext DS-045409, EU trade since 1988 by HS2-4-6 and CN8",
              "api": API, "units": {"kg": "net mass in kilograms (published in 100 kg)",
                                    "eur": "statistical value in euros",
                                    "su": "supplementary quantity of the line: kilograms of uranium (2844 10), "
                                          "grams of fissile isotopes (2844 20 and 8401 30); none for 2612 10 and 2844 30"},
              "definitions": {"origin": "country of origin declared for imports from outside the EU",
                              "importer": "member state whose statistics record the import",
                              "extra_eu": "imports from outside the EU (EXT_EU27_2020)"},
              "years": YEARS, "months": MONTHS, "codes": {}}
    updated = set()
    for code, label in CODES.items():
        imports, u1 = cells(response(code, "A", "1", from_dir, save_dir))
        exports, u2 = cells(response(code, "A", "2", from_dir, save_dir))
        monthly, u3 = cells(response(code, "M", "1", from_dir, save_dir))
        updated |= {u1, u2, u3}
        origins = sorted({c for (r, c, p) in imports if r == "EU27_2020" and named(c) and p in YEARS})
        destinations = sorted({c for (r, c, p) in exports if r == "EU27_2020" and named(c) and p in YEARS})
        entry = {
            "label": label,
            "extra_eu": series(imports, "EU27_2020", EXTRA, YEARS),
            "unnamed_origin": series(imports, "EU27_2020", "QW", YEARS),
            "by_origin": {c: series(imports, "EU27_2020", c, YEARS) for c in origins},
            "by_importer": {m: series(imports, m, EXTRA, YEARS) for m in EU if series(imports, m, EXTRA, YEARS)},
            "by_importer_and_origin": {
                m: {c: series(imports, m, c, YEARS) for c in origins if series(imports, m, c, YEARS)}
                for m in EU if series(imports, m, EXTRA, YEARS)},
            "exports_extra_eu": series(exports, "EU27_2020", EXTRA, YEARS),
            "exports_by_destination": {c: series(exports, "EU27_2020", c, YEARS) for c in destinations},
            "exports_by_member_state_to_russia": {m: series(exports, m, "RU", YEARS) for m in EU
                                                  if series(exports, m, "RU", YEARS)},
            "monthly_extra_eu": series(monthly, "EU27_2020", EXTRA, MONTHS),
            "monthly_russia_by_importer": {m: series(monthly, m, "RU", MONTHS) for m in EU
                                           if series(monthly, m, "RU", MONTHS)},
        }
        if code == "84013000":
            entry["arrivals_from_member_states_vver_importers"] = {
                m: {c: series(imports, m, c, YEARS) for c in EU if series(imports, m, c, YEARS)}
                for m in VVER_IMPORTERS}
        result["codes"][code] = entry
    result["updated"] = sorted(updated)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-dir")
    parser.add_argument("--save-dir")
    args = parser.parse_args()
    build(args.from_dir, args.save_dir)
