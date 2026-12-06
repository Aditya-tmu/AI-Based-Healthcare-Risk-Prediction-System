"""Router for risk prediction and what-if exploration."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends

from app.auth import get_current_user_id
from app.repositories import AssessmentRepo, ProfileRepo
from app.schemas import PredictRequest, PredictionResponse, WhatIfRequest
from app.services.explain import compute_top_factors
from app.services.prediction import (
    SCREENING_DISCLAIMER,
    get_model_registry,
    prepare_and_validate_inputs,
    run_prediction,
)
from app.services.ranges import evaluate_reference_ranges
from app.services.supabase_client import get_supabase_client

router = APIRouter(prefix="/api", tags=["prediction"])


def _compute_age_from_profile(profile: Optional[dict]) -> Optional[int]:
    if not profile or not profile.get("birth_year"):
        return None
    return datetime.now(timezone.utc).year - int(profile["birth_year"])


@router.post("/predict", response_model=PredictionResponse)
def predict(
    body: PredictRequest,
    user_id: str = Depends(get_current_user_id),
) -> PredictionResponse:
    """Validate inputs, run prediction + explanation, and save the assessment."""
    registry = get_model_registry()
    loaded = registry.get(body.model_key)

    client = get_supabase_client()
    user_sex = body.sex
    user_age = body.age
    if client is not None and (user_sex is None or user_age is None):
        try:
            profile = ProfileRepo(client).get(user_id)
            if profile:
                user_sex = user_sex or profile.get("sex")
                if user_age is None:
                    user_age = _compute_age_from_profile(profile)
        except Exception:  # noqa: BLE001
            pass

    prep = prepare_and_validate_inputs(
        loaded, body.values, user_sex=user_sex, user_age=user_age
    )
    risk_prob, risk_level = run_prediction(loaded, prep["input_df"])
    top_factors, all_factors = compute_top_factors(
        loaded, prep["input_df"], prep["cleaned_values"], top_k=5
    )
    flags = evaluate_reference_ranges(
        loaded, prep["cleaned_values"], sex=prep["effective_sex"]
    )

    saved = False
    assessment_id: Optional[str] = None
    created_at: Optional[str] = None

    if client is not None:
        try:
            record = {
                "disease": loaded.card["disease"],
                "model_key": loaded.model_key,
                "model_version": loaded.version,
                "source_type": body.source_type,
                "input_values": prep["cleaned_values"],
                "risk_prob": risk_prob,
                "risk_level": risk_level,
                "reliability": prep["reliability"],
                "top_factors": top_factors,
                "report_date": body.report_date,
            }
            created = AssessmentRepo(client).create(user_id, record)
            saved = True
            assessment_id = created.get("id")
            created_at = created.get("created_at")
        except Exception:  # noqa: BLE001
            # Still return the prediction if Supabase is temporarily unreachable
            saved = False

    return PredictionResponse(
        model_key=loaded.model_key,
        model_version=loaded.version,
        disease=loaded.card["disease"],
        risk_prob=risk_prob,
        risk_level=risk_level,
        reliability=prep["reliability"],
        reliability_reasons=prep["reliability_reasons"],
        population_warning=prep["population_warning"],
        imputed_fields=prep["imputed_fields"],
        top_factors=top_factors,
        all_factors=all_factors,
        abnormal_flags=flags,
        thresholds=loaded.card["thresholds"],
        disclaimer=SCREENING_DISCLAIMER,
        saved=saved,
        assessment_id=assessment_id,
        created_at=created_at,
    )


@router.post("/whatif", response_model=PredictionResponse)
def whatif(body: WhatIfRequest) -> PredictionResponse:
    """Run prediction and explanation with modified values; nothing is saved."""
    registry = get_model_registry()
    loaded = registry.get(body.model_key)

    prep = prepare_and_validate_inputs(
        loaded, body.values, user_sex=body.sex, user_age=body.age
    )
    risk_prob, risk_level = run_prediction(loaded, prep["input_df"])
    top_factors, all_factors = compute_top_factors(
        loaded, prep["input_df"], prep["cleaned_values"], top_k=5
    )
    flags = evaluate_reference_ranges(
        loaded, prep["cleaned_values"], sex=prep["effective_sex"]
    )

    return PredictionResponse(
        model_key=loaded.model_key,
        model_version=loaded.version,
        disease=loaded.card["disease"],
        risk_prob=risk_prob,
        risk_level=risk_level,
        reliability=prep["reliability"],
        reliability_reasons=prep["reliability_reasons"],
        population_warning=prep["population_warning"],
        imputed_fields=prep["imputed_fields"],
        top_factors=top_factors,
        all_factors=all_factors,
        abnormal_flags=flags,
        thresholds=loaded.card["thresholds"],
        disclaimer=SCREENING_DISCLAIMER,
        saved=False,
    )
