"""Download the European Union's own record for the ammonia and nitrogen-fertiliser chain from Eurostat.

Network, run by hand; the page builder never calls it. No key and no account are needed.

    python ammonia-chain/fetch_ammonia_eu.py --cache DIR --last 2026-10

DIR holds the raw Eurostat answers and must be OUTSIDE the repository. The small tables in ammonia-chain/data/ are
then derived from DIR by pull_ammonia_eu.py.

Sources:
  Eurostat Comext, dataset DS-045409 (EU trade by CN8), reporter EU27_2020 and the 27 member states, flows 1
  (imports) and 2 (exports), indicators VALUE_IN_EUROS, QUANTITY_IN_100KG, SUPPLEMENTARY_QUANTITY (kilograms of
  nitrogen for the lines of heading 3102).
    lines_annual_eu_*   every line of the chain, EU-27 imports and exports by partner, annual 2019 to 2025
    goods_annual_eu_*   goods that hold nitrogen with no nitrogen line (feed, polyamides, isocyanates, amino resins)
    key_monthly_eu_*    the main lines, EU-27 imports by partner, monthly from January 2019
    members_annual_*    the main lines, each member state's imports by partner, annual
    tariff_monthly_*    heading 3102 and the 3105 lines of Regulation (EU) 2025/1227, imports from Russia and Belarus,
                        monthly from July 2024
  Eurostat PRODCOM, datasets DS-059358 (list to 2024) and DS-059367 (list from 2025): EU-27 production of the
  nitrogen products of NACE class 20.15, every indicator, annual.

A gateway time-out or a server error is tried again after a wait; any other refusal is logged and left.
Eurostat data, reused under the Commission's reuse policy (CC BY 4.0).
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
IND = ("VALUE_IN_EUROS", "QUANTITY_IN_100KG", "SUPPLEMENTARY_QUANTITY")
YEARS = [str(y) for y in range(2019, 2026)]

# every line of the chain at the finest level (legal texts in data/customs_lines.json); 3102 10 10 was split into
# 3102 10 12, 3102 10 15 and 3102 10 19 on 1 January 2025
LINES = ("28080000 28141000 28142000 "
         "31021010 31021012 31021015 31021019 31021090 31022100 31022900 31023010 31023090 31024010 31024090 "
         "31025000 31025010 31025090 31026000 31028000 31029000 "
         "31051000 31052010 31052090 31053000 31054000 31055100 31055900 31059020 31059080 "
         "29336100 29337100 29261000 12019000 23040000").split()
# goods that hold nitrogen without a nitrogen line (feed, polymers, isocyanates, resins): EU-27 trade, annual
GOODS = "10059000 23033000 23063000 23064100 23064900 23066000 39081000 39089000 29291000 39091000 39092000".split()
# the main lines, monthly and by member state (six-digit codes where a split changed in the period)
KEY = "28141000 310210 31028000 310230 310240 31022100".split()
# the lines of Regulation (EU) 2025/1227 (heading 3102 and six 3105 subheadings), monthly, from Russia and Belarus
TARIFF = "3102 310520 310530 310540 310551 310559 310590".split()
PRODCOM = {
    "DS-059358": ("20151050 20151075 20151077 20153130 20153180 20153200 20153300 20153400 20153530 20153580 "
                  "20153600 20153930 20153960 20153990 20157100 20157130 20157180 20157200 20157300 20157400").split(),
}
PRODCOM_IND = ("PRODVAL", "PVALFLAG", "PVALBASE", "PRODQNT", "QNTUNIT", "PQNTFLAG", "PQNTBASE",
               "EXPVAL", "EXPQNT", "IMPVAL", "IMPQNT")
PRODCOM_YEARS = [str(y) for y in range(2015, 2025)]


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


def url(dataset, **params):
    base = {"format": "JSON", "lang": "EN"}
    base.update(params)
    return f"{API}{dataset}?{urlencode(base, doseq=True)}"


def plan(last_month):
    reqs = []
    for n, part in enumerate(batches(LINES, 4)):
        reqs.append((f"lines_annual_eu_{n:02d}.json",
                     url(COMEXT, freq="A", reporter="EU27_2020", flow=("1", "2"), product=part, indicators=IND, time=YEARS)))
    for n, part in enumerate(batches(GOODS, 4)):
        reqs.append((f"goods_annual_eu_{n:02d}.json",
                     url(COMEXT, freq="A", reporter="EU27_2020", flow=("1", "2"), product=part, indicators=IND[:2], time=YEARS)))
    months = month_list("2019-01", last_month)
    for a, part in enumerate(batches(KEY, 2)):
        for n, span in enumerate(batches(months, 12)):
            reqs.append((f"key_monthly_eu_{a}_{n}.json",
                         url(COMEXT, freq="M", reporter="EU27_2020", flow="1", product=part, indicators=IND[:2], time=span)))
    for a, part in enumerate(batches(KEY, 2)):
        for n, span in enumerate(batches(YEARS, 4)):
            reqs.append((f"members_annual_{a}_{n}.json",
                         url(COMEXT, freq="A", reporter=MEMBERS, flow="1", product=part, indicators=IND[:2], time=span)))
    for n, span in enumerate(batches(month_list("2024-07", last_month), 12)):
        reqs.append((f"tariff_monthly_{n}.json",
                     url(COMEXT, freq="M", reporter="EU27_2020", partner=("RU", "BY"), flow="1", product=TARIFF,
                         indicators=IND[:2], time=span)))
    for ds, codes in PRODCOM.items():
        for code in codes:
            reqs.append((f"prodcom_{ds}_{code}.json",
                         url(ds, freq="A", product=code, indicators=PRODCOM_IND, time=PRODCOM_YEARS)))
    return reqs


def download(cache, last_month, pause, tries=5):
    """One request at a time. A gateway time-out or a dropped connection is tried again after a wait, up to
    `tries` times; any other refusal is logged and left."""
    log = cache / "requests.log"
    for name, address in plan(last_month):
        target = cache / name
        if target.exists():
            continue
        for attempt in range(1, tries + 1):
            rec = {"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "file": name,
                   "url": address, "attempt": attempt}
            again = False
            try:
                with urlopen(Request(address, headers={"User-Agent": AGENT}), timeout=300) as r:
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
