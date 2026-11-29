# The DR Congo and Rwanda produced 66% of tantalum in 2024 on USGS figures; China bought most of what they shipped, and the United States bought its tantalum ore from Australia

The [research note](tantalum-chain.html) follows tantalum from coltan and tin concentrate through unwrought metal and
powder to capacitors. It sets out what USGS, World Mining Data and the European Commission say about output by country
and how the USGS figures for the DR Congo and Rwanda are built, sets the two countries' reported coltan exports beside the
trade record, shows who exports each traded form and where six importing markets buy it, reads the US tariff lines that
isolate tantalum, and quotes the US and EU conflict-minerals texts. The [claim register](PRODUCTION.md) records the
audit of the previous page.

Run from the repository root. Neither script needs network access.

- `python tantalum-chain/extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2002 edition before 2017,
  HS 2017 from 2017) and writes `out/tantalum_exposure.json`: trade by customs net weight and by value for five codes
  (261590, 810320, 810330, 810390, 853221), world exporter and importer shares in 2019 and 2024, each market's suppliers,
  where the leading exporters ship, their average value per tonne, and a 2012 to 2024 series of world trade under 2615.90,
  the exports of the DR Congo and Rwanda and the flows recorded between them.
- `python tantalum-chain/record_tantalum.py` reads `evidence_inputs.json` (USGS, World Mining Data, European Commission
  and US Census figures, legal texts and quotations, with source links), `article.html.in` (the page text),
  `out/tantalum_exposure.json` and `out/tantalum_trade.json` (trade by value, written earlier by `extract_baci.py`,
  unchanged). It writes the page and `out/tantalum_chain.json` (inputs without the Census block, results and the
  chokepoint-map entry).

## Calculations

- Output share = a country's USGS figure divided by the printed USGS world total for the same year and edition.
- History: each year from the latest USGS edition read that covers it (Minerals Yearbook 2022, table 4, for 2018 to 2022;
  annual summary 2025 for 2023; annual summary 2026 for 2024 and the 2025 estimate).
- Revision = the 2026 edition's 2024 figure divided by the 2025 edition's first estimate, minus one.
- World Mining Data share = country tonnes of Ta2O5 divided by its printed total; European Commission shares as printed.
- Cassiterite share of the Congolese figure = tantalum in cassiterite divided by the sum of the coltan and cassiterite rows
  (USGS chapter on Congo (Kinshasa), 2024). Reproduction check: gross tonnage times the assumed Ta2O5 grade (27% coltan,
  1.8% cassiterite) times 0.81897, within 2% of the published tantalum content.
- BACI over reported exports = each country's 2615.90 exports in BACI (tonnes) divided by the coltan tonnage USGS marks as
  reported exports.
- Rwanda's niobium-tantalum exports by value = 3.2 billion US dollars times 3.1% (USGS citing the National Bank of Rwanda).
- Trade shares are by customs net weight or by value as stated. A market's share from an origin = that origin's tonnage (or
  value) in the market's imports divided by the market's total imports. The EU is the 27 member states as one market;
  trade between them is left out.
- Unit value = value divided by weight of a country's exports under a code, flows with a weight only.
- US Census: annual sums of monthly imports for consumption by HTS ten-digit line and country (country rows only; regions
  and groupings left out). Tantalum ore = 2615.90.6060; unwrought metal and powder = 8103.20.0030 plus 8103.20.0090;
  capacitors = the four lines under 8532.21, by value. The tantalum line's share of US 2615.90 imports = 2615.90.6060
  divided by the four 2615.90 lines, by weight and by value.
- Reproduction check: Census ore imports summed over 2021-24 by country, divided by the four-year total, against the USGS
  import sources (within one point).
- Change in US apparent consumption = 2025 estimate divided by 2024, minus one; the page quotes the USGS 58%.

The builder stops if the USGS country rows do not add to the printed world totals within 3%, if the World Mining Data rows
do not add to its total, if the frozen value extract and the exposure extract disagree on the value leaders, or if any
sentence that states a result in words no longer matches the data.
