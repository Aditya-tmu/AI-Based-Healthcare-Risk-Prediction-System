"""Lab report parsing, magic-byte validation, synonym matching, and unit conversion."""

from __future__ import annotations

import json
import re
from datetime import datetime
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from fastapi import HTTPException, status

from app.extraction.ocr import run_ocr_on_image
from app.extraction.pdf_text import extract_lines_from_pdf
from app.extraction.units import convert_to_target_unit
from app.services.prediction import LoadedModel

SYNONYMS_PATH = Path(__file__).resolve().parent / "synonyms.json"

ALLOWED_MAGIC_MIMES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}

UNIT_PATTERN = re.compile(
    r"^(mg/dl|mmol/l|umol/l|µmol/l|μmol/l|g/dl|g/l|gm/l|u/l|iu/l|meq/l|mm\s*hg|mmhg|bpm|%|kg/m2|kg/m²|uiu/ml|µiu/ml|cells/cumm|/cumm|millions/cmm|years|yrs)\b",
    re.IGNORECASE,
)
NUMBER_PATTERN = re.compile(r"(?<![A-Za-z0-9.])[-+]?\d+(?:\.\d+)?(?![A-Za-z0-9.])")
RANGE_PAIR_PATTERN = re.compile(r"\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?")
DATE_PATTERNS = [
    re.compile(r"\b(\d{4}-\d{2}-\d{2})\b"),
    re.compile(r"\b(\d{2}/\d{2}/\d{4})\b"),
    re.compile(r"\b(\d{2}-\d{2}-\d{4})\b"),
]


@lru_cache(maxsize=1)
def load_synonyms() -> dict[str, dict[str, list[str]]]:
    return json.loads(SYNONYMS_PATH.read_text(encoding="utf-8"))


def detect_mime_from_bytes(content: bytes) -> Optional[str]:
    """Inspect magic bytes so uploads are type-checked by content, not extension."""
    if len(content) < 12:
        return None
    if content.startswith(b"%PDF"):
        return "application/pdf"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    return None


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _find_best_synonym_match(
    line_lower: str, synonyms: list[str]
) -> tuple[float, int]:
    """Return (match_score 0..1, end_char_index_of_match) for a line against a field's synonyms."""
    best_score = 0.0
    best_end = -1

    for syn in synonyms:
        syn_norm = syn.lower().strip()
        if not syn_norm:
            continue
        # Word-boundary / exact phrase match
        pattern = re.compile(r"(?<![a-z0-9])" + re.escape(syn_norm) + r"(?![a-z0-9])")
        m = pattern.search(line_lower)
        if m:
            # Longer specific synonym gets higher score
            score = 0.96 if len(syn_norm) >= 5 else 0.88
            if score > best_score:
                best_score = score
                best_end = m.end()
            continue

        # Fuzzy match against the leading text portion before the first number
        prefix_match = re.split(r"\d", line_lower, maxsplit=1)[0].strip(" :-\t|")
        if prefix_match and len(prefix_match) >= 3 and len(syn_norm) >= 4:
            ratio = SequenceMatcher(None, prefix_match, syn_norm).ratio()
            if ratio >= 0.78 and ratio > best_score:
                best_score = round(ratio * 0.9, 3)
                best_end = len(prefix_match)

    return best_score, best_end


def _extract_number_and_unit_right(
    line: str, start_pos: int
) -> tuple[Optional[float], Optional[str]]:
    """Find the first test-result number to the right of the matched test name, plus any unit."""
    tail = line[start_pos:]
    # Remove trailing reference ranges like "(70 - 110)" so we don't confuse them when scanning
    for m in NUMBER_PATTERN.finditer(tail):
        # Skip if this number is immediately part of a hyphenated range and there's an earlier number,
        # or if it's inside parentheses following another number
        num_str = m.group(0)
        after = tail[m.end() :].lstrip()
        # Avoid picking a range low-bound if there's nothing before it? Actually the result value
        # always appears BEFORE the reference range on lab reports, so the FIRST number to the right
        # (that isn't preceded by '<' or '>' range syntax like '70-140' when another number already failed)
        # is the test value. Still check if it's immediately followed by '-' + another number:
        if re.match(r"^\s*[-–]\s*\d", after) and m.start() > 0:
            continue
        try:
            val = float(num_str)
        except ValueError:
            continue

        unit_match = UNIT_PATTERN.match(after)
        raw_unit = unit_match.group(1) if unit_match else None
        return val, raw_unit
    return None, None


def _extract_report_date(lines: list[str]) -> Optional[str]:
    for line in lines[:25]:
        for pat in DATE_PATTERNS:
            m = pat.search(line)
            if m:
                raw = m.group(1)
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
                    try:
                        return datetime.strptime(raw, fmt).date().isoformat()
                    except ValueError:
                        continue
    return None


def extract_from_report_bytes(
    content: bytes,
    loaded: LoadedModel,
    max_bytes: int,
) -> dict[str, Any]:
    """Process an uploaded PDF or image entirely in memory and extract lab values."""
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {max_bytes // (1024 * 1024)} MB upload limit.",
        )

    mime = detect_mime_from_bytes(content)
    if mime not in ALLOWED_MAGIC_MIMES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file format. Please upload a PDF, JPEG, PNG, or WebP file.",
        )

    lines: list[str] = []
    method = "pdf_text"
    if mime == "application/pdf":
        text_lines, fallback_images = extract_lines_from_pdf(content)
        lines.extend(text_lines)
        if fallback_images:
            method = "ocr" if not text_lines else "pdf_text+ocr"
            for img in fallback_images:
                lines.extend(run_ocr_on_image(img))
    else:
        method = "ocr"
        from io import BytesIO
        from PIL import Image

        with Image.open(BytesIO(content)) as img:
            lines = run_ocr_on_image(img)

    synonyms_map = load_synonyms().get(loaded.model_key, {})
    fields_by_name = {f["name"]: f for f in loaded.card["fields"]}

    extracted_by_field: dict[str, dict[str, Any]] = {}

    for line in lines:
        line_lower = _normalize_text(line)
        if not line_lower:
            continue

        # Evaluate all synonyms and pick the best matching field for this line
        best_field = None
        best_score = 0.0
        best_end = -1
        for field_name, syns in synonyms_map.items():
            if field_name not in fields_by_name:
                continue
            score, end_idx = _find_best_synonym_match(line_lower, syns)
            if score > best_score:
                best_score = score
                best_field = field_name
                best_end = end_idx

        if best_field and best_score >= 0.65:
            raw_val, raw_unit = _extract_number_and_unit_right(line, best_end)
            if raw_val is None:
                continue

            spec = fields_by_name[best_field]
            target_unit = spec.get("unit", "")
            conv_val, final_unit, converted = convert_to_target_unit(
                best_field, raw_val, raw_unit, target_unit
            )

            # Check allowed range
            a_min = spec.get("allowed_min")
            a_max = spec.get("allowed_max")
            out_of_range = (
                (a_min is not None and conv_val < a_min)
                or (a_max is not None and conv_val > a_max)
            )
            item_status = "check" if (best_score < 0.80 or out_of_range) else "matched"

            prev = extracted_by_field.get(best_field)
            if prev is None or best_score > prev["match_score"]:
                extracted_by_field[best_field] = {
                    "field": best_field,
                    "label": spec.get("label", best_field),
                    "value": conv_val,
                    "raw_value": raw_val,
                    "unit": final_unit,
                    "raw_unit": raw_unit or final_unit,
                    "converted": converted,
                    "match_score": round(best_score, 3),
                    "status": item_status,
                    "out_of_range": out_of_range,
                    "snippet": line.strip()[:180],
                }

    extracted = list(extracted_by_field.values())
    found_keys = set(extracted_by_field.keys())
    not_found = [
        {
            "field": f["name"],
            "label": f.get("label", f["name"]),
            "required": bool(f.get("required", False)),
            "unit": f.get("unit", ""),
        }
        for f in loaded.card["fields"]
        if f["name"] not in found_keys
    ]

    return {
        "model_key": loaded.model_key,
        "mime_type": mime,
        "method": method,
        "report_date": _extract_report_date(lines),
        "extracted": extracted,
        "not_found": not_found,
        "total_lines_read": len(lines),
    }
