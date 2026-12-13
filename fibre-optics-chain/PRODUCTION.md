# Optical fibre: claim and source audit

Evidence review dated 25 November 2026. The previous public page was an undated overview rendered by a
script from `out/fibre_chain.json`. Its text, evidence file and builder are in version history (the last
commit before this review). The dated source library stays at its own address, unchanged.

Every source below was opened and read on 25 November 2026. The transcribed figures are in
`evidence_inputs.json`. The builder refuses to publish if the USGS model figures do not multiply out, if
the supplier lengths do not reproduce the printed shares, or if a sentence on the page no longer matches
the numbers.

| Previous claim or framing | Source and verification | Disposition |
| --- | --- | --- |
| "~60% of refined germanium is China", labelled measured, attributed to USGS. | The USGS germanium chapter gives no world total and no China share. USGS Open-File Report 2024-1057, table 1.14, estimates 2022 primary production at 210 t, 180 t of it in China (86%). USGS Open-File Report 2026-1018 gives 154 t for 2023 and 77%, on an assumed world total of 200 t. The IEA's 2026 outlook gives 94% (table, 2025) and a chart value of about three-quarters. | **Corrected.** The page gives the range and its basis. |
| "Fibre optics is one of germanium's largest single uses." | USGS lists fibre first among US uses; 40% in the United States (2016, last reported); 30% worldwide in 2020–22 (an industry data provider's estimate quoted by USGS). | **Supported**, with the figures and their dates. |
| "The germanium in a cable is a tiny mass, so this is not a tonnage risk — it is a qualification and single-source risk." | USGS model: 0.0039 g per km of single-mode fibre, 0.19 g per km of multimode; about 5 t in US-made fibre in 2021. No source opened addresses qualification. | **Replaced** by the quantity model. The qualification claim is withdrawn. |
| "Optical fibre is ultra-pure silica with its core doped by germanium." | True of standard fibre (ITU manual; a Sumitomo data sheet for G.652.D fibre). Not true of pure-silica-core fibre, sold for submarine cables since 1988 (Sumitomo) and offered by all three makers of fibre for long submarine systems. | **Qualified.** A section on fibre without germanium in the core is added. |
| "Corning leads and supplies most submarine consortia, alongside Prysmian, YOFC and Sumitomo." | European Commission expert group, Annex, p. 49: only Corning, OFS and Sumitomo Electric make fibre for long submarine systems with repeaters. | **Corrected.** |
| "Corning's 2024 preform-capacity expansion signals how few players hold this stage." | The cited link was a general news page. Not checked. | **Withdrawn.** |
| "4 firms build essentially all the world's submarine cables." | Same Annex, figure 3.3: ASN 33.7%, SubCom 23.7%, NEC 15.1%, HMN Tech 10.2% of cable length deployed in 2020–2024, together 82.7%. Other suppliers of short systems 17.1%, Xtera 0.2%. | **Qualified** to 83% of length, with the period and the source's own word "estimated". |
| ">60% of wet-plant revenue is ASN + NEC + SubCom (2024)", from market-research summaries. | Not checked. The length shares of the same three sum to 72.5%. | **Replaced** by the length shares. |
| "~99% of intercontinental data crosses on subsea fibre." | Not checked in this review. | **Not carried forward.** |
| "ASN — a Nokia division." | Same Annex, figure 3.6: 80% French government, 20% Nokia. | **Corrected.** |
| "HMN Tech — growing via price and Belt-and-Road routes." | Not checked. | **Withdrawn.** |
| "China sits at both ends"; "two chokepoints, one country at both". | China is the largest germanium refiner on every estimate, and HMN Tech built 10.2% of cable length. | **Reduced** to the two figures. |
| Map entry: stage "Preform", holder "US · JP", labelled measured. | No source measures preform shares. A brokerage estimate quoted in the press puts China at 59% of preform output in 2025. The three-firm finding concerns fibre for long submarine systems. | **Restated** as that finding plus the supplier shares, labelled estimate. |
| The page carried `noindex,nofollow` while marked published. | Other published chain pages are indexable. | **Corrected** to `index,follow`. |

## Findings of this review

- **The USGS quantity estimate is almost all multimode fibre**: 4.9 of 4.97 t. It rests on a market
  report's split for North America (54.4% multimode, 35.5% single-mode, 10% plastic).
- **USGS table 1.24 has two slips.** The volume row is labelled cubic metres per fibre-kilometre, and the
  numbers only work as cubic centimetres. The title says fibre "laid" in 2021–22 and the row says
  "manufactured" in 2021. The page uses the mass rows, which are consistent.
- **The loss, recovery and 2.68:1 figures are from the literature** (Licht and others, 2015), quoted by
  USGS. They are not USGS measurements.
- **The IEA's two germanium figures differ** inside one report (94% in the export-control table, p. 39;
  about 74% read from the chart on p. 199). An earlier reading of the same chart for the germanium map
  entry was about 78%. It is a chart reading and the page says "about three-quarters".
- **"Others 17.3%" does not appear in the European report.** The figure shows 17.1% for other suppliers
  and 0.2% for Xtera.
- **The report is not consistent on wording**: cable "deployed", "built" and "installed" are all used for
  the same shares, and the main report speaks of three main suppliers where the Annex has four.
- **Corning's own sheets say "silica core"**, not "pure silica". The pure-silica-core description of a
  Corning product comes from a journal article.
- **OFS and Lightera.** The expert group names OFS; the product page is Lightera's. The link between
  them rests on the OFS website, which redirects permanently to lightera.com (checked 25 November 2026).
- **A draft of this review said no public source gives a world germanium total.** A fact-check found
  the USGS estimate in table 1.14 of Open-File Report 2024-1057. Corrected before publication, and the
  comparison figure now uses it (30% of 210 t).
- **HS 2825.60 holds germanium oxides with zirconium dioxide**, and germanium tetrachloride sits in
  2827.39 with other chlorides. Only national tariff lines separate them.

## Correction, 12 December 2026

| Statement on the page | Source read | Action |
| --- | --- | --- |
| "germanium is in it with gallium, indium, vanadium, niobium and others, and cannot be separated"; coverage note "Germanium cannot be separated." | WCO, HS 2017 and 2022, Chapter 81: 8112.92 is "Unwrought; waste and scrap; powders" under "Other". Combined Nomenclature for 2025 (Regulation (EU) 2024/2522): under 8112 92, "8112 92 21 Waste and scrap", then "Other", with "8112 92 95 Germanium"; "8112 99 40 Germanium" under 8112 99 "Other". Eurostat's text for 8112 92 95: "Unwrought germanium; germanium powders", valid from 1 January 2007. US tariff schedule (2026 Revision 24): "8112.92.07.00 Waste and scrap", "Germanium: 8112.92.60.00 Unwrought, 8112.92.65.00 Other". | **Corrected.** The six-digit code does not separate germanium; the EU and US tariff lines do, for unwrought metal and powders. Waste and scrap stays in a shared line. The paragraph, the coverage note and a dated correction note say so. |
| Dioxide and tetrachloride "classified with zirconium dioxide" and "with other chlorides". | Combined Nomenclature for 2025: "2825 60 00 Germanium oxides and zirconium dioxide"; "2827 39 85 Other" chlorides. European Customs Inventory of Chemical Substances: germanium dioxide (CAS 1310-53-8) is assigned to CN 28256000 and germanium tetrachloride (CAS 10038-98-9) to CN 28273985. US tariff schedule: "2825.60.00.10 Germanium dioxide"; no germanium line under 2827.39. | **Supported, with the line numbers added.** The forms fibre makers consume are outside the EU germanium line. |
| No table of germanium trade. | Eurostat Comext DS-045409, CN 8112 92 95, annual imports of the 27 member states, 2022 to 2025, data updated 13 November 2026, extracted 12 December 2026. | **Added.** One table: imports from outside the EU by declared origin and by importing member state. Totals: 13.29 t (2022), 11.52 t (2023), 20.34 t (2024), 8.31 t (2025); EUR 14.9 m, 13.4 m, 29.3 m and 20.2 m. China's share of the tonnage: 87%, 94%, 89% and 53%. |

Limits of the new table. It is germanium metal and powder of any purity, by net mass, and declared values per kilogram vary widely between rows. It is not the dioxide or tetrachloride used for fibre, and germanium inside imported fibre, preforms or other goods is not counted. Arrivals from other member states are not shown: several of those records carry tonnages far out of line with their values. US import figures under the US lines were not retrieved.

Files: `fetch_comext_germanium.py` (network, run by hand) writes `comext_germanium.json`; `record_fibre.py` checks that origins add exactly to the extra-EU total, that member states add to it within rounding, and that each sentence about the table still holds. The note for 811292 in `extract_baci.py` and in the stored extract `out/fibre_trade.json` was reworded to match; the extract's figures are unchanged.

## What the screen is

A sensitivity calculation, labelled Modelled on the page. It multiplies the two USGS per-kilometre
figures by an assumed 500 million kilometres of fibre at different multimode shares, and applies the
2.68:1 ratio. The comparison figure is 30% of the USGS estimate of 210 t of primary germanium. The world length is implied by USGS-quoted figures for 2021 (495 and 512 million) and is
not a published statistic.

## Not done

- No measured world germanium production figure exists to test the model against. The page uses the USGS estimate of 210 t for 2022.
- No multimode share of world fibre output.
- No share of pure-silica-core fibre.
- No fibre or preform output by country from a statistical source.
- The Heraeus cladding-tube material and Corning's standard single-mode core dopant were not confirmed from a document that could be opened.
- Revenue shares and order books for submarine systems were not checked.

## Rebuild of 13 December 2026

The page was rebuilt on Europe's own records. Every source below was opened on 13 December 2026 and
saved outside the repository; every quotation in `evidence_inputs.json` and `data/plants.json` was
checked by script against the saved text. The builder now reads only files in this folder and stops
when a sentence no longer matches the data.

### What was added, and from which evidence

| Added | Evidence |
| --- | --- |
| EU-27 imports of germanium metal (CN 8112 92 95) by declared origin 2019 to 2025 and January to September 2026; by importing member state; monthly from January 2022; exports by destination; value per kilogram. | Eurostat Comext DS-045409, data updated 13 November 2026 (`fetch_comext_lines.py`, `data/ge_metal_imports.json`). Origins add exactly to the published totals; the twelve months of each year agree with the annual figure. |
| The export controls as dated quotations: announcements 2023 No. 23 (in force 1 August 2023, with China's own codes for the dioxide and tetrachloride), 2024 No. 46, 2025 No. 72 and 2026 No. 59 of China's Ministry of Commerce. | Chinese texts as published, re-read 13 December 2026; English renderings made for the page and marked as such. |
| China's export statistics after the first control and for January to September 2023 to 2025, with destinations; a mirror check of China's reported exports to Belgium and Germany against the two member states' records. | USGS Minerals Yearbook 2023 (germanium) and Mineral Commodity Summaries 2026. The mirror is a computation (share times total) and is labelled so. |
| Germanium dioxide inside CN 2825 60 00, estimated cell by cell from declared values (Modelled; threshold EUR 500/kg, range EUR 200 to 1,000); high-value cells of CN 2827 39 85 and CN 2812 19 90 as upper bounds; arrivals from other member states at the same values. | Comext cells (`data/ge_compound_lines.json`). The low-value rule is the one USGS states for the US basket line; germanium in GeCl4 (33.86%) from a producer's data sheet. |
| EU sold production of unwrought germanium, of germanium oxides with zirconium dioxide, of fibre and of cable, with Eurostat's flags; EU trade in fibre and cable. | Eurostat PRODCOM and Comext through the shared data layer (`pull_europe_own.py`, `data/europe_own_extract.json`). |
| A register of 16 plants (germanium refining, preform and fibre, submarine cable) with capacity and output in separate columns and the kind of source. | Company documents, an Italian ministry record, a law-firm release and marked press items (`data/plants.json`, with the quotations). |
| Germanium per kilometre on three published bases, and the fibre-length records. | USGS OFR 2024-1057; Sensors 24(15) 4857 (SMF-28, 3.67 mol% GeO2, cited by the authors, not measured by them); Centre for WTO Studies brief, table on page 6 (0.015 g GeCl4 incorporated per fibre-km); CRU estimates quoted in YOFC annual reports and by CRU; NBS optical-cable output through a private research website; METI statistics through the Japan Statistical Yearbook. |
| Derived counts of submarine cable systems by supplier, ready 2020 to 2024 and planned. | TeleGeography Submarine Cable Map public data, read one record at a time; the map citation page was read for the licence (references to the public maps under CC BY-SA 4.0; the underlying databases are for subscribers). Only counts are kept in the repository. |

### Disposition of every claim of the page of 12 December 2026

| Claim on the page of 12 December | Disposition |
| --- | --- |
| Finding: USGS puts germanium at 0.0039 g/km (single-mode) and 0.19 g/km (multimode), about 49 times as much. | **Qualified.** Kept in a labelled illustration; the single-mode figure now stands beside two other published bases (0.0051 and 0.0060 g/km). |
| Finding: US fibre made in 2021 contained about 5 tonnes, nearly all multimode. | **Moved** to the illustration of the USGS model of US fibre; no longer a finding. |
| "The core glass is 4% germanium dioxide, or 2.8% germanium" (USGS assumption). | **Qualified.** A peer-reviewed article cites 3.67 mol% for SMF-28, which is 6.2% by mass; shown as a second basis. |
| China's share of refining between about three-quarters and 94%; USGS 210 t for 2022 with its country split; 154 t, 77% and 262 t of capacity for 2023; IEA 94% and a chart reading of about three-quarters. | **Supported**, kept in the section on world supply. |
| IEA: a Korea Zinc refinery of 54 t could double diversified supply, "consistent with" 30 t outside China. | **Qualified.** The IEA statement is kept; the comparison of planned capacity with estimated output is withdrawn. |
| Process rates 8–15% incorporated, 80–95% recovered, 60% recycled (a 2015 study, via USGS); 2.68 t primary per tonne contained; 13.3 t for the United States. | **Supported** as literature figures. The incorporated share now gives the input range of the Modelled table, labelled as resting on one 2015 study; 2.68 and 13.3 are **moved** to the illustration. |
| Fibre took 40% of US use (2016) and 30% of world use (an industry provider). | **Supported**; USGS (about a third, 2019) and the French observatory (33%) added. |
| World screen: 500 million km of fibre a year at multimode shares of 0, 5, 10, 25 and 60.5%; implied world length 495 and 512 million km. | **Replaced** by CRU's estimates of world cable demand (492 to 549 million fibre-km, 2017 to 2025) and national statistics. The multimode share is no longer assumed; each percentage point is given as about 1 tonne. |
| Comparison figure of 63 t (30% of 210 t), the multimode share of about a fifth that would match it, and "cannot be reconciled". | **Replaced.** Fibre use on published shares and the USGS range is 30 to 67 t; single-mode input on the three bases is 14 to 41 t, which overlaps the lower end once the incorporated share is counted. |
| Licensing from August 2023; December 2024 "ruled out" exports to the United States; suspension through 27 January 2027. | **Supported** with the dated texts quoted; reworded to the notice's "in principle not licensed". |
| USGS price and trade table (prices, US imports, China's exports January to September). | **Moved** to the appendix, with the dioxide price added; China's exports and the prices are also in the text. |
| China's exports fell from 36,656 kg to 7,520 kg; 2025 destinations; price from USD 1,392 to 4,100; US metal imports down 67%. | **Supported.** |
| European prices about three times Chinese domestic prices (IEA). | **Supported.** |
| Quapaw makes GeCl4 for fibre; 9.8 to 13.7 t of germanium a year reported to the EPA in 2016 to 2019. | **Supported**, moved to the appendix with "the latest years published". |
| US dioxide from Belgium 57% and Canada 37%; metal from China 41%, Belgium 27%, Germany 25%. | **Supported**, appendix. |
| Pure-silica-core section (ITU manual, Sumitomo, Lightera, Corning, Morana and others, IEA, G.654). | **Supported**, unchanged in substance. |
| ITU manual on multimode fibre in premises cabling. | **Supported**, moved to the section on fibre length. |
| "No free, authoritative source gives world fibre output by country." | **Qualified.** China (NBS, through a third party) and Japan (METI) publish national series; no world statistic exists. |
| Brokerage estimate: China 59% of preforms, 57% of fibre, 47% of cable (2025). | **Supported** as a reported estimate, not used in calculations. |
| Sumitomo: about 400 million km of world output in 2018. | **Supported.** |
| Expert group: only Corning, OFS and Sumitomo Electric make fibre for repeatered systems; no European manufacturer can match their ultra-low-loss fibre. | **Qualified.** OFS (now Lightera) states that its Danish site makes sub-sea fibre; the page says so beside the group's statement. |
| Four suppliers built 83% of cable length 2020–2024; the shares; HHI at least 2,031; ASN 80% French State, 20% Nokia. | **Supported.** The map counts give 93% of named length for the same four, and ASN 133.9 thousand km against the group's 131.5. The date of the State's purchase (31 December 2024) is added from Nokia's release. |
| Vessels: 53, of which 24 laying and 29 repair; SubCom and ASN own half of the laying vessels. | **Supported.** |
| Abels and Babić (2026) on state intervention in supply. | **Supported.** |
| Paragraph on six-digit codes; paragraph on national lines; correction of 12 December; EU table under CN 8112 92 95. | **Supported.** The correction and its table are kept as filed (the table sits in the appendix under its own heading and anchor); the national-lines text is extended with 8112 92 21, 8112 99 40, China's codes and 2812 19 90. |
| BACI world trade table. | **Moved** to the appendix: it answers nothing about Europe. |
| "What remains open": four quantities. | **Replaced** by "What is not known", after the searches recorded below. |
| Chokepoint entry. | **Updated**: `mechanism` unchanged (capability); `physics`, `share` and `control` rewritten from the reviewed figures; `conf` stays "estimate". |

### Findings of the rebuild

- **EU imports of germanium metal fell from 20.3 t (2024) to 8.3 t (2025)**; China's share of the mass fell from 89% to 53%. China-origin mass fell 13.7 t and other origins added 2.5 t. The fall is almost all Belgium (15.5 t to 2.0 t of China origin); Germany's China-origin imports stayed near 2.3 t.
- **Mirror check.** USGS's shares of China's January to September 2025 exports give about 1,955 kg to Belgium; Belgium recorded 1,973 kg of China-origin imports. Germany recorded 1,569 kg against the same computed 1,955 kg.
- **Germanium dioxide and tetrachloride barely appear in EU trade.** About 0.6 t of the 14,120 t oxide line in 2025 is priced like germanium dioxide (up to 10.8 t at EUR 200/kg), while the United States imported 11 to 17 t of germanium in dioxide a year. Arrivals between member states at those values are also small. How GeCl4 reaches EU fibre plants is not visible in the published record.
- **German PRODCOM germanium** (11.8 t in 2025) is valued at EUR 82/kg, far below the metal price: flagged, not explained.
- **Poland's PRODCOM cable figure for 2025** (144,560 t) is 3.9 times its 2023 figure and most of the EU total: flagged, not explained.

### Not found or not opened (13 December 2026)

- The NBS database (HTTP 403); the Chinese series is taken from a private site that cites NBS. KOSIS (Korea), US Census (key needed) and SEC EDGAR (HTTP 403) were not read.
- No company publishes germanium per km of its fibre or the GeO2 content of its core; no direct measurement of a G.652 core was found in an open document.
- No multimode share or pure-silica-core share of fibre output, in any country or the world.
- No current capacity or output in fibre-km for Douvrin, Eindhoven, Brøndby, Mszczonów or Zaczernie; no germanium tonnage from Umicore; the status of the Langelsheim site after 2021 not found.
- Whether trade in germanium compounds between member states is published under confidential codes was not checked.

### Not done (13 December 2026)

- The world screen of 25 November was not kept: its two assumed inputs (500 million km, the multimode share) are replaced by records or stated as unknown.
- No tonnage of germanium inside imported fibre and cable: EU imports are recorded in kg, not fibre-km. The page gives the rate per 100 million fibre-km instead.
