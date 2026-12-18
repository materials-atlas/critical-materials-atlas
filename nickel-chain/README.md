# Indonesia mined 62% of nickel in 2024 and leads the export of four intermediate forms, mostly to China

The [research note](nickel-chain.html) follows nickel from ore through nickel pig iron, matte, hydroxide and sulphate to
refined metal. It sets out where each stage is located, who exports each traded form and where six importing markets buy
it, and reports what official sources say about Indonesia's ban on ore exports, the smelters built after it, their owners
and the measures that followed. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. Neither script needs network access.

- `python nickel-chain/extract_trade.py` reads the local BACI extract through `baci.py` (HS 2002 edition before 2017, HS
  2017 from 2017) and writes `out/nickel_tonnage.json`: trade by customs net weight for nine codes (260400, 720260, 750110,
  750120, 283324, 750210, 750220, 282540, 750300), world exporter and importer shares in 2019 and 2024, each market's
  suppliers, where the leading exporters ship, and a 2012 to 2024 series of world trade and Indonesian exports and imports.
- `python nickel-chain/record_nickel.py` reads `evidence_inputs.json` (USGS, OECD, IEA, WTO, Indonesian government and
  industry association figures and quotations, with source links), `article.html.in` (the page text),
  `out/nickel_tonnage.json`, `out/nickel_trade.json` (trade by value, written earlier by `extract_baci.py`, unchanged) and,
  for one paragraph and one consistency check, `../steel-alloys-chain/out/steel_chain.json`. It writes the page and
  `out/nickel_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine share = a country's USGS figure divided by the published USGS world total for the same year and edition.
- Indonesia's 2010 to 2025 series takes each year from the latest edition read (yearbooks 2014, 2018, 2022, 2023; annual summary 2026).
- Laterite, sulphide and undifferentiated shares = USGS "of which" rows divided by the world total (2014 and 2023).
- Product mix of primary nickel = USGS "of which" rows (metal, ferronickel, chemicals) divided by the world primary total.
- Indonesia's share of primary nickel = its USGS total divided by the world primary total; China's likewise.
- Modelled 2023 share = (Indonesian primary nickel + Indonesian matte + Indonesian hydroxide for export) / world primary
  nickel; assumes all of that matte and hydroxide was finished abroad in the same year and none of the matte was made from
  nickel pig iron already counted.
- Alloy grade = USGS nickel content of Indonesian ferronickel and nickel pig iron divided by its gross weight (2024).
- Listed smelter capacity = sum of the USGS facilities rows with a capacity; the named-group share counts each plant's whole capacity.
- Trade shares are by customs net weight. A market's share from an origin = that origin's tonnage in the market's imports
  divided by the market's total imports. The EU is the 27 member states as one market; trade between them is left out.
- The Philippine share of Indonesian ore imports = Philippine ore exports times the share sent to Indonesia, divided by
  Indonesia's ore imports.
- Battery share of demand (IEA) = (electric vehicles + battery storage) / total demand.
- Price change = USGS LME average for 2025 (estimate) divided by 2022, minus one.

The builder stops if the 2024 or 2025 country rows do not add to the published world totals within 1%, or if any
sentence that states a result in words no longer matches the data.

## Rebuild of 13 December 2026: Europe's own records

- `python nickel-chain/fetch_nickel_europe.py download --cache <folder>` and `... derive --cache <folder>` (network; files outside
  the repository; not run by the site build) fetch Eurostat Comext DS-045409 and PRODCOM and write the tables in `data/`
  (see [data/README.md](data/README.md)).
- `record_nickel.py` also reads `data/` and, to check that shared series are equal, the steel study's
  `data/eu_imports_by_origin.csv`, `data/eu_stainless_trade.csv`, `data/eu_recycling_rates.csv` and `content_inputs.json`, and
  the battery study's `data/customs_annual.csv`. It stops if any of those series differs.
- `python -m pytest nickel-chain -q` runs the tests.

Calculations added:

- Shares of origin and of member state = tonnes from that origin (or declared by that member state) / the line's imports from
  outside the EU; member-state shares use the sum of named origins.
- Russian share of a line = Russian-origin tonnes / the line's extra-EU total, by year and by quarter.
- Modelled nickel in four imported forms = tonnes x content: unwrought nickel 99% (100% high); ferronickel each origin's content
  measured in US imports, Indonesia 14.6% (12.2% low), other origins 25% (20.6% to 40.4%); matte 40% (78% high); sulphate 22.3%
  (20.9% low). Each range moves one form's content at a time.
- Modelled Russian share of that nickel = (Russian metal x 99% + Russian matte x matte content) / the four-form total, at matte
  40% and at 78%.
- Modelled nickel in stainless steel: replaced on 16 December 2026 (see below).
- Terrafame residual = Finland's mine output (USGS, 2024) minus Kevitsa's (company); labelled as a difference, not a figure.
- Annual price = mean of the World Bank monthly prices.

## Revision of 16 December 2026: nickel and chromium inside stainless steel

- `python nickel-chain/fetch_stainless.py download --cache <folder>` and `... derive --cache <folder>` (network; files outside
  the repository; not run by the site build) take Eurostat's Comext bulk files and write the stainless tables in `data/`.
- `record_nickel.py` reads them with `data/grade_mix.json` and `data/eu_reference_figures.json`; it stops if the EU stainless
  imports or the Indonesian part differ from the steel study's `data/eu_stainless_trade.csv`, or if a sentence of the section
  no longer matches.

Calculations added (all Modelled):

- Signal = weighted least-squares slope, by origin, of the quarterly unit-value gap between each line at 2.5% nickel or more
  and its twin under 2.5% (weight: the smaller tonnage of the two) on the quarter's nickel price in euros a kilogram (World
  Bank monthly price over the ECB rate). Used where it has 16 quarters, a standard error under 1.5 points and 50,000 t matched.
- Content of an origin's upper lines = sum over families (300-series, 200-series, duplex) of share x content; shares by
  scenario: A all 300-series; B China's association shares of the year, India Jindal Stainless's sales of 2023-24, others
  the world mix of 2019 (400-series and other dropped, rest rescaled); C the signal plus 0.2% where usable, kept between 3.6%
  and 10.1%, otherwise B; D 46.9% 200-series, 1.5% duplex, the rest 300-series.
- Nickel = tonnes in the upper lines x content, plus wire of 28% to 31% nickel at 29.5%, plus the lines under 2.5% at 0.2%,
  plus the lines with no criterion split by the origin's own tonnage on each side.
- One-at-a-time ranges: one family's content at its low or high value, the others central; the signal at two standard errors.
- Chromium: the same with the families' chromium contents (300-series 18.1%, 200-series 16.1%, duplex 22.4%, lines under 2.5%
  16.2%); in C the signal's nickel is turned into a 300-series share to set the chromium.
- Cross-check: the builder compares this page's Eurostat and USGS figures with the SCRREEN 2025 figures for unwrought nickel
  (2019, 2022, 2024), matte (2024), the ferronickel line (2024) and Finland's mine output, and stops if they drift.
