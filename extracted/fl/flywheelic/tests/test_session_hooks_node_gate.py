"""Tests for ``node_gate``, the run/fail/skip decision behind the session-guard tests.

These never need ``node`` and never skip: the environment is passed in, not patched.
"""

from __future__ import annotations

from test_session_hooks import node_gate


def test_node_present_runs() -> None:
    assert node_gate("/usr/bin/node", {}) == "run"
    assert node_gate("/usr/bin/node", {"GITHUB_ACTIONS": "true"}) == "run"


def test_node_absent_outside_ci_skips() -> None:
    assert node_gate(None, {}) == "skip"
    assert node_gate(None, {"CI": "false"}) == "skip"


def test_node_absent_in_ci_fails() -> None:
    assert node_gate(None, {"GITHUB_ACTIONS": "true"}) == "fail"
    assert node_gate(None, {"CI": "true"}) == "fail"
