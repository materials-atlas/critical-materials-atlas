"""Copy the dated records behind the page from the private research folder into grid-chain/data/.

Reads CSV registers built from saved company, regulator and operator documents (kept outside the repository with the
downloads themselves) and writes the columns the page uses. Every quotation was checked word for word against the
saved document before it reached these registers. Usage, from the repository root:

    python grid-chain/pull_records.py --from DIR

where DIR holds plants_transformers/, steel/, episode/, makers/ and leadtimes/.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EU27 = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())


def rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write(name, records, columns):
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for record in records:
            writer.writerow({c: " ".join(str(record.get(c, "")).split()) for c in columns})
    print(f"{name}: {len(records)} rows")


def main():
    if "--from" not in sys.argv:
        raise SystemExit("give --from DIR, the private research folder")
    src = Path(sys.argv[sys.argv.index("--from") + 1])
    DATA.mkdir(exist_ok=True)

    plants = [r for r in rows(src / "plants_transformers/plants_transformers.csv")
              if r["country_iso2"] in EU27 and "EXCLUDE" not in r["products"] + r["class"]
              and "UNVERIFIED" not in r["class"] and "mention only" not in r["class"]]
    write("plants_transformers.csv", plants,
          ["operator", "plant", "town", "country_iso2", "products", "max_kv", "max_mva", "status", "status_date",
           "capacity_stated", "capacity_unit", "capacity_date", "output_stated", "output_unit", "output_year",
           "expansion_announced", "expansion_investment", "expansion_capacity_added", "expansion_planned_completion",
           "expansion_completion_record", "employees_stated", "url", "page", "quote", "class"])

    write("steel_plants.csv", rows(src / "steel/steel_register.csv"),
          ["operator", "plant", "town", "country_iso2", "status", "status_date", "capacity_t", "capacity_year",
           "output_or_sales_t", "output_year", "grades", "investment", "url", "page", "quote", "class"])

    quotas = rows(src / "steel/taric_quota_status_2026-12-13.csv")
    for q in quotas:
        q["initial_kg"] = q["Initial amount"].split()[0]
        q["balance_kg"] = q["Balance"].split()[0]
    write("tariff_quotas.csv", quotas,
          ["Order number", "Origin", "Validity period", "initial_kg", "balance_kg", "Critical", "Exhaustion date",
           "Last allocation date", "Associated TARIC codes"])

    write("episodes.csv", rows(src / "episode/episodes.csv"),
          ["date", "country_iso2", "body", "body_type", "project_or_scope", "equipment", "what_happened",
           "delay_months_stated", "units_or_value", "url", "page", "quote", "class"])

    lead = [r for r in rows(src / "leadtimes/lead_times_from_data-centre.csv")
            if any(w in r["equipment"].lower() for w in ("transformer", "bushing", "tap changer", "oltc"))
            and "NOT transformers" not in r["equipment"]]
    write("lead_times.csv", lead,
          ["equipment", "rating", "lead_time_low", "lead_time_high", "unit", "region", "statement_date", "body",
           "body_type", "url", "page", "quote"])

    write("makers_added.csv", rows(src / "makers/makers.csv"),
          ["company", "country_iso2", "exchange_code", "fiscal_year", "segment", "segment_contents", "backlog",
           "backlog_unit", "revenue", "revenue_unit", "same_basis", "capacity_stated", "capacity_unit",
           "europe_statement", "document", "page", "url", "quote", "quote_translation", "class"])


if __name__ == "__main__":
    main()
