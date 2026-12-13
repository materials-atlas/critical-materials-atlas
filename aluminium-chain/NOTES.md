# Aluminium-chain notes

The interpretation recorded below under "August 2026" is superseded by the evidence review of 25 November 2026
and its extension of 13 December 2026. The page now rests on the published tables, the EU's customs and
production records and the plants' own documents; the August text is kept as a dated record.

## Reading the European data (13 December 2026)

- **Trade.** Eurostat Comext DS-045409, data of 13 November 2026. The EU-27 is one market; trade between member
  states is left out. Origin is the declared origin of the good. The importing member state is where the
  import was declared: the Netherlands records about two-thirds of EU alumina imports although its only
  smelter has been idle since October 2021, and Italy records the second-largest share of unwrought metal with
  no operating smelter.
- **Comext's partner codes.** QQ, QV and QY are intra-EU codes (stores, unspecified, secret) and are left out.
  QR and QS (stores and provisions) are not always inside the extra-EU aggregate; `pull_eu_records.py` allows
  that much difference between the named partners and the aggregate, and no more.
- **Lines that changed.** 7601 10 00 was split on 1 January 2023 into 7601 10 10 (slabs) and 7601 10 90; 7601 20 20
  into 7601 20 30 (slabs) and 7601 20 40 (billets). The tables sum the lines valid in each period. 7602 gets seven
  new lines on 1 January 2027 (Comext metadata `CN.txt`).
- **Output of EU smelters.** USGS publishes country totals; a country total is used only where it is the output
  of the plant or plants named. Alro's "primary aluminium" headline (and USGS's Romanian figure, which equals
  it for 2020 to 2022) includes remelted metal bought in; only its "electrolytic aluminium" figure, published
  from 2022, is smelter output. Talum's 2021 output is 37,867 t of electrolytic metal; a figure of 114,581 t in
  an industry letter of 2022 is not used. French and German figures for 2023 and 2024 include USGS estimates.
- **Capacity.** Nameplate as stated by the operator or USGS, or permitted capacity (Talum). Conflicts: TRIMET
  states 540,000 t for its four smelters while USGS's plant figures add to 575,000 t; Slovalco 175,000 (Hydro
  releases) or 182,000 t (Hydro annual report 2025); Kubal 128,000 (Rusal report) or 135,000 t (USGS).
- **Refineries.** USGS gives three different German alumina series; the 2024 value is left blank. USGS prints
  1,507,877 t for Greece in 2023 against the company's 869,000 t. Plants that make specialty alumina from
  bought-in hydrate are left out of refinery output.
- **Guinea.** Grades are printed by company in bulletins no. 20, 22, 27 and 29 only. Bulletin no. 27 covers the
  first quarter of 2025 although its file name says T2. The printed averages are simple means; no. 27's printed
  40.13% divides twelve grades by thirteen. Tonnage basis (wet or dry) and grade basis (total or available) are
  not stated. Rows with both a grade and a moisture figure are weighted; COBAD reports moisture only.
- **Electricity prices.** nrg_pc_205, band of 150 GWh a year or more, excluding taxes. Eurostat publishes no
  figure in that band for Slovenia, and none for Germany in the first half of 2019.

## August 2026 (superseded)

The bauxite mine is spread (Australia, Guinea, China ~25% each); the concentration is built in
the smelter (China ~59%) because smelting is electricity. Ore geography and smelter geography
are two different maps. Claims rejected then: "Bauxite mining shows the aluminium chokepoint";
"Aluminium trade = smelting map"; "All aluminium has the same footprint". Rules reused then:
production share by stage; MWh per tonne; 2019-2024 bauxite history; trade as availability; recycling.
