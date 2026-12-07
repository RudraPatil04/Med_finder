"""Scans and reports guide: sourced content, offline report words, AI safety filter, routes.
Gemini is always mocked; these tests make no network calls and need no medicine database."""
import io
import json
import os
import unittest
from unittest import mock

from backend import ocr_service, prescription_reader, report_explainer, report_values, scan_guide, scan_image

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


FRACTURE_IMAGE = {
    "kind": "scan_image", "report_text": "", "modality": "xray", "body_part": "left wrist",
    "image_quality": "fair", "finding": "fracture", "fracture_type": "hairline_or_crack", "confidence": "high",
    "observations": ["There appears to be a thin dark line across the lower end of the forearm bone."],
    "why_unsure": "Only one view and a photo of a screen.",
}


class ScanImageTests(unittest.TestCase):
    def setUp(self):
        from PIL import Image

        ocr_service._gemini_rest_until.clear()
        env = {name: "" for name in ocr_service.GEMINI_KEY_VARIABLES}
        env.update({report_explainer.AI_FLAG: "", "GEMINI_REPORT_MODEL": "", "GEMINI_API_KEY": "test-key"})
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)
        self.image = Image.new("RGB", (60, 60), "black")

    def test_xray_fracture_gets_fixed_headline_and_fracture_card(self):
        with mock.patch("requests.post", return_value=gemini_response(FRACTURE_IMAGE)) as post:
            result = report_explainer.explain("", [self.image])
        self.assertEqual(post.call_count, 1)
        self.assertEqual(result["kind"], "scan_image")
        check = result["image_check"]
        self.assertIn("possible hairline crack", check["headline"])
        self.assertEqual(check["condition"]["key"], "fracture")
        self.assertIn("not a diagnosis", result["image_label"])
        self.assertTrue(check["condition"]["precautions"] and check["condition"]["treatment"])

    def test_poor_photo_never_reports_high_confidence(self):
        answer = dict(FRACTURE_IMAGE, image_quality="poor")
        with mock.patch("requests.post", return_value=gemini_response(answer)):
            check = report_explainer.explain("", [self.image])["image_check"]
        self.assertEqual(check["confidence"], "medium")

    def test_no_obvious_finding_is_never_called_normal(self):
        answer = dict(FRACTURE_IMAGE, finding="none_obvious", fracture_type="")
        with mock.patch("requests.post", return_value=gemini_response(answer)):
            check = report_explainer.explain("", [self.image])["image_check"]
        self.assertIn("does not mean the scan is normal", check["advice"])
        self.assertNotIn("condition", check)

    def test_unsafe_image_answer_is_dropped(self):
        for bad in ("The bone is normal.", "You have a fracture.", "There is definitely a break."):
            answer = dict(FRACTURE_IMAGE, observations=[bad])
            with mock.patch("requests.post", return_value=gemini_response(answer)):
                result = report_explainer.explain("", [self.image])
            self.assertNotEqual(result.get("kind"), "scan_image", bad)

    def test_unknown_finding_becomes_unclear(self):
        answer = dict(FRACTURE_IMAGE, finding="cancer", fracture_type="")
        with mock.patch("requests.post", return_value=gemini_response(answer)):
            check = report_explainer.explain("", [self.image])["image_check"]
        self.assertEqual(check["finding"], "unclear")

    def test_photo_of_written_report_is_transcribed_then_explained(self):
        answers = [gemini_response({"kind": "report", "report_text": REPORT}), gemini_response(GOOD_AI)]
        with mock.patch("requests.post", side_effect=answers) as post:
            result = report_explainer.explain("", [self.image])
        self.assertEqual(post.call_count, 2)
        self.assertEqual(result["kind"], "report")
        self.assertEqual(result["read_by"], "Gemini AI")
        self.assertEqual(result["ai_status"], "ok")
        self.assertIn("Herniated Disk", [c["topic"] for c in result["conditions"]])

    def test_without_ai_a_scan_picture_says_ai_is_needed(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}), \
                mock.patch.object(report_explainer, "_local_ocr", return_value=""):
            result = report_explainer.explain("", [self.image])
        self.assertFalse(result["success"])
        self.assertIn("needs a Gemini key", result["message"])

    def test_xray_photo_when_ai_quota_is_used_up_says_so_without_ocr(self):
        with mock.patch("requests.post", return_value=mock.Mock(status_code=429)), \
                mock.patch.object(report_explainer, "_local_ocr") as ocr:
            result = report_explainer.explain("", [self.image], "xray")
        ocr.assert_not_called()
        self.assertFalse(result["success"])
        self.assertEqual(result["kind"], "scan_unchecked")
        self.assertIn("X-ray photo was received", result["message"])
        self.assertIn("used up its limit", result["message"])
        self.assertNotIn("report text", result["message"])

    def test_mri_photo_when_ai_unreachable_says_so(self):
        import requests

        with mock.patch("requests.post", side_effect=requests.ConnectionError()), \
                mock.patch.object(report_explainer, "_local_ocr") as ocr:
            result = report_explainer.explain("", [self.image], "mri")
        ocr.assert_not_called()
        self.assertEqual(result["kind"], "scan_unchecked")
        self.assertIn("MRI photo was received", result["message"])
        self.assertIn("could not be reached", result["message"])

    def test_report_box_photo_still_falls_back_to_local_ocr(self):
        with mock.patch("requests.post", return_value=mock.Mock(status_code=429)), \
                mock.patch.object(report_explainer, "_local_ocr", return_value="") as ocr:
            result = report_explainer.explain("", [self.image], None)
        ocr.assert_called_once()
        self.assertNotEqual(result.get("kind"), "scan_unchecked")

    def test_every_scan_has_sourced_condition_cards(self):
        for scan in scan_guide.get_guide()["scans"]:
            self.assertGreaterEqual(len(scan["conditions"]), 4, scan["id"])
            for c in scan["conditions"]:
                self.assertTrue(c["url"].startswith("https://medlineplus.gov/"))
                self.assertTrue(c["treatment"] and c["precautions"] and c["urgent"])

    def test_xray_box_offers_lung_findings_and_mri_box_does_not(self):
        def finding_line(text):
            return next(line for line in text.splitlines() if line.startswith('"finding"'))
        xray, mri = finding_line(scan_image.prompt("xray")), finding_line(scan_image.prompt("mri"))
        for key in ("pneumonia", "tuberculosis", "pleural_effusion", "collapsed_lung", "lung_mass", "fracture"):
            self.assertIn(f'"{key}"', xray)
            self.assertNotIn(f'"{key}"', mri)
        self.assertIn('"herniated_disk"', mri)

    def test_finding_outside_the_box_list_becomes_unclear(self):
        answer = dict(FRACTURE_IMAGE, finding="herniated_disk", fracture_type="")
        with mock.patch("requests.post", return_value=gemini_response(answer)):
            check = report_explainer.explain("", [self.image], expected="xray")["image_check"]
        self.assertEqual(check["finding"], "unclear")
        self.assertNotIn("condition", check)

    def test_lung_finding_in_xray_box_gets_its_card(self):
        answer = dict(FRACTURE_IMAGE, finding="pleural_effusion", fracture_type="", body_part="chest")
        with mock.patch("requests.post", return_value=gemini_response(answer)):
            check = report_explainer.explain("", [self.image], expected="xray")["image_check"]
        self.assertEqual(check["condition"]["key"], "pleural_effusion")
        self.assertIn("may see signs", check["headline"])

    def test_mri_uploaded_in_xray_box_says_so(self):
        answer = dict(FRACTURE_IMAGE, modality="mri")
        with mock.patch("requests.post", return_value=gemini_response(answer)):
            check = report_explainer.explain("", [self.image], expected="xray")["image_check"]
        self.assertIn("upload it in the MRI scan box", check["mismatch"])


class FakeSession:
    def __init__(self, logits):
        self.logits = logits

    def get_inputs(self):
        return [type("I", (), {"name": "input"})()]

    def run(self, _outputs, feed):
        assert feed["input"].shape == (1, 3, 224, 224)
        return [[self.logits]]


LUNG_META = {"classes": ["No disease", "Pneumonia", "COVID-19", "Tuberculosis"],
             "output": "logits",
             "test": {"accuracy": 90.0, "recall": {"Tuberculosis": 0.97}}}


class LungModelTests(unittest.TestCase):
    def setUp(self):
        from PIL import Image

        ocr_service._gemini_rest_until.clear()
        env = {name: "" for name in ocr_service.GEMINI_KEY_VARIABLES}
        env.update({report_explainer.AI_FLAG: "", "GEMINI_REPORT_MODEL": "", "GEMINI_API_KEY": "test-key"})
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)
        self.image = Image.new("RGB", (60, 60), "black")

    def run_with(self, logits, answer):
        from backend import lung_model

        with mock.patch.object(lung_model, "enabled", return_value=True), \
                mock.patch.object(lung_model, "_load", return_value=(FakeSession(logits), LUNG_META)), \
                mock.patch("requests.post", return_value=gemini_response(answer)):
            return report_explainer.explain("", [self.image], expected="xray")

    def test_off_when_switched_off_or_file_missing(self):
        from backend import lung_model

        with mock.patch.dict(os.environ, {lung_model.MODEL_ENV: "0"}):
            self.assertFalse(lung_model.enabled())
            self.assertIsNone(lung_model.check(self.image))
        with mock.patch.dict(os.environ, {lung_model.MODEL_ENV: "/nowhere/lung_xray.onnx"}):
            self.assertFalse(lung_model.enabled())

    def test_chest_xray_gets_model_match_and_card(self):
        chest = dict(FRACTURE_IMAGE, finding="none_obvious", fracture_type="", body_part="chest")
        result = self.run_with([0, 0, 0, 5], chest)
        m = result["lung_model"]
        self.assertIn("Tuberculosis", m["headline"])
        self.assertEqual(m["condition"]["key"], "tuberculosis")
        self.assertIn("90.0% accurate on held-out images", m["label"])
        self.assertEqual(m["classes"][0]["test_recall"], 0.97)

    def test_no_disease_class_is_never_called_normal(self):
        chest = dict(FRACTURE_IMAGE, finding="none_obvious", fracture_type="", body_part="chest")
        m = self.run_with([5, 0, 0, 0], chest)["lung_model"]
        self.assertNotIn("normal", m["headline"].lower())
        self.assertIn("does not mean the X-ray is normal", m["advice"])
        self.assertNotIn("condition", m)
        self.assertTrue(all("normal" not in c["name"].lower() for c in m["classes"]))

    def test_preprocess_matches_training_shape_and_inverts_negatives(self):
        import numpy as np
        from PIL import Image
        from backend import lung_preprocess

        # a film stored as a negative: bright border, bright lungs, dark middle (mediastinum)
        neg = np.full((256, 256), 240, np.uint8)
        neg[64:192, 64:192] = 60
        neg[64:160, 48:96] = 200
        neg[64:160, 160:208] = 200
        neg[64:160, 112:144] = 20
        self.assertTrue(lung_preprocess.auto_invert(neg)[1])
        self.assertFalse(lung_preprocess.auto_invert(255 - neg)[1])
        x = lung_preprocess.preprocess(Image.fromarray(255 - neg))
        self.assertEqual(x.shape, (1, 3, 224, 224))
        self.assertEqual(x.dtype, np.float32)

    def test_label_states_the_known_weakness(self):
        chest = dict(FRACTURE_IMAGE, finding="none_obvious", fracture_type="", body_part="chest")
        m = self.run_with([0, 5, 0, 0], chest)["lung_model"]
        self.assertIn("often says pneumonia", m["external_note"])
        self.assertEqual(m["condition"]["key"], "pneumonia")

    def test_wrist_xray_does_not_run_lung_model(self):
        result = self.run_with([0, 0, 0, 5], FRACTURE_IMAGE)
        self.assertNotIn("lung_model", result)


V3_META = {"classes": ["pneumonia", "tb", "emphysema"],
           "thresholds": {"pneumonia": 0.8098, "tb": 0.8431, "emphysema": 0.3231},
           "output": "independent sigmoid probabilities (multi-label; they do not sum to 1)",
           "headline": {"pneumonia": {"sensitivity": 0.962, "specificity": 0.774},
                        "tb": {"sensitivity": 0.224, "specificity": 1.0},
                        "emphysema": {"sensitivity": 0.891, "specificity": 0.486},
                        "montgomery_healthy_flagged_any_disease": 0.25}}


class V3Session(FakeSession):
    def run(self, _outputs, feed):
        assert feed["input"].shape == (1, 1, 224, 224)
        return [[self.logits]]


class LungModelV3Tests(LungModelTests.__bases__[0]):
    setUp = LungModelTests.setUp

    def run_v3(self, probs, body_part="chest"):
        from backend import lung_model

        chest = dict(FRACTURE_IMAGE, finding="none_obvious", fracture_type="", body_part=body_part)
        with mock.patch.object(lung_model, "enabled", return_value=True), \
                mock.patch.object(lung_model, "_load", return_value=(V3Session(probs), V3_META)), \
                mock.patch("requests.post", return_value=gemini_response(chest)):
            return report_explainer.explain("", [self.image], expected="xray")

    def test_flags_use_each_threshold_and_show_measured_numbers(self):
        m = self.run_v3([0.9390, 1.0, 0.7264])["lung_model"]
        self.assertEqual(m["version"], 3)
        self.assertTrue(all(r["flagged"] for r in m["classes"]))
        self.assertIn("Pneumonia", m["headline"])
        self.assertEqual(m["condition"]["key"], "pneumonia")
        tb = next(r for r in m["classes"] if r["class"] == "tb")
        self.assertIn("caught 22%", tb["note"])
        self.assertIn("misses most TB", tb["note"])

    def test_tb_below_threshold_is_not_flagged(self):
        m = self.run_v3([0.0261, 0.7794, 0.4449])["lung_model"]
        flagged = [r["class"] for r in m["classes"] if r["flagged"]]
        self.assertEqual(flagged, ["emphysema"])
        self.assertEqual((m["top_class"], m["top_percent"]), ("emphysema", 44))
        self.assertIn("Emphysema", m["headline"])
        self.assertNotIn("condition", m)  # no sourced COPD card yet

    def test_nothing_flagged_is_never_called_normal(self):
        m = self.run_v3([0.0896, 0.0, 0.0686])["lung_model"]
        self.assertIn("did not flag", m["headline"])
        self.assertIn("does not mean the X-ray is normal", m["advice"])
        self.assertNotIn("normal", m["headline"].lower())

    def test_xrv_preprocess_shape_and_range(self):
        import numpy as np
        from PIL import Image
        from backend import lung_xrv_preprocess

        g = np.zeros((300, 200), np.uint8)
        g[:, 100:] = 255
        x = lung_xrv_preprocess.preprocess(Image.fromarray(g))
        self.assertEqual(x.shape, (1, 1, 224, 224))
        self.assertAlmostEqual(float(x.min()), -1024.0)
        self.assertAlmostEqual(float(x.max()), 1024.0)


class LiveCheckFixTests(unittest.TestCase):
    def test_fracture_report_gets_fracture_card(self):
        with mock.patch.dict(os.environ, {n: "" for n in ocr_service.GEMINI_KEY_VARIABLES}):
            result = report_explainer.explain("X-ray right wrist. Non-displaced hairline fracture of the distal radius. "
                                              "No dislocation. Impression: hairline fracture.")
        self.assertEqual([c["key"] for c in result["conditions"]], ["fracture"])

    def test_negated_fracture_gets_no_card(self):
        with mock.patch.dict(os.environ, {n: "" for n in ocr_service.GEMINI_KEY_VARIABLES}):
            result = report_explainer.explain("X-ray left ankle. No fracture or dislocation seen. Soft tissue swelling.")
        self.assertEqual(result["conditions"], [])

    def test_question_objects_become_plain_text(self):
        answer = dict(GOOD_AI, questions=[{"question": "How long will it take to heal?"}, "Do I need a cast?"])
        parsed = report_explainer.parse_ai_answer(json.dumps(answer))
        self.assertEqual(parsed["questions"], ["How long will it take to heal?", "Do I need a cast?"])


class RouteTests(unittest.TestCase):
    def setUp(self):
        from backend.app import app

        self.client = app.test_client()
        env = {name: "" for name in ocr_service.GEMINI_KEY_VARIABLES}
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)

    def test_page_has_xray_mri_and_report_boxes(self):
        html = self.client.get("/scans").get_data(as_text=True)
        self.assertIn('href="/scans"', html)
        self.assertIn('data-scan-type="xray"', html)
        self.assertIn('data-scan-type="mri"', html)
        self.assertIn('data-scan-type="report"', html)
        self.assertEqual(html.count("data-scan-type="), 3)
        self.assertNotIn("Ultrasound", html)
        self.assertNotIn("CT scan", html)
        self.assertIn("not a diagnosis", html)
        self.assertIn('id="reportText"', html)
        self.assertEqual(self.client.get("/mri").status_code, 200)

    def test_report_box_text_is_explained_without_a_scan_type(self):
        with mock.patch.object(report_explainer, "explain", wraps=report_explainer.explain) as explain:
            data = self.client.post("/api/scan-report", data={"text": REPORT, "scan_type": "report"},
                                    content_type="multipart/form-data").get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["kind"], "report")
        self.assertIsNone(explain.call_args.args[2])

    def test_upload_sends_scan_type_to_the_checker(self):
        upload = {"file": (io.BytesIO(REPORT.encode()), "report.txt"), "scan_type": "mri"}
        with mock.patch.object(report_explainer, "explain", wraps=report_explainer.explain) as explain:
            self.client.post("/api/scan-report", data=upload, content_type="multipart/form-data")
        self.assertEqual(explain.call_args.args[2], "mri")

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


PRESCRIPTION = {
    "kind": "prescription",
    "medicines": [
        {"name": "Levocet 5 Tablet", "composition": "Levocetirizine 5mg", "dose": "0-0-1", "timing": "After food",
         "how_often": "Daily", "duration": "10 days", "written_reason": "itching", "general_use": ""},
        {"name": "Nitrofur SR 100", "composition": "", "dose": "1-0-1", "timing": "After food", "how_often": "Daily",
         "duration": "5 days", "written_reason": "urine infection", "general_use": "Used for urinary tract infections."},
        {"name": "Pan 40", "composition": "Pantoprazole 40mg", "dose": "1-0-0", "timing": "Before breakfast",
         "how_often": "Daily", "duration": "10 days", "written_reason": "acidity", "general_use": "You have acidity."},
    ],
    "vitals": [{"name": "BP", "value": "150/94 mmHg"}, {"name": "Pulse", "value": "78 /min"},
               {"name": "SpO2", "value": "89%"}, {"name": "BMI", "value": "24.1"}],
    "advice": [{"item": "Ultrasound (USG) of the abdomen and pelvis", "meaning": "A painless scan of the belly organs."},
               {"item": "Urine culture", "meaning": "This rules out infection."}],
    "notes": ["Review after 10 days"],
}


class PrescriptionTests(ScanImageTests.__bases__[0]):
    setUp = ScanImageTests.setUp

    def explain(self, answer=PRESCRIPTION):
        with mock.patch("requests.post", return_value=gemini_response(answer)) as post:
            result = report_explainer.explain("", [self.image])
        self.assertEqual(post.call_count, 1)
        return result

    def test_prescription_shows_medicines_not_conditions(self):
        result = self.explain()
        self.assertEqual(result["kind"], "prescription")
        self.assertNotIn("conditions", result)
        self.assertNotIn("topics", result)
        p = result["prescription"]
        self.assertEqual([m["name"] for m in p["medicines"]], ["Levocet 5 Tablet", "Nitrofur SR 100", "Pan 40"])
        self.assertEqual(p["reasons"], ["itching", "urine infection", "acidity"])
        self.assertEqual(p["medicines"][0]["search_url"], "/search?q=Levocet+5")
        self.assertIn("misread handwriting", result["image_label"])

    def test_dose_and_uses(self):
        meds = self.explain()["prescription"]["medicines"]
        self.assertEqual(meds[0]["dose_plain"], "1 at night")
        self.assertEqual(meds[1]["dose_plain"], "1 in the morning and 1 at night")
        self.assertEqual(meds[0]["use_source"], "checked")  # from our ingredient table
        self.assertEqual(meds[1]["use_source"], "ai")
        self.assertIsNone(meds[2]["use_source"] if not meds[2]["use"] else None)

    def test_unsafe_ai_explanations_are_dropped(self):
        p = self.explain()["prescription"]
        self.assertNotIn("You have", " ".join(m["use"] for m in p["medicines"]))
        self.assertEqual(p["advice"][1]["meaning"], "")

    def test_vitals_read_against_fixed_ranges(self):
        vitals = {v["name"]: v for v in self.explain()["prescription"]["vitals"]}
        self.assertEqual(vitals["BP"]["tone"], "watch")
        self.assertIn("High", vitals["BP"]["status"])
        self.assertEqual(vitals["Pulse"]["tone"], "ok")
        self.assertEqual(vitals["SpO2"]["tone"], "urgent")
        self.assertIn("Overweight", vitals["BMI"]["status"])

    def test_misread_names_flagged_and_junk_rows_dropped(self):
        meds = [dict(PRESCRIPTION["medicines"][0], name="Tonof\u30ed\u30f3tard Syrup"), {"name": "Ten"},
                {"name": "Xy", "dose": "1-0-0"}]
        p = self.explain(dict(PRESCRIPTION, medicines=meds))["prescription"]
        self.assertEqual([m["name"] for m in p["medicines"]], ["Toneftard Syrup".replace("e", "o", 1)])
        self.assertTrue(p["medicines"][0]["name_unclear"])

    def test_prescription_with_no_medicines_is_other(self):
        result = self.explain(dict(PRESCRIPTION, medicines=[]))
        self.assertFalse(result["success"])

    def test_prompt_excludes_letterhead(self):
        text = scan_image.prompt("report" if False else None)
        self.assertIn("Leave out the letterhead", text)
        self.assertIn('"prescription"', text)

    def test_pasted_prescription_text_is_not_explained_as_a_report(self):
        text = ("Rx\nTAB LEVOCET 5MG 0-0-1 x 10 days\nTAB PAN 40 1-0-0 before food\n"
                "CAP NITROFUR 100 1-0-1 x 5 days\nAdv: USG abdomen, urine culture")
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            result = report_explainer.explain(text)
        self.assertFalse(result["success"])
        self.assertEqual(result["kind"], "prescription_text")
        self.assertEqual(result["scanner_url"], "/scanner")

    def test_scan_report_text_is_still_explained(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            result = report_explainer.explain(REPORT)
        self.assertTrue(result["success"])


class AuditFixTests(unittest.TestCase):
    """Fixes from the 2026-12-01 audit."""

    def scan_answer(self, **extra):
        answer = {"kind": "scan_image", "modality": "xray", "body_part": "chest", "finding": "pneumonia",
                  "confidence": "low", "observations": ["There appears to be a hazy area."], "why_unsure": "photo"}
        answer.update(extra)
        return json.dumps(answer)

    def test_observations_sent_as_one_string_stay_one_sentence(self):
        result = scan_image.parse(self.scan_answer(observations="There appears to be a hazy area."), "xray")
        self.assertEqual(result["observations"], ["There appears to be a hazy area."])

    def test_single_medicine_object_is_read(self):
        answer = json.dumps({"kind": "prescription", "medicines": {"name": "Dolo 650", "dose": "1-0-1"}})
        result = scan_image.parse(answer)
        self.assertEqual([m["name"] for m in result["medicines"]], ["Dolo 650"])

    def test_report_terms_and_questions_not_split_into_letters(self):
        answer = dict(GOOD_AI, terms={"term": "disc bulge", "meaning": "This word means the disc extends."},
                      questions="Does this explain my pain?")
        parsed = report_explainer.parse_ai_answer(json.dumps(answer))
        self.assertEqual([t["term"] for t in parsed["terms"]], ["disc bulge"])
        self.assertEqual(parsed["questions"], ["Does this explain my pain?"])

    def test_high_blood_pressure_with_low_bottom_number_reads_high(self):
        from backend import prescription_reader

        status, tone = prescription_reader._vital("BP", "150/55 mmHg")
        self.assertTrue(status.startswith("High"), status)
        self.assertEqual(tone, "watch")
        self.assertTrue(prescription_reader._vital("BP", "85/55")[0].startswith("Lower"))
        self.assertEqual(prescription_reader._vital("BP", "118/76")[1], "ok")
        self.assertEqual(prescription_reader._vital("BP", "185/100")[1], "urgent")

    def test_mismatch_and_fracture_wording(self):
        result = scan_image.parse(self.scan_answer(modality="mri", body_part="knee", finding="fracture"), "xray")
        self.assertIn("This looks like an MRI scan, not an X-ray.", result["mismatch"])
        self.assertIn("upload it in the MRI scan box", result["mismatch"])
        self.assertNotIn("X-ray", result["advice"])
        self.assertIn("original images", result["advice"])
        ct = scan_image.parse(self.scan_answer(modality="ct", finding="unclear"), "mri")
        self.assertIn("This looks like a CT scan, not an MRI scan.", ct["mismatch"])

    def test_upload_limit_is_the_same_in_page_and_server(self):
        root = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(root, "static", "js", "scans.js"), encoding="utf-8") as handle:
            script = handle.read()
        self.assertEqual(report_explainer.MAX_UPLOAD_BYTES, 10 * 1024 * 1024)
        self.assertIn("var MAX_UPLOAD_BYTES = 10 * 1024 * 1024;", script)
        self.assertIn("file.size > MAX_UPLOAD_BYTES", script)
        self.assertIn("response.status === 413", script)

    def test_start_scripts_run_the_current_app(self):
        root = os.path.dirname(os.path.abspath(__file__))
        for name in ("start.bat", "start.sh"):
            with open(os.path.join(root, name), encoding="utf-8") as handle:
                script = handle.read()
            self.assertIn("-m backend.app", script, name)
            self.assertNotIn("python app.py", script, name)
            self.assertNotIn("pip install -q", script, name)


class ReportValuesTest(unittest.TestCase):
    """The report's own conclusion and values compared only with the range printed beside them."""

    US = ("ULTRASOUND ABDOMEN\nLiver: Measures 16.4 cm (normal up to 15 cm). Increased echogenicity.\n"
          "CBD: 4 mm (normal up to 6 mm).\nRight kidney: 10.2 x 4.6 cm (normal 9 - 12 cm).\n"
          "A 5 mm calculus, 2 cm from the hilum.\nSpleen: 11.0 cm (normal 8 - 13 cm).\n"
          "Haemoglobin 11.2 g/dL 13.0 - 17.0\nIMPRESSION:\nHepatomegaly with Grade I fatty liver.\n"
          "- Right renal calculus.\nDr. A Kumar, Consultant Radiologist")

    def test_impression_is_copied_and_stops_at_the_signature(self):
        self.assertEqual(report_values.impression(self.US),
                         ["Hepatomegaly with Grade I fatty liver.", "Right renal calculus."])
        self.assertEqual(report_values.impression(REPORT + "\n"), [])  # inline "Impression:" mid-line is not a heading
        self.assertEqual(report_values.impression("Impression: Normal study."), ["Normal study."])

    def test_values_use_only_the_printed_range(self):
        rows = {r["name"]: r for r in report_values.measurements(self.US)}
        self.assertEqual(set(rows), {"Liver", "CBD", "Spleen", "Haemoglobin"})  # no sizes, no "2 cm from"
        self.assertEqual(rows["Liver"]["tone"], "watch")
        self.assertIn("Above", rows["Liver"]["status"])
        self.assertEqual(rows["Liver"]["range"], "up to 15 cm")
        self.assertEqual(rows["CBD"]["tone"], "ok")
        self.assertIn("Below", rows["Haemoglobin"]["status"])
        self.assertEqual(rows["Haemoglobin"]["range"], "13.0 to 17.0 g/dL")
        for row in rows.values():
            self.assertIn("printed on the report", row["status"])

    def test_explain_returns_conclusion_and_values_without_ai(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "", report_explainer.AI_FLAG: "0"}):
            result = report_explainer.explain(self.US)
        self.assertEqual(result["impression"][0], "Hepatomegaly with Grade I fatty liver.")
        self.assertEqual(len(result["measurements"]), 4)


class PrescriptionPlainWordsTest(unittest.TestCase):

    def test_durations_and_shorthand_are_spelled_out(self):
        self.assertEqual(prescription_reader.explain_duration("5d"), ("5 days", True))
        self.assertEqual(prescription_reader.explain_duration("1/52"), ("1 week", True))
        self.assertEqual(prescription_reader.explain_duration("2/12"), ("2 months", True))
        self.assertEqual(prescription_reader.explain_duration("x 1 wk"), ("1 week", True))
        self.assertEqual(prescription_reader.explain_duration("continue"), ("", True))
        self.assertEqual(prescription_reader.explain_duration("3 doys"), ("", False))
        self.assertEqual(prescription_reader.explain_duration("15"), ("", False))
        self.assertEqual(prescription_reader.plain_words("BD"), "twice a day")
        self.assertEqual(prescription_reader.plain_words("SOS"), "only when needed (SOS)")
        self.assertEqual(prescription_reader.plain_words("After food"), "")

    def test_unclear_handwriting_is_flagged_and_summarised(self):
        answer = {"kind": "prescription", "medicines": [
            {"name": "Pan 40", "dose": "1-0-0", "duration": "1/52"},
            {"name": "Dolo 650", "dose": "1-1-1", "duration": "3 doys"},
            {"name": "Montek LC", "dose": "0-0-1", "duration": "10 days", "unclear": ["name", "dose", "bogus"]}],
            "vitals": [{"name": "BP", "value": "150/95"}, {"name": "Pulse", "value": "80"}]}
        built = prescription_reader.build(scan_image.parse(json.dumps(answer)))
        checks = [m["check"] for m in built["medicines"]]
        self.assertEqual(checks, [[], ["number of days"], ["medicine name", "dose"]])
        self.assertEqual(built["medicines"][0]["duration_plain"], "1 week")
        self.assertEqual(built["summary"][0], "We read 3 medicines and 2 measurements on the page.")
        self.assertIn("2 medicines have handwriting that may be misread", built["summary"][1])
        self.assertEqual(built["summary"][2], "1 measurement is outside the usual adult range.")


if __name__ == "__main__":
    unittest.main()
