# Materials and trade in defence supply chains

The [research note](defence-chain.html) compares public production,
import-origin and trade evidence. The [claim register](PRODUCTION.md) pins the
prior release and records the audit and remaining gaps.

Run `python defence-chain/record_defence.py` from the repository root. It also reads `pathway_inputs.json`: the documented uses, sourcing law, supplier evidence, evidence grades, USGS country rows and stockpile figures for the five materials, each with its source link. The builder stops if a grade is missing, if a source key is not in the list, or if the country rows do not add to the published world total within 2%.
The builder uses the static template, the frozen BACI extract, the Atlas BGS
mine series, the existing export-controls series and the magnet study's
Comext audit. It writes the article, the evidence JSON and
`out/defence_antimony_monthly.csv`. It requires no network access. To regenerate the chart from the CSV, run
`python defence-chain/plot_antimony.py` with Matplotlib installed.

## Since 13 December 2026

The builder reads only files in this folder: `pathway_inputs.json`, `antimony_components.json`, `out/defence_trade.json`
and the tables in `data/` (see `data/README.md`). To refresh them, run by hand from the repository root:

    python defence-chain/fetch_defence_comext.py --cache DIR     # network; DIR outside the repository
    python defence-chain/pull_defence_tables.py --cache DIR      # reads DIR and other Atlas files, writes data/
    python defence-chain/record_defence.py                       # offline
    python -m pytest defence-chain -q

Calculations added, one line each:
- Gallium and germanium by year: sum of monthly extra-EU kg and EUR; China share = China kg / all origins kg; unit value = EUR / kg.
- Twelve-month windows: average kg a month over July 2022 to June 2023, and August to July for 2023-24, 2024-25, 2025-26.
- Member states: each member state's imports from outside the EU by year, and from China.
- Quarterly chart: sum of the months of each quarter, China and other origins.
- Antimony oxide and sulphide windows: average tonnes a month over the filed windows, UK and Northern Ireland partners left out; the metal and ore lines of the same download must equal the filed series within 0.02 t.
- US magnets: China's share of customs value under 8505.11.00.50 and .70.
- Tungsten by form: 2025 imports, China share of mass, exports and PRODCOM sold production from the shared layer.

The builder stops with a plain message if a sentence on the page would no longer match: the China shares of gallium and
germanium, Germany's share of gallium, the Netherlands' and Belgium's imports from China, the rise of the germanium unit
value, the PRODCOM duplication, the oxide windows, the unit value of the sulphide line, the oxide trade balance, the US
magnet shares, the tungsten trade by form, the plant register's quoted figures, and the order of the EU measures.

## Antimony comparison

The builder takes the EU and US antimony cases from `out/export_controls.json`.
The earlier period is August 2022 through July 2024. The later period is April
through September 2025, months seven through twelve after the September 2024
entry into force. Month zero is September 2024. The EU basket uses
CN 81101000, 81102000, 81109000 and 26171000 in extra-EU data. The filed
analysis excludes UK and Northern Ireland partner codes. The US basket uses
8110100000, 8110200000 and 8110900000 from US Census general imports.
Neither basket includes antimony oxide.

The EU total adds ore and concentrates (CN 26171000, weight of concentrate) to metal. Since
12 December 2026 the table shows the parts. `python defence-chain/pull_antimony_components.py`
splits the basket by CN8 code from the filed analysis's local Eurostat months and writes
`antimony_components.json`; the builder reads that file, never the months, and stops if the parts
do not add to the filed totals.

The monthly averages weight months equally. The pooled unit value weights each
monthly customs unit value by the same month's reported import mass. The
published monthly extraction rounds the inputs. Recomputed summaries may
therefore differ slightly from the underlying analysis. The downloadable CSV
retains the available months and distinguishes EUR/kg and USD/kg. Monthly
unit values reflect prices, product mix and customs reporting.

The BGS and USGS mine estimates are each reported with their source and year.
There is no interpolated series across source vintages. The magnet benchmark
divides Chinese-origin entries by the official extra-EU aggregate from the
same Eurostat query, once for net mass and once for value.

The customs series cover aggregate markets. Programme exposure and the
effects of export controls on defence procurement need separate evidence.
Rebuilding the filed antimony series or the BACI trade extract requires the
raw data used by the original builders.
