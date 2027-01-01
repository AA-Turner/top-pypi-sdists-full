# @scry.entry
# id: code.test-dashboard-mock-preview-button~f5509ed1
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:mocks", "mocks", "topic:preview", "preview", "scope:tests", "tests"]
# summary: >
#   Tests for the dashboard file view's "View Live Preview" button: any file
#   or folder under agent/design/mocks/<name>/ (reflection or a linked
#   project) links to /preview/<project>/<name>/..., whatever its scry kind;
#   non-mock files get no button. Also: _mock_live_preview_url,
#   _mock_preview_button, _MOCKS_PATH_RE, live-preview-btn, mock preview
#   link, /fs mock button, Open preview banner replaced.
# rationale: >
#   The old "Open preview" banner never showed for marked mocks and built
#   /preview/<mock>/<file>/; these tests pin the corrected URL mapping.
# applies: changing the /fs file view, changing the /preview route, editing _MOCKS_PATH_RE, adding mock tooling
# seeded_questions:
#   - "Why doesn't the mock file view show a preview button?"
#   - "mock View Live Preview button URL"
#   - "How does a file path map to its /preview URL?"
# @scry.entry.end
"""Tests for the "View Live Preview" button on mock files in /fs.

Any file or folder under agent/design/mocks/<name>/ (reflection's own,
or a linked project's) shows a primary button linking to the mock's
/preview URL, whatever the file's scry kind. Other files show none.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

_LOCAL_HEADERS = {"Host": "127.0.0.1:8790"}

_MARKED_MOCK = """<!-- @scry.entry
id: design.dashboard-theme-demo~9c96ad1f
kind: design
status: active
summary: theme demo
@scry.entry.end -->
<html><body>demo</body></html>
"""


# ---------------------------------------------------------------- URL helper

class TestMockLivePreviewUrl:
    def _url(self, path: str):
        import agent.dashboard.app as app
        return app._mock_live_preview_url(path)

    def test_reflection_mock_index(self):
        assert (self._url("agent/design/mocks/dashboard-theme-demo/index.html")
                == "/preview/reflection/dashboard-theme-demo/")

    def test_reflection_mock_folder(self):
        assert (self._url("agent/design/mocks/dashboard-theme-demo/")
                == "/preview/reflection/dashboard-theme-demo/")

    def test_nested_file(self):
        assert (self._url("agent/design/mocks/theme-demo/pages/a.html")
                == "/preview/reflection/theme-demo/pages/a.html")

    def test_nested_folder_index(self):
        assert (self._url("agent/design/mocks/theme-demo/pages/index.html")
                == "/preview/reflection/theme-demo/pages/")

    def test_linked_project_mock(self):
        assert (self._url(
            "agent/projects/iris/agent/design/mocks/iris-words-tab/index.html")
            == "/preview/iris/iris-words-tab/")

    def test_linked_project_nested_file(self):
        assert (self._url(
            "agent/projects/iris/agent/design/mocks/words/css/app.css")
            == "/preview/iris/words/css/app.css")

    def test_standalone_acp_checkout(self):
        assert (self._url(
            "/home/u/.acp/projects/iris/agent/design/mocks/words/index.html")
            == "/preview/iris/words/")

    def test_file_in_mocks_root(self):
        assert (self._url("agent/design/mocks/README.md")
                == "/preview/reflection/README.md")

    def test_non_mock_path(self):
        assert self._url("agent/design/reflection.md") is None
        assert self._url("agent/dashboard/app.py") is None
        assert self._url("tests/agent/design/mocks/x/index.html") is None

    def test_mocks_root_itself(self):
        assert self._url("agent/design/mocks") is None

    def test_permalink_helper_unchanged(self):
        import agent.dashboard.app as app
        f = app._mocks_path_to_preview
        assert f("agent/design/mocks/a/index.html") == ("reflection", "a")
        assert f("agent/projects/iris/agent/design/mocks/b/x.css") == ("iris", "b")
        assert f("agent/design/mocks/") is None
        assert f("agent/design/lesson.x~abc.md") is None


# ---------------------------------------------------------------- /fs route

class TestFsLivePreviewButton:
    @pytest.fixture(autouse=True)
    def _patch(self, tmp_path, monkeypatch):
        root = tmp_path / "root"
        (root / "agent" / "runtime" / "tracks" / "main" / "inbox").mkdir(
            parents=True)
        (root / "agent" / "secrets").mkdir(parents=True)
        self._root = root
        import agent.dashboard.app as app
        import agent.dashboard.doc_routes as dr
        monkeypatch.setattr(app, "ROOT", root)
        monkeypatch.setattr(app, "RUNTIME", root / "agent" / "runtime")
        monkeypatch.setattr(app, "_LOCAL_MODE", True)
        monkeypatch.setattr(app, "_LOCAL_PORT", 8790)
        monkeypatch.setattr(dr, "_scry_lookup_id", lambda r, sid: None)
        self._app = app

        mock = root / "agent" / "design" / "mocks" / "dashboard-theme-demo"
        mock.mkdir(parents=True)
        (mock / "index.html").write_text(_MARKED_MOCK)
        (mock / "pages").mkdir()
        (mock / "pages" / "a.html").write_text("<p>a</p>")
        (root / "agent" / "design" / "plain.md").write_text("# plain\n")

        # Linked project: agent/projects/iris -> standalone repo elsewhere
        proj = tmp_path / "iris"
        pmock = proj / "agent" / "design" / "mocks" / "words"
        pmock.mkdir(parents=True)
        (pmock / "index.html").write_text("<p>words</p>")
        (root / "agent" / "projects").mkdir(parents=True)
        (root / "agent" / "projects" / "iris").symlink_to(proj)

    def _get(self, url: str):
        from fastapi.testclient import TestClient
        client = TestClient(self._app.app, raise_server_exceptions=True,
                            follow_redirects=False)
        return client.get(url, headers=_LOCAL_HEADERS)

    def _button_href(self, html: str) -> str | None:
        import re
        m = re.search(r'<a class="live-preview-btn" href="([^"]+)">', html)
        return m.group(1) if m else None

    def test_marked_design_mock_shows_button(self):
        resp = self._get("/fs/agent/design/mocks/dashboard-theme-demo/index.html")
        assert resp.status_code == 200
        assert "View Live Preview" in resp.text
        assert (self._button_href(resp.text)
                == "/preview/reflection/dashboard-theme-demo/")
        assert "Open preview" not in resp.text

    def test_button_uses_lucide_svg_icon(self):
        resp = self._get("/fs/agent/design/mocks/dashboard-theme-demo/index.html")
        start = resp.text.index('<a class="live-preview-btn"')
        chunk = resp.text[start:resp.text.index("</a>", start)]
        assert '<svg class="i"' in chunk

    def test_nested_file_links_to_file(self):
        resp = self._get("/fs/agent/design/mocks/dashboard-theme-demo/pages/a.html")
        assert (self._button_href(resp.text)
                == "/preview/reflection/dashboard-theme-demo/pages/a.html")

    def test_mock_folder_links_to_index(self):
        resp = self._get("/fs/agent/design/mocks/dashboard-theme-demo")
        assert resp.status_code == 200
        assert (self._button_href(resp.text)
                == "/preview/reflection/dashboard-theme-demo/")

    def test_project_repo_mock(self):
        resp = self._get("/fs/agent/projects/iris/agent/design/mocks/words/index.html")
        assert resp.status_code == 200
        assert self._button_href(resp.text) == "/preview/iris/words/"

    def test_non_mock_file_has_no_button(self):
        resp = self._get("/fs/agent/design/plain.md")
        assert resp.status_code == 200
        assert "live-preview-btn" not in resp.text.split("<style", 1)[0] + \
            resp.text.split("</style>")[-1]
        assert "View Live Preview" not in resp.text

    def test_button_target_serves(self):
        href = self._button_href(
            self._get("/fs/agent/design/mocks/dashboard-theme-demo/index.html").text)
        resp = self._get(href)
        assert resp.status_code == 200
        assert "demo" in resp.text
