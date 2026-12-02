"""Defect-record shape validator — the reader half of escape analysis (METH-101).

An escaped defect is a JSON record at ``docs/defects/<defect-id>.json``. The record
points back at the story it escaped from, so it joins the completion sidecar's
process-version cohort (:func:`methodology_framework.story_model.build_sidecar_payload`)
on ``escaped_from.story_slug`` — the reason METH-77's ``templated_under`` /
``executed_under`` stamps exist at all. Escapes recorded as retro prose cannot be
joined against a version cohort; these can.

The shape is deliberately flat and boring: it exists to be joined and grepped.
``process_versions`` is denormalized at write time — the derived facts live in the
record beside the pointer, because the story's own versions move on.

Two properties matter:

* **Fail-closed.** Unknown fields, missing required fields, bad enum values, a
  malformed id and unparseable JSON are all reported. A record this module cannot
  judge is never silently green.
* **Glob-discovered.** Every ``*.json`` in the directory is validated; there is no
  enumerated list of known records to fall out of date.

The validator reads only the repo — no credentials, no Jira.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

# Repo-relative home of the records.
DEFAULT_DEFECTS_DIR = "docs/defects"

# ``DFCT-YYYYMMDD-<slug>``: the date the defect was discovered plus a kebab slug.
DEFECT_ID_RE = re.compile(r"^DFCT-\d{8}-[a-z0-9]+(?:-[a-z0-9]+)*$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

CAUGHT_BY_KINDS = ("machinery", "review", "live_incident")
CAUSE_BUCKETS = ("story_underspecified", "recipe_gap", "gate_gap", "executor_error")
DISPOSITION_KINDS = ("regression_test", "eval_case", "rule_change", "gate_change", "accepted")

# Top-level: every field required, plus the optional pointer at the retro that
# adjudicated the escape (records predating a retro have none).
REQUIRED_FIELDS = (
    "summary",
    "discovered",
    "escaped_from",
    "caught_by",
    "cause_bucket",
    "process_versions",
    "disposition",
)
OPTIONAL_FIELDS = ("retro_ref",)

# Nested objects: field -> its required keys. Every key is required; the values
# that may legitimately be unknown are listed in _NULLABLE_KEYS below.
_NESTED_REQUIRED_KEYS: dict[str, tuple[str, ...]] = {
    "escaped_from": ("story_slug", "jira_key", "pr"),
    "caught_by": ("kind", "detail"),
    "process_versions": ("story_format_spec", "flywheel_version", "playbook"),
    "disposition": ("kind", "ref"),
}

# A process version that was never recorded machine-readably is ``null``, not a
# guess: ``playbook`` has no writer until the router gains one (METH-101 § Out of
# scope), and backfilled records cannot invent the others.
_NULLABLE_KEYS: dict[str, frozenset[str]] = {
    "process_versions": frozenset({"story_format_spec", "flywheel_version", "playbook"}),
}

_ENUMS: dict[tuple[str, str | None], tuple[str, ...]] = {
    ("cause_bucket", None): CAUSE_BUCKETS,
    ("caught_by", "kind"): CAUGHT_BY_KINDS,
    ("disposition", "kind"): DISPOSITION_KINDS,
}


@dataclass(frozen=True)
class Violation:
    """One reported violation, rendered as ``<path>: <field>: <reason>``."""

    path: str
    field: str
    reason: str

    def render(self) -> str:
        return f"{self.path}: {self.field}: {self.reason}"


def _check_string(value: object, *, allow_null: bool) -> str | None:
    """Return the reason *value* is not an acceptable string field, or None."""
    if value is None:
        return None if allow_null else "is null (a required value)"
    if not isinstance(value, str):
        return f"is {type(value).__name__}, expected string"
    if not value.strip():
        return "is empty"
    return None


def _check_nested(field: str, value: object) -> list[tuple[str, str]]:
    """Validate one nested object, returning ``(field-label, reason)`` pairs."""
    if not isinstance(value, dict):
        return [(field, f"is {type(value).__name__}, expected object")]
    problems: list[tuple[str, str]] = []
    required = _NESTED_REQUIRED_KEYS[field]
    nullable = _NULLABLE_KEYS.get(field, frozenset())
    for unknown in sorted(set(value) - set(required)):
        problems.append((f"{field}.{unknown}", "unknown field"))
    for key in required:
        label = f"{field}.{key}"
        if key not in value:
            problems.append((label, "missing required field"))
            continue
        enum = _ENUMS.get((field, key))
        if enum is not None:
            if value[key] not in enum:
                problems.append((label, f"{value[key]!r} is not one of {', '.join(enum)}"))
            continue
        reason = _check_string(value[key], allow_null=key in nullable)
        if reason is not None:
            problems.append((label, reason))
    return problems


def validate_record(record: object, *, defect_id: str | None = None) -> list[tuple[str, str]]:
    """Validate one parsed record, returning ``(field-label, reason)`` pairs.

    *defect_id* is the record's filename stem when known; it is checked against
    :data:`DEFECT_ID_RE` so a record can never be discovered under a name the id
    pattern forbids.
    """
    problems: list[tuple[str, str]] = []
    if defect_id is not None and not DEFECT_ID_RE.match(defect_id):
        problems.append(("<id>", f"{defect_id!r} does not match DFCT-YYYYMMDD-<slug>"))
    if not isinstance(record, dict):
        problems.append(("<document>", f"is {type(record).__name__}, expected a JSON object"))
        return problems

    known = set(REQUIRED_FIELDS) | set(OPTIONAL_FIELDS)
    for unknown in sorted(set(record) - known):
        problems.append((unknown, "unknown field"))

    for field in REQUIRED_FIELDS:
        if field not in record:
            problems.append((field, "missing required field"))
            continue
        if field in _NESTED_REQUIRED_KEYS:
            problems.extend(_check_nested(field, record[field]))
            continue
        enum = _ENUMS.get((field, None))
        if enum is not None:
            if record[field] not in enum:
                problems.append((field, f"{record[field]!r} is not one of {', '.join(enum)}"))
            continue
        reason = _check_string(record[field], allow_null=False)
        if reason is not None:
            problems.append((field, reason))
        elif field == "discovered" and not _DATE_RE.match(str(record[field]).strip()):
            problems.append((field, f"{record[field]!r} is not an ISO date (YYYY-MM-DD)"))

    for field in OPTIONAL_FIELDS:
        if field in record:
            reason = _check_string(record[field], allow_null=True)
            if reason is not None:
                problems.append((field, reason))

    return problems


def defect_record_files(defects_dir: Path) -> list[Path]:
    """Every record file in *defects_dir*, glob-discovered and sorted."""
    return sorted(defects_dir.glob("*.json"))


def validate_file(path: Path, display: str) -> list[Violation]:
    """Validate one record file, reporting unreadable and unparseable files."""
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [Violation(display, "<file>", f"unreadable defect record: {exc}")]
    try:
        record = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [Violation(display, "<file>", f"unparseable JSON: {exc}")]
    return [
        Violation(display, field, reason)
        for field, reason in validate_record(record, defect_id=path.stem)
    ]


def validate_defects_dir(defects_dir: Path, display_root: Path | None = None) -> list[Violation]:
    """Validate every record under *defects_dir*, sorted for a stable report."""
    root = display_root if display_root is not None else defects_dir
    violations: list[Violation] = []
    for path in defect_record_files(defects_dir):
        try:
            display = path.relative_to(root).as_posix()
        except ValueError:
            display = path.as_posix()
        violations.extend(validate_file(path, display))
    return sorted(violations, key=lambda item: (item.path, item.field, item.reason))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate every defect record in the defects directory against the record "
            "shape, fail-closed."
        )
    )
    parser.add_argument(
        "--defects-dir",
        default=DEFAULT_DEFECTS_DIR,
        help=f"Directory of defect records to validate (default: {DEFAULT_DEFECTS_DIR}).",
    )
    args = parser.parse_args(argv)

    defects_dir = Path(args.defects_dir)
    if not defects_dir.is_dir():
        print(f"{args.defects_dir}: <dir>: defects directory not found")
        return 1

    violations = validate_defects_dir(defects_dir, display_root=Path.cwd())
    for violation in violations:
        print(violation.render())
    if violations:
        print(f"\n{len(violations)} defect-record violation(s).")
        return 1
    print(f"Defect records: {len(defect_record_files(defects_dir))} record(s) valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
