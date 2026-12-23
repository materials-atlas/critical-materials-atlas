"""Build the small table of US imports of sintered samarium-cobalt and sintered NdFeB magnets.

Source: US Census Bureau international trade API, imports by 10-digit statistical suffix and
country of origin (general imports, year-to-date fields read in December; in the latest year,
in the last month published). It downloads from the network, so the site build never calls it.

The API needs a key. The key is read from the environment variable CENSUS_API_KEY and is
never written to disk. Usage, from the repository root:

    CENSUS_API_KEY=... python magnet-chain/fetch_census_magnets.py
    python magnet-chain/fetch_census_magnets.py --from-dir FOLDER

`--from-dir FOLDER` rebuilds the table from responses saved earlier as
`census_imports_850511_<year>_ytd_by_country.json`, without the network and without a key.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


OUT = Path(__file__).with_name("us_census_magnets.json")
BASE = "https://api.census.gov/data/timeseries/intltrade/imports/hs"
FIELDS = ("I_COMMODITY,I_COMMODITY_LDESC,CTY_CODE,CTY_NAME,GEN_VAL_YR,CON_VAL_YR,GEN_QY1_YR,CON_QY1_YR,"
          "UNIT_QY1,GEN_QY2_YR,UNIT_QY2,AIR_WGT_YR,VES_WGT_YR,CNT_WGT_YR")
YEARS = tuple(range(2016, 2027))
LATEST_MONTH = {2026: 9}                     # last month published when the table was built
SUFFIXES = {"8505110050": "sintered_smco", "8505110070": "sintered_ndfeb"}
ORIGINS = {"-": "all_origins", "5700": "china"}
DECLARED_KG_FROM = 2021                      # the second quantity (kg) is reported from 2021
EXAMPLE_YEAR, EXAMPLE_MIN_KG = 2022, 500_000


def query(year):
    month = LATEST_MONTH.get(year, 12)
    return {"get": FIELDS, "COMM_LVL": "HS10", "I_COMMODITY": "850511*", "time": f"{year}-{month:02d}"}


def download(year):
    key = os.environ.get("CENSUS_API_KEY")
    if not key:
        raise SystemExit("Set the environment variable CENSUS_API_KEY, or use --from-dir FOLDER.")
    with urlopen(f"{BASE}?{urlencode(dict(query(year), key=key))}", timeout=180) as response:
        return json.load(response)


def rows_of(table):
    head = table[0]
    return [dict(zip(head, row)) for row in table[1:]]


def reduce(tables):
    """tables: {year: API response}. Returns the derived table used by the page."""
    years, labels = {}, {}
    for year, table in sorted(tables.items()):
        out = {}
        for row in rows_of(table):
            code, origin = row["I_COMMODITY"], row["CTY_CODE"]
            if code not in SUFFIXES or origin not in ORIGINS:
                continue
            labels[code] = row["I_COMMODITY_LDESC"]
            out.setdefault(ORIGINS[origin], {})[SUFFIXES[code]] = {
                "usd": int(row["GEN_VAL_YR"]),
                "declared_kg": int(row["GEN_QY2_YR"]) if year >= DECLARED_KG_FROM else None,
                "air_kg": int(row["AIR_WGT_YR"]),
                "vessel_kg": int(row["VES_WGT_YR"]),
            }
        if {name: set(cells) for name, cells in out.items()} != {name: set(SUFFIXES.values()) for name in ORIGINS.values()}:
            raise ValueError(f"Incomplete rows for {year}")
        years[str(year)] = dict(out, period=f"January to {'December' if year not in LATEST_MONTH else 'September'}")
    examples = []
    for row in rows_of(tables[EXAMPLE_YEAR]):
        if (row["I_COMMODITY"] == "8505110050" and row["CTY_CODE"].isdigit() and not row["CTY_CODE"].startswith("0")
                and int(row["GEN_QY2_YR"]) >= EXAMPLE_MIN_KG):
            examples.append({"origin": row["CTY_NAME"].title(), "declared_kg": int(row["GEN_QY2_YR"]),
                             "air_kg": int(row["AIR_WGT_YR"]), "vessel_kg": int(row["VES_WGT_YR"]),
                             "usd": int(row["GEN_VAL_YR"])})
    examples.sort(key=lambda row: -row["declared_kg"])
    return {
        "source": "US Census Bureau, international trade API, imports by 10-digit statistical suffix (general imports)",
        "endpoint": BASE,
        "query": {"get": FIELDS, "COMM_LVL": "HS10", "I_COMMODITY": "850511*",
                  "time": "<year>-12; 2026-09 for the latest year", "key": "read from CENSUS_API_KEY"},
        "retrieved": "2026-12-04",
        "fields": {"usd": "GEN_VAL_YR, customs value", "declared_kg": "GEN_QY2_YR, second quantity, reported from 2021",
                   "air_kg": "AIR_WGT_YR, shipping weight by air", "vessel_kg": "VES_WGT_YR, shipping weight by vessel"},
        "suffixes": {SUFFIXES[code]: {"code": code, "description": labels[code]} for code in SUFFIXES},
        "origins": {"all_origins": "CTY_CODE '-'", "china": "CTY_CODE 5700"},
        "years": years,
        "smco_declared_weight_examples": {"year": EXAMPLE_YEAR, "rule": f"origins with at least {EXAMPLE_MIN_KG:,} kg declared",
                                          "rows": examples},
    }


if __name__ == "__main__":
    if "--from-dir" in sys.argv:
        folder = Path(sys.argv[sys.argv.index("--from-dir") + 1])
        tables = {year: json.loads((folder / f"census_imports_850511_{year}_ytd_by_country.json").read_text(encoding="utf-8"))
                  for year in YEARS}
    else:
        tables = {year: download(year) for year in YEARS}
    OUT.write_text(json.dumps(reduce(tables), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("Wrote", OUT.name)
