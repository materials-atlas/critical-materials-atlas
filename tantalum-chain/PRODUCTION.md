# Tantalum: claim and source audit

Evidence review dated 29 November 2026. The previous public page was an undated overview rendered by a script from
`out/tantalum_chain.json`. Its text, evidence file and builder are in version history (the last commit before this
review). The dated source library (`library.md`, `library.html`) stays at its own address, unchanged.

The sources below were opened and saved on 29 November 2026, and every figure and quotation was checked against the saved
copies the same day (33 of 33 quotations found; two whose words are broken across lines in the PDF were checked on the
page image). The transcribed tables and quotations are in `evidence_inputs.json`. The builder refuses to publish if the
country rows do not add to the published world totals, if the US Census records stop reproducing the USGS import
sources, or if a sentence on the page no longer matches the numbers.

| Previous claim or framing | Source and verification | Disposition |
| --- | --- | --- |
| Page title: "The capacitor metal from a conflict zone". | A framing, no measure. | **Replaced** by a title that states the measured shares and the buyers. |
| Meta description: "tantalum capacitors sit in every high-reliability device, but ~70% of the metal is mined in the DR Congo and Rwanda — a 3TG conflict mineral — while powder processing is China-led." | "Every device" is not measured. USGS 2026: the two countries 66% of output in 2024 (51% and 15%), 68% in 2025 (estimate). Processing: see below. | **Corrected** (66%, 2024) and **Replaced**. |
| Eyebrow: "Product-chain pilot · the capacitor in every device". | Not a claim. | **Replaced** by "Tantalum · Research note". |
| Heading: "The capacitor metal comes mostly from a conflict zone". | 66% (2024, USGS) is a majority of output; "conflict zone" is a verdict. Dodd-Frank section 1502 states the sense of Congress that trade in conflict minerals from the DR Congo "is helping to finance conflict"; quoted on the page with its date. | **Replaced** by a heading with the shares, year and source. |
| Deck: "Tantalum makes the tiny, ultra-reliable capacitors inside phones, cars, aircraft, medical implants and weapons." | USGS yearbook 2022 (citing Project Blue): capacitors 39% of world consumption in 2022. The list of devices is not in any source opened. USGS 2026: ingots for "high-reliability electronic components". | **Qualified** (share given); device list **Not carried forward**. |
| Deck: "About two-thirds of it is mined in Central Africa — the Democratic Republic of the Congo and Rwanda". | USGS 2026: 66% (2024), 68% (2025e). USGS 2025 first estimate for 2024: 59%. World Mining Data (Ta2O5): 61% (2024). European Commission: 52% (2016-2020). | **Supported** for 2024 and 2025 on USGS figures; other measures printed. |
| Deck: "which makes it a '3TG' conflict mineral". | Dodd-Frank section 1502(e)(4): "columbite-tantalite (coltan), cassiterite, gold, wolframite, or their derivatives". The definition is not limited to a share of output. EU Regulation 2017/821 covers tin, tantalum, tungsten and gold. The term "3TG" is in neither text. | **Qualified**: the texts quoted instead of the label. |
| Deck: "while the powder and capacitor processing concentrate elsewhere." | No source opened gives powder or capacitor output by country. BACI 2024: 8103.20 exports led by China 25% by weight, the United States 21% by value; capacitors (8532.21) led by China 19% by value. | **Qualified**: trade shares given; output not measured. |
| Byline: "coltan (~68% DRC + Rwanda) ≠ tantalum powder (processing) ≠ the capacitor ≠ the device". | See rows above. | **Replaced** by the house byline. |
| "Tantalum is a small-volume metal with an outsized reach: its capacitors sit in almost every high-reliability electronic device". | World output 2,500 t of tantalum (USGS, 2024). "Almost every" not measured. | **Qualified** (volume given); reach **Not carried forward**. |
| "there is no clean substitute for their size-to-performance". | USGS 2026 lists "aluminum, ceramics, and niobium in electronic capacitors" as substitutes, with "performance loss or higher costs". | **Corrected.** |
| "the mine is ~68% in the DR Congo and Rwanda, so tantalum carries conflict-mineral due-diligence obligations". | Share: see deck. The US rule requires disclosure by SEC filers of whether conflict minerals originated in the DR Congo or an adjoining country; the EU rule binds EU importers above volume thresholds. Neither depends on the share. | **Qualified** (the "so" is a causal link the texts do not make; both texts summarised). |
| "the downstream powder and capacitor making are concentrated in a few processors, led by China." | No processor register or output by country opened. Trade: China 25% of 8103.20 by weight, 19% by value (third); China 51% of world 2615.90 imports by value; US metal imports from China 62% (2024), 7% (2025) (US Census). | **Withdrawn** as stated; trade measures printed. |
| Stat: "~68%", "of tantalum mined in the DR Congo and Rwanda (Central Africa)", measured. | 66% (2024), 68% (2025e), USGS. | **Corrected** to 66% for 2024. |
| Stat: "capacitors", "the dominant use — tantalum capacitors in high-reliability electronics", measured. | 39% of world consumption in 2022 (USGS citing Project Blue): the largest use, not a majority. | **Qualified.** |
| Stat: "3TG", "a conflict mineral (tin, tantalum, tungsten, gold) with due-diligence rules", measured. | Dodd-Frank and EU texts quoted. | **Supported** (as the texts state). |
| Stat: "no easy sub", "unmatched volumetric efficiency in a tiny, stable capacitor", estimate. | USGS lists substitutes at a cost. Volumetric efficiency not in any source opened. | **Corrected.** |
| Chart title: "The mine sits in Central Africa, 2019 → 2023". | A framing. | **Replaced** by a chart of the DR Congo's and Rwanda's shares, USGS, 2018 to 2025. |
| Chart note: "BGS/USGS mine production, from the atlas's own data (the reliable public series is short, 2019–2023)." | The points came from the atlas's store of gross tonnages (`out/mined_years.json`), not from a source opened for this review. USGS publishes a series in each annual edition and yearbook. | **Replaced** by USGS tables cited by edition. |
| Chart points: DR Congo 41, 40, 34, 43, 46%; Rwanda 21, 16, 13, 18, 24%; Brazil 14, 22, 23, 18, 17% (2019-2023). | USGS (yearbook 2022 for 2019-2022, annual summary 2025 for 2023): DR Congo 32, 41, 43, 45, 45%; Rwanda 20, 14, 15, 17, 17%; Brazil 25, 25, 21, 19, 7%. Largest gaps: DR Congo 2019 (41 against 32), 2021 (34 against 43); Rwanda 2023 (24 against 17); Brazil 2023 (17 against 7). | **Corrected.** |
| Chart note: "The DR Congo and Rwanda together mine roughly 68% of the world's tantalum, with Brazil the main outside source." | 66% (2024). Nigeria 390 t (16%) was second in 2024; Brazil 210 t (8%) fourth (USGS 2026). World Mining Data puts Brazil third and Nigeria fifth (Ta2O5). | **Corrected** (Nigeria second on USGS; both sources printed). |
| Chart note: "one of the atlas's mine-side chokepoints — but a governance one (artisanal, conflict-linked), not a pure geological monopoly." | Artisanal: USGS yearbook 2022 "produced primarily at artisanal and small-scale mining operations" (Africa); DRC chapter 2024 quoted. "Chokepoint" is a verdict. | **Qualified** (artisanal quoted); verdict **Not carried forward**. |
| Hop 1: "columbite-tantalite ore — ~68% DR Congo and Rwanda, much of it artisanal". | About half of the Congolese figure is tantalum estimated in cassiterite (tin concentrate), not coltan (USGS DRC chapter 2024: 630 t of 1,260 t). | **Corrected**: tantalum also comes from tin concentrate and tin slags. |
| Hop 2: "concentrate refined to tantalum oxide, then metal — a few processors, China-led". | Not measured; see the "led by China" row. | **Withdrawn.** |
| Hop 3: "high-purity tantalum powder and wire — the capacitor feedstock". | 8103.20 holds unwrought metal and powder; capacitor-grade powder not separated. | **Qualified.** |
| Hop 4: "tantalum capacitors in phones, cars, aircraft, implants and defence". | Device list not in a source opened. Capacitors have their own code (8532.21): 1,917 million US dollars of world trade in 2024 (BACI). | **Replaced** by the trade in capacitors. |
| Section heading: "The mine is a conflict-mineral chokepoint". | A verdict. | **Replaced.** |
| Panel: "~68% Central Africa"; "The DR Congo and Rwanda together supply roughly 68% of mined tantalum, much of it from artisanal and small-scale mining." | 66% (2024, USGS); artisanal quoted from USGS. | **Corrected** (share) and **Supported** (artisanal). |
| "Because that mining has funded armed groups in the Great Lakes region, tantalum is one of the four '3TG' minerals subject to conflict-mineral due-diligence laws". | Dodd-Frank sense of Congress quoted with its date (2010). No source opened measures current funding of armed groups. "Great Lakes region" not in the texts. | **Qualified** (attributed to the 2010 text). |
| "the same regime that governs the tin in the solder next to it (see the tin chain)". | Both texts cover cassiterite/tin. | **Supported**; link to the tin study kept. |
| Note: "USGS MCS 2026; OECD due-diligence guidance." | MCS 2026 opened. The OECD guidance was not opened; the EU regulation names it as a reference. | **Qualified** (OECD not cited for any figure). |
| Panel "Traceability, not just tonnage": "bag-and-tag traceability schemes (iTSCi and others) certify ore from validated mines." | No document of any traceability scheme opened. | **Not carried forward.** |
| "the metal exists in many countries, but responsible, documented supply is the scarce thing, and it shapes who Western manufacturers can legally buy from." | Neither text prohibits purchases: Dodd-Frank requires disclosure; the EU regulation sets due-diligence obligations for importers. "Scarce" not measured. | **Withdrawn.** |
| Section heading: "Why tantalum, and why it is hard to replace". | See substitutes row. | **Replaced.** |
| "Tantalum capacitors pack a large capacitance into a tiny, stable, reliable package ... smartphones, automotive electronics, hearing aids and pacemakers, avionics and missiles." | Not in any source opened. | **Not carried forward.** |
| "Multilayer ceramic capacitors substitute in some roles, but for high-reliability, high-density uses tantalum holds, so the dependence persists." | USGS lists ceramics, aluminium and niobium as capacitor substitutes at a cost; "the dependence persists" not measured. | **Qualified.** |
| Note: "USGS: capacitors are the leading tantalum use." | USGS yearbook 2022 (Project Blue): 39%, the largest use. | **Supported.** |
| Section heading: "The processing sits downstream". | | **Replaced.** |
| "turning concentrate into high-purity tantalum powder and finished capacitors is concentrated among a few processors (in China and a handful of specialists)". | Not measured; trade shares printed. | **Withdrawn.** |
| "recycling from electronic scrap supplies a meaningful share." | USGS 2026, US only: recycled tantalum "may account for as much as 30% of consumption by domestic primary processors", mostly new scrap from manufacturing. No world figure. | **Qualified** (US figure, labelled). |
| "The mine is a governance chokepoint; the powder is an industrial one." | A verdict. | **Withdrawn.** |
| Trade intro: "BACI carries tantalum ore only inside the shared niobium/tantalum/vanadium ore line (261590), and unwrought tantalum and powder under 810320". | WCO headings checked. | **Supported.** |
| "but it cannot isolate capacitor-grade material or the tantalum inside finished electronics." | Capacitor-grade powder: not isolated. Capacitors: own code 8532.21. US records isolate tantalum ore (2615.90.6060) and powder (8103.20.0030). | **Corrected.** |
| "Read the shares below as the raw and semi-processed forms, not the conflict-mineral origin, which traceability schemes — not customs — track." | Customs records report the declared origin; traceability schemes not opened. | **Qualified.** |
| Method row: Mine, "USGS/BGS mine share + history", "~68% DR Congo + Rwanda — a governance chokepoint". | BGS not opened; USGS series used. | **Replaced.** |
| Method row: Process, "powder/capacitor processing", "concentrated downstream, China-led". | See above. | **Withdrawn.** |
| Method row: Due diligence, "3TG / OECD guidance", "responsible supply is the binding constraint". | Not measured. | **Withdrawn**; legal texts quoted. |
| Method row: Trade, "BACI 261590 ore + 810320 tantalum", "shared ore line; capacitor grade not separable — flagged". | Kept and extended to five codes, by weight and value, six markets, US tariff lines. | **Supported.** |
| Source list: USGS MCS 2026, BGS World Mineral Statistics, OECD guidance, BACI. | BGS and OECD not opened; replaced by the sources listed on the page. | **Replaced.** |
| Related links: tin chain, silicon-chip chain. | | **Supported**; tungsten chain added. |
| Map entry: product "Capacitors". | Largest use (39%, 2022). | **Supported.** |
| Map entry: stage "Mine (3TG)". | Output concentrated in two countries; trade by value and imports by China also concentrated. | **Supported.** |
| Map entry: mechanism "governance". | The legal texts and the measurement problems are both governance matters; nothing contradicts it. | **Supported** (kept). |
| Map entry: physics "~68% from DRC/Rwanda artisanal mining — a conflict-mineral supply, not a unique deposit". | 66% (2024); about half of the Congolese figure is in tin concentrate; "unique deposit" not assessed. | **Corrected.** |
| Map entry: holder "DRC · Rwanda". | Kept; China added as the largest buyer of the ore (51% of 2615.90 imports by value, 2024). | **Qualified.** |
| Map entry: share "~68%". | 66% (2024, USGS). | **Corrected.** |
| Map entry: conf "measured". | Shares depend on edition and source, and the national figures rest on assumed grades. | **Corrected** to "estimate". |
| Value-chains card (not edited here): "~70% of the metal is mined in the DR Congo and Rwanda (a 3TG conflict mineral), while powder processing is China-led." | See rows above. | **Corrected**; new card text proposed in the report. |
| Frozen trade extract boundary texts (`out/tantalum_trade.json`). | Unchanged; the page prints its own coverage text for the two codes. | **Not carried forward** on the page. |

## Findings of this review

- Output: on USGS figures the DR Congo had 51% and Rwanda 15% of world tantalum output in 2024 (66% together), Nigeria 16%;
  2025 estimate 68% together. The first USGS estimate for 2024 was 59%; the Congolese figure was raised by 44% on a
  government report. World Mining Data (Ta2O5) gives 61%, the European Commission 52% for 2016-2020.
- About half of the Congolese figure (630 of 1,260 t in 2024) is tantalum USGS estimates in cassiterite at an assumed 1.8%
  Ta2O5; the coltan and cassiterite tonnages are reported exports. Rwanda's figure rests on National Bank of Rwanda export
  records. Haut-Katanga produced 47% of Congolese coltan in 2024.
- The two countries' reported coltan exports and BACI disagree: in 2024 BACI's Rwandan exports under 2615.90 are 2.2 times
  Rwanda's reported coltan exports and the Congolese 41% of the DR Congo's; BACI records no 2615.90 trade between them in
  any year 2012-2024. No source read explains this.
- Trade: Rwanda 27% and the DR Congo 13% of 2615.90 exports by value (2024); China 51% of imports, 47% of them from Rwanda.
  By weight the code is led by low-value shipments (Australia, South Africa). The United States bought tantalum ore from
  Australia (85% of HTS 2615.90.6060 in 2024, 96% in 2025), none from the two African countries.
- Unwrought tantalum and powder: China 25% of exports by weight, the United States 21% by value. US imports from China fell
  from 62% (2024) to 7% (2025) of the US lines; the record does not show why.
- Capacitors have their own code (8532.21): 1,917 million US dollars of world trade, China 19%. US imports led by Israel,
  Mexico, El Salvador and Czechia.
- US-only figures are kept apart: net import reliance 100%, recycling up to 30% of primary processors' consumption.

## Limits of the trade figures

- 2615.90 mixes niobium, tantalum and vanadium ores; in US imports of 2024 the tantalum line was 30% of the weight and 82%
  of the value. World trade cannot be split.
- Tantalum oxide and potassium fluorotantalate have no unique US codes (USGS yearbook 2022); they travel in baskets.
- BACI and the US Census records differ (US 8103.20 imports 2024: 220 t in BACI, 303 t in the Census lines).
- BACI ends in 2024. The UN Comtrade API refused queries for the two countries' own declarations on 29 November 2026
  (call quota exhausted), so the reporter-by-reporter records were not read.
- The notes inside the frozen value extract (`out/tantalum_trade.json`) are unchanged.

## Not found or not opened

- The DR Congo's Ministry of Mines statistics and the National Bank of Rwanda monthly export reports themselves: used only as
  USGS cites them.
- UN Comtrade reporter records for the DR Congo, Rwanda and China under 2615.90 (API quota exhausted).
- BGS World Mineral Statistics; the OECD due-diligence guidance; any traceability scheme's records (iTSCi or others); the
  SEC's conflict-minerals rule and filings; Project Blue's market reports (subscription, cited by USGS); EU trade at TARIC level.
- A world table of tantalum metal, powder or oxide output or capacity by country.
- Downloaded and not used: USGS annual summaries 2020 to 2023 (earlier editions of the table), the USGS Minerals Yearbook
  2021 tantalum workbook, the 2024 chapter on Burundi, the USGS tantalum statistics page.

## Not done

- No conversion of trade to tantalum content.
- No explanation of the gap between national records and the trade record; no estimate of cross-border flows.
- No estimate of the effect of an interruption; no stocks or substitution model.
- No trade figures for 2025 outside the United States.
- No expert review.


## Rebuild of 16 December 2026

The note of 29 November 2026 read the world record and not Europe's. The rebuild adds Europe's own record and keeps every
section of the earlier note. New evidence, all saved in the study's private source folder and read on 16 December 2026:
Eurostat Comext DS-045409 (update of 16 December 2026) by CN8 line, origin and member state, annual 2019-2025, monthly
to October 2026, 2010-2018 for the ore and slag lines, and the confidential trade of headings 2615 and 8103; PRODCOM
DS-059358 / DS-059367 (update of 15 December 2026); the SCRREEN2 tantalum factsheet (15 December 2023); the JRC RMIS
tantalum profile and the JRC Material System Analysis 2021 (reference year 2016); TARIC ten-digit texts (through the UK
service for Northern Ireland, which carries TARIC); Japan's tariff schedule of 3 December 2026; the USGS Minerals Yearbook
2024 chapter on Spain; the TANIOBIS due-diligence report for 2025 and its raw-material policy; Neo Performance
Materials' annual information form for 2025; KYOCERA AVX's Lanškroun page and sourcing policy; Energy Transition
Minerals' Penouta page and presentation of 15 August 2025; UN Group of Experts reports S/2024/969 and S/2025/446; Council
Implementing Regulation (EU) 2025/509; the US Treasury release of 12 August 2025; two peer-reviewed measurements of
tantalum in capacitors (Materials, 2019 and 2022) and the Oeko-Institut study of 2012 on critical metals in electronics.

### What was added

- A question and a three-sentence answer; a findings list with the class of each finding.
- Three layers per stage (world production, EU imports, documented links) and 24 documented sourcing links
  (`data/sourcing_links.json`, schema of the silicon study): 13 company statements, 4 official statements, 3 official
  studies, 4 inferences from trade.
- EU imports by line, 2019-2025, with mass, value and unit value, and member states; trade hidden for confidentiality
  stated per line.
- The finding that the EU's tantalum concentrate enters under the confidential trade of heading 2615, all declared by
  Germany, read by unit value as a grade signal; its origins by year; the last Congolese (October 2022) and Rwandan (May
  2023) entries; the fall from 911 t (2022) to 294 t (2025).
- The finest customs split, HS6 to CN8, TARIC10, US HTS10, Japan 9-digit and China 10-digit (China as reported by SCRREEN).
- A conversion table from customs mass to tantalum content (Modelled, low / central / high, one input at a time).
- A plant register (TANIOBIS Goslar and Laufenburg, NPM Silmet Sillamäe, KYOCERA AVX Lanškroun, Penouta, Échassières)
  with capacity kept apart from output, and PRODCOM sold production (Estonia's unwrought tantalum, Germany's articles).
- Tantalum inside imported goods (Modelled: capacitors, notebooks) and a list of goods with no sourced factor.
- The record of 2023-2025 (Rubaya, the processors' suspensions, the customs record, Estonia's output), with a chart.
- A cross-check with SCRREEN and RMIS, agreements and differences with reasons.

### Disposition of the claims of 29 November 2026

| Claim of the page of 29 November 2026 | Check on 16 December 2026 | Disposition |
| --- | --- | --- |
| Title and deck (world shares, revision of the Congolese figure, Chinese buying, Australian ore for the United States). | Unchanged sources; the title describes the world record, not Europe's. | **Supported**; kept (title is the owner's decision; a new one is proposed in the report). |
| Opening paragraph of stages and scope. | Extended to name the Europe sections. | **Qualified** (extended). |
| "Finding." paragraph on world output and trade. | Same USGS, BACI and Census inputs; moved under "The world record". | **Supported**. |
| Customs table of five HS codes and what each holds. | Legal texts re-read; the EU's finer lines are now in their own table. | **Supported**. |
| "The European Union's due-diligence regulation uses a subdivision ... EU trade at that level was not read for this note." | Eurostat publishes no trade at ten digits; the EU's ore is read at the level that is published, including the confidential heading. | **Corrected**. |
| USGS shares by year and edition, chart and table; World Mining Data; European Commission 2016-2020. | Unchanged; SCRREEN repeats the Commission's figures. | **Supported**. |
| Composition of the Congolese figure (cassiterite half), Rwanda's composition. | Unchanged. | **Supported**. |
| The two countries' export records against BACI; no trade recorded between them. | Unchanged. | **Supported**. |
| Value reading: Rwanda's niobium-tantalum exports and BACI; exports mainly to China; the 2025 peace agreement. | Unchanged. | **Supported**. |
| Six-market exposure table; "the EU's largest supplier by value was Brazil (64%)" (BACI 2024). | Eurostat's own record agrees: Brazil 70% of the value of the confidential trade of heading 2615 in 2025, 65% in 2024. | **Supported**; Eurostat figure added. |
| Unwrought tantalum and powder exported by several countries; unit values; importers. | Unchanged (BACI 2024). EU imports from Eurostat added. | **Supported**. |
| US tariff lines: US imports of metal from China 62% (2024), 7% (2025). | Unchanged. | **Supported**. |
| Capacitors: world end-use shares (USGS citing a market-research company), world trade, US imports by line. | Unchanged; the EU end-use split (RMIS, 2016) is set beside it in the cross-check. | **Supported**. |
| Conflict-minerals texts (Dodd-Frank section 1502; Regulation (EU) 2017/821 and its annex). | Unchanged; a note on the renumbering of tantalates (2841 90 85 to 2841 90 70 from 2026) and on the filings not read was added. | **Supported**; **Qualified** (renumbering). |
| "The European Commission's 2023 study puts the EU's import reliance for tantalum at 99%". | SCRREEN 2023: 99% (extraction stage, 2016-2020). | **Supported**. |
| Figures for the United States only. | Unchanged. | **Supported**. |
| Trade appendix by value. | Unchanged (frozen extract). | **Supported**. |
| "What is not measured". | Rewritten: several gaps are now measured (EU imports, content estimates, EU plants); new limits stated (confidential heading without a split, chemical codes, smelter lists not read). | **Replaced**. |
| Revision note of 29 November 2026. | Kept as a dated record. | **Supported**. |
| Chokepoint block (product, stage, mechanism "governance", physics, holder, share). | World figures unchanged; the Europe record does not contradict the mechanism (governance: the suspensions are due-diligence decisions). | **Supported**; unchanged. |

### Findings of the rebuild

- Tantalum concentrate enters the EU under the confidential trade of heading 2615, all declared by Germany: 911 t at
  concentrate unit values in 2022, 294 t in 2025 (official statistic; the unit-value reading is an assumption).
- The DR Congo and Rwanda: 63% of that tonnage in 2022, none in 2024 and 2025; last entries October 2022 and May 2023
  (official statistic). TANIOBIS states that its last deliveries from both were exported before 31 December 2023 (company
  statement).
- Estonia, the only member state reporting sold production of unwrought tantalum, 46.1 t (2022) to 12.8 t (2025) (official
  statistic); its owner halted ore processing on 15 December 2023 (company statement).
- EU imports of unwrought tantalum and powder: 245.5 t (2022) to 32.9 t (2025); Japan 44% and China 24% of the value; Czechia
  65% of the mass (official statistic).
- Modelled: 73 to 140 t of tantalum in imported tantalum capacitors and 78 to 137 t in imported notebooks in 2025, against
  122 to 158 t in imported ore, metal and articles.
- SCRREEN's "EU suppliers" of tantalum are its world producer shares (identical figures).

### Not found or not opened (16 December 2026)

- US Form SD filings and conflict-minerals reports (sec.gov refused automated requests; a company's own copy was not
  served either); the Responsible Minerals Initiative's smelter lists (behind terms to accept); the measured tantalum
  content of smartphones (the thesis repository refused automated requests); KEMET's Évora page; Plansee's tantalum page.
  Listed for opening by hand.
- China's ten-digit schedule (only SCRREEN's report of the ore split used).
- Germany's tantalum chemicals and powders in PRODCOM (not resolved among chemical codes).
- No EU or US trade-remedy case on tantalum products was found.

### Not done

- No balance of EU tantalum flows for a recent year; the content figures are for imports only.
- No tantalum content for scrap, smartphones, turbine parts, nickel alloys or carbide tools.
- No explanation of what replaced the Congolese and Rwandan ore at the German refiner beyond the customs origins.

### Second reading, 16 December 2026

Each item flagged in a second, errors-only reading of the page text was checked against the data files, the saved sources
and the builder.

1. Title ("China bought most of what they shipped", "the United States bought its tantalum ore from Australia"): kept. The
   title is fixed; each claim holds on the page's data (BACI 2024: 79% of Rwanda's and 94% of the DR Congo's tonnage under
   2615.90 went to China; US tariff line for tantalum ore: Australia 85%, Mozambique 15% by weight, both stated in the body).
2. "What replaced the Congolese and Rwandan ore at the German refiner beyond Brazil and Ethiopia": partly right. Rewritten:
   Germany's 2025 ore at concentrate unit values came from Brazil (203 t) and Ethiopia (85 t); customs name the declaring
   member state, not the plant, so neither the receiving plant nor a replacement is shown.
3. "Bought 47% of them from Rwanda": right; rewritten as shares of China's own imports under the code (Japan's likewise).
4. "The customs record follows the same dates": partly right. Now "is consistent with those dates", with the last entries
   (October 2022, May 2023) stated to come before the end of 2023, and Estonia's series named as unwrought tantalum and powder.
5. "The ranges overlap only at their ends": partly right. The claim holds when both goods take the low or high capacitor
   share together (151 to 277 t against 122 to 158 t); the page now states the combined range, the central 239 t and the
   overlap (151 to 158 t). Builder check and test added.
6. "Tantalum concentrate appears under ... 1,611 tonnes": right. The 1,611 t is now stated as the whole confidential total,
   which also holds other ores; at concentrate unit values 288 t were in it and 6 t in the published line (test added).
7. "The record bears that out in size": right that no denominator was given. Replaced with the comparison the data allow:
   73 to 140 t of tantalum in imported capacitors against 21.3 t of unwrought tantalum and powder received by Czechia from
   all origins in 2025 (no other member state above 25% of extra-EU imports); EU use in capacitor making is not published.
   The cross-check row is changed to match. Builder check and test added.
8. "Assumed grades for the two largest producers": right (Nigeria was second in 2024). Now "the DR Congo and Rwanda, the first
   and third producers in 2024".
9. "Both rules make firms report": right. The US conditions (product necessity, origin in the DR Congo or an adjoining
   country) and the EU's listed goods are now stated.
10. Definition of a link: right. Rewritten to cover unnamed parties and links read from customs data; the definition in
    data/sourcing_links.json changed to match.
11. "3 record a buyer stopping an origin": right. Two rows are TANIOBIS's one suspension (2025 report, 2026 policy); NPM
    Silmet's row is now relation "ore processing stopped". The sentence gives 2 + 1 + 7, each described (test added).
12. "The ten-digit lines of the EU tariff are not published": right. Now: the TARIC lines exist, no trade is published at
    that level, and 288 of 294 t of concentrate-priced ore came in the confidential trade.
13. Cross-check "Capacitor making: Agree": partly right. Now agrees on the plant and its place (KYOCERA AVX, Lanškroun;
    Czechia 65% of the mass, no other member state above 25%) and says the customs record cannot count makers.
14. "Each stage has a world heading of six digits": right; now "one or more six-digit subheadings".
15. "Where the stage is made, what the EU's customs record": right; the layer definitions are rewritten in the text and in
    the table caption.

Added the same day: a non-governmental investigation (Global Witness, published 10 June 2026, updated 28 October 2026, read
on globalwitness.org). It lists the TANIOBIS plant in Thailand among eight smelters that processed most of Rwanda's coltan
exports from 2023 to September 2025, writes that it imported Rwandan coltan "until the end of 2023", does not place it
among the four smelters it links to coltan from Rubaya, and prints TANIOBIS's reply (stopped at the end of 2023). It writes
that KYOCERA AVX is "likely" the main receiver of China's tantalum exports to El Salvador; it prints no reply from that
company, whose own sourcing policy is cited instead. Two links added, class "NGO investigation", each with the company's
stated position; El Salvador's share of EU tantalum-capacitor imports (16% of value, 29% of mass, 2025) is set beside it.
Links: 24 -> 26 (20 for plants in the EU, unchanged).

## Revision of 31 December 2026: a lower case for ore

The note of 16 December converted the ore at concentrate unit values to tantalum at three grades, 20%, 27% and 35% Ta2O5,
that is, at the grade of a concentrate as it leaves the mine. This revision asks whether
the grade on arrival can be lower. The public record says that it can: concentrate is blended with low-grade or barren
material to bring its natural radioactivity under the transport exemption of 10 Bq/g. This revision adds a fourth, lower
case and tests it against the customs values. The three grades and every figure built on them are kept.

### Sources opened on 31 December 2026 (each on its publisher's own file)

| Source | What it gives | Use |
| --- | --- | --- |
| IAEA, Regulations for the Safe Transport of Radioactive Material, SSR-6 (Rev. 1), 2018, paragraph 107(f) and Table 2 | Natural material and ores are outside the regulations up to 10 times the table values; natural uranium and natural thorium 1 Bq/g each | The exemption of 10 Bq/g; quoted |
| The same, SSR-6 (Rev. 2), 2025 edition, paragraph 107(f) and Appendix | Same factor of ten, reworded for naturally occurring radioactive material | Stated as kept |
| T.I.C., Transporting NORM, guide of December 2016, and web page of 11 March 2025 | The 10 Bq/g level in the association's words; conversion factors 104 Bq/g for 1% U3O8 and 35.6 Bq/g for 1% ThO2 | Quoted; factors used |
| SENES Consultants for the T.I.C., Radiological Risk Assessment of the Transport of Tantalum Raw Materials, April 2007, Table 3.3 and Table B.5 | 45 tantalite shipments with assays: activity 5.3 to 68.3 Bq/g, mean 17.7, 78% above 10 Bq/g; grade of each shipment | Figures quoted; grade and activity-per-grade statistics computed (table not reproduced) |
| T.I.C. Bulletin No. 185, April 2021, pages 8 and 13 | The association's statement that almost every consignor blends below 10 Bq/g, with low grades or with sand or gravel; most raw materials at 5 to 50 Bq/g | Quoted: the public basis for the lower case |
| T.I.C., Typical market specifications, page of 10 March 2025 | Traded tantalite generally 30% Ta2O5 minimum, 20% of interest; payable value on Ta2O5 content alone | Quoted: basis of the value test |
| United States Patent 6,641,641 B2 (Mitsui Mining & Smelting), 4 November 2003, column 9 | Other minerals added to ore or concentrate to meet the importing country's legal standard for radioactive substances | Quoted |
| USGS Mineral Commodity Summaries 2026 and 2024, tantalum | Annual average price of tantalite, 2019 to 2025; US trade in tantalum ores and concentrates converted at 32% Ta2O5 | Value test |
| European Central Bank, reference rate of the US dollar, annual average | 2019 to 2025 | Value test |
| Pilbara Minerals, ASX announcement of 20 December 2017 | A supply contract for primary concentrates of 4% to 5% Ta2O5 | One sentence: grades below the unit-value line exist |

### What changed, before and after

| Statement | 16 December 2026 | 31 December 2026 |
| --- | --- | --- |
| Grades applied to ore | 20% / 27% / 35% Ta2O5 | The same three, and a lower case of 10% on a row of its own |
| Tantalum in the ore of 2025 (294 t of concentrate) | 48 / 65 / 84 t | 48 / 65 / 84 t; lower case 24 t |
| Tantalum in ore, metal and articles, 2025 | 122 to 158 t, central 139 t | 122 to 158 t, central 139 t; lower case 98 t |
| Tantalum in imported capacitors, 2025 | 73 to 140 t, central 121 t | Unchanged |
| Capacitors and notebooks against ore, metal and articles, central | 239 t against 139 t | Unchanged |
| Overlap of the two ranges | Only between 151 and 158 t | Unchanged; the lower case (98 t) is below it |
| Unit-value line for concentrate | 15 euros a kilogram | Unchanged, and tested: at 8 euros it would add 5 t in 2025, 8 t in 2024, under a tonne a year in 2020 to 2023 |
| Tonnage of ore, origin shares, dates | 294 t in 2025, 911 t in 2022; DR Congo and Rwanda 63% in 2022, none after May 2023 | Unchanged |
| Byline | 16 December 2026 | revised 31 December 2026 |

### Findings of the revision

1. The lower case is an assumption with stated reasons, not a measurement. No document read gives the grade of a blended
   shipment, names a consignor that blends or says how much of the EU's ore is blended.
2. On the assays of the 2007 study, a concentrate of 27% at the median activity for its grade would reach 10 Bq/g when
   blended to 20%; at the activity that nine shipments in ten stayed under, to 11%; at the highest sampled, to 6%. Three
   of the 45 sampled shipments were at 9% or 10%.
3. The customs values do not favour the lower case as an average. At the USGS price the 2025 imports were worth what a
   concentrate of 31% would be (Brazil 37%, Ethiopia 18%), and 21% to 37% in each year from 2019; at 10% the importer
   would have paid 3.1 times the USGS price for the tantalum contained.
4. The unit-value line of 15 euros a kilogram stands at a grade of 9% at the 2025 price (10% to 11% in 2019 to 2021).
   Between 8 and 15 euros the record holds 5 t in 2025.
5. Found while testing the line, and stated on the page: classifying each origin's year as a whole leaves 80 t from
   Australia in 2019 outside the count (four months at 35 euros a kilogram or more inside a yearly average of 8.8), and
   counts 6 t in the published line in 2025 of which one monthly entry of 4.7 t from China is at 6.8 euros a kilogram.
   The counting rule is not changed in this revision.

### Not found or not opened (31 December 2026)

- No statement by a company that ships to the EU that it blends, and no grade of a blended shipment.
- The road and sea rules that carry the IAEA level into law (ADR, the IMDG Code) were not opened; the association's guide
  states that the IAEA regulations are their basis.
- A price reporter's specification for traded tantalite (grade and limit on uranium and thorium oxides) could not be opened
  at its publisher's address and is not used.
- IAEA and EU texts on deliberate dilution concern the release of material from regulatory control, not the transport
  exemption; they are not cited on the page.

### Not done

- The counting rule for 2019 and for the published line (finding 5) is left as it was.
- The research-study line on this chain that compares goods with direct imports uses the earlier low end for ore; it
  belongs to another study and is not changed here.
