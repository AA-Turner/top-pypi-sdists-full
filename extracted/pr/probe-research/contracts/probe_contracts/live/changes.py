"""`GET /live/changes`: which sections of a page moved since a cursor, so an open page re-reads only those."""

from __future__ import annotations

from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from ..compat import StrEnum
from .scopes import MAX_REF_CHARS

#: More runs (or experiments) moved than this: the answer names none of them, and the reader re-reads the whole list.
MAX_NAMED_CHANGES = 50
#: More projects and experiments active than this: the answer names none of them, and a board reads itself again.
MAX_ACTIVE_ITEMS = 500


class PageSection(StrEnum):
    """A part of a page that is read again as one. A section says too much rather than too little: a page re-reads it
    when anything it draws there may have changed."""

    DETAILS = "details"  # name, status, config, tags, stage, settings, alerts, trash
    CONTENTS = "contents"  # which runs, experiments and groups are filed here
    METRICS = "metrics"
    SAMPLES = "samples"
    FILES = "files"
    LINEAGE = "lineage"  # links, inputs, outputs, used files
    NOTES = "notes"
    SUMMARY = "summary"
    PINS = "pins"
    PANES = "panes"
    CHARTS = "charts"  # chart settings, key metrics, chart views, picks
    SESSIONS = "sessions"
    PLANS = "plans"
    DECISIONS = "decisions"
    THREADS = "threads"  # a project's research threads; in `team`: of any project this reader can open
    ACCESS = "access"  # who may read or edit, sharing, contributors
    SOURCES = "sources"  # code, documents and trackers attached to a project
    EDITS = "edits"  # a run's History
    LOGS = "logs"
    COMPUTE = "compute"
    COMMANDS = "commands"  # what someone asked a run to do
    PAPERS = "papers"
    # The team's own, in `team` only.
    MEMBERS = "members"
    WORKSPACES = "workspaces"
    ACCOUNT = "account"  # plan, limits, a person's settings


class SectionChangedData(BaseModel):
    """`section.changed`: a write that has no kind of its own moved this section of `refs`."""

    section: PageSection


class LiveChangesQuery(BaseModel):
    """`GET /live/changes` query. An unreadable or unknown project or run is 404, never 403."""

    model_config = ConfigDict(extra="forbid")

    #: An id or a slug; an experiment is named the same way.
    project: str | None = Field(default=None, min_length=1, max_length=MAX_REF_CHARS)
    run: str | None = Field(default=None, min_length=1, max_length=MAX_REF_CHARS)
    #: The last answer's `cursor`, or the page's opening read's.
    since: int = Field(ge=0)
    #: Asked by an open canvas: also what its cards draw (`LiveChanges.board`). The last answer's `board.read_at`, or the
    #: canvas's own `generated_at`. With `project`: that project's canvas, else the team's.
    board_since: AwareDatetime | None = None


class MovedItem(BaseModel):
    """A run or experiment that moved, and which of its sections."""

    id: UUID
    sections: list[PageSection]


class ActiveItem(BaseModel):
    """A project or experiment changed lately, or one of its runs received data."""

    id: UUID
    updated_at: AwareDatetime


class BoardChanges(BaseModel):
    """What moved on a canvas. Data that reaches a run sends no notice, only a new `updated_at`: a canvas draws that from
    `active` and reads itself again only when `has_moved`."""

    #: A card, a link, a group or a name this reader can see moved, or this server cannot tell: read the canvas again.
    has_moved: bool
    #: Every project and experiment this reader can open that was active since the time asked or shortly before it, so
    #: some repeat. None: over `MAX_ACTIVE_ITEMS`, read the canvas again.
    active: list[ActiveItem] | None
    #: Send it as the next `board_since`.
    read_at: AwareDatetime


class LiveChanges(BaseModel):
    """What moved after `since`, for this reader. Nothing in it names or counts a project they cannot open."""

    #: Send it as the next `since`.
    cursor: int = Field(ge=0)
    #: False: this server cannot tell what moved since then (it restarted, or it was too long ago). Read the page again.
    is_known: bool
    #: The team's own sections; `contents`: some run, experiment or project this reader can open moved.
    team: list[PageSection] = Field(default_factory=list)
    project: list[PageSection] = Field(default_factory=list)
    run: list[PageSection] = Field(default_factory=list)
    #: The project's runs and experiments that moved. None: over `MAX_NAMED_CHANGES`, read the whole list again.
    runs: list[MovedItem] | None = Field(default_factory=list)
    experiments: list[MovedItem] | None = Field(default_factory=list)
    #: When the asked run last received data (metrics, logs, timeline events, samples), which sends no notice of its own. Another
    #: value than last time: its data sections moved.
    run_data_at: AwareDatetime | None = None
    #: Another value than last time: an event the server adds to the asked run's timeline is new, gone or changed (what its
    #: machines told, its checkpoints, why it ended), which sends no notice of its own.
    timeline_revision: str | None = None
    #: With `project` and no `run`: the same, for any run of the project the page belongs to.
    project_data_at: AwareDatetime | None = None
    #: `set_revision` of this caller's `GET /v1/client/messages` now. None: no notice applies.
    notices_revision: str | None = None
    #: This person's switches as this server holds them, keyed as `GET /auth/me`'s `features`. One that differs from the
    #: page's own: read the account again. A switch not named is not known here yet. None: the caller is not a person.
    features: dict[str, bool] | None = None
    #: Only when `board_since` was sent and `is_known`.
    board: BoardChanges | None = None
