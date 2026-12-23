#!/usr/bin/env python3
"""
Atlas globe - sea routes of each material's world trade. Writes data/routes.json.

    python globe/build_routes.py

WHAT IT DOES. For each atlas material, the largest bilateral flows of 2024 (atlas out/flows_2024.json,
reconciled trade, tonnes) are sent along the shortest sea path of the Eurostat SeaRoute network
(raw/marnet_plus_100km.gpkg, EUPL-1.2), from a port of the exporting country to a port of the
importing one. The tonnes of every flow are added up on each stretch of sea it crosses, so a lane is
drawn thicker where more of the material passes.

WHAT IT IS NOT. Customs data say who sold to whom, not which port or ship carried it. So:
  - an exporter ships from its busiest export port (IMF PortWatch: the port's share of the country's
    sea-borne exports); where the atlas names mines of the material in that country, from its port
    nearest those mines; an importer receives at its busiest import port; a country with no sea port
    uses the nearest large port of another country;
  - flows between countries that share a border are taken to go overland and are not drawn;
  - the Arctic passages are closed (as in SeaRoute's default use); Suez and Panama are open.
The result is a modelled route for real flows - where the tonnes would pass on the shortest sea path -
not ship tracks.
"""
import io
import json
import math
import os

import fiona
import networkx as nx
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

from borders import crimea_to_ukraine      # Crimea is drawn in Ukraine: see borders.py

HERE = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.path.dirname(HERE)
RAW = os.path.join(HERE, 'raw')
OUT = os.path.join(HERE, 'data')
CLOSED = {'northwest', 'northeast'}          # Arctic passages
SHARE = 0.90                                 # route the largest flows up to this share of world tonnes
MAXFLOWS = 120


def unit(lon, lat):
    lo, la = math.radians(lon), math.radians(lat)
    return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))


def km(a, b):
    va, vb = unit(*a), unit(*b)
    d = max(-1.0, min(1.0, sum(x * y for x, y in zip(va, vb))))
    return 6371.0 * math.acos(d)


# ---- the sea network ----------------------------------------------------------------------------------
def bend(a, b):
    """Points along the great circle from a to b, one per degree, so a long stretch follows the globe."""
    va, vb = unit(*a), unit(*b)
    w = math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(va, vb)))))
    n = max(1, int(math.ceil(math.degrees(w))))
    out = []
    for k in range(n + 1):
        t = k / n
        if w < 1e-9:
            x, y, z = va
        else:
            ka, kb = math.sin((1 - t) * w) / math.sin(w), math.sin(t * w) / math.sin(w)
            x, y, z = ka * va[0] + kb * vb[0], ka * va[1] + kb * vb[1], ka * va[2] + kb * vb[2]
        out += [round(math.degrees(math.atan2(y, x)), 2), round(math.degrees(math.asin(max(-1.0, min(1.0, z)))), 2)]
    return out


def key(p):
    lon = round(p[0], 3)
    if lon <= -180.0:
        lon = 180.0                          # the two sides of the date line are one place
    return (lon, round(p[1], 3))


G = nx.Graph()
with fiona.open(os.path.join(RAW, 'marnet_plus_100km.gpkg')) as src:
    for f in src:
        ps = f['properties'].get('pass')
        if ps in CLOSED:
            continue
        g = f['geometry']
        lines = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
        for ln in lines:
            for a, b in zip(ln[:-1], ln[1:]):
                u, v = key(a), key(b)
                if u != v:
                    G.add_edge(u, v, w=km(u, v), p=ps)
G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
NODES = list(G.nodes)
TREE = cKDTree(np.array([unit(*n) for n in NODES]))


def snap(lon, lat):
    return NODES[TREE.query(unit(lon, lat))[1]]


# ---- countries and their ports --------------------------------------------------------------------------
shp = os.path.join(RAW, 'ne_110m_admin_0_countries', 'ne_110m_admin_0_countries.shp')
poly, cent = {}, {}
with fiona.open(shp) as src:
    for f in src:
        p = dict(f['properties'])
        iso = p.get('ISO_A2')
        if iso in ('-99', None) or len(iso) != 2:
            iso = p.get('ISO_A2_EH')
        if iso in ('-99', None) or p.get('ADM0_A3') == 'ATA':
            continue
        poly[iso] = shape(f['geometry'])
        cent[iso] = (p['LABEL_X'], p['LABEL_Y'])
poly['RU'], poly['UA'] = crimea_to_ukraine(poly['RU'], poly['UA'])
atlas_cent = json.load(io.open(os.path.join(OUT, 'atlas.json'), encoding='utf-8'))['centroids']
isos = list(poly)
grown = [poly[i].buffer(0.3) for i in isos]
tree = STRtree(grown)

# Ports: IMF PortWatch port list (raw/portwatch_ports.json, python fetch_sources.py). Each port carries its
# share of its country's sea-borne exports and imports - the measure of size used here. Credit: "Source:
# International Monetary Fund, PortWatch" (terms in SOURCES.md).
import sys
sys.path.insert(0, ATLAS)
import baci                                   # the atlas's one country table (ISO3 -> ISO2)
I3 = {r.iso3: r.iso2 for r in baci.countries().itertuples() if r.iso3 and r.iso2}
by_country = {}
for r in json.load(io.open(os.path.join(RAW, 'portwatch_ports.json'), encoding='utf-8')):
    c = I3.get(r['ISO3'])
    if not c or r['lat'] is None:
        continue
    tot = r['vessel_count_total'] or 0
    if tot and (r['vessel_count_tanker'] or 0) > 0.6 * tot:    # oil and gas terminals: not for minerals
        continue
    node = snap(r['lon'], r['lat'])
    if km((r['lon'], r['lat']), node) > 150:  # a port the 100 km network does not reach (lakes, rivers)
        continue
    by_country.setdefault(c, []).append({'name': r['portname'], 'x': r['lon'], 'y': r['lat'], 'node': node,
                                         'exp': r['share_country_maritime_export'] or 0.0,
                                         'imp': r['share_country_maritime_import'] or 0.0})
ALLPORTS = [q for lst in by_country.values() for q in lst]
# Named mines (Jasansky et al., via data/facilities.json): the exporter ships from the port nearest its
# own mines of that material. Product keywords as on the page (index.html FAC_KEYS).
FAC_KEYS = [(r'rare-earth', r'rare earth|monazite'), (r'lithium', r'lithium|spodumene'), (r'cobalt', r'cobalt'),
            (r'nickel', r'nickel'), (r'copper', r'copper|coper'), (r'manganese', r'mangan'), (r'bauxite', r'bauxite'),
            (r'platinum', r'platinum|pgm'), (r'palladium', r'palladium|pgm'), (r'niobium', r'niob'),
            (r'titanium', r'ilmenite|rutile|leucoxene|titanium'), (r'coking coal', r'coking|metallurgical coa'),
            (r'phosph', r'phosph'), (r'fluorspar', r'fluorspar'), (r'antimony', r'antimony'), (r'gallium', r'gallium')]
import re
FAC = json.load(io.open(os.path.join(OUT, 'facilities.json'), encoding='utf-8'))
for r in FAC:
    pt = Point(r[0], r[1])
    hits = [isos[i] for i in tree.query(pt) if grown[i].contains(pt)]
    r.append(min(hits, key=lambda i: poly[i].distance(pt)) if hits else None)


def mines_of(title, c):
    for tk, pk in FAC_KEYS:
        if re.search(tk, title, re.I):
            pts = [(r[0], r[1]) for r in FAC if r[-1] == c and re.search(pk, r[4] or '', re.I)]
            return pts or None
    return None


def candidates(c, title=None):
    """[(port name, network node, own port?)]: where the country ships from (title given) or receives at.
    Exporter: its port with the largest share of the country's sea exports; if the atlas names mines of
    the material in the country, its port nearest those mines among the ports carrying at least 1% of
    the country's sea exports. Importer: its port with the largest share of the country's sea imports.
    A country with no sea port: the nearest port carrying at least 5% of its own country's trade."""
    own = by_country.get(c, [])
    key = 'exp' if title else 'imp'
    where = mines_of(title, c) if title else None
    if own:
        if where is not None:              # the port nearest to the most of its named mines
            pool = [q for q in own if q['exp'] >= 0.01] or own
            votes = {}
            for m in where:
                n = min(range(len(pool)), key=lambda i: km(m, (pool[i]['x'], pool[i]['y'])))
                votes[n] = votes.get(n, 0) + 1
            q = pool[max(votes, key=lambda i: (votes[i], pool[i]['exp']))]
        else:
            q = max(own, key=lambda q: q[key])
        return [(q['name'], q['node'], True)]
    if where is None:
        where = cent.get(c) or (tuple(atlas_cent[c][:2]) if c in atlas_cent else None)
        if where is None:
            return []
    else:
        v = np.mean([unit(*m) for m in where], axis=0)
        where = (math.degrees(math.atan2(v[1], v[0])), math.degrees(math.asin(v[2] / np.linalg.norm(v))))
    q = min((q for q in ALLPORTS if q[key] >= 0.05), key=lambda q: km(where, (q['x'], q['y'])))
    return [(q['name'], q['node'], False)]

def neighbours(a, b):
    return a in poly and b in poly and poly[a].buffer(0.2).intersects(poly[b])


_sp = {}
def tree_from(node):
    if node not in _sp:
        _sp[node] = nx.dijkstra_predecessor_and_distance(G, node, weight='w')
    return _sp[node]


def route(a, b, title):
    best = None
    for na, ua, owna in candidates(a, title):
        pred, dist = tree_from(ua)
        for nb, ub, ownb in candidates(b):
            d = dist.get(ub)
            if d is not None and (best is None or d < best[0]):
                best = (d, ua, ub, na, nb, owna and ownb)
    if best is None:
        return None
    d, ua, ub, na, nb, own = best
    pred, _ = tree_from(ua)
    path, n = [ub], ub
    while n != ua:
        n = pred[n][0]
        path.append(n)
    return d, path[::-1], na, nb, own


# ---- flows -------------------------------------------------------------------------------------------------
flows = json.load(io.open(os.path.join(ATLAS, 'out', 'flows_2024.json'), encoding='utf-8'))
TITLES = {m['label']: m['title'] for m in json.load(io.open(os.path.join(ATLAS, 'out', 'data.json'), encoding='utf-8'))['materials']}
EDGE, edges, out = {}, [], {}
for label, rows in flows['materials'].items():
    agg = {}
    for r in rows:
        q = r.get('qty')
        if not q or r['from'] == r['to']:
            continue
        agg[(r['from'], r['to'])] = agg.get((r['from'], r['to']), 0.0) + float(q)
    world = sum(agg.values())
    if not world:
        continue
    on_edge, who, fl, taken, overland, unplaced = {}, {}, [], 0.0, 0.0, 0.0
    for (a, b), t in sorted(agg.items(), key=lambda kv: -kv[1]):
        if taken >= SHARE * world or len(fl) + 1 > MAXFLOWS:
            break
        taken += t
        if neighbours(a, b):
            overland += t
            continue
        r = route(a, b, TITLES.get(label, ''))
        if r is None:
            unplaced += t
            continue
        d, path, na, nb, own = r
        passes = []
        for u, v in zip(path[:-1], path[1:]):
            e = (u, v) if u < v else (v, u)
            if e not in EDGE:
                EDGE[e] = len(edges)
                edges.append(bend(e[0], e[1]))
            i = EDGE[e]
            on_edge[i] = on_edge.get(i, 0.0) + t
            who.setdefault(i, []).append(len(fl))
            ps = G.edges[u, v]['p']
            if ps and ps not in passes:
                passes.append(ps)
        fl.append([a, b, round(t), round(d), na, nb, passes])
    out[label] = {'world_t': round(world), 'shown_t': round(taken), 'overland_t': round(overland),
                  'unplaced_t': round(unplaced), 'flows': fl,
                  'edges': [[i, round(t), who[i][:3]] for i, t in sorted(on_edge.items(), key=lambda kv: kv[1])]}
    print('%-12s flows %3d  sea %5.1f%%  overland %5.1f%%  unplaced %4.1f%% of world tonnes' % (
        label, len(fl), 100 * (taken - overland - unplaced) / world, 100 * overland / world, 100 * unplaced / world))

with io.open(os.path.join(OUT, 'routes.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump({'year': 2024, 'edges': edges, 'materials': out}, f, ensure_ascii=False, separators=(',', ':'))
print('routes.json %.1f kB, %d sea stretches' % (os.path.getsize(os.path.join(OUT, 'routes.json')) / 1024, len(edges)))
