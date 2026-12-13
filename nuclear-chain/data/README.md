# Data tables of the nuclear-fuel study

Checked 13 December 2026. `record_nuclear.py` reads these files and nothing outside this folder.

| File | What it holds | Source | Made by |
| --- | --- | --- | --- |
| `comext_fuel_cycle.json` | EU-27 imports and exports under CN 2612 10 90, 2844 10 30, 2844 10 90, 2844 20 35, 2844 30 19 and 8401 30 00: annual 2019 to 2025 by declared origin, by importing member state and by both; monthly imports of Russian origin by member state, January 2022 to September 2026. Net mass (kg), value (EUR) and the line's supplementary quantity (`su`: kilograms of uranium for 2844 10, grams of fissile isotopes for 2844 20 and 8401 30). | Eurostat Comext DS-045409, data updated 13 November 2026 | `../fetch_comext_fuel_cycle.py` (network, run by hand; never called by the builder) |
| `esa_fuel_supply.json` | Deliveries to EU utilities by stage, 2019 to 2025: natural uranium by mining origin (revised back series, Annual Report 2025, Annex 4), conversion by converter and enrichment by origin (each year's own report), inventories 2015 to 2025 with the split by chemical form for 2022 to 2025, fuel loaded 2016 to 2025, 2025 parameters and contract coverage 2026 to 2034. Each block carries its table and PDF page. | Euratom Supply Agency, Annual Reports 2019 to 2025 | transcribed from the reports and checked figure by figure against the PDF text |
| `plants_europe.json` | Conversion, enrichment and fabrication plants in the EU, with the United Kingdom's two plants: operator, place, status, capacity, output, announced expansions, each with its source. | Company reports, the French regulator, Lower Saxony's licensing authority, the Spanish official gazette, the industry association's tables | transcribed |
| `restrictions.json` | Dated measures on Russian enriched uranium, 2024 to 2026, with exact quotations; company statements labelled. | US public law and Department of Energy, Government of the Russian Federation, European Commission, Council of the EU, Centrus | transcribed |

Notes on reading:

- Comext origin is the declared country of origin of the good, not the mine or converter of its uranium. Importer is the member state whose statistics record the import, which can be a port of entry.
- The supplementary quantity is the declarant's figure. Some cells are implausible (Bulgaria 2023, fuel elements: 40.2 t of fissile isotopes in 62.3 t; Finland from Germany 2024 and 2025). The builder leaves out fuel-element cells above 100 g of fissile isotopes per kg and lists them.
- The Netherlands' 2025 imports under 2844 20 35 from Russia (410,798 kg) carry 0.61 g of fissile isotopes per kg; see the page.
- Supply Agency deliveries are what utilities received under contracts, wherever delivered; they are not imports.
- No CSV here has a `reporter`, `partner` or `netwgt` column.
