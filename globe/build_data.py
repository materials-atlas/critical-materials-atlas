#!/usr/bin/env python3
"""
Atlas globe - data export. Reads the atlas's own stores and the outside sources in globe/raw/ and writes
the small JSON files the globe page loads (globe/data/).

    python globe/fetch_sources.py      # once, or with --all to download everything again
    python globe/build_data.py
    python globe/build_routes.py
    python globe/build_density.py

Inputs
  the atlas    out/data.json, out/satellite.json, out/flows_2024.json, out/stockpiles.json,
               raw/maus/maus_v2.gpkg, raw/jasansky/facilities.gpkg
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
from shapely.geometry import MultiPolygon, Point, box, mapping, shape
from shapely.ops import unary_union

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
            # Antarctica: no mining, trade or reserves, but it is land and must be drawn. The source's shape closes
            # through the South Pole, which a globe cannot fill in one piece: it is cut into twelve slices of 30
            # degrees that stop just short of the pole, and its coast is drawn from the source's own outline.
            g = shape(f['geometry'])
            slices = [g.intersection(box(lo, -89.9, lo + 30, -55)) for lo in range(-180, 180, 30)]
            parts = [q for s_ in slices for q in getattr(s_, 'geoms', [s_]) if q.geom_type == 'Polygon' and not q.is_empty]
            coast = []
            for poly in getattr(g, 'geoms', [g]):
                run = []
                for x, y in poly.exterior.coords:
                    if y > -89.5:
                        run.append([round(x, 2), round(y, 2)])
                    elif run:
                        coast.append(run); run = []
                if len(run) > 1:
                    coast.append(run)
            feats.append({'type': 'Feature', 'properties': {'iso2': 'AQ', 'name': 'Antarctica', 'coast': coast},
                          'geometry': MultiPolygon(parts)})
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

# ---- territories whose status is disputed: left where the map source draws them, and hatched ---------------
# A chosen list, not the source's whole file of 99 areas: the ones a reader of a world map of raw materials
# meets. Crimea is NOT in it: it is drawn in Ukraine (borders.py). Each note says in one sentence what the
# dispute is, without taking a side.
DISPUTED = [
    ('Western Sahara', 'On the United Nations list of non-self-governing territories. Morocco administers most of it; the Polisario Front holds the east.',
     lambda q, c: q['NAME'] == 'W. Sahara' or (q['NAME'] == 'Morocco' and q['TYPE'] == 'Disputed')),
    ('Golan Heights', 'Syrian territory administered by Israel since 1967; its annexation is not recognised by the United Nations.',
     lambda q, c: q['NAME'] == 'Golan Heights'),
    ('Northern Cyprus', 'Self-declared state recognised only by Turkey; the United Nations regards it as part of Cyprus.',
     lambda q, c: q['NAME'] == 'N. Cyprus'),
    ('Somaliland', 'Self-governing since 1991; not a member of the United Nations, which regards it as part of Somalia.',
     lambda q, c: q['NAME'] == 'Somaliland'),
    ('Kosovo', 'Declared independence from Serbia in 2008; recognised by many states, not by Serbia, and not a member of the United Nations.',
     lambda q, c: q['NAME'] == 'Kosovo'),
    ('Taiwan', 'Self-governing; claimed by China; not a member of the United Nations. Trade statistics report it separately.',
     lambda q, c: q['NAME'] == 'Taiwan'),
    ('Kashmir', 'Divided between India, Pakistan and China, each administering a part. The lines shown are lines of control, not agreed borders.',
     lambda q, c: q['SOVEREIGNT'] in ('India', 'Pakistan', 'China', 'Kashmir') and 72.5 < c.x < 80.6 and 32.0 < c.y < 37.3),
]
with fiona.open(os.path.join(HERE, 'raw', 'ne_10m_admin_0_disputed_areas', 'ne_10m_admin_0_disputed_areas.shp')) as src:
    _areas = [(dict(f['properties']), shape(f['geometry'])) for f in src]
# The stripes must sit on the land as the globe draws it (the coarse country file), not on a finer coast:
# a territory that is a shape of its own in that file is taken from it; the others are cut to its land.
_own = {f['properties']['name']: shape(f['geometry']) for f in feats}
_land = unary_union([g.buffer(0) for g in _own.values()])
disputed = []
for name, note, pick in DISPUTED:
    parts = [g for q, g in _areas if pick(q, g.representative_point())]
    assert parts, 'no shape found for ' + name
    if name in ('Taiwan', 'Kosovo', 'Somaliland', 'Northern Cyprus'):      # Western Sahara is NOT: its shape there is only the eastern strip
        u = _own[name]
    else:
        u = unary_union([g.buffer(0.01) for g in parts]).buffer(-0.01).simplify(0.02).intersection(_land)
    rings = [[[round(x, 3), round(y, 3)] for x, y in poly.exterior.coords][:-1]
             for poly in (list(u.geoms) if u.geom_type == 'MultiPolygon' else [u]) if poly.area >= 0.01]
    disputed.append([name, note, rings])
    print('disputed: %-16s %d source areas -> %d shapes, %d points' % (name, len(parts), len(rings), sum(len(r) for r in rings)))
dump('disputed.json', disputed)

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
# ---- trade: each country's share of the world's exports and imports of each material ----------------
# The atlas's reconciled trade (out/flows_<year>.json, tonnes). A flow with no tonnage on file is left out
# of the shares; its weight in trade VALUE is kept (no_t_pct) so the page can say how much that is.
TRADE_YEAR = 2024
fl = json.load(io.open(os.path.join(ATLAS, 'out', 'flows_%d.json' % TRADE_YEAR), encoding='utf-8'))
for rec in mats:
    ex, im, tv, nv = {}, {}, 0.0, 0.0
    for f in fl['materials'].get(rec['label']) or []:
        v, q = f.get('value') or 0, f.get('qty') or 0
        tv += v
        if q <= 0:
            nv += v
            continue
        ex[f['from']] = ex.get(f['from'], 0) + q
        im[f['to']] = im.get(f['to'], 0) + q
    world = sum(ex.values())

    def shares(dct):
        rows = [[c, round(100.0 * t / world, 1), int(round(t))] for c, t in dct.items()
                if world and 100.0 * t / world >= 0.1]
        missing.update(r[0] for r in rows if r[0] not in cent)
        return sorted(rows, key=lambda r: -r[2])
    rec['exports'], rec['imports'] = shares(ex), shares(im)
    rec['trade'] = {'year': TRADE_YEAR, 'world_t': int(round(world)),
                    'no_t_pct': round(100.0 * nv / tv, 1) if tv else 0}

# ---- strategic stockpiles: what each holder publishes (the atlas's stockpiles page) ------------------
sp = json.load(io.open(os.path.join(ATLAS, 'out', 'stockpiles.json'), encoding='utf-8'))
sp_note = {m['label']: m for m in sp['materials']}
for rec in mats:
    n = sp_note.get(rec['label'])
    rec['stock'], rec['stock_note'] = (n['buffer'], n['note']) if n else (None, None)

dump('atlas.json', {'generated': d.get('generated'), 'headlineYear': d.get('headlineYear'),
                    'trade_source': fl.get('source'), 'centroids': cent, 'materials': mats})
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
# stockpile holders are drawn at their seat of government, so the marker does not sit on the country's share label
SEATS = {'United States': (-77.04, 38.90), 'Japan': (139.69, 35.69), 'South Korea': (126.98, 37.57),
         'China': (116.40, 39.90), 'European Union': (4.35, 50.85)}
INFRA['stockpiles'] = [[SEATS[r['who'].split(' (')[0]][0], SEATS[r['who'].split(' (')[0]][1],
                        r['who'], r['fact'], r['verdict']] for r in sp['regimes']]
print('ports %d, airports %d, chokepoints %d' % (len(ports), len(airports), len(chokes)))

# city names (Natural Earth populated places, public domain): shown when the globe is zoomed in. The source's
# transliterations of Ukrainian cities are replaced by the Ukrainian ones.
UA_NAMES = {'Kiev': 'Kyiv', 'Kharkov': 'Kharkiv', 'Odessa': 'Odesa', 'Lvov': 'Lviv', 'Dnipropetrovsk': 'Dnipro',
            'Dnepropetrovsk': 'Dnipro', 'Kirovohrad': 'Kropyvnytskyi', 'Zaporizhzhya': 'Zaporizhzhia',
            'Vinnytsya': 'Vinnytsia', 'Nikolayev': 'Mykolaiv', 'Chernigov': 'Chernihiv', 'Rovno': 'Rivne',
            'Dzhankoy': 'Dzhankoi', 'Yevpatoriya': 'Yevpatoria', 'Izmayil': 'Izmail', 'Kupyansk': 'Kupiansk'}
places = []
with fiona.open(os.path.join(RAW, 'ne_10m_populated_places_simple', 'ne_10m_populated_places_simple.shp')) as src:
    for f in src:
        q = f['properties']
        if q['scalerank'] is None or q['scalerank'] > 7:
            continue
        x, y = f['geometry']['coordinates'][:2]
        places.append([round(x, 3), round(y, 3), UA_NAMES.get(q['name'], q['name']), int(q['scalerank'])])
places.sort(key=lambda r: (r[3], r[2]))
dump('places.json', places)
print('places %d' % len(places))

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
# WHAT IS KEPT. The candidate releases hold every event that MAY be organised violence: a gang shooting in a
# European town is in them. An armed conflict is something else, so two of the dataset's own fields are used:
#   - code_status: UCDP marks an event "Clear" or "Check ..." (sides not identified, deaths or place unsure);
#     only "Clear" events are kept;
#   - dyad_new_id: the pair of sides. A pair is kept when its clear events add up to at least 25 deaths over
#     the period held - the UCDP threshold for an active conflict, applied here to the period, not the year.
ev_all = len(ev)
ev = {k: r for k, r in ev.items() if r['code_status'] == 'Clear'}
dyad_deaths = {}
for r in ev.values():
    dyad_deaths[r['dyad_new_id']] = dyad_deaths.get(r['dyad_new_id'], 0) + int(r['best'])
ev = {k: r for k, r in ev.items() if dyad_deaths[r['dyad_new_id']] >= 25}
# Three things are written for the page.
#   cells   each half-degree square: events, deaths, its country, the kind of violence that killed most there
#           (UCDP: 1 state-based, 2 non-state, 3 one-sided), the pairs of sides with most deaths there, and the
#           same counts month by month;
#   areas   for each pair of sides, the shape of the ground its events cover over the period: the squares
#           joined and rounded off. It is where the fighting was recorded, NOT who controls the ground;
#   events  every event, in one file a month: place, day, sides, deaths and the report it rests on.
months = sorted({r['date_start'][:7] for r in ev.values()})
mi = {m: k for k, m in enumerate(months)}
# An event whose place is known only to the country (where_prec 6) or lies in international waters or
# airspace (7) is counted in its conflict's totals but is NOT drawn: the dataset puts it at the centre of the
# country, where nothing happened. Some of these are monthly totals of a whole war.
cells, dy, d0, d1 = {}, {}, None, None
located, unplaced = [], [0, 0]
for r in ev.values():
    try:
        la, lo = float(r['latitude']), float(r['longitude'])
    except ValueError:
        continue
    n, typ, did = int(r['best']), int(r['type_of_violence']), r['dyad_new_id']
    prec = int(r['where_prec'] or 0)
    key = (math.floor(lo * 2) / 2 + 0.25, math.floor(la * 2) / 2 + 0.25)
    m = mi[r['date_start'][:7]]
    g = dy.setdefault(did, {'name': r['dyad_name'], 'type': typ, 'n': 0, 'd': 0, 'm': [0] * len(months), 'cells': set()})
    g['n'] += 1
    g['d'] += n
    g['m'][m] += n
    a = b = r['date_start'][:10]
    d0 = a if d0 is None or a < d0 else d0
    d1 = b if d1 is None or b > d1 else d1
    if prec >= 6:
        unplaced[0] += 1
        unplaced[1] += n
        continue
    g['cells'].add(key)
    c = cells.setdefault(key, {'n': 0, 'd': 0, 'country': {}, 'type': {}, 'dy': {}, 'm': {}})
    c['n'] += 1
    c['d'] += n
    c['country'][r['country']] = c['country'].get(r['country'], 0) + 1
    t = c['type'].setdefault(typ, [0, 0])
    t[0] += n
    t[1] += 1
    q = c['dy'].setdefault(did, [0, 0])
    q[0] += n
    q[1] += 1
    w = c['m'].setdefault(m, [0, 0])
    w[0] += 1
    w[1] += n
    located.append((r, lo, la, m, typ, n, did, prec))
order = sorted(dy, key=lambda x: (-dy[x]['d'], -dy[x]['n'], x))
used = {x: k for k, x in enumerate(order)}
dyads = [[dy[x]['name'], dy[x]['type'], dy[x]['n'], dy[x]['d'], dy[x]['m']] for x in order]
conf = []
for k, v in sorted(cells.items()):
    top = sorted(v['dy'], key=lambda x: (-v['dy'][x][0], -v['dy'][x][1], x))[:3]
    kind = max(v['type'], key=lambda x: (v['type'][x][0], v['type'][x][1]))
    conf.append([k[0], k[1], v['n'], v['d'], max(v['country'], key=v['country'].get), kind,
                 [used[x] for x in top], [[m, w[0], w[1]] for m, w in sorted(v['m'].items())]])
areas = []
for x in order:
    if not dy[x]['cells']:
        continue
    g = unary_union([Point(c).buffer(0.42, 6) for c in sorted(dy[x]['cells'])]).buffer(0.30, 6).buffer(-0.22, 6).simplify(0.04)
    for poly in (list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]):
        ring = [[round(px, 2), round(py, 2)] for px, py in poly.exterior.coords][:-1]
        if len(ring) >= 4 and all(abs(px) < 179 for px, _ in ring):
            areas.append([used[x], ring])
dump('conflict.json', {'from': d0, 'to': d1, 'months': months, 'events': len(ev), 'events_in_releases': ev_all,
                       'min_deaths': 25, 'unplaced': unplaced, 'dyads': dyads, 'areas': areas, 'cells': conf})
# The repository's commit gate refuses a short list of words wherever they appear (check.py). A report that
# happens to contain one - a place name, in one case - keeps its event and loses that piece of text.
import sys
sys.path.insert(0, ATLAS)
from check import _scrub_pattern
GATE = _scrub_pattern()


def gate(text):
    return '' if GATE.search(text) else text


by_month = {}
for r, lo, la, m, typ, n, did, prec in located:
    head = ' '.join((r.get('source_headline') or '').split(';')[0].split())
    by_month.setdefault(m, []).append([round(lo, 3), round(la, 3), r['date_start'][5:10], typ, n, used[did],
                                       gate((r.get('where_coordinates') or '').strip()[:60]),
                                       gate(head[:157] + '...' if len(head) > 160 else head),
                                       gate((r.get('source_office') or '').split(';')[0].strip()[:40]), prec])
for m, rows in sorted(by_month.items()):
    dump('events_%s.json' % months[m], sorted(rows, key=lambda e: (e[2], e[0], e[1])))
INFRA['conflict'] = {'from': d0, 'to': d1}
dump('infra.json', INFRA)
print('conflict: %d of %d events kept, %s to %s, %d cells, %d deaths (best estimate)' % (len(ev), ev_all, d0, d1, len(conf), sum(c[3] for c in conf)))
print('conflict: %d months, %d pairs of sides, %d areas, %d events placed' % (len(months), len(dyads), len(areas), len(located)))
print('conflict: %d events (%d deaths) known only by country: counted, not drawn' % tuple(unplaced))
