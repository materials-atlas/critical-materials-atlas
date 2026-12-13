"""Download Eurostat Comext responses for the customs lines of the data-centre study.

Network. Run by hand; the site build never calls it. No key and no account are needed.

    python data-centre-chain/fetch_comext_lines.py --cache DIR [--pause SECONDS]

The cache folder must be OUTSIDE the repository. For every line in `data/lines.json` the
script asks dataset DS-045409 ("EU trade since 1988 by HS2-4-6 and CN8") for:

* `annual_eu`      the EU-27 as one market, every partner, imports and exports, 2022 to 2025;
* `annual_members` each of the 27 member states as importer, every partner, 2022 to 2025;
* `monthly_eu`     EU-27 imports, every partner, January 2024 to the latest month published.

A response already in the cache is not asked for again. Every request is logged in
`requests.log` in the cache folder. A refused request is logged and skipped.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
LINES = HERE / "data" / "lines.json"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
INDICATORS = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")
YEARS = ("2022", "2023", "2024", "2025")


def months(first="2024-01", last="2026-12"):
    year, month = (int(part) for part in first.split("-"))
    out = []
    while f"{year}-{month:02d}" <= last:
        out.append(f"{year}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def valid(line, first, last):
    return line["valid_from"] <= last and line["valid_to"] >= first


def plan(lines):
    out = []
    for line in lines:
        code = line["code"]
        base = {"format": "JSON", "lang": "EN", "product": code, "indicators": INDICATORS}
        years = [y for y in YEARS if valid(line, f"{y}-01-01", f"{y}-12-31")]
        if years:
            query = urlencode({**base, "freq": "A", "reporter": "EU27_2020", "flow": ("1", "2"), "time": years}, doseq=True)
            out.append((f"{code}_annual_eu.json", f"{API}?{query}"))
            query = urlencode({**base, "freq": "A", "reporter": MEMBERS, "flow": "1", "time": years}, doseq=True)
            out.append((f"{code}_annual_members.json", f"{API}?{query}"))
        window = [m for m in months() if valid(line, f"{m}-01", f"{m}-28")]
        if window:
            query = urlencode({**base, "freq": "M", "reporter": "EU27_2020", "flow": "1", "time": window}, doseq=True)
            out.append((f"{code}_monthly_eu.json", f"{API}?{query}"))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--cache", required=True, help="cache folder outside the repository")
    parser.add_argument("--pause", type=float, default=1.5)
    args = parser.parse_args(argv)
    cache = Path(args.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    lines = json.loads(LINES.read_text(encoding="utf-8"))["lines"]
    todo = plan(lines)
    made = refused = 0
    for name, url in todo:
        target = cache / name
        if target.exists():
            continue
        if made:
            time.sleep(args.pause)
        record = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url}
        try:
            request = Request(url, headers={"User-Agent": "python-statistics-download/1.0"})
            with urlopen(request, timeout=180) as response:
                body = response.read()
            data = json.loads(body)
            if isinstance(data, dict) and "value" in data and "dimension" in data:
                target.write_bytes(body)
                record["result"] = "ok"
            else:
                record["result"] = "not delivered"
                refused += 1
        except HTTPError as error:
            record["result"] = f"refused HTTP {error.code}"
            refused += 1
        except (URLError, TimeoutError, OSError, ValueError) as error:
            record["result"] = f"failed {error}"
            refused += 1
        made += 1
        with (cache / "requests.log").open("a", encoding="utf-8", newline="\n") as log:
            log.write(json.dumps(record) + "\n")
        print(name, record["result"], flush=True)
    print(f"{made} requests, {refused} not delivered, {len(todo) - made} already cached")
    return 0


if __name__ == "__main__":
    sys.exit(main())
