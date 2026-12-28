# Data tables of the titanium study

Made on 16 December 2026. Masses are in kg, values in euros, unless a column says otherwise. No table pairs a reporting
country with a partner column: EU imports use `importer` and `origin`, exports use `destination`.

| File | What it holds | Source | How it was made |
| --- | --- | --- | --- |
| `eu_trade_annual.csv` | EU-27 trade with countries outside the EU, by CN line (2614 00 00, 2620 99 60, 2823 00 00, 3206 11 00, 3206 19 00, 7202 91 00), flow and year, 2015-2025 | Eurostat Comext DS-045409, update of 16 December 2026 | `fetch_titanium_comext.py`; partner `EXT_EU27_2020`; kg = quantity in 100 kg x 100 |
| `eu_imports_by_origin.csv` | The same lines, imports by declared origin outside the EU, 2015-2025 | Comext | same script; two-letter partners that are not member states (QV, QW, QZ: not specified) |
| `eu_exports_by_destination.csv` | The same lines, exports by destination outside the EU, 2015-2025 | Comext | same script |
| `eu_imports_by_importer.csv` | Imports by importing member state, from all origins outside the EU (`extra-EU`) and by named origin, 2019-2025 | Comext | same script |
| `eu_imports_monthly.csv` | EU-27 monthly imports by origin outside the EU, January 2019 to October 2026 | Comext | same script |
| `eu_pigment_monthly_by_importer.csv` | Monthly imports of 3206 11 00 and 2823 00 00 by member state, from China and from all origins outside the EU, 2022 to October 2026 | Comext | same script |
| `eu_goods_imports.csv` | EU-27 imports of goods that carry titanium dioxide or titanium (headings 3207, 3208, 3209, 3210, 3212, 3215, 4811, 8411, 8807, 9021), from China and from all origins outside the EU, 2023-2025 | Comext | same script |
| `prodcom_sold_production.csv` | Sold production, PRODCOM 07291930 (titanium ores), 20121150 (titanium oxides, kg of TiO2), 20122415 and 20122419 (titanium dioxide pigments with 80% or more and with less, kg of TiO2), 24101255 (ferro-titanium), 24453041 and 24453042 (titanium metal); EU-27, member states, Norway and the United Kingdom; Eurostat's flags as printed (:C confidential, :E estimated, :R rounded) | Eurostat PRODCOM DS-059358 (to 2024) and DS-059367 (2025), update of 15 December 2026 | same script |
| `eurostat_updates.json` | The update stamp of each Eurostat response | Eurostat | same script |
| `metal_eu_trade_annual.csv`, `metal_eu_imports_by_origin.csv`, `metal_eu_imports_by_importer.csv`, `metal_eu_imports_monthly.csv`, `metal_sponge_usgs.csv` | The titanium metal tables of the aerospace study (CN 8108 lines; sponge output by country), copied byte for byte so that both studies print the same figures | Comext update of 13 November 2026; USGS Mineral Commodity Summaries 2021-2026 | copied from `../aerospace-chain/data/`; a test checks that the copies are identical |
| `europe_evidence.json` | The European Commission's anti-dumping findings on titanium dioxide (tables, duties, quotations), the plant register, the content factors and grade-mix scenarios, the factors for titanium dioxide inside goods, and the figures of the SCRREEN2 factsheet and the JRC's Raw Materials Information System | Regulations (EU) 2024/1923 and 2025/4; company pages and reports; Eurofound; trade press; NGU; USGS; RPA (2017); SCRREEN2 (2024); RMIS (read 16 December 2026) | typed from saved documents; every quotation was checked word for word against the saved text |
| `sourcing_links.json` | Documented sourcing links (who buys from whom), in the schema of the silicon study | as listed in its `sources` block | typed; quotations checked word for word |
| `deposits.json` | The deposits and operations behind each origin of EU ore and slag imports (deposit type, products, stated grades, co-products, published impurities, route), product classes with TiO2 grade ranges, the 2025 flows by origin and member state with their class, the route of each member state's pigment plants, route requirements, impurity analyses, the BREF's 2002 capacities and the plant capacities used for the 2022-2023 floor | Operators' reports and pages, USGS, NGU, the Indian Bureau of Mines, the State Property Fund and State geological service of Ukraine, BGS, the EU BREF (2007), a review article (2014), a journal paper (2015), a patent text (1991) | typed from saved documents on 18 December 2026; quotations checked word for word, two on page images |
| `code_resolution.json` | The finest public split of each customs line: HS, EU CN and TARIC, US 10-digit, Japan 9-digit, China 8-digit | CN 2026; TARIC as republished by the UK Trade Tariff (Northern Ireland); US Census code file 2026; Japan Customs; China's 2026 tariff | typed from saved schedules |

The 16 December 2026 update revises the 2024 and 2025 figures of the metal lines by less than 1% against the copies
used here (for example 8108 90 90 in 2025: 5,593 t against 5,554 t); the page keeps the aerospace study's figures and
says so.

Downloads are kept outside the repository. The Comext and PRODCOM tables can be rebuilt with
`python titanium-chain/fetch_titanium_comext.py RAW_DIR titanium-chain/data` (network, no key).
