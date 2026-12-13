# Heat-pump manufacturing, imports and compressor supply

Evidence review rebuilt on 13 December 2026. The [article](heat-pump-chain.html) shows what EU plants
produce, what the EU imports under each customs line, what those lines legally hold, a plant register, recorded
unit sizes, and the 2023–2024 sales fall and the recovery from records. The modelled compressor interruption of
25 November 2026 is kept unchanged in a filed section. The [claim register](PRODUCTION.md) gives the disposition
of every earlier claim.

## Reproduce the study

From the repository root:

```text
python heat-pump-chain/record_heat_pump.py
python -m pytest heat-pump-chain -q
python -m http.server 8765
```

Open [the local article](http://localhost:8765/heat-pump-chain/heat-pump-chain.html).

The builder reads [evidence_inputs.json](evidence_inputs.json) (figures and quotations transcribed from saved
sources), the tables in [data/](data/README.md), [out/heat_pump_trade.json](out/heat_pump_trade.json) (BACI world
trade by value, unchanged) and [article.html.in](article.html.in). It writes the article and
[out/heat_pump_chain.json](out/heat_pump_chain.json). It runs offline. A check stops the build with a plain
message when a sentence would no longer match the data.

`pull_heat_pump_data.py` refreshes the customs and production tables from Eurostat (network, run by hand, raw
responses kept outside the repository). `compressor_supply.py` is the filed model of 25 November 2026; it still
renders the filed section and is tested by `test_compressor_supply.py`.

## Calculations, one line each

- China's share of a line: China-origin value (or mass, or units) divided by the extra-EU total for the same
  line, year and flow.
- January–September comparisons: the sum of the nine monthly figures of 2026 against the same months of 2025.
- Euros per kg and euros per unit: value divided by mass or by the supplementary quantity.
- Sold production against capacity: PRODCOM 2024 units divided by the JRC's 7.7 million and by the Commission's
  6 million; scopes differ, so the ratio is not a utilisation rate.
- Average size: CBS thermal MW commissioned times 1,000, divided by units commissioned.
- Capacity at recorded sizes: 7.7 million units times one recorded average at a time (6.4 kW, 7.9 kW, 14.0 kW).
- Changes in sales: the later year's units divided by the earlier year's, minus one.

## Filed model (25 November 2026)

The monthly compressor balance follows one hypothetical EU-27 residential air-to-water design. Production is the
minimum of orders, assembly capacity and available compressors. The follow-up carries unmet orders to month 12.
Every input of that model is an assumption; no public record was found to replace them (see PRODUCTION.md).
