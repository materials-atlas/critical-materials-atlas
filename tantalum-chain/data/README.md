# Tantalum: Europe's own record (derived tables)

Written by `../fetch_tantalum_eu.py` (network, run by hand; the page builder never calls it) from Eurostat answers kept
outside the repository. Eurostat data, reused under the Commission's reuse policy (CC BY 4.0). Derived on 16 December
2026 from Comext dataset DS-045409 (update of 16 December 2026, 11:00) and PRODCOM DS-059358 / DS-059367 (update of
15 December 2026). The update stamps are in `eurostat_meta.json`.

| File | What it holds |
| --- | --- |
| `eu_annual.csv` | EU-27 as one importer and exporter, trade with each country outside the EU and the extra-EU total, annual 2019 to 2025: every line of the chain (2615 90 00, 2620 99 20, 8103 20 00, 8103 30 00, 8103 90 10/90 to 2021, 8103 91 00, 8103 99 10/90 from 2022, 8532 21 00), the confidential trade of headings 2615 and 8103 (`2615XXXX`, `8103XXXX`), the "not elsewhere specified" codes of the product lines, the basket lines that hold tantalum compounds, and the goods that carry tantalum inside them. Columns: cn8, year, flow, origin (partner country), kg (net mass), eur (statistical value), supplementary_units. |
| `eu_monthly.csv` | The same, monthly from January 2019 to October 2026, lines of the chain and the two confidential headings. |
| `eu_members_annual.csv` | Each member state's trade with countries outside the EU, annual 2019 to 2025, lines of the chain and the two confidential headings. Columns: cn8, year, flow, member_state, origin, kg, eur. |
| `eu_members_monthly.csv` | Each member state's imports from outside the EU, monthly from January 2023, for 2615 90 00, 8103 20 00 and 8103 30 00. Columns: cn8, month, importer, origin, kg, eur. |
| `eu_intra_trade.csv` | Imports of each member state from other member states, annual 2019 to 2025, lines of the chain. Columns: cn8, year, importer, origin, kg, eur. |
| `eu_imports_history.csv` | EU-27 imports from outside the EU, 2010 to 2018, for 2615 90 00 and 2620 99 20. |
| `prodcom.json` | PRODCOM sold production of the tantalum products (24.45.30.20/21/22/23), the ore basket (07.29.19.40, 07.29.09.40), tantalates (20.13.51.80), the carbide basket (20.13.64.51) and electrolytic capacitors (27.90.52.20), every reporting country, with Eurostat's flags (E estimate, C confidential, R rounded). |
| `sourcing_links.json` | Documented sourcing links (schema `sourcing-links/1`, as in `silicon-chip/data/sourcing_links.json`), transcribed from documents saved on 16 December 2026; links of class "inference from trade" are recomputed by the builder from the tables above. |

Mass is the net mass of the goods as declared, never the mass of the tantalum in them. Trade between member states is
excluded from the EU-27 tables. Trade a member state declares confidential is published by Eurostat under codes ending in
`X` ("not elsewhere specified"); for heading 2615 it is the only record of the EU's tantalum concentrate imports.

Rebuild: `python tantalum-chain/fetch_tantalum_eu.py --cache <folder outside the repository>` (downloads what is
missing, then derives), or `--derive` to derive from the cache only.
