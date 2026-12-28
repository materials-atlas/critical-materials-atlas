# -*- coding: utf-8 -*-
"""Research note for buildout-study/: grid transformers rose with all electrical equipment, and their steel moved to China.

Every number on the page is read from out/buildout_study.json (written by buildout-study/analysis.py,
committed before its first run) or from buildout-study/exploratory_electrical_boom.json (an unfiled,
labelled exploratory check). Nothing here computes a result. References are copied from
buildout-study/literature.md, where each source was opened and quoted on 2026-09-18.

The study was filed as a test. Its pre-trend rule failed and three reviewers showed that the
transformer-specific reading does not survive a comparison with other electrical equipment, so the
page is written as a descriptive note, and says why.

Writes grid-trade.html.  Usage: python build_grid_trade_paper.py
"""
import io
import json
import math
import os
from decimal import Decimal, ROUND_HALF_UP
from runpy import run_path

from add_canonicals import clean_url
from add_head import FAVICONS, SKIPLINK, add_contact

ROOT = os.environ.get('ATLAS_ROOT', os.path.dirname(os.path.abspath(__file__)))
REPO = 'https://github.com/materials-atlas/critical-materials-atlas/blob/main/buildout-study/'
DOC = os.path.join(ROOT, 'out', 'buildout_study.json')
EXPL = os.path.join(ROOT, 'buildout-study', 'exploratory_electrical_boom.json')
EU = os.path.join(ROOT, 'out', 'buildout_eu.json')                    # amendment B
US = os.path.join(ROOT, 'out', 'buildout_us.json')                    # amendment C
CT = os.path.join(ROOT, 'out', 'buildout_comtrade.json')              # amendment D
OR = os.path.join(ROOT, 'out', 'buildout_origins.json')               # descriptive, B and C
SUP = os.path.join(ROOT, 'out', 'buildout_supply.json')               # amendment E
GRID = os.path.join(ROOT, 'out', 'eu_grid_supply.json')               # separate filing: eu-grid-supply/
GRID_FILING = 'https://github.com/materials-atlas/critical-materials-atlas/blob/main/eu-grid-supply/PREREGISTRATION.md'
OUT = os.path.join(ROOT, 'grid-trade.html')

NAMES = {'CHN': 'China', 'JPN': 'Japan', 'RUS': 'Russia', 'DEU': 'Germany', 'KOR': 'South Korea',
         'MEX': 'Mexico', 'TUR': 'Türkiye', 'USA': 'the United States', 'NLD': 'the Netherlands',
         'SGP': 'Singapore'}

REFS = [
    ('DOE2024', 'U.S. Department of Energy (2024). <i>Large Power Transformer Resilience: Report to Congress</i>. July 2024.',
     'https://www.energy.gov/sites/default/files/2024-10/EXEC-2022-001242%20-%20Large%20Power%20Transformer%20Resilience%20Report%20signed%20by%20Secretary%20Granholm%20on%207-10-24.pdf'),
    ('DOE2022', 'U.S. Department of Energy (2022). <i>Electric Grid Supply Chain Review: Large Power Transformers and High Voltage Direct Current Systems. Supply Chain Deep Dive Assessment</i>. February 2022.',
     'https://www.energy.gov/sites/default/files/2022-02/Electric%20Grid%20Supply%20Chain%20Report%20-%20Final.pdf'),
    ('GAO2023', 'U.S. Government Accountability Office (2023). <i>Electricity Grid: DOE Could Better Support Industry Efforts to Ensure Adequate Transformer Reserves</i>. GAO-23-106180.',
     'https://www.gao.gov/products/gao-23-106180'),
    ('IEA2023', 'International Energy Agency (2023). <i>Electricity Grids and Secure Energy Transitions</i>. Paris, October 2023.',
     'https://www.iea.org/reports/electricity-grids-and-secure-energy-transitions'),
    ('IEA2025', 'International Energy Agency (2025). <i>Building the Future Transmission Grid: Strategies to Navigate Supply Chain Challenges</i>. Paris, February 2025.',
     'https://www.iea.org/reports/building-the-future-transmission-grid'),
    ('NLR2026', 'Ramasamy, V., Cooperman, A., Jayswal, R. and Seward, M. (2026). <i>Large Power Transformer Supply Chain Gap Analysis and Domestic Content Strategies for Hydropower Rehabilitation: Supplemental Report</i>. NLR/TP-5700-96742, National Laboratory of the Rockies.',
     'https://docs.nlr.gov/docs/fy26osti/96742.pdf'),
    ('BLS', 'U.S. Bureau of Labor Statistics. <i>PPI by Commodity: Machinery and Equipment: Power and Distribution Transformers, Except Parts</i> (WPU117409), annual average of monthly values.',
     'https://fred.stlouisfed.org/series/WPU117409'),
    ('GZ2010', 'Gaulier, G. and Zignago, S. (2010). "BACI: International Trade Database at the Product-Level. The 1994-2007 Version." CEPII Working Paper 2010-23.',
     'http://www.cepii.fr/PDF_PUB/wp/2010/wp2010-23.pdf'),
    ('Schott2004', 'Schott, P. K. (2004). "Across-Product Versus Within-Product Specialization in International Trade." <i>Quarterly Journal of Economics</i> 119(2): 647-678.',
     'https://doi.org/10.1162/0033553041382201'),
    ('Silver2007', 'Silver, M. (2007). "Do Unit Value Export, Import, and Terms of Trade Indices Represent or Misrepresent Price Indices?" IMF Working Paper 07/121.',
     'https://doi.org/10.5089/9781451866858.001'),
    ('Shapiro2022', 'Shapiro, A. H. (2022). "Decomposing Supply and Demand Driven Inflation." Federal Reserve Bank of San Francisco Working Paper 2022-18.',
     'https://doi.org/10.24148/wp2022-18'),
]
REFNUM = {k: i + 1 for i, (k, _, _) in enumerate(REFS)}
PCT = {}


def cite(*keys):
    return '<sup class="cite">[%s]</sup>' % ','.join('<a href="#ref-%s">%d</a>' % (k, REFNUM[k]) for k in keys)


def r0(x):
    """Conventional rounding (half up), so 12.5 prints as 13 and not as 12."""
    return int(Decimal(str(x)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def pct(b):
    v = PCT.get(round(b, 4))
    v = v if v is not None else 100 * (math.exp(b) - 1)
    return ('%+d%%' % r0(v)) if r0(v) != 0 else '0%'


def pct_raw(b):
    """A log-point bound shown as a percent, so an interval sits in the same unit as its estimate."""
    return '%+d%%' % r0(100 * (math.exp(b) - 1))


def sh(x):
    return '%d%%' % r0(100 * x)


def fp(p):
    return '&lt;0.001' if p < 0.001 else ('%.3f' % p)


def num(x, fmt='%+.2f'):
    """Signed number. Where two decimals would print 0.00 for a value that is not zero, three are
    used, so an interval that crosses zero never loses its minus sign."""
    s = fmt % x
    if s in ('-0.00', '+0.00'):
        return '0' if x == 0 else '%+.3f' % x
    return s


def _collect(o):
    if isinstance(o, dict):
        if 'beta' in o and 'pct' in o:
            PCT[round(o['beta'], 4)] = o['pct']
        for v in o.values():
            _collect(v)
    elif isinstance(o, list):
        for v in o:
            _collect(v)


def coef(e, n):
    v = e['coefs'][n] if 'coefs' in e else e[n]
    return v['beta'], v.get('p_wild_line', v.get('p_cluster_exporter')), v


def event_chart(price, volume):
    W, H, L, R, T, B = 720, 300, 52, 118, 18, 36
    years = sorted(int(y) for y in price)
    lo = min(min(v['ci95'][0] for v in price.values()), min(v['ci95'][0] for v in volume.values()))
    hi = max(max(v['ci95'][1] for v in price.values()), max(v['ci95'][1] for v in volume.values()))
    lo, hi = math.floor(lo * 10) / 10, math.ceil(hi * 10) / 10

    def x(y):
        return L + (y - years[0]) / (years[-1] - years[0]) * (W - L - R)

    def yv(v):
        return T + (hi - v) / (hi - lo) * (H - T - B)
    g = ['<rect x="%.1f" y="%d" width="%.1f" height="%d" class="post"/>'
         % (x(2020.5), T, x(2024) - x(2020.5) + 8, H - T - B)]
    tick = lo
    while tick <= hi + 1e-9:
        g.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="%s"/>'
                 % (L, W - R, yv(tick), yv(tick), 'zero' if abs(tick) < 1e-9 else 'grid'))
        g.append('<text x="%d" y="%.1f" class="ax" text-anchor="end">%s</text>'
                 % (L - 6, yv(tick) + 4, '0' if abs(tick) < 1e-9 else '%+.1f' % tick))
        tick = round(tick + 0.1, 10)
    for y in years:
        if y % 2 == 0 or y == 2019:
            g.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%d</text>' % (x(y), H - B + 18, y))
    for series, cls, dx, label in ((price, 'p', -3, 'unit value'), (volume, 'v', 3, 'tonnes')):
        pts = []
        for y in years:
            v = series[str(y)]
            X = x(y) + dx
            g.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="ci %s"/>'
                     % (X, X, yv(v['ci95'][0]), yv(v['ci95'][1]), cls))
            pts.append((X, yv(v['beta'])))
        g.append('<polyline points="%s" class="ln %s"/>' % (' '.join('%.1f,%.1f' % p for p in pts), cls))
        for X, Y in pts:
            g.append('<circle cx="%.1f" cy="%.1f" r="4" class="pt %s"/>' % (X, Y, cls))
        g.append('<text x="%.1f" y="%.1f" class="lab %s">%s %s</text>'
                 % (pts[-1][0] + 10, pts[-1][1] + 4, cls, label, num(series[str(years[-1])]['beta'])))
    return ('<svg viewBox="0 0 %d %d" role="img" aria-label="Year-by-year gap between transformers and '
            'construction and handling machinery relative to 2019, for unit values and tonnes, with 95%% '
            'intervals">%s</svg>' % (W, H, ''.join(g)))


FONT = 'font:11px Inter,system-ui,sans-serif'
GH = 'https://github.com/materials-atlas/critical-materials-atlas/blob/main/'
# Where each figure and table comes from: the raw source, then the file on this site that holds the
# computed numbers. Printed under every table and figure.
SOURCES = {
    'baci': ('CEPII BACI, release V202601, HS 2002', 'https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37'),
    'comext': ('Eurostat Comext, monthly bulk files (CN8)',
               'https://ec.europa.eu/eurostat/api/dissemination/files?dir=comext%2FCOMEXT_DATA%2FPRODUCTS'),
    'census': ('US Census Bureau, international trade API, imports by HS10',
               'https://api.census.gov/data/timeseries/intltrade/imports/hs'),
    'comtrade': ('UN Comtrade, monthly imports as reported by importers',
                 'https://comtradeplus.un.org/'),
    'prodcom': ('Eurostat Prodcom, sold production (DS-059358)',
                'https://ec.europa.eu/eurostat/web/prodcom/database'),
    'bls': ('US Bureau of Labor Statistics, PPI WPU117409', 'https://fred.stlouisfed.org/series/WPU117409'),
    'pink': ('World Bank commodity prices (Pink Sheet), copper', 'https://www.worldbank.org/en/research/commodity-markets'),
}
RESULT_FILES = {
    'study': 'out/buildout_study.json', 'expl': 'buildout-study/exploratory_electrical_boom.json',
    'eu': 'out/buildout_eu.json', 'us': 'out/buildout_us.json',
    'comtrade': 'out/buildout_comtrade.json', 'origins': 'out/buildout_origins.json',
    'supply': 'out/buildout_supply.json',
    'grid': 'out/eu_grid_supply.json',
}


def src(sources, results, note=''):
    s = ' &middot; '.join('<a href="%s">%s</a>' % (SOURCES[k][1], SOURCES[k][0]) for k in sources)
    r = ', '.join('<a href="%s%s"><code>%s</code></a>' % (GH, RESULT_FILES[k], RESULT_FILES[k]) for k in results)
    return '<p class="src"><b>Source:</b> %s. Computed values: %s.%s</p>' % (s, r, (' ' + note) if note else '')


def line_chart(series, x0, x1, lo, hi, step, fmt, label, shade=None, W=720, H=280):
    """series: list of (name, css class, {year: value} or {year: (value, lo, hi)}, open_years)."""
    L, R, T, B = 52, 150, 16, 34

    def x(y):
        return L + (y - x0) / float(x1 - x0) * (W - L - R)

    def yv(v):
        return T + (hi - v) / float(hi - lo) * (H - T - B)
    g = []
    if shade:
        g.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" class="post"/>'
                 % (x(shade[0]), T, x(shade[1]) - x(shade[0]), H - T - B))
    t = lo
    while t <= hi + 1e-9:
        g.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="%s"/>'
                 % (L, W - R, yv(t), yv(t), 'zero' if abs(t) < 1e-9 else 'grid'))
        g.append('<text x="%d" y="%.1f" class="ax" text-anchor="end">%s</text>' % (L - 6, yv(t) + 4, fmt(t)))
        t = round(t + step, 10)
    for y in range(x0, x1 + 1):
        if (x1 - x0) <= 8 or y % 2 == 0:
            g.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%d</text>' % (x(y), H - B + 18, y))
    labs = []
    for name, cls, data, open_years in series:
        ys = sorted(int(k) for k in data)
        pts = []
        for y in ys:
            v = data[str(y)]
            if isinstance(v, tuple):
                g.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="ci %s"/>'
                         % (x(y), x(y), yv(v[1]), yv(v[2]), cls))
                v = v[0]
            pts.append((x(y), yv(v), y))
        g.append('<polyline points="%s" class="ln %s"/>' % (' '.join('%.1f,%.1f' % p[:2] for p in pts), cls))
        for X, Y, y in pts:
            g.append('<circle cx="%.1f" cy="%.1f" r="4" class="pt %s%s"/>' % (X, Y, cls, ' open' if y in open_years else ''))
        labs.append([pts[-1][1] + 4, pts[-1][0] + 10, cls, name])
    labs.sort()                                        # direct labels, nudged apart so they never overlap
    for i in range(1, len(labs)):
        labs[i][0] = max(labs[i][0], labs[i - 1][0] + 14)
    for Y, X, cls, name in labs:
        g.append('<text x="%.1f" y="%.1f" class="lab %s">%s</text>' % (X, Y, cls, name))
    return '<svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>' % (W, H, label, ''.join(g))


def forest(rows, label, W=720):
    """rows: (text, estimate %, low %, high %, css class). One horizontal interval per row."""
    L, R, T, rh = 370, 20, 22, 30
    H = T + rh * len(rows) + 26
    lo = min(r[2] for r in rows)
    hi = max(r[3] for r in rows)
    lo, hi = math.floor(lo / 10.0) * 10, math.ceil(hi / 10.0) * 10

    def x(v):
        return L + (v - lo) / float(hi - lo) * (W - L - R)
    g = []
    t = lo
    while t <= hi:
        g.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="%s"/>' % (x(t), x(t), T - 6, H - 26, 'zero' if t == 0 else 'grid'))
        g.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (x(t), H - 8, '0' if t == 0 else '%+d%%' % t))
        t += 10
    for i, (txt, est, a, b, cls) in enumerate(rows):
        Y = T + rh * i + 8
        g.append('<text x="%d" y="%.1f" class="ax row">%s</text>' % (8, Y + 4, txt))
        g.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="ci %s" style="opacity:.6"/>' % (x(a), x(b), Y, Y, cls))
        g.append('<circle cx="%.1f" cy="%.1f" r="5" class="pt %s"/>' % (x(est), Y, cls))
    return '<svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>' % (W, H, label, ''.join(g))


def bar_chart(data, open_years, label, W=720, H=260):
    """data: {year: value in USD bn}."""
    L, R, T, B = 52, 20, 16, 34
    ys = sorted(int(k) for k in data)
    hi = math.ceil(max(data.values()))
    bw = (W - L - R) / float(len(ys))

    def yv(v):
        return T + (hi - v) / float(hi) * (H - T - B)
    g = []
    for t in range(0, int(hi) + 1, 2 if hi > 6 else 1):
        g.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="%s"/>' % (L, W - R, yv(t), yv(t), 'zero' if t == 0 else 'grid'))
        g.append('<text x="%d" y="%.1f" class="ax" text-anchor="end">$%dbn</text>' % (L - 6, yv(t) + 4, t))
    for i, y in enumerate(ys):
        v = data[str(y)]
        X = L + i * bw + bw * 0.18
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" class="bar%s"/>'
                 % (X, yv(v), bw * 0.64, yv(0) - yv(v), ' open' if y in open_years else ''))
        g.append('<text x="%.1f" y="%.1f" class="ax val" text-anchor="middle">%.1f</text>' % (X + bw * 0.32, yv(v) - 5, v))
        g.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>'
                 % (X + bw * 0.32, H - B + 18, '%d (Jan&ndash;Jul)' % y if y in open_years else y))
    return '<svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>' % (W, H, label, ''.join(g))


GRID_LABEL = {'transformers': 'Liquid-dielectric transformers', 'goes': 'Grain-oriented electrical steel',
              'cables': 'Insulated cable above 1,000 V', 'switchgear': 'Switchgear above 1,000 V',
              'switchboards': 'Switchboards above 1,000 V', 'inverters': 'Inverters above 7.5 kVA*',
              'meters': 'Electricity meters*'}


def grid_tokens(g):
    hy = str(g['headline_year'])
    C = g['components']
    rows, pairs, sensitivity_rows = [], [], []
    exposure = run_path(os.path.join(os.path.dirname(__file__), 'eu-grid-supply', 'exposure.py'))
    order = sorted(C, key=lambda k: -C[k]['headline']['import_share'])
    for k in order:
        c, r = C[k], C[k]['years'][hy]
        h = c['headline']
        rows.append('<tr%s><td>%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td>'
                    '<td class="n">%s</td><td class="n">%.0f%%</td><td class="n"><b>%.0f%%</b></td><td>%s</td></tr>' % (
                        ' class="hl"' if k == 'inverters' else '', GRID_LABEL[k],
                        '{:,.0f}'.format(r['production_meur']), '{:,.0f}'.format(r['imports_meur']),
                        '{:,.0f}'.format(r['imports_from_china_meur']), '{:,.0f}'.format(r['exports_meur']),
                        100 * h['import_share'], 100 * h['supply_share'], h['supply_band']))
        scenarios = exposure['sensitivity'](r)
        ranges = [' to '.join('%.1f%%' % (100 * value) for value in scenario['range'])
                  for scenario in scenarios.values()]
        sensitivity_rows.append('<tr><th scope="row">%s</th>%s<td>%s</td></tr>' % (
            GRID_LABEL[k], ''.join('<td class="n">%s</td>' % value for value in ranges),
            ', '.join(scenarios['combined_excluding_scope']['exposure_bands'])))
        pairs.append((GRID_LABEL[k], h['import_share'], h['supply_share']))
    inv = C['inverters']['years']
    ss = [v['china_share_of_supply'] for v in inv.values() if v['china_share_of_supply'] is not None]
    si = [v['china_share_of_imports'] for v in inv.values() if v['china_share_of_imports'] is not None]
    f = g['inverters_2026_by_function']
    sol, oth = f['solar_mppt_85044084'], f['other_85044087']
    low = [GRID_LABEL[k].lower().replace('liquid-dielectric ', '') for k in ('transformers', 'cables', 'switchgear', 'switchboards')]
    lows = [C[k]['headline']['supply_share'] for k in ('transformers', 'cables', 'switchgear', 'switchboards')]
    return {
        'GRIDROWS': ''.join(rows), 'GRIDY': hy, 'GRID_SENSITIVITY': ''.join(sensitivity_rows),
        'GRIDFIG': share_pair_chart(pairs, 'China, share of EU imports and of EU supply, by grid component, %s' % hy),
        'GLOLO': '%.0f%%' % (100 * min(lows)), 'GLOHI': '%.0f%%' % (100 * max(lows)),
        'GMET': '%.0f%%' % (100 * C['meters']['headline']['supply_share']),
        'GINVI': '%.0f%%' % (100 * C['inverters']['headline']['import_share']),
        'GINVS': '%.0f%%' % (100 * C['inverters']['headline']['supply_share']),
        'GINVSLO': '%.0f%%' % (100 * min(ss)), 'GINVSHI': '%.0f%%' % (100 * max(ss)),
        'GINVILO': '%.0f%%' % (100 * min(si)), 'GINVIHI': '%.0f%%' % (100 * max(si)),
        'GSOL': '%.0f%%' % (100 * sol['from_china_meur'] / (sol['from_china_meur'] + oth['from_china_meur'])),
        'GSOLCN': '%.0f%%' % (100 * sol['from_china_meur'] / sol['imports_meur']),
        'GOTHCN': '%.0f%%' % (100 * oth['from_china_meur'] / oth['imports_meur']),
        'GSOLALL': '%.0f%%' % (100 * sol['imports_meur'] / (sol['imports_meur'] + oth['imports_meur'])),
        'GINVX': '%.0f%%' % (100 * inv[hy]['exports_meur'] / inv[hy]['production_meur']),
        'GINVR': '%.2f' % C['inverters']['headline']['ratio'],
        'GGOESR': '%.2f' % C['goes']['headline']['ratio'],
    }


def share_pair_chart(rows, label, W=720, rh=30):
    """China's share of EU imports (violet) and of EU apparent supply (teal), one row per component."""
    L, R, T = 300, 30, 30
    H = T + rh * len(rows) + 28

    def x(v):
        return L + v * (W - L - R)
    g = []
    for k in range(0, 101, 20):
        g.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="grid"/>' % (x(k / 100.0), x(k / 100.0), T - 8, H - 22))
        g.append('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%d%%</text>' % (x(k / 100.0), H - 6, k))
    for i, (lab, imp, sup) in enumerate(rows):
        y = T + rh * i + 6
        g.append('<text x="0" y="%.1f" class="ax row">%s</text>' % (y + 4, lab))
        g.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="#c9ccc9" stroke-width="2"/>' % (x(sup), x(imp), y, y))
        g.append('<circle cx="%.1f" cy="%.1f" r="5" fill="#7d5ba6" stroke="#fcfcfb" stroke-width="2"><title>%s: China %.0f%% of EU imports</title></circle>'
                 % (x(imp), y, lab, 100 * imp))
        g.append('<circle cx="%.1f" cy="%.1f" r="6" fill="#009287" stroke="#fcfcfb" stroke-width="2"><title>%s: China %.0f%% of EU supply</title></circle>'
                 % (x(sup), y, lab, 100 * sup))
    leg = ('<circle cx="6" cy="10" r="5" fill="#009287"/><text x="16" y="14" class="ax">share of EU supply</text>'
           '<circle cx="150" cy="10" r="5" fill="#7d5ba6"/><text x="160" y="14" class="ax">share of EU imports</text>')
    return '<svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s%s</svg>' % (W, H, label, leg, ''.join(g))


def main():
    d = json.load(io.open(DOC, encoding='utf-8'))
    x = json.load(io.open(EXPL, encoding='utf-8'))
    eud = json.load(io.open(EU, encoding='utf-8'))
    usd = json.load(io.open(US, encoding='utf-8'))
    ctd = json.load(io.open(CT, encoding='utf-8'))
    ord_ = json.load(io.open(OR, encoding='utf-8'))
    sup = json.load(io.open(SUP, encoding='utf-8'))
    grid = json.load(io.open(GRID, encoding='utf-8'))
    _collect(d)
    _collect(x)
    _collect(eud)
    _collect(usd)
    D, C = d['designs'], d['checks']
    B, Cn, Cg = D['B_transformers'], D['C_net_of_materials'], D['C_goes_only']
    bp2, pp2, vp2 = coef(B['price'], 'TxP2')
    bv2, pv2, _ = coef(B['volume'], 'TxP2')
    cont_p, cont_pp, _ = coef(C['contaminated_controls']['price'], 'TxP2')
    cont_v, cont_vp, _ = coef(C['contaminated_controls']['volume'], 'TxP2')
    ele_p, ele_pp, _ = coef(x['luv'], 'TxP2')
    ele_v, ele_vp, _ = coef(x['lq'], 'TxP2')
    ev_p, ev_v = C['event_study']['B_price'], C['event_study']['B_volume']
    gc = C['suppliers_goes_combined']
    bls = C['bls_validation']
    per_line = {k: coef(D['B_' + k]['price'], 'TxP2') for k in ('850421', '850422', '850423')}
    cn1, _, _ = coef(Cn['price'], 'TxP1')
    cg2, _, _ = coef(Cg['price'], 'TxP2')
    cg1, _, _ = coef(Cg['price'], 'TxP1')
    chip = d['chip_equipment_described_only']['848620']
    us, eu, rest = C['importer_USA'], C['importer_EU27'], C['importer_rest']

    def trow(label, e, n='TxP2'):
        b, p, v = coef(e, n)
        ci = v.get('ci95_wild_line')
        return ('<tr><td>%s</td><td class="n">%s <span class="mut">(%s)</span></td><td class="n">%s</td>'
                '<td class="n mut">%s</td></tr>' % (label, num(b, '%+.3f'), pct(b), fp(p),
                                                    ('%s to %s' % (num(ci[0]), num(ci[1]))) if ci else 'exporter-clustered'))

    core_rows = ''.join([
        trow('Transformers vs the filed comparison machinery &mdash; unit value', B['price']),
        trow('Transformers vs the filed comparison machinery &mdash; tonnes', B['volume']),
        trow('Transformers vs construction machinery only (welding machines removed) &mdash; unit value <span class="tag">exploratory</span>',
             x['transformers_vs_construction_only_luv']),
        trow('Transformers vs construction machinery only &mdash; tonnes <span class="tag">exploratory</span>',
             x['transformers_vs_construction_only_lq']),
        trow('Motors, pumps, compressors vs the filed comparison machinery &mdash; unit value <span class="tag">exploratory</span>', x['luv']),
        trow('Motors, pumps, compressors vs the filed comparison machinery &mdash; tonnes <span class="tag">exploratory</span>', x['lq']),
        trow('Transformers vs motors, pumps, compressors &mdash; unit value', C['contaminated_controls']['price']),
        trow('Transformers vs motors, pumps, compressors &mdash; tonnes', C['contaminated_controls']['volume']),
    ])
    mat_rows = ''.join([
        trow('Unit value, no netting (as above)', B['price']),
        trow('Net of electrical steel only (an input most of the comparison goods do not use)', Cg['price']),
        trow('Net of electrical steel and copper, 25% each (as filed)', Cn['price']),
    ])

    def imp_row(name, e):
        cells = []
        for k in ('B_price', 'B_volume'):
            b, p, v = coef(e[k], 'TxP2')
            ci = v['ci95_wild_line']
            cells.append('<td class="n">%s</td><td class="n mut">%s to %s</td>'
                         % (pct(b), pct_raw(ci[0]), pct_raw(ci[1])))
        return '<tr><td>%s</td>%s</tr>' % (name, ''.join(cells))
    imp_rows = imp_row('United States', us) + imp_row('European Union (27)', eu) + imp_row('Rest of the world', rest)

    goes_rows = ''.join(
        '<tr><td>%s</td><td class="n">$%.1fbn</td><td class="n">%d</td><td class="n">%s</td><td class="n">%s</td>'
        '<td class="n">%s</td><td class="n">%s</td></tr>'
        % (y, gc[y]['value_musd'] / 1000.0, gc[y]['exporters_above_1pct'], sh(gc[y]['china_share']),
           sh(gc[y]['japan_share']), sh(gc[y]['russia_share']), sh(gc[y]['top3_share']))
        for y in ('2019', '2022', '2024'))

    ET, EC = eud['tests'], eud['checks']
    EP = ['TxP1', 'TxP2', 'TxP3', 'TxP4']

    def eurow(label, e):
        cells = []
        for n in EP:
            b, p, v = coef(e, n)
            cells.append('<td class="n">%s <span class="mut">p&nbsp;%s</span></td>' % (pct(b), fp(p)))
        return '<tr><td>%s</td>%s</tr>' % (label, ''.join(cells))
    eu_rows = ''.join([
        eurow('vs motors, pumps, compressors &mdash; value per tonne', ET['c_vs_motors_pumps_compressors']['price']),
        eurow('vs motors, pumps, compressors &mdash; tonnes', ET['c_vs_motors_pumps_compressors']['volume']),
        eurow('vs the filed comparison machinery &mdash; value per tonne', ET['a_vs_filed_machinery']['price']),
        eurow('vs the filed comparison machinery &mdash; tonnes', ET['a_vs_filed_machinery']['volume']),
    ])
    eg = EC['goes_eu_import_shares']
    eu_goes = ''.join('<tr><td>%s</td><td class="n">&euro;%.0fm</td><td class="n">%s</td><td class="n">%s</td>'
                      '<td class="n">%s</td><td class="n">%s</td></tr>'
                      % (y + (' (Jan&ndash;Jul)' if y == '2026' else ''), v['value_meur'], sh(v['china_share']),
                         sh(v['japan_share']), sh(v['russia_share']), sh(v['top3_share'])) for y, v in eg.items())
    evc = EC['event_study']['c_price']
    own = EC['own_kg_per_item_rel_2019']
    ecp = ET['c_vs_motors_pumps_compressors']['price']['coefs']
    eu_years = ', '.join('%s %s (p&nbsp;%s)' % (y, pct(evc[y]['beta']), fp(evc[y]['p_wild_line']))
                         for y in ('2023', '2024', '2025', '2026'))

    UT, UC = usd['tests'], usd['checks']
    us_rows = ''.join(eurow(lab, UT[k]) for lab, k in (
        ('vs motors, pumps, compressors &mdash; value per unit', 'c_vs_motors_pumps_compressors_per_unit'),
        ('vs the filed comparison machinery &mdash; value per unit', 'a_vs_filed_machinery_per_unit')))
    ug = UC['goes_us_imports']
    us_goes = ''.join('<tr><td>%s</td><td class="n">$%.0fm</td><td class="n">%s</td><td>%s</td></tr>'
                      % (y + (' (Jan&ndash;Jul)' if y == '2026' else ''), v['value_musd'],
                         '%.1f%%' % (100 * v['china_value_share']),
                         ', '.join('%s %s' % (c.title().replace('Korea, South', 'South Korea'), sh(x)) for c, x in v['top3_value']))
                      for y, v in ug.items())
    uo = UC['own_value_per_unit_rel_2019']
    ucmax = max(v['china_value_share'] for y, v in ug.items() if int(y) >= 2021)
    ucm = UT['c_vs_motors_pumps_compressors_per_unit']['coefs']
    uh10 = UT['c_per_unit_hs10_lines']['coefs']['TxP3']
    uto = UC['transformer_import_origins']
    us_tor = ''.join('<tr><td>%s</td><td class="n">$%.1fbn</td><td>%s</td><td class="n">%s</td></tr>'
                     % (y + (' (Jan&ndash;Jul)' if y == '2026' else ''), v['value_musd'] / 1000.0,
                        ', '.join('%s %s' % (c.title().replace('Korea, South', 'South Korea'), sh(x)) for c, x in v['top3']),
                        '%.1f%%' % (100 * v['china_share'])) for y, v in uto.items())

    # --- figures: every point read from the same result files as the tables ---
    def frow(text, e, cls):
        b, p, v = coef(e, 'TxP2')
        ci = v['ci95_wild_line']
        return (text, 100 * (math.exp(b) - 1), 100 * (math.exp(ci[0]) - 1), 100 * (math.exp(ci[1]) - 1), cls)
    forest_svg = forest([
        frow('Transformers vs heavy machinery, unit value', B['price'], 'p'),
        frow('Transformers vs heavy machinery, tonnes', B['volume'], 'v'),
        frow('Motors, pumps, compressors vs heavy machinery, unit value', x['luv'], 'p'),
        frow('Motors, pumps, compressors vs heavy machinery, tonnes', x['lq'], 'v'),
        frow('Transformers vs motors, pumps, compressors, unit value', C['contaminated_controls']['price'], 'p'),
        frow('Transformers vs motors, pumps, compressors, tonnes', C['contaminated_controls']['volume'], 'v'),
    ], 'Gaps in 2023-24 relative to 2012-2020 with 95% intervals, for transformers and for motors, pumps '
       'and compressors against heavy machinery, and for transformers against motors, pumps and compressors')
    pctf = lambda t: '%d%%' % round(100 * t)
    goes_svg = line_chart([
        ('EU imports', 'p', {y: v['china_share'] for y, v in eg.items()}, {2026}),
        ('world exports', 'v', {y: gc[y]['china_share'] for y in ('2019', '2022', '2024')}, set()),
        ('US direct imports', 'u', {y: v['china_value_share'] for y, v in ug.items()}, {2026}),
    ], 2019, 2026, 0.0, 0.6, 0.1, pctf,
        "China's share of the value of grain-oriented electrical steel in EU imports from outside the EU, "
        'world exports and direct US imports, 2019 to 2026')
    eu_ev_svg = line_chart([
        ('value per tonne', 'p', {y: (v['beta'], v['ci95'][0], v['ci95'][1]) for y, v in evc.items()}, {2026}),
    ], int(min(evc)), int(max(evc)), math.floor(min(v['ci95'][0] for v in evc.values()) * 10) / 10,
        math.ceil(max(v['ci95'][1] for v in evc.values()) * 10) / 10, 0.1,
        lambda t: '0' if abs(t) < 1e-9 else '%+.1f' % t,
        'EU trade outside the EU: transformer value per tonne relative to motors, pumps and compressors, by '
        'year, relative to 2019, with 95% intervals', shade=(2020.5, int(max(evc)) + 0.3))
    us_bar_svg = bar_chart({y: v['value_musd'] / 1000.0 for y, v in uto.items()}, {2026},
                           'US imports of liquid-dielectric transformers by year, in billions of US dollars')

    ct1, ct2 = ctd['goes']['2025_vs_2024'], ctd['goes']['h1_2026_vs_h1_2025']
    CG = ctd['groups_2025_vs_2024']
    ct_rows = ''.join('<tr><td>%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td></tr>'
                      % (lab, pct_raw(math.log1p(CG[k]['value_change_pct'] / 100.0)),
                         pct_raw(math.log1p(CG[k]['value_per_kg_change_pct'] / 100.0)),
                         sh(CG[k]['coverage_of_2024_world_imports']))
                      for lab, k in (('Transformers 8504.21&ndash;.23', 'transformers'),
                                     ('The filed comparison machinery', 'heavy_machinery'),
                                     ('Motors, pumps, compressors', 'motors_pumps_compressors')))

    eo = ord_['eu_transformer_origins']
    eo_rows = ''.join('<tr><td>%s</td><td class="n">&euro;%s</td><td>%s</td><td class="n">%s</td></tr>'
                      % (y + (' (Jan&ndash;Jul)' if y == '2026' else ''),
                         ('%.1fbn' % (v['value_m'] / 1000.0)) if v['value_m'] >= 1000 else ('%.0fm' % v['value_m']),
                         ', '.join('%s %s' % (w, sh(x)) for w, x in v['top3']), sh(v['china_share']))
                      for y, v in eo.items())
    china_fig = line_chart([
        ('transformers', 'p', {y: v['china_share'] for y, v in eo.items()}, {2026}),
        ('their steel', 'v', {y: v['china_share'] for y, v in eg.items()}, {2026}),
    ], 2019, 2026, 0.0, 0.6, 0.1, lambda t: '%d%%' % round(100 * t),
        "China's share of the value of EU imports of transformers and of grain-oriented electrical "
        'steel from outside the EU, 2019 to 2026')
    er = ord_['eu_transformers_rolling12_meur']
    ur = ord_['us_transformers_rolling12_musd']
    er_k, ur_k = sorted(er), sorted(ur)

    SG = sup['groups']

    def sh1(x):                                   # a share under 10% keeps a decimal: 0.5% is not 1%
        return ('%.1f%%' % (100 * x)) if x is not None and 100 * x < 10 else sh(x)

    def sup_rows(g):
        out = []
        for y, r in g['years'].items():
            out.append('<tr><td>%s</td><td class="n">%s</td><td class="n">%s</td><td class="n">%s</td>'
                       '<td class="n">%s</td><td class="n">%s</td></tr>'
                       % (y,
                          ('&euro;%.1fbn' % (r['production_meur'] / 1000.0)) if r['production_meur'] is not None
                          else 'not published',
                          '&euro;%.1fbn' % (r['imports_meur'] / 1000.0),
                          ('&euro;%.1fbn' % (r['apparent_supply_meur'] / 1000.0))
                          if r.get('apparent_supply_meur') is not None else '&ndash;',
                          sh(r['china_share_of_imports']) if r['china_share_of_imports'] else '&ndash;',
                          ('<b>%s</b>' % sh1(r['china_share_of_supply'])) if r.get('china_share_of_supply') else '&ndash;'))
        return ''.join(out)
    st, sgo = SG['transformers'], SG['goes']
    sty, sgy = str(st['reading_year']), str(sgo['reading_year'])

    refs = ''.join('<li id="ref-%s">%s <a href="%s">%s</a></li>'
                   % (k, t, u, u.replace('https://', '').replace('http://', '').split('/')[0]) for k, t, u in REFS)

    subs = {
        'NFY': format(d['sample']['flow_years'], ','),
        'BP2': pct(bp2), 'BV2': pct(bv2),
        'ELP': pct(ele_p), 'ELV': pct(ele_v), 'ELPp': fp(ele_pp), 'ELVp': fp(ele_vp),
        'COPHI': pct_raw(C['contaminated_controls']['price']['coefs']['TxP2']['ci95_wild_line'][1]),
        'COVHI': pct_raw(C['contaminated_controls']['volume']['coefs']['TxP2']['ci95_wild_line'][1]),
        'COP': pct(cont_p), 'COPp': fp(cont_pp), 'COV': pct(cont_v), 'COVp': fp(cont_vp),
        'EV22': num(ev_p['2022']['beta']), 'EV23': num(ev_p['2023']['beta']), 'EV24': num(ev_p['2024']['beta']),
        'EV12': num(ev_p['2012']['beta']), 'EVV23': num(ev_v['2023']['beta']), 'EVV24': num(ev_v['2024']['beta']),
        'EVV17': num(ev_v['2017']['beta']), 'EVV18': num(ev_v['2018']['beta']),
        'CO2P': pct(x['transformers_vs_construction_only_luv']['TxP2']['beta']),
        'CO2V': pct(x['transformers_vs_construction_only_lq']['TxP2']['beta']),
        'LOWUV': pct(C['freight_heavy_low_uv']['coefs']['TxP2']['beta']),
        'LOWUVp': fp(C['freight_heavy_low_uv']['coefs']['TxP2']['p_wild_line']),
        'HIUV': pct(C['freight_light_high_uv']['coefs']['TxP2']['beta']),
        'HIUVp': fp(C['freight_light_high_uv']['coefs']['TxP2']['p_wild_line']),
        'RESULTS': 'https://github.com/materials-atlas/critical-materials-atlas/blob/main/out/buildout_study.json',
        'USVL': pct_raw(C['importer_USA']['B_volume']['coefs']['TxP2']['ci95_wild_line'][0]),
        'USVH': pct_raw(C['importer_USA']['B_volume']['coefs']['TxP2']['ci95_wild_line'][1]),
        'EVV24L': num(ev_v['2024']['ci95'][0]), 'EVV24H': num(ev_v['2024']['ci95'][1]),
        'EV24L': num(ev_p['2024']['ci95'][0]), 'EV24H': num(ev_p['2024']['ci95'][1]),
        'CHART': event_chart(ev_p, ev_v),
        'COREROWS': core_rows, 'MATROWS': mat_rows, 'IMPROWS': imp_rows, 'GOESROWS': goes_rows,
        'G19C': sh(gc['2019']['china_share']), 'G24C': sh(gc['2024']['china_share']),
        'G19R': sh(gc['2019']['russia_share']), 'G24R': sh(gc['2024']['russia_share']),
        'G19T': sh(gc['2019']['top3_share']), 'G24T': sh(gc['2024']['top3_share']),
        'G19N': str(gc['2019']['exporters_above_1pct']), 'G24N': str(gc['2024']['exporters_above_1pct']),
        'G19J': sh(gc['2019']['japan_share']), 'G24J': sh(gc['2024']['japan_share']),
        'CG1': pct(cg1), 'CG2': pct(cg2), 'CN1': pct(cn1),
        'PL21': '%s, %s and %s' % tuple(pct(per_line[k][0]) for k in ('850421', '850422', '850423')),
        'PLP': '%s, %s and %s' % tuple(fp(per_line[k][1]) for k in ('850421', '850422', '850423')),
        'MDE': '%.2f' % vp2['mde_80'], 'NLINES': str(vp2['lines_in_bootstrap']),
        'BLSC': '%.2f' % bls['corr_annual_changes'],
        'BLS19': '%.0f' % bls['ppi']['2019'], 'BLS22': '%.0f' % bls['ppi']['2022'], 'BLS24': '%.0f' % bls['ppi']['2024'],
        'GPL': num(C['placebo_2015_16_A_goes']['coefs']['TxP1']['beta']),
        'GPLp': fp(C['placebo_2015_16_A_goes']['coefs']['TxP1']['p_wild_line']),
        'CHIP17': '%.0f' % (chip['2017']['value_musd'] / 1000.0), 'CHIP24': '%.0f' % (chip['2024']['value_musd'] / 1000.0),
        'CHIPTOP': ', '.join('%s (%s)' % (NAMES.get(i, i), sh(s)) for i, s in chip['2024']['top3']),
        'CHN21V': pct(coef(C['exporter_China']['B_volume'], 'TxP1')[0]),
        'CHN21Vp': fp(coef(C['exporter_China']['B_volume'], 'TxP1')[1]),
        'CHN23V': pct(coef(C['exporter_China']['B_volume'], 'TxP2')[0]),
        'CHN23Vp': fp(coef(C['exporter_China']['B_volume'], 'TxP2')[1]),
        'COMDE': '%.2f' % C['contaminated_controls']['price']['coefs']['TxP2']['mde_80'],
        'MDEPCT': pct_raw(vp2['mde_80']),
        'USROWS': us_rows, 'USGOES': us_goes, 'USNFY': format(usd['sample_flow_years'], ','),
        'USCMAX': '%.1f%%' % (100 * ucmax),
        'USOWNT25': pct_raw(uo['transformers']['2025']),
        'USGT20': '%.0f' % (ug['2020']['tonnes'] / 1000.0),
        'USMDELO': '%.2f' % ucm['TxP2']['mde_80'], 'USMDEHI': '%.2f' % ucm['TxP4']['mde_80'],
        'USH10': pct(uh10['beta']), 'USH10p': fp(uh10['p_wild_line']), 'USTOR': us_tor,
        'UST19': '%.1f' % (uto['2019']['value_musd'] / 1000.0), 'UST25': '%.1f' % (uto['2025']['value_musd'] / 1000.0),
        'USOWNM24': pct_raw(uo['motors_pumps_compressors']['2024']),
        'USOWNM25': pct_raw(uo['motors_pumps_compressors']['2025']),
        'EUROWS': eu_rows, 'EUGOES': eu_goes, 'EUYEARS': eu_years,
        'EUMONTHS': str(eud['months_on_disk']), 'EUNFY': format(eud['sample_flow_years'], ','),
        'EUC19': sh(eg['2019']['china_share']), 'EUC25': sh(eg['2025']['china_share']),
        'EUC26': sh(eg['2026']['china_share']),
        'EUR19': sh(eg['2019']['russia_share']),
        'EUT19': sh(eg['2019']['top3_share']), 'EUT25': sh(eg['2025']['top3_share']),
        'EUMDE': '%.2f&ndash;%.2f' % (min(ecp[n]['mde_80'] for n in ('TxP2', 'TxP3', 'TxP4')),
                                     max(ecp[n]['mde_80'] for n in ('TxP2', 'TxP3', 'TxP4'))),
        'EUOWNT': pct_raw(own['transformers']['2025']), 'EUOWNT26': pct_raw(own['transformers']['2026']),
        'EUOWNM': pct_raw(own['motors_pumps_compressors']['2025']),
        'EUN8T': str(len(ET['c_price_cn8_lines']['lines_treated'])),
        'EUN8C': str(len(ET['c_price_cn8_lines']['lines_control'])),
        'EUCOVLO': '%d%%' % r0(100 * min(v['with_item_counts'] / v['flow_years'] for v in EC['per_item_coverage'].values())),
        'EUCOVHI': '%d%%' % r0(100 * max(v['with_item_counts'] / v['flow_years'] for v in EC['per_item_coverage'].values())),
        'REFS': refs, 'REPO': REPO,
        'CTROWS': ct_rows, 'CTN': str(ct1['importers']), 'CTCOV': sh(ct1['coverage_of_2024_world_imports']),
        'CTTCOV': sh(CG['transformers']['coverage_of_2024_world_imports']),
        'CTC24': sh(ct1['suppliers_a']['china']), 'CTC25': sh(ct1['suppliers_b']['china']),
        'CTT24': sh(ct1['suppliers_a']['top3_share']), 'CTT25': sh(ct1['suppliers_b']['top3_share']),
        'CTJ25': sh(ct1['suppliers_b']['japan']), 'CTR25': '%.1f%%' % (100 * ct1['suppliers_b']['russia']),
        'CTHN': str(ct2['importers']), 'CTHCOV': sh(ct2['coverage_of_2024_world_imports']),
        'CTH25': sh(ct2['suppliers_a']['china']), 'CTH26': sh(ct2['suppliers_b']['china']),
        'CTLAST': '%s-%s' % (ctd['last_month'][:4], ctd['last_month'][4:]),
        'SRC_CT': src(['comtrade'], ['comtrade']),
        'EOROWS': eo_rows, 'CHINAFIG': china_fig,
        'EOV19': '%.0f' % eo['2019']['value_m'], 'EOV25': '%.1f' % (eo['2025']['value_m'] / 1000.0),
        'EOC19': sh(eo['2019']['china_share']), 'EOC25': sh(eo['2025']['china_share']),
        'EOT25': sh(dict(eo['2025']['top3']).get('T\u00fcrkiye', 0.0)),
        'EUROLL': '%.1f' % (er[er_k[-1]] / 1000.0), 'EUROLLM': er_k[-1],
        'USROLL': '%.1f' % (ur[ur_k[-1]] / 1000.0), 'USROLLM': ur_k[-1],
        'EUROLL19': '%.1f' % (er['201912'] / 1000.0), 'USROLL19': '%.1f' % (ur['201912'] / 1000.0),
        'SRC_OR': src(['comext', 'census'], ['origins']),
        'SUPT': sup_rows(st), 'SUPG': sup_rows(sgo), 'SUPY': sty,
        'STIMP': sh(st['years'][sty]['china_share_of_imports']), 'STSUP': sh1(st['years'][sty]['china_share_of_supply']),
        'SGIMP': sh(sgo['years'][sgy]['china_share_of_imports']), 'SGSUP': sh1(sgo['years'][sgy]['china_share_of_supply']),
        'SG19': sh1(sgo['years']['2019']['china_share_of_supply']),
        'ST19': sh1(st['years']['2019']['china_share_of_supply']),
        'STPROD': '%.1f' % (st['years'][sty]['production_meur'] / 1000.0),
        'SRC_SUP': src(['prodcom', 'comext'], ['supply']),
        'SRC_GRID': src(['prodcom', 'comext'], ['grid']),
        'GRID_FILING': GRID_FILING,
        **grid_tokens(grid),
        'FOREST': forest_svg, 'GOESCHART': goes_svg, 'EUCHART': eu_ev_svg, 'USBARS': us_bar_svg,
        'SRC_FIG1': src(['baci'], ['study']),
        'SRC_CORE': src(['baci'], ['study', 'expl']),
        'SRC_MAT': src(['baci', 'pink'], ['study']),
        'SRC_GOES': src(['baci'], ['study']),
        'SRC_GOES3': src(['baci', 'comext', 'census'], ['study', 'eu', 'us'],
                         'World exports are available for three years only; 2026 is January to July (open points).'),
        'SRC_IMP': src(['baci'], ['study']),
        'SRC_EU': src(['comext'], ['eu']),
        'SRC_US': src(['census'], ['us']),
        'SRC_BLS': src(['bls', 'baci'], ['study']),
    }
    for k in REFNUM:
        subs['C_' + k] = cite(k)
    html = TEMPLATE
    for k, v in subs.items():
        html = html.replace('@@%s@@' % k, v)
    assert '@@' not in html, [l for l in html.split('\n') if '@@' in l][:3]
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(add_contact(html))
    print('wrote', OUT)


NAV = ('<header class="topbar"><div class="wrap">'
       '<a class="wordmark" href="./"><span class="mark"></span>Critical Materials Atlas</a>'
       '<nav class="topnav"><a href="explorer">Explore</a>'
       '<a href="globe">Globe</a><a href="value-chains">Value chains</a><a href="reports">Papers</a><a href="analysis">Data &amp; tools</a>'
       '<a href="method">Method</a><a href="data">Download data</a></nav></div></header>')
FOOT = ('<footer class="siteftr"><div class="wrap">'
        '<div><h4>Critical Materials Atlas</h4>Public-data value-chain research. Not affiliated '
        'with, nor representing, any institution.</div>'
        '<div><h4>Navigate</h4><a href="explorer">Explore</a><br><a href="value-chains">Value '
        'chains</a><br><a href="reports">Papers</a><br><a href="analysis">Data &amp; tools</a><br>'
        '<a href="method">Method</a></div>'
        '<div><h4>Sources</h4>CEPII BACI &middot; BLS &middot; World Bank</div>'
        '<div class="fineprint">Independent public-data research.</div></div></footer>')

TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">@@PAGE_HEAD@@
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Grid transformers rose with all electrical equipment, and their steel moved to China &mdash; Critical Materials Atlas</title>
<meta name="description" content="A research note from a pre-registered study, world trade to 2024 and EU and US customs records to July 2026: transformer trade rose as part of a wider electrical-equipment boom, and the grain-oriented electrical steel inside transformers concentrated in China.">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css">
<style>
.paper{max-width:46rem}
.paper p,.paper li{line-height:1.62}
.paper h2{margin-top:2.2rem}
.paper h3{margin-top:1.4rem;font-size:1.05rem}
.abstract{background:#f4f7f6;border-left:3px solid #0e7c74;padding:1rem 1.2rem;margin:1.2rem 0}
.meta{color:#5a6468;font-size:.9rem}
.cite{font-size:.72rem}.cite a{text-decoration:none}
.tag{font-size:.72rem;background:#eef2f1;color:#15323a;padding:.05rem .35rem;border-radius:3px;white-space:nowrap}
.tbl{overflow-x:auto;margin:.8rem 0}
.tbl table{border-collapse:collapse;width:100%;font-size:.86rem;min-width:36rem}
.tbl th,.tbl td{padding:.36rem .5rem;border-bottom:1px solid #e3e6e5;text-align:left;vertical-align:top}
.tbl td.n,.tbl th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.mut{color:#6b7478}
.fig{margin:1.2rem 0}.fig svg{width:100%;height:auto;display:block}
.fig figcaption{font-size:.86rem;color:#5a6468;margin-top:.4rem}
.fig .grid{stroke:#e3e6e5;stroke-width:1}.fig .zero{stroke:#8b9396;stroke-width:1}
.fig .post{fill:#0e7c74;opacity:.06}
.fig .ax{font:11px Inter,system-ui,sans-serif;fill:#5a6468}
.fig .ln{fill:none;stroke-width:2}.fig .ln.p{stroke:#0e7c74}.fig .ln.v{stroke:#15323a}
.fig .ci{stroke-width:1.5;opacity:.35}.fig .ci.p{stroke:#0e7c74}.fig .ci.v{stroke:#15323a}
.fig .pt{stroke:#fff;stroke-width:2}.fig .pt.p{fill:#0e7c74}.fig .pt.v{fill:#15323a}
.fig .lab{font:600 12px Inter,system-ui,sans-serif}.fig .lab.p{fill:#0e7c74}.fig .lab.v{fill:#15323a}
.box{background:#f7f7f5;border-left:3px solid #15323a;padding:.8rem 1.1rem;margin:1rem 0;font-size:.93rem}
.refs li{margin:.3rem 0;font-size:.88rem}
tr.hl td{background:#f1f6f5}
.src{font-size:.78rem;color:#6b7478;margin:-.2rem 0 1.1rem;line-height:1.5}
.src code{font-size:.74rem}
.fig .ln.u{stroke:#8b857b}.fig .pt.u{fill:#8b857b}.fig .lab.u{fill:#6b675f}.fig .ci.u{stroke:#8b857b}
.fig .pt.open{fill:#fff;stroke-width:2}.fig .pt.p.open{stroke:#0e7c74}.fig .pt.u.open{stroke:#8b857b}
.fig .bar{fill:#15323a}.fig .bar.open{fill:#15323a;opacity:.45}
.fig .val{font-weight:600;fill:#15323a}.fig .row{font-size:12px;fill:#15323a}
</style></head><body>
@@SKIPLINK@@
@@NAV@@
<main id="main">
<section class="hero"><div class="wrap">
  <div class="eyebrow">Research note &middot; from a pre-registered study &middot; 18 September 2026</div>
  <h1>Grid transformers rose with all electrical equipment, and their steel moved to China</h1><!-- awp:start --><p class="awp" style="font-size:.8rem;letter-spacing:.01em;margin:.35rem 0 .45rem;opacity:.85">Atlas Working Paper 25 · 18 Sep 2026 · working paper</p><!-- awp:end -->
  <p class="meta">Trade in transformers and grain-oriented electrical steel: world 2012&ndash;2024, EU and US to July 2026.</p>
  <p class="meta">Critical Materials Atlas. Filing, code, data, deviations and review record:
  <a href="@@REPO@@">buildout-study</a>.</p>
</div></section>

<section class="wrap paper">
<div class="abstract"><b>Abstract.</b> Official sources record transformer lead times rising from under
a year before 2020 to about three years by 2024. We read
the customs record as far as it goes &mdash; world trade from CEPII BACI, 2012&ndash;2024 (its newest
release; 2025 is not yet published), and the EU's and the United States' own monthly customs records to
July 2026 &mdash; in a study filed before any estimate. Two findings.
<b>First, transformers rose as part of a wider electrical-equipment boom, not on their own.</b> In world
trade (@@NFY@@ exporter&ndash;importer&ndash;product flow-years), transformer unit values in 2023&ndash;24
stood @@BP2@@ and tonnes @@BV2@@ above their 2012&ndash;2020 average, relative to a filed set of heavy
machinery (lifts, cranes, crushers, concrete mixers and welding machines). But electric motors, pumps and
compressors, which the same electrification buys, rose too, and against them the transformer excess is
@@COP@@ in unit value and @@COV@@ in tonnes, with 95% intervals running from about zero to @@COPHI@@ and @@COVHI@@.
The data allow a rise specific to transformers of up to about a fifth, and allow none. The
EU's records to July 2026 say the same through 2025 and January&ndash;July 2026, with no sign that
transformers shifted to heavier units. So the trade record does not show a transformer-specific shock, and it
cannot single out data centres; it shows electrification pulling on electrical machinery as a whole.
<b>Second, the steel inside transformers concentrated in China.</b> China's share of the value of the
EU's imports of grain-oriented electrical steel from outside the EU rose from @@EUC19@@ in 2019 to
@@EUC25@@ in 2025 (@@EUC26@@ in January&ndash;July 2026), while Russia's went from @@EUR19@@ to none;
China's share of world exports rose from @@G19C@@ to @@G24C@@, and the three largest exporters' from
@@G19T@@ to @@G24T@@, between 2019 and 2024. Importers' own monthly reports carry it one year further:
on a panel of @@CTN@@ importers holding @@CTCOV@@ of 2024 world imports, China's share rose from @@CTC24@@ in
2024 to @@CTC25@@ in 2025. <b>These are shares of imports, and imports are not supply:</b> counting EU
production, China supplied @@SGSUP@@ of the EU's electrical steel and @@STSUP@@ of its transformers in
@@SUPY@@, against @@SG19@@ and @@ST19@@ in 2019 (section 4.6b). Across seven grid components the only
line where China is most of EU supply is inverters above 7.5 kVA, a broad class that takes in solar,
storage and industrial equipment as well as grid converters (section 4.6c). Direct US imports of the steel come mostly from Japan and South Korea, with China at about 1%
since 2021, though most of the steel the US uses arrives inside imported transformers, whose steel is
not observed.
<b>What is not settled:</b> how much of the transformer rise is the cost of steel and copper, and whether
unit values track prices (they follow the US transformer producer price index only moderately). The
filed pre-trend rule failed, so none of the gaps is read as a causal effect, and the US records allow
only a noisy check that cannot detect a gap of the EU's size.</div>

<h2>1. What we set out to test, and why this is a note</h2>
<p>Before the pandemic a large power transformer could be ordered with a lead time of under a year; by
2024 "36-month lead times" were "commonly quoted", with a maximum of 60 months@@C_DOE2024@@. Average lead
times for large power transformers almost doubled from 2021&ndash;22 to 2023&ndash;24, and power-transformer
prices rose by around 75% in real terms since 2019, according to the International Energy Agency's industry
survey@@C_IEA2025@@. The US producer price index for power and distribution transformers averaged @@BLS19@@
in 2019, @@BLS22@@ in 2022 and @@BLS24@@ in 2024@@C_BLS@@.</p>
<p>Those are national figures and surveys. We asked what world trade shows, and whether the rise in its
value came through prices or through volumes. In demand-and-supply terms, prices and quantities moving
together indicate demand shifting along a supply curve@@C_Shapiro2022@@; we hoped to measure how steep that
curve was for traded grid equipment. The design was filed before any estimate, after two independent
language models reviewed a draft as referees and a research agent assembled the literature under a rule
that every source be opened before use.</p>
<p>Two things turned the test into a description. <b>The filed pre-trend rule failed</b>: transformer
unit values were drifting relative to the controls long before 2021, so the before-and-after comparisons
cannot be read as effects. And the referees' objection that <b>the pattern may be a boom in electrical
equipment generally</b> turned out to be right: against motors, pumps and compressors, the transformer
gap is no longer clearly different from zero. That second point is itself the first finding: the rise
belongs to electrical equipment broadly. What follows reports what the trade record shows, labels what
could not be separated, and says what would settle it.</p>

<h2>2. Background</h2>
<p>A utility's lead times for large transformers went from 12&ndash;18 months to 18&ndash;36
months@@C_GAO2023@@. With materials in hand, manufacturing takes 12 to 16 weeks, but lead times for the
inputs lengthened too@@C_DOE2022@@. Manufacturers reported record order backlogs in 2024@@C_IEA2025@@.</p>
<p>Grain-oriented electrical steel (GOES) and the copper conductor "each account for roughly 25 percent
of final LPT production costs"@@C_DOE2024@@, and labour on average 36 percent of manufacturing
cost@@C_DOE2024@@. GOES prices rose 70% in 2022 compared with 2020@@C_IEA2023@@ and "doubled between 2021
and mid-2023"@@C_IEA2025@@. Russia accounted for almost 10% of global GOES production capacity in 2020
and its exports were sanctioned@@C_IEA2023@@. The United States has one GOES producer, which can meet
12&ndash;20% of domestic demand@@C_DOE2024@@.</p>
<p>Against a pure equipment story: US large-transformer plants raised capacity utilisation from 40% to
78% between 2011 and 2023, as reported by a national laboratory citing the US International Trade
Commission@@C_NLR2026@@; and "the primary cause of delays in transmission projects remains permitting,
particularly in advanced economies"@@C_IEA2025@@.</p>

<h2>3. Data and method</h2>
<p><b>Coverage.</b> The world record is CEPII BACI, which ends in 2024: its newest release (V202601)
has no 2025, and the atlas watches for the next one. Section 4.8 carries the world picture one year
further with importers' own monthly reports to UN Comtrade, descriptively. The EU record (Eurostat Comext, section 4.6) and
the US record (US Census Bureau, section 4.7) are monthly and run to July 2026. Sections 4.1 to 4.5 are
the world record and the filed test; the two later sections extend it with the same design.</p>
<p>Trade flows are CEPII BACI@@C_GZ2010@@ in the HS 2002 nomenclature for every year, so no code changes
under the series. A flow is one exporter&ndash;importer pair in one six-digit line; a flow-year enters at
USD 100,000 or more with a positive tonnage, and unit values more than ten times above or below the
line's median that year are dropped. The transformer lines are liquid-dielectric transformers 8504.21
(up to 650 kVA), 8504.22 (over 650 up to 10,000 kVA) and 8504.23 (over 10,000 kVA). The filed comparison
goods are lifts, cranes, crushers, concrete mixers and electric welding machines. Welding machines are
themselves electrical equipment, so a construction-only version without them is reported beside the
filed one. Electric motors (8501.52/53), pumps (8413.70) and compressors (8414.80) were filed as a check
on shared electrification demand.</p>
<p>Each estimate compares a flow with itself over time (flow and year effects), which removes some of
the product-mix change that makes aggregate unit values unreliable@@C_Schott2004@@@@C_Silver2007@@ but
not mix within a flow. The gaps below are averages over 2023&ndash;24 against 2012&ndash;2020. Because the
shock is to product markets, inference is a wild bootstrap clustered by customs line; with
@@NLINES@@ lines, a p-value near 0.01 is suggestive, not conclusive, and the smallest 2023&ndash;24 gap
the main comparison could reliably detect is @@MDE@@ log points.</p>

<h2>4. What the trade record shows</h2>
<h3>4.1 Transformers rose: first in unit value, late in tonnes</h3>
<figure class="fig">@@CHART@@
<figcaption><b>Transformers relative to the filed comparison machinery, by year.</b> Log points
relative to 2019; teal = unit value, navy = tonnes; whiskers are 95% intervals from the same
line-level bootstrap as the tables; shaded: 2021&ndash;24.</figcaption></figure>
@@SRC_FIG1@@
<p>Relative to the comparison machinery, transformer unit values fell from @@EV12@@ in 2012 to zero in
2019, were already @@EV22@@ in 2022, and reached @@EV23@@ in 2023 and @@EV24@@ in 2024 (interval
@@EV24L@@ to @@EV24H@@). Relative tonnes rose from @@EVV17@@ in 2017 to @@EVV18@@ in 2018, stayed roughly
level through 2023 (@@EVV23@@), and reached @@EVV24@@ in 2024 (@@EVV24L@@ to @@EVV24H@@). The relative rise
appears in unit values first and in tonnes only in the last year.</p>

<h3>4.2 Not only transformers</h3>
<figure class="fig">@@FOREST@@
<figcaption><b>The comparison that decides it.</b> Gaps in 2023&ndash;24 relative to 2012&ndash;2020, with
95% intervals; teal = unit value, navy = tonnes. Transformers gained on heavy machinery, but so did motors,
pumps and compressors, and against those the transformer gaps cross zero. The middle two rows are
exploratory (below).</figcaption></figure>
<div class="tbl"><table><thead><tr><th>2023&ndash;24, relative to 2012&ndash;2020</th><th class="n">gap</th><th class="n">p</th><th class="n">95% interval</th></tr></thead>
<tbody>@@COREROWS@@</tbody></table></div>
@@SRC_CORE@@
<p class="meta"><span class="tag">exploratory</span> rows were not in the filing; they were run after review
to answer the referees' question directly and are labelled wherever they appear.</p>
<p>Against construction machinery alone, without the welding machines, the transformer gaps are
@@CO2P@@ in unit value and @@CO2V@@ in tonnes, close to the filed comparison. Motors, pumps and compressors
also rose relative to the filed comparison machinery: @@ELP@@ in unit value (p&nbsp;=&nbsp;@@ELPp@@) and
@@ELV@@ in tonnes (p&nbsp;=&nbsp;@@ELVp@@). Transformers rose about twice as much as those goods taken
together. Measured directly against them, the transformer gap is @@COP@@ in unit value
(p&nbsp;=&nbsp;@@COPp@@) and @@COV@@ in tonnes (p&nbsp;=&nbsp;@@COVp@@), with intervals that include zero; that comparison could reliably detect only a gap of about
@@COMDE@@ log points, larger than the estimate. The honest reading is that goods sharing the demand of electrification gained on other heavy machinery after
2020, transformers more than the others, and that nine customs lines cannot establish how much of the
transformer excess is specific to transformers.
The three transformer size classes point the same way (@@PL21@@) but none is distinguishable from zero on
its own (p = @@PLP@@).</p>

<h3>4.3 Steel and copper: unsettled</h3>
<div class="tbl"><table><thead><tr><th>Transformer unit value, 2023&ndash;24</th><th class="n">gap</th><th class="n">p</th><th class="n">95% interval</th></tr></thead>
<tbody>@@MATROWS@@</tbody></table></div>
@@SRC_MAT@@
<p>The filed adjustment nets a quarter of the real change in the GOES unit value and a quarter of the real
change in the copper price from transformers only. The referees showed why that is fragile: the comparison
machinery also contains copper and ordinary steel, and because both input prices peaked in 2021&ndash;22,
netting them from one side alone pushes the earlier gap down (@@CN1@@) and so widens the rise from
2021&ndash;22 to 2023&ndash;24 almost mechanically. Netting only electrical steel, which most of the
comparison goods do not use, leaves @@CG1@@ in 2021&ndash;22 and @@CG2@@ in 2023&ndash;24. Neither version
accounts for labour, about 36% of manufacturing cost for large units, or for the long lag between order
and delivery, which means 2023&ndash;24 shipments may have been priced on earlier inputs. How much of the transformer rise is materials is not settled by these data.</p>

<h3>4.4 World exports of electrical steel concentrated</h3>
<figure class="fig">@@GOESCHART@@
<figcaption><b>China's share of grain-oriented electrical steel, in three records.</b> Share of value:
EU imports from outside the EU (Eurostat, to July 2026), world exports (BACI, 2019, 2022 and 2024) and
direct US imports (Census, to July 2026). Open points: January&ndash;July 2026. Sections 4.6 and 4.7 give
the EU and US tables.</figcaption></figure>
@@SRC_GOES3@@
<div class="tbl"><table><thead><tr><th>GOES, 7225.11 + 7226.11</th><th class="n">world exports</th><th class="n">exporters &gt;1%</th><th class="n">China</th><th class="n">Japan</th><th class="n">Russia</th><th class="n">top 3</th></tr></thead>
<tbody>@@GOESROWS@@</tbody></table></div>
@@SRC_GOES@@
<p>This is the clearest fact in the trade record, and it does not depend on unit values or on any
comparison group; the shares are shares of export value. Between 2019 and 2024 China's share of world GOES
exports rose from @@G19C@@ to @@G24C@@, Russia's fell
from @@G19R@@ to @@G24R@@ (its GOES exports have been under sanctions@@C_IEA2023@@), and Japan's stayed near a quarter (@@G19J@@ and @@G24J@@). The
number of exporters with more than 1% of the market fell from @@G19N@@ to @@G24N@@ and the three largest
went from @@G19T@@ to @@G24T@@. The price of GOES in trade, by contrast, cannot be read: in a placebo
period, 2015&ndash;16, its unit value moved by @@GPL@@ (p&nbsp;=&nbsp;@@GPLp@@) relative to other alloy steel,
so its post-2021 movements are within its normal swings.</p>

<h3>4.5 Where the transformers went</h3>
<div class="tbl"><table><thead><tr><th>Importer, 2023&ndash;24</th><th class="n">unit value</th><th class="n">95% interval</th><th class="n">tonnes</th><th class="n">95% interval</th></tr></thead>
<tbody>@@IMPROWS@@</tbody></table></div>
@@SRC_IMP@@
<p>The intervals for single importing regions are wide; the US tonnage estimate in particular runs from
@@USVL@@ to @@USVH@@. They are shown as heterogeneity, not as findings. One exporter
result is also worth recording: relative to the comparison machinery, transformer tonnes from China were
@@CHN21V@@ in 2021&ndash;22 (p&nbsp;=&nbsp;@@CHN21Vp@@) and @@CHN23V@@ in 2023&ndash;24
(p&nbsp;=&nbsp;@@CHN23Vp@@).</p>

<h3>4.6 The EU record to July 2026</h3>
<p>The world data stop in 2024. The EU's customs records run monthly to July 2026, at the eight-digit
level, and record the number of transformers as well as their weight. A second filing, made before those
records were downloaded, applied the same method to the EU's trade with countries outside the EU, in
both directions, with the United Kingdom left out of every year so that "outside the EU" means the same
partners throughout: @@EUMONTHS@@ months, @@EUNFY@@ flow-years. Gaps in the table are relative to
2012&ndash;2020; 2026 is January to July.</p>
<div class="tbl"><table><thead><tr><th>Transformers, EU trade outside the EU</th><th class="n">2021&ndash;22</th>
<th class="n">2023&ndash;24</th><th class="n">2025</th><th class="n">2026</th></tr></thead>
<tbody>@@EUROWS@@</tbody></table></div>
@@SRC_EU@@
<figure class="fig">@@EUCHART@@
<figcaption><b>EU: transformers against motors, pumps and compressors, by year.</b> Value per tonne,
log points relative to 2019, with 95% intervals; open point: January&ndash;July 2026; shaded: 2021 on.
Positive since 2023, but every interval includes zero.</figcaption></figure>
@@SRC_EU@@
<p><b>Against motors, pumps and compressors: still not distinguishable from electrical goods
generally.</b> The transformer gap in value per tonne was positive in every year from 2023 &mdash; relative
to 2019: @@EUYEARS@@ &mdash; but no period's interval excludes zero, and the smallest gap the comparison
could reliably detect is @@EUMDE@@ log points, more than it estimates. The pre-trend rule passes for value
per tonne here, unlike in the world data, though with seven lines passing it is weak evidence. Two filed
sensitivities do exclude zero &mdash; the same comparison at eight digits (@@EUN8T@@ transformer and
@@EUN8C@@ comparison lines) in 2023&ndash;24 and 2025, and trade between EU members in 2023&ndash;24 and
2025 (its 2026 value rests on July records that were incomplete when downloaded) &mdash; but the filing made the six-digit comparison the headline, and it stays the headline.</p>
<p><b>No sign that transformers got heavier.</b> Because the EU counts transformers as well as weighing
them, the records can test whether the rise per tonne came from heavier units. It did not: within the
same trade flows, transformers' weight per unit was @@EUOWNT@@ in 2025 and @@EUOWNT26@@ in 2026 relative
to 2019, and within 10% of 2019 in every year since (point values from an exploratory check, without
intervals; unit counts are usable for @@EUCOVLO@@&ndash;@@EUCOVHI@@ of transformer flow-years). A first reading of these records said the opposite; it came from comparing
transformers with motors, pumps and compressors, which became lighter per unit (@@EUOWNM@@ in 2025), and it
is withdrawn. Other kinds of mix, such as higher efficiency at a similar weight, are not ruled out.</p>
<div class="tbl"><table><thead><tr><th>Value of EU imports of GOES from outside the EU</th><th class="n">value</th><th class="n">China</th>
<th class="n">Japan</th><th class="n">Russia</th><th class="n">top 3</th></tr></thead>
<tbody>@@EUGOES@@</tbody></table></div>
@@SRC_EU@@
<p>In the value of the EU's imports of grain-oriented electrical steel from outside the EU, China went
from @@EUC19@@ in 2019 to @@EUC25@@ in 2025, and Russia from @@EUR19@@ to none; China was second in 2021
and 2023, third in 2022, and first from 2024. The three largest partners' share &mdash; whoever they were
that year; in 2019 they were Japan, Russia and the United States &mdash; rose from @@EUT19@@ to @@EUT25@@.
This is the EU's view of its own imports by value, not world exports and not EU consumption.</p>
<p><b>The finished transformers moved the same way.</b> The note's US section reports where US
transformer imports come from; the same question of the EU record, added here descriptively, gives a
sharper answer. EU imports of transformers from outside the EU grew from &euro;@@EOV19@@m in 2019 to
&euro;@@EOV25@@bn in 2025, and China's share of them went from @@EOC19@@ to @@EOC25@@, passing T&uuml;rkiye
(@@EOT25@@ in 2025) to become the largest supplier:</p>
<div class="tbl"><table><thead><tr><th>EU imports of transformers (8504.21&ndash;.23) from outside the EU</th>
<th class="n">value</th><th>three largest origins</th><th class="n">China</th></tr></thead>
<tbody>@@EOROWS@@</tbody></table></div>
@@SRC_OR@@
<figure class="fig">@@CHINAFIG@@
<figcaption><b>For the EU, the transformers and their steel became Chinese together.</b> China's share
of the value of EU imports from outside the EU, by year; open points are January&ndash;July 2026. The
two lines are different goods one step apart in the same chain, and neither is EU consumption: EU
makers supply part of both.</figcaption></figure>
@@SRC_OR@@
<p>Month by month, the twelve months to @@EUROLLM@@ brought &euro;@@EUROLL@@bn of transformers into the
EU from outside it, against &euro;@@EUROLL19@@bn in the twelve months to December 2019; the same measure
for US imports runs from $@@USROLL19@@bn to $@@USROLL@@bn in the twelve months to @@USROLLM@@. Both
records are in current prices, and neither says what was installed.</p>

<h3>4.6b Imports are not supply: what the EU actually uses</h3>
<p>Every share above is a share of <i>imports</i>, and the EU makes much of both goods itself. A fifth
filing, made before these production figures were read, put the obvious question to Eurostat's
production statistics: <b>how much of what the EU uses comes from China?</b> Apparent supply is EU sold
production plus imports from outside the EU minus exports to outside it, and the answer changes the
size of the finding without changing its direction.</p>
<div class="tbl"><table><thead><tr><th>Transformers, EU</th><th class="n">sold production</th>
<th class="n">imports</th><th class="n">apparent supply</th><th class="n">China, share of imports</th>
<th class="n">China, share of supply</th></tr></thead><tbody>@@SUPT@@</tbody></table></div>
<div class="tbl"><table><thead><tr><th>Grain-oriented electrical steel, EU</th><th class="n">sold production</th>
<th class="n">imports</th><th class="n">apparent supply</th><th class="n">China, share of imports</th>
<th class="n">China, share of supply</th></tr></thead><tbody>@@SUPG@@</tbody></table></div>
@@SRC_SUP@@
<p>In @@SUPY@@, China supplied @@STIMP@@ of the EU's transformer imports but <b>@@STSUP@@ of its supply</b>,
because EU makers sold &euro;@@STPROD@@bn of transformers that year; for electrical steel the two numbers
are @@SGIMP@@ and <b>@@SGSUP@@</b>. The filing set the rule in advance: where the supply share is less
than half the import share, the import share is not read as dependence, and the supply share is the
number to use. That is the case for both.</p>
<p>What the supply share does show is a steep climb from a very low base: China went from @@ST19@@ of EU
transformer supply in 2019 to @@STSUP@@ in @@SUPY@@, and from @@SG19@@ to @@SGSUP@@ of electrical-steel
supply. Production is valued at the factory gate and imports include freight, so the two sides of the
sum sit on different price bases; sold production also excludes what a maker uses itself, and Eurostat
has published no 2025 production yet, which is why these tables stop a year before the trade tables.</p>

<h3 id="supplier-exposure">4.6c The rest of the grid: five more components</h3>
<p>Transformers and their steel are two parts of a grid. A separate study, <a href="@@GRID_FILING@@">filed
before its data were read</a> and reviewed like this note, applied the same measure to seven components.
It aimed at lines that are high-voltage or grid-scale by their own description, so that phone chargers
and household fuses are not counted; two of the seven fit that only loosely and are starred: inverters,
where the line is a size class rather than a use, and electricity meters, which include household smart
meters.</p>
<figure class="fig">@@GRIDFIG@@
<figcaption><b>China's share of what the EU imports, and of what it uses.</b> @@GRIDY@@, by value. The
gap between the two dots is EU production: where it is wide, European makers supply most of what Europe
uses, and the import share overstates dependence on China. The gap between the two dots is what EU sold production, net of exports, does to China's share.
* Inverters above 7.5 kVA of any use; meters including household smart meters.</figcaption></figure>
<div class="tbl"><table><thead><tr><th>Component, EU, @@GRIDY@@</th><th class="n">sold production, &euro;m</th>
<th class="n">imports</th><th class="n">from China</th><th class="n">exports</th>
<th class="n">China, share of imports</th><th class="n">China, share of supply</th><th>band</th></tr></thead>
<tbody>@@GRIDROWS@@</tbody></table></div>
@@SRC_GRID@@
<p><b>On this measure, for six of the seven the import share overstates dependence</b>, by a factor of
two to seven. The filing's rule: where China's share of supply is under half its share of imports, the
import share is not read as dependence; from 0.5 to 0.8 it partly overstates it; above 0.8 it is a fair
guide. Supply shares are banded as low (under 10%), material (10&ndash;25%), high (25&ndash;50%) and
critical (over 50%). Grain-oriented electrical steel, at a ratio of @@GGOESR@@, is the borderline case. EU
makers account for most of the apparent supply of transformers, high-voltage cable, switchgear and
switchboards;
China's share of their supply is @@GLOLO@@ to @@GLOHI@@. Electrical steel and meters (@@GMET@@) sit at about
a quarter.</p>
<p><b>Large inverters are the exception, and they are not shown to be grid equipment.</b> China
supplied @@GINVI@@ of EU imports and @@GINVS@@ of EU supply in @@GRIDY@@ (ratio @@GINVR@@: the import share
is a fair guide), but the customs line holds every inverter above 7.5 kVA: commercial and utility solar,
battery storage and industrial drives as well as grid converters. From 2026 the EU splits inverters by
function rather than size. In January&ndash;July 2026, at any size, @@GSOL@@ of the inverters Europe
bought from China were solar (@@GSOLALL@@ of those it bought from all origins), and China supplied
@@GSOLCN@@ of EU solar-inverter imports and @@GOTHCN@@ of the rest; the split does not separate sizes, so
it does not say how much of the large-inverter line is solar. The supply share is also unsteady: China's share of
EU inverter imports is @@GINVILO@@&ndash;@@GINVIHI@@ in every year from 2019, but its share of supply swings
from @@GINVSLO@@ to @@GINVSHI@@, because EU production enters as round figures (&euro;2.0bn, &euro;3.0bn,
&euro;6.0bn) that look like Eurostat estimates, and because exports are large beside it (@@GINVX@@ of production in @@GRIDY@@), which leaves supply as a
small remainder. Read the inverter row as a dependence in a broad class of large inverters, of imprecise
size, that is not shown to be a grid one.</p>
<p class="dim">These are value shares on the filed apparent-supply measure: imports are gross, so some
of what arrives from China leaves the EU again, and factory-gate production sits beside imports valued
with freight. The production and customs lines are matched on their descriptions, most loosely for
inverters. Components are not summed: transformers contain the steel. The first run of that study missed a customs code that changed in 2023
and printed zero inverter trade for 2019&ndash;2022; a fact-check caught it, and the corrected series is
the one shown (its deviation 1).</p>
<p class="dim"><b>Interpretation update, 24 November 2026.</b> The bands above (low, material, high, critical) are the filed names for the size of
China's gross-import-based share of apparent supply: under 10%, 10&ndash;25%, 25&ndash;50%, over 50%.
They describe direct supplier exposure, not scarcity. "Critical" here means a share above half, not a shortage. Establishing
physical scarcity requires separate evidence on deliverable capacity and demand. See the
<a href="grid-chain/grid-chain">transformer procurement study</a> for project-delay evidence and the
industrial-capacity gaps.</p>

<h4 id="supplier-sensitivity">Sensitivity of the supplier-exposure estimates</h4>
<p class="note">Figures in this section: <a href="how-it-works#evidence" title="Modelled: depends on a model with assumptions or settings" style="display:inline-block;font-size:.66rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;padding:2px 7px;border-radius:4px;vertical-align:.12em;text-decoration:none;white-space:nowrap;background:#efe9f6;color:#5b3a85">modelled</a></p>
<p>The table varies inputs around the published @@GRIDY@@ rows. These are
illustrative ranges. The production check varies sold production by 10%, valuation shifts customs
values together by 5%, the exports check varies gross exports by 10%, and the re-export check
assumes that between 75% and 100% of imports from China are retained. The scope check varies the
origin of an excluded subset equal to 10% of apparent supply. The combined case omits scope.</p>
<div class="tbl"><table><thead><tr><th scope="col">Component</th><th scope="col">Production</th>
<th scope="col">Trade valuation</th><th scope="col">Exports</th><th scope="col">Product scope</th>
<th scope="col">Re-export</th><th scope="col">Combined</th><th scope="col">Combined exposure bands</th>
</tr></thead><tbody>@@GRID_SENSITIVITY@@</tbody></table></div>
<p class="dim">The transformer and GOES baskets can cross an exposure-band boundary in the combined
test. The large-inverter production flag presents a wider problem. Eurostat's 2024 value has a
&euro;3 billion rounding base, and the low end can give a nonpositive supply denominator. The
<a href="grid-chain/grid-chain#exposure">source audit</a> documents that check and compares GOES by value
and mass. The table describes statistical exposure, with qualified capacity remaining a separate question.</p>

<h3>4.7 US imports to July 2026</h3>
<p>A third filing, made before the US data were pulled, applied the method to US imports from the Census
Bureau, January 2012 to July 2026, at the ten-digit level: @@USNFY@@ origin&ndash;line flow-years. The
comparison goods are recorded only as counts of units, so the US test is value per unit. A count weighs a
small distribution transformer and a large power transformer alike, so value per unit is mostly a measure
of what is shipped, not of price; the pre-trend rule fails for every US comparison; and the smallest gap the
headline comparison could reliably detect is @@USMDELO@@ to @@USMDEHI@@ log points.</p>
<div class="tbl"><table><thead><tr><th>Transformers, US imports</th><th class="n">2021&ndash;22</th>
<th class="n">2023&ndash;24</th><th class="n">2025</th><th class="n">2026</th></tr></thead>
<tbody>@@USROWS@@</tbody></table></div>
@@SRC_US@@
<p>No headline interval excludes zero, but with this little power that is not evidence of absence: a gap
the size of the one estimated in the EU would go undetected. The ten-digit version of the same comparison
does exclude zero in 2025 (@@USH10@@, p&nbsp;=&nbsp;@@USH10p@@), on a comparison that also fails the pre-trend
rule. The US evidence on transformers is unstable rather than null. Within flows, transformers' own value
per unit rose mainly in 2025 (@@USOWNT25@@ relative to 2019) and the comparison goods' mainly in 2024
(@@USOWNM24@@); the two did not move in the same years. The filed weight test could not be run, because the
Census records the kilograms of transformer imports only from 2026.</p>
<div class="tbl"><table><thead><tr><th>Value of US imports of GOES</th><th class="n">value</th><th class="n">China</th>
<th>three largest origins</th></tr></thead>
<tbody>@@USGOES@@</tbody></table></div>
@@SRC_US@@
<p>Almost none of the grain-oriented electrical steel the United States imports <i>as steel</i> comes
from China &mdash; at most @@USCMAX@@ of the value in any year since 2021 &mdash; and most of it comes from
Japan and South Korea. But direct imports are a small part of what the US uses: about @@USGT20@@ thousand
tonnes in 2020, against US consumption the IEA puts at 0.15 million tonnes that year@@C_IEA2023@@, of which the
one US producer meets 12&ndash;20%@@C_DOE2024@@. The arithmetic leaves most of US use arriving inside imported
cores and transformers.
Those imports grew from $@@UST19@@bn in 2019 to $@@UST25@@bn in 2025:</p>
<div class="tbl"><table><thead><tr><th>US imports of transformers (8504.21&ndash;.23)</th><th class="n">value</th>
<th>three largest origins</th><th class="n">China</th></tr></thead>
<tbody>@@USTOR@@</tbody></table></div>
@@SRC_US@@
<figure class="fig">@@USBARS@@
<figcaption><b>US imports of liquid-dielectric transformers (8504.21&ndash;.23), by year.</b> Billions of
current US dollars, customs value, not adjusted for inflation; the lighter bar is January&ndash;July 2026 only.</figcaption></figure>
@@SRC_US@@
<p>The steel inside them is not observed. So the concentration of world GOES exports in China does not
appear in the origins of direct US GOES imports, but these data cannot say whether it reaches the US inside
transformers made in Mexico, South Korea or elsewhere. Nor do they say why China's direct share is so small;
tariffs, trade remedies and supply relationships are all candidates, and none is tested.</p>

<h3>4.8 World trade in 2025, from importers' own monthly reports</h3>
<p>BACI ends in 2024, but countries file monthly reports to UN Comtrade, and those run into 2026. A
fourth filing, made before this pull, asked two descriptive questions of them. The panel is the
<b>@@CTN@@ importers that filed every month of 2024 and of 2025</b>, which held @@CTCOV@@ of 2024 world imports
of the two electrical-steel lines and @@CTTCOV@@ of the transformer lines. China, India and Taiwan do not
file monthly and are therefore absent as buyers; as suppliers they are counted, because the panel's
members report where their goods came from. Importers value imports including freight, BACI does not,
so levels are not compared with the rest of this note &mdash; only each series with itself.</p>
<p><b>The concentration continued into 2025.</b> China supplied @@CTC24@@ of the panel's imports of
grain-oriented electrical steel in 2024 and @@CTC25@@ in 2025; the three largest suppliers went from
@@CTT24@@ to @@CTT25@@ (Japan @@CTJ25@@, Russia @@CTR25@@ in 2025). On the thinner panel that filed every
month of both half-years (@@CTHN@@ importers, @@CTHCOV@@ of 2024 world imports), China's share was @@CTH25@@ in
January&ndash;June 2025 and @@CTH26@@ in January&ndash;June 2026, with Japan first. That is recorded, not read
as a turn: the half-year panel is half the size of the annual one and its months are first releases.</p>
<p><b>Transformers rose faster than both comparison groups in 2025</b>, on the same panel:</p>
<div class="tbl"><table><thead><tr><th>Panel imports, 2024 to 2025</th><th class="n">value</th>
<th class="n">value per kg</th><th class="n">coverage of 2024 world imports</th></tr></thead>
<tbody>@@CTROWS@@</tbody></table></div>
@@SRC_CT@@
<p>This is one year against one year: no flow-level design, no interval, no pre-period. It is
consistent with the gap in section 4.1 continuing into 2025, and it cannot establish that. Data to
@@CTLAST@@.</p>

<h2>5. What failed, and what the checks say</h2>
<div class="box"><b>The pre-trend rule failed</b> for all five designs it was applied to: pre-period years
lay outside &plusmn;0.05 log points of 2019 (for transformer unit values, every year from 2014 to 2017).
Difference-in-differences language was withdrawn as the filing required.</div>
<ul>
<li><b>Unit values are not prices.</b> The annual change in the unit value of US transformer imports
correlates with the change in the BLS producer price index at only @@BLSC@@ (source:
<a href="https://fred.stlouisfed.org/series/WPU117409">BLS WPU117409</a>). Unit values carry product
mix; the direction of that bias is not known, so the unit-value gaps are neither upper nor lower bounds on
price change.</li>
<li><b>Copper wire</b> (7408.11, wire over 6 mm across, largely rod rather than transformer winding wire)
showed no gap relative to copper cathode after 2022; it says little about transformers either way.</li>
<li><b>Where the gap sits.</b> Split at the median unit value, the 2023&ndash;24 transformer gap is
@@LOWUV@@ in the lower half (p&nbsp;=&nbsp;@@LOWUVp@@) and @@HIUV@@ in the upper half
(p&nbsp;=&nbsp;@@HIUVp@@): it sits in the lower-value flows.</li>
<li><b>Other checks</b> filed in advance &mdash; a placebo period for transformers, alternative unit-value
bands, leaving out each line, and splits by exporter &mdash; are in the <a href="@@RESULTS@@">results
file</a>. All of them use the filed comparison machinery; none compares transformers with other
electrical goods, so none bears on the transformer-specific question.</li>
</ul>

<h2>6. What this cannot say</h2>
<ul>
<li>Nothing about AI or data centres specifically: every buyer of electrical equipment is in these flows.</li>
<li>Nothing about domestic production: a country that builds its own transformers never appears in trade.</li>
<li>Not whether supply was constrained, or by what &mdash; factories, electrical steel, labour or permitting.</li>
<li>Not causal.</li>
<li>Nothing about chip-making equipment, which was dropped from the design because its value per tonne
measures which machines were shipped rather than their price.</li>
</ul>

<h2>7. What would settle it</h2>
<p>The EU records in section 4.6 show that counting units, not only weighing them, changes the
reading; the same records for the United States and for large importers elsewhere would extend it.
Beyond that: producer price series by rating from more than one country; and order and
capacity data from manufacturers, which trade data cannot see. The concentration of electrical-steel
exports, by contrast, is already visible and needs no further identification: it is a fact about who
exported the core material of transformers in 2024, though not about who could produce it.</p>

<h2>Review record</h2>
<p>Design: reviewed before filing by two independent language models as journal referees, which changed
the question, the controls, the inference and the claims. Literature: assembled by a research agent under
a rule that every source be opened and quoted. Result: an earlier version was reviewed by the same two referees and by a separate fact-checking
agent, which traced every number to the results file and every quotation to the verified literature.
Their reports turned the paper into this note: the event-study intervals were recomputed with the
headline procedure, the electrical-steel figures were widened to both customs lines, a material-netting
variant was added, and the comparison with other electrical goods was moved into the main text. That
version was checked again by all three, and the EU extension in section 4.6 was reviewed by all three
before this version; their review withdrew its first reading that transformers had become heavier. Eleven dated deviations are logged in the filing. The EU extension was filed separately, before its
data were downloaded, and records eight further dated entries; the US extension was filed before its
data were pulled and records two, including a weight test that turned out not to be runnable. The seven-component supply study in
section 4.6c was filed on its own, reviewed by the same two referees and a fact-check before its result
was written, and records three dated deviations.</p>

<h2>References</h2>
<ol class="refs">@@REFS@@</ol>
<p class="meta">Data: CEPII BACI (Etalab Open Licence 2.0), World Bank Pink Sheet and CPI (CC BY 4.0), BLS
(public domain). Built by <code>build_grid_trade_paper.py</code> from <code>out/buildout_study.json</code>.
Cite as: Critical Materials Atlas (2026). Zenodo. https://doi.org/10.5281/zenodo.21948855</p>
</section>
</main>
@@FOOT@@
</body></html>
"""
TEMPLATE = (TEMPLATE.replace('@@NAV@@', NAV).replace('@@FOOT@@', FOOT)
            .replace('@@SKIPLINK@@', SKIPLINK)
            .replace('@@PAGE_HEAD@@', FAVICONS + f'<link rel="canonical" href="{clean_url("grid-trade.html")}">'))


if __name__ == '__main__':
    main()
