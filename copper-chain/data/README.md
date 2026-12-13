# Copper: data behind the European sections

Added 13 December 2026. The builder (`record_copper.py`) reads these files and nothing outside the repository.

## Eurostat tables (written by `pull_eu_copper.py`)

Downloaded on 13 December 2026 by `fetch_eu_copper.py` (no key, no account); the responses as received are kept
outside the repository. Comext DS-045409 data of 13 November 2026 (months to September 2026); PRODCOM DS-059358 of
20 October 2026, DS-059367 of 27 November 2026 and DS-059368 of 10 November 2026 (`pull_versions.json`). Mass in
kilograms, value in euros. Partners are countries outside the EU-27 only; Comext's codes for stores, unspecified and
secret partners outside the EU are kept as partners and named by their code.

| File | What it holds |
| --- | --- |
| `eu_imports_by_origin.csv` | EU-27 imports by CN8 line, product group and declared origin, 2019 to 2025 |
| `eu_exports_by_destination.csv` | EU-27 exports by CN8 line, product group and destination, 2019 to 2025 |
| `eu_imports_by_importer_origin.csv` | Imports by importing member state and origin, by product group, 2019 to 2025; ten largest origins kept, the rest summed as `other` |
| `eu_exports_by_member_state.csv` | Exports to outside the EU by exporting member state and CN8 line, 2019 to 2025 |
| `eu_monthly_imports_by_origin.csv` | EU-27 monthly imports by origin, January 2019 to September 2026, for concentrate, anodes, cathode, the three scrap lines and wire rod |
| `eu_monthly_imports_by_importer.csv` | Monthly imports by member state from outside the EU (`extra_eu`) and from Russia (`RU`), for concentrate, anodes and cathode |
| `prodcom_production.csv` | PRODCOM sold production (`sold`, 2019 to 2025) and total production (`total`, 2025) for copper ores, anodes, refined copper, alloys, wire over 6 mm and foil, every reporting country, with Eurostat's flags (`C` confidential, `E` estimate, `R` rounded to the base given) |

Product groups: concentrate 26030000; mattes 74010000; unrefined copper and anodes 74020000; cathode 74031100; other
refined shapes 74031200, 74031300, 74031900; unwrought alloys 74032100, 74032200, 74032900; master alloys 74050000;
scrap of refined copper 74040010, of brass 74040091, of other alloys 74040099; wire rod 74081100; finer wire 74081910,
74081990; foil 74101100. Line texts are as in Eurostat's `CN.txt`; none changed between 2019 and 2026.

## `europe_inputs.json`

Transcribed on 13 December 2026 from documents saved outside the repository, each listed in its `sources` block:
the register of EU smelters and refineries (output as each company reports it, with its basis; capacity in a
separate field with its source; status and feed), the register of EU mines (copper contained in concentrate as
reported), reported concentrate grades, Chile's customs gross weight and fine copper for concentrate exports, anode
output, KGHM's wire rod output, and the quotations the page prints (each checked word for word against the saved
document).

## Cross-checks with other studies

Wire rod (74081100), 2022 to 2025: imports and exports equal those in the shared layer used by the electricity-grid
study. Foil (74101100), 2022 to 2025: imports and the leading origins equal those of the battery study.
