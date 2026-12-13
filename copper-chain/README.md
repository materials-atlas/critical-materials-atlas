# Copper: China made 45% of refined copper in 2024 and Chile led mining; the EU imported 3.5 Mt of concentrate in 2025

The [research note](copper-chain.html) opens, since 13 December 2026, with Europe's own position: EU trade in each form
of copper by origin and member state, EU production, a register of the EU's smelters, refineries and mines, the copper
content of concentrate as reported, two recorded disruptions (Panama and Indonesia; Russian refined copper) and a
Modelled conversion of concentrate imports into copper. It then sets out where copper is mined, smelted and refined in
the world, how concentrate, blister and anodes, refined copper, scrap and wire rod are traded, where six importing
markets buy each form, and what three published forecasts say about supply. The [claim register](PRODUCTION.md)
records both revisions.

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

  - `data/europe_inputs.json` and the Eurostat tables in `data/` (see `data/README.md`), for the European sections.

  It writes the page and `out/copper_chain.json` (inputs, results, the European results and the chokepoint-map entry).

- Network scripts, run by hand and never by the site build: `python copper-chain/fetch_eu_copper.py --cache <folder>`
  downloads the Eurostat responses into a folder outside the repository; `python copper-chain/pull_eu_copper.py --cache
  <folder>` turns them into the tables in `data/`.
- Tests: `python -m pytest copper-chain -q`.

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

## Calculations for the European sections (added 13 December 2026)

- EU trade is the EU-27 with countries outside the EU, by declared origin; trade between member states is left out.
  Net imports = imports minus exports. Unit value = import value over import mass.
- Scrap = the sum of CN 74040010, 74040091 and 74040099. Shares of origins and destinations are by mass.
- Member-state tables use the importing member state as declared; Russia's monthly cathode figures are the sum of the
  member states' imports from Russia (they equal the EU-27 annual figure within 1 thousand tonnes).
- PRODCOM: EU-27 figures as published with Eurostat's flags; sold production 2019 to 2025, total production 2025.
- KGHM reconciliation: Głogów plus Legnica electrolytic copper in 2024, minus Cedynia wire rod and oxygen-free rod,
  set beside Poland's sold production of refined copper in 2024.
- Register total for 2024: the sum of reported cathode output of the plants in the register (Aurubis fiscal year to
  30 September 2024; Austria from USGS).
- Chile's grade ratio = COCHILCO fine copper in concentrate exports over customs gross weight of ore and concentrate
  exports, by year.
- Modelled copper content of 2025 concentrate imports = imports by customs weight times a grade: central Chile's 2025
  ratio, low KGHM's 2024 grade, high the ICSG typical grade; one input moved at a time.
- Disruption tables: imports from Indonesia and Panama, and from Russia, by year and member state; 2026 is January to
  September.

## Note on the atlas's own data layer

In the atlas's harmonised store the copper rows labelled `processed` are refinery output: they match the USGS refinery
table (China 2022: 11.06 Mt), while USGS smelter output (10.39 Mt) is held as its own `smelter` stage. The page uses the
USGS tables directly.

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data (world or European), if a data file carries columns the site's publication guard rejects, if the page has an unfilled field, or if a sentence would read as a different share for the
top miner than the atlas store's 24% for Chile.
