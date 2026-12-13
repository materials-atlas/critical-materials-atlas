"""Copy into grid-chain/data/ the inputs this page takes from other folders of the repository.

The builder (record_grid.py) reads only files inside grid-chain/. This script gathers, once, what it needs from
elsewhere in the repository and freezes it as small files:

    data/filed_inputs.json      the filed EU supplier-exposure result for 2024 (computed with eu-grid-supply/exposure.py),
                                the EU GOES import series 2019-2025, the filed transformer unit-value coefficients and
                                the filed 2024 US customs shares, exactly as published elsewhere on the site
    data/eu_layer_grid.json     the shared Eurostat layer for this study (europe-own/data/grid-chain.json), the
                                transformer, core and steel products only, imports by origin, exports and monthly totals
    data/us_large_transformers.csv
                                US general imports under HTS 8504.23.00 by ten-digit line, origin and year
                                (buildout-study/us_data/census_850423_<year>.parquet, extracted from the US Census
                                Bureau trade API on 18 September 2026), country rows only

Usage, from the repository root:  python grid-chain/pull_filed_inputs.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def filed_inputs():
    published = read("out/eu_grid_supply.json")
    audit = read("eu-grid-supply/eurostat_audit.json")
    exposure = run_path(str(ROOT / "eu-grid-supply/exposure.py"))["analyze"](published, audit)
    filed = read("out/buildout_study.json")
    us = read("out/buildout_us.json")["checks"]
    return {
        "note": "Frozen copies of results filed elsewhere on the site. Do not edit; rerun pull_filed_inputs.py.",
        "sources": {
            "exposure": "out/eu_grid_supply.json and eu-grid-supply/eurostat_audit.json, analysed with eu-grid-supply/exposure.py",
            "trade_models": "out/buildout_study.json (September 2026 transformer trade study)",
            "us_2024": "out/buildout_us.json, section 4.7 of the September 2026 trade study (US Census Bureau)",
        },
        "eurostat_source_dates": {k: audit[k]["updated"] for k in ("trade", "sold_production")},
        "exposure_2024": exposure,
        "goes_imports": audit["goes_imports"],
        "trade_models": {
            "heavy_machinery": filed["designs"]["B_transformers"]["price"]["coefs"]["TxP2"],
            "electrical_machinery": filed["checks"]["contaminated_controls"]["price"]["coefs"]["TxP2"],
            "pretrend": filed["checks"]["pretrend_rule"]["B_price"],
        },
        "us_2024": {"goes": us["goes_us_imports"]["2024"], "transformers": us["transformer_import_origins"]["2024"]},
    }


def eu_layer():
    layer = read("europe-own/data/grid-chain.json")
    keep = {}
    for product in layer["products"]:
        if product["key"] not in ("goes", "cores", "transformers_small", "transformers_medium", "transformers_large"):
            continue
        keep[product["key"]] = {
            "name": product["name"],
            "lines": [{k: line.get(k) for k in ("code", "text", "valid_from", "verdict", "note", "supplementary_unit")}
                      for line in product["lines"]],
            "imports": product["imports"],
            "exports": product["exports"],
            "net_imports": product["net_imports"],
            "monthly": product["monthly"],
        }
    return {"source": "europe-own/data/grid-chain.json", "sources": layer["sources"],
            "definitions": layer["definitions"], "products": keep}


def us_rows():
    import pandas as pd
    rows = []
    for year in range(2012, 2027):
        frame = pd.read_parquet(ROOT / f"buildout-study/us_data/census_850423_{year}.parquet")
        for column in ("GEN_VAL_MO", "GEN_QY1_MO", "GEN_QY2_MO"):
            frame[column] = pd.to_numeric(frame[column])
        months = sorted(frame["time"].unique())
        countries = frame[(frame["SUMMARY_LVL"] == "DET") & (frame["CTY_CODE"] != "-")]
        total = frame[frame["CTY_CODE"] == "-"]
        for code, group in countries.groupby("I_COMMODITY"):
            check = total[total["I_COMMODITY"] == code]
            if int(group["GEN_QY1_MO"].sum()) != int(check["GEN_QY1_MO"].sum()) or \
                    int(group["GEN_VAL_MO"].sum()) != int(check["GEN_VAL_MO"].sum()):
                raise SystemExit(f"country rows do not add to the published total for {code} in {year}")
            for origin, part in group.groupby("CTY_NAME"):
                units, usd, kg = (int(part[c].sum()) for c in ("GEN_QY1_MO", "GEN_VAL_MO", "GEN_QY2_MO"))
                if units or usd:
                    rows.append({"year": year, "months": len(months), "last_month": months[-1], "hts10": code,
                                 "origin": origin.title(), "units": units, "usd": usd, "kg": kg})
    return rows


def main():
    DATA.mkdir(exist_ok=True)
    for name, payload in (("filed_inputs.json", filed_inputs()), ("eu_layer_grid.json", eu_layer())):
        (DATA / name).write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    rows = us_rows()
    with open(DATA / "us_large_transformers.csv", "w", encoding="utf-8", newline="\n") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("Wrote filed_inputs.json, eu_layer_grid.json and us_large_transformers.csv")


if __name__ == "__main__":
    main()
