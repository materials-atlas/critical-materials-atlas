# China mines four-fifths of tungsten but ships a minority of the traded intermediates

The [research note](tungsten-chain.html) sets out where tungsten is mined, China's share of each traded form, what six
importing markets buy from China, what China's export licence of 4 February 2025 covers, and what the EU's import
record shows since. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run `python tungsten-chain/record_tungsten.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS and BGS tables, the texts of the Chinese announcements, industry association figures and
  customs nomenclature, as transcribed and checked on 29 November 2026, with source links;
- `article.html.in`: the page text;
- `out/tungsten_tonnage.json`: trade by weight for eleven HS 2017 codes, 2017 to 2024, and six markets' suppliers in
  2019 and 2024, written by `extract_tonnage.py` from the local BACI extract (through `baci.py`);
- `out/tungsten_eu_monthly.json`: EU27 monthly imports from outside the EU for eight CN8 lines, January 2022 to
  September 2026, written by `fetch_eu_monthly.py` (a network fetcher, run by hand, never by the builder);
- `out/tungsten_trade.json`: trade by value, written earlier by `extract_baci.py` and left unchanged.

It writes the page and `out/tungsten_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide China's figure by the published USGS world total of the same edition and year; BGS shares divide by the sum of BGS country rows.
- Trade shares are by customs net weight (and, where stated, by value) from BACI, per six-digit code, never summed across codes.
- A market's share from China = China's tonnage in the market's imports divided by its total imports. The EU is the 27 member states as one market; trade between them is left out.
- Modelled tungsten in concentrate = gross tonnes × 0.65 × 0.793 (65% WO3, the USGS reference grade); checked against the USGS figure for China's 2021 imports.
- EU windows follow the atlas's export-controls study: mean month of the 24 months before 4 February 2025, months 7 to 12 after (September 2025 to February 2026), and April to September 2026.
- EU unit value = euros divided by kilograms of all extra-EU imports in the window.

The builder stops if USGS country rows do not add to the world totals, or if any sentence that states a result in
words no longer matches the data.
