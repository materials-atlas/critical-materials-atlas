# Data tables for the transformer procurement page

Small derived tables. No raw downloads, PDFs or company documents are kept here; those stay with the research
records outside the repository. Read by `evidence.py` and `record_grid.py`.

| File | What it holds | Source and date | Written by |
| --- | --- | --- | --- |
| `comext_member_origin.json` | EU imports by importing member state and declared origin, CN 8504 21, 8504 22, 8504 23, 8504 90 13, 7225 11 and 7226 11, 2022 to 2025: value, net mass, supplementary units | Eurostat Comext DS-045409, update of 13 November 2026, fetched 13 December 2026 | `fetch_grid_records.py` |
| `comext_monthly_members.json` | Monthly imports by member state from all origins, China and Türkiye, January 2024 to September 2026, for CN 8504 23 00, 8504 90 13 and the two steel lines | same | `fetch_grid_records.py` |
| `exposure_inputs_2025.json` | Trade sums for the seven grid baskets of the exposure measure, 2024 and 2025 (with the UK and Northern Ireland rows needed to leave them out), and PRODCOM values for 2025 (DS-059367) and 2024 (DS-059358) | Eurostat Comext and PRODCOM, fetched 13 December 2026 | `fetch_grid_records.py` |
| `prodcom_members.json` | Sold production by member state for PRODCOM 27114120, 27114150, 27114180, 24105310, 24105410, with flags and rounding bases; 2019 to 2024 from DS-059358, 2025 from DS-059367 | Eurostat PRODCOM, updates of 20 October and 27 November 2026 | `fetch_grid_records.py` |
| `eu_layer_grid.json` | The shared Eurostat layer for this study (transformers, cores, steel): imports by origin, exports, monthly totals, line texts | `europe-own/data/grid-chain.json` | `pull_filed_inputs.py` |
| `filed_inputs.json` | Filed results used unchanged: the 2024 exposure analysis, the EU steel import series 2019 to 2025, the transformer unit-value coefficients, the 2024 US customs shares | `out/eu_grid_supply.json`, `eu-grid-supply/eurostat_audit.json`, `out/buildout_study.json`, `out/buildout_us.json` | `pull_filed_inputs.py` |
| `us_large_transformers.csv` | US general imports under HTS 8504.23.00 by ten-digit line, origin and year, 2012 to July 2026: items, USD, kg (kg recorded from 2026) | US Census Bureau trade data, extract of 18 September 2026 (`buildout-study/us_data/`) | `pull_filed_inputs.py` |
| `plants_transformers.csv` | EU plants making liquid-dielectric transformers above 10 MVA, with source, page and exact quotation | Company releases, annual reports, plant pages, a ministry release; trade press where the class says so; read 13 December 2026 | `pull_records.py` |
| `steel_plants.csv` | Grain-oriented steel plants and the Isbergues record, with quotations | Regulation (EU) 2026/2133; thyssenkrupp Steel and Stalprodukt documents | `pull_records.py` |
| `tariff_quotas.csv` | Safeguard tariff quotas 09.0535 to 09.0542: initial volume and balance in kg, status | TARIC quota consultation, last update 11 December 2026 | `pull_records.py` |
| `episodes.csv` | 46 dated records: grid delays and their stated causes, procurement contracts, lead-time statements, Europe (GB for comparison); translations marked | Operator, regulator, company and procurement documents | `pull_records.py` |
| `lead_times.csv` | Dated lead-time statements for transformers and their parts, with quotations | Official reports, ENTSO-E, national laboratories, companies | `pull_records.py` |
| `makers_added.csv` | Backlog, revenue, output and Europe statements of Chinese, Turkish, Indian and Korean makers, with quotations and translations | Company filings, read 13 December 2026 | `pull_records.py` |
