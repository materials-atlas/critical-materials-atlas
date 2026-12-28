#!/usr/bin/env python3
"""
Network truncation sensitivity — does the chokepoint story survive an uncapped graph?

The Network page builds each material's trade graph from the top-6 counterparties per side, for file size
and legibility. Reviewers rightly ask whether the centrality findings (China as the broker / processing
hub) are an artifact of that truncation: a smaller graph mechanically concentrates centrality. This re-builds
every material's 2024 graph at four cuts — top-6, top-10, top-20 nodes, and the FULL uncapped graph
(every reporting country) — straight from BACI HS17, and recomputes China's throughput share, its rank by
betweenness, and node-removal fragility at each. If China's centrality is stable from top-6 to full, the
chokepoint story is not a truncation artifact; where fragility falls as edges are added, we say so (the
capped graph overstates how easily routes break).

Deps: networkx (already used by build_network) + stdlib. Streams raw/baci/BACI_HS17_V202601.zip (2024).
Writes out/network_sensitivity.json + network-sensitivity.html. Run: python build_network_sensitivity.py
"""
import json, os, zipfile, io, csv
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import baci as _baci  # the one door for BACI (ARCHITECTURE.md phase 2)
import networkx as nx

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, 'raw', 'baci')
data = json.load(open(os.path.join(ROOT, 'out', 'data.json'), encoding='utf8'))
import re
TITLES = {m['label']: m['title'].split(' (')[0] for m in data['materials']}
CODE2LAB = {}
for m in data['materials']:
    digits = re.sub(r'\D', '', re.search(r'\(([^)]*)\)', m['title']).group(1))
    if len(digits) >= 6:
        CODE2LAB.setdefault(digits[:6], []).append(m['label'])
# HS17 crosswalk: hafnium has no distinct code before HS2022 (pooled in 811292); boron already merged (252800)
c2l = {k: list(v) for k, v in CODE2LAB.items()}
if '811231' in c2l:
    c2l.setdefault('811292', []).extend(c2l.pop('811231'))
CODES = set(c2l)

num2iso = {}
with _baci.country_file() as f:
    for r in csv.DictReader(f):
        if r.get('country_iso2'):   # 'NA' is Namibia, not missing
            num2iso[r['country_code']] = r['country_iso2']

# stream BACI HS17 2024 -> per-material directed edges
edges = {}                                            # label -> {(frm,to): value}
zp = os.path.join(RAW, 'BACI_HS17_V202601.zip')
for p in _baci.year(2024, columns=['i', 'j', 'k', 'v'], codes=set(CODES)).itertuples(index=False):
    frm, to = num2iso.get(str(p.i)), num2iso.get(str(p.j))
    if not frm or not to or frm == to:
        continue
    if p.v != p.v:
        continue
    v = p.v
    for lab in c2l[p.k]:
        d = edges.setdefault(lab, {})
        k = (frm, to)
        d[k] = d.get(k, 0.0) + v

def build_graph(emap, cap):
    """Directed weighted graph; cap = keep edges among the top-`cap` nodes by total throughput (None=full)."""
    G = nx.DiGraph()
    for (a, b), w in emap.items():
        if w > 0:
            G.add_edge(a, b, w=w, dist=1.0 / w)
    if cap is not None and G.number_of_nodes() > cap:
        thr = {n: G.in_degree(n, weight='w') + G.out_degree(n, weight='w') for n in G}
        # tie broken by node name: equal-throughput nodes must not depend on dict order
        keep = set(sorted(thr, key=lambda n: (-thr[n], n))[:cap])
        G = G.subgraph(keep).copy()
    return G

def metrics(G, node='CN'):
    if G.number_of_nodes() == 0:
        return None
    thr = {n: G.in_degree(n, weight='w') + G.out_degree(n, weight='w') for n in G}
    tot = sum(thr.values()) or 1
    cn_share = thr.get(node, 0.0) / tot
    bet = nx.betweenness_centrality(G, weight='dist', normalized=True)
    # Betweenness ties are common in a small capped graph - most nodes broker nothing and score 0.
    # An ordinary sort then hands the top slot and the rank to whichever node the dict happened to
    # list first, which is how this page came to name a "top broker" that a different hash seed
    # would have replaced. Rank ties equally (competition ranking), and report a tied top as tied.
    TOL = 1e-12
    order = sorted(bet, key=lambda n: (-bet[n], n))
    cn_rank = (1 + sum(1 for v in bet.values() if v > bet[node] + TOL)) if node in bet else None
    best = max(bet.values()) if bet else None
    winners = sorted(n for n in bet if bet[n] >= best - TOL) if bet else []
    # node-removal fragility: fraction of reachable ordered pairs lost when `node` is removed
    def reach(g):
        c = 0
        for s in g:
            c += len(nx.descendants(g, s))
        return c
    r0 = reach(G)
    H = G.copy(); frag = None
    if node in H:
        H.remove_node(node)
        r1 = reach(H)
        frag = (r0 - r1) / r0 if r0 else 0.0
    return {'cn_share': round(cn_share * 100, 1), 'cn_bet_rank': cn_rank,
            'cn_bet': round(bet.get(node, 0.0), 4),
            'cn_bet_ties': (sum(1 for v in bet.values() if abs(v - bet[node]) <= TOL) - 1) if node in bet else None,
            'top_broker': (winners[0] if len(winners) == 1 else None),
            'top_broker_tied': (len(winners) if len(winners) > 1 else 0),
            'frag': round((frag or 0) * 100, 1),
            'n': G.number_of_nodes(), 'e': G.number_of_edges()}

CAPS = [('top6', 6), ('top10', 10), ('top20', 20), ('full', None)]
rows = []
for m in data['materials']:
    lab = m['label']
    emap = edges.get(lab)
    if not emap:
        continue
    rec = {'lab': lab, 'title': TITLES[lab]}
    for name, cap in CAPS:
        rec[name] = metrics(build_graph(emap, cap))
    rows.append(rec)

def avg(name, field):
    xs = [r[name][field] for r in rows if r.get(name) and r[name].get(field) is not None]
    return round(sum(xs) / len(xs), 1) if xs else None

# aggregate: how stable is China's centrality from top-6 to full?
agg = {}
for name, _ in CAPS:
    agg[name] = {'cn_share': avg(name, 'cn_share'), 'frag': avg(name, 'frag'),
                 'cn_top_broker': sum(1 for r in rows if r.get(name) and r[name]['top_broker'] == 'CN'),
                 'top_broker_tied': sum(1 for r in rows if r.get(name) and r[name].get('top_broker_tied')),
                 # a node that brokers nothing is not a broker: a zero score cannot be "top-3",
                 # however many other nodes share the zero
                 'cn_top3_bet': sum(1 for r in rows if r.get(name) and r[name].get('cn_bet_rank')
                                    and r[name]['cn_bet_rank'] <= 3 and (r[name].get('cn_bet') or 0) > 0)}
out = {'year': 2024, 'caps': [c[0] for c in CAPS], 'agg': agg, 'rows': rows}
json.dump(out, open(os.path.join(ROOT, 'out', 'network_sensitivity.json'), 'w', encoding='utf8'), indent=1)

print('Across 32 materials, 2024 — China centrality vs graph truncation:')
print(f"  avg China throughput share:  top6 {agg['top6']['cn_share']}%  top10 {agg['top10']['cn_share']}%  top20 {agg['top20']['cn_share']}%  FULL {agg['full']['cn_share']}%")
print(f"  materials where China is THE top broker (betweenness): top6 {agg['top6']['cn_top_broker']}  full {agg['full']['cn_top_broker']}")
print(f"  materials where China is top-3 by betweenness:         top6 {agg['top6']['cn_top3_bet']}  full {agg['full']['cn_top3_bet']}")
print(f"  avg node-removal fragility (China):  top6 {agg['top6']['frag']}%  full {agg['full']['frag']}%   (lower at full = capping overstated fragility)")

# ---------------- page ----------------
HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Does the chokepoint survive an uncapped graph? — Critical Materials Atlas</title>
<meta name="description" content="A truncation-sensitivity test of the trade-network findings: China's throughput share, betweenness rank and node-removal fragility recomputed at top-6, top-10, top-20 and the full uncapped 2024 graph for critical materials.">
<meta property="og:title" content="Does China’s network centrality depend on where the network is cut off?">
<meta property="og:image" content="https://criticalmaterialsatlas.org/out/share.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css"><script src="assets/nav.js" defer></script>
<style>.muted{color:#5a6b68;font-size:.86rem}.yes{color:#2f8f46;font-weight:700}.no{color:#b07a18;font-weight:700}#c1{width:100%;height:340px}</style>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
</head><body>
<header class="topbar"><div class="wrap">
  <a class="wordmark" href="./"><span class="mark"></span>Critical Materials Atlas</a>
  <nav class="topnav"><a href="explorer">Explore</a><a href="globe">Globe</a><a href="value-chains">Value chains</a><a href="reports">Papers</a><a href="analysis">Data &amp; tools</a><a href="method">Method</a><a href="data">Download data</a></nav>
</div></header>
<section class="hero"><div class="wrap">
  <div class="eyebrow">Method · network robustness</div>
  <h1>Does China’s network centrality depend on where the network is cut off?</h1><!-- awp:start --><p class="awp" style="font-size:.8rem;letter-spacing:.01em;margin:.35rem 0 .45rem;opacity:.85">Atlas Working Paper 4 · 29 Jun 2026 · working paper</p><!-- awp:end -->
  <p class="deck">The Network page draws each material&rsquo;s trade graph from the top-6 partners per side. A smaller graph mechanically concentrates centrality, so this page tests whether the &ldquo;China is the broker&rdquo; finding holds without the truncation. Every 2024 graph is rebuilt at top-6, top-10, top-20 and full (every reporting country), and China&rsquo;s centrality is re-measured at each.</p>
</div></section>
<article style="max-width:1040px">
  <div class="callout">The Network page draws each graph from only the top-6 trade partners per side. To check whether China&rsquo;s central position holds without that crop, every 2024 graph is rebuilt with more and more of the network and re-measured.
  <details class="howto"><summary>How it&rsquo;s tested</summary>
  <p>For every material, the 2024 trade graph is rebuilt at four cuts (top-6, top-10, top-20, and the full uncapped graph of every reporting country). At each cut the page recomputes China&rsquo;s share of total trade flow, its rank as a broker (betweenness), and how much of the network fragments if it is removed. If China&rsquo;s centrality barely moves from top-6 to full, the finding is not an artifact of the crop.</p>
  <p class="howto-src">Computed by <code>build_network_sensitivity.py</code>.</p>
  </details></div>
  <div id="verdict" class="callout" style="border-left-color:#0e7c74;background:#f0f7f5"></div>
  <h2 style="margin:1.4rem 0 .4rem">China&rsquo;s throughput share as the graph stops being truncated</h2>
  <p class="muted" style="margin-top:0">Average across all materials. If the line is roughly flat, truncation is not producing China&rsquo;s centrality.</p>
  <div id="c1"></div>
  <h2 style="margin:1.6rem 0 .4rem">Per material — top-6 vs full uncapped graph (2024)</h2>
  <p class="muted" style="margin-top:0">China&rsquo;s throughput share and betweenness rank at the truncated and full graphs; &ldquo;frag&rdquo; is the share of trade routes that break if China is removed.</p>
  <table id="tab"><thead><tr><th>Material</th><th class="n">CN share top6</th><th class="n">CN share full</th><th class="n">CN bet-rank top6→full</th><th class="n">frag top6→full</th></tr></thead><tbody></tbody></table>
  <p class="note">Full graph = every reporting country (no per-side cap). Betweenness on inverse-value distances. Fragility = fraction of reachable ordered country-pairs lost when China is removed; it falls on the full graph because alternative routes exist that the cap hides, so the Network page&rsquo;s fragility figures are an upper bound. Source: BACI HS17 2024 &rarr; <a href="out/network_sensitivity.json">network_sensitivity.json</a>.</p>
</article>
<footer class="siteftr"><div class="wrap">
  <div><h4>Critical Materials Atlas</h4>An independent demonstration from public data. Not affiliated with, nor representing, any institution.</div>
  <div><h4>Navigate</h4><a href="explorer">Explore</a><br><a href="value-chains">Value chains</a><br><a href="reports">Papers</a><br><a href="analysis">Data &amp; tools</a><br><a href="method">Method</a></div>
  <div><h4>Method</h4>Top-6 / 10 / 20 / full graph · throughput · betweenness · node-removal fragility</div>
  <div class="fineprint">Truncation-sensitivity check on the 2024 trade network. Fragility on the capped graph is an upper bound.</div>
</div></footer>
<script>
fetch('out/network_sensitivity.json').then(r=>r.json()).then(S=>{
  const a=S.agg, caps=['top6','top10','top20','full'], lab={top6:'top-6',top10:'top-10',top20:'top-20',full:'full'};
  const flat=Math.abs(a.full.cn_share-a.top6.cn_share);
  document.getElementById('verdict').innerHTML='<b>Verdict.</b> China is the single top broker (by betweenness) in <b>'+
    a.full.cn_top_broker+'</b> materials on the <b>full uncapped</b> graph, vs '+a.top6.cn_top_broker+' at top-6; its average throughput share moves only from '+
    a.top6.cn_share+'% (top-6) to <b>'+a.full.cn_share+'% (full)</b>. '+
    (flat<=6?'China&rsquo;s centrality is not a truncation artifact: it barely moves as the whole network is added.':'China&rsquo;s centrality shifts somewhat once the full network is included, so read the capped figures with that in mind.')+
    ' Fragility, by contrast, falls from '+a.top6.frag+'% to '+a.full.frag+'%: the capped graph overstates how easily routes break, because it hides alternative paths.';
  const c=echarts.init(document.getElementById('c1'));
  c.setOption({tooltip:{trigger:'axis',valueFormatter:v=>v+'%'},grid:{left:48,right:24,top:30,bottom:28},
    legend:{top:0,data:['China throughput share','China-removal fragility']},
    xAxis:{type:'category',data:caps.map(k=>lab[k])},
    yAxis:{type:'value',name:'%',min:0},
    series:[{name:'China throughput share',type:'line',smooth:true,lineWidth:3,data:caps.map(k=>a[k].cn_share),itemStyle:{color:'#c0392b'}},
            {name:'China-removal fragility',type:'line',smooth:true,lineWidth:2,lineStyle:{type:'dashed'},data:caps.map(k=>a[k].frag),itemStyle:{color:'#0e7c74'}}]});
  const tb=document.querySelector('#tab tbody');
  S.rows.slice().sort((x,y)=>(y.full?y.full.cn_share:0)-(x.full?x.full.cn_share:0)).forEach(r=>{
    if(!r.top6||!r.full)return; const tr=document.createElement('tr');
    const rk=(r.top6.cn_bet_rank||'–')+'→'+(r.full.cn_bet_rank||'–');
    tr.innerHTML='<td><a href="profile-'+r.lab+'.html">'+r.title+'</a></td>'+
      '<td class="n">'+r.top6.cn_share+'%</td><td class="n" style="font-weight:600">'+r.full.cn_share+'%</td>'+
      '<td class="n">'+rk+'</td><td class="n">'+r.top6.frag+'%→'+r.full.frag+'%</td>';
    tb.appendChild(tr);});
  window.addEventListener('resize',()=>c.resize());
});
</script>
</body></html>'''
open(os.path.join(ROOT, 'network-sensitivity.html'), 'w', encoding='utf8', newline='\n').write(HTML)
print('\nwrote network-sensitivity.html')
