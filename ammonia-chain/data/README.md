# Data tables of the ammonia study

All tables were made on 28 December 2026. Raw downloads and the documents themselves are kept outside the repository.

| File | Content | Source | Made by |
|---|---|---|---|
| `eu_trade_annual.csv` | code, flow, year, country, kg, eur, kg_n: EU-27 trade with every partner, 2019-2025, every line of the chain and the goods that hold nitrogen | Eurostat Comext DS-045409, updates of 15 and 16 December 2026 | `pull_ammonia_eu.py` |
| `eu_monthly.csv` | code, month, country, kg, eur: EU-27 imports by partner, monthly from January 2019 (main lines), and heading 3102 with the 3105 lines of Regulation (EU) 2025/1227 from Russia and Belarus from July 2024 | Eurostat Comext DS-045409 | `pull_ammonia_eu.py` |
| `eu_members_annual.csv` | code, year, importer, origin, kg, eur: each member state's imports by origin, main lines | Eurostat Comext DS-045409 | `pull_ammonia_eu.py` |
| `eu_prodcom.csv` | code, label, area, year, indicator, value: EU-27 sold production of class 20.15, with flags and rounding bases | Eurostat PRODCOM DS-059358 | `pull_ammonia_eu.py` |
| `eurostat_meta.json` | the update stamp of each Eurostat answer | Eurostat | `pull_ammonia_eu.py` |
| `prices_monthly.csv` | month, European and US gas prices (USD per MMBtu), urea price (USD per tonne), USD per EUR | World Bank Pink Sheet (2 December 2026); ECB | `pull_prices.py` |
| `ets_ammonia.json` | installations of the EU Emissions Trading System with main activity 41 (ammonia) or 38 (nitric acid), and installations that host an ammonia unit under another code; verified emissions 2019-2025 | European Commission, verified-emissions files and Union Registry operator extract | transcription |
| `plants.json` | ammonia sites in the EU-27: owner, capacity with basis, status with date and words, outputs, feed, registry installations | company, official and registry documents | transcription |
| `plant_events.json` | events 2021-2026 with date, words and class; association and Commission statements; company outputs | as listed | transcription |
| `ownership.json` | owners and control by origin, verdicts, the documents that would settle open points; EU origin rules | legal texts, company reports, development-bank pages, press reports (labelled) | transcription |
| `sourcing_links.json` | documented seller-to-buyer statements, counted and not counted | company statements, regulator's findings, contracts announced | transcription |
| `measures.json` | EU trade measures on ammonia and nitrogen fertilisers | legal texts | transcription |
| `customs_lines.json` | legal text, supplementary unit and mixing of each line; national splits | Combined Nomenclature 2025 and 2026, TARIC, Japan, China | transcription |
| `specs.json` | legal thresholds and producers' specifications | Regulations (EU) 2019/1009, 2019/1148, (EC) 2003/2003; producers' sheets | transcription |
| `factors.json` | nitrogen shares by formula and feed tables | PubChem, feed tables, FAO | transcription |
| `references.json` | world production, agency and Commission figures, Eurostat nitrogen use, producing countries' reports, EU reference sources | USGS, IEA, European Commission, Eurostat, national ministries | transcription |
| `documents.json` | every document cited, with address, date and class | | transcription |

No table has both a `reporter` and a `partner` column, and none has a column named `netwgt`.
