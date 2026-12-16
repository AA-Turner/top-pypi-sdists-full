"""An MLflow run's identity in Probe: its key `mlflow:<server>/<run id>` and the label of a repeated step, one rule
for the live bridge and the tracker backfill. Public, stdlib only: the bridge runs in a job that has only
`probe-research`."""

from __future__ import annotations

from urllib.parse import urlsplit

#: `runs.source` of every run this connector makes; with `make_external_id` it is the run's key in Probe.
RUN_SOURCE = "mlflow"
#: The label a repeated step's point carries: Probe keeps the first point per key and step, MLflow allows many (a
#: `log_metric` with no `step` is step 0), so the 2nd, 3rd ... carry `repeat=1, 2, ...` (the Hugging Face rule).
REPEAT_LABEL = "repeat"


def get_server_name(tracking_uri: str) -> str:
    """The server part of a tracking uri (`mlflow.example.com`), so two MLflow servers never share a run key."""
    parts = urlsplit(tracking_uri)
    return (parts.hostname or parts.path or tracking_uri).lower().strip("/") or "local"


def make_external_id(server_name: str, run_id: str) -> str:
    """A run's stable key in Probe: one Probe run per MLflow run, whichever path (import or bridge) made it."""
    return f"mlflow:{server_name}/{run_id}"


#: A launcher run's trial (E6): the bridge links `mlflow_run_id:<uuid>` to the launcher run it joined the trial to,
#: and the backfill sends the same key as a claim alias, so a backfilled trial lands where the bridge wrote it.
TRIAL_KEY_PREFIX = "mlflow_run_id:"


def make_trial_key(mlflow_run_id: str) -> str:
    """The foreign key naming one MLflow run (its uuid is global, so one server under two names is still one run)."""
    return f"{TRIAL_KEY_PREFIX}{mlflow_run_id}"
