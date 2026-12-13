# Solar study notes

The interpretation of 24 November 2026, a calculated ceiling from rounded IEA "Europe" capacities and a wafer
stress test on an assumed 8.5 GW a year import lane, is superseded by the rebuild of 13 December 2026, which
reads what EU customs, the plant inventory, national output surveys and the dated record of the price episode
show. The earlier text and its model stay in the page's archive and in `solar_flow.py`, unchanged.

- EU customs lines for cells (85414200) and modules (85414300) carry no supplementary unit: every GW derived from
  them is Modelled, with its factors and range.
- CN 38180011 isolates solar wafers from 1 January 2026; before that, solar and semiconductor wafers share
  38180010.
- CN 28046100 holds every grade of high-purity silicon; unit values by origin show the mix.
- Intra-EU arrivals of bare cells are treated as misdeclared and are not used (see `data/README.md`).
- Capacity (Fraunhofer ISE, IEA) and output (national surveys) are kept apart; the IEA's "Europe" has no
  published country list.
- Stocks of unsold modules are estimates only; they are shown with their dates and authors.
