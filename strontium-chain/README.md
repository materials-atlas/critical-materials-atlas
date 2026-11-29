# Iran's share of 2024 celestite output is 58% or 50% depending on the record, and an estimate in both; Germany ships 63% of strontium carbonate by value

The [research note](strontium-chain.html) sets out how BGS and USGS record celestite output, which figure the atlas leads
with and why, how far the records for Iran, Spain, Mexico and Turkey differ, why celestite cannot be followed in trade, who
ships strontium carbonate, where six importing markets buy it, and which figures are for the United States only. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. Neither script needs network access.

- `python strontium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2017 edition) and writes
  `out/strontium_exposure.json`: trade by customs net weight and by value for strontium carbonate (283692), the
  strontium-or-barium oxides (281640) and the mineral basket that holds celestite (253090); world exporter and importer
  shares in 2019 and 2024, value per tonne, each market's suppliers, where the main exporters' shipments went, and a 2017
  to 2024 series of world and selected exporters' tonnage and value, with Iran's basket exports to China.
- `python strontium-chain/record_strontium.py` reads:
  - `evidence_inputs.json`: USGS, BGS, IGME and European Commission figures and quotations, as transcribed and checked on
    29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/strontium_exposure.json`: trade by weight, value and market;
  - `out/strontium_trade.json`: trade by value for 283692 and 281640, written earlier by `extract_baci.py` and not rewritten;
  - `../out/mined_shares.json`: the atlas's stored mine share, for one consistency check.

  It writes the page and `out/strontium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- BGS share = a country's tonnes over the sum of the countries BGS lists for the year (Iran's row is an Iranian year).
- USGS share = a country's 2024 tonnes over the sum of the rows of the 2026 summary (399,700 t; printed total 400,000).
- Spain's basis = BGS and USGS figures for 2019 to 2021 set beside IGME's concentrate tonnage and SrSO4 content.
- Trade shares = an exporter's value (or weight) over world exports of the line, 2019 and 2024.
- Market shares = a supplier's value (or weight) in a market's imports of the line over the market's total. The EU is the
  27 members as one market, trade between them left out. A market that is, or contains, the leading exporter is "own exporter".
- Value per tonne = an exporter's value over its weight, on flows that carry a weight.

No figure is modelled. The builder stops if Iran's BGS share differs from `out/mined_shares.json` or no longer reads 58%,
if any sentence that states a result in words no longer matches the data, if the page has an unfilled field or an excluded
word or dash, or if a sentence holding a country, a percentage and a mining word gives anything other than Iran's 58% of 2024.
