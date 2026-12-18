# Data tables of the manganese study (16 December 2026)

Each file is read by `record_manganese.py` through `europe_section.py`. Files marked *pulled* are written by
`fetch_manganese_eu.py` from Eurostat answers kept outside the repository; files marked *transcribed* were copied from the
source named in the file, and every figure in them was checked against the saved document.

| File | What it holds | Source | How made |
|---|---|---|---|
| `eu_imports_by_origin.csv` | EU-27 imports from outside the EU by CN8 line, year (2019 to 2025) and declared origin: `kg` (net mass) and `eur` (statistical value). The row `Extra-EU total` is Eurostat's published total; named origins add up to it. | Eurostat Comext DS-045409, update of 16 December 2026 | pulled |
| `eu_exports_by_destination.csv` | EU-27 exports to outside the EU, same lines and years; destinations under 2% of a line's mass summed as `Other origins`. | same | pulled |
| `eu_imports_by_member_state.csv` | Imports by importing member state (`importer`) and origin, 2019 to 2025; origins under 2% of a member state's mass summed. | same | pulled |
| `eu_imports_monthly.csv` | EU-27 imports by month, January 2019 to October 2026 (NMC cathode material from January 2025), by origin; origins under 1% of a line's mass over the window summed, China always kept. | same | pulled |
| `eu_goods_trade.csv` | EU-27 imports and exports of goods that carry manganese inside them (steel headings 7201 to 7229, chapter 73, aluminium, batteries, cells, welding consumables, chapters 84, 85, 87), 2019 to 2025; origins under 3% summed. | same | pulled |
| `prodcom_manganese.json` | Sold production of manganese ore, ferromanganese, ferro-silico-manganese, manganese oxides and metal, EU-27 and reporting countries, with Eurostat's flags and rounding bases, 2019 to 2025. | Eurostat PRODCOM DS-059358 (to 2024) and DS-059367 (2025), update of 15 December 2026 | pulled |
| `eurostat_meta.json` | Dataset, update date of every answer, latest month. | Eurostat | pulled |
| `us_import_grades.csv` | US imports of ore, ferromanganese and silicomanganese by origin, gross weight and manganese content, 2022 and 2023. The grade signal by origin. | USGS Minerals Yearbook 2023, Manganese, table 5 (US Census Bureau records) | transcribed by script from the spreadsheet |
| `content_factors.json` | Grade classes, scenarios and factors used to turn mass into manganese, each with source and class. | Eramet registration document 2025; USGS; SCRREEN 2025; Aperam and Outokumpu data sheets; chemistry | transcribed |
| `customs_lines.json` | The finest customs split of each line: HS legal text, CN8, TARIC10, US HTS10, Japan nine-digit, China ten-digit, and what still mixes. | Implementing Regulation (EU) 2025/1926; TARIC; US Census import codes 2026; Japan's tariff of 1 April 2026; Regulation (EU) 2023/2120 | transcribed |
| `plants.json` | Plants in the EU and Norway: operator, place, product, status with dates, capacity and output kept apart, feed, class, sources. | company documents; EU regulations; SCRREEN | transcribed |
| `sourcing_links.json` | Documented sourcing links between named buyers with plants in Europe and their suppliers or owners, with the words of each source and its class (schema `sourcing-links/1`, as in the silicon study). | company pages and reports; EU regulations; trade press | transcribed |
| `trade_cases.json` | Figures and quotations from the ferro-alloy safeguard (2025) and the anti-dumping case on electrolytic manganese dioxide (2023, 2024). | Official Journal via the EU Publications Office | transcribed |
| `safeguard_quotas.csv` | The tariff quotas of the safeguard for each product and origin: first quarter and the first three years, tonnes, with order numbers. | Regulation (EU) 2025/2351, Annex III | transcribed |
| `eu_reference_sources.json` | The figures of the SCRREEN factsheets (2025, 2023), the JRC Raw Materials Information System, the 2023 criticality study and the Material System Analysis 2020 used in the cross-check. | as named in the file | transcribed |
| `eramet_ore_estimates.json` | Eramet's estimates of ore output by country, 2021 to 2025, million tonnes of manganese. | Eramet registration document 2025, p. 54 | transcribed |
| `sister_figures.json` | Figures printed on the steel alloying metals and battery notes for the same Eurostat series, for the builder's comparison. | those pages, read 16 December 2026 | transcribed |

Columns use `importer`, `origin`, `kg` and `eur`; no file has both a reporter and a partner column. Eurostat data are
reused under the Commission's reuse policy (CC BY 4.0).

Rebuild the pulled files, from the repository root:

    python manganese-chain/fetch_manganese_eu.py --cache <folder outside the repository>
    python manganese-chain/record_manganese.py
