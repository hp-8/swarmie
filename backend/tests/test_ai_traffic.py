from __future__ import annotations

import pytest

from app.config import Config
from app.services import ai_traffic


@pytest.mark.parametrize("ua,name", [("Claude-User/1.0", "claude"), ("openai-mcp/1.0.0", "chatgpt"),
                                     ("Cursor/2.1", "cursor"), ("curl/8", "other"), (None, "other")])
def test_client_name(ua, name):
    assert ai_traffic.client_name(ua) == name


def test_no_secret_sends_nothing(monkeypatch):
    monkeypatch.setattr(Config, "GA_API_SECRET", "")
    monkeypatch.setattr(ai_traffic.threading, "Thread", lambda **k: pytest.fail("should not send"))
    ai_traffic.count("mcp_review", ai_source="claude")


def test_event_carries_only_the_ai_source(monkeypatch):
    sent = []
    monkeypatch.setattr(ai_traffic.httpx, "post", lambda url, **kw: sent.append(kw["json"]))
    ai_traffic._send("mcp_review", {"ai_source": "claude"})
    assert sent == [{"client_id": "1.1", "non_personalized_ads": True,
                     "events": [{"name": "mcp_review", "params": {"ai_source": "claude"}}]}]
