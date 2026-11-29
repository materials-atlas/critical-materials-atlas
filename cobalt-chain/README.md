# The DR Congo mined 75% of cobalt in 2024 and shipped it as hydroxide, almost all to China, which made 82% of refined cobalt in 2023

The [research note](cobalt-chain.html) follows cobalt from the mine through crude hydroxide to refined metal and chemicals.
It sets out where each stage is located, who owns the largest Congolese mines, who exports each traded form and where six
importing markets buy it, and what official sources say about the Congolese export suspension of February 2025 and the
quotas that followed. Cobalt in battery cells is left to the [battery study](../battery-chain/battery-chain.html). The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. Neither script needs network access.

- `python cobalt-chain/extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2002 edition before 2017,
  HS 2017 from 2017) and writes `out/cobalt_exposure.json`: trade by customs net weight and by value for five codes (260500,
  810520, 282200, 810530, 810590), world exporter and importer shares in 2019 and 2024, each market's suppliers, where the
  leading exporters ship, their average value per tonne, and a 2012 to 2024 series of world trade and Congolese exports.
- `python cobalt-chain/record_cobalt.py` reads `evidence_inputs.json` (USGS, IEA, industry-association and customs
  figures and quotations, with source links), `article.html.in` (the page text), `out/cobalt_exposure.json` and
  `out/cobalt_trade.json` (trade by value, written earlier by `extract_baci.py`, unchanged). It writes the page and
  `out/cobalt_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine share = a country's USGS figure divided by the published USGS world total for the same year and edition. For 2025
  the share is also given against the sum of the country rows (314,600 t), which is what the USGS text uses.
- History: each year from the latest USGS edition read that covers it (yearbooks 2003, 2008, 2013, 2018, 2023; annual summary 2026).
- Refinery share = country output divided by world output, USGS yearbook 2023, table 8; capacity share likewise from table 6.
- Utilisation = refinery output divided by listed capacity (2023).
- Ownership shares = company-reported cobalt of each operation (as given in the USGS 2024 chapter on the DR Congo) divided
  by the USGS estimate of Congolese output (226,000 t). Each operation's whole output is counted.
- Modelled: CMOC's attributable share = its equity (71.25% to 80%) times the combined output of its two mines, divided by
  the Congolese total; the split between the mines is not given for 2024.
- Quota share = the 2026 quota (96,600 t) divided by USGS output for 2024 and for 2025.
- Quota over output = the IEA's 2026 quota for a company divided by the IEA's figure for its 2025 output.
- Trade shares are by customs net weight unless stated. A market's share from an origin = that origin's tonnage (or value)
  in the market's imports divided by the market's total imports. The EU is the 27 member states as one market; trade
  between them is left out.
- Modelled: cobalt carried by Congolese exports under 8105.20 = their gross weight times 20% to 40%, the hydroxide content
  range given by the industry association, assuming all of the tonnage is hydroxide.
- Unit value = value divided by weight of a country's exports under a code, flows with a weight only.
- Changes in US imports, stocks and prices = USGS 2025 estimate divided by the 2024 figure, minus one.

The builder stops if the country rows do not add to the published world totals (2024 within 1%; 2025 within the known
gap of about 1.5%), if the quota figures of the IEA database and USGS disagree, or if any sentence that states a result
in words no longer matches the data.
