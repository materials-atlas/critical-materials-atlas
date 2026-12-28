#!/usr/bin/env python3
"""
Demand arm — where the pull comes from, and the squeeze when it meets supply that can't respond.

The atlas has been supply-side throughout. This opens the demand side: for each material, the principal
end-use sectors, the share of demand tied to clean-energy / electrification technology, and a forward
demand-growth outlook to ~2040 (grounded in IEA Global Critical Minerals Outlook 2024 + USGS end-use).

Then the synthesis that makes the demand arm worth building here: cross projected demand growth with the
supply-structure arm's companionality. Two very different pressures fall out —
  * demand-driven (bottom-right): surging demand, but supply CAN respond (lithium, graphite) — a speed/
    geography problem, solvable with mines and money;
  * structural squeeze (top-right): surging demand AND by-product-locked supply that can't scale to its own
    price (gallium, germanium, cobalt, rare-earth magnets) — the genuinely hard cases.
squeeze = (min(demand_growth,8)/8) x (companionality/100) x 100. Public data; deterministic.
Run: python build_demand.py
"""
import json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(ROOT, 'out', 'data.json'), encoding='utf8'))
comp = json.load(open(os.path.join(ROOT, 'out', 'companionality.json'), encoding='utf8'))
CO = {r['label']: r for r in comp['rows']}
TITLE = {m['label']: CO.get(m['label'], {}).get('title', m['title'].split(' (')[0]) for m in data['materials']}

# ---- IEA scenario bands: real, computed g per scenario where the IEA publishes a TOTAL-demand series ----
# g is a forward DEMAND MULTIPLE, which is scenario-dependent by construction — quoting one number hides that.
# The IEA Critical Minerals Dataset (CC BY 4.0) gives total demand by mineral under STEPS / APS / NZE, so for
# the minerals it covers we COMPUTE g = total demand 2040 / 2024 in each scenario and carry the whole band
# (STEPS = low, APS = central, NZE = high) instead of a curated point. Only 6 minerals have a total-demand
# series; sheet 3.2 covers ~37 but clean-tech demand only (a different metric), so it is not used for g.
from evidence import headline
import iea_cube   # IEA demand from the published cube (replaces the hand-derived iea_demand_*.csv)
IEA_G = {}
for _r in iea_cube.demand_scenarios():
    IEA_G[_r['material']] = {'low': _r['g_steps'], 'central': _r['g_aps'],
                             'high': _r['g_nze'], 'base_2024': _r['base_2024']}

# ---- bottom-up: WHICH technology pulls each metal (IEA demand by technology, 2024 vs APS-2040) ----
# A demand multiple says how much more; it doesn't say what is doing the pulling. The IEA breaks demand down by
# end-use technology, so we can decompose the growth: biggest use by 2040, and the technology adding the most
# absolute demand between 2024 and 2040 (the growth driver). This is the dMFA question answered with the
# modeller's own output rather than us rebuilding their model with worse inputs.
IEA_TECH = {}
for _r in iea_cube.demand_by_tech():
    IEA_TECH.setdefault(_r['material'], []).append(
        {'tech': _r['technology'], 'd2024': _r['d2024'], 'd2040': _r['d2040_aps']})
TECH_BREAKDOWN = []
for _m, _ts in IEA_TECH.items():
    _tot40 = sum(t['d2040'] for t in _ts) or 1.0
    _clean = [t for t in _ts if t['tech'].lower() != 'other uses']
    _drv = max(_ts, key=lambda t: t['d2040'] - t['d2024'])
    _top = max(_ts, key=lambda t: t['d2040'])
    TECH_BREAKDOWN.append({
        'material': _m,
        'techs': sorted([{'tech': t['tech'], 'pct_2040': round(100 * t['d2040'] / _tot40, 1),
                          'delta': round(t['d2040'] - t['d2024'], 1)} for t in _ts],
                        key=lambda d: -d['pct_2040']),
        'top_use': _top['tech'], 'top_use_pct': round(100 * _top['d2040'] / _tot40),
        'driver': _drv['tech'], 'driver_delta': round(_drv['d2040'] - _drv['d2024'], 1),
        'driver_share_of_growth': round(100 * (_drv['d2040'] - _drv['d2024']) /
                                        max(sum(max(0, t['d2040'] - t['d2024']) for t in _ts), 1e-9)),
        'cleantech_pct_2040': round(100 * sum(t['d2040'] for t in _clean) / _tot40),
    })
TECH_BREAKDOWN.sort(key=lambda d: -d['cleantech_pct_2040'])

# label -> (sectors, clean_energy_pct, demand_growth_2040 multiple, outlook)
# g curated from IEA Global Critical Minerals Outlook + USGS 2024 end-uses (round figures for a fuzzy forward
# quantity) — but OVERRIDDEN by the computed IEA scenario band above wherever available.
DEM = {
    'lithium':   (['EV & grid batteries', 'ceramics/glass'], 85, 8.0, 'very high'),
    'graphite':  (['EV battery anodes', 'steel recarburising', 'refractories'], 60, 4.5, 'very high'),
    'magnets':   (['EV traction motors', 'wind turbines', 'electronics'], 55, 3.5, 'high'),
    'cobalt':    (['EV batteries', 'superalloys', 'catalysts'], 45, 2.5, 'high'),
    'gallium':   (['semiconductors (GaN/GaAs)', 'LEDs', 'solar & radar'], 40, 2.5, 'high'),
    'silicon':   (['solar PV (polysilicon)', 'semiconductors', 'Al alloys'], 35, 2.2, 'high'),
    'nickel':    (['stainless steel', 'EV batteries', 'alloys'], 20, 2.0, 'high'),
    'germanium': (['fibre optics', 'IR optics', 'solar & electronics'], 25, 2.0, 'high'),
    'vanadium':  (['steel alloying', 'redox-flow grid batteries'], 15, 2.0, 'high'),
    'copper':    (['electrical wiring & grid', 'EVs', 'construction'], 25, 1.7, 'moderate'),
    'bauxite':   (['aluminium — transport, grid, packaging'], 15, 1.9, 'moderate'),
    'platinum':  (['autocatalysts', 'H2 electrolysers/fuel cells'], 25, 1.9, 'moderate'),
    'fluorspar': (['HF & refrigerants', 'Li-ion electrolyte (LiPF6)', 'Al/steel flux'], 20, 1.8, 'moderate'),
    'antimony':  (['flame retardants', 'PV glass clarifier', 'batteries/defence'], 20, 1.8, 'moderate'),
    'boron':     (['borosilicate glass', 'NdFeB magnet binder', 'fertiliser'], 25, 1.8, 'moderate'),
    'niobium':   (['HSLA steel microalloying', 'superalloys'], 10, 1.8, 'moderate'),
    'magnesium': (['aluminium alloys', 'auto lightweighting', 'die-casting'], 15, 1.8, 'moderate'),
    'manganese': (['steel', 'EV batteries (NMC/LMFP)'], 12, 1.7, 'moderate'),
    'titanium':  (['aerospace alloys', 'TiO2 pigment', 'medical'], 10, 1.7, 'moderate'),
    'tantalum':  (['capacitors (electronics)', 'superalloys', 'medical'], 15, 1.7, 'moderate'),
    'tungsten':  (['cemented-carbide tooling', 'alloys', 'electronics'], 10, 1.6, 'moderate'),
    'helium':    (['MRI/cryogenics', 'semiconductors', 'fibre & aerospace'], 10, 1.6, 'moderate'),
    'hafnium':   (['jet-engine superalloys', 'high-k semiconductors', 'nuclear'], 10, 1.7, 'moderate'),
    'beryllium': (['defence/aerospace alloys', 'electronics', 'telecom'], 5, 1.4, 'moderate'),
    'phosphate': (['fertiliser', 'LFP batteries'], 8, 1.4, 'moderate'),
    'phosphorus':(['fertiliser', 'chemicals', 'LFP'], 8, 1.4, 'moderate'),
    'strontium': (['ferrite magnets', 'glass', 'pyrotechnics'], 15, 1.4, 'low'),
    'arsenic':   (['GaAs semiconductors', 'alloys', 'wood preserv. (declining)'], 15, 1.2, 'low'),
    'feldspar':  (['glass', 'ceramics'], 2, 1.2, 'low'),
    'baryte':    (['oil & gas drilling mud', 'chemicals'], 2, 1.1, 'low'),
    'cokingcoal':(['steelmaking (blast furnace)'], 0, 0.8, 'low'),
}

def outlook_rank(o): return {'very high': 3, 'high': 2, 'moderate': 1, 'low': 0}[o]

rows = []
for m in data['materials']:
    lab = m['label']
    if lab not in DEM:
        continue
    sectors, ce, g_curated, outlook = DEM[lab]
    c = CO.get(lab, {})
    cp = c.get('companionality_pct', 0)
    band = IEA_G.get(lab)
    # computed IEA scenario band wins over the curated point estimate where it exists
    g = band['central'] if band else g_curated
    sq = lambda gg: round((min(gg, 8.0) / 8.0) * (cp / 100.0) * 100, 1)
    rows.append({
        'label': lab, 'title': TITLE.get(lab, lab),
        'sectors': sectors, 'clean_energy_pct': ce, 'demand_growth_2040': round(g, 2), 'outlook': outlook,
        'companionality_pct': cp, 'class': c.get('class', 'primary'),
        'value_eur': m.get('total_eur'), 'squeeze': sq(g),
        # scenario band: computed from IEA STEPS/APS/NZE where published, else None (curated point)
        'g_source': 'IEA computed (STEPS/APS/NZE)' if band else 'curated (literature)',
        'g_low': round(band['low'], 2) if band else None,
        'g_high': round(band['high'], 2) if band else None,
        'g_curated_prev': g_curated if band else None,
        'squeeze_low': sq(band['low']) if band else None,
        'squeeze_high': sq(band['high']) if band else None,
    })

rows.sort(key=lambda r: (-r['squeeze'], -r['demand_growth_2040']))
# structural squeeze = high demand growth (>=2x) AND by-product-locked (companionality >=66)
squeeze_set = [r for r in rows if r['demand_growth_2040'] >= 2 and r['companionality_pct'] >= 66]
# demand-driven only = high demand growth but supply can respond (primary)
demand_driven = [r for r in rows if r['demand_growth_2040'] >= 3 and r['companionality_pct'] <= 33]
n_vhigh = sum(1 for r in rows if r['outlook'] == 'very high')

out = {
    'generated': data.get('generated'),
    'n': len(rows),
    'n_very_high': n_vhigh,
    'max_growth': max(r['demand_growth_2040'] for r in rows),
    'max_growth_material': max(rows, key=lambda r: r['demand_growth_2040'])['title'],
    'squeeze_set': [r['title'] for r in squeeze_set],
    'tech_breakdown': TECH_BREAKDOWN,
    'tech_source': 'IEA Critical Minerals Dataset (CC BY 4.0) — demand by end-use technology, 2024 vs APS 2040',
    'demand_driven': [r['title'] for r in demand_driven],
    'rows': rows,
}
os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, 'out', 'demand.json'), 'w', encoding='utf8'),
          separators=(',', ':'))
print('wrote out/demand.json')
print(f"  structural squeeze (demand>=2x & by-product): {', '.join(out['squeeze_set'])}")
print(f"  demand-driven but mineable: {', '.join(out['demand_driven'])}")

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The squeeze — where surging demand meets supply that can't respond · Critical Materials Atlas</title>
<meta name="description" content="The atlas turns to the demand side: which technologies pull hardest on each critical material, and — crossed with the supply-structure arm — which materials face surging demand AND by-product-locked supply that can't scale. The structural squeeze.">
<meta property="og:title" content="The squeeze: surging demand meets supply that can't respond">
<meta property="og:image" content="https://criticalmaterialsatlas.org/out/share.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css"><script src="assets/nav.js" defer></script>
<style>
 .muted{color:#5a6b68;font-size:.86rem}
 #scatter{width:100%;height:490px}
 .stat4{display:grid;grid-template-columns:repeat(4,1fr);gap:.9rem;margin:1.2rem 0}
 @media(max-width:720px){.stat4{grid-template-columns:repeat(2,1fr)}}
 .stat{background:#fff;border:1px solid #e3e9e8;border-left:4px solid #0e7c74;border-radius:10px;padding:.8rem .9rem}
 .stat .v{font-size:1.5rem;font-weight:800;color:#15323a;letter-spacing:-.02em}
 .stat .l{font-size:.76rem;color:#5a6b68;margin-top:.15rem;line-height:1.35}
 .stat.warn{border-left-color:#c0392b}.stat.warn .v{color:#c0392b}
 table.tidy{width:100%;border-collapse:collapse;font-size:.87rem;margin:.4rem 0}
 table.tidy th,table.tidy td{padding:.4rem .5rem;border-bottom:1px solid #eef1f0;text-align:left}
 table.tidy th.n,table.tidy td.n{text-align:right;font-variant-numeric:tabular-nums}
 .tag{display:inline-block;font-size:.7rem;font-weight:700;padding:.06rem .45rem;border-radius:20px}
 .o3{background:#fbe3df;color:#c0392b}.o2{background:#fdeccf;color:#b07a18}.o1{background:#eef1f0;color:#5a6b68}.o0{background:#eef1f0;color:#9aa6ad}
 .keyline{background:#fbf3f2;border:1px solid #f0d9d5;border-left:4px solid #c0392b;border-radius:10px;padding:.9rem 1.1rem;margin:1.2rem 0}
 .keyline b{color:#c0392b}
</style>
</head><body>
<header class="topbar"><div class="wrap">
  <a class="wordmark" href="./"><span class="mark"></span>Critical Materials Atlas</a>
  <nav class="topnav"><a href="explorer">Explore</a><a href="globe">Globe</a><a href="value-chains">Value chains</a><a href="reports">Papers</a><a href="analysis">Data &amp; tools</a><a href="method">Method</a><a href="data">Download data</a></nav>
</div></header>
<section class="hero"><div class="wrap">
  <div class="eyebrow">Method · demand · the squeeze</div>
  <h1>Demand pressure is highest for gallium, germanium and vanadium</h1>
  __EVLINE__
  <p class="deck">Lithium demand could rise 5.9&times; by 2040, the largest multiple here. Demand growth alone does not make the squeeze. Crossed with supply that cannot respond, the structural squeeze falls on gallium, germanium and vanadium: high demand, and no way to add supply quickly. The other pages here measure supply. This one measures demand: which technologies (batteries, magnets, chips, solar, the grid) pull hardest on each material, and how fast that pull is growing. Demand growth is then crossed with <a href="companionality" style="color:#fff;text-decoration:underline">supply elasticity</a>. That separates the materials whose supply cannot respond from those that need more mines.</p>
</div></section>
<article style="max-width:1040px">
  <div class="callout"><span id="lead"></span>
  <details class="howto"><summary>How demand and the squeeze are estimated</summary>
  <p>For each material the atlas records the principal end-use sectors, the clean-energy share of demand, and a demand-growth multiple to ~2040 (demand in 2040 &divide; today). These rest on the IEA Global Critical Minerals Outlook 2024 (Announced-Pledges scenario) and USGS end-use data. The squeeze index is normalised demand growth &times; companionality. It is high only when demand is rising fast and supply is a by-product that cannot scale.</p>
  <p class="howto-src"><b>Scenario-dependence.</b> A forward demand multiple depends on the scenario, so a single number hides the uncertainty. For the six minerals where the IEA publishes a total-demand series, the atlas does not curate a point estimate. It computes <i>g</i> in all three scenarios from the <a href="https://www.iea.org/data-and-statistics/data-product/critical-minerals-dataset" target="_blank" rel="noopener">IEA Critical Minerals Dataset</a> (CC&nbsp;BY&nbsp;4.0): STEPS (stated policies), APS (announced pledges, the central case) and NZE (net zero), and carries the whole band into the squeeze index. The other materials keep a curated literature estimate, labelled as such in the table. The IEA&rsquo;s 37-mineral sheet covers clean-tech demand only, which is a different quantity from total demand and would overstate <i>g</i>. Inputs: IEA Critical Minerals Dataset + USGS &times; <a href="out/companionality.json">companionality.json</a> &rarr; <a href="out/demand.json">demand.json</a>.</p>
  </details></div>

  <div class="stat4" id="stats"></div>

  <div class="keyline" id="keyline"></div>

  <h2 style="margin:1.6rem 0 .3rem">Demand vs supply elasticity — two very different problems</h2>
  <p class="muted" style="margin-top:0"><b>Right</b> = faster demand growth to 2040. <b>Up</b> = more by-product-locked (supply can&rsquo;t scale). <span style="color:#c0392b;font-weight:700">Top-right</span> is the structural squeeze; <span style="color:#0e7c74;font-weight:700">bottom-right</span> is demand pressure you can still answer with mines.</p>
  <div id="scatter"></div>

  <h2 style="margin:1.6rem 0 .3rem">Every material — demand pull and the squeeze</h2>
  <table class="tidy" id="tab"><thead><tr><th>Material</th><th>pulled by</th><th class="n">clean-energy %</th><th class="n">demand ×2040</th><th>outlook</th><th class="n">by-prod %</th><th class="n">squeeze</th></tr></thead><tbody></tbody></table>

  <div class="keyline" id="iea-note" style="background:#f2f6f5;border-color:#d9e6e3;border-left-color:#0e7c74"></div>

  <h2 style="margin:1.8rem 0 .4rem">What is actually doing the pulling?</h2>
  <p class="muted" style="margin-top:0">A multiple says how much more demand there will be, not where it comes from. The IEA breaks demand down by end-use technology, so the growth can be decomposed: the biggest use by 2040, and the technology that adds the most absolute demand between 2024 and 2040 (the growth driver).</p>
  <table class="tidy" id="techtab" style="max-width:820px"><thead><tr><th>Mineral</th><th>demand mix in 2040</th><th class="n">clean-tech share</th><th>growth driver 2024&rarr;2040</th></tr></thead><tbody></tbody></table>
  <div class="keyline" id="techkey" style="background:#f2f6f5;border-color:#d9e6e3;border-left-color:#0e7c74"></div>

  <h2 style="margin:1.8rem 0 .3rem">What this opens</h2>
  <p>The demand arm adds to the atlas a view of where pressure is heading, next to the record of where supply sits. Joined to the supply-structure work, it separates the materials that need capital and time (lithium, graphite: mine more) from those that need other tools (gallium, germanium, rare earths: recovery yield, stockpiles, substitution, because more mines are not an option). Three extensions follow: demand by technology scenario (what a faster EV path does to each squeeze score), demand by country or bloc (whose industrial policy pulls which metal), and coupling demand growth to the <a href="volume.html">price series</a> to test whether the squeeze already shows in unit values.</p>
</article>
<footer class="siteftr"><div class="wrap">
  <div><h4>Critical Materials Atlas</h4>An independent demonstration from public data. Not affiliated with, nor representing, any institution.</div>
  <div><h4>Navigate</h4><a href="explorer">Explore</a><br><a href="value-chains">Value chains</a><br><a href="reports">Papers</a><br><a href="analysis">Data &amp; tools</a><br><a href="method">Method</a></div>
  <div><h4>Sources</h4>IEA Global Critical Minerals Outlook 2024 · USGS 2024 end-use × companionality</div>
  <div class="fineprint">Forward demand is scenario-dependent; figures are round mid-scenario tiers, not forecasts.</div>
</div></footer>
<script>
function ld(u){return new Promise((res,rej)=>{const s=document.createElement('script');s.src=u;s.onload=res;s.onerror=rej;document.head.appendChild(s);});}
Promise.all([fetch('out/demand.json').then(r=>r.json()),
  ld('https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js')]).then(([S])=>{
  document.getElementById('lead').innerHTML='<b>Result:</b> demand for the energy-transition metals rises steeply to 2040 ('+S.max_growth_material+' up to ~'+S.max_growth+'&times; today), and the pressure splits in two. For materials such as lithium and graphite, rising demand can still be met with new mines. The harder cases combine rising demand with by-product supply: '+S.squeeze_set.join(', ')+'. For those, supply cannot expand to meet the growth.';
  const stats=[
    {v:S.n_very_high,l:'materials with very-high demand-growth outlook to 2040'},
    {v:'~'+S.max_growth+'×',l:'steepest demand multiple ('+S.max_growth_material+')'},
    {v:S.squeeze_set.length,l:'in the structural squeeze: surging demand AND by-product-locked',warn:true},
    {v:S.demand_driven.length,l:'demand-driven but mineable: capital and time can answer'},
  ];
  document.getElementById('stats').innerHTML=stats.map(s=>'<div class="stat'+(s.warn?' warn':'')+'"><div class="v">'+s.v+'</div><div class="l">'+s.l+'</div></div>').join('');
  // lithium's multiple and its scenario band come from the store (the typed ~8x was the old curated figure)
  const li=S.rows.find(r=>r.label==='lithium');
  document.getElementById('keyline').innerHTML='<b>Two different problems.</b> &ldquo;Critical and high-demand&rdquo; covers two cases. Lithium demand may rise '+li.demand_growth_2040.toFixed(1)+'&times; ('+li.g_low.toFixed(1)+'&ndash;'+li.g_high.toFixed(1)+'&times; across the IEA scenarios), but lithium can be mined; the constraint is capital and permitting. Gallium demand also rises fast, but no gallium mine can be opened at any price, because gallium comes only with aluminium. A policy that treats both the same way (subsidising mines) helps the first group and does nothing for the second.';
  const ocls={'very high':'o3','high':'o2','moderate':'o1','low':'o0'};
  const col={'very high':'#c0392b','high':'#d98324','moderate':'#0e7c74','low':'#9aa6ad'};
  const pts=S.rows.map(r=>({value:[r.demand_growth_2040,r.companionality_pct,r.title,r.outlook,r.squeeze],
    itemStyle:{color:col[r.outlook]+'cc'},
    symbolSize:Math.max(9,(r.clean_energy_pct||0)/6+9)}));
  const ch=echarts.init(document.getElementById('scatter'));
  ch.setOption({
    grid:{left:52,right:26,top:20,bottom:52},
    tooltip:{formatter:p=>'<b>'+p.value[2]+'</b><br>demand to 2040: ~'+p.value[0]+'×<br>by-product share: '+p.value[1]+'%<br>outlook: '+p.value[3]+'<br>squeeze: '+p.value[4].toFixed(0)},
    xAxis:{name:'demand growth to ~2040 (× today)',nameLocation:'middle',nameGap:30,min:0.5,max:8.5,
      axisLabel:{color:'#5a6b68'},nameTextStyle:{color:'#5a6b68'},splitLine:{lineStyle:{color:'#eef1f0'}}},
    yAxis:{name:'companionality (supply can’t scale →)',nameLocation:'middle',nameGap:36,min:0,max:105,
      axisLabel:{color:'#5a6b68'},nameTextStyle:{color:'#5a6b68'},splitLine:{lineStyle:{color:'#eef1f0'}}},
    series:[{type:'scatter',data:pts,
      markLine:{silent:true,symbol:'none',lineStyle:{color:'#c9b3ad',type:'dashed'},data:[{xAxis:2},{yAxis:66}]},
      label:{show:true,formatter:p=>p.value[2],position:'right',fontSize:10,color:'#15323a',distance:4}}]
  });
  window.addEventListener('resize',()=>ch.resize());
  const tb=document.querySelector('#tab tbody');
  S.rows.forEach(r=>{
    const tr=document.createElement('tr');
    tr.innerHTML='<td><b>'+r.title+'</b></td>'+
      '<td class="muted" style="font-size:.82rem">'+r.sectors.join(', ')+'</td>'+
      '<td class="n">'+r.clean_energy_pct+'</td>'+
      '<td class="n" style="font-weight:600">'+r.demand_growth_2040+'×'+
        (r.g_low?'<div class="muted" style="font-weight:400;font-size:.7rem" title="IEA STEPS → NZE scenario band (computed)">'+r.g_low+'–'+r.g_high+'× <span style="color:#0e7c74">IEA</span></div>'
              :'<div class="muted" style="font-weight:400;font-size:.7rem" title="curated literature estimate — no IEA total-demand series">curated</div>')+'</td>'+
      '<td><span class="tag '+ocls[r.outlook]+'">'+r.outlook+'</span></td>'+
      '<td class="n">'+r.companionality_pct+'</td>'+
      '<td class="n" style="font-weight:700;color:'+(r.squeeze>=50?'#c0392b':r.squeeze>=25?'#b07a18':'#9aa6ad')+'">'+r.squeeze.toFixed(0)+
        (r.squeeze_low!=null&&r.squeeze_high>0?'<div class="muted" style="font-weight:400;font-size:.7rem">'+r.squeeze_low.toFixed(0)+'–'+r.squeeze_high.toFixed(0)+'</div>':'')+'</td>';
    tb.appendChild(tr);
  });
  // what pulls each metal: IEA demand-by-technology decomposition
  (function(){
    const TB=S.tech_breakdown; if(!TB||!TB.length) return;
    const COL={'Electric vehicles':'#c0392b','Other uses':'#c9d3d1','Electricity networks':'#3f6fb0',
      'Solar PV':'#e0a92a','Wind':'#0e7c74','Grid battery storage':'#8a2f3f','Hydrogen technologies':'#7d5fb0',
      'Other low emissions power generation':'#2f8f6b','Low emissions power generation':'#2f8f6b'};
    const col=t=>COL[t]||'#9aa6ad';
    const tt=document.querySelector('#techtab tbody');
    const NAME={}; S.rows.forEach(r=>{NAME[r.label]=r.title;});
    const TITLE=m=>NAME[m]||(m.charAt(0).toUpperCase()+m.slice(1));
    TB.forEach(d=>{
      const bars=d.techs.filter(t=>t.pct_2040>0.5).map(t=>'<span title="'+t.tech+': '+t.pct_2040+'% of 2040 demand" style="display:inline-block;height:15px;width:'+t.pct_2040+'%;background:'+col(t.tech)+'"></span>').join('');
      const tr=document.createElement('tr');
      tr.innerHTML='<td><b>'+TITLE(d.material)+'</b></td>'+
        '<td><div style="display:flex;width:100%;border-radius:3px;overflow:hidden;font-size:0">'+bars+'</div>'+
          '<div class="muted" style="font-size:.7rem;margin-top:.15rem">biggest: '+d.top_use.toLowerCase()+' '+d.top_use_pct+'%</div></td>'+
        '<td class="n"><b>'+d.cleantech_pct_2040+'%</b></td>'+
        '<td><b style="color:#c0392b">'+d.driver+'</b><div class="muted" style="font-size:.7rem">'+d.driver_share_of_growth+'% of all growth</div></td>';
      tt.appendChild(tr);
    });
    const evAll=TB.every(d=>/electric vehicle/i.test(d.driver));
    document.getElementById('techkey').innerHTML='<b style="color:#0e7c74">One driver.</b> '+(evAll?'For <b>every one</b> of these six minerals':'For most of these minerals')+' the growth driver 2024&rarr;2040 is the same: the electric vehicle. This holds for copper, cobalt, lithium, nickel, magnet rare earths and graphite. For copper, cobalt, nickel and magnets, clean tech is still a minority of 2040 demand (most of it is ordinary industrial &ldquo;other uses&rdquo;), yet EVs supply almost all of the growth. Lithium and graphite are the exceptions, where EVs also dominate the level. To first order, the demand outlook for these minerals depends on how many electric cars are built. That is why the scenario band above is wide, and why a single number would mislead. Source: IEA Critical Minerals Dataset, CC BY 4.0.';
  })();
  // IEA computed-band note + the correction it forced
  (function(){
    const iea=S.rows.filter(r=>r.g_low), cut=iea.filter(r=>r.g_curated_prev && r.g_curated_prev>r.g_high);
    const el=document.getElementById('iea-note'); if(!el||!iea.length) return;
    el.innerHTML='<b style="color:#0e7c74">Scenario bands, and a correction.</b> For the '+iea.length+' minerals where the IEA publishes a total-demand series, <i>g</i> is now computed in all three scenarios rather than curated, so the table shows a band (e.g. lithium 4.5&ndash;7.5&times;, graphite 2.3&ndash;3.9&times;) instead of a single decimal. This showed that the earlier curated figures were too high: '+cut.length+' of them sat above even the Net-Zero scenario. Magnets were carried at 3.5&times; when the IEA&rsquo;s highest case is 1.9&times;, and cobalt at 2.5&times; against 1.98&times;. Those were 2024-report headlines on a 2023 base; the dataset is the May-2025 update on a 2024 base, and the IEA revised down. As a result, cobalt no longer clears the <i>g</i>&nbsp;&ge;&nbsp;2 bar and drops out of the structural-squeeze set. Gallium and germanium remain the <a href="synthesis.html">hardest cases</a> (99% / 96% under <a href="uncertainty.html">Monte-Carlo</a>); their result did not depend on the figures that changed. Source: IEA Critical Minerals Dataset, CC BY 4.0.';
  })();
});
</script>
</body></html>'''
HTML = HTML.replace('__EVLINE__', headline('modelled'))
open(os.path.join(ROOT, 'demand.html'), 'w', encoding='utf8', newline='\n').write(HTML)
print('wrote demand.html')
