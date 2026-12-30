# Data tables of the cement study

| File | What it holds | Source and date | Made by |
|---|---|---|---|
| `eu_trade_annual.csv` | EU-27 trade with each country outside the EU by year (2019-2025), CN8 line and flow: `year, code, flow, country, kg, eur` | Eurostat Comext DS-045409, update of 16 December 2026 | `pull_cement_eu.py` |
| `eu_totals_annual.csv` | Eurostat's own totals for the same lines: outside the EU and between member states | same | `pull_cement_eu.py` |
| `eu_monthly.csv` | EU-27 imports from outside the EU by month (January 2019 to October 2026), for clinker, grey and white cement and granulated slag: `month, code, origin, kg, eur` | same | `pull_cement_eu.py` |
| `eu_members_annual.csv` | each member state's trade by line, flow and country, partners inside the EU included: `year, member, code, flow, country, kg, eur` | same | `pull_cement_eu.py` |
| `eurostat_meta.json` | update date and months covered | same | `pull_cement_eu.py` |
| `prodcom.csv` | EU-27 sold production of clinker, cements, concrete goods, mortars, limestone and gypsum, 2019-2025, and clinker total production by country (2021, 2024); flags as Eurostat prints them (`:E` estimate, `:R` rounded, `:C` confidential) | Eurostat PRODCOM datasets DS-059358, DS-059359, DS-059367, DS-059368, read 28 December 2026 | assembled from the Eurostat answers |
| `ets_installations.csv` | the 259 installations of the EU-27 under main activity 29 (production of cement clinker) or 6 (the older code mixing clinker and lime): verified emissions 2019-2025 in tonnes of CO2-equivalent, free allocation of 2025, account closure, flags for the old code and for names that suggest a lime works; `ve_2025_best` completes 2025 from the October compliance file where the April file is blank | European Commission, Union Registry: verified emissions for 2025 (listed 9 April 2026), compliance file (listed 5 October 2026), list of operators (April 2024) | assembled from the Commission's files |
| `ets_meta.json` | release dates, selection rule, totals, the records that stopped or closed, flags | same | assembled |
| `plants_documents.json` | EU plants with a status from a company document, dated events (closures, cuts, sales, new kilns), decarbonisation projects with their funding and status (the Commission's Innovation Fund fact sheets and company statements), capacity and output as each group publishes them, and the cement association's figures | company annual reports 2025 and releases; European Commission Innovation Fund pages (updated 19 October and 26 November 2026); Cement Europe | assembled; every record carries its source, locator, quotation and class |
| `ownership.json` | owners of the plants in the exporting countries, stated exports, one control verdict per origin, the origin rule | the owners' and companies' own filings and reports; Union Customs Code; Delegated Regulation (EU) 2015/2446; CBAM texts | assembled |
| `sourcing_links.json` | documented links (seller, buyer or owner) in the schema of `silicon-chip/data/sourcing_links.json` | as cited in each record | assembled |
| `carbon_rules.json` | CBAM scope, phase-in, de minimis, default values by origin, benchmarks; EU ETS benchmarks and carbon leakage list; certificate and auction prices; the bans on Russian and Belarusian cement; trade defence; harmonised standards | EU legal texts read through the Publications Office; Commission pages and reports | assembled |
| `customs_lines.json` | Combined Nomenclature 2026 legal texts of the lines used | Implementing Regulation (EU) 2025/1926 | assembled |
| `references.json` | practice parameters (clinker ratio, fuels, emissions), checks of the earlier page's claims, supplementary materials (slag, fly ash, gypsum, calcined clay), the EU reference sources (CRM 2023 study, SCRREEN factsheets) and the factors for cement inside goods | IEA, GCCA, Cement Europe, EUROSLAG, ECOBA, IPCC, Global Carbon Budget, environmental product declarations, European Commission | assembled |
| `documents.json` | every document cited by a record, with title, publisher, date, address, class and the date it was read | | assembled |

Masses are kilograms in the Eurostat tables; the builder converts them to tonnes. No raw download, PDF or company
document is kept in the repository.
