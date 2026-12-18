"""Fetch Eurostat's monthly Comext bulk files and keep only the lines the molybdenum note uses.

Network script, no key, no account; the site build never runs it. Each monthly file of the bulk download
(comext/COMEXT_DATA/PRODUCTS/full_v2_YYYYMM.7z, 25 to 45 MB) holds every product. This script downloads one
month at a time into the folder given on the command line (OUTSIDE the repository), keeps the rows whose CN8
code starts with one of PREFIXES (the eleven molybdenum lines and the goods that carry molybdenum inside
them), writes them to comext_bulk/mo_YYYYMM.csv and deletes the archive. Months already written are skipped.
Needs the py7zr package. Usage, from the repository root:

    python molybdenum-chain/fetch_comext_bulk_molybdenum.py RAW_FOLDER [FIRST_YYYYMM] [LAST_YYYYMM]
    python molybdenum-chain/pull_eu_molybdenum.py --cache RAW_FOLDER

The dissemination API (dataset DS-045409) answered with gateway time-outs on 16 December 2026, so the note is
built from the bulk files of the same day. They record the United Kingdom as a reporting member state until
January 2020; pull_eu_molybdenum.py adds its goods to the extra-EU side for 2019.
"""
import csv
import json
import os
import shutil
import sys
import time
from urllib.request import urlopen, Request

URL = "https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_DATA/PRODUCTS/full_v2_{ym}.7z"
PREFIXES = ("2613", "720270", "282570", "284170", "8102",                      # molybdenum lines
            "7218", "7219", "7220", "7221", "7222", "7223",                    # stainless steel
            "7224", "7225", "7226", "7227", "7228", "7229",                    # other alloy steel
            "730411", "730422", "730424", "730441", "730449", "730611", "730621", "730640",   # tubes
            "750220", "750512", "750522", "750620", "750712",                  # nickel alloys
            "3815", "262099", "811299")                                        # catalysts, residues, other metals


def months(first, last):
    y, m = int(first[:4]), int(first[4:])
    out = []
    while f"{y}{m:02d}" <= last:
        out.append(f"{y}{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def log(folder, **row):
    row["time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(os.path.join(folder, "requests.log"), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(row, flush=True)


def one(folder, ym):
    import py7zr
    out = os.path.join(folder, "comext_bulk", f"mo_{ym}.csv")
    if os.path.exists(out) and os.path.getsize(out) > 50:
        return
    tmp = os.path.join(folder, "comext_bulk", "tmp_" + ym)
    os.makedirs(tmp, exist_ok=True)
    arc = os.path.join(tmp, f"full_v2_{ym}.7z")
    url = URL.format(ym=ym)
    t0 = time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=600) as r, open(arc, "wb") as f:
            generated = r.headers.get("X-Generated-At") or r.headers.get("Last-Modified")
            shutil.copyfileobj(r, f, 1 << 20)
        size = os.path.getsize(arc)
        with py7zr.SevenZipFile(arc) as z:
            z.extractall(tmp)
        os.remove(arc)
        kept, header, rows = 0, None, []
        for name in os.listdir(tmp):
            if not name.lower().endswith((".dat", ".csv")):
                continue
            with open(os.path.join(tmp, name), encoding="utf-8", newline="") as f:
                lines = csv.reader(f)
                header = next(lines)
                k = header.index("PRODUCT_NC")
                for row in lines:
                    if row[k].startswith(PREFIXES):
                        rows.append(row)
                        kept += 1
        if header is None:
            raise RuntimeError("no data file in the archive: " + ", ".join(os.listdir(tmp)))
        with open(out + ".part", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        os.replace(out + ".part", out)
        log(folder, key="bulk_" + ym, url=url, http=200, bytes=size, generated=generated, rows_kept=kept,
            seconds=round(time.time() - t0, 1), result="ok")
    except Exception as e:  # noqa: BLE001
        log(folder, key="bulk_" + ym, url=url, http=getattr(e, "code", None), result=repr(e)[:200],
            seconds=round(time.time() - t0, 1))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(folder, first="201901", last=None):
    folder = os.path.abspath(folder)
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.commonpath([folder, repo]) == repo:
        raise SystemExit("The raw folder must be outside the repository.")
    os.makedirs(os.path.join(folder, "comext_bulk"), exist_ok=True)
    last = last or time.strftime("%Y%m")
    for ym in reversed(months(first, last)):
        one(folder, ym)
        time.sleep(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python molybdenum-chain/fetch_comext_bulk_molybdenum.py RAW_FOLDER [FIRST_YYYYMM] [LAST_YYYYMM]")
    main(*sys.argv[1:4])
