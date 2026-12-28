# China makes two-thirds of titanium sponge but ships little of it, and supplies half the traded pigment

The [research note](titanium-chain.html) answers one question: does China's lead in titanium production make Europe
dependent on China, stage by stage (ores, slag, titanium dioxide pigment, sponge and unwrought metal, mill products)?
It sets world production, EU imports and documented sourcing links side by side, and keeps the world sections of the
version of 29 November 2026. The [claim register](PRODUCTION.md) records both versions.

Run from the repository root. The builder needs no network access.

- `python titanium-chain/fetch_titanium_comext.py RAW_DIR titanium-chain/data` (network) downloads the Eurostat
  Comext and PRODCOM records and writes the tables in `data/` (see `data/README.md`). Raw responses stay in RAW_DIR,
  outside the repository.
- `python titanium-chain/extract_exposure.py` reads the local BACI extract through `baci.py` and writes
  `out/titanium_exposure.json` (world trade by weight and each market's suppliers, 2019, 2023 and 2024).
- `python titanium-chain/record_titanium.py` reads `evidence_inputs.json` (USGS, JRC and customs texts transcribed on
  29 November 2026), `data/europe_evidence.json`, `data/sourcing_links.json`, `data/code_resolution.json`, `data/deposits.json`, the
  Eurostat tables in `data/`, `out/titanium_exposure.json`, `out/titanium_trade.json` (frozen) and `article.html.in`.
  It writes `titanium-chain.html` and `out/titanium_chain.json` (inputs, results, the `europe` and `three_layers`
  blocks and the chokepoint-map entry).
- `python -m pytest titanium-chain -q` runs the tests.

## Calculations

World (unchanged from 29 November 2026):
- Concentrate shares add each country's ilmenite and rutile rows (USGS, TiO2 content) and divide by the published
  world total. Sponge shares divide each country's estimate by the USGS world total, which excludes the withheld US
  figure; the three-layer table and the metal section use the sum of countries for 2025 (366.3 kt), as the aerospace
  study does.
- Modelled: sponge as TiO2 = sponge tonnes x (47.867 + 2 x 15.999) / 47.867, over the TiO2 content of mineral output
  in the same year.
- World trade shares are by customs net weight from BACI (HS 2017).

Europe (16 December 2026):
- EU shares are of EU-27 imports from outside the EU (partner `EXT_EU27_2020`), by mass of the customs line; the
  builder stops if the origins do not add to the extra-EU total within 1%.
- Value per kilogram = statistical value / net mass of the same flow.
- Titanium dioxide = CN 3206 11 00 + 2823 00 00 together, the product of the anti-dumping case.
- Apparent consumption of titanium dioxide, in tonnes of TiO2 = PRODCOM 20121150 + 20122415 (kg of TiO2) + imports -
  exports of the two CN lines converted to TiO2 (2823 00 00 at 100%; 3206 11 00 at 90%, bounds 80% and 100%).
  Net import reliance = net imports (TiO2) / apparent consumption. China's share on the same basis.
- SCRREEN oxide stage on its own scope (its Figure 22): PRODCOM 20121150 x 60% + net imports of 2823 00 00 x 60% +
  net imports of 2620 99 60 x 54%, titanium content, 2016-2020 average, against its published 425,694 t and 18%.
- Norway sensitivity: the central scenario recomputed with Norway at USGS's ratio (410 kt TiO2 / 690,000 t).
- Episode: monthly averages over the periods named on the page; July 2024 and January 2025, when a duty took effect,
  are left out.
- Modelled, ore and slag content by deposit (18 December 2026): each 2025 flow from one origin to one member state above
  1,000 t (data/deposits.json, `flows_2025`) carries the low, central and high TiO2 grade of its product class (stated by
  the operator, the geological survey or USGS); a flow whose product is not identified is read as ilmenite plus rutile in
  the mass share r = (its EUR/kg - ilmenite EUR/kg) / (rutile EUR/kg - ilmenite EUR/kg), the two unit values being those of
  the 2025 flows of sand ilmenite and of Sierra Leone's rutile; grade = ilmenite + r x (rutile - ilmenite) with 55% and
  95% (central) or 44% and 92% (low), and 95% (high). Flows under 1,000 t carry 53.4% (SCRREEN). One at a time: each
  class (or each origin's unidentified flows) moved to low and high, the others central.
- Route of a flow = route of the pigment plants in the importing member state (data/deposits.json, `member_states`).
- Capacity by route: BREF 2002 table for today's EU-27 sites; floor for sulphate capacity in 2022-2023 = stated plant
  capacities (Venator 2022, Tronox 2025), Precheza's 2020 output and 3% of Union capacity each for Police and Celje,
  over the Commission's Union capacity in the investigation period.
- Modelled, ore content (16 December 2026, kept for the 2016-2020 cross-check): each origin's 2025 mass x a grade from one of three stated scenarios (data/europe_evidence.json,
  `content.scenarios`); central grades are each country's 2022 USGS ratio of TiO2 content (MCS 2024) to gross weight
  (yearbook table 14), Norway 44.5% (NGU), others 53.4% (SCRREEN's 32% titanium). Titanium = TiO2 x 47.867 / 79.865.
- SCRREEN benchmark: 32% x average net imports of 2614 00 00 in 2016-2020, against SCRREEN's published 456,539 t.
- Modelled, titanium dioxide inside goods: 2025 extra-EU import mass of each heading x the low, central and high
  factor; one-at-a-time ranges move one heading's factor to its low or high value with the others central.
- Three layers: layer 1 from USGS or JRC as stated; layer 2 China's share of 2025 import mass; layer 3 counts of
  `data/sourcing_links.json` by stage (a link names China when `china` is true; ownership links are counted apart).

The builder stops with a plain message if country rows do not add to the published totals, if the metal figures no
longer equal the aerospace study's, or if any sentence that states a result in words no longer matches the data.
