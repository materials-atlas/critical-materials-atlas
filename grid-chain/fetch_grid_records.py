"""Refresh the Eurostat tables the transformer procurement page reads.

Downloads from Eurostat (Comext DS-045409 and PRODCOM DS-059358 and DS-059367), so the site build never calls it.
No key or account is needed. Usage, from the repository root:

    python grid-chain/fetch_grid_records.py --raw DIR

`--raw DIR` (required) is a folder outside the repository where Eurostat's responses are saved as received.
The script writes small derived tables into grid-chain/data/:

    comext_member_origin.json   imports by importing member state and declared origin, 2022-2025
    comext_monthly_members.json imports by importing member state, monthly, January 2024 to the latest month
    exposure_inputs_2025.json   the seven grid baskets of the supplier-exposure measure, 2024 and 2025
    prodcom_members.json        sold production by member state for the transformer and electrical-steel codes
"""

from __future__ import annotations

import json
import sys
import time
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
COMEXT = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
PRODCOM = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
ORIGINS = ("EXT_EU27_2020", "CN", "TR", "KR", "IN", "JP", "RU", "XS", "VN", "EG", "UA", "CH", "NO", "US", "AE", "BR")
LINES = {"goes": ("72251100", "72261100"), "cores": ("85049013",), "large": ("85042300",),
         "medium": ("85042210", "85042290"), "small": ("85042100",)}
EXPOSURE = {
    "transformers": {"cn8": ["85042100", "85042210", "85042290", "85042300"], "prodcom": ["27114120", "27114150", "27114180"]},
    "goes": {"cn8": ["72251100", "72261100"], "prodcom": ["24105310", "24105410"]},
    "cables": {"cn8": ["85446010", "85446090"], "prodcom": ["27321400"]},
    "switchgear": {"cn8": ["85351000", "85352100", "85352900", "85353010", "85353090", "85354000", "85359000"],
                   "prodcom": ["27121010", "27121020", "27121030", "27121041", "27121090"]},
    "switchboards": {"cn8": ["85372091", "85372099"], "prodcom": ["27123203", "27123205"]},
    "inverters": {"cn8": ["85044086"], "prodcom": ["27904155"]},
    "meters": {"cn8": ["90283011", "90283019", "90283090"], "prodcom": ["26516370"]},
}
PRODCOM_CODES = ("27114120", "27114150", "27114180", "24105310", "24105410")
INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")


def get(url, raw_dir, name):
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=180) as response:
                body = response.read()
            break
        except Exception:          # network hiccup: retry, then give up loudly
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    (raw_dir / name).write_bytes(body)
    with open(raw_dir / "requests.log", "a", encoding="utf-8", newline="\n") as log:
        log.write(f"{name}\t{url}\n")
    return json.loads(body)


def cells(dataset):
    sizes = dataset["size"]
    codes = [{i: c for c, i in dataset["dimension"][d]["category"]["index"].items()} for d in dataset["id"]]
    flags = dataset.get("status", {})
    out = {}
    for position, value in dataset["value"].items():
        index, coordinates = int(position), []
        for size, labels in reversed(list(zip(sizes, codes))):
            index, offset = divmod(index, size)
            coordinates.append(labels[offset])
        row = dict(zip(dataset["id"], reversed(coordinates)))
        row["value"], row["flag"] = value, flags.get(position)
        out[tuple(sorted((k, v) for k, v in row.items() if k not in ("value", "flag")))] = row
    return list(out.values())


def comext(raw_dir, name, **params):
    query = urlencode({"format": "JSON", "lang": "EN", **params}, doseq=True)
    return get(f"{COMEXT}?{query}", raw_dir, name)


def kg(value):
    return int(Decimal(str(value)) * 100)


def member_origin(raw_dir):
    out = {}
    for key, codes in LINES.items():
        data = comext(raw_dir, f"comext_members_{key}.json", freq="A", reporter=MEMBERS, flow="1", product=codes,
                      partner=ORIGINS, indicators=INDICATORS, time=("2022", "2023", "2024", "2025"))
        table = {}
        for row in cells(data):
            slot = table.setdefault(row["reporter"], {}).setdefault(row["partner"], {}).setdefault(row["time"], {"kg": 0, "eur": 0, "su": 0})
            if row["indicators"] == "VALUE_IN_EUROS":
                slot["eur"] += int(row["value"])
            elif row["indicators"] == "QUANTITY_IN_100KG":
                slot["kg"] += kg(row["value"])
            else:
                slot["su"] += int(row["value"])
        out[key] = {"lines": list(codes), "updated": data["updated"], "importers": table}
    return out


def monthly_members(raw_dir):
    months = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13)]
    out = {}
    for key in ("large", "cores", "goes"):
        data = comext(raw_dir, f"comext_monthly_{key}.json", freq="M", reporter=MEMBERS + ["EU27_2020"], flow="1",
                      product=LINES[key], partner=("EXT_EU27_2020", "CN", "TR"), indicators=INDICATORS[:2], time=months)
        table = {}
        for row in cells(data):
            slot = table.setdefault(row["reporter"], {}).setdefault(row["partner"], {}).setdefault(row["time"], {"kg": 0, "eur": 0})
            if row["indicators"] == "VALUE_IN_EUROS":
                slot["eur"] += int(row["value"])
            else:
                slot["kg"] += kg(row["value"])
        out[key] = {"lines": list(LINES[key]), "updated": data["updated"], "importers": table}
    return out


def exposure_trade(raw_dir):
    out = {}
    for key, spec in EXPOSURE.items():
        data = comext(raw_dir, f"comext_exposure_{key}.json", freq="A", reporter="EU27_2020", flow=("1", "2"),
                      product=spec["cn8"], partner=("EXT_EU27_2020", "CN", "GB", "XI"),
                      indicators=("VALUE_IN_EUROS", "QUANTITY_IN_100KG"), time=("2024", "2025"))
        sums = {}
        for row in cells(data):
            name = f'{row["flow"]}|{row["partner"]}|{row["indicators"]}|{row["time"]}'
            sums[name] = sums.get(name, 0) + row["value"]
        out[key] = {"cn8": spec["cn8"], "updated": data["updated"], "sums": sums}
    return out


def prodcom(raw_dir, dataset, years, reporters, codes, tag):
    query = urlencode({"format": "JSON", "lang": "EN", "freq": "A", "reporter": reporters, "product": codes,
                       "indicators": ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE"),
                       "time": years}, doseq=True)
    data = get(f"{PRODCOM}{dataset}?{query}", raw_dir, f"prodcom_{dataset}_{tag}.json")
    table = {}
    for row in cells(data):
        table.setdefault(row["product"], {}).setdefault(row["reporter"], {}).setdefault(row["time"], {})[row["indicators"]] = row["value"]
    return {"dataset": dataset, "updated": data["updated"], "values": table}


def main():
    if "--raw" not in sys.argv:
        raise SystemExit("give --raw DIR, a folder outside the repository for Eurostat's responses")
    raw_dir = Path(sys.argv[sys.argv.index("--raw") + 1]).resolve()
    if HERE.parent in raw_dir.parents:
        raise SystemExit("the raw folder must be outside the repository")
    raw_dir.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(exist_ok=True)
    stamp = time.strftime("%Y-%m-%d")

    def write(name, payload):
        (DATA / name).write_text(json.dumps({"fetched": stamp, **payload}, ensure_ascii=False, indent=1) + "\n",
                                 encoding="utf-8", newline="\n")

    write("comext_member_origin.json", {"dataset": "Eurostat Comext DS-045409", "flow": "imports from outside the EU",
                                        "units": {"kg": "net mass", "eur": "statistical value", "su": "supplementary unit (number of items where the line has one)"},
                                        "products": member_origin(raw_dir)})
    write("comext_monthly_members.json", {"dataset": "Eurostat Comext DS-045409", "flow": "imports from outside the EU",
                                          "products": monthly_members(raw_dir)})
    exposure_codes = sorted({c for spec in EXPOSURE.values() for c in spec["prodcom"]})
    write("exposure_inputs_2025.json", {
        "dataset_trade": "Eurostat Comext DS-045409", "dataset_production": "Eurostat PRODCOM DS-059367",
        "components": EXPOSURE, "trade": exposure_trade(raw_dir),
        "production": prodcom(raw_dir, "DS-059367", ("2024", "2025"), ("EU27_2020",), exposure_codes, "exposure"),
        "production_previous_list": prodcom(raw_dir, "DS-059358", ("2024",), ("EU27_2020",), exposure_codes, "exposure"),
    })
    write("prodcom_members.json", {
        "new_list": prodcom(raw_dir, "DS-059367", ("2021", "2022", "2023", "2024", "2025"), ["EU27_2020"] + MEMBERS, PRODCOM_CODES, "members"),
        "previous_list": prodcom(raw_dir, "DS-059358", ("2019", "2020", "2021", "2022", "2023", "2024"), ["EU27_2020"] + MEMBERS, PRODCOM_CODES, "members"),
    })
    print("Wrote four tables in", DATA)


if __name__ == "__main__":
    main()
