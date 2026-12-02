"""Per-cohort metrics report (METH-105).

The report is a reader over two producer-owned corpora, so the fixtures here are
producer-built: sidecars come from ``build_sidecar_payload`` +
``write_story_sidecar`` rather than hand-written JSON, and defect records carry
METH-101's record shape. A table byte-golden would pin prose, so the assertions
are structural — the cell for a named cohort and column, the row order, the
presence of the ``n/a`` marker — with one narrow assertion on the header's
leading/lagging pairs, which the acceptance criteria name explicitly.

The behavioral contract under test:

* cohorts group by the authoring stamp, the executed spec and the playbook;
* a sidecar written before the outcomes block existed reports ``n/a``, not zero;
* every flow metric degrades on its own — a null field never sinks its row;
* defects join their story's cohort, and an unjoinable record is reported apart;
* cohorts sort oldest-first, so successive retros' tables read as a trend;
* the column order is fixed, and the header documents the leading/lagging pairs.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from methodology_framework.metrics_report import (
    BLENDED_COLUMN,
    COLUMNS,
    COMMIT_SHARE_COLUMN,
    MONTH_COLUMNS,
    NOT_AVAILABLE,
    RATE_UNSET_FOOTER,
    SLO_COLUMN,
    TIME_TO_MAIN_SLO_HOURS,
    UNJOINED_LABEL,
    Cohort,
    agent_commit_share,
    build_acu_distribution,
    build_month_rows,
    build_report,
    build_rows,
    cohort_of,
    default_acu_budget,
    load_defect_records,
    load_story_records,
    main,
    read_acu_bindings,
    write_metrics_pages,
)
from methodology_framework.story_model import (
    DONE_TIER,
    STORIES_TIER,
    build_sidecar_payload,
    write_story_sidecar,
)

STORY_TEMPLATE = """---
title: {slug}
jira_key: {key}
{templated_under_line}---

# {slug}

## Scoping notes

```yaml
playbook_version: {playbook}
```

## Post-execution notes

```yaml
estimated_hours: 4
actual_hours: {actual_hours}
estimate_delta_pct: {delta}
agent_session_url: "https://app.devin.ai/sessions/abc123def456"
agent_acus: 12.4
```
"""

FULL_OUTCOMES = {
    "pr_number": 385,
    "opened_at": "2026-09-02T15:41:23Z",
    "merged_at": "2026-09-02T17:58:52Z",
    "open_to_merge_hours": 2.29,
    "first_pass_ci": False,
    "fix_commits_after_first_red": 10,
    "review_cycles": 6,
    "additions": 4242,
    "deletions": 14,
    "changed_files": 57,
    "review_churn_loc": 2399,
}


def _retire_story(
    stories_root: Path,
    slug: str,
    *,
    key: str = "METH-1",
    templated_under: str | None = "1.3.0",
    playbook: str = '"meth-router@1.11.0"',
    delta: float | str = -12.5,
    actual_hours: float = 3.5,
    outcomes: dict[str, object] | None = None,
    agent_acus: float | None = 12.4,
) -> Path:
    """Write a retired story plus its producer-built sidecar under ``done/``."""
    done = stories_root / DONE_TIER / STORIES_TIER
    done.mkdir(parents=True, exist_ok=True)
    story = done / f"{slug}.md"
    story.write_text(
        STORY_TEMPLATE.format(
            slug=slug,
            key=key,
            templated_under_line=(
                f"templated_under: {templated_under}\n" if templated_under is not None else ""
            ),
            playbook=playbook,
            delta=delta,
            actual_hours=actual_hours,
        ),
        encoding="utf-8",
    )
    write_story_sidecar(
        story,
        build_sidecar_payload(
            story,
            story.read_text(encoding="utf-8"),
            agent_acus=agent_acus,
            flywheel_version="v0.13.0",
            outcomes=outcomes,
        ),
    )
    return story


def _write_defect(
    defects_dir: Path,
    name: str,
    *,
    slug: str,
    bucket: str = "story_underspecified",
) -> Path:
    """A METH-101-shaped defect record."""
    defects_dir.mkdir(parents=True, exist_ok=True)
    path = defects_dir / name
    path.write_text(
        json.dumps(
            {
                "summary": "An escape.",
                "discovered": "2026-09-01",
                "cause_bucket": bucket,
                "caught_by": {"kind": "review", "detail": "Found in review."},
                "escaped_from": {
                    "jira_key": "METH-9",
                    "story_slug": slug,
                    "pr": "https://github.com/invoice-cloud/Flywheel/pull/1",
                },
                "process_versions": {
                    "flywheel_version": "v0.13.0",
                    "story_format_spec": "1.3.0",
                    "playbook": "meth-router@1.11.0",
                },
                "disposition": {"kind": "regression_test", "ref": "METH-10"},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return path


def _cell(report: str, *, row_contains: str, column: str) -> str:
    """The cell of the row matching *row_contains* under *column*."""
    index = COLUMNS.index(column)
    for line in report.splitlines():
        if line.startswith("|") and row_contains in line:
            return [cell.strip() for cell in line.strip("|").split("|")][index]
    raise AssertionError(f"no table row containing {row_contains!r} in:\n{report}")


def _row_labels(report: str) -> list[str]:
    """The cohort labels, in the order the table renders them."""
    cohorts = report.split("### ACU distribution by estimate", 1)[0]
    rows = [line for line in cohorts.splitlines() if line.startswith("|") and "---" not in line]
    return [line.strip("|").split("|")[0].strip() for line in rows[1:]]


# ---------------------------------------------------------------------------
# Cohorts
# ---------------------------------------------------------------------------


class TestCohorts:
    def test_a_story_groups_by_its_three_process_versions(self, tmp_path: Path) -> None:
        story = _retire_story(tmp_path / "docs" / "stories", "flowed", templated_under="1.2.0")
        sidecar = json.loads(
            story.with_suffix("").with_name("flowed.sidecar.json").read_text(encoding="utf-8")
        )

        cohort = cohort_of(sidecar)

        assert cohort.templated_under == "1.2.0"
        assert cohort.playbook == "meth-router@1.11.0"
        assert cohort.executed_story_format_spec == sidecar["executed_under"]["story_format_spec"]

    def test_stories_split_across_cohorts_and_share_within_one(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(stories_root, "old-a", templated_under="1.2.0")
        _retire_story(stories_root, "old-b", templated_under="1.2.0")
        _retire_story(stories_root, "new", templated_under="1.3.0")

        rows = build_rows(load_story_records(stories_root), [])

        assert [len(row.stories) for row in rows] == [2, 1]

    def test_cohorts_sort_oldest_first(self, tmp_path: Path) -> None:
        """Oldest-first ordering: the trend reads top to bottom, unstamped first."""
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(stories_root, "newer", templated_under="1.3.0")
        _retire_story(stories_root, "oldest", templated_under=None)
        _retire_story(stories_root, "older", templated_under="1.2.0")

        report = build_report(stories_root, tmp_path / "docs" / "defects")

        labels = _row_labels(report)
        assert [label.split(" / ")[0] for label in labels] == [
            f"templated {NOT_AVAILABLE}",
            "templated 1.2.0",
            "templated 1.3.0",
        ]


# ---------------------------------------------------------------------------
# Metrics and degradation
# ---------------------------------------------------------------------------


class TestMetrics:
    def test_flow_columns_report_the_derived_outcomes(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(stories_root, "flowed", outcomes=FULL_OUTCOMES)
        _retire_story(
            stories_root,
            "green",
            outcomes={**FULL_OUTCOMES, "first_pass_ci": True, "review_cycles": 0},
        )

        report = build_report(stories_root, tmp_path / "docs" / "defects")

        assert _cell(report, row_contains="templated 1.3.0", column="stories") == "2"
        assert _cell(report, row_contains="templated 1.3.0", column="first-pass CI") == "50% (2)"
        assert _cell(report, row_contains="templated 1.3.0", column="mean review cycles") == "3.0"
        assert _cell(report, row_contains="templated 1.3.0", column="median open→merge h") == "2.3"
        assert (
            _cell(report, row_contains="templated 1.3.0", column="median estimate delta %")
            == "-12.5%"
        )

    def test_size_columns_report_loc_and_the_render_time_churn_ratio(
        self,
        tmp_path: Path,
    ) -> None:
        """Size is context: the LOC median, and the ratio derived from raw fields.

        The recorded PR is 4256 LOC with 2399 of review churn (0.56); the second
        story halves the churn on the same size, so the cohort's median ratio is
        the mean of the two — and neither ratio is stored anywhere.
        """
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(stories_root, "churned", outcomes=FULL_OUTCOMES)
        _retire_story(
            stories_root,
            "light-touch",
            outcomes={**FULL_OUTCOMES, "review_churn_loc": 1064},
        )

        report = build_report(stories_root, tmp_path / "docs" / "defects")

        assert _cell(report, row_contains="templated 1.3.0", column="median PR LOC") == "4256.0"
        assert _cell(report, row_contains="templated 1.3.0", column="median churn ratio") == "0.41"
        sidecar = json.loads(
            (stories_root / DONE_TIER / STORIES_TIER / "churned.sidecar.json").read_text(
                encoding="utf-8"
            )
        )
        assert "churn_ratio" not in sidecar["outcomes"]

    def test_the_churn_ratio_reads_n_a_when_either_side_is_null(self, tmp_path: Path) -> None:
        """A sidecar with size but no churn has a size median and no ratio."""
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(
            stories_root,
            "sized-only",
            outcomes={**FULL_OUTCOMES, "review_churn_loc": None},
        )

        report = build_report(stories_root, tmp_path / "docs" / "defects")

        assert _cell(report, row_contains="templated 1.3.0", column="median PR LOC") == "4256.0"
        assert (
            _cell(report, row_contains="templated 1.3.0", column="median churn ratio")
            == NOT_AVAILABLE
        )

    def test_a_sidecar_without_outcomes_reads_n_a_not_zero(self, tmp_path: Path) -> None:
        """The pre-METH-105 corpus: cost columns populate, flow columns say n/a."""
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(stories_root, "legacy", outcomes=None)

        report = build_report(stories_root, tmp_path / "docs" / "defects")

        assert _cell(report, row_contains="templated 1.3.0", column="stories") == "1"
        assert (
            _cell(report, row_contains="templated 1.3.0", column="median estimate delta %")
            == "-12.5%"
        )
        for column in (
            "first-pass CI",
            "mean review cycles",
            "median open→merge h",
            "median PR LOC",
            "median churn ratio",
        ):
            assert _cell(report, row_contains="templated 1.3.0", column=column) == NOT_AVAILABLE

    def test_each_null_field_degrades_alone(self, tmp_path: Path) -> None:
        """An unmerged PR's row still reports the CI and review facts it has."""
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(
            stories_root,
            "open-pr",
            outcomes={**FULL_OUTCOMES, "merged_at": None, "open_to_merge_hours": None},
        )

        report = build_report(stories_root, tmp_path / "docs" / "defects")

        assert (
            _cell(report, row_contains="templated 1.3.0", column="median open→merge h")
            == NOT_AVAILABLE
        )
        assert _cell(report, row_contains="templated 1.3.0", column="first-pass CI") == "0% (1)"
        assert _cell(report, row_contains="templated 1.3.0", column="mean review cycles") == "6.0"

    def test_a_story_without_an_estimate_delta_reads_n_a(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(stories_root, "no-delta", delta="null")

        report = build_report(stories_root, tmp_path / "docs" / "defects")

        assert (
            _cell(report, row_contains="templated 1.3.0", column="median estimate delta %")
            == NOT_AVAILABLE
        )

    def test_an_unreadable_sidecar_is_skipped_and_logged(
        self,
        tmp_path: Path,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(stories_root, "good")
        broken = stories_root / DONE_TIER / STORIES_TIER / "broken.sidecar.json"
        broken.write_text("{not json", encoding="utf-8")

        with caplog.at_level("WARNING", logger="methodology_framework.metrics_report"):
            records = load_story_records(stories_root)

        assert [record.slug for record in records] == ["good"]
        assert "broken.sidecar.json" in caplog.text


# ---------------------------------------------------------------------------
# Escapes
# ---------------------------------------------------------------------------


class TestEscapes:
    def test_escapes_land_in_their_story_cohort_by_bucket(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        defects_dir = tmp_path / "docs" / "defects"
        _retire_story(stories_root, "leaky", templated_under="1.2.0")
        _retire_story(stories_root, "clean", templated_under="1.3.0")
        _write_defect(defects_dir, "a.json", slug="leaky", bucket="gate_gap")
        _write_defect(defects_dir, "b.json", slug="leaky", bucket="gate_gap")
        _write_defect(defects_dir, "c.json", slug="leaky", bucket="recipe_gap")

        report = build_report(stories_root, defects_dir)

        assert _cell(report, row_contains="templated 1.2.0", column="escapes: gate_gap") == "2"
        assert _cell(report, row_contains="templated 1.2.0", column="escapes: recipe_gap") == "1"
        assert _cell(report, row_contains="templated 1.3.0", column="escapes: gate_gap") == "0"

    def test_an_unjoinable_escape_is_reported_apart_not_attributed(self, tmp_path: Path) -> None:
        """A defect whose story has no sidecar is never folded into a cohort."""
        stories_root = tmp_path / "docs" / "stories"
        defects_dir = tmp_path / "docs" / "defects"
        _retire_story(stories_root, "known")
        _write_defect(defects_dir, "orphan.json", slug="retired-before-sidecars")

        report = build_report(stories_root, defects_dir)

        assert (
            _cell(report, row_contains=UNJOINED_LABEL, column="escapes: story_underspecified")
            == "1"
        )
        assert (
            _cell(report, row_contains="templated 1.3.0", column="escapes: story_underspecified")
            == "0"
        )
        assert _row_labels(report)[-1] == UNJOINED_LABEL

    def test_an_unreadable_defect_record_is_skipped_and_logged(
        self,
        tmp_path: Path,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        defects_dir = tmp_path / "docs" / "defects"
        _write_defect(defects_dir, "good.json", slug="known")
        (defects_dir / "broken.json").write_text("{not json", encoding="utf-8")

        with caplog.at_level("WARNING", logger="methodology_framework.metrics_report"):
            records = load_defect_records(defects_dir)

        assert len(records) == 1
        assert "broken.json" in caplog.text


# ---------------------------------------------------------------------------
# Rendering and CLI
# ---------------------------------------------------------------------------


class TestRenderingAndCli:
    def test_column_order_is_fixed_and_header_documents_the_pairs(self, tmp_path: Path) -> None:
        report = build_report(tmp_path / "docs" / "stories", tmp_path / "docs" / "defects")

        assert "| " + " | ".join(COLUMNS) + " |" in report
        for leading, lagging in (
            ("Lint violations", "story_underspecified"),
            ("eval pass rate", "live_incident"),
            ("Estimate variance", "drift events"),
        ):
            pair = next(
                line for line in report.splitlines() if line.startswith("- ") and leading in line
            )
            assert lagging in pair, f"{leading} is not paired with its lagging half"

    def test_an_empty_corpus_renders_a_table_rather_than_failing(self, tmp_path: Path) -> None:
        report = build_report(tmp_path / "docs" / "stories", tmp_path / "docs" / "defects")

        assert NOT_AVAILABLE in report
        assert report.endswith("\n")

    def test_cli_prints_the_report_for_the_given_roots(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _retire_story(stories_root, "flowed", outcomes=FULL_OUTCOMES)
        _write_defect(tmp_path / "docs" / "defects", "a.json", slug="flowed")

        exit_code = main(
            [
                "--stories-root",
                str(stories_root),
                "--defects-dir",
                str(tmp_path / "docs" / "defects"),
            ]
        )

        out = capsys.readouterr().out
        assert exit_code == 0
        assert _cell(out, row_contains="templated 1.3.0", column="first-pass CI") == "0% (1)"
        assert (
            _cell(out, row_contains="templated 1.3.0", column="escapes: story_underspecified")
            == "1"
        )

    def test_cohort_label_names_all_three_versions(self) -> None:
        label = Cohort("1.2.0", "1.3.0", "meth-router@1.11.0").label

        assert "1.2.0" in label
        assert "1.3.0" in label
        assert "meth-router@1.11.0" in label


# --- ACU distribution, default budget and blended cost (METH-162) -----------------

NOW = datetime(2026, 10, 18, tzinfo=UTC)

COSTED_STORY = """---
title: {slug}
jira_key: METH-1
{estimate_line}templated_under: 1.6.0
---

# {slug}

## Post-execution notes

```yaml
estimate_delta_pct: 0
agent_acus: {acus}
```
"""


def _retire_costed(
    stories_root: Path,
    slug: str,
    *,
    acus: float,
    estimate: str | None = "4h",
    merged_days_ago: float = 10,
    review_cost_usd: float | None = None,
    refutation_cost_usd: float | None = None,
) -> Path:
    """A retired story whose sidecar is built by the package's own writer."""
    done = stories_root / DONE_TIER / STORIES_TIER
    done.mkdir(parents=True, exist_ok=True)
    story = done / f"{slug}.md"
    story.write_text(
        COSTED_STORY.format(
            slug=slug,
            estimate_line=f"estimate: {estimate}\n" if estimate is not None else "",
            acus=acus,
        ),
        encoding="utf-8",
    )
    merged_at = (NOW - timedelta(days=merged_days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_story_sidecar(
        story,
        build_sidecar_payload(
            story,
            story.read_text(encoding="utf-8"),
            agent_acus=acus,
            flywheel_version="v0.13.0",
            outcomes={
                **FULL_OUTCOMES,
                "merged_at": merged_at,
                "review_cost_usd": review_cost_usd,
                "review_runs": 1 if review_cost_usd is not None else None,
                "refutation_cost_usd": refutation_cost_usd,
                "refutation_runs": 1 if refutation_cost_usd is not None else None,
            },
        ),
    )
    return story


def _bindings(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "playbook-bindings.yml"
    path.write_text('playbook_bindings:\n  PROJECT_KEY: "METH"\n' + body, encoding="utf-8")
    return path


def test_acu_distribution_groups_by_estimate_bucket(tmp_path: Path) -> None:
    root = tmp_path / "stories"
    for index, acus in enumerate((2, 4, 6, 8, 10)):
        _retire_costed(root, f"four-{index}", acus=acus, estimate="4h")
    _retire_costed(root, "eight", acus=20, estimate="8h")
    _retire_costed(root, "odd-estimate", acus=3, estimate="5h")
    _retire_costed(root, "no-estimate", acus=7, estimate=None)

    rows = {row.label: row for row in build_acu_distribution(load_story_records(root))}

    assert list(rows) == ["4h", "8h", "other"], "fixed bucket order, empty buckets omitted"
    four = rows["4h"]
    assert four.n == 5
    assert four.median == 6
    assert four.p90 == pytest.approx(9.2)
    assert four.max == 10
    assert rows["other"].n == 2, "an unlisted or missing estimate is bucketed as other"


def test_default_budget_is_p90_rounded_up_to_even(tmp_path: Path) -> None:
    root = tmp_path / "stories"
    for acus in range(1, 26):
        _retire_costed(root, f"story-{acus}", acus=acus)
    _retire_costed(root, "outside-window", acus=999, merged_days_ago=120)

    stories = load_story_records(root)

    # p90 of 1..25 is 22.6 -> next even integer 24; the 120-day-old story is excluded.
    assert default_acu_budget(stories, NOW) == 24


def test_default_budget_has_a_floor_of_ten(tmp_path: Path) -> None:
    root = tmp_path / "stories"
    for index in range(25):
        _retire_costed(root, f"cheap-{index}", acus=1.5)

    assert default_acu_budget(load_story_records(root), NOW) == 10


def test_default_budget_is_none_below_twenty_stories(tmp_path: Path) -> None:
    root = tmp_path / "stories"
    for acus in range(1, 20):
        _retire_costed(root, f"story-{acus}", acus=acus)

    assert default_acu_budget(load_story_records(root), NOW) is None
    report = build_report(root, tmp_path / "defects", now=NOW)
    assert "insufficient data" in report


def test_bindings_default_overrides_the_computed_budget(tmp_path: Path) -> None:
    root = tmp_path / "stories"
    for acus in range(1, 20):
        _retire_costed(root, f"story-{acus}", acus=acus)
    bindings = _bindings(tmp_path, "ACU_BUDGET_DEFAULT: 30\n")

    assert read_acu_bindings(bindings).budget_default == 30
    assert default_acu_budget(load_story_records(root), NOW, bindings_default=30) == 30
    report = build_report(root, tmp_path / "defects", bindings_path=bindings, now=NOW)
    assert "default budget 30 ACUs" in report


def test_distribution_table_renders_with_the_budget_footer(tmp_path: Path) -> None:
    root = tmp_path / "stories"
    for acus in range(1, 26):
        _retire_costed(root, f"story-{acus}", acus=acus)

    report = build_report(root, tmp_path / "defects", now=NOW)

    assert "### ACU distribution by estimate" in report
    assert (
        "default budget 24 ACUs = p90 of the trailing 90 days, rounded up to the next even "
        "number; soft flag at 75%"
    ) in report
    table = report.split("### ACU distribution by estimate", 1)[1]
    row = next(line for line in table.splitlines() if line.startswith("| 4h |"))
    assert row.split(" | ")[-1].rstrip(" |") == "4%", "1 of 25 stories exceeds 24 ACUs"


def test_blended_column_only_with_a_rate(tmp_path: Path) -> None:
    root = tmp_path / "stories"
    _retire_costed(root, "costed", acus=10, review_cost_usd=1.5)

    unrated = build_report(root, tmp_path / "defects", now=NOW)
    assert BLENDED_COLUMN not in unrated
    assert RATE_UNSET_FOOTER in unrated

    bindings = _bindings(tmp_path, "ACU_USD_RATE: 2.0\n")
    rated = build_report(root, tmp_path / "defects", bindings_path=bindings, now=NOW)
    assert RATE_UNSET_FOOTER not in rated
    cohorts, distribution = rated.split("### ACU distribution by estimate", 1)
    assert BLENDED_COLUMN in cohorts and BLENDED_COLUMN in distribution
    assert "21.50" in cohorts and "21.50" in distribution, "10 ACUs x 2.0 + $1.50 review"


def test_story_cost_adds_refutation_cost_and_treats_none_as_zero(tmp_path: Path) -> None:
    root = tmp_path / "stories"
    _retire_costed(root, "both", acus=10, review_cost_usd=1.5, refutation_cost_usd=0.25)
    _retire_costed(root, "neither", acus=10)

    records = {record.slug: record for record in load_story_records(root)}

    assert records["both"].refutation_cost_usd == pytest.approx(0.25)
    assert records["both"].story_cost(2.0) == pytest.approx(21.75), "20 + $1.50 + $0.25"
    assert records["neither"].refutation_cost_usd is None
    assert records["neither"].story_cost(2.0) == pytest.approx(20.0)


def test_cli_ignores_a_bindings_path_outside_the_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _bindings(tmp_path, "ACU_USD_RATE: 2.0\n")
    monkeypatch.chdir(repo)

    assert main(["--stories-root", str(repo), "--bindings", "../playbook-bindings.yml"]) == 0

    assert RATE_UNSET_FOOTER in capsys.readouterr().out


# ---------------------------------------------------------------------------
# By month, the SLO, the headline, agent commit share, published pages
# (story metrics-published-per-repo-with-time-to-main)
# ---------------------------------------------------------------------------


def _retire_merged(
    stories_root: Path,
    slug: str,
    *,
    merged_at: str,
    ready_to_merge_hours: float | None,
    first_pass_ci: bool | None = True,
    playbook: str = '"meth-router@1.14.0"',
) -> Path:
    """A retired story with flow outcomes, merged at *merged_at*."""
    return _retire_story(
        stories_root,
        slug,
        playbook=playbook,
        outcomes={
            **FULL_OUTCOMES,
            "merged_at": merged_at,
            "first_pass_ci": first_pass_ci,
            "ready_to_merge_hours": ready_to_merge_hours,
        },
    )


def _table_rows(report: str, heading: str) -> list[list[str]]:
    """The body rows of the table under *heading*."""
    section = report.split(heading, 1)[1].split("\n#", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in rows[2:]]


def test_month_rows_group_by_merged_at_calendar_month(tmp_path: Path) -> None:
    stories_root = tmp_path / "stories"
    _retire_merged(stories_root, "sep", merged_at="2026-09-30T23:00:00Z", ready_to_merge_hours=10)
    _retire_merged(
        stories_root, "oct-a", merged_at="2026-10-01T01:00:00Z", ready_to_merge_hours=20
    )
    _retire_merged(
        stories_root,
        "oct-b",
        merged_at="2026-10-15T12:00:00Z",
        ready_to_merge_hours=100,
        first_pass_ci=False,
    )
    _retire_story(stories_root, "never-merged", outcomes=None)

    rows = build_month_rows(load_story_records(stories_root))

    assert [row.month for row in rows] == ["2026-09", "2026-10"]
    assert [row.n for row in rows] == [1, 2]
    october = rows[1]
    assert october.first_pass_ci_pct == 50.0
    assert october.median_ready_to_merge_hours == 60.0
    assert october.within_slo_pct == 50.0
    assert october.median_agent_acus == 12.4


def test_a_null_acus_sidecar_counts_in_n_but_not_the_acu_median(tmp_path: Path) -> None:
    """DFCT-20261025: an unrecoverable story's sidecar carries agent_acus null."""
    stories_root = tmp_path / "stories"
    _retire_merged(
        stories_root, "costed", merged_at="2026-10-02T00:00:00Z", ready_to_merge_hours=5
    )
    _retire_story(
        stories_root,
        "orphaned",
        agent_acus=None,
        outcomes={**FULL_OUTCOMES, "merged_at": "2026-10-03T00:00:00Z"},
    )

    records = load_story_records(stories_root)
    (row,) = build_month_rows(records)

    assert sorted(r.agent_acus is None for r in records) == [False, True]
    assert row.n == 2
    assert row.median_agent_acus == 12.4


def test_slo_percentage_excludes_none_from_the_denominator(tmp_path: Path) -> None:
    stories_root = tmp_path / "stories"
    _retire_merged(stories_root, "fast", merged_at="2026-10-02T00:00:00Z", ready_to_merge_hours=5)
    _retire_merged(
        stories_root, "hand", merged_at="2026-10-03T00:00:00Z", ready_to_merge_hours=None
    )
    _retire_merged(stories_root, "slow", merged_at="2026-10-04T00:00:00Z", ready_to_merge_hours=80)

    (row,) = build_month_rows(load_story_records(stories_root))

    assert TIME_TO_MAIN_SLO_HOURS == 72
    assert row.n == 3
    assert row.within_slo_pct == 50.0


def test_slo_column_reads_n_a_when_every_ready_to_merge_is_null(tmp_path: Path) -> None:
    stories_root = tmp_path / "stories"
    _retire_merged(stories_root, "a", merged_at="2026-10-02T00:00:00Z", ready_to_merge_hours=None)
    _retire_merged(stories_root, "b", merged_at="2026-10-03T00:00:00Z", ready_to_merge_hours=None)

    (row,) = build_month_rows(load_story_records(stories_root))
    report = build_report(stories_root, tmp_path / "defects", now=NOW, by="month")

    assert row.within_slo_pct is None
    (cells,) = _table_rows(report, "## By month")
    assert cells[MONTH_COLUMNS.index(SLO_COLUMN)] == NOT_AVAILABLE
    assert "0%" not in cells[MONTH_COLUMNS.index(SLO_COLUMN)]


def test_headline_leads_the_report_with_first_pass_ci_and_the_slo(tmp_path: Path) -> None:
    stories_root = tmp_path / "stories"
    _retire_merged(stories_root, "a", merged_at="2026-10-10T00:00:00Z", ready_to_merge_hours=10)
    _retire_merged(
        stories_root,
        "b",
        merged_at="2026-10-11T00:00:00Z",
        ready_to_merge_hours=None,
        first_pass_ci=False,
    )
    _retire_merged(
        stories_root,
        "c",
        merged_at="2026-10-12T00:00:00Z",
        ready_to_merge_hours=100,
        first_pass_ci=False,
    )
    _retire_merged(stories_root, "old", merged_at="2026-01-05T00:00:00Z", ready_to_merge_hours=1)

    report = build_report(stories_root, tmp_path / "defects", now=NOW)
    lines = [line for line in report.splitlines() if line.strip()]

    assert lines[0] == "First-pass CI: 33% (n=3, last 90 days)"
    assert lines[1] == "Within 72 h ready→merge: 50% (n=2, last 90 days)"


def test_report_by_selects_the_tables(tmp_path: Path) -> None:
    stories_root = tmp_path / "stories"
    _retire_merged(stories_root, "a", merged_at="2026-10-10T00:00:00Z", ready_to_merge_hours=10)
    defects = tmp_path / "defects"

    both = build_report(stories_root, defects, now=NOW)
    cohort = build_report(stories_root, defects, now=NOW, by="cohort")
    month = build_report(stories_root, defects, now=NOW, by="month")

    assert "## Cohorts" in both and "## By month" in both
    assert "## Cohorts" in cohort and "## By month" not in cohort
    assert "## By month" in month and "## Cohorts" not in month
    assert _cell(both, row_contains="playbook meth-router@1.14.0", column=SLO_COLUMN) == "100%"
    assert (
        _cell(both, row_contains="playbook meth-router@1.14.0", column="median ready→merge h")
        == "10.0"
    )


def _git_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    return repo


def _commit(repo: Path, name: str, email: str, when: str) -> None:
    (repo / "f.txt").write_text(f"{name} {when}\n", encoding="utf-8")
    env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    subprocess.run(["git", "add", "f.txt"], cwd=repo, check=True, env=env)
    subprocess.run(
        ["git", "-c", f"user.name={name}", "-c", f"user.email={email}", "commit", "-q", "-m", "c"],
        cwd=repo,
        check=True,
        env=env,
    )


AGENT_IDENTITIES = [r"devin-ai-integration\[bot\]"]


def test_agent_commit_share_counts_matching_authors(tmp_path: Path) -> None:
    repo = _git_repo(tmp_path)
    agent = (
        "devin-ai-integration[bot]",
        "158243242+devin-ai-integration[bot]@users.noreply.github.com",
    )
    human = ("Bryan", "bryan@example.com")
    # Chronological, as on a default branch: git's --since walk stops at the
    # first commit older than the bound.
    _commit(repo, *human, "2026-09-05T10:00:00+00:00")
    _commit(repo, *agent, "2026-10-02T10:00:00+00:00")
    _commit(repo, *agent, "2026-10-03T10:00:00+00:00")
    _commit(repo, *agent, "2026-10-04T10:00:00+00:00")
    _commit(repo, *human, "2026-10-05T10:00:00+00:00")

    assert agent_commit_share(repo, "2026-10", AGENT_IDENTITIES) == 75.0
    assert agent_commit_share(repo, "2026-09", AGENT_IDENTITIES) == 0.0
    assert agent_commit_share(repo, "2026-08", AGENT_IDENTITIES) is None
    assert agent_commit_share(repo, "2026-10", [r"bryan@example\.com"]) == 25.0


def test_agent_commit_share_is_none_without_git(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="methodology_framework.metrics_report"):
        assert agent_commit_share(tmp_path / "not-a-repo", "2026-10", AGENT_IDENTITIES) is None
    assert "commit share" in caplog.text


def test_commit_share_column_is_none_without_the_bindings_key(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    stories_root = tmp_path / "stories"
    _retire_merged(stories_root, "a", merged_at="2026-10-10T00:00:00Z", ready_to_merge_hours=10)
    repo = _git_repo(tmp_path)
    _commit(repo, "devin-ai-integration[bot]", "d@example.com", "2026-10-02T10:00:00+00:00")

    with caplog.at_level(logging.INFO, logger="methodology_framework.metrics_report"):
        report = build_report(
            stories_root,
            tmp_path / "defects",
            now=NOW,
            by="month",
            bindings_path=_bindings(tmp_path, ""),
            repo_root=repo,
        )

    (cells,) = _table_rows(report, "## By month")
    assert cells[MONTH_COLUMNS.index(COMMIT_SHARE_COLUMN)] == NOT_AVAILABLE
    assert caplog.text.count("AGENT_COMMIT_IDENTITIES") == 1

    with_key = build_report(
        stories_root,
        tmp_path / "defects",
        now=NOW,
        by="month",
        bindings_path=_bindings(
            tmp_path, 'AGENT_COMMIT_IDENTITIES: ["devin-ai-integration\\\\[bot\\\\]"]\n'
        ),
        repo_root=repo,
    )
    (cells,) = _table_rows(with_key, "## By month")
    assert cells[MONTH_COLUMNS.index(COMMIT_SHARE_COLUMN)] == "100%"


def test_write_metrics_pages_writes_latest_and_the_newest_month(tmp_path: Path) -> None:
    stories_root = tmp_path / "docs" / "stories"
    _retire_merged(stories_root, "a", merged_at="2026-10-10T00:00:00Z", ready_to_merge_hours=10)
    _retire_merged(stories_root, "b", merged_at="2026-09-10T00:00:00Z", ready_to_merge_hours=90)
    out = tmp_path / "docs" / "metrics"
    out.mkdir(parents=True)
    earlier = out / "2026-09.md"
    earlier.write_text("frozen September snapshot\n", encoding="utf-8")

    written = write_metrics_pages(tmp_path, now=NOW)

    latest = (out / "latest.md").read_text(encoding="utf-8")
    assert sorted(p.name for p in written) == ["2026-10.md", "latest.md"]
    assert latest.startswith("First-pass CI: ")
    assert "## Cohorts" in latest and "## By month" in latest
    assert latest.rstrip().splitlines()[-1].startswith("Generated ")
    assert latest.rstrip().endswith("from 2 sidecars")
    assert (out / "2026-10.md").read_text(encoding="utf-8") == latest
    assert earlier.read_text(encoding="utf-8") == "frozen September snapshot\n"


def test_write_metrics_pages_leaves_a_page_whose_only_change_is_the_footer(
    tmp_path: Path,
) -> None:
    stories_root = tmp_path / "docs" / "stories"
    _retire_merged(stories_root, "a", merged_at="2026-10-10T00:00:00Z", ready_to_merge_hours=10)

    write_metrics_pages(tmp_path, now=NOW)
    first = (tmp_path / "docs" / "metrics" / "latest.md").read_text(encoding="utf-8")
    rewritten = write_metrics_pages(tmp_path, now=NOW + timedelta(hours=1))

    assert rewritten == []
    assert (tmp_path / "docs" / "metrics" / "latest.md").read_text(encoding="utf-8") == first
