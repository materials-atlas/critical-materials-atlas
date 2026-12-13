"""Download the Eurostat records behind the aerospace study and rebuild the trade and PRODCOM tables in data/.

Network, no key. Raw JSON-stat responses go to RAW_DIR (keep it outside the repository); the derived tables
are written to OUT_DIR (default: this study's data/ folder). Columns: importer, origin, destination, kg, eur;
no table pairs `reporter` with `partner`.

Usage: python fetch_aerospace_records.py RAW_DIR [OUT_DIR]

Tables typed from documents (sponge_usgs.csv, deliveries.csv, ge_engine_units.csv, episode_events.csv) are not
rebuilt here; data/README.md says where each comes from.
"""
import csv
import json
import os
import sys
import time
from urllib.parse import urlencode
from urllib.request import urlopen

API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
TI = ["81082000", "81083000", "81089030", "81089050", "81089060", "81089090"]
CODES = TI + ["81124190"]
EU27 = ["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
        "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"]
PARTNERS = ["EXT_EU27_2020", "RU", "KZ", "JP", "CN", "SA", "US", "UA", "GB", "BY", "CH", "IN", "TR", "AM", "KR"]
MONTHLY_ORIGINS = {"EXT_EU27_2020", "RU", "SA", "JP", "CN", "KZ", "US"}
MONTHS = [f"{y}-{m:02d}" for y in range(2019, 2027) for m in range(1, 13)]
YEARS = [str(y) for y in range(2015, 2026)]
IND = ["QUANTITY_IN_100KG", "VALUE_IN_EUROS"]
PRODCOM = ["24453041", "24453042", "24453043", "24453097"]
PRODCOM_REPORTERS = ["EU27_2020", "AT", "BE", "CZ", "DE", "ES", "FR", "IT", "NL", "PL", "RO", "SE", "HU", "SK", "SI",
                     "PT", "IE", "FI", "DK", "EE"]
PRODCOM_IND = ["PRODQNT", "QNTUNIT", "PRODVAL", "PQNTFLAG", "PVALFLAG"]


def get(raw, name, dataset, params):
    path = os.path.join(raw, name + ".json")
    if not os.path.exists(path):
        url = API + dataset + "?" + urlencode(params, doseq=True)
        with urlopen(url, timeout=180) as response:
            body = response.read()
        with open(path, "wb") as handle:
            handle.write(body)
        time.sleep(1.5)
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def cells(d):
    """JSON-stat to a dict {(dimension values...): {indicator: value}}."""
    ids, sizes = d["id"], d["size"]
    labels = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
    out = {}
    for pos, val in d["value"].items():
        idx, coord = int(pos), []
        for size, lab in zip(reversed(sizes), reversed(labels)):
            idx, off = divmod(idx, size)
            coord.append(lab[off])
        r = dict(zip(ids, reversed(coord)))
        ind = r.pop("indicators")
        out.setdefault(tuple(sorted(r.items())), {})[ind] = val
    return out


def kg_eur(v):
    q = v.get("QUANTITY_IN_100KG")
    e = v.get("VALUE_IN_EUROS")
    return (None if q is None else round(q * 100)), ("" if e is None else round(e))


def write(out_dir, name, rows, fields):
    with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as handle:
        w = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(raw, out_dir):
    os.makedirs(raw, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    annual, origin, importer, monthly, scrap = [], [], [], [], []
    for code in CODES:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": IND}
        for flow, label in (("1", "import"), ("2", "export")):
            d = get(raw, f"{code}_EU_{label}_A", "DS-045409",
                    {**base, "freq": "A", "reporter": "EU27_2020", "flow": flow, "time": YEARS})
            for key, v in cells(d).items():
                k = dict(key)
                kg, eur = kg_eur(v)
                if kg is None:
                    continue
                if k["partner"] == "EXT_EU27_2020":
                    annual.append(dict(line=code, flow=label, year=k["time"], kg=kg, eur=eur))
                elif label == "import" and len(k["partner"]) == 2 and k["partner"] not in EU27:
                    origin.append(dict(line=code, origin=k["partner"], year=k["time"], kg=kg, eur=eur))
                elif label == "export" and code == "81083000" and k["time"] in ("2019", "2021", "2023", "2024", "2025"):
                    dest = "intra-EU" if k["partner"] == "INT_EU27_2020" else k["partner"]
                    scrap.append(dict(line=code, destination=dest, year=k["time"], kg=kg, eur=eur))
            if label == "export" and code == "81083000":
                for key, v in cells(d).items():
                    k = dict(key)
                    kg, eur = kg_eur(v)
                    if k["partner"] == "EXT_EU27_2020" and kg is not None and k["time"] in ("2019", "2021", "2023", "2024", "2025"):
                        scrap.append(dict(line=code, destination="extra-EU", year=k["time"], kg=kg, eur=eur))
        if code not in TI:
            continue
        d = get(raw, f"{code}_EU_import_M", "DS-045409",
                {**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "time": MONTHS})
        for key, v in cells(d).items():
            k = dict(key)
            kg, eur = kg_eur(v)
            if kg is not None and k["partner"] in MONTHLY_ORIGINS:
                monthly.append(dict(line=code, origin="extra-EU" if k["partner"] == "EXT_EU27_2020" else k["partner"],
                                    month=k["time"], kg=kg, eur=eur))
        d = get(raw, f"{code}_MS_import_A", "DS-045409",
                {**base, "freq": "A", "reporter": EU27, "partner": PARTNERS, "flow": "1", "time": YEARS[4:]})
        for key, v in cells(d).items():
            k = dict(key)
            kg, eur = kg_eur(v)
            if kg is not None:
                importer.append(dict(line=code, importer=k["reporter"],
                                     origin="extra-EU" if k["partner"] == "EXT_EU27_2020" else k["partner"],
                                     year=k["time"], kg=kg, eur=eur))
    prod = []
    for dataset, years in (("DS-059358", [str(y) for y in range(2015, 2025)]), ("DS-059367", ["2025"])):
        for code in PRODCOM:
            d = get(raw, f"{dataset}_{code}", dataset, {"format": "JSON", "lang": "EN", "freq": "A",
                                                        "reporter": PRODCOM_REPORTERS, "product": code,
                                                        "indicators": PRODCOM_IND, "time": years})
            labels = d.get("dimension", {}).get("product", {}).get("category", {}).get("label", {})
            if code not in labels or not d.get("value"):
                continue  # the code is not in this dataset (24453043 ended in 2021)
            label = labels[code]
            for key, v in cells(d).items():
                k = dict(key)
                if v.get("QNTUNIT") is None:
                    continue
                q, val = v.get("PRODQNT"), v.get("PRODVAL")
                prod.append(dict(code=code, label=label, country="EU27" if k["reporter"] == "EU27_2020" else k["reporter"],
                                 year=k["time"], kg="" if q is None else int(q), kg_flag=v.get("PQNTFLAG") or "",
                                 value_eur="" if val is None else int(val), value_flag=v.get("PVALFLAG") or "",
                                 dataset=dataset))
    order = lambda keys: (lambda r: tuple(str(r[k]) for k in keys))  # noqa: E731
    write(out_dir, "eu_trade_annual.csv", sorted(annual, key=order(["line", "flow", "year"])), ["line", "flow", "year", "kg", "eur"])
    write(out_dir, "eu_imports_by_origin.csv", sorted(origin, key=order(["line", "origin", "year"])), ["line", "origin", "year", "kg", "eur"])
    write(out_dir, "eu_imports_by_importer.csv", sorted(importer, key=order(["line", "importer", "origin", "year"])),
          ["line", "importer", "origin", "year", "kg", "eur"])
    write(out_dir, "eu_imports_monthly.csv", sorted(monthly, key=order(["line", "origin", "month"])), ["line", "origin", "month", "kg", "eur"])
    write(out_dir, "eu_scrap_exports_by_destination.csv", sorted(scrap, key=order(["year", "destination"])),
          ["line", "destination", "year", "kg", "eur"])
    write(out_dir, "prodcom_sold_production.csv", sorted(prod, key=order(["code", "country", "year"])),
          ["code", "label", "country", "year", "kg", "kg_flag", "value_eur", "value_flag", "dataset"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
