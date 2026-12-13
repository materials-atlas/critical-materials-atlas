"""Fetch the Eurostat figures for the dated 2025 addendum to the supplier-exposure study.

Network fetcher: the site runner must never run it. It asks the Eurostat Comext dissemination API for

  * sold production for 2025 (DS-059367, the Prodcom dataset that carries reference year 2025) and for
    2024 (DS-059358, the dataset named in the filing), for every Prodcom code locked in the filing, for the
    EU27 and each member state, with Eurostat's flags and rounding bases;
  * annual trade for 2024 and 2025 (DS-045409) for every CN8 line locked in the filing and for
    CN 8504 90 13 (steel laminations and cores for transformers), by declaring member state, for imports
    from outside the EU, from China, from the United Kingdom (GB and XI) and for exports.

The full responses are saved in the directory given with --raw (keep it outside the repository). Only the
observations the addendum uses are written to eu-grid-supply/addendum_2025/eurostat_api.json.
Usage: python eu-grid-supply/fetch_addendum_2025.py --raw <directory> [--from-raw]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
OUT = HERE / "addendum_2025" / "eurostat_api.json"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
PRODCOM = ["27114120", "27114150", "27114180", "24105310", "24105410", "27321400", "27121010", "27121020",
           "27121030", "27121041", "27121090", "27123203", "27123205", "27904155", "26516370"]
CN8 = ["85042100", "85042210", "85042290", "85042300", "72251100", "72261100", "85446010", "85446090",
       "85351000", "85352100", "85352900", "85353010", "85353090", "85354000", "85359000", "85372091",
       "85372099", "85044086", "90283011", "90283019", "90283090", "85049013"]
PRODUCTION_INDICATORS = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG")
TRADE_INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")
PARTNERS = ("EXT_EU27_2020", "CN", "GB", "XI")
MEMBER_STATES = ("AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT",
                 "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK")
KEEP = ("EU27_2020",) + MEMBER_STATES


def get(dataset, raw, name, offline=False, **filters):
    if offline:
        return json.loads((raw / f"{name}.json").read_bytes())
    query = urlencode({"format": "JSON", "lang": "EN", "freq": "A", **filters}, doseq=True)
    request = Request(f"{API}{dataset}?{query}", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urlopen(request, timeout=180) as response:
            body = response.read()
    except HTTPError as error:
        body = error.read()
    (raw / f"{name}.json").write_bytes(body)
    time.sleep(1.5)
    return json.loads(body)


def observations(d):
    """Unpack the JSON-stat sparse index in the published dimension order."""
    if "value" not in d:
        return
    labels = [{i: code for code, i in d["dimension"][dim]["category"]["index"].items()} for dim in d["id"]]
    for index, value in d["value"].items():
        index, coords = int(index), []
        for size, lab in reversed(list(zip(d["size"], labels))):
            index, offset = divmod(index, size)
            coords.append(lab[offset])
        yield dict(zip(d["id"], reversed(coords))), value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--from-raw", action="store_true", help="rebuild the extract from responses already saved")
    args = parser.parse_args()
    off = args.from_raw
    args.raw.mkdir(parents=True, exist_ok=True)
    out = {"production": {}, "production_labels": {}, "production_refused": {}, "trade": [], "trade_labels": {},
           "updated": {}, "dataset_labels": {}, "not_filed_code_2025": {}}
    for dataset, year in (("DS-059367", "2025"), ("DS-059358", "2024")):
        for code in PRODCOM:
            d = get(dataset, args.raw, f"prodcom_{dataset}_{year}_{code}", off, product=code,
                    indicators=PRODUCTION_INDICATORS, time=year)
            if not d.get("value"):
                # Ask once more, for any year: an empty product dimension means the code is not in the dataset.
                again = get(dataset, args.raw, f"prodcom_{dataset}_{year}_{code}_repeat", off, product=code,
                            reporter="EU27_2020", indicators="PRODVAL")
                out["production_refused"][f"{dataset}/{year}/{code}"] = {
                    "first_response": d.get("error") or {"values": d.get("value"), "size": d.get("size")},
                    "repeat_without_year": {
                        "product_dimension_size": again.get("size", [None] * 3)[2] if "size" in again else None,
                        "values": again.get("value", {})}}
                continue
            out["updated"][dataset] = d.get("updated")
            out["dataset_labels"][dataset] = d.get("label")
            out["production_labels"].setdefault(dataset, {}).update(d["dimension"]["product"]["category"]["label"])
            for row, value in observations(d):
                if row["reporter"] not in KEEP:
                    continue
                cell = out["production"].setdefault(year, {}).setdefault(code, {}).setdefault(row["reporter"], {})
                cell[row["indicators"]] = value
    # The Prodcom code that carries the filed inverter description in DS-059367. It is not a filed code and
    # the addendum does not use it in any share; it is fetched only so that the page can say what exists.
    d = get("DS-059367", args.raw, "prodcom_DS-059367_2025_27115032", off, product="27115032",
            reporter="EU27_2020", indicators=PRODUCTION_INDICATORS, time="2025")
    out["not_filed_code_2025"] = {"code": "27115032", "label": d["dimension"]["product"]["category"]["label"]["27115032"],
                                  "EU27_2020": {row["indicators"]: v for row, v in observations(d)}}
    for code in CN8:
        d = get("DS-045409", args.raw, f"comext_{code}", off, product=code, partner=PARTNERS, flow=("1", "2"),
                indicators=TRADE_INDICATORS, time=("2024", "2025"))
        out["updated"]["DS-045409"] = d.get("updated")
        out["dataset_labels"]["DS-045409"] = d.get("label")
        out["trade_labels"].update(d["dimension"]["product"]["category"]["label"])
        for row, value in observations(d):
            if row["reporter"] not in KEEP or (row["reporter"] != "EU27_2020" and row["flow"] != "1"):
                continue
            out["trade"].append({"code": row["product"], "year": row["time"], "flow": row["flow"],
                                 "member_state": row["reporter"], "origin": row["partner"],
                                 "indicator": row["indicators"], "value": value})
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT.relative_to(HERE.parent), len(out["trade"]), "trade cells;",
          "refused:", sorted(out["production_refused"]))


if __name__ == "__main__":
    main()
