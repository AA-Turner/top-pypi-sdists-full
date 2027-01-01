"""Relation: one thing that came from, used or replaced another, and how we know."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from ..field_facts import OPEN_FIELD, FieldFacts, Key, Unit, ValueType, Worked
from ..records import Record
from .vocabulary import LineageProvenance, LineageRelation, RelationEnd, UseRole


class Relation(Record):
    """A link between two records, read from its source to its target."""

    table: ClassVar[str] = "relations"

    # None on a link worked out on read (`derived`): it has no row.
    id: Annotated[UUID | None, FieldFacts("ID", ValueType.TEXT)] = None
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    source_type: Annotated[RelationEnd, FieldFacts("From kind", ValueType.CHOICE)]
    source_id: Annotated[UUID, FieldFacts("From", ValueType.LINK)]
    relation: Annotated[LineageRelation, FieldFacts("Relation", ValueType.CHOICE)]
    target_type: Annotated[RelationEnd, FieldFacts("To kind", ValueType.CHOICE)]
    target_id: Annotated[UUID, FieldFacts("To", ValueType.LINK)]
    reason: Annotated[str | None, FieldFacts("Why", ValueType.TEXT)] = None
    provenance: Annotated[LineageProvenance | None, FieldFacts("How we know", ValueType.CHOICE)] = None
    derived: Annotated[bool, FieldFacts("Worked out", ValueType.YES_NO, home=Worked("app.projects.lineage.rows:relation_rows_sql"))] = False
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME)]
    meta: Annotated[dict, OPEN_FIELD] = Field(default_factory=dict)
    # Keys of `meta` our code reads.
    roles: Annotated[list[UseRole], FieldFacts("Used as", ValueType.CHOICE, is_public=True, is_list=True, home=Key("meta", "roles"))] = Field(default_factory=list)
    share: Annotated[float | None, FieldFacts("Share", ValueType.NUMBER, unit=Unit.RATIO, is_public=True, home=Key("meta", "share"))] = None
    pinned: Annotated[dict | None, FieldFacts("Version pinned", ValueType.BLOCK, home=Key("meta", "pinned"))] = None
    pin: Annotated[str | None, FieldFacts("Pinned version", ValueType.CHOICE, home=Key("meta", "pin"))] = None
    #: The config lines that named the target.
    declared: Annotated[list[dict], FieldFacts("Declared in", ValueType.BLOCK, is_list=True, home=Key("meta", "declared"))] = Field(default_factory=list)
    evidence: Annotated[list[dict], FieldFacts("Evidence", ValueType.BLOCK, is_list=True, home=Key("meta", "evidence"))] = Field(default_factory=list)
    basis: Annotated[str | None, FieldFacts("Worked out from", ValueType.CHOICE, home=Key("meta", "basis"))] = None
    check: Annotated[bool | None, FieldFacts("Same files as a version", ValueType.YES_NO, home=Key("meta", "check"))] = None
    fingerprint: Annotated[str | None, FieldFacts("Fingerprint", ValueType.TEXT, home=Key("meta", "fingerprint"))] = None
    via: Annotated[str | None, FieldFacts("Written with", ValueType.CHOICE, home=Key("meta", "via"))] = None
    by: Annotated[str | None, FieldFacts("Written by", ValueType.PERSON, home=Key("meta", "by"))] = None
    backfill: Annotated[str | None, FieldFacts("Filled in later by", ValueType.CHOICE, home=Key("meta", "backfill"))] = None
