# Batteries: build and methods

Evidence review dated 13 December 2026. The [study](battery-chain.html) is written by `record_battery.py` from the
records in [data/](data/README.md) and the source figures in [evidence_inputs.json](evidence_inputs.json).

## Reproduce the study

From the repository root:

```text
python battery-chain/record_battery.py
python -m pytest battery-chain -q
```

The builder reads `evidence_inputs.json`, `data/*.csv`, `data/*.json`, `article.html.in`, the filed release
(`filed_2026-11-24.html.in`, `filed_2026-11-24_inputs.json`, `followup_inputs.json`) and the frozen world trade extract
`out/battery_trade.json`. It writes `battery-chain.html` and `out/battery_chain.json`. It runs offline and stops with a
plain message when a sentence of the page would no longer match its numbers (for example, if imports of Chinese
artificial graphite had not been lower in September to November 2023 than a year earlier, or if Poland and Hungary
were no longer the leading declarants of NMC cathode material).

To refresh the customs and production tables, fetch the Comext responses again (dataset DS-045409, the lines listed in
`data/README.md`), tidy them into `comext_long.csv` and run
`python battery-chain/pull_battery_data.py <folder with comext_long.csv>`.

## Calculations, one line each

- Shares of mass and value: China's kg (or EUR) over the extra-EU total of the same line and period.
- Value per kilogram: EUR over kg of the same line and period.
- Member-state shares: the member state's kg over the EU extra-EU kg of the line (the lithium lines list ten member states).
- Share of an old basket held by a new line: kg of the new line over kg of the new line plus its residual twin, January to September 2026.
- Basket estimate for 2025 (Modelled): 2025 kg of the old residual times that share, rounded to 100 tonnes.
- Material per kWh: material mass share over pack specific energy (GREET 2023), material kg over pack kWh (GREET 2020), coating grams over cell Wh (teardown).
- Per saleable kWh (Modelled): GREET 2020 value divided by the cost model's cell yield for 2023 and 2026.
- Qualification spans: whole months between the first and last dated milestones of a case.
- Episode windows: sums of monthly kg of Chinese origin over September to November and December to May, against the same months a year earlier.
- GWh in imported cars (Modelled): units times 55 and 70 kWh (battery-electric) or 20 and 25 kWh (plug-in hybrid).
- GWh in imported accumulators (Modelled): tonnes times 144.0 to 268.0 Wh per kg.
- GWh-equivalent of imported NMC and low-ash graphite (Modelled): tonnes divided by the lowest and highest kg per kWh in the content table.

## Qualification follow-up

Added 24 November 2026 and now part of the filed release. The [follow-up inputs](followup_inputs.json) pin the
supplier and customer disclosures, evidence classes and sensitivity settings. The calendar begins in the month of the
sample for the timing case. The earliest month in the supplier's guided sales window gates replacement of graphite
alone. Guidance is subject to qualification. The other inputs remain hypothetical. The gradual case multiplies the
original qualified monthly volume by the specified profile starting in its first eligible month. Once at full ramp the
volume is held there. `test_replacement_model.py` regenerates the filed model results from
`filed_2026-11-24_inputs.json` and `followup_inputs.json` and checks balances, carryover, eligibility gates, recovery
timing and the filed losses; the results are in the `filed_2026_11_24` section of `out/battery_chain.json`.

## Check of the follow-up, 25 November 2026

Arithmetic re-done and, where the follow-up added Eurostat extracts, the extracts downloaded again and matched byte
for byte. Outside claims checked against their sources; none wrong. Model tests pass where present.
