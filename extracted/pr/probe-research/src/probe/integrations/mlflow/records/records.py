"""An MLflow run as the live bridge reads it. Public, with the bridge (it runs in the job, which has only
`probe-research`); what a run becomes is `run_fields.py`."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Mapping
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from probe.connectors.mlflow.identity import (  # noqa: F401 -- old-path names, one release
    REPEAT_LABEL,
    RUN_SOURCE,
    get_server_name,
    make_external_id,
)

#: MLflow's tag holding a nested run's parent (`mlflow.start_run(nested=True)`).
PARENT_RUN_TAG = "mlflow.parentRunId"
#: MLflow's tag holding who started the run.
USER_TAG = "mlflow.user"
#: MLflow's dataset-input tag naming what the dataset was for (train, eval, ...).
DATASET_CONTEXT_TAG = "mlflow.data.context"
#: MLflow's own tag namespace: kept out of a run's Probe tags.
SYSTEM_TAG_PREFIX = "mlflow."


@dataclass(frozen=True)
class MlflowDataset:
    """One `log_input` dataset: e.g. the id of the dataset a run trained on."""

    name: str
    digest: str | None = None
    source_type: str | None = None
    #: MLflow's `source`: a JSON string whose shape depends on `source_type`.
    source: str | None = None
    context: str | None = None

    def get_uri(self) -> str | None:
        """Where the dataset lives when its source names it (`uri`, `url`, `path`, `location`), else None."""
        try:
            parsed = json.loads(self.source) if self.source else None
        except ValueError:
            parsed = None
        if isinstance(parsed, dict):
            for key in ("uri", "url", "path", "location"):
                value = parsed.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        return None

    def get_location(self, tracking_uri: str) -> str | None:
        """Where the catalog records it: its own uri, else `<the MLflow server>/datasets/<name>` (Probe's catalog
        refuses an `mlflow://` form, checked on prod 2026-11-30); None when the server is not http(s) (a local store)."""
        found = self.get_uri()
        if found:
            return found
        if not tracking_uri.startswith(("http://", "https://")):
            return None
        return f"{tracking_uri.rstrip('/')}/datasets/{quote(self.name, safe='')}"


@dataclass
class MlflowRun:
    run_id: str
    experiment_id: str
    experiment_name: str | None = None
    run_name: str | None = None
    #: MLflow's status word: RUNNING, SCHEDULED, FINISHED, FAILED or KILLED.
    status: str | None = None
    start_time_ms: int | None = None
    end_time_ms: int | None = None
    artifact_uri: str | None = None
    parameters: dict[str, str] = field(default_factory=dict)
    tags: dict[str, str] = field(default_factory=dict)
    #: The last value of each metric (MLflow's `latest_metrics`): the run's summary.
    latest_metrics: dict[str, float] = field(default_factory=dict)
    datasets: list[MlflowDataset] = field(default_factory=list)

    @property
    def parent_run_id(self) -> str | None:
        return self.tags.get(PARENT_RUN_TAG) or None

    @property
    def user(self) -> str | None:
        return self.tags.get(USER_TAG) or None


def to_safe_uri(uri: str | None) -> str | None:
    """A link Probe may keep: no `user:password@`, and for http(s) no query or fragment, where a presigned URL's
    signature or SAS token lives (the object's address does not). `s3://`, `gs://`, `mlflow-artifacts:/` pass as is."""
    if not uri:
        return uri
    parts = urlsplit(uri)
    netloc = parts.netloc.rpartition("@")[2]
    is_web = parts.scheme.lower() in ("http", "https")
    query, fragment = ("", "") if is_web else (parts.query, parts.fragment)
    if (netloc, query, fragment) == (parts.netloc, parts.query, parts.fragment):
        return uri
    return urlunsplit((parts.scheme, netloc, parts.path, query, fragment))


def to_kept_link(uri: str | None) -> str | None:
    """`to_safe_uri`, or None for a file on this job's own throwaway disk: it goes with the pod (DESIGN.md)."""
    uri = to_safe_uri(uri)
    parts = urlsplit(uri or "")
    if uri and parts.scheme.lower() in ("", "file"):
        from probe.sdk.run.launch import ephemeral

        if not ephemeral.storage_is_durable(unquote(parts.path) or uri):
            return None
    return uri or None


def make_foreign_keys(run: MlflowRun, server_name: str) -> dict[str, str]:
    """The `run.link()` payload."""
    keys = {"mlflow_run_id": run.run_id, "mlflow_experiment_id": run.experiment_id, "mlflow_server": server_name}
    if link := to_kept_link(run.artifact_uri):
        keys["mlflow_artifact_uri"] = link
    return keys


def make_dataset(dataset: Mapping[str, Any], tags: Mapping[str, str]) -> MlflowDataset:
    """One REST `dataset_inputs` entry (or the bridge's `DatasetInput`, as a dict) as an `MlflowDataset`."""
    return MlflowDataset(name=str(dataset.get("name") or ""), digest=dataset.get("digest") or None,
                         source_type=dataset.get("source_type") or None, source=dataset.get("source") or None,
                         context=tags.get(DATASET_CONTEXT_TAG) or None)
