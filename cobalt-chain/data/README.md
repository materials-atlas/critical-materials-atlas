# Data tables of the cobalt study (13 December 2026)

Small derived tables only; no raw downloads, PDFs or company documents are kept here. Columns use `importer`, `origin`,
`destination`, `kg` (net mass in kilograms; Eurostat publishes units of 100 kg) and `eur` (statistical value in nominal
euros). `origin` is the declared origin of the good, not of its inputs; `importer` is the member state whose statistics
record the import, not necessarily the place of use. `EXTRA_EU` is Eurostat's total from (or to) outside the EU;
`OTHER` sums origins under 1% of a line's mass over the monthly window.

| File | What it holds | Source | Written by |
|---|---|---|---|
| `eu_imports_annual.csv` | EU-27 imports from outside the EU by CN8 line, year (2019 to 2025) and origin | Eurostat Comext DS-045409 (data of 13 November 2026), queried 13 December 2026 | `pull_cobalt_tables.py` |
| `eu_exports_annual.csv` | EU-27 exports to outside the EU by line, year and destination | as above | `pull_cobalt_tables.py` |
| `eu_imports_by_member_state.csv` | Imports from outside the EU by declaring member state, line, year and origin | as above | `pull_cobalt_tables.py` |
| `eu_imports_monthly.csv` | EU-27 imports by line, month (January 2019 to September 2026) and origin | as above | `pull_cobalt_tables.py` |
| `fi_imports_from_cd.csv` | Finland's imports of all goods from the DR Congo by year, and the part published under a product chapter | Comext, product `TOTAL` and chapters | `pull_cobalt_tables.py` |
| `all_products_from_cd_monthly.csv` | Imports of all goods from the DR Congo by month: EU-27, Finland, Belgium | Comext, product `TOTAL` | `pull_cobalt_tables.py` |
| `country_names.csv` | Eurostat's names of the partner codes used | Comext | `pull_cobalt_tables.py` |
| `prodcom.csv` | EU-27 sold production with Eurostat's flags and rounding bases, and the member states with a published or confidential value | Eurostat PRODCOM DS-059358 (update 20 October 2026) and DS-059367 | `pull_cobalt_tables.py` |
| `eurostat_stamps.json` | The `updated` stamps of the Eurostat responses used | Eurostat | `pull_cobalt_tables.py` |
| `plants.csv` | Register of cobalt plants in the EU and Nikkelverk (Norway): stage, status with date and class, capacity, output, feed, source keys (in `../europe_inputs.json`) | company reports, USGS, official inspection | compiled by hand, 13 December 2026 |
| `customs_lines.csv` | Each CN8 line's legal text in CN 2026, what it holds, and finer lines in the US, Chinese and Japanese schedules | Implementing Regulation (EU) 2025/1926; US HTS 2026; China's 2026 tariff; Japan's schedule; EBTI | compiled by hand, 13 December 2026 |

Lines: 2605 00 00, 2822 00 00, 8105 20 00, 8105 30 00, 8105 90 00, 2833 29 30, 2827 39 30, 7501 10 00, 7501 20 00, and
2841 90 40 (from January 2026). Rebuild, from the repository root:

    python cobalt-chain/fetch_cobalt_eu.py --cache <folder outside the repository>
    python cobalt-chain/pull_cobalt_tables.py --cache <same folder>
    python cobalt-chain/record_cobalt.py
