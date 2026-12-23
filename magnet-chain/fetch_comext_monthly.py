"""Refresh the magnet study's monthly Comext import mass and value by declared origin.

Downloads from Eurostat, so the site build never calls it. No key or account is needed.
Usage, from the repository root:

    python magnet-chain/fetch_comext_monthly.py [--raw FILE]

`--raw FILE` also saves Eurostat's response as received.
"""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from fetch_comext_audit import CODE, INDICATORS, fetch, observations
from fetch_comext_origins import EU, EXTRA_EU, INTRA_SPECIAL, UNNAMED


OUT = Path(__file__).with_name("out") / "comext_monthly.json"
FIRST_YEAR, LAST_YEAR = 2023, 2026          # the line exists since 1 January 2023
PERIODS = tuple(f"{year}-{month:02d}" for year in range(FIRST_YEAR, LAST_YEAR + 1) for month in range(1, 13))
MASS, VALUE = INDICATORS


def kilograms(cell):
    value = Decimal(str(cell["value"])) * 100
    if value < 0 or value != value.to_integral_value():
        raise ValueError(f"Unexpected net mass in {cell}")
    return int(value)


def snapshot(raw=None):
    url, dataset = fetch("M", PERIODS, partners=())
    if raw:
        with urlopen(url, timeout=90) as response:
            Path(raw).write_bytes(response.read())
    labels = dataset["dimension"]["partner"]["category"]["label"]
    cells = observations(dataset)
    flagged = sorted(key for key, cell in cells.items() if cell["status"])
    months, used = {}, set()
    for period in PERIODS:
        if (period, EXTRA_EU, MASS) not in cells:
            continue                                  # month not published yet
        partners = {}
        for (when, partner, indicator), cell in cells.items():
            if when != period or indicator != MASS:
                continue
            if len(partner) != 2 or partner in EU or partner in INTRA_SPECIAL:
                continue                              # aggregates and intra-EU codes
            value = cells.get((period, partner, VALUE), {"value": 0})["value"]
            partners[partner] = {"kg": kilograms(cell), "eur": int(value)}
        # Origins with a value and no recorded mass have no mass cell.
        for (when, partner, indicator), cell in cells.items():
            if (when == period and indicator == VALUE and len(partner) == 2 and partner not in EU
                    and partner not in INTRA_SPECIAL and partner not in partners):
                partners[partner] = {"kg": 0, "eur": int(cell["value"])}
        total = {"kg": kilograms(cells[period, EXTRA_EU, MASS]), "eur": int(cells[period, EXTRA_EU, VALUE]["value"])}
        if sum(row["kg"] for row in partners.values()) != total["kg"]:
            raise ValueError(f"Partner mass does not reconcile to the extra-EU total for {period}")
        if "CN" not in partners:
            raise ValueError(f"China-origin mass is missing for {period}")
        used.update(partners)
        months[period] = {"total": total, "partners": dict(sorted(partners.items()))}
    published = sorted(months)
    expected = [period for period in PERIODS if published[0] <= period <= published[-1]]
    if published != expected:
        raise ValueError("The published months are not a continuous run")
    return {
        "dataset": "Eurostat Comext DS-045409",
        "updated": dataset["updated"],
        "query": url,
        "reporter": "EU27_2020",
        "product": CODE,
        "flow": "1 (imports)",
        "units": {"kg": "net mass, kilograms (published in 100 kg)", "eur": "nominal customs value, euros"},
        "first_month": published[0],
        "last_month": published[-1],
        "observation_flags": [list(key) for key in flagged],
        "unnamed_partner_codes": sorted(UNNAMED & used),
        "partners": {code: labels[code] for code in sorted(used)},
        "months": months,
    }


if __name__ == "__main__":
    raw = sys.argv[sys.argv.index("--raw") + 1] if "--raw" in sys.argv else None
    OUT.write_text(json.dumps(snapshot(raw), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("Wrote", OUT.name)
