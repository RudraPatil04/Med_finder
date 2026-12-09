"""Offline tests for the 'Available forms' overview of salt searches."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import database
from backend.medicine_data import parse_composition
from backend.services import form_overview, medicine_service

ROWS = [
    ("AXM 250mg Tablet", "AXM", "250mg", "Tablet", "Amoxycillin (250mg)", 13),
    ("Mox 500 Capsule", "Mox", "500mg", "Capsule", "Amoxycillin (500mg)", 60),
    ("Mox 500 Capsule", "Mox", "500mg", "Capsule", "Amoxycillin (500mg)", 55),  # duplicate row
    ("Mox Kid Dry Syrup", "Mox", "125mg", "Dry Syrup", "Amoxycillin (125mg/5ml)", 40),
    ("Amoxil 500mg Injection", "Amoxil", "500mg", "Injection", "Amoxycillin (500mg)", 22),
    ("Hipen 250mg Injection", "Hipen", "250mg", "Injection", "Amoxycillin (250mg)", 0),
    ("Augmentin 625 Duo Tablet", "Augmentin", "500mg", "Tablet",
     "Amoxycillin (500mg) + Clavulanic Acid (125mg)", 200),
    ("Dolo 650 Tablet", "Dolo", "650mg", "Tablet", "Paracetamol (650mg)", 30),
]


class FormOverviewTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "forms.db"
        connection = sqlite3.connect(self.db_path)
        try:
            connection.execute(
                """CREATE TABLE medicines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    medicine_name TEXT NOT NULL, brand_name TEXT, strength TEXT,
                    dosage_form TEXT, medicine_category TEXT, composition TEXT,
                    price REAL, prescription_required TEXT, image_url TEXT,
                    release_type TEXT, pack_size TEXT,
                    composition_complete INTEGER NOT NULL DEFAULT 0,
                    price_source TEXT, price_checked_at TEXT, rxnorm_rxcui TEXT,
                    product_key TEXT, source TEXT DEFAULT 'local', api_source TEXT
                )""")
            connection.execute("""CREATE TABLE medicine_ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT, medicine_id INTEGER NOT NULL,
                ingredient_name TEXT NOT NULL, ingredient_name_norm TEXT NOT NULL,
                ingredient_strength TEXT NOT NULL, ingredient_strength_norm TEXT NOT NULL
            )""")
            for name, brand, strength, form, composition, price in ROWS:
                parsed = parse_composition(composition)
                medicine_id = connection.execute(
                    """INSERT INTO medicines(medicine_name, brand_name, strength, dosage_form,
                        composition, price, pack_size, composition_complete)
                       VALUES (?, ?, ?, ?, ?, ?, '10', 1)""",
                    (name, brand, strength, form, composition, price),
                ).lastrowid
                for item in parsed:
                    connection.execute(
                        """INSERT INTO medicine_ingredients(medicine_id, ingredient_name,
                            ingredient_name_norm, ingredient_strength, ingredient_strength_norm)
                           VALUES (?, ?, ?, ?, ?)""",
                        (medicine_id, item["ingredient_name"], item["ingredient_name_norm"],
                         item["ingredient_strength"], item["ingredient_strength_norm"]),
                    )
            connection.commit()
        finally:
            connection.close()
        self.patch = patch.object(database, "MEDICINE_DATABASE", self.db_path)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp_dir.cleanup()

    def test_salt_search_counts_each_form_once_without_combinations(self):
        overview = form_overview.form_overview("amoxicillin")
        self.assertEqual(overview["ingredient"], "amoxycillin")
        counts = {f["family"]: f["count"] for f in overview["forms"]}
        # Augmentin (a combination) is not amoxicillin alone; the duplicate
        # Mox row counts once.
        self.assertEqual(counts, {"tablet": 1, "capsule": 1, "liquid": 1, "injection": 2})
        self.assertEqual(overview["forms"][0]["family"], "injection")

    def test_brand_or_single_form_search_has_no_overview(self):
        self.assertIsNone(form_overview.form_overview("Dolo 650"))
        self.assertIsNone(form_overview.form_overview("paracetamol"))

    def test_form_listing_returns_only_that_form_priced_first(self):
        rows = form_overview.search_generic_by_form("amoxicillin", "injection")
        self.assertEqual([r["medicine_name"] for r in rows],
                         ["Amoxil 500mg Injection", "Hipen 250mg Injection"])
        self.assertEqual(form_overview.search_generic_by_form("amoxicillin 250", "injection")[0]["medicine_name"],
                         "Hipen 250mg Injection")
        self.assertIsNone(form_overview.search_generic_by_form("Dolo 650", "injection"))
        self.assertIsNone(form_overview.search_generic_by_form("amoxicillin", "bogus"))

    def test_main_search_results_are_unchanged(self):
        with patch.object(medicine_service, "search_catalog", return_value=[]), \
                patch.object(medicine_service, "search_pharmeasy_catalog", return_value=[]):
            before = [r["medicine_name"] for r in medicine_service.search_medicines(
                "amoxicillin", enable_api_fallback=False)]
            form_overview.form_overview("amoxicillin")
            after = [r["medicine_name"] for r in medicine_service.search_medicines(
                "amoxicillin", enable_api_fallback=False)]
        self.assertEqual(before, after)
        self.assertEqual(before[0], "AXM 250mg Tablet")

    def test_other_forms_are_sampled_after_the_top_three(self):
        tablets = [{"id": 1000 + n, "medicine_name": f"Tab {n}", "dosage_form": "Tablet"}
                   for n in range(20)]
        overview = form_overview.form_overview("amoxicillin")
        mixed = form_overview.add_other_form_samples("amoxicillin", tablets, overview)
        self.assertEqual(len(mixed), 20)
        self.assertEqual(mixed[:3], tablets[:3])
        # Up to two listings of each missing family, largest family first, priced first.
        self.assertEqual([r["medicine_name"] for r in mixed[3:7]],
                         ["Amoxil 500mg Injection", "Hipen 250mg Injection",
                          "Mox 500 Capsule", "Mox Kid Dry Syrup"])
        self.assertEqual(mixed[7:], tablets[3:16])

    def test_no_samples_for_form_queries_brands_or_present_forms(self):
        tablets = [{"id": 1, "medicine_name": "Tab", "dosage_form": "Tablet"}]
        overview = form_overview.form_overview("amoxicillin")
        self.assertEqual(form_overview.add_other_form_samples(
            "amoxicillin injection", tablets, overview), tablets)
        self.assertEqual(form_overview.add_other_form_samples("Dolo 650", tablets, None), tablets)
        injection = [{"id": 2, "medicine_name": "Inj", "dosage_form": "Injection"}]
        mixed = form_overview.add_other_form_samples("amoxicillin", injection, overview)
        self.assertNotIn("injection", {form_overview.form_family(r["dosage_form"]) for r in mixed[1:]})

    def test_form_family_matches_the_page_filter(self):
        self.assertEqual(form_overview.form_family("Infusion"), "injection")
        self.assertEqual(form_overview.form_family("Dry Syrup"), "liquid")
        self.assertEqual(form_overview.form_family("Eye Drop"), "drops")
        self.assertEqual(form_overview.form_family(None), "other")


if __name__ == "__main__":
    unittest.main()
