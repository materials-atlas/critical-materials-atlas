# Germanium output by country is estimated, not reported; the EU and the United States import it from different places

The [research note](germanium-chain.html) sets out what USGS, the British Geological Survey and the European
Commission estimate for germanium production and why the estimates differ, where the EU and the United States buy
germanium metal, what China's own export records show as USGS reports them, and what China's export-control
announcements say. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run `python germanium-chain/record_germanium.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS tables and quotations, the British Geological Survey and European Commission figures,
  China's reported exports as given by USGS, the Chinese announcements (original text and translation), and the US
  Census and Eurostat records for the germanium tariff lines, as transcribed and checked on 29 November 2026, with
  source links and retrieval recipes;
- `article.html.in`: the page text;
- `out/germanium_trade.json`: world trade by value for the HS 811292 basket, written earlier by an extract that is not re-run.

It writes the page and `out/germanium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- China's share of output = China's figure divided by the sum of the country rows each source records, for each year (USGS 2019 and 2020; BGS 2019 to 2024). BGS records three countries, so its share is higher by construction.
- BGS share for 2021-23 = China's three-year total divided by the three-year total of the recorded rows (the export-controls study's period).
- Two Chinese producers, 2023 = the sum of the two company statements reported by USGS.
- Fall in China's reported exports = one minus January-September 2025 divided by January-September 2023 (USGS figures).
- US metal imports = the sum of HTS 8112.92.6000, 8112.92.6500 and 8112.99.1000, imports for consumption, by weight, with monthly country records valued under $500 a kilogram removed (USGS removes low unit-value shipments without publishing a threshold; the $500 cut is this note's choice and is listed record by record in the inputs).
- A market's share from China = imports with China as origin (US) or partner (EU) divided by total imports, by weight. EU: imports of the EU27 from outside the EU, CN 8112 92 95.
- Reproduction check = the filtered US records summed over 2021-24 by country, divided by the four-year total, against the USGS import sources.
- Average customs value = value divided by weight, for each year.
- China-origin entries by period = sums of the monthly US records with China as origin (all records, unfiltered).
- Germanium's share of the basket = the germanium lines divided by all ten-digit lines (US) or the six-digit total (EU) of 8112.92, by value and by weight, 2024.
- US germanium dioxide, 2026 = HTS 2825.60.0010, January to September: Canada's value divided by the total; low-value tonnage = countries whose average is under $100 a kilogram.
- EU oxide line unit value = value divided by weight, CN 2825 60 00, imports from outside the EU, 2024.
- Annual figures for the US and the EU are sums of the monthly records returned by each agency's interface.

The builder stops if the USGS country rows do not add to its world totals within 1.5%, if BGS records more than three
countries, if the filtered Census records no longer reproduce the USGS import sources for 2021-24 within 1.5 points or
its totals within 3%, or if any sentence that states a result in words no longer matches the data.
