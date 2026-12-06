"""Single module owning the Supabase service-role client."""

from functools import lru_cache
from typing import Optional

from supabase import Client, create_client

from app.config import get_settings


@lru_cache(maxsize=1)
def get_supabase_client() -> Optional[Client]:
    """Return a cached Supabase service-role client, or None if unconfigured."""
    settings = get_settings()
    if not settings.supabase_configured:
        return None
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


def check_database_health() -> dict[str, str]:
    """Check whether Supabase PostgreSQL is reachable via the service-role client."""
    settings = get_settings()
    if not settings.supabase_configured:
        return {"status": "unconfigured", "detail": "SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY not set"}

    try:
        client = get_supabase_client()
        if client is None:
            return {"status": "unconfigured", "detail": "Supabase client unavailable"}
        client.table("model_registry").select("model_key").limit(1).execute()
        return {"status": "ok"}
    except Exception as exc:  # noqa: BLE001
        return {"status": "unreachable", "detail": str(exc)}
