"""Copy the published records the page uses into small files in `data/`.

Reads files outside the repository (the saved downloads, and the shared Europe layer), so it
is not part of the site build. Run by hand:

    python data-centre-chain/pull_records.py --raw DIR

DIR is the folder of saved downloads, with the sub-folders `ireland`, `eu_scheme` and
`lead_times`. Writes:

* `data/ireland_cso.csv`: CSO table MEC02 summed by year as published in the release's Table 1
  (data-centre and all metered electricity, GWh; the share as the CSO rounds it);
* `data/eurostat_dc_electricity.csv`: Eurostat `isoc_env_ict_nrg`, electricity consumed by
  data-centre activities, GWh, EU member states, 2020 to 2024, with Eurostat's flags;
* `data/prodcom.json`: EU-27 sold production for the paired PRODCOM codes, copied from
  `europe-own/data/data-centre-chain.json`;
* `data/lead_times.csv`: the selected rows of the lead-time register, with their quotations.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SHARED = HERE.parent / "europe-own" / "data" / "data-centre-chain.json"
MEMBERS = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU", "IE", "IT",
           "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"}
# Rows of the lead-time register shown on the page (row numbers of the saved register).
LEAD_ROWS = (25, 28, 18, 0, 3, 4, 11, 38, 39, 48, 54)


def write_csv(path, header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    path.write_text(buffer.getvalue(), encoding="utf-8", newline="\n")


def ireland(raw):
    rows = {}
    for row in csv.DictReader((raw / "ireland" / "cso_data_centres.csv").open(encoding="utf-8")):
        rows.setdefault(row["period"], {})[row["metric"]] = row["value"]
    out = []
    for period in sorted(p for p in rows if len(p) == 4):
        r = rows[period]
        out.append((period, r["data_centres_gwh_published_table1"], r["all_metered_gwh_published_table1"],
                    r["dc_share_published"]))
    write_csv(DATA / "ireland_cso.csv", ("year", "data_centres_gwh", "all_metered_gwh", "share_published_pct"), out)


def eurostat(raw):
    out = []
    path = raw / "eu_scheme" / "eurostat_isoc_env_ict_nrg.csv"
    for row in csv.DictReader(path.open(encoding="utf-8")):
        geo = row["geo: Geopolitical entity (reporting)"].split(":")[0]
        if geo not in MEMBERS:
            continue
        flag = (row["OBS_FLAG: Observation status (Flag) V2 structure"] or row["CONF_STATUS: Confidentiality status (flag)"]).split(":")[0]
        out.append((geo, row["TIME_PERIOD: Time"], row["OBS_VALUE: Observation value"], flag))
    write_csv(DATA / "eurostat_dc_electricity.csv", ("member_state", "year", "gwh", "flag"), sorted(out))


def prodcom():
    shared = json.loads(SHARED.read_text(encoding="utf-8"))
    out = {"source": "Eurostat PRODCOM DS-059358 (to 2024) and DS-059367 (2025), copied from the shared Europe layer",
           "codes": {}}
    for product in shared["products"]:
        for item in product["production"]:
            entry = out["codes"].setdefault(item["code"], {"label": item["label"], "unit": item["unit"], "years": {}})
            for year, cell in item["years"].items():
                published = sorted(item["years"][year]["members_published"], key=lambda m: -(m["value_eur"] or 0))
                entry["years"][year] = {**cell["eu27"], "leading_member": published[0] if published else None}
    (DATA / "prodcom.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def lead_times(raw):
    rows = list(csv.DictReader((raw / "lead_times" / "lead_times.csv").open(encoding="utf-8")))
    header = list(rows[0].keys())
    write_csv(DATA / "lead_times.csv", ["row"] + header, [[n] + [rows[n][key] for key in header] for n in LEAD_ROWS])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--raw", required=True)
    args = parser.parse_args(argv)
    raw = Path(args.raw).resolve()
    DATA.mkdir(exist_ok=True)
    ireland(raw)
    eurostat(raw)
    prodcom()
    lead_times(raw)
    print("wrote ireland_cso.csv, eurostat_dc_electricity.csv, prodcom.json, lead_times.csv")


if __name__ == "__main__":
    main()
