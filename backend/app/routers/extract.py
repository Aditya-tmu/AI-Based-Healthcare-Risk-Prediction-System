"""Router for in-memory lab report PDF/OCR extraction."""

from fastapi import APIRouter, File, Form, UploadFile

from app.config import get_settings
from app.extraction.lab_parser import extract_from_report_bytes
from app.services.prediction import get_model_registry

router = APIRouter(prefix="/api", tags=["extract"])


@router.post("/extract")
async def extract_report(
    model_key: str = Form(...),
    file: UploadFile = File(...),
) -> dict:
    """Extract lab values from a PDF or image in memory without storing to disk."""
    settings = get_settings()
    registry = get_model_registry()
    loaded = registry.get(model_key)

    # Read bounded bytes in memory only (max + 1 byte to detect oversize cleanly)
    content = await file.read(settings.max_upload_bytes + 1)
    return extract_from_report_bytes(
        content=content,
        loaded=loaded,
        max_bytes=settings.max_upload_bytes,
    )
