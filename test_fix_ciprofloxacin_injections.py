"""Offline tests for etl/fix_ciprofloxacin_injections.py."""

import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path

from etl import fix_ciprofloxacin_injections as fix

HEADER = ["Alphabet", "Page", "Product Name", "Image URL", "Medicine Name", "Price",
          "Is Prescription Required?", "Type of Medicine", "Composition"]


def _listing(name, tail, pack="bottle of 100 ml Infusion"):
    return f"{name}MRP?21Prescription Required{pack}{tail}"


class ParsingTests(unittest.TestCase):
    def test_manufacturer_merged_name_reads_as_ciprofloxacin(self):
        text = _listing("Ciprobid 200mg Infusion", "Zydus CadilaCiprofloxacin (200mg)ADD")
        self.assertEqual(fix.listing_quinolone(text), ("ciprofloxacin", "200mg", 100.0))

    def test_real_ofloxacin_stays_ofloxacin(self):
        text = _listing("Oflochem 200mg Infusion", "Alchem InternationalOfloxacin (200mg)ADD")
        self.assertEqual(fix.listing_quinolone(text)[0], "ofloxacin")

    def test_combinations_are_ignored(self):
        self.assertIsNone(fix.listing_quinolone(
            _listing("Oflox OZ Infusion", "X LtdOfloxacin (200mg) + Ornidazole (500mg)")))
        self.assertIsNone(fix.listing_quinolone(
            _listing("Cipro TZ Infusion", "X LtdTinidazole (300mg) + Ciprofloxacin (200mg)")))

    def test_bottle_dose(self):
        self.assertEqual(fix.bottle_dose_mg("0.2% w/v", 100), 200)
        self.assertEqual(fix.bottle_dose_mg("2mg/ml", 100), 200)
        self.assertIsNone(fix.bottle_dose_mg("2mg/ml", None))
        self.assertIsNone(fix.bottle_dose_mg("0.3% w/v", 100))
        self.assertEqual(fix.mg_label(200.0), "200mg")

    def test_known_dataset_error(self):
        self.assertTrue(fix.is_known_error("Cefobang 375mg Injection"))
        self.assertFalse(fix.is_known_error("Ciprobid 200mg Infusion"))


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.csv_path = root / "source.csv"
        rows = [
            ("Ciprobid 200mg Infusion", "Zydus CadilaCiprofloxacin (200mg)ADD"),
            ("Gercip 200mg Injection", "Zydus CadilaCiprofloxacin (200mg)not available"),
            ("Oflochem 200mg Infusion", "Alchem InternationalOfloxacin (200mg)ADD"),
            ("Cefobang 375mg Injection", "Canvarzys Healthcare LtdCiprofloxacin (375mg)"),
            ("Wrongdose 500mg Infusion", "X LtdCiprofloxacin (400mg)"),
            ("Mixed 200mg Infusion", "X LtdCiprofloxacin (200mg)"),
            ("Mixed 200mg Infusion", "X LtdOfloxacin (200mg)"),
            ("cipLOX 0.2%w/v Injection", "Cipla LtdCiprofloxacin (0.2% w/v)ADD"),
            ("Ciplox 500mg Tablet", "Cipla LtdCiprofloxacin (500mg)"),
        ]
        lines = ["\t".join(HEADER)]
        for name, tail in rows:
            lines.append("\t".join(["A", "1", _listing(name, tail), "img", name, "?21", "TRUE", "", ""]))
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

        def add(name, strength, form, ofloxacin=True):
            composition = f"Ofloxacin ({strength})" if ofloxacin else None
            medicine_id = self.connection.execute(
                "INSERT INTO medicines(medicine_name, brand_name, strength, dosage_form, composition, "
                "composition_complete, product_key) VALUES (?, ?, ?, ?, ?, ?, 'old')",
                (name, name.split()[0], strength, form, composition, int(ofloxacin))).lastrowid
            if ofloxacin:
                self.connection.execute(
                    "INSERT INTO medicine_ingredients(medicine_id, ingredient_name, ingredient_name_norm, "
                    "ingredient_strength, ingredient_strength_norm) VALUES (?, 'Ofloxacin', 'ofloxacin', ?, ?)",
                    (medicine_id, strength, strength))
            return medicine_id

        self.ids = {
            "ciprobid": add("Ciprobid 200mg Infusion", "200mg", "Infusion"),
            "gercip": add("Gercip 200mg Injection", "200mg", "Injection"),
            "oflochem": add("Oflochem 200mg Infusion", "200mg", "Infusion"),
            "cefobang": add("Cefobang 375mg Injection", "375mg", "Injection"),
            "wrongdose": add("Wrongdose 500mg Infusion", "500mg", "Infusion"),
            "mixed": add("Mixed 200mg Infusion", "200mg", "Infusion"),
            "ciplox_iv": add("cipLOX 0.2%w/v Injection", "0.2%", "Injection", ofloxacin=False),
            "tablet": add("Ciplox 500mg Tablet", "500mg", "Tablet"),
        }
        self.connection.commit()

    def tearDown(self):
        self.connection.close()
        self.temp_dir.cleanup()

    def _plan(self):
        return fix.plan_fix(self.connection, fix.load_source_listings(self.csv_path))

    def _ingredient(self, key):
        return self.connection.execute(
            "SELECT ingredient_name_norm, ingredient_strength_norm FROM medicine_ingredients "
            "WHERE medicine_id = ?", (self.ids[key],)).fetchall()

    def test_plan_is_conservative(self):
        plan, skipped, genuine = self._plan()
        planned = {item["medicine_id"]: item for item in plan}
        self.assertEqual(set(planned), {self.ids["ciprobid"], self.ids["gercip"], self.ids["ciplox_iv"]})
        self.assertEqual(genuine, 1)  # Oflochem
        self.assertEqual(skipped["known dataset error"], 1)  # Cefobang
        self.assertEqual(skipped["amount disagrees with recorded strength"], 1)
        self.assertEqual(skipped["dataset entries unclear or disagree"], 1)  # Mixed
        self.assertEqual(planned[self.ids["ciplox_iv"]]["kind"], "fill")
        self.assertEqual(planned[self.ids["ciplox_iv"]]["new_strength"], "200mg")

    def test_tablets_are_corrected_only_with_the_flag(self):
        source = fix.load_source_listings(self.csv_path, include_tablets=True)
        plan, _, _ = fix.plan_fix(self.connection, source, include_tablets=True)
        planned = {item["medicine_id"]: item for item in plan}
        self.assertIn(self.ids["tablet"], planned)
        self.assertEqual(planned[self.ids["tablet"]]["composition"], "Ciprofloxacin (500mg)")
        # The injection rules are unchanged by the flag.
        self.assertNotIn(self.ids["oflochem"], planned)
        self.assertNotIn(self.ids["cefobang"], planned)
        fix.ensure_composition_source_column(self.connection)
        fix.apply_fix(self.connection, plan)
        self.assertEqual([tuple(r) for r in self._ingredient("tablet")], [("ciprofloxacin", "500mg")])

    def test_apply_relabels_and_fills_and_is_idempotent(self):
        plan, _, _ = self._plan()
        fix.ensure_composition_source_column(self.connection)
        self.assertEqual(fix.apply_fix(self.connection, plan), 3)
        self.assertEqual([tuple(r) for r in self._ingredient("ciprobid")], [("ciprofloxacin", "200mg")])
        self.assertEqual([tuple(r) for r in self._ingredient("ciplox_iv")], [("ciprofloxacin", "200mg")])
        self.assertEqual([tuple(r) for r in self._ingredient("oflochem")], [("ofloxacin", "200mg")])
        self.assertEqual([tuple(r) for r in self._ingredient("tablet")], [("ofloxacin", "500mg")])
        row = self.connection.execute(
            "SELECT * FROM medicines WHERE id = ?", (self.ids["ciplox_iv"],)).fetchone()
        self.assertEqual(row["composition"], "Ciprofloxacin (200mg)")
        self.assertEqual(row["strength"], "200mg")
        self.assertEqual(row["composition_complete"], 1)
        self.assertEqual(row["composition_source"], fix.COMPOSITION_SOURCE)
        self.assertTrue(row["product_key"].startswith("v1:"))
        gercip = self.connection.execute(
            "SELECT composition, strength FROM medicines WHERE id = ?", (self.ids["gercip"],)).fetchone()
        self.assertEqual(tuple(gercip), ("Ciprofloxacin (200mg)", "200mg"))
        plan, _, _ = self._plan()
        self.assertEqual(plan, [])

    def test_cli_dry_run_changes_nothing_and_apply_backs_up(self):
        self.connection.close()
        fix.main(["--db", str(self.db_path), "--csv", str(self.csv_path)])
        self.assertEqual(list(self.db_path.parent.glob("*.before-cipro-fix-*.db")), [])
        fix.main(["--db", str(self.db_path), "--csv", str(self.csv_path), "--apply"])
        backups = list(self.db_path.parent.glob("medfinder.before-cipro-fix-*.db"))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as old:
            self.assertEqual(old.execute(
                "SELECT count(*) FROM medicine_ingredients WHERE ingredient_name_norm = 'ciprofloxacin'"
            ).fetchone()[0], 0)
        self.connection = sqlite3.connect(self.db_path)
        self.assertEqual(self.connection.execute(
            "SELECT count(*) FROM medicine_ingredients WHERE ingredient_name_norm = 'ciprofloxacin'"
        ).fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
