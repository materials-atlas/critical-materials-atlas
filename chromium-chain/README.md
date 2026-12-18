# South Africa supplies most traded chromium ore, and China makes more than half of the ferrochromium

The [research note](chromium-chain.html) sets out who holds each stage of the chromium chain (ore, ferrochromium,
stainless steel), where six importing markets buy ore and alloy, what the South African record shows about
electricity and smelting, which export restrictions are counted, and what is not measured. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run `python chromium-chain/record_chromium.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS, OECD, industry-association, regulator, government and company figures and quotations,
  transcribed on 26 November 2026 and checked again on 28 November 2026, with source links;
- `article.html.in`: the page text;
- `out/chromium_exposure.json`: trade by weight, each market's suppliers and South Africa's exports by destination,
  written by `extract_exposure.py` from the local BACI extract (read only through `baci.py`);
- `out/chromium_trade.json`: trade by value, frozen (not rebuilt here);
- `content_inputs.json`: chromium content of ferrochromium by origin, and US imports by tariff line, from US Census
  import records (imports for consumption, 2022 to 2025).

It writes the page and `out/chromium_chain.json` (inputs, results and the chokepoint-map entry).
`python chromium-chain/extract_exposure.py` rebuilds `out/chromium_exposure.json`; it reproduces the committed file exactly.

## Calculations

- Mine shares divide each country's figure by the published USGS world total, in thousand tonnes of ore, gross weight.
- Reserve share "at most" divides South Africa's USGS reserve by the world total, which USGS prints as a lower bound.
- Ore grade share divides South African output below 44% chromic oxide by its total (USGS Minerals Yearbook 2023, table 7).
- UG2 shares divide the association's 2025 by-product figure by South African output and by the total on the same chart.
- Ferrochromium shares and 2019 to 2023 changes use USGS table 8; capacity use divides 2023 output by USGS table 6 capacity.
- The 2025 association total adds its six regional figures; the association prints no total. Its 2024 South African ore
  figure is implied by dividing the 2025 figure by one plus the printed change.
- Company shares divide CRU figures quoted by Merafe Resources by the same report's world totals; the 2024 export figure
  is implied from the 2025 figure and the printed 16% change.
- Trade shares are by customs net weight from BACI V202601, 2024 with 2019 for comparison. Ferrochromium is HS 720241
  plus 720249. Each share is given with and without flows recorded as going to Mozambique.
- A market's suppliers = each exporter's tonnage in that market's imports divided by its total imports. The EU is the
  27 member states as one market; trade between them is left out.
- Contained chromium = tonnage by origin and code times that origin's content in US imports (contained weight divided
  by gross weight), 2024 or the latest year from 2022 to 2025 with at least 1,000 tonnes. Origins without a figure take
  the lowest and highest measured contents for the code; a leading exporter's share is its low case against the
  others' high case, and the reverse.
- Modelled: ferrochromium available in China = the association's 2024 output share times its world total, plus
  recorded imports, minus recorded exports; no stocks.
- Modelled: electricity cost per tonne of alloy = tariff times 2,800 kWh; no fixed charges.
- Tariff reductions divide each tariff by the negotiated tariff of 135.82 cents per kWh.
- China's stainless share divides its melt-shop output by the world total (worldstainless).

The builder stops if country rows do not add to the published world totals within 1%, or if any sentence that states
a result in words no longer matches the data.

## The EU sections (16 December 2026)

`chain_europe.py` computes the EU sections from `data/` (see `data/README.md`) and `europe_inputs.json`, and
`record_chromium.py` puts them at the head of the page. It writes nothing when run on its own. Calculations:

- Imports by line: EU-27 imports from outside the EU by CN8 line, net mass and statistical value, by declared origin
  (Eurostat Comext DS-045409). Ferrochromium and ore imports come from the update of 13 November 2026, read from the
  same answers as the steel alloys study, so that both pages print the same figures; other lines from the update of
  16 December 2026. Origin and value shares are divisions.
- Ferrochromium balance: PRODCOM sold production (EU-27, 2025) plus imports minus exports of the five ferrochromium
  lines; the net import share is net imports over that sum, by gross mass.
- Modelled, chromium in high-carbon ferrochromium: each origin's tonnage times the chromium content measured in US
  imports from that origin (`content_inputs.json`); origins without a measurement take the middle of the measured
  range; low and high cases take the industry association's band edges for the kind of alloy the content indicates
  (charge chrome under 58%). This is the steel alloys study's method and gives its figure.
- Modelled, chromium in the other materials: tonnage times the factor ranges in `europe_inputs.json` (ore at 45%
  Cr2O3, 34% to 48%; low-carbon alloy 55% to 75%, central 69.9%; ferro-silico-chromium 24% to 40%; metal 99% to
  99.5%; chemicals by atomic mass).
- Modelled, chromium inside imported stainless steel (headings 7218 to 7223): the atlas's nickel study's four
  grade-mix scenarios by origin, read from `../nickel-chain/out/nickel_chain.json` (built from
  `../nickel-chain/data/grade_mix.json` and that study's Eurostat files), so that the two pages print the same figure.
  Build the nickel study first. `chain_europe.py` stops if the nickel study's tonnage by class of line differs from
  this page's; a test checks that the figures printed on the two pages are equal.
- Modelled, chromium inside stainless articles and scrap, and in exports of all stainless goods: each CN8 line's
  tonnage times the chromium band of its nickel class, read from its legal text (2.5% nickel or more 16% to 19.5%;
  under 2.5% 10.5% to 18%; no split 10.5% to 19.5%; scrap with 8% nickel or more 16% to 19.5%, other scrap 10.5% to
  18%). Articles are counted at full net mass.
- Episode: high-carbon ferrochromium imports by quarter and origin; unit value = statistical value over net mass.
- Three layers: world output shares (USGS and association figures already in `evidence_inputs.json`), EU import
  shares (above), and counts of documented links in `data/sourcing_links.json` for plants in Europe.

`chain_europe.py` stops when origins no longer add to a line's total, when the 2025 ferrochromium, ore or stainless
figures no longer equal the steel alloys study's, when the chromium estimate leaves 248 (222 to 271) thousand tonnes,
when China no longer leads chromium-metal imports, when the episode no longer reads as the page states, or when
Italy starts publishing imports under the high-carbon lines. `python -m pytest chromium-chain -q` runs the tests.

The stainless-steel tonnage of 2025 is 2,051,197,353 kg in the update of 16 December 2026 and 2,051,163,564 kg in the
update of 13 November 2026 that the steel alloys study read; both round to 2,051 thousand tonnes.

