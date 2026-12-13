"""Extract the 2024 and 2025 trade sums for the dated 2025 addendum from the monthly Comext files.

Reads the same monthly Comext files and the same filters as the filed run (analysis.py): extra-EU trade
(TRADE_TYPE 'E'), the United Kingdom excluded as declarant and as partner (GB, XI), months 01 to 12, value
in euro. The EU totals are taken from analysis.trade() itself, so the filed trade query is used unchanged.
Adds, with the same filters: net mass in kg, and imports by declaring member state.

Named pull_ so that the site runner does not run it (it reads the large monthly files of another
folder). Writes eu-grid-supply/addendum_2025/comext_monthly_sums.json.
Usage, from the repository root: python eu-grid-supply/pull_addendum_trade.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analysis  # noqa: E402  (the filed run: its COMPONENTS and trade() are used as they are)

OUT = os.path.join(HERE, "addendum_2025", "comext_monthly_sums.json")
YEARS = ("2024", "2025")


def main():
    tr = analysis.trade()
    eu = {}
    for key, _, _, cn in analysis.COMPONENTS:
        for code in cn:
            for y in YEARS:
                t = tr[(tr.year == y) & (tr.code == code)]
                imp, exp = t[t.fl == "1"], t[t.fl == "2"]
                eu.setdefault(code, {})[y] = {
                    "imports_eur": float(imp.v.sum()), "imports_from_china_eur": float(imp[imp.who == "CN"].v.sum()),
                    "exports_eur": float(exp.v.sum())}
    files = sorted(glob.glob(os.path.join(analysis.EU_DATA, "comext_*.parquet")) +
                   glob.glob(os.path.join(analysis.EU_DATA_INV, "comext_*.parquet")))
    codes = sorted({c for _, _, _, cn in analysis.COMPONENTS for c in cn})
    con = duckdb.connect()
    base = """from read_parquet(?)
              where TRADE_TYPE = 'E' and FLOW in ('1', '2')
                and REPORTER <> 'GB' and PARTNER not in ('GB', 'XI')
                and cast(substr(PERIOD, 5, 2) as int) between 1 and 12
                and substr(PERIOD, 1, 4) in ('2024', '2025') and PRODUCT_NC in (%s)""" % ",".join("'%s'" % c for c in codes)
    mass = con.execute("""select PRODUCT_NC, substr(PERIOD, 1, 4), FLOW, PARTNER = 'CN',
                                 sum(try_cast(QUANTITY_KG as double)) """ + base + " group by 1, 2, 3, 4",
                       [files]).fetchall()
    for code, y, flow, china, kg in mass:
        cell = eu[code][y]
        name = "imports_kg" if flow == "1" else "exports_kg"
        cell[name] = cell.get(name, 0.0) + (kg or 0.0)
        if flow == "1" and china:
            cell["imports_from_china_kg"] = cell.get("imports_from_china_kg", 0.0) + (kg or 0.0)
    by_ms = con.execute("""select PRODUCT_NC, substr(PERIOD, 1, 4), REPORTER, PARTNER = 'CN',
                                  sum(try_cast(VALUE_EUR as double)), sum(try_cast(QUANTITY_KG as double))
                           """ + base + " and FLOW = '1' group by 1, 2, 3, 4", [files]).fetchall()
    member_states = {}
    for code, y, ms, china, eur, kg in by_ms:
        cell = member_states.setdefault(code, {}).setdefault(y, {}).setdefault(ms, {
            "imports_eur": 0.0, "imports_from_china_eur": 0.0, "imports_kg": 0.0, "imports_from_china_kg": 0.0})
        cell["imports_eur"] += eur or 0.0
        cell["imports_kg"] += kg or 0.0
        if china:
            cell["imports_from_china_eur"] += eur or 0.0
            cell["imports_from_china_kg"] += kg or 0.0
    last = sorted(os.path.basename(f) for f in files if "2025" in os.path.basename(f))
    out = {"source": "Eurostat Comext monthly product files, as downloaded for the filed run (export-controls/eu_data,"
                     " eu-grid-supply/eu_data_inverters); filters of analysis.py",
           "months_2025": [f[7:13] for f in last], "eu27_extra_eu_by_cn8": eu, "imports_by_member_state": member_states}
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote", os.path.relpath(OUT, analysis.ROOT), "with", len(out["months_2025"]), "months of 2025")


if __name__ == "__main__":
    main()
