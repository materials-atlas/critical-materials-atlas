# Production checklist


## Publication status · 24 November 2026

The [research briefing](https://criticalmaterialsatlas.org/ev-chain/ev-chain)
is public and indexable. Its [evidence release](out/ev_chain.json) records
the same status. The checklist below records the original pilot gate and
the outstanding research work. A plant-level supply assessment would
require documented supplier allocations, usable inventories and qualified
replacement capacity.

## EU trade measures added · 25 November 2026

The page had no mention of EU trade measures. A section now gives the dates, scope and rates of the countervailing
duties on battery-electric cars from China (Regulations (EU) 2024/1866 and 2024/2754) and of the provisional safeguard
on hybrid cars (Regulation (EU) 2026/2614, in force 1 December 2026), each read in the legal text on 25 November 2026.
It quotes the Commission's own statement linking the duties to the rise in hybrid imports (2026/2614, recital 25) and
its import counts (tables 2 and 6). The page presents this as the Commission's provisional conclusion and makes no
causal estimate of its own. Two details in the texts differ: recital 23 of 2026/2614 dates the provisional duties to
4 July 2024, while Regulation 2024/1866 entered into force on 5 July 2024; the page uses the latter.

## Original pilot checklist

- [ ] Review motor-architecture language with an electric-machine specialist.
- [ ] Add model-level bills of materials only from a consistent audited source.
- [ ] Do not calculate mineral tonnes from vehicle counts without battery size and chemistry distributions.
- [ ] Review the HS17 clean-vehicle baskets and re-export effects.
- [ ] Add second-life and recycling flows only when comparable realised-flow data exist.
- [ ] Remove `noindex` and link from the live Atlas only after editorial approval.

## Rebuild of 13 December 2026

The study was rebuilt on records: what the customs line holds, units and value side by side, Europe's own output
and plants, and the record of the countervailing duties and the hybrid quota in place of assumed interruptions.
The title is kept. The deck was rewritten to match the page. The page as filed on 24 and 25 November 2026 is kept
verbatim at the end of the page (`filed_2026-11-24.html.in`) with a dated note; its record is kept as
`out/ev_chain_filed_2026-11-24.json`. The `chokepoint` block is unchanged. `study.template` is replaced by
`article.html.in`.

### What was added, and from which evidence

- **What the line holds.** The legal text of CN 8703 80 10; the product definition of Regulation (EU) 2024/2754,
  which takes only TARIC 8703 80 10 10 and excludes L-category vehicles; recitals 714 and 736 (quadricycles and
  electric mobility scooters enter under the line). Every member-state monthly cell of China origin (Comext, update
  of 2026-11-13) classified by mean mass per unit, with two threshold tests and a mass bound. Maker data on light
  vehicles (Citroën Ami 471 kg, Microlino 496 to 530 kg, category L7e; Stellantis' Kenitra capacity).
- **Units and value.** China's share of extra-EU cars of car mass by units and by value, 2022 to September 2026;
  imports by origin with mass and value per unit.
- **Registrations.** Car-mass arrivals per 100 battery-electric registrations (road_eqr_carpda, release of
  2 December 2026); the Commission's counts of registrations following importation from China and their split
  (Regulation (EU) 2024/2754, Tables 2, 11 and 13); the IEA's 2025 brand shares.
- **Europe's own output.** PRODCOM sold production 2019 to 2025 with flags and the 2025 member states that publish;
  the Commission's computed production and capacity for its investigation period, with its statement that no
  official capacity data exist; extra-EU exports and destinations; a register of 26 plants from company reports
  (output with its scope, status with dates, stated battery and motor supply).
- **The record.** A timeline from the legal texts and the WTO (DS626, DS630; the undertaking of Volkswagen (Anhui),
  Decision (EU) 2026/328 and Regulation (EU) 2026/330; the safeguard notice and Regulation (EU) 2026/2614 with
  China's quarterly quotas; the newcomer reviews of 1 December 2026). Monthly China-origin arrivals under four lines
  with a chart; four 12-month windows; member-state tables; declared value per car; the quota against July to
  September 2026 arrivals; 17 dated statements quoted exactly (official bodies, MOFCOM, two industry associations,
  one company).
- **What the line misses.** Assembly linked to Chinese owners or kits (Volvo Cars Ghent, Chery and Ebro Barcelona,
  Magna Graz for XPeng (trade press), Leapmotor Zaragoza, BYD Szeged (trade press)); EU-brand cars built in China
  (Spotlight Automotive, Dacia Spring, Cupra Tavascan); China-origin imports under CN 8707 10 10, bodies for
  industrial assembly, by member state.
- **Modelled.** Battery energy and permanent-magnet mass inside the China-origin car-mass imports of 2025, each with a
  range that moves one input (IEA average battery sizes; the magnet study's factors).

### Disposition of every claim of the page as filed

| Claim as filed (24 and 25 November 2026) | Source checked | Disposition |
|---|---|---|
| China's share of extra-EU new battery-electric units fell from 66.8% (2024) to 59.2% (2025); petrol plug-in hybrids rose from 21.3% to 45.3% | Comext, update of 2026-11-13, same cells | **Supported** on the whole line; **Qualified**: the line holds light vehicles; on cells of car mass China's share was 65.4% (2024) and 55.3% (2025) |
| China-origin battery-electric arrivals fell by 2,229 and other origins rose by 83,286 from 2024 to 2025; plug-in hybrids +128,844 and +49,798 | Comext | **Supported** (whole line); kept in the filed text |
| Annual history 2017 to 2025; peak of 491,165 in 2023 | Comext | **Supported** for calendar years; **Qualified**: January to September 2026 already holds 565,089 |
| Trade-measure dates and rates (4 October 2023 to 1 December 2026) | Regulations 2024/1866, 2024/2754, 2026/2614, Decision 2026/328, notices | **Supported**; the date difference (5 July against 4 July 2024 in recital 23 of 2026/2614) is now printed on the page |
| Plug-in hybrids "were indeed not covered by the scope of the investigation" | Regulation 2024/2754 | **Supported** (filed text) |
| Commission quote "also created an incentive ..." and its counts of hybrids and battery-electric cars from China | Regulation 2026/2614, recital 25, Tables 2 and 6 | **Supported**; quoted again with the full sentence |
| The Commission's 2023 count differs most from the line (413,071 against 491,165) because the duty covers part of the code | Regulation 2024/2754, recitals 714 and 736, Table 3 | **Supported and measured**: cells of car mass for its investigation period come to 402,484 against its 412,425 from member-state customs |
| Registrations: 1,455,122 and 1,888,016 battery-electric; 712,359 and 965,501 petrol plug-in; arrivals per 100 registrations 30.2, 6.0, 23.2, 17.8 | road_eqr_carpda, release of 2 December 2026 | **Replaced**: the release now gives 1,897,340 battery-electric cars for 2025 and no EU-27 total for petrol plug-ins in 2025; ratios are computed for cells of car mass only (24.4 in 2024, 17.3 in 2025) |
| Gross-gap grid at 10% to 100% and the 50% quarterly scenario; "the number of equivalent cars needed to restore baseline availability" | none (assumption) | **Withdrawn**; replaced by the record of the duty in force since 2024; kept in the filed text with a dated note |
| IEA: about 16 million China-made electric cars of nearly 22 million; about a quarter traded; China 40% of that trade | IEA, Manufacturing and trade, read 13 December 2026 | **Supported** for 16 million, one quarter and 40% ("nearly 75% and 40%"); the 22 million was not re-read and stays only in the filed text |
| China's shares of world output: cars about 70% (nearly 75%), cells over 80%, cathode about 85%, anode over 90% | IEA, read 13 December 2026 | **Supported**; quoted exactly under "World context" |
| "most 2025 EU electric-car output came from EU-based manufacturers ..." | IEA | **Supported**; now quoted exactly ("less than 20% ... Chinese players (through Geely's Volvo) and US carmakers") |
| IEA: over 900,000 EU electric-car imports in 2025, almost 60% from China | IEA | **Supported**; quoted exactly |
| The value share below the unit share reflects "the mix of vehicles and declared values" | Comext | **Qualified**: measured on cells of car mass, EUR 18,442 a China-origin car against EUR 31,299 for other origins in 2025 |
| Battery pack: LFP avoids nickel and cobalt; both need lithium | IEA, battery chapter (filed) | **Supported**; filed text only |
| Renault Mégane wound-rotor motor; ID.4 Pro 4MOTION induction front, permanent-magnet rear | Renault, Volkswagen (filed sources) | **Supported**; filed text; motor statements from Renault (Cléon, 459,224 motors in 2025), BMW and Volkswagen added |
| Inverter and controls row | none | **Not carried forward**; filed text only |
| World trade: HS 870380 USD 139.8 billion, Germany 29%; HS 850760 USD 115.7 billion, China 59% | `out/ev_trade.json` (BACI V202601) | **Supported**; kept as the trade appendix |
| "What would establish a binding production constraint?" | none | **Not carried forward**; filed text only |
| Deck: "models how many imported vehicles would need to be replaced during a specified interruption" | none | **Replaced** with a deck that states the records shown |
| Chokepoint block (holder China (output); share "Roughly 70% of electric-car output (2025)"; mechanism capability) | IEA | **Supported**; unchanged |

### Pilot checklist, disposition

- Motor-architecture language: the new text quotes each company's own words for its motors.
- Bills of materials: none added; plant supply is given only where a company states it.
- Mineral tonnes from vehicle counts: not calculated. Battery energy (GWh) and magnet mass are Modelled with ranges.
- Clean-vehicle baskets and re-export effects: the battery-electric line is split by mass class; the member state is
  shown as the declaring state, not the market.
- Second-life and recycling flows: not added.

### Findings of the rebuild

1. About a fifth of China-origin units under CN 8703 80 10 in 2025 (90,487 of 437,190) arrived in cells averaging
   193 kg a unit; by mass alone at least 79,828 of them were lighter vehicles than cars.
2. On cells of car mass, China's share of extra-EU battery-electric cars in 2025 was 55.3% by units and 42.2% by value.
3. China-origin cars of car mass were 382,818 in the 12 months before the provisional duty, 291,445 in the first 12
   months of the definitive duty and 522,579 in October 2025 to September 2026, with value per car falling from
   EUR 23,490 to EUR 18,916 and EUR 17,268; plug-in hybrids from China rose from 20,518 to 386,348.
4. EU sold production of battery-electric vehicles was 2,184,586 in 2025 (estimate); extra-EU exports 749,239.
5. Imports from China of bodies for industrial assembly went from 77 (2024) to 59,847 (January to September 2026),
   mostly into Austria and Spain.

### Not found or not opened

- European Environment Agency per-car registration records: the SQL endpoint and the file catalogue answered
  HTTP 503 ("Temporary disruption") on every try on 13 December 2026. They would give make and model of each
  registered car for 2024 and 2025.
- TARIC ten-digit split of CN 8703 80 10: not published by Eurostat.
- Battery-electric output by plant for Mercedes-Benz, Ford, Stellantis, Audi Ingolstadt and Neckarsulm, Porsche
  Leipzig; cell makers by plant for most plants.
- A primary statement from BYD on Szeged, from Magna or XPeng on Graz, and from most car makers on the duties.

### Not done

- No estimate of stocks, of prices paid after duty, or of the effect of any measure.
- Months under the hybrid quota (published from about February 2027).

## Corrections recorded on 24 November 2026 (from the earlier README)

The IEA's 40% is China's share of global electric-car trade between major production and demand centres, not of
"exports". The Volkswagen specification page returns 404 and is linked through its archived copy of 28 March 2025.
The US Department of Energy motors page supports the traction-motor row only. The network script was renamed
`fetch_comext_audit.py`. The chokepoint share was restored as "Roughly 70% of electric-car output (2025)".

