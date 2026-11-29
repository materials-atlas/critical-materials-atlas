# China made 70% of primary refined indium in 2024 on USGS estimates, but the United States bought most of its indium from South Korea, Japan and Taiwan

The [research note](displays-indium-chain.html) sets out what USGS, the IEA, the British Geological Survey and the
European Commission estimate for refined indium and how USGS's estimates for China changed between editions, how
indium recovery relates to zinc smelting, what indium is used for and which stages (secondary indium from ITO scrap,
ITO targets, displays) are not measured, where the United States and the EU buy unwrought indium, China's trade as
USGS reports it, and what China's export-control announcement of February 2025 says. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run `python displays-indium-chain/record_indium.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS summary and yearbook tables and quotations, the IEA, British Geological Survey and
  European Commission figures, China's trade as given by USGS, the Chinese announcements (original text and
  translation), and the US Census and Eurostat records for the indium tariff lines, as transcribed and checked on
  29 November 2026, with source links and retrieval recipes. The USGS refinery rows were checked against the atlas's
  USGS store before transcription;
- `article.html.in`: the page text;
- `out/indium_trade.json`: world trade by value for HS 811292 and HS 901380, written earlier by `extract_baci.py`,
  which is not re-run.

It writes the page and `out/indium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- China's share of refinery output = China's row divided by the rounded world total of the USGS 2026 summary (2024 and
  2025); the builder checks that the country rows add to the total within 1.5%.
- First and latest shares = China divided by the rounded world total, in the summary of the following year (first)
  and in the latest yearbook table covering the year (2023 yearbook for 2019, 2024 yearbook tables for 2020 to 2024).
- BGS share = China divided by the sum of the rows BGS records for 2024 (eleven countries, Peru zero).
- Capacity share = China's 2025 capacity divided by the world total; output over capacity = world output 2025 divided
  by world capacity 2025.
- A market's share from China = imports with China as origin (US) or partner (EU) divided by total imports, by weight.
  US: HTS 8112.92.3000, imports for consumption. EU: the EU27 from outside the EU, CN 8112 92 81.
- Reproduction check = the US records summed over 2021-24 by country (China with Hong Kong, as USGS counts it),
  divided by the four-year total, against the USGS import sources; annual totals against USGS's import figures.
- Low-value entries = a country's annual entries of at least one tonne whose value divided by weight is below half the
  USGS US warehouse price of that year (2021 to 2025). They are listed on the page and not removed.
- Average customs value = value divided by weight, for each year.
- China-origin entries by period = sums of the monthly US records with China as origin.
- Indium's share of the basket = the indium line divided by all ten-digit lines of 8112.92 (US) or the six-digit total
  (EU), by value and by weight, 2024.
- EU exports compared with imports = extra-EU export value against extra-EU import value of CN 8112 92 81, each year.
