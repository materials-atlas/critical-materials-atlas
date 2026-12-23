"""Download sold production of 2025 for the products of the magnet study (Eurostat PRODCOM, dataset DS-059367).

Uses the network, so the site build never calls it. No key or account is needed.
Usage, from the repository root:

    python magnet-chain/fetch_prodcom_2025.py [--raw FILE]

`--raw FILE` reads a saved response instead of downloading (and saves one if the file does not exist).
Writes `magnet-chain/data/prodcom_2025.csv` with the columns of `prodcom_selected.csv`.
The product list in use from 2025 is published in a dataset of its own; the years to 2024 are in DS-059358.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

OUT = Path(__file__).resolve().parent / "data" / "prodcom_2025.csv"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-059367"
PRODUCTS = ("25992995", "20136510", "20136520", "20132310", "20132311", "20132312")
REPORTERS = ("EU27_2020", "DE", "FI", "EE", "HU", "FR", "SI", "SK", "AT", "IT")
INDICATORS = ("PRODVAL", "PVALFLAG", "PRODQNT", "QNTUNIT", "PQNTFLAG")
YEAR = "2025"


def main(argv):
    raw = Path(argv[argv.index("--raw") + 1]) if "--raw" in argv else None
    if raw and raw.exists():
        body = raw.read_bytes()
    else:
        query = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "product": PRODUCTS, "indicators": INDICATORS, "time": [YEAR]}, doseq=True)
        with urlopen(f"{API}?{query}", timeout=240) as response:
            body = response.read()
        if raw:
            raw.write_bytes(body)
    dataset = json.loads(body)
    ids, sizes = dataset["id"], dataset["size"]
    labels = [{i: c for c, i in dataset["dimension"][d]["category"]["index"].items()} for d in ids]
    names = dataset["dimension"]["product"]["category"]["label"]
    cells = {}
    for position, value in dataset["value"].items():
        index, coords = int(position), []
        for size, lab in reversed(list(zip(sizes, labels))):
            index, offset = divmod(index, size)
            coords.append(lab[offset])
        c = dict(zip(ids, reversed(coords)))
        cells.setdefault((c["product"], c["reporter"]), {})[c["indicators"]] = value
    with open(OUT, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle, lineterminator="\n")
        w.writerow(["product", "label", "reporter", "year", "sold_quantity", "unit", "quantity_flag", "sold_value_eur", "value_flag", "dataset_updated"])
        for product in PRODUCTS:
            for reporter in REPORTERS:
                cell = cells.get((product, reporter))
                if cell:                                 # a confidential cell has a flag and no figure; it stays empty
                    w.writerow([product, names.get(product, ""), reporter, YEAR, cell.get("PRODQNT", ""), cell.get("QNTUNIT", ""),
                                cell.get("PQNTFLAG", ""), cell.get("PRODVAL", ""), cell.get("PVALFLAG", ""), dataset.get("updated", "")[:10]])
    print("Wrote", OUT.name)


if __name__ == "__main__":
    main(sys.argv[1:])
