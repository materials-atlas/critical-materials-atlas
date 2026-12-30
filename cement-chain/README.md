# Cement and concrete: methods and rebuild

The study asks where the European Union depends on supply from outside for its cement, and what has changed since
the carbon border adjustment mechanism began its definitive period on 1 January 2026. Page: `cement-chain.html`
(address `cement-chain/cement-chain`).

## Rebuild

From the repository root, offline:

    python cement-chain/record_cement.py
    python -m pytest cement-chain -q

`record_cement.py` reads `evidence_inputs.json`, the tables in `data/`, `article.html.in` and the frozen world
extract `out/cement_trade.json`; it writes `out/cement_chain.json` and `cement-chain.html`. It stops with a plain
message when a sentence of the page would no longer match the numbers.

The Eurostat tables are refreshed by hand, with the network, in two steps (raw answers kept outside the repository):

    python cement-chain/fetch_cement_eu.py --cache RAW_FOLDER --last 2026-10
    python cement-chain/pull_cement_eu.py RAW_FOLDER

The other data files were assembled from documents kept outside the repository; `data/README.md` describes each.

## Files

| File | What it is |
|---|---|
| `record_cement.py` | builder: calculations, checks, tables, chart, page, out JSON |
| `article.html.in` | page text as a template |
| `evidence_inputs.json` | figures and quotations transcribed from documents, the factors of the Modelled estimates, the earlier page's claims |
| `data/` | derived tables and document records (see `data/README.md`) |
| `fetch_cement_eu.py`, `pull_cement_eu.py` | Eurostat download and derivation, run by hand |
| `test_record_cement.py` | tests |
| `PRODUCTION.md` | claim register |
| `out/cement_chain.json` | evidence and calculations, with the `chokepoint` block and `three_layers` |
| `out/cement_trade.json` | frozen world trade by value (CEPII BACI), unchanged |
| `library.md`, `library.html` | the earlier source library, kept as a dated record |

## Calculations, one line each

- Imports and exports of a product: Eurostat's own total for trade with countries outside the EU (EXT_EU27_2020),
  summed over the product's eight-digit lines (`GROUPS` in the builder).
- Share of imports: an origin's declared mass over the sum of the origins listed for that product and year (equal to
  Eurostat's total within 0.2%, a check).
- Value per tonne: customs value over net mass; a signal of grade, form and freight, not a price.
- Net clinker imports: imports less exports of 2523 10 00 with countries outside the EU.
- January to October: the monthly record summed over the ten months of each year.
- Cement output: PRODCOM sold production of Portland cement (23511210) plus other hydraulic cements (23511290).
- Register counts: records of the Union Registry under main activity 29 (production of cement clinker) or 6 (the
  older code that mixes clinker and lime); a record is emitting in a year when its verified emissions are above zero;
  2025 is completed, for the 15 installations the April 2026 file left blank, by the cumulative total of the October
  2026 compliance file less the yearly values of 2021 to 2024.
- Emissions per tonne of cement: verified emissions over cement sold; two scopes, a division only.
- CBAM charge (Modelled): (default value x (1 + mark-up) - CBAM factor x CBAM benchmark) x certificate price; default
  value of the origin, or of "other countries and territories" where the origin has none; mark-up 10% and factor
  97.5% in 2026 (30% and 51.5% for the 2030 line); benchmark 0.666; price of the third quarter of 2026. Assumes the
  adjustment of Implementing Regulation (EU) 2025/2620 is the product of the three variables it lists.
- Cement inside goods (Modelled): mass of goods traded x tonnes of cement per tonne of goods, on low, central and high
  factors from `evidence_inputs.json` (`factors`), one at a time.
- Clinker inside imported cement (Modelled): cements other than clinker imported x 0.71, 0.77 or 0.95.
- Three layers: world shares from USGS MCS 2026; EU import shares from Eurostat; links counted from
  `data/sourcing_links.json` by stage.

## Checks that stop the build

Origins add to Eurostat's totals; the EU a net exporter of clinker in 2019 and a net importer in 2025; Türkiye,
Algeria and Egypt the first three clinker origins and Türkiye, Ukraine and Tunisia the first three grey cement
origins in 2025; China first in slag in 2025 with no more than 10 tonnes in 2019; slag imports at least five times
those of 2019; the monthly record ending in October 2026; clinker of January-October 2026 at least a quarter below
2025; December 2025 the largest month and January 2026 the smallest since 2021; no Belarusian cement after June
2022 and no more than a tonne of Russian cement after July 2022; Belarus at 15% or more of grey cement in 2019;
emissions falling faster than cement output; 259 register records, 15 of which stopped; China's world share
between 40% and 50%; the Modelled charge on Turkish clinker above its customs value; Turkish grey cement up and
Ukrainian down in January-October 2026; free allocation of 2025 above verified emissions of 2025; every verdict,
link and quotation sourced; every figure that the text takes from a document (slag and fly ash statistics,
benchmarks, mark-ups, wind-down dates, group capacities, reference-source values, practice parameters) equal to its
record; no unfilled name, no percentage without its denominator, no table of percentages without a caption that
says what they are a share of, no em-dash in running text.
