# China mines most vanadium and uses most of it at home; each importer's supply runs through different countries

The [research note](vanadium-chain.html) asks where the vanadium the EU uses comes from, at which stage, and how much of
it depends on Russia and China. It sets out the EU's own imports, exports and production by customs line, member state
and month; what each customs line holds down to national ten-digit lines; vanadium content on stated grade scenarios;
the plants in Europe; the documented sourcing links of those plants; the record of 2023; vanadium inside imported steel;
a cross-check with the EU's reference sources; and, for comparison, world production and six importing markets. The
[claim register](PRODUCTION.md) records each change.

Run `python vanadium-chain/record_vanadium.py` from the repository root. The builder needs no network access. It reads:

- `evidence_inputs.json`: USGS tables and quotations, industry-association, company and EU figures, as transcribed and
  checked on 28 November and 16 December 2026, with source links;
- `article.html.in`: the page text;
- `data/`: the EU tables (see [data/README.md](data/README.md)), read and checked by `europe_tables.py`;
- `out/vanadium_exposure.json`: world trade by weight and each market's suppliers, written by `extract_exposure.py`
  from the local BACI extract;
- `out/vanadium_trade.json`: world trade by value, written by `extract_baci.py` and not re-run.

It writes the page and `out/vanadium_chain.json` (inputs, results, the `three_layers` block and the chokepoint-map
entry). Tests: `python -m pytest vanadium-chain -q`.

To refresh the EU tables (network; the downloads stay outside the repository):

    python vanadium-chain/fetch_comext_vanadium.py --private <folder> annual|monthly|goods|prodcom
    python vanadium-chain/pull_vanadium_tables.py --private <folder>

## Calculations

- EU imports and exports: Eurostat Comext DS-045409, EU-27 with partners outside the EU, net mass (100 kg units times
  100) and statistical value; shares divide an origin's mass or value by the extra-EU total of the line and year.
- Member-state rows are each member state's imports by origin; "Russian oxide declared in Czechia" compares Czechia's
  imports from Russia with the EU-27 imports from Russia.
- Production: PRODCOM sold production, with Eurostat's flags; rounded figures carry their rounding base.
- Modelled, vanadium content of EU imports: oxide mass times 56.0% (all pentoxide) or 68.0% (all trioxide);
  ferrovanadium mass times 45% or 80%, and a unit-value signal (each origin's euro per kilogram against the dearest
  origin, taken as 80%, held between 45% and 80%); vanadium-slag mass times 9% or 15%; unwrought metal at 100%.
  Russia's share takes its lowest value with Russian oxide as pentoxide, other oxide as trioxide and ferrovanadium at
  80%, and its highest with all oxide as trioxide and ferrovanadium at 45%.
- Modelled, vanadium inside imported steel: world vanadium consumption (industry association, 2025) times the steel
  share of uses (EU reference factsheet; JRC alternative) divided by world crude steel (worldsteel, 2025), applied to
  EU imports of headings 7206 to 7229 and 7301 to 7306 less tool and high-speed steel lines; tool steel at 0.80% to
  1.20% vanadium, high-speed steel at 0.80% to 1.90%. One input moves at a time.
- World production shares divide each country's USGS figure by the published world total; trade shares by weight and
  value come from BACI for 2024 (HS 720292 and 282530); a market's share from a supplier is that supplier's tonnage
  over the market's imports, the EU taken as one market.
- Modelled: China's exports in contained vanadium = ferrovanadium tonnes times 45% and 80%, plus oxide tonnes times
  56%, divided by China's 2024 USGS output.

The builder stops (`SystemExit`, plain message) if a sentence that states a result in words no longer matches the data.
