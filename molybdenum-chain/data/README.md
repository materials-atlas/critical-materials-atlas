# Data tables of the molybdenum study (16 December 2026)

Each file is read by `record_molybdenum.py`. Files marked *pulled* are written by `pull_eu_molybdenum.py` from
Eurostat downloads kept outside the repository (made by `fetch_eu_molybdenum.py` and
`fetch_comext_bulk_molybdenum.py`); files marked *transcribed* were copied by hand from the source named in each row or
below, and every figure in them was checked against the saved document.

| File | What it holds | Source | How made |
|---|---|---|---|
| `eu_trade_annual.csv` | EU-27 imports and exports with countries outside the EU, by CN8 line (the eleven molybdenum lines), year (2019 to 2025) and partner country (`country`: origin for imports, destination for exports): `kg` (net mass of product) and `eur` (statistical value). The row `Extra-EU total` is Eurostat's total; named countries add up to it. Ferromolybdenum (7202 70 00) imports are the steel alloying metals study's rows, unchanged. | Eurostat Comext DS-045409, update of 16 December 2026 (ferromolybdenum imports: update of 13 November 2026) | pulled |
| `eu_imports_by_member_state.csv` | The same imports by importing member state (`importer`) and origin, with each member's `Extra-EU total`. Ferromolybdenum: 2021 to 2025, from the steel study. | same | pulled |
| `eu_exports_by_member_state.csv` | Exports to outside the EU by member state (`exporter`). | same | pulled |
| `eu_monthly_imports.csv` | Monthly imports from outside the EU, January 2019 to September 2026, by line: EU-27 rows by origin (origins under 1% of a line's mass over the window summed as `Other origins`; China always kept) and member-state rows for the extra-EU total and China. The United Kingdom is counted as outside the EU in every month (it was a reporting member in the bulk files until January 2020). | Eurostat Comext monthly bulk files (`full_v2_YYYYMM.7z`) generated on 16 December 2026 | pulled |
| `eu_processing_trade.csv` | Trade declared under inward processing (statistical procedure 2) or outward processing (procedure 3), by line, year, flow, member state and partner country, to September 2026. | same bulk files; procedure codes from Eurostat's `STATISTICAL_PROCEDURES.txt` | pulled |
| `eu_goods_trade.csv` | Extra-EU imports and exports in 2024 and 2025 of goods that carry molybdenum inside them, by CN8 and group: high-speed steel (eight CN lines), stainless tubes and pipes, nickel alloys, supported catalysts, metal-bearing residues, other alloy steel (headings 7224 to 7229 without high-speed and electrical steel). Stainless steel headings 7218 to 7223 are read from the steel study's `eu_stainless_trade.csv`. | same bulk files | pulled |
| `prodcom.json` | Sold production, EU-27 and each member state with a published figure, PRODCOM codes 07291925, 07291926, 20121973, 20135120, 24101275, 24453017, 2019 to 2025 (2025 where Eurostat answered), with flags and rounding bases. | Eurostat PRODCOM DS-059358 (to 2024), DS-059367 (2025), update of 15 December 2026 | pulled |
| `pull_versions.json` | The Eurostat update stamps and the span of bulk months used. | — | pulled |
| `europe_inputs.json` | Transcribed figures and exact quotations: content factors and grade sources, the inside-goods factors, SCRREEN and RMIS figures, company figures (Molymet, Freeport-McMoRan, Plansee), and the EU trade-case figures on ferromolybdenum and molybdenum wire. | as named in its `sources` block | transcribed |
| `customs_lines.json` | For each line: CN8 legal text, TARIC subdivisions, US HTS10 with units, Japan's statistical code, China's 10-digit line, and what the line still mixes. | Eurostat CN.txt, TARIC consultation (16 December 2026), US Census import concordance 2026, Japan Customs tariff 1 April 2026, China's 2026 schedule | transcribed |
| `plants.csv` | Plant register: stage, operator, place, products, status, capacity and its basis, output and its basis, feed, class, sources. | company pages and reports, EU trade cases, USGS, RMIS | transcribed |
| `sourcing_links.json` | Documented sourcing links (schema `sourcing-links/1`, as in the silicon study): buyer, seller, relation, period, share, exact quote, source, class of evidence. Links read from trade data carry a `share_value` that the builder checks. | as named in its `sources` block | transcribed |

Columns use `importer`, `origin`, `exporter`, `member_state`, `country`, `kg` and `eur`; no file has both a reporter and
a partner column.

Rebuild the pulled files and the page, from the repository root:

    python molybdenum-chain/fetch_eu_molybdenum.py --cache <folder>
    python molybdenum-chain/fetch_comext_bulk_molybdenum.py <folder> 201901 202610
    python molybdenum-chain/pull_eu_molybdenum.py --cache <folder>
    python molybdenum-chain/record_molybdenum.py
