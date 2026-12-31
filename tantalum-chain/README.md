# The DR Congo and Rwanda produced 66% of tantalum in 2024 on USGS figures; China bought most of what they shipped, and the United States bought its tantalum ore from Australia

The [research note](tantalum-chain.html) follows tantalum from coltan and tin concentrate through unwrought metal and
powder to capacitors. Since 16 December 2026 it opens with Europe's own record: EU imports by customs line, origin and
member state (Eurostat Comext, including the confidential trade of heading 2615 that carries the EU's tantalum ore),
PRODCOM sold production, a register of the EU's plants, documented sourcing links (`data/sourcing_links.json`), a
Modelled estimate of the tantalum in imported goods, the record of 2023 to 2025 and a cross-check with SCRREEN and the
JRC's Raw Materials Information System. It sets out what USGS, World Mining Data and the European Commission say about output by country
and how the USGS figures for the DR Congo and Rwanda are built, sets the two countries' reported coltan exports beside the
trade record, shows who exports each traded form and where six importing markets buy it, reads the US tariff lines that
isolate tantalum, and quotes the US and EU conflict-minerals texts. The [claim register](PRODUCTION.md) records the
audit of the previous page.

Run from the repository root. Neither script below needs network access; `fetch_tantalum_eu.py` (network, run by hand)
writes the Eurostat tables in `data/` (see `data/README.md`).

- `python tantalum-chain/extract_exposure.py` reads the local BACI extract through `baci.py` (HS 2002 edition before 2017,
  HS 2017 from 2017) and writes `out/tantalum_exposure.json`: trade by customs net weight and by value for five codes
  (261590, 810320, 810330, 810390, 853221), world exporter and importer shares in 2019 and 2024, each market's suppliers,
  where the leading exporters ship, their average value per tonne, and a 2012 to 2024 series of world trade under 2615.90,
  the exports of the DR Congo and Rwanda and the flows recorded between them.
- `python tantalum-chain/record_tantalum.py` reads `evidence_inputs.json` (USGS, World Mining Data, European Commission
  and US Census figures, legal texts and quotations, with source links), `article.html.in` (the page text),
  `out/tantalum_exposure.json` and `out/tantalum_trade.json` (trade by value, written earlier by `extract_baci.py`,
  unchanged), and the tables in `data/` (Eurostat Comext and PRODCOM, the sourcing links). It writes the page and
  `out/tantalum_chain.json` (inputs without the Census block, results, the `three_layers` block and the chokepoint-map
  entry).
- `python -m pytest tantalum-chain -q` runs the tests.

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

## Calculations for Europe's record (16 December 2026)

- EU imports = EU-27 imports from countries outside the EU (Comext partner rows; the extra-EU total for shares), net mass
  and statistical value, by CN8 line; the 2022 renumbering of 8103 90 is bridged by summing 8103 90 10 with 8103 99 10 and
  8103 90 90 with 8103 91 00 and 8103 99 90.
- Tantalum-grade ore = the origins under 2615 90 00 and under the confidential trade of heading 2615 (`2615XXXX`), each
  line classified on its own, whose unit value is at least 15 euros a kilogram (a grade signal; basis in
  `evidence_inputs.json`, `europe.ore_grade_scenarios`). The DR Congo and Rwanda share = their tonnage over that total.
- Last month of ore from the DR Congo or Rwanda = latest month of `eu_monthly.csv` with such a flow at that unit value.
- Tantalum content (Modelled) = ore tonnage x Ta2O5 grade (20%, 27%, 35%; lower case 10%, see below) x 0.81897; metal, powder and articles = product
  mass; capacitors = product mass x 22%, 36.7% or 42.6%; notebooks = supplementary units x 1.7 g (range: 4.63 g of
  capacitors x 24.4% to 42.6%). Each range moves one input at a time.
- PRODCOM: sold production quantity by reporting country, with Eurostat's flags; EU aggregates left out.
- Sourcing links: counted by stage and by whether a seller, origin or owner is named; links of class "inference from
  trade" are recomputed from the Comext tables and the builder stops if one no longer has a record.

The builder also stops if Germany is no longer the only member state under the confidential ore heading, if ore from the DR
Congo or Rwanda reappears in 2024 or 2025, if the last such month moves, if Brazil is no longer the largest origin, if
Czechia is no longer the largest importer of 8103 20 00 or Japan its largest origin by value, if another country reports
sold production of unwrought tantalum, if confidential trade grows to 2% of a product line, or if any other sentence of
the Europe sections no longer matches the tables.

## Calculations for the lower case for ore (31 December 2026)

A concentrate can be blended with low-grade or barren material before shipment to bring its natural radioactivity under
the transport exemption, so its grade on arrival can be lower than at the mine. The three grades above are kept; a fourth
case is added. Inputs: `evidence_inputs.json`, `europe.ore_grade_scenarios` (`ta2o5_blended`, `screen_alt_eur_kg`) and
`europe.blending` (the rule, the association's documents, prices and exchange rates, each with its source and quotation).

- Transport exemption = the table value for natural uranium and natural thorium (1 Bq/g) x 10 for natural material (IAEA
  transport regulations, paragraph 107(f)) = 10 Bq/g, uranium-238 and thorium-232 together.
- Activity of a shipment = 104 x U3O8 (%) + 35.6 x ThO2 (%), the association's conversion factors, applied to the assays of
  the 45 tantalite shipments in Table B.5 of the 2007 study made for it; a value reported as below the reporting limit is
  taken at the limit. The table is not reproduced in this folder; the statistics in `europe.blending.tic_2007.table_b5`
  (grades, counts, and becquerels a gram for each per cent of Ta2O5 over the 34 shipments of 20% Ta2O5 or more: median,
  ninetieth percentile by linear interpolation, maximum) are computed from it. To reproduce them, open the report at the
  address in the sources and read Table B.5 (pages B-7 and B-8) and Table B.3 (material type of each shipment).
- Grade at the exemption = 10 Bq/g divided by the becquerels a gram for each per cent of Ta2O5.
- Lower case = 10% Ta2O5 (assumption). Tantalum in ore = tonnage at concentrate unit values x 10% x 0.81897; ore, metal
  and articles in the lower case = that figure plus the central figures for metal, powder, mill products and articles.
- Grade that the customs value implies = average customs value of the tonnage counted (euros a kilogram) x US dollars per
  euro (ECB annual average) / USGS annual average price of tantalite (US dollars a kilogram of Ta2O5 content). USGS prices:
  2019 and 2020 from the 2024 edition, 2021 to 2025 from the 2026 edition.
- Value of a concentrate of a given grade = grade x USGS price / US dollars per euro.
- Tonnage that a lower unit-value line would add = tonnage of the origins, each line on its own, whose unit value for the
  year lies between 8 and 15 euros a kilogram; 8 euros is the value of a 5% concentrate at the 2025 price.
- Monthly entries below the line = months of a tonne or more, within a line and origin counted for the year, whose unit
  value is under 15 euros a kilogram (`eu_monthly.csv`).

The builder also stops if the lower case is no longer below the three grades and at or under the grade that nine sampled
shipments in ten would reach at the exemption, if a concentrate of 10% is no longer worth just above the unit-value line at
the 2025 price, if the grade that the customs values imply leaves the range of the three grades in any year, if a lower
unit-value line adds 2% or more in 2025 or a tonne or more in 2020 to 2023, if the one large row between the two lines is no
longer Australia in 2019 with months in two groups, or if the monthly entries below the line change. The tests add three
checks: the lower case, its section, its row and its note are present and the three grades unchanged; the 2025 figures are
recomputed from `data/eu_annual.csv` without the builder; and no number in the new finding, section or note is typed into
the text.
