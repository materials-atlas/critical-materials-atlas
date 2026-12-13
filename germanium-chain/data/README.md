# Data tables of the germanium study

Derived files read by `record_germanium.py`. None is a raw download; the responses they come from are kept outside
the repository by the scripts that write them.

| File | What it holds | Source, date | Written by |
|---|---|---|---|
| `eu_germanium_trade.json` | CN 8112 92 95 (unwrought germanium; germanium powders): EU-27 imports from outside the EU by declared origin, annual 2019 to 2025; by importing member state and origin, annual and monthly January 2022 to September 2026; EU-27 exports by destination, annual, and monthly totals. CN 8112 99 40 (articles of germanium) and CN 8112 92 21 (waste and scrap of five metals): EU-27 imports by origin and exports by destination, annual. CN 2825 60 00 (germanium oxides and zirconium dioxide): every importing-member-state and origin cell, 2022 to 2025. Net mass in kg, value in euros. | Eurostat Comext DS-045409, data updated 13 November 2026, extracted 13 December 2026 | `fetch_germanium_comext.py` |
| `eu_prodcom.json` | PRODCOM 24.45.30.79 (unwrought germanium and powders) and 24.45.30.73 (unwrought gallium and powders): sold production by member state and EU-27, 2019 to 2025, with Eurostat's flags and rounding bases. | Eurostat PRODCOM DS-059358 (data updated 20 October 2026) and DS-059367 (27 November 2026), extracted 13 December 2026 | `fetch_germanium_prodcom.py` |
| `plants.json` | Register of European germanium plants and projects, and one feed outside Europe: operator, place, stage, status with date, capacity and output kept apart, inputs, class of source, exact quotations. | USGS Minerals Yearbook 2024 country chapters, Critical Raw Materials Act decisions, company documents, read 13 December 2026 | by hand |

Column names: `importer` (member state recording the import), `origin` (declared country of origin), `destination`,
`period`, `kg`, `eur`. Codes are ISO 3166 alpha-2 as Eurostat uses them. The EU-27 is one market and trade between
member states is left out; origin is the origin of the good, not of its inputs; net mass is published in units of 100 kg.
