"""Download the Eurostat records behind the titanium study and rebuild the trade and PRODCOM tables in data/.

Network, no key. Raw JSON-stat responses go to RAW_DIR (keep it outside the repository); the derived tables
are written to OUT_DIR (default: the data/ folder beside this script). Columns: importer, origin, destination,
kg, eur; no table pairs a reporting country with a partner column.

Usage: python fetch_titanium_comext.py RAW_DIR [OUT_DIR]

Lines read (Combined Nomenclature, 8 digits): 2614 00 00 titanium ores and concentrates; 2620 99 60 slag, ash and
residues containing mainly titanium; 2823 00 00 titanium oxides; 3206 11 00 and 3206 19 00 pigments and preparations
based on titanium dioxide (80% or more, and less); 7202 91 00 ferro-titanium. The titanium metal lines (8108) are
copied from the aerospace study tables so that both studies print the same figures; this script also downloads
them into RAW_DIR, to show whether a later Eurostat update revised them (see data/README.md).

PRODCOM (sold production): 07291930 titanium ores and concentrates; 20121150 titanium oxides (kg of TiO2); 20122415
pigments and preparations based on titanium dioxide with 80% or more TiO2 (kg of TiO2); 20122419 the same with less;
24101255 ferro-titanium; 24453041 and 24453042 titanium metal. Goods headings for titanium dioxide and titanium inside
goods: 3207, 3208, 3209, 3210, 3212, 3215, 4811, 8411, 8807, 9021.
"""
import csv
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
OWN = ["26140000", "26209960", "28230000", "32061100", "32061900", "72029100"]
METAL = ["81082000", "81083000", "81089030", "81089050", "81089060", "81089090"]
GOODS = ["3208", "3209", "3210", "3212", "3215", "3207", "4811", "8411", "8807", "9021"]
EU27 = ["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
        "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"]
MONTHS = [f"{y}-{m:02d}" for y in range(2019, 2027) for m in range(1, 13)]
YEARS = [str(y) for y in range(2015, 2026)]
IND = ["QUANTITY_IN_100KG", "VALUE_IN_EUROS"]
PRODCOM = ["07291930", "20121150", "20122415", "20122419", "24101255", "24453041", "24453042"]
PRODCOM_REPORTERS = ["EU27_2020"] + EU27 + ["NO", "GB"]
PRODCOM_IND = ["PRODQNT", "QNTUNIT", "PRODVAL", "PQNTFLAG", "PVALFLAG"]


def get(raw, name, dataset, params, tries=4):
    path = os.path.join(raw, name + ".json")
    if not os.path.exists(path):
        url = API + dataset + "?" + urlencode(params, doseq=True)
        for attempt in range(tries):
            try:
                with urlopen(url, timeout=300) as response:
                    body = response.read()
                break
            except (HTTPError, URLError, TimeoutError) as err:
                if isinstance(err, HTTPError) and err.code in (400, 404, 413):
                    raise
                if attempt == tries - 1:
                    raise
                time.sleep(20 * (attempt + 1))
        with open(path, "wb") as handle:
            handle.write(body)
        with open(os.path.join(raw, "requests.log"), "a", encoding="utf-8") as log:
            log.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\t" + name + "\t" + url + "\n")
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


def outside(code):
    return len(code) == 2 and code not in EU27


def label_of(partner):
    return "extra-EU" if partner == "EXT_EU27_2020" else partner


def main(raw, out_dir):
    os.makedirs(raw, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    annual, origin, dest, importer, monthly, monthly_ms, updates = [], [], [], [], [], [], {}
    for code in OWN + METAL:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": IND}
        own = code in OWN
        for flow, label in (("1", "import"), ("2", "export")):
            d = get(raw, f"{code}_EU_{label}_A", "DS-045409",
                    {**base, "freq": "A", "reporter": "EU27_2020", "flow": flow, "time": YEARS})
            updates[code] = d.get("updated", "")
            if not own:
                continue
            for key, v in cells(d).items():
                k = dict(key)
                kg, eur = kg_eur(v)
                if kg is None:
                    continue
                if k["partner"] == "EXT_EU27_2020":
                    annual.append(dict(line=code, flow=label, year=k["time"], kg=kg, eur=eur))
                elif outside(k["partner"]) and (kg or eur):
                    if label == "import":
                        origin.append(dict(line=code, origin=k["partner"], year=k["time"], kg=kg, eur=eur))
                    else:
                        dest.append(dict(line=code, destination=k["partner"], year=k["time"], kg=kg, eur=eur))
        d = get(raw, f"{code}_EU_import_M", "DS-045409",
                {**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "time": MONTHS})
        if not own:
            continue
        for key, v in cells(d).items():
            k = dict(key)
            kg, eur = kg_eur(v)
            if kg is None or not (kg or eur):
                continue
            if k["partner"] == "EXT_EU27_2020" or outside(k["partner"]):
                monthly.append(dict(line=code, origin=label_of(k["partner"]), month=k["time"], kg=kg, eur=eur))
        for year in YEARS[4:]:
            d = get(raw, f"{code}_MS_import_A_{year}", "DS-045409",
                    {**base, "freq": "A", "reporter": EU27, "flow": "1", "time": [year]})
            for key, v in cells(d).items():
                k = dict(key)
                kg, eur = kg_eur(v)
                if kg is None or not (kg or eur):
                    continue
                if k["partner"] == "EXT_EU27_2020" or outside(k["partner"]):
                    importer.append(dict(line=code, importer=k["reporter"], origin=label_of(k["partner"]),
                                         year=k["time"], kg=kg, eur=eur))
        if code in ("32061100", "28230000"):
            for year in range(2022, 2027):
                months = [f"{year}-{m:02d}" for m in range(1, 13)]
                d = get(raw, f"{code}_MS_import_M_{year}", "DS-045409",
                        {**base, "freq": "M", "reporter": EU27, "partner": ["EXT_EU27_2020", "CN"], "flow": "1",
                         "time": months})
                for key, v in cells(d).items():
                    k = dict(key)
                    kg, eur = kg_eur(v)
                    if kg is None or not (kg or eur):
                        continue
                    monthly_ms.append(dict(line=code, importer=k["reporter"], origin=label_of(k["partner"]),
                                           month=k["time"], kg=kg, eur=eur))
    goods = []
    for code in GOODS:
        d = get(raw, f"{code}_EU_import_A", "DS-045409",
                {"format": "JSON", "lang": "EN", "product": code, "indicators": IND, "freq": "A",
                 "reporter": "EU27_2020", "flow": "1", "time": ["2023", "2024", "2025"]})
        for key, v in cells(d).items():
            k = dict(key)
            kg, eur = kg_eur(v)
            if kg is None or not (kg or eur):
                continue
            if k["partner"] in ("EXT_EU27_2020", "CN"):
                goods.append(dict(heading=code, origin=label_of(k["partner"]), year=k["time"], kg=kg, eur=eur))
    prod = []
    for dataset, years in (("DS-059358", [str(y) for y in range(2015, 2025)]), ("DS-059367", ["2025"])):
        for code in PRODCOM:
            try:
                d = get(raw, f"{dataset}_{code}", dataset, {"format": "JSON", "lang": "EN", "freq": "A",
                                                            "reporter": PRODCOM_REPORTERS, "product": code,
                                                            "indicators": PRODCOM_IND, "time": years})
            except HTTPError:
                continue
            updates[dataset] = d.get("updated", "")
            labels = d.get("dimension", {}).get("product", {}).get("category", {}).get("label", {})
            if code not in labels or not d.get("value"):
                continue
            label = labels[code]
            for key, v in cells(d).items():
                k = dict(key)
                if v.get("QNTUNIT") is None:
                    continue
                q, val = v.get("PRODQNT"), v.get("PRODVAL")
                prod.append(dict(code=code, label=label, country="EU27" if k["reporter"] == "EU27_2020" else k["reporter"],
                                 year=k["time"], quantity="" if q is None else int(q), unit=v.get("QNTUNIT"),
                                 quantity_flag=v.get("PQNTFLAG") or "", value_eur="" if val is None else int(val),
                                 value_flag=v.get("PVALFLAG") or "", dataset=dataset))
    order = lambda keys: (lambda r: tuple(str(r[k]) for k in keys))  # noqa: E731
    write(out_dir, "eu_trade_annual.csv", sorted(annual, key=order(["line", "flow", "year"])),
          ["line", "flow", "year", "kg", "eur"])
    write(out_dir, "eu_imports_by_origin.csv", sorted(origin, key=order(["line", "origin", "year"])),
          ["line", "origin", "year", "kg", "eur"])
    write(out_dir, "eu_exports_by_destination.csv", sorted(dest, key=order(["line", "destination", "year"])),
          ["line", "destination", "year", "kg", "eur"])
    write(out_dir, "eu_imports_by_importer.csv", sorted(importer, key=order(["line", "importer", "origin", "year"])),
          ["line", "importer", "origin", "year", "kg", "eur"])
    write(out_dir, "eu_imports_monthly.csv", sorted(monthly, key=order(["line", "origin", "month"])),
          ["line", "origin", "month", "kg", "eur"])
    write(out_dir, "eu_pigment_monthly_by_importer.csv",
          sorted(monthly_ms, key=order(["line", "importer", "origin", "month"])),
          ["line", "importer", "origin", "month", "kg", "eur"])
    write(out_dir, "eu_goods_imports.csv", sorted(goods, key=order(["heading", "origin", "year"])),
          ["heading", "origin", "year", "kg", "eur"])
    write(out_dir, "prodcom_sold_production.csv", sorted(prod, key=order(["code", "country", "year"])),
          ["code", "label", "country", "year", "quantity", "unit", "quantity_flag", "value_eur", "value_flag", "dataset"])
    with open(os.path.join(out_dir, "eurostat_updates.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(updates, handle, indent=1, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
