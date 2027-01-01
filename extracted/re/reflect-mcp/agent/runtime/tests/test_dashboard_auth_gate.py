# @scry.entry
# id: code.test-dashboard-auth-gate~770c6083
# kind: code
# status: active
# weight: 0.9
# tags: ["topic:dashboard", "dashboard", "topic:security", "security",
#        "topic:auth", "auth", "auth-gate", "scope:reflect-mcp"]
# summary: >
#   Regression test that every dashboard route refuses an anonymous request
#   (303 to /login, or 401) except a short explicit public allowlist
#   (/login, /login/verify, /healthz, the icon routes of
#   agent/dashboard/icons.py, /api/auto-refresh.js, and /api/inbox-reply,
#   which has its own bearer auth). Written after
#   2026-12-13, when a game build was found public through a separate
#   unauthenticated server. Also: anonymous access test, login gate,
#   public route allowlist, unauthenticated route regression.
# rationale: >
#   A new route that forgets authed(req) is publicly reachable over the
#   tunnel; this test fails the moment one is added without being listed
#   as deliberately public.
# applies: >
#   adding a dashboard route, making a route public, reviewing dashboard auth
# seeded_questions:
#   - "Which dashboard routes are public without login?"
#   - "dashboard auth gate regression test"
# @scry.entry.end
import re

import pytest

import agent.dashboard.app as app
from agent.dashboard import icons

# Routes that are public on purpose. Anything else must refuse anonymous.
PUBLIC = {
    ("GET", "/login"), ("POST", "/login"), ("POST", "/login/verify"),
    ("GET", "/healthz"),
    *icons.ROUTES,                     # the dashboard's icon files, no data
    ("GET", "/api/auto-refresh.js"),   # static JS, no data
    ("POST", "/api/inbox-reply"),      # bearer-token auth inside the handler
}
REFUSED = {303, 307, 401, 403, 404, 405}


@pytest.fixture
def anon(monkeypatch):
    monkeypatch.setattr(app, "_LOCAL_MODE", False)
    from fastapi.testclient import TestClient
    return TestClient(app.app, raise_server_exceptions=False,
                      follow_redirects=False)


def test_every_route_refuses_anonymous(anon):
    leaks = []
    for r in app.app.routes:
        path = getattr(r, "path", "")
        methods = getattr(r, "methods", None)
        if not methods:          # websocket routes check auth on accept
            continue
        url = re.sub(r"\{[^}]+\}", "x", path)
        for m in methods - {"HEAD"}:
            if (m, path) in PUBLIC:
                continue
            st = anon.request(m, url).status_code
            if st not in REFUSED:
                leaks.append(f"{m} {path} -> {st}")
    assert not leaks, "routes reachable without login: " + ", ".join(leaks)


def test_every_route_has_a_ui_coverage_class():
    """A route with no class in agent/dashboard/ui_coverage.py fails the
    land that adds it. The fuller check is in
    tests/test_dashboard_ui_gate.py, which a land runs only when it
    names that file; this file is run by every land."""
    from agent.dashboard import ui_coverage
    problems = ui_coverage.classify(app.app).problems
    assert problems == [], "\n".join(problems)

