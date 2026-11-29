# Antimony: China's largest share is in traded oxide; the metal Europe buys now comes from Tajikistan

The [research note](antimony-chain.html) sets out where antimony is mined, what the sources say about where it is
smelted, how each traded form (ore, oxide, unwrought metal, articles, scrap) is traded and where six importing
markets buy it, and what China's export-control announcements cover. The [claim register](PRODUCTION.md) records
the audit of the previous page.

Run from the repository root. Neither script needs network access.

    python antimony-chain/extract_exposure.py   # only when the BACI extract changes
    python antimony-chain/record_antimony.py

`extract_exposure.py` reads the local BACI extract through `baci.py` and writes `out/antimony_exposure.json`.

`record_antimony.py` reads:

- `evidence_inputs.json`: USGS, BGS and European Commission tables and quotations, and the Chinese announcements in the original, as transcribed and checked on 29 November 2026, with source links;
- `article.html.in`: the page text;
- `out/antimony_exposure.json`: trade by weight, by form and by market;
- `out/antimony_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/export_controls_origins.json`, read only: the atlas export-controls study's antimony figures, so the two pages stay consistent.

It writes the page and `out/antimony_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide each country's figure by the published USGS world total (2026 edition, 2024 and 2025), in tonnes of antimony content.
- BGS shares divide China's figure by the sum of the country rows BGS lists; BGS prints no world total.
- The long-run table divides China's figure by the world total as printed in each of four USGS editions; rest of world = world minus China.
- Trade shares are by customs net weight from BACI, for 2019, 2022, 2023 and 2024, by six-digit code: 261710 ore and concentrates, 282580 oxides, 811010 unwrought and powders, 811020 waste and scrap, 811090 other articles. Weight is of the product, not antimony content.
- A market's share from an exporter = that exporter's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as one market; trade between them is left out. Markets buying under 50 t get no share.
- "Own exporter" marks a market that is, or contains, the leading exporter.
- The decomposition check for the long run holds either China's or the rest of the world's 2010 output fixed and confirms each change alone lowers China's share by more than 15 points.

The builder stops if the USGS country rows do not add to the world totals, or if any sentence that states a result
in words no longer matches the data.
