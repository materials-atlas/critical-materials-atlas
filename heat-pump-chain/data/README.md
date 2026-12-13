# Data behind the heat-pump page

Tables read by `record_heat_pump.py`. Written 13 December 2026.

| File | What | Source | Written by |
|---|---|---|---|
| `eu_trade_annual.csv` | EU-27 extra-EU imports and exports by CN8 line and year (2019–2025), and January–September sums for 2025 and 2026: net mass (kg), value (euros), supplementary units, and the China part of each | Eurostat Comext DS-045409, release of 13 November 2026 | `pull_heat_pump_data.py` |
| `eu_imports_by_origin.csv` | EU-27 extra-EU imports by declared origin, 2023–2025, for 8418 61 00, 8415 81 00 and 8414 30 81; origins under 0.1% of value are summed in `OTHER`; `TOTAL` is all extra-EU origins | Comext DS-045409 | `pull_heat_pump_data.py` |
| `member_imports.csv` | Imports from outside the EU by importing member state, 2022–2025 (and January–September 2026), with the China part and the leading named origin | Comext DS-045409 | `pull_heat_pump_data.py` |
| `monthly_imports.csv` | Monthly imports from outside the EU, January 2021 to September 2026, for the EU-27 and ten member states (heat pumps, reversible machines, hermetic compressors) and for the EU-27 only (split systems, other compressor lines) | Comext DS-045409 | `pull_heat_pump_data.py` |
| `prodcom.csv` | Sold production by country with Eurostat's flags (C confidential, E estimate, R rounded with its base, U withheld) for 28.25.13.80, 28.25.12.20, 28.25.12.50, 28.13.23.00 (to 2024) and the 2025 codes | Eurostat PRODCOM DS-059358 and DS-059367, as kept in the site's shared layer | `pull_heat_pump_data.py` |
| `plants.csv` | Plant register: operator, place, product, status with dates, capacity and output in separate columns, class, exact words and the source address of each row. Sites that the EHPA map lists by name and town only are not included | Company statements, Eurofound restructuring records, government pages, the JRC report and trade press (marked) | transcribed 13 December 2026 |
| `unit_sizes.csv` | Units and thermal capacity of heat pumps commissioned in the Netherlands (CBS table 85523NED, 2019–2025) and sales by power class in Austria (Marktentwicklung 2024, Tables 48–49), with the JRC's assumed sizes for comparison | CBS; Austrian ministry report | transcribed 13 December 2026 |

Units: `kg` is net mass in kilograms (Eurostat publishes 100 kg); `eur` nominal euros; `units` the line's supplementary unit (number of items for 8414 30; the heat-pump and air-conditioning lines have none, shown as 0). An `importer` is a member state importing from outside the EU; an `origin` is the declared origin of the good, not of its inputs. No table has both an importer and a partner column.

To refresh the customs and production tables (network; the raw responses are kept outside the repository):

    python heat-pump-chain/pull_heat_pump_data.py --raw DIR
