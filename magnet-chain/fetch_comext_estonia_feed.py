"""Download Estonia's imports of rare-earth compounds, rare-earth metal and three neighbouring lines, by origin.

The tables feed the two sections on the feed of the plants at Sillamäe and Narva added on 23 December 2026.
Downloads from Eurostat, so the site build never calls it. No key or account is needed. Usage, from the
repository root:

    python magnet-chain/fetch_comext_estonia_feed.py [--raw FOLDER] [--from-dir FOLDER]

`--raw FOLDER` (a folder outside this repository) also keeps each response as received. `--from-dir FOLDER`
rebuilds the tables from responses kept earlier, without the network. The script imports nothing from this
folder, so it can run isolated from it.

Writes data/estonia_feed_monthly.csv, data/estonia_feed_annual.csv and data/estonia_feed_meta.json.
"""

from __future__ import annotations

import csv
from decimal import Decimal
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlencode
from urllib.request import urlopen

API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
DATA = Path(__file__).resolve().with_name("data")
BOTH = ["QUANTITY_IN_100KG", "VALUE_IN_EUROS"]


def months(first, last):
    return [f"{year}-{month:02d}" for year in range(first, last + 1) for month in range(1, 13)]


# Reporter Estonia, flow 1 (imports). Each query is kept as sent, so that saved responses can be reused.
QUERIES = {
    "ee_2846_monthly_2022_2026": {
        "freq": "M", "partner": ["RU", "EXT_EU27_2020"], "product": ["2846", "28461000"],
        "indicators": BOTH, "time": months(2022, 2026)},
    "ee_metal_compounds_allpartners_2024_2026": {
        "freq": "M", "partner": None,
        "product": ["280530", "2846", "28053029", "28053031", "28053010", "28053090", "28053080", "28053021", "28053039", "28053040"],
        "indicators": BOTH, "time": months(2024, 2026)},
    "ee_china_metal_alloy_magnets_2024_2026": {
        "freq": "M", "partner": ["CN", "EXT_EU27_2020", "VN", "TH"],
        "product": ["280530", "28053010", "28053029", "28053031", "72029980", "85051110", "85051190", "85051990", "850511", "850519"],
        "indicators": BOTH, "time": months(2024, 2026)},
    "ee_2846_280530_allpartners_annual_2017_2025": {
        "freq": "A", "partner": None, "product": ["2846", "280530"],
        "indicators": ["QUANTITY_IN_100KG"], "time": [str(year) for year in range(2017, 2026)]},
}


def url_of(query):
    params = {"format": "JSON", "lang": "EN", "freq": query["freq"], "reporter": "EE", "flow": "1",
              "product": query["product"], "indicators": query["indicators"], "time": query["time"]}
    if query["partner"]:
        params["partner"] = query["partner"]
    # the order of the parameters is the order in which the saved responses were requested
    order = ["format", "lang", "freq", "reporter", "partner", "flow", "product", "indicators", "time"]
    return f"{API}?{urlencode([(key, params[key]) for key in order if key in params], doseq=True)}"


def download(url):
    for attempt in range(5):
        try:
            with urlopen(url, timeout=120) as response:
                return response.read()
        except OSError as error:            # Eurostat often answers 504 to the first request for a slice
            print(f"retry {attempt + 1}: {error}", file=sys.stderr)
            time.sleep(5)
    raise SystemExit(f"Eurostat did not serve {url}")


def cells(dataset):
    """Every published cell as a dict of its coordinates, its value and its flag."""
    sizes = dataset["size"]
    labels = [{index: code for code, index in dataset["dimension"][dim]["category"]["index"].items()} for dim in dataset["id"]]
    flags = dataset.get("status", {})
    for position, value in dataset["value"].items():
        index, coordinates = int(position), []
        for size, names in reversed(list(zip(sizes, labels))):
            index, offset = divmod(index, size)
            coordinates.append(names[offset])
        row = dict(zip(dataset["id"], reversed(coordinates)))
        row.update(value=value, flag=flags.get(position) or "")
        yield row


def kilograms(value):
    kg = Decimal(str(value)) * 100
    if kg < 0 or kg != kg.to_integral_value():
        raise ValueError(f"Unexpected net mass {value}")
    return int(kg)


def kept(partner):
    return len(partner) == 2 or partner in ("EXT_EU27_2020", "WORLD")


def build(responses):
    monthly, annual, updates, labels = {}, {}, set(), {}
    for name, dataset in responses.items():
        updates.add(dataset["updated"])
        labels.update(dataset["dimension"]["product"]["category"]["label"])
        for cell in cells(dataset):
            if not kept(cell["partner"]):
                continue
            if cell["flag"]:
                raise SystemExit(f"A cell carries a flag: {cell}")
            key = (cell["time"], cell["product"], cell["partner"])
            target = monthly if cell["freq"] == "M" else annual
            entry = target.setdefault(key, {"kg": 0, "eur": ""})
            if cell["indicators"] == "QUANTITY_IN_100KG":
                kg = kilograms(cell["value"])
                if entry["kg"] and entry["kg"] != kg:
                    raise SystemExit(f"Two responses disagree on {key}")
                entry["kg"] = kg
            else:
                entry["eur"] = int(cell["value"])
    if len(updates) != 1:
        raise SystemExit(f"The responses come from different updates of the dataset: {sorted(updates)}")
    return monthly, annual, updates.pop(), labels


def write(monthly, annual, updated, labels, urls):
    DATA.mkdir(exist_ok=True)
    with open(DATA / "estonia_feed_monthly.csv", "w", newline="", encoding="utf-8") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(["period", "product", "partner", "kg", "eur"])
        for (period, product, partner), entry in sorted(monthly.items()):
            if entry["kg"] or entry["eur"]:
                out.writerow([period, product, partner, entry["kg"], entry["eur"]])
    with open(DATA / "estonia_feed_annual.csv", "w", newline="", encoding="utf-8") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(["year", "product", "partner", "kg"])
        for (year, product, partner), entry in sorted(annual.items()):
            if entry["kg"]:
                out.writerow([year, product, partner, entry["kg"]])
    last = max(period for (period, _, partner) in monthly if partner == "WORLD")
    meta = {"dataset": "Eurostat Comext DS-045409", "updated": updated, "reporter": "EE", "flow": "1 (imports)",
            "last_month": last, "units": {"kg": "net mass, kilograms (published in 100 kg)", "eur": "customs value, euros"},
            "products": {code: labels[code] for code in sorted(labels)}, "queries": urls}
    (DATA / "estonia_feed_meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv):
    raw = from_dir = None
    if "--raw" in argv:
        raw = Path(argv[argv.index("--raw") + 1])
    if "--from-dir" in argv:
        from_dir = Path(argv[argv.index("--from-dir") + 1])
    responses, urls = {}, {}
    for name, query in QUERIES.items():
        urls[name] = url_of(query)
        if from_dir:
            body = (from_dir / f"{name}.json").read_bytes()
        else:
            body = download(urls[name])
            if raw:
                raw.mkdir(parents=True, exist_ok=True)
                (raw / f"{name}.json").write_bytes(body)
                (raw / f"{name}.json.url.txt").write_text(urls[name], encoding="utf-8")
        responses[name] = json.loads(body)
    write(*build(responses), urls)


if __name__ == "__main__":
    main(sys.argv[1:])
