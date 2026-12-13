# Notes

The interpretation of 24 November 2026, a monthly model of two hypothetical EU cell lines with assumed sourcing
shares, stocks and qualification lags of 3 to 5 months, is superseded by the evidence review of 13 December 2026, which
reads Europe's own imports, production, plants, material content and qualification records. The model and its text are
kept as a filed release for reproduction (`replacement_model.py`, `replacement_followup.py`,
`filed_2026-11-24_inputs.json`, `filed_2026-11-24.html.in`).

## Traps for whoever rebuilds this

- CN 3801 10 00 ended on 31 December 2025; from 2026 add 3801 10 10 and 3801 10 90. CN 2841 90 85 and 2842 90 80
  ended too; NMC and LFP have lines of their own from 2026. CN 8507 60 00 ends on 31 December 2026 (cells split from 2027).
- The low-ash graphite line does not say "anode"; the anode reading is an inference.
- LFP imports of 2026 are almost all in one month (August); do not annualise.
- The two lithium lines in `importers.csv` hold the ten leading member states only; shares use the EU total.
- PRODCOM 2025 uses new codes (27202430 for accumulators, no quantity); 2025 is not comparable with 2024.
- `out/battery_trade.json` is written by the shared world-trade builder; its code descriptions are overridden on the page.
- Two capacities for SK On Komarom 2 are reported (10 and 10.3 GWh); the sum on the page uses 10.
