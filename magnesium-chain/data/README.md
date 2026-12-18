# Data behind the European sections of the magnesium note

Derived tables and transcriptions, written on 16 December 2026. The Eurostat responses they come from are kept outside
the repository (`fetch_magnesium_comext.py` downloads them; `pull_magnesium_tables.py` writes the tables below). Columns
use `country`, `member`, `counterpart`, `importer`, `origin` and `kg`; masses are net mass in kilograms, values nominal
euros. The importing member state is the one whose customs recorded the import, not necessarily where the metal is used;
origin is the declared origin of the good, not of its inputs.

| File | Source | Script | Content |
| --- | --- | --- | --- |
| `eu_trade_annual.csv` | Eurostat Comext DS-045409, update of 16 December 2026 | `pull_magnesium_tables.py` | EU-27 imports by origin and exports by destination, nine lines (8104 11 00, 8104 19 00, 8104 20 00, 8104 30 00, 8104 90 00, 2519 10 00, 2519 90 10, 2519 90 30, 2519 90 90), 2019 to 2025, every partner and the `EXT_EU27_2020` total |
| `eu_trade_members.csv` | same | same | Each member state's imports and exports with partners outside the EU and with China, same lines and years |
| `eu_monthly.csv` | same | same | Monthly EU-27 imports by origin, the five lines of heading 8104, January 2019 to October 2026 |
| `members_monthly.csv` | same | same | Monthly imports of each member state from outside the EU and from China, 8104 11 00, 8104 19 00 and 8104 30 00 |
| `prodcom.json` | Eurostat PRODCOM DS-059358 (2019-2024) and DS-059367 (2025), update of 15 December 2026 | same | Sold production (kg), flags and rounding bases for 24.45.30.24, 24.45.30.26 and 24.45.30.28, EU-27 and member states. Flag R: an EU total rounded by Eurostat to protect confidential national data, true value within the rounding base; E: estimate; C: confidential |
| `goods_2025.json` | Comext, as above | same | EU-27 imports of passenger cars (heading 8703 by mass and value from outside the EU, 2019 to 2025; the 26 car lines at eight digits by origin in 2025 with the number of cars) and of eight headings of goods that carry magnesium, from outside the EU and from China, 2025 |
| `pull_versions.json` | | same | The update stamp of every Eurostat response read |
| `aluminium_imports.csv` | the aluminium note's `data/eu_imports_by_origin.csv` (Comext, update of 13 November 2026) | copied and summed on 16 December 2026 | EU-27 imports of unwrought aluminium alloys and semi-finished aluminium from outside the EU and from China, 2020, 2024 and 2025, so that the two notes print the same series |
| `content_factors.json` | Aluminum Association composition limits; Oakdene Hollins for the International Magnesium Association (2017); JRC (2021); producers' specifications compiled by TMS; SCRREEN3; the Combined Nomenclature | transcribed | Magnesium shares of each customs line and good, with low, central and high scenarios and their basis |
| `customs_split.json` | WCO HS 2022; CN 2026 and 2027; TARIC; US Census import codes 2026; Japan's tariff of 3 December 2026; China's 2026 dual-use licence catalogue | transcribed | The finest national lines of heading 81.04 and what each still mixes |
| `plants.json` | USGS yearbooks, company reports and pages, Commission decisions, the German greenhouse-gas inventory, press | transcribed | Register of plants in and near the EU: status, capacity, output where published, inputs, class of evidence |
| `sourcing_links.json` | EU regulations, US Federal Register notices, company reports, official and association statements, press | transcribed | Documented links between named buyers and suppliers, schema `sourcing-links/1` of the silicon note |
| `trade_cases.json` | Council and Commission regulations of 1996 to 2003, via the EU Publications Office | transcribed | What the Community's anti-dumping cases on magnesium found: market shares, duties, repeal |
| `references.json` | SCRREEN3 (temporary version), SCRREEN2, the JRC's RMIS, the material system analyses of 2015 and 2023, the 2017 industry-association study | transcribed | The reference figures used in the cross-check |

The United Kingdom is a partner outside the EU, inside the `EXT_EU27_2020` totals, in every year, 2019 included: the
API applies the EU-27 composition throughout, so the 2019 figures need no adjustment.
