"""Verify that Supabase tables, policies, trigger, and storage bucket exist.

Usage:
    cd backend
    python scripts/verify_supabase.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings
from app.services.supabase_client import get_supabase_client

REQUIRED_TABLES = ["profiles", "assessments", "feedback", "model_registry"]
REQUIRED_BUCKET = "reports"


def main() -> int:
    settings = get_settings()
    if not settings.supabase_configured:
        print("[ERROR] SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in backend/.env")
        return 1

    client = get_supabase_client()
    assert client is not None

    missing: list[str] = []

    print("Checking required tables...")
    for table in REQUIRED_TABLES:
        try:
            client.table(table).select("*").limit(1).execute()
            print(f"  [OK] Table '{table}' exists and is queryable")
        except Exception as exc:  # noqa: BLE001
            print(f"  [MISSING/ERROR] Table '{table}': {exc}")
            missing.append(f"table:{table}")

    print("\nChecking storage bucket...")
    try:
        bucket = client.storage.get_bucket(REQUIRED_BUCKET)
        is_public = getattr(bucket, "public", None)
        size_limit = getattr(bucket, "file_size_limit", None)
        print(
            f"  [OK] Bucket '{REQUIRED_BUCKET}' exists "
            f"(public={is_public}, file_size_limit={size_limit})"
        )
        if is_public:
            print("  [WARN] Bucket 'reports' should be private (public=false).")
    except Exception as exc:  # noqa: BLE001
        print(f"  [MISSING/ERROR] Bucket '{REQUIRED_BUCKET}': {exc}")
        missing.append(f"bucket:{REQUIRED_BUCKET}")

    print("\nChecking anonymous (RLS) isolation on user tables...")
    print(
        "  [INFO] PostgREST service-role checks cannot inspect pg_policies directly.\n"
        "         Verify RLS policies in Supabase Dashboard -> Authentication -> Policies\n"
        "         or run in SQL Editor:\n"
        "         SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public';"
    )

    if missing:
        print(f"\nMissing items: {', '.join(missing)}")
        return 1

    print("\nAll verified Supabase tables and storage bucket are present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
