# India's 32% of 2024 baryte output is a USGS estimate; the United States buys mostly from India, the EU from Morocco and China, and Japan and South Korea from China

The [research note](baryte-chain.html) sets out baryte output in three records (USGS, World Mining Data, BGS) and why they
differ, why India has no national series since 2015, how trade in natural barium sulphate (HS 251110) by weight and by value
differs from output, where six importing markets buy it, how crude and ground baryte are recorded in US statistics, and
which figures are for the United States only. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. Neither script needs network access.

- `python baryte-chain/extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2017 edition) and writes
  `out/baryte_exposure.json`: trade by customs net weight and by value for natural barium sulphate (251110), witherite
  (251120) and other sulphates of barium (283327); world exporter and importer shares in 2019, 2023 and 2024, each
  market's suppliers, where the leading exporters' shipments went, value per tonne, the flows left out by the weight screen,
  and a 2017 to 2024 series of world and selected exporters' tonnage.
- `python baryte-chain/record_baryte.py` reads:
  - `evidence_inputs.json`: USGS, World Mining Data, BGS, Indian Bureau of Mines, European Commission and US Federal
    Register figures and quotations, as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/baryte_exposure.json`: baryte trade by weight, value and market;
  - `out/baryte_trade.json`: trade by value for 251110 and 251120, written earlier by `extract_baci.py` and not rewritten;
  - `../out/mined_shares.json`: the atlas's stored share, for one consistency check.

  It writes the page and `out/baryte_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- USGS share = a country's 2024 figure over the published, rounded world total (8,000 thousand tonnes), which excludes the United States.
- World Mining Data share = a country's 2024 tonnes over the table's total; BGS share = a country's 2024 tonnes over the sum of the rows BGS lists. Both include the United States.
- Trade shares = an exporter's weight (or value) over world exports of HS 251110, 2019 and 2024.
- Weight screen: flows priced below US$15 a tonne are left out of shares by weight (in 2024 the United States to Canada flow, 901,782 t at US$6 a tonne); shares by value use every flow.
- Market shares = a supplier's weight (or value) in a market's imports over the market's total. The EU is the 27 members as one market, trade between them left out. A market that is the exporter in question is "own exporter".
- Value per tonne = an exporter's value over its weight, on flows that carry a weight.
- Exports over output = BACI 2024 exports (screened tonnes) over each record's 2024 output for that country.
- US import shares by form = crude (or ground) tonnes over the total of the same measure, USGS yearbook 2023 table 6.

No figure is modelled. The builder stops if the USGS rows do not add to the rounded world total, if World Mining Data's rows
do not add to its total, if the printed India share differs from `out/mined_shares.json`, if any sentence that states a result
in words no longer matches the data, if the page has an unfilled field or an excluded word or dash, or if a sentence holding
a country, a percentage and a mining word gives anything other than India's 32% of 2024.
