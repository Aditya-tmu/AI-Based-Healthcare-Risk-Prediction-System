"""Offline training, calibration, evaluation, and model card export for Sparkers Health.

Usage:
    python ml/train.py --all
    python ml/train.py --key heart
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from lightgbm import LGBMClassifier
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    RepeatedStratifiedKFold,
    StratifiedKFold,
    cross_val_predict,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ML_DIR = Path(__file__).resolve().parent
ROOT_DIR = ML_DIR.parent
MANIFEST_PATH = ML_DIR / "datasets.json"
REF_RANGES_PATH = ML_DIR / "reference_ranges.json"
RAW_DIR = ML_DIR / "data" / "raw"
ARTIFACTS_DIR = ML_DIR / "artifacts"

MAX_ARTIFACT_BYTES = 3 * 1024 * 1024  # 3 MB hard cap

DATASET_METADATA: dict[str, dict[str, Any]] = {
    "diabetes_lab": {
        "title": "Diabetes (Lab Values — Pima Indians)",
        "dataset_name": "Pima Indians Diabetes Database (NIDDK / UCI)",
        "dataset_url": "https://raw.githubusercontent.com/jbrownlee/Datasets/master/pima-indians-diabetes.data.csv",
        "license": "Public / Original NIDDK data (Smith et al., 1988)",
        "citation": "Smith, J.W., Everhart, J.E., Dickson, W.C., Knowler, W.C., & Johannes, R.S. (1988). Using the ADAP learning algorithm to forecast the onset of diabetes mellitus. Proc Annu Symp Comput Appl Med Care, 261-265.",
        "known_limits": [
            "All training records are Pima Indian women aged 21 and over; accuracy may be lower for men, younger individuals, or other populations.",
            "Glucose values in the dataset are 2-hour oral glucose tolerance test (OGTT) plasma glucose, not fasting or random blood sugar.",
            "Small sample size (768 rows) with many missing insulin and skinfold measurements.",
        ],
        "population_restriction": {"sex": "F", "min_age": 21, "note": "Trained only on women aged 21 and over (2-hr OGTT glucose)."},
        "gate_min_recall": 0.80,
        "typical_auc": "0.80 - 0.86",
    },
    "diabetes_lifestyle": {
        "title": "Diabetes (Lifestyle & History — CDC BRFSS)",
        "dataset_name": "CDC Diabetes Health Indicators (UCI #891)",
        "dataset_url": "https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators",
        "license": "CC BY 4.0",
        "citation": "CDC Behavioral Risk Factor Surveillance System (BRFSS) 2015; Teboul, A. / UCI Machine Learning Repository #891.",
        "known_limits": [
            "Self-reported telephone survey responses rather than laboratory measurements.",
            "Target merges prediabetes and diabetes into one positive class.",
            "Socioeconomic columns (Income and Education) were intentionally excluded to avoid proxy bias.",
        ],
        "population_restriction": {"min_age": 18, "note": "Trained on US adult survey respondents aged 18+."},
        "gate_min_recall": 0.75,
        "typical_auc": "0.78 - 0.84",
    },
    "heart": {
        "title": "Heart Disease (Cleveland Clinical)",
        "dataset_name": "Heart Disease — Cleveland (UCI #45)",
        "dataset_url": "https://archive.ics.uci.edu/dataset/45/heart+disease",
        "license": "CC BY 4.0",
        "citation": "Janosi, A., Steinbrunn, W., Pfisterer, M., & Detrano, R. (1988). Heart Disease Data Set. UCI Machine Learning Repository #45.",
        "known_limits": [
            "Very small dataset (303 rows) from a single clinical cohort, causing wider cross-validation variance.",
            "Several inputs (ST depression, slope, fluoroscopy vessels, thalassemia scan) come from stress ECG or imaging, not routine blood panels.",
        ],
        "population_restriction": {"min_age": 18, "note": "Trained on Cleveland Clinic diagnostic referrals."},
        "gate_min_recall": 0.80,
        "typical_auc": "0.85 - 0.93",
    },
    "kidney": {
        "title": "Chronic Kidney Disease",
        "dataset_name": "Chronic Kidney Disease (UCI #336)",
        "dataset_url": "https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease",
        "license": "CC BY 4.0",
        "citation": "Soundarapandian, P., & Rubini, L.J. (2015). Chronic Kidney Disease Data Set. UCI Machine Learning Repository #336.",
        "known_limits": [
            "Small dataset (400 rows) with sharp separation between CKD and control cases; near-perfect metrics on this benchmark should be treated cautiously in real-world screening.",
            "Contains missing values in several laboratory and microscopy fields.",
        ],
        "population_restriction": {"note": "Hospital cohort from Apollo Hospitals, Tamil Nadu, India."},
        "gate_min_recall": 0.95,
        "typical_auc": "0.97+",
    },
    "liver": {
        "title": "Liver Disease (ILPD)",
        "dataset_name": "Indian Liver Patient Dataset (UCI #225)",
        "dataset_url": "https://archive.ics.uci.edu/dataset/225/ilpd+indian+liver+patient+dataset",
        "license": "CC BY 4.0",
        "citation": "Ramana, B.V., Babu, M.S.P., & Venkateswarlu, N.B. (2012). ILPD (Indian Liver Patient Dataset). UCI Machine Learning Repository #225.",
        "known_limits": [
            "Collected from northeast Andhra Pradesh, India; baseline enzyme distributions may differ elsewhere.",
            "Published evaluations note lower specificity/AUC and differing performance for female patients; check subgroup metrics.",
            "Modest ROC-AUC (typically 0.70 - 0.80); use only as a supporting screening cue.",
        ],
        "population_restriction": {"note": "Regional Indian patient cohort (583 rows); female subgroup performance should be reviewed carefully."},
        "gate_min_recall": 0.70,
        "typical_auc": "0.70 - 0.80",
    },
    "cancer_breast": {
        "title": "Breast Tumour Classification (FNA Cytology)",
        "dataset_name": "Breast Cancer Wisconsin Diagnostic (UCI #17)",
        "dataset_url": "https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic",
        "license": "CC BY 4.0",
        "citation": "Street, W.N., Wolberg, W.H., & Mangasarian, O.L. (1995). Nuclear feature extraction for breast tumor diagnosis. UCI Machine Learning Repository #17.",
        "known_limits": [
            "Requires fine-needle aspirate (FNA) cell-nucleus measurements from a digital pathology report — NOT routine blood test values.",
            "Does not screen for cancer in general; always requires confirmation by a qualified pathologist.",
        ],
        "population_restriction": {"sex": "F", "note": "Applies strictly to FNA cytology measurements of breast mass samples."},
        "gate_min_recall": 0.95,
        "typical_auc": "0.97 - 0.995",
    },
}

KIDNEY_NUMERIC_COLS = [
    "age", "bp", "sg", "al", "su", "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wbcc", "rbcc"
]
KIDNEY_CATEGORICAL_COLS = [
    "rbc", "pc", "pcc", "ba", "htn", "dm", "cad", "appet", "pe", "ane"
]


def clean_dataset(entry: dict[str, Any], df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, list[str], list[str]]:
    """Apply Section 4.3 dataset-specific cleaning rules and return X, y, numeric_cols, cat_cols."""
    key = entry["key"]
    df = df.copy()

    if key == "diabetes_lab":
        for col in entry.get("zero_is_missing", []):
            df[col] = pd.to_numeric(df[col], errors="coerce").replace(0, np.nan)
        y = df[entry["target"]].astype(int)
        X = df.drop(columns=[entry["target"]])
        return X, y, list(X.columns), []

    if key == "diabetes_lifestyle":
        drop_cols = [c for c in entry.get("drop", []) if c in df.columns]
        df = df.drop(columns=drop_cols)
        y = df[entry["target"]].astype(int)
        X = df.drop(columns=[entry["target"]])
        for col in X.columns:
            X[col] = pd.to_numeric(X[col], errors="coerce")
        return X, y, list(X.columns), []

    if key == "heart":
        y = (pd.to_numeric(df[entry["target"]], errors="coerce") > 0).astype(int)
        X = df.drop(columns=[entry["target"]])
        for col in X.columns:
            X[col] = pd.to_numeric(X[col], errors="coerce")
        return X, y, list(X.columns), []

    if key == "kidney":
        for col in df.columns:
            if df[col].dtype == object or str(df[col].dtype) == "str":
                cleaned = (
                    df[col]
                    .astype(str)
                    .str.strip()
                    .str.replace("\t", "", regex=False)
                    .str.lower()
                )
                cleaned = cleaned.replace({"?": np.nan, "": np.nan, "nan": np.nan, "none": np.nan})
                df[col] = cleaned

        y = (df[entry["target"]].astype(str).str.strip().str.lower() == "ckd").astype(int)
        X = df.drop(columns=[entry["target"]])
        for col in KIDNEY_NUMERIC_COLS:
            X[col] = pd.to_numeric(X[col], errors="coerce")
        for col in KIDNEY_CATEGORICAL_COLS:
            X[col] = X[col].where(X[col].notna(), np.nan)
        return X, y, KIDNEY_NUMERIC_COLS, KIDNEY_CATEGORICAL_COLS

    if key == "liver":
        raw_target = df[entry["target"]].astype(str).str.strip()
        y = raw_target.map({"1": 1, "2": 0}).astype(int)
        X = df.drop(columns=[entry["target"]])
        for col in X.columns:
            if col != "Gender":
                X[col] = pd.to_numeric(X[col], errors="coerce")
        # Derive A/G Ratio when missing: albumin / (total protein - albumin)
        missing_ag = X["A/G Ratio"].isna()
        denom = X["TP"] - X["ALB"]
        valid_derive = missing_ag & denom.notna() & (denom > 0) & X["ALB"].notna()
        X.loc[valid_derive, "A/G Ratio"] = (X.loc[valid_derive, "ALB"] / denom.loc[valid_derive]).round(3)
        X["Gender"] = X["Gender"].astype(str).str.strip()
        num_cols = [c for c in X.columns if c != "Gender"]
        return X, y, num_cols, ["Gender"]

    if key == "cancer_breast":
        y = (df[entry["target"]].astype(str).str.strip().str.upper() == "M").astype(int)
        features = entry["use_features"]
        X = df[features].copy()
        for col in X.columns:
            X[col] = pd.to_numeric(X[col], errors="coerce")
        return X, y, list(X.columns), []

    raise ValueError(f"No cleaning rule implemented for dataset '{key}'")


def build_preprocessor(numeric_cols: list[str], categorical_cols: list[str]) -> ColumnTransformer:
    """Create a leak-free ColumnTransformer for imputation and encoding."""
    transformers: list[tuple[str, Any, list[str]]] = []
    if numeric_cols:
        num_pipe = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
            ]
        )
        transformers.append(("num", num_pipe, numeric_cols))
    if categorical_cols:
        cat_pipe = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ]
        )
        transformers.append(("cat", cat_pipe, categorical_cols))
    return ColumnTransformer(transformers=transformers, verbose_feature_names_out=False)


def build_candidate_pipelines(numeric_cols: list[str], categorical_cols: list[str]) -> dict[str, Pipeline]:
    """Return LogisticRegression and LightGBM candidate pipelines."""
    lr_pipe = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor(numeric_cols, categorical_cols)),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        ]
    )
    lgb_pipe = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor(numeric_cols, categorical_cols)),
            (
                "classifier",
                LGBMClassifier(
                    n_estimators=150,
                    num_leaves=15,
                    learning_rate=0.05,
                    min_child_samples=10,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1,
                    verbose=-1,
                ),
            ),
        ]
    )
    return {"logistic_regression": lr_pipe, "lightgbm": lgb_pipe}


def evaluate_repeated_cv(
    pipeline: Pipeline, X_train: pd.DataFrame, y_train: pd.Series
) -> dict[str, dict[str, float]]:
    """Run repeated stratified 5-fold CV (3 repeats) and return mean/std ROC-AUC and PR-AUC."""
    rskf = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=42)
    rocs: list[float] = []
    prs: list[float] = []

    for tr_idx, va_idx in rskf.split(X_train, y_train):
        est = clone(pipeline)
        est.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx])
        probs = est.predict_proba(X_train.iloc[va_idx])[:, 1]
        y_va = y_train.iloc[va_idx]
        rocs.append(float(roc_auc_score(y_va, probs)))
        prs.append(float(average_precision_score(y_va, probs)))

    return {
        "roc_auc": {"mean": float(np.mean(rocs)), "std": float(np.std(rocs))},
        "pr_auc": {"mean": float(np.mean(prs)), "std": float(np.std(prs))},
    }


def select_thresholds_oof(y_true: np.ndarray, oof_probs: np.ndarray) -> dict[str, Any]:
    """Choose low_cutoff (recall >= 0.95) and high_cutoff (precision >= 0.70 or best-F1) from OOF probs.

    Ensures clinically coherent separation (low_cutoff <= 0.35, high_cutoff >= 0.50,
    minimum Medium band width of 0.15), falling back to 0.30 / 0.60 if targets cannot be met.
    """
    grid = np.linspace(0.01, 0.99, 197)

    # Low cutoff: highest threshold (capped at 0.35 so >35% risk is never labelled 'Low')
    # that still keeps recall >= 0.95 for screening sensitivity.
    low_candidates = []
    for t in grid:
        if t > 0.35:
            break
        preds = (oof_probs >= t).astype(int)
        if recall_score(y_true, preds, zero_division=0) >= 0.95:
            low_candidates.append(float(t))
    low_cutoff = max(low_candidates) if low_candidates else None

    # High cutoff: lowest threshold >= max(0.50, low + 0.15) where precision >= 0.70
    min_high = max(0.50, (low_cutoff + 0.15) if low_cutoff is not None else 0.50)
    high_cutoff = None
    best_f1 = -1.0
    best_f1_t = None

    for t in grid:
        if t < min_high:
            continue
        preds = (oof_probs >= t).astype(int)
        n_pos = int(preds.sum())
        if n_pos < 5:
            continue
        prec = precision_score(y_true, preds, zero_division=0)
        rec = recall_score(y_true, preds, zero_division=0)
        if prec >= 0.70 and high_cutoff is None:
            high_cutoff = float(t)
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        if f1 > best_f1:
            best_f1 = f1
            best_f1_t = float(t)

    high_strategy = "precision_0.70"
    if high_cutoff is None and best_f1_t is not None:
        high_cutoff = best_f1_t
        high_strategy = "best_f1_fallback"

    fallback = False
    if low_cutoff is None or high_cutoff is None or (high_cutoff - low_cutoff) < 0.15:
        low_cutoff = 0.30
        high_cutoff = 0.60
        fallback = True
        high_strategy = "default_0.30_0.60_fallback"

    return {
        "low_cutoff": round(float(low_cutoff), 4),
        "high_cutoff": round(float(high_cutoff), 4),
        "threshold_fallback": fallback,
        "high_strategy": high_strategy,
    }


def compute_calibration_table(y_true: np.ndarray, probs: np.ndarray, n_bins: int = 5) -> list[dict[str, Any]]:
    """Compute quantile/uniform calibration summary bins."""
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    rows: list[dict[str, Any]] = []
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        if i == n_bins - 1:
            mask = (probs >= lo) & (probs <= hi)
        else:
            mask = (probs >= lo) & (probs < hi)
        count = int(mask.sum())
        rows.append(
            {
                "bin": f"{lo:.1f}-{hi:.1f}",
                "count": count,
                "mean_predicted": round(float(probs[mask].mean()), 4) if count else None,
                "fraction_positive": round(float(y_true[mask].mean()), 4) if count else None,
            }
        )
    return rows


def compute_metrics_block(y_true: np.ndarray, probs: np.ndarray, cutoff: float) -> dict[str, Any]:
    """Compute classification and probability metrics for a vector of predictions."""
    n = len(y_true)
    n_pos = int(y_true.sum())
    if n < 5 or n_pos == 0 or n_pos == n:
        return {"n": n, "positives": n_pos, "note": "insufficient class diversity"}
    preds = (probs >= cutoff).astype(int)
    return {
        "n": n,
        "positives": n_pos,
        "roc_auc": round(float(roc_auc_score(y_true, probs)), 4),
        "pr_auc": round(float(average_precision_score(y_true, probs)), 4),
        "recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
        "precision": round(float(precision_score(y_true, preds, zero_division=0)), 4),
        "brier": round(float(brier_score_loss(y_true, probs)), 4),
    }


def compute_subgroup_metrics(
    key: str, X_test: pd.DataFrame, y_test: np.ndarray, probs: np.ndarray, cutoff: float
) -> dict[str, Any]:
    """Compute held-out test metrics by sex and age band where columns allow."""
    subgroups: dict[str, Any] = {}

    # Sex subgroups
    if key == "diabetes_lifestyle" and "Sex" in X_test.columns:
        subgroups["sex"] = {
            "female": compute_metrics_block(y_test[X_test["Sex"] == 0], probs[X_test["Sex"] == 0], cutoff),
            "male": compute_metrics_block(y_test[X_test["Sex"] == 1], probs[X_test["Sex"] == 1], cutoff),
        }
    elif key == "heart" and "sex" in X_test.columns:
        subgroups["sex"] = {
            "female": compute_metrics_block(y_test[X_test["sex"] == 0], probs[X_test["sex"] == 0], cutoff),
            "male": compute_metrics_block(y_test[X_test["sex"] == 1], probs[X_test["sex"] == 1], cutoff),
        }
    elif key == "liver" and "Gender" in X_test.columns:
        g = X_test["Gender"].astype(str).str.lower()
        subgroups["sex"] = {
            "female": compute_metrics_block(y_test[g == "female"], probs[g == "female"], cutoff),
            "male": compute_metrics_block(y_test[g == "male"], probs[g == "male"], cutoff),
        }
    elif key == "diabetes_lab":
        subgroups["sex"] = {"note": "Dataset contains female subjects only."}

    # Age band subgroups
    if key == "diabetes_lifestyle" and "Age" in X_test.columns:
        age = X_test["Age"]
        subgroups["age_band"] = {
            "18-39": compute_metrics_block(y_test[age <= 4], probs[age <= 4], cutoff),
            "40-59": compute_metrics_block(y_test[(age >= 5) & (age <= 8)], probs[(age >= 5) & (age <= 8)], cutoff),
            "60+": compute_metrics_block(y_test[age >= 9], probs[age >= 9], cutoff),
        }
    else:
        age_col = "age" if "age" in X_test.columns else ("Age" if "Age" in X_test.columns else None)
        if age_col:
            age = pd.to_numeric(X_test[age_col], errors="coerce")
            subgroups["age_band"] = {
                "<40": compute_metrics_block(y_test[age < 40], probs[age < 40], cutoff),
                "40-59": compute_metrics_block(y_test[(age >= 40) & (age < 60)], probs[(age >= 40) & (age < 60)], cutoff),
                "60+": compute_metrics_block(y_test[age >= 60], probs[age >= 60], cutoff),
            }

    return subgroups


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def maybe_upsert_registry(card: dict[str, Any], skip_registry: bool) -> bool:
    """Upsert model metadata into Supabase model_registry if configured."""
    if skip_registry:
        return False
    load_dotenv(ROOT_DIR / "backend" / ".env")
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key or url.startswith("<") or key.startswith("<"):
        print("  [INFO] Supabase credentials not set; skipping model_registry upsert.")
        return False

    from supabase import create_client

    client = create_client(url, key)
    row = {
        "model_key": card["model_key"],
        "version": card["version"],
        "disease": card["disease"],
        "dataset_name": card["dataset_name"],
        "dataset_url": card["dataset_url"],
        "n_rows": card["n_rows"],
        "metrics": {
            "cv": card["cv_metrics"],
            "test": card["test_metrics"],
            "subgroups": card["subgroup_metrics"],
            "model_type": card["model_type"],
            "title": card["title"],
            "license": card["license"],
            "citation": card["citation"],
            "known_limits": card["known_limits"],
            "gate_passed": card["gate_passed"],
        },
        "thresholds": card["thresholds"],
        "is_active": True,
        "trained_at": card["trained_at"],
    }
    client.table("model_registry").upsert(row, on_conflict="model_key,version").execute()
    print(f"  [DB] Upserted {card['model_key']} {card['version']} into model_registry")
    return True


def train_module(entry: dict[str, Any], ref_ranges: dict[str, Any], skip_registry: bool) -> dict[str, Any]:
    """Train, calibrate, evaluate, export, and smoke-test one module."""
    key = entry["key"]
    raw_path = RAW_DIR / f"{key}.csv"
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing raw data file {raw_path}. Run ml/fetch_data.py first.")

    print(f"\n==================== Training: {key} ====================")
    df_raw = pd.read_csv(raw_path)
    X, y, numeric_cols, categorical_cols = clean_dataset(entry, df_raw)
    pos_rate = float(y.mean())
    select_metric = "pr_auc" if pos_rate < 0.35 else "roc_auc"
    cal_method = "sigmoid" if len(X) < 1000 else "isotonic"
    print(f"  Rows: {len(X)} | Features: {len(X.columns)} | Positives: {pos_rate*100:.1f}% | Select by: {select_metric} | Calibrator: {cal_method}")

    # 1. Stratified 20% held-out test set
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )

    # 2. Repeated stratified 5-fold CV (3 repeats) on training portion
    candidates = build_candidate_pipelines(numeric_cols, categorical_cols)
    cv_results: dict[str, dict[str, dict[str, float]]] = {}
    for model_name, pipe in candidates.items():
        cv_results[model_name] = evaluate_repeated_cv(pipe, X_train, y_train)
        roc_m = cv_results[model_name]["roc_auc"]
        pr_m = cv_results[model_name]["pr_auc"]
        print(
            f"  [CV] {model_name:20s} ROC-AUC={roc_m['mean']:.4f}+/-{roc_m['std']:.4f}  "
            f"PR-AUC={pr_m['mean']:.4f}+/-{pr_m['std']:.4f}"
        )

    lr_score = cv_results["logistic_regression"][select_metric]["mean"]
    lgb_score = cv_results["lightgbm"][select_metric]["mean"]
    if lgb_score - lr_score >= 0.01:
        chosen_name = "lightgbm"
    else:
        chosen_name = "logistic_regression"
    print(f"  [SELECT] {chosen_name} (LGB - LR on {select_metric}: {lgb_score - lr_score:+.4f})")

    chosen_pipe = candidates[chosen_name]

    # 3. Out-of-fold calibrated predictions on X_train for threshold selection
    oof_cal = CalibratedClassifierCV(estimator=clone(chosen_pipe), method=cal_method, cv=5)
    oof_probs = cross_val_predict(
        oof_cal,
        X_train,
        y_train,
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42),
        method="predict_proba",
    )[:, 1]
    thresholds = select_thresholds_oof(y_train.to_numpy(), oof_probs)
    print(
        f"  [THRESHOLDS] low={thresholds['low_cutoff']}, high={thresholds['high_cutoff']} "
        f"({thresholds['high_strategy']})"
    )

    # 4. Evaluate once on held-out test set
    eval_cal = CalibratedClassifierCV(estimator=clone(chosen_pipe), method=cal_method, cv=5)
    eval_cal.fit(X_train, y_train)
    test_probs = eval_cal.predict_proba(X_test)[:, 1]
    y_test_np = y_test.to_numpy()

    test_metrics = {
        "roc_auc": round(float(roc_auc_score(y_test_np, test_probs)), 4),
        "pr_auc": round(float(average_precision_score(y_test_np, test_probs)), 4),
        "brier": round(float(brier_score_loss(y_test_np, test_probs)), 4),
        "at_low_cutoff": {
            "cutoff": thresholds["low_cutoff"],
            "recall": round(float(recall_score(y_test_np, (test_probs >= thresholds["low_cutoff"]).astype(int), zero_division=0)), 4),
            "precision": round(float(precision_score(y_test_np, (test_probs >= thresholds["low_cutoff"]).astype(int), zero_division=0)), 4),
        },
        "at_high_cutoff": {
            "cutoff": thresholds["high_cutoff"],
            "recall": round(float(recall_score(y_test_np, (test_probs >= thresholds["high_cutoff"]).astype(int), zero_division=0)), 4),
            "precision": round(float(precision_score(y_test_np, (test_probs >= thresholds["high_cutoff"]).astype(int), zero_division=0)), 4),
        },
        "calibration_table": compute_calibration_table(y_test_np, test_probs, n_bins=5),
    }
    subgroup_metrics = compute_subgroup_metrics(
        key, X_test, y_test_np, test_probs, thresholds["low_cutoff"]
    )
    print(
        f"  [TEST] ROC-AUC={test_metrics['roc_auc']:.4f}  PR-AUC={test_metrics['pr_auc']:.4f}  "
        f"Brier={test_metrics['brier']:.4f}  Recall@low={test_metrics['at_low_cutoff']['recall']:.4f}  "
        f"Recall@high={test_metrics['at_high_cutoff']['recall']:.4f}"
    )

    meta = DATASET_METADATA[key]
    gate_min_recall = meta["gate_min_recall"]
    # Evaluate screening recall at low_cutoff (and report high_cutoff too)
    screening_recall = test_metrics["at_low_cutoff"]["recall"]
    gate_passed = screening_recall >= gate_min_recall
    if not gate_passed:
        print(
            f"  [WARN] Module '{key}' missed screening recall gate ({screening_recall:.3f} < {gate_min_recall:.2f}). "
            f"Flagging as lower reliability in model card."
        )

    # 5. Refit on ALL rows for final export
    final_base_pipe = clone(chosen_pipe)
    final_base_pipe.fit(X, y)

    final_calibrated = CalibratedClassifierCV(estimator=clone(chosen_pipe), method=cal_method, cv=5)
    final_calibrated.fit(X, y)

    preprocessor: ColumnTransformer = final_base_pipe.named_steps["preprocessor"]
    transformed_names = [str(n) for n in preprocessor.get_feature_names_out()]

    medians: dict[str, Any] = {}
    training_ranges: dict[str, dict[str, float]] = {}
    for col in numeric_cols:
        series = pd.to_numeric(X[col], errors="coerce").dropna()
        medians[col] = round(float(series.median()), 4) if len(series) else 0.0
        training_ranges[col] = {
            "min": round(float(series.min()), 4) if len(series) else 0.0,
            "max": round(float(series.max()), 4) if len(series) else 0.0,
        }
    for col in categorical_cols:
        mode_vals = X[col].dropna().mode()
        medians[col] = str(mode_vals.iloc[0]) if len(mode_vals) else ""

    version = "v1"
    out_dir = ARTIFACTS_DIR / key / version
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "model.joblib"

    bundle = {
        "model_key": key,
        "version": version,
        "disease": entry["disease"],
        "model_type": chosen_name,
        "calibrated_model": final_calibrated,
        "base_pipeline": final_base_pipe,
        "feature_names": list(X.columns),
        "numeric_features": numeric_cols,
        "categorical_features": categorical_cols,
        "transformed_feature_names": transformed_names,
        "medians": medians,
        "training_ranges": training_ranges,
        "thresholds": thresholds,
    }
    joblib.dump(bundle, model_path, compress=3)

    size_bytes = model_path.stat().st_size
    if size_bytes > MAX_ARTIFACT_BYTES:
        raise RuntimeError(
            f"Artifact {model_path} exceeds 3 MB limit ({size_bytes / (1024*1024):.2f} MB)"
        )

    # 6. Smoke tests: load, predict on 5 sample rows, check determinism
    reloaded = joblib.load(model_path)
    sample_X = X.iloc[:5].copy()
    p1 = reloaded["calibrated_model"].predict_proba(sample_X)[:, 1]
    p2 = reloaded["calibrated_model"].predict_proba(sample_X)[:, 1]
    assert np.allclose(p1, p2), f"Non-deterministic predictions for {key}"
    assert np.all((p1 >= 0.0) & (p1 <= 1.0)), f"Out-of-bounds probabilities for {key}"

    # Build ordered feature specs from reference_ranges.json
    module_ranges = ref_ranges.get(key, {})
    fields_spec: list[dict[str, Any]] = []
    for col in X.columns:
        spec = dict(module_ranges.get(col, {}))
        spec["name"] = col
        spec["is_numeric"] = col in numeric_cols
        spec["training_median"] = medians.get(col)
        if col in training_ranges:
            spec["training_min"] = training_ranges[col]["min"]
            spec["training_max"] = training_ranges[col]["max"]
        fields_spec.append(spec)

    trained_at = datetime.now(timezone.utc).isoformat()
    card = {
        "model_key": key,
        "version": version,
        "disease": entry["disease"],
        "title": meta["title"],
        "model_type": chosen_name,
        "calibration_method": cal_method,
        "selection_metric": select_metric,
        "dataset_name": meta["dataset_name"],
        "dataset_url": meta["dataset_url"],
        "license": meta["license"],
        "citation": meta["citation"],
        "n_rows": int(len(X)),
        "positive_rate": round(pos_rate, 4),
        "fields": fields_spec,
        "thresholds": thresholds,
        "cv_metrics": cv_results[chosen_name],
        "cv_all_candidates": cv_results,
        "test_metrics": test_metrics,
        "subgroup_metrics": subgroup_metrics,
        "population_restriction": meta["population_restriction"],
        "known_limits": meta["known_limits"],
        "gate_min_recall": gate_min_recall,
        "gate_passed": gate_passed,
        "typical_auc_range": meta["typical_auc"],
        "artifact_size_kb": round(size_bytes / 1024, 2),
        "model_sha256": sha256_file(model_path),
        "trained_at": trained_at,
    }

    card_path = out_dir / "model_card.json"
    card_path.write_text(json.dumps(card, indent=2), encoding="utf-8")
    print(f"  [EXPORT] {model_path.name} ({card['artifact_size_kb']} KB) + model_card.json")

    maybe_upsert_registry(card, skip_registry=skip_registry)
    return card


def main() -> int:
    parser = argparse.ArgumentParser(description="Train Sparkers Health ML modules.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Train all non-optional modules.")
    group.add_argument("--key", type=str, help="Train a single module key.")
    parser.add_argument(
        "--skip-registry",
        action="store_true",
        help="Do not attempt to upsert into Supabase model_registry.",
    )
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    ref_ranges = json.loads(REF_RANGES_PATH.read_text(encoding="utf-8"))

    cards: list[dict[str, Any]] = []
    for entry in manifest["datasets"]:
        key = entry["key"]
        if args.key and key != args.key:
            continue
        if args.all and entry.get("optional"):
            continue
        cards.append(train_module(entry, ref_ranges, skip_registry=args.skip_registry))

    if not cards:
        print(f"No matching module found for key={args.key!r}")
        return 1

    print("\n==================== Training Summary ====================")
    summary = []
    for c in cards:
        tm = c["test_metrics"]
        summary.append(
            {
                "key": c["model_key"],
                "model": c["model_type"],
                "rows": c["n_rows"],
                "test_roc_auc": tm["roc_auc"],
                "test_pr_auc": tm["pr_auc"],
                "recall@low": tm["at_low_cutoff"]["recall"],
                "recall@high": tm["at_high_cutoff"]["recall"],
                "size_kb": c["artifact_size_kb"],
                "gate": "PASS" if c["gate_passed"] else "LOW-REL",
            }
        )
    print(pd.DataFrame(summary).to_string(index=False))

    warnings = [c["model_key"] for c in cards if not c["gate_passed"]]
    if warnings:
        print(f"\n[WARNINGS] Modules below screening recall gate: {', '.join(warnings)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
