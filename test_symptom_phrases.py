"""Everyday symptom phrases reach the right saved topic, with serious ones listed first."""

import unittest

from backend.disease_service import find_guides

CASES = {
    "heart pain": "Chest Pain", "pain in my heart": "Chest Pain", "i have heart pain": "Chest Pain",
    "pain in chest": "Chest Pain", "heart problem": "Chest Pain",
    "stomach pain": "Abdominal Pain", "belly pain": "Abdominal Pain",
    "back pain": "Back Pain", "tooth pain": "Tooth Disorders", "toothache": "Tooth Disorders",
    "body ache": "Pain", "head pain": "Headache", "ear pain": "Ear Infections",
    "eye pain": "Eye Diseases", "neck pain": "Neck Injuries and Disorders",
    "shoulder pain": "Shoulder Injuries and Disorders", "leg pain": "Leg Injuries and Disorders",
    "knee pain": "Knee Injuries and Disorders", "joint pain": "Arthritis", "throat pain": "Sore Throat",
    "hair fall": "Hair Loss", "cant sleep": "Sleep Disorders", "weakness": "Fatigue",
    "breathlessness": "Breathing Problems", "palpitations": "Arrhythmia",
    "swollen legs": "Edema", "burning urine": "Urinary Tract Infections",
    "kidney pain": "Kidney Diseases", "liver problem": "Liver Diseases",
}


class SymptomPhraseTests(unittest.TestCase):
    def test_phrases(self):
        for query, name in CASES.items():
            guide, _ = find_guides(query)
            self.assertIsNotNone(guide, query)
            self.assertEqual(guide["name"], name, query)

    def test_heart_pain_lists_the_serious_topics(self):
        _, others = find_guides("heart pain")
        self.assertIn("Heart Attack", [o["name"] for o in others])
        self.assertIn("Angina", [o["name"] for o in others])

    def test_curated_exact_matches_still_win(self):
        for query, cid in [("fever", "viral_fever"), ("acidity", "gerd"), ("loose motion", "diarrhea")]:
            self.assertEqual(find_guides(query)[0]["id"], cid, query)

    def test_urgent_box_on_pain_topics(self):
        guide, _ = find_guides("heart pain")
        self.assertIn("112", guide["emergency"])
        self.assertEqual(guide["relief"], [])


if __name__ == "__main__":
    unittest.main()


class RelatedSuggestionTests(unittest.TestCase):
    def test_typos_and_partial_words_still_suggest(self):
        for query, name in [("hart pain", "Heart Attack"), ("kidny stone", "Kidney Stones"),
                            ("asthama", "Asthma"), ("migrane", "Migraine"), ("sugr", "Diabetes")]:
            guide, _ = find_guides(query)
            self.assertIsNotNone(guide, query)
            self.assertEqual(guide["name"], name, query)

    def test_related_list_is_filled(self):
        _, others = find_guides("heart")
        self.assertGreaterEqual(len(others), 4)

    def test_search_route_and_nonsense(self):
        from backend.app import app
        client = app.test_client()
        names = [x["name"] for x in client.get("/api/disease/search?q=heart%20pain").get_json()["data"]]
        self.assertEqual(names[0], "Chest Pain")
        self.assertIn("Heart Attack", names)
        self.assertEqual(client.get("/api/disease/search?q=zorblax").get_json()["data"], [])

    def test_page_has_suggestion_list(self):
        from pathlib import Path
        html = (Path(__file__).parent / "templates" / "disease_guidance.html").read_text(encoding="utf-8")
        self.assertIn('id="diseaseSuggest"', html)


class SuggestionStackingTests(unittest.TestCase):
    def test_search_box_is_stacked_above_the_guide_cards(self):
        from pathlib import Path
        css = (Path(__file__).parent / "static" / "css" / "style.css").read_text(encoding="utf-8")
        tail = css[css.rindex("Keep the search box"):]
        self.assertIn("z-index: 40", tail)
        self.assertIn("isolation: isolate", tail)
