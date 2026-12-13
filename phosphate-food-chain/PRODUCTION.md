# Phosphate chain: claim register

## Rebuild of 13 December 2026

The note was rebuilt on data. It now measures the EU's phosphorus at all three stages (rock, phosphoric acid, finished
fertiliser) in tonnes of P2O5, splits the customs baskets, registers the EU's own mine and plants with output kept apart
from capacity, and replaces the assumed DAP scenario with the record of 2021 to 2023. Every number on the page is
computed by `record_phosphate.py` from `data/` and `evidence_inputs.json`; the builder stops when a sentence no longer
matches.

### What was added, and from which evidence

| Added | Evidence |
| --- | --- |
| Nutrient balance 2019 to 2025: Finland's mine, rock, acid and finished imports in P2O5; 87% to 92% of new P2O5 mined outside the EU (2019 to 2023, Modelled); rock import dependence 83% (2019) to 70% (2023). | Comext DS-045409 (update of 13 November 2026) with the measured kg P2O5 of 2809 20 00 and heading 3103; USGS Minerals Yearbook 2023, Table 10 (national grades, Finland's P2O5); FAOSTAT default factors (methodological note, July 2025, p. 4). |
| Explanation of FAOSTAT's 38.8%: FAOSTAT production counts fertiliser made in the EU from imported rock and acid; finished fertiliser is 38.5% to 49.2% of imported P2O5. | FAOSTAT RFN bulk file of 29 July 2026 (EU-27 and EU-27 excluding intra-trade). |
| The filed "Other finished" row split into its six CN8 lines, with origins, unit values and P2O5. | Comext, 2024. |
| Ground and unground rock apart, with different leading origins (2021: Algeria for unground, Russia for ground). | Comext. |
| Measured P2O5 content of acid and superphosphates by origin, tested against FAO defaults; rock grades by origin. | Comext supplementary unit N; USGS Table 10; BREF 2007, Table 5.2. |
| Imports by member state (rock, acid, DAP); Lithuania's rock imports by origin. | Comext by importing member state. |
| Plant register: Siilinjärvi (mine, acid, fertiliser), Lifosa, Prayon Engis, Thermphos, Aliphos, Estonia, projects; capacity and output in separate columns; the 17 acid plants of 2007 with status today. | Yara notice 1/2026 (company), USGS (official estimates), PRODCOM (official), Argus, LRT, DutchNews, Le Journal des Entreprises (press), BREF 2007 Table 5.1 (official). |
| Sold production 2019 to 2025: acid (EU, Finland), superphosphates, DAP and MAP (EU, Lithuania), NPK. | PRODCOM DS-059358 and DS-059367. |
| Record of 2021 to 2023: World Bank prices; measures by CN line with exact quotations; DAP by half-year and origin; Belarus and Russia lines; farm use (FAOSTAT and Eurostat by member state); Commission and consultancy statements. | World Bank Pink Sheet (2 December 2026); EUR-Lex texts of Regulations 2021/1030, 2022/355, 2022/576, 2022/2465, 2025/1227 and consolidated 833/2014 (27 November 2026); Russian Resolution 1910 (legal database reproduction); Comext monthly; Eurostat aei_fm_usefert; COM(2022) 590; Fertecon (2025). |
| Uses outside fertiliser, feed phosphates, phosphorus inside traded feed and food, batteries. | SCRREEN2 factsheet (2024); Comext 2835 25 and 2835 26; Fertecon (2025) citing van Dijk et al. (2016); IEA (2025); JRC (2023). |

### Disposition of every claim of the note filed on 25 November 2026

| Claim of the filed page | Disposition |
| --- | --- |
| Finding: Morocco 68.5% of reserves and 14.4% of 2025 mine output (USGS). | **Supported.** Kept in the section on world reserves. |
| Finding: Moroccan origin 28.4% of EU rock imports and 57.8% of DAP imports by net product mass, 2024. | **Supported** and **Qualified**: rock is now shown as two lines with different origins and in P2O5; the filed text is in the archive. |
| "Reserves, mine output and import origins describe different dependencies." | **Supported.** Kept. |
| Phosphorus essential to plants; soil stocks and domestic rock reserves could soften a disruption (Barbieri et al.). | **Supported.** Kept in the opening paragraph. |
| USGS 73 billion tonnes of reserves, 250 Mt of 2025 output; China 44.0% of output, 4.7% of reserves; no imminent shortage; definition of reserves. | **Supported.** Kept. |
| Western Sahara labelling and Bou Craa 800 Mt. | **Supported.** Kept. |
| Reserve HHI 4,784 to 4,786; mining HHI 2,382. | **Supported.** Kept. |
| Reserves chart (PNG). | **Replaced** by an inline chart of the same five countries and values. |
| EU product-group table (six groups, 2024 tonnes, top origin, HHI 2023 and 2024, unnamed share). | **Replaced.** "Other finished" merged six lines and is split; rock merged two lines with different origins and is split; HHI by product mass is not carried forward. The table is kept unchanged in the archive. |
| Origins concentration chart (PNG). | **Not carried forward.** Its values are in the archived table. |
| "The customs origin of a finished fertilizer cannot identify the source of its rock." | **Supported.** Restated: origin is the declared origin of the good. |
| "Product tonnes do not measure nutrient tonnes"; grade illustration of 442,333 or 458,135 t of elemental P in DAP and MAP. | **Replaced.** P2O5 is now measured where customs carries it and Modelled with stated factors and a one-at-a-time range elsewhere. |
| "Adding flows across stages can count the same phosphorus twice." | **Qualified.** The balance adds imports at three stages, which do not count each other twice at the border; the EU's own processing is not added. Exports are shown, not subtracted. |
| FAOSTAT table 2023 and 2024; net imports / apparent supply 30.9% and 38.8%; unallocated gap. | **Supported** as FAOSTAT figures and **Qualified**: the ratio measures dependence on imported finished fertiliser only; the page sets it beside the share of P2O5 mined outside the EU and explains the difference. Extended to 2020 to 2024. |
| Balance chart (PNG). | **Not carried forward.** Values in the FAOSTAT table. |
| Modelled DAP interruption: half of Morocco's 2024 DAP lost (462,305 t), replaced at 0%, 50% or 100%. | **Replaced** by the record of 2021 to 2023 (prices, measures by line, trade by month and member state, farm use). The inputs were assumptions; no record supports the rates. Kept in the archive. |
| DAP scenario chart (PNG). | **Withdrawn** with the scenario. |
| World BACI table, five products by value, leading exporter. | **Supported** and **Qualified**: moved to an appendix that says it measures no importer's exposure. |
| "Processing capacity and spare supply would need independent evidence." | **Replaced** by the plant register and sold-production series; spare capacity is still not measured. |
| Policy paragraph (diversification, inventory, recovery; effects open). | **Not carried forward** on the live page (kept in the archive). No evidence on the page tests it. |
| Chokepoint block (geological; Morocco reserves). | **Supported** and kept unchanged. The evidence adds that the EU's dependence runs through imported rock and acid as well as finished fertiliser. |

### Findings of the rebuild

- On a P2O5 basis, 87% to 92% of new phosphorus entering the EU in 2019 to 2023 was mined outside it (Modelled).
- Finished fertiliser was 38.5% to 49.2% of imported P2O5; FAOSTAT's 38.8% counts the rest, once processed in the EU, as EU production.
- Lithuania's DAP output (PRODCOM) fell from 658 kt (2019) to 85 kt (2023) and returned to 443 kt (2025), with its rock imports.
- No EU measure covered rock, acid, superphosphates, DAP or MAP before Regulation (EU) 2025/1227, which still leaves rock, acid, superphosphates and PK out.
- FAO's default of 20% for other phosphatic fertilisers is below every measured year (27% to 37%); Moroccan superphosphates measured 38.8% in 2024 against the default 46%.

### Not found or not opened

- IFASTAT (membership needed); the Commission's fertiliser data portal; the Fertilizers Europe plant map (image only).
- Official Chinese texts on fertiliser export inspections (2021) and quotas (2022); only press reports.
- Annual reports of Grupa Azoty, EuroChem, Fertiberia, Agropolychim, ICL (acid capacity, rock origin).
- Finland's P2O5 output in 2024 and 2025 in an official table.
- OCP's stated share of European phosphate fertiliser (regulator-approved prospectus): not used, its address was not kept.

### Not done

- Rock grade as shipped: national mine grades are used.
- Stocks; mirror trade; re-exports through Belgium and the Netherlands.
- The Eurostat gross nutrient balance and FAOSTAT by product were downloaded and not analysed.
- Poland's fall in rock imports from 2019 to 2021 and the Lebanese-declared rock are unexplained.

### Points for a second reader

1. The 87% to 92% rests on Finland's P2O5 from USGS Table 10 (flagged e in some years) and on rock converted at national grades.
2. The Lebanon to Syria mapping of rock grade is unverified.
3. The three largest falls in farm use 2021 to 2023 are Spain, France and Germany on the 25-member sum (France 194 to 130 kt P, flagged p in 2023).
4. The World Bank rock series is flat at 152.5 USD/t for 30 months (December 2023 to May 2026), after a correction noted by the World Bank.
5. SCRREEN's 82% is in its Table 1 for phosphate rock; a sentence of the same factsheet attaches 82% to elemental phosphorus.
6. The JRC sentence on 10% to 30% does not say whether "current supply" is EU or world supply.

## Register of 25 November 2026 (as filed)

Checked 25 November 2026. The [prior article][old-page], [evidence JSON][old-evidence] and [BACI extract][old-trade] point to the checked commit. The public JSON files matched that commit. The revised note uses the 2026 USGS edition for the mineral baseline and 2023–2024 for matched EU trade and use.

| Claim or input in the pilot | Finding and change |
| --- | --- |
| Reserve concentration establishes a binding constraint on food supply. | The inference is unsupported. The USGS country share describes an estimated reserve base. EU import origins are concentrated to different degrees by product. No concentration index establishes unavailable replacement supply or an effect on harvests. |
| Morocco has about 68% of reserves and 13% of mine output. | USGS MCS 2026 gives 50,000 / 73,000 Mt of reported rock reserves and 36 / 250 Mt of estimated 2025 rock output. Shares are 68.5% and 14.4%. China had 44.0% of output and 4.7% of reserves. The production entry for China covers large mines. [USGS MCS 2026] |
| The latest table explicitly includes Western Sahara in Morocco. | The table labels the entry Morocco and gives no separate Western Sahara value. Earlier USGS reporting combined the two. The revised note preserves the current table label and specifies that a split cannot be recovered. [USGS MCS 2026] · [USGS Minerals Yearbook] |
| All agricultural phosphorus depends immediately on newly mined rock. | Rock is the main primary input for mineral fertilizer. Soil phosphorus, manure and recovery also contribute. The crop nutrient and its source have separate substitution questions. [Barbieri et al. (2022)] |
| Annual use is 47.8 Mt and rises to about 52 Mt by 2028. | USGS labels 47.8 Mt as estimated 2025 consumption of P₂O₅ in fertilizers and projects 51.5 Mt in 2029. The revised analysis uses FAOSTAT agricultural use in 2023 and 2024, with its own denominator and coverage. The sources cannot be treated as one time series. [USGS MCS 2026] · [FAOSTAT RFN] |
| The original BGS/USGS chart confirms the historical trajectory of the reserve base. | The Atlas input is a share series for mine output. The pilot turned missing named shares into zero and had no historical reserve series. The revised note displays all named country rows in the current source vintage. |
| The five BACI codes represent the phosphate fertilizer chain. | The frozen extract represents unground phosphates, DAP, MAP and mixes, potassium chloride and elemental phosphorus. It omits ground rock, acid and other fertilizers. Potassium chloride and elemental phosphorus are separate comparators. Values are nominal. Missing quantities were carried as zero in its world mass aggregate, and the published file did not retain bilateral quantities. The historical value selector still uses the frozen extract. [BACI] |
| Code 310310 can be carried unchanged into a modern extract. | The WCO split it into 310311 and 310319 in HS 2017. The standalone Comext query uses corresponding CN8 codes in 2023 and 2024. The Atlas trade-engine code set is frozen. [WCO] |
| Product flows can be combined into total phosphorus trade. | Product weights are compared inside the stated customs groups. Only a DAP and MAP grade illustration converts them into elemental P. No measured grade distribution is available. Counting all stages can include the same phosphorus repeatedly. |
| Mine output implies the origin or availability of processed fertilizer. | Reconciled Eurostat Comext rows give declared origin of extra-EU imports. They do not trace feedstock origin, inventories, or spare production capacity. Ranking by product mass gives a forward test of the claim that the biggest reserve holder always supplies the biggest share. It differs by group and year. [Comext] |
| FAOSTAT provides a single, closed EU phosphorus account. | EU-27 apparent supply is 2.289 Mt P₂O₅ in 2024, against 1.883 Mt reported agricultural use. The difference is unallocated. Production and external trade are estimated in the source snapshot. Neither this gap nor the reported trade balance can locate fertilizer shortages. [FAOSTAT RFN] |

### Benchmarks and publication status

Raddant et al. reconstruct national phosphate flows through 2022 using mining, trade and agricultural-use data. Their reconstructed 2022 EU flows have a wider scope and different timing from the 2024 customs observations here. Hirner et al. map five product groups across 235 countries in 2001–2023 (checked against the abstract and an index of the text; the full paper could not be opened) and examine alternative trading partners. Barbieri et al. trace fertilizer phosphorus linked to food exports and examine soil and mineral stocks. The present result is a source-linked comparison for one importing bloc. The literature comparison checks scope and overlap. It does not reproduce the three studies' bilateral estimates. [Raddant et al. (2025)] · [Hirner et al. (2026)] · [Barbieri et al. (2022)]

The revision was filed as a descriptive evidence note. A global material-flow study still needs an internally consistent set of processing outputs and yields, bilateral partner records, import and export agreement checks, actual nutrient grades, stock changes and allocation between uses. The one-product stress test states a hypothetical import gap under assumed reallocation. Crop, shortage and recovery outcomes remain unmeasured.

[old-page]: https://github.com/materials-atlas/critical-materials-atlas/blob/e26edbd84acff409d025225470b17d0c601d4bc0/phosphate-food-chain/phosphate-food-chain.html
[old-evidence]: https://github.com/materials-atlas/critical-materials-atlas/blob/e26edbd84acff409d025225470b17d0c601d4bc0/phosphate-food-chain/out/phosphate_chain.json
[old-trade]: https://github.com/materials-atlas/critical-materials-atlas/blob/e26edbd84acff409d025225470b17d0c601d4bc0/phosphate-food-chain/out/phosphate_trade.json
[USGS MCS 2026]: https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-phosphate.pdf
[USGS Minerals Yearbook]: https://pubs.usgs.gov/myb/vol3/2019/myb3-2019-morocco-western-sahara.pdf
[FAOSTAT RFN]: https://files-faostat.fao.org/production/RFN/RFN_EN_README.pdf
[BACI]: https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37
[Comext]: https://ec.europa.eu/eurostat/databrowser/view/DS-045409/default/table?lang=en
[WCO]: https://unstats.un.org/unsd/trade/events/2017/suzhou/presentations/Agenda%20item%2017%20%28a%29%20-%20WCO.pdf
[Raddant et al. (2025)]: https://doi.org/10.3390/resources14100151
[Hirner et al. (2026)]: https://doi.org/10.1016/j.resourpol.2026.106064
[Barbieri et al. (2022)]: https://doi.org/10.1038/s41893-021-00816-1

### Corrections, 25 November 2026

A second
reading of every cited source found the USGS table identical cell for cell (26 rows, three columns), the Eurostat and FAOSTAT
snapshots identical to a fresh download, and all three papers in place. Five wordings were tightened:

- Barbieri et al. (2022): the abstract names soil phosphorus stocks and domestic rock reserves, not manure or recycled
  materials; the page now attributes only the first two to the paper. The body of the paper could not be read.
- Morocco and Western Sahara: USGS summaries of 2020 and 2021 label the 50 billion tonnes "Morocco and Western Sahara"; later
  editions label the same figure "Morocco". The 2019 yearbook gives Bou Craa 800 million tonnes, about 2%. The page now says so.
- MAP grade: the linked specification gives 48-61% P2O5 for MAP, most commonly 52%. The 46% case is the DAP grade applied to
  the DAP mixtures inside heading 310540; the page now says so.
- FAOSTAT coverage: nutrient totals exclude rock and intermediates, so FAOSTAT is wider than the Comext list on finished
  fertilizers and narrower upstream. EU production and trade are flagged as estimates. In the same file, world 2024 exports
  (27.08 Mt) exceed imports (22.57 Mt), so the 2024 unallocated gap of 0.406 Mt should be read with care.
- Reserves: the USGS definition is in Appendix C of the 2026 summaries. Reserve figures are not strictly like for like: some
  are reported as ore tonnage, and USGS notes that Australia's JORC-compliant reserves were 120 million tonnes against the
  800 million listed.
- Shares use the rounded world totals (250 Mt, 73 billion t); on row sums Morocco would be 14.7% and China 44.8% of output.
- Charts redrawn in the atlas's colours; data unchanged. The proposed edits to the site-wide thesis paragraphs on the Value
  chains page and the chokepoint map were not applied; they are the owner's decision.
