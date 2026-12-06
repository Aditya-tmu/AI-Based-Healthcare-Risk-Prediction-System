"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field
import os

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _clean_secret(value: str | None) -> str:
    """Return stripped value, treating template placeholders as empty."""
    if not value:
        return ""
    v = value.strip()
    if v.startswith("<") and v.endswith(">"):
        return ""
    return v


class Settings(BaseModel):
    """Runtime configuration for the Sparkers Health backend."""

    model_config = ConfigDict(protected_namespaces=())

    supabase_url: str = Field(default_factory=lambda: _clean_secret(os.getenv("SUPABASE_URL")))
    supabase_service_role_key: str = Field(
        default_factory=lambda: _clean_secret(os.getenv("SUPABASE_SERVICE_ROLE_KEY"))
    )
    supabase_jwt_secret: str = Field(
        default_factory=lambda: _clean_secret(os.getenv("SUPABASE_JWT_SECRET"))
    )
    allowed_origins: List[str] = Field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
            if origin.strip()
        ]
    )
    model_dir: Path = Field(
        default_factory=lambda: (BACKEND_DIR / os.getenv("MODEL_DIR", "../ml/artifacts")).resolve()
    )
    max_upload_mb: int = Field(default_factory=lambda: int(os.getenv("MAX_UPLOAD_MB", "2")))
    file_retention_days: int = Field(
        default_factory=lambda: int(os.getenv("FILE_RETENTION_DAYS", "30"))
    )
    tesseract_cmd: str = Field(
        default_factory=lambda: os.getenv(
            "TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )
    )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def jwks_url(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
