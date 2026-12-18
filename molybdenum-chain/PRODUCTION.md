# Molybdenum: claim and source audit

## Rebuild of 16 December 2026

The page was rebuilt to answer one question about the European Union: where its molybdenum comes from, at each
stage of the chain, and how much of it is Chinese. The question and a three-sentence answer open the page; every
table states the question it answers. The title (h1) is unchanged; the deck was rewritten to state the answer.

### What was added, and from which evidence

| Added | Evidence | Class |
| --- | --- | --- |
| EU imports and exports by CN8 line (eleven lines), origin and member state, 2019 to 2025; monthly to September 2026 | Eurostat Comext DS-045409 (update of 16 December 2026) and the monthly bulk files of the same day; ferromolybdenum imports repeat the steel alloying metals study's series (update of 13 November 2026), checked equal by the builder | official statistic |
| Molybdenum content of EU trade on two stated grade scenarios per line, with a conversion-steps table | US imports in 2023 (USGS Minerals Yearbook, table 9), SCRREEN grade ranges, formula weights, US content of ferromolybdenum by origin (steel study) | Modelled |
| Unit values by origin as a grade signal | Comext | official statistic |
| Finest customs split: HS6, CN8, TARIC10, US HTS10, Japan, China | CN.txt, TARIC consultation, US Census concordance 2026, Japan tariff 2026, China schedule 2026 | legal texts |
| Plant register (Ghent, Rotterdam, Althofen, Bitterfeld, Reutte, Osram, Stowmarket) with capacity kept apart from output | Molymet pages and annual report 2025, Freeport-McMoRan 10-K 2025, Climax pages, Treibacher pages, EU wire cases, USGS, RMIS | company statements; regulator's findings; official estimates |
| PRODCOM sold production of six codes, 2019 to 2025 | Eurostat PRODCOM | official statistic |
| Three layers by stage (world production, EU imports, documented links) and the three_layers block of the evidence JSON | USGS, RMIS, BACI; Comext; data/sourcing_links.json (24 links, 23 for EU plants) | as stated per row |
| The ferromolybdenum trade case of 2001 to 2008 and the wire case of 2010 to 2022 as the record of when China supplied the EU | Regulations 1612/2001, 215/2002, Decision 2006/714/EC, Regulation 83/2008; Regulations 511/2010, 2016/1046, 2022/1305 (read through the Publications Office CELLAR service) | regulator's findings |
| Monthly EU imports of powder and unwrought metal from China around the control of February 2025 | Comext bulk files | official statistic |
| Outward processing: roasted concentrate sent from Belgium to Brazil and ferromolybdenum returned | Comext bulk files, statistical procedure 3 | official statistic |
| Molybdenum inside imported stainless steel, stainless tubes and high-speed steel; goods without a factor listed with their size | IMOA first use 2025, worldstainless 2025, SCRREEN (23% share; 39% recycled share in 2013; 5% to 10% in high-speed steel); Comext | Modelled, one-at-a-time range |
| SCRREEN and RMIS compared with the page, item by item | SCRREEN factsheet (2023); RMIS API and profile, read 16 December 2026 | official studies |

### Findings of the rebuild

- EU-27 imports from outside the EU carried 55,000 to 61,000 t of molybdenum in 2025 and exports 17,000 to 19,000 t (Modelled content); unroasted concentrate was 51,774 t of product, 37% from the United States (59% in 2019) and 32% from Chile, declared 72% in the Netherlands and 28% in Belgium.
- China's share of EU imports by mass in 2025: under 0.1% for concentrate and ferromolybdenum, 0% for roasted concentrate, 0.2% for oxides; 95% for unwrought metal (297 t), 32% for wire, 37% for scrap. In content, 0.7% of the molybdenum imported, almost all in the metal lines.
- Europe's roasters publish capacity (Ghent, 35 million lb a year) or nothing (Rotterdam); no plant output is published. RMIS gives ferromolybdenum output of 7,800 t in Belgium and 3,000 t in Austria in 2021; China made 81.1% of world ferromolybdenum.
- Documented links: Plansee states that Molymet covers its molybdenum raw materials and puts its holding in Molymet at about 31% (offer of 26 November 2026 to exceed 50%); Freeport-McMoRan converts most of its concentrate in its own plants, Rotterdam among them. The five links naming China are regulators' findings (ferromolybdenum 1999 to 2006, wire 2008 to 2020).
- Chinese ferromolybdenum held 49.3% of the EU market in October 1999 to September 2000 (molybdenum content) and 0.04% in October 2005 to September 2006, after a 22.5% duty and, as the Council found, China's own export restrictions.
- 13% of EU ferromolybdenum imports in 2025 came back from Brazil under outward processing after Belgium had sent roasted concentrate there.
- Molybdenum inside imported stainless and high-speed steel: 2,800 to 5,300 t in 2025 (Modelled), 5% to 10% of direct imports; 3.1 million t of other alloy steel, nickel alloys, catalysts and residues have no sourced factor.
- SCRREEN prints EU powder imports of 2021 as "101,169 tonnes"; Eurostat records 101,169 kg. SCRREEN names Treibacher as the only EU ferromolybdenum producer; RMIS and Molymet show Belgium as the larger. End-of-life recycling input rate: 30% (SCRREEN, older EU figure) against 9% (JRC, world, 2011 data).
- BACI and Eurostat differ for the EU: China's share of EU unwrought-metal imports in 2024 was 72% in BACI and 91% in Eurostat.

### Disposition of the claims of 29 November 2026

| Claim of 29 November 2026 | Check on 16 December 2026 | Disposition |
| --- | --- | --- |
| Title: "China mines the most molybdenum and imports the most concentrate; traded ferromolybdenum comes from elsewhere" | Still true of the world record (USGS 2024; BACI 2024). The page's subject is now the EU; the title is left to the site owner. | **Supported** (kept unchanged) |
| Deck: "USGS puts China at 39% ... South Korea ... shipped 28% of traded ferromolybdenum." | Figures unchanged; the deck now states the European answer. | **Replaced** |
| Finding: China leads mining but not trade in the main forms; China 39% of mine output, 26% of concentrate imports, small exporter of concentrate, roasted concentrate and ferromolybdenum | Unchanged on BACI 2024. | **Supported**, moved to world context |
| Mine table, five countries 90% of 2025, revision of China's 2024 estimate | Unchanged. | **Supported** |
| Estimates of China's output differ by about a third | Unchanged. | **Supported** |
| By-product section and the Modelled range of 57% to 76% (2024) | Benchmarked against the EU reference sources: about 60% (SCRREEN; RMIS 60% from copper mines in 2021), at the low end of the range; the range rests on the 2019 US split and stays labelled Modelled. | **Qualified** (benchmark added) |
| World trade table by product and six-market table | Unchanged; moved to "World trade, for reference" with the question each answers. The EU column is BACI's and differs from Eurostat's (unwrought metal 2024: 72% against 91%). | **Qualified** |
| "Traded ferromolybdenum comes mostly from countries that mine little or none: six of the eight largest exporters, 71%" | Unchanged. | **Supported** |
| "The EU bought 40% of its ferromolybdenum from South Korea" and a share from the United Kingdom (BACI 2024) | Eurostat 2024: South Korea 42%, United Kingdom 35%; 2025: 39% and 30%. | **Supported**; Eurostat figures added |
| China the largest user; concentrate imports rose from 13,750 t (2019) to 51,839 t (2024) | Unchanged. | **Supported** |
| Export control of February 2025 covers a fine powder; trade under the code 1,128 t in 2024 | Unchanged; EU monthly record added (powder from China 9.8 t in the twelve months before March 2025, 4.1 t after; no month above 3.8 t). | **Supported**, extended |
| Uses table (IMOA 2025) and the 316L range | Unchanged; compared with SCRREEN and RMIS (agree within two points). | **Supported** |
| "Recycling figures are for the United States only" | Kept as the US figure; the EU reference figures (30% and 9%) now shown beside it. | **Qualified** |
| "What the customs records cover": US content 49% and 63%; Australia's exports above three times its output | The US content figures now feed the grade scenarios; the Australia comparison stays in the evidence JSON and is not repeated on the page. | **Qualified**; Australia sentence **Not carried forward** on the page |
| "Roasting and ferromolybdenum output by country were not found in any source read" | Ferromolybdenum output by country found in RMIS (2021); roasting output by country still not found. | **Corrected** in part |
| "The molybdenum content of traded concentrate ... by origin is not measured here" | Content now estimated on stated grade scenarios; a by-origin measurement is still not available for concentrate. | **Qualified** |
| "Molymet ... its website did not open on 29 November 2026" | Opened on 16 December 2026; its pages and annual report are used. | **Replaced** |
| Revision note of 29 November 2026 | Kept on the page, dated. | **Supported** (kept) |

### Not found or not opened on 16 December 2026

- The output of the Ghent and Rotterdam roasters and of Treibacher's ferromolybdenum plant; the mines that feed each roaster.
- Roasting output by country, China's included; world output of molybdenum chemicals and metal by country.
- TARIC descriptions of subdivisions 2825 70 00 20, 2841 70 00 50, 8102 10 00 10 and 8102 96 00 20, 30, 40 and 98 (loaded by script).
- US imports of concentrate by origin with contained molybdenum (the Census service asks for a key).
- PRODCOM 2025 for roasted concentrate, other concentrate and oxides (the service answered asynchronously and the answer was not collected).
- Outokumpu's own release on the Greenland offtake (two trade reports are used instead).

### Not done

- No interruption, stock or substitution model; no estimate for molybdenum inside alloy steel other than stainless and high-speed steel, nickel alloys or catalysts.
- No expert reading of the rebuilt page.

---

### Second reading, 16 December 2026

Each point raised on the page text was checked against the data files, the saved sources and the builder:

1. **Net imports "36,000 to 44,000": partly corrected.**
   - The range put imports and exports at opposite ends of their grade ranges. That pairing is possible, because exports are EU-made roasted product, so the range is kept and labelled.
   - The net with both on the same scenario, 38,000 to 42,000 t, is now given first.
   - Content figures are now called estimates.
2. **Outward processing, "gross imports count that molybdenum twice": wrong, kept.** The molybdenum enters gross imports first in the imported concentrate and again in the ferromolybdenum returned from Brazil. The sentence now names both entries.
3. **China's shares in the answer: corrected.**
   - The page now says "by mass" for concentrate and ferromolybdenum.
   - The 0.7% is the estimated content of the ten converted lines, scrap left out.
4. **"No customs line measures molybdenum": corrected.** US lines record contained molybdenum. The page now says "No EU customs line records the molybdenum a product contains".
5. **Trade-case finding: corrected.**
   - EU-15 market, in molybdenum content, October 1999 to September 2000.
   - Definitive duty imposed by the Council in January 2002.
   - Prices about EUR 8/kg in 1999-2000 and about EUR 80 in 2005.
   - The finding on China's export policy is the Council's, made in 2008 (Regulation 83/2008), not the Commission's.
6. **"which the roasters in the Netherlands and Belgium sell on": corrected with data.**
   - Belgium and the Netherlands declared 84% by mass of EU roasted-concentrate exports in 2025 (Eurostat, exports by member state).
   - Content figures are labelled Modelled.
7. **Answer, roasters "turn concentrate into oxide and ferromolybdenum": corrected.**
   - Rotterdam makes oxide and molybdates.
   - Ferromolybdenum is made at Ghent. Freeport's ferromolybdenum plant is at Stowmarket (UK).
   - Concentrate is now "declared in" the two member states.
8. **"name Chinese suppliers only in EU trade cases": corrected.**
   - The cases name China as a country of origin, and a grouping of 25 producers that are not named individually.
   - The two shares now carry their periods and memberships: EU-15 in October 1999 to September 2000, and EU-27 in October 2005 to September 2006 (Regulation 83/2008, recital 84).
9. **Gap between estimates of China's output, "34,000 to 36,000": corrected.**
   - The association's 2025 chart is about 40,000 t above USGS.
   - All three gaps are now given by year.
10. **Stainless grades "4% to 10%": corrected.**
    - New molybdenum alone implies 4% to 6%.
    - The 10% needs recycled molybdenum added, and the page now says so.
    - Test added.
11. **Origins of roasted concentrate and ferromolybdenum: partly corrected.**
    - Nothing stated was wrong.
    - The lists are now generated from the data with four and five origins (Armenia 7% and Chile 8% added) and stated by mass.
12. **Reference sources "differ on recycling (30% against 9%)": corrected.**
    - The two figures measure different things: SCRREEN gives an EU recycling rate, citing Eurostat 2021. RMIS gives a world end-of-life recycling input rate, reference year 2011.
    - The agreement on uses is with the industry association's figures, not with the trade record.
13. **Steel note's contained-molybdenum figures: corrected.**
    - They are now called estimates.
    - South Korea's share is stated as its share of the molybdenum in world ferromolybdenum exports.
14. **"Armenia (7%)": corrected.** Now "7% of world ferromolybdenum exports by weight in 2024".
15. **"came 231 tonnes from China": corrected.** Reworded as EU imports of unwrought metal from China. Figures unchanged.

Extra checks:

- **Plansee's holding in Molymet.**
  - Molymet's register at 31 December 2025 has Plansee Limitada at 21.19% (annual report 2025, note 9.2).
  - Chile's securities regulator (CMF) lists Plansee Limitada at 31.18% (41,469,546 shares) for period 09/2026. That is Plansee's "approximately 31 percent" of 26 November 2026.
  - The difference is shares the same holder acquired during 2026, not a second or indirect holding.
  - The page gives both dates and figures. Builder check and test added.
- **Concentrate grade range 49.2% to 55.7%.**
  - The high end holds: SCRREEN's "85-93% molybdenite" times 59.94% molybdenum in MoS2 gives 55.7%.
  - The low end was the 2023 US import record (14,800 t of molybdenum in 30,100 t). The same USGS table gives 13,700 t in 28,800 t for 2022, which is 47.6%.
  - The low end is now the lower of the two years, and the roasted high end is the higher of the two (63.1%, 2023).
  - EU import content: 55,000-61,000 t -> 54,000-61,000 t. Net at opposite ends: 36,000-44,000 t -> 35,000-44,000 t. Test added.
- **World Mining Data 2026** (Austrian Federal Ministry of Finance), read in its PDF (pp. 114 and 158).
  - It gives China 116,500 t in 2024: 41.52% of a world total of 280,616 t, in tonnes of molybdenum content.
  - The figure is coded "1e": a reported figure from national statistics.
  - It is added to the table of China estimates and to the text, between USGS (100,000 t) and the industry association (about 134,000 t).
  - The sources give no reason for the difference beyond the USGS remark of 2019 already quoted.

## Evidence review of 29 November 2026

Evidence review dated 29 November 2026. The previous public page was an undated overview ("product-chain pilot")
rendered by a shared script from `out/molybdenum_chain.json`. Its text, evidence file and builder are in version
history (the last commit before this review). The dated source library stays at its own address, unchanged.

Every source below was opened and read on 29 November 2026. The transcribed tables and quotations are in
`evidence_inputs.json`. The builder refuses to publish if the country rows do not add to the published world totals
within 1%, if its ferromolybdenum figures differ from those of the published steel alloying metals study, or if a
sentence on the page no longer matches the numbers.

| Previous claim or framing | Source and verification | Disposition |
| --- | --- | --- |
| Headline: "The metal that lets steel take the heat — and mostly a copper by-product." Eyebrow: "Product-chain pilot · the metal that takes the heat". | Heat resistance is one property among several; USGS lists hardenability, strength, toughness and wear- and corrosion-resistance (Minerals Yearbook 2019). The by-product share is not published (below). | **Replaced** by a heading that states measured findings on mining, concentrate imports and the alloy trade. |
| Deck: a small addition makes steel stronger, harder and heat-resistant, so it is in stainless steel, tool steel and the superalloys of turbines and reactors. | USGS 2026: "used principally as an alloying agent in cast iron, steel, and superalloys". Industry association (IMOA), first use of new molybdenum in 2025: engineering steels 38%, stainless 26%, tool steels 6%, foundries 8%, chemicals 13%, molybdenum metal 6%, nickel alloys 3%. Type 316L stainless: 2.0% to 3.0% Mo (Cleveland-Cliffs data bulletin). | **Qualified.** Steels take 70% and nickel alloys, which include superalloys, 3%. "Turbines and reactors" not carried forward. |
| Deck and stat: "It also catalyses the removal of sulfur from fuels"; "Mo catalysts strip sulfur from diesel and jet fuel". | USGS Minerals Yearbook 2019: "A major use is in the hydrodesulfurization of petroleum, petrochemicals, and coal-derived liquids." and, citing a consultancy, catalysts "more than 70% of chemical uses". IMOA: chemicals 13% of first use (2025). | **Supported**, with the quantities. "Diesel and jet fuel" and "clean-air rules" not carried forward. |
| "About half of it comes as a by-product of copper mining" (deck, callout, stat "~half by-product", hop 1, big panel "~half copper", method row). | USGS 2026: "Only China and the United States produced molybdenum from both primary molybdenum mines and byproduct copper mines; the other countries relied on byproduct copper production." Other countries: 122,000 of 256,000 t in 2024 (48%). US 2019: by-product mines 70% of US output (Minerals Yearbook 2019, the last published split). China 2019: "Most mine production in China was from primary mines." | **Qualified.** The world split is not published. Modelled on USGS figures: 57% to 76% by-product in 2024; on the industry association's higher world total the lower end is about 50%. |
| "The other half comes from primary molybdenum mines such as Climax and Henderson in Colorado and operations in China." | USGS 2026: two primary operations in Colorado; Minerals Yearbook 2023, table 2: Climax and Henderson, "Molybdenum ore, concentrated". China: USGS 2019 (above); CMOC (company statement): its main mine "hosts extensive primary deposits of molybdenum and tungsten". | **Supported** for the mines named; "half" as above. |
| "Its molybdenite occurs alongside copper sulfides." | USGS 2026: "as an associated metal sulfide in low-grade porphyry copper deposits". | **Supported.** |
| "Diversified across Chile, China, the US and Peru"; "no single country controls it"; stat "diversified ... no single chokepoint"; map holder "China · Chile". | USGS 2026, 2024: China 100,000 (39%), Peru 41,900 (16%), Chile 38,500 (15%), United States 34,000 (13%), Mexico 16,200 (6%) of 256,000 t. 2025 estimate: Chile second. USGS: five countries 90% of 2025 output. IMOA charts (read from bar heights): China about 46% of 2024 output, 45% of 2025. Consultancy quoted by CMOC: China about 133 of 307 kt in 2025 (43%). | **Corrected.** China is the largest producer on every source, at 37% to 46% depending on source and year; Peru was second in 2024. The page makes no claim about control either way. The map holder is China. |
| "Because it is both a by-product and a primary product, and mined across several countries, its supply is more elastic and less concentrated than a pure by-product like tellurium or rhenium." | No source read measures supply elasticity; no comparison with tellurium or rhenium was made. | **Withdrawn.** |
| "Molybdenum has not been weaponised or cornered." | Ministry of Commerce and customs of China, Announcement 2025 No. 10 (4 February 2025): export licences for molybdenum powder of 97% or more Mo with particles of 50 µm or less, for missile components (control item 1C117.b, reference code 8102100001), and its production technology. USGS 2026: "The Government of China imposed export controls on molybdenum powders in February 2025". | **Corrected.** A licensing control on one fine powder exists. The page states its scope and the size of the trade under the code (1,128 t in 2024; China 25% of exports), and says nothing about effects. |
| "Supply is diversified, recycling from steel scrap is significant, and price rather than availability is the usual concern." | Recycling: USGS gives a US figure only, "may be as much as 30% of the apparent supply of molybdenum". No source read on price versus availability. | **Qualified** (recycling, labelled US) and **Withdrawn** (price). |
| "Genuinely well-supplied"; "'critical to industry' and 'a supply chokepoint' are not the same thing"; "essential, but not a severe chokepoint"; method row "supply elasticity: not a severe chokepoint". | No measure of severity was given. | **Withdrawn.** The page reports shares by stage and makes no verdict. |
| "Adding a few percent of molybdenum to steel raises its strength, hardness, weldability and corrosion and heat resistance." | Type 316L: 2.0% to 3.0% Mo. USGS 2019: used "to enhance hardenability, strength, toughness, and wear- and corrosion-resistance". Weldability not in a source read. | **Qualified.** Not restated beyond the 316L example and USGS's use statement. |
| "Stainless steel resist pitting, tool steel hold an edge, pipeline and pressure-vessel steel take stress"; hop 4 "stainless/tool/pipeline steel, jet-engine superalloys". | Not checked against a source in this review. | **Not carried forward.** |
| "In nickel-based superalloys it helps jet-engine and power-turbine parts survive extreme heat"; stat "superalloys"; map product "Superalloys · refining catalysts". | IMOA: nickel alloys 3% of first use (2025). | **Corrected.** The map product is now alloy and stainless steels and refinery catalysts. |
| "The same metal both strengthens the steel of the refinery and enables the chemistry inside it"; "its catalyst demand links directly to the sulfur chain". | Rhetorical; no figure. | **Not carried forward.** The sulfur chain stays linked in the footer. |
| Hop 2: "molybdenite roasted to oxide, then ferro-molybdenum or chemicals". | IMOA: roasted concentrate "a minimum of 57% molybdenum"; "Between 30 and 40% of technical Mo oxide production is further processed into ferromolybdenum (FeMo)"; "About 20% ... is processed into a number of chemical products." | **Supported**, with the shares. |
| Hop 3: "into steel and superalloys, or into refining catalysts". | USGS 2026, IMOA first use. | **Supported.** |
| Trade note: BACI 261310 and 720270 "show a diversified trade led by Chile, China and others"; "no single-country concentration to flag here". Frozen coverage text: "a diversified trade (Chile/China)". | BACI 2024 by weight: roasted concentrate Chile 31%, United States 19%, Netherlands 18%, China 8%; ferromolybdenum South Korea 28%, United Kingdom 12%, Netherlands 11%, China 2%; by value Chile 34% and South Korea 26%. Unwrought metal: China 67%. | **Corrected.** China is a small exporter of both codes. The page shows corrected coverage text; the notes inside the frozen value extract are unchanged. |
| Frozen coverage text for 261310: "~half a copper by-product, so exporter shares mix by-product and primary output". | Roasters treat imported concentrate (Chile imported 38,918 t of concentrate in 2024, 83% from Peru; the Netherlands 22,184 t, 72% from the United States). | **Replaced** on the page by a statement of what the code covers. |
| Section heading: "Customs records are context, not capability". | n/a | **Replaced** by "What the customs records cover", with eight codes by weight and six markets. |
| Method row "Source: USGS by-product + primary share". | USGS publishes no world split. | **Corrected.** |
| Method row "Use: IMOA alloy + catalyst". | IMOA first use, 2025. | **Supported**, with figures. |
| Sources: IMOA homepage (2024); BGS World Mineral Statistics. | IMOA pages on mining, processing and market information read instead. BGS was not opened in this review. | **Replaced** (IMOA) and **Not carried forward** (BGS). |
| Map entry: stage "Recovery + primary", mechanism "byproduct", physics "About half a by-product ... coupled, but not a severe chokepoint", share "—", conf "measured". | As above. | **Corrected**: stage mining (copper by-product and primary mines); mechanism kept; physics and share from the reviewed figures; conf "estimate". |
| Value-chains card: "The metal that lets steel take the heat"; "supply is diversified ... essential, but not a chokepoint". | As above. | **Replaced**: a new card is proposed with this review; the index page is not edited here. |

## Findings of this review

- China mines the most molybdenum on every source, but the sources differ by about a third: USGS 100,000 t of
  256,000 in 2024 (39%); the industry association's charts about 134,000 of 291,000 (46%); a Chinese consultancy
  quoted by CMOC about 133,000 of 307,000 in 2025 (43%), against USGS's 97,000 of 260,000 (37%). USGS's own first
  estimate for China's 2024 output was 110,000 t.
- China is also the largest user (about 47% of use in 2024 and 50% in 2025 on the association's charts; 50% in
  2025 on the consultancy's figures) and the largest importer of unroasted concentrate: 26% of 2024 imports by weight,
  51,839 t against 13,750 t in 2019. Its exports are small for concentrate (under 1%), roasted concentrate (8%) and
  ferromolybdenum (2%), and large for unwrought metal (67%).
- Traded ferromolybdenum comes mostly from countries that mine little or none: six of the eight largest exporters,
  71% of the trade (South Korea, the United Kingdom, the Netherlands, Belgium, Thailand, Austria). South Korea mined
  340 t and imported 14,523 t of concentrate and 26,311 t of roasted concentrate.
- Each importer's exposure sits at a different stage: the United States buys concentrate from Peru (77%),
  roasted concentrate from Mexico (66%) and ferromolybdenum from Chile (69%); Japan roasted concentrate from Chile
  (67%); India ferromolybdenum from Thailand (67%); for unwrought metal China supplies 72% to 99% of four markets.
- The export control of February 2025 covers a fine powder within a code that carried 1,128 t in 2024.
- Contrary records: Australia's recorded exports of unroasted concentrate (about 4,000 t gross) carry more than
  three times the 600 t USGS gives for its 2024 output, at the content of US imports of the same code.

## Limits of the trade figures

- World trade counts re-exports twice. The Netherlands and Belgium import and export concentrate, roasted
  concentrate and ferromolybdenum; USGS describes the Netherlands as "a transiting and warehouse location" with a
  processing facility in Rotterdam.
- Trade shows where a product is shipped from, not where it is made. China's own roasting and ferromolybdenum output
  is not in any source read; CMOC states it has "the leading ferro-molybdenum and molybdenum oxide production
  capacity in China" (company statement).
- A market that is, or contains, the leading exporter is marked "own exporter": South Korea for ferromolybdenum,
  China for unwrought metal, the EU for powder (Germany). Markets importing under 500 t are marked.
- The ferromolybdenum figures are identical to the steel alloying metals study (same extract and codes); the
  builder stops if they differ. Its contained-metal restatement (South Korea 27% to 28% of the molybdenum; 69 to 71
  thousand tonnes in trade, 27% to 28% of mine output) is repeated, not recomputed.
- The 2019 molybdates figures in BACI carry about 213,000 t of exports from Laos, matched by Vietnam's imports,
  against a world total of 13,695 t in 2024; 2019 is used only for China's concentrate imports.

## Not found or not opened

- The world split between by-product and primary output: not published by USGS or in the IMOA pages read.
- Roasting and ferromolybdenum output by country, including China's.
- Molymet, a Chilean roasting company: its website did not open on 29 November 2026 (no response), so no figure
  from it is used.
- IMOA's detailed production and use data are for members only; its public charts carry no data labels, so the
  regional figures were read from the bar geometry of the saved SVG files (method in the private source folder).
  The readings reproduce IMOA's printed totals for use (631.5 million lb in 2022 on its uses page; 671.8 in 2025)
  to within 1%.
- A USGS Minerals Yearbook chapter with text after 2019; only the 2022 and 2023 tables were published.
- Whether the February 2025 control has since been amended or suspended was not checked.
- BGS World Mineral Statistics (listed by the previous page) was not opened.

## Not done

- No metal-content conversion of traded concentrate or roasted concentrate by origin.
- No trade after 2024 (the BACI extract ends in 2024), so nothing is said about trade after the control.
- No estimate of the effect of an interruption, no stocks, no substitution model.
- No expert review.
