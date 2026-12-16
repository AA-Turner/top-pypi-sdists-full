"""RETIRED 2026-12-15 (DESIGN.md "Retired"): `autolog()` returns False and changes nothing (`_IS_RETIRED`). The code
below is parked. It was a pilot that mirrored MLflow logging into Probe from inside the job, with one line:

    import probe.integrations.mlflow as probe_mlflow
    probe_mlflow.autolog()   # e.g. in your MLflow wrapper's __init__

Every MLflow write (`mlflow.start_run`, `log_metric(s)`, `log_param(s)`, `set_tag(s)`, `log_input`, `log_artifact(s)`,
`end_run`, and the same calls on an `MlflowClient`) goes through `MlflowClient`'s public methods, so wrapping those
catches all of it. MLflow's own call always runs first and its answer is returned untouched; the copy to Probe runs
after it and never raises (a failure warns once). `PROBE_MLFLOW=0` turns it off without a code change."""

from __future__ import annotations

import functools
import inspect
import logging
import os
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

log = logging.getLogger("probe.integrations.mlflow")

#: The `MlflowClient` methods mirrored, each to the bridge method of the same name.
MIRRORED_METHODS = ("create_run", "log_metric", "log_batch", "log_param", "set_tag", "log_inputs",
                    "log_artifact", "log_artifacts", "log_outputs", "set_terminated")
#: Set to 0 / false / off to turn the bridge off without touching code.
SWITCH_ENV = "PROBE_MLFLOW"
#: The bridge is retired: `autolog()` returns False before anything else, MLflow stays untouched. Reviving = False.
_IS_RETIRED = True
_ORIGINALS: dict[str, Callable[..., Any]] = {}
_LOCK = threading.Lock()


def autolog(*, project: str | None = None, client: Any = None) -> bool:
    """Retired: stops the console tee ``import probe`` started for a run (none will come) and returns False: no mlflow
    import, no patch, no Probe call. Parked behaviour
    (``_IS_RETIRED`` off): start mirroring MLflow into Probe for this process. ``project`` files every run in that Probe
    project (default: one Probe project per MLflow experiment, the import's rule); ``client`` is a configured
    ``probe.Client`` (default: one built from env / the stored login). Returns whether the bridge is on.
    Calling it again only changes ``project`` and ``client``."""
    if _IS_RETIRED:
        from probe.sdk.capture.logs import early

        early.end_held_window()  # as a capture-off run's open does: the job's output stops going through the helper
        return False
    from mlflow import MlflowClient

    if os.environ.get(SWITCH_ENV, "").strip().lower() in ("0", "false", "off", "no"):
        log.info("probe: MLflow bridge off (%s)", SWITCH_ENV)
        stop_autolog()  # off means off: a bridge an earlier call turned on stops too
        return False
    if client is None and not _has_probe_credential():
        log.info("probe: MLflow bridge off: no Probe credential here (PROBE_TOKEN, a launcher's run token or a login)")
        stop_autolog()
        return False
    from probe.integrations.mlflow.bridge import BRIDGE

    with _LOCK:
        BRIDGE.project, BRIDGE.client = project, client
        BRIDGE.reset_routing()
        for name in MIRRORED_METHODS:
            if name not in _ORIGINALS and hasattr(MlflowClient, name):  # `log_outputs` is MLflow 3 only
                _ORIGINALS[name] = getattr(MlflowClient, name)
                setattr(MlflowClient, name, _make_patched(name, _ORIGINALS[name]))
    return True


def log_checkpoint(uri: str, *, step: int | None = None, name: str | None = None, run_id: str | None = None,
                   size_bytes: int | None = None, meta: dict | None = None) -> None:
    """Record a checkpoint your code wrote itself (straight to S3, outside MLflow) on the Probe run of the active
    MLflow run (or ``run_id``'s): a reference, no bytes move. A no-op while the bridge is off; with one warning
    when nothing is mirrored."""
    if not _ORIGINALS:  # `autolog()` was never on, was switched off (`PROBE_MLFLOW=0`) or `stop_autolog()` ran
        return
    try:
        from probe.integrations.mlflow.bridge import BRIDGE

        BRIDGE.log_checkpoint(uri, step=step, name=name, run_id=run_id, size_bytes=size_bytes, meta=meta)
    except (Exception, SystemExit) as exc:  # noqa: BLE001 -- a checkpoint record never breaks training
        _warn_once("log_checkpoint", exc)


def stop_autolog() -> None:
    """Put MlflowClient back as it was. Runs the bridge opened stay open until MLflow ends them or the process exits."""
    with _LOCK:
        if not _ORIGINALS:  # nothing patched (always, while retired): no mlflow import, so a job without it never fails
            return
        from mlflow import MlflowClient

        for name, original in _ORIGINALS.items():
            setattr(MlflowClient, name, original)
        _ORIGINALS.clear()


def _make_patched(name: str, original: Callable[..., Any]) -> Callable[..., Any]:
    signature = inspect.signature(original)

    @functools.wraps(original)
    def call_and_mirror(self: Any, *args: Any, **kwargs: Any) -> Any:
        result = original(self, *args, **kwargs)  # MLflow first: its errors and answer are the caller's
        try:
            from probe.integrations.mlflow.bridge import BRIDGE

            bound = signature.bind(self, *args, **kwargs)
            bound.apply_defaults()
            arguments = dict(bound.arguments)
            arguments.pop("self", None)
            getattr(BRIDGE, name)(self, result, **arguments)
        except (Exception, SystemExit) as exc:  # noqa: BLE001 -- a Probe problem never stops MLflow logging or the job
            _warn_once(name, exc)
        return result

    return call_and_mirror


_WARNED: set[str] = set()


def _warn_once(name: str, exc: BaseException) -> None:
    key = f"{name}:{type(exc).__name__}"
    if key not in _WARNED:
        _WARNED.add(key)
        try:  # the job's own log handlers run here: one that raises must not reach MLflow's caller either
            log.warning("probe: MLflow %s was not copied to Probe (%s: %s); MLflow itself is unaffected",
                        name, type(exc).__name__, exc)
        except Exception:  # noqa: BLE001 -- best effort, as every other bridge error
            pass


def _has_probe_credential() -> bool:
    """Is there a Probe credential here, read locally (no network)? Without one every open would be refused."""
    try:
        from probe.sdk.settings.settings import resolve

        settings = resolve()
    except Exception:  # noqa: BLE001 -- an unreadable config: let the opens say what is wrong
        return True
    return bool(getattr(settings, "token", None) or getattr(settings, "service_token", None))


def get_local_size(path: str) -> int | None:
    try:
        return Path(path).stat().st_size
    except OSError:
        return None
