"""Tests for rendering the shared story-authoring rules into both authoring skills."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from methodology_framework.story_author_skills import (
    BEGIN_MARKER,
    END_MARKER,
    RULES_PATH,
    SKILL_COPIES,
    TEMPLATES_ROOT,
    main,
    render_skill,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
RULES = RULES_PATH.read_bytes().decode("utf-8")
STORY_SET_TEMPLATE = "agents_skills/flywheel-story-set-author/SKILL.md"


def _fresh_render(template: str) -> bytes:
    text = (TEMPLATES_ROOT / template).read_bytes().decode("utf-8")
    return render_skill(text, RULES).encode("utf-8")


def _checkout_eol(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def _with_eol(text: str, eol: str) -> str:
    return text.replace("\r\n", "\n").replace("\n", eol)


def _block(text: str) -> str:
    eol = _checkout_eol(text)
    start = text.index(BEGIN_MARKER + eol) + len(BEGIN_MARKER + eol)
    return text[start : text.index(END_MARKER + eol)]


def test_skill_copies_map_each_template_to_its_in_repo_path() -> None:
    assert SKILL_COPIES == {
        "agents_skills/flywheel-story-set-author/SKILL.md": (
            ".agents/skills/flywheel-story-set-author/SKILL.md"
        ),
        "claude_skills/flywheel-story-author/SKILL.md": (
            ".claude/skills/flywheel-story-author/SKILL.md"
        ),
    }


@pytest.mark.parametrize("template", sorted(SKILL_COPIES))
def test_packaged_skills_match_a_fresh_render(template: str) -> None:
    assert (TEMPLATES_ROOT / template).read_bytes() == _fresh_render(template), (
        f"{template} differs from a fresh render of {RULES_PATH.name}; run "
        "`python -m methodology_framework.story_author_skills --repo-root .`"
    )


@pytest.mark.parametrize("template", sorted(SKILL_COPIES))
def test_in_repo_skills_match_a_fresh_render(template: str) -> None:
    copy = REPO_ROOT / SKILL_COPIES[template]
    assert copy.read_bytes() == _fresh_render(template), (
        f"{SKILL_COPIES[template]} differs from a fresh render of {template}; run "
        "`python -m methodology_framework.story_author_skills --repo-root .`"
    )


def test_render_replaces_only_the_marked_block() -> None:
    before = "---\nname: x\n---\n\n# Title\n\nIntro.\n"
    after = "\n## Later\n\n- kept\n"
    skill = f"{before}{BEGIN_MARKER}\n- stale rule\n- another\n{END_MARKER}\n{after}"
    rendered = render_skill(skill, "- fresh rule\n")
    assert rendered == f"{before}{BEGIN_MARKER}\n- fresh rule\n{END_MARKER}\n{after}"
    assert render_skill(rendered, "- fresh rule\n") == rendered


@pytest.mark.parametrize(
    ("skill", "marker"),
    [
        pytest.param(f"intro\n{END_MARKER}\n", BEGIN_MARKER, id="begin-missing"),
        pytest.param(f"intro\n{BEGIN_MARKER}\n", END_MARKER, id="end-missing"),
        pytest.param(
            f"{BEGIN_MARKER}\n{BEGIN_MARKER}\n{END_MARKER}\n", BEGIN_MARKER, id="begin-twice"
        ),
        pytest.param(f"{BEGIN_MARKER}\n{END_MARKER}\n{END_MARKER}\n", END_MARKER, id="end-twice"),
        pytest.param(f"{END_MARKER}\n- rule\n{BEGIN_MARKER}\n", END_MARKER, id="end-first"),
    ],
)
def test_render_refuses_a_skill_without_markers(skill: str, marker: str) -> None:
    with pytest.raises(ValueError, match=marker):
        render_skill(skill, "- rule\n")


@pytest.mark.parametrize("template", sorted(SKILL_COPIES))
def test_both_skills_carry_the_same_rules(template: str) -> None:
    text = (TEMPLATES_ROOT / template).read_bytes().decode("utf-8")
    lines = text.splitlines()
    assert lines.count(BEGIN_MARKER) == 1
    assert lines.count(END_MARKER) == 1
    assert lines.index(BEGIN_MARKER) < lines.index(END_MARKER)
    assert _block(text) == _with_eol(RULES, _checkout_eol(text))


def test_rules_source_has_no_heading_or_frontmatter() -> None:
    assert RULES.startswith("- **Requirements are the only door.**")
    assert not any(line.startswith(("#", "---")) for line in RULES.splitlines())


def _copy_in_repo_skills(root: Path) -> None:
    for rel in SKILL_COPIES.values():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, root / rel)


def test_check_mode_reports_a_stale_copy(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    _copy_in_repo_skills(tmp_path)
    stale = tmp_path / SKILL_COPIES["claude_skills/flywheel-story-author/SKILL.md"]
    edited = stale.read_bytes().replace(b"Requirements are the only door.", b"Requirements.")
    stale.write_bytes(edited)

    assert main(["--repo-root", str(tmp_path), "--check"]) == 1
    out = capsys.readouterr()
    printed = (out.out + out.err).splitlines()
    assert printed == [str(stale)]
    assert stale.read_bytes() == edited, "--check writes nothing"


def test_check_mode_is_silent_on_fresh_copies(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    _copy_in_repo_skills(tmp_path)
    assert main(["--repo-root", str(tmp_path), "--check"]) == 0
    out = capsys.readouterr()
    assert out.out + out.err == ""


def test_write_mode_repairs_a_stale_copy(tmp_path: Path) -> None:
    _copy_in_repo_skills(tmp_path)
    rel = SKILL_COPIES["agents_skills/flywheel-story-set-author/SKILL.md"]
    (tmp_path / rel).write_text("stale\n", encoding="utf-8")

    assert main(["--repo-root", str(tmp_path)]) == 0
    assert (tmp_path / rel).read_bytes() == (REPO_ROOT / rel).read_bytes()
    assert main(["--repo-root", str(tmp_path), "--check"]) == 0


@pytest.fixture
def story_set_skill() -> str:
    return (TEMPLATES_ROOT / STORY_SET_TEMPLATE).read_text(encoding="utf-8")


def test_story_set_skill_describes_filing_pr_stops(story_set_skill: str) -> None:
    _, frontmatter, body = story_set_skill.split("---\n", 2)
    spec = yaml.safe_load(frontmatter)
    assert spec["metadata"]["flywheel-skill-version"] == "0.6.0"
    assert "Requirements, Outlines, and Stories approval stops" in spec["description"]
    assert "in the filing pull request" in spec["description"]
    assert "Needs you" not in body
    assert "**Decision**" not in body


def test_story_set_skill_orders_stages_and_stop_marker(story_set_skill: str) -> None:
    headings = (
        "## Open or resume the filing pull request",
        "## Keep the brief in the PR description",
        "### Requirements",
        "### Outlines",
        "### Stories",
        "## Push and review each stage",
        "## Stop and approval",
        "## Closing report",
    )
    positions = [story_set_skill.index(f"\n{heading}\n") for heading in headings]
    assert positions == sorted(positions)
    assert (
        "<!-- flywheel-authoring-stop stage=<requirements|outlines|stories> "
        "commit=<full-head-sha> -->"
    ) in story_set_skill.split("## Stop and approval\n", 1)[1]


@pytest.mark.parametrize(
    ("heading", "requirements"),
    [
        pytest.param(
            "## Rules that never bend",
            (
                "Try each sentence on a case.",
                "try the case on the sentence, not on the flow",
                "names a file, workflow or mechanism, open it",
                "Search for what a change touches.",
                "repeat this search for that kind of thing and list all results",
            ),
            id="two-authoring-habits",
        ),
        pytest.param(
            "## Open or resume the filing pull request",
            (
                "first the PR the lead named",
                "`stories/<slug>`",
                "Push an empty commit",
                "Open it **as a draft, as the requester**",
                "`draft: true`, `author_user_id`",
                "inspect the PR's GitHub author",
                "stop without drafting or committing files",
                "Add your own session URL",
                "keeping all previous session URLs",
                "PR stop comments and replies",
                "which stage and commit the opener approved",
            ),
            id="verified-open-and-resume",
        ),
        pytest.param(
            "## Keep the brief in the PR description",
            (
                "Name the source path.",
                "exactly one standalone line, `Second review: yes` or `Second review: no`",
                "even when an answer is “none”",
                "**The ask:**",
                "**The conventions read:**",
                "**Existing work (open and finished):**",
                "**The requirements map:**",
                "**Open questions:**",
                "marked proposed, to settle, open or not read",
                "an open question or a named check",
                "Settle none silently",
            ),
            id="brief-including-empty-sections",
        ),
        pytest.param(
            "## Commit stages",
            (
                "Skip a stage with nothing to commit.",
                "With no registry change, start at Outlines and obtain approval of the brief",
                "with finished stories and no outline stage enters at Stories",
                "until the lead approves the preceding applicable stage",
            ),
            id="empty-stages-and-gates",
        ),
        pytest.param(
            "### Requirements",
            (
                "Commit only registry files listed by `REQ_REGISTRY`",
                "complete proposed heading and body exactly as proposed",
                "behaviour-to-sentence trace",
                "do not recommend it if there are no cases to name",
            ),
            id="requirements-diff-and-trace",
        ),
        pytest.param(
            "### Outlines",
            (
                "Copy the story template to each story path",
                "fill the frontmatter",
                "`authoring_stage: outline`",
                "Write only `## Goal` and `## Files` in the body",
                "leave every other section as copied",
                "under each story's slug",
                "substitution token or top-level key",
                "For deferred behaviour, state what it does now",
                "Name the remaining decisions and who decides them",
                "sentence in a cited requirement to an outline file, or mark it outside the set",
            ),
            id="outline-files-and-description",
        ),
        pytest.param(
            "### Stories",
            (
                "remove `authoring_stage` from all of them in one commit",
                "compare each story's path, frontmatter and `## Files`",
                "the commit the lead approved",
                "difference the lead did not request as a decision in the Stories stop",
                "columns `Requirement`, `Sentence` and `Owner`",
                "criterion that owns it, or mark it outside the set with the reason",
                "relevant file on the default branch and reading the behaviour",
                "setup lines and search tool from the newest finished story",
                "states a reason for departing from them",
                "If there is no finished story, state your own setup and search tool",
                "run every documentation Validation command that checks for new text or a heading",
                "Verify that each fails because the expected text is missing",
                "Record the count verified to fail in the PR description",
                "python -m methodology_framework.check_story_lint --stories-root docs/stories",
                "In the framework's own repository (the one that holds "
                "`src/methodology_framework/`), install the linter from the checkout with "
                "`pip install -e .` instead of using the version in `.flywheel/version`.",
            ),
            id="finished-stories-and-self-check",
        ),
        pytest.param(
            "## Push and review each stage",
            (
                "After each push, rebuild the table from the pushed story files "
                "(including outlines)",
                "After the first pushed commit of each stage, add `refute` once",
                "`CLAUDE_REFUTE_ON_FIRST_PUSH` opening run already served "
                "that first stage's round",
                "Only the lead requests another round in the same stage.",
                "A failed or pending review is not a completed review.",
                "Answer every finding and review note in the PR",
                "identify what changed or explain why nothing did",
            ),
            id="review-and-refute",
        ),
        pytest.param(
            "## Stop and approval",
            (
                "Only after the stage's reviews are complete and every finding is answered",
                "with options and a recommendation, and state the concrete cases tried",
                "mark the PR ready for review before posting the stop",
                "After posting the stop, wait.",
                "from the verified PR opener in a reply to the latest stop",
                "requesting a change is an edit, even if it also says “approved”",
                "Answer a comment from anyone else without counting it as approval.",
                "only the lead's squash-merge does",
                "wait for fresh reviews, answer every finding and post a new stop comment",
                "wait for approval of that revision before committing Stories",
            ),
            id="approval-edits-and-outsiders",
        ),
        pytest.param(
            "## Closing report",
            (
                "read the PR description, comments, review threads and workflow markers",
                "per stage as the number of stop comments minus one for that stage",
                "List every lead return with one proposed line that would have prevented it",
                "for the skill, a check or a repository convention",
            ),
            id="pr-derived-retrospective",
        ),
    ],
)
def test_story_set_skill_stage_contract(
    story_set_skill: str, heading: str, requirements: tuple[str, ...]
) -> None:
    section = story_set_skill.split(f"\n{heading}\n", 1)[1].split("\n##", 1)[0]
    prose = " ".join(section.split())
    for requirement in requirements:
        assert requirement in prose
