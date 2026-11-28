# China mines most vanadium and uses most of it at home; each importer's supply runs through different countries

The [research note](vanadium-chain.html) sets out where vanadium is produced, in what form it is traded, where six
importing markets buy it, and what public sources say about its uses. The [claim register](PRODUCTION.md) records the
audit of the previous page.

Run `python vanadium-chain/record_vanadium.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS tables and quotations, industry-association, company and EU figures, as transcribed and checked on 28 November 2026, with source links;
- `article.html.in`: the page text;
- `out/vanadium_exposure.json`: trade by weight, each market's suppliers and selected countries' routes, written by `extract_exposure.py` from the local BACI extract (run `python vanadium-chain/extract_exposure.py`; it reads BACI only through `baci.py`);
- `out/vanadium_trade.json`: trade by value, written by `extract_baci.py` and not re-run.

It writes the page and `out/vanadium_chain.json` (inputs, results and the chokepoint-map entry).

## Calculations

- Production shares divide each country's figure by the published USGS world total for that year: the 2026 summary for 2024 and 2025, the 2023 yearbook for 2019 and 2023.
- China's 2025 share is also given against the sum of the country rows, which exceeds the rounded world total.
- Trade shares are by customs net weight from BACI for 2024. Ferrovanadium is HS 720292; vanadium oxides and hydroxides are HS 282530.
- Value shares and USD per tonne divide BACI values (thousand US dollars, times 1,000) by the same totals or tonnes.
- A market's share from a supplier = that supplier's tonnage in the market's imports divided by the market's total imports. The EU is the 27 member states as one market; trade between them is left out.
- With the EU as one exporter: exports of EU members to non-members count as EU exports; trade between members is left out.
- Modelled: China's exports in contained vanadium = ferrovanadium tonnes times 45% and 80%, plus oxide tonnes times 56%, divided by China's 2024 USGS output.
- Czechia's oxide imports from Russia and its ferrovanadium exports are read by year from the extract.

The builder stops if the 2024 or yearbook country rows do not add to the world totals within 1%, or if any sentence
that states a result in words no longer matches the data.
