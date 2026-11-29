# Chile and China recover three-fifths of primary rhenium; trade in it is recorded only in part

The [research note](rhenium-chain.html) keeps primary rhenium, secondary (recycled) rhenium and trade apart. It sets
out where primary rhenium is recovered and how USGS revised its 2024 estimate, the two recovery routes (molybdenum
roasters and copper smelters), the industry estimates of secondary output, what the customs codes hold, importers'
records under the HS 2022 rhenium codes, US records by ten-digit line, and use. The [claim register](PRODUCTION.md)
records the audit of the previous page.

Run `python rhenium-chain/record_rhenium.py` from the repository root. It needs no network access. It reads:

- `evidence_inputs.json`: USGS tables and quotations, company statements, US Census records by ten-digit line
  (2021 to 2025, with the 2025 monthly records from Chile for one line), and the 2024 UN Comtrade records of every
  country that reported imports under HS 811241 or 811249, all transcribed and checked on 29 November 2026, with
  source links;
- `article.html.in`: the page text;
- `out/rhenium_trade.json`: trade by value for the HS 2017 basket 811299, written earlier by the shared BACI
  extractor (not re-run).

It writes the page and `out/rhenium_chain.json` (inputs, results and the chokepoint-map entry). No BACI extractor is
used: the atlas's BACI extract is in HS 2017, where rhenium sits inside two baskets.

## Calculations

- Primary shares divide each country's USGS figure by the published USGS world total, kilograms of rhenium content, 2024 (and the 2025 estimate).
- The revision compares the 2024 figures of the 2025 edition (first estimate) with those of the 2026 edition.
- Smelter-route share = Poland plus Kazakhstan over the 2024 world total (the two countries USGS's fact sheet names for sediment-hosted copper deposits).
- Secondary over primary = the industry estimate of secondary output cited by USGS (20,000 to 25,000 kg in 2025; 25,000 kg in 2024) over USGS primary output of the same year.
- Molymet's sales of 123 thousand pounds are converted at 0.45359 kg per pound; the basis (content or product weight) is not stated in the report.
- Importers' records: all rows of each reporting country's 2024 imports by partner under 811241 and 811249 together, kilograms (net weight) and US dollars, summed by partner (supplier) and by reporter (importer).
- A market's share from the leading supplier = that supplier's kilograms over the market's recorded imports. The EU is the member states that reported, as one market; imports from other member states are left out.
- US lines: each supplier's kilograms over the line's total, imports for consumption.
- Chile's declared exports to the United States = Chile's reported exports under 811241 plus 811249 with partner United States; compared with US imports from Chile under 8112.41.5000 plus 8112.49.0000.

The builder stops if country rows do not add to the world totals, or if any sentence that states a result in words
no longer matches the data.
