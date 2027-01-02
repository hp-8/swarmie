"""Ready to raise: same results as the browser, numbers only from our list, few LLM calls."""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.api import roast as roast_api
from app.services.job_store import RoastJob
from app.services.swarm import raise_view as m
from app.services.swarm.pitch_parser import ParsedPitch

SAMPLE = json.loads((Path(__file__).parents[2] / "frontend/src/data/sampleRaise.json").read_text())
CASES = json.loads((Path(__file__).parent / "raise_cases.json").read_text())
ANSWER = {
    "sector": "Education", "amount_k": 1800, "traction": 1, "team": 6, "market": 6, "edge": 5,
    "not_for": ["consumer_seed"], "worries": {k["id"]: "x" for k in m.LIBRARY["kinds"]},
    "fixes": {"team": "a"}, "questions": ["1?", "2?", "3?", "4?", "5?", "6?"],
}


@pytest.mark.parametrize("case", CASES)
def test_rules_match_the_shared_cases(case):
    assert m.run(SAMPLE, case["amount"], case["traction"]) == case["result"]
    assert m.best_move(SAMPLE, case["amount"], case["traction"]) == case["best"]


def test_everyone_is_counted_once():
    r = m.run(SAMPLE, 2000, 1)
    assert sum(r["lost"].values()) + r["want"] == len(m.LIBRARY["kinds"]) == 24


def test_ai_cannot_change_our_numbers():
    answer = {**copy.deepcopy(ANSWER), "kinds": [{"id": "seed", "lo": 1, "hi": 2}], "sources": []}
    v = m.coerce(answer)
    seed = next(k for k in v["kinds"] if k["id"] == "seed")
    assert (seed["lo"], seed["hi"]) == (2000, 6000)
    assert v["sources"] == m.LIBRARY["sources"] and all(s["url"].startswith("https://") for s in v["sources"])
    assert v["amount"] == 2000 and len(v["questions"]) == 5
    assert any(k["name"] == "Education fund" for k in v["kinds"])


def test_missing_amount_is_flagged():
    v = m.coerce({**ANSWER, "amount_k": None})
    assert (v["amount"], v["amount_known"]) == (1000, False)


@pytest.mark.parametrize("bad", [{}, {**ANSWER, "questions": []}, {**ANSWER, "worries": "none"}])
def test_thin_answers_are_refused(bad):
    with pytest.raises(ValueError):
        m.coerce(bad)


def test_more_progress_never_loses_investors():
    for a in m.AMOUNTS:
        wants = [m.run(SAMPLE, a, t)["want"] for t in range(4)]
        assert wants == sorted(wants)


@pytest.mark.parametrize("n", [20, 500])
def test_investor_run_makes_eight_calls_at_any_size(monkeypatch, n):
    calls = []

    class LLM:
        def __init__(self, *a, **k): pass

        def chat_json(self, messages, **k):
            calls.append("sync")
            return ANSWER if "KINDS OF INVESTOR" in messages[0]["content"] else {"headline": "h", "narrative": "n"}

        async def achat_json(self, messages, **k):
            calls.append("voice")
            await asyncio.sleep(0)
            return {"text": "ok", "objections": ["team"], "sentiment": 0}

    for mod in ("raise_view", "swarm_runner", "roast_reporter", "pitch_parser"):
        monkeypatch.setattr(f"app.services.swarm.{mod}.LLM", LLM)
    monkeypatch.setattr("app.services.swarm.pitch_parser.PitchParser.parse", lambda self, text: ParsedPitch(one_liner="x", icp_segments=["a"]))
    monkeypatch.setattr(roast_api, "_record_run", lambda *a: None)
    job = roast_api._store.create(RoastJob(job_id=f"r{n}", pitch_text="x", n_agents=n, swarm_type="investor"))
    roast_api._run_pipeline(job)
    assert job.status == "completed", job.error
    assert (calls.count("sync"), calls.count("voice")) == (2, 6)
    assert job.report["raise_view"]["today"]["open"] == 24
    assert len({r["archetype_id"] for r in job.reactions}) == 6


def test_failure_falls_back_and_other_types_are_untouched(monkeypatch):
    monkeypatch.setattr(m.RaiseBuilder, "build", lambda *a: 1 / 0)
    assert roast_api._build_raise_view(SimpleNamespace(swarm_type="investor", job_id="x"), None, None) is None
    assert roast_api._build_raise_view(SimpleNamespace(swarm_type="launch"), None, None) is None
