"""Turn the cached Comext responses into the small import tables the page reads.

Reads files outside the repository, so it is not part of the site build. Run by hand after
`fetch_comext_lines.py`:

    python data-centre-chain/pull_comext_tables.py --cache DIR

Writes `data/eu_imports.json`: for each customs line in `data/lines.json`, EU-27 imports from
outside the EU (net mass in kg, value in euros, supplementary quantity) for 2022 to 2025, the
five leading declared origins and the five leading importing member states in 2025 (by value),
exports to outside the EU, and the monthly import value for every month published from
January 2024. It stops if the declared origins do not add up to the published extra-EU total,
or if the member states do not add up to the EU-27 total.
"""

from __future__ import annotations

import argparse
from decimal import Decimal
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINES = HERE / "data" / "lines.json"
OUT = HERE / "data" / "eu_imports.json"
MEMBERS = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
INTRA_SPECIAL = {"QR", "QV", "QY"}
UNNAMED = {"QP", "QQ", "QS", "QU", "QW", "QX", "QZ"}
EXTRA = "EXT_EU27_2020"
YEAR = "2025"


def cells(dataset):
    """Yield (coordinates, value) for every published cell of a JSON-stat response."""
    ids, sizes = dataset["id"], dataset["size"]
    index = {dim: {pos: code for code, pos in dataset["dimension"][dim]["category"]["index"].items()} for dim in ids}
    for flat, value in dataset["value"].items():
        flat, coords = int(flat), {}
        for dim, size in zip(reversed(ids), reversed(sizes)):
            flat, pos = divmod(flat, size)
            coords[dim] = index[dim][pos]
        yield coords, value


def table(dataset):
    """{(reporter, flow, period): {partner: {kg, eur, su}}}"""
    out = {}
    for c, value in cells(dataset):
        cell = out.setdefault((c["reporter"], c["flow"], c["time"]), {}).setdefault(c["partner"], {"kg": 0, "eur": 0, "su": 0})
        if c["indicators"] == "QUANTITY_IN_100KG":
            cell["kg"] = int(Decimal(str(value)) * 100)
        elif c["indicators"] == "VALUE_IN_EUROS":
            cell["eur"] = int(value)
        elif c["indicators"] == "SUPPLEMENTARY_QUANTITY":
            cell["su"] = int(value)
    return out


def countries(partners, where):
    named = {code: cell for code, cell in partners.items()
             if len(code) == 2 and code not in MEMBERS and code not in INTRA_SPECIAL}
    total = partners.get(EXTRA, {"kg": 0, "eur": 0, "su": 0})
    for key in ("kg", "eur", "su"):
        summed = sum(cell[key] for cell in named.values())
        if abs(summed - total[key]) > 1e-6 * max(1, total[key]):
            raise SystemExit(f"{where}: origins sum to {summed} {key}, published extra-EU total is {total[key]}")
    return named, total


def load(cache, name):
    path = cache / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def build(cache):
    lines = json.loads(LINES.read_text(encoding="utf-8"))["lines"]
    out = {"source": "Eurostat Comext DS-045409, EU trade since 1988 by HS2-4-6 and CN8; read 13 December 2026",
           "basis": "EU-27 imports from outside the EU by declared origin; member states as importers of goods from outside the EU",
           "lines": {}}
    for line in lines:
        code = line["code"]
        eu = load(cache, f"{code}_annual_eu.json")
        if eu is None:
            raise SystemExit(f"{code}: annual response missing from the cache")
        data = table(eu)
        record = {"years": {}, "exports": {}}
        names = {k: v for k, v in eu["dimension"]["partner"]["category"]["label"].items()}
        for (reporter, flow, period), partners in sorted(data.items()):
            named, total = countries(partners, f"{code} {flow} {period}")
            if flow == "1":
                ranked = sorted(((cell["eur"], origin) for origin, cell in named.items() if origin not in UNNAMED), reverse=True)
                record["years"][period] = {
                    **total,
                    "origins": [{"origin": origin, "name": names[origin], "eur": eur, "kg": named[origin]["kg"],
                                 "su": named[origin]["su"]} for eur, origin in ranked[:6]],
                    "china": named.get("CN", {"kg": 0, "eur": 0, "su": 0}),
                    "us": named.get("US", {"kg": 0, "eur": 0, "su": 0}),
                }
            else:
                record["exports"][period] = total
        members = load(cache, f"{code}_annual_members.json")
        if members is not None and YEAR in record["years"]:
            mdata = table(members)
            rows = []
            for (reporter, flow, period), partners in mdata.items():
                if period != YEAR or flow != "1":
                    continue
                named, total = countries(partners, f"{code} {reporter} {period}")
                lead = max(((cell["eur"], origin) for origin, cell in named.items() if origin not in UNNAMED), default=(0, None))
                rows.append({"importer": reporter, "eur": total["eur"], "kg": total["kg"], "su": total["su"],
                             "lead_origin": lead[1], "lead_origin_eur": lead[0]})
            summed = sum(row["eur"] for row in rows)
            eu_total = record["years"][YEAR]["eur"]
            if abs(summed - eu_total) > max(2, 1e-6 * eu_total):
                raise SystemExit(f"{code}: member states sum to {summed} euros, EU-27 total is {eu_total}")
            record["members"] = sorted(rows, key=lambda row: -row["eur"])[:6]
            record["members_with_imports"] = sum(1 for row in rows if row["eur"] > 0)
        monthly = load(cache, f"{code}_monthly_eu.json")
        if monthly is not None:
            mdata = table(monthly)
            record["monthly"] = {period: partners.get(EXTRA, {"eur": 0})["eur"]
                                 for (reporter, flow, period), partners in sorted(mdata.items())}
        out["lines"][code] = record
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(out['lines'])} lines")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--cache", required=True)
    args = parser.parse_args(argv)
    build(Path(args.cache).resolve())


if __name__ == "__main__":
    main()
