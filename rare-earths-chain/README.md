# Rare earths: China's share is larger in refining than in mining; EU imports of praseodymium and neodymium compounds came mainly from Malaysia in 2025

The [research note](rare-earths-chain.html) starts with the EU's own records: what the EU imports by eight-digit
customs line, origin and member state; what its customs lines hold; Europe's own plants, with capacity kept apart
from output; the Estonian plant's Russian feed and France's cerium trade; and the EU's monthly record after China's
licence requirement of April 2025. It then sets out where rare earths are mined, what the sources say about
separation and refining, how light and heavy rare earths differ in each source, what China imports for processing
and from whom (Myanmar's output is known only through those records), where six importing markets buy each traded
form, and what China's export-control announcements cover. Magnets and their trade are in the
[magnet study](../magnet-chain/magnet-chain.html). The [claim register](PRODUCTION.md) lists each earlier claim and its disposition.

Run from the repository root:

    python rare-earths-chain/fetch_comext_rare_earths.py --cache DIR   # network; only to refresh data/
    python rare-earths-chain/extract_exposure.py                        # only when the BACI extract changes
    python rare-earths-chain/record_rare_earths.py                      # offline
    python -m pytest rare-earths-chain -q

`fetch_comext_rare_earths.py` asks Eurostat (Comext DS-045409 and PRODCOM) for the lines listed in
[data/README.md](data/README.md), keeps the responses in a cache outside the repository and writes the derived
tables to `data/`. `extract_exposure.py` reads the local BACI extract through `baci.py` and writes
`out/rare_earths_exposure.json`.

`record_rare_earths.py` reads:

- `evidence_inputs.json`: USGS, British Geological Survey, IEA and European Commission figures and quotations; China's import records from UN Comtrade; the Chinese announcements in the original; and, in the `europe` block, the EU's legal texts of the customs lines (Eurostat CN.txt, read 13 December 2026), quotations from the Commission, USGS and companies, and USGS's yttrium prices;
- `data/`: the EU trade and production tables and the plant register;
- `article.html.in`: the page text;
- `out/rare_earths_exposure.json`: trade by weight, by code and by market (BACI);
- `out/rare_earths_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/export_controls_origins.json`, read only: the export-controls study's rare-earth figures, so the two pages stay consistent.

It writes the page and `out/rare_earths_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

EU records (Eurostat):

- A line's imports are the EU-27's imports from outside the EU (`_extra_eu`), net mass and value, in the latest full year (2025). China's share = imports declared of Chinese origin divided by that total, by weight and by value. The largest other origin is the largest non-Chinese origin by weight.
- "All compounds" sums every 2846 line valid in the year; "all metals" every 2805 30 line; "other compounds" every 2846 90 line. The 2016-2022 lines (2805 30 20 and 30, 2846 90 10 and 20) are included in their years.
- Member-state tables sum each member state's imports from outside the EU for the line and name its largest non-EU origin, with that origin's value per kilogram.
- Estonia: imports from Russia of all compound lines, divided by Estonia's imports of those lines from outside the EU; exports to Russia and all exports (outside and inside the EU); sold production = PRODCOM 20.13.65.10 + 20.13.65.20.
- France: imports of 2846 10 00 from Malaysia and China, their value per kilogram, and exports of 2846 10 00 outside the EU, with the share to Japan and South Korea.
- Episode: for each line, imports from China summed over the months of each period and divided by the number of months; value per kilogram = value divided by net mass over the period. Periods: April 2023 to March 2025 (24 months), April to October 2025, November 2025 to April 2026, May to September 2026. The first and third are the export-controls study's windows, and the builder stops unless its own figures equal that study's.
- Comext against BACI: BACI's EU tonnes from a partner = BACI's EU market tonnes times the partner's share; Comext's = the sum of the EU's declared imports from that origin under the matching lines.
- Goods that carry rare earths: EU-27 imports from outside the EU of three lines, tonnes of goods, not of rare earths.

World records (unchanged from 29 November 2026):

- Mine shares divide each country's figure by the published USGS world total (2026 edition: 2024 and 2025; 2025 edition: 2023 and 2024), tonnes of rare-earth-oxide equivalent.
- BGS shares divide each country's figure by the sum of the countries BGS lists; BGS prints no world total.
- Ion-adsorption share of China's 2023 mining quota = 19,150 / 240,000 t (USGS 2024 edition).
- Myanmar: USGS estimate divided by the gross weight of HS 284690 that China recorded importing from Myanmar, for 2023 (2025 edition), 2024 and 2025 (2026 edition).
- China's import shares divide each partner's recorded net weight by China's recorded total for the code (UN Comtrade, as reported by China; 25309020 summed over China's tariff-line rows).
- Trade shares are by customs net weight from BACI (HS 2017) for 2019, 2022, 2023 and 2024: 280530 metals, 284610 cerium compounds, 284690 other compounds, 261220 thorium ores and concentrates. Weight is of the product, not rare-earth oxide; flows without a weight are left out.
- A market's share from China = China's tonnage in the market's imports divided by the market's total imports. Markets buying under 50 t get no share.
- Metal unit value = an exporter's value share times world value, divided by its tonnage, per kilogram.
- The IEA gap = IEA refined share minus mined share for magnet rare earths, 2024, in points.

The builder stops if the USGS country rows do not add to the published world totals within 1.5%, or if any sentence
that states a result in words no longer matches the data (about 50 tests, listed in `evaluate` and `europe_checks`).
