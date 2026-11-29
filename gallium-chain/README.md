# China recovers almost all primary gallium; the EU and the United States buy it from different places

The [research note](gallium-chain.html) sets out where low-purity primary gallium is produced, how its output relates
to alumina refining, what is known about refined gallium and wafers, where the EU and the United States buy the metal,
and what China's export-control announcements say. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run `python gallium-chain/record_gallium.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS tables and quotations, the Chinese announcements (original text and translation), and
  the US Census and Eurostat records for the gallium tariff lines, as transcribed and checked on 29 November 2026,
  with source links and retrieval recipes;
- `article.html.in`: the page text;
- `out/gallium_trade.json`: world trade by value for the HS 811292 basket, written earlier by an extract that is not re-run.

It writes the page and `out/gallium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- China's share of primary gallium = China's figure divided by the sum of the country rows, for each year (USGS rounds its world totals).
- China's share of alumina = China's 2024 alumina output divided by the USGS world total.
- Grams of gallium per tonne of alumina = China's primary gallium (kg) times 1,000 divided by China's alumina output (t), for 2019 and 2024.
- Modelled recovery = 2024 primary output divided by (world bauxite output times the USGS average of 50 g of gallium per tonne).
- Capacity use = output divided by capacity, 2025, world and China.
- A market's share from China = imports with China as origin (US) or partner (EU) divided by total imports, by weight. US: imports for consumption, HTS 8112.92.1000. EU: imports of the EU27 from outside the EU, CN 8112 92 89.
- US imports from countries that no USGS summary lists as primary producers in 2024 = one minus the share from China, Japan, Russia and South Korea.
- Average customs value = value divided by weight, for each year.
- Gallium's share of the basket = the gallium line divided by all ten-digit (US) or the six-digit total (EU) of 8112.92, by value and by weight, 2024.
- Annual figures for the US and the EU are sums of the monthly records returned by each agency's interface.

The builder stops if country rows do not add to the world totals within 1.5%, if the Census records no longer reproduce
the USGS import sources for 2021-24, or if any sentence that states a result in words no longer matches the data.
