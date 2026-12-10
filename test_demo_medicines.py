"""The checked-medicines dropdown on the home and search pages."""
import re
import unittest

from backend.app import app


class DemoMedicinesPickerTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def _options(self, html):
        block = re.search(r'<form class="demo-picker".*?</form>', html, re.S)
        self.assertIsNotNone(block, "picker missing")
        return re.findall(r'<option value="([^"]+)">', block.group(0)), block.group(0)

    def test_home_page_lists_checked_medicines_in_groups(self):
        html = self.client.get("/").get_data(as_text=True)
        values, block = self._options(html)
        self.assertEqual(len(values), 24)
        self.assertEqual(len(set(values)), 24)
        for group in ("Tablets and capsules (12)", "Injections (8)", "IV infusion bottles (4)"):
            self.assertIn(f'label="{group}"', block)
        self.assertIn('action="/search"', block)
        self.assertIn('name="q"', block)

    def test_search_page_has_the_same_picker(self):
        html = self.client.get("/search").get_data(as_text=True)
        values, _ = self._options(html)
        self.assertEqual(len(values), 24)
        self.assertIn("Meroplan 1g injection", values)

    def test_mislabelled_ciprofloxacin_tablets_are_left_out(self):
        html = self.client.get("/").get_data(as_text=True)
        values, _ = self._options(html)
        lowered = " ".join(values).lower()
        for name in ("ciprobid", "ciplox", "cifran"):
            self.assertNotIn(name, lowered)


if __name__ == "__main__":
    unittest.main()
