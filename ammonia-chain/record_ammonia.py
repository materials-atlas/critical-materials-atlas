"""Builder of the ammonia and nitrogen-fertiliser study. Run from the repository root, offline:

    python ammonia-chain/record_ammonia.py

Reads evidence_inputs.json, the tables in data/ (through chain_data.py), article.html.in and the frozen world
extract out/ammonia_trade.json; writes out/ammonia_chain.json and ammonia-chain.html. Stops with a plain message
when a sentence of the page would no longer match the numbers.
"""
from __future__ import annotations

from collections import defaultdict
from html import escape
import json
from pathlib import Path
import re
from string import Template
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chain_data as cd  # noqa: E402

OUT = HERE / "out" / "ammonia_chain.json"
ARTICLE = HERE / "ammonia-chain.html"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "ammonia_trade.json"
INPUTS = HERE / "evidence_inputs.json"
Y = "2025"            # latest full year of the trade record
PY = "2024"           # latest year of PRODCOM
MONTHS = "January February March April May June July August September October November December".split()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def half_up(x, places=1):
    q = 10 ** places
    return f"{int(x * q + 0.5 + 1e-9) / q:.{places}f}"


def pct(x, places=0):
    return (half_up(100 * x, places) if places else f"{int(100 * x + 0.5 + 1e-9)}") + "%"


def mt(t, places=2):
    """tonnes -> million tonnes as text"""
    return half_up(t / 1e6, places)


def kt(t):
    return f"{int(t / 1000 + 0.5):,}"


def num(x):
    return f"{int(x + 0.5):,}"


def month_text(ym):
    y, m = ym.split("-")
    return MONTHS[int(m) - 1] + " " + y


def fdate(text):
    t = (text or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", t)
    if m:
        return f"{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    m = re.fullmatch(r"(\d{4})-(\d{2})", t)
    if m:
        return month_text(t)
    return t


def top_text(origins, n, basis="mass"):
    return ", ".join(f"{cd.name(c)} {pct(s)}" for c, _, s in origins[:n])


def ref(R, key):
    for r in R["refs"]["references"]:
        if r["key"] == key:
            return r
    raise SystemExit(f"ammonia-chain: reference {key} is missing from data/references.json")


# ------------------------------------------------------------------------------------------------ evaluate
def evaluate():
    inp = load(INPUTS)
    tr, pc, P = cd.Trade(), cd.Prodcom(), cd.prices()
    R = {"inputs": inp, "trade": tr, "prodcom": pc, "prices": P}
    R["refs"] = cd.load("references.json")
    R["docs"] = cd.load("documents.json")["documents"]
    R["plants"] = cd.load("plants.json")["plants"]
    R["events"] = cd.load("plant_events.json")
    R["ets"] = cd.load("ets_ammonia.json")["installations"]
    R["own"] = cd.load("ownership.json")
    R["links"] = cd.load("sourcing_links.json")
    R["measures"] = cd.load("measures.json")["measures"]
    R["lines"] = cd.load("customs_lines.json")
    R["specs"] = cd.load("specs.json")["specs"]
    R["factors"] = cd.load("factors.json")["factors"]

    nh3 = inp["nitrogen_basis"]["ammonia_n_share"]

    # ---- direct imports in nitrogen
    nd = {}
    for y in cd.YEARS:
        n3102 = sum(tr.tn(g, "imports", y) for g in cd.G3102)
        x3102 = sum(tr.tn(g, "exports", y) for g in cd.G3102)
        am = tr.t("ammonia", "imports", y)
        nd[y] = {"n3102_imp": n3102, "n3102_exp": x3102, "m3102_imp": sum(tr.t(g, "imports", y) for g in cd.G3102),
                 "nh3_imp": am, "nh3_exp": tr.t("ammonia", "exports", y), "nh3_n": am * nh3["central"],
                 "nh3_n_low": am * nh3["low"], "direct_n": n3102 + am * nh3["central"]}
    R["nd"] = nd

    # origins on a nitrogen basis: declared nitrogen of heading 3102 plus ammonia at its formula share
    def n_origins(y):
        acc = defaultdict(float)
        for g in cd.G3102:
            for c, t, _ in tr.origins(g, "imports", y, idx=2):
                acc[c] += t
        for c, t, _ in tr.origins("ammonia", "imports", y):
            acc[c] += t * nh3["central"]
        tot = sum(acc.values())
        return [(c, v, v / tot) for c, v in sorted(acc.items(), key=lambda x: -x[1])], tot
    R["n_origins"] = {y: n_origins(y) for y in ("2021", "2024", Y)}

    # ---- production (PRODCOM, sold production, nitrogen) and apparent use of straight nitrogen fertilisers
    rel = {}
    for y in [y for y in cd.YEARS if y <= PY]:
        q = [pc.q(c, y) for c in cd.STRAIGHT_N]
        if any(x is None for x in q):
            raise SystemExit(f"ammonia-chain: a PRODCOM line of straight nitrogen fertilisers has no figure for {y}")
        prod = sum(x[0] for x in q) / 1000
        base = sum(x[1] for x in q) / 1000
        nh3s = pc.q("20151075", y)
        app = prod + nd[y]["n3102_imp"] - nd[y]["n3102_exp"]
        app_nh3 = app + nd[y]["nh3_n"] - nd[y]["nh3_exp"] * nh3["central"]
        rel[y] = {"prod": prod, "base": base, "imp": nd[y]["n3102_imp"], "exp": nd[y]["n3102_exp"], "app": app,
                  "imp_share": nd[y]["n3102_imp"] / app, "net_share": (nd[y]["n3102_imp"] - nd[y]["n3102_exp"]) / app,
                  "with_nh3_share": (nd[y]["n3102_imp"] + nd[y]["nh3_n"]) / app_nh3,
                  "nh3_sold": nh3s[0] / 1000, "nh3_sold_base": nh3s[1] / 1000, "nh3_flag": nh3s[2],
                  "flags": sorted({x[2] for x in q if x[2]})}
    R["rel"] = rel

    # ---- content of lines without a nitrogen unit, and nitrogen inside goods (Modelled)
    sc = inp["compound_scenarios"]
    comp = {}
    for g in [k for k in sc if k != "note"]:
        m = tr.t(g, "imports", Y)
        comp[g] = {"mass": m, **{k: m * sc[g][k] for k in ("low", "central", "high")}}
    gf = inp["goods_factors"]
    goods = {}
    for g in [k for k in gf if k != "note"]:
        m = tr.t(g, "imports", Y)
        goods[g] = {"mass": m, "exp": tr.t(g, "exports", Y), **{k: m * gf[g][k] for k in ("low", "central", "high")}}
    nofac = {g: {"mass": tr.t(g, "imports", Y), "eur": tr.eur(g, "imports", Y)} for g in inp["no_factor"]}
    comp_c = sum(v["central"] for v in comp.values())
    oat_comp = {g: (comp_c - v["central"] + v["low"], comp_c - v["central"] + v["high"]) for g, v in comp.items()}
    swing = max(oat_comp, key=lambda g: oat_comp[g][1] - oat_comp[g][0])
    R["inside"] = {"comp": comp, "comp_central": comp_c, "comp_low": sum(v["low"] for v in comp.values()),
                   "comp_high": sum(v["high"] for v in comp.values()), "swing": swing, "oat": oat_comp,
                   "goods": goods, "nofac": nofac,
                   "chem_central": sum(goods[g]["central"] for g in ("melamine", "caprolactam", "acrylonitrile")),
                   "feed_low": sum(goods[g]["low"] for g in ("soymeal", "soybeans")),
                   "feed_high": sum(goods[g]["high"] for g in ("soymeal", "soybeans")),
                   "nitric_max": tr.t("nitric_acid", "imports", Y) * inp["nitrogen_basis"]["nitric_acid_n_share_max"]["value"]}

    # ---- ETS: verified emissions of ammonia installations, by year
    eu41 = [e for e in R["ets"] if e["activity_code"] == 41 and e["eu27"]]
    ets41 = {y: sum((e["emissions_by_year"].get(y) or 0) for e in eu41) for y in cd.YEARS}
    base = sum(ets41[y] for y in ("2019", "2020", "2021")) / 3
    R["ets41"] = {"by_year": ets41, "base": base, "n_accounts": len(eu41),
                  "n_2025": sum(1 for e in eu41 if (e["emissions_by_year"].get("2025") or 0) > 1000)}
    etsid = {f'{e["country"]}:{e["installation_id"]}': e for e in R["ets"]}
    # validation: emissions per tonne of ammonia where a company publishes the site's ammonia output
    ratio = {}
    for p in R["plants"]:
        outs = {str(o["year"]): o["t"] for o in p["outputs"] if o["product"] == "ammonia" and str(o["year"]).isdigit() and o["t"]}
        if not outs:
            continue
        em = {y: sum((etsid[i]["emissions_by_year"].get(y) or 0) for i in p["ets_installation_ids"] if i in etsid) for y in outs}
        ratio[p["id"]] = {y: em[y] / outs[y] for y in outs}
    R["ratio"] = ratio

    # plant register rows
    rows = []
    for p in R["plants"]:
        ids = [i for i in p["ets_installation_ids"] if i in etsid]
        em = {y: sum((etsid[i]["emissions_by_year"].get(y) or 0) for i in ids) for y in cd.YEARS}
        missing25 = any(etsid[i]["emissions_by_year"].get("2025") is None and (etsid[i]["emissions_by_year"].get("2024") or 0) > 0 for i in ids)
        b = sum(em[y] for y in ("2019", "2020", "2021")) / 3
        if missing25:
            signal = "2025 not in the registry file"
        elif b <= 1000 and em["2025"] <= 1000:
            signal = "no emissions reported 2019-2025"
        elif em["2025"] <= 1000:
            signal = "none in 2025"
        else:
            r = em["2025"] / b if b else 0
            signal = ("at or above 75% of the 2019-2021 average" if r >= 0.75 else "25% to 75% of the 2019-2021 average"
                      if r >= 0.25 else "below 25% of the 2019-2021 average")
        rows.append({"plant": p, "em": em, "base": b, "signal": signal,
                     "codes": sorted({etsid[i]["activity_code"] for i in ids})})
    R["register"] = rows
    st = defaultdict(lambda: [0, 0.0])
    for p in R["plants"]:
        if p["ammonia_capacity_t"]:
            s = p["status"] or "no status read"
            st[s][0] += 1
            st[s][1] += p["ammonia_capacity_t"]
        for u in p.get("closed_units", []):
            st[u["status"]][0] += 1
            st[u["status"]][1] += u["capacity_t"]
    R["cap_status"] = dict(st)

    # ---- monthly: gas cost of a tonne of ammonia (Modelled) beside the value per tonne of imported ammonia
    gu = inp["gas_use"]
    gas = {}
    for mo in tr.months:
        p = P.get(mo)
        if not p or not p["gas_europe_usd_mmbtu"] or not p["usd_per_eur"]:
            continue
        eur_per_gj = p["gas_europe_usd_mmbtu"] / cd.GJ_PER_MMBTU / p["usd_per_eur"]
        t = tr.mt("ammonia", mo)
        uv = tr.mt("ammonia", mo, idx=1) / t if t > 1000 else None
        gas[mo] = {"eur_gj": eur_per_gj, "cost": eur_per_gj * gu["central_gj_per_t"], "cost_low": eur_per_gj * gu["low_gj_per_t"],
                   "cost_high": eur_per_gj * gu["high_gj_per_t"], "uv": uv, "t": t}
    R["gas"] = gas
    over = [mo for mo, g in gas.items() if g["uv"] and g["cost"] > g["uv"]]
    R["gas_over"] = over

    # ---- Russia: ammonia by month and the lines of Regulation (EU) 2025/1227
    tcodes = ["3102", "310520", "310530", "310540", "310551", "310559", "310590"]
    allm = sorted({k[1] for k in tr.m if k[0] == "3102"})

    def tariff(first, last):
        return sum(tr.code_month(c, mo, ctry) for c in tcodes for ctry in ("RU", "BY") for mo in allm if first <= mo <= last)
    R["tariff"] = {"before": tariff("2024-07", "2025-06"), "year1": tariff("2025-07", "2026-06"),
                   "year2_sofar": tariff("2026-07", "2027-06"), "last": allm[-1],
                   "h1_2025_ru3102": sum(tr.code_month("3102", m, "RU") for m in allm if "2025-01" <= m <= "2025-06") / 6,
                   "y1_ru3102": sum(tr.code_month("3102", m, "RU") for m in allm if "2025-07" <= m <= "2026-06") / 12,
                   "jun2025_ru3102": tr.code_month("3102", "2025-06", "RU"),
                   "dec2025_ru3102": tr.code_month("3102", "2025-12", "RU"),
                   "jan2026_ru3102": tr.code_month("3102", "2026-01", "RU")}
    R["ru_nh3"] = {y: tr.span("ammonia", "RU", y + "-01", y + "-12") for y in ("2019", "2021", "2022", "2023", "2024", "2025", "2026")}
    R["all_nh3"] = {y: tr.span("ammonia", cd.EXT, y + "-01", y + "-12") for y in ("2019", "2021", "2022", "2023", "2024", "2025", "2026")}

    # ---- trade-case reconciliation: UAN imports in the review period, Eurostat against the regulator's table
    rip = [m for m in tr.months if "2023-07" <= m <= "2024-06"]
    R["uan_rip"] = {c: sum(tr.mt("uan", m, c) for m in rip) for c in ("US", "RU", "TT", cd.EXT)}

    # ---- links: documents, and the relations read from member-state trade (countries only)
    links = R["links"]["links"]
    counted = [l for l in links if l["id"] in R["links"]["summary"]["counted_seller_to_buyer_links"]]
    R["counted"] = counted
    trade_links = []
    for g, o in (("ammonia", "RU"), ("ammonia", "DZ"), ("ammonia", "TT"), ("urea", "EG"), ("urea", "RU"), ("uan", "TT"), ("uan", "US"), ("an", "UZ")):
        mi = tr.member_imports(g, Y, o)
        tot = sum(mi.values())
        if tot <= 0:
            continue
        top = list(mi.items())[:3]
        trade_links.append({"group": g, "origin": o, "total": tot, "top": [(k, v, v / tot) for k, v in top]})
    R["trade_links"] = trade_links

    # ---- three layers
    usgs = {r["key"].replace("usgs_ammonia_prod_", "").replace("_2024", ""): r["value"] for r in R["refs"]["references"]
            if r["key"].startswith("usgs_ammonia_prod_") and r["key"].endswith("_2024")}
    world = usgs.pop("world_total_rounded")
    usgs.pop("other_countries", None)
    R["usgs"] = {"world": world, "top": sorted(((k, v, v / world) for k, v in usgs.items()), key=lambda x: -x[1])}

    checks(R)
    return R


def checks(R):
    tr, nd = R["trade"], R["nd"]
    def stop(msg):
        raise SystemExit("ammonia-chain: " + msg)
    # the sums of origins reproduce Eurostat's totals
    for g in ("ammonia", "urea", "uan", "an"):
        for y in ("2021", Y):
            s = sum(t for _, t, _ in tr.origins(g, "imports", y))
            tot = tr.t(g, "imports", y)
            if abs(s - tot) > max(5, 0.01 * tot):
                stop(f"origins of {g} in {y} do not add up to the outside-EU total ({s:.0f} against {tot:.0f} t)")
    # declared nitrogen never exceeds the mass, and urea carries close to its formula share
    for g in cd.G3102:
        if tr.tn(g, "imports", Y) > tr.t(g, "imports", Y):
            stop(f"declared nitrogen of {g} exceeds its mass")
    u = tr.tn("urea_solid", "imports", Y) / tr.t("urea_solid", "imports", Y)
    if not 0.44 < u < 0.47:
        stop(f"solid urea imports carry {u:.3f} nitrogen per tonne; the sentence on declared nitrogen needs editing")
    # leading origins that sentences name
    if [c for c, _, _ in tr.origins("urea", "imports", Y, 2)] != ["EG", "RU"]:
        stop("Egypt and Russia are no longer the two leading origins of urea")
    if [c for c, _, _ in tr.origins("ammonia", "imports", Y, 3)] != ["RU", "DZ", "TT"]:
        stop("Russia, Algeria and Trinidad and Tobago are no longer the three leading origins of ammonia")
    if tr.origins("uan", "imports", Y, 1)[0][0] != "TT" or tr.origins("an", "imports", Y, 1)[0][0] != "UZ":
        stop("the leading origins of UAN or ammonium nitrate changed")
    if tr.origins("amm_sulphate", "imports", Y, 1)[0][0] != "CN":
        stop("China no longer leads ammonium sulphate imports")
    no = R["n_origins"][Y][0]
    if [c for c, _, _ in no[:2]] != ["EG", "RU"]:
        stop("Egypt and Russia are no longer the two leading origins of imported nitrogen")
    # import share rises from 2019 to 2022 and stays above 2019
    rel = R["rel"]
    if not (rel["2022"]["imp_share"] > rel["2021"]["imp_share"] and rel[PY]["imp_share"] > rel["2019"]["imp_share"]):
        stop("the import share of straight nitrogen fertilisers no longer rises after 2021")
    # ETS: 2022 below the 2019-2021 average and 2025 still below it
    e = R["ets41"]
    if not (e["by_year"]["2022"] < 0.8 * e["base"] and e["by_year"][Y] < 0.8 * e["base"]):
        stop("verified emissions of ammonia installations no longer sit 20% below their 2019-2021 average in 2022 and 2025")
    for pid, r in R["ratio"].items():
        for y, v in r.items():
            if not 1.6 < v < 2.6:
                stop(f"emissions per tonne of ammonia at {pid} in {y} ({v:.2f}) fall outside the range the text gives")
    # tariff thresholds
    t = R["tariff"]
    if t["year1"] >= 2.7e6 or t["year2_sofar"] >= 1.8e6:
        stop("imports from Russia and Belarus reached a threshold of Regulation (EU) 2025/1227; the tariff paragraph must change")
    if not t["y1_ru3102"] < 0.5 * t["h1_2025_ru3102"]:
        stop("Russian imports under heading 3102 no longer halved after July 2025")
    # gas cost above the import value in August 2022
    if [m for m in R["gas_over"] if m >= "2023-01"] != ["2023-08", "2026-09", "2026-10"]:
        stop("the months after 2022 in which the Modelled gas cost exceeds the import value changed; edit the gas paragraph")
    if "2022-08" not in R["gas_over"]:
        stop("the Modelled gas cost no longer exceeds the value of imported ammonia in August 2022")
    # counted links
    if len(R["counted"]) != 6 or sum(1 for l in R["counted"] if l.get("names_dominant_origin_of_stage")) != 1:
        stop("the count of documented links changed; edit the links paragraph")
    # inside goods ordered
    i = R["inside"]
    if not (i["comp_low"] <= i["comp_central"] <= i["comp_high"]):
        stop("compound fertiliser scenarios out of order")
    # UAN: Eurostat in the review period against the regulator's table (t)
    ru = R["uan_rip"]
    for c, reg in (("US", 536569), ("RU", 323539)):
        if abs(ru[c] - reg) > 0.02 * reg:
            stop(f"Eurostat UAN imports from {c} in the review period ({ru[c]:.0f} t) differ from the regulator's table by more than 2%")
    if not ru["TT"] > 1.2 * 255972:
        stop("Trinidad and Tobago's UAN in the review period now matches the regulator's table; edit the links paragraph")
    for y, reg in (("2021", 388547), ("2022", 673200), ("2023", 261201)):
        if abs(tr.t("uan", "imports", y, "TT") - reg) > 1:
            stop(f"Trinidad and Tobago's UAN in {y} no longer equals the regulator's table")


# ------------------------------------------------------------------------------------------------ render
def table(caption, aria, head, rows, num_cols=()):
    NC = ' class="n"'
    h = "".join(f'<th scope="col"{NC if i in num_cols else ""}>{escape(c)}</th>' for i, c in enumerate(head))
    body = []
    for r in rows:
        cells = []
        for i, c in enumerate(r):
            if i == 0:
                cells.append(f'<th scope="row">{c}</th>')
            else:
                cells.append(f'<td{NC if i in num_cols else ""}>{c}</td>')
        body.append("        <tr>" + "".join(cells) + "</tr>")
    return (f'  <div class="table-wrap" tabindex="0" role="region" aria-label="{escape(aria, quote=True)}">\n    <table>\n'
            f'      <caption>{caption}</caption>\n      <thead><tr>{h}</tr></thead>\n      <tbody>\n' + "\n".join(body)
            + "\n      </tbody>\n    </table>\n  </div>")


def cls(text):
    return f' <span class="cls">{escape(text)}</span>'


def src_link(R, key, label=None):
    d = R["docs"].get(key) or R["inputs"]["extra_sources"].get(key)
    if not d:
        raise SystemExit(f"ammonia-chain: document {key} is not in data/documents.json")
    t = label or d["title"]
    return f'<a href="{escape(d["url"], quote=True)}">{escape(t)}</a>' if d.get("url") else escape(t)


def svg_gas(R):
    """monthly Modelled gas cost of a tonne of ammonia and the value per tonne of imported ammonia"""
    g = R["gas"]
    ms = [m for m in sorted(g) if m >= "2019-01"]
    W, H, L, B, T = 720, 300, 56, 40, 16
    vmax = 2200
    x = lambda i: L + (W - L - 12) * i / (len(ms) - 1)
    yv = lambda v: H - B - (H - B - T) * min(v, vmax) / vmax
    def path(key):
        pts, out = [], []
        for i, m in enumerate(ms):
            v = g[m][key]
            if v is None:
                if pts:
                    out.append(pts)
                pts = []
                continue
            pts.append(f"{x(i):.1f},{yv(v):.1f}")
        if pts:
            out.append(pts)
        return "".join(f'<polyline points="{" ".join(p)}" fill="none" stroke-width="2" ' for p in out)
    grid = "".join(f'<line x1="{L}" x2="{W - 12}" y1="{yv(v):.1f}" y2="{yv(v):.1f}" stroke="#aab5ba" stroke-width="0.5"/>'
                   f'<text x="{L - 6}" y="{yv(v) + 4:.1f}" text-anchor="end" font-size="11" fill="#1a1f24">{v:,}</text>' for v in range(0, vmax + 1, 500))
    years = "".join(f'<text x="{x(ms.index(m)):.1f}" y="{H - B + 16}" text-anchor="middle" font-size="11" fill="#1a1f24">{m[:4]}</text>'
                    for m in ms if m.endswith("-01"))
    gas_line = path("cost").replace('stroke-width="2" ', 'stroke-width="2" stroke="#b7791f"><title>Modelled cost of the gas in a tonne of ammonia, euro per tonne</title></polyline>')
    uv_line = path("uv").replace('stroke-width="2" ', 'stroke-width="2" stroke="#0e7c74"><title>Value per tonne of ammonia imported from outside the EU, euro per tonne</title></polyline>')
    last = ms[-1]
    lab = (f'<text x="{x(len(ms) - 1) - 4:.1f}" y="{yv(g[last]["cost"]) - 6:.1f}" text-anchor="end" font-size="11" fill="#b7791f">{num(g[last]["cost"])}</text>'
           + (f'<text x="{x(len(ms) - 1) - 4:.1f}" y="{yv(g[last]["uv"]) + 14:.1f}" text-anchor="end" font-size="11" fill="#0e7c74">{num(g[last]["uv"])}</text>' if g[last]["uv"] else ""))
    peak = max(ms, key=lambda m: g[m]["cost"])
    lab += f'<text x="{x(ms.index(peak)) + 4:.1f}" y="{yv(g[peak]["cost"]) + 4:.1f}" font-size="11" fill="#b7791f">{num(g[peak]["cost"])} ({month_text(peak)})</text>'
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Monthly gas cost of a tonne of ammonia against the value per tonne of imported ammonia, 2019 to {month_text(last)}">'
            f'{grid}{years}{gas_line}{uv_line}{lab}</svg>')


def svg_ets(R):
    e = R["ets41"]["by_year"]
    W, H, L, B, T = 640, 240, 40, 34, 14
    vmax = 20000
    n = len(cd.YEARS)
    bw = (W - L - 20) / n * 0.62
    out = []
    for i, y in enumerate(cd.YEARS):
        v = e[y] / 1000
        xx = L + (W - L - 20) * (i + 0.19) / n
        h = (H - B - T) * v / vmax
        out.append(f'<rect x="{xx:.1f}" y="{H - B - h:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{"#15323a" if y < "2022" else "#0e7c74"}">'
                   f'<title>{y}: {num(v)} thousand tonnes of CO2 equivalent</title></rect>'
                   f'<text x="{xx + bw / 2:.1f}" y="{H - B - h - 4:.1f}" text-anchor="middle" font-size="11" fill="#1a1f24">{num(v)}</text>'
                   f'<text x="{xx + bw / 2:.1f}" y="{H - B + 16}" text-anchor="middle" font-size="11" fill="#1a1f24">{y}</text>')
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Verified emissions of EU ammonia installations by year">'
            f'<line x1="{L}" x2="{W - 20}" y1="{H - B}" y2="{H - B}" stroke="#aab5ba"/>' + "".join(out) + "</svg>")


def render(R):
    inp, tr, nd, rel = R["inputs"], R["trade"], R["nd"], R["rel"]
    V = {}
    V["title"] = escape(inp["page"]["title"])
    V["title_tag"] = escape(inp["page"]["title_tag"])
    V["deck"] = escape(inp["page"]["deck"])
    V["date"] = inp["page"]["date"]
    V["date_text"] = fdate(inp["page"]["date"])
    V["y"], V["py"] = Y, PY
    V["comext_update"] = fdate(max(tr.meta["updates"])[:10])
    V["prodcom_update"] = fdate(min(tr.meta["updates"])[:10])
    V["last_month_text"] = month_text(tr.last_month)
    no, no_tot = R["n_origins"][Y]
    d = nd[Y]
    V.update({
        "direct_n": mt(d["direct_n"], 1), "n3102_imp": mt(d["n3102_imp"], 2), "m3102_imp": mt(d["m3102_imp"], 1),
        "nh3_imp": mt(d["nh3_imp"], 2), "nh3_n": mt(d["nh3_n"], 2), "n_top4": top_text(no, 4),
        "n_eg": pct(dict((c, s) for c, _, s in no)["EG"]), "n_eg_ru": pct(dict((c, s) for c, _, s in no)["EG"] + dict((c, s) for c, _, s in no)["RU"]), "n_ru": pct(dict((c, s) for c, _, s in no)["RU"]),
        "n_ru_2021": pct(dict((c, s) for c, _, s in R["n_origins"]["2021"][0])["RU"]),
        "n_eg_2021": pct(dict((c, s) for c, _, s in R["n_origins"]["2021"][0])["EG"]),
        "n3102_2021": mt(nd["2021"]["n3102_imp"], 2), "n3102_2022": mt(nd["2022"]["n3102_imp"], 2),
        "n3102_exp": mt(d["n3102_exp"], 2),
    })
    # production and reliance
    r = rel[PY]
    V.update({"prod_py": mt(r["prod"], 1), "prod_base_py": mt(r["base"], 1), "imp_share_py": pct(r["imp_share"]),
              "imp_share_2019": pct(rel["2019"]["imp_share"]), "imp_share_2021": pct(rel["2021"]["imp_share"]),
              "imp_share_2022": pct(rel["2022"]["imp_share"]), "with_nh3_2021": pct(rel["2021"]["with_nh3_share"]),
              "net_share_py": pct(r["net_share"]), "app_py": mt(r["app"], 1),
              "prod_2019": mt(rel["2019"]["prod"], 1), "prod_2023": mt(rel["2023"]["prod"], 1),
              "prod_base_2019": mt(rel["2019"]["base"], 1), "prod_base_2023": mt(rel["2023"]["base"], 1),
              "nh3_sold_py": mt(r["nh3_sold"], 1), "nh3_sold_base_py": mt(r["nh3_sold_base"], 1)})
    use19 = ref(R, "estat_n_use_eu27_2019")["value"]
    V["use_2019"] = mt(use19, 1)
    V["app_2019"] = mt(rel["2019"]["app"], 1)

    # ETS
    e = R["ets41"]
    V.update({"ets_base": mt(e["base"], 1), "ets_2022": mt(e["by_year"]["2022"], 1), "ets_y": mt(e["by_year"][Y], 1),
              "ets_2022_pct": pct(1 - e["by_year"]["2022"] / e["base"]), "ets_y_pct": pct(1 - e["by_year"][Y] / e["base"]),
              "ets_n": str(e["n_accounts"]), "ets_n_y": str(e["n_2025"]), "ets_chart": svg_ets(R)})
    rs = R["ratio"]
    allr = [v for d_ in rs.values() for v in d_.values()]
    V["ratio_lo"], V["ratio_hi"] = half_up(min(allr), 2), half_up(max(allr), 2)
    sl = rs["NL-sluiskil"]
    V["sl_lo"], V["sl_hi"] = half_up(min(sl.values()), 2), half_up(max(sl.values()), 2)

    # gas episode
    g = R["gas"]
    over = R["gas_over"]
    o1 = [m for m in over if m < "2023-01"]
    o2 = [m for m in over if m >= "2023-01"]
    V.update({"over1_n": str(len(o1)), "over1_first": month_text(o1[0]), "over1_last": month_text(o1[-1]),
              "over2_n": str(len(o2)), "over2_text": ("in " + ", ".join(month_text(m) for m in o2[:-1]) + " and " + month_text(o2[-1]) if len(o2) > 1 else "in " + month_text(o2[0]) if o2 else "in no month")})
    V.update({"gas_chart": svg_gas(R), "gas_aug22": num(g["2022-08"]["cost"]), "uv_aug22": num(g["2022-08"]["uv"]),
              "gas_2019": num(sum(g[m]["cost"] for m in g if m.startswith("2019")) / 12),
              "uv_2019": num(sum(g[m]["uv"] for m in g if m.startswith("2019") and g[m]["uv"]) / sum(1 for m in g if m.startswith("2019") and g[m]["uv"])),
              "over_n": str(len(over)), "over_first": month_text(over[0]), "over_last": month_text(over[-1]),
              "over_2026": ", ".join(month_text(m) for m in over if m >= "2023-01") or "none",
              "gas_last": num(g[tr.last_month]["cost"]), "uv_last": num(g[tr.last_month]["uv"]) if g[tr.last_month]["uv"] else "not available",
              "gas_low_aug22": num(g["2022-08"]["cost_low"]), "gas_high_aug22": num(g["2022-08"]["cost_high"])})
    V["over_after_2022"] = ("in no month after December 2022" if not [m for m in over if m >= "2023-01"]
                            else "again in " + V["over_2026"])

    # Russia and the tariff
    t = R["tariff"]
    V.update({"tar_before": mt(t["before"], 2), "tar_y1": mt(t["year1"], 2), "tar_y1_pct": pct(t["year1"] / 2.7e6),
              "tar_y2": mt(t["year2_sofar"], 2), "tar_last": month_text(t["last"]),
              "ru_cut": pct(1 - t["y1_ru3102"] / t["h1_2025_ru3102"]), "ru_h1": kt(t["h1_2025_ru3102"]), "ru_y1": kt(t["y1_ru3102"]), "ru_jun25": kt(t["jun2025_ru3102"]),
              "ru_dec25": kt(t["dec2025_ru3102"]), "ru_jan26": kt(t["jan2026_ru3102"]),
              "ru_nh3_2021": kt(R["ru_nh3"]["2021"]), "ru_nh3_2023": kt(R["ru_nh3"]["2023"]), "ru_nh3_y": kt(R["ru_nh3"][Y]),
              "ru_nh3_y_share": pct(tr.share("ammonia", "imports", Y, "RU")), "ru_nh3_2026": kt(R["ru_nh3"]["2026"]),
              "ru_nh3_2026_share": pct(R["ru_nh3"]["2026"] / R["all_nh3"]["2026"])})
    ur = R["uan_rip"]
    V.update({"uan_rip_us": num(ur["US"]), "uan_rip_ru": num(ur["RU"]), "uan_rip_tt": num(ur["TT"])})

    # findings
    i = R["inside"]
    V.update({"comp_c": mt(i["comp_central"], 2), "comp_lo": mt(i["comp_low"], 2), "comp_hi": mt(i["comp_high"], 2),
              "swing": escape(cd.LABEL[i["swing"]]), "feed_lo": mt(i["feed_low"], 2), "feed_hi": mt(i["feed_high"], 2),
              "chem_c": kt(i["chem_central"]), "nitric_max": kt(i["nitric_max"]),
              "soymeal_t": mt(i["goods"]["soymeal"]["mass"], 1), "soybeans_t": mt(i["goods"]["soybeans"]["mass"], 1)})
    nofac_total = sum(v["mass"] for v in i["nofac"].values())
    V["nofac_mt"] = mt(nofac_total, 1)
    V["inside_share"] = pct((i["comp_central"] + i["feed_low"] + i["chem_central"]) / nd[Y]["direct_n"])

    # layers
    us = R["usgs"]
    cn = next(s for k, v, s in us["top"] if k == "china")
    V.update({"w_cn": pct(cn), "w_ru": pct(next(s for k, v, s in us["top"] if k == "russia")),
              "w_world": mt(us["world"] * 1e0, 0), "w_eg": pct(next(s for k, v, s in us["top"] if k == "egypt"))})
    lay = []
    def l2(g):
        return top_text(tr.origins(g, "imports", Y), 3) + f" (of {mt(tr.t(g, 'imports', Y), 2)} million tonnes)"
    cnt = defaultdict(int)
    for l in R["counted"]:
        k = "ammonia" if "ammonia" in l["product"].lower() else "uan" if "UAN" in l["product"] else "other"
        cnt[k] += 1
    lay.append(["Ammonia (2814 10 00)", f'China {pct(cn)}, Russia {V["w_ru"]}, United States {pct(next(s for k, v, s in us["top"] if k == "united_states"))} of world ammonia production, tonnes of nitrogen, 2024 (USGS)', l2("ammonia"),
                f'{cnt["ammonia"]} links; none names a Russian, Algerian or Trinidadian seller to an EU buyer'])
    lay.append(["Urea (3102 10)", "World production of urea not read; China leads world ammonia production but ships under 1% of the mass of EU urea imports", l2("urea"),
                "no link names a seller of Egyptian or Russian urea to an EU buyer"])
    lay.append(["UAN (3102 80 00)", "World production not read", l2("uan"), f'{cnt["uan"]} links, one naming the leading origin (Trinidad and Tobago, MHTL to Helm AG)'])
    lay.append(["Ammonium nitrate (3102 30)", "World production not read", l2("an"), "no link found"])
    lay.append(["Ammonium sulphate (3102 21 00)", "World production not read; much of it is a by-product of caprolactam and coke making", l2("amm_sulphate"), "no link found"])
    for row in lay:
        if cd.name("CN") in row[2] and "China" not in row[0]:
            pass
    cn_urea = tr.share("urea", "imports", Y, "CN")
    if cn_urea >= 0.01:
        raise SystemExit("ammonia-chain: China now ships 1% or more of the mass of EU urea imports; edit the layers table")
    V["layer_rows"] = "\n".join("        <tr>" + f'<th scope="row">{escape(a)}</th>' + "".join(f"<td>{escape(c)}</td>" for c in rest) + "</tr>" for a, *rest in lay)
    eg = tr.tn("urea", "imports", Y, "EG") / tr.t("urea", "imports", Y, "EG")
    if not eg > 0.4665:
        raise SystemExit("ammonia-chain: Egypt's urea no longer declares more nitrogen than pure urea holds; edit the grade paragraph")
    V["eg_urea_n"] = pct(eg, 1)
    V["cn_as_share"] = pct(tr.share("amm_sulphate", "imports", Y, "CN"))
    V["cn_as_mt"] = mt(tr.t("amm_sulphate", "imports", Y, "CN"), 2)
    V["cn_as_2021"] = pct(tr.share("amm_sulphate", "imports", "2021", "CN"))
    V["cn_n_share"] = pct(dict((c, s) for c, _, s in no).get("CN", 0))

    # ---- tables
    V["lines_table"] = lines_table(R)
    V["grade_table"] = grade_table(R)
    V["rel_table"] = rel_table(R)
    V["register_table"] = register_table(R)
    V["capacity_table"] = capacity_table(R)
    V["recon_table"] = recon_table(R)
    V["events_table"] = events_table(R)
    V["own_table"] = own_table(R)
    V["links_table"] = links_table(R)
    V["trade_links_table"] = trade_links_table(R)
    V["measures_table"] = measures_table(R)
    V["inside_table"] = inside_table(R)
    V["customs_table"] = customs_table(R)
    V["specs_table"] = specs_table(R)
    V["feed_table"] = feed_table(R)
    V["eu_ref_table"] = eu_ref_table(R)
    V["origin_rule"] = escape(R["own"]["origin_rule"]["binding_status"].split(" Later amendments")[0])
    V["n_links"] = str(len(R["counted"]))
    V["n_trade_links"] = str(len(R["trade_links"]))
    V["n_events"] = str(len(R["events"]["events"]))
    V["n_plants"] = str(len(R["plants"]))
    V["n_status"] = str(sum(1 for p in R["plants"] if p["status"]))
    V["n_capacity"] = str(sum(1 for p in R["plants"] if p["ammonia_capacity_t"]))
    V["n_output"] = str(sum(1 for p in R["plants"] if p["outputs"]))
    ver = defaultdict(list)
    for c in R["own"]["control"]:
        ver[c["verdict"]].append(c["origin"])
    V["v_not"] = ", ".join(ver["not independent"])
    V["v_ind"] = ", ".join(ver["independent"])
    V["v_not_and"] = ", ".join(ver["not independent"][:-1]) + " and " + ver["not independent"][-1]
    if tr.t("uan", "imports", "2021", "US") > 1000 or tr.origins("uan", "imports", "2022", 1)[0][0] != "US":
        raise SystemExit("ammonia-chain: the sentence on UAN from the United States in 2021-2022 no longer matches")
    V["us_uan_2022"] = pct(tr.share("uan", "imports", "2022", "US"))
    V["v_cannot"] = ", ".join(ver["cannot be settled"])
    V["n_not"], V["n_ind"], V["n_cannot"] = (str(len(ver[k])) for k in ("not independent", "independent", "cannot be settled"))

    # world trade by value (frozen extract)
    trj = load(TRADE)
    tyear = trj["years"][-1]
    rows = []
    bound = {"281410": "Anhydrous ammonia of every use: fertiliser, industrial and refrigerant ammonia in one line.",
             "310210": "All urea at six digits: fertiliser, technical and exhaust-fluid urea together; counts trade between EU member states."}
    for code, info in trj["codes"].items():
        item = trj["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%} of the value of world exports' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, bound.get(code, ""))
        rows.append(f'          <tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")
    V["trade_rows"] = "\n".join(rows)
    V["value_year"] = str(tyear)

    V["findings"] = findings(R, V)
    V["means"] = means(R, V)
    srcs = dict(R["docs"])
    srcs.update(inp["extra_sources"])
    V["references"] = "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a>'
                                + (f', {escape(fdate(s["date"]))}' if s.get("date") and str(s["date"])[:4].isdigit() else "")
                                + f'{cls(s.get("class") or "")}</li>'
                                for k, s in sorted(srcs.items(), key=lambda kv: kv[1]["title"].lower()) if s.get("url"))
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(V)
    page_checks(page)
    return page


def lines_table(R):
    tr, inp = R["trade"], R["inputs"]
    rows = []
    groups = ["ammonia", "urea", "uan", "an", "can", "amm_sulphate", "cn_an", "as_an_mix", "n_other", "sodium_nitrate", "nitric_acid", "aqueous_ammonia"]
    for g in groups:
        m = tr.t(g, "imports", Y)
        if g == "ammonia":
            n = m * inp["nitrogen_basis"]["ammonia_n_share"]["central"]
            nt = f'{kt(n)} (formula)'
        elif g == "nitric_acid":
            nt = f'at most {kt(m * inp["nitrogen_basis"]["nitric_acid_n_share_max"]["value"])} (strength not declared)'
            n = None
        elif g == "aqueous_ammonia":
            nt, n = "not estimated (strength not declared)", None
        else:
            n = tr.tn(g, "imports", Y)
            nt = kt(n)
        eur = tr.eur(g, "imports", Y)
        uvn = num(eur / n) if n else "&ndash;"
        rows.append([escape(cd.LABEL[g]), kt(tr.t(g, "imports", "2021")), kt(m), nt, f"{eur / 1e6:,.0f}", uvn,
                     escape(top_text(tr.origins(g, "imports", Y), 3)), kt(tr.t(g, "exports", Y))])
    return table(f"Question: in what form does nitrogen enter the EU, and from where? EU-27 imports from outside the EU by product, mass of goods in thousand tonnes for 2021 and {Y}; nitrogen in thousand tonnes as declared in the supplementary unit of heading 3102 (ammonia: the formula's share, 82.2% of the mass); value in million euro; value per tonne of nitrogen in euro; the three leading origins with their share of the mass of the product's imports in {Y}; exports to outside the EU in {Y}, thousand tonnes. Eurostat, update of {fdate(max(tr.meta['updates'])[:10])}.",
                 "EU imports of nitrogen products by form", ["Product", "Imports 2021, kt", f"Imports {Y}, kt", f"Nitrogen {Y}, kt N", "Value, EUR million", "EUR per t of nitrogen", "Leading origins (share of mass)", f"Exports {Y}, kt"],
                 rows, num_cols=(1, 2, 3, 4, 5, 7))


def grade_table(R):
    tr = R["trade"]
    rows = []
    for g in ("urea", "uan", "an", "can"):
        for c, t, s in tr.origins(g, "imports", Y):
            if t < 50000:
                continue
            n = tr.tn(g, "imports", Y, c)
            e = tr.eur(g, "imports", Y, c)
            rows.append([escape(cd.LABEL[g]), escape(cd.name(c)), kt(t), pct(n / t, 1), num(e / t), num(e / n) if n else "&ndash;"])
    return table(f"Question: does the content and the price of the nitrogen differ by origin? EU-27 imports from outside the EU in {Y}, flows of 50,000 tonnes or more: mass of goods (thousand tonnes); nitrogen declared as a share of the mass of goods; value per tonne of goods and per tonne of nitrogen in euro. The value per tonne is a signal of grade, form and timing, not a measurement of quality.",
                 "Nitrogen content and value per tonne by origin", ["Product", "Origin", "Mass, kt", "Nitrogen, share of mass", "EUR per t of goods", "EUR per t of nitrogen"], rows, num_cols=(2, 3, 4, 5))


def rel_table(R):
    rel, nd = R["rel"], R["nd"]
    rows = []
    for y in sorted(rel):
        r = rel[y]
        rows.append([y, f'{kt(r["prod"])} ± {kt(r["base"])}', kt(r["imp"]), kt(r["exp"]), kt(r["app"]), pct(r["imp_share"]),
                     kt(nd[y]["nh3_n"]), pct(r["with_nh3_share"])])
    return table("Question: how much of the straight nitrogen fertiliser used in the EU is imported? Thousand tonnes of nitrogen: EU-27 sold production of straight nitrogen fertilisers (PRODCOM, ten lines of class 20.15, with Eurostat's rounding margin), imports and exports of heading 3102 with countries outside the EU (Comext, declared nitrogen), and apparent use (production plus imports less exports); imports as a share of apparent use; the nitrogen in imported ammonia, and the import share of nitrogen if imported ammonia is counted on both sides.",
                 "Production, trade and apparent use of nitrogen fertilisers", ["Year", "Sold production, kt N", "Imports, kt N", "Exports, kt N", "Apparent use, kt N", "Imports, share of apparent use", "Nitrogen in ammonia imports, kt N", "With ammonia, share of apparent use plus ammonia"],
                 rows, num_cols=(1, 2, 3, 4, 5, 6, 7))


def register_table(R):
    rows = []
    docs = R["docs"]
    for x in R["register"]:
        p = x["plant"]
        cap = f'{kt(p["ammonia_capacity_t"])} kt ({escape(p["capacity_basis"][:60])}, {escape(fdate(str(p["capacity_date"])))})' if p["ammonia_capacity_t"] else "not published in the documents read"
        if p["status"]:
            stt = f'{escape(p["status"])}, {escape(fdate(str(p["status_date"])))} ({escape(p["status_class"] or "")})'
        else:
            stt = "no document read"
        outs = [o for o in p["outputs"] if o["product"] == "ammonia" and str(o["year"]).isdigit()]
        out = f'{kt(outs[-1]["t"])} kt in {outs[-1]["year"]}' if outs else ("quarterly figures to 2022" if p["outputs"] else "not published")
        em = x["em"]
        rows.append([escape(f'{p["site"]} ({cd.name(p["country"])})'), escape(p["owner"] or ""), cap, stt, out,
                     kt(x["base"]), kt(em["2022"]), kt(em[Y]) if x["signal"] != "2025 not in the registry file" else "not in the file",
                     escape(x["signal"])])
    return table(f"Question: which ammonia sites does the EU have, and what does the public record show of each? One row per site: owner; ammonia capacity as a company states it, with its basis and date; status with the date and class of the document that gives it; ammonia output where the company publishes it; verified emissions of the site's installations in the EU Emissions Trading System (thousand tonnes of CO2 equivalent: average of 2019 to 2021, 2022 and {Y}); and the registry signal, {Y} against the 2019-2021 average as a share of it. Emissions include other units at sites where the ammonia plant shares an installation; they are a signal of activity, not output.",
                 "Register of EU ammonia sites", ["Site", "Owner", "Ammonia capacity", "Status at source", "Ammonia output", "Emissions 2019-2021, kt", "2022, kt", f"{Y}, kt", "Registry signal"],
                 rows, num_cols=(5, 6, 7))


def capacity_table(R):
    rows = []
    for s, (n, c) in sorted(R["cap_status"].items()):
        rows.append([escape(s), str(n), kt(c)])
    tot = sum(c for _, c in R["cap_status"].values())
    rows.append(["All with a stated capacity", str(sum(n for n, _ in R["cap_status"].values())), kt(tot)])
    return table("Question: how much stated ammonia capacity is producing, and how much has stopped? Sites whose owner states an ammonia capacity, summed by the status of the document read; thousand tonnes of ammonia a year, on the owner's basis (Yara: demonstrated capacity, March 2026; BASF: the closed unit's capacity). The other sites have no capacity in the documents read and are not in these sums.",
                 "Stated ammonia capacity by status", ["Status", "Sites", "Capacity, kt NH3 a year"], rows, num_cols=(1, 2))


def recon_table(R):
    tr = R["trade"]
    reg = {"union_capacity": 8279000, "union_production": 2299135}
    yara = [p for p in R["plants"] if p["owner"] and p["owner"].startswith("Yara") and p["status"] == "producing" and p["ammonia_capacity_t"]]
    ycap = sum(p["ammonia_capacity_t"] for p in yara)
    yout = sum(next(o["t"] for o in p["outputs"] if str(o["year"]) == "2024" and o["product"] == "ammonia") for p in yara)
    R["recon"] = {"yara_cap": ycap, "yara_out_2024": yout, "yara_sites": [p["site"] for p in yara]}
    e = R["ets41"]
    rows = [
        ["UAN, EU industry (trade case, July 2023 to June 2024)", f'capacity {kt(reg["union_capacity"])} kt of UAN a year', f'production {kt(reg["union_production"])} kt of UAN',
         f'{pct(reg["union_production"] / reg["union_capacity"])} of capacity used (the regulator prints 28%)', "regulator's finding, Implementing Regulation (EU) 2026/65"],
        [f'Yara, {len(yara)} producing EU ammonia sites ({escape(", ".join(p["site"] for p in yara))})', f'demonstrated capacity {kt(ycap)} kt of ammonia a year (March 2026)',
         f'output {kt(yout)} kt of ammonia in 2024 (sum of the company\'s quarterly figures)', f'{pct(yout / ycap)} of the demonstrated capacity', "company statement; same company and sites on both sides"],
        ["EU ammonia, August 2022 (Commission) against the year 2022 (registry)", "70% of EU ammonia capacity closed in August 2022 (Commission; the industry association gives the same figure)",
         f'verified emissions of ammonia installations {pct(1 - e["by_year"]["2022"] / e["base"])} below their 2019-2021 average over the whole of 2022', "not comparable: one month of capacity against a year of emissions; both show a large cut", "official statement; official statistic"],
        ["EU ammonia, closures since 2023 (Commission) against the register", "plants with 9% of EU ammonia capacity closed for good since 2023 (Commission, May 2026; no tonnes and no list)",
         f'closed units with a stated capacity (Ludwigshafen, Tertre): {kt(R["cap_status"]["closed"][1])} kt of ammonia a year', "no EU capacity total in tonnes was found, so the two cannot be compared", "official statement; company statements"],
    ]
    return table("Question: where capacity and output can be set side by side on the same scope, what share of capacity is used? Each row compares figures of one scope only; a percentage is a share of the capacity named in the row.",
                 "Capacity against output, scope against scope", ["Scope", "Capacity", "Output or activity", "Result", "Class"], rows)


def events_table(R):
    rows = []
    ev = sorted(R["events"]["events"], key=lambda e: str(e["date"]))
    pl = {p["id"]: p for p in R["plants"]}
    for e in ev:
        site = "; ".join(pl[i]["site"] if i in pl else i for i in str(e["plant_id"]).split("; "))
        q = escape(e["quote"][:220] + ("..." if len(e["quote"]) > 220 else "")) if e.get("quote") else ""
        rows.append([escape(fdate(str(e["date"]))), escape(site), escape(e["event"]), f"&ldquo;{q}&rdquo;" if q else "", escape(e["class"]), src_link(R, e["source"], "document")])
    return table("Question: which curtailments, stops, restarts, closures and sales of EU ammonia sites are on record at source? One row per event, with the document's date, its exact words (shortened where marked) and its class of evidence. A closure announced and not confirmed is entered as announced. A percentage in the words of a document is a share of the quantity that document names.",
                 "Dated events at EU ammonia sites", ["Date", "Site", "Event", "Words of the document", "Class", "Source"], rows)


def own_table(R):
    rows = []
    for c in R["own"]["control"]:
        why = c["verdict_reason"].replace("No document fetched in this session.", "No document read.").replace(" (page text)", "")
        rows.append([escape(c["origin"]), escape(c["summary"]), f'<strong>{escape(c["verdict"])}</strong>. {escape(why)}',
                     escape(str(c["settling_document"]))])
    return table("Question: who owns and controls the plants that ship nitrogen to the EU? One row per origin: the plants and owners in the documents read; the verdict (independent, not independent, or cannot be settled) with its reason; the document that would settle what is open. Not independent means owned or controlled by a state, or by owners under EU sanctions. A percentage in this table is a share of the named company's capital.",
                 "Ownership and control by origin", ["Origin", "Plants and owners", "Verdict", "Document that would settle it"], rows)


def links_table(R):
    rows = []
    for l in R["links"]["links"]:
        vol = escape(str(l.get("volume_basis") or "not stated"))
        rows.append([escape(l["product"]), escape(l["buyer"]), escape(f'{l["seller"]} ({l["seller_country"] or "not stated"})'), escape(f'{l["relation"]}; {l["period"]}'),
                     vol, escape(l["class"]), "counted" if l["id"] in R["links"]["summary"]["counted_seller_to_buyer_links"] else "not counted (a party unnamed or the agreement unfinished)"])
    return table("Question: which named buyer in the EU is documented as supplied by which named seller? One row per statement in a document; a row is a statement, not a volume, unless a volume is given. Counted links name both parties. A percentage in a row is a share of the quantity the row names.",
                 "Documented sourcing links", ["Product", "Buyer", "Seller (country of the plant)", "Relation and period", "Volume as stated", "Class", "Counted"], rows)


def trade_links_table(R):
    rows = []
    for x in R["trade_links"]:
        rows.append([escape(cd.LABEL[x["group"]]), escape(cd.name(x["origin"])), kt(x["total"]),
                     escape("; ".join(f"{cd.name(k)} {pct(s)}" for k, _, s in x["top"]))])
    return table(f"Question: which member states import from the leading origins? Imports of each member state from the origin named, {Y}, mass of goods in thousand tonnes, and the three leading importing member states with their share of that origin's deliveries to the EU. These relations name countries, not firms (class: inference from trade).",
                 "Member states importing from the leading origins", ["Product", "Origin", f"EU imports {Y}, kt", "Leading member states (share of the origin's deliveries)"], rows, num_cols=(2,))


def measures_table(R):
    rows = []
    for m in R["measures"]:
        q = (m.get("quotes") or [{}])[0]
        qt = q.get("quote") if isinstance(q, dict) else str(q)
        rows.append([escape(m["measure"]), escape(m["act"]), escape(fdate(str(m.get("date_adopted") or ""))),
                     f"&ldquo;{escape((qt or '')[:200])}{'...' if len(qt or '') > 200 else ''}&rdquo;" if qt else "", escape(m.get("class") or "legal text")])
    return table("Question: which EU measures apply to imports of ammonia and nitrogen fertilisers? One row per legal act or group of acts, with a passage of the text. A percentage is a duty as a share of the customs value, or a share of the quantity the act names.",
                 "EU trade measures", ["Measure", "Act", "Adopted", "Words of the act", "Class"], rows)


def inside_table(R):
    i, inp = R["inside"], R["inputs"]
    rows = []
    for g, v in i["comp"].items():
        c = inp["compound_scenarios"][g]
        rows.append([escape(cd.LABEL[g]), kt(v["mass"]), f'{pct(c["low"], 1)} to {pct(c["high"], 1)}', kt(v["low"]), kt(v["central"]), kt(v["high"]), escape(c["class"])])
    for g, v in i["goods"].items():
        c = inp["goods_factors"][g]
        rows.append([escape(cd.LABEL[g]), kt(v["mass"]), f'{pct(c["low"], 1)} to {pct(c["high"], 1)}', kt(v["low"]), kt(v["central"]), kt(v["high"]), escape(c["class"])])
    for g, v in i["nofac"].items():
        rows.append([escape(cd.LABEL[g]), kt(v["mass"]), "no sourced factor", "&ndash;", "&ndash;", "&ndash;", "listed with its import mass"])
    return table(f"Question: how much nitrogen enters the EU inside goods that have no nitrogen unit? Modelled. EU-27 imports from outside the EU in {Y}: mass of goods in thousand tonnes; nitrogen as a share of the mass of goods (low to high); nitrogen in thousand tonnes on the low, central and high factor; the class of each factor.",
                 "Nitrogen inside imported goods", ["Goods", f"Mass {Y}, kt", "Nitrogen, share of mass", "Low, kt N", "Central, kt N", "High, kt N", "Basis of the factor"],
                 rows, num_cols=(1, 3, 4, 5))


def customs_table(R):
    rows = []
    for l in R["lines"]["lines"]:
        if not str(l["code"])[:1].isdigit():
            continue
        rows.append([escape(str(l["code"])), escape(str(l["text"])), escape(str(l["supplementary_unit"] or "none")), escape(str(l["mixes"] or ""))])
    split = []
    for s in R["lines"]["national_splits"]:
        split.append([escape(s["country"]), escape(str(s["hs6"])), escape(", ".join(s["codes"]) if s.get("codes") else "not read"), escape(str(s.get("mixes") if s.get("mixes") is not None else s.get("text") or ""))])
    return (table("Question: what does each customs line hold, and does it mix grades, forms or uses? EU Combined Nomenclature 2025 and 2026: legal text, supplementary unit, and what the line still mixes. A percentage is a share of the product's mass (of nitrogen, or of urea in a solution).",
                  "Customs lines and their legal text", ["Line", "Legal text", "Supplementary unit", "What the line mixes"], rows)
            + "\n" + table("Question: does a national schedule split the main lines further? TARIC (EU, ten digits), Japan (nine digits), the United States (ten digits) and China (eight or ten digits), as read. A percentage is a share of the product's mass.",
                           "Finer national lines", ["Schedule", "HS6", "Lines", "Note"], split))


def specs_table(R):
    rows = []
    for s in R["specs"]:
        if s["value"] is None and not s.get("quote"):
            continue
        v = f'{s["value"]} {s["unit"] or ""}'.strip() if s["value"] is not None else escape(str(s.get("quote") or "")[:120])
        rows.append([escape(s["product"][:110]), escape(s["parameter"][:90]), escape(str(v)), escape(str(s["basis"] or "")[:80]), src_link(R, s["source"], "document") if s.get("source") in R["docs"] else ""])
    return table("Question: which specifications decide who can buy which product? Legal thresholds of the EU's fertiliser and explosives-precursor rules, and producers' specifications; a percentage is a share of the product's mass unless the row says otherwise.",
                 "Specifications", ["Product", "Parameter", "Value", "Basis", "Source"], rows)


def feed_table(R):
    rows = []
    for r in R["refs"]["producer_country_reports"]:
        if "ownership" in r["item"] or "net income" in r["item"]:
            continue
        v = f'{num(r["value"])} {r["unit"]}' if isinstance(r["value"], (int, float)) else "not stated"
        rows.append([escape(r["country"]), escape(r["item"][:110]), escape(v), escape(str(r["year"] or "")), escape(str(r["feedstock"] or "")[:70]),
                     src_link(R, r["source"], "document") if r.get("source") in R["docs"] else ""])
    return table("Question: what feeds the plants of each origin, and what do the producing countries' own reports say? One row per figure or statement; units as given in the row. A percentage is a share of the quantity the row names.",
                 "Feedstock and producing countries' reports", ["Origin", "Item", "Value", "Year", "Feedstock", "Source"], rows)


def eu_ref_table(R):
    rows = []
    for r in R["refs"]["eu_reference_sources"]:
        rows.append([escape(r["item"][:100]), escape(str(r["finding"])[:300])])
    rel = R["rel"]
    rows.append(["Commission, COM(2022) 590: imports 30% of EU consumption of nitrogen nutrient (2021)",
                 escape(f'This page: imports of heading 3102 were {pct(rel["2021"]["imp_share"])} of the apparent use of straight nitrogen fertilisers in 2021, and {pct(rel["2021"]["with_nh3_share"])} with imported ammonia counted on both sides. The Commission does not state its method; the second figure is close to its 30%.')])
    rows.append(["Commission, COM(2022) 590: 70% of EU ammonia capacity closed in August 2022",
                 escape(f'This page: verified emissions of EU ammonia installations were {pct(1 - R["ets41"]["by_year"]["2022"] / R["ets41"]["base"])} below their 2019-2021 average over 2022 as a whole. One month of capacity and one year of emissions are different scopes.')])
    return table("Question: what do the EU's reference sources hold on nitrogen, and do they agree with this page? Each row gives what was found; a percentage is a share of the quantity the row names.",
                 "EU reference sources", ["Source or figure", "What it holds, and the comparison"], rows)


def findings(R, V):
    F = [
        (f"In {Y} the EU-27 imported {V['n3102_imp']} million tonnes of nitrogen in fertilisers of heading 3102 ({V['m3102_imp']} million tonnes of goods) and {V['nh3_imp']} million tonnes of ammonia holding {V['nh3_n']} million tonnes of nitrogen, {V['direct_n']} million tonnes of nitrogen in all; by nitrogen the leading origins were {V['n_top4']} of that total.", "official statistic; nitrogen of ammonia from its formula"),
        (f"Imports of heading 3102 were {V['imp_share_2019']} of the apparent use of straight nitrogen fertilisers in 2019, {V['imp_share_2022']} in 2022 and {V['imp_share_py']} in {PY}; EU sold production was {V['prod_2019']} million tonnes of nitrogen in 2019 (within {V['prod_base_2019']} either side) and {V['prod_2023']} million in 2023 (within {V['prod_base_2023']}), so the fall is smaller than Eurostat's rounding margin allows one to state exactly.", "official statistic"),
        (f"Verified emissions of the {V['ets_n']} registry accounts of EU installations whose main activity is ammonia production (closed accounts included) fell from an average of {V['ets_base']} million tonnes of CO2 equivalent in 2019-2021 to {V['ets_2022']} million in 2022, a fall of {V['ets_2022_pct']} of that average, and were {V['ets_y']} million in {Y}, {V['ets_y_pct']} below it. At the five sites where a company publishes ammonia output, emissions were {V['ratio_lo']} to {V['ratio_hi']} tonnes per tonne of ammonia in every year read, so at those sites emissions track output.", "official statistic; company statements for the check"),
        (f"At the European gas price, the gas in a tonne of ammonia cost about {V['gas_aug22']} euro in August 2022 (Modelled, {V['gas_low_aug22']} to {V['gas_high_aug22']} on the range of gas use), against {V['uv_aug22']} euro per tonne for ammonia imported from outside the EU that month; the gas cost was above the import value in {V['over1_n']} months between {V['over1_first']} and {V['over1_last']}, and again {V['over2_text']}.", "Modelled from official statistics and an agency's figures"),
        (f"Owners state the closure or hibernation of ammonia units at Ludwigshafen, Tertre and Grandpuits, and Azomures began mothballing at the end of 2025; the Commission says plants with 9% of EU ammonia capacity have closed for good since 2023, without a list.", "company statements; official statement"),
        (f"Russian goods under heading 3102 averaged {V['ru_h1']} thousand tonnes a month in the first half of 2025 and {V['ru_y1']} thousand tonnes a month in the first tariff year from July 2025; imports from Russia and Belarus of the lines the tariff covers came to {V['tar_y1']} million tonnes in that year, {V['tar_y1_pct']} of the 2.7 million tonne threshold. Ammonia is not covered: Russia shipped {V['ru_nh3_y']} thousand tonnes in {Y}, {V['ru_nh3_y_share']} of the mass of EU ammonia imports.", "official statistic; legal text"),
        (f"Of the origins that ship nitrogen to the EU, {V['n_not']} are not independent ({V['v_not']}), {V['n_ind']} are independent ({V['v_ind']}) and {V['n_cannot']} cannot be settled on the documents read; {V['n_links']} named seller-to-buyer links are documented, and one names the leading origin of its product.", "legal texts, company statements, regulator's findings"),
        (f"Nitrogen inside goods with no nitrogen unit came to about {V['inside_share']} of the nitrogen in direct imports: compound fertilisers held {V['comp_c']} million tonnes of nitrogen ({V['comp_lo']} to {V['comp_hi']}), soya beans and soya meal {V['feed_lo']} to {V['feed_hi']} million tonnes, and three chemicals about {V['chem_c']} thousand tonnes.", "Modelled"),
    ]
    return "\n".join(f"    <li>{escape(a)}{cls(b)}</li>" for a, b in F)


def means(R, V):
    M = [
        (f"The EU makes most of its nitrogen fertiliser, but a growing part comes from outside: imports were {V['imp_share_py']} of apparent use of straight nitrogen fertilisers in {PY}, against {V['imp_share_2019']} in 2019.", "official statistic"),
        (f"About half of the nitrogen the EU imported in {Y} came from two origins whose documented plants are not independent: Egypt and Russia together shipped {V['n_eg_ru']} of the nitrogen in imports of ammonia and heading 3102 (state control in Egypt, owners under EU sanctions in Russia).", "official statistic; legal texts; company statements"),
        (f"The 2025 tariff on Russian and Belarusian fertilisers did not cover ammonia: Russia shipped {V['ru_nh3_y_share']} of the mass of EU ammonia imports in {Y} and {V['ru_nh3_2026_share']} from January to {V['last_month_text']}, while its fertilisers under heading 3102 fell by {V['ru_cut']} of their monthly mass after July 2025.", "official statistic; legal text"),
        (f"The documented curtailments of EU ammonia plants in 2021-2022 fall in the months when the gas in a tonne of ammonia cost more than imported ammonia (Modelled); the registry shows ammonia installations {V['ets_y_pct']} below their 2019-2021 level in {Y}, and the same gap between gas cost and import value opened again in September and October 2026.", "Modelled; official statistic; company statements"),
        ("No document read names who buys Russian ammonia, Egyptian urea or Uzbek ammonium nitrate in the EU; the member-state record shows where they land, not who buys them.", "inference from trade"),
        (f"Nitrogen also enters inside compound fertilisers, chemicals and animal feed, about {V['inside_share']} of the nitrogen in direct imports, so a count of nitrogen fertiliser lines alone understates the nitrogen the EU takes from abroad.", "Modelled"),
    ]
    return "\n".join(f"    <li>{escape(a)}{cls(b)}</li>" for a, b in M)


DENOMINATOR = re.compile(r"\bof\b|share|below|above|threshold|fell|rose|nitrogen|ad valorem|duty|capacity|mass|range", re.I)


def page_checks(page):
    left = re.findall(r"\$[a-z_][a-z_0-9]*", page)
    if left:
        raise SystemExit("ammonia-chain: unfilled names in the page: " + ", ".join(sorted(set(left))[:8]))
    body = page.split("<article>", 1)[1].split("</article>", 1)[0]
    body = re.sub(r"(?s)<svg.*?</svg>", " ", body)
    for tab in re.findall(r"(?s)<table>.*?</table>", body):
        cap = re.search(r"(?s)<caption>(.*?)</caption>", tab)
        cells = re.sub(r"(?s)<caption>.*?</caption>", "", tab)
        if "%" in re.sub(r"<[^>]+>", " ", cells) and not (cap and re.search(r"share of|as a share|% of|share of the|percentage is a share", cap.group(1), re.I)):
            raise SystemExit("ammonia-chain: a table holds percentages and its caption does not say what they are a share of: "
                             + (cap.group(1)[:80] if cap else "no caption"))
    text = re.sub(r"(?s)<table>.*?</table>", " ", body)
    text = re.sub(r'(?s)<ul class="refs">.*?</ul>', " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    for sentence in re.split(r"(?<=[.:;])\s+", text):
        if re.search(r"\d\s?%", sentence) and not DENOMINATOR.search(sentence):
            raise SystemExit("ammonia-chain: a percentage without its denominator: " + " ".join(sentence.split())[:160])
    if " — " in re.sub(r"(?s)<h1>.*?</h1>|<title>.*?</title>|<meta[^>]*>", "", page):
        raise SystemExit("ammonia-chain: an em-dash in running text.")
    if page.count("<table") != page.count("</table>"):
        raise SystemExit("ammonia-chain: unbalanced tables.")


# ------------------------------------------------------------------------------------------------ build
def build():
    R = evaluate()
    inp, tr = R["inputs"], R["trade"]
    page = render(R)
    no = R["n_origins"][Y][0]
    us = R["usgs"]
    data = {
        "title": "Ammonia / nitrogen-fertilizer chain", "h1": inp["page"]["title"], "deck": inp["page"]["deck"],
        "published": True, "version": inp["page"]["date"], "question": inp["page"]["question"],
        "chokepoint": {
            "product": "Nitrogen fertilizer", "stage": "Haber–Bosch", "mechanism": "thermodynamic",
            "physics": (f"Ammonia is made from nitrogen of the air and hydrogen from natural gas (coal in China); a steam-reforming plant with the best "
                        f"available technology uses 32 GJ of gas per tonne of ammonia (IEA). Verified emissions of EU ammonia installations were "
                        f"{pct(1 - R['ets41']['by_year'][Y] / R['ets41']['base'])} below their 2019-2021 average in {Y} (EU registry)"),
            "holder": "Egypt and Russia (the EU's imported nitrogen) · Russia, Algeria and Trinidad and Tobago (the EU's imported ammonia) · China (world ammonia production)",
            "share": (f"{top_text(no, 4)} of the nitrogen in EU-27 imports of ammonia and heading 3102 ({Y}, Eurostat); "
                      f"{top_text(tr.origins('ammonia', 'imports', Y), 3)} of the mass of EU ammonia imports ({Y}, Eurostat); "
                      f"China {pct(next(s for k, v, s in us['top'] if k == 'china'))} of world ammonia production (2024, USGS, nitrogen content)"),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../phosphate-food-chain/phosphate-food-chain", "label": "Phosphate / food chain"},
                    {"href": "../electrolyser-chain/electrolyser-chain", "label": "Electrolyser chain"}],
        "sources": {k: v for k, v in inp["extra_sources"].items()},
        "documents": "data/documents.json",
        "three_layers": {
            "ammonia": {"world_production_2024_usgs": [[k, v, round(s, 4)] for k, v, s in us["top"][:6]],
                        "eu_imports": [[c, round(t), round(s, 4)] for c, t, s in tr.origins("ammonia", "imports", Y, 6)],
                        "links_counted": sum(1 for l in R["counted"] if "ammonia" in l["product"].lower())},
            "urea": {"eu_imports": [[c, round(t), round(s, 4)] for c, t, s in tr.origins("urea", "imports", Y, 6)], "links_counted": 0},
            "uan": {"eu_imports": [[c, round(t), round(s, 4)] for c, t, s in tr.origins("uan", "imports", Y, 6)],
                    "links_counted": sum(1 for l in R["counted"] if "UAN" in l["product"])},
            "ammonium_nitrate": {"eu_imports": [[c, round(t), round(s, 4)] for c, t, s in tr.origins("an", "imports", Y, 6)], "links_counted": 0},
        },
        "results": {
            "year": Y, "comext_update": max(tr.meta["updates"]), "last_month": tr.last_month,
            "nitrogen_imports_t": {y: {k: round(v) for k, v in d.items()} for y, d in R["nd"].items()},
            "nitrogen_origins": {y: [[c, round(t), round(s, 4)] for c, t, s in v[0][:10]] for y, v in R["n_origins"].items()},
            "straight_n_fertilisers": {y: {k: (round(v, 4) if isinstance(v, float) and v < 1 else (round(v) if isinstance(v, float) else v)) for k, v in d.items()} for y, d in R["rel"].items()},
            "ets_ammonia_code41_t": R["ets41"]["by_year"], "ets_base_2019_2021_t": round(R["ets41"]["base"]),
            "emissions_per_t_ammonia": {k: {y: round(v, 3) for y, v in d.items()} for k, d in R["ratio"].items()},
            "gas_cost_modelled_eur_per_t": {m: {"central": round(g["cost"]), "low": round(g["cost_low"]), "high": round(g["cost_high"]),
                                                "import_value_eur_per_t": round(g["uv"]) if g["uv"] else None} for m, g in R["gas"].items()},
            "tariff_lines_ru_by_t": {k: (round(v) if isinstance(v, float) else v) for k, v in R["tariff"].items()},
            "russian_ammonia_t": {k: round(v) for k, v in R["ru_nh3"].items()},
            "uan_review_period_eurostat_t": {k: round(v) for k, v in R["uan_rip"].items()},
            "inside_goods_modelled_t_n": {"compound_low": round(R["inside"]["comp_low"]), "compound_central": round(R["inside"]["comp_central"]),
                                          "compound_high": round(R["inside"]["comp_high"]), "feed_low": round(R["inside"]["feed_low"]),
                                          "feed_high": round(R["inside"]["feed_high"]), "chemicals_central": round(R["inside"]["chem_central"]),
                                          "moves_most": R["inside"]["swing"]},
            "capacity_by_status_t": {k: {"sites": v[0], "t_nh3": round(v[1])} for k, v in R["cap_status"].items()},
            "reconciliation": R.get("recon"),
            "links_counted": len(R["counted"]), "links_from_trade": len(R["trade_links"]),
        },
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote ammonia_chain.json and ammonia-chain.html: {mt(R['nd'][Y]['direct_n'], 1)} Mt of nitrogen imported in {Y} ({top_text(no, 3)})")


if __name__ == "__main__":
    build()
