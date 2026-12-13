# Heat-pump chain claim register

Evidence review dated 25 November 2026. The previous public pilot, including
its rendered content and sources, is preserved at commit `939baa4` in
`heat-pump-chain/heat-pump-chain.html` and `heat-pump-chain/out/heat_pump_chain.json`.
The review checked both files and the full linked customs extract.

| Original claim or implication | Source and locator | Evidence and conclusion |
|---|---|---|
| No scarce metal or other input can constrain a heat pump. | [JRC (2025), §4.4, Table 8](https://publications.jrc.ec.europa.eu/repository/handle/JRC144191). | Supported for the input descriptions. JRC identifies steel, copper and some uses of neodymium. Confidence in a universal scarcity claim is low. No material-grade demand and available-supply test was documented for the previous pilot. The review uses the type and scope of input as its finding. |
| China holds about 35% and the US about 25% of heat-pump factory capacity. | [IEA (2026), p. 24](https://iea.blob.core.windows.net/assets/f29fd3c4-f022-4e94-953f-48e274f6215b/HeatPumpMonitor2026.pdf#page=24). | Supported as rounded 2024 estimates for finished units. The original chart used the residual of 40% elsewhere. The current table displays the source’s three stated regional shares, including the EU share of about 20%. The global estimate is about 145 GW per year. |
| Distributed factories imply a diffuse supply chain. Assembly is the industrial bottleneck. | [IEA (2026), p. 32](https://iea.blob.core.windows.net/assets/f29fd3c4-f022-4e94-953f-48e274f6215b/HeatPumpMonitor2026.pdf#page=32), [Commission (2025), §3.6](https://publications.europa.eu/resource/cellar/13267a9f-f429-11ef-b7db-01aa75ed71a1.0001.03/DOC_1), [Commission (2026), Figure HP](https://data.consilium.europa.eu/doc/document/ST-7009-2026-ADD-4/en/pdf) and [JRC (2025), Tables 5–6](https://publications.jrc.ec.europa.eu/repository/handle/JRC144191). | Strong evidence of an assembly and component distinction. The Commission identifies spare hydronic assembly capacity and deficits in selected components. The IEA estimates roughly 90% of global rotary capacity in China across applications. It finds more dispersed scroll capacity. Available quantities that fit European products are unresolved. |
| The Kigali phase-down is the only input pressure and can be described as purely regulatory. | [UNEP timetable](https://www.unep.org/ozonaction/resources/toolkits-manuals-and-guides/path-kigali-hfc-phase-down-timeline), [EU Regulation 2024/573, Annex IV](https://eur-lex.europa.eu/eli/reg/2024/573/oj/eng) and [Implementing Regulation 2026/2486](https://eur-lex.europa.eu/eli/reg_impl/2026/2486/oj/eng). | Strong evidence of the rules. Kigali establishes an HFC phase-down. EU rules restrict equipment by design, refrigerant and date and provide safety exceptions and specific derogations. Whether suitable components or refrigerants are available for a plant is a separate empirical question. |
| A universal installer shortage caps deployment. | [IEA (2026), p. 23](https://iea.blob.core.windows.net/assets/f29fd3c4-f022-4e94-953f-48e274f6215b/HeatPumpMonitor2026.pdf#page=23) and [JRC (2025), workforce discussion](https://publications.jrc.ec.europa.eu/repository/handle/JRC144191). | Supported as a risk affecting installation and maintenance. JRC documents variation across countries. The original causal ranking lacked country-level workforce, demand and backlog data. |
| Heat pumps meet about 12% of building space heating “today.” | [IEA (2022), executive summary](https://www.iea.org/reports/the-future-of-heat-pumps/executive-summary) and [IEA (2026), buildings section](https://www.iea.org/reports/heat-pump-monitor-2026/key-findings). | The pilot supplied no geography, observation year or denominator for the figure. In the 2026 Monitor, a nearby European 12% figure refers to a natural-gas counterfactual, not space-heating market share. The statistic is omitted from the revised study. |
| The customs chart covers equipment under HS 8415 and 8418 and shows who can deploy heat pumps. | [CEPII BACI V202601](https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/baci_webpage.html) and the checked-in [trade extract](out/heat_pump_trade.json). | Confirmed the displayed series has HS6 841861 only, from 2002 through 2024, in the frozen HS02 and HS17 vintages. It measures finished equipment excluding air conditioners of heading 8415. The 2024 record gives USD 4.15 billion of world export value and China leading with 21.5%. These values do not resolve plant capacity, compressor origin or installations. |

## What this adds to published evidence

| Comparison | Established in the literature | Contribution and observable test |
|---|---|---|
| Final assembly versus component supply | The IEA compares global equipment and compressor concentration. The Commission and JRC document EU assembly and component capacity separately. | The article compares the JRC’s same assembly estimate against two deployment paths. Test the result with annual capacity and demand for the same technology and region, along with actual operating availability. |
| Material versus component constraints | JRC documents material use and risks, including inputs specific to some designs. | Product-level material usage, competing demand and available grade-specific supply would be needed to identify a binding material constraint. |
| Replacement under disruption | [IEA Energy Technology Perspectives 2026](https://www.iea.org/reports/energy-technology-perspectives-2026/supply-chain-risks-and-industrial-competitiveness) already models losing the largest exporter at an aggregate level. [Copeland’s product case](https://www.copeland.com/en-de/products-solutions/compression-technologies-systems/heat-pump-systems) identifies a qualified component configuration. | The Atlas adds a reproducible monthly balance for one design, comparing stock, assembly, qualified deliveries and timing under the same assumed shock. Matched purchasing, stock and alternate-supplier records would show whether actual factory lines behave this way. |

The publication scope is an evidence review with a modelled illustration.
Installing more systems and comparing intervention costs are separate
questions. An independent HVAC manufacturing review and representative
procurement and operating data remain open.

## Earlier pilot checklist

# Publication checklist

This pilot is not ready for live publication by default.

1. Recheck IEA 2026 market and manufacturing values against the cited edition.
2. Preserve EHPA country coverage and technology definitions in every chart label.
3. Audit BACI classification continuity at the HS02/HS17 boundary.
4. Obtain HVAC subject-matter review of component, refrigerant and performance wording.
5. Add country installation and building-stock evidence only when definitions are comparable.
6. Do not infer refrigerant demand from fluorspar output or installation share from equipment exports.
7. Remove `noindex,nofollow` and link from navigation only after review.

## Review corrections, 25 November 2026

A second reading of the cited sources before publication found nothing wrong and tightened three points:

- HS 841861 means "heat pumps other than air conditioning machines of heading 8415" only from the 2007 and 2017 editions. In the
  HS 2002 edition, which the trade archive uses for 2002-2016, the code covers compression-type units whose condensers are heat
  exchangers. The page and the trade table now say so; the statement above that the whole 2002-2024 series measures finished heat
  pumps holds from 2017 only.
- EU assembly capacity: the Commission's 2025 report gives about 24 GW thermal of existing final-assembly capacity in 2023 (its
  "on track" wording is in the executive summary); the JRC gives 77 GW. The page now states the gap.
- JRC names neodymium in brushless DC motors that some heat pumps use, not specifically in compressor motors.
- Not retrievable for this check: Implementing Regulation 2026/2486 (EUR-Lex blocks automated reading; no archived copy).

## Capacity and recovery follow-up, 25 November 2026

- The [Commission's competitiveness report, section 3.6](https://publications.europa.eu/resource/cellar/13267a9f-f429-11ef-b7db-01aa75ed71a1.0001.03/DOC_1)
  gives about 24 GW thermal of existing EU final assembly in 2023 and reports more than 30 GW of announced expansions separately.
  The section discusses residential hydronic heat pumps. It gives no product breakdown, plant list or average equipment rating for
  the 24 GW estimate.
- The [JRC report, Figure 28 and Tables 5 and 6](https://publications.jrc.ec.europa.eu/repository/bitstream/JRC144191/JRC144191_01.pdf)
  uses 7.7 million units per year and 10 kW thermal per unit to estimate 77 GW thermal of capacity in 2025. It covers mixed heat-pump
  technologies. Its plant compilation estimates missing capacity and shows planned capacity separately. The two reports give too few
  comparable details to recover a common estimate. The comparison with 66 and 100 GW uses the JRC deployment framework.
- A [supplier case](https://www.copeland.com/en-de/products-solutions/compression-technologies-systems/heat-pump-systems) documents the
  use of a variable-speed R290 scroll compressor and matching controls in residential air-to-water equipment. The follow-up uses this
  configuration as an illustrative line. Its assumed exposure to an import route, volumes and qualification delay come from the scenario.
  The [IEA rotary capacity statistic](https://iea.blob.core.windows.net/assets/f29fd3c4-f022-4e94-953f-48e274f6215b/HeatPumpMonitor2026.pdf#page=32)
  applies across rotary applications and gives no estimate of exposure for that scroll design. The map leaves the holder design-dependent.
- The follow-up carries unmet orders through month 12. Regular receipts alone leave 300 open orders. An extra 100 or 200 qualified
  compressors per month from month nine clears the backlog in month 11 or month 10, respectively, assuming all orders are kept.
  A separate cancellation case removes 100 orders in month eight. The model is an auditable illustration of supply, stock and supplier
  qualification. It needs plant records and independent HVAC manufacturing review for empirical validation.

## Review of the follow-up, 25 November 2026

Backlog arithmetic re-done by hand (300 open orders after month 8; +100 a month clears in month 11, +200 in month 10; 75 a month
would clear by month 12). JRC Figure 28 and the 2025 reference year for 7.7 million units confirmed in the JRC text. Model tests
pass (6). One change at integration: the chokepoint-map row keeps a figure, "About 90% of rotary compressor capacity (2024);
scroll capacity is more dispersed", instead of the follow-up's blank share.

Added 26 November 2026. The paragraph on the compressor in the follow-up case now says in so many words that the
China-origin exposure is assumed for the test and is not inferred from purchase or customs records for the modelled
product. A second review had asked for that sentence.

## Rebuild of 13 December 2026

The page was rebuilt on records. Added: EU sold production (Eurostat PRODCOM, by member state, 2019–2025),
German production (Destatis), EU imports and exports by CN8 line, origin and member state, annual 2019–2025 and
monthly January 2021 to September 2026 (Eurostat Comext, release of 13 November 2026), the legal texts of the
customs lines (Combined Nomenclature 2026 and 2027, the 2017 change to 8415 10, the Explanatory Notes to the CN),
compressor imports in units by origin and member state, a plant register (`data/plants.csv`), recorded unit sizes
(CBS table 85523NED; the Austrian market report 2024), sales by market (BDH and BWP, Uniclima, Vereniging
Warmtepompen, PORT PC, CBS), a dated policy timeline from official texts, dated statements of makers and
associations on components, stocks and demand, Annex IV of Regulation 2024/573 and Implementing Regulation
2026/2486 read in full. The capacity comparison and the modelled interruption of 25 November 2026 are kept
unchanged in a filed section with a dated note.

| Earlier claim (page of 25 November 2026) | Evidence now | Disposition |
|---|---|---|
| Deck: "Europe has substantial heat-pump assembly capacity." | Capacity estimates of more than 6 million (Commission, 2026) and 7.7 million units a year (JRC, 2025) stand beside sold production of 1,055,474 units in 2024 (PRODCOM, estimate). | **Qualified**: the deck now gives output and capacity side by side. |
| Deck: "Compatible compressors can still limit factory output" | Shown only by the assumed model; no record of a plant limited by compressors in 2023–2026 was found. Component shortages in 2021–2022 are documented by NIBE without naming compressors. | **Withdrawn** from the deck and findings; the model is filed. |
| Deck: trained installers affect how quickly equipment reaches buildings | IEA (2026). | **Supported**; kept in the refrigerant-rules paragraph, not in the deck. |
| Intro: Commission reports spare hydronic assembly capacity and gaps in compressors and four-way valves | SWD(2026) 71, pp. 296–297, quoted. Customs: China 43.0% of hermetic compressor units imported in 2025; EU exports about as many units as it imports. | **Supported** as the Commission's statement; **Qualified** by the customs record, printed beside it. |
| IEA: about 90% of rotary compressor capacity in China; scroll more dispersed | IEA (2026), p. 32, quoted. | **Supported**. |
| Stage table and JRC materials paragraph | JRC (2025). | **Supported**; evidence column updated. |
| Kigali and Regulation 2024/573: split air-to-water up to 12 kW, GWP 150 or more, from January 2027, with derogations | Annex IV points 8(b), 8(d), 9(b), 9(c), 9(d) quoted; Implementing Regulation 2026/2486 read. | **Supported**; exact wording added. |
| IEA: 145 GW global capacity in 2024; China 35%, US 25%, EU 20%; more than 70% local supply | IEA (2026), p. 24. | **Supported**; kept as nameplate estimates. |
| Commission 2025: about 24 GW thermal of EU assembly in 2023 | Section 3.6; its footnote 136 cites the IEA. | **Qualified**: the figure is the IEA's, relayed by the Commission. |
| "Calculated comparison": 77 GW covers 117% of 66 GW and 77% of 100 GW | 77 GW is 7.7 million units times an assumed 10 kW; the paths are modelled. Recorded averages: 6.4 kW (Netherlands, 2024), class means 7.9 and 14.0 kW (Austria, 2024). | **Withdrawn** from the main text; kept in the filed section. |
| Heading "Qualified compressors can limit assembly" | No record. | **Withdrawn**. |
| Copeland–Weishaupt R290 scroll; Copeland–Daikin swing rotary | Supplier statements. | **Supported**; kept. |
| Stress test, sensitivity grid and backlog follow-up (orders 1,000 a month, 400/600 receipts, 300 China-route, 3 months qualification, stocks 300) | No public record of orders, sourcing, stocks or qualification time for any line was found. | **Replaced** in the main text by the record of 2021–2026; **kept unchanged** in the filed section as an illustration. |
| Trade table: HS 841861, USD 4.15 billion, China 21.5% (BACI, world exports) | Comext: China 66.5% of EU extra-EU imports by value in 2025. | **Replaced** as the exposure measure; the world table is **Supported** and kept in an appendix. |
| Map entry: holder "China (rotary compressors)", share "About 90% of rotary compressor capacity (2024)" | Comext 2025 shares, with the IEA estimate kept. | **Replaced** by measured shares; mechanism "capability" unchanged. |
| "Not retrievable for this check: Implementing Regulation 2026/2486" | Opened by a plain request and read in full (OJ L, 11 November 2026). | **Corrected**. |
| NOTES: "useful heat is a system outcome" | Not a finding of the records. | **Not carried forward**. |

### Findings of the rebuild

1. EU sold production of heat pumps (PRODCOM 28.25.13.80) was 1,055,474 units in 2024, a fraction of the
   published capacity figures; scopes differ, so no utilisation rate is given.
2. German production fell 59.4% in 2024 (Destatis); German sales fell 46% (BDH and BWP).
3. China supplied 66.5% of EU extra-EU heat-pump imports by value in 2025; imports rose 63% by mass in
   January–September 2026.
4. China supplied 43.0% of hermetic compressors above 0.4 kW imported in 2025; the EU exported about as many.
5. No public record gives a compressor qualification time.

### Not found or not opened

- The JRC plant list behind Figure 28; annual output of any named plant; capacity or output of any compressor plant.
- WCO Explanatory Notes to 8415 and 8418 (subscription); EU binding tariff information (did not open by automated
  request); any EU text placing split air-to-water units or separately presented outdoor units.
- Destatis quarterly production for 2025–2026 and producer prices (the database refused automated access).
- Official texts for the French, Italian and Dutch subsidy changes (association reports only).
- Statements of Bosch, Stiebel Eltron, Mitsubishi Electric and Panasonic on short-time work or stocks.

### Not done

- No estimate of compressors arriving inside imported finished machines: the finished lines carry no unit count
  and no sourced mass or count per unit was found.
- No split of 8415 10 90 between reversible and cooling-only units.
