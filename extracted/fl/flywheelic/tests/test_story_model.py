"""Tests for the shared post-execution block slicer (METH-76).

``story_model`` owns exactly one answer to "which text is the post-execution
block". The gate, the done-move sweep and the ACU writeback all read (and write)
through it, so the semantics are pinned here once rather than three times.
"""

from __future__ import annotations

from importlib import resources
from pathlib import Path

from methodology_framework.story_model import (
    POST_EXEC_HEADING,
    POST_EXEC_HEADING_TEXT,
    ac_verification_entries,
    acceptance_criteria_bullets,
    logical_bullets,
    post_exec_block,
    post_exec_block_span,
    split_at_post_exec_block,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPostExecBlock:
    def test_slices_from_the_heading_to_end_of_file(self) -> None:
        content = f"# Story\n\n{POST_EXEC_HEADING}\n\nactual_hours: 3\n"
        assert post_exec_block(content) == "\n\nactual_hours: 3\n"

    def test_anchors_to_the_last_heading(self) -> None:
        content = f"{POST_EXEC_HEADING}\n\nfossil: 1\n\n{POST_EXEC_HEADING}\n\nactual_hours: 3\n"
        assert post_exec_block(content) == "\n\nactual_hours: 3\n"

    def test_heading_casing_and_depth_drift_still_reads(self) -> None:
        """A permissive superset: the corpus and drifted casings both match."""
        drifted = (
            "## post-execution notes",
            "#### Post-Execution Notes",
            "# POST-EXECUTION NOTES",
        )
        for heading in drifted:
            content = f"# Story\n\n{heading}\n\nactual_hours: 3\n"
            assert post_exec_block(content) == "\n\nactual_hours: 3\n", heading

    def test_block_ends_at_the_next_top_level_section(self) -> None:
        content = f"{POST_EXEC_HEADING}\n\nactual_hours: 3\n\n## Appendix\n\nmore\n"
        assert post_exec_block(content) == "\n\nactual_hours: 3\n\n"

    def test_deeper_subsection_stays_inside_the_block(self) -> None:
        content = f"{POST_EXEC_HEADING}\n\n### Surprises\n\nnone\n"
        assert post_exec_block(content) == "\n\n### Surprises\n\nnone\n"

    def test_column_zero_comment_inside_the_fence_does_not_bound(self) -> None:
        """A heading-shaped line is only a heading outside a fence.

        The block's own fenced YAML carries full-line comments at column 0 (see
        ``docs/stories/done/stories/migrate-populator-to-v3-service-user.md``);
        bounding there would hide the agent fields below the comment from both the
        backfill and the retire precondition -- a pending value nothing can see.
        """
        content = (
            f"{POST_EXEC_HEADING}\n\n```yaml\n"
            'actual_hours: 6\nagent_acus: "pending"\n'
            "# v3 migration evidence:\n"
            "## also comment-shaped\n"
            'devin_v3_acu_field_name_used: "acus_consumed"\n'
            "```\n"
        )
        block = post_exec_block(content)
        assert block is not None
        assert "# v3 migration evidence:" in block
        assert "acus_consumed" in block
        assert block.endswith("```\n")

    def test_section_after_the_closing_fence_still_bounds(self) -> None:
        content = (
            f"{POST_EXEC_HEADING}\n\n```yaml\n# comment\nactual_hours: 6\n```\n\n"
            "## Appendix\n\nx\n"
        )
        block = post_exec_block(content)
        assert block is not None
        assert "Appendix" not in block
        assert block.endswith("```\n\n")

    def test_unfenced_comment_shaped_line_bounds_as_a_heading(self) -> None:
        """No-fence parity: outside a fence, ``# ...`` is a heading and bounds."""
        content = f"{POST_EXEC_HEADING}\n\nactual_hours: 6\n\n# Later section\n\nx\n"
        assert post_exec_block(content) == "\n\nactual_hours: 6\n\n"

    def test_no_heading_yields_none_so_callers_choose(self) -> None:
        assert post_exec_block_span("# Story\n\n## Goal\n") is None
        assert post_exec_block("# Story\n\n## Goal\n") is None


class TestSplitAtPostExecBlock:
    def test_split_rejoins_losslessly(self) -> None:
        content = f"# Story\n\nfossil: 1\n\n{POST_EXEC_HEADING}\n\nactual_hours: 3\n\n## After\n"
        prefix, block, suffix = split_at_post_exec_block(content)
        assert prefix + block + suffix == content
        assert "fossil" in prefix
        assert "actual_hours" in block
        assert suffix == "## After\n"

    def test_no_heading_degrades_to_the_whole_file(self) -> None:
        """Writers keep their pre-anchoring behavior instead of finding nothing."""
        content = "# Story\n\nagent_acus: pending\n"
        assert split_at_post_exec_block(content) == ("", content, "")


class TestHeadingConstant:
    def test_constant_matches_the_shipped_templates(self) -> None:
        """One heading text, and it is the one the producers render."""
        packaged = (
            resources.files("methodology_framework")
            .joinpath("templates/stories/_template.md")
            .read_text(encoding="utf-8")
        )
        repo_template = (REPO_ROOT / "methodology" / "templates" / "story.md").read_text(
            encoding="utf-8"
        )
        for content in (packaged, repo_template):
            assert POST_EXEC_HEADING in content
            assert POST_EXEC_HEADING_TEXT in content


# ---------------------------------------------------------------------------
# Acceptance-criteria bullets and the scoping block's per-AC mapping (METH-160)
# ---------------------------------------------------------------------------


def test_nested_bullet_folds_into_its_parent() -> None:
    section = "- parent `anchor`\n  - nested child, as needed\n  wrapped tail\n- second\n"
    assert logical_bullets(section) == [
        "parent `anchor` - nested child, as needed wrapped tail",
        "second",
    ]


def test_acceptance_criteria_count_ignores_nested_bullets() -> None:
    content = (
        "## Goal\n\n- not an AC\n\n## Acceptance criteria\n\n"
        "- one\n  * one-a\n- two\n```\n- fenced, not a bullet\n```\n\n## Files\n\n- `x.py`\n"
    )
    assert acceptance_criteria_bullets(content) == ["one * one-a", "two"]


def _scoped(block: str) -> str:
    return f"## Scoping notes (pre-execution)\n\n```yaml\n{block}\n```\n"


def test_ac_verification_entries_reads_the_parsed_list() -> None:
    content = _scoped('ac_verification_approach:\n  - "AC 1: x"\n  - AC 2: y')
    assert ac_verification_entries(content) == ["AC 1: x", "AC 2: y"]


def test_ac_verification_entries_is_none_without_a_readable_list() -> None:
    assert ac_verification_entries("## Goal\n\nAC 1: prose only\n") is None
    assert ac_verification_entries(_scoped('confidence: "HIGH"')) is None
    assert ac_verification_entries(_scoped("ac_verification_approach: [unclosed")) is None
    assert ac_verification_entries(_scoped('ac_verification_approach: "AC 1: x"')) is None


class TestAcuBudget:
    """METH-158: ``acu_budget`` frontmatter is parsed onto ``StoryMeta`` like ``waived``."""

    @staticmethod
    def _write(tmp_path: Path, extra: str) -> Path:
        path = tmp_path / "s.md"
        path.write_text(
            "---\nslug: s\ntitle: S\ntype: feature\nrequirements: []\nestimate: 8h\n"
            f"{extra}---\n\n# S\n",
            encoding="utf-8",
        )
        return path

    def test_parsed_when_present(self, tmp_path: Path) -> None:
        from methodology_framework.story_parser import parse_story_file

        meta = parse_story_file(self._write(tmp_path, "acu_budget: 30  # fan-out\n"))
        assert meta.acu_budget == 30

    def test_none_when_absent(self, tmp_path: Path) -> None:
        from methodology_framework.story_parser import parse_story_file

        assert parse_story_file(self._write(tmp_path, "")).acu_budget is None
