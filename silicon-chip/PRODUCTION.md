# Semiconductor evidence ledger

Evidence review dated 24 November 2026. The register covers the study's
numerical and interpretive claims. The linked sources give the original
definitions. The [evidence JSON](out/semiconductor_chain.json) contains the
transcribed data and source identifiers.

## Claim register

**Correction, 24 November 2026.** In the 1990–2022 commercial fab-capacity
row below, the combined share of Japan, Korea, Taiwan and China rose from
19% to 76%, an increase of **57 percentage points**. This supersedes
the increase printed in the original row. The 19% starting value includes
Taiwan’s 2% share in 1990. The US and European decline remains
63 percentage points, from 81% to 18%.
[SIA/BCG, Exhibit 7](https://www.semiconductors.org/wp-content/uploads/2024/05/Report_Emerging-Resilience-in-the-Semiconductor-Supply-Chain.pdf#page=15).

**Correction, 12 December 2026.** The headline figure of 2.4% and the sentence on 2025
polysilicon demand were attributed to SIA as the forecaster. The filing reports the forecast
(pp. 3 and 5: demand “forecasted at 33,500 metric tons (MT) and 1,379,400 MT in 2025”) and
gives its source under Figure 1 (p. 4): “Source: TECHCET, estimates for photovoltaic (PV) based
upon BloombergNEF installation forecasts.” The label now reads “TECHCET forecast, reported in an
SIA filing”, the sentence names the source, and `record_semiconductor.py` stops if either loses
the attribution or if the two tonnages no longer give 2.4%. The figures are unchanged. The
TECHCET source behind the figure is not public in the filing and was not opened.
[SIA filing, Figure 1](https://www.semiconductors.org/wp-content/uploads/2025/08/Semiconductor-Industry-Association-SIA-Comments-Polysilicon-Section-232-Investigation.pdf#page=4).

| Claim | Measure and scope | Reference period | Source and locator | Review finding |
|---|---|---|---|---|
| China produced about 85% of the world's silicon metal, approximately 4.9 million tonnes. | Share of global physical silicon-metal production by weight. | 2024 | [OECD (2026), Chapter 2, “The sand and silicate supply chain”](https://www.oecd.org/en/publications/due-diligence-for-responsible-sand-and-silicate-supply-chains_7be0093e-en/full-report/component-5.html), text before Figure 2.5. | Supported as a dated OECD estimate. Customs exports measure a separate activity. |
| Electronic-grade polysilicon requires at least 11N purity. | Silicon purity specification for semiconductor ingots and wafers. | Technical definition | [OECD (2026), Chapter 2](https://www.oecd.org/en/publications/due-diligence-for-responsible-sand-and-silicate-supply-chains_7be0093e-en/full-report/component-5.html), text before Figure 2.5. | Supported. The grade cannot be identified from the HS purity threshold. |
| About 38,800 tonnes of polysilicon were produced for semiconductor use. | Global physical production for semiconductor use. | 2023 | [IEA-PVPS (2024), p. 50](https://iea-pvps.org/wp-content/uploads/2024/10/IEA-PVPS-Task-1-Trends-Report-2024.pdf#page=52), “Polysilicon production”. | Supported as a rounded reported production estimate. |
| Semiconductor demand was forecast at 33,500 tonnes, about 2.4% of projected polysilicon demand. | Global annual demand by weight. The forecast includes 1,379,400 tonnes for solar. | 2025 | [SIA (2025), pp. 3–5, Figure 1](https://www.semiconductors.org/wp-content/uploads/2025/08/Semiconductor-Industry-Association-SIA-Comments-Polysilicon-Section-232-Investigation.pdf#page=4). | Supported as a forecast. 33,500 divided by 1,412,900 gives 2.37%, rounded to 2.4%. Production in 2023 and forecast demand in 2025 are distinct measures. **Corrected, 12 December 2026.** The forecast is TECHCET's, reported by SIA. Under Figure 1 the filing prints “Source: TECHCET, estimates for photovoltaic (PV) based upon BloombergNEF installation forecasts.” The page had labelled it “SIA forecast”. |
| Germany and the United States account for about 65% of the semiconductor-grade polysilicon market, with China below 10%. | Estimated global market shares by economy for semiconductor-grade polysilicon. The underlying table and exact reference period are unavailable in the public source. | 2025 industry source cited in a 2026 report | [OECD (2026), Chapter 2](https://www.oecd.org/en/publications/due-diligence-for-responsible-sand-and-silicate-supply-chains_7be0093e-en/full-report/component-5.html), text before Figure 2.5, citing Bernreuter Research (2025). | Supported as reported estimates. The public citation does not establish plant-level shares or validate a precise split. |
| Wacker and Hemlock together represent roughly three-quarters of the semiconductor polysilicon market. | Global supplier-market share. Individual shares and the exact denominator are unspecified. | 2025 source vintage | [SIA (2025), p. 4](https://www.semiconductors.org/wp-content/uploads/2025/08/Semiconductor-Industry-Association-SIA-Comments-Polysilicon-Section-232-Investigation.pdf#page=4). | Supported as an industry association estimate. The same page identifies Wacker, Hemlock, Tokuyama, SUMCO and OCI. |
| Shin-Etsu and SUMCO supply more than half of the global silicon-wafer market. | Company shares, with the market-share basis unspecified in the OECD paragraph. | OECD 2025 citing Siltronic 2024 | [OECD (2025), “Wafer production”, p. 14](https://www.oecd.org/content/dam/oecd/en/publications/reports/2025/06/mapping-the-semiconductor-value-chain_5ba52971/4154cdbf-en.pdf#page=14). | Supported as an attributed estimate. SIA (2025), p. 4, gives examples of US capacity at both Japan-headquartered companies. |
| The six largest suppliers hold about 92% of the global silicon-wafer market. | Company share of the global market. Individual shares, measurement basis and precise reference period are unspecified in the filing. | 2025 source vintage | [SIA (2025), p. 6](https://www.semiconductors.org/wp-content/uploads/2025/08/Semiconductor-Industry-Association-SIA-Comments-Polysilicon-Section-232-Investigation.pdf#page=6). | Supported as an attributed aggregate. Estimates for the two and six largest firms have separate sources and unspecified comparable denominators. |
| Japan, Germany, Korea, the United States and Taiwan account for around 85% of the semiconductor-grade wafer market. | Geographic market estimate as presented by OECD, with the measurement basis and exact reference period unspecified. | OECD 2026 citing SIA 2025 | [OECD (2026), Chapter 2](https://www.oecd.org/en/publications/due-diligence-for-responsible-sand-and-silicate-supply-chains_7be0093e-en/full-report/component-5.html), text before Figure 2.5. | The source says “around 85%”. The evidence JSON records an estimate, replacing an earlier lower-bound label. |
| Global semiconductor-wafer shipment area increased 5.8% in 2025 to 12,973 million square inches. Nominal wafer revenue fell 1.2% to $11.4 billion. | Global semiconductor silicon wafer area shipped and nominal USD revenue. The source excludes solar applications. | 2025 compared with 2024 | [SEMI (2026), 2025 annual results, opening paragraph and scope note](https://www.semi.org/en/semi-press-release/semi-reports-2025-annual-worldwide-silicon-wafer-shipments-and-revenue-results). | Supported with the source's reported growth rates. The 2024 totals in the series come from the [SEMI 2024 annual release](https://www.semi.org/en/semi-press-release/worldwide-silicon-wafer-shipments-and-revenue-start-recovery-in-late-2024-semi-reports). |
| The shipment chart covers annual worldwide volumes and nominal revenue from 2007 to 2025. | Million square inches and nominal USD billions. Revenue is shown at the precision used in the chart. | 2007–2025 | SEMI annual results tables for [2015](https://www.semi.org/en/another-record-year-silicon-wafer-shipment-volumes-2015), [2019](https://www.semi.org/en/news-resources/press/2019-global-silicon-shipments), [2024](https://www.semi.org/en/semi-press-release/worldwide-silicon-wafer-shipments-and-revenue-start-recovery-in-late-2024-semi-reports) and [2025](https://www.semi.org/en/semi-press-release/semi-reports-2025-annual-worldwide-silicon-wafer-shipments-and-revenue-results). | The JSON identifies the source release for each row. Shipment records measure area delivered and give no plant-location breakdown. |
| The US and European share fell from 81% to 18%. The combined share of Japan, Korea, Taiwan and China rose from 19% to 76%. | Percentage of worldwide commercial fab capacity in 300 mm-equivalent wafer starts per month. Facilities using wafers under 200 mm or with capacity below 5,000 starts per month are excluded. | 1990 and 2022 | [SIA/BCG (2024), Exhibit 7, p. 15](https://www.semiconductors.org/wp-content/uploads/2024/05/Report_Emerging-Resilience-in-the-Semiconductor-Supply-Chain.pdf#page=15). | Calculated from the displayed shares. ~~The changes are −63 and +59 percentage points.~~ **Corrected, 24 November 2026.** The changes are −63 and +57 percentage points. Europe is one aggregate and “Other” is a residual. |
| Regional fab-capacity shares for 2025, 2030 and 2032 were forecast in 2024. The 2025 forecast puts the five named economies at 86%. | Same commercial-fab definition. The sum covers China, Taiwan, Korea, Japan and the United States. | 2025, 2030 and 2032 forecasts | [SIA/BCG (2024), Exhibit 7, p. 15](https://www.semiconductors.org/wp-content/uploads/2024/05/Report_Emerging-Resilience-in-the-Semiconductor-Supply-Chain.pdf#page=15). | Confirmed forecast vintage. The 2025 sum is 24 + 18 + 18 + 15 + 11. The exhibit reports rounded shares and the 2022 values sum to 101%. All transcribed shares retain their source precision. |
| The five named economies held 87% of operating wafer fab capacity. | Share of global in-production wafer capacity in the OECD database, excluding upcoming fabs. | September 2025 | [OECD (2025), Section 3, paragraph before Figure 1](https://www.oecd.org/en/publications/the-chip-landscape_02dbd028-en/full-report/component-6.html). | Confirmed snapshot. The OECD and SIA/BCG measures use different source dates and coverage. Their one-point difference cannot isolate forecast error. |
| Leading sites vary by chip type. China leads power/discrete, analog and mature logic. Taiwan leads advanced logic and specialty memory, and Korea leads commodity memory. | In-production capacity by fab location, in million 8-inch-equivalent wafer starts per month. OECD sets the mature/advanced logic threshold at 20 nm. | September 2025 | [OECD (2025), Section 3, Figure 4 and accompanying paragraphs](https://www.oecd.org/en/publications/the-chip-landscape_02dbd028-en/full-report/component-6.html). | Confirmed the table values and units. Fabs can appear under multiple chip types. Realized output depends on utilization and yield. |
| Customs measures cover silicon metal and broad downstream categories. | Trade value, reported tonnes and exporter/importer shares by product code. HS 280461 combines grades and HS 381800 includes other doped elements and compounds. | 2002–2024 | [CEPII BACI, V202601](https://www.cepii.fr/DATA_DOWNLOAD/baci/doc/baci_webpage.html), HS02 through 2016 and HS17 from 2017, and [SIA (2025), pp. 3 and 6](https://www.semiconductors.org/wp-content/uploads/2025/08/Semiconductor-Industry-Association-SIA-Comments-Polysilicon-Section-232-Investigation.pdf#page=6). | The table uses the archived [trade extract](out/silicon_stages.json). An export-value share and an estimate of semiconductor-grade production have different product scopes and denominators. |
| The first test wafers at Siltronic’s 300 mm plant in Singapore date to late 2023. Early customer qualifications followed in 2024, and the annual report records key qualifications in 2025. | Progress at one wafer plant, as reported by the manufacturer. | Late 2023 through 2025 | [Siltronic FY 2024 presentation, slide 6](https://www.siltronic.com/fileadmin/investorrelations/Archiv/2024/Q4/20250306_FY_conference_call_presentation_web.pdf#page=6) and [2025 annual report, p. 6](https://www.siltronic.com/fileadmin/investorrelations/Archiv/2025/Q4/260312_Siltronic_Annual_Report_2025_safe.pdf#page=6). | Site-level evidence of distinct testing and qualification milestones. Individual approvals and usable spare capacity are unavailable in these disclosures. |


## Calculations and limits

- **Correction, 24 November 2026.** The 1990 row read Taiwan 0% and Other 2%. In Exhibit 7 the 1990
  "2%" label sits on the orange band, which the legend assigns to Taiwan. The row now reads Taiwan 2%
  and Other 0%, so Japan, Korea, Taiwan and China held 19% in 1990, not 17%.
- **Historical reallocation.** In `fab_capacity_share.series`, sum `US` and
  `Europe` for each of the 1990 and 2022 rows. Sum `Japan`, `Korea`,
  `Taiwan` and `China` for the second comparison. Subtract the earlier
  value from the later one. Use the published rounded shares directly. The
  country-level Herfindahl–Hirschman Index (HHI) would require a consistent
  breakdown of individual economies.
- **Wafer shipment area and revenue.** Dividing the rounded $11.4 billion
  by $11.5 billion gives a decline of about 0.9%. SEMI's newer release
  reports a 1.2% decline. The article uses the published rate. The public
  rounded values do not establish whether the underlying 2024 revenue was
  revised. Revenue divided by shipped area varies with grades and product
  mix, which makes it unsuitable as a wafer price index.
- **Supplier concentration.** If the combined share of Wacker and Hemlock
  were exactly 75%, the two firms would contribute at least
  `2 × (75 / 2)² = 2,812.5` to HHI on the 0–10,000 scale. Equal shares
  minimize the sum of squares and remaining suppliers can only add to it.
  The input is approximate, so this is a conditional bound. A full HHI
  requires individual shares measured on a consistent basis.
- **Substitution.** The public wafer disclosures make 300 mm wafers a
  better-documented case for studying qualification milestones. The SIA
  polysilicon filing gives a purity threshold and names suppliers, while
  the linked Siltronic reports provide a milestone timeline at a named
  site. A new-plant timeline cannot supply the lead time for switching an
  existing customer during a disruption. That calculation needs approved
  alternatives, spare capacity for the specific wafer grade, inventory and
  delivery information. The aggregate series give no supplier-to-fab flows.

## Concentration measures supported by the sources

| Measure | Public evidence |
|---|---|
| Largest economy share | The dated silicon-metal estimate and the reported or forecast regional fab series support this within their respective scopes. |
| Top supplier shares | The polysilicon evidence gives a two-supplier aggregate. Wafer sources give two- and six-supplier aggregates on unspecified bases. Individual shares or consistent top-three totals are unavailable in the cited sources. |
| HHI | The polysilicon estimate supports a conditional bound. Full supplier or country indices require complete shares within consistent markets or geographic categories. |
| Location and company control | The fab snapshot gives physical location. The supplier estimates use company markets, and the filing gives examples of plants abroad. Measuring ownership and production geography on the same basis would require consistently linked plant-level ownership and capacity. |

SIA/BCG documents the long-run relocation of fab capacity. The OECD studies
document the geography of production and the distinction from ownership. The
Atlas calculations quantify the reported historical shift and the conditional
supplier-concentration bound within their published definitions.

## Review of the follow-up, 25 November 2026

New claims checked: SIA p.6, six largest wafer producers 92% (SIA gives no "about"); SIA p.4, Shin-Etsu Handotai and
SUMCO US capacity; OECD chip landscape, all 18 fab-capacity values by chip type (September 2025, million 8-inch-equivalent
WSPM); OECD, Germany and the US lead electronic-grade polysilicon. Fix: Siltronic's 2024 milestone is "key low-spec
qualifications", not "early customer qualifications". The tables ZIP is written with fixed timestamps (reproducible).

## Rebuild of 13 December 2026

The page was rebuilt around Europe's own position. Everything added is computed by `record_semiconductor.py` from
`data/` (Eurostat Comext update of 13 November 2026; PRODCOM updates of 20 October and 27 November 2026) or
transcribed in `evidence_inputs.json` and `data/plant_register.csv` from documents saved on 13 December 2026. The
builder now renders the page from `article.html.in` and stops when a sentence would no longer match the data.

### Disposition of every claim of the 24 November page

| Old claim | Disposition | Evidence |
|---|---|---|
| China about 85% of silicon-metal output, 2024 (OECD) | **Supported** | USGS Mineral Commodity Summaries 2026: China 4,800 of 5,500 thousand tonnes in 2024, 87%, world total excluding the United States; 4,000 of 4,600 in 2025. |
| Electronic-grade polysilicon requires at least 11N | **Supported**, kept as a specification | Unchanged. |
| 38,800 t of polysilicon for semiconductors, 2023 (IEA-PVPS 2024) | **Supported as filed**; not re-opened | Placed beside IEA PVPS 2025 and 2026: total minus solar leaves about 60 thousand t in 2024 and about 75 thousand t in 2025, by subtraction of rounded figures. |
| 2.4% chip-grade share of 2025 demand (TECHCET forecast in the SIA filing) | **Qualified** | Kept, with the correction of 12 December 2026. Records beside it: IEA PVPS remainder of about 5% (2025) and 3% (2024); White House 2021, solar 90% of demand; METI, Japan's high-purity polysilicon 10,748 t (2017) and 10,856 t (2018). |
| Germany and the United States about 65%, China under 10% (OECD citing a 2025 industry report) | **Qualified**; not re-checked | The OECD page returned a challenge on 13 December 2026. Kept as a dated estimate by home economy. |
| Wacker and Hemlock about three-quarters (SIA, p. 4) | **Qualified** | Industry association statement; no basis given. Wacker's annual report 2025 gives no share and no tonnage. |
| Shin-Etsu and SUMCO above half (OECD citing Siltronic) | **Supported as attributed**; not re-opened | Unchanged. |
| Six largest wafer makers 92% (SIA, p. 6) | **Qualified** | Kept, and placed beside GlobalWafers (top five over 90%; itself 15-20%, third) and Siltronic (five makers including itself roughly 75%); none of the three states its basis. |
| Japan, Germany, Korea, US, Taiwan about 85% of the wafer market (OECD 2026) | **Not carried forward** to the page | Remains in the evidence JSON as filed. |
| SEMI 2025: 12,973 MSI (+5.8%), USD 11.4 billion (-1.2%) | **Supported** | SEMI release of 10 February 2026 (wire copy). The page now says the series pools all diameters. |
| Shipment chart 2007-2025 | **Supported** | Unchanged. |
| US and Europe 81% to 18%; Japan, Korea, Taiwan, China 19% to 76% | **Supported** | Unchanged (correction of 24 November kept). |
| 2025 forecast of the five economies 86%; OECD snapshot 87% | **Supported as filed** | The OECD page could not be re-opened on 13 December 2026. |
| Fab capacity by chip type, September 2025 | **Supported as filed** | Unchanged. |
| World customs table (BACI) | **Replaced** for Europe's position; world table kept as an appendix | EU tables by CN8 line, origin and member state (Comext). |
| Siltronic Singapore milestones | **Supported** | Kept as filed, with a dated note on the 2024 wording; the 2025 annual report (p. 23) adds that the fab began operations at the beginning of 2024. |
| Deck: Germany and the United States lead in electronic-grade polysilicon | **Qualified** | Kept (hero unchanged); the page adds that the EU is a net exporter of polysilicon and that the lead is a market share by home economy. |
| Supplier table, five firms and home economies | **Supported** | Unchanged. |
| SIA lists US capacity for both Japan-headquartered firms | **Supported** | Unchanged. |
| "What this research establishes", 24 November | **Kept as filed** with a dated note | Superseded by the findings list where they differ. |
| "The second also requires evidence on qualified alternatives, spare capacity and replacement times" | **Replaced** | New section with every statement found, by class; the Shirakawa record of 2011. |
| Chain hops | **Qualified** | Text extended with the EU origins. |
| Conditional HHI bound (register only) | **Not carried forward** | Unchanged in the register above. |

### Added, with evidence

- EU-27 extra-EU trade, 2017-2025 and monthly to September 2026, for CN 2804 69 00, 2804 61 00, 3818 00 10, 3818 00 11, 3818 00 19, 3818 00 90, 8112 92 89, 8112 92 95, 2804 29 90, 2811 11 00, 2812 90 00, 2825 60 00 and HS 8542, by declared origin and importing member state, in mass and value (official statistic).
- The 2026 split of doped silicon: photovoltaic wafers (CN 3818 00 11) apart from other doped silicon (CN 3818 00 19); a **Modelled** split of the 2025 line, with a one-at-a-time range.
- PRODCOM sold production with Eurostat's flags and rounding bases; USGS country estimates for silicon metal.
- A plant register (31 rows) for silicon metal, polysilicon, wafers and fabs, with status, capacity and output where published, and class.
- What each official series separates (EU CN, US HTS suffixes, Japan's tariff, METI form 9060 by diameter, PRODCOM, SEMI).
- Published statements on qualification, spare capacity, lead times, build times, contracted volumes and stocks, each with its class; METI's 2018 stock of 300 mm wafers in days of output (a division).
- The gallium and germanium controls from August 2023: MOFCOM announcements No. 23 of 2023, No. 46 of 2024, No. 72 of 2025 and No. 59 of 2026 quoted as published with a translation; USGS and Eurostat statements; EU imports by year and month. Neon 2022: the SIA statement and the EU basket line by value. Wacker Charleston 2017 (solar grade) and Shin-Etsu Shirakawa 2011.

### Modelled

- Photovoltaic share of the 2025 doped-silicon line: about 22% of mass (704 t); 10% if only Italy's China-origin
  mass is photovoltaic, 25% if all China-origin mass is, 36% with one EU-wide 2026 ratio. Assumes 2025 trade had the
  2026 mix by origin.

### Not found or not opened

- Ferroglobe Form 20-F (plant table for its French and Spanish silicon plants): refused or timed out.
- OECD silicate and chip-landscape pages: browser challenge.
- US Department of Commerce results of the 2022 semiconductor request for information (median inventory days): refused.
- STMicroelectronics Form 20-F, NXP Form 10-K, GlobalFoundries 20-F, SUMCO and Shin-Etsu integrated reports: not reachable.
- semi.org release tables and definition notes: challenge; a wire copy of the release text was used.
- China customs statistics: challenge. Reuters reports of March 2022 on the Ukrainian neon producers: refused.
- No document obtained gives a qualification time in months, or spare capacity for a grade of wafer or polysilicon.

### Not done

- Wafers inside imported chips (HS 8542, EUR 39.1 billion in 2025) are not estimated: no sourced factor converts
  chips to wafer area.
- The cause of the gap between PRODCOM (19,299 t) and USGS (4 thousand t) for Spanish silicon metal in 2025.

## Revision of 16 December 2026

The page of 13 December measured where each stage is made and what the EU's customs record. This revision adds a
third layer: the sourcing links that companies and trade authorities have put on record. It answers one question,
where Europe's polysilicon maker gets its silicon metal and how much of it could come from China, and it reads the
customs record at a finer level (member state, month, customs procedure, and the finest national codes). Nothing
sound on the page was removed. Every figure of the new section is computed by `sourcing_section.py` from files in
`data/`, and the builder stops when a sentence would no longer match.

### Statements of the 13 December page affected

| Statement on the page of 13 December | Evidence opened on 16 December | Disposition |
|---|---|---|
| "Wacker makes its own silicon metal, at Holla in Norway" (note under the plant register) | Wacker's statements of 2010, 2016, 2017, 2019, 2021 and 2022 give Holla a quarter to a third of the need; the reports for 2023 to 2025 give no share | **Qualified**: "makes part of its own silicon metal", with the share and a link to the new section |
| "China 18.4% of the mass" of EU silicon-metal imports in 2025 (finding 1) | Monthly files by member state: the China-origin metal is cleared mainly by the Netherlands and Italy; Germany's direct imports of Chinese origin are a fraction of one per cent of its imports | **Supported**, and read one level down in the new section |
| "The line, CN 2804 61 00, cannot confirm the grade of any shipment, and no national schedule obtained separates the grades" | Five schedules read for 2026: no official text separates solar from electronic grade; China's ten-digit codes, read on a commercial mirror, set polysilicon described as solar-grade apart from a residual above 99.9999999% that no code labels electronic grade | **Supported**; the Chinese codes are described as they read |
| Headline box "~85%" (OECD) and the USGS 87% for China's share of silicon-metal output | unchanged | **Supported**; the new section states that the share is a production share and sets the import share and the documented links beside it |
| "Ferroglobe's European silicon plants: status and capacity are in its Form 20-F, which could not be obtained" | The Form 20-F was refused again on the company's investor site and on the SEC's site | **Supported** (still not obtained) |

### Added, with evidence

- **Sourcing links** (`data/sourcing_links.json`): 66 links from 47 documents, each with buyer, seller or origin,
  product, stage, relation, period, share or volume as stated, the words of the source, locator, class of evidence
  and two flags (plant in Europe; Chinese seller, origin or owner). Every quotation was checked by script against
  the saved text of its source. The file's `definitions` block is the schema proposed for the other studies.
- **Wacker and Holla**: eight dated statements of the share of the need covered by the smelter (ad hoc release of
  7 June 2010; annual reports 2016, 2021, 2022, 2025; releases of 8 March 2017, 15 November 2019, 25 May 2022).
- **The regulator's bound**: Implementing Regulation (EU) 2022/1394, recital 272 and Table 3. The whole of the
  imports of the users' consortium (Wacker and Evonik, recital 303) was less than half of the 17,771 t imported
  from China under inward processing in July 2020 to June 2021. The page reads "imports from EUSMET members" as
  the consortium's imports from China and says so.
- **Wacker's testimony of 2018** (US International Trade Commission, Publication 4773, PDF p. 155): the metal of
  the Norwegian smelter suited silicones, not polysilicon, and went only to the parent in Germany. Publication
  5720 (2026), PDF p. 14: the Charleston plant is an importer of silicon metal from Norway.
- **Trade by member state, month and procedure** (`data/silicon_trade_monthly.json`): Eurostat Comext monthly bulk
  files, January 2019 to October 2026, CN 2804 69 00 and 2804 61 00, every member state, by declared origin and
  statistical procedure, with arrivals from other member states. The totals of 2019 to 2024 equal the annual table
  of the 13 December page to the kilogram; the 2025 total is 88 t above it, by a later revision of four months
  (see the second reading, point 10).
- **Germany's direct imports of Chinese origin**, from the same files: 36,398 t in 2019 (26.4% of what Germany cleared
  from outside the EU, 99.8% of it under inward processing), 18,077 t in 2020, 9,905 t in 2021, 8,943 t in 2022, 375 t in
  2023, 17 t in 2024, 248 t in 2025; the inward-processing part ended in October 2022. For July 2020 to June 2021 the files
  give 29,787.4 t from China, 17,770.9 t of it under inward processing; the regulation's Table 3 prints 29,788 and 17,771
  (second reading, point 14), and Germany's part of the inward-processing mass
  is 8,740 t, under the regulator's bound of 8,886 t. The builder stops if the files stop reproducing the regulation.
- **Mirror records** (`data/mirror_exports.json`): Statistics Norway table 08799 and Brazil's Comex Stat, monthly
  exports by destination.
- **Buyer surveys**: US International Trade Commission Publications 4773 (2018), 5180 and 5220 (2021), 5720 and 5774
  (2026), read in the official PDFs; EU Regulations 2200/90, 467/2010, 2016/1077, 2022/1394, 2025/2351, 2026/2346
  and notices C/2026/4547 and C/2026/6045. Figures and quotations in `data/sourcing_evidence.json`.
- **Grade**: published limits (Chinese national standard as reported by the Guangzhou Futures Exchange; the
  exchange's delivery rule; Ferroglobe's specifications and the Commission's "high purity grade" in Publication
  5720; Minasligas; a 2018 conference paper by authors at Elkem) and five plants whose operator states a polysilicon,
  electronics or semiconductor use for the plant's own silicon, with Holla listed outside the count.
- **Customs codes** (`data/code_resolution.json`): 100 rows, the finest split of each line in the EU, US, Japanese
  and Chinese schedules for 2026, with a summary table and six verdicts.
- **Three-layer table**, written also to `out/semiconductor_chain.json` under `three_layers`.

### Modelled and inferred

- **Modelled**: the regulator's bound as a share of Wacker's need. The need is not published; it is implied by the
  2021 annual report (approximately 70,000 t = 25 to 30% of the Group's requirement, so 233,000 to 280,000 t).
  Bound 8,886 t divided by that range gives 3.2 to 3.8%. Assumptions are printed beside the figure: two firms'
  bound given to one, a July-to-June period against a calendar year, a Group need that includes the US plant.
  The same division for 2019 (36,398 t cleared by Germany from China) gives 13 to 16%, printed as what the figure
  would be if every tonne had been one firm's, which the record does not say.
- **Inference from trade**: that Germany's inward-processing imports from China in July 2020 to June 2021 are the
  imports of the two German users of the regulator's finding (the record names no firm); that Chinese metal cleared in the Netherlands or Belgium could reach Germany inside
  arrivals from those member states (neither shown nor excluded by the record); that the gap between Norway's
  reported exports to Germany and Germany's recorded imports of Norwegian origin reflects clearance in another
  member state (consistent with the records, not measured).
- **Unit values** by origin are printed as a signal of grade and labelled as such.

### Not found or not opened

- Wacker's supplier code, its report under the German supply-chain law, investor and capital-markets slides and
  plant pages: the company's main site refused automated requests. No Wacker document read names a supplier or
  a country for purchased silicon metal, or mentions Xinjiang or Hoshine.
- Ferroglobe's Form 20-F (plant capacities, end-market shares): refused on two sites. Dow's and Corning's filings
  on the sites of the companies partly refused; GlobalFoundries' Form 20-F refused.
- The US tariff schedule's own pages (general duty rates; statistical notes 2 and 3 to chapter 38), the US
  Commission's dataweb and the Census Bureau's ten-digit trade interface (a registered key is required): US
  imports by purity band and country were not obtained.
- China's customs site (exports by destination; the official ten-digit codes): refused. The ten-digit codes on
  the page come from a commercial mirror and are marked.
- The hearing transcript of 19 February 2026 and the public submissions of Hemlock and Wacker in the US case;
  Publications 4783 and 5473 on the orders on China.
- Limit tables of GB/T 2881-2023, GB/T 12963-2022, GB/T 25074 and SEMI PV17 (sold, not open).
- Statements of silicon-metal source by Tokuyama, OCI (Gunsan) and SUMCO; named polysilicon suppliers of
  GlobalWafers and Okmetic; Korea's and Taiwan's national codes.
- The origin of metal in trade between member states.

### Not done

- The three-layer measure is built for this study only. The other studies need their own link files; the schema
  is `data/sourcing_links.json` (`definitions`) and the block `three_layers` of the evidence JSON.
- The world trade appendix and the map entry were not touched.

## Second reading, 16 December 2026

A second reading of the built page listed fifteen possible errors. Each was checked against the saved documents and
the data files, not against the list. Fourteen were errors or inexact statements and are corrected below; one was a
matter of wording and is left. Old text first, then what the page says now and the evidence.

1. **Qualification times.** "No document obtained gives a qualification time in months" stood beside the US
   Commission's qualification times for silicon metal. Now: times are on record for silicon metal (Publication 4773,
   PDF p. 78: mostly 30 to 180 days, from under 10 days to two years; Publication 5180, PDF p. 87: 120 days to 2 years
   for chemical buyers, 1 to 180 days for metallurgical buyers; Publication 5720, PDF p. 136: two weeks to two years,
   most often one to two months, six firms), and none is stated for polysilicon or wafers. Changed in two findings,
   the section on replacing a supplier and the list of what is not known. The same sentence in the section of
   13 December above was true of the documents held that day and is superseded.
2. **The US Commission's determinations.** "In 2026 on Laos, Angola, Australia and Norway" left out Thailand, the
   two steps and what each decided. Now a table of the five final determinations, read on the determinations page of
   each PDF: 4773 (April 2018) negative for Australia, Brazil, Kazakhstan and Norway; 5180 (April 2021) affirmative
   for Bosnia and Herzegovina, Iceland and Kazakhstan; 5220 (August 2021) affirmative for Malaysia; 5720 (April 2026)
   injury for Laos, threat of injury for Angola, Thailand's subsidised imports negligible and that investigation
   terminated; 5774 (August 2026) injury for Australia and Norway. A last column gives the duty orders that the
   Department of Commerce published after each (Federal Register of 19 April 2021, 19 August 2021, 16 April 2026
   and 21 August 2026; none after the 2018 determination and none on Thailand). The purchasers' table now names its two
   publications and says that 5774 was decided on the record of 5720 (5774, PDF p. 12).
3. **China's ten-digit polysilicon codes.** "China's 10-digit codes do [separate solar from electronic grade]"
   contradicted the table beside it. Now: the codes set polysilicon described as solar-grade (2804.6190.12 and .92)
   apart from other polysilicon above 99.9999999% (2804.6190.19); no code is labelled electronic grade (the saved
   mirror pages carry no such word for these codes).
4. **87%.** The production share is a USGS estimate: the column of Mineral Commodity Summaries 2026 carries the
   estimate mark for both years. The finding now says "USGS estimates put China at 87%", gives the denominator (mass,
   world excluding the United States) and states the year of Germany's 0.2%. `data/usgs_silicon_metal.csv` said
   "2025 estimated"; it now says both years.
5. **The German flow.** "Shrank each year, stopped in the last months of 2022 and has stayed under 1,000 tonnes"
   mixed two flows. Now: Germany's imports of Chinese origin fell every year from 2019 to 2024 (36,398 to 17 t); the
   inward-processing part (8,650 of the 8,943 t of 2022) ended in October 2022; what has arrived since is outside
   inward processing: 375 t in 2023, 17 in 2024, 248 in 2025, 656 in January to October 2026. The builder computes
   the last month of inward processing and stops if the yearly fall no longer holds.
6. **The EU duty.** "Stands at 16.8%" left out the 16.3% of one producer, and "unless a new investigation is opened;
   an interim investigation has been open" blurred two procedures. Now: 16.8% for every producer but one at 16.3%;
   expiry on 13 August 2027 unless an expiry review is opened, which the Union producers may request until three
   months before that date (notice C/2026/6045, points 1 to 3); a separate interim review of dumping and injury open
   since 1 September 2026 (notice C/2026/4547). The source titles carry the acts' own terms again.
7. **The Charleston plant.** "Buys metal made in the United States" turned a stated commitment into a purchase.
   Now the two statements to the Commission in full: committed to sourcing domestic metal for "most of its portfolio"
   (Publication 5720, PDF p. 133), and repeatedly unable to secure enough from domestic sources (PDF p. 127); no
   volume is public. The link `wpna-domestic-2026` carries the whole sentence.
8. **The 2026 wafer line.** The finding now gives the line and its definition: CN 3818 00 11, rectangular wafers of
   a thickness not exceeding 200 micrometres, "so-called photovoltaic wafers" (Combined Nomenclature 2026).
9. **What refining removes.** "The impurities that matter are fixed by the quartz and the reductants, not by
   refining" went beyond the sources. Now what they say: refining by oxygen injection removes principally aluminium
   and calcium and some impurities must be controlled by raw-material selection (Publication 5720, PDF p. 115); iron,
   phosphorus, titanium and boron are very difficult to remove (US Department of Energy, printed p. 13).
10. **328,050 against 328,138 tonnes for 2025.** Two readings of one record. The annual table is Eurostat's update
    of 13 November 2026; the monthly files were read on 16 December 2026. Compared month by month and origin by
    origin, they differ in January, February, March and May 2025 only: Norway +103,600 kg, Australia -21,987 kg, the
    United States +5,535 kg, Brazil +850 kg, Türkiye +29 kg, in all +88,027 kg. A note under the EU table says so;
    the figures are in `data/sourcing_evidence.json` (`comext_revision_2025`) and the builder stops if the gap is no
    longer that revision. A second difference was found and removed: the monthly files record the United Kingdom as
    a member state until January 2020, so the monthly tables left its 2,898 t of 2019 and 98 t of January 2020 out of
    imports from outside the EU and counted them among arrivals from member states. `pull_silicon_sourcing.py` now
    counts the United Kingdom as outside the EU-27 in every month, as the annual table does, and 2019 to 2024 agree
    to the kilogram (a builder check). Figures that moved: EU imports of 2019 335,415 to 338,312 t and of 2020 326,218
    to 326,316 t; China's share of EU import mass in 2019 14.4% to 14.3%; Germany's 2019 imports from outside the EU
    136,524 to 137,644 t and China's share of them 26.7% to 26.4%; Germany's arrivals from member states in 2019
    118,567 to 117,447 t.
11. **Layer 3.** "Counts documents found" was wrong: it counts links, 66 from 47 documents. Said so.
12. **The plant count.** "Six plants of five companies in four countries" counted Holla, whose owner's 2010
    statement is about silicon metal in general and whose owner testified in 2018 that its metal suited silicones,
    not polysilicon (Publication 4773, PDF p. 155). Now five plants of four companies in four countries, with Holla
    listed in the table and marked outside the count (`counted: false`); the builder checks the count.
13. **92%.** The filing's sentence gives no year, basis or source for the share (SIA filing, p. 6). The callout says
    so and reads "92%", the filing's figure; a dated note is added to the addendum of 24 November, which is kept as
    filed.
14. **29,787 against 29,788 tonnes.** "The monthly files reproduce the regulation's own totals" printed the files'
    figure as the regulation's. The files give 12,016.5 t outside inward processing and 17,770.9 t under it, 29,787.4
    t in all; Table 3 prints 12,017 and 17,771, the next whole tonne above each, and their sum 29,788. The page now
    gives both and the reason, and the builder checks it. For Norway the files give 185,339.9 t and Table 5 185,342;
    that two-tonne difference is not explained and is not on the page.
15. **"The wafers inside them", "data wall".** Left as written: a wording preference. The sentence states that no
    sourced factor converts chips to wafer area and names what would close the gap.

Checked by script against the saved texts: every quotation of `data/sourcing_evidence.json` and
`data/sourcing_links.json`, and the new figures and determinations. Tests: three added (the two readings agree for
2019 to 2024; the determinations table; the plant count).
