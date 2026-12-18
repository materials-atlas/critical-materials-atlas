# China mines the most molybdenum and imports the most concentrate; traded ferromolybdenum comes from elsewhere

The [research note](molybdenum-chain.html) answers one question: where does the European Union's molybdenum come
from, at each stage of the chain, and how much of it is Chinese? It follows EU imports by customs line, origin and
member state, estimates their molybdenum content on stated grade scenarios, registers Europe's plants, sets world
production, EU imports and documented sourcing links side by side for each stage, gives the EU trade cases as the
record of when China did supply the EU, estimates the molybdenum inside imported steel, and compares its figures
with the EU's two reference sources (SCRREEN and the JRC's RMIS). The world tables of the version of 29 November 2026
are kept below the European sections. The [claim register](PRODUCTION.md) records each change.

Run from the repository root; nothing below needs network access except the two `fetch_*.py` scripts:

    python molybdenum-chain/extract_trade.py          # world trade by weight from the local BACI extract
    python molybdenum-chain/record_molybdenum.py      # the page and out/molybdenum_chain.json
    python -m pytest molybdenum-chain -q

The EU tables in `data/` are rebuilt with the commands in [data/README.md](data/README.md).

The builder reads:

- `evidence_inputs.json`: USGS tables and quotations, industry association and company figures, the export-control text (world sections, checked 29 November 2026);
- `data/europe_inputs.json` and the other files in `data/` (EU sections, checked 16 December 2026);
- `article.html.in`: the page text;
- `out/molybdenum_tonnage.json` (world trade by weight, `extract_trade.py`) and `out/molybdenum_trade.json` (trade by value, not re-run);
- read only, from the steel alloying metals study: `out/steel_chain.json` (ferromolybdenum figures this page repeats), `data/eu_imports_by_origin.csv` (the same EU ferromolybdenum series), `data/eu_stainless_trade.csv` (EU stainless trade) and `content_inputs.json` (ferromolybdenum content by origin, from US customs).

It writes the page and `out/molybdenum_chain.json` (inputs, results, the `three_layers` block and the chokepoint-map entry).

## Calculations, one line each

- EU shares divide an origin's (or member state's) net mass, or value, by the extra-EU total of the line and year.
- Molybdenum content = mass of product x factor, computed twice, once at the low and once at the high grade scenario of each line (`content_factors` in the builder; the steps and their sources are a table on the page). Ferromolybdenum: the content measured in US imports from that origin; other origins the range of the measured ones. Scrap is not converted.
- Net imports in content = imports at the low (high) grade minus exports at the high (low) grade.
- China's share of imported molybdenum = China's content at the mid-point of the two scenarios over total content at the mid-point.
- Unit value = statistical value over net mass, euros per kilogram of product; ratio to the line's average.
- Molybdenum inside stainless steel (Modelled) = imports x (stainless share of new molybdenum x new molybdenum used) / world stainless melt output; one input moved at a time: the 23% share of SCRREEN, and recycled molybdenum added at the 39% share of 2013. High-speed steel: 5% to 10% molybdenum (SCRREEN). Other goods: no factor, listed with their size.
- Three layers: China's share of world production (USGS mine output 2024; RMIS ferromolybdenum output 2021; for metal, BACI exports of unwrought metal 2024), China's share of EU imports by mass, and counts of the documented links of EU plants by stage.
- The world calculations (mine shares, the modelled by-product range, industry chart readings, world trade by weight and six markets) are as described in the version of 29 November 2026 and unchanged.

The builder stops with a plain message if the EU ferromolybdenum series no longer equals the steel study's, if named
origins or member states no longer add to the EU totals, if a link's stated trade share no longer matches the data,
or if any sentence that states a result in words no longer matches the numbers.
