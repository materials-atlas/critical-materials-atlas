# Data tables of the vanadium study (16 December 2026)

Each file is read by `europe_tables.py` and `record_vanadium.py`. Files marked *pulled* are written by
`pull_vanadium_tables.py` from Eurostat downloads kept outside the repository (fetched by `fetch_comext_vanadium.py`);
files marked *transcribed* were copied from the source named in each row or in the file, and every figure in them was
checked against the saved document.

| File | What it holds | Source | How made |
|---|---|---|---|
| `eu_imports_by_origin.csv` | EU-27 imports from outside the EU by CN8 line, year (2019 to 2025) and declared origin: `kg` (net mass) and `eur` (statistical value). The row `Extra-EU total` is Eurostat's total. Lines: 2615 90 00, 2619 00 90 (to 2022), 2619 00 95 and 2619 00 97 (from 2023), 2620 99 95, 2825 30 00, 2841 90 30, 2849 90 50, 2850 00 20, 7201 50 10, 7202 92 00, 8112 92 21, 8112 92 91, 8112 99 70. | Eurostat Comext DS-045409, update of 16 December 2026 | pulled |
| `eu_imports_by_member_state.csv` | The same by importing member state (`importer`), with each member state's `Extra-EU total` and `Intra-EU total`. | same | pulled |
| `eu_exports_by_destination.csv` | EU-27 exports to outside the EU by line, year and destination. | same | pulled |
| `eu_imports_monthly.csv` | Monthly imports of 2825 30 00 and 7202 92 00, January 2019 to October 2026, EU-27 and Czechia, Austria, the Netherlands and Germany, for selected origins. | same | pulled |
| `eu_goods_imports.csv` | EU-27 imports from outside the EU of steel (headings 7206 to 7229, 7301 to 7306 and tool and high-speed steel lines), titanium (8108), catalysts (3815) and accumulators (8507 80), 2019 to 2025, by origin; origins under 2% of a code's mass summed as `Other origins`. | same | pulled |
| `prodcom.json` | EU-27 sold production of ferro-vanadium (24101265) and vanadium oxides and hydroxides (20121960), with Eurostat's flags and rounding bases. | Eurostat PRODCOM DS-059358 (to 2024), DS-059367 (2025) | pulled |
| `comext_vintage.json` | The Eurostat update stamp of every download used. | Eurostat | pulled |
| `code_resolution.json` | Each customs line from HS6 to EU CN8 and TARIC, US HTS10, Japan's nine-digit and China's ten-digit lines, with legal text and what the line mixes. | Eurostat CN list; Northern Ireland online tariff; US HTS 2026 Rev. 23; Japan Customs; a third-party compilation of China's codes | transcribed |
| `content_factors.json` | Conversion steps from customs mass to vanadium content, grade-mix scenarios, and factors for vanadium inside goods. | chemistry; USGS; Czech Vanadium; US Census as transcribed by the steel alloying metals study; SCRREEN2; Vanitec; worldsteel; producers' data sheets | transcribed |
| `plants.csv` | Plant register: operator, place, stage, status with dates, capacity and output with their basis, feed and origin, class, sources. | company filings and pages, USGS country chapters, European Commission, press | transcribed |
| `company_records.json` | Czech Vanadium's output 2020 to 2025 and dated statements; Treibacher's statements; the Commission's 2007 findings. | Czech commercial register (scanned reports read as page images); company pages; European Commission | transcribed |
| `sourcing_links.json` | Documented sourcing links (schema `sourcing-links/1`, as in the silicon study). | as named in each link | transcribed |
| `legal_events.csv` | EU sanctions measures on Russian ferro-alloys, vanadium oxide and slag. | Official Journal through the Publications Office | transcribed |
| `eu_reference.json` | Figures of the SCRREEN2 factsheet, the JRC Raw Materials Information System and the 2023 criticality study. | as named | transcribed (RMIS read through its public data endpoints) |

Columns use `importer`, `origin`, `destination`, `kg` and `eur`; no file has both a reporter and a partner column.
