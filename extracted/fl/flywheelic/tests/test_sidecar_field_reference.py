"""The sidecar field reference is tied to the emitted keys (METH-196).

``docs/sidecar-field-reference.md`` is part of the completion sidecar's
contract: every key the populator writes has a row, and every row names a key
the populator writes. The sidecar here is producer-built — the story-level
document from ``story_model.build_sidecar_payload``, its ``outcomes`` block from
``populate_acus.derive_story_outcomes`` (which adds ``source``) and a fully
populated ``populate_acus.StoryOutcomes.as_payload()`` — so the key set under
test is the one the code emits, never a list kept in this file.

Paths are dotted one level deep, the depth the reference's tables document:
``<key>`` for a top-level key and ``<object>.<key>`` for a key of a top-level
object. Deeper values (such as ``drift_events_by_type`` and ``authoring_stages``)
are documented in their rows' Values cells. A top-level object is documented through its members'
rows, so its own row is permitted but not required.
"""

from __future__ import annotations

import re
import types
import typing
from dataclasses import fields
from pathlib import Path

from methodology_framework.populate_acus import (
    JsonFetcher,
    StoryOutcomes,
    derive_drift_events_by_type,
    derive_story_outcomes,
)
from methodology_framework.story_model import build_sidecar_payload

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCE = REPO_ROOT / "docs" / "sidecar-field-reference.md"
TOP_LEVEL_HEADING = "Top-level fields"
NESTED_HEADING = re.compile(r"^`(?P<object>[a-z_]+)\.\*`$")

REPO_SLUG = "invoice-cloud/Flywheel"
STORY = """\
---
title: Complete story
jira_key: METH-1
templated_under: 1.8.0
---

# Complete story

## Scoping notes (pre-execution)

```yaml
playbook_version: "meth-router@1.18.0"
```

## Post-execution notes

```yaml
actual_hours: 1.5
drift_events:
  - "file_scope_drift: touched a file the story did not name"
agent_session_url: "https://app.devin.ai/sessions/0519e4ece7194e28bd47603efa4720c2"
agent_acus: 3.2
implementation_pr: "https://github.com/invoice-cloud/Flywheel/pull/620"
```
"""


def _unreadable(_path: str) -> None:
    return None


def _sample(annotation: object, content: str) -> object:
    """A non-null value of a ``StoryOutcomes`` field's declared type."""
    members = typing.get_args(annotation) if isinstance(annotation, types.UnionType) else ()
    concrete = next((arg for arg in members if arg is not type(None)), annotation)
    if typing.get_origin(concrete) is dict:
        if typing.get_args(concrete) == (str, int):
            return derive_drift_events_by_type(content)
        return {"stories": {"review_runs": 1, "lead_returns": 0}}
    samples: dict[object, object] = {int: 1, float: 1.0, str: "2026-10-23T18:10:37Z", bool: True}
    return samples[concrete]


def _produced_sidecar(tmp_path: Path) -> dict[str, object]:
    story = tmp_path / "complete-story.md"
    story.write_text(STORY, encoding="utf-8")
    fetch: JsonFetcher = _unreadable
    outcomes = derive_story_outcomes(story, tmp_path, REPO_SLUG, fetch, repo_root=tmp_path)
    assert outcomes is not None, "derive_story_outcomes produced no outcomes block"

    hints = typing.get_type_hints(StoryOutcomes)
    populated = StoryOutcomes(
        **{field.name: _sample(hints[field.name], STORY) for field in fields(StoryOutcomes)}
    )
    assert all(value is not None for value in populated.as_payload().values())

    payload = build_sidecar_payload(
        story,
        STORY,
        agent_acus=3.2,
        session_url="https://app.devin.ai/sessions/0519e4ece7194e28bd47603efa4720c2",
        session_id="0519e4ece7194e28bd47603efa4720c2",
        session_status="suspended",
        flywheel_version="v1.0.0",
        written_at="2026-10-23T19:53:34+00:00",
        outcomes={**populated.as_payload(), **outcomes},
    )
    assert payload["schema_version"] == 1
    return dict(payload)


def _emitted_paths(payload: dict[str, object]) -> tuple[set[str], set[str]]:
    """(required leaf paths, permitted object paths) of *payload*."""
    leaves: set[str] = set()
    objects: set[str] = set()
    for key, value in payload.items():
        if isinstance(value, dict):
            objects.add(key)
            leaves.update(f"{key}.{member}" for member in value)
        else:
            leaves.add(key)
    return leaves, objects


def _reference_labels() -> dict[str, set[str]]:
    """Every backticked first-column label of the reference's tables, by table."""
    tables: dict[str, set[str]] = {}
    prefix: str | None = None
    for line in REFERENCE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line.removeprefix("## ").strip()
            nested = NESTED_HEADING.match(heading)
            if heading == TOP_LEVEL_HEADING:
                prefix = ""
            elif nested is not None:
                prefix = f"{nested['object']}."
            else:
                prefix = None
            continue
        if prefix is None or not line.startswith("| "):
            continue
        first_cell = line.split("|")[1]
        labels = re.findall(r"`([^`]+)`", first_cell)
        tables.setdefault(heading, set()).update(f"{prefix}{label}" for label in labels)
    return tables


def test_reference_has_the_two_field_tables() -> None:
    tables = _reference_labels()
    assert set(tables) == {TOP_LEVEL_HEADING, "`outcomes.*`"}, sorted(tables)
    assert all(tables.values()), tables


def test_every_emitted_sidecar_path_has_a_reference_row(tmp_path: Path) -> None:
    leaves, objects = _emitted_paths(_produced_sidecar(tmp_path))
    labels = set().union(*_reference_labels().values())
    missing = sorted(leaves - labels)
    assert not missing, (
        f"{len(missing)} sidecar path(s) emitted by the producers have no row in "
        f"{REFERENCE.relative_to(REPO_ROOT)}: {', '.join(missing)} "
        f"(producers emit {len(leaves)} leaf paths plus {len(objects)} object paths; "
        f"the reference labels {len(labels)} paths)"
    )


def test_every_reference_row_is_an_emitted_sidecar_path(tmp_path: Path) -> None:
    leaves, objects = _emitted_paths(_produced_sidecar(tmp_path))
    labels = set().union(*_reference_labels().values())
    retired = sorted(labels - leaves - objects)
    assert not retired, (
        f"{len(retired)} row label(s) in {REFERENCE.relative_to(REPO_ROOT)} name no path "
        f"the producers emit: {', '.join(retired)} "
        f"(producers emit {len(leaves)} leaf paths plus {len(objects)} object paths; "
        f"the reference labels {len(labels)} paths)"
    )
