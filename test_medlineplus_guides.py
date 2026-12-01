"""Saved MedlinePlus conditions on the Disease page (offline, no database needed)."""

import json
import re
import unittest
from unittest import mock

from backend import ai_assistant, medlineplus_guides
from backend.disease_service import find_guides, guide_by_id

DOSE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|ml|milligrams?|micrograms?|IU)\b", re.I)


class SavedTopicTests(unittest.TestCase):
    def test_dataset_is_large_and_labelled(self):
        self.assertGreater(medlineplus_guides.topic_count(), 500)
        info = medlineplus_guides.source_info()
        self.assertIn("MedlinePlus", info["name"])
        self.assertTrue(info["edition"])

    def test_no_dose_in_any_saved_text(self):
        data = json.loads(medlineplus_guides.DATA_FILE.read_text(encoding="utf-8"))
        for topic in data["topics"]:
            for section in topic["sections"]:
                for block in section["blocks"]:
                    for text in ([block["p"]] if "p" in block else block["ul"]):
                        self.assertIsNone(DOSE.search(text), (topic["name"], text))

    def test_common_searches_find_a_guide(self):
        for query, name in [("chickenpox", "Chickenpox"), ("piles", "Hemorrhoids"),
                            ("kidney stone", "Kidney Stones"), ("tb", "Tuberculosis"),
                            ("psoriasis", "Psoriasis"), ("appendicitis", "Appendicitis"),
                            ("heart attack", "Heart Attack")]:
            guide, _others = find_guides(query)
            self.assertIsNotNone(guide, query)
            self.assertEqual(guide["name"], name, query)

    def test_curated_guide_still_wins_and_has_a_source(self):
        guide, _ = find_guides("cold")
        self.assertEqual(guide["id"], "common_cold")
        self.assertTrue(guide["source"]["name"])

    def test_saved_guide_has_source_no_medicines_no_dose_text(self):
        guide, _ = find_guides("psoriasis")
        self.assertTrue(guide["source"]["url"].startswith("https://medlineplus.gov/"))
        self.assertEqual(guide["relief"], [])
        self.assertEqual(guide["medicine_note"], "No over-the-counter medicine is suggested for this condition. Please see a doctor.")
        self.assertIn("not a diagnosis", guide["emergency"])

    def test_nonsense_finds_nothing(self):
        self.assertEqual(find_guides("zorblax syndrome"), (None, []))

    def test_guide_by_id(self):
        self.assertEqual(guide_by_id("mp_psoriasis")["name"], "Psoriasis")
        self.assertEqual(guide_by_id("asthma")["id"], "asthma")
        self.assertIsNone(guide_by_id("nope"))


class SavedTopicRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.app import app
        cls.client = app.test_client()

    def test_route_serves_saved_topic_without_gemini(self):
        post = mock.Mock()
        with mock.patch.object(ai_assistant.requests, "post", post):
            data = self.client.get("/api/disease?q=psoriasis").get_json()
        self.assertEqual(data["data"]["name"], "Psoriasis")
        self.assertTrue(data["data"]["sections"])
        post.assert_not_called()

    def test_route_by_id_and_search_list(self):
        data = self.client.get("/api/disease?id=mp_psoriasis").get_json()
        self.assertEqual(data["data"]["id"], "mp_psoriasis")
        self.assertEqual(self.client.get("/api/disease?id=nope").status_code, 404)
        found = self.client.get("/api/disease/search?q=thyroid").get_json()["data"]
        self.assertGreater(len(found), 2)

    def test_unknown_condition_is_the_gemini_fallback(self):
        with mock.patch.dict("os.environ", {ai_assistant.AI_FLAG: ""}):
            response = self.client.get("/api/disease?q=zorblax%20syndrome")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
