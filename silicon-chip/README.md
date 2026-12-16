# From silicon to chips

This Critical Materials Atlas study compares silicon metal, electronic-grade
polysilicon, blank silicon wafers and front-end chip fabrication. The first
edition is of 24 November 2026; it was rebuilt on 13 December 2026 around
Europe's own trade, production and plants. The revision of 16 December 2026
adds the documented sourcing links of the chain, the buyer surveys of trade
cases, trade by member state, month and customs procedure, and the finest
customs codes. The [claim and source
register](PRODUCTION.md) records the definitions, calculations and limits, and the corrections of a second
reading made on the same day.

## What the builder reads and writes

`record_semiconductor.py` runs offline from files in this folder:

| Reads | Writes |
|---|---|
| `article.html.in` (the page as a `string.Template`) | `silicon-chain.html` |
| `data/eu_trade.json`, `data/prodcom.json` (Eurostat) | `out/semiconductor_chain.json` |
| `data/plant_register.csv`, `data/usgs_silicon_metal.csv` | `out/semiconductor_tables.zip` |
| `evidence_inputs.json` (sources, quotations, transcribed figures) | |
| `out/silicon_stages.json` (archived world customs extract) | |
| `data/sourcing_links.json` (documented sourcing links, with the schema in its `definitions`) | `three_layers` block of `out/semiconductor_chain.json` |
| `data/sourcing_evidence.json` (trade-remedy texts, specifications, technical reports) | |
| `data/silicon_trade_monthly.json`, `data/mirror_exports.json` (monthly trade; exporters' records) | |
| `data/code_resolution.json` (finest customs codes in five schedules) | |

The sourcing section is computed by `sourcing_section.py`, a module the builder imports; it does nothing when
run on its own.

It stops with a plain message when a sentence would no longer match the numbers
(for example if the EU stopped being a net exporter of polysilicon, if Japan were
no longer the leading origin of non-solar doped silicon, or if the Modelled range
were out of order).

## Calculations, one line each

- Shares: an origin's mass (or value) divided by the line's extra-EU imports in the same period.
- Value per kg: statistical value divided by net mass.
- Net exporter: extra-EU exports minus extra-EU imports under the same line.
- 2026 split: CN 3818 00 11 and CN 3818 00 19, January to September 2026, summed over months.
- Modelled photovoltaic share of 2025 doped silicon: for each origin, its 2026 ratio of CN 3818 00 11 mass to the mass of both lines, times its 2025 mass under CN 3818 00 10; origins with no 2026 trade take the EU-wide ratio. Range, one assumption at a time: only Italy's China-origin mass; all China-origin mass; one EU-wide ratio.
- Twelve-month windows around 1 August 2023: August 2022 to July 2023 and August 2023 to July 2024.
- METI stock in days: year-end stock of 300 mm and larger wafers divided by the year's production, times 365.
- IEA PVPS remainder: total polysilicon production minus production for solar cells, both as published (rounded).
- Fab-capacity changes: sums and differences of the SIA/BCG Exhibit 7 shares.
- Annual trade by member state: the monthly files summed by calendar year; the last period runs from January to the last month in which the usual number of member states report. The United Kingdom is counted as outside the EU-27 in every month, as in the annual table (the monthly files record it as a member state until January 2020).
- Two readings of one record: for every full year before the last, the monthly sum must equal the annual table to the kilogram; for the last full year the difference must equal the revision recorded in `data/sourcing_evidence.json` (`comext_revision_2025`), or the builder stops.
- The regulation's Table 3 against the monthly files: the files' mass under inward processing and outside it, each rounded up to the tonne, must equal the two printed parts, whose sum is the printed total.
- Germany's China-origin imports: the last month with mass under inward processing, and the lowest full year; the builder stops if the yearly fall from the first year to the lowest no longer holds.
- Plants that state a polysilicon or electronics use: rows of `plant_statements` not marked `counted: false`.
- Share under inward processing: mass declared under statistical procedure 2 divided by the origin's mass in the same period.
- The regulator's bound: half of the 17,771 t imported from China under inward processing in July 2020 to June 2021 (Regulation (EU) 2022/1394, recital 272 and Table 3).
- Modelled share of the bound in Wacker's need: the bound divided by 70,000 t / 0.30 and by 70,000 t / 0.25 (annual report 2021).
- Mirror gap: Norway's reported exports to Germany minus Germany's recorded imports of Norwegian origin, same year.
- Layer 3 counts: links of `data/sourcing_links.json` with `europe` true, by stage; "named" excludes the relations "origin not stated" and "customers not named".

## Rebuild and view

```text
python silicon-chip/record_semiconductor.py
python -m pytest silicon-chip -q
python -m http.server 8765
```

Open [the local study](http://localhost:8765/silicon-chip/silicon-chain.html).
The trade tables are refreshed by `fetch_comext_silicon.py` and
`pull_comext_tables.py`, and the monthly tables by `fetch_comext_bulk_silicon.py`
and `pull_silicon_sourcing.py` (see [data/README.md](data/README.md)); the site
build runs none of them. With the original BACI archives available,
`python silicon-chip/extract_baci.py` rebuilds the world trade context.
`record_iea_pv.py` maintains the separate solar evidence.

## Download the evidence tables

The [CSV bundle](out/semiconductor_tables.zip) contains the fab-capacity
shares, operating capacity by chip type, world wafer shipments, the polysilicon
supplier list, the world customs context, EU trade by origin for every line the
page reads, the 2026 doped-silicon lines by origin and member state, the
plant register, the sourcing links and the silicon-metal imports of every
member state by origin and year, with a source index and a readme.
