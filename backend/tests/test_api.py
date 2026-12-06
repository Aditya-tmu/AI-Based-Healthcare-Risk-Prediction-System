"""Comprehensive backend unit and API tests for Sparkers Health.

Covers:
- Model loading, /api/models metadata, /api/whatif and /api/predict across all 6 modules (5 sample rows each)
- Out-of-range validation rejection
- Plain-language factor names and screening disclaimer checks
- In-memory PDF text extraction and Pillow+Tesseract OCR across 10 synthetic lab reports (hit-rate)
- Oversized (>2 MB) and wrong-magic-byte file rejection
- User-scoped isolation (another user cannot read or delete rows), expired file cleanup, account deletion
"""

from __future__ import annotations

import io
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import jwt
import pandas as pd
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.main import app
from app.services.prediction import SCREENING_DISCLAIMER, get_model_registry
from app.services.retention import cleanup_expired_files


def make_text_pdf(lines: list[str]) -> bytes:
    """Create a minimal valid text-layer PDF in memory without external libraries."""
    escaped = []
    y = 740
    for line in lines:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        escaped.append(f"BT /F1 12 Tf 50 {y} Td ({safe}) Tj ET")
        y -= 20
    stream_body = "\n".join(escaped).encode("latin-1")
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream_body)} >> stream\n".encode("latin-1")
        + stream_body
        + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))
    buf.write(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return buf.getvalue()


def make_report_image(lines: list[str], fmt: str = "PNG") -> bytes:
    """Render a crisp synthetic lab report image for Tesseract OCR testing."""
    img = Image.new("RGB", (1100, 750), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    font = None
    for candidate in (
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if Path(candidate).exists():
            font = ImageFont.truetype(candidate, 28)
            break
    if font is None:
        font = ImageFont.load_default()

    y = 40
    for line in lines:
        draw.text((40, y), line, fill=(15, 15, 15), font=font)
        y += 52

    out = io.BytesIO()
    img.save(out, format=fmt)
    return out.getvalue()


class FakeQuery:
    """In-memory mock of Supabase table query builder respecting user_id filtering."""

    def __init__(self, store: list[dict], table_name: str) -> None:
        self.store = store
        self.table_name = table_name
        self._filters: list[tuple[str, str, object]] = []
        self._limit: int | None = None
        self._range: tuple[int, int] | None = None
        self._order: tuple[str, bool] | None = None
        self._op = "select"
        self._payload = None

    def select(self, *_args, **_kwargs):
        self._op = "select"
        return self

    def insert(self, payload):
        self._op = "insert"
        self._payload = payload
        return self

    def upsert(self, payload, **_kwargs):
        self._op = "upsert"
        self._payload = payload
        return self

    def update(self, payload):
        self._op = "update"
        self._payload = payload
        return self

    def delete(self):
        self._op = "delete"
        return self

    def eq(self, col, val):
        self._filters.append(("eq", col, val))
        return self

    def lte(self, col, val):
        self._filters.append(("lte", col, val))
        return self

    @property
    def not_(self):
        return _NotFilterProxy(self)

    def order(self, col, desc=False):
        self._order = (col, desc)
        return self

    def limit(self, n):
        self._limit = n
        return self

    def range(self, start, end):
        self._range = (start, end)
        return self

    def _matches(self, row: dict) -> bool:
        for op, col, val in self._filters:
            rv = row.get(col)
            if op == "eq" and rv != val:
                return False
            if op == "not_is_null" and rv is None:
                return False
            if op == "lte" and (rv is None or str(rv) > str(val)):
                return False
        return True

    def execute(self):
        res = MagicMock()
        if self._op == "insert":
            row = dict(self._payload)
            row.setdefault("id", f"row-{len(self.store) + 1}")
            row.setdefault("created_at", datetime.now(timezone.utc).isoformat())
            self.store.append(row)
            res.data = [row]
            return res

        if self._op == "upsert":
            row = dict(self._payload)
            key_col = "id" if self.table_name == "profiles" else "model_key"
            existing = next((r for r in self.store if r.get(key_col) == row.get(key_col)), None)
            if existing:
                existing.update(row)
                res.data = [existing]
            else:
                self.store.append(row)
                res.data = [row]
            return res

        matched = [r for r in self.store if self._matches(r)]
        if self._op == "update":
            for r in matched:
                r.update(self._payload)
            res.data = matched
            return res

        if self._op == "delete":
            self.store[:] = [r for r in self.store if r not in matched]
            res.data = matched
            return res

        if self._order:
            col, desc = self._order
            matched.sort(key=lambda r: str(r.get(col) or ""), reverse=desc)
        if self._range:
            s, e = self._range
            matched = matched[s : e + 1]
        elif self._limit is not None:
            matched = matched[: self._limit]
        res.data = matched
        return res


class _NotFilterProxy:
    def __init__(self, q: FakeQuery) -> None:
        self.q = q

    def is_(self, col, val):
        if val == "null":
            self.q._filters.append(("not_is_null", col, None))
        return self.q


class FakeStorageBucket:
    def __init__(self, files: dict[str, bytes]) -> None:
        self.files = files

    def upload(self, path: str, file: bytes, **_kwargs):
        self.files[path] = file

    def remove(self, paths: list[str]):
        for p in paths:
            self.files.pop(p, None)

    def list(self, prefix: str):
        out = []
        for path in list(self.files):
            if path.startswith(f"{prefix}/"):
                out.append({"name": path.split("/", 1)[1]})
        return out

    def create_signed_url(self, path: str, expires_in: int = 120):
        return {"signedURL": f"https://example.local/signed/{path}?exp={expires_in}"}


class FakeSupabaseClient:
    def __init__(self) -> None:
        self.tables: dict[str, list[dict]] = {
            "profiles": [],
            "assessments": [],
            "feedback": [],
            "model_registry": [],
        }
        self.bucket_files: dict[str, bytes] = {}
        self.deleted_auth_users: list[str] = []
        self.storage = MagicMock()
        self.storage.from_.return_value = FakeStorageBucket(self.bucket_files)
        self.auth = MagicMock()
        self.auth.admin.delete_user.side_effect = self._delete_auth_user

    def _delete_auth_user(self, user_id: str):
        self.deleted_auth_users.append(user_id)
        for tbl in ("profiles", "assessments", "feedback"):
            key = "id" if tbl == "profiles" else "user_id"
            self.tables[tbl] = [r for r in self.tables[tbl] if r.get(key) != user_id]

    def table(self, name: str) -> FakeQuery:
        return FakeQuery(self.tables[name], name)


class SparkersBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        cls.registry = get_model_registry()
        cls.jwt_secret = "test-secret-for-unit-tests-only-32bytes"

    def _auth_header(self, user_id: str) -> dict[str, str]:
        token = jwt.encode(
            {
                "sub": user_id,
                "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
            },
            self.jwt_secret,
            algorithm="HS256",
        )
        return {"Authorization": f"Bearer {token}"}

    def test_01_models_endpoint_and_five_sample_rows_per_module(self) -> None:
        resp = self.client.get("/api/models")
        self.assertEqual(resp.status_code, 200)
        models = resp.json()["models"]
        keys = {m["model_key"] for m in models}
        self.assertEqual(
            keys,
            {"diabetes_lab", "diabetes_lifestyle", "heart", "kidney", "liver", "cancer_breast"},
        )

        # Test 5 real sample rows per module through /api/whatif
        for m in models:
            key = m["model_key"]
            raw_path = ROOT_DIR / "ml" / "data" / "raw" / f"{key}.csv"
            df = pd.read_csv(raw_path, nrows=5)
            field_names = {f["name"] for f in m["fields"]}
            labels_by_field = {f["name"]: f["label"] for f in m["fields"]}

            for _, row in df.iterrows():
                values = {}
                for col in field_names:
                    v = row[col]
                    if pd.isna(v):
                        continue
                    if isinstance(v, str):
                        v = v.strip().replace("\t", "").lower()
                        if v in ("?", ""):
                            continue
                        if key == "liver" and col == "Gender":
                            v = v.capitalize()
                    # Pima has 0 for unmeasured glucose/bp/skin/insulin/bmi
                    if key == "diabetes_lab" and col in ("glucose", "blood_pressure", "skin_thickness", "insulin", "bmi") and v == 0:
                        continue
                    if hasattr(v, "item"):
                        v = v.item()
                    values[col] = float(v) if isinstance(v, (int, float)) else v

                w_resp = self.client.post("/api/whatif", json={"model_key": key, "values": values})
                self.assertEqual(w_resp.status_code, 200, f"{key} failed: {w_resp.text}")
                body = w_resp.json()
                self.assertGreaterEqual(body["risk_prob"], 0.0)
                self.assertLessEqual(body["risk_prob"], 1.0)
                self.assertIn(body["risk_level"], ("low", "medium", "high"))
                self.assertIn(body["reliability"], ("low", "medium", "high"))
                self.assertEqual(body["disclaimer"], SCREENING_DISCLAIMER)
                self.assertFalse(body["saved"])
                self.assertTrue(len(body["top_factors"]) >= 1)
                for factor in body["top_factors"]:
                    self.assertEqual(factor["label"], labels_by_field[factor["field"]])

    def test_02_out_of_range_rejected(self) -> None:
        resp = self.client.post(
            "/api/whatif",
            json={"model_key": "diabetes_lab", "values": {"glucose": 5000, "bmi": 24, "age": 40}},
        )
        self.assertEqual(resp.status_code, 422)
        self.assertIn("allowed maximum", resp.json()["detail"])

    def test_03_extraction_hit_rate_across_ten_synthetic_reports(self) -> None:
        """Test 10 synthetic reports (6 text PDFs + 4 OCR images including unit conversions)."""
        synthetic_cases = [
            # 1. Diabetes text PDF (mg/dL)
            ("diabetes_lab", "pdf", [
                "Sparkers Diagnostics Lab Report",
                "Report Date: 2026-09-14",
                "Patient Age: 46 years",
                "2-Hour OGTT Glucose    158 mg/dL    (70 - 139)",
                "Diastolic Blood Pressure   84 mmHg   (60 - 80)",
                "Body Mass Index (BMI)    29.4 kg/m2",
                "Serum Insulin   110 uIU/mL",
            ], {"glucose": 158.0, "blood_pressure": 84.0, "bmi": 29.4, "age": 46.0}),
            # 2. Diabetes text PDF (mmol/L unit conversion!)
            ("diabetes_lab", "pdf", [
                "City Pathology Lab - 12/08/2026",
                "Fasting Blood Sugar   7.5 mmol/L",
                "Diastolic BP   78 mm Hg",
                "BMI   26.1 kg/m2",
                "Age   52 years",
            ], {"glucose": 135.0, "blood_pressure": 78.0, "bmi": 26.1, "age": 52.0}),
            # 3. Kidney text PDF (creatinine in umol/L + hemoglobin in g/L!)
            ("kidney", "pdf", [
                "Renal Profile Report",
                "Serum Creatinine   176.8 umol/L",
                "Blood Urea   52 mg/dL",
                "Hemoglobin   108 g/L",
                "Serum Sodium   138 mEq/L",
                "Serum Potassium   4.9 mEq/L",
                "Random Blood Glucose   145 mg/dL",
            ], {"sc": 2.0, "bu": 52.0, "hemo": 10.8, "sod": 138.0, "pot": 4.9, "bgr": 145.0}),
            # 4. Kidney text PDF (conventional mg/dL)
            ("kidney", "pdf", [
                "Kidney Panel",
                "Age   61 years",
                "Specific Gravity   1.015",
                "Urine Albumin   2",
                "S. Creatinine   1.9 mg/dL",
                "Blood Urea   48 mg/dL",
                "Hemoglobin   11.2 g/dL",
                "Packed Cell Volume   34 %",
            ], {"age": 61.0, "sg": 1.015, "al": 2.0, "sc": 1.9, "bu": 48.0, "hemo": 11.2, "pcv": 34.0}),
            # 5. Liver text PDF (bilirubin in umol/L)
            ("liver", "pdf", [
                "Liver Function Test (LFT)",
                "Total Bilirubin   34.2 umol/L",
                "Direct Bilirubin   17.1 umol/L",
                "Alkaline Phosphatase   165 U/L",
                "SGPT (ALT)   72 U/L",
                "SGOT (AST)   64 U/L",
                "Total Protein   6.8 g/dL",
                "Serum Albumin   3.6 g/dL",
            ], {"TB": 2.0, "DB": 1.0, "Alkphos": 165.0, "Sgpt": 72.0, "Sgot": 64.0, "TP": 6.8, "ALB": 3.6}),
            # 6. Heart text PDF (cholesterol in mmol/L)
            ("heart", "pdf", [
                "Cardiac Risk Check",
                "Patient Age   58 years",
                "Resting Systolic BP   142 mmHg",
                "Total Cholesterol   6.2 mmol/L",
                "Maximum Heart Rate   136 bpm",
                "ST Depression   1.4",
            ], {"age": 58.0, "trestbps": 142.0, "chol": 239.8, "thalach": 136.0, "oldpeak": 1.4}),
            # 7. Diabetes PNG image OCR
            ("diabetes_lab", "png", [
                "Fasting Glucose   142 mg/dL",
                "Diastolic Blood Pressure   82 mmHg",
                "BMI   28.5 kg/m2",
                "Patient Age   44 years",
            ], {"glucose": 142.0, "blood_pressure": 82.0, "bmi": 28.5, "age": 44.0}),
            # 8. Kidney JPEG image OCR
            ("kidney", "jpeg", [
                "Serum Creatinine   1.4 mg/dL",
                "Blood Urea   44 mg/dL",
                "Hemoglobin   12.6 g/dL",
                "Serum Sodium   140 mEq/L",
            ], {"sc": 1.4, "bu": 44.0, "hemo": 12.6, "sod": 140.0}),
            # 9. Liver WebP image OCR
            ("liver", "webp", [
                "Total Bilirubin   1.5 mg/dL",
                "SGPT   58 U/L",
                "SGOT   51 U/L",
                "Serum Albumin   3.9 g/dL",
                "Total Protein   7.1 g/dL",
            ], {"TB": 1.5, "Sgpt": 58.0, "Sgot": 51.0, "ALB": 3.9, "TP": 7.1}),
            # 10. Heart PNG image OCR
            ("heart", "png", [
                "Patient Age   54 years",
                "Systolic Blood Pressure   138 mmHg",
                "Total Cholesterol   224 mg/dL",
                "Max Heart Rate   148 bpm",
            ], {"age": 54.0, "trestbps": 138.0, "chol": 224.0, "thalach": 148.0}),
        ]

        total_expected = 0
        total_matched = 0
        for model_key, kind, lines, expected in synthetic_cases:
            if kind == "pdf":
                payload = make_text_pdf(lines)
                fname, ctype = "report.pdf", "application/pdf"
            else:
                payload = make_report_image(lines, fmt=kind.upper())
                fname, ctype = f"report.{kind}", f"image/{kind}"

            resp = self.client.post(
                "/api/extract",
                data={"model_key": model_key},
                files={"file": (fname, payload, ctype)},
            )
            self.assertEqual(resp.status_code, 200, f"{model_key}/{kind} failed: {resp.text}")
            extracted_map = {item["field"]: item["value"] for item in resp.json()["extracted"]}
            for field, exp_val in expected.items():
                total_expected += 1
                got = extracted_map.get(field)
                if got is not None and abs(float(got) - float(exp_val)) <= 0.5:
                    total_matched += 1

        hit_rate = total_matched / total_expected
        print(f"\n[OCR/PDF TEST] Synthetic 10-report extraction hit-rate: {total_matched}/{total_expected} ({hit_rate*100:.1f}%)")
        self.assertGreaterEqual(hit_rate, 0.90)

    def test_04_reject_oversized_and_invalid_magic_bytes(self) -> None:
        # > 2 MB rejected
        too_big = b"%PDF-" + b"0" * (2 * 1024 * 1024 + 50)
        r_big = self.client.post(
            "/api/extract",
            data={"model_key": "diabetes_lab"},
            files={"file": ("big.pdf", too_big, "application/pdf")},
        )
        self.assertEqual(r_big.status_code, 413)

        # Fake .pdf containing plain text/EXE magic bytes rejected
        fake_pdf = b"MZ\x90\x00not actually a pdf at all"
        r_bad = self.client.post(
            "/api/extract",
            data={"model_key": "diabetes_lab"},
            files={"file": ("evil.pdf", fake_pdf, "application/pdf")},
        )
        self.assertEqual(r_bad.status_code, 415)

    def test_05_user_isolation_retention_and_account_erasure(self) -> None:
        fake_db = FakeSupabaseClient()
        settings = get_settings()
        with (
            patch.object(settings, "supabase_jwt_secret", self.jwt_secret),
            patch("app.routers.predict.get_supabase_client", return_value=fake_db),
            patch("app.routers.assessments.get_supabase_client", return_value=fake_db),
            patch("app.routers.account.get_supabase_client", return_value=fake_db),
            patch("app.services.retention.get_supabase_client", return_value=fake_db),
        ):
            # User A creates an assessment and attaches a kept PNG file
            r_pred = self.client.post(
                "/api/predict",
                headers=self._auth_header("user-a"),
                json={"model_key": "diabetes_lab", "values": {"glucose": 120, "bmi": 25, "age": 35}},
            )
            self.assertEqual(r_pred.status_code, 200)
            pred_data = r_pred.json()
            self.assertTrue(pred_data["saved"])
            aid = pred_data["assessment_id"]

            png_bytes = make_report_image(["Glucose 120 mg/dL"])
            r_file = self.client.post(
                f"/api/assessments/{aid}/file",
                headers=self._auth_header("user-a"),
                files={"file": ("rep.png", png_bytes, "image/png")},
            )
            self.assertEqual(r_file.status_code, 200)
            self.assertEqual(len(fake_db.bucket_files), 1)

            # User B cannot read or delete User A's assessment
            r_b_get = self.client.get(
                f"/api/assessments/{aid}", headers=self._auth_header("user-b")
            )
            self.assertEqual(r_b_get.status_code, 404)

            r_b_del = self.client.delete(
                f"/api/assessments/{aid}", headers=self._auth_header("user-b")
            )
            self.assertEqual(r_b_del.status_code, 404)

            # Simulate file expiration and verify retention cleanup deletes file and clears path
            fake_db.tables["assessments"][0]["file_expires_at"] = (
                datetime.now(timezone.utc) - timedelta(days=1)
            ).isoformat()
            cleaned = cleanup_expired_files()
            self.assertEqual(cleaned, 1)
            self.assertEqual(len(fake_db.bucket_files), 0)
            self.assertIsNone(fake_db.tables["assessments"][0]["file_path"])

            # Attach again, then test full account deletion (/api/me) removes storage + auth user + rows
            self.client.post(
                f"/api/assessments/{aid}/file",
                headers=self._auth_header("user-a"),
                files={"file": ("rep.png", png_bytes, "image/png")},
            )
            self.assertEqual(len(fake_db.bucket_files), 1)
            r_erase = self.client.delete("/api/me", headers=self._auth_header("user-a"))
            self.assertEqual(r_erase.status_code, 200)
            self.assertEqual(r_erase.json()["removed_files"], 1)
            self.assertEqual(len(fake_db.bucket_files), 0)
            self.assertEqual(fake_db.tables["assessments"], [])
            self.assertIn("user-a", fake_db.deleted_auth_users)

    def test_06_hs256_fallback_without_jwt_secret(self) -> None:
        fake_db = FakeSupabaseClient()
        user_resp = MagicMock()
        user_resp.user = MagicMock(id="user-hs256")
        fake_db.auth.get_user.return_value = user_resp
        settings = get_settings()

        with (
            patch.object(settings, "supabase_jwt_secret", ""),
            patch("app.auth.get_supabase_client", return_value=fake_db),
            patch("app.routers.account.get_supabase_client", return_value=fake_db),
        ):
            r_put = self.client.put(
                "/api/me",
                headers=self._auth_header("user-hs256"),
                json={"display_name": "Aditya", "sex": "M", "birth_year": 2004},
            )
            self.assertEqual(r_put.status_code, 200, r_put.text)
            self.assertEqual(r_put.json()["display_name"], "Aditya")
            self.assertEqual(r_put.json()["id"], "user-hs256")

    def test_07_clock_skew_leeway_allows_slightly_future_iat(self) -> None:
        fake_db = FakeSupabaseClient()
        settings = get_settings()
        now = datetime.now(timezone.utc)
        skewed_token = jwt.encode(
            {
                "sub": "user-skew",
                "iat": now + timedelta(seconds=300),
                "nbf": now + timedelta(seconds=300),
                "exp": now + timedelta(minutes=60),
            },
            self.jwt_secret,
            algorithm="HS256",
        )
        with (
            patch.object(settings, "supabase_jwt_secret", self.jwt_secret),
            patch("app.routers.account.get_supabase_client", return_value=fake_db),
        ):
            r_put = self.client.put(
                "/api/me",
                headers={"Authorization": f"Bearer {skewed_token}"},
                json={"display_name": "Skewed Clock User"},
            )
            self.assertEqual(r_put.status_code, 200, r_put.text)
            self.assertEqual(r_put.json()["id"], "user-skew")


if __name__ == "__main__":
    unittest.main(verbosity=2)
