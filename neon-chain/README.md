# Neon output is not published by country; Ukraine's share of EU imports of neon, krypton and xenon fell from 27% in 2019 to 0.9% in 2025

The [research note](neon-chain.html) sets out what USGS publishes on neon output (a world total and one country), where the
estimate that Ukraine supplied about half of all neon comes from and what it measures, which customs lines separate neon from
helium, and what those lines show for the United States, the EU and, through official reports, South Korea. It sets world trade
in the HS 2804.29 basket beside them and reports agency and company statements on lithography demand. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python neon-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes `out/neon_exposure.json`:
  HS 2804.29 trade for each year from 2017 to 2024, by value and weight, with the exports of Ukraine, Russia and China and
  their largest destinations, and six markets' imports with the shares bought from Ukraine, Russia, China, the United States
  and Qatar.
- `python neon-chain/record_neon.py` reads:
  - `evidence_inputs.json`: USGS, USITC, European Commission JRC, DERA, US Census, Eurostat, Japan Customs and company figures and
    quotations, as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/neon_exposure.json`: basket trade by country and market;
  - `out/neon_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/neon_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- US share of world neon output = the USGS United States row over the USGS world total, million litres, 2024 (112 / 800).
- US net import reliance = USGS imports over USGS apparent consumption, each year; checked against the printed percentages.
- Census line shares = an origin's value (or volume) over the line's total for the year. For 2025 the three lines that replaced
  2804.29.0050 (0020, 0030, 0055) are added together to continue the series.
- Census neon volume against USGS = 2025 Census quantity on 2804.29.0020 (thousand cubic metres, equal to million litres) over
  the USGS estimate of 2025 neon imports.
- Census quantity against USGS, 2021 = Census quantity on 2804.29.0050 over the USGS imports of neon, krypton and xenon added.
- EU shares = an origin's value over EU27 imports from outside the EU of CN 2804 29 90, by year.
- Ukraine's world share of the basket = Ukraine's exports of HS 2804.29 over world exports, by value (BACI).
- Value per kilogram = an exporter's value over its weight in BACI, all its flows with a weight.
- Helium price per kilogram = USGS base price of Grade-A helium in 2025 (US$12 a cubic metre) over 0.0047 t per 27.737 m³
  (USGS footnote); used only to compare China's average value per kilogram with a helium price.
- Market shares = an origin's value in a market's imports of HS 2804.29 over the market's total. The EU is the 27 members as one
  market, trade between them left out.
- Gigaphoton unit against world output = 470 kilolitres over the USGS world total for 2025.

The builder stops if the USGS rows do not add to the world total within rounding, if any sentence that states a result in words
no longer matches the data, if the page has an unfilled field, if the page's own words use an excluded word or dash, or if they
call neon mined.
