# Data tables of the nickel study (13 December 2026)

Each file is read by `record_nickel.py`. Files marked *fetched* are written by `fetch_nickel_europe.py derive` from Eurostat
responses kept outside the repository (the script's `download` step fetches them; neither step is run by the site build).
Files marked *transcribed* were copied by hand from the source named in the file or below, and every figure in them was checked
against the saved document.

| File | What it holds | Source | How made |
|---|---|---|---|
| `eu_trade_annual.csv` | EU-27 imports and exports with countries outside the EU, by CN8 line, year (2019 to 2025) and declared origin or destination (`origin`): `kg` (net mass) and `eur` (statistical value). The row `Extra-EU total` is Eurostat's published total. Lines: 2604 00 00, 7202 60 00, 7501 10 00, 7501 20 00, 2833 24 00, 2825 40 00, 7502 10 00, 7502 20 00, 7504 00 00, 7503 00 10, 7503 00 90. | Eurostat Comext DS-045409, update of 13 November 2026 | fetched |
| `eu_imports_by_member_state.csv` | The same imports by importing member state (`importer`) and origin, 2019 to 2025, origins outside the EU only. | same | fetched |
| `eu_imports_monthly.csv` | Monthly EU-27 imports by line, January 2019 to September 2026; origins under 1% of a line's mass over the window summed as `Other origins`. | same | fetched |
| `eu_stainless_by_nickel_class.csv` | EU-27 imports of stainless steel (headings 7218 to 7223) by CN8 line, year (2023 to 2025) and origin, with the nickel class the line's legal text states: `ge_2.5` (2.5% or more), `lt_2.5`, `ni_28_31` (wire with 28% to 31% nickel), `not_stated`. | Comext DS-045409; line texts from Eurostat's CN.txt | fetched |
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
