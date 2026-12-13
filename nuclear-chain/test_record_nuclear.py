"""Test the published threshold and addendum accounting from pinned inputs."""

import json
from pathlib import Path
import unittest

from record_nuclear import (
    calculate, enriched_imports, inventory_accounting, rebuild, replacement_threshold, scenario_addendum,
    swu_per_kg, trade_rows, uranium_fractions,
)


class ReplacementTests(unittest.TestCase):
    def test_delayed_eu_enrichment_using_nine_months_of_inventory(self):
        result = replacement_threshold(2735, 12, 6, 9)
        self.assertEqual(result["gross_loss"], 2735)
        self.assertEqual(result["minimum_annual_replacement"], 1367.5)
        self.assertEqual(result["uncovered_before_replacements"], 0)
        inventory = inventory_accounting(result)
        self.assertEqual(inventory["opening_compatible_inventory_assumed"], 2051.25)
        self.assertEqual(inventory["drawn_before_replacements"], 1367.5)
        self.assertEqual(inventory["drawn_by_scenario_end"], 2051.25)
        self.assertEqual(inventory["opening_reserve_remaining_at_end"], 0)
        self.assertEqual(inventory["drawn_by_scenario_end"] + 1367.5 * 6 / 12, 2735)

    def test_early_gap_cannot_be_covered_by_late_deliveries(self):
        result = replacement_threshold(2735, 12, 6, 3)
        self.assertIsNone(result["minimum_annual_replacement"])
        self.assertEqual(result["uncovered_before_replacements"], 683.75)
        inventory = inventory_accounting(result)
        self.assertEqual(inventory["drawn_before_replacements"], 683.75)
        self.assertEqual(inventory["drawn_by_scenario_end"], 683.75)
        self.assertEqual(inventory["opening_reserve_remaining_at_end"], 0)

    def test_stock_survives_when_opening_reserve_exceeds_total_loss(self):
        result = replacement_threshold(1200, 12, 18, 15)
        self.assertEqual(result["minimum_annual_replacement"], 0)
        inventory = inventory_accounting(result)
        self.assertEqual(inventory["drawn_by_scenario_end"], 1200)
        self.assertEqual(inventory["opening_reserve_remaining_at_end"], 300)

    def test_no_gap_free_rate_when_replacement_arrives_after_horizon(self):
        result = replacement_threshold(1200, 12, 18, 9)
        self.assertIsNone(result["minimum_annual_replacement"])
        self.assertEqual(result["uncovered_before_replacements"], 300)

    def test_published_cases_and_capacity_screen(self):
        data = json.loads(Path(__file__).with_name("evidence_inputs.json").read_text(encoding="utf-8"))
        data["calculated"] = calculate(data)
        addendum = scenario_addendum(data)
        self.assertEqual(len(addendum["scenarios"]["russian_enrichment"]["accounts"]), 16)
        self.assertEqual(len(addendum["scenarios"]["western_conversion"]["accounts"]), 8)
        for scenario in addendum["scenarios"].values():
            self.assertIsNone(scenario["available_qualified_uncommitted_supply"])
            self.assertIsNone(scenario["actual_shortage"])
            self.assertFalse(scenario["reactor_level_consequences_assessed"])
            for row in scenario["accounts"]:
                self.assertAlmostEqual(
                    row["opening_compatible_inventory_assumed"],
                    row["drawn_by_scenario_end"] + row["opening_reserve_remaining_at_end"],
                )
        screen = addendum["enrichment_capacity_screen"]
        self.assertEqual(screen["combined_reported_capacity"], 24700)
        self.assertEqual(screen["joint_immediate_no_stock_requirement"], 6019)
        self.assertAlmostEqual(screen["required_share_if_two_operators_alone_replace"], 0.243684210526)


class CustomsTests(unittest.TestCase):
    def setUp(self):
        here = Path(__file__).parent
        self.inputs = json.loads((here / "evidence_inputs.json").read_text(encoding="utf-8"))
        self.table = json.loads((here / "comext_enriched_uranium.json").read_text(encoding="utf-8"))

    def test_enriched_uranium_rows_add_to_the_extra_eu_total(self):
        result = enriched_imports(self.table, self.inputs["enriched_uranium_trade"])
        self.assertEqual(result["cn8"], "28442035")
        for year in result["years"]:
            for unit in ("kg", "eur"):
                listed = sum(row[year][unit] for row in result["by_declared_origin"])
                self.assertEqual(listed + result["other_origins"][year][unit], result["extra_eu_total"][year][unit])
        self.assertEqual(result["extra_eu_total"]["2025"]["kg"], 1270556)

    def test_withdrawn_coverage_wording_is_refused(self):
        trade = {"years": [2024], "codes": {"284410": {"title": "Natural uranium and its compounds"}},
                 "years_data": {"2024": {"284410": {"world_usd": 1, "exporters": []}}}}
        with self.assertRaises(SystemExit):
            trade_rows(trade, {"284410": "The enrichment chokepoint is a service, not a traded good."})


class RebuildTests(unittest.TestCase):
    """Records of the rebuild of 13 December 2026."""

    @classmethod
    def setUpClass(cls):
        here = Path(__file__).parent
        cls.inputs = json.loads((here / "evidence_inputs.json").read_text(encoding="utf-8"))
        cls.result = rebuild(cls.inputs)

    def test_uranium_share_of_hexafluoride_and_oxide(self):
        fractions = uranium_fractions(self.inputs["atomic_weights"])
        self.assertAlmostEqual(fractions["UF6"], 0.676, places=3)
        self.assertAlmostEqual(fractions["U3O8"], 0.848, places=3)

    def test_separative_work_reproduces_the_published_example(self):
        work, feed = swu_per_kg(0.05, 0.0025, 0.00711)
        self.assertAlmostEqual(work, 7.9, delta=0.05)
        work, feed = swu_per_kg(0.05, 0.0020, 0.00711)
        self.assertAlmostEqual(work, 8.9, delta=0.06)
        self.assertAlmostEqual(feed, 9.4, delta=0.01)

    def test_supply_agency_shares_2025(self):
        row = self.result["stages"]["by_year"]["2025"]
        self.assertEqual(row["enrichment_total"], 12130)
        self.assertAlmostEqual(row["enrichment_russia_share"], 2735 / 12130)
        self.assertAlmostEqual(row["conversion_rosatom_share"], 3233 / 13248)
        self.assertEqual(row["natural_total"], 14678)

    def test_inventory_forms_add_to_totals(self):
        for row in self.result["stocks"]["rows"]:
            forms = sum(row[k] for k in ("U3O8", "natural UF6", "natural UO2", "enriched UF6", "enriched UO2",
                                         "fresh fabricated fuel"))
            self.assertEqual(forms, row["total"])
        self.assertEqual(self.result["stocks"]["rows"][-1]["enriched_and_fuel"], 26819)

    def test_netherlands_entry_is_low_in_fissile_content_not_in_value(self):
        nl = self.result["enriched"]["netherlands_2025"]
        self.assertEqual(nl["kg"], 410798)
        self.assertLess(nl["g_per_kg"], 1)
        self.assertLess(abs(nl["eur_per_g"] / nl["total_eur_per_g"] - 1), 0.2)

    def test_fuel_elements_russian_share(self):
        fuel = self.result["fuel"]
        self.assertEqual(fuel["russia"]["2025"]["kg"], 379259)
        self.assertEqual(fuel["total"]["2025"]["kg"], 519878)

    def test_modelled_work_range_contains_central_case(self):
        for year, row in self.result["swu"]["by_year"].items():
            self.assertLessEqual(row["range_tSW"][0], row["central_tSW"])
            self.assertGreaterEqual(row["range_tSW"][1], row["central_tSW"])

    def test_no_csv_with_reporter_partner_or_netwgt(self):
        for path in Path(__file__).parent.rglob("*.csv"):
            header = path.read_text(encoding="utf-8").splitlines()[0].lower().split(",")
            self.assertFalse({"reporter", "partner"} <= set(header) or "netwgt" in header, path)


if __name__ == "__main__":
    unittest.main()
