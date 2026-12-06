"""Responsible AI, privacy, low-storage, and copy compliance tests."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))


class ResponsibleAIAuditTests(unittest.TestCase):
    def test_runtime_requirements_lean(self) -> None:
        reqs = (BACKEND_DIR / "requirements.txt").read_text(encoding="utf-8").lower()
        for banned in ("torch", "tensorflow", "easyocr", "paddleocr", "shap"):
            self.assertNotIn(banned, reqs, f"Banned heavy runtime package found: {banned}")

    def test_all_model_artifacts_under_3mb_and_documented(self) -> None:
        artifacts_dir = ROOT_DIR / "ml" / "artifacts"
        expected_keys = {
            "diabetes_lab",
            "diabetes_lifestyle",
            "heart",
            "kidney",
            "liver",
            "cancer_breast",
        }
        found_keys = set()
        for key in expected_keys:
            model_path = artifacts_dir / key / "v1" / "model.joblib"
            card_path = artifacts_dir / key / "v1" / "model_card.json"
            self.assertTrue(model_path.exists(), f"Missing {model_path}")
            self.assertTrue(card_path.exists(), f"Missing {card_path}")
            self.assertLess(model_path.stat().st_size, 3 * 1024 * 1024)
            card = json.loads(card_path.read_text(encoding="utf-8"))
            self.assertTrue(card["gate_passed"], f"Gate failed for {key}")
            self.assertTrue(len(card["known_limits"]) >= 2)
            self.assertTrue(card["citation"])
            found_keys.add(key)
        self.assertEqual(found_keys, expected_keys)

    def test_frontend_microcopy_and_credits(self) -> None:
        translations_src = (
            ROOT_DIR / "frontend" / "src" / "i18n" / "translations.js"
        ).read_text(encoding="utf-8")
        self.assertNotIn("AI-powered", translations_src)
        self.assertNotIn("confidence", translations_src.lower())
        self.assertIn("not a diagnosis", translations_src.lower())
        self.assertIn("यह निदान नहीं है", translations_src)
        self.assertIn("Aditya Kumar", translations_src)
        self.assertIn("Akshat Saxena", translations_src)

        index_html = (ROOT_DIR / "frontend" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Aditya Kumar, Akshat Saxena", index_html)

        pkg = json.loads((ROOT_DIR / "frontend" / "package.json").read_text(encoding="utf-8"))
        self.assertIn("Aditya Kumar", pkg["author"])
        self.assertIn("Akshat Saxena", pkg["author"])

        pyproj = (BACKEND_DIR / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("Aditya Kumar", pyproj)
        self.assertIn("Akshat Saxena", pyproj)


if __name__ == "__main__":
    unittest.main(verbosity=2)
