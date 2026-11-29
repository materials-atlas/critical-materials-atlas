# China smelted 49% of tin in 2023, much of it from Myanmar ore that world trade data leave out

The [research note](tin-chain.html) sets out where tin is mined and smelted, where China's ore comes from and how
Myanmar's output is estimated, how the Wa State suspension and Indonesia's export rules are documented, how refined tin
is traded, and where six importing markets buy it. The [claim register](PRODUCTION.md) records the audit of the previous
page.

Run from the repository root. The builder needs no network access.

- `python tin-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/tin_exposure.json` (trade by weight, world exporters and importers, each market's suppliers, the leading
  exporters' destinations) for 2018, 2023 and 2024, and a 2015 to 2024 series of world tonnage, China's import share,
  Indonesia's export share and the tonnage BACI records from Myanmar to China.
- `python tin-chain/record_tin.py` reads:
  - `evidence_inputs.json`: USGS tables, UN Comtrade figures reported by China and Myanmar, figures and quotations of the
    International Tin Association (an industry association), the Indonesian Ministry of Finance list of goods restricted
    for export and the European Commission page on the conflict minerals regulation, as transcribed and checked on
    29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/tin_exposure.json`: trade by weight;
  - `out/tin_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/tin_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide each country's figure by the published USGS world total, in tonnes of tin. The 2024 first
  estimates (2025 edition) may differ from their rounded world total by up to 2%.
- History shares divide each country by the world total of the latest USGS edition read that covers the year (2003,
  2012 and 2023 yearbooks, 2026 summary).
- Top five: the five largest rows of the year's table over the world total.
- Smelter shares divide the USGS 2023 table 10 rows by its grand total (primary and secondary together).
- China's smelter output over its mine output = 2023 table 10 China (primary) over table 9 China.
- ITA China refined share = the ITA's mainland China output over its world refined output, 2024.
- Myanmar's share of China's ore imports = China's reported imports of 2609 from Myanmar over China's reported imports
  from the world, gross weight (UN Comtrade). 2016 is left out of the page table: China reported no net weight.
- USGS over China's tonnage = USGS Myanmar output (tonnes of tin) over China's reported gross tonnage from Myanmar. A
  division of two published numbers, not a grade.
- Trade shares are by customs weight from BACI (concentrate by gross weight). Concentrate is 260900; unwrought tin, not
  alloyed, 800110; unwrought tin alloys 800120.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports over the market's
  total imports. The EU is the 27 member states as one market; trade between them is left out. Markets importing under
  2,000 t of a form are shown as such.
- DR Congo and Rwanda share = their 2024 USGS rows over the world total.

## Note on the trade data

BACI's figure for concentrate from Myanmar to China equals Myanmar's own export report (for example 71 t in 2024),
while China reported 76,459 t; the builder stops if that stops being true, because the page says so.

The builder stops if country rows do not add to the world totals, if any sentence that states a result in words no
longer matches the data, if the page has an unfilled field, if a sentence would read as a mine share for a country
other than China's 24% of 2024, or if the page uses a word the house style excludes.
