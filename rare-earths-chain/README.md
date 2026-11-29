# Rare earths: China refines more than it mines, and the compounds it imports come mainly from Myanmar

The [research note](rare-earths-chain.html) sets out where rare earths are mined, what the sources say about
separation and refining, how light and heavy rare earths differ in each source, what China imports for processing
and from whom (Myanmar's output is known only through those records), where six importing markets buy each traded
form, and what China's export-control announcements cover. Magnets and their trade are in the
[magnet study](../magnet-chain/magnet-chain.html). The [claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. Neither script needs network access.

    python rare-earths-chain/extract_exposure.py   # only when the BACI extract changes
    python rare-earths-chain/record_rare_earths.py

`extract_exposure.py` reads the local BACI extract through `baci.py` and writes `out/rare_earths_exposure.json`.

`record_rare_earths.py` reads:

- `evidence_inputs.json`: USGS, British Geological Survey, IEA and European Commission figures and quotations; China's import records from UN Comtrade; and the Chinese announcements in the original, as transcribed and checked on 29 November 2026, with source links;
- `article.html.in`: the page text;
- `out/rare_earths_exposure.json`: trade by weight, by code and by market;
- `out/rare_earths_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/export_controls_origins.json`, read only: the export-controls study's rare-earth figures, so the two pages stay consistent.

It writes the page and `out/rare_earths_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide each country's figure by the published USGS world total (2026 edition: 2024 and 2025; 2025 edition: 2023 and 2024), tonnes of rare-earth-oxide equivalent.
- BGS shares divide each country's figure by the sum of the countries BGS lists; BGS prints no world total.
- Ion-adsorption share of China's 2023 mining quota = 19,150 / 240,000 t (USGS 2024 edition).
- Myanmar: USGS estimate divided by the gross weight of HS 284690 that China recorded importing from Myanmar, for 2023 (2025 edition), 2024 and 2025 (2026 edition).
- China's import shares divide each partner's recorded net weight by China's recorded total for the code (UN Comtrade, as reported by China; 25309020 summed over China's tariff-line rows).
- Trade shares are by customs net weight from BACI (HS 2017) for 2019, 2022, 2023 and 2024: 280530 metals, 284610 cerium compounds, 284690 other compounds, 261220 thorium ores and concentrates. Weight is of the product, not rare-earth oxide; flows without a weight are left out.
- A market's share from China = China's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as one market; trade between them is left out. Markets buying under 50 t get no share. "Large" markets in the deck are those buying over 1,000 t.
- Metal unit value = an exporter's value share times world value, divided by its tonnage, per kilogram.
- The IEA gap = IEA refined share minus mined share for magnet rare earths, 2024, in points.

The builder stops if the USGS country rows do not add to the published world totals within 1.5%, or if any sentence
that states a result in words no longer matches the data.
