# Electric-vehicle study

Evidence review · revised 13 December 2026 · page `ev-chain.html`, address `https://criticalmaterialsatlas.org/ev-chain/ev-chain`.

## Build

```text
python ev-chain/record_ev.py          # offline; writes ev-chain.html and out/ev_chain.json
python -m pytest ev-chain -q          # tests
```

To refresh the Eurostat cells (network, run by hand, cache outside the repository):

```text
python ev-chain/fetch_ev_records.py --cache DIR
python ev-chain/pull_ev_records.py --cache DIR
```

## What the builder reads and writes

Reads `evidence_inputs.json` (figures and quotations from the sources, with a `sources` block), `data/*.json` and
`data/*.csv` (see `data/README.md`), `out/ev_trade.json` (world trade by value, BACI V202601, unchanged),
`article.html.in` (the page text) and `filed_2026-11-24.html.in` (the page as filed on 24 and 25 November 2026,
kept verbatim). Writes `ev-chain.html` and `out/ev_chain.json` (the record, with the `chokepoint` block for the
site map). `ev_records.py` holds the calculations. The builder stops with a plain message when a sentence of the
page would no longer match the numbers.

Older files kept as filed evidence: `out/comext_audit.json` and `out/ev_import_context.json` (Eurostat snapshots
of 24 November 2026, read by the filed text), `out/ev_chain_filed_2026-11-24.json` (the record of that date,
with its modelled gaps), and their scripts `fetch_comext_audit.py`, `fetch_ev_context.py`, `fetch_iea.py`.

## Each calculation in one line

- Mass class of a cell: units, net mass and value of one member state, one origin (China or all extra-EU) and
  one month; mean mass = kg / units; under 700 kg "light", 700 to 1,200 kg "mixed", 1,200 kg or more "car mass".
  Threshold tests at 600/1,400 and 800/1,000 kg. For origins other than China, each origin's EU-27 monthly cell.
- Mass bound on cars inside light cells: light-cell kg / mean kg of the car-mass cells; light units less that
  number is the least number of lighter vehicles.
- China's share of units (value): China's car-mass units (euros) / (China's + other origins' car-mass units (euros)).
- Value per car: euros / units of the same cells.
- Arrivals per 100 registrations: 100 x China-origin car-mass units / battery-electric (ELC) registrations, EU-27.
- Windows: sums of monthly cells over July 2023 to June 2024, November 2024 to October 2025, October 2025 to
  September 2026, and the Commission's investigation period October 2022 to September 2023.
- Member-state table: car-mass cells of China origin by declaring member state in each window.
- Quota comparison: China-origin units of July to September 2026 under the petrol hybrid and plug-in lines, and
  their ratio to China's first quarterly quota (86,301).
- Bodies (CN 8707 10 10): China-origin cells of 200 kg or more a unit, by member state and year.
- Modelled battery energy: China-origin car-mass units of 2025 x 55, 60 or 70 kWh; plug-in hybrids x 20 or 25 kWh.
- Modelled magnets: (battery-electric units x 0.77 + plug-in hybrid units) x 1.5 kg; one input moved at a time
  (1.0 or 4.0 kg; every battery-electric car on permanent magnets).
