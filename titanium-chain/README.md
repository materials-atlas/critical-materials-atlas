# China makes two-thirds of titanium sponge but ships little of it, and supplies half the traded pigment

The [research note](titanium-chain.html) sets out where titanium mineral concentrates, titanium dioxide pigment,
titanium sponge and titanium mill products are produced and traded, and where six importing markets buy them. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python titanium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/titanium_exposure.json` (trade by weight, world exporters and importers, each market's suppliers, tonnage by
  exporter and code), for 2019, 2023 and 2024.
- `python titanium-chain/record_titanium.py` reads:
  - `evidence_inputs.json`: USGS tables and quotations, JRC estimates and quotations, atomic weights and customs
    headings, as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/titanium_exposure.json`: trade by weight;
  - `out/titanium_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/titanium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Concentrate shares add each country's ilmenite and rutile rows (USGS, TiO2 content) and divide by the published
  combined world total. The ilmenite-only share divides by the ilmenite world total.
- Sponge shares divide each country's estimate by the USGS world total, which excludes the withheld US figure.
- Capacity shares divide yearend operating capacity by the USGS world total (pigment and sponge, 2025 and 2019).
- China's 2022 ilmenite share by gross weight divides yearbook table 14 (gross weight) by its total; by content, the
  2024 summary's 2022 row by its ilmenite total.
- Modelled: sponge as TiO2 = sponge tonnes times (47.867 + 2 × 15.999) / 47.867; divided by the TiO2 content of
  ilmenite and rutile output in the same year (2019, 2024, 2025). Assumes same-year feed, no losses, no stocks; leaves
  out US sponge.
- Trade shares are by customs net weight from BACI (HS 2017): concentrates 261400; pigment and oxides 320611 plus
  282300; unwrought titanium 810820; other titanium articles 810890.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports divided by the
  market's total imports. The EU is the 27 member states as one market; trade between them is left out.
- China's unwrought exports over its sponge output = BACI 2024 exports under 810820 divided by the USGS 2024 estimate.
- China's pigment exports over output (2022) = the two yearbook figures, both from a market-information company.

The builder stops if country rows do not add to the world totals, or if any sentence that states a result in words
no longer matches the data.
