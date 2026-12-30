"""Calculations of the ammonia study on the tables in data/ (no HTML, no writing). Read by record_ammonia.py."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EU = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
YEARS = [str(y) for y in range(2019, 2026)]
EXT = "EXT_EU27_2020"
NAMES = {
    "RU": "Russia", "BY": "Belarus", "EG": "Egypt", "DZ": "Algeria", "TT": "Trinidad and Tobago", "US": "United States",
    "TR": "Türkiye", "GE": "Georgia", "UZ": "Uzbekistan", "KZ": "Kazakhstan", "TM": "Turkmenistan", "QA": "Qatar",
    "OM": "Oman", "SA": "Saudi Arabia", "NG": "Nigeria", "CN": "China", "NO": "Norway", "GB": "United Kingdom",
    "UA": "Ukraine", "MA": "Morocco", "TN": "Tunisia", "JO": "Jordan", "XS": "Serbia", "CH": "Switzerland",
    "BR": "Brazil", "AR": "Argentina", "PY": "Paraguay", "CA": "Canada", "IN": "India", "KR": "South Korea",
    "JP": "Japan", "ID": "Indonesia", "MY": "Malaysia", "VN": "Viet Nam", "CL": "Chile", "LY": "Libya", "IR": "Iran",
    "BA": "Bosnia and Herzegovina", "MD": "Moldova", "IL": "Israel", "TW": "Taiwan", "AE": "United Arab Emirates",
    "BH": "Bahrain", "KW": "Kuwait", "AZ": "Azerbaijan", "MK": "North Macedonia", "PK": "Pakistan", "LT": "Lithuania",
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark",
    "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France", "GR": "Greece", "HR": "Croatia", "HU": "Hungary",
    "IE": "Ireland", "IT": "Italy", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia",
}

# product groups: customs lines summed (legal texts in data/customs_lines.json); 3102 10 10 was split on 1 January 2025
GROUPS = {
    "ammonia": ["28141000"],
    "aqueous_ammonia": ["28142000"],
    "nitric_acid": ["28080000"],
    "urea": ["31021010", "31021012", "31021015", "31021019", "31021090"],
    "urea_solid": ["31021010", "31021019", "31021090"],
    "urea_solution": ["31021012", "31021015"],
    "amm_sulphate": ["31022100"],
    "as_an_mix": ["31022900"],
    "an": ["31023010", "31023090"],
    "can": ["31024010", "31024090"],
    "sodium_nitrate": ["31025000", "31025010", "31025090"],
    "cn_an": ["31026000"],
    "uan": ["31028000"],
    "n_other": ["31029000"],
    "npk_hi": ["31052010"], "npk_lo": ["31052090"], "dap": ["31053000"], "map": ["31054000"],
    "np_nitrate": ["31055100"], "np_other": ["31055900"], "nk_hi": ["31059020"], "c3105_other": ["31059080"],
    "c3105_packs": ["31051000"],
    "melamine": ["29336100"], "caprolactam": ["29337100"], "acrylonitrile": ["29261000"],
    "soybeans": ["12019000"], "soymeal": ["23040000"],
    "maize": ["10059000"], "ddgs": ["23033000"], "sunflower_meal": ["23063000"], "rapeseed_meal": ["23064100", "23064900"],
    "palm_kernel_meal": ["23066000"], "polyamide": ["39081000", "39089000"], "isocyanates": ["29291000"],
    "amino_resins": ["39091000", "39092000"],
}
G3102 = ["urea", "amm_sulphate", "as_an_mix", "an", "can", "sodium_nitrate", "cn_an", "uan", "n_other"]
LABEL = {
    "ammonia": "Anhydrous ammonia", "aqueous_ammonia": "Ammonia in aqueous solution", "nitric_acid": "Nitric acid",
    "urea": "Urea", "urea_solid": "Urea, solid and other", "urea_solution": "Urea in solution (from 2025)",
    "amm_sulphate": "Ammonium sulphate", "as_an_mix": "Ammonium sulphate-nitrate mixtures", "an": "Ammonium nitrate",
    "can": "Ammonium nitrate with calcium carbonate (CAN)", "sodium_nitrate": "Sodium nitrate",
    "cn_an": "Calcium nitrate and ammonium nitrate", "uan": "Urea-ammonium nitrate solution (UAN)",
    "n_other": "Other nitrogenous fertilisers", "npk_hi": "NPK, more than 10% nitrogen by weight",
    "npk_lo": "NPK, 10% nitrogen or less by weight", "dap": "Diammonium phosphate (DAP)", "map": "Monoammonium phosphate (MAP)",
    "np_nitrate": "NP fertilisers with nitrates", "np_other": "Other NP fertilisers", "nk_hi": "Other fertilisers, more than 10% nitrogen by weight",
    "c3105_other": "Other fertilisers of heading 3105", "c3105_packs": "Fertilisers in packages of 10 kg or less",
    "melamine": "Melamine", "caprolactam": "Caprolactam", "acrylonitrile": "Acrylonitrile", "soybeans": "Soya beans",
    "soymeal": "Soya-bean meal and oilcake", "maize": "Maize (not for sowing)", "ddgs": "Distillers' and brewers' dregs",
    "sunflower_meal": "Sunflower meal", "rapeseed_meal": "Rapeseed meal", "palm_kernel_meal": "Palm-kernel meal",
    "polyamide": "Polyamides in primary forms", "isocyanates": "Isocyanates", "amino_resins": "Urea and melamine resins",
}


def name(c):
    return NAMES.get(c, c)


def is_origin(c):
    """a country outside the EU (not an aggregate and not a member state)"""
    return len(c) == 2 and c not in EU and c not in ("EU", "EA")


def _f(x):
    return float(x) if x not in ("", None) else 0.0


class Trade:
    """EU-27 trade from data/eu_trade_annual.csv, eu_monthly.csv and eu_members_annual.csv (Eurostat Comext)."""

    def __init__(self):
        self.a = defaultdict(dict)                     # (code, flow, year) -> {country: (kg, eur, kg_n)}
        with (DATA / "eu_trade_annual.csv").open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                self.a[(r["code"], r["flow"], r["year"])][r["country"]] = (_f(r["kg"]), _f(r["eur"]), _f(r["kg_n"]))
        self.m = defaultdict(dict)                     # (code, month) -> {country: (kg, eur)}
        with (DATA / "eu_monthly.csv").open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                self.m[(r["code"], r["month"])][r["country"]] = (_f(r["kg"]), _f(r["eur"]))
        self.mem = defaultdict(dict)                   # (code, year, importer) -> {origin: (kg, eur)}
        with (DATA / "eu_members_annual.csv").open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                self.mem[(r["code"], r["year"], r["importer"])][r["origin"]] = (_f(r["kg"]), _f(r["eur"]))
        self.meta = json.loads((DATA / "eurostat_meta.json").read_text(encoding="utf-8"))
        self.months = sorted({k[1] for k in self.m if k[0] == "28141000" and self.m[k].get(EXT, (0,))[0] > 0})
        self.last_month = self.months[-1]

    # annual, tonnes (or tonnes of nitrogen, or euro) for a group, outside-EU total or one origin
    def get(self, group, flow, year, country=EXT, idx=0):
        return sum(self.a.get((c, flow, year), {}).get(country, (0, 0, 0))[idx] for c in GROUPS[group]) / (1000 if idx != 1 else 1)

    def t(self, group, flow, year, country=EXT):
        return self.get(group, flow, year, country, 0)

    def eur(self, group, flow, year, country=EXT):
        return self.get(group, flow, year, country, 1)

    def tn(self, group, flow, year, country=EXT):
        return self.get(group, flow, year, country, 2)

    def origins(self, group, flow, year, n=None, idx=0):
        """[(country, tonnes, share of the outside-EU total)] largest first"""
        tot = self.get(group, flow, year, EXT, idx)
        acc = defaultdict(float)
        for c in GROUPS[group]:
            for k, v in self.a.get((c, flow, year), {}).items():
                if is_origin(k):
                    acc[k] += v[idx] / (1000 if idx != 1 else 1)
        out = sorted(((k, v, v / tot if tot else 0) for k, v in acc.items() if v > 0), key=lambda x: -x[1])
        return out[:n] if n else out

    def share(self, group, flow, year, country, idx=0):
        tot = self.get(group, flow, year, EXT, idx)
        return self.get(group, flow, year, country, idx) / tot if tot else 0.0

    def mt(self, group, month, country=EXT, idx=0):
        """monthly tonnes (idx 0) or euro (idx 1), imports"""
        return sum(self.m.get((c, month), {}).get(country, (0, 0))[idx] for c in self._mcodes(group)) / (1000 if idx == 0 else 1)

    def _mcodes(self, group):
        return {"urea": ["310210"], "an": ["310230"], "can": ["310240"]}.get(group, GROUPS[group])

    def span(self, group, country, first, last):
        return sum(self.mt(group, mo, country) for mo in self.months if first <= mo <= last)

    def code_month(self, code, month, country):
        return self.m.get((code, month), {}).get(country, (0, 0))[0] / 1000

    def member_imports(self, group, year, origin):
        """{importer: tonnes} from one origin"""
        code = {"urea": "310210", "an": "310230", "can": "310240"}.get(group, GROUPS[group][0])
        out = {}
        for (c, y, imp), d in self.mem.items():
            if c == code and y == year and imp in EU:
                v = d.get(origin, (0, 0))[0] / 1000
                if v > 0:
                    out[imp] = v
        return dict(sorted(out.items(), key=lambda x: -x[1]))


class Prodcom:
    """EU-27 sold production (Eurostat PRODCOM, DS-059358): {code: {year: {indicator: value}}}"""

    def __init__(self):
        self.d = defaultdict(lambda: defaultdict(dict))
        self.label = {}
        with (DATA / "eu_prodcom.csv").open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                self.d[r["code"]][r["year"]][r["indicator"]] = r["value"]
                self.label[r["code"]] = r["label"]

    def q(self, code, year):
        """(quantity, rounding base, flag, unit); the published figure lies within quantity +- base when flagged :R"""
        x = self.d[code].get(year, {})
        if "PRODQNT" not in x:
            return None
        return float(x["PRODQNT"]), float(x.get("PQNTBASE") or 0), x.get("PQNTFLAG", ""), x.get("QNTUNIT", "")


STRAIGHT_N = ["20153130", "20153180", "20153200", "20153300", "20153400", "20153530", "20153580", "20153600",
              "20153930", "20153990"]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def prices():
    out = {}
    with (DATA / "prices_monthly.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out[r["month"]] = {k: (float(v) if v else None) for k, v in r.items() if k != "month"}
    return out


GJ_PER_MMBTU = 1.055056
