# China produces little manganese ore but makes most of the alloy and nearly all the battery-grade sulphate

The [research note](manganese-chain.html) answers one question: how dependent is the European Union on any one country
for manganese, stage by stage, and how much of the chain does Europe still run itself? It sets out, for ore,
ferromanganese and ferro-silico-manganese, manganese metal, manganese dioxide and battery-grade sulphate, three layers
side by side: shares of world production, shares of EU imports, and documented sourcing links. The world sections of
29 November 2026 follow. The [claim register](PRODUCTION.md) records each change.

Run from the repository root. The builder needs no network access.

- `python manganese-chain/fetch_manganese_eu.py --cache <folder outside the repository>` downloads the Eurostat
  answers (Comext DS-045409, PRODCOM DS-059358 and DS-059367) and derives the tables in `data/`. With `--derive` it
  only derives, from the cache. Run by hand; the builder never calls it.
- `python manganese-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/manganese_exposure.json` (world trade by weight and each market's suppliers, 2019, 2023, 2024).
- `python manganese-chain/record_manganese.py` reads `evidence_inputs.json` (USGS, IEA and industry-association
  tables and quotations, checked 29 November 2026), `out/manganese_exposure.json`, `out/manganese_trade.json`
  (trade by value, written earlier by `extract_baci.py`, not rewritten), `article.html.in` and every file in `data/`
  (through `europe_section.py`, which computes, and `europe_render.py`, which draws the tables). It writes the page and
  `out/manganese_chain.json` (inputs, results, the `three_layers` block and the chokepoint-map entry).
- `python -m pytest manganese-chain -q` runs the tests.

## Calculations of the Europe sections

- EU imports are EU-27 imports from outside the EU by CN8 line; the named origins must add to Eurostat's extra-EU total
  within 0.1% or the builder stops. Shares are of the line's net mass unless "value" is said.
- Product groups: ore 2602 00 00; ferromanganese 7202 11 20 + 7202 11 80 (over 2% carbon) and 7202 19 00; ferro-silico-
  manganese 7202 30 00; unwrought metal and powders 8111 00 11; dioxide 2820 10 00; other oxides 2820 90 10 + 90;
  permanganates 2841 61 00 + 69 00; the basket of other sulphates 2833 29 80; NMC cathode material 2841 90 40 (2026).
- Modelled, ore content: each origin's tonnes times a grade, under three scenarios (`data/content_factors.json`):
  class floors (40% for Gabon, Australia, Brazil; 30% for the rest), the US record (manganese content over gross weight
  of US imports from the origin in 2022 and 2023, where at least 1,000 tonnes; else 44% or 35%), class tops (56% and
  40%). The range printed is the lowest and highest of the three.
- Modelled, alloy content: each origin's tonnes times the manganese content of US imports of the same alloy from that
  origin, 2022 and 2023 together (low and high: the lower and higher year); origins without a US record take the
  content of all US imports of that alloy.
- Modelled, metal at its mass; dioxide at 63.2%; NMC at 5.6%, 11.3% or 19.0% (NMC811, 622, 111).
- Modelled, steel: carbon and alloy steel (headings 7206 to 7217, 7224 to 7229) at 4.2 to 6.3 kg of manganese per
  tonne; stainless (7218 to 7223) at 0.85% to 1.20% for the 300 series and 6.8% to 7.9% for the 200 series, with the
  200-series share at 0%, 10% or 25%. Central values are the middles; each range moves one factor.
- Safeguard episode: monthly imports from January to October 2026 against the same months of 2025, and January to
  September (the window of the steel alloying metals note).
- EMD episode: annual imports under 2820 10 00 from China and in all; monthly averages from China for 2022, March to
  August 2023 and the latest twelve months, set beside the regulator's figures.
- Three layers: layer 1 from the world sections; layer 2 from the EU record; layer 3 counts the links in
  `data/sourcing_links.json` by stage.
- Cross-check: the SCRREEN and RMIS figures in `data/eu_reference_sources.json` beside this page's figures; the implied
  grade of SCRREEN's 212 thousand tonnes = 212,000 divided by the average ore imports of 2019 to 2024.

## Calculations of the world sections (29 November 2026, unchanged)

- Ore output shares divide each country's figure by the USGS world total, in manganese content; history shares by the
  world total of the latest yearbook read that covers the year.
- Alloy output shares divide USGS yearbook table 7 (2023, gross weight, United States withheld) by its total.
- Trade shares are by customs net weight from BACI (ore 260200; alloys 720211, 720219, 720230; metal 811100).
- Modelled: South Africa's contained manganese in ore exports = its BACI 2024 ore exports times its 2023 production
  grade, divided by its 2024 USGS output; Eramet's company estimate of South Africa's output is printed beside it.

The builder stops if country rows do not add to the world totals, if origins do not add to the EU totals, or if any
sentence that states a result in words no longer matches the data.
