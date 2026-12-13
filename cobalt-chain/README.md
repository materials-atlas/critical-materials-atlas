# Cobalt: the DR Congo mined an estimated 75% in 2024 and China refined an estimated 82% in 2023; in the EU, Finland made 94% of refined output

The [research note](cobalt-chain.html) follows cobalt from the mine through crude hydroxide to refined metal and chemicals.
It sets out where each stage is located, who owns the largest Congolese mines, who exports each traded form and where six
importing markets buy it, and what official sources say about the Congolese export suspension of February 2025 and the
quotas that followed. Cobalt in battery cells is left to the [battery study](../battery-chain/battery-chain.html). The
[claim register](PRODUCTION.md) records the audit of the previous page.

Since 13 December 2026 the page also covers Europe: refinery and mine output by country, EU imports by customs line,
origin and member state to September 2026, sold production, the legal texts and rulings behind the lines, a plant register
and the trade record after the 2025 Congolese suspension.

Run from the repository root. The builder and the extractor need no network access.

- `python cobalt-chain/fetch_cobalt_eu.py --cache DIR` (network, run by hand, never by the site build) downloads the
  Eurostat Comext and PRODCOM responses into a folder outside the repository; `python cobalt-chain/pull_cobalt_tables.py
  --cache DIR` turns them into the small tables in `data/` (see `data/README.md`).

- `python cobalt-chain/extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2002 edition before 2017,
  HS 2017 from 2017) and writes `out/cobalt_exposure.json`: trade by customs net weight and by value for five codes (260500,
  810520, 282200, 810530, 810590), world exporter and importer shares in 2019 and 2024, each market's suppliers, where the
  leading exporters ship, their average value per tonne, and a 2012 to 2024 series of world trade and Congolese exports.
- `python cobalt-chain/record_cobalt.py` reads `evidence_inputs.json` (USGS, IEA, industry-association and customs
  figures and quotations, with source links), `article.html.in` (the page text), `out/cobalt_exposure.json` and
  `out/cobalt_trade.json` (trade by value, written earlier by `extract_baci.py`, unchanged), and for the European sections
  `europe_inputs.json` (USGS country figures, rulings, projects and quotations with source links) and the tables in
  `data/`. It writes the page and `out/cobalt_chain.json` (inputs, results and the chokepoint-map entry).
- `python -m pytest cobalt-chain -q` runs the tests, including a check that the lines shared with the battery study
  (2833 29 30, 2841 90 40) carry the same figures there.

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

European calculations (13 December 2026):

- EU refined output = the sum of the USGS country rows for Finland, Belgium (estimate) and France; Finland's mine output
  over that sum; the 2023 sum over the USGS world refinery total for 2023.
- Line tables: EU-27 imports from outside the EU (Eurostat's extra-EU total), net mass and statistical value; shares by
  mass; value per kilogram = value divided by mass. The builder stops if the named origins of a line do not add to the
  extra-EU total within 1.5%.
- Finland and the DR Congo: all-goods imports from the DR Congo by month; the confidential part = the all-goods total less
  the sum of the published chapters; monthly averages over 2024 and over September 2025 to the latest month.
- Half-year unit values of 8105 20 00 = value over mass of the monthly rows in the period.
- Modelled: cobalt in NMC imports = mass of 2841 90 40 times the cobalt fraction of LiNi(x)Mn(y)Co(z)O2 for NMC811,
  NMC622 and NMC111, from standard atomic masses; one input (the composition) varied at a time.
