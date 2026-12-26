#!/usr/bin/env python3
"""
Atlas globe - the mines as they are seen from orbit: their real shapes, and how the mapped area changed.

    python globe/build_mines.py

1. SHAPES (data/mines/t_<lon>_<lat>.json, one file per 5-degree square, loaded when the globe is close).
   Maus et al., global-scale mining polygons, version 2 (raw/maus/maus_v2.gpkg; CC BY-SA 4.0): 44,929 areas
   drawn by hand on satellite pictures of about 2019. One date: these shapes say where and how large, not
   whether a mine grew. Each outline is simplified to about 90 m and passed on under CC BY-SA 4.0.

2. CHANGE (data/mine_growth.json). Sepin, Vashold and Kuschnig (2025), "Mapping mining areas in the tropics
   from 2016 to 2024" (Nature Sustainability; Zenodo 10.5281/zenodo.17034288, raw/sepin/): mining areas found
   by a model on satellite pictures, every year, TROPICS ONLY. The Zenodo record states no licence, so the
   shapes themselves are NOT passed on. What is written here is the atlas's own sum: the mapped area, in
   square kilometres, inside each quarter-degree square, year by year (an area crossing squares is split
   between them by the part inside each). It is a model's reading, not a survey;
   the authors' 2024 layer maps less than 2023 in most countries, so change is measured 2016 to 2023.

3. CHECKS ON THE PICTURE (globe/sepin_checks.csv, the atlas's own work, 26 Dec 2026). Every model area larger than
   50 km2 (707 area-years at 142 places) was looked at on the Sentinel-2 cloudless picture of its year. 19 places are
   not mines (forest, farmland, desert, a city, a steelworks): their areas are left out of every sum and listed as
   model errors. 15 places hold a real mine inside an outline much larger than it: they are counted as mapped and
   flagged. The smaller areas were not checked one by one.
"""
import csv
import io
import json
import math
import os
import sqlite3
import struct

import fiona
from shapely import wkb
from shapely.geometry import box, shape

HERE = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'data')
TILE = 5                      # degrees: one file of shapes per 5 x 5 degree square
CELL = 0.25                   # degrees: the square the yearly areas are added up on
YEARS = list(range(2016, 2025))


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return os.path.getsize(path)


def gpkg_geom(blob):
    """A GeoPackage geometry blob -> shapely (the header is skipped; its length depends on the envelope flag)."""
    flags = blob[3]
    env = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(flags >> 1) & 7]
    return wkb.loads(bytes(blob[8 + env:]))


# ---- 1. the shapes ----------------------------------------------------------------------------------------
tiles, n_pts = {}, 0
with fiona.open(os.path.join(ATLAS, 'raw', 'maus', 'maus_v2.gpkg')) as src:
    for f in src:
        g = shape(f['geometry'])
        if g.is_empty:
            continue
        s = g.simplify(0.0008, preserve_topology=True)
        ring = [[round(x, 4), round(y, 4)] for x, y in s.exterior.coords][:-1]
        if len(ring) < 3:
            ring = [[round(x, 4), round(y, 4)] for x, y in g.exterior.coords][:-1]
        if len(ring) < 3:
            continue
        c = g.centroid
        key = (int(math.floor(c.x / TILE) * TILE), int(math.floor(c.y / TILE) * TILE))
        p = f['properties']
        tiles.setdefault(key, []).append([round(float(p['AREA']), 3), p['ISO3_CODE'], [v for q in ring for v in q]])
        n_pts += len(ring)
size, index = 0, []
for key, rows in sorted(tiles.items()):
    rows.sort(key=lambda r: -r[0])
    size += dump(os.path.join(OUT, 'mines', 't_%d_%d.json' % key), rows)
    index.append([key[0], key[1], len(rows)])
print('shapes: %d areas, %d points, %d files, %.1f MB' % (sum(len(v) for v in tiles.values()), n_pts, len(tiles), size / 1e6))

# ---- 2. the change, tropics only ---------------------------------------------------------------------------
con = sqlite3.connect(os.path.join(ATLAS, 'raw', 'sepin', 'sepin_precise.gpkg'))
cells, flagged = {}, set()
checks = {}
with open(os.path.join(HERE, 'sepin_checks.csv'), encoding='utf-8') as f:
    for r in csv.DictReader(f):
        checks[int(r['fid'])] = r
errors = {}
# Each area is SPLIT over the quarter-degree squares it covers, in proportion to the part inside each one.
# (Until 26 Dec 2026 the whole area went to the square holding its centre: large areas, up to ~1,400 km2,
# then piled into one square - ten squares held more than their own size - and jumped from square to square
# as the centre moved between years.)
def key_of(i, j):
    return (round(i * CELL + CELL / 2, 3), round(j * CELL + CELL / 2, 3))


for fid, blob, year, area in con.execute('select fid, geom, year, area from "mine-predictions-precise-v1_4326"'):
    chk = checks.get(fid)
    if chk and chk['verdict'] == 'not a mine':
        e = errors.setdefault(chk['site'], {'note': chk['seen_on_picture'], 'years': {}, 'lon': float(chk['lon']), 'lat': float(chk['lat'])})
        e['years'][int(year)] = round(area / 1e6, 1)
        continue
    try:
        g = gpkg_geom(blob)
    except Exception:
        continue
    if g.is_empty:
        continue
    yi, km2 = int(year) - YEARS[0], area / 1e6
    over = bool(chk)               # the only other verdict: outline much larger than the mine
    x0, y0, x1, y1 = g.bounds
    i0, i1, j0, j1 = math.floor(x0 / CELL), math.floor(x1 / CELL), math.floor(y0 / CELL), math.floor(y1 / CELL)
    if i0 == i1 and j0 == j1:
        cells.setdefault(key_of(i0, j0), [0.0] * len(YEARS))[yi] += km2
        if over:
            flagged.add(key_of(i0, j0))
        continue
    if not g.is_valid:
        g = g.buffer(0)
    whole = g.area
    if whole <= 0:
        continue
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            part = g.intersection(box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL)).area
            if part > 0:
                cells.setdefault(key_of(i, j), [0.0] * len(YEARS))[yi] += km2 * part / whole
                if over:
                    flagged.add(key_of(i, j))
rows = [[k[0], k[1], [round(v, 2) for v in a]] + ([1] if k in flagged else []) for k, a in sorted(cells.items()) if max(a) >= 0.2]
# the places checked on the picture and found not to be mines: where, the largest area the model gave, the years, why
err = [[round(e['lon'], 3), round(e['lat'], 3), max(e['years'].values()), min(e['years']), max(e['years']), e['note']]
       for e in sorted(errors.values(), key=lambda e: -max(e['years'].values()))]
lat = [r[1] for r in rows]
size = dump(os.path.join(OUT, 'mine_growth.json'), {'years': YEARS, 'cell': CELL, 'from': 2016, 'to': 2023,
                                                    'south': min(lat), 'north': max(lat), 'tile': TILE, 'tiles': index, 'cells': rows, 'errors': err})
i0, i1 = 0, 2023 - YEARS[0]
up = sum(1 for r in rows if r[2][i0] > 0 and r[2][i1] >= 1.2 * r[2][i0])
new = sum(1 for r in rows if r[2][i0] == 0 and r[2][i1] > 0)
down = sum(1 for r in rows if r[2][i0] > 0 and r[2][i1] <= 0.8 * r[2][i0])
print('change: %d quarter-degree squares between %.1f and %.1f degrees of latitude, %.0f kB' % (len(rows), min(lat), max(lat), size / 1e3))
print('        2016 -> 2023: %d grew by a fifth or more, %d appeared, %d shrank by a fifth or more' % (up, new, down))
print('        mapped area %.0f km2 in 2016, %.0f km2 in 2023' % (sum(r[2][i0] for r in rows), sum(r[2][i1] for r in rows)))
print('checks: %d places left out as not mines, %d squares flagged (outline much larger than the mine)' % (len(err), sum(1 for r in rows if len(r) > 3)))
