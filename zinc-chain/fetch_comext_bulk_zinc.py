"""Fetch Eurostat's monthly Comext bulk files and keep only the lines of the zinc study.

Network script, no key, no account; the site build never runs it. Each monthly file of the bulk download
(comext/COMEXT_DATA/PRODUCTS/full_v2_YYYYMM.7z, about 45 MB) holds every product and every reporting member
state; this script downloads one month at a time into the folder given on the command line (OUTSIDE the
repository), keeps the rows of the customs lines listed below, writes them to <folder>/zinc_YYYYMM.csv and deletes
the archive. Months already written are skipped. The bulk rows carry what the dissemination API does not give in
one request: every member state, every partner (other member states included) and the statistical procedure.
Uses the 7z program when it is installed, the py7zr package otherwise. Usage, from the repository root:

    python zinc-chain/fetch_comext_bulk_zinc.py RAW_FOLDER/bulk [FIRST_YYYYMM] [LAST_YYYYMM]
    python zinc-chain/pull_eu_zinc.py RAW_FOLDER
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.request import Request, urlopen

URL = "https://ec.europa.eu/eurostat/api/dissemination/files/?file=comext/COMEXT_DATA/PRODUCTS/full_v2_{ym}.7z"
# zinc and its direct forms
LINES = ["26080000", "79011100", "79011210", "79011230", "79011290", "79012000", "79020000", "79031000", "79039000",
         "28170000", "26201100", "26201900", "79040000", "79050000", "79070000"]
# goods that carry zinc: coated steel sheet, wire and tube; brass; tyres; primary cells; passenger cars
GOODS = ["72103000", "72104100", "72104900", "72106100", "72122000", "72123000", "72125061", "72259100", "72259200",
         "72269910", "72269930", "72172010", "72172030", "72172050", "72172090", "73063041", "73063072", "74032100",
         "74072110", "74072190", "74082100", "74092100", "74092900", "74112110", "74112190", "74040091", "40111000",
         "40112010", "40112090"]
PREFIXES = ("850610", "850660", "8703")
KEEP = set(LINES) | set(GOODS)
SEVENZIP = shutil.which("7z") or next((p for p in (r"C:\Program Files\7-Zip\7z.exe",) if os.path.exists(p)), None)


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
    with open(folder / "requests.log", "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(row, flush=True)


def wanted(code):
    return code in KEEP or code.startswith(PREFIXES)


def lines_of(archive, tmp):
    if SEVENZIP:
        p = subprocess.Popen([SEVENZIP, "x", "-so", str(archive)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        for raw in p.stdout:
            yield raw.decode("utf-8", "replace").rstrip("\r\n")
        p.wait()
    else:
        import py7zr
        with py7zr.SevenZipFile(archive) as z:
            z.extractall(tmp)
        for name in os.listdir(tmp):
            if name.lower().endswith(".dat"):
                with open(tmp / name, encoding="utf-8") as f:
                    for line in f:
                        yield line.rstrip("\r\n")


def one(folder, ym):
    out = folder / f"zinc_{ym}.csv"
    if out.exists() and out.stat().st_size > 200:
        return
    tmp = folder / ("tmp_" + ym)
    tmp.mkdir(parents=True, exist_ok=True)
    arc = tmp / f"full_v2_{ym}.7z"
    url, t0 = URL.format(ym=ym), time.time()
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=600) as r, open(arc, "wb") as f:
            modified = r.headers.get("Last-Modified", "")
            shutil.copyfileobj(r, f, 1 << 20)
        size, kept, header = arc.stat().st_size, 0, None
        part = out.with_suffix(".part")
        with open(part, "w", encoding="utf-8", newline="\n") as w:
            for line in lines_of(arc, tmp):
                if header is None:
                    header = line.split(",")
                    k = header.index("PRODUCT_NC")
                    w.write(line + "\n")
                    continue
                cells = line.split(",")
                if len(cells) > k and wanted(cells[k]):
                    w.write(line + "\n")
                    kept += 1
        if header is None or kept == 0:
            raise RuntimeError("no rows kept")
        part.replace(out)
        log(folder, key="bulk_" + ym, url=url, http=200, bytes=size, last_modified=modified, rows_kept=kept,
            seconds=round(time.time() - t0, 1), result="ok")
    except Exception as e:      # logged and skipped; a later run asks again
        log(folder, key="bulk_" + ym, url=url, seconds=round(time.time() - t0, 1), result=f"error {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    folder = Path(sys.argv[1]).resolve()
    if Path(__file__).resolve().parent.parent in [folder, *folder.parents]:
        raise SystemExit("The raw folder must be outside the repository.")
    folder.mkdir(parents=True, exist_ok=True)
    first = sys.argv[2] if len(sys.argv) > 2 else "201901"
    last = sys.argv[3] if len(sys.argv) > 3 else "202610"
    todo = months(first, last)[::-1]          # latest months first
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda ym: one(folder, ym), todo))


if __name__ == "__main__":
    main()
