# Arsenic: Peru and China produce most arsenic trioxide; China ships most of the metal by weight

The [research note](arsenic-chain.html) sets out what USGS, the British Geological Survey, World Mining Data and the
European Commission give for arsenic trioxide output and how USGS's count changed between editions, what is known
about arsenic metal, how arsenic metal, arsenic trioxide and gallium arsenide are recorded in customs data, where six
importing markets buy the metal, what China's export-control announcements name, and the US-only figures. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. Neither script needs network access.

    python arsenic-chain/extract_exposure.py   # only when the BACI extract changes
    python arsenic-chain/record_arsenic.py

`extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2017 nomenclature, codes 280480 and 281129,
2019-2024) and writes `out/arsenic_exposure.json`.

`record_arsenic.py` reads:

- `evidence_inputs.json`: USGS production tables from seven Mineral Commodity Summaries and five Minerals Yearbook
  table sets, BGS and World Mining Data rows, European Commission 2023 annex figures, US Census and Eurostat records
  for the arsenic tariff lines and doped gallium arsenide wafers, USGS quotations, the Chinese announcements in the
  original with translations, and WCO headings, as transcribed and checked on 29 November 2026, with source links and
  retrieval recipes;
- `article.html.in`: the page text;
- `out/arsenic_exposure.json`: trade by weight and value and each market's suppliers;
- `out/arsenic_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/data.json`, read only: the atlas store's arsenic row, so the page and the store stay consistent.

It writes the page and `out/arsenic_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Output shares divide a country's figure by the published USGS world total, by edition and year, in tonnes of arsenic trioxide, gross weight.
- "First published" is the latest year of each Mineral Commodity Summaries edition (2020 to 2026 editions for 2019 to 2025); "latest" is the 2023 yearbook tables for 2019, the 2024 yearbook tables for 2020-2023 and the 2026 summaries for 2024-2025.
- Use of capacity, 2025 = world output divided by world refinery capacity (USGS 2026).
- BGS share = Peru or China divided by the sum of the country rows BGS lists (BGS prints no total).
- World Mining Data share = Peru or China divided by the sheet's total.
- Trade shares are by customs net weight (and, where labelled, value) from BACI, HS 280480. Weight is of the product.
- Average customs value = value divided by weight, per exporter.
- A market's share from an exporter = that exporter's tonnage (or value) in the market's imports divided by the market's total. The EU is the 27 member states as one market; trade between them is left out.
- "Own exporter" marks a market that is, or contains, the leading exporter.
- US shares = imports for consumption from a country divided by the line total, kilograms, Census (HTS 2811.29.1000, 2804.80.0000).
- EU shares = imports from a partner divided by extra-EU imports, Eurostat (CN 2804 80 00 by weight and value; CN 2811 29 10 by weight).
- Basket ratio = world HS 281129 exports divided by USGS world arsenic trioxide output, 2024.
- US arsenic lines by value = Census imports of arsenic metal, arsenic trioxide and arsenic acid, summed, 2024.

The builder stops if a USGS table's rows do not add to its printed world total within 2.5%, if the World Mining Data
rows do not add to its total, if its Peru shares from World Mining Data and BGS no longer equal the atlas store's
51% and 50%, if the Eurostat shares no longer equal the store's 85.9% and 99.8%, if BACI's US imports from China
differ from the Census record by more than 5%, if the Census trioxide record no longer matches the 2024 yearbook
table, or if any sentence that states a result in words no longer matches the data.
