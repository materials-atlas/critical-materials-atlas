"""Fetch Eurostat's monthly Comext bulk files and keep only the fluorine lines.

Network script, no key, no account; the site build never runs it. Each monthly file of the bulk download
(comext/COMEXT_DATA/PRODUCTS/full_v2_YYYYMM.7z, about 45 MB) holds every product; this script downloads one
month at a time into the folder given on the command line, keeps the rows of the customs lines listed in
CODES, writes them to comext_bulk/fluorine_YYYYMM.csv and deletes the archive. The bulk route is used because
the dissemination API (dataset DS-045409) answered with gateway time-outs on 16 December 2026; the one API
response obtained is kept to check the bulk totals against it. Months already written are skipped. Needs the
py7zr package. Usage, from the repository root:

    python fluorine-chain/fetch_comext_bulk_fluorine.py RAW_FOLDER [FIRST_YYYYMM] [LAST_YYYYMM]
    python fluorine-chain/pull_fluorine_tables.py RAW_FOLDER

The raw folder must be outside the repository.
"""
import csv
import json
import os
import shutil
import sys
import time
from urllib.request import urlopen, Request

URL = "https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_DATA/PRODUCTS/full_v2_{ym}.7z"
CODES = {
    # fluorspar, acid, fluorides
    "25292100", "25292200", "28111100", "28013010", "28129000",
    "28261200", "28261910", "28261990", "28263000", "28269010", "28269080",
    # fluoropolymers
    "39046100", "39046910", "39046920", "39046980",
    # fluorinated gases: lines of 2022 and the lines they replaced
    "29034100", "29034200", "29034300", "29034400", "29034500", "29034600", "29034700", "29034800",
    "29034910", "29034930", "29034990", "29035100", "29035900", "29037100",
    "29033921", "29033923", "29033924", "29033925", "29033926", "29033927", "29033928", "29033929",
    "29033931", "29033935", "29033939",
    # mixtures of fluorinated gases: lines of 2022 and the lines they replaced
    "38275100", "38275900", "38276100", "38276200", "38276300", "38276400", "38276500", "38276800",
    "38276900", "38279000", "38247810", "38247820", "38247830", "38247840", "38247880", "38247890",
}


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
    with open(os.path.join(folder, "requests_bulk.log"), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(row, flush=True)


def one(folder, ym):
    import py7zr
    out = os.path.join(folder, "comext_bulk", f"fluorine_{ym}.csv")
    if os.path.exists(out) and os.path.getsize(out) > 50:
        return
    tmp = os.path.join(folder, "comext_bulk", "tmp_" + ym)
    os.makedirs(tmp, exist_ok=True)
    arc = os.path.join(tmp, f"full_v2_{ym}.7z")
    url = URL.format(ym=ym)
    t0 = time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r, open(arc, "wb") as f:
            modified = r.headers.get("Last-Modified")
            shutil.copyfileobj(r, f, 1 << 20)
        size = os.path.getsize(arc)
        with py7zr.SevenZipFile(arc) as z:
            z.extractall(tmp)
        kept = 0
        header = None
        rows = []
        for name in os.listdir(tmp):
            if not name.lower().endswith(".dat") and not name.lower().endswith(".csv"):
                continue
            with open(os.path.join(tmp, name), encoding="utf-8", newline="") as f:
                lines = csv.reader(f)
                header = next(lines)
                k = header.index("PRODUCT_NC")
                for row in lines:
                    if row[k] in CODES:
                        rows.append(row)
                        kept += 1
        if header is None:
            raise RuntimeError("no data file in the archive: " + ", ".join(os.listdir(tmp)))
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        log(folder, key="bulk_" + ym, url=url, http=200, bytes=size, last_modified=modified, rows_kept=kept,
            seconds=round(time.time() - t0, 1), result="ok")
    except Exception as e:  # noqa: BLE001
        log(folder, key="bulk_" + ym, url=url, http=getattr(e, "code", None), result=repr(e)[:200],
            seconds=round(time.time() - t0, 1))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(folder, first="201901", last=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.abspath(folder).startswith(here + os.sep):
        raise SystemExit("The raw folder must be outside the repository.")
    os.makedirs(os.path.join(folder, "comext_bulk"), exist_ok=True)
    last = last or time.strftime("%Y%m")
    for ym in reversed(months(first, last)):
        one(folder, ym)
        time.sleep(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python fluorine-chain/fetch_comext_bulk_fluorine.py RAW_FOLDER [FIRST_YYYYMM] [LAST_YYYYMM]")
    main(*sys.argv[1:4])
