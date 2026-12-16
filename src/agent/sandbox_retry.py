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


MAX_FEEDBACK_CHARS = 4000
MAX_LISTED_TESTS = 20
MAX_TEST_ID_CHARS = 120


def describe_failure(report: SandboxReport) -> str:
    """What the failing run said, for the prompt. The output was produced by code we do not control: the caller must
    present it as untrusted data. (It is already redacted by the sandbox.)"""
    reproduction = report.reproduction
    if report.status != "regression" and reproduction is not None:
        summary, run = f"reproduction test: {reproduction.summary}", reproduction.after
    else:
        summary, run = f"repository tests: {report.summary}", report.after
    lines = [summary]
    failed = run.failed if run else ()
    if failed:
        lines.append("failing tests:")
        lines += [f"- {test_id[:MAX_TEST_ID_CHARS]}" for test_id in failed[:MAX_LISTED_TESTS]]
        if len(failed) > MAX_LISTED_TESTS:
            lines.append(f"- ... and {len(failed) - MAX_LISTED_TESTS} more")
    head = "\n".join(lines) + "\nend of the test output:\n"
    output = run.output_tail if run else ""
    room = max(MAX_FEEDBACK_CHARS - len(head), 0)
    return head + (output[-room:] if room else "")


# Verdicts a second patch may be kept with, weakest first.
_GOOD = ("no_regression", "partly_fixed", "fixes_failing_tests")


def is_improvement(first: SandboxReport, second: SandboxReport) -> bool:
    """True only if the second run is good on its own and gives up nothing the first run had shown."""
    if second.commit_sha != first.commit_sha or second.status not in _GOOD:
        return False
    if first.status in _GOOD and _GOOD.index(second.status) < _GOOD.index(first.status):
        return False
    if first.reproduction is not None and first.reproduction.status.startswith("reproduced_"):
        return second.reproduction is not None and second.reproduction.status == "reproduced_and_fixed"
    return True
