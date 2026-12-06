"""Router for Accept / Modify / Reject user feedback on assessments."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import get_current_user_id
from app.repositories import AssessmentRepo, FeedbackRepo
from app.schemas import FeedbackRequest
from app.services.supabase_client import get_supabase_client

router = APIRouter(prefix="/api", tags=["feedback"])


@router.post("/assessments/{assessment_id}/feedback")
def submit_feedback(
    assessment_id: str,
    body: FeedbackRequest,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    """Store user feedback (opinion only; never treated as a clinical ground-truth label)."""
    client = get_supabase_client()
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is not configured.",
        )

    assessment = AssessmentRepo(client).get_for_user(user_id=user_id, assessment_id=assessment_id)
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    saved = FeedbackRepo(client).create(
        user_id=user_id,
        assessment_id=assessment_id,
        decision=body.decision,
        corrected_values=body.corrected_values,
        comment=body.comment,
    )
    return {"saved": True, "feedback": saved}
