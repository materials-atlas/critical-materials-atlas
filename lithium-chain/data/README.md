# Derived tables for the lithium study

Written 13 December 2026. Small tables only; no raw downloads, PDFs or company documents are kept here.

| File | What it holds | Source | Written by |
|---|---|---|---|
| `eu_annual.csv` | EU-27 trade with countries outside the EU by CN8 line, period and flow (`import`, `export`): kg, EUR. Periods 2019 to 2025 (sums of months) and `2026-01..09` | Eurostat Comext DS-045409, data stamp 13 November 2026, queried 13 December 2026 | `pull_lithium_data.py` |
| `eu_monthly.csv` | The same by month, January 2019 to September 2026 | as above | `pull_lithium_data.py` |
| `eu_origins.csv` | EU-27 imports from outside the EU by declared `origin` (ISO code; Q-codes are Eurostat's undisclosed partners) | as above | `pull_lithium_data.py` |
| `eu_destinations.csv` | EU-27 exports to outside the EU by `destination` | as above | `pull_lithium_data.py` |
| `importers.csv` | Imports by declaring member state (`importer`): from outside the EU and from other member states, kg and EUR | as above | `pull_lithium_data.py` |
| `exporters.csv` | Exports to outside the EU by declaring member state (`exporter`), with kg to China, Russia, the United Kingdom, South Korea, Turkey and the United States | as above | `pull_lithium_data.py` |
| `importers_monthly.csv` | Imports by member state, month and declared origin (outside the EU), for 2836 91 00, 2825 20 00 and 2530 90 40; `EXTRA_EU` is the member state's total from outside the EU | as above | `pull_lithium_data.py` |
| `prodcom.csv` | PRODCOM sold production by reporting country and year with Eurostat's flags (`C` confidential, `E` estimate, `R` rounded) and rounding bases; quantity in kg, value in EUR | PRODCOM DS-059358 (update 20 October 2026) and DS-059367 (update 27 November 2026) | `pull_lithium_data.py` |
| `plants.json` | Register of EU lithium plants and projects: status with date and class, capacity (nameplate or target) apart from output, inputs, source keys with addresses | company statements, official documents, trade press | compiled by hand, 13 December 2026 |
| `practice.json` | Atomic masses for formula contents; concentrate grade and recovery reported by producers; Kwinana output by quarter and nameplate; Kemerton design figures and status; Zimbabwe's export grade threshold | company quarterly reports, official texts (each entry keyed) | compiled by hand, 13 December 2026 |
| `episode.json` | Dated official texts and statements quoted on the page (EU Regulation 833/2014 and amendments; Zimbabwe; China's technology catalogue) | saved official texts and press | written from the saved records, quotations copied verbatim |
| `embedded.json` | Inputs to the Modelled lithium in imported accumulators: the battery study's 2025 tonnage of CN 8507 60 00, cathode-material shares of two design packs and one measured cell, cathode formulas | battery study data; Argonne 2023; Guenter and Wassiliadis 2022 | compiled by hand, 13 December 2026 |
| `portugal.json` | Portugal's mine production of lithium-mineral mixes, tonnes and thousand euros, 2017 to 2024 (provisional from 2021), with the USGS lithium content | DGEG mine production by substance (September 2025 file); USGS | compiled by hand, 13 December 2026 |

Columns: `kg` is net mass in kilograms (Comext publishes units of 100 kg); `eur` is the statistical value in nominal
euros; the declaring member state records the entry and is not necessarily the place of use; `origin` is the declared
origin of the good, not of its inputs. Named origins reconcile with the extra-EU import total within 2% in every line
and year; Eurostat's undisclosed partners (codes beginning with Q) are kept as named.

`fetch_lithium_comext.py` downloads the responses into a cache outside the repository and `pull_lithium_data.py` reads
that cache; neither is run by the site's builder. `record_lithium.py` reads only the files in this folder and the
study's other inputs in the repository.
