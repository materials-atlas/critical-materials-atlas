# Aluminium: claim and source audit

Evidence review dated 25 November 2026. The previous public page was an undated overview rendered by a
script from `out/aluminium_chain.json`. Its text, evidence file and builder are in version history (the
last commit before this review). The dated source library stays at its own address, unchanged.

Every source below was opened and read on 25 November 2026. The transcribed tables are in
`evidence_inputs.json`. The builder refuses to publish if the USGS country rows do not add to the
published world totals, or if a sentence on the page no longer matches the numbers.

| Previous claim or framing | Source and verification | Disposition |
| --- | --- | --- |
| "China's share jumps from ~16% at the mine to ~59% at the smelter"; a chart beside it showed 21%, 58% and 59%. | USGS 2026 edition, 2024: China 18.8% of bauxite, 60.2% of alumina, 60.4% of primary aluminium. The page's two sets of figures did not agree with each other. | **Corrected.** One table, one source, one year. |
| "Australia, Guinea and China each mine about a quarter." | USGS 2026 edition, 2024: Guinea 33.2%, Australia 23.4%, China 18.8%. | **Corrected.** |
| "The smelter, not the mine, is the chokepoint." | Production is most concentrated at refining and smelting (China 60%). Trade is most concentrated at the ore stage: Guinea 67% of traded bauxite, China 87% of imports (BACI, 2024, by weight). China exported 2.2% of its alumina and 0.6% of its primary metal in unwrought form. | **Qualified.** The page gives both measures and says which stage each applies to. |
| "Smelting went where power was cheapest"; "the chokepoint is the powerline, not the pit". | The OECD (2019) says energy can be up to 40% of cost, citing a 2012 producer document. The same study measured government support of USD 20 to 70 billion to 17 firms over 2013 to 2017, the five largest recipients taking 85%, most of that at the smelting stage; especially large in China and the Gulf Cooperation Council countries. No source opened separates the two effects. | **Narrowed.** The page reports both and says the split is not estimated. |
| "12–15 MWh to smelt one tonne", attributed to USGS ("newer plants ~12, older ~15"). | The USGS aluminium chapter has no energy statement. International Aluminium Institute, 2025: 13,880 kWh per tonne world average, from 13,203 in China to 15,746 in South America (alternating current). | **Replaced** with the industry series and its definition. |
| "Roughly what an average home uses in a year, per tonne of metal." | No source. | **Withdrawn.** |
| "Smelting is ~40% electricity by cost." | OECD (2019), p. 39: "energy can represent up to 40% of the costs of production for primary aluminium, depending on local power prices". | **Qualified** to "up to 40%", attributed. |
| "Smelting draws roughly three-fifths of its electricity from coal worldwide" (57%); "China's fleet is close to 90% coal-fired". | International Aluminium Institute, 2025: coal 49.8% of its reported world total and 68.9% in China; hydro 31.0% and 19.0%. The reported total covers about 94% of world output. | **Corrected.** |
| "~16 t CO2e per tonne"; "hydro ~4 t, coal past ~20 t"; "a 5× spread". | Not checked against a source in this review. | **Not carried forward.** Listed as open. |
| "Green aluminium commands a premium"; the EU carbon border adjustment "turns the power source into a trade variable". | Not checked against a source in this review. | **Not carried forward.** |
| "Recycled aluminium needs only about 5% of the electricity." | OECD (2019), footnote 25: "The industry estimates that recycling saves as much as 95% of the energy used in smelting aluminium". | **Attributed** as an industry estimate. |
| "Scrap is a huge, growing part of supply"; "the above-ground stock cushions the chokepoint"; "infinitely recyclable". | The industry association's flow model gives recycled metal as 35.8% of 2024 production (model output). No source measures a stock that can be drawn in an interruption. | **Replaced** by the model share; the cushion claim is withdrawn. |
| "Guinea holds the largest bauxite reserves (7.4 bn t)." | USGS 2026 edition: 7,400,000 thousand tonnes of a world 29,000,000. | **Supported.** |
| "Indonesia banned raw bauxite exports to force domestic refining." | USGS yearbooks: ban from June 2023; exports about 18 Mt (2022) and about 2 Mt (2023); output 30.4 Mt (2022), 9.9 Mt (2023) and an estimated 9.9 Mt (2024), consumed at home. BACI shows no Indonesian bauxite exports in 2024 and 4.2 Mt of alumina exports. | **Supported**, with dates and tonnages. |
| Map entry: "a potline freezes solid if power drops". | Not checked against a source in this review. | **Reworded** to the measured electricity use. |
| Trade notes: alumina "China and Australia lead"; bauxite "Guinea/Australia/Indonesia lead". | BACI 2024: China 5% of alumina exports; Indonesia no bauxite exports. | **Corrected** on the page. The notes inside the frozen extract are unchanged. |
| The page's social-card title was the headline of the defence chain. | A template slip. | **Corrected.** |
| A bauxite chart for 2019–2024 "from the atlas's own data". | The series stays in the atlas (bauxite profile). | **Dropped from this page**, which now tabulates the USGS edition directly. |

## Findings of this review

- **The 2023 bauxite tonnage in BACI is unreliable.** The Australia to China record is 14.35 Mt at USD 90
  per tonne, against 34.4 Mt at USD 30 (2022) and 40.3 Mt at USD 46 (2024). The value is in line with the
  other years. It makes Guinea's 2023 share of exports 79%. The page leaves 2023 out. The extract is
  unchanged.
- **BACI agrees with Shanghai Metals Market for 2024** (159.4 against 158.8 Mt of imports; 110.1 against
  110.2 Mt from Guinea). The article does not name its source. BACI does not agree as closely with
  Guinea's statistics institute, and the gap changes sign: the institute is 23 Mt below BACI for 2022,
  13 Mt below for 2023 and 16 Mt above for 2024.
- **Indonesian alumina does not reconcile.** BACI has 4.2 Mt of exports in 2024; USGS estimates output
  at 1.2 Mt, a figure unchanged since 2022. The page reports both.
- **A draft of this review gave Indonesia's 2023 bauxite output as 30 Mt**, the estimate in the 2023
  yearbook. The 2024 yearbook gives 30.4 Mt for 2022 and 9.9 Mt for 2023. Corrected before publication.
- **Three "share to China" figures exist with different denominators:** USGS 70% of Guinea's bauxite and
  alumina exports (no year given), Guinea's institute 86.7% of bauxite exports (apparently by value),
  and BACI 89.8% by weight. The page uses BACI and quotes the institute.
- **The bauxite totals are about 50% above the USGS rule of thumb** (3.0 tonnes per tonne of alumina
  against 2). The page reports this and does not explain it.
- **The industry association's China production figure differs between two of its own datasets** for
  2025 (44,219 thousand tonnes in the production series, 45,016 in the power dataset). The page uses the
  production series.
- **USGS US consumption figures are not comparable across editions.** The 2026 edition leaves exported
  scrap out of apparent consumption.

## What the screen is

A first-order exposure calculation on 2024 figures, labelled Modelled on the page. It removes a quarter
or a half of Guinea's shipments to China, converts the ore to alumina at China's implied 2024 ratio and
to metal at the industry survey ratio, and holds everything else fixed. It has no stocks, no substitution
and no probability.

## Additions after a second assessment · 25 November 2026

A second assessment asked for a stated research question, a comparison of production and export concentration, balances
for more countries than China, the dependence of smelting countries on imported alumina, electricity and capacity limits,
stocks, ore quality, and a historical test. The comparison of concentration was already on the page. The rest was added
as far as public sources allow.

| Addition | Basis | Limit |
| --- | --- | --- |
| Three questions with their answers, and a chart of the two concentration indices. | The production and export indices already in the stage table. | The production bar is drawn at the middle of the published range. |
| Alumina made, imported and exported by each of the twelve smelting countries USGS lists by name; the largest supplier in 2024 and in 2019; a chart of origins. | USGS 2026 tables for metal and alumina output; BACI tonnage for HS 281820 by partner (`extract_tonnage.py`, block `partners`). | HS 281820 mixes smelter-grade and other alumina. "Not listed" means USGS groups the country with others. Three rows are more than a tenth away from the survey ratio of 1.91 and are named. Only the five largest suppliers are kept, so a smaller supplier counts as "other". |
| "Eight of the eleven named smelting countries outside China import more than half of their alumina", 53% of primary output outside China. | The table above. | Imports as a share of output plus imports; exports are not netted out of the share. |
| The United Arab Emirates bauxite record is incomplete in 2024. | BACI: 0.4 Mt of bauxite imports in 2024 and none from Guinea, against 10.7 Mt from Guinea in 2023; USGS alumina output of 2.5 Mt. | The record is left unchanged. It may account for part of the gap between Guinea's export figure and BACI; the size is not known. |
| A recorded interruption: Brazil, 2018. | USGS 2019 and 2020 editions (the order of February 2018, the lifting in May 2019, output of 10.9 and 8.1 Mt); BACI alumina exports of Brazil and imports of Norway and Canada by origin, 2017 and 2018. | USGS does not name the refinery. 2018 figures are the final ones of the Minerals Yearbook 2022 (Brazil alumina 8,258 kt; metal: Brazil 659, Norway 1,295, Canada 2,923 kt). Brazil's own metal output fell 18%. Prices are not examined. The Canadian figures are reported without a causal reading. |
| Unused capacity by country, 2024. | USGS 2026 edition, output and year-end capacity. | Year-end capacity against annual output; an upper limit on what could return. |
| Restarts, the EU and US statements, and the Chinese capacity limit. | Company releases and filings, the European Commission action plan of March 2025, USGS, the Chinese plan for 2025 to 2027, Xinhua. | Company statements. Alumar's 268,000 t is one owner's share of a 447,000 t plant. Hawesville has been sold (Century Aluminum, third-quarter 2026 results). The Chinese plan states no figure for the ceiling; 45 Mt comes from the state news agency, which cites no document. |
| Stocks. | Mysteel surveys for China (trade press), the Shanghai exchange report, London Metal Exchange stock as republished by a metal trader, USGS. | The Chinese figures are surveys with unstated coverage; dates differ from the 2024 flows they are set beside. The North American figure covers ingot, mill products and scrap held by producers. |
| Ore grade. | Reserve statements of three mining companies; the Indian mines bureau; the Guinean ministry's export-quality table for the first quarter of 2025. | Reserve grades, on two bases, are not shipment averages. The one ratio stated on the page compares two deposits within one company's statement. The Guinean table does not state its basis. Nothing was found for Chinese ore or Indonesia. |

A second reading of the additions against the source documents, same day, led to these changes before publication. The
San Ciprián row now carries its later status (about 65% at the end of 2025, after a pause). The sentence that idle capacity
returns "over years and not months" was replaced, because a single line at Lista returned within a year. The 2018 case no
longer says the loss was absorbed: Norway's imports were made up, and Brazil's own metal output fell. Port stocks are
described as of the same order as the ore removed in the screen, not as more than it. The grade comparison now uses two
deposits reported by one company. Two rows of the supply table are flagged as below the chemical minimum of alumina per
tonne of metal. The section heading says "smelting countries" and not "smelters".

Looked for and not found: a USGS table of smelters with their status; EU curtailed or restarted tonnage; refinery stocks of
bauxite in China; the alumina content of Chinese domestic ore as a percentage; bauxite per tonne of alumina by refinery;
moisture by origin other than Guinea.

## Flow model · added 25 November 2026

A country-to-country flow model was added (`flow_model.py`, results in `out/aluminium_flows.json`), in the section
"Tracing a market's metal back to the mine". Everything it produces is labelled Modelled.

- Inputs: USGS Minerals Yearbook 2022 production for every listed country at three stages (`production_2022.json`: 27
  bauxite, 27 alumina and 38 primary aluminium producers, transcribed from tables 11, 12 and 13) and BACI bilateral trade by
  weight for 2022 (HS 260600, 281820, 760110 plus 760120). 2022 is the latest year with full country tables.
- Method: origin tracing with proportional mixing (Kastner, Kastner and Nonhebel, 2011). A country's exports are given
  the origin mix of its supply (production plus imports). Stage results are chained: metal to smelting country, smelting
  country's alumina supply to refining country, refining country's bauxite supply to mine.
- Checks built in: origin shares are non-negative and add to at most one; what all countries keep, traced to an origin,
  adds back to that origin's production within 58 kt for bauxite and 151 kt for metal. For alumina the gap is 1,293 kt,
  in Indonesia, whose recorded exports exceed its recorded supply by 1,646 kt.
- An independent re-implementation (an iterative version written without the matrix formula) reproduced every share and
  index to the fourth decimal. The production file was checked against the two USGS workbooks, all 92 country values.
- Two variants are computed and stored with the results: metal trade without alloy (HS 760120), and traded bauxite less
  10% for moisture. The page states only what holds in the base run and says where a variant changes it: the rise in
  concentration from smelter to mine holds for the United States, the EU and Japan in both metal treatments, and for
  South Korea only when alloy is counted.
- Result stated on the page: for the United States, the EU and Japan, origins are more concentrated at the mine than at
  the smelter (EU index 975 to 1,853; Japan 1,124 to 2,619); China and India run the other way (China 9,119 to 2,885).
  Brazil was 0.7% of US metal imports and, on this accounting, mined 48% of the bauxite behind the metal the United
  States used. That figure applies Canada's national alumina mix to its smelters.
- Limits: proportional mixing and national mixes carry the result; chaining the stages is this note's own step; countries
  with no smelter ship 4.9 of the 30.4 Mt of metal traded; no stocks, prices or capacity; unwrought metal in trade includes remelted
  metal; all grades of alumina; bauxite output in dry tonnes against customs weight in trade; US bauxite output is
  withheld by USGS. It is an accounting of origins and not a model of what happens in an interruption.

Not done: plant-level capacity and power-cost modelling; a disruption model with substitution; a run of the flow model
for 2024, which needs production tables USGS has not yet published in full; an expert review. The page's interruption
screen remains a first-order calculation.

## Not done at the first review

- No aluminium content of bauxite by origin.
- No stocks of bauxite or alumina.
- No capacity or cost model of smelter location.
- No carbon intensity by power source.
- No aluminium embedded in finished goods.
- The exact day of the Indonesian ban (10 June 2023 in the USGS yearbook) was not read in an Indonesian
  official text; the page gives the month.

## Rebuild of 13 December 2026

The study was extended, not rewritten. Every section of 25 November stays; the additions are built on records
saved on 13 December 2026 and transcribed into `data/` (see `data/README.md`). Sources: Eurostat Comext DS-045409
(data of 13 November 2026) and nrg_pc_205 (19 October 2026); Eurostat's `CN.txt`; TARIC and Council Regulations
(EU) 2021/2278 and 2025/2605; Canada's Customs Tariff; USGS 2024 Minerals Yearbook country chapters; company
reports and releases of Alcoa, Hydro, Speira, TRIMET, Alro, Alum, Talum, Metlen, Rusal and Dadco; Dutch and
North Rhine-Westphalian government documents; the Slovene environmental permit of Talum; European Aluminium
(industry association) statements of 2021 to 2025; the International Aluminium Institute's alumina series by grade
(page as served on 25 November 2026); Guinea's mining statistics bulletins no. 22, 27 and 29.

### Added

| Addition | Evidence | Limit |
| --- | --- | --- |
| Findings in brief, each with its class. | The sections below. | Shares of capacity are this note's division of plant records. |
| EU imports, exports and net imports by product, origin and importing member state, 2019 to 2025. | Comext, CN8 lines summed by product with the 2023 renumbering. | Declared origin; the importing member state is where the import was declared. |
| Output of EU smelters by member state, 2021 to 2024, beside extra-EU imports of unwrought metal; chart. | USGS country tables where the country is its listed plants; Alro, Talum and Metlen figures. | Romania 2021 not published as smelter output; French 2023-2024 and Spanish 2021 are USGS estimates. |
| Register of the thirteen EU smelters that ran since 2021: capacity, dated status, kind of record. | Company releases and reports, Dutch minister, industry association annex (September 2022), press agency for Dunkerque. | No plant-level output for TRIMET or Aluminium Dunkerque; TRIMET's German plants in March 2025 bracketed at full and at half output. |
| EU alumina refineries with capacity, output 2021 to 2024 and status. | Rusal, Metlen, Alro, Alum, Dadco, USGS. | Stade's figures are Germany's national series; 2024 left blank because USGS gives two values. |
| What the alumina, unwrought and scrap lines hold. | TARIC, Official Journal, `CN.txt` (validity dates), Canada's tariff, the industry association's split by grade (2019, 2020), Comext unit values by member state and origin. | The unit-value split is Modelled with a threshold moved one value at a time. |
| The 2021 to 2023 energy-price episode: half-year prices, half-year imports and their value, twelve dated statements quoted exactly. | nrg_pc_205 band of 150 GWh or more; Comext monthly; company and association documents. | No causal claim beyond the companies' stated reasons; the price each smelter paid is not published. |
| Grade and moisture of Guinea's exports by company, 2023 and two quarters of 2025. | Bulletins no. 22, 27, 29. | Grade basis and tonnage basis not stated; 2024 bulletins not found. |
| Alumina contained in the EU's bauxite imports from Guinea, with a one-at-a-time range. | Comext; bulletin no. 22. | Modelled; the company mix of the EU's Guinean ore is not published. |

### Disposition of the earlier statements affected

| Statement of 25 November 2026 | Check | Disposition |
| --- | --- | --- |
| Commission, March 2025: “around 50% of primary production capacity remains curtailed since 2021”. | Plant records: 1,004 thousand of 2,281 thousand tonnes offline in March 2025 (44%), up to 53% with TRIMET's German plants at half; 345 thousand tonnes of it at two plants that closed. The same document also says “more than 50% … idled since 2021”. | **Supported, qualified.** Both sentences quoted; the register shows what is curtailed and what is closed. |
| “Alumina of every grade is one code, so smelter-grade and chemical-grade alumina cannot be separated”. | TARIC has one subdivision, for activated alumina, not published in trade statistics; no EU line or relief for smelter-grade alumina at any date checked; Canada has a smelter-feed line. | **Qualified.** Now reads “cannot be separated in the trade statistics”, with the tariff line named and the mix sized two ways. |
| “Neither is the same as primary metal: remelted metal can be unalloyed and primary metal can be sold as alloy.” | `CN.txt`: the nomenclature separated primary from secondary alloys until 31 December 2012. | **Supported**, with the history added. |
| The Guinea screen (a quarter and a half of shipments to China). | Its cut fractions are assumptions; its ratios are derived from statistics and a survey. | **Kept as an illustration**, labelled so; the episodes (Brazil 2018, Europe 2021 to 2023) are the record. |
| Guinean export quality, first quarter of 2025 (bulletin no. 27). | Re-read; bulletins no. 22 and 29 add 2023 and the third quarter of 2025. | **Supported, extended.** The page now weights by company tonnage. |
| “Looked for and not found: … EU curtailed or restarted tonnage”; “a complete list of idle plants with their condition”. | Register built. | **Replaced** for the EU; still not found for the rest of the world. |
| San Ciprián: completion “moved from 2025 to the middle of 2026”. | Alcoa, second-quarter 2026 results: restart completed on 7 April 2026. | **Updated** in the restart table. |
| Indonesia: smelter “due to start by the end of 2025”. | No later status found. | **Qualified**: the page says so. |
| “What remains open”, first item (content of shipped bauxite). | Guinea's bulletins answer it in part. | **Updated.** |
| All other statements of 25 November 2026. | Not affected by the new evidence. | **Supported** as before. |

### Not found or not opened (13 December 2026)

- Smelter output by plant for TRIMET (four plants) and Aluminium Dunkerque; Alro's smelter output before 2022.
- A company document on Aluminium Dunkerque's 2021-22 cuts; TRIMET's own releases on its 2021-22 cuts.
- Guinea's bulletins for 2024 (no. 23 to 26) and the second quarter of 2025 (no. 28).
- The industry association's split of alumina by grade for Europe after 2020 (published only with Russia).
- Shipment grades for Australian, Brazilian or Indonesian bauxite.
- A sourced factor for aluminium inside finished goods imported into the EU.
- Some documents could not be fetched by script (the SEC's filing server, EUR-Lex, the industry association's data
  pages); copies from the issuers' own sites, the Publications Office or, for Regulation (EU) 2025/2605, a copy of the Official Journal PDF held by a trade body were used.

### Not done

- Monthly trade by member state and origin together (only one at a time is published in the tables here).
- The flow model was not re-run with the European data; it still uses 2022 world tables.