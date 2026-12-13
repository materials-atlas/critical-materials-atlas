# Data of the antimony note

Small tables read by `record_antimony.py`. Made on 13 December 2026.

| File | What it holds | Source | Made by |
| --- | --- | --- | --- |
| `eu_trade.json` | For eight CN lines (2617 10 00, 2825 80 00, 8110 10 00, 8110 20 00, 8110 90 00, 2830 90 11, 2620 91 00, 7801 91 00): EU-27 imports from outside the EU by year and declared origin (2019 to 2025; 2026 January to September), exports to outside the EU (2019 to 2025), each member state's imports by origin and exports, and monthly EU totals. kg and EUR. | Eurostat Comext DS-045409, update of 13 November 2026 | `fetch_antimony_comext.py`, `pull_antimony_tables.py` |
| `eu_monthly.csv` | EU-27 imports from outside the EU by month and declared origin, the same eight lines, January 2019 to September 2026 (columns cn8, month, origin, kg, eur). | as above | `pull_antimony_tables.py` |
| `members_monthly.csv` | Each member state's imports from outside the EU by month and declared origin, unwrought metal and oxides, January 2023 to September 2026 (columns cn8, month, importer, origin, kg, eur). | as above | `pull_antimony_tables.py` |
| `prodcom.json` | Sold production of antimony oxides (20.12.19.75, then 20.12.13.07), unwrought antimony (24.45.30.45) and antimony ore (07.29.19.45, then 07.29.09.45), EU-27 and member states, 2019 to 2025, with Eurostat's flags. | Eurostat PRODCOM DS-059358 (update of 20 October 2026) and DS-059367 (update of 27 November 2026) | `pull_antimony_tables.py` |
| `plants.json` | Register of plants in the EU: operator, place, stage, status, capacity, output, feed, sources. | USGS Minerals Yearbook 2024 country chapters, company releases and reports, BRGM, Commission CRMA selections | transcribed by hand, 13 December 2026 |
| `parameters.json` | Content factors, recycling indicators, world mine capacity and dated statements around the controls, with exact quotations and classes. | USGS, European Commission, REACH chemical safety report, peer-reviewed review, Campine | transcribed by hand, 13 December 2026 |

Origin is the declared origin of the good, not of its inputs. Weights are net mass of the product, not antimony
content. Eurostat's extra-EU total and the sum of the named origins differ by 0.05% in 2020 and 2021 for oxides;
the tables keep both as published. The raw responses are not in the repository.

To refresh, from the repository root, with a cache folder outside the repository:

    python antimony-chain/fetch_antimony_comext.py --cache DIR --last YYYYMM
    python antimony-chain/pull_antimony_tables.py --cache DIR --last YYYYMM
    python antimony-chain/record_antimony.py
