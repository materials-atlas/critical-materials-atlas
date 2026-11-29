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
