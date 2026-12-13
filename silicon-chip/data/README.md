# Data tables of the silicon-to-chip study

Read by `record_semiconductor.py`. Written on 13 December 2026.

| File | What it holds | Source | Made by |
|---|---|---|---|
| `eu_trade.json` | EU-27 trade with countries outside the EU by CN8 line: annual 2017-2025 imports and exports with up to 15 partners (declared origin for imports, destination for exports), importing member states 2024-2025 for the stage lines, monthly January 2021 to September 2026 totals and China-origin cells, the two 2026 doped-silicon lines by origin and member state, and HS 8542 for 2024-2025. Net mass in kg (published in 100 kg) and statistical value in EUR. | Eurostat Comext DS-045409, update of 13 November 2026 | `pull_comext_tables.py` from the responses saved by `fetch_comext_silicon.py` |
| `prodcom.json` | Sold production for PRODCOM codes 20132170 (silicon under 99.99%), 20132160 (silicon of 99.99% or more), 20595300 (doped elements and compounds, to 2024), 20595310 and 20595320 (doped silicon and other, from 2025), EU-27 and countries, with Eurostat's flags and rounding bases | Eurostat PRODCOM DS-059358 (2019-2024) and DS-059367 (2025) | same |
| `plant_register.csv` | Plants in Europe by stage: operator, place, status with date, capacity and output where published, class, source id (see `../evidence_inputs.json`) | company filings, Commission decisions, official statistics | transcribed by hand from documents saved on 13 December 2026 |
| `usgs_silicon_metal.csv` | Silicon-metal output by country, thousand tonnes, 2024 and 2025 | USGS Mineral Commodity Summaries 2026, Silicon | transcribed by hand |

Lines read: CN 2804 69 00, 2804 61 00, 3818 00 10 (to 2025), 3818 00 11 and 3818 00 19 (from 2026), 3818 00 90,
8112 92 89, 8112 92 95, 2804 29 90, 2811 11 00, 2812 90 00, 2825 60 00, and HS 8542.

Partners whose code is a member state, the intra-EU special codes and aggregates other than the extra-EU total are
left out. Partners with no named country (codes QP to QZ) are kept apart in `unnamed`.

To refresh, from the repository root, with a folder outside the repository for the raw responses:

```text
python silicon-chip/fetch_comext_silicon.py RAW_FOLDER
python silicon-chip/pull_comext_tables.py RAW_FOLDER
python silicon-chip/record_semiconductor.py
```
