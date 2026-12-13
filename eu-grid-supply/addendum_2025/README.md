# Addendum of 13 December 2026: the filed measure on 2025 data

The study was filed on 21 September 2026 (`../PREREGISTRATION.md`) with headline year 2024, and presented on
25 November 2026 (`grid-exposure.html`). This folder holds the data of a dated addendum that applies the filed
measure, unchanged, to 2025. The filed text, tables and pre-registered test are not changed: `../build_paper.py`
inserts the addendum as three marked blocks and stops if the page without them is not byte for byte the
rendering of 25 November 2026.

## Files

| File | What it holds | Made by |
|---|---|---|
| `eurostat_api.json` | Annual Eurostat figures. Sold production for 2025 (DS-059367, update of 27 November 2026) and 2024 (DS-059358, update of 20 October 2026) on every filed Prodcom code, EU27 and member states, with flags and rounding bases; the response for the filed inverter code, which DS-059367 does not carry; the 2025 value on code 27115032 (not a filed code, not used in any share). Trade 2024 and 2025 (DS-045409, update of 13 November 2026) on every filed CN8 line and on CN 8504 90 13: EU27 imports and exports, and imports by declaring member state, from outside the EU, from China and from the United Kingdom (GB, XI). | `../fetch_addendum_2025.py` (network), 13 December 2026 |
| `comext_monthly_sums.json` | Sums for 2024 and 2025 from the monthly Comext files of the filed run (`export-controls/eu_data`, downloaded 21 September 2026), with the filters of `../analysis.py`: value, net mass, and imports by declaring member state. | `../pull_addendum_trade.py` |
| `results.json` | Every figure the addendum prints, and the inputs behind it. | `../build_paper.py` |

## Calculations, one line each

- 2025 supply share: the loop body of `analysis.py`, unchanged: sold production on the filed codes (DS-059367) plus
  extra-EU imports minus extra-EU exports (monthly files, United Kingdom excluded), imports from China over that total.
  The same code run on 2024 must give the filed 2024 rows exactly, or the builder stops.
- Missing production code (inverters, 27904155): the filed rule, an upper bound with the code at zero. Supply is then
  negative, so no share is formed. Code 27115032 is not substituted.
- Second extraction: the same formula on the annual dataset DS-045409.
- Sensitivity (Modelled): `exposure.sensitivity()` as used in the paper, on the 2025 rows.
- Size bands and steel widths: the same formula on each production code and its customs lines; range from Eurostat's
  rounding base as in `exposure.py`.
- Imports above 10 MVA by member state, cores (CN 8504 90 13), customs unit counts: read from DS-045409, no share of
  supply formed.

## Not found

- EU imports of grain-oriented steel by grade: Comext publishes eight-digit lines only.
- The 2026 safeguard regulation on EUR-Lex refused automated requests on 13 December 2026 (an empty response with
  status 202), so its tables were not re-read for the addendum.
