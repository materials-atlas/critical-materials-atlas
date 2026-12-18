# Vanadium: claim and source audit

Evidence review dated 28 November 2026. The previous public page was an undated overview rendered by a script
(`record_vanadium.py`) into `out/vanadium_chain.json` and drawn by the shared chain renderer. Its text, evidence file
and builder are in version history (the last commit before this review). The dated source library (`library.md`,
`library.html`) stays at its own address, unchanged.

Every source below was opened and read on 26 or 28 November 2026 and saved outside the repository. The transcribed
tables and quotations are in `evidence_inputs.json`. Trade by weight comes from `out/vanadium_exposure.json`, written by
`extract_exposure.py` from the local BACI extract. The builder refuses to publish if the yearbook or 2024 country rows
do not add to the published world totals within 1%, or if a sentence on the page no longer matches the numbers.

| Previous claim or framing | Source and verification | Disposition |
| --- | --- | --- |
| Headline: "A pinch of vanadium strengthens steel — and it might store the grid". Title tag: "Stronger steel, and maybe the grid battery". Eyebrow: "Product-chain pilot · stronger steel, and maybe the grid battery". | A teaser, not a finding. The measured findings are the gap between China's production share and its export share, and the different suppliers of each importing market. | **Replaced** by a heading that states them. |
| Deck: "About nine-tenths of vanadium goes into steel". Stat: "~90% of vanadium micro-alloys steel — rebar, pipeline and tool strength". Method table: "~90% steel today". Panel: "The overwhelming use of vanadium is micro-alloying steel". | USGS 2026: "Metallurgical use, primarily as an alloying agent for iron and steel, accounted for more than 90% of domestic reported vanadium consumption in 2025." That is a US figure, and "metallurgical" is wider than microalloying. No world figure was found (the steel alloying metals note reports the same). | **Corrected.** The page gives the US figure as a US figure and says no world figure was found. |
| Deck: "a tiny addition makes rebar and tools far stronger — an invisible ingredient behind earthquake-resistant construction". | USGS Minerals Yearbook 2022: "Vanadium’s main use was as a hardening agent in steel because vanadium is critical for imparting toughness and wear resistance." No source on earthquake-resistant construction was opened. The steel alloying metals note gives grade contents (H13 tool steel 0.80 to 1.20% V; A572 type 2 0.01 to 0.15%). | **Not carried forward.** The page describes uses without the earthquake claim and links to the steel note for grade contents. |
| Deck and stat: flow batteries "offer long-duration grid storage that does not degrade"; panel: "lasts decades and barely degrades". | USGS 2026 credits "operational safety, long cycle life, and suitability for medium- to long-duration use" and adds: "However, high capital costs and limited availability of high-purity vanadium feedstock remained key challenges." No source measuring degradation or service life was opened. | **Qualified.** The page quotes the USGS challenges sentence and makes no claim about degradation. |
| Deck: "China now mines most of it, often as a by-product of its own steel industry." Stat: "by-product · mostly recovered from vanadium-bearing iron ore and steel slag". Hop 1: "vanadium-bearing magnetite iron ore and steel slag — mostly a by-product". | USGS 2026: 84,000 of 118,000 t in 2024 (71%); "most of its production originating as a coproduct from vanadiferous titanomagnetite ores processed during steelmaking". Vanitec (industry association): slag about 59% of world supply, primary mines 26%, secondary 15%. | **Supported**, with the term USGS uses (coproduct) and the industry split. |
| Byline: "magnetite / steel slag ≠ ferro-vanadium (steel) or vanadium electrolyte (flow battery) ≠ rebar or grid storage". | Not a claim. | **Replaced** by the dated evidence-review byline. |
| Callout: "Historically South Africa led". History note: "South Africa led in 2000 (~55%)". | No source for 2000 was opened. USGS Minerals Yearbook 2019 gives China 48,700 t and South Africa 17,788 t for 2015. | **Not carried forward.** The page starts its series in 2019. |
| Callout and stats: "today China mines ~75% (up from ~37% in 2000)"; "37 → 75%"; panel "having risen to ~75%"; method "China ~75%"; map share "~75%". | USGS 2026: 71% in 2024; 82,000 of a rounded 110,000 t in 2025 (75%), an estimate whose country rows add to 113,300 t (72% on that sum). USGS yearbook 2023: 65% in 2019, 67% in 2023. The old page's own chart, from `out/mined_years.json`, showed 64% for 2024, and its meta description said "~64%". No source for 37% in 2000 was opened. | **Corrected.** 71% (2024) is used throughout; 75% is given as the 2025 estimate with the rounding caveat. The 2000 figure is not carried forward. |
| Callout and panel: South Africa's share "fell to ~13%". History series: South Africa 13% in 2020 to 2024. | USGS 2026: 8,050 of 118,000 t in 2024 (7%), 5,000 of 110,000 t in 2025 (5%). Yearbook 2023: 9% in 2019, 8% in 2023. | **Corrected.** |
| Panel: South African output fell "amid power and cost pressures". | No source on power supply was opened. Bushveld Minerals announced on 25 October 2024: "Due to liquidity issues, the Company now finds itself in a position whereby it is unable to continue operating at current production levels". Its Vametco plant entered business rescue on 15 November 2024 and was on care and maintenance in July 2026 (business rescue practitioners' update). | **Replaced** by the dated company events, with the statement that the sources do not show how much of the fall in the USGS estimate they account for. |
| History note and panel: "Russia third", "Russia is a distant third". History series: Russia 0% in 2000. | USGS 2026: Russia 21,000 t in 2024 (18%), second after China. Yearbook 2023: 20% in 2019. The 0% for 2000 is a gap in the atlas's own store, not a measurement. | **Corrected.** Russia is second. |
| History title: "The map flipped to China, 2000 → 2024"; chart of China, South Africa and Russia shares from the atlas store. | The store series is gross weight from mixed sources and contradicted the page's text (64% against 75%). | **Replaced** by a USGS table for 2019, 2023, 2024 and 2025 with each edition named and a note that editions are not one series. |
| "As with several battery-adjacent metals, the concentration built up in China — here tied to its dominance in steel itself." Panel: "That coupling is why China — the world's steel superpower — became the dominant vanadium producer: its vanadium supply rides on its steel output." Map physics: "rides on China's steel". | Causal claims with no evidence. China's coproduct vanadium comes from titanomagnetite smelted at particular works (Vanitec; USGS), not from steel output in general. USGS 2026 does say vanadium "is largely dependent on the market characteristics of the steel industry, particularly the Chinese steel sector". | **Withdrawn.** The page quotes USGS and says supply from slag depends on the works that smelt this ore. |
| Callout: flow batteries are "a technology China is also building out". | Vanitec factsheet: China 92% of the vanadium used in flow batteries in 2023. National Energy Administration: 1.235 GW / 5.141 GWh of flow batteries of all chemistries at the end of 2025, 0.9% of China's new-type storage. | **Supported**, with both figures. |
| Hop 2: "vanadium pentoxide → ferro-vanadium (steel) or high-purity electrolyte (batteries)". | Vanitec, Making vanadium: oxides are used to make ferrovanadium and aluminium-vanadium master alloy; high-purity oxide for chemicals. | **Supported**, with the master alloy and chemicals added. |
| Hop 3a and panel: "a small dose greatly raises strength (rebar, pipe, tools)"; "adding a fraction of a percent sharply raises strength and toughness". | USGS yearbook 2022 quoted above; grade contents in the steel alloying metals note. | **Supported** in substance; the page leaves grade detail to the steel note. |
| Panel: "high-strength rebar ..., pipelines and tool steels depend on it"; "the function is hard to replace — a small, essential input". | USGS 2026: manganese, molybdenum, niobium, titanium and tungsten "are to some degree interchangeable with vanadium as alloying elements in steel"; "Currently, no acceptable substitute for vanadium is available for use in aerospace titanium alloys." | **Qualified.** Replaceable to a degree in steel; no substitute in aerospace titanium alloys. |
| Panel: "The quantities are tiny and the metal is cheap per tonne of steel". | No source on cost per tonne of steel was opened. | **Not carried forward.** |
| Panel: "Vanadium is reasonably abundant in the crust and recoverable from several sources (magnetite, slag, spent catalysts, even some crude oils), so it is not geologically scarce." | USGS 2026: world resources exceed 63 million tons; vanadium occurs in titaniferous magnetite, phosphate rock, uraniferous sandstone, bauxite, coal, crude oil, oil shale and tar sands; resources "are not fully indicative of available supplies" because it is recovered as a byproduct or coproduct. | **Supported**, with the USGS caveat. |
| Panel: "The risk is processing concentration and by-product coupling — the familiar pattern where the mine map understates where the real control sits." Flag: "abundant, but processing-concentrated". | Trade by weight 2024: ferrovanadium exports are less concentrated than production (Austria 21%, China 20%, Czechia 15%); oxide exports led by Russia (29%). SCRREEN2 (EU-funded): China 62% of both extraction and processing, 2016 to 2020. No measure of "control" exists. | **Withdrawn.** Processing as seen in trade is not more concentrated than production. |
| Panel: "It is still small versus lithium-ion". | National Energy Administration: flow batteries 0.9% of China's new-type storage capacity at the end of 2025, lithium-ion 96.1%. Vanitec: energy storage 4.3% of world vanadium consumption in 2022; flow batteries 6.8% in 2023. | **Supported**, with figures. |
| Panel: "if long-duration storage scales, a humble steel additive becomes an energy metal". Section heading "The second act: storing the grid". | A forecast with no source. | **Not carried forward.** The page reports one industry projection and labels it a projection. |
| Panel note: "IEA grid-storage analyses; marked as an emerging use." Source list: IEA grid-scale storage page; BGS World Mineral Statistics. | Neither page was opened in this review. The IEA's 2024 batteries report, which was opened, calls vanadium flow batteries "already relatively mature" but gives no vanadium tonnage. | **Not carried forward.** Both sources are dropped from the page. |
| Trade intro: "vanadium ore sits in the shared niobium/tantalum/vanadium line and is not separable". | WCO HS 2017 Chapter 26: subheading 2615.90 covers niobium, tantalum and vanadium ores. BACI 2024: 119,459 t under 261590, led by Australia and South Africa. | **Supported.** |
| Trade intro: "Read the shares below as the traded alloy and oxide — where China's processing role shows". Value-extract boundary for 720292: "China's processing dominance shows here". | BACI 2024 by weight: China second in ferrovanadium (20%) behind Austria (21%), third in oxides (16%) behind Russia (29%) and Brazil (18%). USGS OFR 2026-1018: China 15% of world exports by value of vanadium pentoxide and ferrovanadium, average 2020 to 2023. | **Corrected.** The page gives the exporters and the gap between production and export shares. The frozen value extract keeps its old note; the page shows new coverage text. |
| Value-extract boundary for 282530: "Vanadium pentoxide — feeds both ferro-vanadium and flow-battery electrolyte; grade not distinguished." | Vanitec, Making vanadium. | **Supported**; reworded on the page. |
| Map entry: product "Steel + storage", stage "Recovery", mechanism "byproduct", secondary "capability", physics "Recovered from vanadium-bearing iron ore + steel slag — rides on China's steel", holder "China", share "~75%", conf "measured". | As above. | **Restated.** Mechanism, secondary mechanism and stage kept. Physics, holder and share rewritten from the reviewed figures (71% of 2024 output, 75% estimated for 2025, 20% of ferrovanadium trade by weight). Marked "estimate". |
| Related links: steel-alloys, grid and battery chains. | Not claims. | Kept in the footer. |

## Findings of this review

- China produced 71% of mine and slag output in 2024 (USGS) but exported, on a modelled basis, 8% to 11% of that output
  as ferrovanadium and oxide. USGS reads the gap between its production and export shares as output used at home.
- Each importer depends on different countries. Russia supplied 47% of the EU's imported oxide and 99% of China's; China
  supplied 72% of South Korea's ferrovanadium and 59% of Japan's; the United States bought from Canada and Czechia.
- Two of the three leading ferrovanadium exporters mine no vanadium. Czechia's converter, owned by EVRAZ until February
  2024, ran on Russian oxide according to USGS; 78% of Czechia's recorded oxide imports in 2024 came from Russia. The EU
  bans Russian ferro-alloys but its annex excepts vanadium oxides, and the trade record matches that.
- The US official import shares for ferrovanadium leave out Czech tonnage, which the Census Bureau suppresses; in the
  BACI record Czechia supplied 36% of US ferrovanadium imports in 2024.
- The previous page mixed a US use share with world figures, gave three different China shares (64%, 75% and 37 to 75%),
  put Russia third and said processing is more concentrated than mining. Each is corrected or withdrawn above.
- USGS revises: China's 2024 output went from 70,000 to 84,000 t between editions. The 2025 country estimates add to
  113,300 t against a rounded world total of 110,000 t. The industry association's totals are 11,000 to 13,000 t higher.

## Limits of the trade figures

- World trade counts re-exports twice. The Netherlands exported 2,074 t of ferrovanadium and 2,167 t of oxide in 2024;
  Turkey exported 1,460 t of oxide and imported 1,656 t from Russia. Neither is a USGS-listed producer.
- BACI 2019 shows New Zealand with 13,122 t under the ferrovanadium code at USD 1,453 per tonne, 89% to Switzerland,
  against USD 26,284 for the code. New Zealand Steel says it exports vanadium-rich slag. The page treats this as slag
  recorded under the alloy code and makes no 2019 comparison of exporter shares. The extract is left as published.
- BACI 2022 shows South Africa with 89,543 t of vanadium oxides at USD 1,098 per tonne, most of it to Mozambique.
  World oxide trade that year (122,723 t) is not used.
- Some oxide flows have low unit values (South Korea USD 3,791 per tonne in 2024), which suggests lower grades or
  other material under the code.
- A market that is, or contains, the leading exporter is marked "own exporter": the EU for ferrovanadium (Austria).
  China is marked for the China column.
- US Census suppresses the tonnage of Czech ferrovanadium imports (USGS yearbook 2023, value USD 16.1 million); BACI,
  which reconciles importer and exporter reports, shows the tonnage. The two records are both given.
- Ores (261590), slag and residues (262099) and unwrought metal (811292) carry vanadium together with other metals and
  are not used for shares.

## Modelled figure

- China's exports in contained vanadium: ferrovanadium tonnage at 45% and 80% (the grades in the USGS yearbook), oxide
  tonnage at 56% (pure vanadium pentoxide, the USGS conversion factor), against USGS 2024 mine output for China. It
  leaves out vanadium nitride, other forms and steel. It is a division of assumed contents, not a measured flow, and
  says nothing about what would happen in an interruption.

## Not found or not opened

- A world split of vanadium use by sector from an official source. The industry association publishes only totals and
  the energy-storage share on its public pages.
- The identity of the Canadian ferrovanadium producer that supplies the United States.
- Vanitec's statement of whether its production totals include secondary production.
- The URL of the business rescue practitioners' update of 31 July 2026: the saved PDF came from the practitioners'
  index page, which is the address cited.
- The IEA grid-storage page and BGS World Mineral Statistics cited by the old page were not opened.
- China's 2026 export tariff schedule (opened) lists export duties on several ferroalloys and on niobium, tantalum and
  vanadium ores but none on ferrovanadium or vanadium oxides; the announcement's own address was not recovered, so it
  is not cited on the page.
- US tariff treatment of Russian vanadium (column 2 and heading 9903.90.09 in the 2026 HTS, opened) is not on the page,
  because the trade record shows no US imports from Russia in 2024 to explain.

## Not done

- No estimate of stocks, substitution speed or the effect of an interruption.
- No restatement of all vanadium trade in contained metal; the steel alloying metals note does this for ferrovanadium.
- The charts and tables use 2024 trade; 2025 trade is not yet in the BACI release.

## Rebuild of 16 December 2026

What was added, and from which evidence (every figure from a file saved outside the repository and re-read):

- **The question and its answer** open the page; a findings list gives each finding with its class.
- **The EU's own record**: Eurostat Comext DS-045409 (update of 16 December 2026), EU-27 imports and exports by CN8
  line, origin and member state, 2019 to 2025, and monthly to October 2026; PRODCOM sold production of ferro-vanadium
  and vanadium oxides. Ferrovanadium figures equal those of the steel alloying metals note (same CN line and update;
  checked by a test).
- **What the lines hold**: legal text of every line from HS6 to CN8, TARIC, US HTS10, Japan's nine-digit lines and
  China's ten-digit codes (`data/code_resolution.json`).
- **Weight is not content**: one table of conversion steps with source and class; grade-mix scenarios for ferrovanadium
  and oxide, a unit-value grade signal by origin; vanadium content of EU imports (Modelled, ranges).
- **Three layers**: world production, EU imports and documented sourcing links side by side for slag, oxide and
  ferrovanadium (`three_layers` in `out/vanadium_chain.json`; 37 links in `data/sourcing_links.json`).
- **Plant register** with output kept apart from capacity (`data/plants.csv`, `data/company_records.json`).
- **The record of 2023**: Czechia's monthly imports of Russian oxide (none from May to August 2023), the company's own
  explanation, its output, the EU's ferrovanadium balance, the sanctions texts (`data/legal_events.csv`).
- **Vanadium inside imported goods** (Modelled, one-at-a-time ranges) and the goods without a sourced factor.
- **Cross-check with the EU reference sources** (SCRREEN2 factsheet update 2, JRC RMIS, the 2023 criticality study).

Disposition of every claim of the page of 28 November 2026 that changed:

| Claim of 28 November 2026 | Evidence | Disposition |
| --- | --- | --- |
| Deck and finding: "Russia supplied 47% of the vanadium oxide the EU imported" (BACI 2024). | Eurostat, EU importers' declarations: 67% by mass in 2024, 70% in 2025. BACI reconciles exporter and importer declarations and adds Brazilian and Turkish tonnage that EU importers did not record under those origins; the Russian tonnage is the same in both. | **Corrected.** The deck and findings use Eurostat 2025; the BACI figure is kept in a note with the reason for the difference. |
| "The EU bought its 4,916 tonnes of ferrovanadium from outside the Union mainly from South Africa (41%), South Korea (37%) and China (20%)" (BACI 2024). | Eurostat: 4,416 t in 2024; 4,262 t in 2025, South Africa 42%, South Korea 38%, China 18%. | **Replaced** by Eurostat. |
| "For the oxide it depended on Russia, which supplied 47% of 14,772 tonnes, and on Brazil (29%)." | Eurostat 2024: 10,395 t, Russia 67%, Brazil 18%. | **Replaced** by Eurostat. |
| "An EU-funded factsheet gives a similar picture for 2016 to 2020, with Russia at 44% of EU sourcing of processed vanadium." | SCRREEN2 update 2, Tables 2 and 5: the 44% pools oxide, ferrovanadium and metal over five years. | **Qualified**: in the cross-check table with its scope. |
| "The pattern matches the EU's sanctions on Russia." | No source links the trade pattern to the sanctions. | **Withdrawn**; the page gives the legal texts and the record side by side. |
| "In 2024 the EU recorded 3 tonnes of ferrovanadium and 6,949 tonnes of vanadium oxide from Russia." | BACI figures. Eurostat: oxide 6,949 t (the same); ferrovanadium from Russia under 1% of imports in every year. | **Corrected** to Eurostat. |
| Czech Vanadium "does not name its suppliers". | Its 2024 report on relations names JSC EVRAZ Vanady Tula and a framework purchase contract for vanadium pentoxide until 22 February 2024, and the accounts record CZK 111,415 thousand of purchases from it in 1 January to 22 February 2024; no supplier is named after the sale. | **Corrected.** |
| "In 2024 Czechia recorded 8,962 tonnes of oxide imports, 6,949 of them (78%) from Russia" (BACI). | Eurostat: Czechia's oxide imports from outside the EU were 6,949 t, all from Russia; BACI adds Turkish and intra-EU tonnage. | **Replaced** by Eurostat. |
| "In 2023 its oxide imports from Russia fell to 3,870 tonnes from 8,252 ... The record does not show why." | Eurostat: the same tonnage, none from May to August 2023. The company's 2023 report gives a several-month stoppage linked to its renaming and the renewed approval of imports of its main raw material from Russia. | **Qualified**: the company's stated reason is quoted as its statement. |
| Chart: Czechia's Russian oxide imports and ferrovanadium exports (BACI). | Eurostat imports and the company's output answer whether output followed feed. | **Replaced** by two charts (monthly imports; imports against output). |
| New Zealand Steel quotation ("vanadium-rich slag is recovered for export ...") in two places. | The page could be read only in a web-archive copy; the live site answers automated requests with a near-empty page. | **Withdrawn**; the 2019 anomaly stands on the unit value alone. Listed to open by hand. |
| "Vanadium ores share a code with niobium and tantalum ores, and vanadium-bearing slag, ash and residues share codes with other metals, so neither can be followed by itself." | CN 2619 00 95 (from 1 January 2023): "Waste from the manufacture of iron or steel suitable for the extraction of vanadium"; TARIC 2615 90 00 90 leaves vanadium ores as the remainder of the ores line. | **Corrected**: slag can be followed since 2023; ores and residues cannot in Eurostat's CN8 data. |
| "No world figure for the share used in steel was found." | SCRREEN2 (global uses 2020, from a 2021 paper) and the JRC give world splits. | **Corrected**: both are cited with their scope. |
| "The suppliers of the Czech and Austrian converters are inferred from trade records and a USGS description, not from the companies." | The Czech filing names its supplier to February 2024; the Commission's 2007 decision records Treibacher's toll agreement with Highveld. | **Corrected.** |
| Section "Two converters that mine no vanadium". | Replaced by the plant register; the BACI routes (Austria's oxide via the Netherlands; Türkiye) move to the trade appendix. | **Replaced.** |
| Byline date 28 November 2026. | | **Replaced** by "revised 16 December 2026"; the revision note of 28 November 2026 is kept. |

Everything else on the page of 28 November 2026 is **Supported** and kept: production table and revisions, coproduct
section, China's home use and the Modelled export content, six markets, the US records, uses, trade appendix,
anomalies (without the withdrawn quotation).

Not found or not opened on 16 December 2026: Treibacher's own output and the origin of its slag since 2022; the Czech
plant's supplier after 22 February 2024; a sourced vanadium content for the steel the EU imports; the share of
Ti-6Al-4V in EU titanium imports; vanadium in catalysts; a binding classification of vanadium electrolyte; the
official ten-digit schedule of China (a third-party compilation was used); US International Trade Commission reports
(refused site); Treibacher's public comment to the US Section 232 investigation (regulations.gov needs scripts).

### Second reading, 16 December 2026

Each point raised on the page text, checked against the data files, saved sources and builder:

1. Modelled table, Russia's lowest share: **Corrected.** The low case left Russian vanadium slag out of Russia's share (the builder took the smaller of two formulas). Every Russian tonne now counts for Russia at its lowest content. 2024 low end 33% -> 45% (2024 range 33%-59% -> 45%-59%); 2019, 2023 and 2025 unchanged (no Russian slag in those years). The new sentence gives the 12,593 t of Russian slag in 2024 and its 1,130 to 1,890 t of vanadium. Test added.
2. "of the vanadium in all EU imports of vanadium products": **Corrected.** The denominator is the four converted lines (oxide, ferrovanadium, vanadium slag, metal). Vanadates, carbides and nitrides are basket lines and are not converted. The answer, the finding and the paragraph now say so.
3. Deck, China's 99%: **Corrected.** That is a BACI 2024 figure, now dated and stated by weight. The EU 70% is stated by mass.
4. Austrian slag "the customs record agrees": **Partly corrected.** CN 2619 00 90 (to 2022) is a basket of slag and other waste from iron and steel making. It is consistent with the USGS statement but cannot confirm it, and the page now says so. Figures unchanged.
5. "The US totals, and the shares built on them, leave out the Czech tonnage": **Partly corrected.** The USGS footnote ("not included in Total") covers the 2023 yearbook total (2,980 t). For 2021 to 2024 the page now says only what is documented: the import sources USGS gives do not name Czechia.
6. Netherlands 88% "so the member state of entry is not where the alloy is used": **Corrected.** The declaring member state shows neither the physical entry nor the place of use. Figure unchanged.
7. "grade compositions from producers' data sheets": **Corrected.** Tool steel uses H13 composition limits from an alloys database, and high-speed steel uses one producer's HS6-5-2C analysis. See also the extra check below.
8. "the US and China do" (split pentoxide and grades): **Corrected.** The US and China split out pentoxide. Only China splits ferrovanadium by grade (at 75%). The US records contained vanadium.
9. Deck, "71% of world mine output ... and 20% of the ferrovanadium traded": **Partly corrected.** The 20% is China's share of world exports by weight (BACI 2024) and now reads as an export share. The 71% is a USGS estimate of production from ores and steelmaking slag, now worded that way.
10. China's flow-battery share "of its new-type storage capacity": **Corrected.** The shares are by power (GW), as the source states. The page now says "measured by power".
11. "Russia supplied under 1% of the EU's ferrovanadium": **Corrected.** The page now reads "by mass of extra-EU imports, 2019 to 2025".
12. Treibacher's feeds stated as fact: **Corrected.** They are now attributed to the company. The 2007 toll agreement stays the Commission's finding.
13. "measured 75% in all US imports of 2024": **Corrected.** The figure is 74.8% for US ferrovanadium imports from all origins. The Czech 2,456 t vanadium in 3,073 t ferrovanadium (79.9%) is now spelled out.
14. "dissolved vanadium is the electrolyte": **Partly corrected.** Both electrolytes are vanadium dissolved in acid, and its ions store the charge.
15. "the unit-value signal is a signal": **Corrected.** The grades read from unit values are an indication, not a measurement.

Extra checks:
- Czech Vanadium quotations for 2022 and 2023 were checked against the page images of the annual reports in the commercial register: 2022 p. 5, 2023 pp. 3-4, and 2024 p. 4. The words and figures match: 4,502 t vanadium in 2022, 2,456 t in 2023 (45.4% less), 3,635 t budget for 2024 at about 66% of capacity, and 3,073 t ferrovanadium in 2023. Two corrections were made:
  - The 2023 stoppage quotation was shortened with an ellipsis that dropped "oproti stanovenému ročnímu plánu" (compared with the annual plan). The full sentence is now quoted.
  - "schválení dovozu ... ze strany Ruské federace" means approval by the Russian side, not imports "from" Russia. The translation and finding 4 are corrected.
  The same report also records a planned summer shutdown. Its outlook says that shutdown was one week long before 2024. This is added, with the remark that one week does not account for four months without imports.
- Tool-steel factor: the EU Combined Nomenclature defines "tool steel" for these subheadings by seven compositions, and only two of them require vanadium (0.05% or more). Its definition of high-speed steel can also be met without vanadium. So the H13 lower limit (0.80%) was not a lower bound.
  - Low end for both is now zero, with the legal note as its source. The central figure stays at H13 (1.0%) and is said to be likely high.
  - Steel-borne vanadium on the grade swing: 3,700-4,200 t -> 2,700-4,200 t. The central figure of about 4,000 t is unchanged. Test added.
  - CN 7224 90 02 (other semi-finished tool steel), named in the same definition, was downloaded from the same Comext dataset and update (16 December 2026, 11:00) and moved from ordinary steel to tool steel: 3,375 t in 2025. Tool steel 120,903 t -> 124,278 t; vanadium in tool steel (central) 1,209 t -> 1,243 t; steel-borne total (central) 3,977 t -> 4,011 t, still about 4,000 t on the page; range when the grades move 2,700-4,200 t -> 2,700-4,300 t.
