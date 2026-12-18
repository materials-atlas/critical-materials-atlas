# The United States and Qatar produced 79% of helium in 2024; plants ran at under half their capacity in 2023

The [research note](helium-chain.html) sets out where helium is produced (extracted from natural gas), how the United
States' figure is built, how far output fell short of capacity, what became of the Federal Helium Reserve, how the
customs basket HS 2804.29 differs from helium, where six importing markets buy it, and what the national lines that
isolate helium show for the United States and the EU. Since 16 December 2026 it opens with the question it answers
(where the EU's helium comes from, through whom, and what happened in 2026) and adds Europe's own record: the finest
customs split, EU imports in value, net mass and declared volume with grade scenarios, member states of entry, Europe's
plants and stores, three layers (production, imports, documented sourcing links), the monthly record of 2026, helium
inside goods, parameters as practice and a cross-check with the SCRREEN factsheet and the JRC's RMIS. The
[claim register](PRODUCTION.md) records the audit of each version.

Network scripts (never run by the site build): `python helium-chain/fetch_comext_helium.py RAW_FOLDER` saves the
Eurostat responses outside the repository; `python helium-chain/pull_helium_tables.py RAW_FOLDER` derives the tables in
`data/` from them. See [data/README.md](data/README.md).

Run from the repository root. The builder needs no network access.

- `python helium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/helium_exposure.json`: HS 2804.29 trade by weight and by value for 2019 and 2024 (world exporters and importers,
  each market's suppliers, the leading exporters' destinations, value per kilogram) and a 2017 to 2024 series of world
  tonnage, the main exporters' tonnage and China's imports by origin.
- `python helium-chain/record_helium.py` reads:
  - `evidence_inputs.json`: USGS, BLM, IEA, US Census, Eurostat and NIST figures and quotations, as transcribed and
    checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/helium_exposure.json`: basket trade by market;
  - `out/helium_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten;
  - the files in `data/`: Eurostat trade, PRODCOM and MRI units, sourcing links, reference-source figures, customs
    lines, the European register, dated records and goods factors.

  It writes the page and `out/helium_chain.json` (inputs, results, the Europe block, the `three_layers` block and the
  chokepoint-map entry). Tests: `python -m pytest helium-chain -q`.

## Calculations

### Europe (added 16 December 2026)

- Declared volume = Eurostat's supplementary quantity for CN 2804 29 10, in cubic metres; net mass in kg; value in euros.
- Grade signal = value per kilogram by origin. Origins under EUR 15 a kilogram are treated as not Grade-A helium (a stated
  assumption: helium from Qatar, Algeria and the United States was declared at EUR 70 to 115 a kilogram in 2024).
- Readings of the content (Modelled): (1) declared volume; (2) declared volume less the low-value origins; (3) net mass of
  the other origins times 5.910 m3/kg (NIST, gas at 15 C and 101.325 kPa); (4) all net mass times 5.988 m3/kg (the
  SCRREEN factsheet's factor). Readings 2 and 3 bound the estimate; the builder checks that every origin above 10 t
  declares less volume per kg than pure helium, so that reading 3 is an upper reading.
- Apparent use = imports less exports (declared volume) plus EU output of 1.1 million m3 (JRC RMIS, 2021); import
  reliance = net imports over apparent use.
- Member-state share = a declaring member state's imports over the EU total; entry share of an origin = the member
  state's imports from that origin over the EU's imports from it.
- 2026 record = monthly averages, June to the latest month, by value and declared volume, over the 2025 monthly average.
- MRI bound (Modelled) = (growth in MRI units 2023-2024 plus the 2024 stock over a 10-year replacement life) x 1,700
  litres x 0.7368 m3 of gas per litre (NIST liquid at 4.22 K over gas at 15 C), 26 member states (Portugal not reported);
  one input at a time: 20-year life, 7-litre sealed magnet, shipped empty.
- Contract volumes in cubic feet are converted with the USGS factor (27.737 m3 per 1,000 cubic feet).
- Link counts = links in `data/sourcing_links.json` with `europe` true; a link naming several source countries counts
  under each.

### World

- Output shares divide each country's figure by the published USGS world total, in million cubic metres; rows may differ
  from the rounded total by up to 3% (2% for the yearbook).
- US extraction share of 2024 = the 2025 edition's "extracted from natural gas" row over that edition's world total.
- US recovery over sales, 2023 = yearbook table 3 "recovered from natural gas" over "gaseous or Grade-A helium sold".
- Capacity use, 2023 = yearbook table 8 output over table 7 capacity.
- Storage against world output = yearbook table 4 conservation helium on 31 December 2023, and table 3 withdrawals
  minus acceptances in 2023, each over the 2023 world total; Cliffside 2024 = the 2025 edition's row over its world total.
- Tonnes per million cubic metres = 0.0047 t over 27.737 m³ (USGS footnote), times one million: about 169 t. Used only to
  set the Census helium export volume beside BACI's tonnage, and to express the USGS base price per kilogram.
- −429 °F in kelvin = (F + 459.67) × 5/9.
- Helium in the basket = the national helium line's value over the six-digit line's value (US Census imports and
  exports; Eurostat extra-EU imports).
- National-line shares = an origin's volume or value over the line's total for the year.
- Market shares = an origin's value (or weight) in a market's imports of HS 2804.29 over the market's total. The EU is
  the 27 members as one market, trade between them left out. Qatar is the leading exporter by value in 2024.
- Value per kilogram = an exporter's value over its weight, on flows that carry a weight.

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if the page has an unfilled field, if the page's own words use an excluded word or dash, or
if they call helium mined.
