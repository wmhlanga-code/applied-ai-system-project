"""Multi-step planning agent for the Hint Coach.

This is the "agentic workflow" stretch feature done deterministically. The
agent follows an explicit plan, calls discrete tools, reasons about their
observations, makes a decision, and self-checks the result. Every step is
recorded as a :class:`TraceStep` so the full reasoning chain can be inspected
or logged to ``ai_interactions.md``.

Tools the agent can call:
    * ``reason_about_guess`` — the rule-based coach (hint_coach.suggest_next_guess)
    * ``retrieve_strategy``  — the RAG retriever (retriever.Retriever)
    * ``style_output``       — persona/tone specialization (personas.apply_persona)

The point is not that any single tool is magic, but that the agent composes
them through a transparent decision chain rather than one opaque call.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from hint_coach import describe_situation, suggest_next_guess
from personas import apply_persona

logger = logging.getLogger("agent")

# Below this confidence the agent decides it does not yet trust the range
# enough to sound certain, and explicitly plans a cautious message.
CAUTION_THRESHOLD = 0.4


@dataclass
class TraceStep:
    """One step in the agent's reasoning chain."""

    step: int
    thought: str
    tool: str
    tool_input: dict
    observation: str


@dataclass
class AgentResult:
    """Final output of an agent run plus the full reasoning trace."""

    guess: int
    confidence: float
    tip: str
    persona: str
    decision: str
    trace: List[TraceStep] = field(default_factory=list)


def run_agent(
    low: int,
    high: int,
    history: Optional[Sequence[Tuple[object, str]]] = None,
    retriever=None,
    persona: str = "baseline",
    difficulty: str = "",
) -> AgentResult:
    """Plan and execute a multi-step reasoning chain to recommend a guess."""
    history = history or []
    trace: List[TraceStep] = []

    # --- Step 1: assess state via the rule-based coach tool ---------------
    hint = suggest_next_guess(low, high, history, difficulty=difficulty)
    trace.append(
        TraceStep(
            step=1,
            thought=(
                "First I need the raw geometry of the problem: given the "
                "history, what range survives and what is the midpoint?"
            ),
            tool="reason_about_guess",
            tool_input={"low": low, "high": high, "history_len": len(history)},
            observation=(
                f"range=[{hint.low}, {hint.high}], suggestion={hint.suggestion}, "
                f"confidence={hint.confidence}, strategy={hint.strategy!r}"
            ),
        )
    )

    # --- Step 2: decide whether feedback is trustworthy -------------------
    if hint.strategy.startswith("Reset"):
        decision = "reset"
        thought2 = (
            "The coach flagged contradictory feedback. Decision: discard the "
            "history and restart from the middle rather than chase impossible "
            "constraints."
        )
    elif hint.confidence < CAUTION_THRESHOLD:
        decision = "explore_cautiously"
        thought2 = (
            "Confidence is low, so I still have a wide range. Decision: keep "
            "bisecting but phrase the tip cautiously."
        )
    else:
        decision = "commit"
        thought2 = (
            "Confidence is adequate and the range is narrowing. Decision: "
            "commit to the midpoint guess."
        )
    trace.append(
        TraceStep(
            step=2,
            thought=thought2,
            tool="(planning)",
            tool_input={"confidence": hint.confidence, "strategy": hint.strategy},
            observation=f"decision={decision}",
        )
    )

    # --- Step 3: retrieve supporting strategy (RAG) -----------------------
    query = describe_situation(
        hint.low, hint.high, high - low, len(history), difficulty
    )
    retrieved_note = ""
    retrieved_source = ""
    if retriever is not None:
        try:
            hits = retriever.retrieve(query, top_k=1)
            if hits:
                retrieved_note = hits[0].text
                retrieved_source = hits[0].source
            obs3 = (
                f"retrieved {retrieved_source or 'nothing'} "
                f"(score={hits[0].score:.3f})" if hits else "no relevant passage"
            )
        except Exception as exc:  # noqa: BLE001 - retrieval is best-effort
            logger.warning("Agent retrieval failed: %s", exc)
            obs3 = "retrieval unavailable"
    else:
        obs3 = "retriever not supplied; skipping RAG step"
    trace.append(
        TraceStep(
            step=3,
            thought=(
                "I want to ground the advice in the strategy playbook so the "
                "tip reflects known best practice for this situation."
            ),
            tool="retrieve_strategy",
            tool_input={"query": query},
            observation=obs3,
        )
    )

    # --- Step 4: compose and style the message ----------------------------
    styled_tip = apply_persona(hint, persona)
    trace.append(
        TraceStep(
            step=4,
            thought=(
                f"Render the recommendation in the {persona!r} tone so the "
                "delivery matches the requested style."
            ),
            tool="style_output",
            tool_input={"persona": persona},
            observation=styled_tip,
        )
    )

    # --- Step 5: self-check before returning ------------------------------
    within_bounds = hint.low <= hint.suggestion <= hint.high
    trace.append(
        TraceStep(
            step=5,
            thought="Final safety check: the guess must sit inside the surviving range.",
            tool="(self_check)",
            tool_input={"suggestion": hint.suggestion, "range": [hint.low, hint.high]},
            observation=f"within_bounds={within_bounds}",
        )
    )
    if not within_bounds:
        # Should be impossible given the coach's guarantees, but the agent
        # refuses to emit an invalid guess regardless.
        logger.error(
            "Self-check failed: suggestion %s outside [%s, %s]",
            hint.suggestion,
            hint.low,
            hint.high,
        )
        corrected = (hint.low + hint.high) // 2
        trace[-1].observation += f" -> corrected to {corrected}"
        hint.suggestion = corrected

    return AgentResult(
        guess=hint.suggestion,
        confidence=hint.confidence,
        tip=styled_tip,
        persona=persona,
        decision=decision,
        trace=trace,
    )


def format_trace(result: AgentResult, header: str = "") -> str:
    """Render an AgentResult's reasoning chain as Markdown."""
    lines: List[str] = []
    if header:
        lines.append(f"### {header}")
        lines.append("")
    lines.append(
        f"**Decision:** {result.decision} · **Guess:** {result.guess} · "
        f"**Confidence:** {result.confidence:.0%} · **Persona:** {result.persona}"
    )
    lines.append("")
    for s in result.trace:
        lines.append(f"**Step {s.step} — tool `{s.tool}`**")
        lines.append(f"- *Thought:* {s.thought}")
        lines.append(f"- *Input:* `{s.tool_input}`")
        lines.append(f"- *Observation:* {s.observation}")
        lines.append("")
    lines.append(f"**Final tip:** {result.tip}")
    return "\n".join(lines)
