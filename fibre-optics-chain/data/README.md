# Data tables of the optical-fibre study

Derived files read by `record_fibre.py`. None is a raw download; the responses they come from are kept
outside the repository by the scripts that write them.

| File | What it holds | Source, date | Written by |
|---|---|---|---|
| `ge_metal_imports.json` | CN 8112 92 95 (unwrought germanium; germanium powders): EU-27 imports from outside the EU by declared origin, annual 2019 to 2025; the same by importing member state and origin, annual and monthly from January 2022 to September 2026; EU-27 exports by destination. Net mass in kg, value in euros. | Eurostat Comext DS-045409, data updated 13 November 2026, extracted 13 December 2026 | `fetch_comext_lines.py` |
| `ge_compound_lines.json` | CN 2825 60 00 (germanium oxides and zirconium dioxide) and CN 2827 39 85 (other chlorides): every importing-member-state and declared-origin cell of imports from outside the EU, 2022 to 2025. CN 8112 92 21 and 8112 99 40: EU-27 totals by origin. | as above | `fetch_comext_lines.py` |
| `europe_own_extract.json` | Fibre (CN 9001 10 90), cable (8544 70 00), germanium, oxide and glass-rod lines from the atlas's shared Europe layer: imports, exports, origins, member states, PRODCOM sold production with Eurostat's flags. | Eurostat Comext and PRODCOM, via `europe-own/data/fibre-optics-chain.json` | `pull_europe_own.py` |
| `submarine_cables.json` | Counts of submarine cable systems and their stated lengths by the supplier named, ready for service 2020 to 2024 and planned. Derived counts only. | TeleGeography, Submarine Cable Map, public map data, read 13 December 2026; references to the public maps are under CC BY-SA 4.0 | `fetch_cablemap_counts.py` |
| `plants.json` | Register of European plants by stage, with status, capacity and output kept apart, the kind of source, and the exact quotations behind each row (translations marked). | Company documents, official records and press, read 13 December 2026; source keys point to `evidence_inputs.json` | by hand |

Column names: `importer` (member state recording the import), `origin` (declared country of origin),
`destination`, `period`, `kg`, `eur`. Codes are ISO 3166 alpha-2 as Eurostat uses them.

Reading the figures: the EU-27 is one market and trade between member states is left out; origin is the
origin of the good, not of its inputs; net mass is published in units of 100 kg.
