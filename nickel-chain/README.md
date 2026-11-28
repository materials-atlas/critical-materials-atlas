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
