# Lithium: claim and source audit

Evidence review dated 29 November 2026. The previous public page was an undated overview rendered by a script from
`out/lithium_chain.json`. Its text, evidence file and builder are in version history (the last commit before this
review). The dated source library (`library.md`, `library.html`) stays at its own address, unchanged.

Every source below was opened and read on 29 November 2026. The transcribed tables and quotations are in
`evidence_inputs.json`; USGS tables were read from the page images where the text layer runs columns together. The
builder refuses to publish if the country rows of a USGS table do not add to the published world total within 1%, if
a sentence on the page no longer matches the numbers, or if a sentence would read as Australia's current mine share
with another number.

Units: t Li is tonnes of lithium content; LCE is lithium carbonate equivalent (5.32 t LCE per t Li in the USGS table);
gross is the weight of the product. Trade is customs net weight of the product.

| Previous claim, statistic or label | Source and verification | Disposition |
| --- | --- | --- |
| Page title and h1: "The lithium mine moved to Australia — the refinery stayed in China". | USGS 2026: Australia 37% of 2024 output by lithium content, an estimated 32% in 2025. IEA (estimates, not official statistics): China 70% of lithium chemical output in 2024 (170 of 242 kt Li), 74% in 2025 by its annex (235 of 319 kt Li). Chile made 20% of the chemicals in 2024 (IEA). | **Replaced** by "Australia mined 37% of lithium in 2024; China made 70% of lithium chemicals". "Moved" is qualified: Australia led from 2017 and its share has fallen each year since 2021. |
| Meta description: "Australia mines 37% of the world's lithium (2024, by lithium content), but China converts most spodumene into battery-grade chemical. The concentrated step is conversion, not the deposit." | 37%: USGS 2026, 82,700 of 222,000 t Li. Spodumene: IEA 2025, China "controls 95% of the refining for hard rock ores"; USGS yearbook 2022: chemicals made "mostly from spodumene imported from Australia". | **Supported** for the figures; "concentrated step" kept as a comparison of shares, with the IEA basis stated. |
| Eyebrow: "Product-chain pilot · the battery's headline metal". | Not a claim. | **Replaced** by "Lithium · Research note". |
| Deck: Lithium is "the metal everyone names in the battery story". | Rhetoric. | **Not carried forward.** |
| Deck: mining "actually diversified: Australia's hard-rock spodumene now leads, with Chile's brine, and fast-rising output from Zimbabwe and Brazil". | USGS: three leading producers 78% (2024) and 72% (2025e). Zimbabwe 1,030 t Li in 2022 (yearbook) to 28,000 t in 2025 (estimate); Brazil 2,630 t to 12,000 t. In the 2025 estimate China (62,000 t) passed Chile (56,000 t). | **Supported**, with the figures and the change in second place. |
| Deck: "raw lithium is not battery lithium — turning spodumene or brine into battery-grade chemical is concentrated in China". | Spodumene: supported (above). Brine: IEA 2025, brine chemicals are made "near their extraction sites, primarily in China, Chile and Argentina". Chile 74% of carbonate exports by weight in 2024 (BACI 283691). | **Qualified.** Brine is converted in Chile and Argentina; 77% of Chile's and 72% of Argentina's carbonate exports went to China in 2024. |
| Deck: "The chokepoint is the conversion step, not the deposit." | No measure of control or substitutability was computed. | **Withdrawn** as a verdict. The page reports shares by stage. The map entry keeps mechanism "capability" (see below). |
| Byline: "spodumene (AU) / brine (Chile) ≠ battery-grade chemical (China) ≠ cathode ≠ the cell". | As above; the cathode and cell stages are in the battery manufacturing study. | **Qualified**: Chilean brine output is already a chemical. Byline now "Evidence review · 29 November 2026". |
| Callout: "The lithium mine is not the chokepoint — the refinery is." | As for the deck. | **Withdrawn** as a verdict. |
| Callout: "Australia mines the most lithium (hard-rock spodumene)". | USGS 2026: 82,700 t Li of 222,000 in 2024. Yearbook 2022: Australian output is spodumene concentrate, 2,684,000 t gross, 74,723 t Li. | **Supported.** |
| Callout: "the 'Lithium Triangle' of Chile, Argentina and Bolivia holds vast brine reserves". | USGS 2026 reserves: Chile 9.2 Mt, Argentina 4.4 Mt of 37 Mt (37% together). Bolivia: 23 Mt of resources, no reserves listed. Resources: Argentina 28 Mt, Bolivia 23 Mt, Chile 13 Mt, the three largest of about 150 Mt. | **Qualified.** Reserves for Chile and Argentina; resources, a wider category, for Bolivia. |
| Callout: "Zimbabwe and Brazil are scaling fast, so ore supply is genuinely multi-country". | As for the deck. | **Supported**; "genuinely" dropped. |
| Callout: "most spodumene is shipped to China to be converted into battery-grade lithium carbonate and hydroxide". | IEA 2025: 95% of hard-rock refining in China. USGS yearbook 2022 (citing a consultancy): 65% of China's 216,000 t of carbonate and 93% of its 169,060 t of hydroxide made from spodumene in 2022. BACI: 95% of Australia's exports under the basket code 2530.90 went to China in 2024. | **Supported**, with the customs-basket limit stated. "Battery-grade" not verifiable from trade data. |
| Callout: "the same mine-versus-refine split the atlas finds for cobalt, nickel and graphite". | The atlas's nickel review (28 November 2026) finds Indonesia leading both mining (62%) and the intermediate products. | **Withdrawn.** Not the same split for nickel; cobalt and graphite were not reviewed here. |
| Stat: "37% — Australia's share of lithium mined in 2024, by lithium content (USGS)" (measured). | USGS 2026. Agrees with `out/mined_shares.json` (checked by the builder). | **Supported.** |
| Stat: "China — converts most spodumene into battery-grade chemical — the real chokepoint" (measured). | IEA estimates only: 95% of hard-rock refining (2024 basis), 70% of all lithium chemicals (2024). Not official statistics. | **Corrected**: tagged as an IEA estimate with its figures; "real chokepoint" withdrawn. |
| Stat: "brine vs rock — two production routes: fast hard-rock, slow high-reserve brine" (measured). | IEA 2025: brine about a third of supply, hard rock two-thirds of chemical production; "Australian projects may act as swing producers, with their spodumene output ramped up quickly during price surges." No source read gives build or evaporation times. | **Qualified.** The two routes and their shares are on the page; the speed comparison is not carried forward. |
| Stat: "reserves ≠ output — Chile and Argentina hold huge brine reserves but mine far less" (estimate). | USGS 2026: 37% of reserves, 27% of estimated 2025 output. | **Supported**, with the figures. |
| History chart title: "Who mines lithium, 2000 to 2024, by lithium content". | Series came from the atlas's USGS store, not from editions opened for this review. | **Replaced** by selected years read from seven USGS editions (2003, 2008, 2012, 2016, 2018 to 2025). Years not shown were not opened. |
| History note: "Chile's brine led for most of the 2000s." | USGS 2005: Chile 44%, Australia 23% (2003). USGS 2010: Chile 42%, Australia 25% (2008). USGS 2014 (2012): 38% and 37%; 2018 (2016): 38% and 37%. | **Supported.** |
| History note: "Australia's hard-rock mines pulled clear in 2017". | USGS 2018 edition, estimate for 2017: Australia 18,700 of 43,000 t (43%), Chile 14,100 t. | **Supported** on the 2018 edition's estimate. |
| History note: Australia "peaked at 62% in 2018". | USGS 2020 edition: 58,800 of 95,000 t (62%), first published. USGS yearbook 2022 (revised): 54,731 of 91,800 t (60%). | **Corrected** to 60% (revised); the first published 62% is given on the page. |
| History note: "By 2024 Australia was at 37%, Chile 22%, China 19% and Zimbabwe 9%." | USGS 2026. | **Supported.** |
| History note: a count in gross tonnes would show Australia much higher, "because spodumene concentrate is only a few percent lithium". | USGS yearbook 2022: Australia 83% of the gross-weight total and 51% of lithium content in 2022; concentrate grade 2.8% Li. | **Supported**, with the 2022 figures. |
| History note: "Conversion into battery chemicals is more concentrated, and a mine-share chart cannot show it." | IEA chemical shares. | **Supported**; shown in a second chart and table. |
| History series: yearly shares 2000 to 2024 for Australia, Chile, China, Zimbabwe. | Where checked, 2012, 2016, 2022, 2023 and 2024 agree; 2018 differs (61.9% first published, 59.6% revised). | **Replaced** by the edition-dated table. |
| Hop 1: "Mine — hard-rock spodumene (Australia) or brine (Chile, Argentina) — multi-country". | USGS 2026; operations named in ten countries. | **Supported.** |
| Hop 2: "Refine — spodumene/brine → battery-grade carbonate or hydroxide — mostly China". | IEA 70% (2024). Brine route converted in Chile and Argentina. | **Qualified.** |
| Hops 3 and 4: cathode; cell, "lithium is the charge carrier in every lithium-ion cell". | Covered by the battery manufacturing study. | **Not carried forward**; the page links to that study. |
| Section 1 heading: "Two ways to make lithium, one refiner". | Chile made 20% of lithium chemicals in 2024 (IEA). | **Corrected.** |
| Panel: Australia leads "because hard-rock spodumene mines can be built and expanded quickly". | Causal statement; IEA 2025 describes Australian projects as possible swing producers. No source on build times. | **Not carried forward** as a cause. |
| Panel: brine operations "evaporate slowly over months, so their share of annual output is smaller than their share of the ground". | No source read on evaporation time. Reserves 37% against output 27% for Chile and Argentina (USGS 2026). | **Qualified**: the shares are given; the mechanism is not. |
| Panel: "The conversion step is the chokepoint ... China ... processes most of the world's spodumene (much of it Australian)". | IEA 95% of hard-rock refining; USGS yearbook 2022. | **Supported** for the processing share; "chokepoint" withdrawn. |
| Panel: "even Australian lithium typically becomes a battery only after a Chinese refinery, as with cobalt and graphite". | USGS 2022 for Australian spodumene. Australia made 2% of lithium chemicals (IEA 2024) and 3.5% of hydroxide exports by weight (BACI 2024). Cobalt and graphite not reviewed. | **Qualified**; the comparison with cobalt and graphite is not carried forward. |
| Section 2 heading: "Reserves are not the same as supply". | USGS 2026. | **Supported**; the heading is kept as "Reserves are not output". |
| Panel: Chile, Argentina and Bolivia "sit on the world's largest lithium resources in their salt flats". | USGS 2026 resources: Argentina 28 Mt, Bolivia 23 Mt, Chile 13 Mt, the three largest. | **Supported** (resources). |
| Panel: brine supply is "slow, water-intensive and politically contested (Bolivia has barely started)". | No source read on water or politics. USGS lists no Bolivian output. | **Not carried forward**, except that Bolivia has no listed output. |
| Panel: DLE "promises to speed brine up, but is not yet at scale". | IEA 2026 refers to "the ramp-up of direct lithium extraction by Eramet in Argentina". | **Not carried forward.** |
| Panel: "the reserve map and the production map point at different countries". | Chile leads reserves (9.2 Mt) and was third in 2025 output; Australia is second in reserves and first in output. | **Qualified.** |
| Section 3 heading: "Why the price whipsaws"; panel on price. | USGS real annual average, battery-grade carbonate: 63,700 USD/t (2022), 9,000 (2025), a fall of 86%. IEA: peak 80,000 USD/t LCE in 2022; about 20,000 in early 2026. IEA 2025 attributes the 2024 fall to production growth "tilting the market towards oversupply". | **Replaced** by the figures; the cause is given only as the IEA states it. |
| Panel: "Lithium demand is dominated by batteries and has grown explosively". | USGS 2026: batteries 88% of world end use (2025e). IEA: 103 kt Li (2021) to 275 kt Li (2025); EVs and storage 74% of 2025 demand. | **Supported**, with figures; "explosively" dropped. |
| Panel: "The metal is not geologically scarce". | No source read makes the statement. | **Not carried forward.** |
| Panel: "Chemistry shifts (LFP vs NMC) move the demand target too". | IEA 2025 on LFP and carbonate; IEA 2026 on hydroxide refineries and Kemerton. | **Supported**, quoted. |
| Trade intro: BACI carries 283691 and 282520 "but not spodumene concentrate cleanly, and a chemical's customs origin is the refinery, not the mine". | WCO HS 2017: heading 25.30, subheading 2530.90 "Other"; Chapter 26 note 2 restricts "ores" to metals of Sections XIV and XV and heading 28.44. | **Supported**; the basket is now shown with its limits. |
| Trade intro: the shares show "China's conversion role ... more than in any mine figure". | China 66% of hydroxide exports by weight in 2024; Chile 74% of carbonate exports; China 73% of carbonate imports. | **Qualified**: the role shows in hydroxide exports and in carbonate and concentrate imports. |
| Trade heading: "Customs records are context, not capability". | | **Replaced** by headings that state the trade findings. |
| Method table: Mine (USGS), Refine (IEA conversion share), Reserves (USGS), Trade (BACI 283691 + 282520). | The old page cited the IEA executive summary and printed no refining figure. | **Supported**; figures and editions now printed. |
| Sources: USGS MCS 2026; IEA GCMO 2025 executive summary; BACI. | Opened. The IEA reports were read in full (2025 and 2026 editions). | **Supported**; list extended (16 sources). |
| Related links: battery, cobalt, nickel chains. | | Kept in the footer. |
| Chokepoint-map entry: product "Battery lithium", stage "Conversion", mechanism "capability", physics "Converting spodumene/brine to battery-grade chemical — the concentrated step, China", share "most". | IEA estimates: 70% (2024), 71% to 75% (2025, three IEA statements). Mechanism "capability" kept: the evidence is a concentration of conversion plants, not of the resource. | **Corrected.** Share "70% of lithium chemical output (2024, IEA estimate; 74% to 75% for 2025); 66% of lithium hydroxide exports by weight (2024, BACI); Australia 37% of mine output by lithium content (2024, USGS)". |

## Findings of this review

- Extraction and conversion sit in different countries. Australia 37% of 2024 output by lithium content (USGS);
  China 70% of lithium chemicals (IEA estimate, 2024) and 2% for Australia.
- Two routes, two places for the chemical step. Brine is made into carbonate at the salt flats (Chile 74%, Argentina
  20% of carbonate exports by weight, 2024); hard-rock concentrate is shipped, mostly to China.
- Trade concentrates on China from both sides. China took 73% of carbonate imports and 44% of the basket that holds
  spodumene; it supplied 66% of hydroxide exports by weight, 82% of South Korea's and 86% of Japan's hydroxide imports.
  The EU and the United States buy carbonate mainly from Chile and Argentina.
- Mining is spreading. Australia's share fell each year from 52% (2021) to 32% (2025 estimate); Zimbabwe from 1% to
  10%; China passed Chile in the 2025 estimate.
- The refining share is not an official statistic and is not stable across IEA statements: 70% (2024), and 71%, 74%
  and 75% for 2025. The battery study's 65% is for 2023 from another IEA report.

## Contrary evidence printed on the page

- IEA raw-material supply exceeds USGS output: 302 kt Li against 290,000 t for 2025; Australia 104 kt against
  92,000 t.
- Three IEA figures for China's 2025 share of lithium refining: 71% (export-control table), 74% (annex), 75% (text).
- USGS revised 2024 world output from 240,000 t to 222,000 t between editions; Australia from 88,000 t to 82,700 t.
- The 2018 Australian share: 62% first published, 60% revised.
- Hydroxide code: Nigeria and Brazil shipped 14,831 t (8% of the code's tonnage) at 286 and 743 USD/t, below the
  USGS spodumene price; these are 66% of China's recorded hydroxide imports.
- IEA 2025 describes China's refining-technology measure as under consideration (December 2024); the IEA 2026 table
  lists it as a proposed control (January 2025).

## Limits of the trade figures

- Spodumene concentrate sits in HS 2530.90, a basket with unrelated minerals. Australia's basket exports matched the
  USGS concentrate output within 5% in 2019 to 2022, but were twice it in 2018. National tariff lines were not opened.
- Trade is by gross weight of the product, not lithium content, except in the one Modelled calculation for Chile.
- World trade counts re-exports twice; Belgium, the Netherlands and Germany appear among importers and exporters.
- A market that is, or contains, the leading exporter is marked "own exporter": China for hydroxide.
- India imported under 2,000 t of each chemical; its shares rest on small tonnages.

## Not found or not opened

- An official statistic of lithium chemical output by country. The IEA figures rest on its own analysis and
  commercial data.
- Australia's Resources and Energy Quarterly (Department of Industry, Science and Resources): the site did not
  respond to downloads (timeouts on the landing page and the September 2026 PDF). Not used.
- Australian and Chinese customs tariff lines for spodumene: not opened.
- USGS Mineral Commodity Summaries 2019 (2017 revised figure): the URL tried returned 404. USGS Minerals Yearbook 2023
  and 2024 for lithium: not published at the URLs tried (404).
- BGS World Mineral Statistics, the European Commission's critical raw materials study and the Critical Raw
  Materials Act (cited in the old library): not opened.
- The IEA Global EV Outlook 2025, source of the battery study's 2023 figure: not reopened here.

## Not done

- No conversion of hydroxide trade to lithium content (the hydrate form is not recorded).
- No estimate of stocks, of the effect of an interruption, or of substitution.
- No ownership register of conversion plants or mines; the IEA statement on Chinese ownership of new African capacity
  is quoted, not tested.
- No expert review.

## Rebuild of 13 December 2026

The page dated 29 November 2026 answered where each stage sits in the world. It did not answer a European reader:
what the EU imports, through which member states, what its customs lines hold, what it makes, which plants exist and
what they produce, how the chain runs in practice, and what happened in the real disturbances. This rebuild adds that
record from data fetched on 13 December 2026 (sources and scripts named in `README.md` and `data/README.md`) and
keeps the world sections, with the corrections below. Nothing of the 29 November page was removed except the section
"What is not measured", replaced by "What is not known".

### What was added, and from which evidence

| Addition | Evidence | Class |
| --- | --- | --- |
| EU imports and exports by line, year, origin, destination and member state, 2019 to September 2026 (three tables, one chart) | Eurostat Comext DS-045409, monthly, data stamp 13 November 2026, fetched by `fetch_lithium_comext.py`, tabled by `pull_lithium_data.py` | official statistic |
| What each customs line holds, with legal text and validity dates; the EU line for lithium minerals (CN 2530 90 40) since 1 January 2023 | Eurostat `CN.txt`, `CN8-SU.txt` (no supplementary unit on any lithium line) | official text |
| Low-value shipments under 2825 20 00: Switzerland into Spain, 1,990 t at EUR 0.26/kg in 2019 (38.8% of the line), every year to 2026 | Comext by member state and origin | official statistic; the reading is an inference from value |
| Europe's output: PRODCOM lithium carbonate and hydroxide; Portugal's mine production of lithium-mineral mixes | PRODCOM DS-059358 and DS-059367 with flags; DGEG mine production by substance (provisional to 2024); USGS 2026 | official statistic |
| Register of 20 EU lithium plants and projects, capacity (nameplate or target) apart from output, status with date and class, inputs | company releases (AMG, Albemarle, Vulcan, Rock Tech, Imerys, Eramet, Savannah, CEZ, Finnish Minerals Group), Finnish Government, EU CRMA decisions, trade press (labelled) | company statement / official / trade press |
| Parameters in practice: concentrate grade and recovery (PLS, Mineral Resources), Kwinana output by quarter against its 24,000 t nameplate, Kemerton design ratio and status | company quarterly reports; Western Australian Government; Albemarle EPBC reports and releases | company statement; official |
| The record of 2019 to 2026: Russian hydroxide and EU carbonate exports to Russia, set against the texts of Regulation 833/2014 (Annex XXI exception for 2825 20 00 from April 2022 to April 2026; carbonate covered from October 2022; lithium compounds added to the export ban in December 2023); prices in the customs record; the 2026 rise in hydroxide imports by member state | Comext; consolidated texts and Regulations 2022/1904, 2023/2878, 2026/506 (Publications Office repository) | official statistic; official text |
| Measures at the source: Zimbabwe SI 213 of 2022, the June 2025 announcement of a 2027 concentrate ban (IEA record), the February 2026 suspension; China's technology catalogue amendment of 15 July 2025 | Zimbabwe Government Gazette (reproduction), Ministry of Mines statement (archived copy), IEA policy record, Reuters; MOFCOM spokesman | official text; trade press |
| Modelled lithium content: chemicals, minerals, accumulators (2025) and NMC cathode material (2026), one input moved at a time | formula contents; Argonne design model 2023 (Table 11); VW ID.3 cell teardown (2022); accumulator tonnage from the battery study (same Comext series) | Modelled |

### Disposition of the claims of 29 November 2026

| Claim of the page of 29 November 2026 | Check on 13 December 2026 | Disposition |
| --- | --- | --- |
| Title, deck, chokepoint-map entry (Australia 37% of 2024 output; China 70% of chemicals, IEA estimate; 66% of hydroxide exports by weight) | Unchanged sources; the builder's checks pass | **Supported**; title kept (owner's decision) |
| "Finding." paragraph (extraction against refining; trade split) | As before | **Supported**; kept as "World finding" |
| Gross weight against content table (2022) and the unit paragraph | Unchanged | **Supported** |
| Output history 2003 to 2025, revisions of 2018 and 2024 | Unchanged | **Supported** |
| IEA chemical output table and the three IEA figures for China in 2025 | Unchanged | **Supported** |
| China's feedstock in 2022 (USGS citing a consultancy) and the Modelled gap | Unchanged; labels kept | **Supported** |
| "Spodumene concentrate has no customs code of its own ... national tariff lines that might isolate spodumene ... were not opened" | The HS has none; the EU CN has had 2530 90 40 for lithium minerals since 1 January 2023 | **Corrected** in place, dated |
| Basket table and the 2018 mismatch | World data stop at six digits; unchanged | **Supported** |
| "Lithium carbonate and lithium hydroxide have clean customs codes, 2836.91 and 2825.20" | 2825.20 is "Lithium oxide and hydroxide", two compounds and two forms; EU records show low-value shipments under it | **Corrected** in place, dated |
| Six-market table and the carbonate and hydroxide paragraphs | Unchanged; the EU's own record is now beside it | **Supported** |
| Modelled lithium in Chile's carbonate exports (93%) | Unchanged | **Supported** |
| Low-value hydroxide shipments (Nigeria, Brazil) | Unchanged; the EU record shows a similar case (Switzerland into Spain) | **Supported** |
| United States only paragraph | Unchanged | **Supported** |
| Batteries and prices section | Unchanged; EU unit values added in the episode section | **Supported** |
| Reserves section | Unchanged | **Supported** |
| Measures section: the two IEA statements on China's refining-technology measure, "neither text says that it is in force" | True of the IEA texts; MOFCOM/MOST Announcement 2025 No. 28 restricted lithium extraction and refining technologies from 15 July 2025 | **Qualified**: sentence kept, dated addition |
| Recycling section | Unchanged | **Supported** |
| "What is not measured" | Partly overtaken: lithium minerals can now be separated in EU data; content is still not recorded | **Replaced** by "What is not known" |
| Revision note of 29 November 2026 | Kept | **Supported** (kept as a dated record) |

### Findings of the rebuild

- EU imports of lithium chemicals are small and fell: 8,172 t of carbonate and 3,437 t of hydroxide in 2025, against
  17,919 t and 4,593 t in 2021. Chile leads carbonate in every year; the leading hydroxide origin changed from Russia
  or Switzerland (to 2022) to China (2023, 2024), Australia (2025) and China (2026, 50.9%).
- Russian hydroxide (1,564 t in 2022) ended in May 2024, nearly two years before Regulation 2026/506 removed its
  exception from the import ban; the record does not show why.
- No EU lithium chemical plant publishes an output tonnage. PRODCOM shows German carbonate (12,364 t in 2024, an
  estimate) and no German hydroxide in 2024 or 2025.
- Kwinana produced 37% of its nameplate in the year to June 2026; Kemerton will not restart.
- Modelled: lithium in imported accumulators in 2025 was 8 to 24 times that in imported carbonate and hydroxide.

### Not found or not opened (13 December 2026)

- Output of AMG Bitterfeld, Keliber or any EU refinery; the origin of AMG's feed.
- The operator split and lithium content of Portugal's production (DGEG publishes gross tonnage only).
- The Zimbabwe Gazette copy of SI 57 of 2023 (press reproduction used); any instrument for the 2027 concentrate ban;
  the official text of MOFCOM/GAC 2026 No. 58.
- EUR-Lex refused automated requests; the regulations were read from the Publications Office repository.
- Sibanye-Stillwater, keliber.fi, SEC EDGAR, Felmica, the DERA price monitor and the Australian Resources and Energy
  Quarterly refused automated requests.
- The status of six CRMA recycling projects with lithium among their outputs (GALLICAM, NorthCYCLE, POLVOLT,
  Portovesme, ECO LIFE STYLE, Back to Battery).
- The URL of the Argonne 2023 composition update (the saved copy was read; its address was not recorded).

### Not done

- No estimate of stocks or of the effect of an interruption; the episode is a record, not a model.
- No link between an import declarant and a plant: the declaring member state is not the user.
- No split of the low-value Swiss shipments or of intra-EU arrivals under the mineral line.
