"""Scans and reports guide: sourced content, offline report words, AI safety filter, routes.
Gemini is always mocked; these tests make no network calls and need no medicine database."""
import io
import json
import os
import unittest
from unittest import mock

from backend import ocr_service, report_explainer, scan_guide

REPORT = ("MRI LUMBAR SPINE. Findings: L4-L5 diffuse disc bulge indenting the thecal sac with mild "
          "bilateral foraminal narrowing. No evidence of spinal stenosis. L5-S1 herniated disc. "
          "Impression: disc bulge and herniation. Clinical correlation recommended. No acute hemorrhage.")

GOOD_AI = {
    "is_scan_report": True, "report_text": "", "scan_type": "MRI lumbar spine",
    "summary": "The report says two discs in the lower back push out slightly.",
    "terms": [{"term": "disc bulge", "meaning": "This word means the disc extends past its usual edge."}],
    "questions": ["Does this explain my back pain?"],
}


def gemini_response(payload, status=200):
    response = mock.Mock(status_code=status)
    response.json.return_value = {"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]}
    return response


class GuideContentTests(unittest.TestCase):
    def test_four_scans_each_sourced_from_medlineplus(self):
        guide = scan_guide.get_guide()
        self.assertEqual([s["id"] for s in guide["scans"]], ["mri", "ct", "xray", "ultrasound"])
        for scan in guide["scans"]:
            self.assertTrue(scan["source"]["url"].startswith("https://medlineplus.gov/ency/article/"))
            self.assertTrue(scan["body_parts"])
            for part in scan["body_parts"]:
                self.assertTrue(part["why"] and part["findings"])
                self.assertTrue(part["source"]["url"].startswith("https://medlineplus.gov/ency/article/"))
                self.assertTrue(part["source"]["reviewed"])

    def test_topic_links_point_at_saved_condition_pages(self):
        parts = {p["id"]: p for s in scan_guide.get_guide()["scans"] for p in s["body_parts"]}
        names = [t["name"] for t in parts["mri-lumbar"]["topic_links"]]
        self.assertIn("Herniated Disk", names)
        self.assertTrue(all(t["disease_url"].startswith("/disease?q=") for t in parts["mri-lumbar"]["topic_links"]))

    def test_no_doses_or_medicine_names_in_guide_text(self):
        text = json.dumps(scan_guide.get_guide()) + json.dumps(scan_guide.GLOSSARY)
        self.assertNotRegex(text, r"\b\d+\s*(mg|mcg|ml)\b")
        for word in ("paracetamol", "ibuprofen", "diclofenac", "tablet", "you have"):
            self.assertNotIn(word, text.lower())


class OfflineWordsTests(unittest.TestCase):
    def test_report_words_found_in_report_order(self):
        terms = [t["term"] for t in scan_guide.find_terms(REPORT)]
        self.assertIn("disc bulge", terms)
        self.assertIn("disc herniation", terms)
        self.assertLess(terms.index("findings"), terms.index("impression"))

    def test_negated_words_marked_not_seen(self):
        by_term = {t["term"]: t for t in scan_guide.find_terms(REPORT)}
        self.assertTrue(by_term["hemorrhage"]["not_seen"])
        self.assertFalse(by_term["disc bulge"]["not_seen"])
        topics = {t["name"]: t for t in scan_guide.find_topics(REPORT)}
        self.assertTrue(topics["Spinal Stenosis"]["not_seen"])
        self.assertFalse(topics["Herniated Disk"]["not_seen"])  # "disc" spelling matches "Disk"

    def test_urgent_phrases_ignore_negation(self):
        self.assertEqual(scan_guide.urgent_phrases("No acute hemorrhage. No midline shift."), [])
        self.assertEqual(scan_guide.urgent_phrases("Small subdural collection on the left."), ["subdural"])

    def test_left_and_right_are_not_report_words(self):
        self.assertEqual(scan_guide.find_terms("left right left"), [])


class ExplainTests(unittest.TestCase):
    def setUp(self):
        ocr_service._gemini_rest_until.clear()
        env = {name: "" for name in ocr_service.GEMINI_KEY_VARIABLES}
        env.update({report_explainer.AI_FLAG: "", "GEMINI_REPORT_MODEL": ""})
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)

    def test_without_key_uses_offline_words_and_never_calls_out(self):
        with mock.patch("requests.post") as post:
            result = report_explainer.explain(REPORT)
        post.assert_not_called()
        self.assertTrue(result["success"])
        self.assertIsNone(result["ai"])
        self.assertEqual(result["ai_status"], "off")
        self.assertIn("not available", result["offline_message"])
        self.assertIn("discuss your report with your doctor", result["disclaimer"])
        self.assertTrue(result["terms"])

    def test_with_key_shows_labelled_ai_explanation(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
                mock.patch("requests.post", return_value=gemini_response(GOOD_AI)):
            result = report_explainer.explain(REPORT)
        self.assertEqual(result["ai_status"], "ok")
        self.assertIn("Gemini", result["ai"]["label"])
        self.assertTrue(result["ai"]["summary"].startswith("The report says"))
        self.assertTrue(result["terms"])  # offline words are still shown

    def test_switch_off_skips_ai(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", report_explainer.AI_FLAG: "0"}), \
                mock.patch("requests.post") as post:
            result = report_explainer.explain(REPORT)
        post.assert_not_called()
        self.assertIsNone(result["ai"])

    def test_diagnosis_or_treatment_answer_is_dropped(self):
        for bad in ("You have a slipped disc.", "Take a painkiller 500 mg.", "This is nothing to worry about."):
            answer = dict(GOOD_AI, summary="The report says a disc bulges. " + bad)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
                    mock.patch("requests.post", return_value=gemini_response(answer)):
                result = report_explainer.explain(REPORT)
            self.assertIsNone(result["ai"], bad)
            self.assertEqual(result["ai_status"], "unavailable")
            self.assertTrue(result["terms"])

    def test_gemini_failure_falls_back(self):
        failing = mock.Mock(status_code=503)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
                mock.patch("requests.post", return_value=failing):
            result = report_explainer.explain(REPORT)
        self.assertTrue(result["success"])
        self.assertIsNone(result["ai"])
        self.assertIn("not available", result["offline_message"])

    def test_slow_model_moves_on_to_the_next(self):
        import requests

        calls = []

        def post(url, **kw):
            calls.append((url, kw["timeout"]))
            if len(calls) == 1:
                raise requests.Timeout()
            return gemini_response(GOOD_AI)

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), mock.patch("requests.post", side_effect=post):
            result = report_explainer.explain(REPORT)
        self.assertEqual(result["ai_status"], "ok")
        self.assertEqual(len(calls), 2)
        self.assertLessEqual(calls[0][1], report_explainer.PER_CALL_SECONDS)

    def test_unreadable_image_without_ai_or_ocr_asks_to_paste(self):
        from PIL import Image

        with mock.patch.object(report_explainer, "_local_ocr", side_effect=RuntimeError("no tesseract")):
            result = report_explainer.explain("", [Image.new("RGB", (40, 40), "white")])
        self.assertFalse(result["success"])
        self.assertIn("paste the text", result["message"])


class RouteTests(unittest.TestCase):
    def setUp(self):
        from backend.app import app

        self.client = app.test_client()
        env = {name: "" for name in ocr_service.GEMINI_KEY_VARIABLES}
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)

    def test_page_renders_with_nav_entry_and_sources(self):
        html = self.client.get("/scans").get_data(as_text=True)
        self.assertIn('href="/scans"', html)
        self.assertIn("Explain my scan report", html)
        self.assertIn("medlineplus.gov/ency/article/007352.htm", html)
        self.assertIn("not a diagnosis", html)
        self.assertEqual(self.client.get("/mri").status_code, 200)

    def test_report_api_text_and_validation(self):
        data = self.client.post("/api/scan-report", json={"text": REPORT}).get_json()
        self.assertTrue(data["success"])
        self.assertTrue(data["terms"])
        self.assertEqual(self.client.post("/api/scan-report", json={"text": ""}).status_code, 400)

    def test_report_api_text_file_upload(self):
        upload = {"file": (io.BytesIO(REPORT.encode()), "report.txt")}
        data = self.client.post("/api/scan-report", data=upload, content_type="multipart/form-data").get_json()
        self.assertTrue(data["success"])
        self.assertIn("disc bulge", [t["term"] for t in data["terms"]])

    def test_report_api_rejects_other_files(self):
        upload = {"file": (io.BytesIO(b"x"), "report.docx")}
        response = self.client.post("/api/scan-report", data=upload, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 400)

    def test_guide_api(self):
        data = self.client.get("/api/scans").get_json()
        self.assertEqual(len(data["data"]["scans"]), 4)


if __name__ == "__main__":
    unittest.main()
