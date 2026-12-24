#!/usr/bin/env python3
"""
Atlas globe - fetch the outside sources into globe/raw/ (not kept in git; see SOURCES.md for licences).

    python fetch_sources.py          # downloads what is missing
    python fetch_sources.py --all    # downloads everything again
"""
import io
import os
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'raw')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36'}

SOURCES = {
    # Natural Earth 1:110m countries and 1:10m cultural vectors - public domain
    'ne_110m_admin_0_countries.zip': 'https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip',
    'ne_10m_ports.zip': 'https://naciscdn.org/naturalearth/10m/cultural/ne_10m_ports.zip',
    'ne_10m_airports.zip': 'https://naciscdn.org/naturalearth/10m/cultural/ne_10m_airports.zip',
    'ne_10m_railroads.zip': 'https://naciscdn.org/naturalearth/10m/cultural/ne_10m_railroads.zip',
    'ne_10m_populated_places_simple.zip': 'https://naciscdn.org/naturalearth/10m/cultural/ne_10m_populated_places_simple.zip',
    'ne_10m_admin_0_disputed_areas.zip': 'https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_disputed_areas.zip',
    # Eurostat SeaRoute maritime network, 100 km generalisation - EUPL-1.2
    'marnet_plus_100km.gpkg': 'https://raw.githubusercontent.com/eurostat/searoute/master/modules/core/src/main/resources/marnet/marnet_plus_100km.gpkg',
    # IMF PortWatch chokepoints - data terms read 22 Nov 2026 at imf.org/en/about/copyright-and-terms: reuse allowed with attribution (see SOURCES.md)
    'portwatch_chokepoints.json': 'https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/PortWatch_chokepoints_database/FeatureServer/0/query?where=1%3D1&outFields=*&f=json&returnGeometry=false',
    # World Bank Global Shipping Traffic Density, commercial ships (AIS 2015-2021) - CC BY 4.0, read on
    # datacatalog.worldbank.org/search/dataset/0037580 on 23 Nov 2026. 480 MB zip holding a 10 GB grid,
    # read in place by build_density.py (not unpacked).
    'shipdensity_commercial.zip': 'https://datacatalogfiles.worldbank.org/ddh-published/0037580/5/DR0045405/shipdensity_commercial_.zip',
    # UCDP Candidate Events Dataset - CC BY 4.0. The file names carry the version: update them when UCDP does.
    'ucdp_candidate_quarter.csv': 'https://ucdp.uu.se/downloads/candidateged/GEDEvent_v26_01_26_09.csv',
    'ucdp_candidate_month_10.csv': 'https://ucdp.uu.se/downloads/candidateged/GEDEvent_v26_0_10.csv',
    'ucdp_candidate_month_11.csv': 'https://ucdp.uu.se/downloads/candidateged/GEDEvent_v26_0_11.csv',
}

os.makedirs(RAW, exist_ok=True)
for name, url in SOURCES.items():
    dst = os.path.join(RAW, name)
    if os.path.exists(dst) and '--all' not in sys.argv:
        print('have   ', name)
        continue
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        blob = r.read()
    assert len(blob) > 1000, (name, len(blob))
    with io.open(dst, 'wb') as f:
        f.write(blob)
    print('fetched', name, len(blob))
    if name.endswith('.zip'):
        shutil.unpack_archive(dst, os.path.join(RAW, name[:-4]))

# IMF PortWatch port list (same terms as the chokepoints): the service gives at most 2000 rows a call, so
# it is read in pages. Used by build_routes.py for each port's share of its country's sea trade.
dst = os.path.join(RAW, 'portwatch_ports.json')
if not os.path.exists(dst) or '--all' in sys.argv:
    import json
    base = ('https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/PortWatch_ports_database/'
            'FeatureServer/0/query?where=1%3D1&outFields=*&returnGeometry=false&f=json&resultRecordCount=2000&resultOffset=')
    rows, off = [], 0
    while True:
        with urllib.request.urlopen(urllib.request.Request(base + str(off), headers=UA), timeout=120) as r:
            d = json.load(r)
        fs = d.get('features', [])
        rows += [f['attributes'] for f in fs]
        if not fs or not d.get('exceededTransferLimit'):
            break
        off += len(fs)
    assert len(rows) > 1000, len(rows)
    with io.open(dst, 'w', encoding='utf-8') as f:
        json.dump(rows, f)
    print('fetched portwatch_ports.json', len(rows), 'ports')
else:
    print('have    portwatch_ports.json')
