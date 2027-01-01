# @scry.entry
# id: code.test-dashboard-preview~7dcc9ce1
# kind: code
# status: active
# weight: 0.85
# tags: ["topic:dashboard", "dashboard", "topic:tests", "tests",
#        "preview", "mock-serving", "_resolve_mocks_dir",
#        "_safe_mocks_path", "scope:reflect-mcp"]
# summary: >
#   Unit tests for the dashboard /preview/{project}/{path:path} routes.
#   Covers: _resolve_mocks_dir (reflection, linked-project, bad name,
#   missing dir), _safe_mocks_path (normal, traversal, encoded traversal,
#   symlink outside, missing), /preview/{project}/ index page (listing,
#   empty, unauthenticated), /preview/{project}/{path} file serving
#   (index.html, relative asset, trailing-slash redirect, path traversal
#   refused, dotfile refused, unauthenticated redirect, unknown project
#   404). Also: preview route, mock serving, path traversal guard,
#   _resolve_mocks_dir, _safe_mocks_path, test_dashboard_preview.
# rationale: >
#   Without these tests the traversal guard and auth gate can silently
#   regress, exposing files outside the mocks directory to logged-in
#   (or logged-out) users.
# applies: >
#   adding preview routes, debugging mock serving, verifying path traversal
#   guards, testing _resolve_mocks_dir, reviewing auth on static routes
# seeded_questions:
#   - "test dashboard preview route"
#   - "test path traversal guard preview"
#   - "test _resolve_mocks_dir"
#   - "_safe_mocks_path test symlink outside"
#   - "test mock serving index.html"
# @scry.entry.end
"""Tests for the dashboard /preview/{project}/{path:path} route.

Run: cd /mnt/ext/reflection && uv run pytest \
       agent/runtime/tests/test_dashboard_preview.py -v
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


# ---------------------------------------------------------------------------
# Minimal project-tree fixture
# ---------------------------------------------------------------------------

def _make_project(tmp: Path) -> Path:
    (tmp / "agent" / "runtime" / "tracks" / "main" / "inbox").mkdir(
        parents=True
    )
    (tmp / "agent" / "secrets").mkdir(parents=True)
    return tmp


def _write_mock(mocks_dir: Path, name: str, content: str = "<html>mock</html>") -> Path:
    d = mocks_dir / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(content)
    return d


# ---------------------------------------------------------------------------
# _resolve_mocks_dir
# ---------------------------------------------------------------------------

class TestResolveMocksDir:
    @pytest.fixture(autouse=True)
    def _patch(self, tmp_path, monkeypatch):
        self._root = _make_project(tmp_path)
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "ROOT", self._root)
        monkeypatch.setattr(app, "RUNTIME", self._root / "agent" / "runtime")
        self._app = app

    def test_reflection_returns_own_mocks(self):
        mocks = self._root / "agent" / "design" / "mocks"
        mocks.mkdir(parents=True)
        result = self._app._resolve_mocks_dir("reflection")
        assert result == mocks

    def test_reflection_missing_mocks_returns_none(self):
        # mocks dir does not exist
        result = self._app._resolve_mocks_dir("reflection")
        assert result is None

    def test_linked_project_found(self):
        proj = self._root / "agent" / "projects" / "iris"
        mocks = proj / "agent" / "design" / "mocks"
        mocks.mkdir(parents=True)
        result = self._app._resolve_mocks_dir("iris")
        assert result == mocks

    def test_linked_project_no_mocks_returns_none(self):
        proj = self._root / "agent" / "projects" / "iris"
        proj.mkdir(parents=True)
        result = self._app._resolve_mocks_dir("iris")
        assert result is None

    def test_unknown_project_returns_none(self):
        result = self._app._resolve_mocks_dir("nonexistent-project")
        assert result is None

    def test_bad_name_with_slash_returns_none(self):
        result = self._app._resolve_mocks_dir("../etc")
        assert result is None

    def test_bad_name_with_null_returns_none(self):
        result = self._app._resolve_mocks_dir("proj\x00name")
        assert result is None


# ---------------------------------------------------------------------------
# _safe_mocks_path
# ---------------------------------------------------------------------------

class TestSafeMocksPath:
    @pytest.fixture(autouse=True)
    def _setup(self, tmp_path):
        self._mocks = tmp_path / "mocks"
        self._mocks.mkdir()
        import agent.dashboard.app as app
        self._app = app

    def test_normal_file(self):
        (self._mocks / "demo").mkdir()
        (self._mocks / "demo" / "index.html").write_text("x")
        result = self._app._safe_mocks_path(self._mocks, "demo/index.html")
        assert result == (self._mocks / "demo" / "index.html").resolve()

    def test_mocks_dir_itself(self):
        result = self._app._safe_mocks_path(self._mocks, "")
        assert result == self._mocks.resolve()

    def test_traversal_refused(self):
        result = self._app._safe_mocks_path(self._mocks, "../outside.txt")
        assert result is None

    def test_traversal_deep_refused(self):
        result = self._app._safe_mocks_path(self._mocks, "a/../../etc/passwd")
        assert result is None

    def test_symlink_outside_refused(self, tmp_path):
        outside = tmp_path / "outside"
        outside.write_text("secret")
        link = self._mocks / "escape"
        link.symlink_to(outside)
        result = self._app._safe_mocks_path(self._mocks, "escape")
        assert result is None

    def test_nested_file_inside_ok(self):
        sub = self._mocks / "a" / "b"
        sub.mkdir(parents=True)
        (sub / "style.css").write_text("body{}")
        result = self._app._safe_mocks_path(self._mocks, "a/b/style.css")
        assert result == (sub / "style.css").resolve()


# ---------------------------------------------------------------------------
# /preview/{project}/ — index listing
# ---------------------------------------------------------------------------

_LOCAL_HOST = "127.0.0.1:8790"
_LOCAL_HEADERS = {"Host": _LOCAL_HOST}


class TestPreviewIndex:
    @pytest.fixture(autouse=True)
    def _patch(self, tmp_path, monkeypatch):
        self._root = _make_project(tmp_path)
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "ROOT", self._root)
        monkeypatch.setattr(app, "RUNTIME", self._root / "agent" / "runtime")
        monkeypatch.setattr(app, "_LOCAL_MODE", True)
        monkeypatch.setattr(app, "_LOCAL_PORT", 8790)
        self._app = app

    def _client(self, follow: bool = True):
        from fastapi.testclient import TestClient
        return TestClient(self._app.app, raise_server_exceptions=True,
                          follow_redirects=follow)

    def _get(self, url: str, follow: bool = True):
        return self._client(follow).get(url, headers=_LOCAL_HEADERS)

    def test_unknown_project_returns_404(self):
        resp = self._get("/preview/nosuchproject/")
        assert resp.status_code == 404

    def test_index_lists_mock_dirs(self):
        mocks = self._root / "agent" / "design" / "mocks"
        _write_mock(mocks, "channels-page")
        _write_mock(mocks, "track-avatars")
        resp = self._get("/preview/reflection/")
        assert resp.status_code == 200
        assert "channels-page" in resp.text
        assert "track-avatars" in resp.text

    def test_index_empty_state(self):
        mocks = self._root / "agent" / "design" / "mocks"
        mocks.mkdir(parents=True)
        resp = self._get("/preview/reflection/")
        assert resp.status_code == 200
        assert "No mocks found" in resp.text

    def test_no_trailing_slash_redirects(self):
        mocks = self._root / "agent" / "design" / "mocks"
        mocks.mkdir(parents=True)
        resp = self._get("/preview/reflection", follow=False)
        assert resp.status_code == 301
        assert "/preview/reflection/" in resp.headers["location"]


# ---------------------------------------------------------------------------
# /preview/{project}/{path} — file serving
# ---------------------------------------------------------------------------

class TestPreviewServe:
    @pytest.fixture(autouse=True)
    def _patch(self, tmp_path, monkeypatch):
        self._root = _make_project(tmp_path)
        self._mocks = self._root / "agent" / "design" / "mocks"
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "ROOT", self._root)
        monkeypatch.setattr(app, "RUNTIME", self._root / "agent" / "runtime")
        monkeypatch.setattr(app, "_LOCAL_MODE", True)
        monkeypatch.setattr(app, "_LOCAL_PORT", 8790)
        self._app = app

    def _get(self, url: str, follow: bool = True):
        from fastapi.testclient import TestClient
        client = TestClient(self._app.app, raise_server_exceptions=True,
                            follow_redirects=follow)
        return client.get(url, headers=_LOCAL_HEADERS)

    def test_serves_index_html(self):
        _write_mock(self._mocks, "demo", "<html>hello</html>")
        resp = self._get("/preview/reflection/demo/")
        assert resp.status_code == 200
        assert "hello" in resp.text
        assert resp.headers["content-type"].startswith("text/html")

    def test_serves_relative_css_asset(self):
        (self._mocks / "demo").mkdir(parents=True, exist_ok=True)
        (self._mocks / "demo" / "index.html").write_text("<html></html>")
        (self._mocks / "demo" / "style.css").write_text("body{color:red}")
        resp = self._get("/preview/reflection/demo/style.css")
        assert resp.status_code == 200
        assert "color:red" in resp.text
        assert "text/css" in resp.headers["content-type"]

    def test_trailing_slash_redirect(self):
        _write_mock(self._mocks, "demo")
        resp = self._get("/preview/reflection/demo", follow=False)
        assert resp.status_code == 301
        assert "/preview/reflection/demo/" in resp.headers["location"]

    def test_xframe_header_set(self):
        _write_mock(self._mocks, "demo")
        resp = self._get("/preview/reflection/demo/")
        assert resp.headers.get("x-frame-options") == "SAMEORIGIN"

    def test_path_traversal_refused(self):
        # FastAPI/Starlette normalises .. in the URL, so we test the
        # guard function directly rather than through the HTTP client.
        mocks = self._mocks
        mocks.mkdir(parents=True, exist_ok=True)
        result = self._app._safe_mocks_path(mocks, "../agent/secrets/key.txt")
        assert result is None

    def test_explicit_dotdot_segment_refused(self):
        mocks = self._mocks
        mocks.mkdir(parents=True, exist_ok=True)
        result = self._app._safe_mocks_path(mocks, "demo/../../../etc/passwd")
        assert result is None

    def test_dotfile_refused(self):
        (self._mocks / "demo").mkdir(parents=True, exist_ok=True)
        (self._mocks / "demo" / ".htaccess").write_text("deny all")
        resp = self._get("/preview/reflection/demo/.htaccess")
        assert resp.status_code == 404

    def test_unknown_project_returns_404(self):
        resp = self._get("/preview/nosuchproject/demo/")
        assert resp.status_code == 404

    def test_missing_file_returns_404(self):
        self._mocks.mkdir(parents=True, exist_ok=True)
        resp = self._get("/preview/reflection/nonexistent/")
        assert resp.status_code == 404

    def test_unauthenticated_redirects_to_login(self, monkeypatch):
        _write_mock(self._mocks, "demo")
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "_LOCAL_MODE", False)
        from fastapi.testclient import TestClient
        client = TestClient(app.app, raise_server_exceptions=True,
                            follow_redirects=False)
        resp = client.get("/preview/reflection/demo/")
        assert resp.status_code == 303
        assert "/login" in resp.headers["location"]

    def test_folder_without_index_returns_listing(self):
        """A folder with no index.html returns a 200 listing page."""
        d = self._mocks / "absurd-captchas"
        d.mkdir(parents=True, exist_ok=True)
        (d / "v1").mkdir()
        (d / "v1" / "index.html").write_text("<html>v1</html>")
        (d / "v2").mkdir()
        (d / "v2" / "index.html").write_text("<html>v2</html>")
        resp = self._get("/preview/reflection/absurd-captchas/")
        assert resp.status_code == 200
        assert "v1" in resp.text
        assert "v2" in resp.text

    def test_folder_without_index_nested_listing(self):
        """A nested folder with no index.html also gets a listing."""
        outer = self._mocks / "saved-styles"
        outer.mkdir(parents=True, exist_ok=True)
        inner = outer / "sub"
        inner.mkdir()
        (inner / "file.html").write_text("<html>file</html>")
        (inner / "image.png").write_bytes(b"\x89PNG")
        resp = self._get("/preview/reflection/saved-styles/sub/")
        assert resp.status_code == 200
        assert "file.html" in resp.text
        assert "image.png" in resp.text

    def test_folder_listing_contains_parent_link(self):
        """Listing page includes a link back to the parent."""
        d = self._mocks / "dashboard-audit"
        d.mkdir(parents=True, exist_ok=True)
        (d / "v1").mkdir()
        (d / "v1" / "index.html").write_text("<html></html>")
        resp = self._get("/preview/reflection/dashboard-audit/")
        assert resp.status_code == 200
        # Parent link should point to the project index
        assert "/preview/reflection/" in resp.text


# ---------------------------------------------------------------------------
# _mocks_path_to_preview — unit tests for the helper
# ---------------------------------------------------------------------------

class TestMocksPathToPreview:
    def _fn(self):
        import agent.dashboard.app as app
        return app._mocks_path_to_preview

    def test_reflection_mock(self):
        result = self._fn()("agent/design/mocks/track-avatars/index.html")
        assert result == ("reflection", "track-avatars")

    def test_reflection_build_py(self):
        result = self._fn()("agent/design/mocks/dashboard-layout-demo/build.py")
        assert result == ("reflection", "dashboard-layout-demo")

    def test_linked_project_mock(self):
        result = self._fn()(
            "agent/projects/iris/agent/design/mocks/iris-words-tab/index.html"
        )
        assert result == ("iris", "iris-words-tab")

    def test_non_mock_path_returns_none(self):
        result = self._fn()("agent/design/lesson.some-lesson~abc123.md")
        assert result is None

    def test_path_without_trailing_component_returns_none(self):
        # Path ends at the folder level — no filename component → no match
        result = self._fn()("agent/design/mocks/")
        assert result is None

    def test_nested_sub_path_gives_same_folder(self):
        result = self._fn()(
            "agent/design/mocks/dashboard-theme-demo/assets/style.css"
        )
        assert result == ("reflection", "dashboard-theme-demo")


# ---------------------------------------------------------------------------
# /mocks/<scry-id> — permalink redirect route
# ---------------------------------------------------------------------------

class TestMocksPermalink:
    @pytest.fixture(autouse=True)
    def _patch(self, tmp_path, monkeypatch):
        self._root = _make_project(tmp_path)
        self._mocks = self._root / "agent" / "design" / "mocks"
        import agent.dashboard.app as app
        import agent.dashboard.doc_routes as dr
        monkeypatch.setattr(app, "ROOT", self._root)
        monkeypatch.setattr(app, "RUNTIME", self._root / "agent" / "runtime")
        monkeypatch.setattr(app, "_LOCAL_MODE", True)
        monkeypatch.setattr(app, "_LOCAL_PORT", 8790)
        self._app = app
        self._dr = dr

    def _get(self, url: str, follow: bool = False):
        from fastapi.testclient import TestClient
        client = TestClient(self._app.app, raise_server_exceptions=True,
                            follow_redirects=follow)
        return client.get(url, headers=_LOCAL_HEADERS)

    def _stub_scry(self, monkeypatch, scry_id: str, current_path: str | None):
        """Stub _dr._scry_lookup_id to return a fixed doc or None."""
        import agent.dashboard.doc_routes as dr
        doc = ({"id": scry_id, "kind": "internal",
                "status": "active", "summary": "test",
                "current_path": current_path}
               if current_path is not None else None)
        monkeypatch.setattr(dr, "_scry_lookup_id",
                            lambda root, sid: doc if sid == scry_id else None)

    def test_known_mock_redirects_to_preview(self, monkeypatch):
        """Known ID whose file is in a mocks folder → 302 to /preview/."""
        _write_mock(self._mocks, "track-avatars")
        self._stub_scry(
            monkeypatch,
            "internal.track-avatars-mocks~9ce0a94b",
            "agent/design/mocks/track-avatars/index.html",
        )
        resp = self._get("/mocks/internal.track-avatars-mocks~9ce0a94b")
        assert resp.status_code == 302
        assert resp.headers["location"] == "/preview/reflection/track-avatars/"

    def test_sub_path_forwarded(self, monkeypatch):
        """Extra path after the scry ID is appended to the redirect target."""
        _write_mock(self._mocks, "track-avatars")
        self._stub_scry(
            monkeypatch,
            "internal.track-avatars-mocks~9ce0a94b",
            "agent/design/mocks/track-avatars/index.html",
        )
        resp = self._get("/mocks/internal.track-avatars-mocks~9ce0a94b/assets/x.js")
        assert resp.status_code == 302
        assert "/preview/reflection/track-avatars/assets/x.js" in resp.headers["location"]

    def test_unknown_id_returns_404(self, monkeypatch):
        """ID not found in scry → 404 with explanation."""
        import agent.dashboard.doc_routes as dr
        monkeypatch.setattr(dr, "_scry_lookup_id", lambda root, sid: None)
        resp = self._get("/mocks/design.no-such-thing~00000000")
        assert resp.status_code == 404
        assert "design.no-such-thing~00000000" in resp.text

    def test_non_mock_id_returns_404(self, monkeypatch):
        """ID found in scry but file is not in a mocks folder → 404."""
        self._stub_scry(
            monkeypatch,
            "lesson.something~abcd1234",
            "agent/docs/lesson.something~abcd1234.md",
        )
        resp = self._get("/mocks/lesson.something~abcd1234")
        assert resp.status_code == 404
        assert "not under a mock folder" in resp.text
        assert "/preview/reflection/" in resp.text

    def test_unauthenticated_redirects_to_login(self, monkeypatch):
        """Logged-out request is redirected to /login."""
        monkeypatch.setattr(self._app, "_LOCAL_MODE", False)
        from fastapi.testclient import TestClient
        client = TestClient(self._app.app, raise_server_exceptions=True,
                            follow_redirects=False)
        resp = client.get("/mocks/internal.anything~00000000")
        assert resp.status_code == 303
        assert "/login" in resp.headers["location"]

    def test_linked_project_mock_redirects_correctly(self, monkeypatch):
        """Mock in a linked project redirects to /preview/<project>/<folder>/."""
        proj_mocks = self._root / "agent" / "projects" / "iris" / "agent" / "design" / "mocks"
        _write_mock(proj_mocks, "iris-words-tab")
        self._stub_scry(
            monkeypatch,
            "design.iris-words-tab~abc12345",
            "agent/projects/iris/agent/design/mocks/iris-words-tab/index.html",
        )
        resp = self._get("/mocks/design.iris-words-tab~abc12345")
        assert resp.status_code == 302
        assert resp.headers["location"] == "/preview/iris/iris-words-tab/"


# ---------------------------------------------------------------------------
# _mock_scry_id — helper extracts ID from index.html / build.py
# ---------------------------------------------------------------------------

class TestMockScryId:
    def _fn(self):
        import agent.dashboard.app as app
        return app._mock_scry_id

    def test_reads_id_from_index_html(self, tmp_path):
        d = tmp_path / "my-mock"
        d.mkdir()
        (d / "index.html").write_text(
            "<!-- @scry.entry\nid: internal.my-mock~abc12345\n@scry.entry.end -->"
        )
        assert self._fn()(d) == "internal.my-mock~abc12345"

    def test_reads_id_from_build_py(self, tmp_path):
        d = tmp_path / "generated-sheet"
        d.mkdir()
        (d / "build.py").write_text(
            "# @scry.entry\n# id: internal.generated-sheet~deadbeef\n# @scry.entry.end\n"
        )
        assert self._fn()(d) == "internal.generated-sheet~deadbeef"

    def test_no_marker_returns_none(self, tmp_path):
        d = tmp_path / "unmarked"
        d.mkdir()
        (d / "index.html").write_text("<html>no marker here</html>")
        assert self._fn()(d) is None

    def test_no_index_or_build_returns_none(self, tmp_path):
        d = tmp_path / "empty-folder"
        d.mkdir()
        assert self._fn()(d) is None

    def test_index_html_takes_priority_over_build_py(self, tmp_path):
        d = tmp_path / "both"
        d.mkdir()
        (d / "index.html").write_text(
            "<!-- @scry.entry\nid: internal.from-index~00000001\n@scry.entry.end -->"
        )
        (d / "build.py").write_text(
            "# @scry.entry\n# id: internal.from-build~00000002\n"
        )
        assert self._fn()(d) == "internal.from-index~00000001"
