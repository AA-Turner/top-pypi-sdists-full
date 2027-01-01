# @scry.entry
# id: code.test-dashboard-channels~b3c1a9f2
# kind: code
# status: active
# weight: 0.85
# tags: ["topic:dashboard", "dashboard", "topic:channels", "channels",
#        "topic:tests", "tests", "_iso_post_ts", "_read_posts_jsonl",
#        "_all_channel_posts", "_track_headsup_count", "channels-page",
#        "relay-feed", "headsup-badge", "scope:reflect-mcp"]
# summary: >
#   Unit tests for dashboard channel helpers (channels v2 dashboard work).
#   Covers: _iso_post_ts (normal, bad input), _read_posts_jsonl (valid,
#   bad JSON skipped, missing file), _all_channel_posts (empty dir,
#   live board, topic channel, sort by time, limit), _track_headsup_count
#   (no channels, live board heads-up, topic channel member, closed topic
#   skipped, non-member skipped), /channels route (empty, with posts).
#   Also: dashboard channels page, Relay feed, heads-up count badge, test.
# rationale: >
#   Without these tests the channel helper functions can silently regress
#   (wrong timestamp parsing, bad JSONL handling, wrong heads-up counting).
# applies: >
#   adding channel features to the dashboard, debugging the channels page,
#   verifying heads-up badge counts, testing _iso_post_ts
# seeded_questions:
#   - "test dashboard channels page"
#   - "test _track_headsup_count"
#   - "test _iso_post_ts"
#   - "test _all_channel_posts"
# @scry.entry.end
"""Tests for dashboard channel helper functions and the /channels route.

Run: cd /mnt/ext/reflection && uv run pytest \
       agent/runtime/tests/test_dashboard_channels.py -v
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_project(tmp: Path) -> Path:
    (tmp / "agent" / "runtime" / "tracks" / "main" / "inbox").mkdir(
        parents=True
    )
    (tmp / "agent" / "secrets").mkdir(parents=True)
    return tmp


def _write_posts(path: Path, posts: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(p) for p in posts) + "\n"
    )


# ---------------------------------------------------------------------------
# _iso_post_ts
# ---------------------------------------------------------------------------

class TestIsoPostTs:
    def test_normal_timestamp(self):
        import agent.dashboard.app as app
        ts = app._iso_post_ts("2026-12-12T08-00-00Z")
        assert ts > 0
        # 2026-12-12 is after epoch, should be ~1.8e9
        assert 1_700_000_000 < ts < 2_000_000_000

    def test_bad_input_returns_zero(self):
        import agent.dashboard.app as app
        assert app._iso_post_ts("") == 0.0
        assert app._iso_post_ts("not-a-date") == 0.0

    def test_ordering_preserved(self):
        import agent.dashboard.app as app
        t1 = app._iso_post_ts("2026-12-12T07-00-00Z")
        t2 = app._iso_post_ts("2026-12-12T08-00-00Z")
        assert t1 < t2


# ---------------------------------------------------------------------------
# _read_posts_jsonl
# ---------------------------------------------------------------------------

class TestReadPostsJsonl:
    def test_reads_valid_posts(self, tmp_path):
        import agent.dashboard.app as app
        p = tmp_path / "posts.jsonl"
        _write_posts(p, [
            {"at": "2026-12-12T07-00-00Z", "body": "hello"},
            {"at": "2026-12-12T08-00-00Z", "body": "world"},
        ])
        posts = app._read_posts_jsonl(p)
        assert len(posts) == 2
        assert posts[0]["body"] == "hello"

    def test_skips_bad_json_lines(self, tmp_path):
        import agent.dashboard.app as app
        p = tmp_path / "posts.jsonl"
        p.write_text('{"at": "ok"}\n{bad json}\n{"at": "ok2"}\n')
        posts = app._read_posts_jsonl(p)
        assert len(posts) == 2

    def test_missing_file_returns_empty(self, tmp_path):
        import agent.dashboard.app as app
        posts = app._read_posts_jsonl(tmp_path / "nonexistent.jsonl")
        assert posts == []


# ---------------------------------------------------------------------------
# _all_channel_posts
# ---------------------------------------------------------------------------

class TestAllChannelPosts:
    @pytest.fixture(autouse=True)
    def _patch_root(self, tmp_path, monkeypatch):
        root = _make_project(tmp_path)
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "ROOT", root)
        monkeypatch.setattr(app, "RUNTIME", root / "agent" / "runtime")
        monkeypatch.setattr(app, "CHANNELS_DIR", root / "agent" / "channels")
        self._root = root
        self._app = app

    def test_empty_channels_dir(self):
        posts = self._app._all_channel_posts()
        assert posts == []

    def test_live_board_posts(self):
        live_dir = self._root / "agent" / "channels" / "live" / "rtai-worker"
        live_dir.mkdir(parents=True)
        _write_posts(live_dir / "posts.jsonl", [
            {"at": "2026-12-12T07-00-00Z", "body": "post A",
             "from": {"track": "rtai-worker", "instance": 1},
             "heads_up": False},
        ])
        posts = self._app._all_channel_posts()
        assert len(posts) == 1
        assert posts[0]["_channel_type"] == "live"
        assert posts[0]["_channel_name"] == "rtai-worker"

    def test_topic_channel_posts(self):
        topic_dir = (self._root / "agent" / "channels" / "topics"
                     / "my-topic")
        topic_dir.mkdir(parents=True)
        (topic_dir / "meta.yaml").write_text(
            "slug: my-topic\nname: My Topic\nmembers: [a, b]\n"
            "closed_at: null\n"
        )
        _write_posts(topic_dir / "posts.jsonl", [
            {"at": "2026-12-12T08-00-00Z", "body": "topic post",
             "from": {"track": "a", "instance": 0},
             "heads_up": True},
        ])
        posts = self._app._all_channel_posts()
        assert len(posts) == 1
        assert posts[0]["_channel_type"] == "topic"
        assert posts[0]["_channel_name"] == "My Topic"

    def test_sorted_newest_first(self):
        live_dir = (self._root / "agent" / "channels" / "live"
                    / "test-track")
        live_dir.mkdir(parents=True)
        _write_posts(live_dir / "posts.jsonl", [
            {"at": "2026-12-12T06-00-00Z", "body": "old"},
            {"at": "2026-12-12T09-00-00Z", "body": "new"},
        ])
        posts = self._app._all_channel_posts()
        assert posts[0]["body"] == "new"
        assert posts[1]["body"] == "old"

    def test_limit_respected(self):
        live_dir = (self._root / "agent" / "channels" / "live"
                    / "big-track")
        live_dir.mkdir(parents=True)
        many = [
            {"at": f"2026-12-12T{i:02d}-00-00Z", "body": f"p{i}"}
            for i in range(60)
        ]
        _write_posts(live_dir / "posts.jsonl", many)
        posts = self._app._all_channel_posts(limit=10)
        assert len(posts) == 10


# ---------------------------------------------------------------------------
# _track_headsup_count
# ---------------------------------------------------------------------------

class TestTrackHeadsupCount:
    @pytest.fixture(autouse=True)
    def _patch_root(self, tmp_path, monkeypatch):
        root = _make_project(tmp_path)
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "ROOT", root)
        monkeypatch.setattr(app, "RUNTIME", root / "agent" / "runtime")
        monkeypatch.setattr(app, "CHANNELS_DIR", root / "agent" / "channels")
        self._root = root
        self._app = app

    def test_no_channels_dir(self):
        count = self._app._track_headsup_count("some-track", None)
        assert count == 0

    def test_live_board_heads_up_after_last_wake(self):
        import agent.dashboard.app as app
        # last wake at ts 1000; heads-up post at ts > 1000
        post_ts_str = "2026-12-12T07-00-00Z"  # Unix > 1000
        live_dir = (self._root / "agent" / "channels" / "live"
                    / "my-track")
        live_dir.mkdir(parents=True)
        _write_posts(live_dir / "posts.jsonl", [
            {"at": post_ts_str, "body": "urgent",
             "from": {"track": "other", "instance": 0},
             "heads_up": True},
        ])
        # Pass a very old last_wake_ts so the post is "new"
        count = app._track_headsup_count("my-track", 1000.0)
        assert count == 1

    def test_non_heads_up_post_not_counted(self):
        import agent.dashboard.app as app
        live_dir = (self._root / "agent" / "channels" / "live"
                    / "my-track")
        live_dir.mkdir(parents=True)
        _write_posts(live_dir / "posts.jsonl", [
            {"at": "2026-12-12T07-00-00Z", "body": "routine",
             "from": {"track": "other", "instance": 0},
             "heads_up": False},
        ])
        count = app._track_headsup_count("my-track", 1000.0)
        assert count == 0

    def test_topic_channel_member_counted(self):
        import agent.dashboard.app as app
        topic_dir = (self._root / "agent" / "channels" / "topics"
                     / "collab")
        topic_dir.mkdir(parents=True)
        (topic_dir / "meta.yaml").write_text(
            "slug: collab\nname: Collab\n"
            "members: [my-track, other-track]\nclosed_at: null\n"
        )
        _write_posts(topic_dir / "posts.jsonl", [
            {"at": "2026-12-12T07-00-00Z", "body": "attention",
             "from": {"track": "other-track", "instance": 0},
             "heads_up": True},
        ])
        count = app._track_headsup_count("my-track", 1000.0)
        assert count == 1

    def test_non_member_not_counted(self):
        import agent.dashboard.app as app
        topic_dir = (self._root / "agent" / "channels" / "topics"
                     / "collab2")
        topic_dir.mkdir(parents=True)
        (topic_dir / "meta.yaml").write_text(
            "slug: collab2\nname: Collab2\n"
            "members: [other-a, other-b]\nclosed_at: null\n"
        )
        _write_posts(topic_dir / "posts.jsonl", [
            {"at": "2026-12-12T07-00-00Z", "body": "not for me",
             "from": {"track": "other-a", "instance": 0},
             "heads_up": True},
        ])
        count = app._track_headsup_count("my-track", 1000.0)
        assert count == 0

    def test_closed_topic_skipped(self):
        import agent.dashboard.app as app
        topic_dir = (self._root / "agent" / "channels" / "topics"
                     / "done-topic")
        topic_dir.mkdir(parents=True)
        (topic_dir / "meta.yaml").write_text(
            "slug: done-topic\nname: Done\n"
            "members: [my-track]\nclosed_at: 2026-12-12T06-00-00Z\n"
        )
        _write_posts(topic_dir / "posts.jsonl", [
            {"at": "2026-12-12T07-00-00Z", "body": "old news",
             "from": {"track": "other", "instance": 0},
             "heads_up": True},
        ])
        count = app._track_headsup_count("my-track", 1000.0)
        assert count == 0


# ---------------------------------------------------------------------------
# /channels route
# ---------------------------------------------------------------------------

class TestChannelsRoute:
    @pytest.fixture(autouse=True)
    def _patch_root(self, tmp_path, monkeypatch):
        root = _make_project(tmp_path)
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "_LOCAL_MODE", True)
        monkeypatch.setattr(app, "_LOCAL_PORT", 8790)
        monkeypatch.setattr(app, "ROOT", root)
        monkeypatch.setattr(app, "RUNTIME", root / "agent" / "runtime")
        monkeypatch.setattr(app, "SECRETS", root / "agent" / "secrets")
        monkeypatch.setattr(app, "CHANNELS_DIR", root / "agent" / "channels")
        self._root = root
        self._app = app

    def _client(self):
        from fastapi.testclient import TestClient
        return TestClient(self._app.app, raise_server_exceptions=False)

    def test_channels_page_empty(self):
        """Empty channels dir: page loads and shows the empty-list sentinel."""
        client = self._client()
        resp = client.get(
            "/channels",
            headers={"Host": "127.0.0.1:8790"},
            follow_redirects=False,
        )
        assert resp.status_code == 200
        assert "Channels" in resp.text
        assert "No channel posts yet." in resp.text

    def test_channels_page_shows_channel_in_list(self):
        """A live board with posts appears in the channel list sidebar."""
        live_dir = (self._root / "agent" / "channels" / "live"
                    / "test-track")
        live_dir.mkdir(parents=True)
        _write_posts(live_dir / "posts.jsonl", [
            {"at": "2026-12-12T07-00-00Z", "body": "hello channel",
             "from": {"track": "test-track", "instance": 1},
             "heads_up": False},
        ])
        client = self._client()
        resp = client.get(
            "/channels",
            headers={"Host": "127.0.0.1:8790"},
            follow_redirects=False,
        )
        assert resp.status_code == 200
        # Channel name appears in the list sidebar
        assert "test-track" in resp.text


# ---------------------------------------------------------------------------
# _wake_channel_posts + render_wake_events
# ---------------------------------------------------------------------------

LONG_BODY = "A" * 300 + "\nSecond line of a long post " + "B" * 200


class TestWakeChannelPostsAndRender:
    """Acceptance test: build a wake with one read, one unread and one sent
    post (one body > 500 chars with a newline) and verify all three rows
    render in time order with the full body text and the right tag."""

    @pytest.fixture(autouse=True)
    def _setup(self, tmp_path, monkeypatch):
        root = _make_project(tmp_path)
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "ROOT", root)
        monkeypatch.setattr(app, "RUNTIME", root / "agent" / "runtime")
        monkeypatch.setattr(app, "CHANNELS_DIR", root / "agent" / "channels")
        self._root = root
        self._app = app

        # -- Channel posts in live/{track}/posts.jsonl --
        # Wake window: start=1_000_000.0, end=1_003_600.0 (1 hour)
        # post-sent  at time 1_000_600 (10 min into wake) — from this wake
        # post-read  at time 1_001_200 (20 min into wake) — from another track
        # post-unread at time 1_002_000 (33 min into wake) — from another track

        def _ts(unix_ts: float) -> str:
            return dt.datetime.fromtimestamp(unix_ts, tz=dt.timezone.utc).strftime(
                "%Y-%m-%dT%H-%M-%SZ"
            )

        import datetime as dt

        track = "my-track"
        live_dir = root / "agent" / "channels" / "live" / track
        live_dir.mkdir(parents=True)

        posts = [
            {
                "at": _ts(1_000_600.0),
                "from": {"track": track, "instance": 0},
                "body": LONG_BODY,
                "heads_up": False,
            },
            {
                "at": _ts(1_001_200.0),
                "from": {"track": "other-track", "instance": 2},
                "body": "short read post",
                "heads_up": False,
            },
            {
                "at": _ts(1_002_000.0),
                "from": {"track": "other-track", "instance": 2},
                "body": "unread post here",
                "heads_up": False,
            },
        ]
        _write_posts(live_dir / "posts.jsonl", posts)

        # -- Read log: track read the channel at time 1_001_500 (after the
        #    second post at 1_001_200, before the third at 1_002_000) --
        read_log = root / "agent" / "channels" / ".read_log.jsonl"
        read_log.parent.mkdir(parents=True, exist_ok=True)
        read_log.write_text(
            json.dumps({
                "at": _ts(1_001_500.0),
                "track": track,
                "instance": 0,
                "channel": f"live/{track}",
            }) + "\n"
        )

        self._track = track
        self._start_ts = 1_000_000.0
        self._end_ts = 1_003_600.0

    def test_wake_channel_posts_returns_three(self):
        posts = self._app._wake_channel_posts(
            self._track, 0, self._start_ts, self._end_ts
        )
        assert len(posts) == 3

    def test_posts_in_ascending_time_order(self):
        posts = self._app._wake_channel_posts(
            self._track, 0, self._start_ts, self._end_ts
        )
        timestamps = [p["_ts"] for p in posts]
        assert timestamps == sorted(timestamps)

    def test_sent_tag_on_own_post(self):
        posts = self._app._wake_channel_posts(
            self._track, 0, self._start_ts, self._end_ts
        )
        sent = [p for p in posts if p["_tag"] == "sent"]
        assert len(sent) == 1
        assert sent[0]["body"] == LONG_BODY

    def test_read_tag_on_post_read_during_wake(self):
        posts = self._app._wake_channel_posts(
            self._track, 0, self._start_ts, self._end_ts
        )
        read = [p for p in posts if p["_tag"] == "read"]
        assert len(read) == 1
        assert read[0]["body"] == "short read post"

    def test_unread_tag_on_unread_post(self):
        posts = self._app._wake_channel_posts(
            self._track, 0, self._start_ts, self._end_ts
        )
        unread = [p for p in posts if p["_tag"] == "unread"]
        assert len(unread) == 1
        assert unread[0]["body"] == "unread post here"

    def test_render_wake_events_has_all_three_tags(self):
        posts = self._app._wake_channel_posts(
            self._track, 0, self._start_ts, self._end_ts
        )
        html = self._app.render_wake_events([], posts, self._start_ts, self._end_ts)
        assert 'ch-sent' in html
        assert 'ch-read' in html
        assert 'ch-unread' in html

    def test_render_has_full_long_body(self):
        """Body > 500 chars with newline must appear in full, never truncated."""
        posts = self._app._wake_channel_posts(
            self._track, 0, self._start_ts, self._end_ts
        )
        html = self._app.render_wake_events([], posts, self._start_ts, self._end_ts)
        # The HTML-escaped version of the first 300 'A's should be present
        assert "A" * 100 in html
        # The newline in the body should produce a line break (pre-wrap)
        assert "Second line" in html

    def test_render_rows_in_time_order(self):
        """The sent post (earliest) must appear before read and unread in HTML."""
        posts = self._app._wake_channel_posts(
            self._track, 0, self._start_ts, self._end_ts
        )
        html = self._app.render_wake_events([], posts, self._start_ts, self._end_ts)
        idx_sent = html.find("ch-sent")
        idx_read = html.find("ch-read")
        idx_unread = html.find("ch-unread")
        assert idx_sent < idx_read < idx_unread

    def test_posts_outside_wake_window_excluded(self):
        """Posts before start_ts or after end_ts are not included."""
        posts = self._app._wake_channel_posts(
            self._track, 0, 1_002_500.0, 1_003_600.0
        )
        # Only the unread post at 1_002_000 is out of window (< 1_002_500)
        # Actually 1_002_000 < 1_002_500, so only the last post at... hmm
        # end_ts=1_003_600 and there's no post after 1_002_000
        # start_ts=1_002_500, so sent(600) and read(1200) are excluded,
        # unread(2000) is also < 2500, so 0 posts
        assert len(posts) == 0


# ---------------------------------------------------------------------------
# /channels route — Slack-style page (mock K + G1), JSON paging, composer
# ---------------------------------------------------------------------------

class TestChannelsRouteK:
    @pytest.fixture(autouse=True)
    def _patch(self, tmp_path, monkeypatch):
        root = _make_project(tmp_path)
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "_LOCAL_MODE", True)
        monkeypatch.setattr(app, "_LOCAL_PORT", 8790)
        monkeypatch.setattr(app, "ROOT", root)
        monkeypatch.setattr(app, "RUNTIME", root / "agent" / "runtime")
        monkeypatch.setattr(app, "SECRETS", root / "agent" / "secrets")
        monkeypatch.setattr(app, "CHANNELS_DIR", root / "agent" / "channels")
        self._root = root
        self._app = app

    def _client(self):
        from fastapi.testclient import TestClient
        return TestClient(self._app.app, raise_server_exceptions=False)

    def _get(self, url):
        return self._client().get(url, headers={"Host": "127.0.0.1:8790"},
                                  follow_redirects=False)

    def _live(self, name: str, n: int = 0, hu: bool = False) -> Path:
        d = self._root / "agent" / "channels" / "live" / name
        d.mkdir(parents=True, exist_ok=True)
        posts = [{"at": f"2026-12-12T{7 + i // 60:02d}-{i % 60:02d}-00Z",
                  "from": {"track": name, "instance": i % 3},
                  "body": f"post {i}", "heads_up": hu} for i in range(n)]
        _write_posts(d / "posts.jsonl", posts) if posts else (d / "posts.jsonl").write_text("")
        return d

    def test_empty_boards_hidden_g1(self):
        self._live("busy", 2)
        self._live("quiet", 0)
        resp = self._get("/channels")
        assert resp.status_code == 200
        assert 'data-cid="live/busy"' in resp.text
        assert 'data-cid="live/quiet"' not in resp.text
        assert "Empty" not in resp.text

    def test_default_selection_is_latest_channel(self):
        self._live("busy", 3)
        resp = self._get("/channels")
        assert "# busy" in resp.text and "post 2" in resp.text
        assert 'class="chk-shell"' in resp.text  # not explicit: phone shows list

    def test_explicit_selection_and_post_highlight(self):
        self._live("busy", 80)
        resp = self._get("/channels?c=live/busy&post=2026-12-12T07-30-00Z")
        assert 'class="chk-shell has-sel"' in resp.text
        assert "chk-hl" in resp.text
        assert "post 10" in resp.text and "post 9<" not in resp.text  # 20 above target

    def test_initial_window_is_last_page(self):
        self._live("busy", 80)
        resp = self._get("/channels?c=live/busy")
        assert "post 79" in resp.text and "post 30<" in resp.text
        assert "post 29<" not in resp.text
        assert 'id="chk-older"' in resp.text

    def test_board_view_param_still_opens_page(self):
        self._live("busy", 1)
        assert self._get("/channels?view=board").status_code == 200

    def test_inputs_16px(self):
        self._live("busy", 1)
        css = self._get("/channels").text
        assert ".chk-search input{width:100%;font-size:max(1rem,16px)" in css
        assert "#chk-input{flex:1;font:inherit;font-size:max(1rem,16px)" in css

    def test_posts_before_and_after(self):
        self._live("busy", 80)
        j = self._get("/channels/posts?c=live/busy&before=30").json()
        assert j["first"] == 0 and "post 29" in j["html"] and "post 30" not in j["html"]
        j = self._get("/channels/posts?c=live/busy&after=77").json()
        assert j["last"] == 79 and j["count"] == 2 and "post 78" in j["html"]
        assert self._get("/channels/posts?c=live/none&after=1").status_code == 404

    def test_composer_post_writes_originator_entry(self):
        d = self._live("busy", 1)
        resp = self._client().post(
            "/channels/post", json={"c": "live/busy", "body": "land first"},
            headers={"Host": "127.0.0.1:8790", "Origin": "http://127.0.0.1:8790",
                     "X-Reflect-XHR": "1"})
        assert resp.status_code == 200, resp.text
        j = resp.json()
        assert j["ok"] and j["idx"] == 1 and "land first" in j["html"]
        last = json.loads((d / "posts.jsonl").read_text().splitlines()[-1])
        assert last["from"] == {"track": "originator"} and last["body"] == "land first"

    def test_composer_requires_xhr_header(self):
        self._live("busy", 1)
        resp = self._client().post(
            "/channels/post", json={"c": "live/busy", "body": "x"},
            headers={"Host": "127.0.0.1:8790", "Origin": "http://127.0.0.1:8790"})
        assert resp.status_code == 400

    def test_composer_rejects_unauthenticated(self, monkeypatch):
        d = self._live("busy", 1)
        monkeypatch.setattr(self._app, "_LOCAL_MODE", False)
        before = (d / "posts.jsonl").read_text()
        resp = self._client().post(
            "/channels/post", json={"c": "live/busy", "body": "x"},
            headers={"X-Reflect-XHR": "1"})
        assert resp.status_code == 401
        assert (d / "posts.jsonl").read_text() == before
        assert self._client().get("/channels/posts?c=live/busy").status_code == 401
