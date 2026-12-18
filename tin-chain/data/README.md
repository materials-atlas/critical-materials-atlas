# Data of the tin study

Written by scripts in the study folder from downloads kept outside the repository. Eurostat data are reused under the
Commission's reuse policy (CC BY 4.0). Masses in kg, values in EUR. EU-27 of 2020; the United Kingdom is counted outside
the EU for 2019 and January 2020.

| File | Content | Source, date | Script |
|---|---|---|---|
| eu_annual.csv | EU-27 imports and exports from and to outside the EU, by CN8 line, period and partner (small partners folded into "Other origins") | Comext bulk files, update of 16 Dec 2026, Jan 2019 to Oct 2026 | fetch_comext_bulk_tin.py --derive |
| eu_monthly.csv | EU-27 monthly imports of the tin lines by origin | same | same |
| eu_members_annual.csv | member states' imports from outside the EU of the tin lines, by origin | same | same |
| eu_members_exports.csv | member states' exports to outside the EU of the tin lines, by destination | same | same |
| eu_intra_trade.csv | arrivals between member states of the tin lines (1 t or more) | same | same |
| eu_procedure.csv | member states' imports of the tin lines by statistical procedure (1 normal, 2 inward processing, 3 outward processing, 9 not recorded) | same | same |
| eu_members_monthly.csv | member states' monthly imports of CN 8001 10 00 from selected origins, from January 2023 | same | same |
| eu_supplementary_units.csv | supplementary quantities of the lines that carry one | same | same |
| comext_meta.json | months covered, rules, line list | same | same |
| prodcom.json | PRODCOM sold production of the tin products, every reporting country, with Eurostat's flags | DS-059358, DS-059367, update of 15 Dec 2026 | fetch_tin_eu.py --derive --prodcom-only |
| europe_inputs.json | figures and quotations transcribed from SCRREEN, RMIS, company reports, the tinplate regulation, Regulation 2017/821, tariff schedules, IEA PVPS, with sources | read 16 Dec 2026 | typed |
| sourcing_links.json | documented sourcing links (schema of the silicon study) | read 16 Dec 2026 | typed |
