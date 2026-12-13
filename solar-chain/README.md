# Solar manufacturing study

Evidence review rebuilt on 13 December 2026. The [study](solar-chain.html) sets EU customs lines for solar
modules, cells, wafers, polysilicon, inverters and glass, by stage, member state and origin, beside the plant
register, published output, parameters as practised and the dated record of the 2022 to 2026 price episode. The
[claim register](PRODUCTION.md) gives the disposition of every claim of the earlier text. The text filed on
24 November 2026 is kept unchanged in the page's archive.

## Reproduce

From the repository root:

```text
python solar-chain/record_solar.py
python -m pytest solar-chain -q
```

`record_solar.py` runs offline. It reads `evidence_inputs.json` (figures and quotations transcribed from the
sources, with a `sources` block), the tables in [data/](data/README.md), `filed_2026-11-24.html.in`,
`out/solar_trade.json` (world trade by value from BACI, unchanged) and `article.html.in`, and writes
`out/solar_chain.json` and `solar-chain.html`. It stops with a plain message when a sentence of the page would no
longer match the data (the list of checks passed is written to the record).

`pull_solar_data.py <research folder> <Eurostat cache folder>` rebuilds `data/` from saved Eurostat responses
and transcriptions kept outside the repository. `solar_flow.py` is the model of the text of 24 November 2026; it
reads `data/filed_2026-11-24_inputs.json` and is not used by the current page except to reproduce the archived
figures.

## Calculations

- **Shares**: a line's China-origin mass (or value) divided by the line's extra-EU total for the period.
- **Value per kilogram**: statistical value divided by net mass.
- **Polysilicon grade gap**: China-origin value divided by China-origin mass, against the same for all other
  origins, summed over the twelve months of the year.
- **Member states**: each member state's own extra-EU, intra-EU and China-origin declarations; their extra-EU sum
  is checked against the EU-27 total (within 1%).
- **Net imports**: extra-EU imports less extra-EU exports of the same line.
- **Module GW (Modelled)**: net mass x efficiency x 1000 W/m² / module mass per m². Central 22.7% and 11.6 kg/m²
  (Fraunhofer ISE); each factor changed in turn: 20%, 23.3%, 12.6 kg/m².
- **Wafer GW (Modelled)**: mass / (thickness x 2.329 g/cm³ / (cell efficiency x 1000 W/m²)). Central 130 µm and
  25.4%; 110 µm, 150 µm and 23.3% in turn. "A year" multiplies nine months by 12/9.
- **Silicon inside imported modules (Modelled)**: Modelled GW x 2.0 g/W (IEA PVPS, world, 2025); 2.1 g/W in turn.
- **Cross-checks (Modelled)**: customs EUR per kg divided by W per kg, against published price indices.
- **Utilisation**: published output divided by published capacity (a division of two survey figures).
- **Stock estimates**: transcribed as published; the ratio of two early-2024 estimates is a division.

## Not done

No figure in watts is measured: EU customs carry no watt unit for cells or modules. No disruption scenario is
modelled: the episode is shown from the record. Plants are not linked to import declarations: customs data name
no importer.
