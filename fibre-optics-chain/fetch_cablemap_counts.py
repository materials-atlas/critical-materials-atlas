"""Count submarine cable systems by supplier from TeleGeography's public Submarine Cable Map.

Network, run by hand; the site build never calls it. Usage, from the repository root:

    python fibre-optics-chain/fetch_cablemap_counts.py --cache DIRECTORY

DIRECTORY must be outside the repository. The map's index (all.json) and one record per cable
(cables/<id>.json) are kept there, fetched one at a time with a pause, and read from there on a later
run. Only derived counts are written here (data/submarine_cables.json); the records themselves are not
copied into the repository. TeleGeography states that references to its public maps are available under
the Creative Commons Attribution-ShareAlike 4.0 licence and that its underlying databases are for
subscribers; the counts here are attributed to the map.
"""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import re
import sys
import time
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "submarine_cables.json"
API = "https://www.submarinecablemap.com/api/v3/cable/"
GROUPS = [("ASN", {"ASN"}), ("SubCom", {"SubCom"}), ("NEC", {"NEC"}), ("HMN Tech", {"HMN Tech"}),
          ("Prysmian, including NSW", {"Prysmian", "Norddeutsche Seekabelwerke GmbH (NSW)"}), ("Xtera", {"Xtera"}),
          ("Nexans", {"Nexans"}), ("Other single suppliers", None)]
BIG4 = {"ASN", "SubCom", "NEC", "HMN Tech"}


def get(url, path):
    if not path.exists():
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            path.write_bytes(r.read())
        time.sleep(1.0)
    return json.loads(path.read_text(encoding="utf-8"))


def km(text):
    if not text:
        return 0
    m = re.match(r"\s*([\d,\.]+)\s*km", text)
    return int(float(m.group(1).replace(",", ""))) if m else 0


def main():
    if "--cache" not in sys.argv:
        raise SystemExit("usage: fetch_cablemap_counts.py --cache DIRECTORY (outside the repository)")
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]).resolve()
    if HERE.parent in cache.parents:
        raise SystemExit("the cache folder must be outside the repository")
    (cache / "cables").mkdir(parents=True, exist_ok=True)
    index = get(API + "all.json", cache / "all.json")
    records = [get(API + f'{c["id"]}.json', cache / "cables" / f'{c["id"]}.json') for c in index]

    def group(sup):
        names = {s.strip() for s in sup.split(",")} if sup else set()
        if not names:
            return "No supplier named"
        if len(names) > 1 and not names <= {"Prysmian", "Norddeutsche Seekabelwerke GmbH (NSW)"}:
            return "Two or more suppliers"
        for label, members in GROUPS:
            if members and names <= members:
                return label
        return "Other single suppliers"

    counts = defaultdict(lambda: {"built_2020_2024": {"systems": 0, "km": 0}, "planned": {"systems": 0, "km": 0}})
    for r in records:
        g = group(r.get("suppliers"))
        if r.get("is_planned"):
            slot = "planned"
        elif r.get("rfs_year") and 2020 <= r["rfs_year"] <= 2024:
            slot = "built_2020_2024"
        else:
            continue
        counts[g][slot]["systems"] += 1
        counts[g][slot]["km"] += km(r.get("length"))
    order = [g for g, _ in GROUPS] + ["Two or more suppliers", "No supplier named"]
    groups = [{"label": g, **counts[g]} for g in order]

    def share(slot, labels):
        named = sum(c[slot]["km"] for g, c in counts.items() if g != "No supplier named")
        return sum(counts[g][slot]["km"] for g in labels) / named

    built = [r for r in records if not r.get("is_planned") and r.get("rfs_year") and 2020 <= r["rfs_year"] <= 2024]
    planned = [r for r in records if r.get("is_planned")]
    summary = {
        "systems_total": len(records),
        "share_with_supplier_named": sum(1 for r in records if r.get("suppliers")) / len(records),
        "systems_ready_2020_2024": len(built),
        "systems_with_supplier_named_2020_2024": sum(1 for r in built if r.get("suppliers")),
        "systems_planned": len(planned),
        "systems_planned_supplier_named": sum(1 for r in planned if r.get("suppliers")),
        "planned_ready_years": sorted({r["rfs_year"] for r in planned if r.get("rfs_year")}),
        "asn_share_of_named_km_2020_2024": share("built_2020_2024", ["ASN"]),
        "big4_share_of_named_km_2020_2024": share("built_2020_2024", ["ASN", "SubCom", "NEC", "HMN Tech"]),
        "big4_share_of_named_km_planned": share("planned", ["ASN", "SubCom", "NEC", "HMN Tech"]),
        "km_named_2020_2024": sum(c["built_2020_2024"]["km"] for g, c in counts.items() if g != "No supplier named"),
        "km_unnamed_2020_2024": counts["No supplier named"]["built_2020_2024"]["km"],
        "groups": groups,
    }
    out = {"source": "TeleGeography, Submarine Cable Map, public map data (www.submarinecablemap.com), read 13 December 2026",
           "licence_read": "TeleGeography, Map citation page, read 13 December 2026: references to its publicly available maps are under "
                           "Creative Commons Attribution-ShareAlike 4.0 and TeleGeography must be credited; access to the underlying "
                           "databases is restricted to subscribers. This file holds derived counts only.",
           "definitions": {"built_2020_2024": "ready-for-service year 2020 to 2024 and not marked as planned",
                           "planned": "marked as planned in the map", "km": "the map's stated system length",
                           "groups": "the supplier field of the map; Prysmian and NSW (owned by Prysmian since 2018) are one row; "
                                     "a system naming two or more other suppliers is counted once in its own row"},
           "summary": summary}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT.name, summary["systems_total"], "systems")


if __name__ == "__main__":
    main()
