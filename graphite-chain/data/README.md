# Data of the graphite note

Small derived tables read by `record_graphite.py`. Written 13 December 2026. No raw downloads, PDFs or company
documents are kept here.

| File | What it holds | Source | Written by |
|---|---|---|---|
| `eu_lines.csv` | EU-27 imports from outside the EU by CN8 line and year, 2019 to 2025 (sums of months), and `2026-01..09` for January to September 2026: kg, EUR, China's kg and EUR, three leading origins by kg; exports to outside the EU (annual years only) | Eurostat Comext DS-045409, data stamp 13 November 2026, queried 13 December 2026 | `pull_graphite_tables.py` |
| `eu_origins.csv` | The same by declared origin: every named origin with at least 0.5% of a line-year's mass, the rest summed, and confidential or unnamed origins | as above | `pull_graphite_tables.py` |
| `eu_monthly.csv` | Monthly imports, January 2019 to September 2026, for CN 2504 10 00, 3801 10 00, 3801 10 10, 3801 10 90 and 8545 11 00: all origins and eleven named origins | as above | `pull_graphite_tables.py` |
| `importers.csv` | Each member state's imports and exports with countries outside the EU, by year 2019 to 2025 (`flow`), for CN 2504 10 00, 2504 90 00, 3801 10 00 and 8545 11 00, with the China-origin part of imports; and January to September 2026 imports for the monthly lines | as above | `pull_graphite_tables.py` |
| `importers_monthly.csv` | Each member state's monthly imports from outside the EU and from China, for the monthly lines | as above | `pull_graphite_tables.py` |
| `prodcom.csv` | EU-27 and member-state sold production with Eurostat's flags and rounding bases: natural graphite (08992910 to 2024, 08992310 in 2025), artificial graphite and preparations (23991400), carbon electrodes for furnaces (27901330), other carbon electrodes (27901350), carbon brushes (27901370); and PRODCOM's own import and export columns | Eurostat PRODCOM DS-059358 (update 20 October 2026) and DS-059367 (update 27 November 2026) | `pull_graphite_tables.py` |
| `embedded.json` | EU imports of lithium-ion accumulators (CN 8507 60 00) by year, and the content factors of the battery study | copied from `../battery-chain/data/customs_annual.csv` and `practice.json`, read only | `pull_graphite_tables.py` |
| `legal_lines.json` | Legal texts of the CN lines with validity dates, the WCO HS 2022 headings, and the US lines as reported by the US International Trade Commission | Eurostat CN file; WCO; USITC Publication 5719 | transcribed by hand, 13 December 2026 |
| `plants.json` | Register of graphite plants and projects in the EU-27, Norway and Switzerland: operator, place, stage, status with date and class, capacity, output, inputs, source keys (in `../evidence_inputs.json`); counts of EU strategic projects | USGS Minerals Yearbook 2024 country chapters, national geological surveys, Commission decisions and press releases, company statements, trade press | compiled by hand, 13 December 2026 |

Columns: `kg` is net mass in kilograms (Comext publishes units of 100 kg); `eur` is the statistical value in nominal
euros; `importer` is the member state whose statistics record the trade (not necessarily the place of use); `origin` is
the declared origin of the good, not of its inputs. Named origins reconcile with the extra-EU total within 1.5% in almost
every month and line. The exceptions are CN 2504 10 00 in 2019, when up to 16% of a month's mass had a confidential
origin, and single months of the small lines 2504 90 00, 3801 20 10 and 3801 30 00.
