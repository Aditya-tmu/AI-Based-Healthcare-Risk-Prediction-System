"""Scheduled retention cleanup for expired report files in Supabase Storage."""

from __future__ import annotations

import logging
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler

from app.repositories import AssessmentRepo
from app.services.storage import StorageService
from app.services.supabase_client import get_supabase_client

logger = logging.getLogger("sparkers.retention")

_scheduler: Optional[BackgroundScheduler] = None


def cleanup_expired_files() -> int:
    """Delete expired storage objects via Storage API and clear file metadata."""
    client = get_supabase_client()
    if client is None:
        return 0

    repo = AssessmentRepo(client)
    storage = StorageService(client)

    try:
        expired_rows = repo.list_expired_files()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to query expired files: %s", exc)
        return 0

    deleted_count = 0
    for row in expired_rows:
        file_path = row.get("file_path")
        user_id = row.get("user_id")
        assessment_id = row.get("id")
        if not file_path or not user_id or not assessment_id:
            continue
        try:
            storage.delete_file(file_path)
            repo.update_file_metadata(user_id, assessment_id, None, None, None)
            deleted_count += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to remove expired file for assessment %s: %s", assessment_id, exc)

    if deleted_count:
        logger.info("Retention cleanup deleted %d expired report file(s).", deleted_count)
    return deleted_count


def start_retention_scheduler() -> None:
    """Run retention cleanup at startup and every 24 hours."""
    global _scheduler
    cleanup_expired_files()
    if _scheduler is None:
        _scheduler = BackgroundScheduler()
        _scheduler.add_job(cleanup_expired_files, "interval", hours=24, id="expired_files_cleanup")
        _scheduler.start()


def stop_retention_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
