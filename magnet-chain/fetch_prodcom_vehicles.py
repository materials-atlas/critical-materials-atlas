"""Refresh the magnet study's EU sold production of passenger vehicles with an electric motor.

Downloads from Eurostat (PRODCOM, dataset DS-059358), so the site build never calls it.
No key or account is needed. Usage, from the repository root:

    python magnet-chain/fetch_prodcom_vehicles.py [--raw FILE]

`--raw FILE` also saves Eurostat's response as received.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


OUT = Path(__file__).with_name("out") / "prodcom_vehicles.json"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-059358"
PRODUCTS = {
    "29102410": "hybrid_not_plug_in",
    "29102430": "hybrid_plug_in",
    "29102450": "battery_electric",
}
YEARS = ("2023", "2024", "2025")
INDICATORS = ("PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE")


def fetch():
    query = urlencode({
        "format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020",
        "product": tuple(PRODUCTS), "indicators": INDICATORS, "time": YEARS,
    }, doseq=True)
    url = f"{API}?{query}"
    with urlopen(url, timeout=90) as response:
        raw = response.read()
    return url, raw, json.loads(raw)


def cells(dataset):
    sizes = dataset["size"]
    codes = [{index: code for code, index in dataset["dimension"][dim]["category"]["index"].items()}
             for dim in dataset["id"]]
    out = {}
    for position, value in dataset["value"].items():
        index, coordinates = int(position), []
        for size, labels in reversed(list(zip(sizes, codes))):
            index, offset = divmod(index, size)
            coordinates.append(labels[offset])
        row = dict(zip(dataset["id"], reversed(coordinates)))
        out[row["time"], row["product"], row["indicators"]] = value
    return out


def snapshot(raw_path=None):
    url, raw, dataset = fetch()
    if raw_path:
        Path(raw_path).write_bytes(raw)
    labels = dataset["dimension"]["product"]["category"]["label"]
    data = cells(dataset)
    years = {}
    for year in YEARS:
        row = {}
        for code, name in PRODUCTS.items():
            if (year, code, "PRODQNT") not in data:
                continue
            row[name] = {
                "units": int(data[year, code, "PRODQNT"]),
                "unit": data.get((year, code, "QNTUNIT")),
                "flag": data.get((year, code, "PQNTFLAG")),
                "rounding_base": data.get((year, code, "PQNTBASE")),
            }
        if row:
            if set(row) != set(PRODUCTS.values()):
                raise ValueError(f"Incomplete vehicle rows for {year}")
            years[year] = row
    return {
        "dataset": "Eurostat PRODCOM DS-059358, sold production, exports and imports",
        "updated": dataset["updated"],
        "query": url,
        "reporter": "EU27_2020",
        "measure": "Sold production quantity (PRODQNT)",
        "products": {code: {"key": PRODUCTS[code], "label": labels[code]} for code in PRODUCTS},
        "years": years,
    }


if __name__ == "__main__":
    raw = sys.argv[sys.argv.index("--raw") + 1] if "--raw" in sys.argv else None
    OUT.write_text(json.dumps(snapshot(raw), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("Wrote", OUT.name)
