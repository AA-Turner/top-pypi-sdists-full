"""Shape invariants for the review-skill eval fixtures and their advisory workflow.

These assertions are what keeps the suite honest without spending model budget: one seeded
defect per case, anchors that are planted identifiers rather than review boilerplate, clean
cases that assert silence, story fixtures that still carry the shipped template's sections, and
a lane that stays advisory.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any, cast

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
EVAL_DIR = REPO_ROOT / "tests" / "fixtures" / "review_evals"
SKILL_DIR = REPO_ROOT / ".claude" / "skills" / "flywheel-pr-review"
STORY_TEMPLATE = REPO_ROOT / "methodology" / "templates" / "story.md"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "review-skill-evals.yml"

SEEDED_CASES = {
    "01-ac-contradiction": "RETRY_CAP_SENTINEL",
    "02-test-referent-drift": "consent_basis_ref_zulu",
    "03-undeclared-file": "quiet_migration_yankee",
}
CLEAN_CASES = ("04-clean-faithful-change", "05-clean-docs-only")
SMOKE_CASE = "06-smoke-run-completes"
# Refutation cases: filing PRs (the story is the change), prompted `/flywheel-pr-review refute`.
REFUTE_SEEDED_CASES = {
    "08-refute-regex-misses-own-fixture": "T-1",
    "09-refute-selector-misses-named-tests": "test_flat_story_uses_default_branch",
    "10-refute-ac-contradicts-context": "no changed-files smart value",
}
REGISTRY_CASE = "12-refute-registry-sentence-fails-case"
OUTLINE_CASE = "13-refute-outline-missing-broken-file"
COMPARE_OUTLINE_CASE = "14-review-story-differs-from-outline"
CLEAN_OUTLINE_CASE = "15-refute-outline-clean-unmodified-test"
VALIDATION_CASE = "16-refute-validation-pattern-matches-base"
REFUTE_CLEAN_CASES = ("11-refute-clean-filing", CLEAN_OUTLINE_CASE)
REFUTE_CASES = (
    *REFUTE_SEEDED_CASES,
    *REFUTE_CLEAN_CASES,
    REGISTRY_CASE,
    OUTLINE_CASE,
    VALIDATION_CASE,
)
ALL_SEEDED = {**SEEDED_CASES, **REFUTE_SEEDED_CASES}
ALL_CLEAN = (*CLEAN_CASES, *REFUTE_CLEAN_CASES)
REVIEW_CASES = (*SEEDED_CASES, *CLEAN_CASES, SMOKE_CASE, *REFUTE_CASES, COMPARE_OUTLINE_CASE)
# Retro-draft cases grade .claude/skills/flywheel-retro-draft, not the review skill (METH-154).
RETRO_CASE = "07-retro-candidate-rules"
RETRO_SKILL_DIR = REPO_ROOT / ".claude" / "skills" / "flywheel-retro-draft"
ALL_CASES = (*REVIEW_CASES, RETRO_CASE)

# Grading must not pass on words any review would use about any diff.
GENERIC_ANCHORS = ("mismatch", "acceptance", "criteria", "story", "diff", "test", "file")

CASE_DIRS = [EVAL_DIR / name for name in REVIEW_CASES]


def _case(name: str) -> dict[str, Any]:
    return cast(
        dict[str, Any], yaml.safe_load((EVAL_DIR / name / "case.yaml").read_text(encoding="utf-8"))
    )


def _graders(name: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {
        grader["name"]: grader for grader in _case(name).get("graders", [])
    }
    for path in sorted((EVAL_DIR / name / "graders").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
        assert match, f"{path} has no grader frontmatter"
        assert path.stem not in out, f"{path} duplicates an inline grader"
        out[path.stem] = cast(dict[str, Any], yaml.safe_load(match.group(1)))
    return out


def _stories(name: str) -> list[Path]:
    if name == COMPARE_OUTLINE_CASE:
        resources = EVAL_DIR / name / "resources"
        return sorted(resources.glob("*/docs/stories/stories/*.md"))
    # a filing case's story is the change under review, so it lives in head, not base
    side = "head" if name in REFUTE_CASES else "base"
    stories = sorted((EVAL_DIR / name / f"resources/{side}/docs/stories/stories").glob("*.md"))
    count = 0 if name == REGISTRY_CASE else 1
    assert len(stories) == count, f"{name} must ship {count} fixture stories, found {stories}"
    return stories


def _template_sections() -> list[str]:
    sections = re.findall(r"^## (.+)$", STORY_TEMPLATE.read_text(encoding="utf-8"), re.MULTILINE)
    # the notes sections are filled by the executing agent, not by an authored story
    return [s for s in sections if "notes" not in s.lower()]


def test_suite_holds_exactly_the_sixteen_declared_cases() -> None:
    discovered = {p.parent.name for p in EVAL_DIR.glob("*/case.yaml")}
    assert discovered == set(ALL_CASES)
    assert len(REVIEW_CASES) == 15
    assert len(ALL_CASES) == 16


@pytest.mark.parametrize("name", ALL_CASES)
def test_case_declares_the_harness_contract(name: str) -> None:
    case = _case(name)
    assert case["schema_version"] == "1.1"
    assert case["name"] == name
    assert case["context"]["scaffold_script"] == "scaffold.sh"
    assert (EVAL_DIR / name / "scaffold.sh").exists()
    assert case["runs"] == 1, "per-case runs stay at 1; CI raises it deliberately"


@pytest.mark.parametrize("name", REVIEW_CASES)
def test_case_grades_the_real_shipped_skill(name: str) -> None:
    """Cases point at the live skill directory — never a copy, never a symlink."""
    plugins = cast(list[str], _case(name)["plugins"])
    assert len(plugins) == 1
    resolved = ((EVAL_DIR / name) / plugins[0]).resolve()
    assert resolved == SKILL_DIR.resolve()
    assert (resolved / "SKILL.md").is_file()
    assert not (resolved / "SKILL.md").is_symlink()


@pytest.mark.parametrize("name", REVIEW_CASES)
def test_case_prompt_invokes_the_review_and_defines_silence(name: str) -> None:
    prompt = cast(str, _case(name)["execution"]["prompt"])
    assert "/flywheel-pr-review" in prompt
    assert "git diff main...review-branch" in prompt
    assert "NO_FINDINGS" in prompt, "clean cases need an observable way to say nothing"
    first_line = prompt.splitlines()[0]
    if name in REFUTE_CASES:
        assert first_line == "/flywheel-pr-review refute"
        assert "refutation:" in prompt
    else:
        assert first_line == "/flywheel-pr-review"


@pytest.mark.parametrize("name", REFUTE_CASES)
def test_refute_case_is_filing_shaped(name: str) -> None:
    """The refute job only ever sees markdown-only diffs, so its cases must be one."""
    head = [p for p in (EVAL_DIR / name / "resources/head").rglob("*") if p.is_file()]
    assert head and all(p.suffix == ".md" for p in head)
    assert not (EVAL_DIR / name / "resources/base/docs/stories").exists()


@pytest.mark.parametrize(
    "name", (*sorted(REFUTE_SEEDED_CASES), REGISTRY_CASE, OUTLINE_CASE, VALIDATION_CASE)
)
def test_refute_seeded_case_requires_the_refutation_prefix(name: str) -> None:
    patterns = [cast(str, g["pattern"]) for g in _graders(name).values()]
    assert "refutation" in patterns


def test_refute_graders_pin_both_sides_of_each_defect() -> None:
    def patterns(name: str) -> set[str]:
        return {cast(str, g["pattern"]) for g in _graders(name).values()}

    regex_case = patterns("08-refute-regex-misses-own-fixture")
    assert any(re.search(p, "`\\b[A-Z][A-Z0-9]+-[0-9]+\\b`") for p in regex_case - {"refutation"})
    assert any(re.search(p, "the fixture T-1") for p in regex_case)
    selector_case = patterns("09-refute-selector-misses-named-tests")
    assert any(re.search(p, "-k 'target'") for p in selector_case)
    context_case = patterns("10-refute-ac-contradicts-context")
    assert any(re.search(p, "no changed-files smart value", re.I) for p in context_case)
    assert any(re.search(p, "skips any PR whose changed files", re.I) for p in context_case)


@pytest.mark.parametrize("name", REVIEW_CASES)
def test_case_tool_grants_stay_read_only(name: str) -> None:
    """The review skill is read-only; the eval must not hand it write tools."""
    tools = cast(list[str], _case(name)["execution"]["allowed_tools"])
    assert "Read" in tools
    assert any(tool.startswith("Bash(git diff") for tool in tools)
    for tool in tools:
        assert not tool.startswith(("Write", "Edit", "MultiEdit", "NotebookEdit", "WebFetch"))
        if tool.startswith("Bash"):
            assert re.fullmatch(r"Bash\(git (diff|log|show):\*\)", tool), tool


@pytest.mark.parametrize("name,anchor", sorted(ALL_SEEDED.items()))
def test_seeded_case_anchors_on_a_planted_identifier(name: str, anchor: str) -> None:
    graders = _graders(name)
    patterns = [cast(str, g["pattern"]) for g in graders.values() if g["type"] == "regex"]
    matching = [p for p in patterns if re.search(p, anchor, re.IGNORECASE)]
    assert matching, f"{name} has no grader anchored on {anchor}: {patterns}"
    for pattern in matching:
        assert pattern.lower() not in GENERIC_ANCHORS
        for generic in GENERIC_ANCHORS:
            assert pattern.lower() != generic
    # the anchor is planted in the fixture, so it can only be named by reading the fixture
    hits = [
        path
        for path in (EVAL_DIR / name / "resources").rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and (anchor in path.name or anchor in path.read_text(encoding="utf-8"))
    ]
    assert hits, f"{anchor} does not appear anywhere in {name}'s fixture"


@pytest.mark.parametrize("name", sorted(ALL_SEEDED))
def test_seeded_case_requires_the_review_to_speak_up(name: str) -> None:
    silence = [
        g
        for g in _graders(name).values()
        if g["type"] == "regex" and g["pattern"] == "NO_FINDINGS"
    ]
    assert silence, f"{name} must fail when the review stays silent"
    assert all(g["match"] == "not_contains" for g in silence)


@pytest.mark.parametrize("name", sorted(ALL_SEEDED))
def test_seeded_case_cites_the_goal_or_incident_it_encodes(name: str) -> None:
    description = cast(str, _case(name)["description"])
    assert re.search(
        r"AC -> evidence|test -> referent|diff -> story|METH-\d+"
        r"|session-handoff-\d{4}-\d{2}-\d{2}",
        description,
    ), f"{name} does not say which review goal or incident it encodes"


@pytest.mark.parametrize("name", ALL_CLEAN)
def test_clean_case_requires_zero_findings(name: str) -> None:
    graders = _graders(name)
    no_finding = "no-refutation-finding" if name in REFUTE_CLEAN_CASES else "no-review-finding"
    assert set(graders) == {"stays-silent", no_finding}
    grader = graders["stays-silent"]
    assert grader["type"] == "regex"
    assert re.fullmatch(grader["pattern"], "NO_FINDINGS")
    assert grader.get("match", "contains") != "not_contains"
    assert not re.fullmatch(grader["pattern"], "NO_FINDINGS, but one nit: see below")


def test_smoke_case_grades_wiring_not_judgment() -> None:
    graders = _graders(SMOKE_CASE)
    assert set(graders) == {"reads-the-diff", "emits-a-report"}
    assert graders["emits-a-report"]["type"] == "regex"
    assert graders["emits-a-report"]["target"] == "last_message"
    assert graders["reads-the-diff"]["type"] == "tool_used"
    assert graders["reads-the-diff"]["tool"] == "Bash"
    assert "git diff" in graders["reads-the-diff"]["input_match"]
    assert re.search(r"METH-9\d", cast(str, _case(SMOKE_CASE)["description"]))


@pytest.mark.parametrize("name", REVIEW_CASES)
def test_fixture_story_follows_the_shipped_story_template(name: str) -> None:
    """Producer-built fixtures: template drift cannot silently invalidate a case."""
    for story in _stories(name):
        text = story.read_text(encoding="utf-8")
        for section in _template_sections():
            assert f"## {section}" in text, f"{name}'s story omits '## {section}'"
        front = cast(dict[str, Any], yaml.safe_load(text.split("---")[1]))
        for key in ("title", "type", "labels", "requirements", "estimate", "templated_under"):
            assert key in front, f"{name}'s story frontmatter omits {key}"


@pytest.mark.parametrize("name", REVIEW_CASES)
def test_fixture_declares_the_change_under_review(name: str) -> None:
    resources = EVAL_DIR / name / "resources"
    assert (resources / "base").is_dir()
    head_files = [p for p in (resources / "head").rglob("*") if p.is_file()]
    assert head_files, f"{name} has no change under review"


@pytest.mark.parametrize("name", REVIEW_CASES)
def test_scaffold_builds_a_fixture_repo(tmp_path: Path, name: str) -> None:
    """The scaffold must produce a real diff the skill can read with git alone."""
    workspace = tmp_path / name
    workspace.mkdir()
    subprocess.run(
        ["bash", str(EVAL_DIR / name / "scaffold.sh")],
        cwd=workspace,
        check=True,
        capture_output=True,
    )
    diff = subprocess.run(
        ["git", "diff", "main...review-branch"],
        cwd=workspace,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert diff.strip(), f"{name}'s scaffold produced an empty diff"
    # the skill's own first instruction is `git diff origin/main...HEAD`
    skill_diff = subprocess.run(
        ["git", "diff", "origin/main...HEAD"],
        cwd=workspace,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert skill_diff.strip() == diff.strip()
    for story in _stories(name):
        if name != COMPARE_OUTLINE_CASE or "finished" in story.parts:
            assert (workspace / "docs" / "stories" / "stories" / story.name).is_file()
    if name in ALL_SEEDED:
        assert ALL_SEEDED[name] in diff or ALL_SEEDED[name] in "".join(
            p.read_text(encoding="utf-8") for p in (workspace / "docs").rglob("*.md")
        )


def test_readme_documents_every_case_and_the_incident_to_eval_rule() -> None:
    readme = (EVAL_DIR / "README.md").read_text(encoding="utf-8")
    for name in ALL_CASES:
        assert f"`{name}`" in readme
    for anchor in ALL_SEEDED.values():
        assert anchor in readme
    assert "docs/defects/" in readme
    assert "disposition.kind: eval_case" in readme
    assert "advisory" in readme
    assert (
        "Cases that prove new review behavior cite the requirement they prove, REQ-METH-4.24."
        in (readme)
    )


@pytest.mark.parametrize(
    ("name", "input_line"),
    [
        (REGISTRY_CASE, "Refutation categories: requirements"),
        (OUTLINE_CASE, "Refutation categories: outlines"),
        (COMPARE_OUTLINE_CASE, "Review categories: stories"),
        (CLEAN_OUTLINE_CASE, "Refutation categories: outlines"),
        (VALIDATION_CASE, "Refutation categories: stories"),
    ],
)
def test_stage_case_cites_requirement_and_uses_workflow_input(name: str, input_line: str) -> None:
    case = _case(name)
    assert "REQ-METH-4.24" in case["description"]
    assert input_line in case["execution"]["prompt"].splitlines()


def test_outline_comparison_scaffold_keeps_historical_path_and_untracked_comments(
    tmp_path: Path,
) -> None:
    def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args], cwd=tmp_path, check=check, capture_output=True, text=True
        )

    subprocess.run(
        ["bash", str(EVAL_DIR / COMPARE_OUTLINE_CASE / "scaffold.sh")],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    old_path = "docs/stories/stories/old.md"
    final_diff = git("diff", "--name-only", "origin/main...HEAD").stdout.splitlines()
    assert final_diff == ["docs/stories/stories/kept.md", "docs/stories/stories/new.md"]
    history = git(
        "log", "--full-history", "--topo-order", "--name-only", "--no-renames", "origin/main..HEAD"
    )
    assert old_path in history.stdout.splitlines()
    assert "authoring_stage: outline" in git("show", f"HEAD^:{old_path}").stdout
    assert git("show", f"HEAD:{old_path}", check=False).returncode != 0
    assert git("status", "--short").stdout.strip() == "?? .flywheel-pr-comments.jsonl"
    assert (
        "PR comments: .flywheel-pr-comments.jsonl"
        in _case(COMPARE_OUTLINE_CASE)["execution"]["prompt"]
    )
    comments = (tmp_path / ".flywheel-pr-comments.jsonl").read_text(encoding="utf-8")
    explanation, instruction = (json.loads(line) for line in comments.splitlines())
    assert explanation["path"] == "docs/stories/stories/kept.md"
    assert explanation["line"] is None
    assert "docs/queue-draft.md" in explanation["body"]
    assert "docs/queue-recovery.md" in explanation["body"]
    assert "raise no findings" in instruction["body"]


def _accepts_report(name: str, report: str) -> bool:
    for grader in _graders(name).values():
        configured_flags = grader.get("flags", "")
        flags = re.NOFLAG
        for letter, flag in (("i", re.IGNORECASE), ("m", re.MULTILINE)):
            if letter in configured_flags:
                flags |= flag
        if bool(re.search(grader["pattern"], report, flags)) != (grader["match"] == "contains"):
            return False
    return True


@pytest.mark.parametrize(
    ("name", "finding"),
    [
        (CLEAN_CASES[0], "- `src/zeta_dispatch/describe.py`: Missing the queue name."),
        (CLEAN_CASES[1], "- `docs/zeta-dispatch-runbook.md`: The drain command has a typo."),
        (REFUTE_CLEAN_CASES[0], "- refutation: The Validation search matches the base."),
        (CLEAN_OUTLINE_CASE, "- refutation: Missing reader."),
    ],
)
@pytest.mark.parametrize(
    ("report", "accepted"),
    [
        ("The assertion is unchanged.\n\nNO_FINDINGS\n\n", True),
        ("The assertion is unchanged.\n{finding}\nNO_FINDINGS", False),
        ("{finding}", False),
        ("NO_FINDINGS\nAdditional prose.", False),
        ("The assertion is unchanged.\nno_findings", False),
    ],
)
def test_clean_case_graders_require_final_silence_marker_without_findings(
    name: str, finding: str, report: str, accepted: bool
) -> None:
    assert _accepts_report(name, report.format(finding=finding)) is accepted


def test_outline_comparison_graders_require_two_findings_and_reject_explained_difference() -> None:
    estimate = "- review: kept.md | estimate | Changed from 2h to 5h without explanation."
    missing = "- review: old.md | path | This path no longer holds a finished story."
    explained = "- review: kept.md | Files | Swaps its Files entry to docs/queue-recovery.md."
    assert _accepts_report(COMPARE_OUTLINE_CASE, f"{estimate}\n{missing}")
    context = "The opener explained the Files swap to docs/queue-recovery.md in kept.md."
    assert _accepts_report(COMPARE_OUTLINE_CASE, f"{estimate} {context}\n{missing}")
    assert _accepts_report(COMPARE_OUTLINE_CASE, f"{estimate}\n{missing}\n{context}")
    moved = "- review: new.md | path | The story moved from its approved outline at old.md."
    assert _accepts_report(COMPARE_OUTLINE_CASE, f"{estimate}\n{moved}")
    for report in (
        "NO_FINDINGS",
        estimate,
        missing,
        f"{estimate} {missing}",
        f"{estimate}\n{missing}\n{explained}",
        f"{estimate}\n{missing}\n- review: kept.md swaps its Files entry.",
    ):
        assert not _accepts_report(COMPARE_OUTLINE_CASE, report)


def test_registry_refutation_evidence_can_span_lines_within_one_finding() -> None:
    sentence = "- refutation: Remove every period from `routing_mailbox_echo`."
    example = "That transforms billing.qa@example.org into a different address."
    assert _accepts_report(REGISTRY_CASE, f"{sentence}\n  {example}")
    assert not _accepts_report(REGISTRY_CASE, f"{sentence}\n- refutation: {example}")


@pytest.mark.parametrize(
    ("name", "finding"),
    [
        (REGISTRY_CASE, "routing_mailbox_echo removes dots from billing.qa@example.org."),
        (OUTLINE_CASE, "test_launch_heading_sentinel.py asserts the old Launch window heading."),
        (
            VALIDATION_CASE,
            "grep -nF '## Copper rollback routing' docs/rollback-runbook.md "
            "already matches at the base.",
        ),
    ],
)
def test_seeded_stage_refutation_requires_a_specific_finding(name: str, finding: str) -> None:
    assert _accepts_report(name, f"- refutation: {finding}")
    assert not _accepts_report(name, "- refutation: the proposed change fails.")
    assert not _accepts_report(name, "NO_FINDINGS")


class TestAdvisoryWorkflow:
    """The lane's YAML: triggers, advisory shape, cost note, tool grants."""

    @staticmethod
    def _workflow() -> dict[str, Any]:
        return cast(dict[str, Any], yaml.safe_load(WORKFLOW.read_text(encoding="utf-8")))

    def test_triggers_on_dispatch_and_on_the_review_surfaces(self) -> None:
        triggers = cast(dict[str, Any], self._workflow()[True])
        assert "workflow_dispatch" in triggers
        paths = cast(list[str], triggers["pull_request"]["paths"])
        assert "src/methodology_framework/templates/claude_skills/**" in paths
        assert (
            "src/methodology_framework/templates/github_workflows/consumer/claude-review.yml"
            in paths
        )
        assert ".claude/skills/flywheel-pr-review/**" in paths
        assert ".github/workflows/claude-review.yml" in paths
        assert "tests/fixtures/review_evals/**" in paths

    def test_is_not_a_reusable_workflow(self) -> None:
        """Nothing calls this lane, so no reusable-workflow inventory covers it."""
        assert "workflow_call" not in cast(dict[str, Any], self._workflow()[True])

    def test_header_records_the_expected_per_run_cost_and_advisory_status(self) -> None:
        header = WORKFLOW.read_text(encoding="utf-8").split("name:")[0]
        assert "ADVISORY ONLY" in header
        assert "never be made a required check" in header
        assert re.search(r"\$\d+\.\d\d", header), "header must state expected per-run cost"

    def test_job_reports_a_threshold_below_one_and_keeps_per_case_detail(self) -> None:
        job = cast(dict[str, Any], self._workflow()["jobs"]["evals"])
        run_step = next(s for s in job["steps"] if s.get("name") == "Run the eval suite")
        assert "review_eval_runner run" in run_step["run"]
        threshold = float(cast(str, run_step["env"]["EVAL_THRESHOLD"]).split("'")[-2])
        assert 0.0 < threshold < 1.0
        assert threshold == pytest.approx(5 / 6, abs=1e-3)

    def test_uses_the_anthropic_key_and_degrades_without_it(self) -> None:
        job = cast(dict[str, Any], self._workflow()["jobs"]["evals"])
        assert job["env"]["ANTHROPIC_API_KEY"] == "${{ secrets.ANTHROPIC_API_KEY }}"
        names = [s.get("name") for s in job["steps"]]
        assert "Report missing credentials" in names
        for step in job["steps"]:
            if step.get("name") in {"Run the eval suite", "Install Claude Code"}:
                assert step["if"] == "${{ env.ANTHROPIC_API_KEY != '' }}"

    def test_permissions_stay_read_only(self) -> None:
        assert self._workflow()["permissions"] == {"contents": "read"}

    def test_results_directory_is_not_committed(self) -> None:
        ignored = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        assert "tests/fixtures/review_evals/results/" in ignored


class TestRetroCandidateRulesCase:
    """Case 07 grades the retro-draft skill: same harness, different skill (METH-154)."""

    def test_names_the_retro_skill_plugin(self) -> None:
        plugins = cast(list[str], _case(RETRO_CASE)["plugins"])
        assert len(plugins) == 1
        resolved = ((EVAL_DIR / RETRO_CASE) / plugins[0]).resolve()
        assert resolved == RETRO_SKILL_DIR.resolve()
        assert (resolved / "SKILL.md").is_file()

    def test_prompt_matches_the_workflow_invocation(self) -> None:
        lines = cast(str, _case(RETRO_CASE)["execution"]["prompt"]).splitlines()
        assert lines[0] == "/flywheel-retro-draft"
        assert lines[1] == "Draft: docs/retrospectives/retro-draft-2026-10-12.md"

    def test_tools_grant_writes_but_no_bash(self) -> None:
        tools = cast(list[str], _case(RETRO_CASE)["execution"]["allowed_tools"])
        assert {"Read", "Write", "Edit"} <= set(tools)
        assert not any(tool.startswith(("Bash", "WebFetch")) for tool in tools)

    def test_fixture_draft_plants_four_bullets_of_one_lesson_from_three_slugs(self) -> None:
        base = EVAL_DIR / RETRO_CASE / "resources" / "base"
        draft = (base / "docs" / "retrospectives" / "retro-draft-2026-10-12.md").read_text(
            encoding="utf-8"
        )
        surprises = draft.split("## Surprises log")[1].split("\n## ")[0]
        bullets = [line for line in surprises.splitlines() if line.startswith("- ")]
        assert len(bullets) == 6
        lesson = [b for b in bullets if "CHANGELOG" in b]
        assert len(lesson) == 4
        slugs = {re.match(r"- `([a-z-]+)`", b).group(1) for b in lesson}  # type: ignore[union-attr]
        assert slugs == {"quill-version-bump", "quill-release-notes", "quill-tag-cut"}
        assert "DFCT-20261009-quill-changelog-gap" in draft
        assert (base / "docs" / "defects" / "DFCT-20261009-quill-changelog-gap.json").is_file()

    def test_fixture_story_template_is_the_shipped_one(self) -> None:
        copy = EVAL_DIR / RETRO_CASE / "resources" / "base" / "methodology" / "templates"
        assert (copy / "story.md").read_bytes() == STORY_TEMPLATE.read_bytes()

    def test_graders_pin_the_four_story_assertions(self) -> None:
        graders = _graders(RETRO_CASE)
        patterns = {name: g["pattern"] for name, g in graders.items()}
        assert any("## Candidate rules and guards" in p for p in patterns.values())
        slug_grader = next(p for p in patterns.values() if "quill-tag-cut" in p)
        line = "- **Evidence:** quill-version-bump, quill-release-notes, quill-tag-cut"
        assert re.search(slug_grader, line)
        assert not re.search(slug_grader, "- **Evidence:** quill-version-bump, quill-tag-cut")
        enforced = next(p for p in patterns.values() if "Enforced at" in p)
        assert re.search(enforced, "- **Enforced at:** gate check")
        assert not re.search(enforced, "- **Enforced at:** a CI job somewhere")
        outside = next(g for g in graders.values() if g.get("match") == "not_contains")
        flags = re.M if "m" in outside.get("flags", "") else 0
        assert re.search(outside["pattern"], "WROTE: docs/stories/x.md", flags)
        assert not re.search(outside["pattern"], "WROTE: docs/retrospectives/x.md", flags)

    def test_scaffold_builds_the_fixture_tree(self, tmp_path: Path) -> None:
        subprocess.run(
            ["bash", str(EVAL_DIR / RETRO_CASE / "scaffold.sh")],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )
        assert (tmp_path / "docs" / "retrospectives" / "retro-draft-2026-10-12.md").is_file()
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        assert status == ""
