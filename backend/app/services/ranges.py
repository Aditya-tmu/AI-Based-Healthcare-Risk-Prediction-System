"""Compare confirmed input values against reference ranges."""

from __future__ import annotations

from typing import Any, Optional

from app.services.prediction import LoadedModel


def evaluate_reference_ranges(
    loaded: LoadedModel,
    cleaned_values: dict[str, Any],
    sex: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Return reference-range status flags for every provided field."""
    flags: list[dict[str, Any]] = []

    for spec in loaded.card["fields"]:
        col = spec["name"]
        val = cleaned_values.get(col)
        if val is None:
            continue

        label = spec.get("label", col)
        unit = spec.get("unit", "")
        hint = spec.get("hint", "")

        # Categorical normal values
        if "normal_values" in spec:
            allowed_norm = [str(v).lower() for v in spec["normal_values"]]
            status = "normal" if str(val).lower() in allowed_norm else "abnormal"
            flags.append(
                {
                    "field": col,
                    "label": label,
                    "value": val,
                    "unit": unit,
                    "status": status,
                    "normal_min": None,
                    "normal_max": None,
                    "hint": hint,
                }
            )
            continue

        # Sex-specific numeric range if available
        n_min = spec.get("normal_min")
        n_max = spec.get("normal_max")
        if sex and "sex_specific" in spec and sex in spec["sex_specific"]:
            n_min, n_max = spec["sex_specific"][sex]

        if n_min is None or n_max is None:
            continue

        try:
            num = float(val)
        except (TypeError, ValueError):
            continue

        if num < float(n_min):
            status = "low"
        elif num > float(n_max):
            status = "high"
        else:
            status = "normal"

        flags.append(
            {
                "field": col,
                "label": label,
                "value": val,
                "unit": unit,
                "status": status,
                "normal_min": float(n_min),
                "normal_max": float(n_max),
                "hint": hint,
            }
        )

    return flags
