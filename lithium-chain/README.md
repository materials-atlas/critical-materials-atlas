# Lithium: Australia mined 37% of lithium content in 2024 and China made an estimated 70% of lithium chemicals; no EU refinery publishes its output

The [research note](lithium-chain.html) sets out what the European Union imports in each lithium form and from whom,
what its customs lines hold, what it produces, which plants exist and what they report, how concentrate grade and
refinery utilisation run in practice, the trade record around the disturbances of 2019 to 2026, and a Modelled estimate
of the lithium that enters inside accumulators and cathode material. It then follows lithium through the world chain by
its two routes, hard-rock concentrate and brine, to lithium carbonate and lithium hydroxide. Cells and cathodes are in
the [battery manufacturing study](../battery-chain/battery-chain.html). The [claim register](PRODUCTION.md) records
both evidence releases (29 November and 13 December 2026).

## Scripts

Run from the repository root.

- `python lithium-chain/fetch_lithium_comext.py --cache DIR` (network; run by hand, never by the site build) asks
  Eurostat for Comext DS-045409 monthly trade, every partner, for the EU-27 and each member state, January 2019 to
  the last month given, for CN 2530 90 00 (to 2022), 2530 90 40 (from 2023), 2836 91 00, 2825 20 00, 2805 19 90,
  2841 90 40 and 2842 90 20 (2026); PRODCOM DS-059358 and DS-059367 for the lithium carbonate and hydroxide codes; and
  the Combined Nomenclature text files. The cache must be outside the repository.
- `python lithium-chain/pull_lithium_data.py --cache DIR` (reads the cache; not run by the site build) writes the
  small tables in `data/` (see `data/README.md`). It stops if named origins do not add to the extra-EU import total
  within 2%, or if member states do not add to the EU-27.
- `python lithium-chain/extract_trade.py` reads the local BACI extract through `baci.py` and writes
  `out/lithium_tonnage.json` (world trade by weight, six markets). Unchanged since 29 November 2026.
- `python lithium-chain/record_lithium.py` (offline) reads `evidence_inputs.json`, `article.html.in`, the files in
  `data/`, `out/lithium_tonnage.json`, `out/lithium_trade.json` and, for one check, `../out/mined_shares.json`. It
  writes the page and `out/lithium_chain.json`.
- `python -m pytest lithium-chain -q` runs the tests.

## Calculations

European record (13 December 2026):

- Annual and January to September 2026 figures = sums of the monthly Comext figures, partner "extra-EU"; kg = units
  of 100 kg times 100.
- Share of an origin = its kilograms divided by the line's extra-EU kilograms, same line and period.
- Value per kilogram = statistical value in euros divided by net mass.
- Declaring member state's share = its extra-EU kilograms divided by the EU-27 total.
- Low-value shipments = member state and origin pairs under 2825 20 00 of at least 10 t a year below EUR 2 a kg.
- Lithium content by formula from atomic masses: carbonate 18.8%, hydroxide monohydrate 16.5%, anhydrous 29.0%,
  oxide 46.5%, LFP 4.4%, NMC 7.1% (NMC811) to 7.2% (NMC111).
- Modelled lithium in imports = tonnes times content; hydroxide between monohydrate and anhydrous; minerals between
  2.5% and 6.0% Li2O; accumulators = 2025 tonnage of CN 8507 60 00 (battery study) times cathode-material share times
  its lithium content, for an LFP pack and an NMC811 pack (Argonne 2023) and one measured NMC cell (upper bound).
- Kwinana share of nameplate = tonnes in the year to June divided by 24,000; best quarter divided by 6,000.
- Kemerton design ratio = 1,000,000 t concentrate divided by 100,000 t hydroxide monohydrate.

World chain (29 November 2026, unchanged):

- Output share = a country's USGS figure divided by the published USGS world total (United States excluded), in tonnes
  of lithium content, same year and edition; history from the latest USGS edition read for each year.
- Gross-weight and content shares for 2022 = Australia's row of yearbook table 4 divided by the table totals.
- Chemical shares (IEA estimates) = country / world in the annex tables of the 2025 and 2026 Outlooks.
- Modelled: China's chemical output minus its raw-material output (IEA, kt Li); Modelled: lithium in Chile's carbonate
  exports at the formula content.
- Trade shares by customs net weight (BACI); the EU as one market with trade between members left out.

The builder stops if country rows do not add to the published world totals within 1%, if any sentence that states a
result in words no longer matches the data (the world checks and a list of European checks), if a template field is
left unfilled, or if a sentence would read as Australia's current mine share with another number.
