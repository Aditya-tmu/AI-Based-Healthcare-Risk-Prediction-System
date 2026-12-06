"""JWT authentication dependency for Supabase-issued access tokens."""

from __future__ import annotations

import hashlib
import logging
import time
from functools import lru_cache
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.config import Settings, get_settings
from app.services.supabase_client import get_supabase_client

logger = logging.getLogger("sparkers.auth")
bearer_scheme = HTTPBearer(auto_error=False)

# Short-lived in-memory cache for tokens verified via Supabase Auth fallback:
# token_sha256 -> (user_id, expires_at_epoch)
_VERIFIED_TOKEN_CACHE: dict[str, tuple[str, float]] = {}


@lru_cache(maxsize=4)
def _get_jwk_client(jwks_url: str) -> PyJWKClient:
    """Cache JWKS client so public keys are fetched and cached across requests."""
    return PyJWKClient(jwks_url, cache_keys=True, lifespan=3600)


def _verify_via_supabase_auth(token: str) -> dict[str, Any]:
    """Fallback verification through Supabase Auth when HS256 secret is not configured locally."""
    unverified = jwt.decode(token, options={"verify_signature": False})
    exp = float(unverified.get("exp") or 0)
    now = time.time()
    if exp and exp <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please log in again.",
        )

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    cached = _VERIFIED_TOKEN_CACHE.get(token_hash)
    if cached and cached[1] > now:
        return {"sub": cached[0], "exp": cached[1]}

    client = get_supabase_client()
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured on the server.",
        )

    try:
        user_resp = client.auth.get_user(token)
        user_obj = getattr(user_resp, "user", None)
        user_id = getattr(user_obj, "id", None) if user_obj else None
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token.",
            )
        cache_until = min(exp, now + 300) if exp else (now + 300)
        if len(_VERIFIED_TOKEN_CACHE) > 1000:
            _VERIFIED_TOKEN_CACHE.clear()
        _VERIFIED_TOKEN_CACHE[token_hash] = (str(user_id), cache_until)
        return {"sub": str(user_id), "exp": exp}
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning("Supabase auth.get_user verification failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc


def decode_supabase_jwt(token: str, settings: Settings) -> dict[str, Any]:
    """Verify a Supabase JWT via HS256 secret, JWKS asymmetric keys, or Supabase Auth API."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token.",
        )

    try:
        header = jwt.get_unverified_header(token)
        alg = str(header.get("alg") or "").upper()
    except jwt.PyJWTError as exc:
        logger.warning("Malformed JWT header: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc

    try:
        if alg == "HS256":
            if settings.supabase_jwt_secret:
                payload = jwt.decode(
                    token,
                    settings.supabase_jwt_secret,
                    algorithms=["HS256"],
                    leeway=600,
                    options={"verify_aud": False, "require": ["exp", "sub"]},
                )
            else:
                payload = _verify_via_supabase_auth(token)
        elif alg in ("RS256", "ES256"):
            if not settings.supabase_url:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Authentication is not configured on the server.",
                )
            try:
                jwk_client = _get_jwk_client(settings.jwks_url)
                signing_key = jwk_client.get_signing_key_from_jwt(token)
                payload = jwt.decode(
                    token,
                    signing_key.key,
                    algorithms=["RS256", "ES256"],
                    leeway=600,
                    options={"verify_aud": False, "require": ["exp", "sub"]},
                )
            except jwt.PyJWKClientError:
                payload = _verify_via_supabase_auth(token)
        else:
            payload = _verify_via_supabase_auth(token)
    except HTTPException:
        raise
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please log in again.",
        ) from exc
    except jwt.PyJWTError as exc:
        logger.warning("JWT verification failed (%s, alg=%s)", type(exc).__name__, alg)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc

    user_id = payload.get("sub")
    if not user_id or not isinstance(user_id, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject claim.",
        )
    return payload


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> str:
    """FastAPI dependency returning the verified user UUID from the Bearer token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization Bearer token required.",
        )
    payload = decode_supabase_jwt(credentials.credentials, settings)
    return str(payload["sub"])
