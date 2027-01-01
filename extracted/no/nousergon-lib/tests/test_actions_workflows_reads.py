"""Checks on GitHub's answers that keep an incomplete read from lowering the minutes counted."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from nousergon_lib import actions_workflows as aw
from tests.test_actions_workflows import BASE, CLOCK, NOW, Clock, FakeGitHub, job, stamp

WINDOW_START = datetime(2030, 3, 3, tzinfo=timezone.utc)
WINDOW_END = datetime(2030, 3, 3, 23, 59, 59, tzinfo=timezone.utc)
RUN_CREATED = stamp(WINDOW_START)
RUN_UPDATED = stamp(WINDOW_START + timedelta(minutes=1))


def run_record(
    key: int,
    *,
    created: str | None = RUN_CREATED,
    status: str = "completed",
    updated_at: str | None = RUN_UPDATED,
) -> dict[str, object]:
    return {
        "id": key,
        "path": ".github/workflows/ci.yml",
        "run_attempt": 1,
        "created_at": created,
        "status": status,
        "updated_at": updated_at,
    }


def runs_page(count: int, keys: list[int]) -> dict[str, object]:
    return {"total_count": count, "workflow_runs": [run_record(key) for key in keys]}


@pytest.mark.parametrize(
    "first_count, second_count, second_items",
    [
        (201, 200, list(range(101, 201))),
        (101, 100, [101]),
    ],
)
def test_all_pages_refuses_pages_reporting_different_counts(
    first_count: int, second_count: int, second_items: list[int]
) -> None:
    pages = [
        runs_page(first_count, list(range(1, 101))),
        runs_page(second_count, second_items),
    ]
    asked: list[str] = []

    def get(path: str) -> object:
        asked.append(path)
        return pages[len(asked) - 1]

    with pytest.raises(aw.ShortRead):
        aw._all_pages(get, "/runs?created=x", aw._runs_page)
    assert len(asked) == 2


def test_all_pages_stops_at_a_short_page_without_asking_for_another() -> None:
    asked: list[str] = []

    def get(path: str) -> object:
        asked.append(path)
        return runs_page(3, [1, 2])

    with pytest.raises(aw.ShortRead):
        aw._all_pages(get, "/runs?created=x", aw._runs_page)
    assert len(asked) == 1


def test_all_pages_stops_when_a_full_page_reaches_the_count() -> None:
    asked: list[str] = []

    def get(path: str) -> object:
        asked.append(path)
        if len(asked) > 1:
            raise AssertionError("asked for another page")
        return runs_page(aw.PER_PAGE, list(range(1, aw.PER_PAGE + 1)))

    found = aw._all_pages(get, "/runs?created=x", aw._runs_page)
    assert len(found) == aw.PER_PAGE
    assert len(asked) == 1


@pytest.mark.parametrize(
    "created",
    [
        stamp(WINDOW_START - timedelta(seconds=1)),
        stamp(WINDOW_END + timedelta(seconds=1)),
        None,
    ],
)
def test_list_runs_refuses_a_run_outside_the_window_or_without_a_time(created: str | None) -> None:
    def get(path: str) -> object:
        del path
        return {"total_count": 1, "workflow_runs": [run_record(1, created=created)]}

    with pytest.raises(aw.ShortRead):
        aw.list_runs(get, "example", "repo", WINDOW_START, WINDOW_END)


def test_list_runs_accepts_runs_exactly_at_each_end_of_the_window() -> None:
    def get(path: str) -> object:
        del path
        return {
            "total_count": 2,
            "workflow_runs": [
                run_record(1, created=stamp(WINDOW_START)),
                run_record(2, created=stamp(WINDOW_END)),
            ],
        }

    runs = aw.list_runs(get, "example", "repo", WINDOW_START, WINDOW_END)
    assert [run.id for run in runs] == [1, 2]


def test_cache_key_is_empty_for_a_run_that_is_not_completed() -> None:
    run = aw.Run.model_validate(run_record(1, status="in_progress"))
    assert aw.cache_key("repo", run) is None


def test_cache_key_is_empty_for_a_run_without_updated_at() -> None:
    run = aw.Run.model_validate(run_record(1, updated_at=None))
    assert aw.cache_key("repo", run) is None


def test_cache_key_names_the_repo_run_attempt_and_update_time() -> None:
    run = aw.Run.model_validate(run_record(1))
    assert aw.cache_key("repo", run) == "repo/1/1/2030-03-03T00:01:00Z"


def test_grade_repo_says_a_public_repository_is_not_measured() -> None:
    figures = aw.WindowFigures(repos={"public-b": aw.RepoFigures(minutes=0)})
    state, text = aw.grade_repo("public-b", figures, {"public-b": False}, 100, None)
    assert state == "unknown"
    assert "public" in text
    assert "not measured" in text


def test_grade_repo_gives_the_reason_for_a_repository_that_could_not_be_read() -> None:
    figures = aw.WindowFigures(unknown={"private-a": "GitHub answered HTTP 500"})
    state, text = aw.grade_repo("private-a", figures, {"private-a": True}, 100, None)
    assert state == "unknown"
    assert "GitHub answered HTTP 500" in text


def test_grade_repo_says_a_repository_missing_from_the_days_figures_was_not_measured() -> None:
    state, text = aw.grade_repo("private-a", aw.WindowFigures(), {"private-a": True}, 100, None)
    assert state == "unknown"
    assert "not measured" in text


def test_unknown_text_names_the_first_repository_and_counts_the_rest() -> None:
    one = aw.WindowFigures(unknown={"private-b": "GitHub answered HTTP 500"})
    text = aw._unknown_text(one)
    assert text.startswith("private-b unknown: GitHub answered HTTP 500")
    assert "more" not in text

    two = aw.WindowFigures(
        repos={"private-a": aw.RepoFigures(minutes=7)},
        unknown={"private-b": "GitHub answered HTTP 500", "private-a": "GitHub answered HTTP 404"},
    )
    text = aw._unknown_text(two)
    assert text.startswith("private-a and 1 more unknown: GitHub answered HTTP 404")
    assert "at least 7 minutes counted" in text


@pytest.mark.parametrize(
    "figures",
    [
        aw.WindowFigures(
            repos={"private-a": aw.RepoFigures(minutes=10)},
            unknown={"private-b": "GitHub answered HTTP 500"},
        ),
        aw.WindowFigures(repos={"private-a": aw.RepoFigures(minutes=10, unfinished_jobs=1)}),
    ],
)
def test_detail_with_a_rate_has_no_dollars_for_a_day_that_is_not_final(figures: aw.WindowFigures) -> None:
    window = aw.Window("day", WINDOW_START, WINDOW_END, NOW, settled=True)
    document = aw.detail(window, figures, 0.5, NOW)
    assert document["complete"] is False
    assert document["total_minutes"] is None
    assert document["total_usd"] is None


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    fake = FakeGitHub()
    monkeypatch.setattr(aw, "_fetch", fake)
    monkeypatch.setattr(aw, "datetime", Clock)
    monkeypatch.setenv("GITHUB_BILLING_TOKEN", "t")
    monkeypatch.delenv("STATE_DIRECTORY", raising=False)
    CLOCK[0] = NOW
    return fake


def measure(*extra: str, now: datetime = NOW) -> dict[str, aw.Measurement]:
    CLOCK[0] = now
    args = aw._parse_args([*BASE, *extra])
    facts = aw.measure(args, now, None)
    return {fact.key: fact for fact in facts}


def test_today_value_is_empty_when_today_was_not_fully_read(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    documents: dict[str, dict[str, object]] = {}

    def keep(bucket: str, check_id: str, name: str, document: dict[str, object], *, publish: bool) -> None:
        del bucket, check_id, publish
        documents[name] = document

    monkeypatch.setattr(aw, "write_detail", keep)
    github.run("private-a", NOW - timedelta(hours=1), [job(1, NOW - timedelta(hours=1), 600)])
    github.fail["internal-c"] = 500
    fact = measure()["today"]
    assert fact.state == "unknown"
    assert fact.value is None
    assert documents["today.json"]["projected_minutes"] is None


def test_today_value_is_the_minutes_when_today_was_fully_read(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    documents: dict[str, dict[str, object]] = {}

    def keep(bucket: str, check_id: str, name: str, document: dict[str, object], *, publish: bool) -> None:
        del bucket, check_id, publish
        documents[name] = document

    monkeypatch.setattr(aw, "write_detail", keep)
    github.run("private-a", NOW - timedelta(hours=1), [job(1, NOW - timedelta(hours=1), 600)])
    fact = measure()["today"]
    assert fact.state == "ok"
    assert fact.value == 10.0
    assert documents["today.json"]["projected_minutes"] == 20
