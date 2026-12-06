# Sparkers Health — Responsible AI & Compliance Audit Report

**Built by:** Aditya Kumar & Akshat Saxena  
**Contact:** `hpaditya87857@gmail.com` · `7505762707`

---

## 1. Model Metrics & Acceptance Gate Audit

All six modules were trained with a stratified 20% held-out test split (`random_state=42`), leak-free pipelines (imputation/scaling fit inside CV folds), repeated 5-fold CV (3 repeats), probability calibration (`sigmoid` for `< 1,000` rows, `isotonic` for `diabetes_lifestyle`), and out-of-fold screening threshold selection.

| Module | Algorithm | Rows | Artifact Size | CV ROC-AUC (mean ± std) | Test ROC-AUC | Test PR-AUC | Recall @ Low Cutoff | Gate |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| `diabetes_lab` | Logistic Regression | 768 | 5.26 KB | 0.835 ± 0.035 | 0.8176 | 0.6864 | 0.9630 | PASS |
| `diabetes_lifestyle` | LightGBM | 253,680 | 633.74 KB | 0.829 ± 0.002 | 0.8257 | 0.4209 | 0.9501 | PASS |
| `heart` | Logistic Regression | 303 | 5.58 KB | 0.884 ± 0.046 | 0.9361 | 0.9089 | 1.0000 | PASS |
| `kidney` | Logistic Regression | 400 | 10.70 KB | 1.000 ± 0.000 | 0.9993 | 0.9996 | 0.9600 | PASS |
| `liver` | Logistic Regression | 583 | 5.52 KB | 0.720 ± 0.039 | 0.8288 | 0.9344 | 1.0000 | PASS |
| `cancer_breast` | Logistic Regression | 569 | 5.20 KB | 0.985 ± 0.007 | 0.9845 | 0.9767 | 0.9524 | PASS |

### Subgroup Findings & Honest Limitations
- **Liver (`liver`):** Held-out test ROC-AUC is **0.6645** for female patients (`n=27`) vs **0.8714** for male patients (`n=90`). This disparity is published on the Model Facts page and documented in `model_card.json`.
- **Diabetes Lab (`diabetes_lab`):** Pima dataset consists strictly of women aged 21+ with 2-hour OGTT glucose; the backend returns a `population_warning` and lowers `reliability` to `low` whenever sex is `M` or age `< 21`.
- **Diabetes Lifestyle (`diabetes_lifestyle`):** `Income` and `Education` socioeconomic proxies were dropped before training; recall in the `18-39` age band (`0.655`, `n=7,749`, 258 positives) is lower than `60+` (`0.979`).
- **Breast Tumour (`cancer_breast`):** Trained strictly on FNA cytology measurements (`UCI #17`), never routine blood tests; clearly labelled as requiring pathologist confirmation.

---

## 2. Privacy, Low-Storage & Safety Checklist (Section 7)

| Check | Status | Notes |
| --- | --- | --- |
| Lean runtime dependencies (no PyTorch/TF/EasyOCR/PaddleOCR/SHAP) | Pass | Verified by `backend/tests/test_audit.py` |
| Every `model.joblib` under 3 MB | Pass | Largest is `633.74 KB` (`diabetes_lifestyle`) |
| No raw datasets or `.env` secrets committed | Pass | Excluded in `.gitignore`; `.env.example` templates only |
| Uploads processed in memory only by default; 2 MB + magic-byte cap | Pass | Verified in `backend/tests/test_api.py` (`413` and `415` tests) |
| 30-day expiry + APScheduler cleanup via Storage API | Pass | Implemented in `backend/app/services/retention.py` & tested |
| User isolation & account erasure (`DELETE /api/me`) | Pass | Tested with two users + mock Supabase client |
| Screening-aid disclaimer on every result & printout | Pass | Enforced in API responses, `ResultView.jsx`, `AppShell.jsx`, `LandingPage.jsx` |
| No "AI-powered" or probability-as-"confidence" copy | Pass | Verified across `translations.js` |
| No lab values or report text in server logs | Pass | Middleware logs `req_id`, method, path, status, duration only |

---

## 3. Items Requiring Manual Sign-Off Before Production/Demo

1. **Supabase Live Project Provisioning:** Run the SQL schema from Section 3.2 in your Supabase SQL Editor, populate `backend/.env` and `frontend/.env`, run `python backend/scripts/verify_supabase.py`, and re-run `python ml/train.py --all` to upsert all 6 model cards into `public.model_registry`.
2. **Clinical Reference Ranges (`TODO` items):** Review fields marked `"todo"` in `ml/reference_ranges.json` (`skin_thickness`, `insulin`, `pedigree`, `bu`, and `cancer_breast` FNA cytology ranges).
3. **Hindi Translation Review:** Have a native Hindi speaker review `frontend/src/i18n/translations.js` (`hi` object) and verify the browser print-to-PDF layout in Hindi.
