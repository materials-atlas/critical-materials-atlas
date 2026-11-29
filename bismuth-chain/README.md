# Bismuth: China has most refinery output, and its metal exports fell before the 2025 export controls

The [research note](bismuth-chain.html) sets out what USGS, World Mining Data, the British Geological Survey and the
European Commission give for bismuth output and why they differ, which metals carry bismuth, how HS 810600 is traded
and where six importing markets buy it, and what China's export-control announcement covers. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. Neither script needs network access.

    python bismuth-chain/extract_exposure.py   # only when the BACI extract changes
    python bismuth-chain/record_bismuth.py

`extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2017 nomenclature, code 810600, 2019-2024)
and writes `out/bismuth_exposure.json`.

`record_bismuth.py` reads:

- `evidence_inputs.json`: USGS, World Mining Data, BGS and European Commission tables and quotations, the Chinese
  announcements in the original, the WCO headings and one company statement, as transcribed and checked on 29 and
  29 November 2026, with source links;
- `article.html.in`: the page text;
- `out/bismuth_exposure.json`: trade by weight and each market's suppliers;
- `out/bismuth_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/export_controls_origins.json` and `../out/export_controls.json`, read only: the atlas export-controls
  study's bismuth figures, so the two pages stay consistent.

It writes the page and `out/bismuth_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Refinery shares divide China's figure by the published USGS world total, by edition and year, in tonnes of bismuth.
- The long-run table takes 2018-2022 from the 2022 Minerals Yearbook, 2023 from the 2025 summaries and 2024-2025 from the 2026 summaries.
- Revisions compare the same year in two consecutive USGS editions.
- World Mining Data share = China divided by the sheet's total; for 2021-2023, the three-year sums.
- BGS share = China divided by the sum of the country rows BGS lists (BGS prints no total); for 2021-2023, the three-year sums.
- Trade shares are by customs net weight from BACI, HS 810600 (bismuth and articles, including waste and scrap). Weight is of the product.
- A market's share from an exporter = that exporter's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as one market; trade between them is left out.
- "Own exporter" marks a market that is, or contains, the leading exporter.
- China's export fall = one minus 2023 tonnes divided by 2022 tonnes.
- US alloy share, 2022 = alloys divided by reported consumption in the yearbook's table 2.

The builder stops if the USGS country rows do not add to the published world totals within 2.5% (USGS rounds its
totals), if the World Mining Data rows do not add to its total, if its own shares from BGS, World Mining Data and USGS
no longer equal the export-controls study's, if BACI's 2022 China exports or 2024 US imports from China no longer match
the USGS figures within 1% and 5%, or if any sentence that states a result in words no longer matches the data.
