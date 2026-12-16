"""The second attempt through the real pipeline: what is stored, what the reviewer is asked to approve."""

import pytest

from src.integrations.github import PullRequestResult
from src.integrations.sandbox import SandboxReport, SandboxRun
from src.services import incident_service, remediation_service
from tests.unit.conftest import API_HEADERS
from tests.unit.factories import GOOD_DIFF, incident_payload, make_analysis

SECOND_DIFF = GOOD_DIFF.replace('"missing profile"', '"profile is required"')
FIRST_TEST = {"path": "tests/test_incident.py", "content": "def test_first():\n    assert False"}
EASIER_TEST = {"path": "tests/test_incident.py", "content": "def test_easier():\n    assert True"}


def report(status, output=""):
    return SandboxReport(status, f"summary {status}", "abc", SandboxRun(0, ""), SandboxRun(1, output))


@pytest.fixture
def pipeline(client, fake_llm, source_fetch, set_settings, monkeypatch):
    """`pipeline(reports, retry=True)` submits one incident; the sandbox answers with `reports`, in order."""

    def run(reports, retry=True):
        set_settings(
            enable_github_remediation=True,
            github_token="t",
            require_remediation_approval=True,
            sandbox_enabled=True,
            sandbox_retry_enabled=retry,
        )
        monkeypatch.setattr(
            remediation_service,
            "create_fix_pull_request",
            lambda **kw: PullRequestResult("https://github.com/o/r/pull/1", 1, "b", False),
        )
        queued, calls = list(reports), []

        def fake_sandbox(repo, path, diff, **kwargs):
            calls.append({"diff": diff, **kwargs})
            return queued.pop(0)

        monkeypatch.setattr(incident_service, "run_patch_in_sandbox", fake_sandbox)
        llm = fake_llm(
            [
                {**make_analysis(), "reproduction_test": FIRST_TEST},
                {**make_analysis(diff=SECOND_DIFF), "reproduction_test": EASIER_TEST},
            ]
        )
        body = client.post("/webhook/incident?wait=true", json=incident_payload(), headers=API_HEADERS).json()
        return body, llm, calls

    return run


def test_the_reviewer_is_asked_to_approve_the_second_patch(pipeline):
    body, _llm, calls = pipeline([report("regression", "E   KeyError: 'email'"), report("no_regression")])
    assert body["status"] == "awaiting_approval"
    assert [c["diff"].strip() for c in calls] == [GOOD_DIFF.strip(), SECOND_DIFF.strip()]
    assert "profile is required" in body["suggested_patch"]
    assert body["analysis"]["sandbox"]["status"] == "no_regression"
    assert "second patch" in body["analysis"]["sandbox"]["summary"]


def test_the_model_was_shown_why_the_first_patch_failed(pipeline):
    _, llm, _ = pipeline([report("regression", "E   KeyError: 'email'"), report("no_regression")])
    assert llm.calls == 2
    assert "SANDBOX_OUTPUT" not in llm.prompts[0]
    assert "E   KeyError: 'email'" in llm.prompts[1]


def test_both_runs_use_the_first_reproduction_test(pipeline):
    _, _, calls = pipeline([report("regression"), report("no_regression")])
    assert [c["reproduction"].content for c in calls] == [FIRST_TEST["content"]] * 2


def test_when_the_second_patch_is_no_better_the_incident_is_blocked_as_before(pipeline):
    body, _, calls = pipeline([report("regression"), report("regression")])
    assert len(calls) == 2
    assert body["status"] == "needs_review" and body["pending_approval"] is None
    assert "profile is required" not in body["suggested_patch"]
    assert "no better" in body["analysis"]["sandbox"]["summary"]


def test_with_the_setting_off_there_is_one_model_call_and_one_run(pipeline):
    body, llm, calls = pipeline([report("regression")], retry=False)
    assert llm.calls == 1 and len(calls) == 1
    assert body["status"] == "needs_review"
