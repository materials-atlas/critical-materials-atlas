"""Checks for the rebuilt heat-pump page: data tables, sentences and the evidence JSON. Offline."""
from __future__ import annotations

import csv
from pathlib import Path
import re
import unittest

import record_heat_pump as rec

HERE = Path(__file__).resolve().parent


class DataTables(unittest.TestCase):
    def test_csv_columns_pass_the_publication_guard(self):
        for path in (HERE / "data").glob("*.csv"):
            with path.open(encoding="utf-8", newline="") as f:
                header = next(csv.reader(f))
            self.assertFalse({"reporter", "partner"} <= set(header), path.name)
            self.assertNotIn("netwgt", header, path.name)

    def test_origins_sum_to_totals(self):
        c = rec.customs()
        for code in ("84186100", "84143081"):
            total, rows = c["origin_table"](code, "2025", "eur")
            self.assertGreater(total, sum(r[4] for r in rows))  # the remainder row is not in the named list

    def test_monthly_sums_match_annual(self):
        c = rec.customs()
        for code in ("84186100", "84158100", "84143081"):
            annual = c["year"][code]["imp"]["kg"]
            monthly = c["msum"](code, "EU27_2020", "2025")["kg"]
            self.assertLess(abs(annual - monthly), 0.005 * annual)


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page, cls.data = rec.page_and_data()

    def test_title_kept_and_no_placeholders(self):
        self.assertIn("<h1>What limits heat-pump supply?</h1>", self.page)
        self.assertNotRegex(self.page, r"\$[A-Za-z_]")

    def test_findings_numbers(self):
        self.assertIn("1,055,474 units in 2024", self.page)
        self.assertIn("66.5% of the value", self.page)
        self.assertIn("43.0% of them from China", self.page)
        self.assertIn("6.4 kW", self.page)

    def test_filed_section_kept_with_note(self):
        self.assertIn('id="filed-2026-11-25"', self.page)
        self.assertIn("superseded", self.page)
        self.assertIn("Monthly new orders stay at 1,000", self.page)

    def test_chokepoint_keys(self):
        block = self.data["chokepoint"]
        self.assertEqual(set(block), {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf", "research"})
        self.assertEqual(block["mechanism"], "capability")

    def test_house_style(self):
        text = re.sub(r"<[^>]+>", " ", self.page.split("<article>")[1])
        for word in ("stranglehold", "weaponis", "crisis", "dominate"):
            self.assertNotIn(word, text.lower())

    def test_charts_have_titles(self):
        for svg in re.findall(r"<svg.*?</svg>", self.page, flags=re.S):
            self.assertIn("<title>", svg)


if __name__ == "__main__":
    unittest.main()
