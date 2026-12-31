"""RunEdit: one change to a run's recorded data (hide, shift, scale, rename, move, set config, set the pass mark,
a name or description change, revert), kept with who made it and why, so it can be undone. How edits apply: app/runs/edits/DESIGN.md."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import BaseModel, Field

from ...compat import StrEnum
from ..field_facts import FieldFacts, ValueType
from ..records import Record


class EditOp(StrEnum):
    """What an edit does. One list for the server, SDK, CLI, MCP and dashboard."""

    # Review A4.

    HIDE = "hide"
    SHIFT_STEP = "shift_step"
    SHIFT_TIME = "shift_time"
    SCALE = "scale"
    RENAME = "rename"
    MOVE_SERIES = "move_series"
    SET_CONFIG = "set_config"
    SET_PASS_MARK = "set_pass_mark"
    # A rename or a new description, recorded by the server from every writer (never sent as an edit).
    SET_DISPLAY = "set_display"
    REVERT = "revert"


class EditState(StrEnum):
    """Where an edit is. Reads of its series carry an `edit_applying` advisory until it is applied or failed."""

    APPLYING = "applying"
    APPLIED = "applied"
    # Three failed attempts: the edit undoes what it did, then reads `failed` ("failed, nothing changed").
    ROLLING_BACK = "rolling_back"
    FAILED = "failed"


class EditPhase(StrEnum):
    """The last durable step of an apply or an undo, so a retry resumes there instead of guessing."""

    CREATED = "created"
    # Apply: originals copied to the shelf, transformed copies written, originals taken out of the main table.
    SHELVED = "shelved"
    WRITTEN = "written"
    ORIGINALS_REMOVED = "originals_removed"
    # Undo (a revert, or a failed edit rolling back): its own rows removed, then the shelf put back.
    EDITED_REMOVED = "edited_removed"
    RESTORED = "restored"


class EditActorKind(StrEnum):
    """Who made an edit: a person in the dashboard or CLI, a coding agent, the SDK (config, rewind), an import, or
    Probe itself (a title or description it generated before 2026-12-25; it writes none now)."""

    PERSON = "person"
    AGENT = "agent"
    SDK = "sdk"
    IMPORT = "import"
    PROBE = "probe"


class EditTarget(BaseModel):
    """Which recorded data an edit touches. Steps are the half-open range [from_step, to_step), clocks
    [from_time, to_time). No `keys` means every key; no `kinds` means every kind but `hardware`."""

    #: Exact keys or globs (`eval/*`).
    keys: list[str] = Field(default_factory=list)
    kinds: list[str] = Field(default_factory=list)
    #: A coordinate filter: series whose dimensions contain these.
    dimensions: dict | None = None
    from_step: int | None = None
    to_step: int | None = None
    from_time: datetime | None = None
    to_time: datetime | None = None
    #: `hide` only: the run's step events in the step range too (a rewind).
    step_events: bool = False
    #: `hide` only: these files instead of points.
    file_ids: list[UUID] = Field(default_factory=list)


class HideArgs(BaseModel):
    """`hide` takes no arguments: its target says what to hide."""


class ShiftStepArgs(BaseModel):
    """Add `by` to every step."""

    by: int


class ShiftTimeArgs(BaseModel):
    """Add `seconds` to every wall clock."""

    seconds: float


class ScaleArgs(BaseModel):
    """value -> multiply * value + add."""

    multiply: float = 1.0
    add: float = 0.0


class RenameArgs(BaseModel):
    """The target's one key becomes `to_key`."""

    to_key: str


class MoveSeriesArgs(BaseModel):
    """Bring the target's series from `from_run` into this run, optionally shifted. Needs write on both runs."""

    from_run: UUID
    shift_steps: int = 0
    shift_seconds: float = 0.0


class SetConfigArgs(BaseModel):
    """Set these config values; the old ones are kept on the edit (`config_before`)."""

    values: dict


class SetPassMarkArgs(BaseModel):
    """Set the run's pass mark (the reward a rollout with no verdict passes at); None clears it. It outranks a task's
    and the producer's mark; the edit keeps the old one (`config_before`) for Undo."""

    mark: float | None = Field(allow_inf_nan=False)


class DisplayText(BaseModel):
    """A run's name or description as it stood: its text and who composed it (`FieldSource`: `human`, `agent`,
    `lane`; None: undeclared), and whether a model wrote it (`is_generated`: search's generation stamp; None: not read)."""

    text: str | None = None
    source: str | None = None
    is_generated: bool | None = None


class SetDisplayArgs(BaseModel):
    """The run's name and description after the change, only the fields it changed (`RunEdit.display_before`
    holds them before). The server records it; it is never sent as an edit: rename through the run's PATCH."""

    name: DisplayText | None = None
    description: DisplayText | None = None


class RevertArgs(BaseModel):
    """Undo an earlier edit of this run."""

    edit_id: UUID


#: Each op's arguments model, picked once here (the server validates `args` with it, the SDK builds it).
EDIT_OP_ARGS: dict[EditOp, type[BaseModel]] = {
    EditOp.HIDE: HideArgs,
    EditOp.SHIFT_STEP: ShiftStepArgs,
    EditOp.SHIFT_TIME: ShiftTimeArgs,
    EditOp.SCALE: ScaleArgs,
    EditOp.RENAME: RenameArgs,
    EditOp.MOVE_SERIES: MoveSeriesArgs,
    EditOp.SET_CONFIG: SetConfigArgs,
    EditOp.SET_PASS_MARK: SetPassMarkArgs,
    EditOp.SET_DISPLAY: SetDisplayArgs,
    EditOp.REVERT: RevertArgs,
}


class EditCounts(BaseModel):
    """What an edit changed, for its receipt and History."""

    #: Points taken out of every read (now on the shelf).
    points: int = 0
    #: Transformed copies written back.
    written: int = 0
    timeline_events: int = 0
    files: int = 0
    findings: int = 0
    #: Identities other points already hold: refused unless the edit replaces them.
    collisions: int = 0
    config_keys: int = 0
    #: `set_pass_mark`: the run's rollouts that read passed and failed before the edit, and after it.
    passed_before: int = 0
    failed_before: int = 0
    passed_after: int = 0
    failed_after: int = 0


class RunEdit(Record):
    """An edit as every surface reads it: what, to which data, who, why, and where it is."""

    table: ClassVar[str] = "run_edits"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    run_id: Annotated[UUID, FieldFacts("Run", ValueType.LINK)]
    #: 1, 2, 3, ... per run: "edit #3".
    seq: Annotated[int, FieldFacts("Number", ValueType.NUMBER)]
    op: Annotated[EditOp, FieldFacts("Change", ValueType.CHOICE)]
    target: Annotated[EditTarget, FieldFacts("Changed data", ValueType.BLOCK)]
    #: The op's arguments (`EDIT_OP_ARGS[op]`), as sent.
    args: Annotated[dict, FieldFacts("How it changed", ValueType.BLOCK)] = Field(default_factory=dict)
    reason: Annotated[str, FieldFacts("Why", ValueType.TEXT)]
    actor_kind: Annotated[EditActorKind, FieldFacts("Made by a", ValueType.CHOICE)]
    actor: Annotated[str, FieldFacts("Made by", ValueType.PERSON)]
    session_id: Annotated[UUID | None, FieldFacts("Session", ValueType.LINK)] = None
    state: Annotated[EditState, FieldFacts("State", ValueType.STATUS)]
    phase: Annotated[EditPhase, FieldFacts("Progress", ValueType.CHOICE)]
    #: On a revert: the edit it undoes. On an undone edit: the revert that undid it.
    revert_of: Annotated[UUID | None, FieldFacts("Undoes", ValueType.LINK)] = None
    reverted_by: Annotated[UUID | None, FieldFacts("Undone by", ValueType.LINK)] = None
    counts: Annotated[EditCounts, FieldFacts("What it touched", ValueType.BLOCK)]
    #: `set_config`: the values the changed keys held before. `set_pass_mark`: `{"mark": <the edited mark before>}`.
    config_before: Annotated[dict | None, FieldFacts("Config before", ValueType.BLOCK)] = None
    #: `set_display`: the changed fields before it (`{"name": {"text", "source"}}`), what Undo writes back.
    display_before: Annotated[dict | None, FieldFacts("Text before", ValueType.BLOCK)] = None
    error: Annotated[str | None, FieldFacts("Failed because", ValueType.TEXT)] = None
    created_at: Annotated[datetime, FieldFacts("Made", ValueType.TIME)]
    applied_at: Annotated[datetime | None, FieldFacts("Applied", ValueType.TIME)] = None
