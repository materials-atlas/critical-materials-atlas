# Data behind the European sections of the aluminium note

Derived tables, written on 13 December 2026. The responses they come from are kept outside the repository.
Columns use `importer`, `origin`, `destination`, `exporter` and `kg`; masses are net mass in kilograms, values
nominal euros.

| File | Source | Script | Content |
| --- | --- | --- | --- |
| `eu_imports_by_origin.csv` | Eurostat Comext DS-045409, data of 13 November 2026 | `pull_eu_records.py` | EU-27 imports from outside the EU by CN8 line (headings 7604 to 7608 at four digits) and declared origin, 2019 to 2025 |
| `eu_exports_by_destination.csv` | same | same | EU-27 exports to outside the EU by line and destination, 2019 to 2025 |
| `eu_imports_by_importer_origin.csv` | same | same | Imports by importing member state and origin, by product, 2019 to 2025; the ten largest origins of each member state, product and year, the rest as `other` |
| `eu_unwrought_monthly_by_origin.csv` | same | same | Monthly EU-27 imports of unwrought aluminium (7601) by origin, January 2019 to September 2026 |
| `eu_unwrought_monthly_by_importer.csv` | same | same | Monthly imports of unwrought aluminium from outside the EU by importing member state |
| `eu_scrap_exports_by_member_state.csv` | same | same | Exports of scrap (7602) to outside the EU by member state, 2019 to 2025 |
| `electricity_prices_non_household.csv` | Eurostat nrg_pc_205, updated 19 October 2026 | same | Half-yearly prices, euros per kWh excluding taxes, three largest consumption bands, with Eurostat's flags |
| `industry_association_alumina_by_grade.csv` | International Aluminium Institute statistics pages (alumina by grade), as served on 25 November 2026 | same | Yearly totals of its Western and Central Europe region, 2019 and 2020, summed from the monthly figures; the monthly record itself is not copied here |
| `guinea_export_quality.csv` | Guinea, Ministry of Mines and Geology, mining statistics bulletins no. 22 (2023), 27 (first quarter of 2025) and 29 (third quarter of 2025) | transcribed | Exports by company with the grade (“teneur”) and moisture printed in the bulletin; empty where the bulletin prints none |
| `europe_inputs.json` | company reports and releases, USGS 2024 country chapters, government documents, TARIC, the Official Journal | transcribed | Smelter and refinery register, output by member state, tariff lines, dated quotations |
| `pull_versions.json` | | `pull_eu_records.py` | Update stamps of the Eurostat datasets read |

The importing member state is the one whose statistics record the import, not necessarily where the metal is
used. Origin is the declared origin of the good, not of its inputs.
