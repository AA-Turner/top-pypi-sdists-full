"""Artifact: a file a run, experiment, project, paper or shared folder holds, and its upload state."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import AliasChoices, Field

from ...compat import StrEnum
from ..field_facts import OPEN_FIELD, Column, FieldFacts, Key, Unit, ValueType, Worked
from ..records import Record
from .vocabulary import FileDisk


class ArtifactStatus(StrEnum):
    """Upload lifecycle state of an artifact row (single source of truth for the
    string values; the DB CHECK ``artifacts_status_check`` mirrors this set).

    PENDING  -- presigned, blob not yet confirmed in R2.
    COMPLETE -- blob confirmed (client /confirm, the R2-event puller, or a reaper
                revive). Only COMPLETE rows count for have/need dedup.
    FAILED   -- terminally abandoned/failed upload (0030): kept for audit + an
                alertable signal. Comes back to COMPLETE only via an explicit
                client re-presign (which restages it to pending), NOT auto-revived
                from a shared content-addressed blob event. Never written by
                pre-0030 code.
    """

    PENDING = "pending"
    COMPLETE = "complete"
    FAILED = "failed"


class AnchorLevel(StrEnum):
    """The three re-fileable artifact anchors (a Shared or paper file never moves
    here). Ordered run < experiment < project so `move`
    can tell a promote (derive the target up the chain) from a demote (target_id
    required, and validated to sit inside the current subtree) from a LATERAL move
    (same rank, a different sibling id)."""

    RUN = "run"
    EXPERIMENT = "experiment"
    PROJECT = "project"


class File(Record):
    """A file as every surface reads it."""

    table: ClassVar[str] = "artifacts"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT, is_public=True)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    project_id: Annotated[UUID | None, FieldFacts("Project", ValueType.LINK, is_public=True)] = None
    experiment_id: Annotated[UUID | None, FieldFacts("Experiment", ValueType.LINK, is_public=True)] = None
    run_id: Annotated[UUID | None, FieldFacts("Run", ValueType.LINK, is_public=True)] = None
    #: Always null since the workspace anchor's retirement (2026-10-17); kept so old clients parse.
    workspace_id: Annotated[UUID | None, FieldFacts("Workspace", ValueType.LINK, home=Column("workspace_id", table="projects"))] = None
    shared_folder_id: Annotated[UUID | None, FieldFacts("Shared folder", ValueType.LINK)] = None
    #: 0184. The paper this file belongs to, when a paper is its anchor.
    paper_id: Annotated[UUID | None, FieldFacts("Paper", ValueType.LINK)] = None
    timeline_event_id: Annotated[UUID | None, FieldFacts("Timeline event", ValueType.LINK, is_public=True, home=Column("span_id"))] = Field(None, validation_alias=AliasChoices("timeline_event_id", "span_id"))
    step_index: Annotated[int | None, FieldFacts("Step", ValueType.NUMBER, unit=Unit.STEP, is_public=True)] = None
    # Below-run coordinate key (0059); NULL when registered without coords.
    dims_hash: Annotated[str | None, FieldFacts("Label key", ValueType.TEXT, is_public=True, public_cut="app.runs.telemetry.metric_store.variant_order:KeyedOrder.get_rank")] = None
    kind: Annotated[str, FieldFacts("Kind", ValueType.CHOICE, is_public=True)]
    name: Annotated[str, FieldFacts("Name", ValueType.NAME, is_public=True)]
    # Dirname of `name`, derived by the database (0029); '' for a root-level file.
    path: Annotated[str, FieldFacts("Path", ValueType.TEXT, is_public=True)] = ""
    # Optional dataset label and path of a concrete file within its capture root.
    display_name: Annotated[str | None, FieldFacts("Given name", ValueType.NAME)] = None
    file_path: Annotated[str | None, FieldFacts("File path", ValueType.TEXT)] = None
    uri: Annotated[str | None, FieldFacts("Location", ValueType.LINK)] = None
    content_hash: Annotated[str | None, FieldFacts("Content hash", ValueType.TEXT, is_public=True)] = None
    content_type: Annotated[str | None, FieldFacts("Format", ValueType.TEXT, is_public=True)] = None
    size_bytes: Annotated[int | None, FieldFacts("Size", ValueType.NUMBER, unit=Unit.BYTE, is_public=True)] = None
    is_reference: Annotated[bool, FieldFacts("Kept elsewhere", ValueType.YES_NO, is_public=True)]
    meta: Annotated[dict, OPEN_FIELD] = Field(default_factory=dict)
    status: Annotated[str, FieldFacts("State", ValueType.STATUS, is_public=True)] = ArtifactStatus.COMPLETE
    #: Detector labels the credential gate found, never a matched value.
    #: None = nobody looked (NOT clean); [] = inspected, nothing found.
    credential_findings: Annotated[list[str] | None, FieldFacts("Secrets found", ValueType.TEXT, is_list=True)] = None
    #: Spans REPLACED before hashing; non-zero means these bytes are not the original.
    redacted_spans: Annotated[int | None, FieldFacts("Secrets removed", ValueType.COUNT)] = None
    redacted_at: Annotated[datetime | None, FieldFacts("Secrets removed at", ValueType.TIME)] = None
    created_at: Annotated[datetime, FieldFacts("Created", ValueType.TIME, is_public=True)]
    # Which anchor level a row came from; set only by the run inheritance listing.
    source_level: Annotated[str | None, FieldFacts("Comes from", ValueType.CHOICE, is_public=True, home=Worked("app.files.artifacts.router:_get_row_source_level"))] = None
    #: Who sent a file a secret check had held (`meta.kept` says why); only a run's file list names them.
    kept_by: Annotated[str | None, FieldFacts("Sent anyway by", ValueType.PERSON, home=Worked("app.files.artifacts.router:_fill_kept_by"))] = None
    # What only some reads add, never `ArtifactOut`.
    created_by: Annotated[str | None, FieldFacts("Created by", ValueType.PERSON)] = None
    description: Annotated[str | None, FieldFacts("Description", ValueType.TEXT)] = None
    tags: Annotated[list[str], FieldFacts("Tags", ValueType.TEXT, is_list=True)] = Field(default_factory=list)
    deleted_at: Annotated[datetime | None, FieldFacts("Deleted", ValueType.TIME)] = None
    # Keys of `meta` our code reads.
    host: Annotated[str | None, FieldFacts("Host", ValueType.LINK, home=Key("meta", "host"))] = None
    local_path: Annotated[str | None, FieldFacts("Saved from", ValueType.TEXT, home=Key("meta", "local_path"))] = None
    capture: Annotated[str | None, FieldFacts("Found by", ValueType.CHOICE, home=Key("meta", "capture"))] = None
    written_during_run: Annotated[bool | None, FieldFacts("Written by the run", ValueType.YES_NO, home=Key("meta", "written_during_run"))] = None
    upload: Annotated[str | None, FieldFacts("Upload", ValueType.CHOICE, home=Key("meta", "upload"))] = None
    kind_label: Annotated[str | None, FieldFacts("Kind as named", ValueType.TEXT, is_public=True, home=Key("meta", "kind_label"))] = None
    source_sha256: Annotated[str | None, FieldFacts("Fingerprint before cleaning", ValueType.TEXT, home=Key("meta", "source_sha256"))] = None
    written_during_run_stated: Annotated[bool | None, FieldFacts("The run said it wrote it", ValueType.YES_NO, home=Key("meta", "written_during_run_stated"))] = None
    disk_read_at: Annotated[str | None, FieldFacts("Read from disk", ValueType.TIME, home=Key("meta", "disk_read_at"))] = None
    file_version: Annotated[str | None, FieldFacts("Version on the machine", ValueType.TEXT, home=Key("meta", "file_version"))] = None
    disk: Annotated[FileDisk | None, FieldFacts("Kept on", ValueType.CHOICE, home=Key("meta", "disk"))] = None
    #: How somebody made sure a moved file is whole where its link points now.
    checked: Annotated[dict | None, FieldFacts("Checked there", ValueType.BLOCK, home=Key("meta", "checked"))] = None
    #: On a pending upload: the link whose place its bytes take.
    replaces: Annotated[dict | None, FieldFacts("Takes the place of", ValueType.BLOCK, home=Key("meta", "replaces"))] = None
    #: On a link: its fingerprint, while another file of the run holds it.
    replaces_hash: Annotated[dict | None, FieldFacts("Fingerprint it shares", ValueType.BLOCK, home=Key("meta", "replaces_hash"))] = None
    source_path: Annotated[str | None, FieldFacts("Copied from", ValueType.TEXT, home=Key("meta", "source_path"))] = None
    preview_of: Annotated[str | None, FieldFacts("Preview of", ValueType.LINK, home=Key("meta", "preview_of"))] = None
    # The route that shows it, or one version of it.
    preview_path: Annotated[str | None, FieldFacts("Preview", ValueType.LINK, home=Worked("app.files.artifacts.preview:get_preview_path"))] = None
    origin_run_id: Annotated[str | None, FieldFacts("Run it came from", ValueType.LINK, home=Key("meta", "origin_run_id"))] = None
    backfill: Annotated[dict | None, FieldFacts("Copied from another tool", ValueType.BLOCK, home=Key("meta", "backfill"))] = None
    wandb_file: Annotated[str | None, FieldFacts("Name in W&B", ValueType.TEXT, home=Key("meta", "wandb_file"))] = None
    mirrored_from: Annotated[str | None, FieldFacts("Copied from the tool", ValueType.CHOICE, home=Key("meta", "mirrored_from"))] = None
    doc_id: Annotated[str | None, FieldFacts("Google Doc", ValueType.LINK, home=Key("meta", "doc_id"))] = None
    dataset_display: Annotated[dict | None, FieldFacts("Shown as the dataset", ValueType.BLOCK, home=Key("meta", "dataset_display"))] = None
    # A log.
    stream: Annotated[str | None, FieldFacts("Output kind", ValueType.CHOICE, home=Key("meta", "stream"))] = None
    written_at: Annotated[str | None, FieldFacts("Written", ValueType.TIME, home=Key("meta", "written_at"))] = None
    log_incomplete: Annotated[bool | None, FieldFacts("Part of the log is missing", ValueType.YES_NO, home=Key("meta", "log_incomplete"))] = None
    log_write_epoch: Annotated[int | None, FieldFacts("Attempt of the run", ValueType.NUMBER, home=Key("meta", "write_epoch"))] = None
    log_total_bytes: Annotated[int | None, FieldFacts("Whole log", ValueType.NUMBER, unit=Unit.BYTE, home=Key("meta", "total_bytes"))] = None
    log_omitted_bytes: Annotated[int | None, FieldFacts("Left out of the log", ValueType.NUMBER, unit=Unit.BYTE, home=Key("meta", "omitted_bytes"))] = None
    # Held back by a secret check, and what someone sent anyway.
    kept: Annotated[dict | None, FieldFacts("Sent anyway because", ValueType.BLOCK, home=Key("meta", "kept"))] = None
    secrets_kept: Annotated[bool | None, FieldFacts("Secrets left in", ValueType.YES_NO, home=Key("meta", "secrets_kept"))] = None
    skipped: Annotated[list[dict], FieldFacts("Files left out", ValueType.BLOCK, is_list=True, home=Key("meta", "skipped"))] = Field(default_factory=list)
    allowed: Annotated[list[dict], FieldFacts("Files let through", ValueType.BLOCK, is_list=True, home=Key("meta", "allowed"))] = Field(default_factory=list)
    withheld: Annotated[dict | None, FieldFacts("Output files held back", ValueType.BLOCK, home=Key("meta", "withheld"))] = None
    sweep: Annotated[dict | None, FieldFacts("Last look at the output files", ValueType.BLOCK, home=Key("meta", "sweep"))] = None
    ended: Annotated[dict | None, FieldFacts("No longer held back", ValueType.BLOCK, home=Key("meta", "ended"))] = None
    # The run's code: a snapshot and its diffs.
    code_state: Annotated[dict | None, FieldFacts("Can the code be rebuilt", ValueType.BLOCK, home=Key("meta", "code_state"))] = None
    snapshot_id: Annotated[str | None, FieldFacts("Code snapshot", ValueType.LINK, home=Key("meta", "snapshot_id"))] = None
    code_bytes: Annotated[dict | None, FieldFacts("Stored code", ValueType.BLOCK, home=Key("meta", "code_bytes"))] = None
    code_storage: Annotated[str | None, FieldFacts("Code stored in", ValueType.CHOICE, home=Key("meta", "storage"))] = None
    base_commit: Annotated[str | None, FieldFacts("Commit", ValueType.TEXT, home=Key("meta", "base_commit"))] = None
    branch: Annotated[str | None, FieldFacts("Branch", ValueType.TEXT, home=Key("meta", "branch"))] = None
    remote: Annotated[str | None, FieldFacts("Repository", ValueType.LINK, home=Key("meta", "remote"))] = None
    vcs: Annotated[str | None, FieldFacts("Version control", ValueType.CHOICE, home=Key("meta", "vcs"))] = None
    dirty: Annotated[bool | None, FieldFacts("Has changes not committed", ValueType.YES_NO, home=Key("meta", "dirty"))] = None
    tree_sha256: Annotated[str | None, FieldFacts("Fingerprint of the folder", ValueType.TEXT, home=Key("meta", "tree_sha256"))] = None
    submodule_path: Annotated[str | None, FieldFacts("Submodule", ValueType.TEXT, home=Key("meta", "submodule_path"))] = None
    submodules: Annotated[list[dict], FieldFacts("Submodules", ValueType.BLOCK, is_list=True, home=Key("meta", "submodules"))] = Field(default_factory=list)
    diff_path: Annotated[str | None, FieldFacts("Changed file", ValueType.TEXT, home=Key("meta", "path"))] = None
    listed_as: Annotated[str | None, FieldFacts("Listed as", ValueType.CHOICE, home=Key("meta", "listed_as"))] = None
    is_read_again: Annotated[bool | None, FieldFacts("Code read again", ValueType.YES_NO, home=Key("meta", "is_read_again"))] = None
    pending_upload_count: Annotated[int | None, FieldFacts("Files still uploading", ValueType.COUNT, home=Key("meta", "n_pending_upload"))] = None
    lockfile_count: Annotated[int | None, FieldFacts("Lock files", ValueType.COUNT, home=Key("meta", "n_lockfiles"))] = None
    # A sandbox's files, and a sample's.
    sandbox_state: Annotated[dict | None, FieldFacts("Sandbox files", ValueType.BLOCK, home=Key("meta", "sandbox_state"))] = None
    sample_blob: Annotated[dict | None, FieldFacts("Text of a sample", ValueType.BLOCK, home=Key("meta", "sample_blob"))] = None
    sample_bundle: Annotated[dict | None, FieldFacts("Files of a sample", ValueType.BLOCK, home=Key("meta", "sample_bundle"))] = None


#: One release: the class name before 2026-12-29.
Artifact = File
