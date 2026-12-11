"""Security boundary helpers.

Note: In P1.3 this preserves the existing X-Admin-Key behavior for backward
compatibility. Full user authentication, JWT/session handling, and RBAC
enforcement will be implemented in P1.4.
"""
from __future__ import annotations

from fastapi import Header, HTTPException, status

from app.core.config import ADMIN_KEY


def require_admin(x_admin_key: str | None = Header(default=None)) -> str:
    """Verify the shared admin key if VIGIL_ADMIN_KEY is configured."""
    if ADMIN_KEY and x_admin_key != ADMIN_KEY:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Missing or wrong X-Admin-Key header",
        )
    return x_admin_key or "anonymous"
