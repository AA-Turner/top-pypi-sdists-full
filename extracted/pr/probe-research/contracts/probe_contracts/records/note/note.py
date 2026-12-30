"""Note: what a person or agent wrote about a run, an experiment, a project or the team."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from ..field_facts import Column, FieldFacts, Unit, ValueType, Worked
from ..records import Record
from .vocabulary import NoteKind


class Note(Record):
    """A note. A run's, experiment's and project's own note sits on its row (`notes`, `notes_version`, `notes_tokens`); the team's in `team_notes`."""

    table: ClassVar[str] = "entity_sub_notes"

    id: Annotated[UUID | None, FieldFacts("ID", ValueType.TEXT)] = None
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    kind: Annotated[NoteKind | None, FieldFacts("About a", ValueType.CHOICE, home=Worked("app.projects.notes.sub_notes:kind_of"))] = None
    project_id: Annotated[UUID | None, FieldFacts("Project", ValueType.LINK)] = None
    experiment_id: Annotated[UUID | None, FieldFacts("Experiment", ValueType.LINK)] = None
    run_id: Annotated[UUID | None, FieldFacts("Run", ValueType.LINK)] = None
    title: Annotated[str | None, FieldFacts("Title", ValueType.NAME)] = None
    body: Annotated[str, FieldFacts("Text", ValueType.TEXT)]
    version: Annotated[int | None, FieldFacts("Version", ValueType.NUMBER, home=Column("notes_version"))] = None
    chars: Annotated[int | None, FieldFacts("Characters", ValueType.COUNT)] = None
    tokens: Annotated[int | None, FieldFacts("Length", ValueType.NUMBER, unit=Unit.TOKEN)] = None
    created_by: Annotated[str | None, FieldFacts("Created by", ValueType.PERSON)] = None
    created_at: Annotated[datetime | None, FieldFacts("Created", ValueType.TIME)] = None
    updated_at: Annotated[datetime | None, FieldFacts("Updated", ValueType.TIME)] = None
