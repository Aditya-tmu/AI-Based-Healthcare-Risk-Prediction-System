"""User-scoped persistence repositories for Supabase tables.

Every user-owned query takes ``user_id`` explicitly and filters by it,
providing defense-in-depth alongside database row-level security.
"""

from datetime import datetime, timezone
from typing import Any, Optional

from supabase import Client


class ProfileRepo:
    """Repository for ``public.profiles``."""

    def __init__(self, client: Client) -> None:
        self.client = client

    def get(self, user_id: str) -> Optional[dict[str, Any]]:
        res = (
            self.client.table("profiles")
            .select("*")
            .eq("id", user_id)
            .limit(1)
            .execute()
        )
        rows = res.data or []
        return rows[0] if rows else None

    def upsert(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        payload = {**updates, "id": user_id}
        res = self.client.table("profiles").upsert(payload, on_conflict="id").execute()
        rows = res.data or []
        return rows[0] if rows else payload


class AssessmentRepo:
    """Repository for ``public.assessments``."""

    def __init__(self, client: Client) -> None:
        self.client = client

    def create(self, user_id: str, record: dict[str, Any]) -> dict[str, Any]:
        payload = {**record, "user_id": user_id}
        res = self.client.table("assessments").insert(payload).execute()
        rows = res.data or []
        return rows[0] if rows else payload

    def list_for_user(
        self,
        user_id: str,
        disease: Optional[str] = None,
        limit: int = 25,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        query = (
            self.client.table("assessments")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
        )
        if disease:
            query = query.eq("disease", disease)
        res = query.range(offset, offset + limit - 1).execute()
        return res.data or []

    def get_for_user(self, user_id: str, assessment_id: str) -> Optional[dict[str, Any]]:
        res = (
            self.client.table("assessments")
            .select("*")
            .eq("id", assessment_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        rows = res.data or []
        return rows[0] if rows else None

    def update_file_metadata(
        self,
        user_id: str,
        assessment_id: str,
        file_path: Optional[str],
        file_size_kb: Optional[int],
        file_expires_at: Optional[str],
    ) -> Optional[dict[str, Any]]:
        res = (
            self.client.table("assessments")
            .update(
                {
                    "file_path": file_path,
                    "file_size_kb": file_size_kb,
                    "file_expires_at": file_expires_at,
                }
            )
            .eq("id", assessment_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = res.data or []
        return rows[0] if rows else None

    def delete_for_user(self, user_id: str, assessment_id: str) -> bool:
        res = (
            self.client.table("assessments")
            .delete()
            .eq("id", assessment_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(res.data)

    def list_all_for_user(self, user_id: str) -> list[dict[str, Any]]:
        res = (
            self.client.table("assessments")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=False)
            .execute()
        )
        return res.data or []

    def list_files_for_user(self, user_id: str) -> list[dict[str, Any]]:
        res = (
            self.client.table("assessments")
            .select("id, file_path, file_size_kb, file_expires_at, created_at, disease")
            .eq("user_id", user_id)
            .not_.is_("file_path", "null")
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []

    def list_expired_files(self, now_iso: Optional[str] = None) -> list[dict[str, Any]]:
        """System-wide cleanup query for expired storage files."""
        cutoff = now_iso or datetime.now(timezone.utc).isoformat()
        res = (
            self.client.table("assessments")
            .select("id, user_id, file_path")
            .not_.is_("file_path", "null")
            .lte("file_expires_at", cutoff)
            .execute()
        )
        return res.data or []


class FeedbackRepo:
    """Repository for ``public.feedback``."""

    def __init__(self, client: Client) -> None:
        self.client = client

    def create(
        self,
        user_id: str,
        assessment_id: str,
        decision: str,
        corrected_values: Optional[dict[str, Any]] = None,
        comment: Optional[str] = None,
    ) -> dict[str, Any]:
        payload = {
            "user_id": user_id,
            "assessment_id": assessment_id,
            "decision": decision,
            "corrected_values": corrected_values,
            "comment": comment,
        }
        res = self.client.table("feedback").insert(payload).execute()
        rows = res.data or []
        return rows[0] if rows else payload

    def list_for_user(self, user_id: str) -> list[dict[str, Any]]:
        res = (
            self.client.table("feedback")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []


class ModelRegistryRepo:
    """Repository for ``public.model_registry``."""

    def __init__(self, client: Client) -> None:
        self.client = client

    def list_active(self) -> list[dict[str, Any]]:
        res = (
            self.client.table("model_registry")
            .select("*")
            .eq("is_active", True)
            .order("model_key")
            .execute()
        )
        return res.data or []

    def upsert(self, record: dict[str, Any]) -> dict[str, Any]:
        res = (
            self.client.table("model_registry")
            .upsert(record, on_conflict="model_key,version")
            .execute()
        )
        rows = res.data or []
        return rows[0] if rows else record
