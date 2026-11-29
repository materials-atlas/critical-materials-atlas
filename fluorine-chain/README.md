# Fluorine: China produced 58% of fluorspar in 2024 but sold 7% of the acid grade traded, and 55% of the hydrogen fluoride

The [research note](fluorine-chain.html) sets out where fluorspar is produced, by grade where the sources allow, how
China's share moved across USGS editions, how each traded form (acid-grade and metallurgical-grade fluorspar,
hydrogen fluoride, complex fluorine salts, fluoropolymers) is traded and where six importing markets buy it, what is
known of fluorine recovered from phosphate rock, and the US and EU figures. The [claim register](PRODUCTION.md)
records the audit of the previous page. Battery cells are in the [battery-chain study](../battery-chain/battery-chain.html)
and phosphate rock in the [phosphate study](../phosphate-food-chain/phosphate-food-chain.html).

Run from the repository root. Neither script needs network access.

    python fluorine-chain/extract_exposure.py   # only when the BACI extract changes
    python fluorine-chain/record_fluorine.py

`extract_exposure.py` reads the local BACI extract (HS 2017 tables) through `baci.py` and writes
`out/fluorine_exposure.json`: for 2017, 2019, 2022, 2023 and 2024 and for codes 252922, 252921, 281111, 282612,
282630, 282690, 390461 and 390469, world exporters and importers by weight (and exporters by value), each of six
markets' suppliers, China's own imports and exports, and where the main producers send each grade of fluorspar.

`record_fluorine.py` reads:

- `evidence_inputs.json`: USGS, British Geological Survey, European Commission, IEA, US International Trade Commission
  and WCO tables and quotations, as transcribed and checked on 29 November 2026, with source links;
- `article.html.in`: the page text;
- `out/fluorine_exposure.json`: trade by weight, by form and by market;
- `out/fluorine_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/mined_shares.json`, read only: the atlas's mine-share store, for one consistency check (China 58%, 2024).

It writes the page and `out/fluorine_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Output shares divide each country's figure by the published USGS world total (2026 edition for 2024 and 2025,
  2025 edition for 2023 and its first figure for 2024), in tonnes of fluorspar of all grades. The 2025 share is also
  given against the sum of the country rows, because the 2025 world total is rounded.
- Shares for 2018 to 2022 divide China's figure by the world total in table 8 of the 2022 yearbook. The unspecified
  share of 2022 = "other and unspecified" / world total; acid share of a country = its acid grade / its total.
- Reserve shares divide the USGS reserve figures (100% CaF2) by the world total.
- BGS shares divide China's production row by the sum of the production rows the agency lists; the previous page's
  figures are reproduced by dividing over production, import and export rows together.
- Trade shares are by customs net weight from BACI, by six-digit code. A market's share from an exporter = that
  exporter's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as
  one market; trade between them is left out. Markets buying under 500 t get no share. "Own exporter" marks a market
  that is, or contains, the leading exporter.
- China's fluorspar imports and exports = the sum of codes 252921 and 252922. Imports over output = that sum for 2024
  divided by the USGS 2024 figure for China (different bases, stated on the page).
- US fluorosilicic acid ratio = the USGS fluorspar equivalent for 2025 (73,000 t) divided by US apparent fluorspar
  consumption in 2025 (370,000 t); different bases, stated on the page.

The builder stops if the USGS country rows do not add to the world totals (within 3%, the totals being rounded), if
the yearbook grade totals do not add to its world totals, if China's 2024 share differs from the store, if a
template field is left unfilled, if any sentence that states a result in words no longer matches the data, or if a
sentence that names a country, a percentage and a word like "mined" carries any figure other than China's 58%.
