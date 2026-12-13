# Platinum-group metals: claim and source register

Evidence review first dated 25 November 2026, revised 13 December 2026. The page before 25 November was an undated
overview rendered by a script from `out/pgm_chain.json`; its text, evidence file and builder are in version history.
The dated source library stays at its own address, unchanged.

## Rebuild of 13 December 2026

The revision keeps every sound figure of 25 November and adds the records that the earlier page said were missing or
held fixed. Every new figure comes from a file saved on 13 December 2026 or from the earlier saved research named in
`data/README.md`; quotations are copied from those files.

### What was added, and from which evidence

| Added | Evidence | Class |
| --- | --- | --- |
| EU trade by CN8 line, declared origin and member state, 2015 (metals) or 2019 to 2025, for platinum, palladium, rhodium, gauzes, supported catalysts, catalytic converters (8421 32 00) and platinum-group waste and scrap (7112 92 00); exports; net trade | Eurostat Comext DS-045409, update of 13 November 2026 (`fetch_eu_records.py`) | Official statistic |
| Monthly EU imports of palladium by origin and member states' monthly imports of Russian-origin palladium, January 2019 to September 2026 | same | Official statistic |
| EU sold production of refined metal and of converters | Eurostat PRODCOM, as compiled in the atlas's Europe layer (`data/prodcom.json`) | Official statistic (some cells Eurostat estimates) |
| Annual capacity of South Africa's four precious-metal refineries and two smelter groups (2022); Russian refinery output (2022) | USGS Minerals Yearbook 2022, South Africa (table 2) and Russia (tables 1 and 2) | Official estimate |
| Register of refiners and recyclers with published output, toll volumes and statements | Valterra Platinum Integrated Report 2025; Implats Integrated Report 2025; Sibanye-Stillwater reserve report and Integrated Report 2025; Northam Integrated Report 2026; Johnson Matthey Annual Report 2026; Umicore results of 20 February 2026; LPPM lists read 13 December 2026 | Company statements; industry body list |
| Plan-based mine supply of platinum and palladium by region to 2035, with one-at-a-time cases | Producers' production reports and reserve statements (`data/supply_plan_inputs.csv`); Johnson Matthey 2025 regional supply | Modelled |
| The industry body's guidance-based supply outlook to 2030 | World Platinum Investment Council, June 2026 | Industry body forecast |
| EU new cars by type of motor energy, 2021 to 2025 | Eurostat road_eqr_carpda | Official statistic |
| Global electric shares of car sales 2025, 2026 and 2035 and the battery-electric share in Europe and China | IEA, Global EV Outlook 2026 (report text, CC BY 4.0) | Official agency projection |
| Automotive demand range for 2030 and 2035 | Johnson Matthey 2025 automotive demand moved by the share of new cars with an engine | Modelled |
| Recovered metal from vehicle scrap 2015 to 2025; Europe's gross automotive demand | Johnson Matthey supply and demand history, May 2026 | Company estimate |
| End-of-life vehicles treated in the EU and catalysts sent to recycling by member state | Eurostat env_waselvt, env_waselv | Official statistic |
| Monthly prices of palladium, platinum and rhodium, July 2017 to April 2026 | USGS Mineral Industry Surveys (Engelhard quotes, S&P Global Platts) | Official statistic relaying dealer quotes |
| Chronology of measures: LPPM (8 March and 8 April 2022), UK additional duty (announced 8 May 2022, in force 20 July 2022), US anti-dumping and countervailing duty case (petition 30 July 2025 to final dumping determination 1 May 2026) | LPPM notice; Reuters report; gov.uk press release and product list; Federal Register notices | Official records; industry body notices |
| Statements on restructuring, the Stillwater cut, the Mortimer smelter, Lac des Iles closure, substitution and plug-in hybrid loadings | Johnson Matthey PGM Market Reports May 2024, 2025, 2026; Sibanye-Stillwater reserve report 2025; Anglo American Platinum results 2024; Implats reserve statement 2026 | Market report; company statements |

### Disposition of every claim of the 25 November page

| Claim of 25 November 2026 | Check on 13 December 2026 | Disposition |
| --- | --- | --- |
| Finding: South Africa 71% of primary platinum and 81% of rhodium, 34% of palladium; Russia 45% of palladium; vehicles 42%, 81%, 85% of demand (Johnson Matthey 2025). | Recomputed from the same tables; the history file agrees on 2025. | **Supported** |
| USGS mine production and reserves table, shares, HHI, reserve revision. | Unchanged inputs. | **Supported** |
| "South Africa mined 70% of the world's platinum in 2024" (wording). | Same figure; sentence reworded with year and basis first. | **Supported**, reworded |
| Shares stable since 2000 (USGS editions). | Unchanged. | **Supported** |
| Correction of 25 November 2026 (BGS all-PGM series). | Kept as filed. | **Supported**, kept |
| Johnson Matthey 2025 balance table. | Unchanged; the page now says the stock movement is a residual, not a count of inventory, and that automotive demand is gross while some other demand is net. | **Qualified** |
| "All three markets were in deficit in 2025: demand exceeded supply and stocks fell." | The stock movement is Johnson Matthey's residual for stocks of fabricators, dealers, banks and depositories. | **Qualified**: now "Johnson Matthey's balance shows demand above supply ..." |
| Recycled shares of supply and vehicle shares of recycling. | Unchanged. | **Supported** |
| Vehicle life "15 to 18 years after sale" (industry association). | Kept with its source; recorded series of recovered metal and EU end-of-life vehicles added beside it. | **Qualified** |
| "Recycling in Europe, North America and Japan was unusually weak in 2023 and 2024 because owners kept vehicles longer." | Johnson Matthey's own words are now quoted (2024 and 2026 reports); the page states that the records do not separate the price fall from the vehicle count. | **Replaced** by quotation and records |
| "The amount recycled in a year therefore follows past vehicle sales and scrappage, not the current price or a current shortage." | Recovered palladium fell 18% from 2019 to 2023 while prices fell and the EU vehicle count fell; the records do not separate the two. | **Withdrawn** as a categorical statement |
| Supply screen: half of one country's primary sales removed for a year, everything else at 2025 values. | An assumed interruption with no record behind it. | **Replaced** by the record of what happened to Russian palladium (EU monthly imports by member state, measures, prices); the filed text is kept in the page's revision section |
| Demand screen: automotive demand 10%, 25%, 50% lower, supply and other demand at 2025. | Cuts not tied to any record. | **Replaced** by recorded EU registrations by powertrain and a Modelled range tied to the IEA's stated shares; filed text kept |
| "With automotive demand a quarter lower, palladium and rhodium would move into surplus and platinum would stay close to balance." | Arithmetic on one balance cell. | **Withdrawn**; the page now sets the Modelled 2035 fall in palladium demand beside the plan-based fall in palladium supply, without netting them into a balance |
| Co-production: "a mine that cut output because palladium was in surplus would also produce less platinum and rhodium". | Not measured; no producer statement ties a cut to one metal. | **Not carried forward** (the filed text keeps it) |
| Trade table of four codes (BACI world exports) and its coverage note. | Kept as a trade appendix; the EU tables answer what Europe buys. | **Supported**, moved to appendix |
| "Vehicle catalytic converters are not in any of the four." | True of the four BACI codes; the EU line 8421 32 00 is now used. | **Supported**, and closed with data |
| Palladium tonnage check (six BACI records). | Unchanged. Two further anomalous records found in Comext (Türkiye to Germany, 2024) and flagged on the page. | **Supported** |
| "The second is refining capacity by country, which the public sources do not give." | USGS gives annual capacity by refinery for South Africa; refiners publish output and toll volumes. | **Corrected** |
| "No public source gives refining capacity by country for these metals." (register) | Same. | **Corrected** |
| "Rhodium, iridium and ruthenium have no published mine production by country in the USGS series." | Still true of the Mineral Commodity Summaries; the country chapters print some figures. | **Qualified**, not repeated |
| "Unlike gallium or germanium, PGMs are not a processing chokepoint" (old overview, narrowed on 25 November). | South African refinery capacity exceeds the country's mine output; European refiners take Northam's toll metal. No ranking of risks is made. | **Not carried forward** |

## Findings of the rebuild

- EU imports of Russian-origin palladium fell from 22.5 tonnes of metal in 2019 to 9.6 in 2025; Germany's stopped after December 2024 after a flat 480 kg a month from April 2022; Italy took all of 2025's.
- South Africa's four precious-metal refineries can treat 203.5 tonnes of platinum a year (USGS, 2022); Brakpan produced half of its stated platinum capacity in 2022.
- Plan-based mine supply in 2035 is 4.6% lower for platinum and 5.1% lower for palladium than in 2025 (Modelled); the industry body's outlook is flat to 2030.
- Automotive demand is 21% lower in 2035 in the central Modelled case (13% to 33%), tied to the IEA's stated shares; the palladium fall is larger than the planned fall in palladium mine supply.
- Recovered palladium from vehicle scrap fell 18% from 2019 to 2023 and partly recovered by 2025; EU end-of-life vehicles fell from 6.07 to 4.26 million.

## Not found or not opened

- The EU sanctions regulation (EUR-Lex refused automated requests): whether an EU measure applies to these metals is not stated on the page.
- The IEA Global EV Data Explorer download (needs an account); the report text was used instead.
- Umicore's annual report 2025 (the copy found sits behind a browser check); Sibanye-Stillwater's results booklets and US filings (refused); USGS Zimbabwe chapters for 2020 to 2022 (not published at the expected address).
- Capacity of the Russian refineries (printed as not available by USGS) and of European refiners (not found).
- Recyclers' tonnages in Europe (not published by the companies opened).

## Not done

- No co-production model: whether lower palladium demand would cut platinum and rhodium output is untested.
- New mines and expansions and yearly life-of-mine profiles are not in the supply model.
- No vehicle-fleet model of future scrap; the page shows recorded recycling instead.
- The BACI tonnage outliers are documented, not repaired.
- The atlas's BGS series labelled "platinum" in `out/mined_years.json` is the all-PGM line. That label is a separate fix outside this folder.
