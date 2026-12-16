# Data tables of the silicon-to-chip study

Read by `record_semiconductor.py`. Written on 13 December 2026.

| File | What it holds | Source | Made by |
|---|---|---|---|
| `eu_trade.json` | EU-27 trade with countries outside the EU by CN8 line: annual 2017-2025 imports and exports with up to 15 partners (declared origin for imports, destination for exports), importing member states 2024-2025 for the stage lines, monthly January 2021 to September 2026 totals and China-origin cells, the two 2026 doped-silicon lines by origin and member state, and HS 8542 for 2024-2025. Net mass in kg (published in 100 kg) and statistical value in EUR. | Eurostat Comext DS-045409, update of 13 November 2026 | `pull_comext_tables.py` from the responses saved by `fetch_comext_silicon.py` |
| `prodcom.json` | Sold production for PRODCOM codes 20132170 (silicon under 99.99%), 20132160 (silicon of 99.99% or more), 20595300 (doped elements and compounds, to 2024), 20595310 and 20595320 (doped silicon and other, from 2025), EU-27 and countries, with Eurostat's flags and rounding bases | Eurostat PRODCOM DS-059358 (2019-2024) and DS-059367 (2025) | same |
| `plant_register.csv` | Plants in Europe by stage: operator, place, status with date, capacity and output where published, class, source id (see `../evidence_inputs.json`) | company filings, Commission decisions, official statistics | transcribed by hand from documents saved on 13 December 2026 |
| `usgs_silicon_metal.csv` | Silicon-metal output by country, thousand tonnes, 2024 and 2025 | USGS Mineral Commodity Summaries 2026, Silicon | transcribed by hand |
| `sourcing_links.json` | Documented sourcing links of the chain: buyer, seller or origin, product, stage, relation, period, share or volume as stated, the words of the source, locator, class of evidence, and flags for a plant in Europe and for a Chinese seller, origin or owner. Its `definitions` block defines every field and class | company reports and releases, trade-remedy texts, press reports, each listed in the file's `sources` | transcribed by hand from documents opened on 13 and 16 December 2026; every quotation checked by script against the saved text |
| `sourcing_evidence.json` | Figures and quotations from the EU's anti-dumping regulations on silicon, the US International Trade Commission's silicon metal reports, producers' specifications and technical reports; published grade limits; plants that state a polysilicon or electronics use (`counted: false` marks a plant listed and not counted); the US Commission's five final determinations; the revision of 2025 between the two readings of Comext (`comext_revision_2025`) | listed in the file's `sources` | transcribed by hand on 16 December 2026 |
| `silicon_trade_monthly.json` | EU-27 and every member state: imports from outside the EU of CN 2804 69 00 and 2804 61 00 by declared origin, month by month from January 2019, net mass in kg and value in EUR, with the mass under inward processing; EU exports by destination; each member state's arrivals from other member states by member state of consignment. The United Kingdom is counted as outside the EU-27 in every month, as in Eurostat's EU27_2020 aggregate; the monthly files record its trade as trade between member states until January 2020 | Eurostat Comext, monthly bulk files `full_v2_YYYYMM`, read on 16 December 2026 | `pull_silicon_sourcing.py` from the rows kept by `fetch_comext_bulk_silicon.py` |
| `mirror_exports.json` | Exports of silicon by destination, monthly from January 2019: Norway (both lines, kg and NOK) and Brazil (NCM 2804.69.00, kg and USD FOB; destination names as published, in Portuguese) | Statistics Norway, table 08799; Brazil, Comex Stat | `pull_silicon_sourcing.py` from the saved responses |
| `code_resolution.json` | The finest public split of each customs line the study uses in the EU, US, Japanese and Chinese schedules for 2026 (and Norway and Brazil for silicon metal): code, legal text, what the line still mixes, class of source; a summary and six verdicts | the schedules listed in the file's `sources`; China's ten-digit codes from a commercial mirror, marked | transcribed on 16 December 2026 |

Lines read: CN 2804 69 00, 2804 61 00, 3818 00 10 (to 2025), 3818 00 11 and 3818 00 19 (from 2026), 3818 00 90,
8112 92 89, 8112 92 95, 2804 29 90, 2811 11 00, 2812 90 00, 2825 60 00, and HS 8542.

Partners whose code is a member state, the intra-EU special codes and aggregates other than the extra-EU total are
left out. Partners with no named country (codes QP to QZ) are kept apart in `unnamed`.

The monthly files need the `py7zr` package and about 45 MB of download for each month; the script keeps only the
two silicon lines. The dissemination interface answered monthly member-state queries with a gateway time-out on
16 December 2026, which is why the bulk files are used. The responses of Statistics Norway and Comex Stat are
fetched by hand (two POST requests, no key) and saved under `mirror/` in the raw folder:

```text
python silicon-chip/fetch_comext_bulk_silicon.py RAW_FOLDER 201901
python silicon-chip/pull_silicon_sourcing.py RAW_FOLDER
```

To refresh, from the repository root, with a folder outside the repository for the raw responses:

```text
python silicon-chip/fetch_comext_silicon.py RAW_FOLDER
python silicon-chip/pull_comext_tables.py RAW_FOLDER
python silicon-chip/record_semiconductor.py
```
