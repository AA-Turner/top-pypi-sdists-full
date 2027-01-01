"""Artifact: a file as a task's answer has always sent it, under the name installed SDKs know."""

from __future__ import annotations

from pydantic import ConfigDict

from .file import File


class Artifact(File.project(
    "id", "customer_id", "project_id", "experiment_id", "run_id", "workspace_id", "shared_folder_id", "paper_id",
    "timeline_event_id", "step_index", "dims_hash", "kind", "name", "path", "display_name", "file_path", "uri", "content_hash",
    "content_type", "size_bytes", "is_reference", "meta", "status", "credential_findings", "secrets_removed",
    "redacted_at", "created_at", "source_level", "kept_by",
)):  # fmt: skip
    """A file as every surface reads it."""

    # Its name and text are in the API's schema (`TaskDetail.files`). `File` grows; this field set does not.

    model_config = ConfigDict(frozen=True, from_attributes=True, populate_by_name=True)
