# Data tables of the chromium study (16 December 2026)

Each file is read by `chain_europe.py`, which `record_chromium.py` calls when it builds the page. Files marked
*pulled* are written by `fetch_chromium_eu.py` from Eurostat answers kept outside the repository; files marked
*transcribed* were copied from the saved source documents named in each file, and every figure in them was checked
against the saved document. No file has both a reporter and a partner column; mass is `kg` (net mass), value `eur`
(statistical value).

| File | What it holds | Source | How made |
|---|---|---|---|
| `eu_annual.csv` | EU-27 imports and exports with countries outside the EU by CN8 line (ore, five ferrochromium lines, ferro-silico-chromium, chromium metal, chromium-nickel alloys, scrap and articles of chromium, trioxide, dioxide, other oxides, sodium dichromate, other chromates, the sulphate line 2833 29 20, chromium pigments), year (2019 to 2025), flow and declared origin or destination. `Extra-EU total` is Eurostat's total; origins under 1% of a line's mass in every year and flow are summed as `Other origins`. | Eurostat Comext DS-045409: ferrochromium and ore imports from the update of 13 November 2026 (the answers the steel alloys study read), everything else from the update of 16 December 2026 | pulled |
| `eu_monthly.csv` | Monthly imports by line and origin: ferrochromium January 2021 to September 2026 (update of 13 November 2026); ore, chromium metal, trioxide, dichromate and other oxides January 2019 to October 2026 (update of 16 December 2026). | Comext | pulled |
| `eu_members_annual.csv` | The same lines by importing member state (`importer`), annual, by origin outside the EU. | Comext | pulled |
| `eu_intra_trade.csv` | Arrivals of the same lines from other member states, 100 tonnes or more. | Comext | pulled |
| `eu_members_exports.csv` | Exports of ore, ferrochromium and chromium metal by member state and destination outside the EU. | Comext | pulled |
| `eu_members_monthly.csv` | Monthly ferrochromium imports by member state from eight origins. | Comext (update of 13 November 2026) | pulled |
| `eu_stainless.csv`, `eu_stainless_articles.csv`, `eu_stainless_scrap.csv` | EU-27 trade in every stainless-steel CN8 line of headings 7218 to 7223, the article lines whose legal text says "of stainless steel", and stainless scrap (7204 21 10 and 7204 21 90): 2023 to 2025 for steel and articles, 2019 to 2025 for scrap; total and the leading origins. | Comext (update of 16 December 2026) | pulled |
| `eu_other_goods.csv` | Goods that carry chromium but have no sourced factor (alloy steel 7224 to 7229, nickel alloys, refractory bricks 6902 10, articles 6815 91, wet hides 4104 11 and 4104 19, turbines 8411), annual, at heading or subheading level. | Comext | pulled |
| `prodcom.json` | Sold production of chromium ore, ferro-chromium, unwrought chromium, chromium articles, chromates, oxides and stainless products, EU-27 and every reporting country, with Eurostat's flags, 2019 to 2025. | Eurostat PRODCOM DS-059358 (to 2024) and DS-059367 (2025), update of 15 December 2026 | pulled |
| `eurostat_meta.json` | Update dates, last month, the lists of lines read. | Comext, PRODCOM | pulled |
| `stainless_lines.json` | Legal text of each stainless, article and scrap line and its nickel class (2.5% or more, under 2.5%, no split; 8% for scrap), read from the text; twelve lines corrected on 16 December 2026 (see the note in the file), so that the classes equal those of the nickel study's `stainless_lines.csv`. | Eurostat CN code list (CN.txt) | transcribed by script |
| `customs_lines.json` | Each chromium product from HS6 to the EU's CN8 and TARIC10, the US HTS10, Japan's 9-digit and China's 10-digit lines, with what the finest line still mixes. | Eurostat CN list; TARIC as applied in Northern Ireland (UK Trade Tariff service); US Census import code file 2026; Japan Customs tariff schedule of 3 December 2026; China's lines as reproduced by a commercial code-search site | transcribed |
| `plants.csv` | Register of plants in the EU and in neighbouring countries: operator, place, stage, status with dates, capacity and its basis, output with its year and basis, origin of inputs, class of evidence, sources (URLs) and locator. Capacity is never output. | company reports, USGS Minerals Yearbook 2024 country chapters, Tukes, Global Energy Monitor (marked as a compilation), Eurofer's 2019 map, IFC disclosure | transcribed |
| `sourcing_links.json` | Documented sourcing links, schema of `silicon-chip/data/sourcing_links.json`, with sources. | company reports, announced contracts, EU trade-remedy regulations | transcribed |
| `trade_cases.json` | EU trade-remedy acts on stainless steel and the 2025 ferro-alloy safeguard: Union consumption, production, capacity, import volumes and shares, raw-material quotations, recital numbers. | Official Journal, read through publications.europa.eu | transcribed |
| `factors.json` | Chromium contents of ferrochromium grades, ore by origin, stainless grades, nickel alloys, alloy steels, refractories and leather, with class and locator, and the goods with no sourced factor. | USGS, standards as published by producers and associations, producers' datasheets, EU reference documents | transcribed |
| `eu_reference.json` | The comparable figures of SCRREEN's factsheets, the Commission's criticality and material-flow studies and the JRC information system. | as named | transcribed |

The EU figures the page computes from these files are in `../out/chromium_chain.json` under `europe` and
`three_layers`. The factors the page applies are in `../europe_inputs.json` under `factors`.

Rebuild the pulled files from the repository root (network, by hand; the folders must be outside the repository):

    python chromium-chain/fetch_chromium_eu.py --cache <folder> --sister <folder of the steel alloys study's Comext answers>
    python chromium-chain/record_chromium.py

Eurostat data are reused under the Commission's reuse policy (CC BY 4.0).
