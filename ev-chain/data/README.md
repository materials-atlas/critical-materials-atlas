# Data tables of the EV study

Read by `record_ev.py` (through `ev_records.py`). Retrieved on 13 December 2026.

| File | What it holds | Source | Made by |
|---|---|---|---|
| `comext_ev.json` | EU-27 imports from outside the EU, as `[units, kg, euros]` cells: each member state's monthly cell for China and for all extra-EU origins (CN 8703 80 10, 8703 60 10, 8703 40 10, 8707 10 10), EU-27 monthly totals for nine lines, EU-27 monthly cells by origin for 8703 80 10, and annual EU-27 imports by origin, 2017-2025. Months January 2022 to September 2026 (hybrid and bodies lines from January 2023). | Eurostat Comext DS-045409, update of 2026-11-13 | `fetch_ev_records.py` then `pull_ev_records.py` (copies and sums only) |
| `registrations.json` | New passenger cars by type of motor energy, EU-27 and member states, 2017-2025 | Eurostat `road_eqr_carpda`, update of 2026-12-02 | same |
| `prodcom_ev.json` | EU sold production of vehicles with only an electric motor and of plug-in hybrids, 2019-2025, with flags; extra-EU exports under the same lines | Eurostat PRODCOM DS-059358 and DS-059367, Comext; copied from the atlas layer `europe-own/data/ev-chain.json` | `pull_ev_records.py` |
| `plants.csv` | Register of EU plants building battery-electric passenger cars: models, status, published output with its scope and class, stated battery and motor supply, source keys (see `evidence_inputs.json`) | Company annual reports, plant pages and press releases; one trade-press report, marked | transcribed by hand |
| `linked_assembly.csv` | Assembly in the EU by companies owned in China or from Chinese kits, and plants in China that build for EU brands | Company and official statements; trade press, marked | transcribed by hand |
| `statements.csv` | Dated statements on the duties, the undertaking and the hybrid quota, quoted exactly, with an English gloss for the Chinese text | European Commission, MOFCOM, WTO, VDA and ACEA (associations), Stellantis | transcribed; each quote checked word for word against the saved document |

Cells keep Eurostat's published values: units are the supplementary quantity (number of items), mass is published in
units of 100 kg and stored in kilograms, value is the statistical value in euros. The EU-27 total and the sum of the
member-state cells agree for every line and year used (the builder checks it). The cells by origin of CN 8703 80 10
add up to the extra-EU total within a few dozen units a year.
