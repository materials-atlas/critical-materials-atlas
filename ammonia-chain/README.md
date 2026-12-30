# Ammonia and nitrogen fertilisers: methods and rebuild

The study asks where the European Union gets the nitrogen for its fertilisers and its chemical industry, who supplies
it and owns the plants that ship it, and what the public record shows of EU production since gas prices rose in 2021.
Page: `ammonia-chain.html` (address `ammonia-chain/ammonia-chain`).

## Rebuild

From the repository root, offline:

    python ammonia-chain/record_ammonia.py
    python -m pytest ammonia-chain -q

`record_ammonia.py` reads `evidence_inputs.json`, the tables in `data/` (through `chain_data.py`), `article.html.in`
and the frozen world extract `out/ammonia_trade.json`; it writes `out/ammonia_chain.json` and `ammonia-chain.html`.
It stops with a plain message when a sentence of the page would no longer match the numbers.

The Eurostat and price tables are refreshed by hand, with the network (raw answers are kept outside the repository):

    python ammonia-chain/fetch_ammonia_eu.py --cache RAW_FOLDER --last 2026-11
    python ammonia-chain/pull_ammonia_eu.py RAW_FOLDER
    python ammonia-chain/pull_prices.py PRICE_FOLDER

The reference tables (`documents.json`, `ets_ammonia.json`, `plants.json`, `plant_events.json`, `ownership.json`,
`sourcing_links.json`, `measures.json`, `customs_lines.json`, `specs.json`, `factors.json`, `references.json`) are
transcriptions of documents read on 28 December 2026; each record names its document, locator and class of evidence.

## Files

| File | What it is |
|---|---|
| `record_ammonia.py` | builder: checks, tables, charts, page, out JSON |
| `chain_data.py` | loading of the tables and the product groups (no HTML, no writing) |
| `article.html.in` | page text as a template |
| `evidence_inputs.json` | page text parameters, nitrogen factors and scenarios, gas use, the earlier page's claims, extra sources |
| `data/` | derived tables (see `data/README.md`) |
| `fetch_ammonia_eu.py`, `pull_ammonia_eu.py`, `pull_prices.py` | Eurostat and price downloads and derivation, run by hand |
| `test_record_ammonia.py` | tests |
| `PRODUCTION.md` | claim register |
| `out/ammonia_chain.json` | evidence and calculations, with the `chokepoint` block and `three_layers` |
| `out/ammonia_trade.json` | frozen world trade by value (CEPII BACI), unchanged |
| `library.md`, `library.html` | the earlier source library, kept as a dated record |

## Calculations, one line each

- Product groups: sums of customs lines as listed in `chain_data.GROUPS` (legal texts in `data/customs_lines.json`);
  urea 3102 10 10 to 2024 and 3102 10 12, 15, 19 from 2025, with 3102 10 90.
- Nitrogen of heading 3102: the supplementary quantity, kilograms of nitrogen, that importers declare (Eurostat).
- Nitrogen of ammonia: mass times 0.82244 (formula NH3; producer specification 82.0% for the low value).
- Nitrogen by origin: declared nitrogen of heading 3102 plus ammonia at its formula share, by declared origin.
- Share of imports: an origin's declared mass (or nitrogen) over the EU-27 imports from outside the EU of the same
  group and year.
- Apparent use of straight nitrogen fertilisers: PRODCOM sold production of ten lines of class 20.15 (kilograms of
  nitrogen) plus imports less exports of heading 3102 (declared nitrogen); the rounding bases of the PRODCOM figures
  flagged ":R" are summed and printed as a margin. Import share = imports over apparent use; "with ammonia" adds the
  nitrogen of imported ammonia (less exported ammonia) to the denominator and of imported ammonia to the numerator.
- Registry activity: verified emissions of installations whose main activity code is 41 (production of ammonia),
  EU-27, summed by year; average of 2019-2021 as the base. Per site: all installations joined to the site in
  `data/plants.json` (some carry other units). Signal = 2025 against the 2019-2021 average.
- Check of the registry signal: verified emissions per tonne of ammonia at the sites where the company publishes
  output (Yara's quarterly figures summed by year).
- Modelled gas cost of a tonne of ammonia: 32 GJ (28 and 41 for the range) times the World Bank's monthly European
  gas price in US dollars per million British thermal units, divided by 1.055056 GJ per MMBtu and by the ECB's monthly
  US dollar rate. Compared with the value per tonne of EU-27 ammonia imports from outside the EU in the same month
  (months with more than 1,000 tonnes).
- Tariff thresholds of Regulation (EU) 2025/1227: imports from Russia and Belarus of heading 3102 and of 3105 20,
  30, 40, 51, 59 and 90, summed over each tariff year (July to June), from the monthly record.
- UAN review period (July 2023 to June 2024): monthly imports summed by origin, set beside the regulator's table.
- Nitrogen inside goods (Modelled): mass times the factor of `evidence_inputs.json`; compound fertilisers on a low,
  central and high set, one line moved at a time; feed on two nitrogen-to-protein factors.
- Capacity by status: sites with a stated ammonia capacity plus closed units with a stated capacity, summed by the
  status of the document read.
