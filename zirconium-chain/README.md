# Zircon comes mainly from Australia and South Africa; zirconium metal articles come mainly from France and the United States

The [research note](zirconium-chain.html) sets out where zirconium mineral concentrates, zirconium chemicals and
zirconium metal are produced and traded, and where six importing markets buy them. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run from the repository root. The builder needs no network access.

- `python zirconium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/zirconium_exposure.json` (trade by weight and by value, world exporters and importers, each market's suppliers,
  unit values by exporter, the largest flows, and the share of tonnes and value in flows priced below USD 5,000 a tonne),
  for 2019, 2021, 2023 and 2024.
- `python zirconium-chain/record_zirconium.py` reads:
  - `evidence_inputs.json`: USGS tables and quotations, European Commission shares, an IAEA quotation, US Census
    annual sums, prices and customs headings, as transcribed and checked on 29 November 2026, with source links;
  - `article.html.in`: the page text;
  - `out/zirconium_exposure.json`: trade by weight and value;
  - `out/zirconium_trade.json`: trade by value, written earlier by `extract_baci.py` and not rewritten.

  It writes the page and `out/zirconium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Concentrate output shares divide each country's USGS figure (gross weight) by the published, rounded world total.
- Changes in 2025: world total 2025 over 2024, and sum of country rows 2025 over 2024, both from the 2026 edition.
- Trade shares are from BACI (HS 2017): concentrates 261510; zirconium dioxide and germanium oxides 282560; unwrought
  zirconium and powders 810920; other zirconium articles 810990. Value for concentrates and the two metal codes, net
  weight for concentrates and 282560.
- A market's share from the leading world exporter = that exporter's imports into the market divided by the market's
  total imports, on the same basis. The EU is the 27 member states as one market; trade between them is left out.
- Exports over output = BACI 2024 exporter tonnes under 261510 divided by the USGS 2024 output estimate.
- Unit value = exporter's value divided by its tonnes, flows without weight left out.
- Low-price screen: tonnes and value in flows priced below USD 5,000 a tonne, divided by the code's totals.
- Price ratios: sponge (USD/kg times 1,000) over zircon (USD/t), and hafnium over sponge, 2025, USGS prices.
- US shares (HS 2022 lines 8109.21 and 8109.91): one country's annual tonnes over the all-country total, from monthly
  Census records summed by year.

The builder stops if country rows do not add to the world totals, or if any sentence that states a result in words
no longer matches the data.
