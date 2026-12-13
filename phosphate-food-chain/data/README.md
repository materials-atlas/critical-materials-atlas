# Data tables for the phosphate evidence note

Copied on 13 December 2026 by `pull_research_tables.py` from series downloaded the same day and parsed into CSV.
The builder `record_phosphate.py` reads only these files, `evidence_inputs.json`, `usgs_2025.csv` and
`out/phosphate_trade.json`. Countries are two-letter codes (Comext codes for origins; `XS` is Serbia, `EL` and `GR`
are Greece). Masses are kilograms.

| File | Source | What it holds |
|---|---|---|
| `lines_annual.csv` | Eurostat Comext DS-045409, update of 13 November 2026 | EU-27 trade with countries outside the EU by CN8 line, 2017 to 2025: `flow` import or export, `kg` net mass, `eur` value, `kg_p2o5_measured` the supplementary quantity in kg P2O5 (only 2809 20 00 and the lines of heading 3103 carry it). |
| `origins_annual.csv` | same | EU-27 imports by CN8 line, year and declared origin. Named origins add up to the line total in every year (tested). |
| `importers_annual.csv` | same | Imports by importing member state (`importer`), line, year and selected declared origins; `ALL_EXTRA_EU` is the total from outside the EU. |
| `monthly_imports.csv` | same, monthly | EU-27 imports by line, month (January 2019 to September 2026) and declared origin; `ALL_EXTRA_EU` is the total. |
| `prices_monthly.csv` | World Bank, Commodity Price Data (Pink Sheet), monthly file updated 2 December 2026 | Phosphate rock f.o.b. North Africa, DAP f.o.b. US Gulf, TSP, urea, potassium chloride; USD per tonne, nominal. |
| `faostat_p2o5_eu.csv` | FAOSTAT, Fertilizers by Nutrient, bulk file dated 29 July 2026 | P2O5 production, imports, exports and agricultural use for the EU-27 and the EU-27 excluding trade between members, with FAOSTAT flags. |
| `farm_use_members.csv` | Eurostat `aei_fm_usefert`, last update 21 October 2026 | Consumption of inorganic phosphorus fertiliser by member state, tonnes of P, with flags (p provisional, e estimated). |
| `prodcom.csv` | Eurostat PRODCOM DS-059358 (2019 to 2024, update of 20 October 2026) and DS-059367 (2025, update of 27 November 2026) | Sold production for the EU-27, Finland and Lithuania and the member states listed as confidential; `flag` E estimate, R rounded to `rounding_base`. |
| `rock_grades_usgs.csv` | USGS Minerals Yearbook 2023, Phosphate Rock, Table 10 | Gross weight and P2O5 content of phosphate-rock output by country, 2019 to 2023, thousand tonnes; the grade is their ratio. |
| `origin_labels.csv` | Comext partner labels | Code and name of each origin. |

Not copied: raw downloads, company documents and press articles. They are listed with their addresses in
`evidence_inputs.json` (`sources`).
