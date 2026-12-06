"""Router for profile settings, storage usage, JSON export, and full account erasure."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import get_current_user_id
from app.repositories import AssessmentRepo, FeedbackRepo, ProfileRepo
from app.schemas import ProfileUpdateRequest
from app.services.storage import StorageService
from app.services.supabase_client import get_supabase_client

router = APIRouter(prefix="/api", tags=["account"])


def _require_client():
    client = get_supabase_client()
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is not configured.",
        )
    return client


@router.get("/me")
def get_profile(user_id: str = Depends(get_current_user_id)) -> dict:
    """Return the signed-in user's profile."""
    client = _require_client()
    profile = ProfileRepo(client).get(user_id)
    if not profile:
        return {
            "id": user_id,
            "display_name": None,
            "sex": None,
            "birth_year": None,
            "language": "en",
            "keep_files": False,
        }
    return profile


@router.put("/me")
def update_profile(
    body: ProfileUpdateRequest,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """Update profile fields (sex, birth_year, language, display_name, keep_files)."""
    client = _require_client()
    updates = body.model_dump(exclude_none=True)
    if not updates:
        return get_profile(user_id)
    updated = ProfileRepo(client).upsert(user_id, updates)
    return updated


@router.get("/me/storage")
def get_storage_usage(user_id: str = Depends(get_current_user_id)) -> dict:
    """Return kept-file byte/KB usage and assessment count for the storage meter."""
    client = _require_client()
    repo = AssessmentRepo(client)
    files = repo.list_files_for_user(user_id)
    all_rows = repo.list_all_for_user(user_id)
    total_kb = sum(int(f.get("file_size_kb") or 0) for f in files)
    return {
        "total_kb": total_kb,
        "total_bytes": total_kb * 1024,
        "file_count": len(files),
        "assessment_count": len(all_rows),
        "files": files,
    }


@router.delete("/me/files/{assessment_id}")
def delete_kept_file(
    assessment_id: str,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """Delete only the stored report file for an assessment, keeping the assessment row."""
    client = _require_client()
    repo = AssessmentRepo(client)
    row = repo.get_for_user(user_id=user_id, assessment_id=assessment_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    if row.get("file_path"):
        StorageService(client).delete_file(row["file_path"])
        repo.update_file_metadata(user_id, assessment_id, None, None, None)
    return {"deleted_file": True, "assessment_id": assessment_id}


@router.get("/me/export")
def export_my_data(user_id: str = Depends(get_current_user_id)) -> dict:
    """Export all user profile, assessment, and feedback records as JSON."""
    client = _require_client()
    profile = ProfileRepo(client).get(user_id)
    assessments = AssessmentRepo(client).list_all_for_user(user_id)
    feedback = FeedbackRepo(client).list_for_user(user_id)
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "user_id": user_id,
        "profile": profile,
        "assessments": assessments,
        "feedback": feedback,
    }


@router.delete("/me")
def erase_account(user_id: str = Depends(get_current_user_id)) -> dict:
    """Delete all stored files for the user and delete the Supabase auth user (cascades rows)."""
    client = _require_client()
    removed_files = StorageService(client).delete_all_for_user(user_id)
    client.auth.admin.delete_user(user_id)
    return {"erased": True, "removed_files": removed_files}
