"""One more attempt after the sandbox shows a patch does not work: when it runs, what the model sees, what is kept."""

import pytest

from src.config import Settings


def test_the_retry_is_off_unless_asked_for(monkeypatch):
    monkeypatch.delenv("SANDBOX_RETRY_ENABLED", raising=False)
    assert Settings().sandbox_retry_enabled is False


def test_the_retry_can_be_switched_on(monkeypatch):
    monkeypatch.setenv("SANDBOX_RETRY_ENABLED", "true")
    assert Settings().sandbox_retry_enabled is True
