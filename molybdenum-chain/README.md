# China mines the most molybdenum and imports the most concentrate; traded ferromolybdenum comes from elsewhere

The [research note](molybdenum-chain.html) keeps four stages apart (mine output, roasted concentrate, ferromolybdenum,
chemicals and metal), sets out where each is shipped from and where six importing markets buy, and reports what
public sources say about by-product supply, China's output, the February 2025 export control and use. The
[claim register](PRODUCTION.md) records the audit of the previous page.

Run `python molybdenum-chain/extract_trade.py`, then `python molybdenum-chain/record_molybdenum.py`, from the
repository root. Neither needs network access. The builder reads:

- `evidence_inputs.json`: USGS tables and quotations, industry association and company figures, the export-control text, as transcribed and checked on 29 November 2026, with source links;
- `article.html.in`: the page text;
- `out/molybdenum_tonnage.json`: trade by weight, each market's suppliers and named countries' exports and imports, written by `extract_trade.py` from the local BACI extract through `baci.py`;
- `out/molybdenum_trade.json`: trade by value, written by `extract_baci.py` (not re-run);
- `../steel-alloys-chain/out/steel_chain.json`, read only: the published ferromolybdenum figures, which this page repeats.

It writes the page and `out/molybdenum_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Mine shares divide each country's figure by the published USGS world total, tonnes of molybdenum content, 2024 (and the 2025 estimate).
- By-product-only share = world total minus China minus the United States, over the world total (USGS states that all other countries produce only as a copper by-product).
- Modelled by-product range = by-product-only countries plus 70% of US output (the 2019 US split), plus between none and half of China's output, over the world total. The lower end is also given on the industry association's world total.
- Industry association figures are read from the bar heights of its two 2025 charts (million lb, converted at 453.59 tonnes per million lb); China's share = China's bar over the sum of the regional bars.
- The consultancy figures quoted by CMOC: China over world, as printed (thousand tonnes).
- Trade shares are by customs net weight from BACI for 2024, with 2019 for China's concentrate imports. Products: 261390 unroasted concentrate, 261310 roasted concentrate, 720270 ferromolybdenum, 282570 oxides and hydroxides, 284170 molybdates, 810210 powder, 810294 unwrought metal, 810297 waste and scrap.
- A market's share from the leading world exporter = that exporter's tonnage in the market's imports over the market's total imports. The EU is the 27 member states as one market; trade between them is left out.
- Australia's concentrate exports in content = its 2024 exports of 261390 times the content of US imports of that code in 2023 (14,800 of 30,100 tonnes), over its USGS mine output.
- Ferromolybdenum in contained molybdenum is taken from the steel alloying metals study, unchanged.

The builder stops if country rows do not add to the world totals, if its ferromolybdenum figures differ from the
steel study's, or if any sentence that states a result in words no longer matches the data.
