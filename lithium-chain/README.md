# Australia mined 37% of lithium in 2024; China made 70% of lithium chemicals

The [research note](lithium-chain.html) follows lithium by its two routes, hard-rock concentrate and brine, to
lithium carbonate and lithium hydroxide. It sets out where lithium is extracted, where it is made into chemicals, who
exports each traded form and where six importing markets buy it. Cells and cathodes are in the
[battery manufacturing study](../battery-chain/battery-chain.html). The [claim register](PRODUCTION.md) records the audit
of the previous page.

Run from the repository root. Neither script needs network access.

- `python lithium-chain/extract_trade.py` reads the local BACI extract through `baci.py` (HS 2017 edition) and writes
  `out/lithium_tonnage.json`: trade by customs net weight for lithium carbonate (283691), lithium oxide and hydroxide
  (282520) and the basket 253090 that holds spodumene concentrate; world exporter and importer shares (by weight and
  value) in 2019 and 2024, each market's suppliers, where the leading exporters ship, and a 2017 to 2024 series of
  selected flows.
- `python lithium-chain/record_lithium.py` reads `evidence_inputs.json` (USGS, IEA, Western Australian government and
  WCO figures and quotations, with source links), `article.html.in` (the page text), `out/lithium_tonnage.json`,
  `out/lithium_trade.json` (trade by value, written earlier by `extract_baci.py`, unchanged) and, for one consistency
  check, `../out/mined_shares.json`. It writes the page and `out/lithium_chain.json` (inputs, results and the
  chokepoint-map entry).

## Calculations

- Output share = a country's USGS figure divided by the published USGS world total (United States excluded), in tonnes
  of lithium content, same year and edition.
- History: each year from the latest USGS edition read that covers it (2005, 2010, 2014, 2018 summaries; 2022 yearbook
  for 2018 to 2022; 2025 summary for 2023; 2026 summary for 2024 and 2025). Yearbook rows for Argentina and Chile are
  carbonate plus chloride; Chilean hydroxide is left out, as USGS leaves it out of the total.
- Gross-weight and content shares for 2022 = Australia's row of yearbook table 4 divided by the table totals.
- Concentrate grade = lithium content / gross weight; LCE factor = LCE / lithium content (table 4, Australia).
- Chemical shares (IEA estimates) = country / world in the annex tables of the 2025 (for 2024) and 2026 (for 2025) Outlooks.
- Modelled: China's chemical output minus its raw-material output (IEA, kt Li); assumes no stock change and no recycled
  feed in the chemical figure.
- Trade shares are by customs net weight. A market's share from an origin = that origin's tonnage in the market's
  imports divided by the market's total imports. The EU is the 27 member states as one market; trade between them is
  left out.
- Unit value = export value / export tonnage, US dollars a tonne.
- Basket check = Australia's 2530.90 exports divided by the USGS figure for its spodumene concentrate output (gross).
- Modelled: lithium in Chile's carbonate exports = tonnes exported times the formula content of lithium carbonate
  (18.8%), divided by Chile's USGS 2024 output; assumes pure carbonate and no stock change.
- Battery share of demand (IEA) = (electric vehicles + battery storage) / total demand, 2025.
- Price change = USGS real annual average for 2025 divided by 2022, minus one.

The builder stops if country rows do not add to the published world totals within 1%, if any sentence that states a
result in words no longer matches the data, if a template field is left unfilled, or if a sentence would read as
Australia's current mine share with another number.
