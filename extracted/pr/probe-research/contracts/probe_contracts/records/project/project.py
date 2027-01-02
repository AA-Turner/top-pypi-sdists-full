"""Project: where research is filed, what it is for, and who may read and write it."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import AliasChoices, Field

from ...compat import StrEnum
from ..field_facts import PUBLIC_OPEN_FIELD, Column, FieldFacts, Key, ValueType, Worked
from ..records import Record


class ProjectKind(StrEnum):
    """What a project is FOR. Presentation + generation steering only."""

    TRAINING = "training"
    EVALUATION = "evaluation"
    #: `research` was retired by 0529 (D24): papers are a list on every project. Still accepted on
    #: input and stored as `general` (app/shared/vocab/kinds.py); no row is `research` (0530).
    GENERAL = "general"
    #: 0231. Structural, not intent: a leaf answering one question, held by 3 CHECKs (DESIGN.md). `kind`
    #: never changes into or out of it, so reclassifying is create-and-move, never a PATCH.
    EXPERIMENT = "experiment"


class Project(Record):
    """A project as every surface reads it (the list row's fields)."""

    table: ClassVar[str] = "projects"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    # Nullable on the READ path only: rows written before 0019 may carry none.
    workspace_id: Annotated[UUID | None, FieldFacts("Workspace", ValueType.LINK)]
    slug: Annotated[str, FieldFacts("Address", ValueType.TEXT, is_public=True)]
    # A plain `str` over a nullable column (0095): an unnamed project reads as its slug.
    name: Annotated[str, FieldFacts("Name", ValueType.NAME, is_public=True)]
    choice_label: Annotated[str | None, FieldFacts(
        "Project label", ValueType.TEXT, home=Worked("app.projects.list_rows.choices:get_choice_label"),
    )] = None
    description: Annotated[str | None, FieldFacts("Description", ValueType.TEXT, is_public=True)] = None
    # Server-stamped creator (0081); NULL on pre-0081 rows, which read as "unknown".
    created_by: Annotated[str | None, FieldFacts("Created by", ValueType.PERSON)] = None
    # An experiment's project; null on a project (projects are flat).
    parent_project_id: Annotated[UUID | None, FieldFacts("Parent project", ValueType.LINK, home=Column("project_id", table="experiments"))] = None
    # 0149. An answer keeps it plain text: an enum-validated read would 500 a rolling deploy once a new member
    # widens the CHECK first.
    kind: Annotated[ProjectKind, FieldFacts("Type", ValueType.CHOICE, is_public=True)] = ProjectKind.GENERAL
    # 0219, derived from `write_setting` since 0224; kept for older readers.
    access_mode: Annotated[str, FieldFacts("Access", ValueType.ACCESS, home=Worked("app.accounts.access_groups.access_groups:legacy_mode"))] = "inherit"
    # 0221. The two named settings that replace access_mode.
    read_setting: Annotated[str, FieldFacts("Who can read", ValueType.ACCESS)] = "inherit"
    write_setting: Annotated[str, FieldFacts("Who can write", ValueType.ACCESS)] = "inherit"
    # The team's project pin, when the Projects table asks for pinned order.
    is_pinned: Annotated[bool | None, FieldFacts("Pinned", ValueType.YES_NO, home=Worked("app.projects.list_rows.list_rows:_get_candidates"))] = None
    # Index in the existing dashboard series palette, within this viewer's workspace lens.
    palette_index: Annotated[int | None, FieldFacts(
        "Project color", ValueType.NUMBER, home=Worked("app.runs.telemetry.series.gallery.opening.labels:get_palette_index"),
    )] = None
    # 0219. Whether THIS CALLER may edit it. None = not computed, never false.
    writable: Annotated[bool | None, FieldFacts("Can edit", ValueType.ACCESS, home=Worked("app.projects.workspaces.writers:node_writable"))] = None
    # May the caller turn its public link on or off: `writable`, or a read-only seat where a member could write.
    can_share: Annotated[bool | None, FieldFacts("Can share", ValueType.ACCESS, home=Worked("app.projects.workspaces.writers:get_can_share_sql"))] = None
    # 0219. The node the access rule comes from (the column is `governing_node_id`).
    governed_by: Annotated[UUID | None, FieldFacts("Access rule comes from", ValueType.LINK, home=Column("governing_node_id"))] = Field(
        default=None,
        validation_alias=AliasChoices("governed_by", "governing_node_id"),
    )
    group_id: Annotated[UUID | None, FieldFacts("Group ID", ValueType.LINK)] = None
    # 0752. The NAME of the one group it is in, for the whole team. None = no group (always, on an experiment).
    group: Annotated[str | None, FieldFacts("Group", ValueType.LINK, home=Column("name", table="project_groups"))] = None
    tags: Annotated[list[str], FieldFacts("Tags", ValueType.TEXT, is_list=True)] = Field(default_factory=list)
    # Page metadata is private. The pins service filters placements before returning them.
    view_layout: Annotated[dict | None, FieldFacts("Page layout", ValueType.BLOCK)] = None
    metadata: Annotated[dict, PUBLIC_OPEN_FIELD] = Field(default_factory=dict)
    # 0118. DERIVED from the `[README](repo url)` embed in the project document.
    repo: Annotated[str | None, FieldFacts("Code", ValueType.LINK)] = None
    # 0134. Attached code sources (active + suggested + missing). None = not computed.
    code_source_count: Annotated[int | None, FieldFacts("Code sources", ValueType.COUNT, home=Worked("app.projects.api.listing:_build_project_list_sql"))] = None
    # What the list and the header count: every run under it, its experiments' too, hidden ones left out unless asked for.
    run_count: Annotated[int | None, FieldFacts("Runs", ValueType.COUNT, home=Worked("app.projects.run_counts.reads:fetch_project_states"))] = None
    # Keys of `metadata` our code reads.
    overview: Annotated[dict | None, FieldFacts("Page", ValueType.BLOCK, is_public=True, home=Key("metadata", "overview"))] = None
    demo: Annotated[dict | None, FieldFacts("Example project", ValueType.BLOCK, is_public=True, home=Key("metadata", "demo"))] = None
    generated_fields: Annotated[list[str], FieldFacts("Written by Probe", ValueType.TEXT, is_public=True, is_list=True, home=Key("metadata", "generated_fields"))] = Field(default_factory=list)
    trash_id: Annotated[UUID | None, FieldFacts("In the trash", ValueType.LINK)] = None
    origin_session_id: Annotated[str | None, FieldFacts("Session", ValueType.LINK)] = None
    # 0159. Everyone with a row on this project or beneath it. None = not computed
    # (and always None for service tokens), never "no contributors".
    contributor_user_ids: Annotated[list[UUID] | None, FieldFacts("Contributors", ValueType.PERSON, home=Column("user_id", table="project_contributors"), is_list=True)] = None
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME, is_public=True)]
    updated_at: Annotated[datetime, FieldFacts("Updated", ValueType.TIME, is_public=True)]
