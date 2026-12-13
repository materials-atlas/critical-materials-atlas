# China recovers almost all primary gallium; the EU and the United States buy it from different places

The [research note](gallium-chain.html) sets out where low-purity primary gallium is produced, what the EU imports by
origin and by member state, which plants Europe has (capacity kept apart from output), how primary output relates to
alumina refining, which technical parameters are measured and which are stated, what is known about refined gallium
and wafers, where the EU and the United States buy the metal, what China's export-control announcements say and what
the import records show around them, and what the customs lines miss. The [claim register](PRODUCTION.md) records each
change to the page.

Run `python gallium-chain/record_gallium.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS tables and quotations, the Chinese announcements (original text and translation), and
  the US Census and Eurostat records for the gallium tariff lines, as transcribed and checked on 29 November 2026,
  with source links and retrieval recipes;
- `data/`: the Eurostat Comext and PRODCOM tables and the hand-transcribed European records of 13 December 2026
  (see [data/README.md](data/README.md));
- `article.html.in`: the page text;
- `out/gallium_trade.json`: world trade by value for the HS 811292 basket, written earlier by an extract that is not re-run.

It writes the page and `out/gallium_chain.json` (inputs, results and the chokepoint-map entry). Tests:
`python -m pytest gallium-chain -q`. The two network scripts, `fetch_gallium_comext.py` and `pull_gallium_tables.py`,
are run by hand and never by the site build.

## Calculations

- China's share of primary gallium = China's figure divided by the sum of the country rows, for each year (USGS rounds its world totals).
- China's share of alumina = China's 2024 alumina output divided by the USGS world total.
- Grams of gallium per tonne of alumina = China's primary gallium (kg) times 1,000 divided by China's alumina output (t), for 2019 and 2024.
- Design grams per tonne at METLEN = stated gallium capacity (50 t) divided by stated alumina capacity after the expansion (1,265,000 t).
- Modelled recovery = 2024 primary output divided by (world bauxite output times the USGS average of 50 g of gallium per tonne).
- Capacity use = output divided by capacity, 2025, world and China.
- A market's share from China = imports with China as origin (US) or partner (EU) divided by total imports, by weight. US: imports for consumption, HTS 8112.92.1000. EU: imports of the EU27 from outside the EU, CN 8112 92 89.
- EU tables by year, by member state and by quarter = sums of the monthly Comext records; the builder checks that they equal Eurostat's annual figures and that member states add up to the EU total.
- Unit value = euros divided by kilograms, for China and for all other origins together.
- US imports from countries that no USGS summary lists as primary producers in 2024 = one minus the share from China, Japan, Russia and South Korea.
- Gallium's share of the basket = the gallium line divided by all ten-digit (US) or the six-digit total (EU) of 8112.92, by value and by weight, 2024.
- Modelled upper bound for magnets = 2025 EU imports of CN 8505 11 10 from China times 0.15% and 0.45% (USGS-reported doping range), assuming every tonne is gallium-doped neodymium magnet.
- Modelled upper bound for wafers = 2025 EU imports of CN 3818 00 90 times gallium's mass share of gallium arsenide (69.723 / (69.723 + 74.921595)), assuming every tonne is gallium arsenide.

The builder stops if country rows do not add to the world totals within 1.5%, if the Census records no longer reproduce
the USGS import sources for 2021-24, if the Eurostat tables no longer add up, or if any sentence that states a result
in words no longer matches the data.
