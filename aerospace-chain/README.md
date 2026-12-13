# Civil aero-engine supply study

The [study](aerospace-chain.html) sets out what the records show about titanium for engines and airframes: sponge
output by country, which countries the sources call qualified for rotating-grade sponge, the EU's imports by line,
origin and member state, the EU's own plants and output, the Russian episode after February 2022 from monthly trade and
the legal record, and the titanium purchased for the aircraft delivered in 2025 (Modelled). The
[claim register](PRODUCTION.md) gives the disposition of every claim of the earlier versions.

## Build

Run from the repository root:

    python aerospace-chain/record_aerospace.py
    python -m pytest aerospace-chain -q

The builder needs no network. It reads:

- `data/*.csv`: the tables of records (sources, dates and derivation in [data/README.md](data/README.md));
- `evidence_inputs.json`: figures and quotations transcribed from the sources, with a `sources` block;
- `article.html.in` (page template) and `filed_followup_2026-11-25.html.in` (the follow-up of 25 November 2026, kept as filed);
- `out/aerospace_trade.json`: the frozen BACI extract for the trade appendix (not rebuilt here).

It writes `aerospace-chain.html` and `out/aerospace_chain.json` (with the `chokepoint` block). It no longer writes
`out/aerospace_supply_scenarios.csv`, which stays as filed with the withdrawn scenarios of 25 November 2026.

`fetch_aerospace_records.py RAW_DIR [OUT_DIR]` downloads the Eurostat Comext and PRODCOM records again (network, no key)
and rebuilds the six trade and PRODCOM tables in `data/`. Keep RAW_DIR outside the repository.

## Calculations, one line each

- Sponge share: a country's output over the sum of the countries USGS lists for the year (United States withheld or zero, left out).
- Output HHI: sum of squared percentage shares of output, 0 to 10,000; capacity HHI the same on year-end capacity.
- Use of capacity: output in the year over year-end operating capacity of the same year (2023 and 2025, the years with a capacity table).
- Grade split rebuilt: whole-country capacity of Japan, Russia and Kazakhstan at the end of 2023 over JRC's 157 kt; China is the remainder. The builder stops if a printed JRC share differs by more than one point.
- Output of countries with certified plants: sum of Japan, Russia and Kazakhstan output, all grades; its share of the sum of countries; HHI among the three.
- Origin shares: an origin's kg over the sum of the origins outside the EU for the line and year; the builder stops if the origins do not add to the extra-EU total within 0.5%.
- Unit value: euros over kg for the same line, origin and year.
- Russian episode: mean monthly kg of Russian origin and its share of extra-EU kg over January 2019 to January 2022, March to December 2022, each year 2023 to 2025, and January to September 2026; change is 2025 against the first period.
- Scrap to the US: kg exported to the US over kg exported outside the EU.
- Modelled titanium purchased: deliveries of each programme in the year times TIMET's purchase weight per aircraft; one-at-a-time variants replace one programme's weight; programmes without a weight are listed as not covered.

The checks in `checks()` stop the build with a plain message when a sentence on the page would no longer match the data.

The [August 2026 reference library](library.md) retains its original entries.
