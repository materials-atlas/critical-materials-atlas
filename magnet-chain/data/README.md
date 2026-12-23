# Data tables of the magnet study

Small derived tables used by `record_magnet.py`. The tables of the goods section and of 2025 sold production were
built on 16 December 2026 by the two `fetch_*.py` scripts named below; the others were built on 11 December 2026
from official statistics downloaded that day. The page computes its figures from these files; nothing here is typed
by hand except `goods_factors.json`, whose every figure names its source.

| File | Source | What it holds |
| --- | --- | --- |
| `model_inputs.json` | Published compositions and shares, each with its source and page | Inputs of the Modelled estimate of rare-earth elements inside the imports |
| `china_output_by_type.csv` | Association figures relayed by a ministry notice or by company filings | China's output of sintered NdFeB, bonded NdFeB and samarium-cobalt magnets, 2020 to 2022 |
| `goods_lines.csv` | Eurostat Comext DS-045409, update of 16 December 2026; script `fetch_comext_goods.py` | One row per customs line of the goods section: good, CN8 code, Eurostat's description, whether a unit count is published, first and last period with data |
| `goods_imports.csv` | The same | EU-27 imports from outside the EU by customs line, period (2019 to 2025 and the months of 2026 summed) and declared origin: `units` (supplementary quantity), `kg` (declared net mass), `eur`. The eight largest origins of each line and period are named, the rest are one row `other`; `all outside the EU` is the published total |
| `goods_monthly.csv` | The same | By month from January 2019, for the goods whose series is kept: all origins outside the EU, and China |
| `goods_memberstates.csv` | The same, reporters = member states | By good and member state of declaration (`importer`), 2024 and 2025: all origins outside the EU, and China |
| `goods_latest_months.csv` | The same | For the four groups of cars, the months of the latest year by customs line and declared origin. The builder checks these provisional counts month by month |
| `goods_cars_memberstates.csv` | The same, reporters = member states | For the four groups of cars, each member state's cell for China and for all origins outside the EU, 2019 to 2025. The builder uses the cells heavy enough to be cars to count the cars declared from China by mass |
| `goods_meta.json` | The same | Dataset update stamp and last month of the four tables above |
| `goods_factors.json` | The sources named in each entry (keys of `evidence_inputs.json`) | Magnet mass per unit or per tonne of each good, share of units with rare-earth magnets, class of the evidence, limits, alternatives; the wind scenario; the goods without a factor |
| `prodcom_2025.csv` | Eurostat PRODCOM DS-059367, update of 15 December 2026; script `fetch_prodcom_2025.py` | Sold production of 2025: metal magnets, rare-earth compounds and rare-earth metals |
| `memberstates_china.csv` | Eurostat Comext DS-045409, reporters = member states | Imports under CN 8505 11 10 with China as origin, by member state |
| `exports_by_destination_2025.csv` | Eurostat Comext DS-045409, flow 2 | EU-27 exports under CN 8505 11 10 by destination, 2025 |
| `statements_selected.csv` | The documents named in each row | Dated statements on the 2025 licensing, quoted exactly |
| `estonia_rare_earth_trade_annual.csv`, `estonia_rare_earth_trade_monthly.csv` | Eurostat Comext DS-045409, reporter Estonia, HS 2846 and HS 2805 30 | Estonia's trade in rare-earth compounds and metals by partner |
| `prodcom_selected.csv` | Eurostat PRODCOM DS-059358 | Sold production: metal magnets, rare-earth compounds and rare-earth metals |
| `rare_earth_metal_imports_selected.csv` | Eurostat Comext DS-045409, HS 2805 30 by CN8 line | Imports of rare-earth metal by member state and origin |
| `estonia_85051990_exports.csv` | Eurostat Comext DS-045409, reporter Estonia, CN 8505 19 90 | Estonia's exports under a neighbouring magnet line to three member states, one row a month with the destinations as columns |
| `uk_alloy_exports_hmrc.csv` | HMRC overseas trade statistics | UK exports under CN 7202 99 80 to Germany and Finland |
| `germany_alloy_from_uk_comext.csv` | Eurostat Comext DS-045409, reporter Germany, CN 7202 99 80, monthly cells at EUR 20 per kg or more | Germany's imports from the United Kingdom under the ferro-alloy line, the mirror of the HMRC series; one row a month |
| `magnet_exports_selected_member_states.csv` | Eurostat Comext DS-045409 | Exports under CN 8505 11 10 by Germany, Finland and Estonia |
| `estonia_feed_monthly.csv` | Eurostat Comext DS-045409, update of 16 December 2026, reporter Estonia, flow imports; script `fetch_comext_estonia_feed.py` | One row per month, product and partner: HS 2846 and CN 2846 10 00 from Russia and from outside the EU, January 2022 to October 2026; HS 2846 and HS 2805 30 with its CN8 lines from every partner, January 2024 to October 2026; CN 7202 99 80 and the magnet lines from China, Viet Nam, Thailand and outside the EU. `kg` net mass, `eur` customs value. Cells without mass or value are not written |
| `estonia_feed_annual.csv` | The same, annual | HS 2846 and HS 2805 30 by partner, 2017 to 2025, net mass |
| `estonia_feed_meta.json` | The same | Dataset update stamp, last month, product labels and the four queries as sent |

Flags in PRODCOM: `:E` estimated, `:R` rounded by Eurostat, `:C` confidential. Tonnes in customs data are net mass
of the product as declared.

In the goods tables an empty cell means that Eurostat published no figure; it is never a zero. `magnet_t` figures are not stored: the builder computes them from `goods_imports.csv` and `goods_factors.json`.
