"""Unit normalization for extracted laboratory values."""

from __future__ import annotations

import re
from typing import Optional


def _norm_unit(raw: Optional[str]) -> str:
    if not raw:
        return ""
    u = raw.strip().lower().replace("µ", "u").replace("μ", "u")
    u = re.sub(r"\s+", "", u)
    return u


def convert_to_target_unit(
    field: str, value: float, raw_unit: Optional[str], target_unit: str
) -> tuple[float, str, bool]:
    """Convert common alternative lab units into the module's expected unit.

    Returns (converted_value, final_unit, was_converted).
    """
    u = _norm_unit(raw_unit)
    t = _norm_unit(target_unit)
    if not u or u == t:
        return round(value, 4), target_unit, False

    # Glucose (mg/dL vs mmol/L)
    if field in ("glucose", "bgr") and t == "mg/dl":
        if u in ("mmol/l", "mmol"):
            return round(value * 18.0, 2), "mg/dL", True

    # Creatinine (mg/dL vs umol/L)
    if field == "sc" and t == "mg/dl":
        if u in ("umol/l", "umol"):
            return round(value / 88.4, 2), "mg/dL", True

    # Hemoglobin (g/dL vs g/L)
    if field == "hemo" and t == "g/dl":
        if u in ("g/l", "gm/l"):
            return round(value / 10.0, 2), "g/dL", True

    # Bilirubin (mg/dL vs umol/L)
    if field in ("TB", "DB") and t == "mg/dl":
        if u in ("umol/l", "umol"):
            return round(value / 17.1, 2), "mg/dL", True

    # Cholesterol (mg/dL vs mmol/L)
    if field == "chol" and t == "mg/dl":
        if u in ("mmol/l", "mmol"):
            return round(value * 38.67, 1), "mg/dL", True

    # Blood urea (mg/dL vs mmol/L)
    if field == "bu" and t == "mg/dl":
        if u in ("mmol/l", "mmol"):
            return round(value * 6.006, 1), "mg/dL", True

    # Total protein / albumin (g/dL vs g/L)
    if field in ("TP", "ALB") and t == "g/dl":
        if u in ("g/l", "gm/l"):
            return round(value / 10.0, 2), "g/dL", True

    return round(value, 4), target_unit, False
