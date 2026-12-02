"""Tests for the retro-inputs aggregator (``methodology_framework.retro_inputs``).

The fixture done tier is built with the package's own sidecar writer
(``story_model.build_sidecar_payload`` / ``write_story_sidecar``), so the fixture
sidecars carry exactly the shape the populator writes and ``metrics_report`` reads.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import frontmatter
import pytest

from methodology_framework import retro_inputs
from methodology_framework.retro_inputs import (
    DUE_AGE_DAYS,
    DUE_STORY_COUNT,
    TEMPLATE_HEADINGS,
    load_done_stories,
    main,
    render_draft,
    resolve_since,
    select_window,
    undated_outside,
    window_is_due,
)
from methodology_framework.story_model import build_sidecar_payload, write_story_sidecar

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = REPO_ROOT / "methodology" / "templates" / "retrospective.md"
NOW = datetime(2026, 10, 18, 12, 0, tzinfo=timezone.utc)
MISSING_OUTCOMES_HEADING = "## Stories without outcome data"

POST_EXEC = """\
```yaml
actual_hours: {actual}
estimated_hours: 2
estimate_delta_pct: {delta}
ac_bullets_clarified: 1
ac_clarifications:
  - "clarified the {slug} AC"
drift_events:
  - "file_scope_drift: touched one extra file in {slug}"
rescoping_required: {rescoped}
rescoping_reason: "{reason}"
surprises:
  - "surprise from {slug}"
recommended_runbook_updates:
  - "runbook update from {slug}"
agent_acus: "pending"
```
"""

BROKEN_POST_EXEC = """\
```yaml
actual_hours: 1
surprises: [unclosed
```
"""


def _story_text(slug: str, key: str, post_exec: str) -> str:
    return (
        f"---\ntitle: Story {slug}\nestimate: 2h\njira_key: {key}\n---\n\n"
        f"# Story {slug}\n\n## Post-execution notes\n\n{post_exec}"
    )


def _write_story(
    stories_root: Path,
    slug: str,
    *,
    key: str,
    merged_at: str | None,
    sidecar: bool = True,
    broken: bool = False,
    delta: int = 0,
    rescoped: bool = False,
    acus: float | None = 3.5,
) -> Path:
    story_dir = stories_root / "done" / "epic"
    story_dir.mkdir(parents=True, exist_ok=True)
    post_exec = (
        BROKEN_POST_EXEC
        if broken
        else POST_EXEC.format(
            slug=slug,
            actual=1.5,
            delta=delta,
            rescoped="true" if rescoped else "false",
            reason=f"split {slug}" if rescoped else "",
        )
    )
    content = _story_text(slug, key, post_exec)
    story_path = story_dir / f"{slug}.md"
    story_path.write_text(content, encoding="utf-8")
    if sidecar:
        outcomes = (
            None
            if merged_at is None
            else {
                "merged_at": merged_at,
                "first_pass_ci": True,
                "review_cycles": 1,
                "open_to_merge_hours": 4.0,
                "additions": 10,
                "deletions": 2,
            }
        )
        payload = build_sidecar_payload(
            story_path,
            content,
            agent_acus=acus,
            written_at=merged_at or "2026-10-01T00:00:00+00:00",
            outcomes=outcomes,
        )
        write_story_sidecar(story_path, payload)
    return story_path


@pytest.fixture
def tree(tmp_path: Path) -> dict[str, Path]:
    stories = tmp_path / "stories"
    defects = tmp_path / "defects"
    retros = tmp_path / "retros"
    defects.mkdir()
    retros.mkdir()
    _write_story(stories, "old-story", key="METH-1", merged_at="2026-09-01T10:00:00Z", delta=50)
    _write_story(stories, "mid-story", key="METH-2", merged_at="2026-09-20T10:00:00Z", delta=-10)
    _write_story(
        stories,
        "new-story",
        key="METH-3",
        merged_at="2026-10-05T10:00:00Z",
        delta=120,
        rescoped=True,
    )
    _write_story(
        stories, "broken-story", key="METH-4", merged_at="2026-10-06T10:00:00Z", broken=True
    )
    _write_story(stories, "nosidecar-story", key="METH-5", merged_at=None, sidecar=False)
    (defects / "DFCT-20260921-in-window.json").write_text(
        json.dumps({"summary": "an escape in the window", "cause_bucket": "story_underspecified"}),
        encoding="utf-8",
    )
    (defects / "DFCT-20260801-before-window.json").write_text(
        json.dumps({"summary": "an older escape", "cause_bucket": "story_underspecified"}),
        encoding="utf-8",
    )
    template = tmp_path / "retrospective.md"
    template.write_text(TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
    lessons = tmp_path / "lessons.md"
    lessons.write_text(
        "# Lessons\n\n## Open lessons\n\n"
        "- first open lesson → rule\n- second open lesson → rule\n",
        encoding="utf-8",
    )
    return {
        "root": tmp_path,
        "stories": stories,
        "defects": defects,
        "retros": retros,
        "lessons": lessons,
        "template": template,
    }


def _render(tree: dict[str, Path], since: str) -> str:
    stories = load_done_stories(tree["stories"])
    window = select_window(stories, resolve_since(since, tree["retros"]), NOW)
    return render_draft(
        window,
        stories_root=tree["stories"],
        defects_dir=tree["defects"],
        template_path=tree["template"],
        lessons_path=tree["lessons"],
        repo_root=tree["root"],
        since=resolve_since(since, tree["retros"]),
        now=NOW,
        undated=undated_outside(stories, window),
        unreadable=stories.unreadable,
    )


def test_template_headings_match_the_retrospective_template() -> None:
    headings = [
        line
        for line in TEMPLATE.read_text(encoding="utf-8").splitlines()
        if line.startswith("## ")
    ]
    assert tuple(headings) == TEMPLATE_HEADINGS


def test_window_selects_only_stories_merged_after_since(tree: dict[str, Path]) -> None:
    stories = load_done_stories(tree["stories"])
    window = select_window(stories, resolve_since("2026-09-10", tree["retros"]), NOW)
    assert [story.slug for story in window] == ["mid-story", "new-story", "broken-story"]


def test_since_iso_datetime_is_exclusive(tree: dict[str, Path]) -> None:
    stories = load_done_stories(tree["stories"])
    window = select_window(stories, resolve_since("2026-09-20T10:00:00Z", tree["retros"]), NOW)
    assert [story.slug for story in window] == ["new-story", "broken-story"]


def test_auto_reads_the_newest_window_end(tree: dict[str, Path]) -> None:
    (tree["retros"] / "a-retro.md").write_text(
        "---\nwindow_start: 2026-08-01\nwindow_end: 2026-09-01\n---\n\n# Retro\n", encoding="utf-8"
    )
    (tree["retros"] / "b-retro.md").write_text(
        "---\nwindow_start: 2026-09-02\nwindow_end: 2026-09-20\n---\n\n# Retro\n", encoding="utf-8"
    )
    stories = load_done_stories(tree["stories"])
    window = select_window(stories, resolve_since("auto", tree["retros"]), NOW)
    assert [story.slug for story in window] == ["new-story", "broken-story"]


def test_auto_without_a_window_end_covers_the_whole_done_tier(tree: dict[str, Path]) -> None:
    (tree["retros"] / "legacy-retro.md").write_text(
        "---\nphase: framework\nperiod_end: 2026-08-18\n---\n\n# Retro\n", encoding="utf-8"
    )
    stories = load_done_stories(tree["stories"])
    since = resolve_since("auto", tree["retros"])
    assert since is None
    window = select_window(stories, since, NOW)
    assert {story.slug for story in window} == {
        "old-story",
        "mid-story",
        "new-story",
        "broken-story",
        "nosidecar-story",
    }


def test_window_excludes_merges_on_the_current_utc_day(tree: dict[str, Path]) -> None:
    _write_story(tree["stories"], "today-story", key="METH-6", merged_at="2026-10-18T08:00:00Z")
    stories = load_done_stories(tree["stories"])
    window = select_window(stories, None, NOW)
    assert "today-story" not in {story.slug for story in window}


def _dated(tree: dict[str, Path], count: int, newest: datetime) -> list[retro_inputs.RetroStory]:
    for index in range(count):
        merged = (newest - timedelta(days=index)).isoformat()
        _write_story(tree["stories"], f"due-{index}", key=f"METH-{100 + index}", merged_at=merged)
    return [story for story in load_done_stories(tree["stories"]) if story.slug.startswith("due-")]


def test_window_is_due_at_the_story_count_threshold(tree: dict[str, Path]) -> None:
    stories = _dated(tree, DUE_STORY_COUNT, NOW - timedelta(days=1))
    assert window_is_due(stories, NOW)
    assert not window_is_due(stories[: DUE_STORY_COUNT - 1], NOW)


def test_window_is_due_at_the_age_threshold(tree: dict[str, Path]) -> None:
    stories = _dated(tree, 1, NOW - timedelta(days=DUE_AGE_DAYS))
    assert window_is_due(stories, NOW)


def test_window_is_not_due_below_both_thresholds(tree: dict[str, Path]) -> None:
    stories = _dated(tree, DUE_STORY_COUNT - 1, NOW - timedelta(days=1))
    assert not window_is_due(stories, NOW)
    assert not window_is_due([], NOW)


def test_rendered_headings_follow_the_template_once_each(tree: dict[str, Path]) -> None:
    draft = _render(tree, "auto")
    headings = [line for line in draft.splitlines() if line.startswith("## ")]
    expected = list(TEMPLATE_HEADINGS)
    expected.insert(expected.index("## Stories executed") + 1, MISSING_OUTCOMES_HEADING)
    expected.insert(expected.index("## Inputs") + 1, "## Unreadable inputs")
    assert headings == expected
    for heading in expected:
        assert draft.count(f"\n{heading}\n") == 1


def test_rendered_frontmatter_describes_the_window(tree: dict[str, Path]) -> None:
    post = frontmatter.loads(_render(tree, "2026-09-10"))
    assert post.metadata["window_start"] == date(2026, 9, 20)
    assert post.metadata["window_end"] == date(2026, 10, 6)
    assert post.metadata["story_count"] == 3
    assert post.metadata["stories"] == ["mid-story", "new-story", "broken-story"]
    assert post.metadata["generated_by"] == "retro_inputs"
    assert post.metadata["status"] == "draft"


def _section(draft: str, heading: str) -> str:
    start = draft.index(f"\n{heading}\n") + len(heading) + 2
    end = draft.find("\n## ", start)
    return draft[start:] if end == -1 else draft[start:end]


def test_every_surprise_appears_attributed(tree: dict[str, Path]) -> None:
    surprises = _section(_render(tree, "auto"), "## Surprises log (most important)")
    for slug in ("old-story", "mid-story", "new-story", "nosidecar-story"):
        assert f"surprise from {slug} ({slug})" in surprises


def test_data_sections_are_populated(tree: dict[str, Path]) -> None:
    draft = _render(tree, "auto")
    executed = _section(draft, "## Stories executed")
    assert "| METH-3 | `new-story` | 2h | 1.5 | 3.5 | yes | 1 | 4.0 |" in executed
    assert "nosidecar-story" in _section(draft, MISSING_OUTCOMES_HEADING)
    accuracy = _section(draft, "## Estimate accuracy")
    assert "Median: 25.0%" in accuracy
    assert accuracy.index("`new-story`") < accuracy.index("`old-story`")
    assert "| file_scope_drift | 4 |" in _section(draft, "## Drift event summary")
    assert "clarified the mid-story AC (mid-story)" in _section(
        draft, "## AC clarification patterns"
    )
    rescoping = _section(draft, "## Re-scoping events")
    assert "`new-story`" in rescoping and "split new-story" in rescoping
    assert "old-story" not in rescoping
    updates = _section(draft, "## Recommended runbook / format-doc updates")
    assert "runbook update from old-story (old-story)" in updates
    lessons = _section(draft, "## `lessons.md` drain")
    assert "Every entry is dispositioned" in lessons
    assert "- first open lesson → rule" in lessons
    assert "- second open lesson → rule" in lessons
    open_questions = _section(draft, "## Open questions for next batch / phase")
    assert not [line for line in open_questions.splitlines() if line.startswith("- ")]


def test_inputs_carry_the_metrics_report_and_in_window_defects(tree: dict[str, Path]) -> None:
    inputs = _section(_render(tree, "2026-09-10"), "## Inputs")
    assert "| cohort |" in inputs
    assert "generated by `python -m methodology_framework.retro_inputs`" in inputs
    assert inputs.index("- Cohort metrics:") < inputs.index("| cohort |")
    assert "Paste the metrics report" not in inputs
    assert "DFCT-20260921-in-window" in inputs and "an escape in the window" in inputs
    assert "DFCT-20260801-before-window" not in inputs


def test_unparseable_post_exec_block_is_listed_and_the_run_continues(
    tree: dict[str, Path],
) -> None:
    draft = _render(tree, "auto")
    executed = _section(draft, "## Stories executed")
    assert "`broken-story`" in executed
    broken_line = next(
        line for line in executed.splitlines() if "broken-story" in line and "YAML" in line
    )
    assert "unparseable" in broken_line
    assert "surprise from new-story (new-story)" in draft


def test_cli_only_if_due_exits_zero_without_writing(
    tree: dict[str, Path],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "draft.md"
    code = main(
        [
            "--stories-root",
            str(tree["stories"]),
            "--defects-dir",
            str(tree["defects"]),
            "--retros-dir",
            str(tree["retros"]),
            "--since",
            "2026-10-05",
            "--out",
            str(out),
            "--only-if-due",
            "--now",
            NOW.isoformat(),
        ]
    )
    assert code == 0
    assert not out.exists()
    assert capsys.readouterr().out.strip() == "retro window not due: 1 stories, oldest 12 days"


def test_cli_writes_the_draft_when_due(
    tree: dict[str, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "nested" / "draft.md"
    code = main(
        [
            "--stories-root",
            str(tree["stories"]),
            "--defects-dir",
            str(tree["defects"]),
            "--retros-dir",
            str(tree["retros"]),
            "--since",
            "auto",
            "--out",
            str(out),
            "--only-if-due",
            "--template",
            str(tree["template"]),
            "--lessons",
            str(tree["lessons"]),
            "--now",
            NOW.isoformat(),
        ]
    )
    assert code == 0
    assert frontmatter.loads(out.read_text(encoding="utf-8")).metadata["story_count"] == 5


def test_template_outside_the_repo_root_is_refused(tree: dict[str, Path]) -> None:
    with pytest.raises(ValueError, match="resolves outside"):
        render_draft(
            [],
            stories_root=tree["stories"],
            defects_dir=tree["defects"],
            template_path=TEMPLATE,
            lessons_path=tree["lessons"],
            repo_root=tree["root"],
            since=None,
            now=NOW,
        )


def test_sidecarless_story_is_listed_in_every_dated_window(tree: dict[str, Path]) -> None:
    draft = _render(tree, "2026-09-10")
    assert "nosidecar-story" in _section(draft, MISSING_OUTCOMES_HEADING)
    assert "nosidecar-story" not in frontmatter.loads(draft).metadata["stories"]


# --- Stage 2: candidate rules and guards (METH-154) -------------------------------------

RETRO_SKILL = REPO_ROOT / ".claude" / "skills" / "flywheel-retro-draft" / "SKILL.md"
RETRO_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "retro-draft.yml"
ENFORCED_AT_VALUES = (
    "lint rule",
    "review check",
    "gate check",
    "spec sentence",
    "playbook step",
    "none — judgment",
)


def _retro_steps() -> list[dict[str, object]]:
    import yaml

    workflow = yaml.safe_load(RETRO_WORKFLOW.read_text(encoding="utf-8"))
    return list(workflow["jobs"]["draft"]["steps"])


def _step(name: str) -> dict[str, object]:
    return next(s for s in _retro_steps() if s.get("name") == name)


def test_retro_skill_ships_repo_local() -> None:
    assert RETRO_SKILL.is_file()
    meta = frontmatter.loads(RETRO_SKILL.read_text(encoding="utf-8")).metadata
    assert meta["name"] == "flywheel-retro-draft"
    assert "Bash" not in str(meta["allowed-tools"])
    assert len(RETRO_SKILL.read_text(encoding="utf-8").splitlines()) < 120


def test_retro_skill_names_the_exact_labels_and_values() -> None:
    text = RETRO_SKILL.read_text(encoding="utf-8")
    for label in ("Rule:", "Enforced at:", "Guard:", "Evidence:", "Already covered by:"):
        assert f"**{label}**" in text, label
    for value in ENFORCED_AT_VALUES:
        assert f"- `{value}`" in text, value
    assert "## Candidate rules and guards" in text
    assert "## Open questions for next batch / phase" in text
    assert "no more than eight" in text
    assert "at least two supporting bullets from different stories" in text


def test_retro_skill_bounds_its_writes_and_stub_shape() -> None:
    text = RETRO_SKILL.read_text(encoding="utf-8")
    assert "docs/retrospectives/<window_end>-stubs/<candidate-slug>.md" in text
    assert "Never write under `docs/stories/`" in text
    assert "methodology/templates/story.md" in text and "byte-for-byte" in text
    assert "jira_key: null" in text and "estimate: 4h" in text
    assert (
        "Stub drafted by the retro-draft step from <retro file>; move into docs/stories/ to file."
        in text
    )
    assert "**top three**" in text


def test_claude_step_is_switched_by_the_variable_after_the_draft() -> None:
    names = [s.get("name") for s in _retro_steps()]
    step = _step("Draft candidate rules and guards")
    assert names.index("Render retro draft when due") < names.index(
        "Draft candidate rules and guards"
    )
    assert names.index("Draft candidate rules and guards") < names.index(
        "Push draft branch and open PR"
    )
    assert step["if"] == (
        "steps.draft.outputs.written == 'true' && vars.CLAUDE_REVIEW_ENABLED == 'true'"
    )
    assert step["uses"] == "anthropics/claude-code-action@v1"
    with_ = step["with"]
    assert isinstance(with_, dict)
    assert with_["anthropic_api_key"] == "${{ secrets.ANTHROPIC_API_KEY }}"
    prompt = with_["prompt"].splitlines()
    assert prompt[0] == "/flywheel-retro-draft"
    assert prompt[1].startswith("Draft: ")
    args = with_["claude_args"]
    assert "--model claude-sonnet-5 --max-turns 60" in args
    assert '--allowedTools "Read,Grep,Glob,TodoWrite,Write,Edit"' in args
    assert "Bash" not in args


def test_no_step_gates_on_the_secrets_context() -> None:
    for step in _retro_steps():
        assert "secrets." not in str(step.get("if", ""))


def test_out_of_tree_post_step_fails_the_job() -> None:
    names = [s.get("name") for s in _retro_steps()]
    lock = "Fail on writes outside docs/retrospectives"
    assert names.index("Draft candidate rules and guards") < names.index(lock)
    assert names.index(lock) < names.index("Push draft branch and open PR")
    run = str(_step(lock)["run"])
    assert "git status --porcelain" in run
    assert "docs/retrospectives/" in run
    assert "exit 1" in run


def test_push_step_commits_stubs_lists_them_and_never_auto_merges() -> None:
    run = str(_step("Push draft branch and open PR")["run"])
    assert "git add docs/retrospectives" in run
    assert "-stubs" in run
    text = RETRO_WORKFLOW.read_text(encoding="utf-8")
    assert "gh pr merge" not in text
    assert "--auto" not in text


def test_retro_template_drain_names_the_candidate_section() -> None:
    text = TEMPLATE.read_text(encoding="utf-8")
    drain = text.split("## `lessons.md` drain")[1].split("\n## ")[0]
    assert "## Candidate rules and guards" in drain
    assert "declined with the decline reason recorded in this retro" in drain


# --- could-not-tell is not a pass (METH-195) --------------------------------------------


def _unreadable_section(draft: str) -> str:
    return draft.split("\n## Unreadable inputs\n", 1)[1].split("\n## ", 1)[0].strip()


def _bad_story(tree: dict[str, Path]) -> Path:
    path = tree["stories"] / "done" / "bad-story.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"---\nslug: bad\n\xff\xfe---\n")
    return path


def test_every_input_read_renders_unreadable_inputs_none(tree: dict[str, Path]) -> None:
    assert load_done_stories(tree["stories"]).unreadable == []
    assert _unreadable_section(_render(tree, "auto")) == "- none"


def test_unreadable_story_is_reported_not_dropped(tree: dict[str, Path]) -> None:
    bad = _bad_story(tree)
    loaded = load_done_stories(tree["stories"])
    assert [path for path, _error in loaded.unreadable] == [bad]
    assert "bad-story" not in [story.slug for story in loaded]
    section = _unreadable_section(_render(tree, "auto"))
    assert section.startswith(f"- `{bad.as_posix()}` — ")
    assert len(section.splitlines()) == 1


def _cli(tree: dict[str, Path], out: Path, *extra: str) -> int:
    return main(
        [
            "--stories-root",
            str(tree["stories"]),
            "--defects-dir",
            str(tree["defects"]),
            "--retros-dir",
            str(tree["retros"]),
            "--out",
            str(out),
            "--template",
            str(tree["template"]),
            "--lessons",
            str(tree["lessons"]),
            "--now",
            NOW.isoformat(),
            "--only-if-due",
            *extra,
        ]
    )


def test_cli_writes_the_draft_and_warns_per_unreadable_story(
    tree: dict[str, Path],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    bad = _bad_story(tree)
    out = tmp_path / "draft.md"
    assert _cli(tree, out, "--since", "auto") == 0
    stdout = capsys.readouterr().out
    assert stdout.count("::warning::") == 1
    assert f"::warning::retro_inputs could not read {bad.as_posix()}" in stdout
    assert bad.as_posix() in _unreadable_section(out.read_text(encoding="utf-8"))


def test_cli_not_due_with_an_unreadable_story_exits_1(
    tree: dict[str, Path],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    _bad_story(tree)
    out = tmp_path / "draft.md"
    assert _cli(tree, out, "--since", "2026-10-05") == 1
    assert not out.exists()
    assert "::error::1 story file(s) unreadable" in capsys.readouterr().out


def test_workflow_fails_on_unreadable_inputs_after_the_pr_is_opened() -> None:
    names = [step.get("name") for step in _retro_steps()]
    assert names[-1] == "Fail on unreadable inputs"
    assert names.index("Push draft branch and open PR") == len(names) - 2
    step = _step("Fail on unreadable inputs")
    assert step["if"] == "steps.draft.outputs.written == 'true'"
    run = str(step["run"])
    assert "## Unreadable inputs" in run and '!= "- none"' in run and "exit 1" in run
