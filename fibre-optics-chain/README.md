# Germanium in optical fibre and the suppliers of submarine cables

The [research note](fibre-optics-chain.html) starts from Europe's records: EU imports of germanium metal by
origin and member state through China's export controls, what the customs lines for germanium dioxide and
tetrachloride hold, the European plants that refine germanium and make fibre and submarine cable, the
published parameters for germanium per kilometre of fibre, and who supplies submarine cable systems. The
[claim register](PRODUCTION.md) records each claim and its disposition.

## Build

From the repository root, with no network access:

    python fibre-optics-chain/record_fibre.py
    python -m pytest fibre-optics-chain -q

`record_fibre.py` reads only files in this folder:

- `evidence_inputs.json`: transcribed figures and quotations with their sources (USGS, MOFCOM, IEA, the
  European Commission expert group, CRU via YOFC, NBS, METI, a peer-reviewed article, an Indian
  trade-policy brief, a producer's data sheet, the French mineral observatory);
- `data/ge_metal_imports.json`, `data/ge_compound_lines.json`: Eurostat Comext cells (see `data/README.md`);
- `data/europe_own_extract.json`: fibre and cable trade and PRODCOM production, copied from the shared layer;
- `data/submarine_cables.json`: derived counts from the public submarine cable map;
- `data/plants.json`: the plant register with quotations;
- `comext_germanium.json`: the table of 12 December 2026, kept as filed;
- `out/fibre_trade.json`: the frozen BACI extract written by `extract_baci.py` (appendix);
- `article.html.in`: the page text.

It writes `fibre-optics-chain.html` and `out/fibre_chain.json` (inputs, results and the chokepoint entry).

## Refresh (network, run by hand; the site build never calls these)

    python fibre-optics-chain/fetch_comext_lines.py --cache <folder outside the repository>
    python fibre-optics-chain/fetch_cablemap_counts.py --cache <folder outside the repository>
    python fibre-optics-chain/pull_europe_own.py
    python fibre-optics-chain/fetch_comext_germanium.py

Raw responses stay in the cache folder. Only derived counts of the cable map are kept here.

## Calculations

- Shares of imports: an origin's net mass over the extra-EU total of the same period.
- January to September columns: the sum of the monthly cells; each full year of months is checked against the annual figure.
- Value per kilogram: declared value over net mass.
- Mirror check: USGS's rounded destination share times China's reported January to September exports.
- Germanium dioxide in CN 2825 60 00 (Modelled): the sum of importer-and-origin cells declared at EUR 500 a kilogram or more (range EUR 1,000 and 200), times 0.69 for the germanium content, the factor USGS uses.
- Chloride lines: the sum of cells at EUR 300 a kilogram or more; times 0.3386 (germanium in GeCl4) as an upper bound.
- SMF-28 basis: mass fraction of GeO2 = x·104.63 / (x·104.63 + (1 − x)·60.08) with x = 0.0367; germanium = that × 72.63/104.63; times the USGS single-mode core mass of 0.14 g/km.
- Indian brief basis: 0.015 g GeCl4 per fibre-km × 0.3386.
- Contained germanium = grams per km × CRU's 549 million fibre-km (2025); input = contained ÷ 0.15 and ÷ 0.08.
- Multimode step: 549 × 0.01 × (0.19 − 0.0039) tonnes per percentage point.
- Fibre use: USGS world range 100 to 200 t times the lowest (30%) and highest (about a third) published shares.
- Cable counts: systems and stated lengths by the supplier field, ready 2020 to 2024 or marked planned; shares of the length that has a supplier named.
- Supplier shares of the expert group: each length over the 389.7 thousand km listed; the HHI is a lower bound.

The builder stops with a plain message when origins do not add to published totals, when the months do not
add to the year, when a sentence on the page (shares, falls, gains, member-state patterns, thresholds,
ranges, the map's agreement with the expert group) no longer matches the data, or when a quotation is
missing from a plant row.
