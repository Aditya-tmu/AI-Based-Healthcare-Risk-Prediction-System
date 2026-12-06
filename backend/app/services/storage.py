"""Supabase Storage operations for optional, auto-expiring report copies."""

from __future__ import annotations

from typing import Optional

from supabase import Client

BUCKET_NAME = "reports"

MIME_TO_EXT = {
    "application/pdf": "pdf",
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


class StorageService:
    """Manage user-scoped objects in the private 'reports' bucket."""

    def __init__(self, client: Client) -> None:
        self.client = client

    def upload_report(
        self,
        user_id: str,
        assessment_id: str,
        content: bytes,
        content_type: str,
    ) -> tuple[str, int]:
        ext = MIME_TO_EXT.get(content_type)
        if not ext:
            raise ValueError(f"Unsupported mime type for storage: {content_type}")

        object_path = f"{user_id}/{assessment_id}.{ext}"
        self.client.storage.from_(BUCKET_NAME).upload(
            path=object_path,
            file=content,
            file_options={"content-type": content_type, "upsert": "true"},
        )
        size_kb = max(1, (len(content) + 1023) // 1024)
        return object_path, size_kb

    def create_signed_url(self, object_path: str, expires_in: int = 120) -> Optional[str]:
        res = self.client.storage.from_(BUCKET_NAME).create_signed_url(object_path, expires_in)
        if isinstance(res, dict):
            return res.get("signedURL") or res.get("signedUrl")
        return None

    def delete_file(self, object_path: str) -> None:
        if object_path:
            self.client.storage.from_(BUCKET_NAME).remove([object_path])

    def delete_all_for_user(self, user_id: str) -> int:
        """Delete every object under {user_id}/ before account deletion."""
        items = self.client.storage.from_(BUCKET_NAME).list(user_id)
        if not items:
            return 0
        paths = [f"{user_id}/{item['name']}" for item in items if item.get("name")]
        if paths:
            self.client.storage.from_(BUCKET_NAME).remove(paths)
        return len(paths)
