# Claim register: ammonia and nitrogen fertilisers

## Rebuild of 28 December 2026

The earlier page was an overview drawn in the browser from a typed record (`out/ammonia_chain.json`, written by the
earlier `record_ammonia.py`); it carried no EU figure, plant or legal text. It is rebuilt as a static evidence review
on the record template (`article.html.in`, `evidence_inputs.json`, `record_ammonia.py`, `chain_data.py`, `data/`,
tests). Address, canonical link, head, menu, the related line, footer, the trade-by-value block and the keys of the
`chokepoint` block are kept; `mechanism` stays "thermodynamic" (the evidence does not contradict it), `conf` is
"estimate". The title was changed on 30 December 2026 to "Half of the EU's imported nitrogen comes from Egypt and Russia".

What was added, and from which evidence:
- EU-27 trade by customs line, origin, member state and month (Eurostat Comext), with the nitrogen that importers
  declare under heading 3102; ammonia on its formula share.
- EU sold production of nitrogen products (PRODCOM), with Eurostat's rounding margins, and apparent use; the
  Commission's 2022 figure of 30% reproduced within one point when imported ammonia is counted.
- A register of 37 ammonia sites joined to the EU Emissions Trading System's installations, with company capacities
  (Yara), closed units (BASF Ludwigshafen, Yara Tertre), statuses and dated events from company, regulator and
  parliament documents; registry emissions as an activity signal, checked against published site output.
- Ownership and control of 15 origins with a verdict each; six documented seller-to-buyer links; the member-state
  record of where the leading origins land.
- The EU measures: Regulation (EU) 2025/1227 (tariff on Russian and Belarusian fertilisers), the UAN anti-dumping
  duties and their 2026 review, the terminated urea case, the ammonium nitrate duty, sanctions, CBAM; the tariff
  thresholds checked month by month.
- A Modelled monthly gas cost of a tonne of ammonia beside the value of imported ammonia, 2019 to October 2026.
- Nitrogen inside compound fertilisers, chemicals and feed (Modelled, ranges, goods without a factor listed).
- Customs lines with legal text and national splits; specifications; producing countries' reports; the EU reference
  sources (no SCRREEN factsheet, not on the CRM lists; RMIS offline when read).

## Claims of the earlier page

| # | Earlier claim (as printed) | Checked against | Disposition |
|---|---|---|---|
| 1 | h1 "Half the world eats because we pull nitrogen from the air with natural gas"; stat "~half of the world's food is grown with synthetic nitrogen fertilizer" (tag "measured") | IEA, Ammonia Technology Roadmap (2021), p. 20: "Researchers estimate that around half of the global population is sustained by mineral fertilisers."; Commission COM(2022) 590 annex: "As much as 50% of global food production today is said to depend on the use of mineral fertilisers" | **Qualified**: kept as the IEA's statement restating researchers, not a measurement; the research it rests on was not opened. The title was changed on 30 December 2026 to "Half of the EU's imported nitrogen comes from Egypt and Russia". |
| 2 | "natural gas: both the hydrogen feedstock and the energy, the real chokepoint" (measured) | IEA 2021: gas is 70% of the ammonia industry's energy use; 40% of the energy is feedstock; 32 GJ of gas per tonne for a plant with the best available technology | **Qualified**: gas as feedstock and fuel is supported; "chokepoint" as a verdict is not used. The page shows the gas cost per tonne (Modelled) and the registry record instead. |
| 3 | "Haber-Bosch fixes inert N2 from the air into ammonia; the raw material is free" | chemistry of the process | **Supported** (described, not as a statistic). |
| 4 | "~2% of world energy use goes to making ammonia" (estimate) | IEA 2021, p. 14: "around 2% (8.6 EJ) of total final energy consumption" in 2020 | **Qualified**: final energy consumption, 2020, not "world energy use". Not printed on the new page. |
| 5 | "gas is ~70-90% of the cost of making ammonia" | Commission COM(2022) 590: "up to 90% of the variable production cost" (summer 2022); COM(2026) 310: 70-80% of nitrogen fertiliser production costs; IEA 2021: energy 20-40% of the levelised cost | **Replaced**: three different shares of different costs are printed with their bases; a Modelled gas cost per tonne at monthly prices replaces the single range. |
| 6 | "production concentrates where gas is abundant and cheap (the US, the Middle East, Russia, Trinidad), and China uses coal-based routes" | USGS MCS 2026 (2024, nitrogen content): China 31% of world ammonia, Russia 10%, United States 9%; IEA: about 85% of China's output from coal | **Qualified**: the world's largest producer (China, coal) is not among the leading EU origins; EU ammonia comes from Russia, Algeria and Trinidad and Tobago, EU nitrogen from Egypt and Russia first. |
| 7 | "When European gas prices spiked in 2022, ammonia plants across Europe simply shut down" / "many ammonia plants across Europe curtailed or closed" (measured) | Yara, 25 August 2022 (utilisation of European ammonia capacity "around 35%", 3.1 Mt a year curtailed); Nitrogénművek stop 9 March and restart 4 April 2022; Commission: 70% of capacity closed in August 2022; EU registry: emissions of ammonia installations 33% below the 2019-2021 average in 2022 | **Corrected**: 2022 was a curtailment, with restarts; closures of ammonia units came later and are dated (BASF Ludwigshafen one unit 2023; Yara Tertre decision 2024-2026; Grandpuits ammonia 2025). |
| 8 | "Russia and Belarus are major fertilizer exporters, so the same shock hit supply from two sides" | Eurostat: Belarus shipped 158,783 t of UAN to the EU in 2021 and little nitrogen otherwise; Russian ammonia to the EU fell from 1,053 kt (2021) to 245 kt (2023) and rose to 682 kt (2025) | **Qualified**: for nitrogen, Belarus's share was small; Russia stayed the second origin of imported nitrogen in 2025; potash is not on this page. |
| 9 | "Fertilizer prices surged and food-security alarms followed. It was an energy crisis transmitted straight into agriculture." | Commission COM(2022) 590: "149% price rise in September 2022 on a year-to-year basis for nitrogen fertilisers"; Eurostat: nitrogen fertiliser use fell from 2021 to 2022 in Germany (1.27 to 1.10 Mt N) and Spain (1.03 to 0.74 Mt N) | **Qualified**: the price rise is the Commission's figure; the causal wording is not carried forward. |
| 10 | "Ammonia is ~1.3% of global CO2 emissions today" | IEA 2021: 1.3% (450 Mt) of CO2 emissions from the energy system, 2020 | **Not carried forward** (the basis is energy-system CO2 in 2020). |
| 11 | "Green ammonia: replace gas-derived hydrogen with electrolytic hydrogen, tying nitrogen fertilizer to the electrolyser chain" | H2Global award to Fertiglobe for renewable ammonia from Egypt, 2027-2033 (company and ministry releases, July 2024) | **Not carried forward** as a card; the one documented contract is in the links table; the link to the electrolyser chain stays in the footer. |
| 12 | "Ammonia is also emerging as a carbon-free shipping fuel and hydrogen carrier, adding new demand on top of fertilizer" | no document read | **Withdrawn**. |
| 13 | "its raw material is 78% of the air" | composition of air by volume | **Not carried forward**. |
| 14 | trade intro: "BACI carries anhydrous ammonia (281410) and urea (310210) ... the binding input, cheap gas, is a separate energy market" | out/ammonia_trade.json | **Supported**; the world trade table stays as an appendix; the EU sections use Eurostat's eight-digit record. |
| 15 | chokepoint block: holder "cheap-gas regions", share "—", conf "measured" | Eurostat 2025, USGS 2024 | **Replaced**: holder and share written from the figures; conf "estimate"; mechanism unchanged. |
| 16 | method table: "Energy: ~70-90% of cost, the real chokepoint"; "Shock: 2022 EU plant shutdowns" | as rows 5 and 7 | **Replaced** (rows 5 and 7). |

## Findings of the review (as on the page, 28 December 2026)

1. In 2025 the EU-27 imported 4.76 Mt of nitrogen under heading 3102 (12.3 Mt of goods) and 2.69 Mt of ammonia
   (2.22 Mt of nitrogen): 7.0 Mt of nitrogen; Egypt 25%, Russia 24%, Algeria 15%, Trinidad and Tobago 10% of it.
2. Imports of heading 3102 were 21% of apparent use of straight nitrogen fertilisers in 2019, 28% in 2022 and 28%
   in 2024; sold production 13.7 Mt N (±0.5) in 2019 and 11.4 Mt N (±2.1) in 2023.
3. Verified emissions of the 28 registry accounts of EU ammonia installations: 18.7 Mt CO2e average 2019-2021,
   12.6 Mt in 2022 (33% below), 12.9 Mt in 2025 (31% below); 1.76 to 2.45 t CO2e per t of ammonia at the five sites
   that publish output.
4. Modelled gas cost of a tonne of ammonia above the value of imported ammonia in 8 months from September 2021 to
   September 2022, and in August 2023, September 2026 and October 2026.
5. Owners state ammonia closures at Ludwigshafen (one unit, 380 kt a year), Tertre (367 kt a year) and Grandpuits;
   Azomures mothballing from end-2025; the Commission's 9% of capacity since 2023 has no list.
6. Russian goods under heading 3102: 331 kt a month in January-June 2025, 68 kt a month from July 2025 to June 2026
   (80% less); covered lines from Russia and Belarus 1.68 Mt in the first tariff year (62% of the 2.7 Mt threshold).
   Russian ammonia, not covered: 25% of the mass of EU ammonia imports in 2025, 21% in January-October 2026.
7. Ownership verdicts: not independent Russia, Belarus, Egypt, Qatar; independent Trinidad and Tobago, United States,
   Norway, Georgia; cannot be settled Algeria, Oman, Uzbekistan, Kazakhstan, Türkiye, Nigeria, China. Six counted
   links, one naming the leading origin of its product (UAN, MHTL to Helm AG).
8. Nitrogen inside goods (Modelled): compound fertilisers 0.66 Mt N (0.53 to 0.83), soya 2.34 to 2.56 Mt N,
   melamine, caprolactam and acrylonitrile 0.15 Mt N: about 45% of the nitrogen in direct imports.

## Checks run by the builder

Origins add up to Eurostat's totals; declared nitrogen never exceeds the mass; solid urea carries 44% to 47% of its
mass as nitrogen; the named leading origins; the import share rises after 2021; registry emissions 20% or more below
the base in 2022 and 2025; emissions per tonne of ammonia within 1.6 to 2.6 at every site with published output;
the tariff thresholds not reached; Russian heading 3102 halved after July 2025; the gas cost above the import value
in August 2022 and the months after 2022 as listed; six counted links; the scenario order; Eurostat equals the UAN
regulator's table for the United States and Russia in the review period and for Trinidad and Tobago in 2021-2023
(and differs for Trinidad and Tobago in the review period, as the page says); no bare percentage; no em-dash; no
unfilled name.

## Not found, not opened, not done

- EU ammonia capacity in tonnes: in no Commission or association document read.
- Grupa Azoty, Achema, Fertiberia: their sites refused automated requests (status, capacity and output not read).
- The EU buyers of Russian ammonia, Egyptian urea and Uzbek ammonium nitrate: in no document read.
- The owners of exporters in Türkiye, Nigeria, Kazakhstan and China; the 49% partner in Sorfert; MOPCO and Helwan.
- Whether the 2020 anti-dumping duty on ammonium nitrate from Russia was reviewed in 2025: not found.
- Consolidated texts of Regulation (EU) No 269/2014 (entity listings) and Delegated Regulation (EU) 2015/2446
  (later amendments of Annex 22-01): not reachable.
- JRC RMIS: offline until 3 January 2027 when read.
- The research behind "around half of the global population" (Erisman et al., 2008): not readable.
- PRODCOM 2025: not yet published.
- The gap between Eurostat's current record and the UAN regulator's review-period figure for Trinidad and Tobago is
  not explained in the act.
