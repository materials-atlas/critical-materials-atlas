"""Refresh the heat-pump study's customs and production tables in `data/`.

Network (Eurostat, no key, no account) and a cache folder OUTSIDE the repository, so the site
build never calls it. Usage, from the repository root:

    python heat-pump-chain/pull_heat_pump_data.py --raw DIR

DIR keeps Eurostat's responses as received. A response already in DIR is not requested again.
Responses used (Comext DS-045409, imports are flow 1, exports flow 2):

* `<code>_monthly_members.json`  monthly 2021-01 to 2026-09, importers EU27_2020 and the 27
  member states, partners China (CN) and all extra-EU (EXT_EU27_2020);
* `<code>_annual_eu_2019_2025.json` annual 2019-2025, EU27_2020, every partner, imports and exports;
* `<code>_annual_members.json` annual 2022-2025, the 27 member states, every partner, imports.

PRODCOM sold production (DS-059358 to 2024, DS-059367 for 2025) is copied from the site's shared
layer `europe-own/data/heat-pump-chain.json`, which keeps Eurostat's flags.

Writes `data/eu_trade_annual.csv`, `data/eu_imports_by_origin.csv`, `data/member_imports.csv`,
`data/monthly_imports.csv` and `data/prodcom.csv`. No file has both an importer column and a
partner column: origins and importers are in separate tables.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SHARED = HERE.parent / "europe-own" / "data" / "heat-pump-chain.json"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
IND = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")
MONTHS = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-09"]
MONTHLY_CODES = ("84186100", "84158100", "84151090", "84143081", "84143020", "84143089")
ANNUAL_CODES = ("84186100", "84158100", "84143081")
MONTHLY_IMPORTERS = ("EU27_2020", "DE", "FR", "IT", "NL", "PL", "BE", "ES", "SE", "CZ", "AT")
NOT_ORIGINS = set(MEMBERS) | {"EU27_2020", "EXT_EU27_2020", "INT_EU27_2020", "EU", "EA"}


def request(raw: Path, name: str, params: dict) -> dict:
    target = raw / name
    if not target.exists():
        url = API + "?" + urlencode(params, doseq=True)
        with urlopen(Request(url, headers={"User-Agent": "python-statistics-download/1.0"}), timeout=300) as r:
            target.write_bytes(r.read())
        time.sleep(1.5)
    return json.loads(target.read_text(encoding="utf-8"))


def cells(dataset: dict) -> dict:
    ids, sizes = dataset["id"], dataset["size"]
    inverse = [{i: c for c, i in dataset["dimension"][k]["category"]["index"].items()} for k in ids]
    out = {}
    for position, value in dataset["value"].items():
        index, coordinate = int(position), []
        for size, labels in reversed(list(zip(sizes, inverse))):
            index, offset = divmod(index, size)
            coordinate.append(labels[offset])
        row = dict(zip(ids, reversed(coordinate)))
        out[(row["reporter"], row["partner"], row["flow"], row["indicators"], row["time"])] = value
    return out


def triple(c, rep, part, flow, t):
    kg = c.get((rep, part, flow, "QUANTITY_IN_100KG", t))
    return (int(round(kg * 100)) if kg is not None else 0,
            int(c.get((rep, part, flow, "VALUE_IN_EUROS", t), 0)),
            int(c.get((rep, part, flow, "SUPPLEMENTARY_QUANTITY", t), 0)))


def write(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", required=True, help="folder for Eurostat responses, outside the repository")
    raw = Path(parser.parse_args().raw).resolve()
    if HERE.parent in raw.parents:
        raise SystemExit("The raw folder must be outside the repository.")
    raw.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(exist_ok=True)

    monthly, annual_rows, origin_rows, member_rows, month_rows = {}, [], [], [], []
    for code in MONTHLY_CODES:
        monthly[code] = cells(request(raw, f"{code}_monthly_members.json", {
            "format": "JSON", "lang": "EN", "freq": "M", "reporter": ["EU27_2020"] + MEMBERS,
            "partner": ["CN", "EXT_EU27_2020"], "flow": "1", "product": code, "indicators": IND, "time": MONTHS}))
        c = monthly[code]
        for rep in MONTHLY_IMPORTERS if code in ANNUAL_CODES else ("EU27_2020",):
            for m in MONTHS:
                kg, eur, su = triple(c, rep, "EXT_EU27_2020", "1", m)
                ckg, ceur, csu = triple(c, rep, "CN", "1", m)
                month_rows.append((code, rep, m, kg, eur, su, ckg, ceur, csu))
        # January-September sums for the latest year and the year before, from the monthly file.
        for year in ("2025", "2026"):
            sums = [0] * 6
            for m in MONTHS:
                if m.startswith(year) and m <= f"{year}-09":
                    for i, v in enumerate(triple(c, "EU27_2020", "EXT_EU27_2020", "1", m) + triple(c, "EU27_2020", "CN", "1", m)):
                        sums[i] += v
            annual_rows.append((code, f"{year}-01..09", "import", *sums))
            if code in ANNUAL_CODES:
                for rep in MEMBERS:
                    s = [0] * 6
                    for m in MONTHS:
                        if m.startswith(year) and m <= f"{year}-09":
                            for i, v in enumerate(triple(c, rep, "EXT_EU27_2020", "1", m) + triple(c, rep, "CN", "1", m)):
                                s[i] += v
                    if year == "2026":
                        member_rows.append((code, rep, "2026-01..09", *s, "", "", ""))

    for code in ANNUAL_CODES:
        a = request(raw, f"{code}_annual_eu_2019_2025.json", {
            "format": "JSON", "lang": "EN", "freq": "A", "reporter": "EU27_2020", "flow": ["1", "2"],
            "product": code, "indicators": IND, "time": [str(y) for y in range(2019, 2026)]})
        labels = a["dimension"]["partner"]["category"]["label"]
        c = cells(a)
        for year in range(2019, 2026):
            t = str(year)
            for flow, name in (("1", "import"), ("2", "export")):
                annual_rows.append((code, t, name, *triple(c, "EU27_2020", "EXT_EU27_2020", flow, t),
                                    *triple(c, "EU27_2020", "CN", flow, t)))
            if year < 2023:
                continue
            total = triple(c, "EU27_2020", "EXT_EU27_2020", "1", t)
            named = {}
            for (rep, part, flow, ind, tt), v in c.items():
                if flow == "1" and tt == t and len(part) == 2 and part not in NOT_ORIGINS:
                    named[part] = triple(c, "EU27_2020", part, "1", t)
            listed = [0, 0, 0]
            for part, vals in sorted(named.items(), key=lambda kv: -kv[1][1]):
                if vals[1] >= 0.001 * total[1] and not part.startswith("Q"):
                    origin_rows.append((code, t, part, labels.get(part, part), *vals))
                    listed = [x + y for x, y in zip(listed, vals)]
            origin_rows.append((code, t, "OTHER", "Other origins, including not named", *[x - y for x, y in zip(total, listed)]))
            origin_rows.append((code, t, "TOTAL", "All origins outside the EU", *total))

        m = request(raw, f"{code}_annual_members.json", {
            "format": "JSON", "lang": "EN", "freq": "A", "reporter": MEMBERS, "flow": "1",
            "product": code, "indicators": IND, "time": ["2022", "2023", "2024", "2025"]})
        labels = m["dimension"]["partner"]["category"]["label"]
        c = cells(m)
        for rep in MEMBERS:
            for t in ("2022", "2023", "2024", "2025"):
                total = triple(c, rep, "EXT_EU27_2020", "1", t)
                china = triple(c, rep, "CN", "1", t)
                origins = {part: triple(c, rep, part, "1", t) for (r, part, f, i, tt) in c
                           if r == rep and tt == t and len(part) == 2 and part not in NOT_ORIGINS and not part.startswith("Q")}
                lead = max(origins.items(), key=lambda kv: kv[1][1], default=(None, (0, 0, 0)))
                member_rows.append((code, rep, t, *total, *china, lead[0] or "", labels.get(lead[0], "") if lead[0] else "",
                                    lead[1][1]))

    write("eu_trade_annual.csv", ("code", "period", "flow", "kg", "eur", "units", "china_kg", "china_eur", "china_units"), annual_rows)
    write("eu_imports_by_origin.csv", ("code", "year", "origin", "origin_name", "kg", "eur", "units"), origin_rows)
    write("member_imports.csv", ("code", "importer", "period", "kg", "eur", "units", "china_kg", "china_eur", "china_units",
                                 "leading_origin", "leading_origin_name", "leading_origin_eur"), member_rows)
    write("monthly_imports.csv", ("code", "importer", "month", "kg", "eur", "units", "china_kg", "china_eur", "china_units"), month_rows)

    shared = json.loads(SHARED.read_text(encoding="utf-8"))
    prod_rows = []
    for product in shared["products"]:
        for item in product["production"]:
            for year, block in item["years"].items():
                eu = block["eu27"]
                prod_rows.append((item["code"], item["dataset"], item["label"], year, "EU27_2020", eu["quantity"] if eu["quantity"] is not None else "",
                                  (eu["quantity_flag"] or "").strip(":"), eu.get("quantity_rounding_base") or "", eu["value_eur"] or "",
                                  (eu["value_flag"] or "").strip(":")))
                for member in block["members_published"]:
                    prod_rows.append((item["code"], item["dataset"], item["label"], year, member["country"],
                                      member["quantity"] if member["quantity"] is not None else "",
                                      (member["quantity_flag"] or "").strip(":"), "", member["value_eur"] if member["value_eur"] is not None else "",
                                      (member["value_flag"] or "").strip(":")))
                for country in block["members_confidential"]:
                    if not any(m["country"] == country for m in block["members_published"]):
                        prod_rows.append((item["code"], item["dataset"], item["label"], year, country, "", "C", "", "", "C"))
    seen, unique = set(), []
    for row in prod_rows:
        if row[:5] not in seen:
            seen.add(row[:5])
            unique.append(row)
    write("prodcom.csv", ("code", "dataset", "label", "year", "country", "quantity", "quantity_flag", "quantity_rounding_base",
                          "value_eur", "value_flag"), unique)
    print("Wrote", len(annual_rows), len(origin_rows), len(member_rows), len(month_rows), len(unique), "rows")


if __name__ == "__main__":
    main()
