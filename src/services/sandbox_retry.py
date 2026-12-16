"""The optional second attempt: one more patch from the model after the sandbox showed the first one not to work.

It can only improve what the reviewer gets. The second patch passes the same quality gate, is run against the same
tests (including the first attempt's reproduction test, so the model cannot write itself an easier one), and is kept
only if that run is better. In every other case the first patch and its verdict stand, with a note about the attempt.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace
from typing import Any, cast

from src.agent.sandbox_retry import describe_failure, is_improvement, worth_retrying
from src.agent.state import IncidentState
from src.config import settings
from src.integrations.sandbox import SandboxReport

logger = logging.getLogger(__name__)


def second_attempt(
    final: IncidentState,
    first: SandboxReport,
    get_graph: Callable[[], Any],
    run_tests: Callable[[IncidentState], SandboxReport],
    config: Any = None,
) -> tuple[IncidentState, SandboxReport]:
    """Return the state and sandbox report to go on with: the second attempt's if it did better, else the first's."""
    if not settings.sandbox_retry_enabled or not worth_retrying(first):
        return final, first
    spent = sum((a.get("latency_ms") or 0) for a in final["attempts"]) / 1000
    if spent >= settings.max_incident_seconds:
        logger.info("sandbox retry skipped: model time budget exhausted")
        return final, first

    def keep_first(state: IncidentState, note: str) -> tuple[IncidentState, SandboxReport]:
        logger.info("sandbox retry: %s", note)
        return state, replace(first, summary=f"{first.summary}; {note}")

    start = {**final, "sandbox_output": describe_failure(first), "workflow_status": "running"}
    try:
        retried = cast(IncidentState, get_graph().invoke(start, config=config))
    except Exception:  # an optional extra must not fail an incident that already has a result
        logger.exception("sandbox retry crashed")
        return keep_first(final, "a second attempt could not be completed")

    # The model call was made either way, so it shows in the incident's attempt count and usage.
    kept = cast(IncidentState, {**final, "iterations": retried["iterations"], "attempts": retried["attempts"]})
    patch = retried["suggested_patch"]
    if retried["workflow_status"] == "failed" or not retried["quality_gate_passed"] or not patch:
        return keep_first(kept, "a second patch did not pass the quality gate")
    if patch == final["suggested_patch"]:
        return keep_first(kept, "a second attempt proposed the same patch")

    analysis = {**(retried["root_cause_analysis"] or {})}
    analysis["reproduction_test"] = (final["root_cause_analysis"] or {}).get("reproduction_test")
    candidate = cast(IncidentState, {**retried, "root_cause_analysis": analysis, "sandbox_output": None})
    second = run_tests(candidate)
    if not is_improvement(first, second):
        return keep_first(kept, "a second patch did no better in the sandbox")
    logger.info("sandbox retry: second patch kept (%s)", second.status)
    return candidate, replace(second, summary=f"{second.summary} (second patch; the first one failed in the sandbox)")
