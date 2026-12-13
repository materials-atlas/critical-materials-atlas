# Antimony: the EU makes its own oxide; its metal came mostly from Tajikistan in 2025, and China's share fell below 1%

The [research note](antimony-chain.html) sets out what the EU imports, makes and exports, what its customs lines
hold, which plants in the EU convert or recover antimony, the quarterly record around China's 2024 controls, and
what the customs lines miss; then where antimony is mined, what the sources say about where it is smelted, how each
traded form is traded and where six importing markets buy it, and what China's export-control announcements cover.
The [claim register](PRODUCTION.md) records the audits of the previous pages.

Run from the repository root.

    python antimony-chain/fetch_antimony_comext.py --cache DIR   # network; only to refresh the Eurostat data
    python antimony-chain/pull_antimony_tables.py --cache DIR    # reads the cache outside the repository
    python antimony-chain/extract_exposure.py                    # only when the BACI extract changes
    python antimony-chain/record_antimony.py                     # offline
    python -m pytest antimony-chain -q

`extract_exposure.py` reads the local BACI extract through `baci.py` and writes `out/antimony_exposure.json`.
`fetch_antimony_comext.py` and `pull_antimony_tables.py` write the tables in `data/` (see [data/README.md](data/README.md)).

`record_antimony.py` reads, with no network access:

- `evidence_inputs.json`: USGS, BGS and European Commission tables and quotations, the Chinese announcements in the original, and the source list;
- `data/eu_trade.json`, `data/eu_monthly.csv`, `data/prodcom.json`: Eurostat trade and production;
- `data/plants.json`, `data/parameters.json`: plant register, content factors, recycling indicators and dated statements;
- `article.html.in`: the page text;
- `out/antimony_exposure.json`: trade by weight, by form and by market;
- `out/antimony_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/export_controls_origins.json`, read only: the atlas export-controls study's antimony figures, so the two pages stay consistent.

It writes the page and `out/antimony_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide each country's figure by the published USGS world total (2026 edition, 2024 and 2025), in tonnes of antimony content.
- BGS shares divide China's figure by the sum of the country rows BGS lists; BGS prints no world total.
- The long-run table divides China's figure by the world total as printed in each of four USGS editions; rest of world = world minus China.
- World trade shares are by customs net weight from BACI, for 2019, 2022, 2023 and 2024, by six-digit code. A market's share from an exporter = that exporter's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as one market. Markets buying under 50 t get no share.
- EU shares (Eurostat) = kg from an origin divided by the EU's imports from outside the EU under the line. Unit value = euros divided by kg.
- Quarters sum the three months of the monthly file; the builder stops if a quarter lacks a month.
- Modelled balance: EU oxide sold production (2024) times 83% antimony (USGS convention), divided by EU metal imports minus exports (2024).
- Modelled antimony in lead: EU imports under CN 7801 91 00 (2025) times 0.75% and 10% (USGS Circular 1196-Q), and times 1% and 3% (Commission 2020); only the share is varied.
- Mine capacity use: USGS 2025 output divided by USGS 2025 mine capacity.

The builder stops if the USGS country rows do not add to the world totals, or if any sentence that states a result
in words no longer matches the data. The tests check that the EU figures equal the defence note's where both use the
same line and year.
