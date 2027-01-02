"""Run: one execution of a piece of work, its lifecycle status and how it relates to a parent run."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field

from ...compat import StrEnum
from ..field_facts import PUBLIC_OPEN_FIELD, Column, FieldFacts, Key, Unit, ValueType, Worked
from ..file import FileStorage
from ..records import Record
from .hardware_gap import HardwareGap
from .silence import SilenceReason
from .silence_facts import SilenceFacts
from .status import RunStatus


class RunType(StrEnum):
    """What a run is, as its creator declares it. Training and evaluation are phases inside a run, not types.
    The RL views (Rollouts summaries, Compute timeline, Trials) follow `rl`; recorded samples show on any type.
    Never guessed from metric names: an undeclared run reads `general` ("Other")."""

    # 0495, `sft` 0515; DESIGN.md (run.py).

    GENERAL = "general"
    #: Supervised fine-tuning on fixed examples: TRL's SFTTrainer, or a script that says so.
    SFT = "sft"
    #: Rollouts in an environment scored by a reward: an RL trainer's run, or a Harbor agent eval.
    RL = "rl"


class ParentRelation(StrEnum):
    FORK = "fork"
    RESUME = "resume"
    RETRY = "retry"
    BRANCH = "branch"


class RunCounts(BaseModel):
    """Child-row tallies nested under RunOut.counts (dashboard contract)."""

    timeline_events: int
    metrics: int
    artifacts: int


class Run(Record):
    """A run as every surface reads it: the field set of the frozen ingest response.

    Detail-only reads (slug, project, writer, mirror state) are added by the
    projections that serve them, never here, so the ingest response cannot grow.
    """

    table: ClassVar[str] = "runs"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    # None = a project-direct run (0054-0058). Required-nullable on purpose (no default): it stays in the
    # schema's `required` set, so the frozen ingest response reads "may be null", never "may be absent".
    experiment_id: Annotated[UUID | None, FieldFacts("Experiment", ValueType.LINK, is_public=True)]
    name: Annotated[str, FieldFacts("Name", ValueType.NAME, is_public=True)]
    status: Annotated[RunStatus, FieldFacts("Status", ValueType.STATUS, is_public=True)]
    source: Annotated[str, FieldFacts("Sent by", ValueType.CHOICE, is_public=True)]
    external_id: Annotated[str | None, FieldFacts("ID at the sender", ValueType.TEXT)] = None
    parent_run_id: Annotated[UUID | None, FieldFacts("Parent", ValueType.LINK, is_public=True)] = None
    parent_relation: Annotated[ParentRelation | None, FieldFacts("How it follows its parent", ValueType.CHOICE, is_public=True)] = None
    group_id: Annotated[UUID | None, FieldFacts("Run group", ValueType.LINK, is_public=True)] = None
    config: Annotated[dict, FieldFacts("Config", ValueType.MAP, is_public=True, public_cut="app.accounts.sharing.public.machines.answers:cut_config")] = Field(default_factory=dict)
    tags: Annotated[list[str], FieldFacts("Tags", ValueType.TEXT, is_public=True, is_list=True)] = Field(default_factory=list)
    #: Headline scalars, one value each, no step axis (`{"final_exact_match": 0.336}`). Renamed from
    #: `summary`, still accepted on input (and emitted by the wire shapes for one release).
    summary_metrics: Annotated[dict, FieldFacts("Summary", ValueType.MAP, is_public=True, public_cut="app.accounts.sharing.public.close_facts:build_public_summary", home=Column("summary"))] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("summary_metrics", "summary"),
    )
    # Page metadata is private. The pins service filters placements before returning them.
    view_layout: Annotated[dict | None, FieldFacts("Page layout", ValueType.BLOCK)] = None
    metadata: Annotated[dict, PUBLIC_OPEN_FIELD] = Field(default_factory=dict)
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME, is_public=True)]
    started_at: Annotated[datetime | None, FieldFacts("Started", ValueType.TIME, is_public=True)] = None
    ended_at: Annotated[datetime | None, FieldFacts("Ended", ValueType.TIME, is_public=True)] = None
    # To now while the run is open.
    duration_seconds: Annotated[float | None, FieldFacts("Duration", ValueType.NUMBER, unit=Unit.SECOND, home=Worked("app.runs.listing.filters:make_duration_sql"))] = None
    labeled_point_budget: Annotated[int | None, FieldFacts("Labelled point limit", ValueType.COUNT, is_public=True)] = None
    # Labeled-point consumption (0060 counter): folded from actually-inserted rows.
    labeled_point_count: Annotated[int, FieldFacts("Labelled points", ValueType.COUNT, is_public=True)] = 0
    counts: Annotated[RunCounts | None, FieldFacts("Counts", ValueType.BLOCK, is_public=True, home=Worked("app.runs.runs:fetch_run_with_counts"))] = None
    # The different GPUs it holds now.
    gpu_count: Annotated[int | None, FieldFacts("GPUs", ValueType.COUNT, home=Worked("app.compute.reads.live_cards.live_cards:count_held_gpus"))] = None
    # What the detail and list reads add (`RunDetailOut`), never the frozen ingest `RunOut`: a projection picks by name.
    project_id: Annotated[UUID | None, FieldFacts("Project", ValueType.LINK, is_public=True)] = None
    slug: Annotated[str | None, FieldFacts("Address", ValueType.TEXT, is_public=True)] = None
    description: Annotated[str | None, FieldFacts("Description", ValueType.TEXT, is_public=True)] = None
    repo: Annotated[str | None, FieldFacts("Code", ValueType.LINK)] = None
    created_by: Annotated[str | None, FieldFacts("Created by", ValueType.PERSON)] = None
    updated_at: Annotated[datetime | None, FieldFacts("Updated", ValueType.TIME, is_public=True)] = None
    run_type: Annotated[RunType, FieldFacts("Type", ValueType.CHOICE, is_public=True)] = RunType.GENERAL
    hidden: Annotated[bool, FieldFacts("Hidden", ValueType.YES_NO, is_public=True)] = False
    trash_id: Annotated[UUID | None, FieldFacts("In the trash", ValueType.LINK)] = None
    origin_session_id: Annotated[str | None, FieldFacts("Session", ValueType.LINK)] = None
    # How far it is.
    current_step: Annotated[int | None, FieldFacts("Step", ValueType.NUMBER, unit=Unit.STEP, is_public=True, home=Worked("app.runs.presentation:make_current_step_sql"))] = None
    total_steps: Annotated[int | None, FieldFacts("Total steps", ValueType.NUMBER, unit=Unit.STEP, is_public=True)] = None
    #: One number per metric key a list asked for.
    latest_metrics: Annotated[dict | None, FieldFacts("Results", ValueType.MAP, home=Worked("app.runs.metrics.run_values:metric_values"))] = None
    #: What Probe flagged, newest first.
    flagged: Annotated[dict | None, FieldFacts("Flagged", ValueType.BLOCK, home=Worked("app.runs.reads.run_flags:load_run_flags"))] = None
    metric_expectations: Annotated[dict, FieldFacts("Expected ranges", ValueType.BLOCK)] = Field(default_factory=dict)
    # Whether it is alive. The clocks are the newer of the run's row and its `run_liveness` row.
    alive: Annotated[bool | None, FieldFacts("Live", ValueType.YES_NO, is_public=True, home=Worked("app.runs.lifecycle.liveness_store:get_live_run_sql"))] = None
    last_activity_at: Annotated[datetime | None, FieldFacts("Last heard", ValueType.TIME, home=Worked("app.runs.lifecycle.liveness_store:get_activity_at_sql"))] = None
    last_heartbeat_at: Annotated[datetime | None, FieldFacts("Last heartbeat", ValueType.TIME, home=Worked("app.runs.lifecycle.liveness_store:get_owner_heartbeat_at_sql"))] = None
    observer_heartbeat_at: Annotated[datetime | None, FieldFacts("Last seen by its watcher", ValueType.TIME, home=Worked("app.runs.lifecycle.liveness_store:get_observer_heartbeat_at_sql"))] = None
    waiting_again_since: Annotated[datetime | None, FieldFacts("Waiting since", ValueType.TIME)] = None
    #: Set while the run is `crashed` and said nothing of why itself.
    silence_reason: Annotated[SilenceReason | None, FieldFacts("Why it went quiet", ValueType.CHOICE, is_public=True)] = None
    #: When and where, as far as it is known: for the team only, beside the reason.
    silence_facts: Annotated[SilenceFacts | None, FieldFacts("When and where it went quiet", ValueType.BLOCK)] = None
    #: When it last became Live, set by the database (0813); unset while it waits again. A project's row follows the live
    #: run that went live first.
    went_live_at: Annotated[datetime | None, FieldFacts("Went live", ValueType.TIME)] = None
    attached_at: Annotated[datetime | None, FieldFacts("Script connected", ValueType.TIME)] = None
    liveness_mode: Annotated[str | None, FieldFacts("Watched by", ValueType.CHOICE)] = None
    write_epoch: Annotated[int, FieldFacts("Attempt", ValueType.NUMBER)] = 0
    #: Unset (an older run, or nobody chose) reads `upload`.
    file_storage: Annotated[FileStorage | None, FieldFacts("Files kept in", ValueType.CHOICE)] = None
    sdk_version: Annotated[str | None, FieldFacts("Probe version", ValueType.TEXT)] = None
    #: Null when nothing is missing, or nothing Probe keeps explains it.
    hardware_gap: Annotated[HardwareGap | None, FieldFacts("Why it has no hardware readings", ValueType.CHOICE, home=Worked("app.runs.lifecycle.sdk_version:get_hardware_gap"))] = None
    env_ref: Annotated[str | None, FieldFacts("Environment", ValueType.LINK)] = None
    foreign_keys: Annotated[dict, FieldFacts("IDs in other tools", ValueType.MAP)] = Field(default_factory=dict)
    # Keys of `metadata` and `summary` our code reads. `metadata` still shows each as sent. The database copies three of
    # them into columns (0783): `imported_from`, `rewind_to_step`, `reopened_by_session`.
    imported_from: Annotated[str | None, FieldFacts("Imported from", ValueType.CHOICE, is_public=True)] = None
    launch: Annotated[dict | None, FieldFacts("Launched with", ValueType.BLOCK, is_public=True, public_cut="app.accounts.sharing.public.launch_facts:build_public_launch", home=Key("metadata", "launch"))] = None
    #: What the run is meant to show, in its creator's words.
    intent: Annotated[str | None, FieldFacts("Question", ValueType.TEXT, is_public=True, home=Key("metadata", "intent"))] = None
    reads: Annotated[dict | None, FieldFacts("Files read", ValueType.BLOCK, home=Key("metadata", "reads"))] = None
    rl_task_names: Annotated[dict | None, FieldFacts("Task names", ValueType.BLOCK, is_public=True, home=Key("metadata", "rl_task_names"))] = None
    rewind_to_step: Annotated[int | None, FieldFacts("Rewound to", ValueType.NUMBER, unit=Unit.STEP, is_public=True)] = None
    reopened_by_session: Annotated[str | None, FieldFacts("Reopened by", ValueType.LINK)] = None
    rewind_edit_id: Annotated[str | None, FieldFacts("Rewound by edit", ValueType.LINK, home=Key("metadata", "rewind_edit_id"))] = None
    continued_after: Annotated[int | None, FieldFacts("Continued after", ValueType.NUMBER, unit=Unit.STEP, home=Key("metadata", "continued_after"))] = None
    reopened_write_epoch: Annotated[int | None, FieldFacts("Attempt when reopened", ValueType.NUMBER, is_public=True, home=Key("metadata", "write_epoch"))] = None
    recorded_after: Annotated[bool | None, FieldFacts("Recorded after it ran", ValueType.YES_NO, is_public=True, home=Key("metadata", "recorded_after"))] = None
    submit: Annotated[dict | None, FieldFacts("Submitted with", ValueType.BLOCK, home=Key("metadata", "submit"))] = None
    step_axis: Annotated[str | None, FieldFacts("Steps are", ValueType.TEXT, is_public=True, home=Key("metadata", "step_axis"))] = None
    wandb_step_metrics: Annotated[dict | None, FieldFacts("Steps in W&B", ValueType.BLOCK, home=Key("metadata", "wandb_step_metrics"))] = None
    overview: Annotated[dict | None, FieldFacts("Page", ValueType.BLOCK, is_public=True, home=Key("metadata", "overview"))] = None
    generated_summary: Annotated[dict | None, FieldFacts("Summary by Probe", ValueType.BLOCK, is_public=True, home=Key("metadata", "summary"))] = None
    generated_fields: Annotated[list[str], FieldFacts("Written by Probe", ValueType.TEXT, is_public=True, is_list=True, home=Key("metadata", "generated_fields"))] = Field(default_factory=list)
    probe_finish: Annotated[dict | None, FieldFacts("How it closed", ValueType.BLOCK, is_public=True, public_cut="app.accounts.sharing.public.close_facts:build_public_finish", home=Key("summary", "probe_finish"))] = None
    probe_finish_reason: Annotated[str | None, FieldFacts("Why it ended", ValueType.TEXT, is_public=True, home=Key("summary", "probe_finish", "reason"))] = None
