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

## Europe's own record (added 16 December 2026)

- `python tin-chain/fetch_comext_bulk_tin.py RAW_FOLDER 201901 202610` downloads Eurostat's monthly Comext bulk files
  (network, run by hand; RAW_FOLDER outside the repository) and keeps the tin rows;
  `python tin-chain/fetch_comext_bulk_tin.py --derive RAW_FOLDER` writes the EU tables in `data/`.
- `python tin-chain/fetch_tin_eu.py --cache RAW_FOLDER --derive --prodcom-only` writes `data/prodcom.json` from saved
  PRODCOM answers (the script can also download them).
- `europe_section.py` (offline, imported by `record_tin.py`) reads `data/` and computes:
  - apparent use of refined tin = PRODCOM output (24.43.13.30) + extra-EU imports - extra-EU exports (CN 8001 10 00);
    net import reliance = (imports - exports) / apparent use; from 2023 Eurostat prints output as a round figure, so
    2025 is also shown with output 5,000 t lower and higher;
  - origin shares = an origin's kg over the extra-EU total kg (value shares likewise); unit value = EUR over kg;
  - tin content of a line = line mass x a tin share range (scenarios with their source), one input at a time;
  - tin inside goods = mass of goods x tin share range (PV modules from IEA PVPS Table 3 laminate shares rescaled to
    framed mass; tinplate 0.5% to 2% from SCRREEN; solder lines counted only for origins whose unit value is at least
    half that of refined tin, at 60% to 95% tin, pastes also at 87.5% to 90.1% metal);
  - the 2024 episode = monthly imports from Indonesia and from all origins, July-November 2023 against March-April 2024;
  - three layers: world share (USGS, from the world section), EU import share (Comext), and counts of links in
    `data/sourcing_links.json` by stage.
- `python -m pytest tin-chain -q` runs the tests.
