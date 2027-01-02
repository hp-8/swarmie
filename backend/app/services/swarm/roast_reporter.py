"""
Roast reporter.

Synthesize all agent reactions into a single PMF scorecard for the founder.
Output is JSON-structured so the frontend can render a clean card; the LLM
synthesizes a short narrative summary, but the headline metrics are computed
deterministically from the reactions (no fabrication).
"""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any

from ...utils.llm import LLM, UsageTracker
from .pitch_parser import ParsedPitch
from .swarm_runner import AgentReaction

logger = logging.getLogger("swarmie.swarm.roast_reporter")


@dataclass
class RoastReport:
    """The founder-facing report."""
    pmf_score: float  # 0-10
    headline: str
    sentiment_split: dict[str, float]  # {positive, neutral, negative} percentages
    action_split: dict[str, int]  # {post, comment, upvote, ignore} counts
    top_objections: list[dict[str, Any]]  # [{category, count, example_quote, real_test, kill_criteria, suggested_fix}]
    icp_fit: dict[str, dict[str, Any]]  # per-segment fit + count
    messaging_gaps: list[str]
    narrative: str  # 2-3 paragraph synthesis
    quoted_reactions: list[dict[str, Any]]  # top 10 most representative
    # --- decision brief fields (additive) ---
    verdict: str = "sharpen_positioning"  # "ship_it" | "sharpen_positioning" | "wrong_audience" | "kill"
    verdict_reason: str = ""  # one blunt line < 120 chars
    next_action: str = ""  # single most important change to make today, < 160 chars
    confidence: str = "low"  # "low" | "med" | "high"
    confidence_reason: str = ""  # one line
    # --- silence signal (workstream B): why agents scrolled past ---
    ignore_reasons: list[dict[str, Any]] = field(default_factory=list)
    # [{category, label, sampled_count, share_pct, example, implication}]
    silent_share_pct: float = 0.0  # ignore actions as % of all agents
    # --- deck intelligence (investor deck uploads): pitch-intelligence diagnosis ---
    deck_diagnosis: dict[str, Any] | None = None  # DeckDiagnosis.to_dict() or None
    # --- launch brief (launch swarm): community stress-test summary ---
    launch_brief: dict[str, Any] | None = None  # None on non-launch runs
    # --- outlook (validate runs): the crowd model behind the paths picture, see outlook.py ---
    outlook: dict[str, Any] | None = None
    # --- ready to raise (investor runs): which kinds of investor stay in, see raise_view.py ---
    raise_view: dict[str, Any] | None = None
    # --- PMF Readiness Index (calibrated composite; None if weights absent) ---
    pmf_index: dict[str, Any] | None = None  # {value, band, index_version, calibration_status}
    # --- advisor brief (additive; empty on old results / LLM failure) ---
    what_working: list[str] = field(default_factory=list)  # real strengths to keep
    hidden_risks: list[dict[str, str]] = field(default_factory=list)
    # [{risk, why_non_obvious, cheap_test}]
    path_forward: dict[str, str] = field(default_factory=dict)
    # {this_week, if_confirmed, if_not}

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SynthesisResult:
    """The LLM-synthesized half of a roast report (narrative + decision brief).

    Returned by `RoastReporter._synthesize` as a typed object so callers read
    named fields instead of unpacking a 9-element positional tuple.
    """
    headline: str
    narrative: str
    messaging_gaps: list[str]
    verdict: str
    verdict_reason: str
    next_action: str
    confidence: str
    confidence_reason: str
    objections: list[dict[str, Any]]  # top_objections merged with enrichment
    what_working: list[str] = field(default_factory=list)
    hidden_risks: list[dict[str, str]] = field(default_factory=list)
    path_forward: dict[str, str] = field(default_factory=dict)

    def advisor_fields(self) -> dict[str, Any]:
        """The advisor-brief fields, for spreading into RoastReport(...)."""
        return {
            "what_working": self.what_working,
            "hidden_risks": self.hidden_risks,
            "path_forward": self.path_forward,
        }


_NARRATIVE_SYSTEM = """You are a startup advisor. Synthesize the swarm of agent reactions into a sharp 2-3 paragraph narrative for the founder, and produce a decision brief.

Be direct. Lead with the strongest signal — positive or negative. Cite specific
objection patterns and ICP fit. Do not pad.

Silence is signal. `silent_share_pct` is the share who scrolled past, and
`why_they_scrolled_past` clusters why. A high silent share or one dominant
ignore reason (e.g. "couldn't tell what it does") should weigh heavily on the
verdict and next_action — not just the loud objections.

Narrative format:
- Paragraph 1: the strongest signal (1-3 sentences).
- Paragraph 2: top concrete objections with a short framing of why they matter.
- Paragraph 3: the messaging fix or experiment you would run next.

Plain prose. No headers, no bullet points. Under 250 words.

Decision brief rules:
- verdict: one of "ship_it" | "sharpen_positioning" | "wrong_audience" | "kill"
  * ship_it: strong signal, clear ICP, low objection rate — go build + distribute
  * sharpen_positioning: decent engagement but objections reveal a framing problem
  * wrong_audience: the swarm engaged but the ICP clearly doesn't match the pitch
  * kill: fundamental demand problem, rethink the problem/solution entirely
- verdict_reason: one blunt line under 120 chars — the single decisive factor
Swarmie's panel exists so the founder does not have to start with interviews. Never tell
them to interview users, run customer discovery, or 'talk to customers' before building.
Every next step is something they can change today (a line of the pitch, the price, the
target segment, the scope) and check by re-running Swarmie on the revised pitch. Only when
the answer needs real buyers (will they pay, will they switch) name ONE specific, cheap
real-world check: a price on a landing page, a pre-sale, a single message to a named group.

- next_action: the single most important change to make now, stated as an instruction the
  founder can act on today (e.g. a rewritten first line, a price to try, a segment to lead
  with), under 160 chars
- confidence: "low" | "med" | "high" — how much weight to put on this signal
- confidence_reason: one line (e.g. "only 14 agents spoke; sentiment split")
- objections_enriched: for each top objection, provide:
  * category: exact category string from top_objections
  * real_test: the fastest way to settle this objection: the change to make and re-run, or one
    specific real-world check (see above), under 160 chars
  * kill_criteria: the result that means dropping this angle, e.g. "if price still tops the
    objections after the reprice, drop the $49 tier", under 160 chars
  * suggested_fix: concrete messaging/positioning fix, under 160 chars"""


def _parse_str_list(value: Any, limit: int) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(v).strip() for v in value if str(v).strip()][:limit]


def _parse_hidden_risks(value: Any, limit: int = 3) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    risks = []
    for item in value:
        if not isinstance(item, dict):
            continue
        risk = str(item.get("risk", "")).strip()
        if risk:
            risks.append({
                "risk": risk,
                "why_non_obvious": str(item.get("why_non_obvious", "")).strip(),
                "cheap_test": str(item.get("cheap_test", "")).strip(),
            })
    return risks[:limit]


def _parse_path_forward(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    keys = ("this_week", "if_confirmed", "if_not")
    return {k: str(value[k]).strip() for k in keys if str(value.get(k, "")).strip()}


def _compute_sentiment_split(reactions: list[AgentReaction]) -> dict[str, float]:
    """Bucket reactions by sentiment into positive / neutral / negative."""
    speaking = [r for r in reactions if r.action in ("comment", "post")]
    if not speaking:
        return {"positive": 0.0, "neutral": 0.0, "negative": 0.0}
    pos = sum(1 for r in speaking if r.sentiment > 0.2)
    neg = sum(1 for r in speaking if r.sentiment < -0.2)
    neu = len(speaking) - pos - neg
    n = len(speaking)
    return {
        "positive": round(pos / n * 100, 1),
        "neutral": round(neu / n * 100, 1),
        "negative": round(neg / n * 100, 1),
    }


def _compute_action_split(reactions: list[AgentReaction]) -> dict[str, int]:
    c = Counter(r.action for r in reactions)
    return {k: c.get(k, 0) for k in ("post", "comment", "upvote", "ignore")}


def _compute_top_objections(reactions: list[AgentReaction], top_k: int = 5) -> list[dict[str, Any]]:
    counter: Counter[str] = Counter()
    examples: dict[str, str] = {}
    for r in reactions:
        for obj in r.objections:
            counter[obj] += 1
            if obj not in examples and r.text:
                examples[obj] = r.text
    top = counter.most_common(top_k)
    return [
        {
            "category": cat,
            "count": n,
            "example_quote": examples.get(cat, ""),
            "real_test": "",
            "kill_criteria": "",
            "suggested_fix": "",
        }
        for cat, n in top
    ]


# Decision-useful framing for each ignore category — static, not fabricated.
_IGNORE_LABELS = {
    "not_my_problem": "not my problem",
    "unclear_value": "couldn't tell what it does",
    "seen_before": "seen this before",
    "dont_care": "don't care enough",
    "price_or_effort": "not worth a look",
    "wrong_timing": "wrong timing",
}
_IGNORE_IMPLICATIONS = {
    "not_my_problem": "Targeting is off — these people aren't your ICP. Tighten who you're speaking to.",
    "unclear_value": "Clarity gap — they couldn't parse the value. Rewrite the one-liner to lead with the outcome.",
    "seen_before": "Differentiation gap — you read as me-too. Sharpen the wedge that makes you different.",
    "dont_care": "Weak pain — this is a vitamin, not a painkiller. Re-anchor on a sharper, costlier problem.",
    "price_or_effort": "Cost/effort anchor — the perceived price or switch isn't worth a look. Reframe ROI or lower the entry friction.",
    "wrong_timing": "Timing mismatch — relevant later, not now. Find the trigger event that makes it urgent.",
}


def _compute_ignore_reasons(
    reactions: list[AgentReaction],
    labels: dict[str, str] | None = None,
    implications: dict[str, str] | None = None,
) -> tuple[list[dict[str, Any]], float]:
    """Cluster the SAMPLED ignore reasons into decision-useful categories.

    Counts are from the sampled subset only; `share_pct` is that subset's
    category share extrapolated to the whole ignoring population. Honest:
    we report it as the silent-sample distribution, not a fabricated total.
    """
    labels = labels if labels is not None else _IGNORE_LABELS
    implications = implications if implications is not None else _IGNORE_IMPLICATIONS
    total = len(reactions) or 1
    all_ignores = [r for r in reactions if r.action == "ignore"]
    sampled = [r for r in all_ignores if getattr(r, "ignore_reason_category", "")]
    silent_share_pct = round(len(all_ignores) / total * 100, 1)

    if not sampled:
        return [], silent_share_pct

    counter: Counter[str] = Counter()
    examples: dict[str, str] = {}
    for r in sampled:
        cat = r.ignore_reason_category
        counter[cat] += 1
        if cat not in examples and r.ignore_reason:
            examples[cat] = r.ignore_reason
    n_sampled = len(sampled)
    out: list[dict[str, Any]] = []
    for cat, count in counter.most_common(4):
        out.append({
            "category": cat,
            "label": labels.get(cat, cat),
            "sampled_count": count,
            "share_pct": round(count / n_sampled * 100, 1),
            "example": examples.get(cat, ""),
            "implication": implications.get(cat, ""),
        })
    return out, silent_share_pct


def _compute_icp_fit(reactions: list[AgentReaction]) -> dict[str, dict[str, Any]]:
    """Per-segment: count, avg sentiment, dominant action."""
    by_segment: dict[str, list[AgentReaction]] = {}
    for r in reactions:
        by_segment.setdefault(r.segment, []).append(r)
    out: dict[str, dict[str, Any]] = {}
    for seg, items in by_segment.items():
        speaking = [r for r in items if r.action in ("comment", "post")]
        avg_sent = (
            sum(r.sentiment for r in speaking) / len(speaking) if speaking else 0.0
        )
        actions = Counter(r.action for r in items)
        dominant = actions.most_common(1)[0][0] if actions else "ignore"
        out[seg] = {
            "count": len(items),
            "avg_sentiment": round(avg_sent, 3),
            "dominant_action": dominant,
            "speaking_count": len(speaking),
        }
    return out


# ---------------------------------------------------------------------------
# PMF Readiness Index — helper dimensions (deterministic, no LLM)
# ---------------------------------------------------------------------------

# Severity keyword table: maps substrings found in an objection `category`
# string to a weight tier. Checked in order; first match wins.
# FUNDAMENTAL (1.0) = demand / willingness-to-pay objections
# FRAMING     (0.5) = positioning / messaging / clarity objections
# COSMETIC    (0.2) = surface-level / UI / naming objections
_OBJECTION_SEVERITY_TIERS: dict[str, float] = {
    # FUNDAMENTAL
    "demand": 1.0,
    "don't need": 1.0,
    "dont need": 1.0,
    "willingness-to-pay": 1.0,
    "willingness to pay": 1.0,
    "won't pay": 1.0,
    "wont pay": 1.0,
    "pricing": 1.0,
    "no problem": 1.0,
    "market-size": 1.0,
    "market size": 1.0,
    # FRAMING
    "positioning": 0.5,
    "messaging": 0.5,
    "unclear": 0.5,
    "differentiation": 0.5,
    "who is this for": 0.5,
    # COSMETIC
    "ui": 0.2,
    "naming": 0.2,
    "onboarding": 0.2,
    "minor": 0.2,
}

_TIER_DEFAULT = 0.5  # FRAMING — used when no keyword matches


def compute_objection_severity(top_objections: list[dict]) -> float:
    """Return a 0..1 severity score for a list of top-objection dicts.

    Each dict must have a ``category`` (str) and a ``count`` (int) key,
    matching the shape emitted by ``_compute_top_objections``.

    The category string is matched (case-insensitive, substring) against
    ``_OBJECTION_SEVERITY_TIERS`` to assign a tier weight:

    - FUNDAMENTAL (1.0): demand / willingness-to-pay / pricing / "no problem" / market-size
    - FRAMING     (0.5): positioning / messaging / "unclear" / differentiation / "who is this for"
    - COSMETIC    (0.2): UI / naming / onboarding / minor
    - default to FRAMING (0.5) when no keyword matches.

    severity = sum(tier_weight * count) / total_count

    Higher return value = worse (more fundamental objections).
    Returns 0.0 when ``top_objections`` is empty (guard against divide-by-zero).
    """
    if not top_objections:
        return 0.0

    total_count = sum(obj.get("count", 0) for obj in top_objections)
    if total_count == 0:
        return 0.0

    weighted_sum = 0.0
    for obj in top_objections:
        category = str(obj.get("category", "")).lower()
        count = int(obj.get("count", 0))
        tier_weight = _TIER_DEFAULT
        for keyword, weight in _OBJECTION_SEVERITY_TIERS.items():
            if keyword in category:
                tier_weight = weight
                break
        weighted_sum += tier_weight * count

    return round(weighted_sum / total_count, 6)


def compute_silence_penalty(silent_share_pct: float) -> float:
    """Return a 0..1 penalty score from a silent-share percentage (0..100).

    ``silent_share_pct`` is the share of agents that ignored the pitch,
    as returned by ``_compute_ignore_reasons`` (the ``silent_share_pct``
    value in ``RoastReport``).

    penalty = clamp(silent_share_pct / 100, 0.0, 1.0)

    Higher return value = higher penalty = worse pull signal.
    Out-of-range inputs (negative or > 100) are clamped to [0, 1].
    """
    return round(max(0.0, min(silent_share_pct / 100.0, 1.0)), 6)


def _compute_pmf_score(
    sentiment_split: dict[str, float],
    action_split: dict[str, int],
    icp_fit: dict[str, dict[str, Any]],
) -> float:
    """Heuristic 0-10 PMF score. Not predictive truth — directional signal."""
    total_actions = sum(action_split.values()) or 1
    engagement_rate = (
        action_split["comment"] + action_split["post"] + 0.5 * action_split["upvote"]
    ) / total_actions
    sentiment_score = (
        sentiment_split["positive"] - sentiment_split["negative"]
    ) / 100.0  # -1..1
    # Size-weighted: a positively-disposed segment contributes its share of
    # agents, not an equal vote. Prevents a 1-agent micro-segment from counting
    # the same as a 20-agent one.
    total_seg_agents = sum(v["count"] for v in icp_fit.values()) or 1
    segment_fit = (
        sum(v["count"] for v in icp_fit.values() if v["avg_sentiment"] > 0.1)
        / total_seg_agents
    )
    raw = (engagement_rate * 4) + ((sentiment_score + 1) * 2) + (segment_fit * 4)
    return round(min(max(raw, 0.0), 10.0), 1)


def _attach_pmf_index(report: RoastReport) -> RoastReport:
    """Compute the calibrated PMF Readiness Index and attach it. Never raises.

    The index is additive — a failure here (missing weights, bad field) leaves
    pmf_index=None and never breaks a roast. The legacy pmf_score is untouched.
    """
    try:
        from .pmf_index import dims_from_report, score
        data = report.to_dict()
        dims = dims_from_report(data)
        report.pmf_index = score(dims, data.get("confidence", "low"))
    except Exception as exc:  # noqa: BLE001 — index must never break a roast
        logger.warning(f"pmf_index computation failed: {exc}")
        report.pmf_index = None
    return report


def deterministic_report(reactions: list[AgentReaction]) -> dict[str, Any]:
    """Deterministic half of a roast report — every field the PMF Index
    dimensions need, computed from reactions WITHOUT the synthesis LLM call.

    The backtest feature extractor uses this to skip the expensive deep
    synthesis call: the 5 dims only need the sentiment/action/icp splits, the
    base (category+count) objections, and the silent share — all deterministic.
    Mirrors the deterministic computes in RoastReporter.report().
    """
    ignore_reasons, silent_share_pct = _compute_ignore_reasons(reactions)
    return {
        "sentiment_split": _compute_sentiment_split(reactions),
        "action_split": _compute_action_split(reactions),
        "top_objections": _compute_top_objections(reactions),
        "icp_fit": _compute_icp_fit(reactions),
        "ignore_reasons": ignore_reasons,
        "silent_share_pct": silent_share_pct,
    }


def _pick_quoted_reactions(reactions: list[AgentReaction], k: int = 10) -> list[dict[str, Any]]:
    """Pick the most informative reactions: top by extremity of sentiment + has text."""
    with_text = [r for r in reactions if r.text]
    with_text.sort(key=lambda r: abs(r.sentiment), reverse=True)
    return [r.to_dict() for r in with_text[:k]]


class RoastReporter:
    """Compose final report. One synth-tier LLM call for narrative; metrics are deterministic.

    Per-swarm variation lives in the overridable class attrs: NARRATIVE_SYSTEM,
    VALID_VERDICTS, DEFAULT_VERDICT, VERDICT_ENUM_HINT and the ignore-label maps.
    The deterministic metrics are swarm-agnostic and shared.
    """

    NARRATIVE_SYSTEM = _NARRATIVE_SYSTEM
    VALID_VERDICTS = {"ship_it", "sharpen_positioning", "wrong_audience", "kill"}
    DEFAULT_VERDICT = "sharpen_positioning"
    VERDICT_ENUM_HINT = "ship_it | sharpen_positioning | wrong_audience | kill"
    IGNORE_LABELS = _IGNORE_LABELS
    IGNORE_IMPLICATIONS = _IGNORE_IMPLICATIONS

    outlook: dict[str, Any] | None = None  # set by the pipeline when there is one

    def __init__(self, tracker: UsageTracker | None = None):
        self.llm = LLM(tier="synth", tracker=tracker)

    def report(self, pitch: ParsedPitch, reactions: list[AgentReaction]) -> RoastReport:
        sentiment_split = _compute_sentiment_split(reactions)
        action_split = _compute_action_split(reactions)
        top_objections = _compute_top_objections(reactions)
        icp_fit = _compute_icp_fit(reactions)
        pmf_score = _compute_pmf_score(sentiment_split, action_split, icp_fit)
        quoted = _pick_quoted_reactions(reactions)
        ignore_reasons, silent_share_pct = _compute_ignore_reasons(
            reactions, self.IGNORE_LABELS, self.IGNORE_IMPLICATIONS
        )

        synth = self._synthesize(
            pitch, sentiment_split, action_split, top_objections, icp_fit, pmf_score, quoted, reactions,
            ignore_reasons, silent_share_pct,
        )

        report = RoastReport(
            pmf_score=pmf_score,
            headline=synth.headline,
            sentiment_split=sentiment_split,
            action_split=action_split,
            top_objections=synth.objections,
            icp_fit=icp_fit,
            messaging_gaps=synth.messaging_gaps,
            narrative=synth.narrative,
            quoted_reactions=quoted,
            verdict=synth.verdict,
            verdict_reason=synth.verdict_reason,
            next_action=synth.next_action,
            confidence=synth.confidence,
            confidence_reason=synth.confidence_reason,
            **synth.advisor_fields(),
            ignore_reasons=ignore_reasons,
            silent_share_pct=silent_share_pct,
        )
        return _attach_pmf_index(report)

    def _synthesize(
        self,
        pitch: ParsedPitch,
        sentiment_split: dict[str, float],
        action_split: dict[str, int],
        top_objections: list[dict[str, Any]],
        icp_fit: dict[str, dict[str, Any]],
        pmf_score: float,
        quoted: list[dict[str, Any]],
        reactions: list[Any],
        ignore_reasons: list[dict[str, Any]] | None = None,
        silent_share_pct: float = 0.0,
    ) -> SynthesisResult:
        ignore_reasons = ignore_reasons or []
        # Deterministic confidence ceiling
        speaking_count = sum(1 for r in reactions if getattr(r, "action", None) in ("comment", "post"))
        pos_pct = sentiment_split.get("positive", 0.0)
        neg_pct = sentiment_split.get("negative", 0.0)
        if speaking_count < 15:
            confidence_ceiling = "low"
        elif pos_pct > 30.0 and neg_pct > 30.0:
            confidence_ceiling = "med"
        else:
            confidence_ceiling = "high"
        if self.outlook:
            # A model of a crowd is never high confidence. Reviewers asked directly can lift it.
            ck = self.outlook.get("check") or {}
            solid = ck.get("asked", 0) >= 6 and ck["agreed"] / ck["asked"] >= 0.7
            confidence_ceiling = "med" if solid else "low"

        # Strip enrichment fields from the payload sent to LLM (they're empty at this point)
        payload_objections = [
            {"category": o["category"], "count": o["count"], "example_quote": o["example_quote"]}
            for o in top_objections
        ]

        payload = {
            "pitch_one_liner": pitch.one_liner,
            "pitch_problem": pitch.problem,
            "pitch_solution": pitch.solution,
            "target_icp": pitch.target_icp,
            "pitch_pricing": getattr(pitch, "pricing", ""),
            "pitch_competitors": getattr(pitch, "competitors", []),
            "pitch_channels": getattr(pitch, "channels", []),
            "pitch_traction": getattr(pitch, "traction", ""),
            "pmf_score": pmf_score,
            "sentiment_split_pct": sentiment_split,
            "action_split_counts": action_split,
            "top_objections": payload_objections,
            "icp_fit_by_segment": icp_fit,
            "representative_reactions": [
                {"name": q["name"], "tone": q["tone"], "text": q["text"][:280]}
                for q in quoted[:8]
            ],
            "speaking_reaction_count": speaking_count,
            "silent_share_pct": silent_share_pct,
            "why_they_scrolled_past": [
                {"reason": ir["label"], "share_of_sampled_pct": ir["share_pct"], "example": ir["example"]}
                for ir in ignore_reasons
            ],
        }

        if self.outlook:
            payload["modelled_crowd"] = {
                **self.outlook["today"],
                "meaning": "people left after each stage; 'lost' says why. A model, not a survey.",
                "best_single_change": self.outlook["best_move"],
            }

        messages = [
            {"role": "system", "content": self.NARRATIVE_SYSTEM},
            {
                "role": "user",
                "content": (
                    f"DATA:\n{payload}\n\n"
                    "Return JSON with keys:\n"
                    "  headline          (string, <90 chars, blunt, one-line takeaway)\n"
                    "  narrative         (string, the 2-3 paragraph synthesis)\n"
                    "  messaging_gaps    (array of 2-4 short strings — concrete things to fix)\n"
                    f"  verdict           (string, one of: {self.VERDICT_ENUM_HINT})\n"
                    "  verdict_reason    (string, <120 chars, one blunt line — the decisive factor)\n"
                    "  next_action       (string, <160 chars, the single most important change to make today;\n"
                    "                     never 'interview users' (see the rule in the system prompt))\n"
                    f"  confidence        (string, one of: low | med | high — MUST NOT exceed ceiling '{confidence_ceiling}')\n"
                    "  confidence_reason (string, one line — e.g. 'only 14 agents spoke; sentiment split')\n"
                    "  objections_enriched (array of objects, one per top objection, with keys:\n"
                    "    category (string, exact match to top_objections category),\n"
                    "    real_test (string, <160 chars, the change to make and re-run, or one specific real-world check),\n"
                    "    kill_criteria (string, <160 chars, the result that means dropping this angle),\n"
                    "    suggested_fix (string, <160 chars, concrete messaging/positioning fix)\n"
                    "  )\n"
                    "  what_working      (array of 1-3 strings, <140 chars each — real strengths backed by\n"
                    "                     the DATA that the founder should keep. Never invent praise; if the\n"
                    "                     signal is weak, name the smallest genuine asset (e.g. a pain point\n"
                    "                     one segment did respond to).)\n"
                    "  hidden_risks      (array of 1-3 objects — problems the founder probably has NOT\n"
                    "                     considered, which the swarm may not have voiced directly. Look for:\n"
                    "                     buyer != user, how often the pain occurs vs. how it is priced,\n"
                    "                     distribution / cold start, regulation or liability, switching cost,\n"
                    "                     dependency on a platform. Do NOT repeat top objections. Keys:\n"
                    "    risk (string, <140 chars),\n"
                    "    why_non_obvious (string, <160 chars — why it is easy to miss from this pitch/data),\n"
                    "    cheap_test (string, <160 chars — how to check it this week without building: a re-run\n"
                    "                with a changed pitch, a landing-page or pre-sale test; not interviews)\n"
                    "  )\n"
                    "  path_forward      (object — a realistic plan, with keys:\n"
                    "    this_week (string, <160 chars — the concrete first step, usually the next_action),\n"
                    "    if_confirmed (string, <160 chars — what to do if the test comes back positive),\n"
                    "    if_not (string, <160 chars — the adjacent direction worth trying, keeping what works)\n"
                    "  )\n"
                    "\n"
                    "Tone: you are a respected advisor the founder trusts because you are honest.\n"
                    "Name problems plainly, scaled to the evidence — never inflate a weak signal into\n"
                    "praise, never catastrophize a fixable one. Every problem you raise must come with a\n"
                    "way to test or fix it. Even a 'kill' verdict means the current framing fails; say\n"
                    "what to keep and where to point it next. Ground every claim in the DATA or pitch;\n"
                    "do not invent statistics, market sizes or competitors.\n"
                    "JSON only."
                ),
            },
        ]
        try:
            # 3000: the brief grew (advisor fields); 1800 risks truncating the larger JSON (same failure as pitch-parser fix 2b9d756).
            data = self.llm.chat_json(messages, temperature=0.4, max_tokens=3000)
        except Exception as exc:
            logger.warning(f"narrative synthesis failed: {exc}; using deterministic fallback")
            data = {}

        return self._parse_synthesis(
            data,
            pmf_score=pmf_score,
            sentiment_split=sentiment_split,
            top_objections=top_objections,
            confidence_ceiling=confidence_ceiling,
            speaking_count=speaking_count,
            pos_pct=pos_pct,
            neg_pct=neg_pct,
        )

    def _parse_synthesis(
        self,
        data: dict[str, Any],
        *,
        pmf_score: float,
        sentiment_split: dict[str, float],
        top_objections: list[dict[str, Any]],
        confidence_ceiling: str,
        speaking_count: int,
        pos_pct: float,
        neg_pct: float,
    ) -> SynthesisResult:
        """Extract, validate, and default the raw LLM synthesis dict into a typed result.

        `data` is `{}` when the LLM call failed — every field falls back deterministically.
        """
        narrative = str(data.get("narrative", "")).strip() or self._fallback_narrative(
            pmf_score, sentiment_split, top_objections
        )
        headline = str(data.get("headline", "")).strip() or f"PMF score {pmf_score}/10"
        gaps = [str(g).strip() for g in data.get("messaging_gaps", []) if str(g).strip()]

        # Decision brief fields
        verdict = str(data.get("verdict", self.DEFAULT_VERDICT)).strip()
        if verdict not in self.VALID_VERDICTS:
            verdict = self.DEFAULT_VERDICT

        verdict_reason = str(data.get("verdict_reason", "")).strip()
        if not verdict_reason:
            verdict_reason = self._fallback_verdict_reason(pmf_score, sentiment_split)

        next_action = str(data.get("next_action", "")).strip()
        if not next_action:
            next_action = self._fallback_next_action(top_objections)

        # Clamp confidence to ceiling
        valid_confidences = {"low": 0, "med": 1, "high": 2}
        ceiling_rank = valid_confidences.get(confidence_ceiling, 2)
        llm_confidence = str(data.get("confidence", "low")).strip()
        if llm_confidence not in valid_confidences:
            llm_confidence = "low"
        llm_rank = valid_confidences[llm_confidence]
        confidence = llm_confidence if llm_rank <= ceiling_rank else confidence_ceiling

        confidence_reason = str(data.get("confidence_reason", "")).strip()
        if not confidence_reason:
            confidence_reason = f"{speaking_count} agents spoke; pos={pos_pct:.0f}% neg={neg_pct:.0f}%"

        # Merge objections_enriched into top_objections by category
        enriched_map: dict[str, dict[str, str]] = {}
        for item in data.get("objections_enriched", []):
            cat = str(item.get("category", "")).strip()
            if cat:
                enriched_map[cat] = {
                    "real_test": str(item.get("real_test", "")).strip(),
                    "kill_criteria": str(item.get("kill_criteria", "")).strip(),
                    "suggested_fix": str(item.get("suggested_fix", "")).strip(),
                }

        merged_objections = []
        for obj in top_objections:
            cat = obj["category"]
            enrichment = enriched_map.get(cat, {})
            merged_objections.append({
                **obj,
                "real_test": enrichment.get("real_test", ""),
                "kill_criteria": enrichment.get("kill_criteria", ""),
                "suggested_fix": enrichment.get("suggested_fix", ""),
            })

        path_forward = _parse_path_forward(data.get("path_forward"))
        if next_action and not path_forward.get("this_week"):
            path_forward["this_week"] = next_action

        return SynthesisResult(
            headline=headline,
            narrative=narrative,
            messaging_gaps=gaps,
            verdict=verdict,
            verdict_reason=verdict_reason,
            next_action=next_action,
            confidence=confidence,
            confidence_reason=confidence_reason,
            objections=merged_objections,
            what_working=_parse_str_list(data.get("what_working"), limit=3),
            hidden_risks=_parse_hidden_risks(data.get("hidden_risks")),
            path_forward=path_forward,
        )

    @staticmethod
    def _fallback_narrative(
        pmf_score: float,
        sentiment_split: dict[str, float],
        top_objections: list[dict[str, Any]],
    ) -> str:
        obj_str = (
            ", ".join(o["category"] for o in top_objections[:3]) or "no clear objections"
        )
        return (
            f"PMF score: {pmf_score}/10. Sentiment is "
            f"{sentiment_split['positive']:.0f}% positive, "
            f"{sentiment_split['negative']:.0f}% negative. "
            f"Top concerns from the swarm: {obj_str}."
        )

    @staticmethod
    def _fallback_verdict_reason(
        pmf_score: float,
        sentiment_split: dict[str, float],
    ) -> str:
        pos = sentiment_split.get("positive", 0.0)
        neg = sentiment_split.get("negative", 0.0)
        return f"PMF {pmf_score}/10; {pos:.0f}% positive, {neg:.0f}% negative — positioning needs work."[:120]

    @staticmethod
    def _fallback_next_action(top_objections: list[dict[str, Any]]) -> str:
        if top_objections:
            top_cat = top_objections[0]["category"]
            return f"Rewrite the pitch to answer '{top_cat}' in its first line, then re-run to see if it drops."[:160]
        return "Sharpen the first line to name who has the problem and what it costs them, then re-run."[:160]


# --- Investor swarm reporter ---

_INVESTOR_NARRATIVE_SYSTEM = """You are a seasoned early-stage investor and ex-founder advising on fundability. Synthesize the swarm of investor reactions into a sharp 2-3 paragraph narrative, and produce a fundability decision brief.

Be direct. This is decision stress-testing against patterns from real investor
behavior — NOT a prediction of whether you'll raise. Lead with the strongest
signal. Cite the specific objections and the pass reasons.

`silent_share_pct` is the share of investors who passed without engaging, and
`why_they_scrolled_past` clusters why they passed. A high pass rate or one
dominant pass reason (e.g. "market too small") should weigh heavily on the
verdict and next_action — not just the questions from those who engaged.

Narrative format:
- Paragraph 1: the strongest fundability signal (1-3 sentences).
- Paragraph 2: the partner-meeting objections + missing proof points that matter most.
- Paragraph 3: the one fix to make before the next investor call.

Plain prose. No headers, no bullet points. Under 250 words.

Decision brief rules:
- verdict: one of "fundable" | "sharpen_story" | "wrong_stage" | "not_fundable"
  * fundable: strong signal — clear thesis fit, proof points, would get meetings
  * sharpen_story: real interest but the narrative/proof has gaps to close first
  * wrong_stage: the substance is there but it's too early/late for this raise framing
  * not_fundable: fundamental gap (market, team, or model) — rethink before raising
- verdict_reason: one blunt line under 120 chars — the single decisive factor
- next_action: the single most important move before the next investor call, under 160 chars
- confidence: "low" | "med" | "high" — how much weight to put on this signal
- confidence_reason: one line (e.g. "only 12 investors engaged; split read")
- objections_enriched: for each top objection, provide:
  * category: exact category string from top_objections
  * real_test: the proof point or data to gather that answers this objection, under 160 chars
  * kill_criteria: "if you can't show X, this raise stalls at this objection", under 160 chars
  * suggested_fix: concrete deck/story fix, under 160 chars"""

# Investor pass-reason categories -> founder-facing label + implication.
_INVESTOR_IGNORE_LABELS = {
    "thesis_mismatch": "not our thesis / stage",
    "market_too_small": "market too small",
    "team_risk": "team risk",
    "no_moat": "no defensibility",
    "crowded": "crowded space",
    "traction_thin": "too early / no proof",
}
_INVESTOR_IGNORE_IMPLICATIONS = {
    "thesis_mismatch": "Targeting mismatch — you're pitching the wrong funds. Build a list that matches your stage and sector.",
    "market_too_small": "TAM gap — investors don't see venture-scale return. Reframe the market or the expansion path.",
    "team_risk": "Team gap — founder-market-fit isn't landing. Lead with why you're the team to win this.",
    "no_moat": "Defensibility gap — you read as easily copied. Make the moat (data, network, distribution) explicit.",
    "crowded": "Differentiation gap — you read as me-too. Sharpen the wedge that makes you inevitable.",
    "traction_thin": "Proof gap — nothing to underwrite yet. Get a sharper traction or pilot signal before raising.",
}


class InvestorReporter(RoastReporter):
    """Fundability brief: partner questions, missing proof, pass reasons, the one fix."""

    NARRATIVE_SYSTEM = _INVESTOR_NARRATIVE_SYSTEM
    VALID_VERDICTS = {"fundable", "sharpen_story", "wrong_stage", "not_fundable"}
    DEFAULT_VERDICT = "sharpen_story"
    VERDICT_ENUM_HINT = "fundable | sharpen_story | wrong_stage | not_fundable"
    IGNORE_LABELS = _INVESTOR_IGNORE_LABELS
    IGNORE_IMPLICATIONS = _INVESTOR_IGNORE_IMPLICATIONS

    @staticmethod
    def _fallback_verdict_reason(
        pmf_score: float,
        sentiment_split: dict[str, float],
    ) -> str:
        pos = sentiment_split.get("positive", 0.0)
        neg = sentiment_split.get("negative", 0.0)
        return f"Fundability {pmf_score}/10; {pos:.0f}% would-meet, {neg:.0f}% hard-pass — story needs work."[:120]

    @staticmethod
    def _fallback_next_action(top_objections: list[dict[str, Any]]) -> str:
        if top_objections:
            top_cat = top_objections[0]["category"]
            return f"Build the proof point that answers '{top_cat}' before your next investor call."[:160]
        return "Tighten the deck around traction and market before the next investor call."[:160]


# --- Launch swarm reporter ---

_LAUNCH_NARRATIVE_SYSTEM = """You are a launch strategist and startup advisor. Synthesize the swarm of community member reactions into a sharp 2-3 paragraph narrative for the founder, and produce a launch decision brief.

Be direct. This is launch decision stress-testing — surface what communities will say,
ask, misunderstand, and debate when this product goes live. NOT a prediction. Lead
with the strongest signal. Cite the specific objections, confusions, and community
dynamics.

`silent_share_pct` is the share who scrolled past without engaging, and
`why_they_scrolled_past` clusters why. High scroll-past or one dominant ignore
reason (e.g. "couldn't tell what it does") should weigh heavily on the verdict
and next_action — not just the loud reactions.

Narrative format:
- Paragraph 1: the strongest launch signal — what communities will latch onto, positively or negatively.
- Paragraph 2: the top objections, confusions, or questions likely to dominate the thread.
- Paragraph 3: the single positioning or copy fix that would most improve the launch outcome.

Plain prose. No headers, no bullet points. Under 250 words.

Decision brief rules:
- verdict: one of "go" | "sharpen" | "hold"
  * go: strong community signal, clear positioning, launch-ready — ship it
  * sharpen: real interest but positioning/copy has gaps to close before launch
  * hold: fundamental clarity or differentiation problem — rework before launching
- verdict_reason: one blunt line under 120 chars — the single decisive factor
- next_action: the single most important move before going live, under 160 chars
- confidence: "low" | "med" | "high" — how much weight to put on this signal
- confidence_reason: one line (e.g. "only 11 community members spoke; mixed read")
- objections_enriched: for each top objection, provide:
  * category: exact category string from top_objections
  * real_test: exact question to post in a community thread to test this, under 160 chars
  * kill_criteria: "if N/5 community responses say X, fix this before launch", under 160 chars
  * suggested_fix: concrete copy or positioning fix, under 160 chars"""

# Launch ignore-reason categories -> founder-facing label + implication.
_LAUNCH_IGNORE_LABELS = {
    "unclear_value": "couldn't tell what it does",
    "seen_before": "looks like every other tool",
    "not_my_community": "not for me / wrong audience",
    "dont_care": "not a real problem for me",
    "launch_fatigue": "launch fatigue — I'm numb to it",
    "wrong_timing": "maybe later, not now",
}
_LAUNCH_IGNORE_IMPLICATIONS = {
    "unclear_value": "Clarity gap — community members can't parse the value from your copy. Rewrite the one-liner to lead with the concrete outcome, not the feature.",
    "seen_before": "Differentiation gap — you read as a me-too. Make the specific wedge that sets you apart the headline of the launch post.",
    "not_my_community": "Audience mismatch — you're launching in the wrong community or the copy speaks to the wrong person. Tighten who the product is for.",
    "dont_care": "Weak pain signal — this reads as a nice-to-have, not a must-have. Re-anchor on the specific, costly problem you solve.",
    "launch_fatigue": "Hype fatigue — too many similar launches. Lead with a concrete proof point or outcome, not marketing copy.",
    "wrong_timing": "Timing mismatch — community doesn't feel urgency. Surface the trigger event or inflection point that makes this urgent now.",
}

_LAUNCH_BRIEF_SYSTEM = """You are a launch strategist. Based on the launch swarm reactions, produce a structured launch brief for the founder.

Output strict JSON with these keys:
{
  "questions":    ["<question communities will ask in the launch thread>", ...],  // 3-5 items
  "confusion":    ["<what will be misread, misunderstood, or misinterpreted>", ...],  // 2-4 items
  "risks":        ["<launch risk: timing, framing, defensibility, community fit>", ...],  // 2-4 items
  "themes":       ["<discussion theme likely to dominate the thread>", ...],  // 2-4 items
  "playbook":     [{"trigger": "<the objection or question>", "response": "<how to respond>"}, ...],  // 3-5 items
  "next_actions": ["<concrete move before going live>", ...]  // 3-5 items
}

Be specific to this product and these community reactions — no generic advice.
Respond with JSON only. No prose, no markdown fences."""

_EMPTY_LAUNCH_BRIEF: dict[str, Any] = {
    "questions": [],
    "confusion": [],
    "risks": [],
    "themes": [],
    "playbook": [],
    "next_actions": [],
}


def _coerce_launch_brief(data: dict[str, Any]) -> dict[str, Any]:
    """Validate and defensively coerce a launch_brief dict. Never raises."""
    def _str_list(val: Any) -> list[str]:
        if not isinstance(val, list):
            return []
        return [str(v).strip() for v in val if str(v).strip()]

    def _playbook_list(val: Any) -> list[dict[str, str]]:
        if not isinstance(val, list):
            return []
        out = []
        for item in val:
            if isinstance(item, dict):
                trigger = str(item.get("trigger", "")).strip()
                response = str(item.get("response", "")).strip()
                if trigger or response:
                    out.append({"trigger": trigger, "response": response})
        return out

    return {
        "questions": _str_list(data.get("questions")),
        "confusion": _str_list(data.get("confusion")),
        "risks": _str_list(data.get("risks")),
        "themes": _str_list(data.get("themes")),
        "playbook": _playbook_list(data.get("playbook")),
        "next_actions": _str_list(data.get("next_actions")),
    }


class LaunchReporter(RoastReporter):
    """Launch stress-test brief: community questions, confusion, risks, themes, playbook."""

    NARRATIVE_SYSTEM = _LAUNCH_NARRATIVE_SYSTEM
    VALID_VERDICTS = {"go", "sharpen", "hold"}
    DEFAULT_VERDICT = "sharpen"
    VERDICT_ENUM_HINT = "go | sharpen | hold"
    IGNORE_LABELS = _LAUNCH_IGNORE_LABELS
    IGNORE_IMPLICATIONS = _LAUNCH_IGNORE_IMPLICATIONS

    def report(self, pitch: ParsedPitch, reactions: list[AgentReaction]) -> RoastReport:
        """Run the base report, then synthesize the launch_brief and attach it."""
        sentiment_split = _compute_sentiment_split(reactions)
        action_split = _compute_action_split(reactions)
        top_objections = _compute_top_objections(reactions)
        icp_fit = _compute_icp_fit(reactions)
        pmf_score = _compute_pmf_score(sentiment_split, action_split, icp_fit)
        quoted = _pick_quoted_reactions(reactions)
        ignore_reasons, silent_share_pct = _compute_ignore_reasons(
            reactions, self.IGNORE_LABELS, self.IGNORE_IMPLICATIONS
        )

        synth = self._synthesize(
            pitch, sentiment_split, action_split, top_objections, icp_fit, pmf_score, quoted, reactions,
            ignore_reasons, silent_share_pct,
        )

        launch_brief = self._synthesize_launch_brief(
            pitch, reactions, quoted, top_objections, ignore_reasons, silent_share_pct
        )

        report = RoastReport(
            pmf_score=pmf_score,
            headline=synth.headline,
            sentiment_split=sentiment_split,
            action_split=action_split,
            top_objections=synth.objections,
            icp_fit=icp_fit,
            messaging_gaps=synth.messaging_gaps,
            narrative=synth.narrative,
            quoted_reactions=quoted,
            verdict=synth.verdict,
            verdict_reason=synth.verdict_reason,
            next_action=synth.next_action,
            confidence=synth.confidence,
            confidence_reason=synth.confidence_reason,
            **synth.advisor_fields(),
            ignore_reasons=ignore_reasons,
            silent_share_pct=silent_share_pct,
            launch_brief=launch_brief,
        )
        return _attach_pmf_index(report)

    def _synthesize_launch_brief(
        self,
        pitch: ParsedPitch,
        reactions: list[AgentReaction],
        quoted: list[dict[str, Any]],
        top_objections: list[dict[str, Any]],
        ignore_reasons: list[dict[str, Any]],
        silent_share_pct: float,
    ) -> dict[str, Any]:
        """One synth-tier LLM call to produce the launch_brief. Defensive: never raises."""
        payload = {
            "launch": {
                "one_liner": pitch.one_liner,
                "problem": pitch.problem,
                "solution": pitch.solution,
                "pricing": pitch.pricing,
                "channels": pitch.channels,
            },
            "top_objections": [
                {"category": o["category"], "count": o["count"], "example": o["example_quote"]}
                for o in top_objections[:5]
            ],
            "representative_reactions": [
                {"name": q["name"], "tone": q["tone"], "segment": q["segment"], "text": q["text"][:280]}
                for q in quoted[:8]
            ],
            "silent_share_pct": silent_share_pct,
            "why_they_scrolled_past": [
                {"reason": ir["label"], "share_pct": ir["share_pct"], "example": ir["example"]}
                for ir in ignore_reasons
            ],
        }
        messages = [
            {"role": "system", "content": _LAUNCH_BRIEF_SYSTEM},
            {
                "role": "user",
                "content": f"LAUNCH SWARM DATA:\n{payload}\n\nReturn JSON only.",
            },
        ]
        try:
            data = self.llm.chat_json(messages, temperature=0.4, max_tokens=1200)
            return _coerce_launch_brief(data)
        except Exception as exc:
            logger.warning(f"launch_brief synthesis failed: {exc}; returning empty brief")
            return dict(_EMPTY_LAUNCH_BRIEF)

    @staticmethod
    def _fallback_verdict_reason(
        pmf_score: float,
        sentiment_split: dict[str, float],
    ) -> str:
        pos = sentiment_split.get("positive", 0.0)
        neg = sentiment_split.get("negative", 0.0)
        return f"Launch score {pmf_score}/10; {pos:.0f}% positive, {neg:.0f}% dismissive — sharpen before shipping."[:120]

    @staticmethod
    def _fallback_next_action(top_objections: list[dict[str, Any]]) -> str:
        if top_objections:
            top_cat = top_objections[0]["category"]
            return f"Fix '{top_cat}' in your launch copy — it's the top reason communities will scroll past."[:160]
        return "Rewrite your one-liner to clearly state the outcome, not the feature, before going live."[:160]
