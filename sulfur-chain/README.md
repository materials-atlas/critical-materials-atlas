# China produced 23% of sulphur in 2024; five Gulf states produced 24% and shipped 52% of the elemental sulphur traded

The [research note](sulfur-chain.html) sets out what USGS counts as sulphur "in all forms", where it comes from (oil
refineries, gas plants, metal smelters, and a little from pyrites and Frasch sulphur), which countries produce it and
which export it, where six importing markets buy elemental sulphur (HS 2503) and sulphuric acid (HS 2807), what the
acid is used for, what the IEA reports for 2026, and whose forecast the claim of a coming shortfall is. The
[claim register](PRODUCTION.md) records the audit of the previous page. The folder keeps its US-spelt name so that the
page keeps its address.

Run from the repository root. The builder needs no network access.

- `python sulfur-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/sulfur_exposure.json`: HS 2503 and HS 2807 trade by weight (and value) for 2019 and 2024, world exporters and
  importers, each market's suppliers, the share from the leading exporter and from the five Gulf states, the origins of
  a few large importers, the destinations of a few large exporters, and a 2017 to 2024 series.
- `python sulfur-chain/record_sulfur.py` reads:
  - `evidence_inputs.json`: USGS, IEA, WCO and journal figures and quotations, as transcribed and checked on
    29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/sulfur_exposure.json`: trade by weight and by market;
  - `out/sulfur_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/sulfur_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Output shares divide each country's figure by the published USGS world total, in thousand tonnes of sulphur content;
  rows may differ from the rounded total by up to 2%.
- The five Gulf states are Iran, Kuwait, Qatar, Saudi Arabia and the United Arab Emirates, the five USGS lists by name.
  Their output share is the sum of their rows over the world total; 2019 and 2023 from the yearbook, 2024 and 2025 from
  the 2026 summary.
- Shares by source divide each yearbook table 11 "of which" row by the world total. Oil and gas = natural gas + natural
  gas and petroleum + petroleum. By-product = oil and gas + metallurgy. Worked for sulphur (discretionary) = Frasch and
  native + pyrites.
- Country source shares divide a country's source row by its total (table 11, 2023). China's share of pyrites = China's
  pyrites row over the world pyrites row.
- Trade shares are by customs net weight from BACI, 2024 with 2019 for comparison. HS 2503 and HS 2807 are never added.
- A market's share from a supplier = that supplier's tonnage in the market's imports over the market's total imports. The
  EU is the 27 members as one market, trade between them left out. "Own exporter" marks a market that is the exporter.
- Wider Middle East (for comparison with the IEA only) = the five Gulf states + Oman + Bahrain + Iraq.
- Exports over output = a country's HS 2503 exports in tonnes over its USGS 2024 output in tonnes of sulphur content.
- HS 2503 trade over world output = world HS 2503 tonnage over USGS world output, on different bases (product weight
  against sulphur content in all forms).
- Acid trade over use = world HS 2807 tonnage (2024) over the 246 million tonnes of acid a year in Maslin et al. (2021
  baseline).
- The paper's shortfall over its baseline = 100 and 320 million tonnes over 246 million, to check its own 40% and 130%.
- US-only shares: by-product acid = "other forms" over total production (2024); phosphatic fertilisers and copper ores
  over total sulphuric acid sold or used (2023); copper over total by-product acid (2023).

The builder stops if country or source rows do not add to the world totals, if any sentence that states a result in
words no longer matches the data, if the page has an unfilled field, if the page's own words use an excluded word or
dash, call sulphur mined, or use US spelling outside quotations and source titles.
