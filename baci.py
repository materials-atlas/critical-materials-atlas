# -*- coding: utf-8 -*-
"""CEPII BACI, the one door. Phase 2 of ARCHITECTURE.md.

WHY THIS FILE EXISTS
Measured by running every builder under an audit hook: 56 builders open raw/baci/ themselves - 39
unzip the archives, 15 read only the country-code file - and 53 of them hold their own copy of the
country mapping. Twenty carry an identical two-line override dict (Taiwan, and Namibia whose ISO2
"NA" collides with the missing-value sentinel). Identical today by luck: nothing enforces it, and
one correction to that mapping would have to be made in twenty places, which is exactly how the
Republic-of-Congo fix had to be made twice.

So this is the only legal reader of raw/baci/. Everything else reads the extract through it.

WHAT IT SERVES
- countries()   the BACI numeric code -> iso2, iso3, name, with the two overrides applied ONCE.
- year(y)       one archive member as a DataFrame: t, i, j, k, v, q - the whole basket, ~11M rows
                for a recent year - read from extract/baci/<HS>/Y<year>.parquet, not the zip.
                i and j come back as BACI numeric codes; ask for iso='iso3' or 'iso2' to map them.
- years(...)    several, concatenated.
- crm_codes()   the 47 HS6 codes the atlas tracks (out/crosswalk.json, the superset of the
                pipeline's 31), so year(y, codes=crm_codes()) is the cube-grain subset.

WHAT IT PRESERVES, DELIBERATELY
- k is a STRING. HS codes carry leading zeros (010121) and any integer inference destroys them.
- v and q are floats with NULL where BACI wrote the literal NA. Readers that used to test for
  the string "NA" must test isna() instead - the acceptance harness catches any that were missed.
- i and j stay numeric until you ask, because some readers key on the number and some on ISO.

WHAT IT DOES NOT DO
It does not open a zip. extract_baci.py (top level, one writer) does that, once, and this module
refuses to serve a year that has not been extracted rather than quietly falling back to the
archive - a fallback would be a second door.
"""
import csv
import functools
import json
import os

import pandas as pd

ROOT = os.environ.get('ATLAS_ROOT', os.path.dirname(os.path.abspath(__file__)))  # same convention as build_*.py; CI sets ATLAS_ROOT=fixtures
RAW = os.path.join(ROOT, 'raw', 'baci')
EXTRACT = os.path.join(ROOT, 'extract', 'baci')
VINTAGE = 'V202601'

# Which years each nomenclature archive holds. NOT a partition: CEPII publishes every nomenclature
# for all years since it began, so 2017-2024 exist in BOTH HS02 and HS17, and they are different
# tables - the same shipment coded under a 2002 classification and a 2017 one. The first version
# of this file mapped year -> nomenclature and served HS17 to a reader that had always read HS02;
# the acceptance harness caught it as a 37% change in build_avalidate. Which nomenclature to read
# is the READER'S choice, and year() takes it as `nom`.
NOMENCLATURE = {'HS02': range(2002, 2025), 'HS17': range(2017, 2025),
                # HS92 (added 18 Nov 2026): the edition the monthly-BACI replication was checked
                # against for 1995-2024 (reconcile/MONTHLY_BACI.md). Held on the server only; on a
                # machine without the archive nothing is extracted and available() says so.
                'HS92': range(1995, 2025)}

# QUANTITY REPAIRS. CEPII's published file carries a few flows whose tonnage breaks from the flow's
# own history while its value does not - the unit value jumps several-fold for one year. Found by
# scanning every critical code for large flows (>5% of a code-year's value) whose unit value moved
# >3x against the same flow's neighbouring years with value roughly unchanged. A flow is repaired
# ONLY when an independent source confirms the repaired level; the rest are listed, not changed.
# The repair is applied by extract_baci.py (the one writer), so every reader sees it, and the
# extract marks the row in q_flag. The repaired q is the flow's value divided by its median unit
# value in the surrounding years (2021, 2022, 2024).
QUANTITY_REPAIRS = {
    # (nomenclature, year, hs6, exporter, importer): (repaired q in tonnes, evidence)
    ('HS02', 2023, '260600', 324, 156): (
        99890928.0,
        'Guinea -> China bauxite 2023: BACI V202601 has 13,785,076 t for $6.39bn ($464/t against '
        '$64/t in 2022 and $69/t in 2024). China imported 141.6 Mt of bauxite in 2023, about 70% '
        'from Guinea (GlobalData, via Mining Technology, 2024) - i.e. ~99 Mt, which the repaired '
        '99.9 Mt matches. Without the repair, world bauxite trade reads 72.6 Mt in 2023 between '
        '155.8 Mt (2022) and 183.3 Mt (2024).'),
    ('HS17', 2023, '260600', 324, 156): (99890928.0, 'same flow in the HS17 file; see HS02'),
    # WITHHELD (q = None): tonnage that cannot be right and has no history to repair from. The value
    # is kept; only the tonnes are blanked, so no share or unit value is built on them.
    ('HS02', 2024, '284690', 792, 204): (None, _REE_BENIN := (
        'Rare-earth compounds (284690) at ~$50/t: Turkey -> Benin 2024 carries 40,700 t for $2.15m, '
        'and Turkmenistan -> Benin 2019 27,500 t for $1.27m, against a line average of ~$14,200/t in '
        '2024. Round tonnages, a destination with no rare-earth industry, and neither exporter had '
        'shipped more than 65 t of the line before. Unblanked, Turkey becomes the second-largest exporter from nothing (24% of 2024 world tonnage).')),
    ('HS17', 2024, '284690', 792, 204): (None, _REE_BENIN),
    ('HS02', 2019, '284690', 795, 204): (None, _REE_BENIN),
    ('HS17', 2019, '284690', 795, 204): (None, _REE_BENIN),
    ('HS02', 2004, '284690', 842, 484): (None, 'USA -> Mexico 2004: 30,384 t of rare-earth compounds for '
                                               '$3.42m ($112/t) - the same order of error, 2% of the line price.'),
    # Added 30 Nov 2026, found by the copper, zinc and silver evidence reviews (same test: a large flow
    # priced at a small fraction of the product, and more tonnes than the exporter produces).
    **{(n_, y_, '260300', 598, j_): (None, _PNG_CU := (
        'Papua New Guinea -> North Korea, the Philippines, Germany and India, copper ores and concentrates '
        '2019-2022: 1.1 to 21.3 Mt per flow at $3-26/t, against $1,500-3,000/t for concentrate on the '
        'same line. USGS puts Papua New Guinea at 75,800 t of copper mined in 2022; unblanked, these flows '
        'make it 13-38% of world concentrate tonnage.'))
       for n_ in ('HS02', 'HS17')
       for y_, j_ in ((2019, 408), (2019, 608), (2020, 408), (2020, 608), (2020, 276), (2020, 699),
                      (2021, 408), (2022, 408), (2022, 608))},
    ('HS02', 2024, '790111', 724, 484): (None, _ESP_ZN := (
        'Spain -> Mexico 2024, unwrought zinc >=99.99%: 5,012,760 t for $50m ($10/t, against about '
        '$2,800/t for zinc that year). That is ten times Spain\'s smelter output and 61% of world tonnage '
        'on the line; the dollar value is kept.')),
    ('HS17', 2024, '790111', 724, 484): (None, _ESP_ZN),
    ('HS02', 2024, '710691', 643, 51): (None, _RUS_AG := (
        'Russia -> Armenia 2024, unwrought silver: 4,989 t for $389m ($78/kg, about a tenth of the 2024 '
        'silver price of roughly $900/kg). The value may be real; the tonnage cannot be. Unblanked it is '
        '15% of world tonnage on the line.')),
    ('HS17', 2024, '710691', 643, 51): (None, _RUS_AG),
}

# The two overrides that twenty files carried separately. Taiwan is not in CEPII's ISO table;
# Namibia's ISO2 is the string "NA", which every csv reader on earth treats as missing.
FORCE = {
    '490': {'iso2': 'TW', 'iso3': 'TWN', 'name': 'Taiwan'},
    '516': {'iso2': 'NA', 'iso3': 'NAM', 'name': 'Namibia'},
}


class NotExtracted(Exception):
    """The year exists in the archive but not in extract/. Run extract_baci.py."""


# MISCLASSIFIED FLOWS: the value is real but it is not the product the code names. Flagged at
# extraction in every year and nomenclature; year() leaves them out unless asked, so every reader of
# the code sees the same line. The tonnes and dollars are kept in the extract for anyone who wants them.
MISCLASSIFIED = {
    # (hs6, exporter, importer): evidence
    ('280530', 36, 458): (
        'Australia -> Malaysia on "rare-earth metals, scandium and yttrium" is Mt Weld concentrate for '
        "Lynas's Malaysian separation plant, not metal: every tonne goes to Malaysia, at $2,500-5,200/t "
        '(2017-2024), where metal on the same line sells at $12,000-118,000/t (China, Japan, USA). '
        'Australia makes no rare-earth metal at this scale. Included, it made Australia a quarter of '
        'world rare-earth METAL exports by value and 65-70% by tonnage.'),
}


def nomenclature(year):
    """The DEFAULT nomenclature for a year when the caller does not say: the newest that holds it.
    A reader that always read HS02 - the cube ingest, the anchor validation, the trend work -
    must pass nom='HS02' explicitly; that is a property of the reader, not of the year."""
    for nom in ('HS17', 'HS02'):
        if year in NOMENCLATURE[nom]:
            return nom
    raise ValueError('BACI %s has no year %s' % (VINTAGE, year))


def path(year, nom=None):
    nom = nom or nomenclature(year)
    if year not in NOMENCLATURE[nom]:
        raise ValueError('BACI %s %s has no year %s' % (VINTAGE, nom, year))
    return os.path.join(EXTRACT, nom, 'Y%d.parquet' % year)


def _extracted(p):
    # DuckDB creates its target before it fails, so a 0-byte parquet can exist. Existence is not
    # extraction; the accessor once reported "extracted years: 2024" over an empty file.
    try:
        return os.path.getsize(p) > 1024
    except OSError:
        return False


def available(nom=None):
    """Years actually present in extract/ for one nomenclature (or all), so a caller can plan."""
    out = []
    for n, yrs in NOMENCLATURE.items():
        if nom and n != nom:
            continue
        for y in yrs:
            if _extracted(path(y, n)):
                out.append((n, y))
    return out


@functools.lru_cache(maxsize=1)
def countries():
    """BACI numeric code -> iso2, iso3, name. One table, the overrides applied once."""
    p = os.path.join(RAW, 'country_codes_%s.csv' % VINTAGE)
    rows = {}
    with open(p, encoding='utf-8-sig', newline='') as fh:
        for r in csv.DictReader(fh):
            code = (r.get('country_code') or '').strip()
            if not code:
                continue
            rows[code] = {
                'code': code,
                'iso2': (r.get('country_iso2') or '').strip() or None,
                'iso3': (r.get('country_iso3') or '').strip() or None,
                'name': (r.get('country_name') or '').strip() or None,
            }
    for code, fix in FORCE.items():
        rows.setdefault(code, {'code': code, 'iso2': None, 'iso3': None, 'name': None}).update(fix)
    df = pd.DataFrame(sorted(rows.values(), key=lambda x: int(x['code'])))
    return df.set_index('code', drop=False)


@functools.lru_cache(maxsize=1)
def _country_text():
    p = os.path.join(RAW, 'country_codes_%s.csv' % VINTAGE)
    with open(p, encoding='utf-8-sig') as fh:
        return fh.read()


def country_file():
    """The country table as an in-memory CSV, VERBATIM from disk. No overrides.

    This is the migration's safety valve. A legacy reader did open(country_codes_V202601.csv)
    and then its own csv.DictReader or pd.read_csv with its own filters and its own NA handling.
    Handing it the same text lets it keep every one of those choices unchanged - including
    pd.read_csv turning Namibia's 'NA' into NaN (wrong, but what it did) and CEPII's 'S19'
    placeholder for Taiwan (wrong, but what it said). The migration must change NOTHING; the
    corrected views are countries(), code_maps() and country_frame(), and moving a reader onto
    them is a separate, deliberate change with its own accepted diff.
    """
    import io as _io
    return _io.StringIO(_country_text())


@functools.lru_cache(maxsize=4)
def _product_text(nom):
    p = os.path.join(RAW, 'product_codes_%s_%s.csv' % (nom, VINTAGE))
    with open(p, encoding='utf-8-sig') as fh:
        return fh.read()


def product_file(nom='HS17'):
    """CEPII's product-code table for one nomenclature, verbatim, as an in-memory CSV.
    Same safety valve as country_file(): a reader that did pd.read_csv(product_codes_HS17...)
    keeps its own dtype and parsing choices unchanged."""
    import io as _io
    return _io.StringIO(_product_text(nom))


class _NoArchive:
    """A context manager that opens nothing.

    build_trend_robustness.py wraps its year loop in `with zipfile.ZipFile(ZIP) as zf:` and passes
    zf down to a function that no longer needs it. Replacing the archive with this keeps the
    block's shape - and its indentation - intact while opening no file. It yields None so any
    surviving use of zf fails loudly instead of quietly reading the zip."""
    def __enter__(self):
        return None

    def __exit__(self, *a):
        return False


def no_archive():
    return _NoArchive()


def country_rows():
    """csv.DictReader over the verbatim table: dicts keyed country_code, country_name,
    country_iso2, country_iso3, exactly as the file gives them. No overrides."""
    return list(csv.DictReader(country_file()))


def country_frame():
    """Same table as a DataFrame with the CSV's column names, for readers that did pd.read_csv.
    One deliberate difference: pd.read_csv turned Namibia's 'NA' into NaN and every such reader
    silently dropped the country. Here it is a real code. The acceptance harness records that as
    an accepted change, by name, per reader."""
    c = countries()
    df = pd.DataFrame({'country_code': c['code'].astype(int).values,
                       'country_name': c['name'].values,
                       'country_iso2': c['iso2'].values,
                       'country_iso3': c['iso3'].values})
    return df.reset_index(drop=True)


def code_maps():
    """The dicts the old readers built by hand: num->iso2, num->iso3, iso2->name."""
    c = countries()
    num2iso2 = {k: v for k, v in c['iso2'].items() if v}
    num2iso3 = {k: v for k, v in c['iso3'].items() if v}
    iso2name = {v['iso2']: v['name'] for _, v in c.iterrows() if v['iso2']}
    return num2iso2, num2iso3, iso2name


@functools.lru_cache(maxsize=1)
def crm_codes():
    cw = json.load(open(os.path.join(ROOT, 'out', 'crosswalk.json'), encoding='utf-8'))
    return frozenset(str(c) for v in cw.values()
                     for c in (v.get('ore_hs') or []) + (v.get('refined_hs') or []) + (v.get('compound_hs') or []))


def year(y, columns=None, codes=None, iso=None, nom=None, keep_misclassified=False):
    """One year of BACI. columns: subset of t,i,j,k,v,q. codes: keep only these HS6.
    iso: None (numeric i/j), 'iso3' or 'iso2' - adds i_iso / j_iso columns.
    nom: 'HS02' or 'HS17'. None = the newest nomenclature holding the year. A reader that has
    always read HS02 must say so: for 2017-2024 the two are different tables."""
    nom = nom or nomenclature(y)
    p = path(y, nom)
    if not _extracted(p):
        raise NotExtracted('BACI %s %d is not in extract/ - run: python extract_baci.py' % (nom, y))
    want = list(columns) if columns else ['t', 'i', 'j', 'k', 'v', 'q']
    need = set(want) | ({'k'} if codes else set()) | ({'i', 'j'} if iso else set())
    df = pd.read_parquet(p, columns=sorted(need, key=['t', 'i', 'j', 'k', 'v', 'q'].index) + ['q_flag'])
    if not keep_misclassified:
        df = df[~df['q_flag'].fillna('').str.startswith('misclassified')]
    df = df.drop(columns=['q_flag'])
    if codes:
        df = df[df['k'].isin(set(codes))]
    if iso:
        m = countries()[iso]
        df = df.assign(i_iso=df['i'].astype(str).map(m), j_iso=df['j'].astype(str).map(m))
    keep = [c for c in ['t', 'i', 'j', 'k', 'v', 'q'] if c in want]
    if iso:
        keep += ['i_iso', 'j_iso']
    return df[keep].reset_index(drop=True)


def years(ys, **kw):
    return pd.concat([year(y, **kw) for y in ys], ignore_index=True)


if __name__ == '__main__':
    for nom in NOMENCLATURE:
        ys = [y for n, y in available(nom)]
        print('BACI %s %s  extracted years: %s' % (VINTAGE, nom, ('%d..%d (%d)' % (ys[0], ys[-1], len(ys))) if ys else 'NONE'))
    c = countries()
    print('countries: %d codes | with iso3: %d | forced: %s' % (len(c), c['iso3'].notna().sum(), ', '.join(FORCE)))
    print('CRM codes: %d' % len(crm_codes()))
