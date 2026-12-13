# Grid transformer evidence

Release dated 13 December 2026 (first released 24 November 2026). The linked research products are the
[transformer procurement working paper](grid-chain.html) and the
[EU supplier-exposure paper](../grid-exposure.html). The [claim register](PRODUCTION.md) records every claim and its
disposition; the [methods annex](NOTES.md) explains the calculations and limits.

## Rebuild and view

Run from the repository root. The build is offline and reads only files inside `grid-chain/`.

```text
python grid-chain/record_grid.py
python -m pytest grid-chain -q
```

`record_grid.py` reads `market_inputs.json` and `firm_inputs.json` (arithmetic in `market.py`), `evidence_inputs.json`
and the tables in `data/` (arithmetic and checks in `evidence.py`), `out/goes.json`, `out/transformer_replication.json`
and `out/grid_trade.json`, and writes `out/grid_chain.json` and `grid-chain.html`. Each check stops the build with a
plain message when a sentence on the page would no longer match the numbers.

## Refresh the inputs (not part of the build)

```text
python grid-chain/fetch_grid_records.py --raw <folder outside the repository>   # Eurostat Comext and PRODCOM
python grid-chain/pull_filed_inputs.py                                         # filed results from other folders
python grid-chain/pull_records.py --from <private research folder>             # registers of saved documents
```

`build_goes.py` and `replicate_transformers.py` repeat the raw BACI checks (see NOTES.md); they need the BACI archives.

## Calculations, one line each

- Shares of import value: origin's customs value over the extra-EU total of the same CN lines and year.
- Value per kg and tonnes per declared item: customs value or net mass over the line's supplementary quantity.
- Net imports: extra-EU imports minus extra-EU exports of the same lines.
- PRODCOM value per unit: sold-production value over units sold, published member states only.
- US items above 100,000 kVA: sum of country rows of HTS 8504.23.00.80, checked against the published total.
- Exposure 2025: gross imports from China over (EU sold production + extra-EU imports - extra-EU exports), UK left out.
- Quarterly imports: sums of the monthly Comext figures.
- Quota drawn: initial volume minus the published balance.
- Backlog in years of revenue: period-end backlog over the same period's revenue, same basis only.
- Steel inside imported transformers (Modelled): import value / (USD price per MVA / ECB rate) x kg of steel per MVA.
