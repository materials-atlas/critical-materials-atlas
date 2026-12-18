# Data tables of the nickel study (13 December 2026; stainless tables 16 December 2026)

Each file is read by `record_nickel.py`. Files marked *fetched* are written by `fetch_nickel_europe.py derive` from Eurostat
responses kept outside the repository (the script's `download` step fetches them; neither step is run by the site build).
Files marked *transcribed* were copied by hand from the source named in the file or below, and every figure in them was checked
against the saved document.

| File | What it holds | Source | How made |
|---|---|---|---|
| `eu_trade_annual.csv` | EU-27 imports and exports with countries outside the EU, by CN8 line, year (2019 to 2025) and declared origin or destination (`origin`): `kg` (net mass) and `eur` (statistical value). The row `Extra-EU total` is Eurostat's published total. Lines: 2604 00 00, 7202 60 00, 7501 10 00, 7501 20 00, 2833 24 00, 2825 40 00, 7502 10 00, 7502 20 00, 7504 00 00, 7503 00 10, 7503 00 90. | Eurostat Comext DS-045409, update of 13 November 2026 | fetched |
| `eu_imports_by_member_state.csv` | The same imports by importing member state (`importer`) and origin, 2019 to 2025, origins outside the EU only. | same | fetched |
| `eu_imports_monthly.csv` | Monthly EU-27 imports by line, January 2019 to September 2026; origins under 1% of a line's mass over the window summed as `Other origins`. | same | fetched |
| `stainless_lines.csv` | Every CN8 line of stainless steel valid in any year from 2019 (headings 7218 to 7223; stainless tubes, pipes and fittings of 7304, 7306 and 7307; stainless waste and scrap, 7204 21): first and last year, the nickel class its legal text states (`ge_2.5`, `lt_2.5`, `ni_28_31`, `not_stated`, `scrap_ge_8`, `scrap_lt_8`), a product form, the paired line on the other side of 2.5% for the same product and size, and the legal text. | Eurostat CN.txt | fetched (`fetch_stainless.py`) |
| `eu_stainless_annual.csv` | EU-27 imports and exports with countries outside the EU-27, by year (2019 to 2025, and 2026 for the months in `months`), nickel class, product form and declared origin or destination: `kg`, `eur`. Origins under 0.5% of a class's imports (3% of its exports) over the window are summed as `Other origins`; `Extra-EU total` is the sum of all. | Eurostat Comext bulk files (annual files for full years, monthly files for 2026) | fetched (`fetch_stainless.py`) |
| `eu_stainless_lines_annual.csv` | The same, by CN8 line, Extra-EU totals only. | same | fetched |
| `eu_stainless_by_member_state.csv` | Imports in headings 7218 to 7223 by year, nickel class, importing member state (`importer`) and origin (origins under 2% of a class summed as `Other origins`). | same | fetched |
| `eu_stainless_paired_quarterly.csv` | Imports by quarter (January 2019 to the latest month), origin and pair of lines: the line at 2.5% nickel or more (`cn8_ge`) and its twin under 2.5% (`cn8_lt`), with `kg` and `eur` of each. Origins under 1% of the paired tonnage summed as `Other origins`. | same (monthly files) | fetched |
| `ecb_usd_per_eur_monthly.csv` | ECB euro reference rate for the US dollar, monthly average, to put the World Bank nickel price in euros. | ECB Data Portal, series EXR.M.USD.EUR.SP00.A | fetched |
| `grade_mix.json` | Nickel and chromium contents by grade family (central, low, high) with the data sheet behind each; which grades fall on each side of 2.5%; the records of series mix (world 2019 chart reading and 2013; China by year; Jindal Stainless; an Indian interview; an Indonesian press report); regulators' statements; the signal's tests; the four scenarios. | producers' data sheets (Outokumpu, Jindal Stainless), the industry association's 2020 edition, the Chinese association's releases, Jindal Stainless results, Official Journal acts | transcribed |
| `eu_reference_figures.json` | The rows of the cross-check with the Commission's criticality study of 2023, the SCRREEN factsheets (2023 and 2025) and the Material System Analysis of 2020, with what each counts and why it differs. | as named in each row | transcribed |
| `prodcom.json` | EU-27 and member-state sold production of ten nickel product codes, 2019 to 2025, with Eurostat's flags (C confidential, E estimate, R rounded with its base). | Eurostat PRODCOM DS-059358 (update of 20 October 2026) and DS-059367 (update of 27 November 2026) | fetched |
| `plants.csv` | Plant register: operator, plant, stage, product, status with dates, capacity and its basis, output 2024 and 2025 and its basis, feed, class, source URLs. | company reports and releases (Boliden, Glencore, Terrafame, BASF), USGS Minerals Yearbook 2024 country chapters, Commission Decision (EU) 2025/840, Hellenic Republic Asset Development Fund | transcribed |
| `usgs_country_nickel.csv` | Nickel output rows of the production tables for Finland, France, Greece and Norway, 2020 to 2024, as printed (read from the page images, not from extracted text, which misaligns the columns). | USGS Minerals Yearbook 2024, country chapters | transcribed |
| `practice.json` | Nickel contents with what each rests on and its class: legal definition of unwrought nickel, sulphate formula masses, matte contents reported by USGS, ferronickel contents by origin (copied from the steel study, which measured them in US imports; the builder checks them against that file), stainless grades, and the finer lines of the US and Japanese schedules. | WCO HS 2017 chapter 75; USGS Minerals Yearbook 2021, nickel; producer data sheets; US HTS; Japan Customs tariff schedule, 1 January 2026 | transcribed |
| `legal_events.csv` | Dated legal texts and events with the words quoted: the LME suspension of 8 March 2022 (as found by the High Court), the US determination and the US and UK statements of 12 April 2024, the 2025 Strategic Projects decision, and Council Regulation (EU) 2026/1848 (Spanish text of the Official Journal, with a translation in brackets). | as named in each row | transcribed |
| `prices_monthly.csv` | Monthly nickel price, US dollars a tonne, January 2019 to November 2026: World Bank series “Nickel (LME), cathodes, minimum 99.8% purity, settlement price”. | World Bank Commodity Price Data, monthly, updated 2 December 2026 | transcribed by script from the XLSX |

Columns use `importer`, `origin`, `kg` and `eur`. `importer` is the member state whose statistics record the import, not
necessarily the place of use; `origin` is the declared origin of the good, not of its inputs. No file has both a reporter and
a partner column.

Rebuild the fetched files, from the repository root (the cache folder must be outside the repository):

    python nickel-chain/fetch_nickel_europe.py download --cache <folder>
    python nickel-chain/fetch_nickel_europe.py derive --cache <folder>
    python nickel-chain/record_nickel.py

The stainless tables are rebuilt with (cache outside the repository; the package py7zr reads the archives):

    python nickel-chain/fetch_stainless.py download --cache <folder>
    python nickel-chain/fetch_stainless.py derive --cache <folder>

The bulk files record each member state's trade; the EU-27 figure is the sum of the 27 member states' trade with partners
outside the EU-27, Northern Ireland (XI) and the intra-EU "not specified" codes left out. The files record the United Kingdom
as a member state until January 2020: for 2019 and January 2020 the United Kingdom's own declarations are dropped and the
trade of the 27 with it is kept, so every year is on the EU27_2020 basis. Comext's API (DS-045409) refused the annual
requests on 16 December 2026 (HTTP 504), which is why the bulk files are used; for 2023 to 2025 they reproduce the API's
totals of 13 November 2026 within 0.05%.
