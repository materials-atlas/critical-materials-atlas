# The atlas on a globe - sources, licences, and how it is built

The page is `globe.html`; it loads the small files in `globe/data/`. Those files are derived, by the four
scripts in this folder, from the atlas's own stores and from the outside sources below.

    python globe/fetch_sources.py      # downloads the outside sources into globe/raw/ (not kept in git)
    python globe/build_data.py         # countries, shares, mines, ports, railways, sea network, conflict
    python globe/build_routes.py       # sea routes of each material's world trade (modelled)
    python globe/build_density.py      # the picture of recorded ship traffic

Re-run `build_data.py` and `build_routes.py` after an atlas rebuild, or the globe shows old shares.

## Outside sources

Each licence was read on the holder's own page (22 and 23 November 2026; the satellite picture and the
conflict data again on 23 December 2026).

| Layer | Source | Licence, as read | What follows |
|---|---|---|---|
| Countries, ports, airports, railways | Natural Earth 1:110m and 1:10m (naturalearthdata.com/about/terms-of-use) | Public domain | None |
| Sea network | Eurostat SeaRoute maritime network, 100 km version (github.com/eurostat/searoute) | EUPL-1.2 (repository licence) | Credit Eurostat. `data/lanes.json` and the stretches in `data/routes.json` are derived from it and are passed on under EUPL-1.2 |
| Sea chokepoints | IMF PortWatch, chokepoints (portwatch.imf.org) | IMF data terms (imf.org/en/about/copyright-and-terms): data may be copied, published and distributed, with attribution | Credit "Source: International Monetary Fund, PortWatch". Names and places only are used, not its ship counts |
| Port sizes | IMF PortWatch, ports: each port's share of its country's sea-borne exports and imports | IMF data terms, as above | Same credit. Used to choose each country's main port; not shown as figures |
| Sea routes of world trade | The atlas's reconciled trade for 2024 (`out/flows_2024.json`, tonnes), routed by `build_routes.py` on the sea network | Ours; the network is EUPL-1.2 | Modelled shortest sea paths between main ports, not ship tracks |
| Ship traffic, recorded | World Bank, Global Shipping Traffic Density, commercial ships (datacatalog.worldbank.org/search/dataset/0037580): hourly positions January 2015 to February 2021, on a grid of about 500 m | CC BY 4.0 | Credit the World Bank and the dataset. `data/shipdensity.png` is our picture of it, averaged to about 14 km and drawn on a log scale |
| Armed conflict | UCDP Candidate Events Dataset, monthly releases (ucdp.uu.se/downloads) | CC BY 4.0 | Cite Hegre, Croicu, Eck and Högbladh (2020), "Introducing the UCDP Candidate Events Dataset", Research & Politics. Counts are provisional. `data/conflict.json` adds events up on half-degree squares |
| Mine areas seen from orbit | Maus et al., global-scale mining polygons, version 2 (doi.pangaea.de/10.1594/PANGAEA.942325) | CC BY-SA 4.0 | Credit. `data/mines_orbit.json` is derived from it and is passed on under CC BY-SA 4.0 |
| Mines with a named product | Jasansky et al. (2023), an open database on global coal and metal mine production, Scientific Data | CC BY 4.0 | Credit |
| Satellite picture | EOxCloudless by EOX IT Services GmbH (cloudless.eox.at/documentation/license); the tiles are loaded from EOX, none are kept here | CC BY-NC-SA 4.0 for non-commercial use; commercial use needs a licence from EOX | Credit line on the picture: "EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)". Free use holds only while this site is non-commercial |
| Globe engine | CesiumJS 1.124.0, loaded from the jsdelivr CDN | Apache 2.0 | Its credit line stays on screen |

## What the layers are, and are not

- **Sea routes of world trade** are modelled. Customs data say who sold to whom, not which port or ship
  carried it. Each of the largest 2024 flows of a material is sent along the shortest sea path between the
  exporter's and the importer's main ports; flows between neighbours are taken to go overland and are not
  drawn; the Arctic passages are closed. `build_routes.py` states every rule.
- **Sea network** is the routing graph the routes are computed on: every possible path, not traffic.
- **Ship traffic, recorded** is where commercial ships were actually recorded between 2015 and 2021. It is
  the check on the modelled routes.
- **Mine areas seen from orbit** are mapped from satellite pictures; the product mined is not known from orbit.
- **Armed conflict** covers the releases held when the data were built; the period is shown beside the layer.
  The releases hold every event that may be organised violence, a gang shooting in a European town included.
  The layer keeps the events the dataset marks `Clear` (not the `Check ...` ones, where the sides, the deaths
  or the place are unsure), and only between sides whose clear events add up to at least 25 deaths over the
  period: the UCDP threshold for an active conflict, applied to the period held instead of the calendar year.

## How mines are drawn (`build_mines.py`)

- From far away a point per mine area; close up (under about 900 km) each area in its real shape, loaded from
  one file per 5-degree square (`data/mines/`). The shapes are Maus et al., version 2: drawn by hand on
  satellite pictures of about 2019, one date, worldwide. Simplified to about 90 m; passed on under CC BY-SA 4.0.
- The colour is change over time, and it comes from a different source: Sepin, Vashold and Kuschnig (2025),
  mining areas found by a model on satellite pictures of every year from 2016 to 2024, tropics only (Zenodo
  10.5281/zenodo.17034288). The record states no licence, so their shapes are not passed on: what is published
  (`data/mine_growth.json`) is the atlas's own sum of mapped area per quarter-degree square and year.
- A mine is "expanding" when the area mapped over the squares it covers grew by a fifth or more from 2016 to
  2023, "shrinking" when it fell by a fifth or more. Where nothing was mapped in 2016 it is "first mapped after
  2016": a new mine, or one the model missed. 2024 is shown but not used: it is mapped less completely.
- Seeing the change itself: on the satellite background the outline stays and the fill fades, and the picture
  can be set to any year from 2016 to 2025 (2017 is left out: that year's picture covers only part of the
  Earth). Ground worked outside the 2019 outline in a later picture is new ground. The pictures are EOX's
  yearly cloud-free mosaics, loaded from EOX and not kept here.
- Limits: a model's reading, not a survey; a square is about 27 km wide, so neighbouring mines share a reading;
  nothing outside the tropics (no China, Australia, Canada, Europe).

## How conflict is drawn

- A shaded shape with an outline is the ground one pair of sides fought over during the period: its
  half-degree squares joined and rounded off. It is where events were recorded, not who controls the ground.
- A disc per square is darker where more people were killed; the month slider recolours them.
- Close up, each recorded event of the month shown (the latest one unless a month is chosen) is an icon: the
  place, the day, the sides, the deaths and the report are those of the dataset (`data/events_<month>.json`).
- An event the dataset places only to a country, or in international waters or airspace, is counted in its
  conflict's totals but not drawn: the dataset puts it at the centre of the country. Some are monthly totals
  of a whole war, so most of a large war's deaths can be in the totals and not on the map.
- City names: Natural Earth populated places; Ukrainian cities in their Ukrainian form.

## Borders

Natural Earth's default country file follows de facto control and draws Crimea as part of Russia. The globe
does not: it follows the United Nations General Assembly (resolution 68/262 of 27 March 2014, on the
territorial integrity of Ukraine) and draws Crimea inside Ukraine. `borders.py` makes the change and stops
the build if it cannot.

## Not used

Looked at and rejected: "Global Shipping Lanes" (Benden, Zenodo 6361763), CC BY-NC 4.0.
Could not be fetched by a script: the NGA World Port Index (the server answered 503).
