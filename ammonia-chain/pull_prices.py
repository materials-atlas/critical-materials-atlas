"""Derive the monthly price table of the ammonia study from two downloaded files.

    python ammonia-chain/pull_prices.py FOLDER

FOLDER (outside the repository) holds:
  wb_cmo_monthly.xlsx   World Bank Commodity Price Data (the Pink Sheet), monthly prices in nominal US dollars,
                        from https://www.worldbank.org/en/research/commodity-markets (file CMO-Historical-Data-Monthly.xlsx)
  ecb_usd_monthly.csv   ECB reference exchange rate, US dollar per euro, monthly average,
                        https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.A?format=csvdata&startPeriod=2018-01
Writes ammonia-chain/data/prices_monthly.csv: month, gas_europe_usd_mmbtu, gas_us_usd_mmbtu, urea_usd_t,
usd_per_eur, and data/prices_meta.json (the update line of the Pink Sheet). Run by hand; the builder reads the table.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

import openpyxl

HERE = Path(__file__).resolve().parent


def main(folder):
    folder = Path(folder).resolve()
    if HERE.parent in [folder, *folder.parents]:
        raise SystemExit("the folder must be outside the repository")
    wb = openpyxl.load_workbook(folder / "wb_cmo_monthly.xlsx", read_only=True, data_only=True)
    rows = list(wb["Monthly Prices"].iter_rows(values_only=True))
    updated = next(r[0] for r in rows[:6] if r[0] and str(r[0]).startswith("Updated"))
    head = rows[4]
    col = {name: head.index(name) for name in ("Natural gas, US", "Natural gas, Europe", "Urea ")}
    fx = {}
    with (folder / "ecb_usd_monthly.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            fx[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
    out = []
    for r in rows[6:]:
        if not r[0] or not str(r[0])[:4].isdigit():
            continue
        month = str(r[0]).replace("M", "-")
        if month < "2018-01":
            continue
        val = lambda name: r[col[name]] if isinstance(r[col[name]], (int, float)) else ""
        out.append([month, val("Natural gas, Europe"), val("Natural gas, US"), val("Urea "), fx.get(month, "")])
    with (HERE / "data" / "prices_monthly.csv").open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["month", "gas_europe_usd_mmbtu", "gas_us_usd_mmbtu", "urea_usd_t", "usd_per_eur"])
        w.writerows(out)
    (HERE / "data" / "prices_meta.json").write_text(json.dumps({"pink_sheet": updated, "ecb": "EXR.M.USD.EUR.SP00.A"}, indent=1) + "\n",
                                                    encoding="utf-8", newline="\n")
    print(len(out), "months;", updated)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
