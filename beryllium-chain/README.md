# One company in Utah produced 53% of beryllium ore output in 2024; Kazakhstan shipped 89% of traded unwrought beryllium

The [research note](beryllium-chain.html) sets out where beryllium ore is produced and processed, how trade in beryllium
metal differs from ore output, where six importing markets buy it, and which figures describe the United States alone. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python beryllium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/beryllium_exposure.json` (trade by value and by weight, world exporters and importers, each market's suppliers, unit
  values by exporter, the largest flows, and the share of tonnes and value in flows priced below USD 50,000 a tonne), for
  2019, 2021, 2023 and 2024.
- `python beryllium-chain/record_beryllium.py` reads:
  - `evidence_inputs.json`: USGS tables and quotations (2002, 2012, 2017, 2022, 2025 and 2026 editions, the 2022
    yearbook and Professional Paper 1802-E), World Mining Data and BGS rows, European Commission shares, Materion's 2025
    annual report (company statement), OSHA quotations, US Census annual sums and customs headings, as transcribed and
    checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/beryllium_exposure.json`: trade by value and weight;
  - `out/beryllium_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/beryllium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Ore output shares (USGS) divide each country's figure in beryllium content by the published, rounded world total.
- Ore output shares (World Mining Data) divide each country's gross weight of concentrate by the published total; BGS
  shares divide by the sum of the country rows, since the API publishes no total.
- Content over weight: USGS 2024 content divided by World Mining Data 2024 gross weight, country by country.
- Long-run shares: United States and China over the world total in the USGS edition two years later (2024 from 2026), and
  over the sum of BGS rows.
- Company figures: thousand pounds times 0.45359237 to tonnes (Materion's ore content, production and reserves).
- Trade shares are from BACI (HS 2017; the beryllium subheadings are the same in HS 2022): 811212 unwrought beryllium and
  powders, 811213 waste and scrap, 811219 other beryllium articles, by value.
- A market's share from the leading world exporter = that exporter's sales to the market divided by the market's total
  imports. The EU is the 27 member states as one market; trade between them is left out.
- Combined metal share: an exporter's value under 811212 and 811219 together over the two codes' world value.
- Unit value = exporter's value divided by its tonnes, flows without weight left out.
- Low-price screen: tonnes and value in flows priced below USD 50,000 a tonne, divided by the code's totals. The threshold
  sits below USD 60 a kilogram, the USGS 2024 unit value of beryllium in master alloy (USD 1,500 per kilogram of
  beryllium) times the 4% content USGS uses.
- US shares (ten-digit lines 7405.00.6030, 7409.90.1030/5030/9030, 8112.12-8112.19): one country's annual kilograms or
  dollars over the all-country total, from monthly Census records summed by year.

The builder stops if country rows do not add to the published world totals, if published shares do not add to 100, or if
any sentence that states a result in words no longer matches the data.
