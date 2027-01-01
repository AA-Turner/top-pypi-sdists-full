# @scry.entry
# id: code.test-briefing-idle-wake-full~016b7974
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:briefing", "briefing",
#        "topic:channels", "channels", "topic:reflect-land", "reflect-land",
#        "topic:tests", "tests", "idle-wake", "originator-post", "pytest"]
# summary: >
#   Tests that a wake of an idle track (empty inbox, no active followup)
#   gets the same briefing as any other wake: the body holds the recent
#   reports list, the heartbeat tail and the land state section and has
#   no frontmatter block; the footer holds a post the originator made on
#   a channel while the track slept, in the block for originator posts.
#   Cases for instance 0 and for an instance above 0. Also: idle track
#   briefing, full briefing, originator post while sleeping, channel
#   updates section, shown mark, land state section, build_briefing_body,
#   build_briefing_content, _channel_catchup_section instance.
# rationale: >
#   A post the originator makes on a channel reaches a sleeping track
#   only through the briefing's channel updates section, and an
#   unfinished land only through its land state section. These tests
#   keep both in the briefing of a wake that has no mail and no followup.
# applies: >
#   changing build_briefing_body, changing build_briefing_content,
#   adding a briefing section, changing channel catch-up for instances,
#   adding a second form of the wake briefing
# seeded_questions:
#   - "Does an idle track's briefing show a post the originator made while it slept?"
#   - "Does a wake with an empty inbox get the recent reports and heartbeat?"
#   - "idle wake briefing channel updates land state test"
#   - "briefing for an instance reads which shown mark for channel updates"
# @scry.entry.end

"""An idle track's wake gets the whole briefing.

Idle means: no unread mail and no active followup for the instance.
Every test builds its project under pytest's tmp_path.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import agent.runtime.briefing as briefing_mod
from agent.runtime.briefing import build_briefing_body, build_briefing_content

TRACK = "demo-worker"
REPORT = "2026-12-17T09-00-00Z-wake-demo-shipped.md"
HEARTBEAT_LINE = "2026-12-17T09-59-00Z\tdemo-worker\t1\treports/x.md"

INSTANCES = pytest.mark.parametrize("instance", [0, 2])


@pytest.fixture(autouse=True)
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project with one idle track."""
    heartbeat = tmp_path / "heartbeat.log"
    heartbeat.write_text(HEARTBEAT_LINE + "\n")
    monkeypatch.setattr(briefing_mod, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(briefing_mod, "HEARTBEAT_LOG", heartbeat)
    monkeypatch.setattr(briefing_mod, "HEALTH_LOG", tmp_path / "health.log")
    monkeypatch.setattr(
        "agent.lib.channels.resolve_project_root", lambda: tmp_path
    )
    monkeypatch.setattr(
        "agent.lib.status.TRACKS_ROOT",
        tmp_path / "agent" / "runtime" / "tracks",
    )
    monkeypatch.delenv("REFLECT_INSTANCE", raising=False)
    monkeypatch.delenv("REFLECT_DISABLE_PLANNER", raising=False)
    monkeypatch.delenv("REFLECT_PROJECT_ROOT", raising=False)

    track = tmp_path / "agent" / "runtime" / "tracks" / TRACK
    reports = track / "reports"
    reports.mkdir(parents=True)
    (reports / REPORT).write_text("# Wake\n\n## What shipped\n\nA thing.\n\n"
                            "## What's still open\n\n- The demo is unsent.\n")
    return tmp_path


def _state_dir(root: Path, instance: int) -> Path:
    track = root / "agent" / "runtime" / "tracks" / TRACK
    return track if instance == 0 else track / ".instances" / str(instance)


def _make_idle(root: Path, instance: int) -> None:
    """Empty inbox, no active followup, one blocked followup."""
    state = _state_dir(root, instance)
    (state / "inbox" / ".consumed").mkdir(parents=True)
    blocked = state / "followup" / "blocked-on-trigger"
    blocked.mkdir(parents=True)
    (blocked / "2026-12-16T00-00-00Z-waiting.md").write_text("# waiting\n")


def _wake_once_then_sleep(
    root: Path, instance: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The instance has run one wake and slept, as the runtime does it:
    its briefing was handed over (which gives it its shown marks) and the
    real mark_idle wrote its status file."""
    from agent.lib.channels import confirm_shown
    from agent.lib.status import mark_idle

    catchup: list = []
    build_briefing_content(TRACK, instance, channel_catchup=catchup)
    for collected in catchup:
        confirm_shown(collected, TRACK, instance, "wake-first", "briefing")
    monkeypatch.setenv("REFLECT_INSTANCE", str(instance))
    mark_idle(TRACK, "slept")
    monkeypatch.delenv("REFLECT_INSTANCE")


def _board(root: Path) -> None:
    live = root / "agent" / "channels" / "live" / TRACK
    live.mkdir(parents=True)
    (live / "posts.jsonl").write_text("")


def _footer(blocks: list[dict]) -> str:
    assert len(blocks) == 2
    return blocks[1]["text"]


@INSTANCES
def test_idle_briefing_body_is_the_full_briefing(root: Path, instance: int):
    _make_idle(root, instance)
    body = build_briefing_body(TRACK, instance)

    assert body.startswith("# Wake Briefing")
    assert "\n---\n" not in body
    assert "## Recent Reports" in body
    assert f"- {REPORT}: The demo is unsent." in body
    assert "## Heartbeat (last 10)" in body
    assert HEARTBEAT_LINE in body
    assert "## Recent Commits" in body
    assert "## Inbox" in body


@INSTANCES
def test_idle_briefing_holds_originator_post_made_while_it_slept(
    root: Path, instance: int, monkeypatch: pytest.MonkeyPatch
):
    from agent.lib.channels import originator_post

    _make_idle(root, instance)
    _board(root)
    _wake_once_then_sleep(root, instance, monkeypatch)
    originator_post(f"live/{TRACK}", "please re-run the soak")

    blocks = build_briefing_content(TRACK, instance)
    footer = _footer(blocks)

    assert "## Channel updates (posts you have not been shown yet)" in footer
    assert "### From the originator" in footer
    originator_block = footer.split("### From the originator", 1)[1]
    assert "please re-run the soak" in originator_block
    assert "same weight as an inbox message" in footer
    # Channel updates stay out of the body.
    assert "please re-run the soak" not in blocks[0]["text"]
    assert "## Channel updates" not in blocks[0]["text"]


def test_instance_reads_its_own_mark_for_channel_updates(
    root: Path, monkeypatch: pytest.MonkeyPatch
):
    """Instance 2 is shown what is above instance 2's shown mark, whatever
    REFLECT_INSTANCE holds in the calling process."""
    from agent.lib.channels import originator_post

    _make_idle(root, 2)
    _board(root)
    _wake_once_then_sleep(root, 2, monkeypatch)
    originator_post(f"live/{TRACK}", "for whoever wakes next")

    # Instance 0 has never run a wake: it has no mark, so it starts at
    # the end of the board.
    assert "## Channel updates" not in _footer(build_briefing_content(TRACK, 0))
    assert "for whoever wakes next" in _footer(build_briefing_content(TRACK, 2))


@INSTANCES
def test_idle_briefing_holds_the_land_state_section(root: Path, instance: int):
    _make_idle(root, instance)
    worktree = root / "worktrees" / "left"
    worktree.mkdir(parents=True)
    records = root / ".git" / "reflect-land"
    records.mkdir(parents=True)
    (records / "left.state").write_text(
        "slug=left\n"
        f"track={TRACK}\n"
        f"instance={instance}\n"
        "outcome=failed\n"
        "step=rebase\n"
        "updated_at=2026-12-17T09-30-00Z\n"
        "wake_id=wake-dead\n"
        f"worktree={worktree}\n"
        "branch=demo-worker/left\n"
    )

    body = build_briefing_content(TRACK, instance)[0]["text"]

    assert "## Land state left by an earlier wake" in body
    assert "**left**: failed at step rebase" in body
    assert body.index("## Land state") < body.index("## Recent Reports")


@INSTANCES
def test_idle_briefing_body_is_stable_and_footer_holds_the_time(
    root: Path, instance: int
):
    _make_idle(root, instance)
    first = build_briefing_content(TRACK, instance)
    second = build_briefing_content(TRACK, instance)

    assert first[0]["text"] == second[0]["text"]
    assert "Briefing snapshot taken at" not in first[0]["text"]
    assert "Briefing snapshot taken at" in _footer(first)

