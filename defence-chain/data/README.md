# Data of the defence note

Small derived tables read by `record_defence.py`. Made on 13 December 2026.

| File | What it holds | Source | Made by |
| --- | --- | --- | --- |
| `ga_ge_comext.json` | Gallium (CN 8112 92 89) and germanium (CN 8112 92 95): EU-27 imports from outside the EU by month and declared origin, January 2022 to September 2026; each member state's imports from outside the EU by year and origin. kg and EUR. | Eurostat Comext DS-045409, update of 13 November 2026 | `fetch_defence_comext.py`, `pull_defence_tables.py` |
| `ga_ge_monthly.csv` | The same monthly series by origin, for download (columns metal, cn8, month, origin, kg, eur). | as above | `pull_defence_tables.py` |
| `antimony_forms.json` | Antimony metal, ore, oxides and the sulphide line (CN 8110 10 00, 2617 10 00, 2825 80 00, 2830 90 11): extra-EU imports by year with China origin, and the two windows of the filed series (UK and Northern Ireland partners left out). | as above | `pull_defence_tables.py` |
| `europe_own_slices.json` | Annual EU imports, exports and PRODCOM sold production for the study's lines. | `europe-own/data/defence-chain.json` (Comext and PRODCOM DS-059358, DS-059367) | `pull_defence_tables.py` |
| `export_controls_c5.json` | The filed monthly antimony series (EU and US). | `out/export_controls.json` | `pull_defence_tables.py` |
| `mined_years.json` | Atlas BGS mine shares, antimony and tungsten. | `out/mined_years.json` | `pull_defence_tables.py` |
| `magnet_comext_2024.json` | EU magnet line, 2024, China and extra-EU. | `magnet-chain/out/comext_audit.json` | `pull_defence_tables.py` |
| `us_magnets_census.json` | US imports under 8505.11.00.50 and .70, all origins and China, 2016 to September 2026. | US Census Bureau HS10 general imports, as downloaded for the magnet study on 4 December 2026 | `pull_defence_tables.py` |
| `plants.json` | Register of European plants: operator, place, stage, status, capacity, output, feed, sources. | USGS Minerals Yearbook 2024 country chapters, company releases and filings, CRMA selection annexes, JRC | transcribed by hand, 13 December 2026 |
| `eu_measures.json` | EU measures with dates and exact quotations; CRMA strategic projects by material. | Official Journal acts, Commission communications and releases | transcribed by hand, 13 December 2026 |
| `tariff_lines.json` | Legal texts of the EU and US lines named on the page. | Combined Nomenclature 2026 and 2027; US HTS 2026 Revision 24 | transcribed by hand, 13 December 2026 |
