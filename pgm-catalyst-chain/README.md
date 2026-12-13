# Platinum, palladium and rhodium: supply by metal, Europe's refiners and the record since 2022

The [research note](pgm-catalyst-chain.html) sets out mine production, refining, Europe's trade and output,
plan-based supply, automotive demand, recycling and the record since 2022 for each metal separately. The
[claim register](PRODUCTION.md) gives every claim's disposition.

## Build

Run `python pgm-catalyst-chain/record_pgm.py` from the repository root. The builder needs no network access and
stops with a plain message when a sentence on the page would no longer match the numbers. It reads:

- `evidence_inputs.json`: USGS and Johnson Matthey tables (25 November 2026) and the figures and exact quotations
  added on 13 December 2026, with every source;
- `article.html.in`: the page text; `filed_2026-11-25.html.in`: the superseded screens, kept as filed;
- `data/`: the records listed in `data/README.md`;
- `out/pgm_trade.json`: the frozen BACI extract written by `extract_baci.py` (trade appendix);
- the atlas's `out/mined_years.json`, for the BGS all-PGM series quoted in the correction of 25 November.

It writes the page and `out/pgm_chain.json` (inputs, results and the chokepoint-map entry).

`python pgm-catalyst-chain/fetch_eu_records.py` refreshes the Eurostat files in `data/` (network; never run by the
site build). Tests: `python -m pytest pgm-catalyst-chain -q`.

## Calculations

- USGS shares divide each country's 2024 mine production by the published world total; reserve shares are of the countries listed.
- Johnson Matthey figures are stored in thousand troy ounces and shown in tonnes (1,000 oz = 0.0311035 t).
- EU trade: the three metal lines use the supplementary unit (grams of metal); other lines use net mass. Shares are of the EU's imports from outside the EU. Russia's 2024 share leaves out two Turkish-origin records at about five euro cents per gram.
- Refinery capacity totals add the USGS capacities of the four South African refineries listed (Heraeus's are USGS estimates).
- Supply plan (Modelled): each mine keeps its latest reported output to the last year of its stated life; Sibanye-Stillwater's South African output follows its guidance (1,850 to 1,600 thousand 6E ounces, 2025 to 2030) and then stays flat; Lac des Iles produces half in 2027 and nothing after; Russia, North America's remainder and others stay at 2025. Each region's 2025 total equals Johnson Matthey's 2025 producer sales. Cases move one assumption.
- Automotive demand (Modelled): 2025 demand times (1 - EV share x BEV share of EVs in the year) / (same in 2025), times a loading factor in the loading cases. Central: EV share 25% (2025), 28% (2026), 50% (2035), straight line for 2030; BEV share of EVs 70%.
- Catalysts sent to recycling: the sum over member states that reported in every year from 2019 to 2024.
