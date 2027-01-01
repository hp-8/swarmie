"""The crowd model: same numbers as the browser, safe on bad model output, few LLM calls."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.api import roast as roast_api
from app.services.job_store import RoastJob
from app.services.swarm import outlook as m
from app.services.swarm.pitch_parser import ParsedPitch
from app.services.swarm.roast_reporter import RoastReporter

ROOT = Path(__file__).parents[2]
SAMPLE = json.loads((ROOT / "frontend/src/data/sampleOutlook.json").read_text())
CASES = json.loads((Path(__file__).parent / "outlook_cases.json").read_text())


@pytest.mark.parametrize("case", CASES)
def test_model_matches_the_shared_cases(case):
    assert m.run(SAMPLE, m.crowd(SAMPLE["types"], case["n"]), case["levers"]) == case["result"]


def test_everyone_is_counted_once():
    result = m.run(SAMPLE, m.crowd(SAMPLE["types"], 500), m.today(SAMPLE))
    assert sum(result["lost"].values()) + result["buy"] == 500


def test_coerce_clamps_and_drops_rubbish():
    types = [{"role": f"R{i}", "pain": 99, "habit": "x", "trait": "INTJ", "weight": -3} for i in range(9)]
    o = m.coerce({"types": [*types, types[0], "junk", {}], "price": "nan", "org_label": "Schools"})
    assert len(o["types"]) == 9
    t = o["types"][0]
    assert (t["pain"], t["habit"], t["trait"], t["weight"]) == (10, 5, "habit", 1)
    assert (o["price"], o["org_label"]) == (0, "")  # no organisation price, so no such path
    m.run(o, m.crowd(o["types"], 100), m.today(o))


def test_coerce_refuses_a_thin_panel():
    with pytest.raises(ValueError):
        m.coerce({"types": [{"role": "Only one"}]})


def test_check_compares_reviewers_with_the_model():
    said = [SimpleNamespace(archetype_id="type_0", stops_at="budget_holder"),
            SimpleNamespace(archetype_id="type_0", stops_at="price"),
            SimpleNamespace(archetype_id="type_1", stops_at="nonsense")]
    assert m.check(SAMPLE, said) == {"asked": 2, "agreed": 1}


class _LLM:
    """Counts calls and answers in the shape each stage asks for."""
    calls = 0

    def __init__(self, *a, **k):
        pass

    def chat_json(self, messages, **k):
        _LLM.calls += 1
        if "KINDS OF PEOPLE" in messages[0]["content"]:
            return SAMPLE
        return {"headline": "h", "narrative": "n", "confidence": "high"}

    async def achat_json(self, messages, **k):
        _LLM.calls += 1
        await asyncio.sleep(0)
        assert "stops_at" in messages[0]["content"]
        return {"text": "ok", "objections": ["price"], "sentiment": 0, "stops_at": "price"}


def _run(monkeypatch, n):
    _LLM.calls = 0
    for mod in ("outlook", "swarm_runner", "roast_reporter", "pitch_parser"):
        monkeypatch.setattr(f"app.services.swarm.{mod}.LLM", _LLM)
    monkeypatch.setattr("app.services.swarm.pitch_parser.PitchParser.parse",
                        lambda self, text: ParsedPitch(one_liner="x", icp_segments=["a"]))
    monkeypatch.setattr(roast_api, "_record_run", lambda *a: None)
    job = roast_api._store.create(RoastJob(job_id=f"t{n}", pitch_text="x", n_agents=n, swarm_type="validate"))
    roast_api._run_pipeline(job)
    assert job.status == "completed", job.error
    return job


@pytest.mark.parametrize("n,calls", [(20, 10), (100, 14), (500, 22)])
def test_a_bigger_crowd_barely_costs_more(monkeypatch, n, calls):
    job = _run(monkeypatch, n)
    assert _LLM.calls == calls  # one outlook, a few voices, one report
    assert job.report["outlook"]["people"] == max(n, 100)
    assert job.report["outlook"]["check"]["asked"] == calls - 2
    assert len({r["archetype_id"] for r in job.reactions}) == calls - 2


def test_modelled_crowd_is_never_high_confidence(monkeypatch):
    assert _run(monkeypatch, 100).report["confidence"] in ("low", "med")


def test_failed_outlook_falls_back_to_the_older_run(monkeypatch):
    monkeypatch.setattr(roast_api.OutlookBuilder, "build", lambda *a: 1 / 0)
    assert roast_api._build_outlook(SimpleNamespace(swarm_type="validate", n_agents=20, job_id="x"), None, None) is None


def test_investor_runs_are_untouched():
    assert roast_api._build_outlook(SimpleNamespace(swarm_type="investor"), None, None) is None


def test_reporter_has_no_outlook_by_default():
    assert RoastReporter.outlook is None
