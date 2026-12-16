"""Build the trade tables of the sourcing section from raw responses kept outside the repository.

Reads, in the folder given on the command line:
  comext_bulk/silicon_YYYYMM.csv   rows of CN 2804 69 00 and 2804 61 00 kept by fetch_comext_bulk_silicon.py
  mirror/ssb_08799_<code>_exports_monthly.json   Statistics Norway, table 08799 (json-stat2), exports by country
  mirror/comexstat_28046900_exports_monthly.json Brazil, Comex Stat, exports of NCM 2804.69.00 by country
Writes, in this study's data folder:
  silicon_trade_monthly.json   EU-27 and member-state imports by declared origin, monthly, with the customs procedure,
                               and each member state's arrivals from other member states
  mirror_exports.json          exports of silicon from Norway and from Brazil, by destination

The site build never runs this script. Usage, from the repository root:
    python silicon-chip/pull_silicon_sourcing.py RAW_FOLDER
"""
import csv
import glob
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
EU = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
CODES = ["28046900", "28046100"]
PROC = {"1": "normal", "2": "inward_processing", "3": "outward_processing", "9": "not_recorded"}


def month_list(first, last):
    y, m = int(first[:4]), int(first[4:])
    out = []
    while f"{y}{m:02d}" <= last:
        out.append(f"{y}{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def comext(folder):
    files = sorted(glob.glob(os.path.join(folder, "comext_bulk", "silicon_*.csv")))
    if not files:
        raise SystemExit("no comext_bulk/silicon_*.csv in " + folder)
    have = [os.path.basename(f)[8:14] for f in files]
    months = month_list(have[0], have[-1])
    missing = [m for m in months if m not in have]
    idx = {m: i for i, m in enumerate(months)}
    n = len(months)
    # cell[code][importer][origin][procedure] -> [kg list, eur list]
    cell = {c: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: [[0] * n, [0] * n]))) for c in CODES}
    exports = {c: defaultdict(lambda: [[0] * n, [0] * n]) for c in CODES}
    intra = {c: defaultdict(lambda: defaultdict(lambda: [0] * n)) for c in CODES}
    reporters_by_month = defaultdict(set)
    arrivals_by_month = defaultdict(set)
    for f in files:
        with open(f, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                if r["REPORTER"] not in EU or r["PRODUCT_NC"] not in CODES:
                    continue
                i = idx[r["PERIOD"]]
                kg, eur = int(float(r["QUANTITY_KG"] or 0)), int(float(r["VALUE_EUR"] or 0))
                # The United Kingdom is outside the EU-27 in every month, as in Eurostat's EU27_2020 aggregate that the
                # annual table of the page uses. The monthly files record its trade as trade between member states
                # (type I) until January 2020; those rows are counted here as trade with a country outside the EU.
                outside = r["TRADE_TYPE"] == "E" or (r["TRADE_TYPE"] == "I" and r["PARTNER"] == "GB")
                if r["TRADE_TYPE"] == "I" and not outside:
                    if r["FLOW"] == "1":
                        intra[r["PRODUCT_NC"]][r["REPORTER"]][r["PARTNER"]][i] += kg
                        arrivals_by_month[r["PERIOD"]].add(r["REPORTER"])
                    continue
                if not outside:
                    continue
                if r["FLOW"] == "1":
                    reporters_by_month[r["PERIOD"]].add(r["REPORTER"])
                    c = cell[r["PRODUCT_NC"]][r["REPORTER"]][r["PARTNER"]][PROC.get(r["STAT_PROCEDURE"], r["STAT_PROCEDURE"])]
                    c[0][i] += kg
                    c[1][i] += eur
                elif r["FLOW"] == "2":
                    e = exports[r["PRODUCT_NC"]][r["PARTNER"]]
                    e[0][i] += kg
                    e[1][i] += eur
    out = {"source": "Eurostat Comext bulk download, monthly files full_v2_YYYYMM (comext/COMEXT_DATA/PRODUCTS)",
           "scope": "EU-27 member states' trade with countries outside the EU-27 (trade type E, and the rows of type I whose partner is the "
                    "United Kingdom, a member state until January 2020, so that every year has the composition of Eurostat's EU27_2020 "
                    "aggregate); imports by declared origin; "
                    "net mass in kg and, for the EU-27 total, statistical value in EUR; statistical procedure 1 normal, 2 inward processing, "
                    "3 outward processing. intra_arrivals: arrivals from the other 26 member states (trade type I, United Kingdom "
                    "left out), net mass in kg, by member state of consignment",
           "months": [m[:4] + "-" + m[4:] for m in months], "months_missing": missing,
           "importers_reporting_imports": {m[:4] + "-" + m[4:]: len(v) for m, v in sorted(reporters_by_month.items())},
           "importers_reporting_arrivals": {m[:4] + "-" + m[4:]: len(v) for m, v in sorted(arrivals_by_month.items())},
           "lines": {}}
    for code in CODES:
        line = {"eu": {}, "members": {}, "eu_exports": {}, "intra_arrivals": {}}
        for imp in sorted(intra[code]):
            arr = {src: kg for src, kg in intra[code][imp].items() if sum(kg)}
            if arr:
                line["intra_arrivals"][imp] = arr
        eu = defaultdict(lambda: defaultdict(lambda: [[0] * n, [0] * n]))
        for imp, origins in cell[code].items():
            for o, procs in origins.items():
                for p, (kg, eur) in procs.items():
                    for i in range(n):
                        eu[o][p][0][i] += kg[i]
                        eu[o][p][1][i] += eur[i]
        tot_by_origin = {o: sum(sum(v[0]) for v in procs.values()) for o, procs in eu.items()}
        for o in sorted(tot_by_origin, key=lambda k: -tot_by_origin[k]):
            if tot_by_origin[o] <= 0:
                continue
            line["eu"][o] = {p: {"kg": v[0], "eur": v[1]} for p, v in eu[o].items() if sum(v[0]) or sum(v[1])}
        for imp in sorted(cell[code]):
            m_out = {}
            for o, procs in cell[code][imp].items():
                kg = [sum(v[0][i] for v in procs.values()) for i in range(n)]
                if not sum(kg):
                    continue
                entry = {"kg": kg}          # mass only at member-state level, to keep the table small
                ip = procs.get("inward_processing")
                if ip and sum(ip[0]):
                    entry["inward_processing_kg"] = ip[0]
                m_out[o] = entry
            if m_out:
                line["members"][imp] = m_out
        for d, (kg, eur) in exports[code].items():
            if sum(kg):
                line["eu_exports"][d] = {"kg": kg, "eur": eur}
        out["lines"][code] = line
    return out


def ssb(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    ids, size, dims, val = d["id"], d["size"], d["dimension"], d["value"]
    cats = {k: list(dims[k]["category"]["index"]) for k in ids}
    step = {}
    s = 1
    for k, n_ in zip(reversed(ids), reversed(size)):
        step[k] = s
        s *= n_
    months = [t.replace("M", "-") for t in cats["Tid"]]
    out = {}
    for li, land in enumerate(cats["Land"]):
        base = li * step["Land"]
        kg = [val[base + cats["ContentsCode"].index("Mengde1") * step["ContentsCode"] + ti] or 0 for ti in range(len(months))]
        nok = [val[base + cats["ContentsCode"].index("Verdi") * step["ContentsCode"] + ti] or 0 for ti in range(len(months))]
        if sum(kg):
            out[land] = {"kg": kg, "nok": nok}
    return {"months": months, "updated": d.get("updated"), "by_destination": out,
            "names": {k: v for k, v in dims["Land"]["category"]["label"].items() if k in out}}


def comexstat(path):
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)["data"]["list"]
    months = sorted({r["year"] + "-" + r["monthNumber"] for r in rows})
    idx = {m: i for i, m in enumerate(months)}
    out = {}
    for r in rows:
        e = out.setdefault(r["country"], {"kg": [0] * len(months), "usd_fob": [0] * len(months)})
        e["kg"][idx[r["year"] + "-" + r["monthNumber"]]] += int(r["metricKG"])
        e["usd_fob"][idx[r["year"] + "-" + r["monthNumber"]]] += int(r["metricFOB"])
    return {"months": months, "by_destination": out, "note": "destination names as published, in Portuguese"}


def main(folder):
    trade = comext(folder)
    with open(os.path.join(HERE, "data", "silicon_trade_monthly.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(trade, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    mirror = {"norway": {"source": "Statistics Norway, table 08799, External trade in goods by commodity number and country, exports",
                         "lines": {}},
              "brazil": {"source": "Brazil, Ministry of Development, Industry, Trade and Services, Comex Stat, exports of NCM 2804.69.00",
                         "lines": {}}}
    for code in CODES:
        p = os.path.join(folder, "mirror", f"ssb_08799_{code}_exports_monthly.json")
        if os.path.exists(p):
            mirror["norway"]["lines"][code] = ssb(p)
    p = os.path.join(folder, "mirror", "comexstat_28046900_exports_monthly.json")
    if os.path.exists(p):
        mirror["brazil"]["lines"]["28046900"] = comexstat(p)
    with open(os.path.join(HERE, "data", "mirror_exports.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(mirror, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print("months", trade["months"][0], "to", trade["months"][-1], "missing", trade["months_missing"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python silicon-chip/pull_silicon_sourcing.py RAW_FOLDER")
    main(sys.argv[1])
