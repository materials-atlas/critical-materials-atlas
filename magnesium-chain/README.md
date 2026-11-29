# China makes 88% of primary magnesium, and the EU, Japan, South Korea and India buy 88% or more of their pure magnesium from it

The [research note](magnesium-chain.html) sets out where primary magnesium metal and magnesite are produced, how the
metal is made, where five traded forms come from and where six importing markets buy them. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python magnesium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/magnesium_exposure.json` (trade by weight, world exporters and importers, each market's suppliers, China's
  destinations, EU imports of the three primary metal forms, tonnage by exporter and code), for 2019 to 2024.
- `python magnesium-chain/record_magnesium.py` reads:
  - `evidence_inputs.json`: USGS tables and quotations (metal and compounds chapters, yearbooks, a quarterly survey),
    World Mining Data's magnesite table, SCRREEN2 factsheets, a Geological Survey of Norway note, a European Aluminium
    position paper and the customs headings, as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/magnesium_exposure.json`: trade by weight;
  - `out/magnesium_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/magnesium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Metal output and capacity shares divide each country's figure by the sum of the USGS country rows (USGS rounds its
  world totals); the sum must lie within 5% of the published total. Same for the yearbook table (1%).
- Capacity use = output divided by capacity, for China and for the sum of rows (2025), and for China at the end of 2023.
- Magnesite shares divide each country's gross weight by the sum of the USGS rows (US withheld, not included), and by
  the World Mining Data total (US included).
- Shaanxi's share of China's 2019 output = 518,000 t divided by 970,000 t, both from the 2019 yearbook.
- Trade shares are by customs net weight from BACI (HS 2017): 251910, 251990, 810411, 810419, 810430.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports divided by the
  market's total imports. The EU is the 27 member states as one market; trade between them is left out.
- China's metal exports over output = BACI 2024 exports under 810411, 810419 and 810430 (weight of goods) divided by
  USGS 2024 output; the bases differ, as the page says.
- EU imports of the three primary forms, and the share from China, are summed from the same codes for each year.

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if a `$name` is left unfilled, if the page uses a word or dash the house style excludes, or
if a sentence would read to the site's fact check as a top-miner share other than the atlas's own (China 67%,
magnesite, World Mining Data, 2024).
