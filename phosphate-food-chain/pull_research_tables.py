"""Copy the derived tables of the phosphate rebuild into data/ (reads a folder outside the repository).

Usage, from the repository root:

    python -I phosphate-food-chain/pull_research_tables.py <research folder>

The research folder holds the Eurostat Comext, PRODCOM, FAOSTAT, Eurostat fertiliser-use and World Bank series
already parsed into CSV (its data/ subfolder) and the USGS Minerals Yearbook 2023 Table 10 extract
(sources/uses/rock_p2o5_by_country.csv). Nothing is fetched here. The script only selects rows and renames
columns so that the builder, record_phosphate.py, can run offline from data/.
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"

CHAIN = ["25101000", "25102000", "28092000", "31031100", "31031900", "31039000", "31052010", "31052090",
         "31053000", "31054000", "31055100", "31055900", "31056000"]
OTHER = ["28352500", "28352600", "28353100", "28352200", "28047010", "28047090"]
IMPORTER_ORIGINS = {"EXT_EU27_2020", "RU", "BY", "MA", "DZ", "TN", "EG", "JO", "IL", "SN", "TG", "NO", "CN", "SA", "US"}
YEARS = {str(y) for y in range(2017, 2026)}


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(name, header, data):
    with open(OUT / name, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(data)
    print(f"wrote data/{name}: {len(data)} rows")


def main(base):
    d = base / "data"
    OUT.mkdir(exist_ok=True)
    write("lines_annual.csv", ["cn8", "year", "flow", "kg", "eur", "kg_p2o5_measured"],
          [[r["cn8"], r["year"], r["flow"], r["kg"], r["eur"], r["su_kg_p2o5"]]
           for r in rows(d / "lines_annual_eu.csv") if r["cn8"] in CHAIN + OTHER])
    write("origins_annual.csv", ["cn8", "year", "origin", "kg", "eur", "kg_p2o5_measured"],
          [[r["cn8"], r["year"], r["origin"], r["kg"], r["eur"], r["su_kg_p2o5"]]
           for r in rows(d / "origins_annual_eu.csv") if r["cn8"] in CHAIN + OTHER])
    write("importers_annual.csv", ["cn8", "year", "importer", "origin", "kg", "eur", "kg_p2o5_measured"],
          [[r["cn8"], r["year"], r["member"], "ALL_EXTRA_EU" if r["origin"] == "EXT_EU27_2020" else r["origin"],
            r["kg"], r["eur"], r["su_kg_p2o5"]]
           for r in rows(d / "members_annual.csv")
           if r["cn8"] in CHAIN and r["year"] in YEARS and r["origin"] in IMPORTER_ORIGINS])
    write("monthly_imports.csv", ["cn8", "month", "origin", "kg", "eur", "kg_p2o5_measured"],
          [[r["cn8"], r["month"], "ALL_EXTRA_EU" if r["origin"] == "EXT_EU27_2020" else r["origin"],
            r["kg"], r["eur"], r["su_kg_p2o5"]] for r in rows(d / "monthly_eu.csv")])
    pr = rows(d / "prices_worldbank_monthly.csv")
    write("prices_monthly.csv", list(pr[0].keys()), [list(r.values()) for r in pr])
    write("faostat_p2o5_eu.csv", ["area", "element", "year", "t_p2o5", "flag"],
          [[r["area"], r["element"], r["year"], r["t_p2o5"], r["flag"]]
           for r in rows(d / "faostat_p2o5.csv") if r["area"].startswith("European Union")])
    write("farm_use_members.csv", ["member", "year", "t_p", "flag"],
          [[r["geo"], r["year"], r["t_P"], r["flag"]] for r in rows(d / "eurostat_p_use_members.csv")])
    keep = {"phosphoric_acid", "superphosphates", "dap", "map", "npk", "np", "pk", "phosphorus", "rock"}
    write("prodcom.csv", ["product", "code", "dataset", "unit", "year", "area", "quantity", "flag", "rounding_base",
                          "value_eur", "confidential_members"],
          [[r["product"], r["code"], r["dataset"], r["unit"], r["year"], r["geo"], r["quantity"], r["q_flag"],
            r["q_rounding_base"], r["value_eur"], r["confidential_members"]]
           for r in rows(d / "prodcom_phosphate.csv") if r["product"] in keep])
    write("rock_grades_usgs.csv", ["country", "year", "gross_kt", "p2o5_kt", "pct_p2o5", "gross_flag", "p2o5_flag"],
          [[r["country"], r["year"], r["gross_kt"], r["p2o5_kt"], r["pct_p2o5"], r["gross_flag"], r["p2o5_flag"]]
           for r in rows(base / "sources" / "uses" / "rock_p2o5_by_country.csv")])
    labels = json.loads((d / "comext_build_log.json").read_text(encoding="utf-8"))["partner_labels"]
    write("origin_labels.csv", ["code", "label"], sorted(labels.items()))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -I phosphate-food-chain/pull_research_tables.py <research folder>")
    main(Path(sys.argv[1]))
