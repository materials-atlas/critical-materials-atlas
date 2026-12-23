#!/usr/bin/env python3
"""
Atlas globe - real ship traffic. Writes data/shipdensity.png (+ data/shipdensity.json, its extent).

    python build_density.py

SOURCE. World Bank, "Global Shipping Traffic Density" (datacatalog.worldbank.org/search/dataset/0037580),
commercial ships: hourly AIS positions Jan 2015 - Feb 2021, counted on a ~500 m grid, from IMF analysis
(World Seaborne Trade Monitoring System). Licence: Creative Commons Attribution 4.0 (read on the
dataset page, 23 Nov 2026). Credit line on the page.
The 10 GB grid is read straight from the zip in raw/ (python fetch_sources.py), averaged to a world
picture of 2880 x 1360 cells (~14 km), and drawn on a log scale: a cell is brighter the more ship
positions were recorded in it. The picture is a derived image, rebuilt here; the page loads it, so it is kept in git.
"""
import io
import json
import os

import numpy as np
import rasterio
from rasterio.enums import Resampling
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = '/vsizip/' + os.path.join(HERE, 'raw', 'shipdensity_commercial.zip').replace('\\', '/') + '/ShipDensity_Commercial1.tif'
W, H = 2880, 1360

with rasterio.open(SRC) as s:
    a = s.read(1, out_shape=(H, W), resampling=Resampling.average, masked=True).astype('float64').filled(0)
    b = s.bounds
a[a < 0] = 0
pos = a[a > 0]
lo, hi = np.log10(np.percentile(pos, 50)), np.log10(np.percentile(pos, 99.9))
k = np.zeros_like(a)
m = a > 0
k[m] = np.clip((np.log10(a[m]) - lo) / (hi - lo), 0, 1)
k[(a > 0) & (k == 0)] = 0.02              # every cell with ships shows, faintly
# colour: deep cyan for light traffic -> white for the busiest lanes; transparent where no ship passed
c0, c1 = np.array([60, 170, 230]), np.array([255, 255, 255])
rgb = (c0[None, None, :] * (1 - k[..., None]) + c1[None, None, :] * k[..., None]).astype('uint8')
alpha = (np.where(m, 40 + 215 * k ** 0.8, 0)).astype('uint8')
img = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')
out = os.path.join(HERE, 'data', 'shipdensity.png')
img.save(out, optimize=True)
with io.open(os.path.join(HERE, 'data', 'shipdensity.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump({'west': b.left, 'south': b.bottom, 'east': b.right, 'north': b.top,
               'period': 'Jan 2015 - Feb 2021', 'ships': 'commercial'}, f)
print('shipdensity.png %.1f MB, %d x %d, %.1f%% of cells with ships' % (os.path.getsize(out) / 1e6, W, H, 100 * m.mean()))
