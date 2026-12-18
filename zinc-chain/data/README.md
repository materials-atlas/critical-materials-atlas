# Zinc: data behind the European sections

Added 16 December 2026. The builder (`record_zinc.py`, through `europe_section.py`) reads these files and nothing
outside the repository.

## Eurostat tables (written by `pull_eu_zinc.py`)

Downloaded on 16 December 2026 by `fetch_comext_bulk_zinc.py` and `fetch_prodcom_zinc.py` (no key, no account); the
files as received are kept outside the repository. Comext: the monthly BULK files `full_v2_YYYYMM.7z`, January 2019
to October 2026, file date 14 December 2026 (the dissemination API, dataset DS-045409, answered every request by
member state with HTTP 504 on 16 December 2026). PRODCOM: DS-059358 (to 2024), DS-059367 (2025, sold production) and
DS-059368 (2025, total production), data of 15 December 2026 (`pull_versions.json`). Mass in kilograms, value in euros.

Partners: a partner is inside the EU when its code is one of the 27 member states. Every other code is outside,
including the United Kingdom in 2019, which the bulk files of 2019 mark as intra-EU trade; rows reported by the
United Kingdom are dropped. Comext's codes for unspecified and confidential partners are kept as partners.

| File | What it holds |
| --- | --- |
| `eu_imports_annual.csv` | EU-27 imports from outside the EU by year, CN8 line, line group and declared origin (2026: January to October; `months` gives the count) |
| `eu_exports_annual.csv` | EU-27 exports to outside the EU by year, CN8 line, line group and destination |
| `eu_imports_by_importer.csv` | Imports from outside the EU by importing member state, line group and origin; the ten largest origins of each group, China and Russia kept by name, the rest summed as `other` |
| `eu_exports_by_exporter.csv` | Exports to outside the EU by exporting member state and line group |
| `eu_intra_arrivals.csv` | Arrivals from other member states, by importing member state and member state of dispatch, for concentrate, zinc metal and zinc alloys |
| `eu_imports_procedure.csv` | Imports from outside the EU by member state, line group and statistical procedure (1 normal, 2 inward processing, 3 outward processing) |
| `eu_monthly_by_origin.csv` | Monthly EU-27 imports from outside the EU by origin: concentrate, zinc metal, zinc alloys |
| `eu_monthly_by_importer.csv` | Monthly imports from outside the EU by importing member state, same groups |
| `eu_goods_annual.csv` | Zinc-bearing goods: imports from outside the EU (`extra`) and from China (`CN`) by CN8 line; cars (8703, with 8703 80 apart) and primary cells (8506 10, 8506 60) summed to their heading; supplementary units where Eurostat gives them (cars in pieces, cells in pieces) |
| `prodcom.csv` | PRODCOM sold production (2019 to 2025) and total production (2025) for zinc ores and concentrates, unwrought zinc, zinc alloys, zinc dust and powders, zinc bars and sheet, zinc oxide, electrolytically zinc-coated and hot-dipped coated steel sheet, and hot-dip coating as a service (value only), every reporting country, with Eurostat's flags (`C` confidential, `E` estimate, `R` rounded to the base given) |

Line groups: concentrate 2608 00 00; metal 7901 11 00, 7901 12 10, 7901 12 30, 7901 12 90; alloys 7901 20 00; scrap
7902 00 00; dust 7903 10 00; powder 7903 90 00; oxide 2817 00 00; hard zinc spelter 2620 11 00; zinc ash and residues
2620 19 00; bars and wire 7904 00 00; sheet and foil 7905 00 00; articles 7907 00 00.

## Files transcribed by hand

- `europe_inputs.json`: USGS Minerals Yearbook 2024 country tables (smelter and mine output, 2020 to 2024, 13
  countries plus Norway), the register of EU smelters and recyclers (capacity from USGS facilities tables or the
  company, kept apart from output), Boliden's feed and grades, the quotations the page prints (each checked against
  the saved document), the trade-case figures on corrosion resistant steel, the SCRREEN and RMIS figures used in the
  cross-check, and the coating masses used for the zinc inside coated steel. Each figure names its source in the
  `sources` block.
- `sourcing_links.json`: documented sourcing links of EU and EEA zinc plants, on the schema of
  `silicon-chip/data/sourcing_links.json` (see its `definitions`).
- `customs_lines.json`: each customs line at its finest split (CN8, TARIC, US HTS, Japan, China) with what it still mixes.

## Cross-checks with other studies

The study's lines are not used by the gallium or germanium studies. The copper study uses CN 7403 21 00 and
7404 00 91 (brass); here brass appears only summed with other brass lines in the list of goods without a sourced
zinc factor, from Comext bulk files of 14 December 2026 (the copper study used the dissemination API, data of
13 November 2026), so the two are not the same series.
