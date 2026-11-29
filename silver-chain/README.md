# About three-quarters of mined silver came from lead-zinc, copper and gold mines in 2025; China took 94% of traded silver concentrate

The [research note](silver-chain.html) sets out where silver is mined and from which kinds of mine, how silver
concentrate, silver powder and unwrought silver are traded, where six importing markets buy each form, how much of the
trade in unwrought silver is investment metal, what silver is used for, and what the Silver Institute's market balance
does and does not show. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python silver-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/silver_exposure.json`: trade by customs weight and by value for 2616.10, 7106.10, 7106.91 and 7106.92 in 2018,
  2023 and 2024 (world exporters and importers, each market's suppliers, the leading exporters' destinations), and a
  2018 to 2024 series of world tonnage, China's import shares and the low-priced unwrought silver tonnage.
- `python silver-chain/record_silver.py` reads:
  - `evidence_inputs.json`: USGS tables, World Silver Survey 2026 and IEA figures and quotations, customs headings, as
    transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/silver_exposure.json`: trade by weight and by value;
  - `out/silver_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/silver_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide each country's figure by the published USGS world total, in tonnes of silver; the rows must add to
  the rounded total within 1%.
- History shares (2018 to 2022) divide the USGS yearbook's table 8 (kilograms) by its world total; 2023 comes from the
  2025 summary, 2024 and 2025 from the 2026 summary.
- World Silver Survey figures are converted from million troy ounces at 31.1035 tonnes per million ounces; the 2025
  world total must reproduce the survey's 26,331 t within 2 t.
- Source-metal shares, 2025 = each source's ounces over world mine output; primary = one minus non-primary over the
  total; other = non-primary less lead-zinc, copper and gold. They must match the survey's printed percentages within
  0.15 points. 2022 shares are those USGS quotes from the 2023 survey.
- Demand shares = each use over total demand, 2025. Industrial over mine = industrial demand over mine output.
- Consecutive deficits = years with a negative market balance, counted back from 2025.
- ETP holdings over mine output = end-2025 holdings in tonnes over 2025 mine output (both from the survey).
- Trade shares are by customs weight from BACI (concentrate by gross weight) and, where stated, by value. Concentrate
  is 261610, powder 710610, unwrought silver 710691, semi-manufactured silver 710692.
- Low-priced tonnage: unwrought silver flows whose unit value is under a third of the year's average USGS silver price
  per kilogram (price per troy ounce times 32.1507) are counted separately and left out of shares by weight for that
  line. In 2024 this removes 6,586 t, of which 4,989 t from Russia to Armenia at $78 a kilogram.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports divided by the
  market's total imports. The EU is the 27 member states as one market; trade between them is left out. Markets
  importing under 1,000 t of concentrate or under 100 t of a metal line are shown as such.
- Value ceiling on concentrate = the 2024 world value of 261610 divided by the 2024 average silver price per kilogram.

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if the page has an unfilled field or a word the house style excludes, or if a sentence would
read as a share of mine output for any country other than Mexico's 24% of 2025 (the USGS estimate a site-wide check
reads).
