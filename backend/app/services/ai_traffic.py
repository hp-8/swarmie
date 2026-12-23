"""Anonymous count of MCP reviews per AI app, sent to Google Analytics.

No user, device, IP or pitch data: only which app made the call. Website visits
are counted the same way in /middleware.js.
"""

from __future__ import annotations

import logging
import threading

import httpx

from ..config import Config

logger = logging.getLogger("swarmie.ai_traffic")

# First match wins: (substring of the app's user agent, label).
_CLIENTS = (("claude", "claude"), ("anthropic", "claude"), ("openai", "chatgpt"), ("chatgpt", "chatgpt"),
            ("cursor", "cursor"), ("perplexity", "perplexity"), ("gemini", "gemini"),
            ("vscode", "vscode"), ("copilot", "copilot"), ("windsurf", "windsurf"))


def client_name(user_agent: str | None) -> str:
    ua = (user_agent or "").lower()
    return next((label for needle, label in _CLIENTS if needle in ua), "other")


def _send(name: str, params: dict) -> None:
    try:
        httpx.post(
            "https://www.google-analytics.com/mp/collect",
            params={"measurement_id": Config.GA_ID, "api_secret": Config.GA_API_SECRET},
            # One fixed id for every event, so nobody is identifiable and user counts stay honest.
            json={"client_id": "1.1", "non_personalized_ads": True,
                  "events": [{"name": name, "params": params}]},
            timeout=5,
        )
    except httpx.HTTPError as exc:
        logger.warning("ai traffic event failed: %s", type(exc).__name__)  # str(exc) may hold the secret


def count(name: str, **params) -> None:
    """Fire and forget; does nothing until GA_API_SECRET is set."""
    if Config.GA_API_SECRET:
        threading.Thread(target=_send, args=(name, params), daemon=True).start()
