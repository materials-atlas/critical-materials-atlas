# Where the EU gets its zinc, and how far it depends on China; with the world picture of mining, smelting and trade

The [research note](zinc-chain.html) opens with the question it answers and a three-sentence answer, then sets out,
for the EU-27: imports and exports by stage, origin, member state and month (Eurostat, 2019 to October 2026); the
zinc inside the concentrate trade (Modelled, on stated grades); the EU's smelters and mines (USGS country tables and a
plant register with capacity kept apart from output); the record of curtailments, imports and closures from 2021 to
2026; the zinc inside imported coated steel (Modelled) and the goods left out; the finest customs split of each line;
three layers of evidence by stage with documented sourcing links; and a cross-check with SCRREEN and the Joint
Research Centre's information system. The world sections of 29 November 2026 follow: where zinc is mined and smelted,
how each form is traded, where six markets buy, the by-products, smelter fees and forecasts. The
[claim register](PRODUCTION.md) records every change.

Run from the repository root. The builder needs no network access.

- `python zinc-chain/fetch_comext_bulk_zinc.py RAW_FOLDER/bulk` and `python zinc-chain/fetch_prodcom_zinc.py RAW_FOLDER/eurostat`
  (network, no key; RAW_FOLDER outside the repository) download Eurostat's monthly Comext bulk files, keeping the
  study's lines, and the PRODCOM responses. `python zinc-chain/pull_eu_zinc.py RAW_FOLDER` turns them into the
  tables in `data/` (see [data/README.md](data/README.md)). The site build runs none of the three.

- `python zinc-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/zinc_exposure.json` (trade by weight, world exporters and importers, each market's suppliers, the leading
  exporters' destinations) for 2018, 2023 and 2024, a 2017 to 2024 series of world tonnage and China's shares, and the
  flows left out as implausible.
- `python zinc-chain/record_zinc.py` reads:
  - `evidence_inputs.json`: USGS, ILZSG, IEA, Australian government and European Commission figures and quotations,
    customs headings, as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/zinc_exposure.json`: trade by weight;
  - `out/zinc_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  - `europe.html.in` and the files in `data/`, through `europe_section.py`, for the European sections.

  It writes the page and `out/zinc_chain.json` (inputs, results, the chokepoint-map entry, the `three_layers`
  block and the European figures).
- `python -m pytest zinc-chain -q` runs the tests.

## Calculations (European sections)

- EU imports and exports: sums over CN8 lines and months of Comext bulk rows with an EU-27 reporter and a partner
  outside the EU-27; shares are of declared mass. 2026 covers January to October.
- Zinc in concentrate (Modelled): declared mass times a grade of 45.4%, 50.65% (central) or 55.9%, the range of
  Boliden's five mines in 2025; net imports use imports minus exports. Moisture is not deducted.
- EU smelter and mine output: sums of the USGS country rows (primary and secondary where printed).
- Metal balance: smelter output plus imports minus exports of unwrought zinc not alloyed; alloys and stocks left out.
- Zinc inside hot-dip coated steel (Modelled): coating mass ÷ (sheet thickness × 7,850 kg/m³ + coating mass), with
  Z140 on 1.0 mm sheet central, Z100 and Z275, 0.5 and 2.0 mm one at a time, and all low or all high; applied to
  imports of CN 7210 41, 7210 49, 7212 30, 7225 92 and 7226 99 30.
- Extraction-stage import reliance for the cross-check (Modelled): zinc in net concentrate imports of 2019 and
  2020 (average) over that plus 2020 EU mine output.
- Three layers: counts of the links in `data/sourcing_links.json` by stage; a link names a seller, owner or origin
  when the seller is named or the relation is an origin statement.

## Calculations (world sections)

- Mine shares divide each country's figure by the published USGS world total, in tonnes of zinc content. The 2025
  estimate rows may differ from their rounded total by up to 500 kt (they add to 12,540 against 13,000).
- Top five of 2024: China, Peru, Australia, India and Mexico over the world total.
- Smelter shares of 2022 divide yearbook table 17 (gross weight) by its grand total; China's share is also given over
  the sum of the country rows (13,404 kt), which the builder allows to differ from the total by up to 4.5%.
- History shares divide China by the world total of the latest yearbook read that covers the year.
- China's primary smelter output over its mine output, 2022 = table 17 China primary over table 16 China.
- By-product shares divide China by the world total of each USGS 2026 table (gallium primary low-purity output,
  indium and cadmium refinery output).
- Trade shares are by customs weight from BACI (ore and concentrate by gross weight). Codes: concentrate 260800;
  unwrought zinc not alloyed 790111 and 790112; high grade 790111; alloys 790120; scrap 790200.
- Flows of unwrought zinc (7901) recorded below US$1,000 a tonne are left out of every share. The floor is under half
  the lowest annual average LME cash price of 2017 to 2024 (102.71 US cents a pound in 2020, about US$2,264 a tonne).
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports divided by the
  market's total imports. The EU is the 27 member states as one market; trade between them is left out. Markets
  importing under 10,000 t of a form are shown as such.
- Herfindahl index = sum of squared exporter shares by weight, times 10,000.
- Checks against USGS: China's 2022 concentrate imports in BACI against the yearbook's 4.1 Mt (within 0.05 Mt); US
  imports of unwrought zinc from Canada in BACI 2024 against the USGS 2021 to 2024 import share (within 8 points).

The builder stops if any European sentence no longer matches the data (the checks in `europe_section.py`), if a
table is not in a labelled wrapper or a table or chart does not say its question, if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if the page has an unfilled field, if a house-style word appears, or if a sentence that holds a
share and a mine word could read as a top miner's share other than China's 34% of 2024.
