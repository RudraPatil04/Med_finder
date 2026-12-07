"""Second Gemini key: when one free quota is used up (429), every Gemini caller moves on to
the next key, and with a single key nothing changes. Gemini is always mocked; no network."""
import json
import os
import unittest
from unittest import mock

from PIL import Image

from backend import ai_assistant, ocr_service, report_explainer

FIRST, SECOND, THIRD = "first-secret-key", "second-secret-key", "third-secret-key"

REPORT = ("MRI LUMBAR SPINE. Findings: L4-L5 diffuse disc bulge indenting the thecal sac. "
          "Impression: disc bulge. Clinical correlation recommended.")
GOOD_REPORT = {
    "is_scan_report": True, "report_text": "", "scan_type": "MRI lumbar spine",
    "summary": "The report says a disc in the lower back pushes out slightly.",
    "terms": [{"term": "disc bulge", "meaning": "This word means the disc extends past its usual edge."}],
    "questions": ["Does this explain my back pain?"],
}
FRACTURE_IMAGE = {
    "kind": "scan_image", "report_text": "", "modality": "xray", "body_part": "left wrist",
    "image_quality": "fair", "finding": "fracture", "fracture_type": "hairline_or_crack",
    "confidence": "high", "observations": ["There appears to be a thin dark line across the bone."],
    "why_unsure": "Only one view.",
}


def answer(text):
    response = mock.Mock(status_code=200)
    response.json.return_value = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
    return response


def quota_used_up():
    response = mock.Mock(status_code=429)
    response.json.return_value = {"error": {"status": "RESOURCE_EXHAUSTED", "message": "quota"}}
    response.text = "RESOURCE_EXHAUSTED"
    return response


def fake_gemini(exhausted, text):
    """requests.post stand-in: keys in `exhausted` get 429, any other key gets `text`."""
    used = []

    def post(url, headers=None, **kwargs):
        key = headers["x-goog-api-key"]
        used.append(key)
        return quota_used_up() if key in exhausted else answer(text)

    return post, used


class KeyFallbackBase(unittest.TestCase):
    def setUp(self):
        ai_assistant.clear_cache()
        env = {name: "" for name in ocr_service.GEMINI_KEY_VARIABLES}
        env.update({report_explainer.AI_FLAG: "", ai_assistant.AI_FLAG: "", "GEMINI_MODEL": "",
                    "GEMINI_REPORT_MODEL": "", "GEMINI_ASSISTANT_MODEL": ""})
        for patcher in (mock.patch.dict(os.environ, env),
                        mock.patch.dict(ocr_service._gemini_rest_until, {}, clear=True)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def keys(self, **env):
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)


class KeyListTests(KeyFallbackBase):
    def test_single_key_is_unchanged(self):
        self.keys(GEMINI_API_KEY=FIRST)
        self.assertEqual(ocr_service._gemini_keys(), [("GEMINI_API_KEY", FIRST)])

    def test_second_key_variable_comes_after_the_first(self):
        self.keys(GEMINI_API_KEY=FIRST, GEMINI_API_KEY_2=SECOND)
        self.assertEqual([name for name, _ in ocr_service._gemini_keys()],
                         ["GEMINI_API_KEY", "GEMINI_API_KEY_2"])

    def test_comma_separated_list_and_repeats(self):
        self.keys(GEMINI_API_KEY=FIRST, GEMINI_API_KEY_2=f" {SECOND} , {FIRST},,{THIRD} ")
        self.assertEqual(ocr_service._gemini_keys(), [
            ("GEMINI_API_KEY", FIRST), ("GEMINI_API_KEY_2", SECOND), ("GEMINI_API_KEY_2#3", THIRD)])

    def test_only_second_key_set_still_counts_as_ai_on(self):
        self.keys(GEMINI_API_KEY_2=SECOND)
        self.assertTrue(report_explainer.ai_enabled())
        self.assertEqual(ocr_service._gemini_key(), SECOND)


class PrescriptionTests(KeyFallbackBase):
    def test_prescription_moves_to_listed_key_and_never_prints_keys(self):
        self.keys(GEMINI_API_KEY=FIRST, GEMINI_API_KEY_2=f"{SECOND},{THIRD}")
        post, used = fake_gemini({FIRST, SECOND}, "Tab Pan 40")
        with mock.patch.object(ocr_service.requests, "post", side_effect=post), \
                mock.patch("builtins.print") as printed:
            text = ocr_service._gemini_text(Image.new("RGB", (600, 200), "white"))
        self.assertEqual(text, "Tab Pan 40")
        self.assertEqual(used[-1], THIRD)
        log = " ".join(str(call.args) for call in printed.call_args_list)
        self.assertIn("switching to GEMINI_API_KEY_2#2", log)
        for secret in (FIRST, SECOND, THIRD):
            self.assertNotIn(secret, log)

    def test_all_keys_used_up_falls_through_to_next_reader(self):
        self.keys(GEMINI_API_KEY=FIRST, GEMINI_API_KEY_2=SECOND)
        post, _ = fake_gemini({FIRST, SECOND}, "unused")
        with mock.patch.object(ocr_service.requests, "post", side_effect=post), \
                mock.patch.object(ocr_service, "_google_vision_key", return_value=""), \
                mock.patch.object(ocr_service, "_ocr_image", return_value="tesseract text"), \
                mock.patch("builtins.print"):
            text, reader = ocr_service._image_text(Image.new("RGB", (600, 200), "white"))
        self.assertEqual((text, reader), ("tesseract text", "tesseract"))


class ScansTests(KeyFallbackBase):
    def test_report_explainer_uses_second_key(self):
        self.keys(GEMINI_API_KEY=FIRST, GEMINI_API_KEY_2=SECOND)
        post, used = fake_gemini({FIRST}, json.dumps(GOOD_REPORT))
        with mock.patch("requests.post", side_effect=post):
            result = report_explainer.explain(REPORT)
        self.assertEqual(result["ai_status"], "ok")
        self.assertEqual(used[-1], SECOND)
        self.assertIn("GEMINI_API_KEY", ocr_service._gemini_rest_until)  # used-up key rests
        self.assertNotIn(FIRST, json.dumps(result))

    def test_rested_key_is_tried_last_next_time(self):
        self.keys(GEMINI_API_KEY=FIRST, GEMINI_API_KEY_2=SECOND)
        post, used = fake_gemini({FIRST}, json.dumps(GOOD_REPORT))
        with mock.patch("requests.post", side_effect=post):
            report_explainer.explain(REPORT)
            used.clear()
            report_explainer.explain(REPORT)
        self.assertEqual(used, [SECOND])

    def test_xray_image_check_uses_second_key(self):
        self.keys(GEMINI_API_KEY=FIRST, GEMINI_API_KEY_2=SECOND)
        post, used = fake_gemini({FIRST}, json.dumps(FRACTURE_IMAGE))
        with mock.patch("requests.post", side_effect=post):
            result = report_explainer.explain("", [Image.new("RGB", (60, 60), "black")])
        self.assertEqual(result["kind"], "scan_image")
        self.assertEqual(used[-1], SECOND)

    def test_single_key_used_up_still_degrades_gracefully(self):
        self.keys(GEMINI_API_KEY=FIRST)
        post, used = fake_gemini({FIRST}, "unused")
        with mock.patch("requests.post", side_effect=post):
            result = report_explainer.explain(REPORT)
        self.assertTrue(result["success"])
        self.assertIsNone(result["ai"])
        self.assertEqual(set(used), {FIRST})


class AssistantTests(KeyFallbackBase):
    def test_assistant_uses_second_key(self):
        self.keys(GEMINI_API_KEY=FIRST, GEMINI_API_KEY_2=SECOND)
        post, used = fake_gemini({FIRST}, "Same recorded composition. Confirm with a pharmacist.")
        with mock.patch.object(ai_assistant.requests, "post", side_effect=post):
            text = ai_assistant._gemini_post({"contents": []}, ai_assistant.time.monotonic() + 30)
        self.assertIn("pharmacist", text)
        self.assertEqual(used[-1], SECOND)
        self.assertIn("GEMINI_API_KEY", ocr_service._gemini_rest_until)


class ScannerPageTests(KeyFallbackBase):
    def test_scanner_page_counts_second_key(self):
        from backend.app import app

        self.keys(GEMINI_API_KEY_2=SECOND)
        with mock.patch("backend.app.render_template", return_value="ok") as render:
            app.test_client().get("/scanner")
        self.assertTrue(render.call_args.kwargs["gemini_ocr"])


if __name__ == "__main__":
    unittest.main()
