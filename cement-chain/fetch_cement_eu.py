"""Download the European Union's own trade record for the cement chain from Eurostat.

Network, run by hand; the page builder never calls it. No key and no account are needed.

    python cement-chain/fetch_cement_eu.py --cache DIR --last 2026-10

DIR holds the raw Eurostat answers and must be OUTSIDE the repository. The small tables in cement-chain/data/ are
then derived from DIR by pull_cement_eu.py.

Source: Eurostat Comext, dataset DS-045409 (EU trade since 1988 by HS2-4-6 and CN8), reporter EU27_2020 and the
27 member states, flows 1 (imports) and 2 (exports), indicators VALUE_IN_EUROS and QUANTITY_IN_100KG. Requests:

    core_annual_eu_*     clinker, the four cement lines, the inputs (limestone for cement, gypsum, granulated
                         slag, other slag and ash, petroleum coke) and the goods made of cement (articles of
                         cement or concrete, fibre-cement, mortars and concrete ready to pour): EU-27 imports and
                         exports by partner, annual 2019 to 2025
    core_monthly_eu_*    clinker, grey Portland cement, white cement and granulated slag: EU-27 imports by partner,
                         monthly from January 2019
    members_annual_*     clinker, the cement lines and granulated slag for each member state by partner (partners
                         inside the EU included), annual 2019 to 2025

A gateway time-out or a server error is tried again after a wait; any other refusal is logged and left. Eurostat data,
reused under the Commission's reuse policy (CC BY 4.0).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/"
COMEXT = "DS-045409"
AGENT = "python-statistics-download/1.0"
MEMBERS = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
IND = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG")
YEARS = [str(y) for y in range(2019, 2026)]

# legal texts in data/customs_lines.json
CORE = ("25231000 25232100 25232900 25233000 25239000 "
        "25210000 25201000 25202000 26180000 26219000 27131100 "
        "68101100 68101900 68109100 68109900 68114000 68118100 68118200 68118900 "
        "38244000 38245010 38245090").split()
# 6810 11 is split at eight digits from 2026 (6810 11 10, 6810 11 90); 6810 11 00 above returns nothing for the
# years asked and is kept so that the saved file names stay stable
EXTRA = "68101110 68101190".split()
MONTHLY = "25231000 25232900 25232100 26180000".split()
MEMBER_LINES = "25231000 25232100 25232900 26180000".split()


def month_list(first, last):
    y, m = (int(x) for x in first.split("-"))
    out = []
    while f"{y}-{m:02d}" <= last:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def batches(seq, n):
    seq = list(seq)
    return [seq[i:i + n] for i in range(0, len(seq), n)]


def comext(**params):
    base = {"format": "JSON", "lang": "EN"}
    base.update(params)
    return f"{API}{COMEXT}?{urlencode(base, doseq=True)}"


def plan(last_month):
    reqs = []
    for n, part in enumerate(batches(CORE, 4)):
        reqs.append((f"core_annual_eu_{n:02d}.json",
                     comext(freq="A", reporter="EU27_2020", flow=("1", "2"), product=part, indicators=IND, time=YEARS)))
    reqs.append(("extra_annual_eu_00.json",
                 comext(freq="A", reporter="EU27_2020", flow=("1", "2"), product=EXTRA, indicators=IND, time=YEARS)))
    months = month_list("2019-01", last_month)
    for a, part in enumerate(batches(MONTHLY, 2)):
        for n, span in enumerate(batches(months, 12)):
            reqs.append((f"core_monthly_eu_{a}_{n}.json",
                         comext(freq="M", reporter="EU27_2020", flow="1", product=part, indicators=IND, time=span)))
    for a, part in enumerate(batches(MEMBER_LINES, 2)):
        for n, span in enumerate(batches(YEARS, 4)):
            reqs.append((f"members_annual_{a}_{n}.json",
                         comext(freq="A", reporter=MEMBERS, flow=("1", "2"), product=part, indicators=IND, time=span)))
    return reqs


def download(cache, last_month, pause, tries=5):
    log = cache / "requests.log"
    for name, url in plan(last_month):
        target = cache / name
        if target.exists():
            continue
        for attempt in range(1, tries + 1):
            rec = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name, "url": url,
                   "attempt": attempt}
            again = False
            try:
                with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=300) as r:
                    body = r.read()
                d = json.loads(body)
                if isinstance(d, dict) and "value" in d:
                    target.write_bytes(body)
                    rec.update(result="ok", updated=d.get("updated"), cells=len(d["value"]))
                else:
                    rec.update(result="no data set", problem=body[:300].decode("utf-8", "replace"))
            except HTTPError as e:
                rec.update(result="failed", problem=str(e)[:300])
                again = e.code in (500, 502, 503, 504)
            except (URLError, TimeoutError, OSError, ValueError) as e:
                rec.update(result="failed", problem=str(e)[:300])
                again = True
            with log.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(rec) + "\n")
            print(rec["result"], name, "attempt", attempt, rec.get("cells", ""), flush=True)
            if not again:
                break
            time.sleep(15 * attempt)
        time.sleep(pause)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", required=True, help="folder for the raw answers, outside the repository")
    ap.add_argument("--last", required=True, help="latest month to ask for, as YYYY-MM")
    ap.add_argument("--pause", type=float, default=1.0)
    a = ap.parse_args()
    cache = Path(a.cache).resolve()
    if HERE.parent in [cache, *cache.parents]:
        raise SystemExit("The cache folder must be outside the repository.")
    cache.mkdir(parents=True, exist_ok=True)
    download(cache, a.last, a.pause)


if __name__ == "__main__":
    main()
