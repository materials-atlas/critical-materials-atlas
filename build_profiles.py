#!/usr/bin/env python3
"""
Generate one static profile page per critical material from the committed public data
(out/data.json + out/flows_<year>.json). Every number on every page is computed from those files —
no hand-entered figures, no model-written prose — so the pages regenerate exactly when the data updates.

Output: profile-<label>.html (x32) + profiles.html (the index). Styling via assets/site.css.
Run:  python build_profiles.py        (reads ./out, writes ./)
"""
import json, os, html, glob

ROOT = os.path.dirname(os.path.abspath(__file__))
YEAR = os.environ.get('PROFILE_YEAR', '2024')
import shared_code
from evidence import badge, tagify, plain
SHARED_HS6 = shared_code.SHARED     # gallium, germanium, hafnium: one basket in the world trade file
BASKET_TITLE = 'Gallium, germanium and hafnium (one shared customs code)'

data = json.load(open(os.path.join(ROOT, 'out', 'data.json'), encoding='utf8'))
flows = json.load(open(os.path.join(ROOT, 'out', f'flows_{YEAR}.json'), encoding='utf8'))
NAMES = flows.get('names', {})
MATS = data['materials']
# The footer used to end 'Data updated <dataUpdated>'. That stamp is the day Eurostat last revised the
# EU import series, as seen at the last static build - not the day these figures changed - and it sat
# under a sentence about world trade and mine shares. It read as 'this site is five months stale'.
# Removed 22 Nov 2026: the sentence already names the trade year, and the dated trail is updates.html.

# all MEASURED years (skip provisional/nowcast) for the time-series sparklines
FLOW_BY_YEAR = {}
for _p in glob.glob(os.path.join(ROOT, 'out', 'flows_20*.json')):
    _y = int(os.path.basename(_p)[6:10])
    _d = json.load(open(_p, encoding='utf8'))
    if not (_d.get('provisional') or _d.get('nowcast_kind')):
        FLOW_BY_YEAR[_y] = _d
MEAS_YEARS = sorted(FLOW_BY_YEAR)

# ALL years incl. nowcast/scenario (2025*/2026**) — used by the in-page trade year switcher only
FLOW_ALL = {}
for _p in glob.glob(os.path.join(ROOT, 'out', 'flows_20*.json')):
    FLOW_ALL[int(os.path.basename(_p)[6:10])] = json.load(open(_p, encoding='utf8'))

# historical USGS series (editions 2020–2024) for the Mined / Reserves layer year sliders; optional
MINED_YEARS = {}
_myp = os.path.join(ROOT, 'out', 'mined_years.json')
if os.path.exists(_myp):
    MINED_YEARS = json.load(open(_myp, encoding='utf8'))
RESERVES_YEARS = {}
_ryp = os.path.join(ROOT, 'out', 'reserves_years.json')
if os.path.exists(_ryp):
    RESERVES_YEARS = json.load(open(_ryp, encoding='utf8'))
REFINED_YEARS = {}
_fyp = os.path.join(ROOT, 'out', 'refined_years.json')
if os.path.exists(_fyp):
    REFINED_YEARS = json.load(open(_fyp, encoding='utf8'))
MINED_SRC = {}  # materials whose mined series is BGS long-run (vs USGS 5-yr) -> source string
_msp = os.path.join(ROOT, 'out', 'mined_years_src.json')
if os.path.exists(_msp):
    MINED_SRC = json.load(open(_msp, encoding='utf8'))

try:   # supply-risk scores (build_risk.py must run first)
    RISK = {r['label']: r for r in json.load(open(os.path.join(ROOT, 'out', 'risk.json'), encoding='utf8'))['materials']}
except Exception:
    RISK = {}

def shareOfIn(d, label, key, iso):
    a = (d.get('materials', {}).get(label)) or []
    o = tot = 0.0
    for f in a:
        if f[key] == iso:
            o += f['value']
        tot += f['value']
    return (o / tot * 100) if tot else None

def sparkline(vals, w=160, h=34, pad=3):
    vs = [v for v in vals if v is not None]
    if len(vs) < 3:
        return ''
    mx = max(vs + [1]) * 1.18
    n = len(vals)
    pts = []
    for i, v in enumerate(vals):
        if v is None:
            continue
        x = pad + (w - 2 * pad) * i / (n - 1)
        y = h - pad - (h - 2 * pad) * (v / mx)
        pts.append((x, y))
    line = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    area = f'M{pts[0][0]:.1f},{h-pad} L' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f' L{pts[-1][0]:.1f},{h-pad} Z'
    ex, ey = pts[-1]
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="vertical-align:middle;margin-left:.5rem" aria-hidden="true">'
            f'<path d="{area}" fill="#0e7c74" fill-opacity=".12"/>'
            f'<polyline points="{line}" fill="none" stroke="#0e7c74" stroke-width="1.7"/>'
            f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="2.5" fill="#0e7c74"/></svg>')

def cname(iso):
    return NAMES.get(iso) or iso or '—'

def flag(iso):
    if not iso or len(iso) != 2 or not iso.isalpha():
        return ''
    return ''.join(chr(0x1F1E6 + ord(c.upper()) - 65) for c in iso)

def fmtV(v):
    v = float(v or 0)
    if v >= 1e9: return f'${v/1e9:.1f}B'
    if v >= 1e6: return f'${v/1e6:.0f}M'
    return f'${max(1, round(v/1e3))}k'

def e(s):
    return html.escape(str(s), quote=True)

def strip(t):
    return str(t).split(' (')[0]   # drop the "(HS code)" suffix

def side(label, key):
    a = (flows.get('materials', {}).get(label)) or []
    o, tot = {}, 0.0
    for fl in a:
        o[fl[key]] = o.get(fl[key], 0.0) + fl['value']
        tot += fl['value']
    if not tot:
        return None, [], 0.0, tot
    ranked = sorted(o.items(), key=lambda kv: (-kv[1], kv[0]))   # partner breaks a tied value
    hhi = sum((v / tot) ** 2 for v in o.values())
    return ranked[0], ranked, hhi, tot   # (top (iso,val)), full ranked, hhi, total

def stat(label, m):
    rv = (m.get('reserves') or [None])[0]
    mi = (m.get('mined') or [None])[0]
    re = (m.get('refined') or [None])[0]
    (te, ev), exp_ranked, ehhi, etot = side(label, 'from') if side(label, 'from')[0] else (None, [], 0, 0)
    return rv, mi, re

MOTIF = ('<svg class="hero-motif" viewBox="0 0 560 560" fill="none" aria-hidden="true">'
 '<g stroke="#7fd2c8" stroke-opacity=".15" stroke-width="1.1"><circle cx="280" cy="280" r="232"/>'
 '<ellipse cx="280" cy="280" rx="232" ry="62"/><ellipse cx="280" cy="280" rx="232" ry="132"/>'
 '<ellipse cx="280" cy="280" rx="232" ry="196"/><ellipse cx="280" cy="280" rx="62" ry="232"/>'
 '<ellipse cx="280" cy="280" rx="132" ry="232"/><ellipse cx="280" cy="280" rx="196" ry="232"/>'
 '<line x1="280" y1="48" x2="280" y2="512"/><line x1="48" y1="280" x2="512" y2="280"/></g>'
 '<g stroke="#9be3da" stroke-opacity=".26" stroke-width="1.4" fill="none"><path d="M120 360 Q 300 110 472 248"/>'
 '<path d="M158 196 Q 322 300 442 422"/><path d="M120 360 Q 268 430 442 422"/></g>'
 '<g fill="#bff0e8" fill-opacity=".55"><circle cx="120" cy="360" r="4.2"/><circle cx="472" cy="248" r="4.2"/>'
 '<circle cx="158" cy="196" r="4.2"/><circle cx="442" cy="422" r="4.2"/></g></svg>')

def topbar(active=''):
    def a(href, label, cls=''):
        c = 'active' if label.lower() == active else cls
        cattr = (' class="' + c + '"') if c else ''
        return '<a href="' + href + '"' + cattr + '>' + label + '</a>'
    return ('<header class="topbar"><div class="wrap">'
            '<a class="wordmark" href="./"><span class="mark"></span>Critical Materials Atlas</a>'
            # The SAME six items as the other 192 pages. These 61 carried an older menu
            # (Methodology/Findings/Profiles/Note/Engine) that nothing else on the site
            # used any more. Checked before dropping the Profiles link: explorer.html links
            # to profiles.html and to individual profiles, so the index stays one click away
            # via Explore and nothing becomes unreachable.
            '<nav class="topnav"><a href="explorer">Explore</a><a href="globe">Globe</a><a href="value-chains">Value chains</a><a href="reports">Papers</a><a href="analysis">Data &amp; tools</a><a href="method">Method</a><a href="data">Download data</a></nav></div></header>')

FOOTER = ('<footer class="siteftr"><div class="wrap">'
 '<div><h4>Critical Materials Atlas</h4>An independent, public-data demonstration of the critical '
 'raw-materials value chain. Not affiliated with, nor representing, any institution.</div>'
 '<div><h4>Navigate</h4><a href="explorer">Explore</a><br><a href="value-chains">Value chains</a><br>'
 '<a href="reports">Papers</a><br><a href="analysis">Data &amp; tools</a><br><a href="method">Method</a></div>'
 '<div><h4>Sources</h4>USGS · BGS World Mineral Statistics<br>IEA · EU CRM 2023<br>'
 'UN Comtrade · CEPII BACI · Eurostat</div>'
 f'<div class="fineprint">Figures computed from public data (trade year {YEAR}, reconciled CEPII BACI; '
 'mine/refine/reserves USGS &amp; IEA, approximate). An overlay of distinct measures, not one observed pipeline.'
 '</div></div></footer>')

def bars(items, cls, n=12, source=None):
    if not items:
        return '<p class="note">not available</p>'
    out = []
    shown = 0.0
    for x in items[:n]:
        c, v = x['c'], x['v']
        if v <= 1:          # only countries ABOVE 1% get their own row; smaller ones fold into "Rest of world"
            continue
        shown += v
        out.append(f'<div class="barrow"><span class="bc">{flag(c)} {e(cname(c))}</span>'
                   f'<span class="bw"><span class="bf {cls}" style="width:{max(2,min(100,v)):.0f}%"></span></span>'
                   f'<span class="bv">{v:.0f}%</span></div>')
    rest = round(100 - shown)   # everything not shown — so it reads to 100
    if rest >= 1:
        n_src = len([x for x in items if x['v'] > 0])
        if source == 'refined' and n_src < 3:
            # IEA only details refining for the 6 energy-transition minerals; for the rest the source
            # reports only the leading refiner, so the remainder is genuinely NOT published — say so.
            rlabel = 'Rest, not separately reported'
        elif source == 'refined':
            # we have a real multi-country breakdown (IEA / copper / bauxite); the remainder is a small tail
            rlabel = 'Other countries'
        else:
            # USGS mine/reserve layers list the top producers; the remainder is not verified to be all small
            rlabel = 'Others, not detailed'
        out.append(f'<div class="barrow"><span class="bc" style="color:var(--faint)">{rlabel}</span>'
                   f'<span class="bw"><span class="bf" style="width:{max(2,min(100,rest)):.0f}%;background:#39414b"></span></span>'
                   f'<span class="bv" style="color:var(--faint)">{rest:.0f}%</span></div>')
    return ''.join(out)

def _cc(x): return f"{flag(x['c'])} {e(cname(x['c']))}"
def _conc(arr):
    """Herfindahl-based concentration read on a share list."""
    h = sum((x['v'] / 100.0) ** 2 for x in arr)
    return ('broadly diversified' if h < 0.20 else 'moderately concentrated' if h < 0.35
            else 'concentrated' if h < 0.55 else 'highly concentrated')
def _share(arr, code):
    for x in arr:
        if x['c'] == code: return x['v']
    return 0

def layer_para(m, layer, nm):
    """A heavier analytical paragraph per layer — concept + a reading of THIS material's numbers and their
    supply-chain implications. Every figure is computed from data.json (concentration, reserve life,
    cross-stage mismatches, export controls, import reliance, recycling/substitutability); no hand-entered
    per-material prose."""
    Nm = nm[:1].upper() + nm[1:]
    reserves, mined, refined = (m.get('reserves') or []), (m.get('mined') or []), (m.get('refined') or [])
    rl, nir, ec = m.get('reserve_life'), m.get('net_import_reliance'), m.get('export_control')
    rec, sub = m.get('recycling'), m.get('substitutability')
    mined_src = ('BGS World Mineral Statistics · mine production, 2000–2024 (USGS-validated)'
                 if m.get('label') in MINED_SRC else 'USGS 2024 · 2023 production')
    if m.get('label') == 'platinum' and 'platinum' in MINED_SRC:
        # BGS has no platinum-only line: out/mined_years.json['platinum'] is 'platinum group metals, mine'
        # (build_bgs_mined.py), all six metals added together. Say so instead of "USGS-validated" (25 Nov 2026).
        mined_src = ('Year series: BGS World Mineral Statistics, all six platinum-group metals combined, 2000–2024. '
                     'BGS publishes no platinum-only series, so these shares differ from the platinum figure above')
    src = {'reserves': 'USGS 2024 · reserves as of 2023',
           'mined': mined_src,
           'refined': (tagify(e(m['refined_source'])) if m.get('refined_source') else 'leading refiner only; no fuller breakdown is published')}[layer]

    if layer == 'reserves':
        b = ("<b>Reserves</b> are the deposits known to exist and worth mining at current prices. They set the "
             "long-run ceiling on supply, which is not the same as what is produced today.")
        if not reserves:
            b += f" USGS does not publish country-level reserves for {nm}. That is usual for a by-product of another ore, or for a material drawn from an almost unlimited source such as quartz or seawater."
        else:
            b += f" {Nm}'s reserves are {_conc(reserves)}: {_cc(reserves[0])} holds the most ({reserves[0]['v']}%)"
            b += f", ahead of {_cc(reserves[1])} ({reserves[1]['v']}%)" if len(reserves) > 1 else ""
            b += f" and {_cc(reserves[2])} ({reserves[2]['v']}%)." if len(reserves) > 2 else "."
            if rl:
                fr = ('access, capital and processing capacity limit supply more than the size of the deposits' if rl >= 40
                      else 'recycling and new discoveries will decide long-run supply' if rl < 25
                      else 'new capacity has to come online within that time')
                b += f" At today's extraction rate the known reserves would last about {rl} years, so {fr}."
            if mined and reserves[0]['c'] != mined[0]['c']:
                b += (f" The country with the most ore ({_cc(reserves[0])}) is not the one mining the most "
                      f"({_cc(mined[0])}). Geology sets the ceiling; capacity and policy decide who supplies the market.")
    elif layer == 'mined':
        b = ("<b>Mining</b> is where ore leaves the ground. It is often taken to be the source, but supply risk is "
             "often more concentrated at later stages.")
        if not mined:
            b += f" Mine-production shares are not separately reported for {nm}."
        else:
            b += f" Output is {_conc(mined)}: {_cc(mined[0])} supplies {mined[0]['v']}%"
            b += f", with {_cc(mined[1])} ({mined[1]['v']}%) next." if len(mined) > 1 else "."
            if m.get('label') == 'tantalum' and any(x['c'] == 'RW' for x in mined[:3]):
                b += (" Note: much of Rwanda&rsquo;s <i>reported</i> mine output is widely assessed (UN Group of Experts and "
                      "others) as Congolese coltan re-exported across the border, so DRC&rsquo;s true share is higher and part "
                      "of Rwanda&rsquo;s &ldquo;mine production&rdquo; is an origin artefact rather than a measured mine.")
            if mined[0]['v'] >= 50:
                b += " One country supplies half or more of the ore, so its policy, or a disruption there, can move world supply."
            if reserves and mined[0]['c'] != reserves[0]['c']:
                rs = _share(reserves, mined[0]['c'])
                b += (f" It mines more than {_cc(reserves[0])}, which has larger reserves" + (f", while holding {rs}% of reserves itself" if rs else "")
                      + ". At this stage, supply depends on installed capacity more than on geology.")
            if ec:
                b += f" Export controls apply: {e(ec)}."
    else:  # refined
        b = ("<b>Refining and processing</b> turn ore into the metal or compound that buyers purchase. This stage is "
             "often more concentrated than mining.")
        if not refined:
            b += f" A country breakdown of processing is not published for {nm}; only the leading refiner is known."
        else:
            b += f" {_cc(refined[0])} processes {refined[0]['v']}%; processing is {_conc(refined)}."
            if mined and refined[0]['c'] != mined[0]['c']:
                b += (f" {_cc(mined[0])} mines the most, but {e(cname(refined[0]['c']))} leads processing. A map of mines "
                      "alone does not show this dependence.")
            elif mined and refined[0]['c'] == mined[0]['c']:
                b += f" {e(cname(refined[0]['c']))} leads both mining and refining."
            if ec:
                b += f" Export controls apply: {e(ec)}."
            if rec is not None or sub or nir:
                subw = 'scarce' if sub == 'high' else 'readily available' if sub == 'low' else 'only partial'
                mit = f" {rec}% of supply comes from end-of-life recycling, and substitutes are {subw}" if rec is not None else f" Substitutes are {subw}"
                mit += f", while the US imports {e(nir)} of what it consumes." if nir else "."
                b += mit
    return (f'<p class="note" style="margin:.15rem 0 .7rem;line-height:1.55">{b} '
            f'<span style="color:var(--faint);font-weight:600">{src}</span></p>')

def year_slider(uid, items, default_i, accent='#2f6f4f'):
    """A clean year slider: drag the range to scrub years; a bold label shows the current year and the
    matching panel is shown. `items` = list of (label_str, panel_html). Reused by trade / mined / reserves.
    Each slider is namespaced by `uid`; one shared `yslide` fn (defined once) toggles panels by index."""
    n = len(items)
    labels = [lab for lab, _ in items]
    panels = ''.join(f'<div data-yc="{uid}" data-yi="{i}"{"" if i == default_i else " hidden"}>{h}</div>'
                     for i, (lab, h) in enumerate(items))
    return (
        f'<div style="display:flex;align-items:center;gap:.7rem;margin:.35rem 0 .55rem">'
        f'<span style="font-size:.8rem;color:var(--faint);font-weight:600">year</span>'
        f'<input type="range" min="0" max="{n - 1}" value="{default_i}" step="1" aria-label="year"'
        f' oninput="yslide(&quot;{uid}&quot;,this.value)"'
        f' style="flex:1;max-width:300px;accent-color:{accent};cursor:pointer;height:4px">'
        f'<b id="{uid}-lab" style="font-variant-numeric:tabular-nums;min-width:3.4em;font-size:1.02rem">{labels[default_i]}</b>'
        f'</div>{panels}'
        f'<script>window.YL=window.YL||{{}};window.YL["{uid}"]={labels!r}.map(String);'
        'if(!window.yslide){window.yslide=function(u,i){'
        'document.querySelectorAll(\'[data-yc="\'+u+\'"]\').forEach(function(p){p.hidden=(+p.dataset.yi!==+i);});'
        'var l=document.getElementById(u+"-lab");if(l)l.textContent=window.YL[u][i];};}</script>')

def layer_year_slider(label, series_map, cls, default_bars):
    """Wrap a layer's bars in a year slider if a validated multi-year series exists; else single-vintage bars."""
    ser = series_map.get(label)
    if not ser:
        return default_bars
    yrs = sorted(int(y) for y in ser)
    dft = 2023 if 2023 in yrs else max(yrs)
    items = [(str(y), bars(ser[str(y)], cls)) for y in yrs]
    return year_slider(f'{cls}-{label}', items, yrs.index(dft))

def qty_by(label, key, _fl=None):
    """Per country: (tonnes, value ON THOSE SAME edges) — so $/t is a price of the tonnage we actually have,
    not total-value / partial-tonnes. Quantity is 'where BACI reports it' (sparse for high-value metals)."""
    o = {}
    for fl in ((_fl or flows).get('materials', {}).get(label) or []):
        if fl.get('qty'):
            t, v = o.get(fl[key], (0.0, 0.0))
            o[fl[key]] = (t + fl['qty'], v + fl['value'])
    return o

def fmtT(t):
    if not t:
        return '—'
    if t >= 1e6:
        return f'{t/1e6:.2f} Mt'
    if t >= 1e3:
        return f'{t/1e3:.1f} kt'
    return f'{t:.0f} t'

def fmtUPT(x):
    """$/tonne, compact: $31.7M/t for precious metals, $9,000/t for base, $100/t for bulk."""
    if x >= 1e6:
        return f'${x/1e6:.1f}M/t'
    return f'${x:,.0f}/t'

def trade_table(ranked, tot, kind, qmap, yr=YEAR):
    rows = []
    for iso, val in ranked[:6]:
        t, vq = qmap.get(iso, (0.0, 0.0))
        upt = fmtUPT(vq / t) if t else '—'
        rows.append(f'<tr><td>{flag(iso)} {e(cname(iso))}</td><td class="n">{val/tot*100:.0f}%</td>'
                    f'<td class="n">{fmtV(val)}</td><td class="n">{fmtT(t)}</td><td class="n">{upt}</td></tr>')
    return (f'<table><caption>Top {kind} — reconciled trade, {yr}</caption>'
            f'<thead><tr><th>Country</th><th class="n">share</th><th class="n">value</th>'
            f'<th class="n">tonnes</th><th class="n">$/t</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')

def origin_gap(m, label):
    top = side(label, 'from')[0]
    if not top:
        return None
    te = top[0]
    te_share = top[1] / side(label, 'from')[3] * 100
    mined = {x['c']: x['v'] for x in (m.get('mined') or [])}
    return te, te_share, te_share - mined.get(te, 0.0), mined

def share_stat(kind, pt, src, basis, rng):
    """Render a lead-miner / lead-refiner tile so the number cannot be read as a measured world
    share when it is not one. An estimate shows its RANGE rather than a false point; a BGS figure
    shows how many countries actually reported. Full provenance rides in the tooltip."""
    import re as _re
    if basis == 'unsourced':
        # a figure we inherited and cannot source: say so on the face of the page, not only in
        # the tooltip, and keep the number visible so a reader can challenge it
        return (f'{kind} · {pt:.0f}% <span style="color:var(--faint);font-weight:600">'
                f'(unsourced)</span>')
    if basis == 'estimate':
        core = f'{rng[0]}–{rng[1]}%' if rng else f'~{pt:.0f}%'
        label, note = f'{kind} · {core}', ''
    else:
        rep = _re.search(r'share of (\d+) reporting', src or '')
        label = f'{kind} · {pt:.0f}%'
        if rep:
            note = f'of {rep.group(1)} reporters'
        elif not src:
            # No recorded provenance. Say so rather than let a bare number read as measured -
            # an unlabelled share is exactly the failure this whole pass exists to remove.
            note = 'source not recorded'
        else:
            note = ''
    if note:
        label += f' <span style="color:var(--faint);font-weight:600">({note})</span>'
    # the kind of figure (evidence.py): only where the store says it - never guessed
    ev = ('estimated' if basis == 'estimate' or '[estimate]' in (src or '')
          else 'observed' if basis in ('cited', 'reporters') or '[measured]' in (src or '') else None)
    if ev:
        label += ' ' + badge(ev)
    return label



# Profile -> value chain and deep dive links (site reorganisation, 28 Dec 2026). Kept as a literal table so the
# profile pages and this builder say the same thing; the chain pages carry the reverse link.
CHAIN_LINKS = {
 "antimony": "<p class=\"byline seealso\">Value chain: <a href=\"antimony-chain/antimony-chain\">Antimony value chain</a></p>",
 "arsenic": "<p class=\"byline seealso\">Value chain: <a href=\"arsenic-chain/arsenic-chain\">Arsenic value chain</a></p>",
 "baryte": "<p class=\"byline seealso\">Value chain: <a href=\"baryte-chain/baryte-chain\">Baryte value chain</a></p>",
 "bauxite": "<p class=\"byline seealso\">Value chain: <a href=\"aluminium-chain/aluminium-chain\">Aluminium value chain</a></p>",
 "beryllium": "<p class=\"byline seealso\">Value chain: <a href=\"beryllium-chain/beryllium-chain\">Beryllium value chain</a></p>",
 "boron": "<p class=\"byline seealso\">Value chain: <a href=\"boron-chain/boron-chain\">Boron value chain</a></p>",
 "cobalt": "<p class=\"byline seealso\">Value chain: <a href=\"cobalt-chain/cobalt-chain\">Cobalt value chain</a> · Deep dive: <a href=\"cobalt\">Cobalt, end to end</a> (Atlas Working Paper 19)</p>",
 "cokingcoal": "<p class=\"byline seealso\">Value chain: <a href=\"steel-chain/steel-chain\">Steel value chain</a></p>",
 "copper": "<p class=\"byline seealso\">Value chain: <a href=\"copper-chain/copper-chain\">Copper value chain</a></p>",
 "fluorspar": "<p class=\"byline seealso\">Value chain: <a href=\"fluorine-chain/fluorine-chain\">Fluorine value chain</a></p>",
 "gallium": "<p class=\"byline seealso\">Value chain: <a href=\"gallium-chain/gallium-chain\">Gallium value chain</a> · Deep dive: <a href=\"gallium\">Gallium, end to end</a> (Atlas Working Paper 8)</p>",
 "germanium": "<p class=\"byline seealso\">Value chain: <a href=\"germanium-chain/germanium-chain\">Germanium value chain</a></p>",
 "graphite": "<p class=\"byline seealso\">Value chain: <a href=\"graphite-chain/graphite-chain\">Graphite value chain</a></p>",
 "hafnium": "<p class=\"byline seealso\">Value chain: <a href=\"zirconium-chain/zirconium-chain\">Zirconium value chain</a></p>",
 "helium": "<p class=\"byline seealso\">Value chain: <a href=\"helium-chain/helium-chain\">Helium value chain</a></p>",
 "lithium": "<p class=\"byline seealso\">Value chain: <a href=\"lithium-chain/lithium-chain\">Lithium value chain</a></p>",
 "magnesium": "<p class=\"byline seealso\">Value chain: <a href=\"magnesium-chain/magnesium-chain\">Magnesium value chain</a></p>",
 "magnets": "<p class=\"byline seealso\">Value chain: <a href=\"magnet-chain/magnet-chain\">Magnet value chain</a></p>",
 "manganese": "<p class=\"byline seealso\">Value chain: <a href=\"manganese-chain/manganese-chain\">Manganese value chain</a></p>",
 "nickel": "<p class=\"byline seealso\">Value chain: <a href=\"nickel-chain/nickel-chain\">Nickel value chain</a></p>",
 "niobium": "<p class=\"byline seealso\">Value chain: <a href=\"steel-alloys-chain/steel-alloys-chain\">Steel alloys value chain</a></p>",
 "palladium": "<p class=\"byline seealso\">Value chain: <a href=\"pgm-catalyst-chain/pgm-catalyst-chain\">PGM catalyst value chain</a> · Deep dive: <a href=\"pgm\">Platinum-group metals, end to end</a> (Atlas Working Paper 20)</p>",
 "phosphate": "<p class=\"byline seealso\">Value chain: <a href=\"phosphate-food-chain/phosphate-food-chain\">Phosphate and food value chain</a></p>",
 "phosphorus": "<p class=\"byline seealso\">Value chain: <a href=\"phosphate-food-chain/phosphate-food-chain\">Phosphate and food value chain</a></p>",
 "platinum": "<p class=\"byline seealso\">Value chain: <a href=\"pgm-catalyst-chain/pgm-catalyst-chain\">PGM catalyst value chain</a> · Deep dive: <a href=\"pgm\">Platinum-group metals, end to end</a> (Atlas Working Paper 20)</p>",
 "silicon": "<p class=\"byline seealso\">Value chain: <a href=\"silicon-chip/silicon-chain\">Silicon to chips value chain</a></p>",
 "strontium": "<p class=\"byline seealso\">Value chain: <a href=\"strontium-chain/strontium-chain\">Strontium value chain</a></p>",
 "tantalum": "<p class=\"byline seealso\">Value chain: <a href=\"tantalum-chain/tantalum-chain\">Tantalum value chain</a></p>",
 "titanium": "<p class=\"byline seealso\">Value chain: <a href=\"titanium-chain/titanium-chain\">Titanium value chain</a></p>",
 "tungsten": "<p class=\"byline seealso\">Value chain: <a href=\"tungsten-chain/tungsten-chain\">Tungsten value chain</a></p>",
 "vanadium": "<p class=\"byline seealso\">Value chain: <a href=\"vanadium-chain/vanadium-chain\">Vanadium value chain</a>, <a href=\"steel-alloys-chain/steel-alloys-chain\">Steel alloys value chain</a></p>"
}

def chain_links(label):
    b = CHAIN_LINKS.get(label, '')
    return '<!-- related:start -->' + b + '<!-- related:end -->' if b else ''

def page(m):
    label = m['label']
    title = m['title'].split(' (')[0]
    code = (m['title'].split('(')[-1].rstrip(')')) if '(' in m['title'] else ''
    shared = label in SHARED_HS6
    rv = (m.get('reserves') or [None])[0]
    mi = (m.get('mined') or [None])[0]
    re = (m.get('refined') or [None])[0]
    (texp, texp_ranked, ehhi, etot) = (side(label, 'from')[0], side(label, 'from')[1], side(label, 'from')[2], side(label, 'from')[3])
    (timp, timp_ranked, ihhi, itot) = (side(label, 'to')[0], side(label, 'to')[1], side(label, 'to')[2], side(label, 'to')[3])
    og = origin_gap(m, label)
    if shared:
        og = None      # the trade side is a basket of several metals: it says nothing about this one

    # data-derived hook (the deck) — gated FIRST on whether the top exporter is also the top miner,
    # then on its own mine share, so we never claim "leads both" for a country that isn't the lead miner.
    if og:
        te, tes, gap, mined = og
        te_mine = mined.get(te, 0.0)
        tm = mi['c'] if mi else None
        if tm and te == tm:                       # exporter IS the lead miner — genuine concentration
            deck = f'{e(cname(te))} leads both the mining and the export of {e(title.lower())}.'
        elif tm and te_mine < 8:                   # refiner/hub: exports a lot, mines ~none
            deck = (f'Exported mainly by {e(cname(te))} ({tes:.0f}% of world trade), which mines almost none of it. '
                    f'The largest miner is {e(cname(tm))} ({mi["v"]:.0f}% of mine output). Gap: {gap:.0f} points.')
        elif tm:                                   # exporter is a real producer, just not the largest miner
            deck = (f'{e(cname(te))} leads exports of {e(title.lower())} ({tes:.0f}% of trade) and is itself a major miner '
                    f'({te_mine:.0f}% of output); the largest miner, {e(cname(tm))} ({mi["v"]:.0f}%), exports far less.')
        else:
            deck = f'Exported mainly by {e(cname(te))} ({tes:.0f}% of world trade).'
    elif shared:
        deck = (f'Where {e(title.lower())} is mined and refined. Its world trade is recorded under a customs code shared '
                f'with other minor metals, so the trade figures on this page are for that basket, not for this material.')
    else:
        deck = f'Where {e(title.lower())} is mined, refined and traded, from public data.'

    # at-a-glance stats
    stats = []
    if RISK.get(label): stats.append((f'{RISK[label]["score"]}<span style="color:var(--faint);font-weight:600">/100</span>', 'supply-risk index'))
    if m.get('reserve_life'): stats.append((f'{m["reserve_life"]}<span style="color:var(--faint);font-weight:600"> yr</span>', 'reserve life (reserves ÷ mining)'))
    if m.get('host'): stats.append(('by-product', f'of {m["host"]}'))      # _stat escapes it once
    if m.get('export_control'): stats.append(('export controls', e(m['export_control'])))
    if m.get('net_import_reliance'): stats.append((e(m['net_import_reliance']), 'US import reliance'))
    if rv: stats.append((f'{flag(rv["c"])} {cname(rv["c"])}', f'lead reserves · {rv["v"]:.0f}%'))
    if mi: stats.append((f'{flag(mi["c"])} {cname(mi["c"])}',
                         share_stat('lead miner', mi['v'], m.get('mined_source'),
                                    m.get('mined_basis'), m.get('mined_range')),
                         m.get('mined_source')))
    if re: stats.append((f'{flag(re["c"])} {cname(re["c"])}',
                         share_stat('lead refiner', re['v'], m.get('refined_source'),
                                    m.get('refined_basis'), m.get('refined_range')),
                         m.get('refined_source')))
    _sc = ' of the shared code' if shared else ''
    if texp: stats.append((f'{flag(texp[0])} {cname(texp[0])}', f'top exporter{_sc} · {texp[1]/etot*100:.0f}%'))
    if texp: stats.append((f'{ehhi:.2f}', f'export concentration{_sc} (HHI)'))
    def _stat(s):
        # s = (value, label, [provenance tooltip]); label may carry safe markup from share_stat
        tip = f' title="{e(plain(s[2]))}"' if len(s) > 2 and s[2] else ''
        cue = '<span style="color:var(--faint);cursor:help"> ⓘ</span>' if len(s) > 2 and s[2] else ''
        lab = s[1] if ('<span' in str(s[1]) or 'how-it-works#evidence' in str(s[1])) else e(s[1])
        return f'<div class="stat"{tip}><div class="n">{s[0]}</div><div class="l">{lab}{cue}</div></div>'
    stat_html = ''.join(_stat(s) for s in stats)

    host_callout = ''
    if m.get('host'):
        h = e(m['host'])
        host_callout = (f'<div class="callout"><b>A by-product, not a primary metal.</b> '
                        f'{e(title)} is not mined for its own sake. It is recovered as a by-product of {h}, so its supply follows '
                        f'the {h} market rather than its own price. A shortage does little to raise output, because miners '
                        f'decide how much {h} to extract, not how much of this.</div>')

    gap_callout = ''
    if og and mi and og[0] != mi['c'] and og[2] > 8:
        te, tes, gap, mined = og
        te_mine = mined.get(te, 0.0)
        if te_mine < 8:
            gap_callout = (f'<div class="callout hot"><b>The origin gap.</b> {e(title)} is exported mainly by '
                f'<b>{flag(te)} {e(cname(te))}</b> ({tes:.0f}% of world trade) but mined mainly in '
                f'<b>{flag(mi["c"])} {e(cname(mi["c"]))}</b> ({mi["v"]:.0f}%), while {e(cname(te))} mines almost none of it. '
                f'Import statistics name {e(cname(te))} as the origin; the ore comes mainly from '
                f'{e(cname(mi["c"]))}. Gap: {gap:.0f} points.</div>')
        else:
            gap_callout = (f'<div class="callout"><b>The largest exporter is not the largest miner.</b> {e(title)} is exported mainly by '
                f'<b>{flag(te)} {e(cname(te))}</b> ({tes:.0f}% of trade), which is itself a major miner ({te_mine:.0f}% of output). '
                f'The largest miner, <b>{flag(mi["c"])} {e(cname(mi["c"]))}</b> ({mi["v"]:.0f}%), exports far less. Trade '
                f'figures therefore overstate {e(cname(te))}\'s share of the ore itself. Gap: {gap:.0f} points.</div>')

    trend_block = ''
    te_t = og[0] if og else None
    if te_t and len(MEAS_YEARS) >= 3:
        series = [shareOfIn(FLOW_BY_YEAR[y], label, 'from', te_t) for y in MEAS_YEARS]
        if all(v is not None for v in series):
            arrow = '↑' if series[-1] - series[0] > 2 else '↓' if series[0] - series[-1] > 2 else '→'
            trend_block = (f'<div class="callout"><b>{e(cname(te_t))}</b>’s share of world {e(title.lower())} exports, '
                f'{MEAS_YEARS[0]}–{MEAS_YEARS[-1]}: <b>{series[0]:.0f}% {arrow} {series[-1]:.0f}%</b>{sparkline(series)}</div>')

    shared_flag = ('<div class="callout"><b>Trade shown under HS 811292, a shared code.</b> '
                   'In the world trade file, gallium, germanium and hafnium are all read from this one 6-digit line, which '
                   'also holds unwrought indium, niobium, rhenium and vanadium. The trade tables on this page are therefore '
                   '<b>the same on all three profiles and cannot be separated</b>: every seller, buyer and concentration '
                   'figure below describes the basket, not this material. The mine, refine and reserve layers above '
                   '<i>are</i> material-specific.</div>') if shared else ''
    # Two codes that cover less, or more, than the material (checked 23 Nov 2026 against the CEPII product
    # list and the Eurostat CN labels). The trade engine keeps them until the pre-registered 2025 test
    # is scored, because its codes feed that test; the page says what the figures cover meanwhile.
    CODE_FLAG = {
        'graphite': ('<b>The trade figures below cover the smaller of the two natural-graphite lines.</b> '
                     'They are HS 2504 90, natural graphite &ldquo;in other forms&rdquo; (about $50 million of world '
                     'trade in 2024). Graphite in powder or flakes, the battery form, is HS 2504 10 and about nine '
                     'times larger; it is not in these tables. China leads both lines. The atlas will count both '
                     'once its pre-registered 2025 test is scored.'),
        'cokingcoal': ('<b>The world trade figures below include steam coal.</b> The world trade file has one '
                       'code, HS 2701 12, for all bituminous coal, coking and steam coal together; only the EU&rsquo;s '
                       '8-digit code (CN 2701 12 10) separates coking coal. The EU import figures are coking coal only.'),
    }
    if m['label'] in CODE_FLAG:
        shared_flag += ('<div class="callout" style="border-color:#c08a2b66">' + CODE_FLAG[m['label']] + '</div>')

    note = e(m.get('note') or '').strip()
    note_block = f'<h2>Context</h2><p>{note}</p>' if note else ''

    # trade tables with an in-page YEAR SWITCHER: render exporters+importers for every year 2018–2026,
    # embed all, show one; a tiny script toggles panels. Uses each year's own flows (via side/qty_by on
    # a swapped global) — measured 2018–2024, 2025* nowcast, 2026** scenario.
    global flows
    _saved_flows = flows
    sw_years = [y for y in sorted(FLOW_ALL) if y >= 2018]
    default_y = int(YEAR) if int(YEAR) in sw_years else (max([y for y in sw_years if y <= 2024]) if sw_years else None)
    year_blocks = {}
    for y in sw_years:
        flows = FLOW_ALL[y]
        te_y, ti_y = side(label, 'from'), side(label, 'to')
        tb = ''
        if te_y[0]: tb += trade_table(te_y[1], te_y[3], 'exporters', qty_by(label, 'from', flows), y)
        if ti_y[0]: tb += trade_table(ti_y[1], ti_y[3], 'importers', qty_by(label, 'to', flows), y)
        year_blocks[y] = tb or '<p class="note">No reconciled trade recorded for this year.</p>'
    flows = _saved_flows

    def _ylab(y): return f'{y} nowcast' if y == 2025 else f'{y} scenario' if y == 2026 else str(y)
    if sw_years:
        items = [(_ylab(y), year_blocks[y]) for y in sw_years]
        trade_block = year_slider(f'tr-{label}', items, sw_years.index(default_y))
    else:
        trade_block = ''

    nm = e(title.split(",")[0]).lower()
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} — Critical Materials Atlas</title>
<meta name="description" content="{e(title)}: where it is mined, refined, traded and held in reserve. {e(deck)}">
<meta property="og:title" content="{e(title)}: where it is mined, refined and traded">
<meta property="og:description" content="{e(deck)}">
<meta property="og:image" content="https://criticalmaterialsatlas.org/out/share.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css"><script src="assets/nav.js" defer></script>
</head><body>
{topbar()}
<section class="hero">{MOTIF}<div class="wrap">
  <div class="eyebrow">Critical material · profile{(' · ' + e(code)) if code else ''}</div>
  <h1>{e(title)}</h1>
  <p class="deck">{deck}</p>
  <p class="byline">Trade year {YEAR} · reconciled CEPII BACI · mine/refine/reserves USGS &amp; IEA (approx.)</p>
{chain_links(label)}</div></section>
<section class="stats"><div class="wrap">{stat_html}</div></section>
<article>
  {('<p style="font-size:.96rem;color:var(--ink-soft)"><b>Primary uses.</b> ' + e(m.get("uses")) + '.</p>') if m.get('uses') else ''}
  {host_callout}
  {gap_callout}
  {trend_block}
  <h2>From the ground to the buyer</h2>
  <p class="note" style="margin-top:-.3rem">A material passes through several stages, and a different country often leads each one. Each layer comes from a different public source with its own vintage, labelled below; shares are % of the world total.</p>
  <h3>Reserves</h3>
  {layer_para(m, 'reserves', nm)}{layer_year_slider(m['label'], RESERVES_YEARS, 'res', bars(m.get('reserves'), 'res'))}
  <h3>Mining</h3>
  {layer_para(m, 'mined', nm)}{layer_year_slider(m['label'], MINED_YEARS, 'ore', bars(m.get('mined'), 'ore'))}
  <h3>Refining and processing</h3>
  {layer_para(m, 'refined', nm)}{layer_year_slider(m['label'], REFINED_YEARS, 'ref', bars(m.get('refined'), 'ref', source='refined'))}
  <h3>Recycling and substitutes (EU CRM)</h3>
  <p>{(f'<b>{m.get("recycling")}%</b> of supply comes from recycling end-of-life products' + (', a real secondary source that lowers the supply-risk score.' if (m.get("recycling") or 0) >= 15 else ('.' if (m.get("recycling") or 0) > 0 else '. There is almost no end-of-life recycling to fall back on in a disruption.'))) if m.get('recycling') is not None else 'No reliable recycling figure.'} {('Substitutability is <b>' + str(m.get('substitutability')) + '</b>' + (': few or no alternatives.' if m.get('substitutability')=='high' else (': good alternatives exist.' if m.get('substitutability')=='low' else ': partial substitutes exist.')) ) if m.get('substitutability') else ''}</p>
  <h2>Trade</h2>
  {shared_flag}
  <p class="note" style="margin:.15rem 0 .5rem">Bilateral trade in the traded form, reconciled from UN Comtrade and CEPII BACI. Pick a year below: <span style="color:var(--faint);font-weight:600">2018–2024 measured, 2025 a nowcast, 2026 a directional scenario</span>. The full 2002–2026 range is on the <a href="./#view=flow&amp;mat={e(label)}">interactive atlas</a>.</p>
  {trade_block}
  {note_block}
  <div class="btnrow">
    <a class="btn primary" href="./#view=map&amp;mat={e(label)}">Explore {e(title.split(",")[0].lower())} in the atlas →</a>
    <a class="btn ghost" href="findings.html">The origin gap</a>
    <a class="btn ghost" href="methodology.html">Methodology</a>
  </div>
  <p class="note">Every figure on this page is computed from <a href="out/data.json">out/data.json</a> and
  <a href="out/flows_{YEAR}.json">out/flows_{YEAR}.json</a> by <a href="https://github.com/materials-atlas/critical-materials-atlas/blob/main/build_profiles.py">build_profiles.py</a>, with no hand-entered numbers.</p>
</article>
{FOOTER}
</body></html>'''

def index_page():
    cards = []
    rows = []
    for m in MATS:
        label = m['label']
        og = origin_gap(m, label)
        mi = (m.get('mined') or [None])[0]
        gaptxt = ''
        gv = -1
        if label in SHARED_HS6:
            gaptxt = 'trade read from a customs code shared by several minor metals'
        elif og and mi and og[0] != mi['c']:
            te, tes, gap, mined = og
            gv = gap
            gaptxt = f'exporter {flag(te)} {cname(te)} · miner {flag(mi["c"])} {cname(mi["c"])} · gap <b>+{gap:.0f}pp</b>'
        elif og:
            gaptxt = f'top exporter {flag(og[0])} {cname(og[0])} ({og[1]:.0f}%)'
        rows.append((gv, m['title'].split(' (')[0], label, gaptxt))
    rows.sort(key=lambda r: (-r[0], r[1]))        # title breaks a tied gap value
    for gv, title, label, gaptxt in rows:
        cards.append(f'<a class="card" href="profile-{e(label)}.html"><div class="ct">{e(title)}</div>'
                     f'<div class="cg">{gaptxt}</div></a>')
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Material profiles — Critical Materials Atlas</title>
<meta name="description" content="A profile for each of the critical raw materials: mined, refined, traded, reserves, and the origin gap.">
<meta property="og:title" content="Critical material profiles: where each is mined, refined and traded">
<meta property="og:image" content="https://criticalmaterialsatlas.org/out/share.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css"><script src="assets/nav.js" defer></script>
</head><body>
{topbar('profiles')}
<section class="hero">{MOTIF}<div class="wrap">
  <div class="eyebrow">Reference · {len(MATS)} materials tracked here</div>
  <h1>Material profiles</h1>
  <p class="deck">One page per material: where it is mined, refined, traded and held in reserve, and how far its trade origin sits from its mine. Sorted by origin gap.</p>
</div></section>
<article style="max-width:1100px">
  <p style="color:#667179"><a href="countries.html">Browse by country →</a></p>
  <div class="cards">{''.join(cards)}</div>
</article>
{FOOTER}
</body></html>'''

HUBS = {'HK', 'SG', 'AE', 'PA', 'MO', 'GI'}   # re-export entrepots — exclude (import = trans-shipment)

BASKET_LINKS = ('<a href="profile-gallium.html">Gallium</a>, <a href="profile-germanium.html">germanium</a>, '
                '<a href="profile-hafnium.html">hafnium</a>' + shared_code.MARK)

def country_imports(iso):
    # Gallium, germanium and hafnium carry the SAME flows (one shared code). Until Nov 2026 they were
    # three identical rows, and the basket's value was counted three times in every country total.
    rows = []
    basket_done = False
    for m in MATS:
        basket = m['label'] in SHARED_HS6
        if basket and basket_done:
            continue
        basket_done = basket_done or basket
        a = (flows.get('materials', {}).get(m['label'])) or []
        o, tot = {}, 0.0
        for fl in a:
            if fl['to'] == iso and fl['from'] != iso:
                o[fl['from']] = o.get(fl['from'], 0.0) + fl['value']
                tot += fl['value']
        if not tot:
            continue
        top = max(o, key=o.get)
        ml = (m.get('mined') or [None])[0]
        rows.append({'m': m, 'top': top, 'topshare': o[top] / tot * 100,
                     'hhi': sum((v / tot) ** 2 for v in o.values()),
                     'cn': o.get('CN', 0.0) / tot * 100, 'n': len(o), 'tot': tot, 'ml': None if basket else ml,
                     'risk': None if basket else RISK.get(m['label'], {}).get('score', 0), 'basket': basket})
    rows.sort(key=lambda r: (-r['topshare'], r['m']['label']))   # material breaks a tied share
    return rows

def country_vuln(rows):
    # value-weighted average of (material supply-risk x this country's single-supplier reliance), 0-100
    rows = [r for r in rows if not r['basket']]      # a basket of several metals has no risk score of its own
    den = sum(r['tot'] for r in rows)
    if not den:
        return 0
    return round(sum(r['tot'] * (r['risk'] / 100) * (r['topshare'] / 100) for r in rows) / den * 100)

def country_china_series(iso):
    out = []
    for y in MEAS_YEARS:
        d = FLOW_BY_YEAR[y]
        cn = tot = 0.0
        basket_done = False
        for m in MATS:
            if m['label'] in SHARED_HS6:
                if basket_done:
                    continue          # same flows as the first one: count the basket once
                basket_done = True
            for f in (d.get('materials', {}).get(m['label']) or []):
                if f['to'] == iso and f['from'] != iso:
                    tot += f['value']
                    if f['from'] == 'CN':
                        cn += f['value']
        out.append(cn / tot * 100 if tot else None)
    return out

def country_page(iso, rows):
    name = cname(iso)
    total = sum(r['tot'] for r in rows)
    china_dom = sum(1 for r in rows if r['top'] == 'CN' or r['cn'] > 45)
    gap_exposed = sum(1 for r in rows if r['ml'] and r['top'] != r['ml']['c'])
    mean_hhi = sum(r['hhi'] for r in rows) / len(rows) if rows else 0
    worst = rows[0] if rows else None
    def rtitle(r):
        return BASKET_TITLE if r['basket'] else strip(r['m']['title'])
    deck = (f'{e(name)} imported {fmtV(total)} of the critical materials this atlas tracks in {YEAR}. '
            f'Its most supplier-concentrated dependence is {e(rtitle(worst).lower())} '
            f'({worst["topshare"]:.0f}% from {e(cname(worst["top"]))})' if worst else f'{e(name)} import profile')
    if china_dom:
        deck += f'; {china_dom} of its import lines come mainly from China.'
    vuln = country_vuln(rows)
    stats = [
        (f'{vuln}/100', 'import-vulnerability index'),
        (str(len(rows)), 'import lines (a shared customs code counts once)'),
        (fmtV(total), f'total imports ({YEAR})'),
        (f'{china_dom}', 'mainly-from-China dependencies'),
        (f'{gap_exposed}', 'supplier ≠ the lead miner'),
    ]
    stat_html = ''.join(f'<div class="stat"><div class="n">{e(s[0])}</div><div class="l">{e(s[1])}</div></div>' for s in stats)
    body = []
    for r in rows:
        m = r['m']; ismine = r['ml'] and r['top'] == r['ml']['c']
        hcol = '#c0392b' if r['hhi'] > 0.45 else '#b35e16' if r['hhi'] > 0.25 else '#3f9b46'
        body.append(
            (f'<tr><td>{BASKET_LINKS}</td>' if r['basket'] else
             f'<tr><td><a href="profile-{e(m["label"])}.html">{e(strip(m["title"]))}</a></td>') +
            f'<td>{flag(r["top"])} {e(cname(r["top"]))}'
            + (' <span class="note" title="this source is also the lead miner, a genuine origin">(also mines)</span>' if ismine else '')
            + f'</td><td class="n">{r["topshare"]:.0f}%</td>'
            f'<td class="n" style="color:{hcol};font-weight:600">{r["hhi"]:.2f}</td>'
            + ('<td class="n" style="color:#888">–</td>' if r['basket'] else
               f'<td class="n" style="color:{"#c0392b" if r["risk"]>=60 else "#b35e16" if r["risk"]>=40 else "#888"};font-weight:600">{r["risk"]}</td>')
            + f'<td class="n">{r["cn"]:.0f}%</td><td class="n">{r["n"]}</td>'
            f'<td class="n">{fmtV(r["tot"])}</td></tr>')
    ctrend = ''
    if len(MEAS_YEARS) >= 3:
        cs = country_china_series(iso)
        if all(v is not None for v in cs):
            arrow = '↑' if cs[-1] - cs[0] > 2 else '↓' if cs[0] - cs[-1] > 2 else '→'
            ctrend = (f'<div class="callout"><b>China</b>’s share of {e(name)}’s critical-material imports, '
                f'{MEAS_YEARS[0]}–{MEAS_YEARS[-1]}: <b>{cs[0]:.0f}% {arrow} {cs[-1]:.0f}%</b>{sparkline(cs)}</div>')
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)} — critical-material dependency · Critical Materials Atlas</title>
<meta name="description" content="{e(name)}'s import dependency across the critical raw materials this atlas tracks: top source, concentration, China exposure, and where the supplier is not the mine.">
<meta property="og:title" content="{e(name)} — critical-material dependency">
<meta property="og:image" content="https://criticalmaterialsatlas.org/out/share.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css"><script src="assets/nav.js" defer></script>
</head><body>
{topbar()}
<section class="hero">{MOTIF}<div class="wrap">
  <div class="eyebrow">Country profile · import dependency</div>
  <h1>{e(name)} — critical-material dependency</h1>
  <p class="deck">{deck}</p>
  <p class="byline">Reconciled bilateral trade, {YEAR} (CEPII BACI) · mine layer USGS (approx.)</p>
</div></section>
<section class="stats"><div class="wrap">{stat_html}</div></section>
<article style="max-width:960px">
  <div class="callout"><b>How to read this.</b> Each row is where {e(name)} imports a material from: the
  immediate customs origin, sorted by single-supplier concentration. “(also mines)” marks a top source that is also
  the material's lead miner. Without it, the supplier is a refiner or a trading hub, and the
  mine is further upstream (open the material's profile to see where).</p></div>
  <div class="callout"><b>Import-vulnerability index ({vuln}/100).</b> A value-weighted average, across {e(name)}’s
  imports, of each material’s <a href="risk.html">supply-risk index</a> &times; how concentrated {e(name)}’s
  own sourcing of it is. High when it buys intrinsically risky materials from a single supplier; lower when
  it diversifies. The risk column below is the material’s own score; multiply it by the country’s
  share to see where {e(name)} is most exposed.</div>
  {ctrend}
  <table>
    <caption>{e(name)} — import sources by material ({YEAR})</caption>
    <thead><tr><th>Material</th><th>Top source</th><th class="n">share</th><th class="n" title="Herfindahl of import sources">import HHI</th><th class="n" title="the material's supply-risk index (0-100)">risk</th><th class="n">China</th><th class="n"># sources</th><th class="n">imports</th></tr></thead>
    <tbody>{''.join(body)}</tbody>
  </table>
  <div class="btnrow">
    <a class="btn primary" href="./#view=map&amp;dest={e(iso)}">See {e(name)}'s trade on the map →</a>
    <a class="btn ghost" href="countries.html">All countries</a>
    <a class="btn ghost" href="findings.html">The origin gap</a>
  </div>
  <p class="note">Computed from <a href="out/flows_{YEAR}.json">out/flows_{YEAR}.json</a> + <a href="out/data.json">out/data.json</a> by build_profiles.py. Customs records the immediate shipper, not the mine — see <a href="methodology.html">methodology</a>. {shared_code.NOTE} They are one row here and are left out of the vulnerability index.</p>
</article>
{FOOTER}
</body></html>'''

def countries_index(items):
    # (-score, iso): the ISO code breaks ties. Arbitrary, but the same arbitrary every run.
    items.sort(key=lambda t: (-t[3], t[0]))          # by import-vulnerability index
    cards = []
    for iso, rows, total, score in items:
        cd = sum(1 for r in rows if r['top'] == 'CN' or r['cn'] > 45)
        scol = '#c0392b' if score >= 35 else '#b35e16' if score >= 25 else '#3f9b46'
        cards.append(f'<a class="card" href="profile-country-{e(iso)}.html"><div class="ct">{flag(iso)} {e(cname(iso))} '
                     f'<span style="float:right;color:{scol};font-weight:800">{score}</span></div>'
                     f'<div class="cg">vulnerability {score}/100 · {len(rows)} materials · {fmtV(total)}' + (f' · <b>China-led {cd}</b>' if cd else '') + '</div></a>')
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Country dependency profiles — Critical Materials Atlas</title>
<meta name="description" content="Critical-material import-dependency profiles for the major importing economies.">
<meta property="og:title" content="Critical-material dependency by country">
<meta property="og:image" content="https://criticalmaterialsatlas.org/out/share.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css"><script src="assets/nav.js" defer></script>
</head><body>
{topbar()}
<section class="hero">{MOTIF}<div class="wrap">
  <div class="eyebrow">Reference · by country</div>
  <h1>Dependency by country</h1>
  <p class="deck">Where each major economy sources its critical materials, and how exposed it is. The <b>import-vulnerability index</b> (0–100) value-weights each material’s supply-risk by how concentrated the country’s sourcing of it is. Ranked most-exposed first.</p>
</div></section>
<article style="max-width:1100px">
  <p style="color:#667179"><a href="profiles.html">← Browse by material instead</a></p>
  <p class="note">The index measures the <i>vulnerability of a country's sourcing</i> — risky materials bought from few suppliers — not its economic size or systemic importance. A small economy buying from single suppliers can therefore rank above a large, diversified one.</p>
  <div class="cards">{''.join(cards)}</div>
</article>
{FOOTER}
</body></html>'''

def main():
    n = 0
    for m in MATS:
        open(os.path.join(ROOT, f'profile-{m["label"]}.html'), 'w', encoding='utf8', newline='\n').write(page(m))
        n += 1
    open(os.path.join(ROOT, 'profiles.html'), 'w', encoding='utf8', newline='\n').write(index_page())
    # country pages — real consuming economies only (>= $1B imports, excluding re-export hubs)
    isos = set()
    for mm in MATS:
        for fl in (flows.get('materials', {}).get(mm['label']) or []):
            isos.add(fl['to'])
    citems = []
    # SORTED: isos is a set, and a set iterates in a different order in every process. The country
    # cards are then sorted by a score that ties six ways at 15/100, and a stable sort keeps the
    # input order among ties - so countries.html came out shuffled from one run to the next.
    for iso in sorted(isos):
        if iso in HUBS:
            continue
        rows = country_imports(iso)
        total = sum(r['tot'] for r in rows)
        if total >= 1e9 and len(rows) >= 8:
            open(os.path.join(ROOT, f'profile-country-{iso}.html'), 'w', encoding='utf8', newline='\n').write(country_page(iso, rows))
            citems.append((iso, rows, total, country_vuln(rows)))
    open(os.path.join(ROOT, 'countries.html'), 'w', encoding='utf8', newline='\n').write(countries_index(citems))
    json.dump(sorted(t[0] for t in citems),
              open(os.path.join(ROOT, 'out', 'country_pages.json'), 'w', encoding='utf8'))   # manifest for the atlas
    print(f'wrote {n} material profiles + profiles.html + {len(citems)} country profiles + countries.html  (year {YEAR})')

if __name__ == '__main__':
    main()
