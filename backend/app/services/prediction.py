"""Model loading, input validation, imputation, prediction, and reliability scoring."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import HTTPException, status

from app.config import get_settings

SCREENING_DISCLAIMER = (
    "This is a screening estimate, not a diagnosis. Please talk to a doctor about your results."
)


@dataclass
class LoadedModel:
    model_key: str
    version: str
    bundle: dict[str, Any]
    card: dict[str, Any]


class ModelRegistryService:
    """Loads exported joblib bundles and model cards once at startup."""

    def __init__(self, model_dir: Path) -> None:
        self.model_dir = model_dir
        self.models: dict[str, LoadedModel] = {}
        self.load_all()

    def load_all(self) -> None:
        self.models.clear()
        if not self.model_dir.exists():
            return
        for key_dir in sorted(self.model_dir.iterdir()):
            if not key_dir.is_dir():
                continue
            v1_dir = key_dir / "v1"
            model_path = v1_dir / "model.joblib"
            card_path = v1_dir / "model_card.json"
            if model_path.exists() and card_path.exists():
                bundle = joblib.load(model_path)
                card = json.loads(card_path.read_text(encoding="utf-8"))
                self.models[key_dir.name] = LoadedModel(
                    model_key=key_dir.name,
                    version=card.get("version", "v1"),
                    bundle=bundle,
                    card=card,
                )

    def list_cards(self) -> list[dict[str, Any]]:
        return [m.card for m in self.models.values()]

    def get(self, model_key: str) -> LoadedModel:
        if model_key not in self.models:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Unknown model_key '{model_key}'.",
            )
        return self.models[model_key]


_registry_singleton: Optional[ModelRegistryService] = None


def get_model_registry() -> ModelRegistryService:
    global _registry_singleton
    if _registry_singleton is None:
        settings = get_settings()
        _registry_singleton = ModelRegistryService(settings.model_dir)
    return _registry_singleton


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    return False


def prepare_and_validate_inputs(
    loaded: LoadedModel,
    raw_values: dict[str, Any],
    user_sex: Optional[str] = None,
    user_age: Optional[int] = None,
) -> dict[str, Any]:
    """Validate allowed ranges, derive fields where applicable, and assess reliability."""
    card = loaded.card
    bundle = loaded.bundle
    fields_by_name = {f["name"]: f for f in card["fields"]}
    feature_names: list[str] = bundle["feature_names"]
    numeric_features = set(bundle["numeric_features"])
    training_ranges = bundle.get("training_ranges", {})

    cleaned: dict[str, Any] = {}
    imputed_fields: list[str] = []
    missing_required: list[str] = []
    out_of_training_range: list[str] = []

    working = dict(raw_values)
    # Liver convenience: derive A/G Ratio if omitted and TP & ALB provided
    if loaded.model_key == "liver" and _is_missing(working.get("A/G Ratio")):
        tp = working.get("TP")
        alb = working.get("ALB")
        if not _is_missing(tp) and not _is_missing(alb):
            try:
                tp_f, alb_f = float(tp), float(alb)
                if tp_f - alb_f > 0:
                    working["A/G Ratio"] = round(alb_f / (tp_f - alb_f), 3)
            except (TypeError, ValueError):
                pass

    for col in feature_names:
        spec = fields_by_name[col]
        val = working.get(col)
        label = spec.get("label", col)

        if _is_missing(val):
            cleaned[col] = np.nan
            imputed_fields.append(col)
            if spec.get("required", False):
                missing_required.append(label)
            continue

        if col in numeric_features:
            try:
                num = float(val)
            except (TypeError, ValueError) as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Invalid numeric value for '{label}' ({col}).",
                ) from exc

            if math.isnan(num) or math.isinf(num):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Non-finite value for '{label}' ({col}).",
                )

            a_min = spec.get("allowed_min")
            a_max = spec.get("allowed_max")
            if a_min is not None and num < a_min:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"'{label}' ({num}) is below the allowed minimum ({a_min}).",
                )
            if a_max is not None and num > a_max:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"'{label}' ({num}) exceeds the allowed maximum ({a_max}).",
                )

            if "options" in spec and spec["options"]:
                allowed_vals = {float(opt["value"]) for opt in spec["options"]}
                if num not in allowed_vals:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Invalid option '{val}' for '{label}'.",
                    )

            tr = training_ranges.get(col)
            if tr and (num < tr["min"] or num > tr["max"]):
                out_of_training_range.append(label)

            cleaned[col] = num
        else:
            sval = str(val).strip()
            if loaded.model_key == "kidney":
                sval = sval.lower()
            if "options" in spec and spec["options"]:
                allowed_strs = {str(opt["value"]).lower(): str(opt["value"]) for opt in spec["options"]}
                if sval.lower() not in allowed_strs:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Invalid option '{val}' for '{label}'.",
                    )
                sval = allowed_strs[sval.lower()]
            cleaned[col] = sval

    # Population check
    population_warning: Optional[str] = None
    effective_sex = user_sex
    if not effective_sex:
        if "sex" in cleaned and not _is_missing(cleaned["sex"]):
            effective_sex = "M" if float(cleaned["sex"]) == 1 else "F"
        elif "Sex" in cleaned and not _is_missing(cleaned["Sex"]):
            effective_sex = "M" if float(cleaned["Sex"]) == 1 else "F"
        elif "Gender" in cleaned and not _is_missing(cleaned["Gender"]):
            effective_sex = "M" if str(cleaned["Gender"]).lower() == "male" else "F"

    effective_age = user_age
    if effective_age is None:
        for age_col in ("age", "Age"):
            if age_col in cleaned and not _is_missing(cleaned[age_col]) and loaded.model_key != "diabetes_lifestyle":
                effective_age = int(round(float(cleaned[age_col])))
                break

    if loaded.model_key == "diabetes_lab":
        reasons = []
        if effective_sex == "M":
            reasons.append("male sex")
        if effective_age is not None and effective_age < 21:
            reasons.append(f"age {effective_age} (under 21)")
        if reasons:
            population_warning = (
                "This model was trained only on women aged 21 and over "
                f"({', '.join(reasons)} falls outside the training population), "
                "so treat this estimate with extra care."
            )
    elif loaded.model_key == "cancer_breast" and effective_sex == "M":
        population_warning = (
            "The Wisconsin breast-tumour dataset comes from female breast FNA samples; "
            "treat male results with extra care."
        )

    # Reliability score
    reliability_reasons: list[str] = []
    if missing_required:
        reliability_reasons.append(
            f"Required fields left blank: {', '.join(missing_required)}."
        )
    elif imputed_fields:
        reliability_reasons.append(
            f"{len(imputed_fields)} of {len(feature_names)} optional fields were left blank and filled with training medians."
        )

    if out_of_training_range:
        reliability_reasons.append(
            f"Outside training range for: {', '.join(out_of_training_range)}."
        )
    if population_warning:
        reliability_reasons.append("User characteristics fall outside the training dataset population.")
    if not card.get("gate_passed", True):
        reliability_reasons.append("Module flagged as lower screening reliability during validation.")

    if (
        len(missing_required) > 0
        or len(imputed_fields) >= 3
        or len(out_of_training_range) >= 2
        or population_warning is not None
        or not card.get("gate_passed", True)
    ):
        reliability = "low"
    elif len(imputed_fields) > 0 or len(out_of_training_range) == 1:
        reliability = "medium"
    else:
        reliability = "high"
        reliability_reasons.append("All fields supplied within the training range.")

    input_df = pd.DataFrame([cleaned], columns=feature_names)

    return {
        "input_df": input_df,
        "cleaned_values": {k: (None if _is_missing(v) else v) for k, v in cleaned.items()},
        "imputed_fields": imputed_fields,
        "reliability": reliability,
        "reliability_reasons": reliability_reasons,
        "population_warning": population_warning,
        "effective_sex": effective_sex,
    }


def run_prediction(loaded: LoadedModel, input_df: pd.DataFrame) -> tuple[float, str]:
    """Run calibrated probability prediction and map to Low / Medium / High."""
    prob = float(loaded.bundle["calibrated_model"].predict_proba(input_df)[0, 1])
    prob = max(0.0, min(1.0, prob))
    low_c = float(loaded.card["thresholds"]["low_cutoff"])
    high_c = float(loaded.card["thresholds"]["high_cutoff"])
    if prob < low_c:
        level = "low"
    elif prob >= high_c:
        level = "high"
    else:
        level = "medium"
    return round(prob, 4), level
