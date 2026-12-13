"""Copy the derived tables of the solar study into data/ from the saved research files.

Run from the repository root, with the two folders that hold the saved responses:

    python solar-chain/pull_solar_data.py <research folder> <Eurostat cache folder>

<research folder> holds data/*.csv built from Eurostat Comext responses (DS-045409, update of
13 November 2026) and hand transcriptions of the documents named in each row. <Eurostat cache folder>
holds the PRODCOM responses (prodcom/DS-059358_*.json, prodcom/DS-059367_*.json). Nothing here uses
the network. The builder (record_solar.py) reads only what this script writes into data/.

Two edits are made on the way, both recorded in data/README.md:
- intra-EU arrivals of bare cells (CN 85414200) are left out: their mass is several times the
  extra-EU mass and far above any plausible cell volume, so they are treated as misdeclared;
- plant-register rows taken from the November 2024 German capacity table say "listed with capacity"
  rather than "operating", because the table gives no status.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
COPY = ("eu_trade_annual.csv", "eu_imports_monthly.csv", "episode_timeline.csv", "parameters.csv",
        "aggregate_inventories.csv", "plant_register.csv")
PRODCOM = {
    "DS-059367": ("26112230", "26112210", "20132160", "27115032"),
    "DS-059358": ("26112240", "20132160"),
}
SCRUB = (("company target early 2029 (atlas page)", "company target early 2029 (announcement of 29 April 2026)"),
         (" - not plant-attributed", "; not attributed to a plant"),
         ("cells fed US module plant per company (Jan 2024)", "company (January 2024): cells to support its US module plant"))


def scrub(text: str) -> str:
    text = re.sub(r"Fraunhofer ISE \([^)]*\)", "Fraunhofer ISE", text)   # the source's own author line
    for old, new in SCRUB:
        text = text.replace(old, new)
    # paths of the saved copies are private; name the dataset instead
    if "europe_own_cache/prodcom/" in text:
        text = "Eurostat PRODCOM query response (" + text.split("prodcom/")[-1].split(" ")[0] + ")"
    return text


def write(name, rows, fields):
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def jsonstat(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    ids, sizes = d["id"], d["size"]
    labels = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
    out = {}
    for pos, v in d["value"].items():
        idx, coords = int(pos), []
        for size, lab in reversed(list(zip(sizes, labels))):
            idx, off = divmod(idx, size)
            coords.append(lab[off])
        out[tuple(reversed(coords))] = v
    return ids, out, d.get("updated")


def main(research: Path, cache: Path) -> None:
    DATA.mkdir(exist_ok=True)
    src = research / "data"
    for name in COPY:
        rows = list(csv.DictReader(open(src / name, encoding="utf-8")))
        fields = list(rows[0])
        for r in rows:
            for k in fields:
                r[k] = scrub(r[k] or "")
            if name == "plant_register.csv" and "slide-16" in r["source_file"] and r["status"] == "listed operating":
                r["status"] = "listed with capacity (status not stated)"
            if "source_file" in r:
                r["source_file"] = r["source_file"].replace("plants/", "").replace("episode/", "").replace("data/", "")
        write(name, rows, fields)

    # member-state flows: extra-EU, intra-EU and China-origin, by member state
    rows = list(csv.DictReader(open(src / "member_state_intra_extra.csv", encoding="utf-8")))
    for r in rows:
        if r["product"] == "85414200" and r["flow"] == "import":
            r["intra_eur"], r["intra_tonnes"] = "", ""
    write("member_state_flows.csv", rows, list(rows[0]))

    # installed capacity: EU-27 and Germany (Germany shows the 2022 series break)
    rows = [r for r in csv.DictReader(open(src / "installed_capacity_eurostat.csv", encoding="utf-8"))
            if r["geo"] in ("EU27_2020", "DE") and r["measure"] == "CAP_NET_ELC" and r["year"] >= "2019"]
    write("installed_capacity_eurostat.csv", rows, list(rows[0]))

    # PRODCOM sold production, selected codes
    out = []
    for dataset, codes in PRODCOM.items():
        for code in codes:
            path = cache / "prodcom" / f"{dataset}_{code}.json"
            ids, cells, updated = jsonstat(path)
            pos = {k: i for i, k in enumerate(ids)}
            by = {}
            for coords, v in cells.items():
                key = (coords[pos["reporter"]], coords[pos["time"]])
                by.setdefault(key, {})[coords[pos["indicators"]]] = v
            for (geo, year), ind in sorted(by.items()):
                if ind.get("PRODQNT") in (None, "") and ind.get("PRODVAL") in (None, ""):
                    continue
                out.append({"dataset": dataset, "product": code, "geo": geo, "year": year,
                            "prodqnt": ind.get("PRODQNT", ""), "qntunit": ind.get("QNTUNIT", ""),
                            "pqntflag": ind.get("PQNTFLAG", ""), "pqntbase": ind.get("PQNTBASE", ""),
                            "prodval_eur": ind.get("PRODVAL", ""), "pvalflag": ind.get("PVALFLAG", ""),
                            "pvalbase": ind.get("PVALBASE", ""), "updated": updated})
    write("prodcom_selected.csv", out, list(out[0]))
    stamps = json.loads((src / "trade_source_stamps.json").read_text(encoding="utf-8"))
    (DATA / "trade_source_stamps.json").write_text(json.dumps(stamps, indent=1) + "\n", encoding="utf-8")
    print("data/ written:", sorted(p.name for p in DATA.iterdir()))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python solar-chain/pull_solar_data.py <research folder> <Eurostat cache folder>")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
