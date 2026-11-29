# Recycled lead was 62% of refined output in 2022; China made 66% of the primary metal and took about half of traded concentrate in 2024

The [research note](lead-chain.html) sets out where lead is mined and refined, how primary and secondary refined output
divide by country, how ore and concentrate, unwrought and refined lead, lead scrap and spent batteries are traded, where
six importing markets buy each form, what official bodies say about the health record of recycling, and the published
forecasts. The [claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python lead-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/lead_exposure.json` (trade by weight, world exporters and importers, each market's suppliers, the leading
  exporters' destinations) for 2018, 2023 and 2024, a 2017 to 2024 series, and the flows left out or written out.
- `python lead-chain/record_lead.py` reads:
  - `evidence_inputs.json`: USGS, ILZSG, IEA, WHO, Basel Convention, European Commission and WCO figures and quotations,
    as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/lead_exposure.json`: trade by weight;
  - `out/lead_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/lead_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide each country's figure by the published USGS world total, in tonnes of lead content.
- Top five of 2024: China, Australia, the United States, Peru and Russia over the world total.
- Refinery shares of 2022 come from yearbook table 14: secondary share = world secondary over the grand total (62%) and
  over primary plus secondary (64%); China's primary share = China primary over world primary; likewise for secondary.
- Countries mostly secondary: among the 53 countries the table splits, those whose secondary output exceeds primary.
- History shares divide China by the world total of the latest yearbook read that covers the year.
- China's primary refined output over its mine output, 2022 = table 14 China primary over table 13 China.
- Trade shares are by customs weight from BACI. Codes: concentrate 260700 (gross weight); unwrought lead 780110, 780191,
  780199; refined lead 780110; lead waste and scrap 780200; spent cells, batteries and accumulators 854810 (every chemistry,
  gross weight).
- Unwrought lead flows below US$800 a tonne are left out: under half the lowest annual average LME cash price of 2018 to
  2022 (82.74 US cents a pound in 2020, about US$1,824 a tonne). Scrap and spent-battery flows below US$200 a tonne are
  left out: under a third of the lowest monthly price US smelters paid for whole spent batteries in 2019 (29.9 cents a
  pound, about US$659 a tonne). Concentrate flows are all kept; tonnage below US$600 a tonne is written out, and China's
  import share is also given without the Peru to China flow.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports divided by the
  market's total imports. The EU is the 27 member states as one market; trade between them is left out. Markets importing
  under 10,000 t of a form are shown as such.
- Herfindahl index = sum of squared exporter shares by weight, times 10,000.
- Modelled: lead in US spent-battery exports of 2022 = 30.9 million batteries (yearbook table 9) times 8.34 kg (the 2019
  North American average cited by USGS), over US secondary output of 2022.
- Check against USGS: US imports of unwrought lead from Canada in BACI 2024 against the USGS 2021 to 2024 import share
  (within 8 points).

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if the page has an unfilled field, if a house-style word appears, or if a sentence that holds a
share and a mine word could read as a top miner's share other than China's 42% of 2024 and 2025.
