"""Related medicines for saved topics, hospital button data, sourced doctor/prevention text."""

import json
import re
import unittest

from backend import medlineplus_guides
from backend.disease_service import find_guides

DOSE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|ml|milligrams?|micrograms?|IU)\b", re.I)


class ExtrasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.app import app
        cls.client = app.test_client()

    def get(self, url):
        return self.client.get(url).get_json()

    def test_saved_topics_with_otc_relief_list_catalog_products(self):
        for topic_id in ("mp_hay_fever", "mp_period_pain", "mp_pain"):
            data = self.get("/api/disease/medicines?id=" + topic_id)["data"]
            self.assertTrue(data["groups"], topic_id)
            self.assertIn("Not a recommendation", data["relief_note"])
            for group in data["groups"]:
                for product in group["products"]:
                    self.assertIn("prescription_required", product)

    def test_doctor_needed_and_urgent_topics_get_no_medicines(self):
        for topic_id in ("mp_psoriasis", "mp_heart_attack", "mp_stroke", "mp_poisoning", "mp_chest_pain"):
            data = self.get("/api/disease/medicines?id=" + topic_id)["data"]
            self.assertEqual(data["groups"], [], topic_id)
            self.assertTrue(data["note"], topic_id)

    def test_every_relief_key_exists_and_is_low_risk(self):
        from backend.disease_medicines import RELIEF_PRODUCTS
        for name, keys in medlineplus_guides.SAVED_RELIEF.items():
            for key in keys:
                self.assertIn(key, RELIEF_PRODUCTS, name)
        urgent = {"Heart Attack", "Stroke", "Chest Pain", "Poisoning", "Anaphylaxis", "Seizures", "Asthma"}
        self.assertFalse(urgent & set(medlineplus_guides.SAVED_RELIEF))

    def test_every_payload_has_a_hospital_link(self):
        for q in ("heart attack", "psoriasis", "common cold", "zorblax"):
            res = self.client.get("/api/disease?q=" + q.replace(" ", "%20"))
            if res.status_code == 200:
                url = res.get_json()["data"]["hospital_map"]["url"]
                self.assertTrue(url.startswith("https://www.google.com/maps/search/hospital"), q)

    def test_sourced_sections_exist_and_are_omitted_when_empty(self):
        guide, _ = find_guides("hemorrhoids")
        self.assertTrue(guide["see_doctor"])
        self.assertTrue(guide["prevention"])
        calm, _ = find_guides("psoriasis")
        self.assertEqual(calm["prevention"], [])        # no sourced text, so the page omits the card

    def test_saved_text_has_no_dose_and_no_911(self):
        data = json.loads(medlineplus_guides.DATA_FILE.read_text(encoding="utf-8"))
        for topic in data["topics"]:
            shown = json.dumps([topic["sections"], topic["prevention"], topic["see_doctor"]])
            self.assertIsNone(re.search(r"911", shown), topic["name"])
        for topic in data["topics"]:
            for group in (topic["sections"], topic["prevention"], topic["see_doctor"]):
                for section in group:
                    for block in section["blocks"]:
                        for line in ([block["p"]] if "p" in block else block["ul"]):
                            self.assertIsNone(DOSE.search(line), (topic["name"], line))

    def test_adapted_emergency_number_is_disclosed(self):
        guide, _ = find_guides("anaphylaxis")
        self.assertIn("112", guide["source"]["credit"])

    def test_curated_guides_borrow_only_sourced_text(self):
        guide, _ = find_guides("common cold")
        self.assertEqual(guide["id"], "common_cold")
        self.assertTrue(guide["source"].get("more_url"))
        self.assertTrue(guide["see_doctor"] or guide["prevention"])


if __name__ == "__main__":
    unittest.main()
