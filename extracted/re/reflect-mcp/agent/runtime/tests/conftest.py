# <!-- @scry.entry
# id: code.runtime-tests-conftest~62abaf57
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:testing", "testing", "topic:dashboard", "dashboard", "scope:reflect-worker"]
# summary: >
#   Fixtures for agent/runtime/tests. The dashboard tests there read the
#   legacy pages, so every test without the browser marker sees no built UI
#   bundle, whatever is in agent/dashboard/ui_dist. Also: ui_dist, React
#   shell served to a legacy page test, test_channels_page_empty fails in a
#   worktree, land builds the bundle after a rebase.
# rationale: >
#   reflect-land builds the bundle in a worktree when its rebase changes
#   dashboard-ui/, and 11 legacy page tests then failed under the land lock.
# applies: >
#   a legacy dashboard page test failing only in one checkout, writing a
#   React test under agent/runtime/tests
# seeded_questions:
#   - "Why does test_channels_page_empty fail only in my worktree?"
#   - "ui_dist breaks runtime tests"
# @scry.entry.end -->
"""The runtime tests' dashboard pages are the legacy ones."""
from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _no_ui_bundle(request, monkeypatch, tmp_path_factory):
    """Point the React gate at a directory that is not there.  A test that
    wants a bundle sets ``ui_gate.GATE.dist`` itself, or is browser-marked."""
    if request.node.get_closest_marker("browser"):
        return
    try:
        from agent.dashboard import ui_gate
    except ImportError:  # no fastapi: no dashboard test runs
        return
    absent = tmp_path_factory.getbasetemp() / "no-ui-bundle"
    monkeypatch.setattr(ui_gate.GATE, "dist", absent)
