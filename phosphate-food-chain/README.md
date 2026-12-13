# Phosphorus entering the EU, 2019 to 2025: rock, acid, fertiliser and Europe's own plants

The [research note](phosphate-food-chain.html) and its [claim register](PRODUCTION.md). Run from the repository root:

    python phosphate-food-chain/record_phosphate.py
    python -m pytest phosphate-food-chain -q

The builder works offline with the standard library. It reads `evidence_inputs.json` (sources, quotations, conversion
factors, plant entries, measures), the tables in [data/](data/README.md), `usgs_2025.csv` and the frozen BACI extract
`out/phosphate_trade.json`, and the templates `article.html.in` and `filed_2026-11-25.html.in` (the note as filed on
25 November 2026). It writes `out/phosphate_chain.json` and `phosphate-food-chain.html`. It stops with a plain message
when a sentence on the page no longer matches the numbers.

To refresh `data/` from a newer download, run `python -I phosphate-food-chain/pull_research_tables.py <folder>` on a
folder holding the parsed series (it reads outside the repository and is not run by the site build), then rebuild and
read the messages. `fetch_phosphate_data.py` refreshes the two snapshots of the filed note (`out/phosphate_comext.json`,
`out/phosphate_faostat.json`); `extract_baci.py` made the BACI extract and is not re-run.

## Calculations

- **P2O5 of a customs line.** Phosphoric acid (2809 20 00) and the lines of heading 3103: the kg of P2O5 declared at
  import (measured). Rock (2510 10 00, 2510 20 00): each origin's tonnes times the USGS national grade of that origin
  (P2O5 content over gross output, latest year not after the trade year); origins absent from the USGS table at FAO's
  30%; rock declared as Lebanese at the Syrian grade. DAP, MAP, NPK, NP, PK: tonnes times FAO's default factor
  (46%, 52%, 15%, 20%, 20%). All but the measured lines are Modelled.
- **Range.** One factor at a time: MAP 46% to 52%, NPK 10% to 20%, NP 15% to 25%, PK 10% to 30%; rock at FAO's flat 30%.
- **Share mined outside the EU.** (rock + acid + finished imports) / (Finland's mine output + those imports), all in
  P2O5, for years where USGS gives Finland's P2O5 (2019 to 2023). For 2024 and 2025, Modelled with Finland at its
  2019 to 2023 low and high.
- **Rock import dependence.** Rock imports / (Finland's mine output + rock imports - rock exports), P2O5.
- **FAOSTAT ratio.** (imports - exports) / (production + imports - exports), with production from the EU-27 series and
  trade from the EU-27 excluding trade between members.
- **Origin shares in P2O5.** Each origin's P2O5 summed over the three stages, divided by the total.
- **Farm use.** Eurostat tonnes of P summed over the 25 member states that report every year from 2019 (Cyprus and
  Malta left out); P2O5 = P / 0.4364.
- **Charts.** Inline SVG drawn by the builder from the same numbers.

## What the files are not

The customs figures are declared net mass by declared origin of the good; they do not trace the rock inside imported
acid or fertiliser. PRODCOM is sold production; acid and rock used on the same site are not in it. Prices are world
benchmarks, not European delivered prices.
