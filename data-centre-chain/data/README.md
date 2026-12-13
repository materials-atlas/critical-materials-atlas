# Data tables of the data-centre study

All read 13 December 2026. Derived, small; no raw downloads are kept here.

| File | Source | Made by | Content |
|---|---|---|---|
| `lines.json` | Eurostat, Comext metadata `CN.txt` (Combined Nomenclature with validity dates) | copied from `CN.txt` by a script run outside the build; verdicts set by hand | 32 CN lines: legal text, validity, group, verdict (`basket` or `single product`) and what else the line holds |
| `eu_imports.json` | Eurostat Comext DS-045409, update of 13 November 2026 | `pull_comext_tables.py` | EU-27 imports from outside the EU by line, 2022 to 2025 (kg, EUR, supplementary units), six leading origins, China and United States, six leading importing member states for 2025, exports, monthly import value from January 2024 to September 2026 |
| `ireland_cso.csv` | Central Statistics Office (Ireland), table MEC02, release of 7 July 2026 | `pull_records.py` | Data-centre and all metered electricity, GWh, 2015 to 2025, with the CSO's rounded share |
| `eurostat_dc_electricity.csv` | Eurostat `isoc_env_ict_nrg`, dataflow of 8 July 2026 | `pull_records.py` | Electricity consumed by data-centre activities, GWh, member states, 2020 to 2024, with Eurostat flags (`C` confidential, `e` estimated) |
| `prodcom.json` | Eurostat PRODCOM DS-059358 and DS-059367, via `../europe-own/data/data-centre-chain.json` | `pull_records.py` | EU-27 sold production for the paired PRODCOM codes, with flags and the leading member state |
| `lead_times.csv` | Published statements; each row names its body, date, URL, page and exact quotation | `pull_records.py` | The eleven lead-time rows shown on the page |

Column names follow the site's rule: importers and origins are named `importer` and `origin`; no file has both a reporter and a partner column.
