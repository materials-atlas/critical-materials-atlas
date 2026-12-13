# Derived tables for the battery study

Written 13 December 2026. Small tables only; no raw downloads, PDFs or company documents are kept here.

| File | What it holds | Source | Written by |
|---|---|---|---|
| `customs_annual.csv` | EU-27 imports from outside the EU by CN8 line and year (2022 to 2025 from monthly sums; `2026-01..09` = January to September 2026): kg, EUR, China's kg and EUR, three leading origins by kg | Eurostat Comext DS-045409, data stamp 13 November 2026, queried 13 December 2026 | `pull_battery_data.py` |
| `customs_monthly.csv` | The same lines by month, January 2022 to September 2026: kg, EUR, China's kg and EUR | as above | `pull_battery_data.py` |
| `importers.csv` | Imports by declaring member state (`importer`), per line and year or nine-month period: kg and EUR from outside the EU, and from China where fetched. For the two lithium lines the ten leading member states only, without a China split | as above; lithium lines from the shared layer `europe-own/data/battery-chain.json` | `pull_battery_data.py` |
| `importers_monthly.csv` | Graphite lines by declaring member state and month: kg from outside the EU and from China | as above | `pull_battery_data.py` |
| `goods_with_batteries.csv` | Annual EU-27 imports of cars, e-bikes, laptops and phones: kg, EUR and units, all origins and China (`origin_scope`) | as above | `pull_battery_data.py` |
| `prodcom.csv` | EU-27 sold production with Eurostat's flags and rounding bases, and published and confidential member states | Eurostat PRODCOM DS-059358 (update 20 October 2026) and DS-059367 (update 27 November 2026), via the shared layer | `pull_battery_data.py` |
| `plants.json` | Register of cell and material plants in the EU-27: status with date and class, capacity, output or utilisation, inputs, source keys | company statements, official documents, trade press (keys in `../evidence_inputs.json`) | compiled by hand, 13 December 2026 |
| `practice.json` | Material content per kWh (design models and teardown measurements), cell yields, dated qualification milestones, Chinese export-control texts | as named by each entry's source key | compiled by hand, 13 December 2026 |

Columns: `kg` is net mass in kilograms (Comext publishes units of 100 kg); `eur` is the statistical value in nominal euros;
`importer` is the member state whose statistics record the import (not necessarily the place of use); `origin` is the
declared origin of the good, not of its inputs. Named origins reconcile with the extra-EU total within 1.5% in every month
and line; the gap is trade with unnamed or confidential origins.

`pull_battery_data.py` reads a tidy extract of the Comext responses kept with the source downloads (outside the
repository) and is not run by the site's builder. `record_battery.py` reads only the files in this folder.
