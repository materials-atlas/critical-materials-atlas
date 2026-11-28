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
