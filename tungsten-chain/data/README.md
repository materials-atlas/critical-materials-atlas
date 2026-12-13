# Tungsten: EU trade and production tables

Derived on 13 December 2026 by `fetch_tungsten_eu.py` (in the folder above) from Eurostat answers kept outside the
repository. Eurostat data, reused under the Commission's reuse policy (CC BY 4.0). Masses are net mass in kilograms
(`kg`), values in euros (`eur`). "Extra-EU total" is Eurostat's total for all partners outside the EU-27. Origins that
never reach 2% of a group (10% for the monthly file), other than China, Vietnam and the United States, are summed
into "Other origins", so every group still adds up to its total. Codes "not specified within intra-Union trade" are
left out.

| File | What it holds | Source |
|---|---|---|
| `eu_annual.csv` | EU-27 imports (`flow` import) by declared origin and exports (`flow` export) by destination, 2019-2025, 21 CN8 lines | Comext DS-045409, update of 13 November 2026 |
| `eu_monthly.csv` | EU-27 imports by declared origin, January 2019 to September 2026, 21 lines | Comext DS-045409 |
| `eu_members_annual.csv` | Imports from outside the EU by importing member state and origin, 2019-2025, 13 tungsten lines | Comext DS-045409 |
| `eu_members_exports.csv` | Exports to outside the EU by member state and destination, 2019-2025: ore, scrap, inserts | Comext DS-045409 |
| `eu_members_monthly.csv` | Imports by member state from China, Vietnam, the United States and all of outside the EU, January 2023 to September 2026, 8 lines | Comext DS-045409 |
| `eu_intra_trade.csv` | Trade between member states (importer, origin member state), ore, tungstates, scrap, 2019-2025, flows of a tonne or more | Comext DS-045409 |
| `prodcom.json` | EU-27 and member-state sold production with Eurostat's flags, 9 products, 2019-2025 | PRODCOM DS-059358 (to 2024) and DS-059367 (2025), updates of 20 October and 27 November 2026 |
| `eurostat_meta.json` | Update dates and the list of lines | - |

The 21 CN8 lines: 2611 00 00 ores and concentrates; 2841 80 00 tungstates; 2825 90 40 tungsten oxides and
hydroxides; 2849 90 30 carbides of tungsten; 7202 80 00 ferro-tungsten; 8101 10 00 powders; 8101 94 00 unwrought;
8101 96 00 wire; 8101 97 00 waste and scrap; 8101 99 10 bars, rods, plates; 8101 99 90 other articles; 8209 00 20
indexable inserts and 8209 00 80 other tips, of sintered metal carbides or cermets; 8207 13 00, 8207 50 50,
8207 70 10, 8207 80 11, 8207 90 71 tools with working parts of sintered metal carbide or cermets; 7228 10 20,
7228 10 50, 7228 10 90 bars of high-speed steel. Legal texts from Eurostat's `CN.txt`.

PRODCOM codes: 07291920 / 07290920 ores; 20121981 / 20121309 oxides; 20135115 tungstates; 20136430 carbide;
24101250 ferrotungsten; 24453014 powder and unwrought; 24453015 wrought tungsten; 25736067 / 25636050 indexable
inserts; 25736090 / 25636060 other tips (first code DS-059358, second DS-059367).

To refresh: `python tungsten-chain/fetch_tungsten_eu.py --cache <folder outside the repository>`, then
`python tungsten-chain/record_tungsten.py`. The builder stops when a sentence no longer matches.
