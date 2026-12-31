"""Checkpoint: a file a run saved its weights to, with the step it holds and whether it is the best one."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import Column, FieldFacts, Key, Unit, ValueType, Worked
from ..file import FileDisk
from ..records import Record


class Checkpoint(Record):
    """A saved checkpoint. It is a file (`File`) with a few more facts, kept under keys of the file's `meta`."""

    table: ClassVar[str] = "artifacts"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    run_id: Annotated[UUID | None, FieldFacts("Training run", ValueType.LINK, is_public=True)] = None
    name: Annotated[str, FieldFacts("Name", ValueType.NAME, is_public=True)]
    size_bytes: Annotated[int | None, FieldFacts("Size", ValueType.NUMBER, unit=Unit.BYTE, is_public=True)] = None
    # `stored`: Probe was asked to hold the bytes; `reference`: a link to the team's own storage.
    stored: Annotated[str | None, FieldFacts("Storage", ValueType.CHOICE, home=Worked("app.files.catalog.summaries.checkpoints:read_checkpoint_summaries"))] = None
    # The step the weights hold: the save's own, else the file's.
    step: Annotated[int | None, FieldFacts("Step", ValueType.NUMBER, unit=Unit.STEP, is_public=True, home=Worked("app.files.catalog.checkpoints.checkpoints:step_of"))] = None
    best: Annotated[bool | None, FieldFacts("Ranked best when saved", ValueType.YES_NO, is_public=True, home=Key("meta", "best"))] = None
    # What every list says: never true on a save the run was rewound past. Null on a file that is no checkpoint.
    is_best: Annotated[bool | None, FieldFacts("Best", ValueType.YES_NO, home=Worked("app.files.catalog.checkpoints.checkpoints:is_best"))] = None
    monitor: Annotated[str | None, FieldFacts("Judged by", ValueType.LINK, home=Key("meta", "monitor"))] = None
    score: Annotated[float | None, FieldFacts("Saved score", ValueType.NUMBER, home=Key("meta", "score"))] = None
    mode: Annotated[str | None, FieldFacts("Better when", ValueType.CHOICE, home=Key("meta", "mode"))] = None
    rewound: Annotated[dict | None, FieldFacts("Rewound past", ValueType.BLOCK, home=Key("meta", "rewound"))] = None
    is_rewound: Annotated[bool | None, FieldFacts("Rewound", ValueType.YES_NO, home=Worked("app.files.catalog.checkpoints.checkpoints:is_rewound"))] = None
    rewound_to_step: Annotated[int | None, FieldFacts("Rewind", ValueType.NUMBER, unit=Unit.STEP, home=Worked("app.files.catalog.checkpoints.checkpoints:get_rewound_step"))] = None
    inputs_at_save: Annotated[list[dict], FieldFacts("Trained on", ValueType.LINK, is_list=True, home=Key("meta", "inputs_at_save"))] = Field(default_factory=list)
    inputs_saved: Annotated[dict | None, FieldFacts("Inputs kept", ValueType.BLOCK, home=Key("meta", "inputs_saved"))] = None
    members: Annotated[list[str], FieldFacts("Files", ValueType.TEXT, is_list=True, home=Key("meta", "members"))] = Field(default_factory=list)
    via: Annotated[str | None, FieldFacts("Marked best by", ValueType.CHOICE, home=Key("meta", "via"))] = None
    upload: Annotated[str | None, FieldFacts("Upload", ValueType.CHOICE, home=Key("meta", "upload"))] = None
    deleted: Annotated[bool | None, FieldFacts("State", ValueType.YES_NO, home=Key("meta", "deleted"))] = None
    disk: Annotated[FileDisk | None, FieldFacts("Kept on", ValueType.CHOICE, home=Key("meta", "disk"))] = None
    checked: Annotated[dict | None, FieldFacts("Checked there", ValueType.BLOCK, home=Key("meta", "checked"))] = None
    weights_version: Annotated[int | None, FieldFacts("Weights version", ValueType.LINK, home=Column("version", table="weight_versions"))] = None
    # The run's metrics at that step.
    at_step: Annotated[list[dict], FieldFacts("Scores", ValueType.NUMBER, is_list=True, home=Worked("app.files.catalog.checkpoints.reads:checkpoint_detail"))] = Field(default_factory=list)
    created_at: Annotated[datetime, FieldFacts("Saved", ValueType.TIME, is_public=True)]
