# Data tables of the solar study

Small derived tables read by `record_solar.py`. They were built on 13 December 2026 by `pull_solar_data.py` from
saved responses of the sources named below (the raw responses are not in the repository). The page computes its
figures from these files; nothing here is typed into the page by hand.

| File | Source | What it holds |
| --- | --- | --- |
| `eu_trade_annual.csv` | Eurostat Comext DS-045409, update of 13 November 2026 | EU-27 trade with countries outside the EU by CN8 line, flow and year: value, net mass (tonnes), supplementary quantity where the line has one, China's share of mass and value, the three largest partners by value and by mass |
| `eu_imports_monthly.csv` | Eurostat Comext DS-045409 | EU-27 imports from outside the EU by line and month, with the China-origin part |
| `member_state_flows.csv` | Eurostat Comext DS-045409, each member state's own declarations | Imports (and, for modules, exports) by member state: from outside the EU, from or to other member states, and of Chinese origin; annual 2022 to 2025, monthly for PV wafers in 2026 |
| `installed_capacity_eurostat.csv` | Eurostat nrg_inf_epcrw, update of 9 October 2026 | Installed solar photovoltaic capacity and net additions, MW, EU-27 and Germany |
| `prodcom_selected.csv` | Eurostat PRODCOM DS-059358 and DS-059367, update of 27 November 2026 | Sold production of modules (26112230), cells (26112210), the older photosensitive-device basket (26112240), silicon of 99.99% or more (20132160) and inverters (27115032), with Eurostat's flags and rounding bases |
| `plant_register.csv` | The documents named in each row (Fraunhofer ISE Photovoltaics Report; IEA PVPS national survey reports; company reports; Eurofound; Commission acts) | Plants by stage with status, dates, capacity, output, inputs where stated, and the exact words relied on |
| `aggregate_inventories.csv` | As named in each row | Inventories and survey totals, transcribed; the builder checks the figures of `evidence_inputs.json` against this text |
| `episode_timeline.csv` | As named in each row | Dated prices, estimates, statements and measures of 2022 to 2026, with exact words |
| `parameters.csv` | As named in each row | Technical parameters as published, with year, scope and class |
| `trade_source_stamps.json` | Eurostat | Update stamp of each saved Comext response |
| `filed_2026-11-24_inputs.json` | The study as filed on 24 November 2026 | Inputs of the model of that text, unchanged; read by `solar_flow.py` |

Columns: `tonnes` is net mass as declared; `eur` is the statistical value in euros; `su` is the supplementary
quantity (m² for 70071980, number of items for 85044084; the cell and module lines have none). Shares are of the
period's total.

Two edits are made when the tables are copied:

- **Intra-EU arrivals of bare cells (CN 85414200) are left blank.** In 2025 member states declared 15,544 tonnes of
  cells arriving from other member states against 2,790 tonnes from outside the EU, far above the operating cell
  capacity of the EU; the arrivals are treated as misdeclared (modules declared as cells, or a reporting error) and
  are not used.
- **Rows taken from Fraunhofer's German table of November 2024** say "listed with capacity (status not stated)",
  because the table gives capacity but no status.

PRODCOM flags: `:R` rounded by Eurostat, with the rounding base in `pqntbase` or `pvalbase` (the true value lies
within one base of the figure); `:E` estimated; `:C` confidential.
