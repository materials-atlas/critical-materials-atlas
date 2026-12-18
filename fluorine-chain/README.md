# Fluorine: China produced 58% of fluorspar in 2024 but sold 7% of the acid grade traded, and 55% of the hydrogen fluoride

The [research note](fluorine-chain.html) sets out where fluorspar is produced, by grade where the sources allow, how
China's share moved across USGS editions, how each traded form (acid-grade and metallurgical-grade fluorspar,
hydrogen fluoride, complex fluorine salts, fluoropolymers) is traded and where six importing markets buy it, what is
known of fluorine recovered from phosphate rock, and the US and EU figures. Since 16 December 2026 it opens with
the question it answers (where the EU depends on outside suppliers, and on China, along the chain) and adds the
European record: EU-27 imports and exports by customs line, origin and member state, PRODCOM output, the 2026 fall in
acid-grade fluorspar imports, the customs lines to national ten digits, fluorine content on stated grade scenarios,
fluorine inside imported goods (Modelled), a plant register, documented sourcing links, a three-layer table and a
cross-check with SCRREEN and the Joint Research Centre's RMIS. The [claim register](PRODUCTION.md) records the check
of every claim of the previous pages. Battery cells are in the [battery-chain study](../battery-chain/battery-chain.html)
and phosphate rock in the [phosphate study](../phosphate-food-chain/phosphate-food-chain.html).

Run from the repository root. The builder and the extractor need no network access.

    python fluorine-chain/extract_exposure.py   # only when the BACI extract changes
    python fluorine-chain/record_fluorine.py
    python -m pytest fluorine-chain -q

The European tables in `data/` are refreshed by hand, with network access, into a folder outside the repository:

    python fluorine-chain/fetch_comext_bulk_fluorine.py RAW_FOLDER 201901 202609
    python fluorine-chain/fetch_fluorine_comext.py --cache RAW_FOLDER/comext    # API route; time-outs on 16 December 2026
    python fluorine-chain/pull_fluorine_tables.py RAW_FOLDER

`pull_fluorine_tables.py` also reads the PRODCOM responses saved in `RAW_FOLDER/prodcom/` (datasets DS-059358 and
DS-059367, every member state, product codes 08911912 and 08910912, 20132473, 20133115, 20133119, 20163060,
20141910, 20141510, 20141520, 20595971 and 20132237). See `data/README.md`.

`extract_exposure.py` reads the local BACI extract (HS 2017 tables) through `baci.py` and writes
`out/fluorine_exposure.json`: for 2017, 2019, 2022, 2023 and 2024 and for codes 252922, 252921, 281111, 282612,
282630, 282690, 390461 and 390469, world exporters and importers by weight (and exporters by value), each of six
markets' suppliers, China's own imports and exports, and where the main producers send each grade of fluorspar.

`record_fluorine.py` reads:

- `evidence_inputs.json`: USGS, British Geological Survey, European Commission, IEA, US International Trade Commission
  and WCO tables and quotations, as transcribed and checked on 29 November 2026, with source links;
- `article.html.in`: the page text;
- `out/fluorine_exposure.json`: trade by weight, by form and by market;
- `out/fluorine_trade.json`: trade by value, written earlier by the shared extractor and left unchanged;
- `../out/mined_shares.json`, read only: the atlas's mine-share store, for one consistency check (China 58%, 2024).

- `europe_layer.py` (imported): the European sections, from `data/` (see `data/README.md`) and, read only, two
  sister studies' tables for series they hold: `../battery-chain/data/customs_annual.csv` (lithium-ion batteries,
  CN 8507 60 00) and `goods_with_batteries.csv` (cars), and `../aluminium-chain/data/eu_imports_by_origin.csv`
  (unwrought aluminium).

It writes the page and `out/fluorine_chain.json` (inputs, results, the chokepoint-map entry, the `three_layers`
block and a compact `europe` block).

## Calculations

European layer (`europe_layer.py`):

- EU imports = EU-27 declarants, partners outside the EU-27 (the United Kingdom counts as outside in 2019 too), all
  statistical procedures, net mass and statistical value; equal to dataset DS-045409 (EU27_2020, extra-EU) to the
  kilogram for the lines checked. Shares = an origin's kilograms (or euros) / the line's total.
- January to September comparisons sum the monthly files; the 2026 fall = 1 - (2026 months / 2025 months).
- Value per kilogram = euros / kilograms, by origin: a grade and price signal only.
- Fluorine share of a compound = 18.998 x number of fluorine atoms / formula mass (IUPAC 2024 weights).
- Fluorine in imports (Modelled) = tonnes of product x grade scenario x fluorine share; the scenarios are the line's
  legal bounds and sourced typical grades (acid grade 97% and 100%; metallurgical grade 70%, 84%, 97%; HF 40% and
  100%; the whole mass of CN 2826 90 80 read in turn as K2SiF6, Na2SiF6 and LiPF6, the salts the national schedules
  name inside the line, pure compounds assumed; PVDF to PTFE for CN 3904 69 80).
- Fluorine in batteries (Modelled) = EU imports of CN 8507 60 00 (battery-chain table) x (PVDF share x 0.5934 + LiPF6
  share x 0.7504), shares from one published 23.5 kWh NMC111 pack; low end with the car industry association's
  15 g PVDF per kWh; high end if all imports were cells.
- Fluorinated gases in imported equipment (Modelled) = EEA tonnes of gas x fluorine share of HFO-1234yf (low),
  R-410A (middle) or HFC-125 (high).
- Aluminium fluoride used abroad = EU imports of unalloyed unwrought aluminium (aluminium-chain table) x 13 to 30 kg
  per tonne; consumption, not content.
- Apparent consumption of fluorspar, 2019 = RMIS mine output + EU imports - EU exports of both grades; import
  reliance = net imports / apparent consumption.
- Three layers: world share (USGS output for fluorspar; BACI exports where no output record exists), China's share of
  EU imports in 2025, and counts of `data/sourcing_links.json` links whose plant is in the EU or EEA.

World layer (`record_fluorine.py`):

- Output shares divide each country's figure by the published USGS world total (2026 edition for 2024 and 2025,
  2025 edition for 2023 and its first figure for 2024), in tonnes of fluorspar of all grades. The 2025 share is also
  given against the sum of the country rows, because the 2025 world total is rounded.
- Shares for 2018 to 2022 divide China's figure by the world total in table 8 of the 2022 yearbook. The unspecified
  share of 2022 = "other and unspecified" / world total; acid share of a country = its acid grade / its total.
- Reserve shares divide the USGS reserve figures (100% CaF2) by the world total.
- BGS shares divide China's production row by the sum of the production rows the agency lists; the previous page's
  figures are reproduced by dividing over production, import and export rows together.
- Trade shares are by customs net weight from BACI, by six-digit code. A market's share from an exporter = that
  exporter's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as
  one market; trade between them is left out. Markets buying under 500 t get no share. "Own exporter" marks a market
  that is, or contains, the leading exporter.
- China's fluorspar imports and exports = the sum of codes 252921 and 252922. Imports over output = that sum for 2024
  divided by the USGS 2024 figure for China (different bases, stated on the page).
- US fluorosilicic acid ratio = the USGS fluorspar equivalent for 2025 (73,000 t) divided by US apparent fluorspar
  consumption in 2025 (370,000 t); different bases, stated on the page.

The builder stops if the USGS country rows do not add to the world totals (within 3%, the totals being rounded), if
the yearbook grade totals do not add to its world totals, if China's 2024 share differs from the store, if a
template field is left unfilled, if any sentence that states a result in words no longer matches the data, or if a
sentence that names a country, a percentage and a word like "mined" carries any figure other than China's 58%.
`europe_layer.py` stops if origins do not add to totals, monthly and annual figures differ, the 2026 fall is no
longer about half, Mexico and South Africa are no longer the leading origins of acid grade, China's downstream
shares fall below the levels the answer states, the EU stops being a net exporter of HF, Spain's HF output exceeds
the stated plant capacity, PRODCOM and BGR fluorspar figures for Germany converge, or the reference checks drift.
