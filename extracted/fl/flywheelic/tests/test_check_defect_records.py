"""Tests for the defect-record shape validator (METH-101).

Fixtures are **producer-built**: every malformed record is a mutation of one valid
record built here, so a shape change that loosens the validator breaks these tests
instead of silently letting a malformed record through. The last test validates the
live ``docs/defects/`` directory — that test is the CI wiring for the seed records.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from methodology_framework.check_defect_records import (
    CAUGHT_BY_KINDS,
    CAUSE_BUCKETS,
    DEFAULT_DEFECTS_DIR,
    DISPOSITION_KINDS,
    OPTIONAL_FIELDS,
    REQUIRED_FIELDS,
    defect_record_files,
    main,
    validate_defects_dir,
    validate_record,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
LIVE_DEFECTS_DIR = REPO_ROOT / DEFAULT_DEFECTS_DIR

VALID_ID = "DFCT-20260815-review-skill-toolless"


def valid_record() -> dict[str, Any]:
    """One record that satisfies the shape — the base every fixture mutates."""
    return {
        "summary": "The review skill shipped with no tool grants, so reviews were toolless.",
        "discovered": "2026-08-15",
        "escaped_from": {
            "story_slug": "flywheel-reviews-its-own-prs",
            "jira_key": "METH-88",
            "pr": "https://github.com/invoice-cloud/Flywheel/pull/331",
        },
        "caught_by": {"kind": "live_incident", "detail": "Review runs produced no findings."},
        "cause_bucket": "story_underspecified",
        "process_versions": {
            "story_format_spec": "1.2.0",
            "flywheel_version": "v0.13.0",
            "playbook": None,
        },
        "disposition": {"kind": "rule_change", "ref": "METH-93"},
        "retro_ref": None,
    }


def write_record(directory: Path, record: dict[str, Any], defect_id: str = VALID_ID) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{defect_id}.json"
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return path


def fields(problems: list[tuple[str, str]]) -> set[str]:
    return {field for field, _ in problems}


def test_valid_record_has_no_problems() -> None:
    assert validate_record(valid_record(), defect_id=VALID_ID) == []


def test_unknown_top_level_field_reports() -> None:
    record = valid_record()
    record["severity"] = "high"
    problems = validate_record(record, defect_id=VALID_ID)
    assert ("severity", "unknown field") in problems


def test_unknown_nested_field_reports() -> None:
    record = valid_record()
    record["escaped_from"]["branch"] = "main"
    problems = validate_record(record, defect_id=VALID_ID)
    assert ("escaped_from.branch", "unknown field") in problems


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_each_missing_required_field_reports(field: str) -> None:
    record = valid_record()
    del record[field]
    problems = validate_record(record, defect_id=VALID_ID)
    assert (field, "missing required field") in problems


@pytest.mark.parametrize(
    ("field", "key"),
    [
        ("escaped_from", "story_slug"),
        ("escaped_from", "jira_key"),
        ("escaped_from", "pr"),
        ("caught_by", "kind"),
        ("caught_by", "detail"),
        ("process_versions", "story_format_spec"),
        ("process_versions", "flywheel_version"),
        ("process_versions", "playbook"),
        ("disposition", "kind"),
        ("disposition", "ref"),
    ],
)
def test_each_missing_nested_key_reports(field: str, key: str) -> None:
    record = valid_record()
    del record[field][key]
    problems = validate_record(record, defect_id=VALID_ID)
    assert (f"{field}.{key}", "missing required field") in problems


@pytest.mark.parametrize(
    ("field", "key", "members"),
    [
        ("cause_bucket", None, CAUSE_BUCKETS),
        ("caught_by", "kind", CAUGHT_BY_KINDS),
        ("disposition", "kind", DISPOSITION_KINDS),
    ],
)
def test_enums_accept_every_member_and_reject_others(
    field: str, key: str | None, members: tuple[str, ...]
) -> None:
    for member in members:
        record = valid_record()
        if key is None:
            record[field] = member
        else:
            record[field][key] = member
        assert validate_record(record, defect_id=VALID_ID) == []

    record = valid_record()
    label = field if key is None else f"{field}.{key}"
    if key is None:
        record[field] = "wontfix"
    else:
        record[field][key] = "wontfix"
    assert label in fields(validate_record(record, defect_id=VALID_ID))


def test_empty_and_wrongly_typed_strings_report() -> None:
    record = valid_record()
    record["summary"] = "   "
    record["escaped_from"]["jira_key"] = 101
    record["caught_by"]["detail"] = None
    problems = fields(validate_record(record, defect_id=VALID_ID))
    assert problems == {"summary", "escaped_from.jira_key", "caught_by.detail"}


def test_non_date_discovered_reports() -> None:
    record = valid_record()
    record["discovered"] = "August 2026"
    assert "discovered" in fields(validate_record(record, defect_id=VALID_ID))


def test_nested_object_of_wrong_type_reports() -> None:
    record = valid_record()
    record["disposition"] = "METH-93"
    problems = validate_record(record, defect_id=VALID_ID)
    assert ("disposition", "is str, expected object") in problems


def test_non_object_document_reports() -> None:
    problems = validate_record([valid_record()], defect_id=VALID_ID)
    assert ("<document>", "is list, expected a JSON object") in problems


@pytest.mark.parametrize(
    "defect_id",
    ["DFCT-2026-08-15-slug", "DFCT-20260815-Review_Skill", "DEFECT-20260815-slug", "notanid"],
)
def test_bad_id_pattern_reports(defect_id: str) -> None:
    problems = validate_record(valid_record(), defect_id=defect_id)
    assert "<id>" in fields(problems)


def test_nullable_process_version_and_optional_retro_ref() -> None:
    record = valid_record()
    record["process_versions"]["flywheel_version"] = None
    for field in OPTIONAL_FIELDS:
        record.pop(field, None)
    assert validate_record(record, defect_id=VALID_ID) == []

    record["retro_ref"] = "docs/retrospectives/phase-6-retro.md"
    assert validate_record(record, defect_id=VALID_ID) == []


def test_directory_is_glob_discovered_and_reports_per_file(tmp_path: Path) -> None:
    write_record(tmp_path, valid_record())
    malformed = valid_record()
    del malformed["cause_bucket"]
    write_record(tmp_path, malformed, defect_id="DFCT-20260901-max-turns-overrun")
    (tmp_path / "notes.md").write_text("not a record\n", encoding="utf-8")

    assert [path.name for path in defect_record_files(tmp_path)] == [
        f"{VALID_ID}.json",
        "DFCT-20260901-max-turns-overrun.json",
    ]
    violations = validate_defects_dir(tmp_path)
    assert [(item.path, item.field) for item in violations] == [
        ("DFCT-20260901-max-turns-overrun.json", "cause_bucket")
    ]


def test_unparseable_json_reports(tmp_path: Path) -> None:
    (tmp_path / f"{VALID_ID}.json").write_text("{ not json", encoding="utf-8")
    violations = validate_defects_dir(tmp_path)
    assert len(violations) == 1
    assert violations[0].field == "<file>"
    assert "unparseable JSON" in violations[0].reason


def test_main_fails_closed_on_malformed_and_missing_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--defects-dir", str(tmp_path / "absent")]) == 1
    assert "defects directory not found" in capsys.readouterr().out

    malformed = valid_record()
    malformed["caught_by"]["kind"] = "hunch"
    write_record(tmp_path, malformed)
    assert main(["--defects-dir", str(tmp_path)]) == 1
    assert "caught_by.kind" in capsys.readouterr().out

    write_record(tmp_path, valid_record())
    assert main(["--defects-dir", str(tmp_path)]) == 0
    assert "1 record(s) valid" in capsys.readouterr().out


def test_live_defect_records_are_valid() -> None:
    """The CI wiring: the repo's own records validate on every test run."""
    records = defect_record_files(LIVE_DEFECTS_DIR)
    assert records, f"no defect records found under {DEFAULT_DEFECTS_DIR}"
    violations = validate_defects_dir(LIVE_DEFECTS_DIR, display_root=REPO_ROOT)
    assert [item.render() for item in violations] == []
