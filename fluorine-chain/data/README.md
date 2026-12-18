# Data behind the European sections of the fluorine note

Derived tables, written on 16 December 2026. Raw downloads are kept outside the repository. Columns use `importer`,
`origin`, `destination` and `kg`; masses are the net mass of the product in kilograms, values nominal euros.

| File | Source | Script | Content |
| --- | --- | --- | --- |
| `eu_imports_by_origin.csv` | Eurostat Comext monthly bulk files, January 2019 to September 2026, downloaded 16 December 2026 | `pull_fluorine_tables.py` | EU-27 imports from outside the EU by CN8 line, year (`2026-01..09` = nine months) and declared origin |
| `eu_totals.csv` | same | same | Imports, imports from China and exports, by line and year |
| `eu_exports_by_destination.csv` | same | same | Exports to outside the EU by destination, main lines |
| `eu_imports_by_importer.csv` | same | same | Imports from outside the EU by declaring member state, main lines, with China's kilograms |
| `eu_monthly_by_origin.csv` | same | same | Main lines by month: the six leading origins over the period, the rest as `other` |
| `eu_acidspar_monthly_by_importer.csv` | same | same | Acid-grade fluorspar (CN 2529 22 00) by month and declaring member state |
| `prodcom.csv` | Eurostat PRODCOM DS-059358 (2019 to 2024) and DS-059367 (2025), update of 15 December 2026 | same | Sold production quantity by member state and EU-27, with unit and Eurostat's flag (`E` estimate, `R` rounded total, `C` confidential, `U` unreliable) |
| `pull_versions.json` | | same | Months read, files, and the check against DS-045409 |
| `europe_inputs.json` | company reports, official registers, national surveys, the EEA, SCRREEN, RMIS, tariff schedules, IUPAC | transcribed by hand | Sources, atomic weights, grade scenarios with their basis, customs lines to national ten digits, plant register, exact quotations, reference figures, factors for goods |
| `sourcing_links.json` | company reports, EU trade-defence regulations, the press (keys in its `sources`) | transcribed by hand | Documented sourcing links, schema `sourcing-links/1` (see its `definitions`) |

The bulk files record the United Kingdom as a member state until January 2020; the puller tests the partner against
the 27 member states of 2020, so goods from the United Kingdom count as extra-EU imports in 2019, as in dataset
DS-045409 (EU27_2020). The partner codes QV, QX and QY (unspecified countries within intra-EU trade) are left out, as
in that dataset's extra-EU aggregate. With these rules the import totals of CN 2529 22 00, 2811 11 00 and 2826 90 80
equal the dataset's values of 16 December 2026 to the kilogram for 2019 to 2025. The silicon-chip study reads the
update of 13 November 2026: its hydrogen fluoride imports agree to within 1 kg (rounding of 100 kg units) and its
2025 exports differ by 18.3 t, a revision between the two updates; the battery-chain figures for CN 2826 90 80 are
equal.

The declaring member state is the one whose statistics record the import, not necessarily where the good is used.
Origin is the declared origin of the good, not of its inputs. PRODCOM counts hydrogen fluoride in kilograms of HF
(`KG_HF`) and the fluoride salts in kilograms of fluorine (`KG_F`): those are content, not product mass.
