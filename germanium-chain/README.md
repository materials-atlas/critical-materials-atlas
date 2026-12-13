# Germanium output by country is estimated, not reported; the EU and the United States import it from different places

The [research note](germanium-chain.html) starts from Europe's records: EU imports and exports of germanium metal by
origin, destination and member state, monthly through China's export controls; what each EU customs line that carries
germanium holds; EU sold production; and a register of European plants and projects. It then sets out the world
production estimates and their bases, the US records and the texts of the Chinese controls. The
[claim register](PRODUCTION.md) records each claim and its disposition.

Run `python germanium-chain/record_germanium.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS, British Geological Survey, European Commission and IEA figures and quotations, China's
  reported exports as given by USGS, the Chinese announcements (original text and translation), the US Census records
  for the germanium tariff lines (read 29 November 2026), the legal texts of the EU lines, parameters with their class
  and dated statements (read 13 December 2026), with source links;
- `data/eu_germanium_trade.json`, `data/eu_prodcom.json`, `data/plants.json` (see `data/README.md`);
- `article.html.in`: the page text;
- `out/germanium_trade.json`: world trade by value for the HS 811292 basket, written earlier by an extract that is not re-run.

It writes the page and `out/germanium_chain.json` (inputs, results and the chokepoint-map entry). Tests:
`python -m pytest germanium-chain -q`.

The two `fetch_*.py` scripts use the network and are run by hand, with a cache folder outside the repository:
`python germanium-chain/fetch_germanium_comext.py --cache DIR` and `python germanium-chain/fetch_germanium_prodcom.py --cache DIR`.

## Calculations

- China's share of output = China's figure divided by the sum of the country rows each source records (USGS 2019 and 2020; USGS Open-File Report 2022; BGS 2019 to 2024). USGS's 2023 share is China's 154 t over the 200 t world total the report assumes. BGS records three countries, so its share is higher by construction.
- BGS share for 2021-23 = China's three-year total divided by the three-year total of the recorded rows (the export-controls study's period).
- EU imports and exports = EU-27 trade with countries outside the EU, CN 8112 92 95 and CN 8112 99 40, net mass and statistical value; China's share = mass of China origin divided by all origins. January to September figures are sums of the monthly records.
- Member-state table = monthly records summed by importing member state and year; member states that never reach 0.3 t in a year are pooled.
- Value balance = exports minus imports on the two lines, euros. High-value mass = the same with every origin or destination record under EUR 500 a kilogram left out.
- Share of export value to the United States = exports to the United States on the two lines divided by all exports, euros.
- Germanium dioxide in CN 2825 60 00 (Modelled) = mass of the cells (importing member state, origin, year) at EUR 500 a kilogram or more; range at EUR 1,000 and EUR 200; germanium content at 69%, the USGS factor.
- PRODCOM: EU-27 totals as published (rounded by Eurostat); German figures compared, kilogram for kilogram, with those under the gallium code.
- US metal imports = the sum of HTS 8112.92.6000, 8112.92.6500 and 8112.99.1000, imports for consumption, by weight, with monthly country records valued under USD 500 a kilogram removed (this note's choice, listed record by record in the inputs).
- Reproduction check = the filtered US records summed over 2021-24 by country, divided by the four-year total, against the USGS import sources.
- Fall in China's reported exports = one minus January-September 2025 divided by January-September 2023 (USGS figures).
- Germanium's share of the basket = the germanium lines divided by all lines of 8112.92, by value and by weight, 2024.

The builder stops with a plain message if the new Comext download no longer equals the EU figures transcribed on
29 November, if origins no longer add to the published totals, if the USGS country rows no longer add to its totals,
if BGS records more than three countries, if the filtered Census records no longer reproduce the USGS import sources,
if the register gains an output figure the text does not report, or if any sentence that states a result in words no
longer matches the data.
