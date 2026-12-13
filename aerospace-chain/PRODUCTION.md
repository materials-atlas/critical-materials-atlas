# Aerospace claim register

Evidence review · 13 December 2026

## Rebuild of 13 December 2026

The note of 25 November 2026 rested on one published chart of 2023 capacity by grade and on assumed scenarios.
This rebuild replaces both with records: titanium sponge output by country (USGS, 2019 to 2025), EU trade by CN line,
origin and member state (Eurostat Comext, annual and monthly to September 2026), EU sold production (Eurostat PRODCOM),
the EU melting plants (JRC Table 3), the legal record of sanctions and listings, company filings, aircraft deliveries,
and one Modelled figure for the titanium purchased for the aircraft delivered in 2025. Every number on the page is
computed by `record_aerospace.py` from `data/` and `evidence_inputs.json`; the builder stops when a sentence would no
longer match.

### What was added, and from which evidence

| Added | Evidence | Class |
| --- | --- | --- |
| Sponge output by country 2019-2025, output HHI, output over year-end capacity (2023, 2025) | USGS Mineral Commodity Summaries 2021-2026, titanium chapters (latest edition printing each year) | Official statistic; calculated |
| Rebuild of the JRC aviation-grade split from USGS capacity: Japan, Russia and Kazakhstan whole, China the remainder | JRC Figure 5 and Annex; USGS MCS 2024 capacity table | Calculated |
| Which countries the sources call qualified, in their words | Section 232 report (86 FR 59115, 26 October 2021); Titanium Sponge Working Group report (2023); JRC pp.16-18 | Official report |
| Output of the three countries with certified plants, all grades, as an upper bound | USGS | Calculated |
| EU customs lines for titanium and rhenium, with imports, exports and unit values | Eurostat Comext DS-045409 | Official statistic |
| Unwrought and mill-product imports by origin, with unit values; importing member states | Comext | Official statistic |
| Scrap exports by destination and the buy-back passage | Comext; JRC p.40 | Official statistic; official report |
| EU melting plants with owners, status, capacity, feed; output not published | JRC Table 3 (p.43); EIB release 2017 | Official report; company statement |
| PRODCOM wrought and unwrought titanium by member state, and the 2019 disagreement with the JRC | PRODCOM DS-059358/DS-059367; JRC p.44 | Official statistic |
| Titanium purchased per aircraft | TIMET Form 10-K for 2010 | Company statement |
| Qualification time and stocks | Boeing 10-Ks 2021-2025; JRC Box 5 (p.67); TSWG | Company filing; official report relaying media |
| Russian-origin imports by line and period, the March 2022 peak, replacement origins, member states | Comext monthly and annual | Official statistic |
| Legal record: EU carve-outs and derogations, US listings, Canada | Reg. 833/2014 consolidated 27.11.2026; Reg. 2022/576, 2022/1904; 85 FR 83793; 86 FR 4862; 88 FR 66271; SOR/2024-32; Reg. 269/2014 consolidated | Legal text |
| Buyers' statements (Boeing, Airbus, Embraer, ATI) | Company filings | Company statement |
| Deliveries 2021-2025 and GE engine units 2019-2025 | Airbus workbook to 30 November 2026; Boeing 10-Ks; GE 10-Ks | Company records |
| Modelled titanium purchased for 2025 deliveries, with a one-at-a-time range | Deliveries x TIMET weights | Modelled |
| Rhenium customs line, export ban to Russia, PRODCOM figure flagged | Comext; Reg. 833/2014 Annex VII; PRODCOM | Official statistic; legal text |
| Estonia's titanium flows, flagged and not interpreted | Comext; PRODCOM | Official statistic |

### Disposition of every claim of the page of 25 November 2026

| ID | Claim on the old page | Disposition |
| --- | --- | --- |
| B01 | Abstract: country HHI 4,396 for all sponge capacity and 3,014 for aviation-grade capacity, "a 31.4% reduction" | **Replaced.** The headline is now output by country (HHI 2,902 in 2019, 5,324 in 2025). The arithmetic of 4,396 and 3,014 is correct on JRC's rounded labels, but the aviation-grade column is each certified country's whole capacity plus an assumed remainder for China, so the reduction measures a country split, not a grade split. Kept in the filed text and in the "Which plants" section. |
| B02 | "The leading country shifts from China to Japan" | **Qualified.** True of JRC's chart; it follows from counting all Japanese capacity as aviation grade. The sources name Japan, Russia and Kazakhstan as qualified without plant tonnages. |
| B03 | Capacity table: China 63/12, Japan 16/41, Russia 11/30, Kazakhstan 6/17, Saudi Arabia 3.8, Other 0.2; 414 and 157 kt | **Supported and rebuilt.** USGS end-2023 capacity sums to 414.3 kt; 65.2, 46.5 and 26.0 kt over 157 kt give 41.5%, 29.6% and 16.6%. The table is replaced by the rebuild table. |
| B04 | "Aviation grade represents about 38% of total sponge capacity"; top-two shares 79% and 71% | **Not carried forward.** 157/414 = 37.9% is consistent with JRC's text (35% to 40%), which the page now quotes. |
| B05 | JRC assumption that Chinese output met 30% of Chinese aerospace demand | **Supported.** Quoted from the JRC Annex. |
| B06 | "USGS estimates China produced 260 kt of about 370 kt ... in 2025, or 70%" | **Corrected.** 260 of the 366.3 kt sum of countries is 71.0%; USGS's rounded world total is 370 kt. |
| B07 | US sponge imports 2021-24: Japan 77%, Saudi Arabia 13%, Kazakhstan 8% | **Supported.** Kept, with January-July 2025 shares and the 2025 import tonnage (USGS). |
| B08 | Stage table "What each stage can tell us" | **Replaced** by the sections on lines, output, qualification, plants and the episode, and by "What is not known". |
| B09 | Paragraph on a programme-specific test and FAA supplier control | **Supported, shortened.** The FAA sentence is kept in the engine-shop section. |
| B10 | Rhenium: 81 t world, 30 t Chile (37%), secondary 20-25 t | **Supported.** Kept with the USGS basis stated first; price added. |
| B11 | Boeing suspended Russian titanium in 2022 with inventory and alternative sources; qualification "a year or more" | **Supported.** Quoted exactly; the qualification sentence is found in the 10-Ks for 2021 and 2025 as well. |
| B12 | JetBlue: 8 aircraft grounded, about 300 days per shop visit; FAA directive 2024-05-11 | **Supported.** Kept as the engine-shop case. |
| B13 | Stock model: 100 units a month, 25 lost, 12 months, stocks 0/75, lags 3/9, replacement 10/25; eight-row table | **Withdrawn.** The inputs were illustrative and uncalibrated. Replaced by the record of what happened after 2022 (Russian-origin imports by line and period, replacement origins, buyers' statements). The monthly paths remain in `out/aerospace_supply_scenarios.csv` as filed. |
| B14 | BACI trade table (HS 810820, 750210, 841112, 841122, 841191) | **Kept in the appendix.** A world exporter's share is not the EU's exposure; the EU's own imports by origin are in the body. |
| B15 | US import/export value ratios 3.1 (810820) and 0.43 (841112) | **Not carried forward.** A trade balance of a basket by value answers no question of the note. |
| B16 | Exporter HHI 1,345 for HS 841112 | **Not carried forward.** Same reason. |
| B17 | China's export share of HS 810820 by value, 2002-2024 (23 rows) | **Withdrawn from the page.** A basket by value that identifies no grade; the series stays in `out/aerospace_trade.json`. |
| B18 | "What would establish a binding constraint?" | **Replaced** by "What is not known". |
| B19 | Follow-up: access cases on JRC aviation-grade shares (HHI 3,014 to 5,856; 157.0 to 91.1 kt) | **Withdrawn**, kept as filed. Access fractions were assumed on top of a split that is by country. |
| B20 | Follow-up: matched effects of stock, lag and replacement (105, 90, 75 units) | **Withdrawn**, kept as filed. Model outputs on assumed inputs. |
| B21 | Follow-up table "What each source establishes" | **Superseded**, kept as filed. |
| A01-A25 | The register of 25 November 2026, below | **Kept as filed.** A05 is corrected by B06; A20 is qualified by B01; A23-A25 are withdrawn by B13, B19 and B20. |

### Findings of the rebuild

- The concentration that matters for engines is not measured by capacity by grade. On output, China's share of sponge
  rose from 42.0% (2019) to 71.0% (2025); the three countries the sources call qualified produced 109.0 kt in 2019 and
  94.0 kt in 2025, all grades.
- The EU makes no sponge; it melts in four plants (11.7 kt a year of capacity, output unpublished) and imports most of
  its unwrought metal and mill products, while exporting more scrap than it imports.
- After February 2022 Russian unwrought metal fell 81%, but Russian mill products continued and articles rose; France's
  Russian-origin plate rose. Titanium entered no EU import ban.

### Not found or not opened

- Plant tonnages of premium-grade sponge and buyers' lists of qualified plants: not public.
- Output of the four EU melting plants: not published. UKTMP annual reports on the Kazakhstan exchange: the text layer
  is unreadable and the 2024 and 2025 reports are images; to be opened by hand.
- The Titanium Sponge Working Group report's own page address was not logged when it was saved.
- The official airbus.com copy of the Airbus annual report for 2022 was not fetched; the quotation is from a copy held by
  a university library.
- The marker for the rhenium entry in Annex VII (Regulation 2025/2033) was read in the consolidated text, not in the
  amending act.
- The JRC's "18 and 24 months" (Box 5) is missing from the PDF's text layer and was read from the rendered page.
- Refused or unreachable: the MOFCOM announcement page (HTTP 403), metal-am.com (403), zirom.ro and vsmpo-tirus.de
  (host not found), ecotitanium.com (TLS error).
- No statement from Safran, Rolls-Royce or VSMPO-AVISMA was found.

### Not done

- No split of CN 8108 20 00 by form: the EU has none; unit values are shown as a reading only.
- No EU figure for titanium inside imported aircraft, engines and parts.
- The Estonian flows and the PRODCOM rhenium figure are flagged, not explained.

---

## Register of 25 November 2026 (kept as filed)

The register below is the text filed on 25 November 2026, unchanged except that its section headings are one level lower.

This register audits the previously published, undated pilot. Its
[evidence record][old-evidence], [page shell][old-page] and [trade extract][old-trade]
are pinned to the reviewed public release. The live evidence and trade JSON
matched those checked-in files at review. Observation years and claims below
refer to that version unless otherwise specified.

| ID | Original wording or reported value | Measure and vintage | Status and disposition |
| --- | --- | --- | --- |
| A01 | “At every step downstream the supply gets narrower” | Interpretation across unlike stages and units | **Withdrawn.** The like-for-like titanium case gives a lower country HHI for aviation-grade capacity. Comparing HHI across country, firm and customs series does not establish a progression or a binding constraint. [JRC] |
| A02 | “~81 t world rhenium output” and “~37%” Chile | USGS 2025 estimate, tonnes of contained rhenium | **Qualified.** 30,000 / 81,000 kg is 37.0%. The USGS mine production table measures mine-linked recovery and excludes secondary production (note 7). Chile's figure includes recovery from domestic and imported residues (note 9). It is neither an ore-origin share nor a firm's share. The legacy ~55% in the library and production notes is not supported by this vintage. [USGS] |
| A03 | “0 mines” and “supply is set by copper economics, not rhenium demand” | Inference from primary rhenium recovery, USGS 2026 | **Narrowed.** The USGS table associates primary recovery with copper and molybdenum production. It provides no mine census or estimate of the response to a change in price. Recovery rates, recovered feedstock, scrap and availability matter. [USGS] |
| A04 | “~80% of rhenium goes to turbine-engine superalloys (~15% to petroleum catalysts)” | USGS estimated end uses in the Domestic Production and Use subsection | **Qualified.** The chapter gives this end-use split in its US discussion, without identifying the figures as a global market split. The revised study leaves out a global percentage. [USGS] |
| A05 | “China ~71% of tonnage” with Japan 17% and Russia 13% | Mixed 2024 and 2022 sponge output | **Replaced.** Use a single year and edition for comparisons. USGS 2026 estimates 260 kt in China and 370 kt worldwide in 2025, about 70%. It revises its 2024 estimate to 256 of about 380 kt, with the world total excluding withheld US domestic production for that year. [USGS] |
| A06 | “China makes ~71% of titanium sponge yet almost none is aerospace-qualified” | Sponge output mixed with qualification inference | **Replaced.** JRC Figure 5 gives China 63% of all-quality 2023 operating capacity and an estimated 12% of aviation-grade capacity. Japan leads the latter at 41%. The JRC uses a domestic-demand assumption for China. The estimates do not identify which buyers have approved each source. [JRC] |
| A07 | “~28% … is aerospace-qualified” (89 of about 320 kt) | 2024 mixed-source output proxy | **Withdrawn as a global share.** The market report sums total sponge production from Japan, Kazakhstan and Saudi Arabia and excludes China and Russia. This numerator is not a global census of approved output. The grade comparison uses the JRC's 414 and 157 kt per year of operating capacity in 2023. These totals and classifications describe a different year and measure. [Prior source][argus] · [JRC] |
| A08 | “Japan 80%”, “Saudi Arabia 13%”, “Kazakhstan 9%” of US aerospace sponge | Undated rounded import shares totaling 102% | **Replaced.** USGS 2026 gives 77%, 13%, 8% and 2% other for US sponge imports in 2021–24 across grades and uses. It reports zero US domestic sponge output in 2025 after the last operating plant closed in 2024. An idle plant cannot be counted as current supply. [USGS] |
| A09 | “~6 aerospace-qualified producers” and “~a decade to qualify a new source” | Facility-count and timing assumptions | **Unverified.** The record provides no consistent definition of qualified producer, buyer approval roster or dates by material grade or part. Boeing’s filing discusses a year or more for some alternative major raw material sources. It does not set a universal timetable. [JRC] · [Boeing] |
| A10 | “a low-yield … stage held by a handful of firms” | Illustrative company evidence without a series | **Unverified as a market estimate.** The record has no firm universe, yield series, qualified throughput or spare capacity. The current civil example concerns inspections and shop capacity, and cannot identify a casting bottleneck. [FAA directive] · [JetBlue] |
| A11 | “55 / 26 / 18”, “$81.0B” and a three-firm engine oligopoly | Secondary estimate without a common segment, unit and joint-venture attribution rule | **Removed.** Shares sum to 99%. Squaring gives 4,025 before treatment of missing shares. Neither this sum nor normalisation fixes the missing market definition or overlaps in counting joint ventures and parent groups. Use a defined civil segment and a dated shipment, fleet or other denominator, with each programme counted once. [Original source record][old-evidence] |
| A12 | “4,026 vs 1,345” for maker vs export concentration | Maker estimate vs 2024 HS 841112 country exporter HHI | **Partly reproducible.** The published export HHI is 0.1345 on a 0–1 scale. The extract stores eight leading exporters and does not allow a fresh all-exporter HHI calculation from its listed shares. A country export-value HHI is not a check on a manufacturer HHI. [Trade extract][old-trade] |
| A13 | “China's share of world titanium-sponge exports, 2002–2024” | BACI V202601 HS 810820 traded value | **Re-labelled.** Retain the data and describe unwrought titanium and powders, including ingot and sponge. The 2024 share is 6.1% of value, not tonnage or qualifying grades. The series spans HS02 and HS17. [Trade extract][old-trade] |
| A14 | US “3.1:1 import-dependent”, “nickel … imports only” and finished engines “0.4:1” | 2024 HS 810820, 750210 and 841112 annual value | **Partly reproduced.** For titanium, $483.3 million / $156.5 million = 3.09. For the turbojet heading, $8.64 billion / $20.12 billion = 0.43. These ratios measure a trade balance. The US does not appear among the extract's leading nickel exporters, which does not establish zero exports. [Trade extract][old-trade] |
| A15 | “Largest single node (share of stage supply)” and “The binding node is downstream” | Mixed country production, bilateral imports and firm estimates | **Withdrawn.** The pilot offered no flow, inventory or substitution observations sufficient to estimate rerouting or production losses. The illustrative model states its own assumptions. Stock depletion and partial replacement can cause different results with identical initial disruption size. |
| A16 | “Only ~0.4 kg of every 1.3 kg … ends up in the finished part” and “up to 90% is machined away” | Process mass balance and example loss rates | **Qualified and omitted.** 0.4 / 1.3 is 31%. This is a cited process example, with a different denominator from machining yield. The pilot also gives price, energy and technical readiness estimates for a steel substitution pathway. It does not show that it meets the same approval and service requirements. [Original source record][old-evidence] |
| A17 | “Superalloy remelting … 0%” and recovery routes “not yet technologically or economically feasible” | Generalisation from a literature review and test-specific yields | **Corrected.** USGS records commercial hydrometallurgical recovery of rhenium and production of superalloy meltstock from revert. Industry's 20–25 t secondary estimate for 2025 excludes catalysts recovered in a closed loop. The study does not extrapolate individual process yields or publish a combined total. [USGS] |
| A18 | “Rhenium … scores the LOWEST supply risk” and “the index underrates the real chokepoint” | EU 2023 criticality categories and scores | **Inference withdrawn.** The EU's economy-wide measure has a different scope from civil engine programme availability. Its reported scores do not demonstrate understatement absent a programme-level outcome and comparison. [Original source record][old-evidence] |
| A19 | “Qualified casting and engines are not” stockable and “the only lever … is to start now” | Hypothesis about mitigation | **Withdrawn.** The relevant question is what stock of approved material, components or spares can be accessed and at what cost. Inventory, production, shop availability and delay can be assessed separately with buyer records. [Boeing] · [JetBlue] |

### Added evidence and calculations

| ID | Result and class | Underlying evidence and limits |
| --- | --- | --- |
| A20 | **Calculated.** Country HHI of 4,396.48 for all-quality titanium sponge capacity and 3,014 for aviation grade, down 31.4%. The largest two shares fall from 79% to 71%. Aviation-grade capacity is 157 / 414 kt per year, 37.9%. | [JRC] 2023 operating capacity, Figure 5, with rounded values and the estimated all-quality residual. The 0.2-point residual is not a measured country share. Aviation grade is the report's estimate, not verified programme-qualified or spare capacity. |
| A21 | **Reported outcome.** Boeing suspended purchases from Russia in 2022 and reported continuity based on existing inventory and alternatives. | [Boeing], Raw Materials, Parts and Subassemblies. Company-level comparator. The filing gives no mass balance, timing by programme or causal estimate for the wider industry. |
| A22 | **Reported and projected.** JetBlue reported eight aircraft grounded for lack of engines on 30 June 2025. It expected about 300 days per shop visit for removed engines. | [JetBlue], Operational Update, and [FAA directive]. JetBlue attributed the shortage to required inspections and other reliability issues. The duration was a company expectation. The case cannot rank upstream suppliers or quantify usable shop capacity market-wide. |
| A23 | **Modelled.** Illustrative inventory and replacement sensitivity for a single civil buyer over twelve months. | Demand is constant, a supplier's deliveries are suspended for the horizon, and alternatives become available at a flat rate after a stated lag. Results are unmet units summed over months with conserved opening inventory. Parameters are illustrative and uncalibrated. See the [builder](record_aerospace.py) and [monthly results](out/aerospace_supply_scenarios.csv). |

Programme-specific approved sources, overlap in ownership, available throughput,
usable stocks, lead times and purchasing terms are required for an empirical
qualification-adjusted result or a validated recovery path. The checked-in
extract was checked for consistency and arithmetic. Full reproduction of the
bilateral trade aggregation needs the underlying CEPII files.

[old-evidence]: https://github.com/materials-atlas/critical-materials-atlas/blob/e5de26cd326edbb17d983d7219e7094c98c3e9ed/aerospace-chain/out/aerospace_chain.json
[old-page]: https://github.com/materials-atlas/critical-materials-atlas/blob/e5de26cd326edbb17d983d7219e7094c98c3e9ed/aerospace-chain/aerospace-chain.html
[old-trade]: https://github.com/materials-atlas/critical-materials-atlas/blob/e5de26cd326edbb17d983d7219e7094c98c3e9ed/aerospace-chain/out/aerospace_trade.json
[JRC]: https://publications.jrc.ec.europa.eu/repository/bitstream/JRC137082/JRC137082_01.pdf#page=17
[USGS]: https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf
[argus]: https://www.argusmedia.com/en/news-and-insights/latest-market-news/2659047-aerospace-approved-ti-sponge-supply-up-in-2024
[Boeing]: https://www.sec.gov/Archives/edgar/data/12927/000001292723000007/ba-20221231.htm
[FAA directive]: https://www.federalregister.gov/d/2024-06419
[JetBlue]: https://www.sec.gov/Archives/edgar/data/1158463/000115846325000089/jblu-20250630.htm

### Review corrections, 25 November 2026

A second reading before publication compared the claims on the page with the cited sources and found no discrepancy other than the two locators below. It did not rebuild the customs aggregates from the bilateral trade files. The titanium sponge concentration was recomputed
from JRC Figure 5 (2023 capacity): all qualities 4,396, aviation grade 3,014, lead shifting from China (63%) to Japan (41%).
Two locators fixed:

- FAA Airworthiness Directive 2024-05-11 covers PW1100G and PW1400G engines only; other variants fall under separate directives.
- The JetBlue text is under "Recent Developments: Pratt & Whitney" in the 10-Q, not an "Operational Update" section.

### Follow-up on capacity and disruption, 25 November 2026

The study and evidence reviewed here are pinned at [the prior release][reviewed-release]. The source check described above
covered the country shares and capacity in JRC Figure 5 and the Annex 1 assumption for China. The follow-up recalculates
both published HHIs and the monthly stock and supply balances, and checks the civil case statements against [Boeing],
[JetBlue] and the [FAA directive]. Boeing's report is a company-level material sourcing case. JetBlue's grounding count is
a reported operational outcome. Its shop-visit duration was an expectation. The FAA directive establishes the inspection
and replacement requirements for the models it covers.

The 2024 trade values and ratios can be checked against the published [BACI extract][old-trade]. Rebuilding the trade
series and the all-exporter HHI would require the complete bilateral files. Approved supplier, stock and throughput data
for particular engine programmes are still unavailable.

| ID | Follow-up result | Scope |
| --- | --- | --- |
| A24 | **Modelled.** Apply access fractions to the displayed 2023 JRC aviation-grade shares. Halving each share leaves the country HHI at 3,014. Omitting two segments leaves 58% of the displayed capacity and raises the HHI to about 5,856. | Access fractions are hypothetical. The included capacity is an estimate based on rounded shares. The calculation gives no estimate of actual buyer access or programme qualification. [JRC] |
| A25 | **Modelled.** In the original eight cases, shortening the delivery wait from nine to three months reduces unmet units by an average of 105. Raising replacement from 10 to 25 units per month reduces the unmet total by an average of 90. Adding 75 units of stock reduces it by 75. | Each average weights the four matched comparisons equally. The result compares the stated input changes. The model contains no probabilities, programme calibration or causal estimate for either historical case. |

[reviewed-release]: https://github.com/materials-atlas/critical-materials-atlas/blob/ac6f0abb4eda3305332ea307b64f378b5a4dc43d/aerospace-chain/aerospace-chain.html

### Review of the follow-up, 25 November 2026

All six access cases recomputed by hand from the JRC aviation-grade shares (12, 41, 30, 17): HHI 3,014; 3,014; 2,774; 3,706;
4,314; 5,856, and included capacity 157.0 to 91.1 kt a year. No new outside source was added.
