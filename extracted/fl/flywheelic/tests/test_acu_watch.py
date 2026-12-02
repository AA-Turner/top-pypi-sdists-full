"""Tests for the hourly ACU watcher (METH-158)."""

from __future__ import annotations

import base64
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import requests
import yaml

from methodology_framework import acu_watch
from methodology_framework.acu_watch import (
    CAP_LABEL,
    SOFT_FLAG_LABEL,
    SOFT_FLAG_RATIO,
    WALL_CLOCK_OVERRUN,
    InFlightStory,
    IssueState,
    discover_in_flight,
    parse_created_at,
    recorded_override,
    resolve_budget,
    run_watch,
)
from methodology_framework.populate_acus import SessionData

REPO_ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 10, 18, 12, 0, tzinfo=UTC)
SESSION_URL = "https://app.devin.ai/sessions/abc123def456"


def _story(*, budget: str | None = None, estimate: str = "8h", key: str = "METH-7") -> str:
    budget_line = f"acu_budget: {budget}\n" if budget is not None else ""
    return (
        f"---\nslug: s\ntitle: S\ntype: feature\nrequirements: []\nestimate: {estimate}\n"
        f"jira_key: {key}\n{budget_line}---\n\n# S\n\n## Post-execution notes\n\n```yaml\n"
        f'agent_session_url: "{SESSION_URL}"\nagent_acus: "pending"\n```\n'
    )


def _in_flight(content: str | None = None, key: str = "METH-7") -> InFlightStory:
    return InFlightStory(
        key=key,
        pr_number=1,
        branch=f"{key}/s",
        head_sha="sha1",
        story_path="docs/stories/s.md",
        content=content if content is not None else _story(key=key),
    )


class FakeJira:
    """Records every write; reads come from a mutable per-key state."""

    def __init__(self, labels: set[str] | None = None, status: str = "In Progress") -> None:
        self.state = IssueState(labels=set(labels or set()), status=status, comments=[])
        self.calls: list[tuple[str, ...]] = []

    def read(self, key: str) -> IssueState:
        return IssueState(set(self.state.labels), self.state.status, list(self.state.comments))

    def add_label(self, key: str, label: str) -> None:
        self.calls.append(("add_label", key, label))
        self.state.labels.add(label)

    def remove_label(self, key: str, label: str) -> None:
        self.calls.append(("remove_label", key, label))
        self.state.labels.discard(label)

    def block(self, key: str) -> None:
        self.calls.append(("block", key))
        self.state.status = "Blocked"

    def comment(self, key: str, text: str, *, mention_lead: bool = False) -> None:
        self.calls.append(("comment", key, text, "lead" if mention_lead else ""))
        self.state.comments.append(text)


def _session(acus: float, created_at: datetime | None = NOW - timedelta(hours=1)) -> Any:
    return lambda _sid: SessionData(acus=acus, status="running", created_at=created_at)


def _run(
    jira: FakeJira,
    story: InFlightStory,
    session: Any,
    *,
    budget: int | None = 20,
    default_content: str | None = None,
    dry_run: bool = False,
) -> list[acu_watch.Action]:
    return run_watch(
        [story],
        jira=jira,
        read_session=session,
        read_default_story=lambda _path: default_content,
        budget_for=lambda _s, _d: (budget, "bindings" if budget else "none"),
        now=NOW,
        dry_run=dry_run,
    )


def test_constants() -> None:
    assert SOFT_FLAG_RATIO == 0.75
    assert WALL_CLOCK_OVERRUN == 3.0


# --- budget resolution ------------------------------------------------------


def _sidecars(root: Path, acus: list[float]) -> None:
    done = root / "done"
    done.mkdir(parents=True)
    merged = (NOW - timedelta(days=5)).isoformat()
    for i, a in enumerate(acus):
        (done / f"s{i}.sidecar.json").write_text(
            json.dumps({"slug": f"s{i}", "agent_acus": a, "outcomes": {"merged_at": merged}}),
            encoding="utf-8",
        )


def test_budget_story_frontmatter_wins(tmp_path: Path) -> None:
    assert resolve_budget(30, 18, tmp_path, NOW) == (30, "story")


def test_budget_bindings_default_next(tmp_path: Path) -> None:
    assert resolve_budget(None, 18, tmp_path, NOW) == (18, "bindings")


def test_budget_cohort_default_next(tmp_path: Path) -> None:
    _sidecars(tmp_path, [10.0] * 25)
    budget, source = resolve_budget(None, None, tmp_path, NOW)
    assert source == "cohort"
    assert budget is not None and budget >= 10


def test_budget_none_when_too_few_stories(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _sidecars(tmp_path, [10.0] * 3)
    caplog.set_level("INFO", logger="methodology_framework.acu_watch")
    assert resolve_budget(None, None, tmp_path, NOW) == (None, "none")
    assert "no budget available" in caplog.text


# --- actions ----------------------------------------------------------------


def test_soft_flag_fires_once() -> None:
    jira = FakeJira()
    _run(jira, _in_flight(), _session(15.0))
    assert ("add_label", "METH-7", SOFT_FLAG_LABEL) in jira.calls
    comments = [c for c in jira.calls if c[0] == "comment"]
    assert comments == [
        (
            "comment",
            "METH-7",
            "ACU watch: 15 of 20 ACUs (75%) — the session continues; review whether it is "
            "grinding or thrashing (pickup spec § 8).",
            "",
        )
    ]
    jira.calls.clear()
    _run(jira, _in_flight(), _session(16.0))
    assert jira.calls == []


@pytest.mark.parametrize("status", ["In Progress", "In Review"])
def test_cap_by_acus(status: str) -> None:
    jira = FakeJira(labels={SOFT_FLAG_LABEL}, status=status)
    jira.state.comments.append("ACU watch: 15 of 20 ACUs (75%) — the session continues")
    _run(jira, _in_flight(), _session(21.0))
    assert ("add_label", "METH-7", CAP_LABEL) in jira.calls
    assert ("block", "METH-7") in jira.calls
    cap = [c for c in jira.calls if c[0] == "comment"][-1]
    assert cap[2].startswith("ACU watch: 21 ACUs against a budget of 20 — Blocked.")
    assert "records acu_budget: <n> with a reason" in cap[2]
    assert cap[3] == "lead"
    jira.calls.clear()
    _run(jira, _in_flight(), _session(22.0))
    assert jira.calls == []


def test_cap_by_wall_clock_eight_hour_estimate_at_25h() -> None:
    jira = FakeJira(status="In Progress")
    _run(jira, _in_flight(), _session(1.0, NOW - timedelta(hours=25)), budget=None)
    assert ("block", "METH-7") in jira.calls
    cap = [c for c in jira.calls if c[0] == "comment"][-1]
    assert cap[2].startswith("ACU watch: 25 h against a 3× estimate of 24 h — Blocked.")


def test_wall_clock_under_the_limit_does_nothing() -> None:
    jira = FakeJira(status="In Progress")
    _run(jira, _in_flight(), _session(1.0, NOW - timedelta(hours=23)), budget=None)
    assert jira.calls == []


def test_wall_clock_does_not_cap_a_ticket_in_review() -> None:
    story = _in_flight(_story(estimate="4h"))
    session = SessionData(acus=1.0, status="running", created_at=NOW - timedelta(hours=13))
    state = IssueState(labels=set(), status="In Review")
    assert acu_watch.evaluate(story, state, session, 20, default_content=None, now=NOW) == []


@pytest.mark.parametrize("status", ["Done", "Blocked"])
def test_wall_clock_ignores_done_and_blocked_tickets(
    status: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("INFO", logger="methodology_framework.acu_watch")
    story = _in_flight(_story(estimate="4h"))
    session = SessionData(acus=1.0, status="running", created_at=NOW - timedelta(hours=13))
    state = IssueState(labels=set(), status=status)
    assert acu_watch.evaluate(story, state, session, 20, default_content=None, now=NOW) == []
    assert f"METH-7: wall-clock check skipped — ticket is {status}" in caplog.text


def test_created_at_absent_skips_wall_clock(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO", logger="methodology_framework.acu_watch")
    jira = FakeJira()
    _run(jira, _in_flight(), _session(1.0, None), budget=None)
    assert jira.calls == []
    assert "wall-clock check skipped" in caplog.text


def test_stale_read_takes_no_action(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO", logger="methodology_framework.acu_watch")
    jira = FakeJira(labels={SOFT_FLAG_LABEL, CAP_LABEL}, status="In Progress")
    jira.state.comments.append("ACU watch: 21 ACUs against a budget of 20 — Blocked.")
    _run(jira, _in_flight(), _session(12.0), default_content=_story(budget="40  # reason"))
    assert jira.calls == []
    assert "stale session read — no action" in caplog.text


def test_resumed_without_override_is_blocked_again() -> None:
    jira = FakeJira(labels={SOFT_FLAG_LABEL, CAP_LABEL}, status="In Progress")
    _run(jira, _in_flight(), _session(21.0), default_content=_story())
    assert ("block", "METH-7") in jira.calls
    assert (
        "comment",
        "METH-7",
        "ACU watch: resumed without a recorded override — Blocked again "
        "(acu_budget on main: absent, consumed: 21)",
        "lead",
    ) in jira.calls
    assert not any(c[0] == "remove_label" for c in jira.calls)


def test_override_at_or_below_consumed_is_blocked_again() -> None:
    jira = FakeJira(labels={SOFT_FLAG_LABEL, CAP_LABEL}, status="In Progress")
    _run(jira, _in_flight(), _session(21.0), default_content=_story(budget="20  # more room"))
    assert ("block", "METH-7") in jira.calls
    assert "acu_budget on main: 20, consumed: 21" in jira.calls[-1][2]


def test_bare_acu_budget_on_main_is_not_an_override() -> None:
    jira = FakeJira(labels={SOFT_FLAG_LABEL, CAP_LABEL}, status="In Progress")
    _run(jira, _in_flight(), _session(21.0), default_content=_story(budget="40"))
    assert ("block", "METH-7") in jira.calls
    assert "acu_budget on main: 40 without a reason, consumed: 21" in jira.calls[-1][2]
    assert not any(c[0] == "remove_label" for c in jira.calls)


def test_session_status_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO", logger="methodology_framework.acu_watch")
    _run(FakeJira(), _in_flight(), _session(1.0))
    assert "METH-7: 1 of 20 ACUs, status=running" in caplog.text


def test_recorded_override_removes_cap_and_keeps_soft_flag() -> None:
    jira = FakeJira(labels={SOFT_FLAG_LABEL, CAP_LABEL}, status="In Progress")
    _run(
        jira,
        _in_flight(),
        _session(21.0),
        default_content=_story(budget="40  # migration fan-out"),
    )
    assert jira.calls == [
        ("remove_label", "METH-7", CAP_LABEL),
        ("comment", "METH-7", "ACU watch: override recorded — budget 40; continuing.", ""),
    ]
    assert SOFT_FLAG_LABEL in jira.state.labels


def test_capped_and_still_blocked_posts_nothing() -> None:
    jira = FakeJira(labels={SOFT_FLAG_LABEL, CAP_LABEL}, status="Blocked")
    _run(jira, _in_flight(), _session(25.0), default_content=_story())
    assert jira.calls == []


def test_dry_run_performs_no_jira_call(capsys: pytest.CaptureFixture[str]) -> None:
    jira = FakeJira()
    actions = _run(jira, _in_flight(), _session(21.0), budget=1, dry_run=True)
    assert jira.calls == []
    assert {a.kind for a in actions} >= {"add_label", "block", "comment"}
    assert "[dry-run]" in capsys.readouterr().out


def test_recorded_override_requires_a_reason() -> None:
    assert recorded_override(_story(budget="40  # bigger fan-out")) == 40
    assert recorded_override(_story(budget="40")) is None
    assert recorded_override(_story()) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (1760788800, datetime(2025, 10, 18, 12, 0, tzinfo=UTC)),
        ("2025-10-18T12:00:00Z", datetime(2025, 10, 18, 12, 0, tzinfo=UTC)),
        (None, None),
        ("not a date", None),
    ],
)
def test_parse_created_at(raw: object, expected: datetime | None) -> None:
    assert parse_created_at(raw) == expected


# --- in-flight set ----------------------------------------------------------


def _contents(text: str) -> dict[str, str]:
    return {"encoding": "base64", "content": base64.b64encode(text.encode()).decode()}


def test_in_flight_set_filters_branch_shape_and_title(tmp_path: Path) -> None:
    stories = tmp_path / "docs" / "stories"
    stories.mkdir(parents=True)
    (stories / "s.md").write_text(_story(key="METH-7"), encoding="utf-8")
    pulls = [
        {"number": 1, "title": "feat: thing (METH-7)", "head": {"ref": "METH-7/s", "sha": "a"}},
        {"number": 2, "title": "feat: other (METH-8)", "head": {"ref": "devin/123-x", "sha": "b"}},
        {"number": 3, "title": "feat: no key", "head": {"ref": "METH-9/s", "sha": "c"}},
        {"number": 4, "title": "chore: (OPS-1)", "head": {"ref": "OPS-1/s", "sha": "d"}},
        {"number": 5, "title": "docs: populate", "head": {"ref": "automated/x", "sha": "e"}},
    ]
    seen: list[str] = []

    def fetch(path: str) -> Any:
        seen.append(path)
        if path.startswith("repos/o/r/pulls"):
            return pulls
        if path == "repos/o/r/contents/docs/stories/s.md?ref=a":
            return _contents(_story(key="METH-7"))
        return None

    found = discover_in_flight(fetch, "o/r", "METH", stories, repo_root=tmp_path)
    assert [(s.key, s.pr_number, s.head_sha) for s in found] == [("METH-7", 1, "a")]
    assert found[0].story_path == "docs/stories/s.md"
    assert "abc123def456" in found[0].content


# --- workflow ---------------------------------------------------------------


def test_workflow_shape() -> None:
    wf = yaml.safe_load((REPO_ROOT / ".github/workflows/acu-watch.yml").read_text())
    on = wf.get("on", wf.get(True))
    assert on["schedule"] == [{"cron": "30 * * * *"}]
    assert "workflow_dispatch" in on
    assert wf["concurrency"]["group"] == "acu-watch"
    assert wf["permissions"] == {"pull-requests": "read", "contents": "read"}
    text = (REPO_ROOT / ".github/workflows/acu-watch.yml").read_text()
    for name in (
        "secrets.DEVIN_ENTERPRISE_ACU_TOKEN",
        "secrets.JIRA_OAUTH_CLIENT_ID",
        "secrets.JIRA_OAUTH_CLIENT_SECRET",
        "vars.DEVIN_ORG_ID",
        "vars.DEVIN_SESSION_API_ROOT",
        "vars.JIRA_CLOUD_ID",
        "vars.JIRA_BASE_URL",
        "secrets.GITHUB_TOKEN",
        "methodology_framework.acu_watch",
    ):
        assert name in text


# --- could-not-tell exits 1 (METH-195) --------------------------------------

_ENV = {"GITHUB_TOKEN": "t", "DEVIN_ENTERPRISE_ACU_TOKEN": "d", "DEVIN_ORG_ID": "o"}


def _main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fetch: Any) -> int:
    stories = tmp_path / "docs" / "stories"
    stories.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(acu_watch, "build_github_fetcher", lambda _token: fetch)
    return acu_watch.main(
        [
            "--repo",
            "o/r",
            "--stories-root",
            str(stories),
            "--project-key",
            "METH",
            "--bindings",
            str(tmp_path / "absent.yml"),
            "--dry-run",
        ],
        environ=_ENV,
    )


def test_main_exits_1_when_the_open_pr_list_is_unreadable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fetch(path: str) -> Any:
        if path == "repos/o/r":
            return {"default_branch": "main"}
        return None

    code = _main(tmp_path, monkeypatch, fetch)
    captured = capsys.readouterr()
    assert code == 1
    assert "::error::could not list open pull requests for o/r" in captured.out + captured.err


def test_empty_open_pr_list_is_nothing_to_do(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fetch(path: str) -> Any:
        return {"default_branch": "main"} if path == "repos/o/r" else []

    assert discover_in_flight(fetch, "o/r", "METH", tmp_path) == []
    assert not [r for r in caplog.records if r.levelname == "WARNING"]
    assert _main(tmp_path, monkeypatch, fetch) == 0
    assert "::error::" not in capsys.readouterr().err


def test_unreadable_open_pr_list_raises() -> None:
    with pytest.raises(acu_watch.WatchInputUnreadable, match="could not list open pull requests"):
        discover_in_flight(lambda _path: None, "o/r", "METH", Path("."))


def _reader(failing: set[str]) -> Any:
    def read(session_id: str) -> SessionData:
        if session_id in failing:
            raise acu_watch.SessionReadFailed(session_id, "HTTP 500", "u", 500)
        return SessionData(acus=19, status="running", created_at=NOW - timedelta(hours=1))

    return read


def test_failed_session_read_is_counted_and_every_readable_story_evaluated() -> None:
    other = _story(key="METH-8").replace("abc123def456", "fff999")
    result = run_watch(
        [_in_flight(), _in_flight(other, key="METH-8")],
        jira=FakeJira(),
        read_session=_reader({"abc123def456"}),
        read_default_story=lambda _path: None,
        budget_for=lambda _s, _d: (20, "bindings"),
        now=NOW,
    )
    assert result.failed_reads == [
        acu_watch.FailedRead(
            "METH-7", "abc123def456", "Devin session abc123def456 could not be read: HTTP 500"
        )
    ]
    assert {a.key for a in result} == {"METH-8"}


def test_missing_session_url_and_missing_session_stay_green() -> None:
    no_url = _story().replace(f'agent_session_url: "{SESSION_URL}"\n', "")
    result = run_watch(
        [_in_flight(no_url), _in_flight(key="METH-8")],
        jira=FakeJira(),
        read_session=lambda _sid: None,
        read_default_story=lambda _path: None,
        budget_for=lambda _s, _d: (20, "bindings"),
        now=NOW,
    )
    assert list(result) == [] and result.failed_reads == []


def test_main_exits_1_after_evaluating_when_a_session_read_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    other = _story(key="METH-8").replace("abc123def456", "fff999")
    stories = [_in_flight(), _in_flight(other, key="METH-8")]
    monkeypatch.setattr(acu_watch, "discover_in_flight", lambda *_a: stories)
    failing = _reader({"abc123def456"})
    monkeypatch.setattr(acu_watch, "read_devin_session", lambda sid, *_a: failing(sid))
    code = _main(tmp_path, monkeypatch, lambda path: {"default_branch": "main"})
    captured = capsys.readouterr()
    assert code == 1
    assert "::error::1 session read(s) failed: METH-7=abc123def456" in captured.err
    assert "[dry-run]" in captured.out and "METH-8" in captured.out


class _Resp:
    def __init__(self, status_code: int, body: Any = None) -> None:
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self._body = body

    def json(self) -> Any:
        if self._body is None:
            raise ValueError("no body")
        return self._body


@pytest.mark.parametrize(
    ("response", "outcome"),
    [
        (_Resp(404), None),
        (_Resp(200, {"acus_consumed": 4.5, "status": "running"}), 4.5),
        (_Resp(500), acu_watch.SessionReadFailed),
        (_Resp(200), acu_watch.SessionReadFailed),
        (_Resp(200, {"status": "running"}), acu_watch.SessionReadFailed),
        (_Resp(403), acu_watch.SessionUnreadableError),
        (_Resp(401), acu_watch.DevinAuthError),
        (requests.ConnectionError("refused"), acu_watch.SessionReadFailed),
    ],
)
def test_read_devin_session_contract(
    monkeypatch: pytest.MonkeyPatch, response: Any, outcome: Any
) -> None:
    def get(*_a: Any, **_k: Any) -> Any:
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(acu_watch.requests, "get", get)
    if isinstance(outcome, type):
        with pytest.raises(outcome):
            acu_watch.read_devin_session("abc", "t", "o")
    else:
        session = acu_watch.read_devin_session("abc", "t", "o")
        assert (session and session.acus) == outcome
