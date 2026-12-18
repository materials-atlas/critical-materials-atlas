# China makes 88% of primary magnesium, and the EU, Japan, South Korea and India buy 88% or more of their pure magnesium from it

The [research note](magnesium-chain.html) sets out where primary magnesium metal and magnesite are produced, how the
metal is made, where five traded forms come from and where six importing markets buy them. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

Since 16 December 2026 the note opens with the question it answers and adds European sections built on Eurostat
records and transcribed documents kept in `data/` (see [data/README.md](data/README.md)):

- `python magnesium-chain/fetch_magnesium_comext.py --cache DIR` (network, run by hand; DIR outside the repository)
  downloads Comext DS-045409 responses (nine customs lines, EU-27 and member states, annual 2019-2025 and monthly to
  October 2026; cars at eight digits; eight headings of goods) and PRODCOM DS-059358 and DS-059367.
- `python magnesium-chain/pull_magnesium_tables.py --cache DIR` turns them into the tables in `data/`.
- `python -m pytest magnesium-chain -q` runs the tests.

- `python magnesium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/magnesium_exposure.json` (trade by weight, world exporters and importers, each market's suppliers, China's
  destinations, EU imports of the three primary metal forms, tonnage by exporter and code), for 2019 to 2024.
- `python magnesium-chain/record_magnesium.py` reads:
  - `evidence_inputs.json`: USGS tables and quotations (metal and compounds chapters, yearbooks, a quarterly survey),
    World Mining Data's magnesite table, SCRREEN2 factsheets, a Geological Survey of Norway note, a European Aluminium
    position paper and the customs headings, as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/magnesium_exposure.json`: trade by weight;
  - `out/magnesium_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten;
  - the files in `data/` for the European sections.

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
- EU imports (Comext) are EU-27 imports from partners outside the EU (`EXT_EU27_2020`), by mass of goods; shares from
  China divide the China row by that total. Unit value = euros divided by kilograms.
- Magnesium content = mass of goods times the line's factor (`data/content_factors.json`), for a low, central and
  high grade mix; the one-at-a-time range moves one line's factor with the others at central (Modelled).
- Magnesium inside goods = 2025 imports from outside the EU times a factor per good (aluminium alloys by form, semis,
  aluminium goods, cars by number); range moves one factor at a time (Modelled). Aluminium imports are the aluminium
  note's own figures.
- SCRREEN3's method is reproduced as Comext imports minus exports of 8104 11, 8104 19 and 8104 30 times its factors
  (99.8%, 90%, 99.8%), averaged over 2020-2024.
- The three-layer table counts the links of `data/sourcing_links.json` by stage, and those naming China.
- `check_europe` stops the build when a sentence about Europe no longer matches these figures.

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if a `$name` is left unfilled, if the page uses a word or dash the house style excludes, or
if a sentence would read to the site's fact check as a top-miner share other than the atlas's own (China 67%,
magnesite, World Mining Data, 2024).
