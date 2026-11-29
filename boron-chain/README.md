# Turkey and the United States shipped 91% of refined borax exports by value in 2024; national output figures are in units that cannot be added

The [research note](boron-chain.html) sets out how each country reports borate output and in what product, which figure
the atlas leads with and why, how far the records for Turkey differ, what the 73% reserve share is, how natural borates,
boric acid and refined borax trade differ, where six importing markets buy each, and which figures are for the United
States only. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. Neither script needs network access.

- `python boron-chain/extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2017 edition, the default for these years) and writes
  `out/boron_exposure.json`: trade by customs net weight and by value for natural borates (252800), boron oxides and boric
  acids (281000), refined borax (284011 and 284019), other borates (284020) and peroxoborates (284030); world exporter and
  importer shares in 2019 and 2024, each market's suppliers, where Turkey's and the United States' shipments went, and a
  2017 to 2024 series of world and selected exporters' tonnage.
- `python boron-chain/record_boron.py` reads:
  - `evidence_inputs.json`: USGS, World Mining Data, BGS, European Commission, Eti Maden and Rio Tinto figures and
    quotations, as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/boron_exposure.json`: borate trade by weight, value and market;
  - `out/boron_trade.json`: trade by value for 252800 and 281000, written earlier by `extract_baci.py` and not rewritten;
  - `../out/mined_shares.json`: the atlas's stored mine share, for one consistency check.

  It writes the page and `out/boron_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- World Mining Data share = a country's 2024 tonnes over the table's total; the rows are tonnes of different products.
- BGS share = Turkey's 2024 tonnes over the sum of the ten rows BGS lists for 2024.
- Eti Maden's reserve share = its Turkey row over its own total, which includes an "Others" row USGS does not print.
- Change in the US import unit value = 2023 over 2021, and 2025 over 2023, minus one (USGS, US dollars a tonne).
- Trade shares = an exporter's value (or weight) over world exports of the line, 2019 and 2024; refined borax is
  284011 plus 284019, the USGS definition.
- Market shares = a supplier's value (or weight) in a market's imports of the line over the market's total. The EU is the
  27 members as one market, trade between them left out. A market that is the exporter in question is "own exporter".
- Value per tonne = an exporter's value over its weight, on flows that carry a weight.

No figure is modelled. The builder stops if the World Mining Data rows do not add to its total, if the printed Türkiye share
differs from `out/mined_shares.json`, if any sentence that states a result in words no longer matches the data, if the
page has an unfilled field or an excluded word or dash, or if a sentence holding a country, a percentage and a mining word
gives anything other than Türkiye's 45% of 2024.
