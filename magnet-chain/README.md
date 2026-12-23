# Rare-earth magnet supply study

Revision of 16 December 2026, with a follow-up of 23 December 2026 on the feed of the two Estonian plants. The page is `magnet-chain.html`. The [claim register](PRODUCTION.md) lists every
claim of the page of 24 November 2026 and what became of it, what the revision of 11 December 2026 added, and the
disposition of every claim changed on 16 December 2026, and the changes of 23 December 2026.

## The question

How exposed is the EU's supply of rare-earth magnets, counting the magnets that arrive as magnets and the magnets
that arrive inside imported goods, and what does Europe make itself? The page opens with the answer in three
sentences. Rare-earth supply in general is the subject of `../rare-earths-chain/`.

Three kinds of mass are kept apart and named at every figure: **line mass** (declared net mass of a customs line:
whole magnets and blanks, or whole goods), **magnet mass** (rare-earth magnets with their iron, boron and coating)
and **rare-earth mass** (the elements alone).

## The measure of magnets declared as magnets

For magnets declared as magnets the measure is **declared net mass under CN 8505 11 10**, EU-27 imports from outside
the EU, by declared origin (Eurostat Comext, dataset DS-045409). The line reads "Containing neodymium,
praseodymium, dysprosium or samarium" and exists since 1 January 2023. Magnets inside imported motors, generators,
vehicles and other goods are declared as those goods and are not counted. Around that measure the page sets other
records: production statistics, trade by member state, the customs records of other markets, company filings and
published compositions. Anything computed beyond a sum or a division is labelled Modelled and carries its
assumptions, a central value and a range that changes one assumption at a time.

## Files

`record_magnet.py` builds the page and the record, with `chain_data.py` (sections added on 11 December 2026),
`goods_model.py` (magnets inside imported goods) and `revision_text.py` (page fragments of 16 December 2026).
They read only files in this folder and download nothing.

| File | What it is |
| --- | --- |
| `evidence_inputs.json` | Every figure and quotation transcribed from a source, with a `sources` block (title, address, vintage, kind). |
| `study.template` | The page text, with `$name` fields filled by the builder. |
| `chain_data.py` | Calculations, checks, tables and charts of the sections added on 11 December 2026. Imported by `record_magnet.py`. |
| `goods_model.py` | The Modelled magnet mass inside imported goods: counts by good, origin, period and member state, the rule for implausible car counts, factors and their alternatives, totals and ranges, checks. |
| `revision_text.py` | Page fragments of 16 December 2026: the answer, the findings, the goods section, the chain of conversions, samarium-cobalt against NdFeB, Europe's chain stage by stage, the Estonian plants, grades. |
| `fetch_comext_goods.py` | Downloads EU-27 imports of the goods by CN8 line, declared origin and member state, 2019 to the latest month, and writes `data/goods_*.csv`. |
| `fetch_prodcom_2025.py` | Downloads sold production of 2025 (PRODCOM DS-059367) and writes `data/prodcom_2025.csv`. |
| `fetch_comext_estonia_feed.py` | Downloads Estonia's imports of rare-earth compounds (HS 2846), rare-earth metal (HS 2805 30 and its CN8 lines), the ferro-alloy line CN 7202 99 80 and the magnet lines, by origin, and writes `data/estonia_feed_*`. Added on 23 December 2026. |
| `data/` | Small derived tables built on 11 and 16 December 2026 from official statistics, the inputs of the element model and the magnet factors of the goods. `data/README.md` lists each file with its source. No raw download is kept here. |
| `out/comext_monthly.json` | Monthly import mass and value by declared origin, January 2023 to September 2026. Written by `fetch_comext_monthly.py`. |
| `out/comext_origins.json` | Annual import mass by declared origin, 2023 to 2025. Written by `fetch_comext_origins.py`. |
| `out/comext_audit.json` | The China and extra-EU cells filed on 24 November 2026. Written by `fetch_comext_audit.py`. Another study reads this file. |
| `out/prodcom_vehicles.json` | EU sold production of passenger vehicles with an electric motor, 2023 and 2024 (Eurostat PRODCOM, DS-059358). Written by `fetch_prodcom_vehicles.py`. |
| `us_census_magnets.json` | US imports of sintered samarium-cobalt and sintered NdFeB magnets, 2016 to September 2026: value, declared kilograms, shipped weight. Written by `fetch_census_magnets.py`. |
| `out/magnet_trade.json` | World trade by value from BACI. Not rebuilt here. |
| `out/magnet_chain.json` | The record: inputs, every computed figure, and the `chokepoint` block read by the site map. |
| `test_record_magnet.py` | Tests of the calculations. |
| `record_magnets.py`, `out/magnet_pilot_evidence.json`, `fetch_bgs.py`, `library.md`, `library.html` | An earlier pilot and reference library. Not read by the page. |

## Build and test

```text
python magnet-chain/record_magnet.py
python -m pytest magnet-chain -q
```

The builder stops with a plain message when a sentence of the page would no longer match the numbers, for example
if a 10% fall in China-origin mass no longer exceeded what other origins supplied, if the comparison filed on
24 November 2026 no longer reproduced, if a row of the by-good table were no longer its count times its factor, or
if China's share fell to nine tenths or less in any period, which the heading states.

## Refreshing the data

Scripts named `fetch_*.py` download from the network. The builder never calls them.

```text
python magnet-chain/fetch_comext_monthly.py
python magnet-chain/fetch_comext_origins.py
python magnet-chain/fetch_comext_audit.py
python magnet-chain/fetch_prodcom_vehicles.py
python magnet-chain/fetch_census_magnets.py
python magnet-chain/fetch_comext_goods.py [--raw FOLDER]
python magnet-chain/fetch_prodcom_2025.py [--raw FILE]
python magnet-chain/fetch_comext_estonia_feed.py [--raw FOLDER] [--from-dir FOLDER]
```

`fetch_comext_goods.py` makes about 140 requests. The Eurostat service often answers the first request for a slice
with HTTP 504 and serves it on a retry; the script retries, and with `--raw FOLDER` (a folder outside this
repository) it keeps each response and reuses it, so an interrupted run can be resumed. `--only KEY,KEY` fetches a
subset without writing the tables.

The Eurostat scripts need no key. The US Census Bureau API needs one: `fetch_census_magnets.py` reads it from the
environment variable `CENSUS_API_KEY` and never writes it. The same script rebuilds the table from saved responses
with `--from-dir FOLDER`. No key or credential is stored in this folder.

Retrieval recipe for the US table: endpoint `https://api.census.gov/data/timeseries/intltrade/imports/hs`, fields
`I_COMMODITY, I_COMMODITY_LDESC, CTY_CODE, CTY_NAME, GEN_VAL_YR, GEN_QY2_YR, AIR_WGT_YR, VES_WGT_YR` (the script
lists all fields requested), `COMM_LVL=HS10`, `I_COMMODITY=850511*`, `time=<year>-12` for 2016 to 2025 and
`2026-09` for 2026. Rows kept: statistical suffixes 8505110050 (sintered samarium-cobalt) and 8505110070 (sintered
NdFeB), for all origins (`CTY_CODE` "-") and China (`CTY_CODE` 5700).

The tables in `data/` other than `goods_*` and `prodcom_2025.csv` were built once, on 11 December 2026, from downloads that are not kept in this folder: Eurostat
Comext DS-045409 (the CN8 lines and reporters named in `data/README.md`), Eurostat PRODCOM DS-059358 and HMRC
overseas trade statistics. No script in this folder rebuilds them. To refresh one, download the cells that its
row of `data/README.md` names and keep the column names.

After a refresh, read the months and flags before changing dated text. A changed cell in a filed comparison stops
the build on purpose.

## Calculations, one line each

- **Shares by origin.** Mass of an origin divided by the extra-EU total of the period. The latest period is the sum of the months of the latest year.
- **Concentration index.** Sum of squared shares of the period's total mass, every named origin counted separately; mass without a named origin stays in the denominator and adds nothing to the sum (Herfindahl-Hirschman, zero to one). The archived note of 24 November 2026 divides by the mass with a named origin instead.
- **Tonnes missing (modelled).** China-origin mass of 2025 times the fall (10%, 25%, 50%); a quarter is one fourth of the year; the multiple is missing mass divided by the mass of all other origins over the same span; what the other origins would need is their own mass plus the missing mass.
- **US split.** Samarium-cobalt divided by samarium-cobalt plus NdFeB, by customs value and by shipped weight (air plus vessel). The weight shares of 2025 and 2026 are flagged and left out of the stated range. Value per shipped kilogram is customs value divided by shipped weight, per period.
- **Figure implied by the Commission's sentence.** 3,800 tonnes divided by 20%.
- **Worked example (modelled, appendix).** Vehicles (EU production): units times the share with a permanent-magnet traction motor (77% of battery-electric cars, all plug-in hybrids) times kilograms per motor, one motor per vehicle. Wind (capacity installed in the EU): gigawatts installed times the share with permanent-magnet generators times kilograms per megawatt. The central example uses one published figure per input. Each change replaces one input and reports the new total and its difference from the central total; units published as rounded figures change by the rounding base.
- **April to September comparison.** Sum of the six months in 2024 and in 2025, China and all other origins; the change is one minus the ratio.
- **Filed 11.1%.** 3,000 tonnes a year, less one third, over six months, divided by China-origin mass of April to September 2024.
- **Net imports.** Imports of 2025 less exports of 2025 under the same line. Value per kilogram is customs value divided by net mass.
- **Magnet types, four routes.** China's output: samarium-cobalt tonnes divided by sintered NdFeB plus bonded NdFeB plus samarium-cobalt. World: the same for one estimate of 2020. US split on the EU's origins (modelled): the US share for China times China's share of the EU line plus the US share for all other origins times the rest, by shipped weight (2022 to 2024) and by value (2022 to 2025). Samarium balance (modelled): world samarium demand times Europe's share times the share used in magnets, divided by 36% or 25% samarium, divided by the mass of the line.
- **Elements inside the imports (modelled).** Declared mass times (1 less the samarium-cobalt share) gives NdFeB. Heavy rare earths as a share of NdFeB are the sum over applications of the application's share times the dysprosium content of its grade, cut for high grades by the share of output made with grain-boundary diffusion times the saving. Terbium is a fixed share of dysprosium plus terbium; neodymium plus praseodymium is total rare earths (30%) less the heavy share; praseodymium is a fixed share of that. Samarium is samarium-cobalt mass times 25%. Each of 17 runs changes one input; the range is the lowest and highest run.
- **Magnets inside goods (modelled).** For each good, units imported times magnet mass per unit times the share of units with rare-earth magnets; where customs publish no count or the source gives a concentration, declared tonnes times tonnes of magnet per tonne of good. By good, declared origin, period (2019 to 2025 and the months of the latest year) and member state. Each good has alternatives; a good's range is the lowest and highest of them. The one-assumption range of a total is the central total plus the largest fall and the largest rise that any single good's alternatives give. The all-low and all-high totals set every good at its low or high figure together. Group 1 has a factor for that good from an official body, a peer-reviewed study or a measurement; group 2 a transferred factor, an assumption or a model input from industry press.
- **Car counts.** Cars declared from China are counted by mass: declared mass divided by the average mass per car, in that year, of the member-state cells that average 700 kg a unit or more (for the months of the latest year, the mass per car of the last full year). For other origins, where an origin's cars of one line average under 400 kg each in a year, the count is replaced by mass divided by the average mass of the other origins' cars of that line; in the months of the latest year the check is made month by month, and a count is also replaced where the cars average under half of that origin's own mass per car of the year before. The record lists the cells set aside (`results.goods.china_car_cells`) and every replacement of more than 1,000 units (`results.goods.replaced_counts_latest_months`).
- **Rare-earth mass inside goods.** Magnet mass times 30%.
- **Declared from China, as magnets and inside goods.** Modelled magnet mass in goods declared from China divided by that mass plus the line mass of the magnet line declared from China. The origin is that of the good for the first and of the magnet for the second. In the goods section the magnet line is taken from the same update of the dataset as the goods (`results.goods.comparison.same_update`); the builder stops if a share of the declared line mass rounds to a different per cent on the two updates.
- **Goods without a factor.** Declared tonnes only, for nine groups (since 23 December 2026 the fans other than household fans are one of them); the subtotal of motors, generators and their parts; 1% of that mass; and, where a published figure allows it, an illustration of scale under a stated condition, in no total. Wind generating sets are a scenario by mass (declared tonnes over 158 tonnes of turbine per MW, times 141 kg of magnets per MW) and are in no total.
- **Chain of conversions.** Line mass, less coating (none in the central case), split by magnet type, times the rare-earth share of each type, split into elements: the steps of the element model printed one a row.
- **The feed of the Estonian plants.** Estonia's imports of rare-earth compounds from Russia are summed by month and year from `data/estonia_feed_monthly.csv`; Russia's share is that tonnage divided by Estonia's imports of the same compounds from all origins outside the EU in the same period. Metal imports are summed by origin and CN8 line over January to the latest month of 2026. Nothing is modelled. The builder stops if a month without imports, the last lot, a yearly total or a metal total printed on the page no longer matches the table.
- **Samarium-cobalt against NdFeB.** Shares of rare-earth magnet output by mass and by value from one expert table (2018, 2020) and from China's association figures; cobalt converted from dollars per pound; the tonnes of samarium-cobalt that world samarium output would allow at 25% to 36% samarium. Raw materials in a kilogram of magnet (modelled): content times annual price, from the lowest content at the lowest price to the highest at the highest, for cobalt and for samarium bought as oxide in a samarium-cobalt magnet and for neodymium plus praseodymium, both priced as neodymium oxide, in an NdFeB magnet; the metal share of each oxide comes from atomic masses.
- **Thread through Europe's chain.** Sold production by stage (PRODCOM, with 2025), Estonia's trade, and one ceiling: Estonia's tonnes of light-group compounds times the metal share of neodymium oxide (from atomic masses).
- **Grades.** Ratio of the mid-points of two purities of one oxide on one date; mid-point of each blank grade against the first.
- **Alloy from Estonia's metal imports (modelled, a comparison of scale).** Estonia's imports of rare-earth metal in the nine months divided by 32% or 30% rare earths, times 12 over 9, divided by the nameplate.
- **One group's magnet tonnes (modelled).** Division revenue of 2024 divided by Finland's value per kilogram of sold production and of exports.
- **Member states.** China-origin mass of April to September 2025 less the same months of 2024, in tonnes and per cent, by member state of declaration.

## Open item carried from 24 November 2026

The site's source ledger (`source_ledger.json`, outside this folder) still carries an older row for magnets. The
intended row is the IEA report of April 2026, 91% of magnet rare-earth refining and 94% of sintered magnets in
2024. It was not applied because the ledger is an input of builders that download and would rebuild many pages.
Apply it with the next deliberate refresh of those builders.

## Dated notes

- **24 November 2026.** The briefing was rewritten around direct EU imports and a six-month comparison with one
  planned plant. Sources were re-read before publication: the IEA's 85% is from the July 2026 announcement of its
  outlook and covers all rare-earth refining in 2025; the Neo release of 19 October 2026 says "up to 3,000 metric
  tonnes"; "block capacity" comes from the call of 10 November 2026; the US Department of Energy assessment is
  dated 24 February 2022.
- **25 November 2026.** Annual masses by declared origin were added (`out/comext_origins.json`) with the
  named-origin index and its range. The extracts were downloaded again and matched.
- **6 December 2026.** The page was rebuilt around the customs line. The monthly series was downloaded from January
  2023; all cells filed in November matched. Three further passes the same day are recorded in `PRODUCTION.md`.
- **11 December 2026.** The page was rebuilt around data: magnet types, elements inside the imports,
  magnets inside imported goods, Europe's chain in production and trade statistics, Estonia's trade with Russia,
  and the 2025 licensing by member state. The heading is unchanged.
- **16 December 2026.** The revision. The note answers one question and opens with the answer. Magnets inside
  imported goods became the first section and cover 23 goods from 2019 to October 2026; every tonnage names its kind
  of mass; new sections on samarium-cobalt against NdFeB, on Europe's chain stage by stage with production
  statistics for 2025, on the dated record of the two Estonian plants and on grades; the plant register carries
  dates and input origins. Two updates of the Comext dataset are in use and the page says which figure uses which:
  the magnet line by month and origin stays on the update of 13 November 2026 (to September 2026), against which
  every filed comparison is checked; the goods, and the magnet line beside them, use the update of 16 December 2026
  (to October 2026).
- **23 December 2026.** A follow-up on the feed of the two Estonian plants: the end of the Russian feed at Sillamäe (EU sanctions
  texts, dated statements, Estonia's customs record by month to October 2026) and the sourcing links of the Narva plant
  with a verdict on the ownership and control of its feed. Script `fetch_comext_estonia_feed.py` and tables
  `data/estonia_feed_*` added. The same day a second reading against the data (`PRODUCTION.md`): the household-fan factor now
  applies to CN 8414 51 00 alone and the four CN 8414 59 lines are a ninth group without a factor (`fetch_comext_goods.py` splits
  them; the goods tables were rebuilt offline from the saved responses of 16 December 2026).
