# The United States and Qatar produced 79% of helium in 2024; plants ran at under half their capacity in 2023

The [research note](helium-chain.html) sets out where helium is produced (extracted from natural gas), how the United
States' figure is built, how far output fell short of capacity, what became of the Federal Helium Reserve, how the
customs basket HS 2804.29 differs from helium, where six importing markets buy it, and what the national lines that
isolate helium show for the United States and the EU. The [claim register](PRODUCTION.md) records the audit of the
previous page.

Run from the repository root. The builder needs no network access.

- `python helium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/helium_exposure.json`: HS 2804.29 trade by weight and by value for 2019 and 2024 (world exporters and importers,
  each market's suppliers, the leading exporters' destinations, value per kilogram) and a 2017 to 2024 series of world
  tonnage, the main exporters' tonnage and China's imports by origin.
- `python helium-chain/record_helium.py` reads:
  - `evidence_inputs.json`: USGS, BLM, IEA, US Census, Eurostat and NIST figures and quotations, as transcribed and
    checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/helium_exposure.json`: basket trade by market;
  - `out/helium_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/helium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Output shares divide each country's figure by the published USGS world total, in million cubic metres; rows may differ
  from the rounded total by up to 3% (2% for the yearbook).
- US extraction share of 2024 = the 2025 edition's "extracted from natural gas" row over that edition's world total.
- US recovery over sales, 2023 = yearbook table 3 "recovered from natural gas" over "gaseous or Grade-A helium sold".
- Capacity use, 2023 = yearbook table 8 output over table 7 capacity.
- Storage against world output = yearbook table 4 conservation helium on 31 December 2023, and table 3 withdrawals
  minus acceptances in 2023, each over the 2023 world total; Cliffside 2024 = the 2025 edition's row over its world total.
- Tonnes per million cubic metres = 0.0047 t over 27.737 m³ (USGS footnote), times one million: about 169 t. Used only to
  set the Census helium export volume beside BACI's tonnage, and to express the USGS base price per kilogram.
- −429 °F in kelvin = (F + 459.67) × 5/9.
- Helium in the basket = the national helium line's value over the six-digit line's value (US Census imports and
  exports; Eurostat extra-EU imports).
- National-line shares = an origin's volume or value over the line's total for the year.
- Market shares = an origin's value (or weight) in a market's imports of HS 2804.29 over the market's total. The EU is
  the 27 members as one market, trade between them left out. Qatar is the leading exporter by value in 2024.
- Value per kilogram = an exporter's value over its weight, on flows that carry a weight.

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if the page has an unfilled field, if the page's own words use an excluded word or dash, or
if they call helium mined.
