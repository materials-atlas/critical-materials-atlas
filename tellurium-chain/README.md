# Tellurium: refined output is estimated and was revised; the EU and the United States buy from different places

The [research note](tellurium-chain.html) sets out what USGS, the British Geological Survey, the European Commission
and the IEA estimate for refined tellurium output and how USGS's figures for China were revised, how tellurium output
compares with copper refining, what tellurium is used for, where the EU and the United States buy it on their own
tariff lines, and what China's export-control announcement of 4 February 2025 says. The [claim register](PRODUCTION.md)
records the audit of the previous page.

Run from the repository root. Neither script needs network access.

    python tellurium-chain/extract_exposure.py    # BACI through baci.py -> out/tellurium_exposure.json
    python tellurium-chain/record_tellurium.py    # -> out/tellurium_chain.json and tellurium-chain.html

`record_tellurium.py` reads:

- `evidence_inputs.json`: USGS tables and quotations (Mineral Commodity Summaries 2020 to 2026, Minerals Yearbook 2022
  and the 2023 advance tables, the copper summary and yearbook table 22), the British Geological Survey rows, the
  European Commission, IEA and Fraunhofer ISE figures, First Solar company statements, the Chinese announcement
  (original text and translation), and the US Census and Eurostat records for the tellurium and boron tariff lines, as
  transcribed and checked on 29 November 2026, with source links and retrieval recipes;
- `article.html.in`: the page text;
- `out/tellurium_trade.json`: world trade by value for HS 280450, written earlier by an extract that is not re-run;
- `out/tellurium_exposure.json`: HS 280450 by value and weight, six markets' suppliers, and the partners of Canada,
  China, Germany, the Philippines, Singapore and Hong Kong, written by `extract_exposure.py`.

It writes the page and `out/tellurium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- China's share of refined output = China's row divided by the sum of the country rows each source gives (the United States is withheld by USGS and left out). USGS's own 80% for 2025 divides by its rounded world total.
- First and latest estimates = China's row and the sum of the rows in the summary published the following January, against the 2023 yearbook tables (2019 to 2023) and the 2026 summary (2024).
- Revision = latest China figure divided by the first, minus one (2020 to 2023).
- Copper comparison = each country's 2024 refined copper divided by the USGS world total (2026 copper summary); electrowon and secondary shares = the table 22 rows divided by each total (2022).
- Thin film's share of PV = Fraunhofer's 2025 thin-film production divided by total production.
- A market's share from China = imports with China as origin (US) or partner (EU) divided by total imports, by weight or by value as labelled. EU: EU27 imports from outside the EU, CN 2804 50 90. US: imports for consumption, HTS 2804.50.0020. Annual figures are sums of each agency's records.
- Reproduction check = US Census tellurium imports summed over 2021-24 by country, divided by the four-year total, against the USGS import sources.
- Average customs value = value divided by weight.
- Partners priced near refined tellurium = EU partners whose shipments average more than 50 euros a kilogram in the year.
- Tellurium's share of the six-digit line = the tellurium line divided by the six-digit total (EU) or by the sum of the tellurium and boron lines (US), 2024.
- Fall in EU imports, 2025 = one minus 2025 tonnes divided by 2024 tonnes, in total and by partner.
- BACI: world exporter and importer shares of HS 280450 by value; tonnage in flows priced under US$5 a kilogram; each market's suppliers by value; the EU as one market without trade between members.

The builder stops if the USGS rows no longer add to its totals, if the first-estimate shares no longer match the shares
USGS stated, if BGS's China figures stop equalling USGS's, if the Census records no longer reproduce the USGS import
sources for 2021-24 within one point or its totals within a tonne, or if any sentence that states a result in words no
longer matches the data.
