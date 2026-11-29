# Graphite: China sold two-thirds of traded synthetic graphite in 2024, and a third of traded natural flake

The [research note](graphite-chain.html) sets out where natural graphite is mined, what the sources say about
synthetic graphite and anode material, how each traded form (natural flake, other natural graphite, artificial
graphite, graphite preparations, furnace electrodes) is traded and where six importing markets buy it, and what
China's export-control announcements cover. The [claim register](PRODUCTION.md) records the audit of the previous
page. Anode active material inside cells is covered by the [battery-chain study](../battery-chain/battery-chain.html).

Run from the repository root. Neither script needs network access.

    python graphite-chain/extract_exposure.py   # only when the BACI extract changes
    python graphite-chain/record_graphite.py

`extract_exposure.py` reads the local BACI extract (HS 2017 tables) through `baci.py` and writes
`out/graphite_exposure.json`.

`record_graphite.py` reads:

- `evidence_inputs.json`: USGS, BGS, IEA and European Commission tables and quotations, and the Chinese announcements in the original, as transcribed and checked on 29 November 2026, with source links;
- `article.html.in`: the page text;
- `out/graphite_exposure.json`: trade by weight, by form and by market;
- `out/graphite_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/export_controls.json` and `../out/export_controls_origins.json`, read only: the atlas export-controls study's graphite figures, so the two pages stay consistent.

It writes the page and `out/graphite_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide each country's figure by the published USGS world total (2026 edition, 2024 and 2025; 2025 edition, 2023 and 2024), in tonnes of natural graphite. The 2025 share is also given against the sum of the country rows, because the 2025 world total is rounded to 1.8 million tonnes.
- Shares by type (flake, amorphous) divide China's 2022 figure by the world figure for that type in the 2022 yearbook table.
- The BGS share divides China's 2024 figure by the sum of the country rows BGS lists; BGS prints no world total and mixes crude and marketable output.
- Trade shares are by customs net weight from BACI, for 2019, 2022, 2023 and 2024, by six-digit code: 250410 natural graphite in powder or flakes, 250490 other natural graphite, 380110 artificial graphite, 380190 other graphite or carbon preparations and semi-manufactures, 854511 carbon electrodes for furnaces. Weight is of the product.
- A market's share from an exporter = that exporter's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as one market; trade between them is left out. Markets buying under 500 t get no share.
- "Own exporter" marks a market that is, or contains, the leading exporter.
- Flake destinations = each producer's 250410 exports by importer divided by its total 250410 exports.
- Tonnes of flake per tonne of refined natural anode material = 700 kt / 280 kt, both IEA figures.

The builder stops if the USGS country rows do not add to the world totals (within 3%, for the rounded 2025 total),
or if any sentence that states a result in words no longer matches the data.
