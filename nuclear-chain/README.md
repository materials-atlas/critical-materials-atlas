# Nuclear fuel supply study

Evidence release dated 24 November 2026. The [article](nuclear-chain.html)
contains the findings and figures in its initial HTML. Its customs table can
also explore older years when the trade data load.

## Reproduce the study

From the repository root:

```text
python nuclear-chain/record_nuclear.py
python -m http.server 8765
```

Open [the local article](http://localhost:8765/nuclear-chain/nuclear-chain.html).
The builder reads [the source and scenario inputs](evidence_inputs.json),
the [article template](article.html.in) and the checked-in
[customs data](out/nuclear_trade.json). It writes the [article](nuclear-chain.html)
and [evidence and results JSON](out/nuclear_chain.json). The main Atlas copy
can regenerate the original trade extract from BACI with
`python build_chain_trade.py`.

The [methods annex](NOTES.md) describes the calculation and its limits. The
[claim register](PRODUCTION.md) records the original narrative, source
reconciliation and publication status.

## Scenario addendum reproduction

Added 24 November 2026. The addendum records the stock draws and closing
balances for the published cases. Its capacity screen compares the immediate
joint replacement requirement with two operators' reported annual capacity.
Use these commands from the repository root.

```text
python nuclear-chain/test_record_nuclear.py
python nuclear-chain/record_nuclear.py
```

The first command verifies the inventory balance, the early-gap decision
rule and the arithmetic of the 2025 capacity screen. The second generates
the article and the `scenario_addendum` section of the evidence JSON.

## Enriched uranium in EU customs records

Added 12 December 2026. `python nuclear-chain/fetch_comext_enriched.py` downloads annual EU imports
under CN 2844 20 35 from Eurostat Comext (dataset DS-045409, no key) and writes
`comext_enriched_uranium.json`. The builder never calls it. `record_nuclear.py` reads that file and
stops if the declared origins do not add exactly to the extra-EU total, if the importing member
states do not add to it within rounding, or if a sentence about the table no longer holds. Origins
and member states under one tonne in every year are pooled. The coverage notes of the BACI table
are read from `trade_boundaries` in `evidence_inputs.json`.

## Review of the follow-up, 25 November 2026

Scenario arithmetic re-done (stock draws, replacement rates; 6.019 million SWU = 24.4% of the 24.7 million SWU that ESA
Table 8 lists for Urenco 17,200 and Orano 7,500 tSW - the sum is ours). Sources checked: ESA 2025 Table 4 (ConverDyn
2,825 / 2,898 tU), section 1.5; Orano Annual Activity Report 2025 p.39 (first production 2028, full commissioning 2030).
Fix: the NEA Figures 5.2-5.3 link pointed to PDF page 45 (Figure 5.1); now #page=46. Model tests pass (5).

## Rebuild of 13 December 2026

From the repository root:

```text
python nuclear-chain/record_nuclear.py
python -m pytest nuclear-chain -q
```

The builder reads only files in this folder: `evidence_inputs.json` (sources, Supply Agency quotations, atomic
weights, the separative-work inputs), `comext_enriched_uranium.json` (the table of 12 December 2026),
`out/nuclear_trade.json` (BACI appendix) and the four files in [`data/`](data/README.md). It writes
`nuclear-chain.html` and `out/nuclear_chain.json`. It stops with a plain message when a sentence on the page no
longer matches the data (shares, rankings, the Netherlands' entry, the member states receiving Russian fuel, the
January to September 2026 comparison, the benchmark of the separative-work function, inventory sums).

`fetch_comext_fuel_cycle.py` (network, run by hand, no key) refreshes `data/comext_fuel_cycle.json` from Eurostat.
The Supply Agency series, the plant register and the dated measures are transcriptions; their sources and pages
are in each file.

Calculations, one line each:

- Russian share at each stage: Russian quantity divided by the year's total in the Agency's table.
- Uranium share of a declaration: declared kilograms of uranium divided by declared net mass; hexafluoride if
  within 0.004 of 238.02891 / (238.02891 + 6 x 18.998403) = 0.676, oxide concentrate if 0.80 or more.
- Shares of enriched uranium by fissile content: grams of fissile isotopes by origin divided by the extra-EU total.
- The Netherlands' entry: grams per kg and euros per gram, against the same ratios for all extra-EU imports.
- Years of stock: inventory (tU natural equivalent) divided by the average gross requirement, or by the uranium
  feed behind 2025 enrichment deliveries.
- Modelled separative work: fissile kg / assay = kg U of product; times V(xp) + (F/P - 1) V(xt) - (F/P) V(xf),
  with V(x) = (2x - 1) ln(x / (1 - x)), F/P = (xp - xt) / (xf - xt), xf = 0.711%; central xp 4.05%, xt 0.20%;
  each range moves one input (xp 3.59% to 4.726%, xt 0.16% to 0.25%). Fuel-element cells above 100 g fissile per
  kg are left out and listed.

The scenario arithmetic of 24 November 2026 still runs and is tested; its section on the page is dated and marked
as superseded.
