# Data of the gallium note

Small derived tables read by `record_gallium.py`. Made on 13 December 2026. Quantities are kilograms of net mass,
values are euros (Eurostat statistical value).

| File | What it holds | Source | Made by |
| --- | --- | --- | --- |
| `eu_monthly_origin.csv` | EU-27 imports from outside the EU of CN 8112 92 89 "Unwrought gallium; gallium powders", by month and declared origin, January 2019 to September 2026 (columns month, origin, kg, eur). | Eurostat Comext DS-045409, update of 13 November 2026 | `fetch_gallium_comext.py`, `pull_gallium_tables.py` |
| `eu_monthly_member.csv` | The same imports by importing member state (month, importer, origin, kg, eur). | as above | as above |
| `eu_monthly_exports.csv` | EU-27 exports of the line to outside the EU, by month and destination (month, destination, kg, eur). | as above | as above |
| `eu_annual.json` | Annual EU-27 imports by origin and exports by destination, 2019 to 2025; each member state's annual imports (all origins and China) and exports. | Comext, annual | as above |
| `related_lines.json` | Annual EU-27 imports and exports, 2019 to 2025, of CN 8112 92 21 (waste and scrap of six minor metals), CN 3818 00 90 (doped wafers other than silicon) and CN 8505 11 10 (rare-earth permanent magnets), with China and the leading origins by value; leading importing member states for the first two. | Comext, annual | as above |
| `prodcom.json` | PRODCOM sold production, codes 24.45.30.73 (gallium) and 24.45.30.79 (germanium), every reporting country, with Eurostat's flags. | PRODCOM DS-059358 (2019 to 2024), DS-059367 (2025) | as above |
| `names.json` | Eurostat's names for the country codes used. | Comext and PRODCOM code lists | as above |
| `europe_records.json` | Register of European gallium plants (operator, place, stage, status, capacity, output, feed, sources), the EU customs lines that carry gallium with their legal texts and verdicts, METLEN's stated capacities, the NdFeB doping range, atomic weights, figures from the Commission's 2023 critical raw materials study, and exact quotations. | USGS Minerals Yearbook 2024 country tables (Germany, Belgium, Slovakia), USGS Mineral Commodity Summaries 2026, METLEN releases of 16 January 2025 and 5 October 2026, Commission decisions C(2025) 1904 and C(2026) 8051, CMK and Freiberger Compound Materials web pages, Combined Nomenclature 2026, CIAAW | transcribed by hand, 13 December 2026 |

To refresh the Eurostat tables (network, no key; the cache folder must be outside the repository):

```
python gallium-chain/fetch_gallium_comext.py --cache <folder> --last 2026-09
python gallium-chain/pull_gallium_tables.py --cache <folder>
python gallium-chain/record_gallium.py
```

The builder stops if the monthly records no longer add up to Eurostat's annual figures, if the member-state
records no longer add up to the EU total, or if a sentence on the page no longer matches the numbers.
