# Data tables of the steel alloying metals study (13 December 2026)

Each file is read by `record_steel.py`. Files marked *pulled* are written by `pull_europe_steel.py` from Eurostat
downloads kept outside the repository; files marked *transcribed* were copied by hand from the source named in each
row or below, and every figure in them was checked against the saved document.

| File | What it holds | Source | How made |
|---|---|---|---|
| `eu_imports_by_origin.csv` | EU-27 imports from outside the EU by CN8 line, year (2019 to 2025) and declared origin: `kg` (net mass) and `eur` (statistical value). The row `Extra-EU total` is Eurostat's published total; named origins add up to it in every line and year. | Eurostat Comext DS-045409, update of 13 November 2026 | pulled |
| `eu_imports_by_member_state.csv` | The same by importing member state (`importer`), 2021 to 2025. | same | pulled |
| `eu_imports_monthly.csv` | Monthly imports, January 2021 to September 2026, summed by product (`product`): EU-27 rows by origin (origins under 1% of a product's mass over the window summed as `Other origins`) and member-state rows for Russia, Indonesia, Norway, Iceland, South Africa and Zimbabwe. | same | pulled |
| `eu_stainless_trade.csv` | EU-27 imports and exports of stainless steel, headings 7218 to 7223, 2023 to 2025, total and eight partners. | same | pulled |
| `eu_exports.csv` | EU-27 exports to outside the EU by product, 2022 to 2025. | `europe-own/data/steel-alloys-chain.json` (shared layer) | pulled |
| `prodcom.json` | Sold production by PRODCOM code, EU-27 and published countries, with Eurostat's flags and rounding bases, 2019 to 2025. Ferro-silicon codes 24101235 and 24101239 fetched for this study; the others copied from the shared layer. | Eurostat PRODCOM DS-059358 (to 2024), DS-059367 (2025) | pulled |
| `plants.csv` | Plant register: operator, place, alloys, status with dates, capacity and its basis, latest output and its basis, feed, class, sources (URLs). | company reports and releases, USGS Minerals Yearbook 2024 country chapters, HRADF, national registers | transcribed |
| `usgs_ferroalloys_2019_2022.csv` | Output by country and alloy, tonnes gross weight, 2019 to 2022, with the years USGS marks as estimated. | USGS Minerals Yearbook 2022, Ferroalloys, table 8 (cells read from the spreadsheet) | transcribed |
| `statements.csv` | Dated company, association and official statements quoted on the page, with class and URL. | as named in each row | transcribed |
| `legal_events.csv` | Dated legal texts: Indonesia's ore export ban, WTO DS592, the EU, UK and US measures on Russian ferro-alloys, the EU safeguard of 2025, the 2022 state-aid crisis framework. | Official Journal, legislation.gov.uk, Federal Register, Indonesian ministry, WTO | transcribed |
| `eu_recycling_rates.csv` | EU end-of-life recycling input rates, 2023 and 2020 studies, beside the US figures USGS gives. | European Commission CRM studies (2023 Annex 11; 2020 table 4), USGS MCS 2026 | transcribed |
| `japan_ferronickel.csv` | Japan's imports under codes 7202.60-010 (less than 33% nickel) and 7202.60-090, by origin, kg and thousand yen, 2019 to 2026 (January to October, preliminary). | Ministry of Finance, Trade Statistics of Japan, files on e-Stat | transcribed by script from the CSV files |
| `us_chromium_ore.csv` | US imports of chromium ore by HTS line 2610.00.0020, .0040, .0060: gross tonnes and Cr2O3 tonnes, total and South Africa, 2022 to 2025. | US Census Bureau, read on 25 November 2026 (the service now asks for a key) | transcribed by script |

Columns use `importer`, `origin`, `kg` and `eur`; no file has both a reporter and a partner column.

Rebuild the pulled files, from the repository root:

    python steel-alloys-chain/pull_europe_steel.py --private <folder with the downloads>
    python steel-alloys-chain/record_steel.py
