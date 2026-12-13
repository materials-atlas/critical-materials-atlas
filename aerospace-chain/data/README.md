# Tables of records for the aerospace study

All tables were made on 13 December 2026. Masses are in kg, values in euros. No table pairs a reporting country with a
partner column: EU imports use `importer` and `origin`, exports use `destination`.

| File | What it holds | Source | How it was made |
| --- | --- | --- | --- |
| `eu_trade_annual.csv` | EU-27 trade with countries outside the EU, by CN line (8108 20 00, 8108 30 00, 8108 90 30/50/60/90, 8112 41 90), flow and year, 2015-2025 | Eurostat Comext DS-045409, updated 13 November 2026 | `fetch_aerospace_records.py`; partner `EXT_EU27_2020`; kg = quantity in 100 kg x 100 |
| `eu_imports_by_origin.csv` | EU-27 imports by declared origin outside the EU, same lines, 2015-2025 | Comext | same script; two-letter partners that are not member states (QV, QW: not specified) |
| `eu_imports_by_importer.csv` | Imports by importing member state, from all origins outside the EU (`extra-EU`) and from 14 named origins, titanium lines, 2019-2025 | Comext | same script |
| `eu_imports_monthly.csv` | EU-27 monthly imports, titanium lines, from outside the EU and from Russia, Saudi Arabia, Japan, China, Kazakhstan and the US, January 2019 to September 2026 | Comext | same script |
| `eu_scrap_exports_by_destination.csv` | EU-27 exports of titanium waste and scrap by destination, 2019, 2021, 2023-2025 | Comext | same script |
| `prodcom_sold_production.csv` | Sold production, PRODCOM 24453041 (unwrought titanium), 24453042 (wrought titanium, from 2022), 24453043 (the same before 2022), 24453097 (unwrought rhenium); EU-27 and member states; flags as printed (E estimated, R rounded) | Eurostat PRODCOM DS-059358 (to 2024, updated 20 October 2026) and DS-059367 (2025, updated 27 November 2026) | same script; members listed in the script only |
| `sponge_usgs.csv` | Titanium sponge output by country 2019-2025 and year-end operating capacity 2023 and 2025, tonnes, with the USGS edition | USGS Mineral Commodity Summaries 2021-2026, titanium chapters | typed from the saved chapters; each year from the latest edition that prints it |
| `deliveries.csv` | Airbus deliveries by family 2019-2025 and to 30 November 2026; Boeing deliveries by model 2021-2025 | Airbus orders and deliveries workbook (sheet "Historical deliveries"); Boeing Form 10-K deliveries tables | Boeing by model from differences of cumulative counts; totals as printed |
| `ge_engine_units.csv` | GE Aerospace commercial engine and LEAP sales units, 2019-2025 | GE Form 10-K for 2021, 2023, 2024 and 2025 | typed; 2020 as restated in the report for 2021 |
| `episode_events.csv` | Legal and company record, with exact quotations | Federal Register, EUR-Lex, Canada Gazette, company filings, JRC | typed; `source` is a key of `evidence_inputs.json` |

Downloads are kept outside the repository. The Comext and PRODCOM tables can be rebuilt with
`python aerospace-chain/fetch_aerospace_records.py RAW_DIR`.
