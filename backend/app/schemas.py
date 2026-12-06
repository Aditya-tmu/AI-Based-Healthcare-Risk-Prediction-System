"""Pydantic schemas for Sparkers Health API requests and responses."""

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    model_key: str = Field(..., min_length=2, max_length=32)
    values: dict[str, Any] = Field(..., description="Confirmed lab or lifestyle values.")
    source_type: Literal["manual", "pdf", "image"] = "manual"
    report_date: Optional[str] = Field(default=None, description="ISO date YYYY-MM-DD from report")
    sex: Optional[Literal["M", "F", "O"]] = None
    age: Optional[int] = Field(default=None, ge=1, le=120)


class WhatIfRequest(BaseModel):
    model_key: str = Field(..., min_length=2, max_length=32)
    values: dict[str, Any]
    sex: Optional[Literal["M", "F", "O"]] = None
    age: Optional[int] = Field(default=None, ge=1, le=120)


class FactorItem(BaseModel):
    field: str
    label: str
    value: Any
    unit: str = ""
    contribution: float
    direction: Literal["up", "down"]
    relative_size: float


class RangeFlagItem(BaseModel):
    field: str
    label: str
    value: Any
    unit: str = ""
    status: Literal["normal", "low", "high", "abnormal"]
    normal_min: Optional[float] = None
    normal_max: Optional[float] = None
    hint: str = ""


class PredictionResponse(BaseModel):
    model_key: str
    model_version: str
    disease: str
    risk_prob: float
    risk_level: Literal["low", "medium", "high"]
    reliability: Literal["low", "medium", "high"]
    reliability_reasons: list[str]
    population_warning: Optional[str] = None
    imputed_fields: list[str]
    top_factors: list[FactorItem]
    all_factors: list[FactorItem]
    abnormal_flags: list[RangeFlagItem]
    thresholds: dict[str, Any]
    disclaimer: str
    saved: bool = False
    assessment_id: Optional[str] = None
    created_at: Optional[str] = None


class FeedbackRequest(BaseModel):
    decision: Literal["accept", "modify", "reject"]
    corrected_values: Optional[dict[str, Any]] = None
    comment: Optional[str] = Field(default=None, max_length=500)


class ProfileUpdateRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, max_length=100)
    sex: Optional[Literal["M", "F", "O"]] = None
    birth_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    language: Optional[Literal["en", "hi"]] = None
    keep_files: Optional[bool] = None
