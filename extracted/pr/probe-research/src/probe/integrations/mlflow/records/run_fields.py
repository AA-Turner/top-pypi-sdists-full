"""An MLflow run's Probe run fields: one rule set for the import (`backfill.py`) and the live bridge
(`probe.integrations.mlflow`), so a run reads the same whichever way it came in."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping

from probe.integrations.mlflow.records.records import SYSTEM_TAG_PREFIX, MlflowRun
from probe.foundation.compat.compat import UTC
from probe.sdk.values.tags import canonical_tags

#: MLflow's end states and the Probe status each becomes; RUNNING / SCHEDULED are runs MLflow is still writing.
MLFLOW_END_STATUSES = {"FINISHED": "completed", "FAILED": "failed", "KILLED": "canceled"}
#: MLflow's dataset contexts and the Probe use role each becomes (anything else is `other`).
DATASET_ROLES = {"train": "train", "training": "train", "validation": "validation", "val": "validation",
                 "eval": "eval", "evaluation": "eval", "test": "test"}

#: The server's MAX_TAGS_PER_ENTITY / MAX_TAG_LENGTH.
_MAX_TAGS, _MAX_TAG_LENGTH = 32, 64


@dataclass(frozen=True)
class RunFields:
    name: str | None
    #: The run's own tags as `key:value` (MLflow's `mlflow.*` tags left out), canonical, cut to the server's limits.
    tags: list[str]
    #: MLflow params, as MLflow stores them (strings).
    config: dict[str, Any]
    #: The last value of each metric.
    summary: dict[str, float]
    #: The Probe status of a run MLflow ended; None while MLflow is still writing it.
    status: str | None
    started_at: str | None
    ended_at: str | None
    #: What MLflow knew that Probe has no column for: every tag (system ones too), who ran it, its parent.
    metadata: dict[str, Any]


def make_run_fields(run: MlflowRun) -> RunFields:
    status = MLFLOW_END_STATUSES.get((run.status or "").upper())
    metadata: dict[str, Any] = {"mlflow_tags": dict(run.tags) or None, "mlflow_user": run.user,
                                "mlflow_parent_run_id": run.parent_run_id,
                                "mlflow_experiment_name": run.experiment_name}
    return RunFields(
        name=(run.run_name or "").strip() or None,
        tags=make_run_tags(run.tags),
        config=dict(run.parameters),
        summary={key: value for key, value in run.latest_metrics.items() if math.isfinite(value)},
        status=status,
        started_at=to_iso(run.start_time_ms),
        ended_at=to_iso(run.end_time_ms) if status else None,
        metadata={key: value for key, value in metadata.items() if value is not None},
    )


def make_run_tags(tags: Mapping[str, str]) -> list[str]:
    """User tags as `key:value`, `mlflow.*` left out; an over-long one dropped and the list cut, never refused."""
    named = [f"{key}:{value}" if value else key for key, value in tags.items()
             if not key.startswith(SYSTEM_TAG_PREFIX)]
    return [tag for tag in canonical_tags(named) if len(tag) <= _MAX_TAG_LENGTH][:_MAX_TAGS]


def get_dataset_role(context: str | None) -> str:
    return DATASET_ROLES.get((context or "").strip().lower(), "other")


def to_iso(milliseconds: int | None) -> str | None:
    """MLflow's epoch milliseconds as an aware ISO time; None when absent."""
    if milliseconds is None:
        return None
    return datetime.fromtimestamp(int(milliseconds) / 1000, UTC).isoformat()
