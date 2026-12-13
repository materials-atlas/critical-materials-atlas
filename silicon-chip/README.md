# From silicon to chips

This Critical Materials Atlas study compares silicon metal, electronic-grade
polysilicon, blank silicon wafers and front-end chip fabrication. The first
edition is of 24 November 2026; it was rebuilt on 13 December 2026 around
Europe's own trade, production and plants. The [claim and source
register](PRODUCTION.md) records the definitions, calculations and limits.

## What the builder reads and writes

`record_semiconductor.py` runs offline from files in this folder:

| Reads | Writes |
|---|---|
| `article.html.in` (the page as a `string.Template`) | `silicon-chain.html` |
| `data/eu_trade.json`, `data/prodcom.json` (Eurostat) | `out/semiconductor_chain.json` |
| `data/plant_register.csv`, `data/usgs_silicon_metal.csv` | `out/semiconductor_tables.zip` |
| `evidence_inputs.json` (sources, quotations, transcribed figures) | |
| `out/silicon_stages.json` (archived world customs extract) | |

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

## Rebuild and view

```text
python silicon-chip/record_semiconductor.py
python -m pytest silicon-chip -q
python -m http.server 8765
```

Open [the local study](http://localhost:8765/silicon-chip/silicon-chain.html).
The trade tables are refreshed by `fetch_comext_silicon.py` and
`pull_comext_tables.py` (see [data/README.md](data/README.md)); the site build
runs neither. With the original BACI archives available,
`python silicon-chip/extract_baci.py` rebuilds the world trade context.
`record_iea_pv.py` maintains the separate solar evidence.

## Download the evidence tables

The [CSV bundle](out/semiconductor_tables.zip) contains the fab-capacity
shares, operating capacity by chip type, world wafer shipments, the polysilicon
supplier list, the world customs context, EU trade by origin for every line the
page reads, the 2026 doped-silicon lines by origin and member state, and the
plant register, with a source index and a readme.
