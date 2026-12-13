"""Download the EU customs and production records for rare-earth ores, metals and compounds.

Network. Run by hand; the site build never calls it. No key and no account are needed.

    python rare-earths-chain/fetch_comext_rare_earths.py --cache DIR [--refresh] [--last-month YYYY-MM]

The cache folder must be OUTSIDE the repository. The script asks Eurostat, one request at a time:

* Comext, dataset DS-045409, for every eight-digit line of HS 2805 30 and HS 2846, the rare-earth ore line
  2530 90 50 and the two thorium-ore lines of 2612 20:
    - annual imports and exports of the EU-27 as one market, every partner, 2019 to 2025;
    - annual imports and exports of each of the 27 member states, every partner, 2019 to 2025;
    - monthly imports of the EU-27, every partner, January 2019 to the last month published;
    - monthly imports of each member state, every partner, January 2024 to the last month published, for the
      lines China's licence requirement of 4 April 2025 reaches (gadolinium, terbium, dysprosium; the other heavy
      group; scandium; praseodymium, neodymium, samarium);
* PRODCOM, datasets DS-059358 (product list to 2024) and DS-059367 (list in use from 2025): sold production,
  exports and imports of rare-earth metals and compounds, every reporting country.

Raw responses go to the cache as received. The script then writes the derived tables the builder reads into
`data/` (see data/README.md). A response that is refused or carries no data is logged and skipped.
"""
from __future__ import annotations

import argparse
import datetime as dt
from decimal import Decimal
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
USER_AGENT = "python-statistics-download/1.0"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
INTRA_SPECIAL = {"QR", "QV", "QY", "QP", "QQ", "QS", "QU", "QW", "QX", "QZ"}
YEARS = [str(y) for y in range(2019, 2026)]
# Eight-digit lines, with their validity as printed in the Combined Nomenclature (Eurostat CN.txt).
LINES = {
    "25309050": ("2023", "2026", "Bastnaesite, xenotime and similar minerals, suitable for the extraction of rare-earth metals, scandium or yttrium"),
    "26122010": ("2019", "2026", "Monazite; urano-thorianite and other thorium ores, with a thorium content of > 20% by weight"),
    "26122090": ("2019", "2026", "Thorium ores and concentrates (excl. monazite, urano-thorianite and other thorium ores and concentrates, with a thorium content of > 20% by weight)"),
    "28053010": ("2019", "2026", "Intermixtures or interalloys of rare-earth metals, scandium and yttrium"),
    "28053020": ("2019", "2022", "Cerium, lanthanum, praseodymium, neodymium and samarium, of a purity by weight of >=95%"),
    "28053021": ("2023", "2026", "Cerium and lanthanum, of a purity by weight of >=95%"),
    "28053029": ("2023", "2026", "Praseodymium, neodymium and samarium, of a purity by weight of >=95%"),
    "28053030": ("2019", "2022", "Europium, gadolinium, terbium, dysprosium, holmium, erbium, thulium, ytterbium, lutetium and yttrium, of a purity by weight of >=95%"),
    "28053031": ("2023", "2026", "Gadolinium, terbium and dysprosium, of a purity by weight of >=95%"),
    "28053039": ("2023", "2026", "Europium, holmium, erbium, thulium, ytterbium, lutetium and yttrium, of a purity by weight of >=95%"),
    "28053040": ("2019", "2026", "Scandium, of a purity by weight of >=95%"),
    "28053080": ("2019", "2026", "Rare-earth metals, scandium and yttrium, of a purity by weight of <95%"),
    "28461000": ("2019", "2026", "Cerium compounds"),
    "28469010": ("2019", "2022", "Compounds of lanthanum, praseodymium, neodymium or samarium"),
    "28469020": ("2019", "2022", "Compounds of europium, gadolinium, terbium, dysprosium, holmium, erbium, thulium, ytterbium, lutetium or yttrium"),
    "28469030": ("2019", "2026", "Scandium compounds"),
    "28469040": ("2023", "2026", "Lanthanum compounds"),
    "28469050": ("2023", "2026", "Compounds of praseodymium, neodymium or samarium"),
    "28469060": ("2023", "2026", "Compounds of gadolinium, terbium or dysprosium"),
    "28469070": ("2023", "2026", "Compounds of europium, holmium, erbium, thulium, ytterbium, lutetium or yttrium"),
    "28469090": ("2019", "2026", "Compounds of mixtures of rare-earth metals, yttrium and scandium"),
}
MONTHLY_MEMBERS = ("28461000", "28053031", "28053039", "28053029", "28469050", "28469060", "28469070", "28469030", "28053040")
# Goods that carry rare earths inside them; only their EU-27 annual totals are fetched, to size what the lines above miss.
CONTAINERS = {
    "85075000": "Nickel-metal hydride accumulators",
    "32065000": "Inorganic products of a kind used as luminophores",
    "84213200": "Catalytic converters or particulate filters, for purifying exhaust gases from internal combustion engines",
}
PRODCOM = {
    "DS-059358": ("20132310", "20132311", "20132312", "20136500", "20136510", "20136520", "20136550", "20136580", "20136585", "38322903"),
    "DS-059367": ("20132310", "20132311", "20132312", "20136510", "20136520", "20136550", "20136580", "20136585", "38322903"),
}
PRODCOM_YEARS = {"DS-059358": [str(y) for y in range(2015, 2025)], "DS-059367": ["2025"]}
PRODCOM_INDICATORS = ("PRODVAL", "PVALFLAG", "PRODQNT", "QNTUNIT", "PQNTFLAG", "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")
TRADE_INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")


def month_range(first, last):
    y, m = (int(p) for p in first.split("-"))
    out = []
    while f"{y}-{m:02d}" <= last:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def years_of(code):
    first, last, _ = LINES[code]
    return [y for y in YEARS if first <= y <= last]


def months_of(code, months):
    first, last, _ = LINES[code]
    return [m for m in months if first <= m[:4] <= last]


def plan(last_month):
    req = []
    all_months = month_range("2019-01", last_month)
    recent = month_range("2024-01", last_month)
    for code in LINES:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": TRADE_INDICATORS}
        ys = years_of(code)
        req.append((f"{code}_annual_eu.json", {**base, "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"), "time": ys}, "DS-045409"))
        req.append((f"{code}_annual_members.json", {**base, "freq": "A", "reporter": MEMBERS, "flow": ("1", "2"), "time": ys}, "DS-045409"))
        ms = months_of(code, all_months)
        if ms:
            req.append((f"{code}_monthly_eu.json", {**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "time": ms}, "DS-045409"))
        if code in MONTHLY_MEMBERS:
            ms = months_of(code, recent)
            req.append((f"{code}_monthly_members.json", {**base, "freq": "M", "reporter": MEMBERS, "flow": "1", "time": ms}, "DS-045409"))
    for code in CONTAINERS:
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": TRADE_INDICATORS}
        req.append((f"{code}_annual_eu.json", {**base, "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"), "time": YEARS}, "DS-045409"))
    for ds, codes in PRODCOM.items():
        for code in codes:
            q = {"format": "JSON", "lang": "EN", "freq": "A", "product": code, "indicators": PRODCOM_INDICATORS, "time": PRODCOM_YEARS[ds]}
            req.append((f"prodcom_{ds}_{code}.json", q, ds))
    return req


def download(url, timeout=240):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return response.read()


def fetch_all(cache, last_month, refresh, pause=1.2):
    cache.mkdir(parents=True, exist_ok=True)
    log = cache / "requests.log"
    for name, query, ds in plan(last_month):
        target = cache / name
        if target.exists() and not refresh:
            continue
        url = API + ds + "?" + urlencode(query, doseq=True)
        record = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url}
        try:
            body = download(url)
            data = json.loads(body)
            if isinstance(data, dict) and "value" in data and "dimension" in data:
                target.write_bytes(body)
                record.update(result="ok", cells=len(data["value"]), updated=data.get("updated"))
            else:
                record.update(result="no data set", head=body[:300].decode("utf-8", "replace"))
        except HTTPError as e:
            record.update(result=f"HTTP {e.code}", head=e.read()[:300].decode("utf-8", "replace"))
        except (URLError, TimeoutError, OSError, ValueError) as e:
            record.update(result="failed", head=str(e))
        with log.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(name, record["result"], flush=True)
        time.sleep(pause)


def cells(dataset):
    """Published cells as dictionaries of dimension codes plus the value."""
    ids, sizes = dataset["id"], dataset["size"]
    labels = [{i: c for c, i in dataset["dimension"][d]["category"]["index"].items()} for d in ids]
    status = dataset.get("status", {})
    for pos, value in dataset["value"].items():
        index, coords = int(pos), []
        for size, lab in reversed(list(zip(sizes, labels))):
            index, offset = divmod(index, size)
            coords.append(lab[offset])
        row = dict(zip(ids, reversed(coords)))
        row["value"], row["flag"] = value, status.get(pos)
        yield row


def kg(v):
    k = Decimal(str(v)) * 100
    return int(k) if k == k.to_integral_value() else float(k)


def load(cache, name):
    p = cache / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def is_country(p):
    return len(p) == 2 and p not in INTRA_SPECIAL


def add(table, key, unit, value):
    slot = table.setdefault(key, {"kg": 0, "eur": 0})
    slot[unit] += value


def derive(cache):
    DATA.mkdir(exist_ok=True)
    partner_names, updated = {}, set()
    annual, members, monthly, monthly_ms = {}, {}, {}, {}
    for code in list(LINES) + list(CONTAINERS):
        d = load(cache, f"{code}_annual_eu.json")
        if d:
            updated.add(d.get("updated"))
            partner_names.update(d["dimension"]["partner"]["category"]["label"])
            out = annual.setdefault(code, {})
            for r in cells(d):
                unit = "kg" if r["indicators"] == "QUANTITY_IN_100KG" else "eur"
                val = kg(r["value"]) if unit == "kg" else int(r["value"])
                flow = "imports" if r["flow"] == "1" else "exports"
                y = out.setdefault(r["time"], {"imports": {}, "exports": {}})
                p = r["partner"]
                if p in ("EXT_EU27_2020",):
                    add(y[flow], "_extra_eu", unit, val)
                elif p in ("INT_EU27_2020",):
                    add(y[flow], "_intra_eu", unit, val)
                elif is_country(p) and p not in MEMBERS:
                    add(y[flow], p, unit, val)
        d = load(cache, f"{code}_annual_members.json")
        if d:
            updated.add(d.get("updated"))
            partner_names.update(d["dimension"]["partner"]["category"]["label"])
            out = members.setdefault(code, {})
            for r in cells(d):
                unit = "kg" if r["indicators"] == "QUANTITY_IN_100KG" else "eur"
                val = kg(r["value"]) if unit == "kg" else int(r["value"])
                flow = "imports" if r["flow"] == "1" else "exports"
                p = r["partner"]
                if p == "EXT_EU27_2020":
                    key = "_extra_eu"
                elif p == "INT_EU27_2020":
                    key = "_intra_eu"
                elif is_country(p):
                    key = p
                else:
                    continue
                add(out.setdefault(r["time"], {}).setdefault(r["reporter"], {"imports": {}, "exports": {}})[flow], key, unit, val)
        d = load(cache, f"{code}_monthly_eu.json")
        if d:
            updated.add(d.get("updated"))
            out = monthly.setdefault(code, {})
            for r in cells(d):
                unit = "kg" if r["indicators"] == "QUANTITY_IN_100KG" else "eur"
                val = kg(r["value"]) if unit == "kg" else int(r["value"])
                p = r["partner"]
                key = "_extra_eu" if p == "EXT_EU27_2020" else p if (is_country(p) and p not in MEMBERS) else None
                if key:
                    add(out.setdefault(r["time"], {}), key, unit, val)
        d = load(cache, f"{code}_monthly_members.json")
        if d:
            updated.add(d.get("updated"))
            out = monthly_ms.setdefault(code, {})
            for r in cells(d):
                unit = "kg" if r["indicators"] == "QUANTITY_IN_100KG" else "eur"
                val = kg(r["value"]) if unit == "kg" else int(r["value"])
                p = r["partner"]
                key = "_extra_eu" if p == "EXT_EU27_2020" else p if (is_country(p) and p not in MEMBERS) else None
                if key:
                    add(out.setdefault(r["time"], {}).setdefault(r["reporter"], {}), key, unit, val)
    prodcom = {}
    for ds, codes in PRODCOM.items():
        for code in codes:
            d = load(cache, f"prodcom_{ds}_{code}.json")
            if not d:
                continue
            updated.add(d.get("updated"))
            label = d["dimension"]["product"]["category"]["label"].get(code)
            rows = {}
            for r in cells(d):
                rows.setdefault(r["time"], {}).setdefault(r["decl"] if "decl" in r else r.get("reporter", "?"), {})[r["indicators"]] = r["value"]
            prodcom.setdefault(code, {"label": label, "by_year": {}})["by_year"].update(rows)
    meta = {
        "source": "Eurostat Comext DS-045409 (EU trade since 1988 by HS2-4-6 and CN8) and PRODCOM DS-059358 / DS-059367",
        "eurostat_updated": sorted(u for u in updated if u),
        "derived": dt.date.today().isoformat(),
        "script": "rare-earths-chain/fetch_comext_rare_earths.py",
        "units": {"kg": "net mass of the product in kilograms (published in 100 kg)", "eur": "statistical value in euros"},
        "partner": "country of origin for imports from outside the EU, country of destination for exports; _extra_eu and _intra_eu are Eurostat's totals",
        "lines": {c: {"valid_years": [v[0], v[1]], "text": v[2]} for c, v in LINES.items()},
        "container_lines": CONTAINERS,
        "partner_names": {k: v for k, v in partner_names.items() if is_country(k) or k.startswith(("EXT", "INT"))},
    }
    write(DATA / "comext_annual_eu.json", {**meta, "importer": "EU27_2020", "by_line": annual})
    write(DATA / "comext_annual_member_states.json", {**meta, "by_line": members})
    write(DATA / "comext_monthly_eu.json", {**meta, "importer": "EU27_2020", "flow": "imports", "by_line": monthly})
    write(DATA / "comext_monthly_member_states.json", {**meta, "flow": "imports", "by_line": monthly_ms})
    write(DATA / "prodcom_rare_earths.json", {**{k: meta[k] for k in ("source", "eurostat_updated", "derived", "script")},
                                               "note": "Sold production (PRODQNT kg, PRODVAL EUR) with Eurostat's flags, by reporting country and year.",
                                               "by_code": prodcom})


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print("wrote", path.relative_to(HERE.parent))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", required=True)
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--last-month", default="2026-09")
    ap.add_argument("--derive-only", action="store_true")
    a = ap.parse_args(argv)
    cache = Path(a.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    if not a.derive_only:
        fetch_all(cache, a.last_month, a.refresh)
    derive(cache)
    return 0


if __name__ == "__main__":
    sys.exit(main())
