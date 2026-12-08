import unittest

from backend.care_notes import SEVERE_FEVER_NOTE, care_note_for_composition
from backend.disease_service import DISEASES_DB


class CareNoteTests(unittest.TestCase):
    def test_fever_medicine_gets_the_note(self):
        self.assertEqual(care_note_for_composition("Paracetamol (650mg)"), SEVERE_FEVER_NOTE)
        self.assertEqual(care_note_for_composition("Caffeine (30mg) + Paracetamol (500mg)"), SEVERE_FEVER_NOTE)

    def test_other_medicines_get_none(self):
        self.assertIsNone(care_note_for_composition("Ceftriaxone (1000mg)"))
        self.assertIsNone(care_note_for_composition(None))

    def test_note_is_information_without_doses(self):
        self.assertIn("IV fluids", SEVERE_FEVER_NOTE)
        self.assertIn("Only a doctor can decide", SEVERE_FEVER_NOTE)
        self.assertIn("not medical advice", SEVERE_FEVER_NOTE)
        self.assertNotRegex(SEVERE_FEVER_NOTE, r"\d")

    def test_fever_conditions_carry_the_note(self):
        noted = {d["id"] for d in DISEASES_DB if d.get("care_note")}
        self.assertTrue({"viral_fever", "dengue", "malaria", "typhoid"} <= noted)
        self.assertNotIn("common_cold", noted)


if __name__ == "__main__":
    unittest.main()
