"""Offline tests for etl/fill_injection_compositions.py."""

import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path

from etl import fill_injection_compositions as fill

HEADER = ["Alphabet", "Page", "Product Name", "Image URL", "Medicine Name", "Price",
          "Is Prescription Required?", "Type of Medicine", "Composition"]


def _listing(name, tail):
    return f"{name}MRP?10Prescription Requiredvial of 1 Injection{tail}"


class ParsingTests(unittest.TestCase):
    def test_composition_starts_after_manufacturer(self):
        text = _listing("Gentacip 40mg Injection", "Cipla LtdGentamicin (40mg)not available")
        self.assertEqual(fill.extract_listing_composition(text), "Gentamicin (40mg)")

    def test_brand_containing_drug_name_is_not_the_composition(self):
        text = _listing("StayHappi Amikacin 100mg Injection", "StayHappi PharmaAmikacin (100mg)ADD")
        self.assertEqual(fill.extract_listing_composition(text), "Amikacin (100mg)")

    def test_combination_kept_in_dataset_order(self):
        text = _listing("Tazokem 4gm/0.5gm Injection",
                        "Adikem LifesciencePiperacillin (4gm) + Tazobactum (0.5gm)not available")
        composition = fill.extract_listing_composition(text)
        self.assertEqual(composition, "Piperacillin (4gm) + Tazobactum (0.5gm)")
        canonical, parsed = fill.listing_record(composition)
        self.assertEqual(canonical, composition)
        self.assertEqual({i["ingredient_name_norm"] for i in parsed}, {"piperacillin", "tazobactum"})

    def test_other_drugs_are_ignored(self):
        self.assertIsNone(fill.extract_listing_composition(
            _listing("Sazocef 1000mg Injection", "Some LtdCeftriaxone (1000mg)")))

    def test_ciprofloxacin_is_not_filled(self):
        # "Cefobang 1.5gm Injection" is listed as ciprofloxacin in the dataset: an error
        self.assertIsNone(fill.extract_listing_composition(
            _listing("Cefobang 1.5gm Injection", "Bang LtdCiprofloxacin (1.5gm)")))

    def test_rejections(self):
        cases = {
            "Amikacin (125mg) + Cefepime (500mg)": "other ingredients",
            "Clindamycin (150mg/ml)": "amount is not a plain mcg/mg/g dose",
            "Amikacin (250mg/2ml)": "amount is not a plain mcg/mg/g dose",
            "Gentamicin (NA)": "amount is not a plain mcg/mg/g dose",
            "Ciprofloxacin (0.2% w/v)": "amount is not a plain mcg/mg/g dose",
        }
        for composition, reason in cases.items():
            with self.subTest(composition=composition):
                self.assertEqual(fill.listing_record(composition), (None, reason))

    def test_strength_agrees(self):
        _, parsed = fill.listing_record("Piperacillin (4000mg) + Tazobactum (500mg)")
        self.assertTrue(fill.strength_agrees("4000mg/500mg", parsed))
        self.assertTrue(fill.strength_agrees("4.5g", parsed))  # total on the label
        self.assertTrue(fill.strength_agrees("4g", parsed))
        self.assertFalse(fill.strength_agrees("2000mg/250mg", parsed))
        _, parsed = fill.listing_record("Meropenem (1000mg)")
        self.assertTrue(fill.strength_agrees("1G", parsed))
        self.assertFalse(fill.strength_agrees("500mg", parsed))
        self.assertFalse(fill.strength_agrees("1 vial", parsed))

    def test_strength_from_name_needs_every_amount_in_the_name(self):
        _, parsed = fill.listing_record("Amikacin (500mg)")
        self.assertEqual(fill.strength_from_name("Namikacin 500 Injection", parsed), "500mg")
        self.assertIsNone(fill.strength_from_name("Namikacin Injection", parsed))
        _, parsed = fill.listing_record("Piperacillin (4000mg) + Tazobactum (500mg)")
        self.assertIsNone(fill.strength_from_name("Tazoprax 4.5 Injection", parsed))


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.csv_path = root / "source.csv"
        rows = [
            ("Gentacip 40mg Injection", "Cipla LtdGentamicin (40mg)not available"),
            ("Namikacin 500 Injection", "X LtdAmikacin (500mg)ADD"),
            ("Agropenam Injection", "Y LtdMeropenem (1gm)"),
            ("Agropenam Injection", "Y LtdMeropenem (500mg)"),
            ("Maropan 1gm Injection", "Z LtdMeropenem (1000gm)"),
            ("Potentox Injection", "Z LtdAmikacin (125mg) + Cefepime (500mg)"),
            ("Already Done 500mg Injection", "Z LtdVancomycin (500mg)"),
        ]
        lines = ["\t".join(HEADER)]
        for name, tail in rows:
            lines.append("\t".join(["A", "1", _listing(name, tail), "img", name, "?10", "TRUE", "", ""]))
        self.csv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        self.db_path = root / "medfinder.db"
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """CREATE TABLE medicines (
                id INTEGER PRIMARY KEY AUTOINCREMENT, medicine_name TEXT NOT NULL,
                brand_name TEXT, strength TEXT, dosage_form TEXT, composition TEXT,
                release_type TEXT, pack_size TEXT, product_key TEXT,
                composition_complete INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE medicine_ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT, medicine_id INTEGER NOT NULL,
                ingredient_name TEXT NOT NULL, ingredient_name_norm TEXT NOT NULL,
                ingredient_strength TEXT NOT NULL, ingredient_strength_norm TEXT NOT NULL);"""
        )
        def add(name, strength, form="Injection", composition=None, complete=0):
            return self.connection.execute(
                "INSERT INTO medicines(medicine_name, brand_name, strength, dosage_form, composition, "
                "composition_complete, product_key) VALUES (?, ?, ?, ?, ?, ?, 'old')",
                (name, name.split()[0], strength, form, composition, complete)).lastrowid
        self.ids = {
            "gentacip": add("Gentacip 40mg Injection", "40mg"),
            "namikacin": add("Namikacin 500 Injection", None),
            "agropenam": add("Agropenam Injection", None),
            "maropan": add("Maropan 1gm Injection", "1g"),
            "potentox": add("Potentox Injection", None),
            "done": add("Already Done 500mg Injection", "500mg",
                        composition="Vancomycin (500mg)", complete=1),
            "tablet": add("Gentacip 40mg Injection", "40mg", form="Tablet"),
        }
        self.connection.commit()

    def tearDown(self):
        self.connection.close()
        self.temp_dir.cleanup()

    def _plan(self):
        return fill.plan_fill(self.connection, fill.load_source_compositions(self.csv_path))

    def test_plan_is_conservative(self):
        plan, skipped = self._plan()
        planned = {item["medicine_id"]: item for item in plan}
        self.assertEqual(set(planned), {self.ids["gentacip"], self.ids["namikacin"]})
        self.assertEqual(planned[self.ids["namikacin"]]["new_strength"], "500mg")
        self.assertEqual(skipped["dataset gives different compositions"], 1)  # Agropenam
        self.assertEqual(skipped["strength disagrees with listing"], 1)  # Maropan 1000gm typo
        self.assertEqual(skipped["other ingredients"], 1)  # Potentox (cefepime)

    def test_dry_run_writes_nothing_and_apply_fills_rows(self):
        plan, _ = self._plan()
        self.assertEqual(self.connection.execute(
            "SELECT count(*) FROM medicine_ingredients").fetchone()[0], 0)
        fill.ensure_composition_source_column(self.connection)
        self.assertEqual(fill.apply_fill(self.connection, plan), 2)
        row = self.connection.execute(
            "SELECT * FROM medicines WHERE id = ?", (self.ids["namikacin"],)).fetchone()
        self.assertEqual(row["composition"], "Amikacin (500mg)")
        self.assertEqual(row["composition_complete"], 1)
        self.assertEqual(row["strength"], "500mg")
        self.assertEqual(row["composition_source"], fill.COMPOSITION_SOURCE)
        self.assertTrue(row["product_key"].startswith("v1:"))
        ingredients = self.connection.execute(
            "SELECT ingredient_name_norm, ingredient_strength_norm FROM medicine_ingredients "
            "WHERE medicine_id = ?", (self.ids["gentacip"],)).fetchall()
        self.assertEqual([tuple(r) for r in ingredients], [("gentamicin", "40mg")])
        # a second run finds nothing left and never duplicates ingredient rows
        plan, _ = self._plan()
        self.assertEqual(plan, [])
        self.assertEqual(self.connection.execute(
            "SELECT count(*) FROM medicine_ingredients").fetchone()[0], 2)

    def test_cli_apply_backs_up_first(self):
        self.connection.close()
        fill.main(["--db", str(self.db_path), "--csv", str(self.csv_path), "--apply", "--sample", "0"])
        backups = list(self.db_path.parent.glob("medfinder.before-injection-fill-*.db"))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as old:
            self.assertEqual(old.execute("SELECT count(*) FROM medicine_ingredients").fetchone()[0], 0)
        self.connection = sqlite3.connect(self.db_path)
        self.assertEqual(self.connection.execute(
            "SELECT count(*) FROM medicine_ingredients").fetchone()[0], 2)

    def test_cli_dry_run_changes_nothing(self):
        self.connection.close()
        fill.main(["--db", str(self.db_path), "--csv", str(self.csv_path), "--sample", "0"])
        self.assertEqual(list(self.db_path.parent.glob("*.before-injection-fill-*.db")), [])
        self.connection = sqlite3.connect(self.db_path)
        self.assertEqual(self.connection.execute(
            "SELECT count(*) FROM medicine_ingredients").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
