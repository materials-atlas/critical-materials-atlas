"""Split the EU antimony basket of the defence note by customs code, for the two windows on the page.

Reads the filtered Eurostat Comext months kept locally by the filed export-controls analysis
(`export-controls/eu_data/comext_YYYYMM.parquet`, not in the repository) with the same selection as that
analysis: extra-EU imports, without United Kingdom and Northern Ireland partner codes. No network access.
The site build never calls it. Run from the repository root:

    python defence-chain/pull_antimony_components.py

It writes `antimony_components.json`: average tonnes a month by CN8 code, all origins and China origin.
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "antimony_components.json"
CODES = {
    "81101000": "Unwrought antimony; antimony powders",
    "26171000": "Antimony ores and concentrates",
    "81102000": "Antimony waste and scrap",
    "81109000": "Articles of antimony",
}
WINDOWS = {"earlier": ("202208", "202407"), "later": ("202504", "202509")}


def extract():
    files = sorted(glob.glob(str(ROOT / "export-controls" / "eu_data" / "comext_*.parquet")))
    if not files:
        raise SystemExit("the local Eurostat months of the export-controls analysis are not on this machine")
    rows = duckdb.connect().execute(
        """select PRODUCT_NC, PERIOD, PARTNER = 'CN' as china, sum(try_cast(QUANTITY_KG as double)) as kg
           from read_parquet(?)
           where TRADE_TYPE = 'E' and FLOW = '1' and REPORTER <> 'GB' and PARTNER not in ('GB', 'XI')
             and PRODUCT_NC in ('81101000', '26171000', '81102000', '81109000')
             and try_cast(substr(PERIOD, 5, 2) as integer) between 1 and 12
           group by 1, 2, 3""", [files]).fetchall()
    windows = {}
    for name, (start, end) in WINDOWS.items():
        inside = [r for r in rows if start <= r[1] <= end]
        months = sorted({r[1] for r in inside})
        expected = (int(end[:4]) - int(start[:4])) * 12 + int(end[4:]) - int(start[4:]) + 1
        if len(months) != expected:
            raise SystemExit(f"{name} window: {len(months)} months found, {expected} expected")
        per_code, china = {}, {}
        for code in CODES:
            per_code[code] = round(sum(r[3] for r in inside if r[0] == code) / 1000 / len(months), 2)
            china[code] = round(sum(r[3] for r in inside if r[0] == code and r[2]) / 1000 / len(months), 2)
        windows[name] = {
            "start": start, "end": end, "months": len(months),
            "tonnes_per_month": per_code, "china_origin_tonnes_per_month": china,
            "total_tonnes_per_month": round(sum(r[3] for r in inside) / 1000 / len(months), 2),
            "china_origin_total_tonnes_per_month": round(sum(r[3] for r in inside if r[2]) / 1000 / len(months), 2),
        }
    return {
        "source": "Eurostat Comext, monthly CN8 files, as held by the filed export-controls analysis",
        "selection": "extra-EU imports of the member states; United Kingdom and Northern Ireland partner codes left out",
        "unit": "tonnes a month, net mass of the product; ore and concentrates at the weight of the concentrate",
        "codes": CODES,
        "windows": windows,
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(extract(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("Wrote", OUT.name)
