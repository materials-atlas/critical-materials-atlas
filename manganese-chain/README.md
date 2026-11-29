# China produces little manganese ore but makes most of the alloy and nearly all the battery-grade sulphate

The [research note](manganese-chain.html) sets out where manganese ore, manganese alloys, manganese metal and
battery-grade manganese sulphate are produced and traded, and where six importing markets buy them. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python manganese-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/manganese_exposure.json` (trade by weight, world exporters and importers, each market's suppliers, tonnage by
  exporter and code), for 2019, 2023 and 2024.
- `python manganese-chain/record_manganese.py` reads:
  - `evidence_inputs.json`: USGS tables and quotations, IEA and industry-association statements, customs headings, as
    transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/manganese_exposure.json`: trade by weight;
  - `out/manganese_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/manganese_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Ore output shares divide each country's figure by the published USGS world total, in manganese content.
- History shares divide each country by the world total of the latest yearbook read that covers the year; 2024 is from
  the 2026 summary.
- Gross-weight and content shares for 2023 divide the two rows of USGS yearbook table 6 by their totals.
- Alloy output shares divide USGS yearbook table 7 (2023, gross weight, United States withheld) by its grand total.
- Trade shares are by customs net weight from BACI. Ore is 260200; alloys are 720211, 720219 and 720230; metal is
  811100.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports divided by the
  market's total imports. The EU is the 27 member states as one market; trade between them is left out.
- China's alloy exports over its output = BACI 2023 exports of the three alloy codes divided by USGS 2023 output.
- India's exports over output = BACI 2023 exports (720230, and all three codes) divided by USGS 2023 output (silicomanganese,
  and both alloys).
- Modelled: South Africa's contained manganese in ore exports = its BACI 2024 ore exports times its 2023 production
  grade (USGS content over gross weight), divided by its 2024 USGS output. Assumes exports carry the production grade
  and ignores stocks.
- The old-series basis check sums, over South Africa, Gabon and China, the gaps in points between the old chart values
  and the USGS gross-weight and content shares for 2000, 2020 and 2021.

The builder stops if country rows do not add to the world totals, or if any sentence that states a result in words
no longer matches the data.
