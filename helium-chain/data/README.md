# Data files of the helium study

Written on 16 December 2026. The builder (`record_helium.py`) reads every file here; it needs no network.

| File | What it holds | Made by |
| --- | --- | --- |
| `eu_trade.json` | Eurostat Comext DS-045409, extra-EU trade of the EU-27 (EU27_2020): CN 2804 29 10 (helium) and 2804 29 90 (neon, krypton, xenon), annual 2017-2025 by origin, with value (euros), net mass (kg) and supplementary quantity (`sup`: cubic metres for these lines); helium imports by declaring member state 2019-2025; monthly helium imports by origin from January 2019 to the latest month; monthly imports by member state (total and from Qatar) from 2024; MRI apparatus (9018 13 00), hard disk drives (8471 70 50, `sup` = number of drives) and electrical apparatus n.e.s. (8543 70 90). Update of 16 December 2026. | `pull_helium_tables.py`, from raw responses fetched by `fetch_comext_helium.py` |
| `prodcom.json` | Eurostat PRODCOM 20.11.11.40 Helium: sold production in cubic metres and euros, 2019-2024 (DS-059358) and 2025 (DS-059367), with Eurostat's flags (`:C` confidential, `:E` estimate, `:R` rounded). Update of 15 December 2026. | `pull_helium_tables.py` |
| `mri_units.json` | Eurostat hlth_rs_medim: MRI units in hospitals and ambulatory providers, number, by country, 2015-2025. Update of 13 July 2026. | `pull_helium_tables.py` |
| `sourcing_links.json` | Documented sourcing links (schema `sourcing-links/1`, as in the silicon-chip study): buyer, seller, origin, stage, relation, period, stated volume, exact quotation, locator, class of evidence. | transcribed from the documents in its `sources` block |
| `eu_reference.json` | Figures and quotations of the SCRREEN helium factsheet (2023), the JRC RMIS helium profile, the JRC material system analysis (reference year 2016), the EU critical raw materials study (2020), Regulation (EU) 2024/1252 (Annex II) and Council Regulation (EU) 2024/1745 (import ban). | transcribed |
| `customs_lines.json` | The finest customs split of helium: HS6, CN8, TARIC10, US HTS10, Japan 9-digit, China 10-digit, the Eurasian code, helium-3. | transcribed from the schedules |
| `europe_register.json` | Helium plants and stores in Europe: extraction, air-separation helium, the Gronau-Epe cavern, transfill centres; output kept apart from capacity. | transcribed |
| `records_2026.json` | Dated statements on the 2026 halt at Ras Laffan and earlier disturbances, quoted exactly, with class. | transcribed |
| `goods_practice.json` | NIST conversion data; helium per MRI magnet as makers state it; the JRC's 900 m3 per machine; goods with no factor; parameters as practice (transport tanks, losses, recovery). | transcribed |

Every quotation in these files was checked against the saved text of its source before use. Raw downloads are kept
outside the repository. No file has both a `reporter` and a `partner` column.

To refresh: `python helium-chain/fetch_comext_helium.py RAW_FOLDER`, then `python helium-chain/pull_helium_tables.py RAW_FOLDER`,
then `python helium-chain/record_helium.py`. The fetch script asks for the monthly member-state data with a short list
of partners, because the full partner list is refused as too large.
