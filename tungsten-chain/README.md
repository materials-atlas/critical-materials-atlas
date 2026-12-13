# Tungsten: China mines four-fifths; the EU exports concentrate and scrap and buys its intermediates from China and Vietnam

The [research note](tungsten-chain.html) sets out Europe's own record (EU imports and exports by customs line, origin
and member state; production statistics; a register of EU mines and plants; the tungsten content of each traded
form; prices and the record since China's control of February 2025; tools and steel), then the world picture: where
tungsten is mined, China's share of each traded form, what six importing markets buy from China, and what China's
export licence of 4 February 2025 covers. The [claim register](PRODUCTION.md) records the audits of 29 November and
13 December 2026.

Run `python tungsten-chain/record_tungsten.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS and BGS tables, the texts of the Chinese announcements, industry association figures,
  customs nomenclature, and (block `europe`, added 13 December 2026) USGS country output, content factors, the
  quarterly APT quotation as printed by a producer, the Commission's 2023 study, company statements and the plant
  register, each with its source;
- `article.html.in`: the page text;
- `data/*.csv`, `data/prodcom.json`: Eurostat tables written by `fetch_tungsten_eu.py` (a network fetcher, run by
  hand, never by the builder; see `data/README.md`);
- `out/tungsten_tonnage.json`: world trade by weight, written by `extract_tonnage.py` from the local BACI extract;
- `out/tungsten_eu_monthly.json`: EU monthly imports as read on 29 November 2026 (`fetch_eu_monthly.py`), kept for
  the filed table of that date; the builder checks that it agrees with `data/` on 2024;
- `out/tungsten_trade.json`: trade by value, written earlier by `extract_baci.py` and left unchanged.

It writes the page and `out/tungsten_chain.json` (inputs, results and the chokepoint-map entry). Tests:
`python -m pytest tungsten-chain -q`.

## Calculations

- Mine shares divide China's figure by the published USGS world total of the same edition and year; BGS shares divide by the sum of BGS country rows.
- EU mine output = Austria + Portugal + Spain in the USGS 2024 country chapters (tonnes of tungsten).
- World trade shares are by customs net weight (and, where stated, by value) from BACI, per six-digit code, never summed across codes.
- EU shares divide a declared origin's net mass by the extra-EU total of the same line and period; member-state shares divide by the sum of member states.
- Unit values = euros divided by kilograms of all extra-EU imports in the period; quarterly from the monthly file.
- Modelled tungsten content = tonnes of product x tungsten per tonne: concentrate 0.515 (USGS) with 0.230 (Austria 2024: 835 t W in 3,630 t) as low end; APT 0.885 x 0.793; WO3 0.793; WC 183.84 / (183.84 + 12.011); ferrotungsten 0.80 (0.75 to 0.85); powder and unwrought 1.00 (0.95); wire and bars 0.95; other articles 0.80. Ranges move one factor at a time. Scrap and tools are not converted.
- Upper bound for tungsten in inserts = tonnes x 0.90 x 0.939 (a straight grade of 90% WC, industry association).
- Cross-check: euros per kilogram of tungsten in tungstates (at APT content) and in oxides, 2024.
- Episode windows follow the atlas's export-controls study: mean month of the 24 months before 4 February 2025, months 7 to 12 after (September 2025 to February 2026), and April to September 2026.

The builder stops if USGS country rows do not add to the world totals, if the two Eurostat downloads disagree on
2024, if member states do not add up to the EU, if two placeholders share a name, or if any sentence that states a
result in words no longer matches the data.
