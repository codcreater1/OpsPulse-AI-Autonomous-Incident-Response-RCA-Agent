"""One more attempt after the sandbox shows a patch does not work: when it runs, what the model sees, what is kept."""

import pytest

from src.agent.sandbox_retry import worth_retrying
from src.config import Settings
from src.integrations.sandbox import ReproductionReport, SandboxReport, SandboxRun


def test_the_retry_is_off_unless_asked_for(monkeypatch):
    monkeypatch.delenv("SANDBOX_RETRY_ENABLED", raising=False)
    assert Settings().sandbox_retry_enabled is False


def test_the_retry_can_be_switched_on(monkeypatch):
    monkeypatch.setenv("SANDBOX_RETRY_ENABLED", "true")
    assert Settings().sandbox_retry_enabled is True


def run(code, text="", failed=()):
    return SandboxRun(code, text, tuple(failed))


def report(status, reproduction=None, sha="abc123", after=None):
    rep = ReproductionReport(reproduction, f"reproduction {reproduction}") if reproduction else None
    return SandboxReport(status, f"summary {status}", sha, run(0), after or run(1), rep)


# ------------------------------------------------------------------ when another attempt is worth making


@pytest.mark.parametrize(
    "first",
    [
        report("regression"),
        report("no_regression", "reproduced_not_fixed"),
        report("partly_fixed", "reproduced_not_fixed"),
    ],
)
def test_a_patch_shown_not_to_work_is_retried(first):
    assert worth_retrying(first) is True


@pytest.mark.parametrize(
    "first",
    [
        report("fixes_failing_tests"),
        report("fixes_failing_tests", "reproduced_and_fixed"),
        report("no_regression"),
        report("no_regression", "not_reproduced"),
        report("no_regression", "fails_for_another_reason"),
        report("still_failing"),  # the same tests failed before the patch: nothing to learn from them
        report("timeout"),
        report("error"),
        report("unavailable"),
    ],
)
def test_nothing_else_is_retried(first):
    assert worth_retrying(first) is False
