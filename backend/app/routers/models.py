"""Router for model metadata and model facts."""

from fastapi import APIRouter

from app.services.prediction import get_model_registry

router = APIRouter(prefix="/api", tags=["models"])


@router.get("/models")
def list_models() -> dict:
    """Return active model modules, dynamic form fields, reference ranges, and model cards."""
    registry = get_model_registry()
    return {"models": registry.list_cards()}
