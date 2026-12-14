"""Shared dependencies: admin-key check and cart user identity."""
import os

from fastapi import Header, HTTPException


def require_admin(x_admin_key: str = Header(default="")):
    """Guard write endpoints with a simple shared key from the environment.

    This is intentionally simple (not user accounts / JWT). The key defaults
    to 'dev-admin-key' for local demos; set ADMIN_API_KEY in real use.
    """
    expected = os.getenv("ADMIN_API_KEY", "dev-admin-key")
    if x_admin_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-Admin-Key header")


def get_user_id(x_user_id: str = Header(default="guest")):
    """Identify whose cart/order this is. Defaults to 'guest'."""
    return x_user_id.strip() or "guest"
