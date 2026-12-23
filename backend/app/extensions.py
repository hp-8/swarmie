"""
Flask extensions instantiated unbound (bound to the app in create_app).

Lives in its own module so blueprints can import the limiter for route
decorators without circular imports through the app factory.
"""

from flask import g, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


def rate_limit_key() -> str:
    """Client IP, except for MCP calls: those all arrive from our MCP server's one
    address, so they are limited per signed-in user. Unverified tokens fall back to
    the IP, otherwise anyone could dodge the limit by inventing tokens."""
    if request.headers.get("X-Swarmie-Source") != "mcp":
        return get_remote_address()
    if "rate_limit_key" not in g:
        from .api.billing import bearer_token
        from .services import billing
        try:
            user = billing.user_from_token(bearer_token())
        except billing.BillingError:
            user = None
        g.rate_limit_key = f"user:{user.id}" if user else get_remote_address()
    return g.rate_limit_key


# Per-IP rate limiter. In-memory storage is deliberate: single-instance deploy
# (Render, 1 gunicorn worker). Revisit (Redis storage) if we ever scale out.
# No default_limits — only token-burning routes opt in via @limiter.limit;
# reads and the long-lived SSE stream stay unlimited.
limiter = Limiter(
    key_func=rate_limit_key,
    storage_uri="memory://",
    headers_enabled=True,  # send X-RateLimit-* + Retry-After on responses
)
