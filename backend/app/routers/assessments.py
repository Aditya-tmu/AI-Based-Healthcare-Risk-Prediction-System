"""Router for saved assessments, optional kept report files, and trends."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app.auth import get_current_user_id
from app.config import get_settings
from app.extraction.lab_parser import ALLOWED_MAGIC_MIMES, detect_mime_from_bytes
from app.repositories import AssessmentRepo
from app.services.storage import StorageService
from app.services.supabase_client import get_supabase_client

router = APIRouter(prefix="/api", tags=["assessments"])


def _require_client():
    client = get_supabase_client()
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is not configured.",
        )
    return client


@router.get("/assessments")
def list_assessments(
    disease: Optional[str] = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """List the signed-in user's saved assessments, newest first."""
    client = _require_client()
    rows = AssessmentRepo(client).list_for_user(
        user_id=user_id, disease=disease, limit=limit, offset=offset
    )
    return {"items": rows, "limit": limit, "offset": offset}


@router.get("/assessments/{assessment_id}")
def get_assessment(
    assessment_id: str,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """Fetch a single assessment owned by the signed-in user."""
    client = _require_client()
    row = AssessmentRepo(client).get_for_user(user_id=user_id, assessment_id=assessment_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    return row


@router.post("/assessments/{assessment_id}/file")
async def attach_report_file(
    assessment_id: str,
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """Optionally store a compressed copy of the report in the private 'reports' bucket."""
    settings = get_settings()
    client = _require_client()
    repo = AssessmentRepo(client)

    row = repo.get_for_user(user_id=user_id, assessment_id=assessment_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.max_upload_mb} MB limit.",
        )

    mime = detect_mime_from_bytes(content)
    if mime not in ALLOWED_MAGIC_MIMES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file format.",
        )

    storage = StorageService(client)
    object_path, size_kb = storage.upload_report(
        user_id=user_id,
        assessment_id=assessment_id,
        content=content,
        content_type=mime,
    )
    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=settings.file_retention_days)
    ).isoformat()

    updated = repo.update_file_metadata(
        user_id=user_id,
        assessment_id=assessment_id,
        file_path=object_path,
        file_size_kb=size_kb,
        file_expires_at=expires_at,
    )
    return {
        "file_path": object_path,
        "file_size_kb": size_kb,
        "file_expires_at": expires_at,
        "assessment": updated,
    }


@router.get("/assessments/{assessment_id}/file-url")
def get_report_file_url(
    assessment_id: str,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """Return a short-lived signed URL for a user's kept report file."""
    client = _require_client()
    row = AssessmentRepo(client).get_for_user(user_id=user_id, assessment_id=assessment_id)
    if not row or not row.get("file_path"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kept file not found.")
    signed_url = StorageService(client).create_signed_url(row["file_path"], expires_in=120)
    return {"signed_url": signed_url, "expires_in": 120}


@router.delete("/assessments/{assessment_id}")
def delete_assessment(
    assessment_id: str,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """Delete an assessment and its associated kept file if present."""
    client = _require_client()
    repo = AssessmentRepo(client)
    row = repo.get_for_user(user_id=user_id, assessment_id=assessment_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    if row.get("file_path"):
        StorageService(client).delete_file(row["file_path"])

    repo.delete_for_user(user_id=user_id, assessment_id=assessment_id)
    return {"deleted": True, "id": assessment_id}


@router.get("/trends")
def get_trends(
    disease: Optional[str] = Query(default=None),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """Return chronological time series of risk probabilities and lab values per disease."""
    client = _require_client()
    rows = AssessmentRepo(client).list_all_for_user(user_id=user_id)
    series: dict[str, list[dict]] = {}
    for r in rows:
        d = r.get("disease")
        if disease and d != disease:
            continue
        series.setdefault(d, []).append(
            {
                "id": r.get("id"),
                "date": r.get("report_date") or (r.get("created_at") or "")[:10],
                "created_at": r.get("created_at"),
                "model_key": r.get("model_key"),
                "risk_prob": r.get("risk_prob"),
                "risk_level": r.get("risk_level"),
                "input_values": r.get("input_values") or {},
            }
        )
    return {"trends": series}
