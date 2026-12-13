# Data tables of the rare-earths study

Derived files read by `record_rare_earths.py`. None is a raw download; the Eurostat responses they come from are
kept outside the repository by `fetch_comext_rare_earths.py`, which also writes these files (run it with
`--cache DIR`, a folder outside the repository; `--derive-only` rebuilds the files from a filled cache).

| File | What it holds | Source, date | Written by |
|---|---|---|---|
| `comext_annual_eu.json` | Every eight-digit line of HS 2805 30 and HS 2846, the ore line 2530 90 50, the thorium-ore lines 2612 20 10 and 2612 20 90, and three lines of goods that carry rare earths (8507 50 00, 3206 50 00, 8421 32 00): EU-27 imports and exports by partner country, annual, 2019 to 2025 (each line in the years it was valid). Net mass in kg, value in euros. | Eurostat Comext DS-045409, data updated 13 November 2026, extracted 13 December 2026 | `fetch_comext_rare_earths.py` |
| `comext_annual_member_states.json` | The same rare-earth lines: each member state's imports and exports by partner country, annual, 2019 to 2025. | as above | `fetch_comext_rare_earths.py` |
| `comext_monthly_eu.json` | The same rare-earth lines: EU-27 imports by origin, monthly, January 2019 to September 2026. | as above | `fetch_comext_rare_earths.py` |
| `comext_monthly_member_states.json` | Nine lines (cerium compounds; the lines that hold the elements China licensed in April 2025): each member state's imports by origin, monthly, January 2024 to September 2026. | as above | `fetch_comext_rare_earths.py` |
| `prodcom_rare_earths.json` | Sold production, exports and imports by reporting country, with Eurostat's flags, for PRODCOM codes 20.13.65.00 (to 2018), 20.13.65.10, .20, .50, .80, .85 (compounds by group), 20.13.23.10, .11, .12 (metals) and 38.32.29.03 (secondary raw materials of rare-earth metals). | Eurostat PRODCOM DS-059358 (2015 to 2024, updated 20 October 2026) and DS-059367 (2025, updated 27 November 2026), extracted 13 December 2026 | `fetch_comext_rare_earths.py` |
| `plants.json` | Register of rare-earth plants and projects in Europe by stage, with status, capacity (as each company states it) and output (only where published) kept apart, inputs, and the exact quotations behind each row. | Company documents and European Commission decisions read on 13 December 2026 (one Solvay release saved on 4 December 2026, as solvay.com refused automated requests on 13 December); source keys point to `evidence_inputs.json` | by hand |

Keys: in the trade files a partner is the declared country of origin for imports from outside the EU and the
country of destination for exports; `_extra_eu` and `_intra_eu` are Eurostat's own totals. Member states are
the importer or exporter key in `comext_annual_member_states.json`. Codes are ISO 3166 alpha-2 as Eurostat
uses them; names are in `partner_names`.

Reading the figures: net mass is the weight of the product, not of its rare-earth content, and is published in
units of 100 kg. No supplementary unit is attached to these lines. The EU-27 is one market; trade between member
states is left out of the EU totals. Origin is the origin of the good, not of its inputs. PRODCOM flags: C
confidential, E estimated, R rounded.

Eurostat data are reused under the Commission's reuse policy (CC BY 4.0).
