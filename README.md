# Sparkers Health — AI-Based Healthcare Risk Prediction System

**Sparkers Health** is a local-first screening-support web application that estimates risk across five conditions — **diabetes** (lab & lifestyle modules), **heart disease**, **chronic kidney disease**, **liver disease**, and **breast tumour classification (FNA cytology)** — from uploaded lab reports (PDF/image) or manual biomarker entry.

> **Important Medical Notice:** Sparkers Health is a **screening-support aid**, **never a diagnosis**. Always consult a qualified clinician or physician regarding any medical test result, symptom, or health decision.

---

## Product Demo Video

Click the preview below to watch the **40-second product walkthrough** (with voiceover, real app screens, What-If simulation, Hindi toggle, and architecture overview):

[![Watch Sparkers Health 40s Product Walkthrough](presentation/assets/video_poster.jpg)](promo-video/out/sparkers-health-1080p.mp4)

- **Watch / Download 1080p Landscape (1920×1080, 40s, H.264/AAC):** [`promo-video/out/sparkers-health-1080p.mp4`](promo-video/out/sparkers-health-1080p.mp4)
- **Watch / Download Vertical (1080×1920, 40s, H.264/AAC):** [`promo-video/out/sparkers-health-vertical.mp4`](promo-video/out/sparkers-health-vertical.mp4)
- **Video Source & Storyboard (Remotion):** [`promo-video/STORYBOARD.md`](promo-video/STORYBOARD.md) · [`promo-video/`](promo-video/)

---

## Key Features

- **Five Conditions, Six Calibrated Local Models:** Runs calibrated `scikit-learn` / `LightGBM` pipelines locally inside FastAPI (`ml/artifacts/*/v1/`), with zero external ML or LLM API calls.
- **PDF & Image Lab Report Extraction:** Extracts biomarkers in-memory using `pdfplumber` (text PDFs) and Tesseract OCR (`pytesseract` + Pillow) with synonym matching and unit normalization.
- **Side-by-Side Value Confirmation:** Displays extracted values alongside matched report lines before running inference so users can review or edit every number.
- **Explainable Screening & Live What-If Sliders:** Shows calibrated risk level (`low` / `medium` / `high`), abnormal reference-range flags, reliability notices, top contributing factors, and interactive What-If biomarker sliders.
- **Bilingual UI & Printable Reports:** Instant `EN | हिं` (English / Hindi) switching, Light/Dark/System theme support, and print-ready clinician summary layout.
- **Privacy-First & User-Controlled Storage:** Uploaded files are processed in memory by default; optional saved reports are stored in a private Supabase `reports` bucket (2 MB cap, 30-day automatic expiry via `APScheduler`) with full JSON export (`GET /api/me/export`) and instant account/data erasure (`DELETE /api/me`).

---

## App Walkthrough Screenshots

| Landing & Screening Flow | Confirm Extracted Values |
| :---: | :---: |
| ![Landing Page](promo-video/public/screenshots/landing-hero.png) | ![Confirm Values](promo-video/public/screenshots/confirm-values.png) |
| **Explained Risk Result** | **Interactive What-If Sliders** |
| ![Result View](promo-video/public/screenshots/result-top.png) | ![What-If Sliders](promo-video/public/screenshots/result-whatif.png) |
| **Model Facts & Transparency** | **Bilingual Hindi Support (`EN \| हिं`)** |
| ![Model Facts](promo-video/public/screenshots/model-facts.png) | ![Hindi Support](promo-video/public/screenshots/hindi-facts.png) |

---

## Model Performance & Responsible AI

All six models are trained with a stratified 20% held-out test split (`random_state=42`), leak-free cross-validation pipelines, probability calibration (`sigmoid` for `< 1,000` rows, `isotonic` for `diabetes_lifestyle`), and out-of-fold screening threshold selection.

| Module | Algorithm | Rows | Artifact Size | CV ROC-AUC | Test ROC-AUC | Test PR-AUC | Recall @ Low Cutoff |
| :--- | :--- | ---: | ---: | :---: | ---: | ---: | ---: |
| `diabetes_lab` | Logistic Regression | 768 | 5.26 KB | 0.835 ± 0.035 | 0.8176 | 0.6864 | 0.9630 |
| `diabetes_lifestyle` | LightGBM | 253,680 | 633.74 KB | 0.829 ± 0.002 | 0.8257 | 0.4209 | 0.9501 |
| `heart` | Logistic Regression | 303 | 5.58 KB | 0.884 ± 0.046 | 0.9361 | 0.9089 | 1.0000 |
| `kidney` | Logistic Regression | 400 | 10.70 KB | 1.000 ± 0.000 | 0.9993 | 0.9996 | 0.9600 |
| `liver` | Logistic Regression | 583 | 5.52 KB | 0.720 ± 0.039 | 0.8288 | 0.9344 | 1.0000 |
| `cancer_breast` | Logistic Regression | 569 | 5.20 KB | 0.985 ± 0.007 | 0.9845 | 0.9767 | 0.9524 |

See [`docs/RESPONSIBLE_AI_AUDIT.md`](docs/RESPONSIBLE_AI_AUDIT.md) for subgroup findings, dataset limitations, and the full privacy/compliance audit checklist.

---

## Repository Structure

```text
AI-Based-Healthcare-Risk-Prediction-System/
├── backend/            # FastAPI API, PDF/OCR extraction, local inference, Supabase RLS & tests
├── frontend/           # React + Vite + Tailwind CSS v4 web app (EN / HI, GSAP + Framer Motion)
├── ml/                 # Dataset fetchers, reference ranges, training pipeline & v1 model artifacts
├── docs/               # Responsible AI & Compliance Audit report
├── presentation/       # 14-slide evaluation decks (.pptx & .pdf, with/without video) & build scripts
├── promo-video/        # Remotion 40s product video project, audio, screenshots & rendered MP4s
└── schema.sql          # Supabase PostgreSQL schema, RLS policies, triggers & private storage bucket
```

---

## Prerequisites

- **Python 3.11+** (tested with 3.12)
- **Node.js 20+** and **npm**
- **Tesseract OCR** (English language data; default Windows path `C:\Program Files\Tesseract-OCR\tesseract.exe`)
- **Supabase** project (Auth, PostgreSQL with Row-Level Security, and private `reports` storage bucket)

---

## Quick Start

### 1. Supabase Database & Storage Setup
1. Create a Supabase project.
2. Open **Supabase Dashboard → SQL Editor** and run [`schema.sql`](schema.sql) once. This provisions `profiles`, `assessments`, `feedback`, `model_registry`, RLS policies, the `handle_new_user()` trigger, and the private `reports` storage bucket (2 MB cap).
3. Copy your Project URL, `anon` key, and `service_role` key from **Project Settings → API**.

### 2. Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Fill in SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, and TESSERACT_CMD (and SUPABASE_JWT_SECRET if using legacy HS256)

uvicorn app.main:app --reload --port 8000
```

Verify Supabase connectivity and run backend tests:
```bash
python scripts/verify_supabase.py
python -m unittest discover -s tests -p "test_*.py" -v
```

### 3. Frontend (React + Vite)
```bash
cd frontend
cp .env.example .env
# Fill in VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY, and VITE_API_BASE=http://localhost:8000

npm install
npm run dev
```

Open `http://localhost:5173`.

### 4. (Optional) Re-train ML Models from Public Datasets
Pre-trained `v1` artifacts are already included in `ml/artifacts/`. To re-fetch raw datasets and re-train locally:
```bash
cd backend
pip install -r requirements-train.txt

cd ../ml
python fetch_data.py
python train.py --all
```

---

## API Overview

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health, loaded model count, and database reachability |
| `GET` | `/api/models` | Active model cards, form schemas, thresholds, and reference ranges |
| `POST` | `/api/extract` | In-memory PDF text / OCR extraction and unit normalization |
| `POST` | `/api/predict` | Calibrated risk prediction, reliability check, and factor explanations |
| `POST` | `/api/whatif` | Live What-If biomarker simulation without persisting a new record |
| `GET` / `DELETE` | `/api/assessments`, `/api/assessments/{id}` | Assessment history management and trend retrieval (`/api/trends`) |
| `POST` / `GET` | `/api/assessments/{id}/file`, `/file-url` | Optional 30-day private report file upload and signed URL retrieval |
| `POST` | `/api/assessments/{id}/feedback` | Clinician/user accept, modify, or reject feedback |
| `GET` / `PUT` / `DELETE` | `/api/me`, `/api/me/export`, `/api/me/storage` | Profile preferences, storage audit, JSON data export, and account erasure |

---

## Presentation & Promo Video Deliverables

- **Evaluation Decks ([`presentation/`](presentation/README.md)):**
  - [`presentation/Sparkers_Health_with_video.pptx`](presentation/Sparkers_Health_with_video.pptx) / [`.pdf`](presentation/Sparkers_Health_with_video.pdf) — 14-slide deck with the 40s product video embedded on Slide 3
  - [`presentation/Sparkers_Health_no_video.pptx`](presentation/Sparkers_Health_no_video.pptx) / [`.pdf`](presentation/Sparkers_Health_no_video.pdf) — Compact (`< 1 MB`) 14-slide deck with a 4-frame screen walkthrough
- **Promo Video ([`promo-video/`](promo-video/STORYBOARD.md)):**
  - Built with Remotion (`npm run render` / `npm run render:vertical`)

---

## Credits & Contact

Built by **Aditya Kumar** and **Akshat Saxena**  
Email: `hpaditya87857@gmail.com` · Phone: `7505762707` · 2026
