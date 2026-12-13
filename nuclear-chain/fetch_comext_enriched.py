"""Refresh the EU import table for enriched uranium (CN 2844 20 35) from Eurostat Comext.

Downloads from Eurostat, so the site build never calls it. No key or account is needed.
Usage, from the repository root:

    python nuclear-chain/fetch_comext_enriched.py [--raw DIRECTORY]

`--raw DIRECTORY` also saves Eurostat's two responses as received.

It writes `comext_enriched_uranium.json`: annual imports of the 27 member states, 2022 to 2025, by
declared origin for imports from outside the EU, and by importing member state. Net mass is kept
in kilograms and value in euros, as published.
"""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

OUT = Path(__file__).with_name("comext_enriched_uranium.json")
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
CODE = "28442035"
YEARS = ("2022", "2023", "2024", "2025")
MASS, VALUE = "QUANTITY_IN_100KG", "VALUE_IN_EUROS"
EXTRA_EU, INTRA_EU = "EXT_EU27_2020", "INT_EU27_2020"
EU = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
INTRA_SPECIAL = {"QR", "QV", "QY"}          # residual codes of trade between member states


def fetch(**selection):
    query = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "flow": "1", "product": CODE,
                       "indicators": (MASS, VALUE), "time": YEARS, **selection}, doseq=True)
    url = f"{API}?{query}"
    with urlopen(url, timeout=120) as response:
        raw = response.read()
    return url, raw, json.loads(raw)


def observations(dataset):
    """Published cells keyed by (importer, partner, indicator, year). Flagged cells are refused."""
    if dataset.get("status"):
        raise ValueError("Eurostat flags some observations; read them before using the table")
    sizes = dataset["size"]
    dimensions = [{index: code for code, index in dataset["dimension"][dim]["category"]["index"].items()}
                  for dim in dataset["id"]]
    cells = {}
    for position, value in dataset["value"].items():
        index = int(position)
        coordinates = []
        for size, labels in reversed(list(zip(sizes, dimensions))):
            index, offset = divmod(index, size)
            coordinates.append(labels[offset])
        row = dict(zip(dataset["id"], reversed(coordinates)))
        cells[row["reporter"], row["partner"], row["indicators"], row["time"]] = value
    return cells


def kilograms(value):
    kg = Decimal(str(value)) * 100
    if kg < 0 or kg != kg.to_integral_value():
        raise ValueError(f"Unexpected net mass {value}")
    return int(kg)


def series(cells, importer, partner):
    """Kilograms and euros by year. A year with no published cell is recorded as zero."""
    return {year: {"kg": kilograms(cells.get((importer, partner, MASS, year), 0)),
                   "eur": int(cells.get((importer, partner, VALUE, year), 0))} for year in YEARS}


def snapshot(raw_dir=None):
    url_eu, raw_eu, by_origin = fetch(reporter="EU27_2020")
    url_ms, raw_ms, by_importer = fetch(reporter=EU, partner=(EXTRA_EU, INTRA_EU))
    if raw_dir:
        Path(raw_dir, f"comext_{CODE}_eu27_by_origin.json").write_bytes(raw_eu)
        Path(raw_dir, f"comext_{CODE}_by_importer.json").write_bytes(raw_ms)
    if by_origin["updated"] != by_importer["updated"]:
        raise ValueError("The two responses come from different data updates")
    labels = by_origin["dimension"]["partner"]["category"]["label"]
    names = by_importer["dimension"]["reporter"]["category"]["label"]
    eu, ms = observations(by_origin), observations(by_importer)

    extra, intra = series(eu, "EU27_2020", EXTRA_EU), series(eu, "EU27_2020", INTRA_EU)
    origins = {}
    for partner in sorted({key[1] for key in eu}):
        if len(partner) != 2 or partner in EU or partner in INTRA_SPECIAL:
            continue                              # aggregates and member states
        origins[partner] = {"name": labels[partner], **series(eu, "EU27_2020", partner)}
    importers = {}
    for state in EU:
        rows = series(ms, state, EXTRA_EU)
        arrivals = series(ms, state, INTRA_EU)
        if any(rows[y]["kg"] or rows[y]["eur"] or arrivals[y]["kg"] or arrivals[y]["eur"] for y in YEARS):
            importers[state] = {"name": names[state], "from_outside_eu": rows, "from_member_states": arrivals}
    for year in YEARS:
        for unit in ("kg", "eur"):
            if sum(row[year][unit] for row in origins.values()) != extra[year][unit]:
                raise ValueError(f"Origins do not add to the extra-EU total for {year} ({unit})")
            # Eurostat rounds each member state's mass to 100 kg before the EU total is formed.
            gap = abs(sum(row["from_outside_eu"][year][unit] for row in importers.values()) - extra[year][unit])
            if gap > (100 * len(importers) if unit == "kg" else len(importers)):
                raise ValueError(f"Importing member states do not add to the extra-EU total for {year} ({unit})")
    return {
        "dataset": "Eurostat Comext DS-045409, " + by_origin["label"],
        "updated": by_origin["updated"],
        "queries": [url_eu, url_ms],
        "product": CODE,
        "product_label": by_origin["dimension"]["product"]["category"]["label"][CODE],
        "flow": "imports",
        "importers": "the 27 member states (EU27_2020)",
        "years": list(YEARS),
        "units": {"kg": "net mass of the product, kilograms (published in 100 kg)",
                  "eur": "statistical value, euros"},
        "partner_definition": "country of origin for imports from outside the EU; "
                              "member state of consignment for arrivals from other member states",
        "extra_eu_total": extra,
        "arrivals_from_member_states_total": intra,
        "extra_eu_by_origin": origins,
        "by_importing_member_state": importers,
    }


if __name__ == "__main__":
    raw = sys.argv[sys.argv.index("--raw") + 1] if "--raw" in sys.argv else None
    OUT.write_text(json.dumps(snapshot(raw), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("Wrote", OUT.name)
