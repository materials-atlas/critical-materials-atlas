# Data-centre deployment study

Evidence review dated 13 December 2026. The [claim register](PRODUCTION.md) gives the
disposition of every claim of the earlier versions and lists the sources opened. The
[article](data-centre-chain.html) carries all findings and tables in its HTML.

## Reproduce the article

From the repository root, offline:

```text
python data-centre-chain/record_data_centre.py
python -m pytest data-centre-chain -q
```

`record_data_centre.py` reads, all inside this folder or the repository:

- `evidence_inputs.json`: sources, transcribed figures and exact quotations (translations marked);
- `data/lines.json`: the 32 CN lines with legal text, validity dates and basket verdict;
- `data/eu_imports.json`: EU-27 imports from outside the EU by line, origin and member state;
- `data/ireland_cso.csv`, `data/eurostat_dc_electricity.csv`, `data/prodcom.json`, `data/lead_times.csv`;
- `out/data_centre_trade.json` (world exports, BACI) and `../out/buildout_study.json` (the Atlas transformer study);
- `deployment_assumptions.json` through `project_readiness.py`, only to keep the superseded schedule on record.

It writes `data-centre-chain.html` and `out/data_centre_chain.json`. It stops with a plain
message when a sentence would no longer match the numbers (for example if the CSO series stops
rising every year, if the Netherlands stops being the largest importer of processing units, or
if a quoted figure changes in `evidence_inputs.json`).

## Calculations, one line each

- Irish share: data-centre GWh divided by all metered GWh, checked against the CSO's rounded share.
- Eurostat sum: member states with a 2024 value, added; called a partial sum, never an EU total.
- Shares of imports: an origin's or member state's euros divided by the EU-27 extra-EU total for the year.
- Value per item: euros divided by the supplementary quantity (number of items) of CN 8471 50 00.
- Twelve-month sums: the latest twelve published months against the twelve before.
- Lead times in weeks: converted to months at 52.18 weeks a year.
- Illustration (Modelled): months from the date of a grid operator's statement to 1 January of the year it names.

## Refreshing the data (network, run by hand; not part of the build)

```text
python data-centre-chain/fetch_comext_lines.py --cache <folder outside the repository>
python data-centre-chain/pull_comext_tables.py --cache <same folder>
python data-centre-chain/pull_records.py --raw <folder of saved downloads>
```

`fetch_comext_lines.py` asks Eurostat's Comext API (no key) for each line in `data/lines.json`.
`pull_comext_tables.py` checks that declared origins add up to the published extra-EU totals
and that member states add up to the EU-27 total. `pull_records.py` copies the CSO, Eurostat,
PRODCOM (from `../europe-own/data/data-centre-chain.json`) and lead-time records into `data/`.

## Superseded

`project_readiness.py` and `deployment_assumptions.json` are the schedule model of
24 November 2026. Its durations had no source; it is kept for the record and is no longer a finding.
