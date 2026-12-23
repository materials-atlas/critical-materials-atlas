#!/usr/bin/env python3
"""
Atlas globe - data export. Reads the atlas's own stores and the outside sources in globe/raw/ and writes
the small JSON files the globe page loads (globe/data/).

    python globe/fetch_sources.py      # once, or with --all to download everything again
    python globe/build_data.py
    python globe/build_routes.py
    python globe/build_density.py

Inputs
  the atlas    out/data.json, out/satellite.json, raw/maus/maus_v2.gpkg, raw/jasansky/facilities.gpkg
  globe/raw/   countries, ports, airports, railways (Natural Earth), sea network (Eurostat SeaRoute),
               chokepoints (IMF PortWatch), armed conflict (UCDP). Licences: globe/SOURCES.md.
Re-run after an atlas rebuild, or the globe shows old shares.
"""
import csv
import io
import json
import math
import os
import sqlite3
import struct

import fiona
from shapely.geometry import shape, mapping

from borders import crimea_to_ukraine      # Crimea is drawn in Ukraine: see borders.py

HERE = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'data')
os.makedirs(OUT, exist_ok=True)


def dump(name, obj):
    p = os.path.join(OUT, name)
    with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    print('%-18s %8.1f kB' % (name, os.path.getsize(p) / 1024.0))


def rnd(geom, nd=2):
    """Round coordinates of a GeoJSON geometry mapping."""
    def r(x):
        if isinstance(x, (list, tuple)):
            if x and isinstance(x[0], (int, float)):
                return [round(x[0], nd), round(x[1], nd)]
            return [r(y) for y in x]
        return x
    return {'type': geom['type'], 'coordinates': r(geom['coordinates'])}


# ---- countries (Natural Earth 110m, public domain) -------------------------------------------------
shp = os.path.join(HERE, 'raw', 'ne_110m_admin_0_countries', 'ne_110m_admin_0_countries.shp')
feats, cent = [], {}
with fiona.open(shp) as src:
    for f in src:
        p = dict(f['properties'])
        iso2 = p.get('ISO_A2')
        if iso2 in ('-99', None) or len(iso2) != 2:
            iso2 = p.get('ISO_A2_EH')
        if p.get('ADM0_A3') == 'ATA':
            continue
        if iso2 in ('-99', None):
            iso2 = None
        g = shape(f['geometry'])
        feats.append({'type': 'Feature',
                      'properties': {'iso2': iso2, 'name': p.get('NAME_LONG') or p.get('NAME')},
                      'geometry': g})
        if iso2:
            cent[iso2] = [round(p['LABEL_X'], 2), round(p['LABEL_Y'], 2), p.get('NAME_LONG') or p.get('NAME')]
_ru = next(f for f in feats if f['properties']['iso2'] == 'RU')
_ua = next(f for f in feats if f['properties']['iso2'] == 'UA')
_ru['geometry'], _ua['geometry'] = crimea_to_ukraine(_ru['geometry'], _ua['geometry'])
for f in feats:
    f['geometry'] = rnd(mapping(f['geometry']))
dump('countries.geojson', {'type': 'FeatureCollection', 'features': feats})

# small places the 110m file has no shape for, but the atlas names as origins (label points only)
EXTRA = {'SG': [103.82, 1.35, 'Singapore'], 'HK': [114.17, 22.32, 'Hong Kong'], 'BH': [50.55, 26.07, 'Bahrain'],
         'MT': [14.45, 35.9, 'Malta'], 'MU': [57.55, -20.25, 'Mauritius'], 'LI': [9.55, 47.16, 'Liechtenstein'],
         'MO': [113.55, 22.17, 'Macao'], 'MV': [73.5, 4.2, 'Maldives'], 'AD': [1.52, 42.5, 'Andorra'],
         'BB': [-59.55, 13.17, 'Barbados'], 'CV': [-23.6, 15.1, 'Cabo Verde'], 'SC': [55.45, -4.62, 'Seychelles'],
         'MC': [7.42, 43.74, 'Monaco'], 'SM': [12.46, 43.94, 'San Marino'], 'KM': [43.3, -11.7, 'Comoros'],
         'ST': [6.6, 0.25, 'Sao Tome and Principe'], 'NR': [166.93, -0.53, 'Nauru'], 'CW': [-68.97, 12.17, 'Curacao'],
         'AW': [-69.97, 12.52, 'Aruba'], 'GI': [-5.35, 36.14, 'Gibraltar'], 'FO': [-6.9, 62.0, 'Faroe Islands'],
         'PF': [-149.4, -17.6, 'French Polynesia'], 'WS': [-172.1, -13.75, 'Samoa'], 'TO': [-175.2, -21.2, 'Tonga'],
         'KI': [173.0, 1.4, 'Kiribati'], 'MH': [171.2, 7.1, 'Marshall Islands'], 'AG': [-61.8, 17.07, 'Antigua and Barbuda'],
         'DM': [-61.35, 15.42, 'Dominica'], 'GD': [-61.68, 12.12, 'Grenada'], 'LC': [-60.98, 13.9, 'Saint Lucia'],
         'KN': [-62.75, 17.33, 'Saint Kitts and Nevis'], 'VC': [-61.2, 13.25, 'Saint Vincent'], 'BM': [-64.78, 32.3, 'Bermuda'],
         'KY': [-81.25, 19.3, 'Cayman Islands'], 'JE': [-2.13, 49.21, 'Jersey'], 'GG': [-2.58, 49.46, 'Guernsey'],
         'IM': [-4.55, 54.24, 'Isle of Man'], 'EU': [9.5, 50.5, 'European Union']}
for k, v in EXTRA.items():
    cent.setdefault(k, v)
cent['XS'] = cent['RS']   # Eurostat's code for Serbia

# ---- atlas materials ---------------------------------------------------------------------------------
d = json.load(io.open(os.path.join(ATLAS, 'out', 'data.json'), encoding='utf-8'))
mats, missing = [], set()
for m in d['materials']:
    rec = {'label': m['label'], 'title': m['title'], 'short': m['title'].split(' (')[0], 'year': m.get('year'),
           'mined_source': m.get('mined_source'), 'refined_source': m.get('refined_source'), 'uses': m.get('uses')}
    for k in ('mined', 'refined', 'reserves', 'origins'):
        rows = []
        for e in (m.get(k) or []):
            c, v = e.get('c'), e.get('v')
            if c is None or v is None:
                continue
            if c not in cent:
                missing.add(c)
            rows.append([c, v])
        rec[k] = rows
    mats.append(rec)
dump('atlas.json', {'generated': d.get('generated'), 'headlineYear': d.get('headlineYear'),
                    'centroids': cent, 'materials': mats})
print('country codes in the atlas with no place on the globe:', sorted(missing))

# ---- mines seen from orbit: one point per mapped polygon (centre of its bounding box) ----------------
con = sqlite3.connect(os.path.join(ATLAS, 'raw', 'maus', 'maus_v2.gpkg'))
pts = []
for iso3, area, blob in con.execute('SELECT ISO3_CODE,AREA,geom FROM mining_polygons'):
    flags = blob[3]
    le = '<' if (flags & 1) else '>'
    assert (flags >> 1) & 7 >= 1, 'polygon without an envelope'
    minx, maxx, miny, maxy = struct.unpack(le + '4d', blob[8:40])
    pts.append([round((minx + maxx) / 2, 3), round((miny + maxy) / 2, 3), round(area, 2), iso3])
dump('mines_orbit.json', pts)
print('mine polygons:', len(pts))

# ---- mines with a named commodity (Jasansky et al. 2023, CC BY 4.0) ----------------------------------
fac = []
with fiona.open(os.path.join(ATLAS, 'raw', 'jasansky', 'facilities.gpkg')) as src:
    for f in src:
        p = dict(f['properties'])
        g = shape(f['geometry'])
        if g.is_empty:
            continue
        c = g.centroid
        if c.is_empty or c.x != c.x or c.y != c.y:
            continue
        fac.append([round(c.x, 3), round(c.y, 3), p.get('facility_name'), p.get('primary_commodity'),
                    p.get('commodities_products'), p.get('country'), p.get('facility_type')])
dump('facilities.json', fac)
print('facilities:', len(fac))

# ---- flagship mines (atlas, out/satellite.json) ------------------------------------------------------
sat = json.load(io.open(os.path.join(ATLAS, 'out', 'satellite.json'), encoding='utf-8'))
dump('flagship.json', sat['flagship'])

# ---- transport and conflict: sourced files in raw/ (python fetch_sources.py; licences in SOURCES.md) ----
RAW = os.path.join(HERE, 'raw')


def ne(name):
    return os.path.join(RAW, 'ne_10m_' + name, 'ne_10m_' + name + '.shp')


def lines_of(geom):
    if geom is None:
        return []
    return geom['coordinates'] if geom['type'] == 'MultiLineString' else [geom['coordinates']]


ports, airports = [], []
with fiona.open(ne('ports')) as src:                       # Natural Earth, public domain
    for f in src:
        x, y = f['geometry']['coordinates'][:2]
        ports.append([round(x, 3), round(y, 3), f['properties']['name'], f['properties']['scalerank']])
with fiona.open(ne('airports')) as src:                    # Natural Earth, public domain
    for f in src:
        x, y = f['geometry']['coordinates'][:2]
        p = f['properties']
        airports.append([round(x, 3), round(y, 3), p['name'], p.get('iata_code'), p.get('type')])

pw = json.load(io.open(os.path.join(RAW, 'portwatch_chokepoints.json'), encoding='utf-8'))
chokes = [[round(a['lon'], 3), round(a['lat'], 3), a['portname']] for a in (f['attributes'] for f in pw['features'])]
INFRA = {'ports': ports, 'airports': airports, 'chokepoints': chokes}      # written below, with the conflict period
print('ports %d, airports %d, chokepoints %d' % (len(ports), len(airports), len(chokes)))

# railways (Natural Earth, public domain): the main lines, thinned to what a globe can show
rail, nv = [], 0
with fiona.open(ne('railroads')) as src:
    for f in src:
        if f['properties']['scalerank'] > 8 or f['geometry'] is None:
            continue
        g = shape(f['geometry']).simplify(0.04)
        for ln in lines_of(mapping(g)):
            xy = [[round(p[0], 2), round(p[1], 2)] for p in ln]
            xy = [p for k, p in enumerate(xy) if k == 0 or p != xy[k - 1]]
            if len(xy) >= 2:
                rail.append([c for p in xy for c in p])
                nv += len(xy)
dump('rail.json', rail)
print('rail lines %d, points %d' % (len(rail), nv))


# sea network (Eurostat SeaRoute, EUPL-1.2): long edges are bent along the globe, one point per degree
def bend(a, b):
    def v(p):
        lo, la = math.radians(p[0]), math.radians(p[1])
        return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
    va, vb = v(a), v(b)
    w = math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(va, vb)))))
    n = max(1, int(math.ceil(math.degrees(w))))
    out = []
    for k in range(n + 1):
        t = k / n
        if w < 1e-9:
            x, y, z = va
        else:
            ka, kb = math.sin((1 - t) * w) / math.sin(w), math.sin(t * w) / math.sin(w)
            x, y, z = (ka * va[0] + kb * vb[0], ka * va[1] + kb * vb[1], ka * va[2] + kb * vb[2])
        out.append([round(math.degrees(math.atan2(y, x)), 2), round(math.degrees(math.asin(max(-1.0, min(1.0, z)))), 2)])
    return out


sea, nv = [], 0
with fiona.open(os.path.join(RAW, 'marnet_plus_100km.gpkg')) as src:
    for f in src:
        for ln in lines_of(f['geometry']):
            xy = []
            for a, b in zip(ln[:-1], ln[1:]):
                seg = bend(a, b)
                xy.extend(seg if not xy else seg[1:])
            if len(xy) >= 2:
                sea.append([c for p in xy for c in p])
                nv += len(xy)
dump('lanes.json', sea)
print('sea network edges %d, points %d' % (len(sea), nv))

# armed conflict (UCDP Candidate Events Dataset, CC BY 4.0): events and deaths per half-degree cell.
# The period is that of the releases held in raw/: the first and the last day on which an event began
# (an event that began in the last month can end after it).
ev = {}
for name in sorted(n for n in os.listdir(RAW) if n.startswith('ucdp_candidate_') and n.endswith('.csv')):
    with io.open(os.path.join(RAW, name), encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            ev[r['id']] = r
cells, d0, d1 = {}, None, None
for r in ev.values():
    try:
        la, lo = float(r['latitude']), float(r['longitude'])
    except ValueError:
        continue
    key = (math.floor(lo * 2) / 2 + 0.25, math.floor(la * 2) / 2 + 0.25)
    c = cells.setdefault(key, [0, 0, {}])
    c[0] += 1
    c[1] += int(r['best'])
    c[2][r['country']] = c[2].get(r['country'], 0) + 1
    a = b = r['date_start'][:10]
    d0 = a if d0 is None or a < d0 else d0
    d1 = b if d1 is None or b > d1 else d1
conf = [[k[0], k[1], v[0], v[1], max(v[2], key=v[2].get)] for k, v in sorted(cells.items())]
dump('conflict.json', {'from': d0, 'to': d1, 'events': len(ev), 'cells': conf})
INFRA['conflict'] = {'from': d0, 'to': d1}
dump('infra.json', INFRA)
print('conflict: %d events %s to %s, %d cells, %d deaths (best estimate)' % (len(ev), d0, d1, len(conf), sum(c[3] for c in conf)))
