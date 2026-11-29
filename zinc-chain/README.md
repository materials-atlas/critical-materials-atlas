# China made 49% of refined zinc in 2022 and took 36% of traded concentrate in 2024, but exported almost none of its metal

The [research note](zinc-chain.html) sets out where zinc is mined and smelted, how ore and concentrate, zinc metal,
zinc alloys and scrap are traded, where six importing markets buy each form, what the official sources say about the
metals recovered with zinc, the smelter-fee statements of official bodies, and the published forecasts. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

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

  It writes the page and `out/zinc_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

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

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if the page has an unfilled field, if a house-style word appears, or if a sentence that holds a
share and a mine word could read as a top miner's share other than China's 34% of 2024.
