"""Decisions around the optional second attempt after a sandboxed test run. Pure functions: no I/O, no model calls."""

from __future__ import annotations

from src.integrations.sandbox import SandboxReport


def worth_retrying(report: SandboxReport) -> bool:
    """Only when the run shows the patch itself does not work. A timeout, a broken image or tests that already failed
    say nothing about the patch, and another attempt would be a guess paid for with a model call."""
    if report.status == "regression":
        return True
    reproduction = report.reproduction
    return reproduction is not None and reproduction.status == "reproduced_not_fixed"
