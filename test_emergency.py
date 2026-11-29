"""Emergency numbers on the Disease page and in the AI Assistant."""

import unittest

from backend.emergency import is_emergency_text, emergency_for
from backend.assistant_service import process_assistant_query


class DetectionTests(unittest.TestCase):
    def test_emergency_words(self):
        for text in ["heart attack", "I have heart pain", "chest pain since morning", "heatstroke",
                     "my father had a stroke", "he is unconscious", "cant breathe", "can't breathe",
                     "poisoning", "seizure", "vomiting blood", "bleeding heavily", "I want to kill myself"]:
            self.assertTrue(is_emergency_text(text), text)

    def test_ordinary_words_are_not_emergencies(self):
        for text in ["keystroke logger", "culture shock", "fever", "headache", "dolo 650 price",
                     "cold", "back pain", "tooth pain", "acidity", "heartburn"]:
            self.assertFalse(is_emergency_text(text), text)

    def test_numbers_and_self_harm_line(self):
        block = emergency_for({"name": "Heart Attack", "id": "mp_heart_attack"})
        self.assertEqual([n["number"] for n in block["numbers"]], ["112", "108", "102"])
        self.assertIn("do not drive yourself", block["call_now"])
        harm = emergency_for(None, "i want to kill myself")
        self.assertIn("14416", [n["number"] for n in harm["numbers"]])
        self.assertIsNone(emergency_for({"name": "Psoriasis", "id": "mp_psoriasis"}, "psoriasis"))


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.app import app
        cls.client = app.test_client()

    def data(self, url):
        return self.client.get(url).get_json()["data"]

    def test_urgent_guides_carry_numbers(self):
        for query in ["heart attack", "chest pain", "heart pain", "stroke", "heatstroke", "poisoning", "seizures"]:
            self.assertIn("emergency_contacts", self.data("/api/disease?q=" + query.replace(" ", "%20")), query)
        self.assertIn("emergency_contacts", self.data("/api/disease?id=mp_heart_attack"))

    def test_calm_guides_do_not(self):
        for query in ["psoriasis", "common cold", "back pain", "tooth pain", "acne"]:
            self.assertNotIn("emergency_contacts", self.data("/api/disease?q=" + query.replace(" ", "%20")), query)

    def test_no_dose_or_diagnosis_in_banner(self):
        block = self.data("/api/disease?q=heart%20attack")["emergency_contacts"]
        text = " ".join([block["call_now"], block["note"], *[n["label"] for n in block["numbers"]]])
        self.assertNotRegex(text, r"\d+\s*(mg|ml|mcg)")


class AssistantTests(unittest.TestCase):
    def test_emergency_reply_has_tap_to_call_links(self):
        reply = process_assistant_query("I think I'm having a heart attack")
        self.assertIn("EMERGENCY", reply)
        for number in ("112", "108", "102"):
            self.assertIn(f"(tel:{number})", reply)

    def test_wholeword_matching_in_assistant(self):
        self.assertNotIn("EMERGENCY", process_assistant_query("what is a keystroke"))
        self.assertIn("EMERGENCY", process_assistant_query("heatstroke symptoms"))

    def test_self_harm_adds_helpline(self):
        self.assertIn("tel:14416", process_assistant_query("I want to end my life"))


if __name__ == "__main__":
    unittest.main()
