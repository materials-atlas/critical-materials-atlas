# Data tables of the platinum-group metals study

Read by `record_pgm.py`. Dates are when the file was made; all on 13 December 2026 unless stated.

| File | What it holds | Source | Made by |
| --- | --- | --- | --- |
| `eu_trade_by_origin.json` | EU-27 imports from and exports to countries outside the EU, by declared origin or destination, per year: net mass (kg), value (EUR) and, for the three metal lines, grams of metal. Lines 7110 11 00, 7110 21 00, 7110 31 00 (2015 to 2025), 7115 10 00, 3815 12 00, 8421 32 00 (from 2022), 7112 92 00 (2019 to 2025). | Eurostat Comext DS-045409, update of 13 November 2026 | `fetch_eu_records.py` |
| `eu_trade_by_member.json` | Each member state's trade with countries outside the EU under the same lines, 2019 to 2025, with its five largest partners by mass | same | `fetch_eu_records.py` |
| `palladium_monthly.csv` | month, origin, grams, eur: EU-27 imports of palladium by declared origin, January 2019 to September 2026 | same | `fetch_eu_records.py` |
| `palladium_russia_by_member.csv` | month, importer, grams, eur: member states' imports of palladium declared as of Russian origin | same | `fetch_eu_records.py` |
| `eu_end_of_life_vehicles.csv` | year, area, vehicles (end-of-life vehicles treated), catalysts_recycled_t (waste code 16 08 sent to recycling) | Eurostat env_waselvt and env_waselv, update of 30 November 2026 | `fetch_eu_records.py` |
| `eu_new_cars.csv` | year, area, powertrain, cars: new passenger cars by type of motor energy, EU-27 | Eurostat road_eqr_carpda, update of 2 December 2026 | `fetch_eu_records.py` |
| `eurostat_vintage.json` | update stamps of the Eurostat datasets read | Eurostat | `fetch_eu_records.py` |
| `prodcom.json` | EU and member-state sold production of refined platinum, palladium and rhodium, gauzes, converters, supported catalysts and secondary raw materials of PGMs, 2019 to 2025, with Eurostat's flags | Eurostat PRODCOM DS-059358 and DS-059367, as compiled in the atlas's Europe layer | copied from `europe-own/data/pgm-catalyst-chain.json` (read-only) |
| `prices_monthly.csv` | year, month, monthly average price of palladium, platinum and rhodium in US dollars per troy ounce, July 2017 to April 2026, with the USGS issue it was read from | USGS Mineral Industry Surveys, Platinum-Group Metals (Engelhard quotes, S&P Global Platts Metals Week) | transcribed from the monthly workbooks; a later issue overrides an earlier one |
| `jm_balance_history.csv` | metal, series, year, koz: primary supply by region, recycled supply, automotive and total demand, stock movement, and Europe's gross automotive demand, 2015 to 2026 (2026 is Johnson Matthey's forecast); only the 83 figures this page uses, not the full tables | Johnson Matthey, PGM supply and demand history, May 2026 (company estimates) | transcribed from the workbook; the rest of the tables stay with the holder |
| `refiners.csv` | register of refiners and recyclers: operator, plant, country, stage, feed, status, published measure, value, unit, year, exact statement, class, source, page | company reports and LPPM pages named in each row | transcribed |
| `usgs_refinery_capacity.csv` | annual capacity of South Africa's refineries and smelters (2022), kilograms, and the Russian entry (capacity not available) | USGS Minerals Yearbook 2022, South Africa and Russia, table 2 | transcribed |
| `supply_plan_inputs.csv` | base output of platinum and palladium by mine (thousand troy ounces), the plan rule and end year, the plan statement and its source | producers' production reports and reserve statements named in each row | transcribed; the Sibanye-Stillwater row is Modelled as stated in it |

No file here has both a reporter and a partner column; member-state files name the importing country as
`importer` and a single origin. Quantities in grams are of metal; net mass is of the whole article.
