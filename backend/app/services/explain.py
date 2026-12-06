"""Per-prediction explainability without heavy runtime SHAP dependencies.

- LightGBM modules: native booster.predict(X_trans, pred_contrib=True)
- Logistic Regression modules: classifier.coef_ * scaled(X_trans)
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.services.prediction import LoadedModel


def _map_transformed_to_source(
    tname: str, feature_names: list[str], categorical_features: list[str]
) -> str:
    """Map preprocessed column names (missing indicators / one-hot) back to raw feature name."""
    if tname.startswith("missingindicator_"):
        candidate = tname[len("missingindicator_") :]
        if candidate in feature_names:
            return candidate
    if tname in feature_names:
        return tname
    # Check one-hot prefix for categoricals (sorted longest-first to avoid prefix collisions)
    for cat in sorted(categorical_features, key=len, reverse=True):
        if tname.startswith(f"{cat}_"):
            return cat
    return tname


def compute_top_factors(
    loaded: LoadedModel,
    input_df: pd.DataFrame,
    cleaned_values: dict[str, Any],
    top_k: int = 5,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (top_k_factors, all_factors) with plain-language labels and directions."""
    bundle = loaded.bundle
    card = loaded.card
    base_pipe = bundle["base_pipeline"]
    model_type = bundle["model_type"]
    feature_names: list[str] = bundle["feature_names"]
    categorical_features: list[str] = bundle.get("categorical_features", [])
    transformed_names: list[str] = bundle["transformed_feature_names"]

    preprocessor = base_pipe.named_steps["preprocessor"]
    X_trans = preprocessor.transform(input_df)

    if model_type == "lightgbm":
        clf = base_pipe.named_steps["classifier"]
        contribs_full = clf.booster_.predict(X_trans, pred_contrib=True)
        # Last column is base bias value
        raw_contribs = np.asarray(contribs_full[0, :-1], dtype=float)
    elif model_type == "logistic_regression":
        scaler = base_pipe.named_steps["scaler"]
        clf = base_pipe.named_steps["classifier"]
        X_scaled = scaler.transform(X_trans)
        raw_contribs = np.asarray(clf.coef_[0] * X_scaled[0], dtype=float)
    else:
        raw_contribs = np.zeros(len(transformed_names), dtype=float)

    # Aggregate transformed feature contributions back to raw input fields
    agg: dict[str, float] = {col: 0.0 for col in feature_names}
    for tname, val in zip(transformed_names, raw_contribs):
        src = _map_transformed_to_source(tname, feature_names, categorical_features)
        agg[src] = agg.get(src, 0.0) + float(val)

    fields_by_name = {f["name"]: f for f in card["fields"]}
    max_abs = max((abs(v) for v in agg.values()), default=0.0) or 1.0

    factors: list[dict[str, Any]] = []
    for col, contrib in agg.items():
        spec = fields_by_name.get(col, {})
        factors.append(
            {
                "field": col,
                "label": spec.get("label", col),
                "value": cleaned_values.get(col),
                "unit": spec.get("unit", ""),
                "contribution": round(contrib, 4),
                "direction": "up" if contrib >= 0 else "down",
                "relative_size": round(abs(contrib) / max_abs * 100.0, 1),
            }
        )

    factors.sort(key=lambda item: abs(item["contribution"]), reverse=True)
    return factors[:top_k], factors
