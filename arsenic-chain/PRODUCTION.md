# Arsenic: claim and source audit

Evidence review dated 29 November 2026. The previous public page was an undated overview rendered by a
script from `out/arsenic_chain.json`. Its text, evidence file and builder are in version history (the last
commit before this review). The dated source library stays at its own address, unchanged.

Every source below was opened and read on 29 November 2026. The transcribed tables and quotations are in
`evidence_inputs.json`; the Chinese texts are given in the original with a translation made for this note.
The builder refuses to publish if a USGS table's country rows do not add to its printed world total within 2.5%,
if World Mining Data's rows do not add to its total, or if a sentence on the page no longer matches the numbers.

| Previous claim or framing | Source and verification | Disposition |
| --- | --- | --- |
| Page title (HTML): "The poison that's also a semiconductor". | Format of the old overview. | **Replaced** by the measured heading. |
| Page description (HTML): "High-purity arsenic is half of gallium arsenide (radar/RF/LED chips); it's a toxic by-product of copper/gold smelting nobody wants to make - China's share fell 72->40% as Peru rose." | See the rows below for each part. | **Corrected.** |
| Eyebrow "Product-chain pilot · the poison in the chip". | Format of the old overview. | **Replaced** by "Arsenic · Research note". |
| Headline: "The poison that's also a semiconductor — and nobody wants to make it". | No source read describes producers' wishes. USGS MCS 2026 gives output of arsenic trioxide by country and capacity of 81,000 t against 61,000 t of output in 2025. | **Replaced** by a heading that states Peru's 2024 share of trioxide output (USGS) and China's share of metal exports by weight (BACI). |
| Deck: "Arsenic is notorious as a poison". | No toxicity figure or statement in the USGS, BGS or Commission sources read. | **Not carried forward.** |
| Deck: "high-purity arsenic is half of gallium arsenide". | USGS MCS 2026: "High-purity (99.9999%) arsenic metal was used to produce gallium-arsenide (GaAs) semiconductors". The proportion is not stated in any source read. | **Qualified**: the use is quoted; "half" is not carried forward. |
| Deck: GaAs is "the compound semiconductor behind radar, satellite links, high-speed and RF chips and many LEDs". | USGS MCS 2026 lists aerospace, biomedical, military, mobile, optoelectronic, photovoltaic, satellite and wireless uses; MYB 2021 names infrared and other LEDs and microwave integrated circuits. Radar is not named in the sources read. | **Qualified**: the USGS list is quoted; radar **Not carried forward**. |
| Deck: "It is not mined for itself — it is a toxic by-product of copper and gold smelting". | USGS MCS 2026: recovered from copper, gold and lead smelter flue dust and from roasting arsenopyrite; in Morocco from cobalt-arsenide ore at Bou Azzer; in China from orpiment and realgar from gold mines. Commission 2023: "a by-product, mainly of copper, zinc". | **Qualified**: by-product of copper, gold, lead and cobalt ores (zinc per the Commission); lead, cobalt and roasted ore added. |
| Deck: producers "would rather not make at all, which is exactly what makes its supply awkward". | No source read. MYB 2021 says residues "may have been stockpiled for future treatment or disposal". | **Withdrawn**; the USGS statement on residues is quoted instead. |
| Byline: "copper/gold ore ≠ by-product arsenic (toxic flue dust) ≠ high-purity As ≠ GaAs chips · alloys · (legacy wood preservative)". | Old format. | **Replaced** by the standard evidence-review byline. |
| Correction box: arsenic "is captured, as arsenic trioxide, from smelter flue dust". | USGS MCS 2026 (flue dust, roasting). | **Supported**, quoted. |
| Correction box: "producers minimise it because it is toxic and hard to dispose of, so supply is driven by base-metal output and pollution rules, not by arsenic demand". | No source read measures what sets output. | **Withdrawn.** |
| Correction box: "the small high-purity fraction is essential: it makes gallium arsenide (GaAs) chips for radar, RF and communications". | USGS MCS 2026: "no effective substitutes exist for GaAs" in many defence applications; it also reports a move from GaAs to gallium nitride in some transistors. The size of the high-purity fraction is not published. | **Qualified**: both USGS statements quoted; "small fraction" not measured. |
| Correction box: "China's share of production has fallen sharply as Peru's has risen". | China's figure is 24,000 t in every USGS table read (25,000 t for 2015-16 and, in the 2024 yearbook tables, for 2021-22). USGS's first estimates for 2019 and 2020 (MCS 2020, 2021) had no row for Peru ("reported no production in recent years"); MCS 2022 added Peru at 27,000 t. On the latest tables China's share was 36% in 2019 and 36-46% in every year since. | **Corrected.** The fall is a change in the count, not in China's output. |
| Stat: "GaAs — high-purity arsenic makes gallium-arsenide chips — radar, RF, satellites, LEDs". | As above. | **Qualified.** |
| Stat: "by-product — recovered from copper and gold smelting flue dust — not mined". | As above. No source read names a mine worked for arsenic as its main product; ores carrying arsenic are mined (Bou Azzer cobalt-arsenide; gold mines in Sichuan). | **Qualified.** |
| Stat: "reluctant supply — toxicity means producers minimise output — supply is unwanted, not scaled". | No source. | **Withdrawn.** |
| Stat: "China 72→40% — China's share of production fell as Peru's rose to the lead". | See the correction-box row. The 72% and 40% are China's share in the first estimate for 2019 (MCS 2020: 24,000 of 33,000 t, 73% on the printed total) and for 2021-23. | **Corrected.** |
| History title: "China fell, Peru rose, 2019 → 2023". | As above. | **Replaced** by a chart of China's share as first published and in the latest USGS tables, 2019-2025. |
| History note: "BGS/USGS mine/production, from the atlas's own data"; "China's share of arsenic production dropped from ~72% toward ~40% as tighter pollution controls curbed output". | The series in `out/mined_years.json` is the latest year of each USGS summary edition (it reproduces 72, 75, 40, 39, 40 for China and 0, 0, 46, 46, 45 for Peru). No source read reports pollution controls cutting China's output. BGS gives Peru 24,915 t for 2019. | **Corrected**; the pollution-control explanation is **Withdrawn**. |
| History note: "Peru — where arsenic is a by-product of large copper smelters — rose to the lead". | No source read names Peru's producing plants or their host metal. Peru leads in every USGS edition that lists it. | **Qualified**: Peru's lead is supported; the copper-smelter attribution is **Not carried forward**. |
| History note: "a rare case where a share fell because a country wanted to make less of a toxic material". | No source. | **Withdrawn.** |
| History series: China 72, 75, 40, 39, 40; Peru 0, 0, 46, 46, 45; Morocco 18, 17, 12, 11, 13 (2019-2023). | Peru's zeros are "not listed", not zero output. Latest USGS tables: China 36, 46, 45, 44, 38%; Peru 52, 36, 39, 44, 50%. | **Corrected.** |
| Hop 1: "copper and gold ores containing arsenic — Peru, China, Morocco". | Morocco's arsenic comes from cobalt-arsenide ore (USGS). | **Qualified.** |
| Hop 2: "arsenic trioxide recovered from smelter flue dust — a toxic by-product". | USGS MCS 2026. | **Supported** (toxicity **Not carried forward**). |
| Hop 3: "refined to semiconductor-grade arsenic for compound chips". | USGS: 99.9999% metal for GaAs, InAs, InGaAs. No source gives where high-purity metal is made or how much. | **Supported** for the use; location not measured. |
| Hop 4: "gallium-arsenide chips, lead/copper alloys; legacy wood preservatives (declining)". | USGS MCS 2026 (US only): herbicides, insecticides and wood preservatives "more than 80%" of domestic use in 2025; CCA for "primarily nonresidential applications"; metal in bearings, lead shot, wheel weights and battery grids. "Declining" not measured. | **Qualified**: uses quoted and marked US-only; "legacy" and "declining" **Not carried forward**. |
| Section 1 heading "1 · A by-product no one is trying to grow". | Teasing heading. | **Replaced** by headings that state the finding or name the subject. |
| Panel "Why supply is awkward" (big word "reluctant"): "letting it escape would be an environmental disaster"; "Producers therefore make arsenic they do not especially want, and tighter pollution rules — as in China — push them to make less. Supply is set by base-metal smelting and regulation, not by demand". | No source read. | **Withdrawn.** |
| Panel note "USGS Arsenic 2026." | Unspecific. | **Replaced** by named editions and tables. |
| Panel "The map shifted for an unusual reason": "China long dominated arsenic, but its share fell from around 72% toward 40% as environmental controls tightened, while Peru rose to the lead on the back of its large copper smelters"; flag "share fell by choice, not loss". | See the correction-box and history rows. | **Withdrawn.** |
| Section 2 heading "2 · The semiconductor half". | Teasing heading. | **Replaced.** |
| Panel "Half of gallium arsenide": GaAs "handles high frequencies and power better than silicon"; used in "radar and electronic-warfare systems, satellite and 5G radio front-ends, and many LEDs and laser diodes". | MYB 2021: GaAs "generate less signal noise than other semiconductor materials", useful "in weak-signal amplification applications such as wireless communications"; 5G revenue (MYB 2021, MCS 2025); LEDs (MYB 2021); GaAs-based infrared laser diodes (MCS 2026). Power, radar and electronic warfare not in the sources read. | **Qualified**: USGS wording used. |
| Panel: "arsenic pairs directly with the gallium chain"; note "USGS gallium/arsenic." | USGS MCS 2026 gallium: GaAs wafer imports to the US an estimated $120 million in 2025. | **Supported**; link to the gallium study kept, with the named USGS chapter. |
| Section 3 "The uses it is losing" / "Out of wood, into electronics": "Historically most arsenic went into chromated-copper-arsenate wood preservative, now banned or phased out for residential use in many countries on health grounds". | USGS MCS 2026 (US only): CCA used for "primarily nonresidential applications"; herbicides, insecticides and wood preservatives still more than 80% of US use. No source read covers regulation outside the United States. | **Corrected**: the US figure shows the bulk use has not gone; the regulatory claim **Not carried forward**. |
| Section 3: "arsenic's remaining demand tilts toward the high-value electronic and alloy uses — a smaller, more strategic footprint for a material the world is otherwise trying to use less of"; flag "a shrinking, more strategic use". | No world end-use figure found. Commission 2023 lists semiconductors and alloys as selected uses, without shares. | **Withdrawn.** |
| Trade intro: "BACI carries arsenic (280480), but ... semiconductor-grade high-purity arsenic and the GaAs it makes — is not separable from the bulk toxic material". | HS 2804.80 holds the element at any purity (WCO). GaAs is not in 2804.80 at all: it falls under 38.18 or 2853.90 (WCO note 8; US tariff; Chinese reference codes). 2024 average customs values: China US$1.32/kg, Japan US$93/kg, Germany US$152/kg. | **Corrected**: purity not separable (supported); GaAs recorded elsewhere. |
| Trade intro: "much arsenic trioxide is handled under hazardous-material rules that trade data reflects poorly". | Arsenic trioxide is not in 280480; it sits in the basket HS 281129 (305,162 t world exports in 2024, about 5 times world trioxide output). Peru, the largest producer, records a few tonnes a year at most under that code. Hazardous-material rules not in any source read. | **Replaced** by the code-by-code reading. |
| Trade intro: "Read the shares below as the coarse arsenic trade only." | The page now gives trade by weight and value for six markets. | **Replaced.** |
| Method table: Source, Character, Use, Trade rows ("China 72->40%, Peru rose"; "reluctant supply — made less by choice"; "tilting from bulk toxic use to strategic chips"; "high-purity/GaAs grade not separable"). | As above. | **Not carried forward**; the method is in README.md. |
| Sources: USGS MCS 2026 arsenic; BGS World Mineral Statistics download page; "USGS — gallium arsenide (GaAs) semiconductor context" (MCS 2026 gallium); CEPII BACI. | All opened. The BGS data were read through its OGC API ("production of white arsenic"). | **Supported**, with exact documents; seven USGS editions, five yearbook tables, World Mining Data, the Commission's 2023 study, US Census, Eurostat, WCO and Chinese announcements added. |
| Related links: gallium, copper, silicon-chip chains. | Kept; cobalt chain added (Moroccan output is from cobalt-arsenide ore). | **Supported.** |
| Chokepoint: product "GaAs chips · alloys"; stage "Recovery (by-product)"; mechanism "byproduct"; physics "A by-product of copper/gold smelting — recovered from toxic flue dust, not mined; supply bounded by the host and by nobody wanting to make it"; holder "Peru · China"; share "—"; control "—"; conf "measured". | As above. | **Replaced** with reviewed figures: Peru 50%, China 38% of arsenic trioxide output (2024, USGS estimates); China 81% of HS 280480 exports by weight (2024). Mechanism "byproduct" kept: every source read describes arsenic as recovered from other ores. Control: none found on arsenic; GaAs licence (Announcement 2023 No. 23). Conf "estimate": USGS marks all the output figures as estimates. |
| Accent colour "#5a6a4a". | Design of the old overview. | **Not carried forward.** |
| Confidence tags "measured" on stats, panels and history. | The output figures are estimates (USGS). | **Corrected.** |
| Trade-extract boundary in `out/arsenic_trade.json`: "Semiconductor-grade high-purity arsenic and the GaAs it makes are not separable from the bulk toxic material." | GaAs is not in the code. File left unchanged as instructed. | **Replaced on the page** by a boundary written in `evidence_inputs.json`. |
| Value chains card (not edited here): "China's share fell from ~72% to ~40% as Peru rose"; producers "reluctant to make" it. | As above. | **Corrected** in the proposed card text sent with this review. |

## Findings of the review

1. USGS estimates Peru at 50% and China at 38% of the 62,500 t of arsenic trioxide (gross weight) produced in 2024,
   and 49% and 39% in 2025. BGS (white arsenic) and World Mining Data give Peru 50% and 51% for 2024; the
   Commission's 2023 study gives China 44% and Peru 40% for 2016-2020.
2. China's figure is an unchanged estimate (24,000 t; 25,000 t in a few tables). The old "72% to 40%" fall is the
   effect of adding Peru to USGS's table in the 2022 edition; on the latest tables China's share has been 36-46% since
   2019. Peru's own figures are revised by thousands of tonnes between editions (2020: 27,000 to 19,014 t).
3. No agency reports arsenic metal output by country. In trade (HS 280480, 2024) China shipped 81% of the weight and
   33% of the value; Japan's and Germany's exports averaged US$93 and US$152 a kilogram against China's US$1.32.
4. By weight, the United States and Japan bought 95%, South Korea and India over 99% of their arsenic from China; the
   EU 67% in BACI (31% from Malaysia) but over 99% in Eurostat, which records no Malaysian imports. By value, Japan
   bought 82% from Germany.
5. Arsenic trioxide has no six-digit code (basket HS 281129). Peru records a few tonnes a year at most under it. In
   US records China supplied 72% of trioxide imports in 2024 and 81% in 2025, while Morocco went from 35% (2020) to
   none; in the EU line shared with sulphur trioxide Morocco had 59% (2024) and 95% (2025). China's announcements read
   control gallium arsenide and InGaAs, not arsenic.

## Consistency with the atlas store

The atlas's data page gives Peru 51% for 2024 from World Mining Data (labelled mine production) and 50% from BGS (its
refined column). This review reproduces both (Peru 32,028 of 62,768 t; 32,028 of 63,568 t listed by BGS) and the
builder stops if they drift. The page leads with the USGS figure (50%, 31,000 of 62,500 t) because USGS names the
product and unit, covers 2025 and prints capacity; World Mining Data does not state the product or stage, and its
Peru figure is BGS's white-arsenic figure. The store's EU import shares for CN 2804 80 00 (China 85.91% by value,
99.8% by weight, 2024) are reproduced from Eurostat and checked by the builder. The store's `mined_years.json`
series for arsenic (China 72, 75, 40, 39, 40%) is the first-estimate series this page shows to be a change of
coverage; that file is not edited here.

## Not found or not opened

- USGS Minerals Yearbook 2022 arsenic text (HTTP 404 at the expected address; its advance tables were read) and any
  full yearbook text after 2021.
- A source naming Peru's producing plants, their host metal, or where Peru's arsenic trioxide goes after production.
- Any production figure for arsenic metal or high-purity arsenic by country.
- Peru's own ministry statistics; China's customs records; Japan's, Korea's and India's customs records.
- China's full dual-use export control list (only the announcements listed were read).
- The market reports USGS cites for GaAs production shares (Maia Research, Strategy Analytics).
- Any source for arsenic's toxicity, CCA regulation outside the United States, or a world end-use split.

## Not done

- World trade for 2025 and 2026 (BACI ends in 2024); the US and EU records for 2025 are used instead.
- BACI's HS 281129 basket was not split; arsenic trioxide is read only in national tariff lines.
- Gallium arsenide trade by origin is left to the gallium study.
- No reconciliation of BACI's EU-Malaysia flow with Malaysia's own export declaration was attempted.
