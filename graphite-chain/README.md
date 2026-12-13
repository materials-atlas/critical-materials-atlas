# Graphite: China sold two-thirds of traded synthetic graphite in 2024, and a third of traded natural flake

The [research note](graphite-chain.html) sets out what the EU imports in each graphite customs line and from whom, what
those lines hold, what Europe mines and sells, which plants exist and in what state, the record around China's export
licensing and Mozambique's mine stoppage, a Modelled estimate of graphite inside imported batteries, and, at world
level, where natural graphite is mined, what the sources say about synthetic graphite and anode material, how each
traded form is traded and where six importing markets buy it, and what China's export-control texts cover. The
[claim register](PRODUCTION.md) records the audit of each version. Anode active material inside cells is covered by the
[battery-chain study](../battery-chain/battery-chain.html).

Run from the repository root. The builder needs no network access.

    python graphite-chain/record_graphite.py
    python -m pytest graphite-chain -q

Only when the source data change (network or files outside the repository; not run by the site's builder):

    python graphite-chain/fetch_graphite_comext.py --cache <folder outside the repository>
    python graphite-chain/pull_graphite_tables.py <folder with the tidy extract>
    python graphite-chain/extract_exposure.py   # only when the BACI extract changes

`fetch_graphite_comext.py` downloads the Eurostat Comext (DS-045409) and PRODCOM (DS-059358, DS-059367) responses.
A tidy long-format extract of them (`comext_long.csv`, `prodcom_long.csv`) is kept with the source files outside the
repository. `pull_graphite_tables.py` writes the small tables in `data/` from it (see [data/README.md](data/README.md)).

`record_graphite.py` reads:

- `evidence_inputs.json`: USGS, BGS, IEA, European Commission, USITC and company sources, tables and quotations, and the Chinese announcements in the original, with source links;
- `data/`: EU customs and production tables, the legal texts of the lines, the plant register and the accumulator figures shared with the battery study;
- `article.html.in`: the page text;
- `out/graphite_exposure.json`: world trade by weight, by form and by market;
- `out/graphite_trade.json`: world trade by value, written earlier by the shared extractor and left unchanged;
- `../out/export_controls.json` and `../out/export_controls_origins.json`, read only: the atlas export-controls study's graphite figures.

It writes the page and `out/graphite_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

European records:

- EU imports by line and year are sums of monthly EU-27 imports from outside the EU (as in the battery study); exports are the annual extra-EU figures. Value per kilogram = value / net mass.
- China's share = China-origin mass (or value) / all extra-EU mass (or value). Leading origins are named partners ranked by mass.
- Member-state shares = a member state's extra-EU imports / the sum over member states. The importer is the declaring member state.
- Episode windows: December 2023 to May 2024 against December 2022 to May 2023, China-origin mass; change = after / before - 1.
- Unit value of Chinese artificial graphite = China-origin value / mass, by year (2026: both new lines together).
- PRODCOM figures are printed as published, with Eurostat's rounding base or estimate flag.
- Modelled: graphite inside imported accumulators = accumulator mass x graphite share of mass, one share at a time: 14.3% (LFP car pack, GREET 2023), 17.5% (NMC811 car pack, GREET 2023, central), 32.0% (anode coating / mass of one measured ID.3 cell; cell mass = 295.4 Wh / 268 Wh per kg). Rounded to 1,000 t.

World records (unchanged from 29 November 2026):

- Mine shares divide each country's figure by the published USGS world total (2026 edition, 2024 and 2025; 2025 edition, 2023 and 2024), in tonnes of natural graphite. The 2025 share is also given against the sum of the country rows, because the 2025 world total is rounded to 1.8 million tonnes.
- Shares by type (flake, amorphous) divide China's 2022 figure by the world figure for that type in the 2022 yearbook table.
- The BGS share divides China's 2024 figure by the sum of the country rows BGS lists; BGS prints no world total and mixes crude and marketable output.
- Trade shares are by customs net weight from BACI, for 2019, 2022, 2023 and 2024, by six-digit code: 250410, 250490, 380110, 380190, 854511. Weight is of the product.
- A market's share from an exporter = that exporter's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as one market; trade between them is left out. Markets buying under 500 t get no share.
- Tonnes of flake per tonne of refined natural anode material = 700 kt / 280 kt, both IEA figures.

The builder stops with a plain message if the USGS country rows do not add to the world totals, or if any sentence
that states a result in words (European or world) no longer matches the data. The tests check that the figures shared
with the battery study are identical.
