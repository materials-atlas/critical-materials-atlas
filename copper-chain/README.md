# China made 45% of refined copper in 2024, mostly from imported feed; Chile led mining with 24%

The [research note](copper-chain.html) sets out where copper is mined, smelted and refined, how concentrate, blister and
anodes, refined copper, scrap and wire rod are traded, where six importing markets buy each form, and what three
published forecasts say about supply. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python copper-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/copper_exposure.json` (trade by weight, world exporters and importers, each market's suppliers, the leading
  exporters' destinations) for 2018, 2023 and 2024, and a 2017 to 2024 series of world tonnage, China's import share and
  the concentrate flows of implausibly low unit value.
- `python copper-chain/record_copper.py` reads:
  - `evidence_inputs.json`: USGS tables, IEA, ICSG and Australian government figures and quotations, customs headings,
    as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/copper_exposure.json`: trade by weight;
  - `out/copper_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/copper_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine and refinery shares divide each country's figure by the published USGS world total, in tonnes of copper. The
  2024 first estimates (2025 edition) are allowed to differ from their rounded world total by up to 500 kt.
- History shares divide each country by the world total of the latest USGS edition read that covers the year.
- Top five: the five largest rows of the year's table, over the world total. Top three of 2024: Chile, DR Congo, Peru.
- Electrowon share = leaching, electrowon row over the country's total mine output (USGS yearbook 2022, table 20).
- Smelter and refinery shares divide the USGS yearbook tables 21 and 22 by their grand totals; 2000 smelter output is
  gross weight, the basis of that year's table.
- China's primary refined output over its mine output = yearbook 2022 table 22 primary total over table 20 total.
- Trade shares are by customs weight from BACI (concentrate by gross weight). Concentrate is 260300; blister and anodes
  740200; refined copper 740311, 740312, 740313 and 740319; cathode 740311; scrap 740400; wire rod 740811.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports divided by the
  market's total imports. The EU is the 27 member states as one market; trade between them is left out. Markets
  importing under 10,000 t of a form are shown as such.
- Concentrate defect: tonnage from Papua New Guinea to the Philippines and North Korea, and tonnage priced below US$300 a
  tonne, by year. 2018 is the base year because 2019 to 2022 carry the defect.
- IEA demand growth = 2040 total over 2025 total in each scenario; additions = 2040 minus 2025 by sector (annex p. 347).
- Australian projection against the IEA = 2030 mine output (Table 11.1) over the IEA base-case mined supply for 2030
  (annex p. 348), minus one.
- ICSG utilisation = 2025 mine output over 2025 mine capacity.

## Note on the atlas's own data layer

In the atlas's harmonised store the copper rows labelled `processed` are refinery output: they match the USGS refinery
table (China 2022: 11.06 Mt), while USGS smelter output (10.39 Mt) is held as its own `smelter` stage. The page uses the
USGS tables directly.

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if the page has an unfilled field, or if a sentence would read as a different share for the
top miner than the atlas store's 24% for Chile.
