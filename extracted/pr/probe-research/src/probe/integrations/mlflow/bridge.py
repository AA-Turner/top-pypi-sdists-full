"""What each mirrored MlflowClient call becomes on the Probe run of its MLflow run. One Probe run per MLflow run (the
run key `mlflow:<server>/<run id>`); a job a launcher started (`PROBE_RUN_ID`,
e.g. Probe's SkyPilot policy) writes the launcher's run instead and never finishes it."""

from __future__ import annotations

import contextlib
import os
import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from probe.connectors.mlflow import REPEAT_LABEL, RUN_SOURCE, get_server_name, make_external_id, make_trial_key
from probe.integrations.mlflow.records import (
    MLFLOW_END_STATUSES,
    MlflowPlacement,
    MlflowRun,
    make_foreign_keys,
    get_dataset_role,
    make_dataset,
    make_run_fields,
    ensure_parent_experiment,
    get_parent_experiment_slug,
    make_run_tags,
    to_iso,
    to_kept_link,
)
from probe.integrations.mlflow.mlflow import get_local_size


@dataclass
class _Mirrored:
    run: Any
    mlflow_run: MlflowRun
    #: Opened by the bridge (finished when MLflow ends it); False for a launcher's run.
    is_owned: bool
    tags: list[str] = field(default_factory=list)
    #: key -> step -> points seen at it: the 2nd point at a step is `repeat=1` (Probe keeps the first), however many
    #: other steps came between (a loop that logs step 0 again after step 5 must not lose it).
    steps: dict[str, dict[int, int]] = field(default_factory=dict)
    #: Set for an MLflow run sharing a launcher's Probe run (a 2nd MLflow run in one SkyPilot job): its points carry
    #: `mlflow_run=<name>` so each trial keeps its own curves, and its params live under `mlflow_run/<name>`.
    dimensions: dict[str, str] | None = None
    shared_config: dict[str, Any] = field(default_factory=dict)


class MlflowBridge:
    def __init__(self) -> None:
        self.project: str | None = None
        #: A configured `probe.Client`, else `probe.init` builds one from env / the stored login.
        self.client: Any = None
        self.mirrored: dict[str, _Mirrored] = {}
        self._lock = threading.RLock()
        self._experiment_names: dict[tuple[str, str], str] = {}
        self._placement: MlflowPlacement | None = None
        #: The launcher's run once joined: kept after its MLflow run ends, so a sweep's next run shares it too.
        self._launcher: _Mirrored | None = None
        #: MLflow runs whose Probe run could not be opened: never tried again (a retry per log call slowed jobs 17x).
        self._unmirrored: set[str] = set()
        #: Set when Probe refused this process's credential: the bridge is off until `autolog()` is called again.
        self.is_disabled = False
        #: `mlflow_run` label -> MLflow run id inside the launcher's run: a repeated trial name gets its id appended.
        self._launcher_labels: dict[str, str] = {}
        #: The `PROBE_RUN_ID` `_launcher` was joined from (an id or a slug: the run's own id may differ).
        self._launcher_key: str | None = None

    def reset_routing(self) -> None:
        """Forget where runs go (placement, the joined launcher run, past failures): `autolog()` starts afresh."""
        self._placement, self._launcher, self._launcher_key = None, None, None
        self._unmirrored.clear()
        self._launcher_labels.clear()
        self.is_disabled = False

    # -- MlflowClient methods, each after MLflow's own call returned `result` --

    def create_run(self, client: Any, result: Any, **_arguments: Any) -> None:
        self._open(client, result)

    def log_metric(self, client: Any, _result: Any, *, run_id: str, key: str, value: float,
                   timestamp: int | None = None, step: int | None = None, **_rest: Any) -> None:
        self._log_points(client, run_id, [(key, value, timestamp, step)])

    def log_batch(self, client: Any, _result: Any, *, run_id: str, metrics: Any = (), params: Any = (),
                  tags: Any = (), **_rest: Any) -> None:
        if metrics:
            self._log_points(client, run_id, [(m.key, m.value, m.timestamp, m.step) for m in metrics])
        if params and (mirrored := self._get(client, run_id)) is not None:
            _set_config(mirrored, {param.key: param.value for param in params})
        if tags:
            self._add_tags(client, run_id, {tag.key: tag.value for tag in tags})

    def log_param(self, client: Any, _result: Any, *, run_id: str, key: str, value: Any, **_rest: Any) -> None:
        if (mirrored := self._get(client, run_id)) is not None:
            _set_config(mirrored, {key: value})

    def set_tag(self, client: Any, _result: Any, *, run_id: str, key: str, value: Any, **_rest: Any) -> None:
        self._add_tags(client, run_id, {key: value})

    def log_inputs(self, client: Any, _result: Any, *, run_id: str, datasets: Any = None, **_rest: Any) -> None:
        from probe.sdk.catalog.catalog import source

        mirrored = self._get(client, run_id)
        if mirrored is None:
            return
        tracking_uri = _get_tracking_uri(client)
        for item in datasets or ():
            dataset = make_dataset(_get_dataset_fields(item.dataset), {tag.key: tag.value for tag in item.tags or ()})
            uri = to_kept_link(dataset.get_location(tracking_uri)) if dataset.name else None
            if uri is None:
                continue
            # The mirror's own client: the ambient one may be a script's run on another Probe team.
            ref = source(uri, kind="dataset", revision=dataset.digest, title=dataset.name, client=mirrored.run._client)
            if getattr(ref, "ref", None) is not None:
                mirrored.run.use_dataset(ref, role=get_dataset_role(dataset.context))

    def log_artifact(self, client: Any, _result: Any, *, run_id: str, local_path: str,
                     artifact_path: str | None = None, **_rest: Any) -> None:
        self._log_reference(client, run_id, local_path, artifact_path, size_bytes=get_local_size(local_path))

    def log_artifacts(self, client: Any, _result: Any, *, run_id: str, local_dir: str,
                      artifact_path: str | None = None, **_rest: Any) -> None:
        self._log_reference(client, run_id, local_dir, artifact_path, size_bytes=None, is_folder=True)

    def log_outputs(self, client: Any, _result: Any, *, run_id: str, models: Any = None, **_rest: Any) -> None:
        """MLflow 3's `log_model`: each logged model, by its own artifact location, as a checkpoint reference."""
        mirrored = self._get(client, run_id)
        if mirrored is None:
            return
        for output in models or ():
            model = client.get_logged_model(output.model_id)
            if (location := to_kept_link(model.artifact_location)) is None:
                continue
            mirrored.run.log_artifact(f"model/{model.name}", uri=location, kind="checkpoint",
                                      step_index=getattr(output, "step", None),
                                      meta={"source": RUN_SOURCE, "mlflow_model_id": model.model_id,
                                            "model_uri": f"models:/{model.model_id}", **(mirrored.dimensions or {})})

    def log_checkpoint(self, uri: str, *, step: int | None, name: str | None, run_id: str | None,
                       size_bytes: int | None, meta: dict | None) -> None:
        import mlflow

        active = mlflow.active_run()
        mlflow_run_id = run_id or (active.info.run_id if active else None)
        mirrored = self._get(mlflow.MlflowClient(), mlflow_run_id) if mlflow_run_id else None
        if mirrored is None:
            if self.is_disabled or mlflow_run_id in self._unmirrored:
                return  # the open already said why, once: no second warning with the wrong advice
            raise LookupError("no active MLflow run is mirrored to Probe (call autolog() before start_run)")
        link = to_kept_link(uri)
        if link is None:
            raise ValueError(f"{uri!r} is on this job's own disk, which goes with it: give the checkpoint's lasting "
                             "place (s3://..., gs://..., a shared volume)")
        uri = link
        label = name or (f"checkpoint-{step}" if step is not None else os.path.basename(uri.rstrip("/")))
        mirrored.run.log_artifact(label, uri=uri, kind="checkpoint", step_index=step, size_bytes=size_bytes,
                                  meta={"source": RUN_SOURCE, **(mirrored.dimensions or {}), **(meta or {})})

    def set_terminated(self, _client: Any, _result: Any, *, run_id: str, status: str | None = None,
                       **_rest: Any) -> None:
        import probe

        with self._lock:
            mirrored = self.mirrored.pop(run_id, None)
        if mirrored is None or not mirrored.is_owned:
            return  # never opened here, or the launcher's: its launcher closes it from the real exit code
        probe_status = MLFLOW_END_STATUSES.get((status or "FINISHED").upper(), "completed")
        flush_timeout = get_finish_timeout()
        with _use_bridge_defaults(is_opening=False):
            if probe.active_run() is mirrored.run:
                probe.finish(probe_status, flush_timeout=flush_timeout)
            else:
                mirrored.run.finish(probe_status, flush_timeout=flush_timeout)

    # -- the Probe run of an MLflow run --

    def _get(self, client: Any, run_id: str) -> _Mirrored | None:
        """The run's mirror. A run this process did not create is opened on first use only while MLflow says it is
        RUNNING (`start_run(run_id=...)` resumed it): a tag on an old, ended run never reopens its Probe run."""
        with self._lock:
            found = self.mirrored.get(run_id)
        if found is not None or self.is_disabled or run_id in self._unmirrored:
            return found
        entity = client.get_run(run_id)
        return self._open(client, entity) if (entity.info.status or "").upper() == "RUNNING" else None

    def _open(self, client: Any, mlflow_entity: Any) -> _Mirrored | None:
        """The Probe run of an MLflow run, opened once. A failure is remembered (that run is not tried again) and a
        refused or missing credential turns the bridge off: both say so once, never per log call."""
        from probe.sdk.guard import find_critical

        run_id = mlflow_entity.info.run_id
        if self.is_disabled or run_id in self._unmirrored:
            return None
        try:
            with _use_bridge_defaults(is_opening=True):
                return self._open_run(client, mlflow_entity)
        except Exception as exc:
            # The SDK's CRITICAL problems (no key, refused key, no access, no project) would stop a script's own
            # `probe.init`; here MLflow is the record and Probe the mirror, so the bridge turns off instead (DESIGN.md).
            if find_critical(exc, is_creating=True) is not None:
                self.is_disabled = True
            else:
                self._unmirrored.add(run_id)
            raise

    def _open_run(self, client: Any, mlflow_entity: Any) -> _Mirrored:
        import probe

        with self._lock:
            mlflow_run = self._read_entity(client, mlflow_entity)
            if mlflow_run.run_id in self.mirrored:
                return self.mirrored[mlflow_run.run_id]
            fields = make_run_fields(mlflow_run)
            server = get_server_name(_get_tracking_uri(client))
            launcher_run_id = os.environ.get("PROBE_RUN_ID")
            if launcher_run_id:
                return self._join_launcher_run(mlflow_run, fields, server, launcher_run_id)
            options: dict[str, Any] = dict(project=self.project or self._get_project(mlflow_run), name=fields.name,
                                           config=fields.config or None, tags=fields.tags or None,
                                           metadata=fields.metadata or None, source=RUN_SOURCE,
                                           external_id=make_external_id(server, mlflow_run.run_id))
            parent = self.mirrored.get(mlflow_run.parent_run_id or "")
            if parent is not None and parent.run.project_id:
                found = _get_within_open_budget(lambda: ensure_parent_experiment(
                    parent.run._client, parent.run.project_id, mlflow_run.parent_run_id, parent.mlflow_run.run_name),
                    fallback=None)
                if found is not None:  # Probe unreachable: the run goes in the project, never under a missing slug
                    options["experiment"] = found.get("slug") or get_parent_experiment_slug(
                        mlflow_run.parent_run_id, parent.mlflow_run.run_name)
            # `finish_previous` would close the script's own active run: only take it when no run is active at all.
            any_open = probe.active_run() is not None or any(item.is_owned for item in self.mirrored.values())
            options["client"] = self._get_client()
            options["capture_outputs"] = get_capture_outputs()
            run = probe.init(reinit="create_new" if any_open else "finish_previous", **options)
            run.link(**make_foreign_keys(mlflow_run, server))
            mirrored = _Mirrored(run, mlflow_run, is_owned=True, tags=list(fields.tags))
            self.mirrored[mlflow_run.run_id] = mirrored
            return mirrored

    def _join_launcher_run(self, mlflow_run: MlflowRun, fields: Any, server: str, launcher_run_id: str) -> _Mirrored:
        """Inside a launched job (`PROBE_RUN_ID`, e.g. Probe's SkyPilot policy) the job holds a run-scoped token: it
        can write the launcher's run, not make projects, experiments or runs. The first MLflow run IS that run; every
        later one (nested trials, a sweep loop) writes into it under `mlflow_run=<name>`. The launcher closes it."""
        import probe

        shared = self._launcher if self._launcher is not None and self._launcher_key == launcher_run_id else None
        if shared is None:
            # Attaches: creation-time arguments would only warn; `capture_outputs` still applies to this process.
            run = probe.init(client=self._get_client(), capture_outputs=get_capture_outputs())
            # The first trial's points carry no `mlflow_run` label: its trial key's label is "".
            run.link(**make_foreign_keys(mlflow_run, server), **{make_trial_key(mlflow_run.run_id): ""})
            # `PROBE_RUN_ID` may be a slug the server resolves: whether it attached, not an id match, says whose it is.
            mirrored = _Mirrored(run, mlflow_run, is_owned=not getattr(run, "attached", False),
                                 tags=list(fields.tags))
            self._launcher, self._launcher_key = mirrored, launcher_run_id
        elif mlflow_run.run_id == shared.mlflow_run.run_id:
            mirrored = shared  # the first trial resumed: its points stay unlabelled and its trial key stays ""
        else:
            label = mlflow_run.run_name or mlflow_run.run_id[:8]
            if self._launcher_labels.setdefault(label, mlflow_run.run_id) != mlflow_run.run_id:
                label = f"{label}-{mlflow_run.run_id[:8]}"  # MLflow lets trial names repeat: keep their curves apart
                self._launcher_labels[label] = mlflow_run.run_id
            mirrored = _Mirrored(shared.run, mlflow_run, is_owned=False, dimensions={"mlflow_run": label})
            # The server merges keys per key, so every trial's key stays: a backfill finds this trial here (E6).
            shared.run.link(**{make_trial_key(mlflow_run.run_id): label})
            _set_config(mirrored, dict(fields.config))
        self.mirrored[mlflow_run.run_id] = mirrored
        return mirrored

    def _get_client(self) -> Any:
        """The `probe.Client` every bridged run uses: the one `autolog(client=)` gave, else one from env / login."""
        if self.client is None:
            import probe

            self.client = probe.Client()
        return self.client

    def _get_project(self, mlflow_run: MlflowRun) -> str:
        """The run's Probe project, made explicitly when missing (the import's placement): `probe.init` refuses to
        make a project whose slug is a near-miss of another (`microbe-segmentation-v2` beside `...-v1`). Bounded like
        the open: Probe unreachable gives the experiment's slug, and `probe.init` queues the run (DESIGN.md)."""
        return _get_within_open_budget(lambda: self._place(mlflow_run), fallback=_get_project_slug(mlflow_run))

    def _place(self, mlflow_run: MlflowRun) -> str:
        if self._placement is None:
            client = self._get_client()
            workspace_id = client.computer_workspace_id() or client._pin_home_workspace()
            if not workspace_id:
                return _get_project_slug(mlflow_run)  # no workspace known: probe.init decides, as for any script
            self._placement = MlflowPlacement(client, workspace_id)
        return self._placement.get_mlflow_project(mlflow_run.experiment_name, mlflow_run.experiment_id)

    def _read_entity(self, client: Any, entity: Any) -> MlflowRun:
        info, data = entity.info, entity.data
        key = (_get_tracking_uri(client), str(info.experiment_id))  # ids repeat across MLflow servers
        name = self._experiment_names.get(key)
        if name is None:
            name = self._experiment_names[key] = client.get_experiment(info.experiment_id).name
        return MlflowRun(run_id=info.run_id, experiment_id=str(info.experiment_id), experiment_name=name,
                         run_name=info.run_name or None, status=info.status, start_time_ms=info.start_time,
                         end_time_ms=info.end_time, artifact_uri=info.artifact_uri,
                         parameters=dict(data.params or {}), tags=dict(data.tags or {}))

    def _log_points(self, client: Any, run_id: str, points: list[tuple[str, float, int | None, int | None]]) -> None:
        """Points grouped by (step, clock) into one `run.log` each; a repeated step's point alone, labelled."""
        mirrored = self._get(client, run_id)
        if mirrored is None:
            return
        rows: dict[tuple[int, int | None], dict[str, float]] = defaultdict(dict)
        for key, value, timestamp, step in points:
            step = int(step or 0)
            with self._lock:  # MLflow's async logging calls from its own thread too: one count per point
                counts = mirrored.steps.setdefault(key, {})
                seen = counts[step] = counts.get(step, 0) + 1
            if seen > 1:
                mirrored.run.log({key: value}, step=step, wall_clock=to_iso(timestamp),
                                 labels={REPEAT_LABEL: seen - 1}, dimensions=mirrored.dimensions)
            else:
                rows[(step, timestamp)][key] = value
        for (step, timestamp), values in rows.items():
            mirrored.run.log(values, step=step, wall_clock=to_iso(timestamp), dimensions=mirrored.dimensions)

    def _add_tags(self, client: Any, run_id: str, tags: dict[str, Any]) -> None:
        mirrored = self._get(client, run_id)
        if mirrored is None:
            return
        mirrored.mlflow_run.tags.update({key: str(value) for key, value in tags.items()})
        if mirrored.dimensions:  # a shared run's tags are the launcher's: this trial's go beside its params
            _set_config(mirrored, {"tags": make_run_tags(mirrored.mlflow_run.tags)})
            return
        wanted = make_run_tags(mirrored.mlflow_run.tags)
        if wanted != mirrored.tags:  # `mlflow.*` tags change nothing: no round trip
            mirrored.run.set_tags(wanted)
            mirrored.tags = wanted

    def _log_reference(self, client: Any, run_id: str, local_path: str, artifact_path: str | None, *,
                       size_bytes: int | None, is_folder: bool = False) -> None:
        """The file's place in the run's MLflow artifact store, recorded as a reference: bytes stay there."""
        mirrored = self._get(client, run_id)
        if mirrored is None:
            return
        base = (to_kept_link(mirrored.mlflow_run.artifact_uri) or "").rstrip("/")
        name = os.path.basename(local_path.rstrip("/"))
        # `log_artifacts(dir)` puts the folder's CONTENTS at `artifact_path` (the root when None), never under its name.
        parts = [part for part in (artifact_path or "", "" if is_folder else name) if part]
        uri = "/".join([base, *parts]) if base else None
        if uri:
            mirrored.run.log_artifact("/".join(parts) or name, uri=uri, size_bytes=size_bytes,
                                      meta={"source": RUN_SOURCE, "mlflow_artifact_path": "/".join(parts),
                                            **(mirrored.dimensions or {})})


def _set_config(mirrored: _Mirrored, values: dict[str, Any]) -> None:
    """Params into the Probe run's config; a shared run's under `mlflow_run/<name>` (sent whole: a key replaces)."""
    if not values:
        return
    if not mirrored.dimensions:
        mirrored.run.update_config(values)
        return
    mirrored.shared_config.update(values)
    mirrored.run.update_config({f"mlflow_run/{mirrored.dimensions['mlflow_run']}": dict(mirrored.shared_config)})


def _get_dataset_fields(dataset: Any) -> dict[str, Any]:
    if isinstance(dataset, dict):
        return dataset
    return {name: getattr(dataset, name, None) for name in ("name", "digest", "source_type", "source")}


def _get_within_open_budget(lookup: Any, *, fallback: Any) -> Any:
    """`lookup()` held to the open's 3 s: Probe unreachable gives `fallback`, and `probe.init` queues the run."""
    from probe.sdk import errors
    from probe.sdk.delivery.transport.deadlines import deadline_scope

    try:
        with deadline_scope(time.monotonic() + float(QUICK_INIT_SECONDS)):
            return lookup()
    except errors.TransportError:
        return fallback


def _get_project_slug(mlflow_run: MlflowRun) -> str:
    from probe.sdk.client.ids import to_kebab_slug

    return to_kebab_slug(mlflow_run.experiment_name or "") or f"mlflow-experiment-{mlflow_run.experiment_id}"


def _get_tracking_uri(client: Any = None) -> str:
    """The server THIS client writes to (an `MlflowClient(tracking_uri=...)` may name another than the global one)."""
    found = getattr(getattr(client, "_tracking_client", None), "tracking_uri", None)
    if found:
        return str(found)
    import mlflow

    return str(mlflow.get_tracking_uri())


#: How long the bridge lets `probe.init` wait for an unreachable Probe before it records to the outbox instead: a
#: Probe outage stalled `mlflow.start_run()` 102 s with the SDK's 90 s default (2026-12-14).
QUICK_INIT_SECONDS = "3"
#: The SDK's own switches. A bridged run records MLflow's data and links, never copies of the job's files (DESIGN.md
#: "What leaves the job"): no code snapshot, no files written, no console log. A value the team set wins.
SNAPSHOT_ENV = "PROBE_AUTO_SNAPSHOT"
CAPTURE_OUTPUTS_ENV = "PROBE_CAPTURE_OUTPUTS"
FINISH_TIMEOUT_ENV = "PROBE_FINISH_TIMEOUT_SEC"
#: How long `mlflow.end_run()` may wait for Probe to take the run's last writes; the rest stays queued
#: (`probe_finish.deferred`). The SDK's 600 s default would hold a training job through a Probe outage.
FINISH_TIMEOUT_SECONDS = 30.0


#: Process-wide env defaults the bridge holds, counted: threads opening and closing MLflow runs at once share one
#: setting, and the last to leave removes it (a plain set/pop let one thread's exit strip another's open).
_ENV_LOCK = threading.Lock()
_ENV_HOLDS: dict[str, int] = {}


@contextlib.contextmanager
def _use_bridge_defaults(*, is_opening: bool) -> Any:
    """Around the bridge's own opens and closes, unless the team set one: no code snapshot (read as a run opens, which
    covers a launcher's run joined through `PROBE_RUN_ID`, and as it closes, so a declined snapshot raises no "may not
    be reproducible" warning), and to open, a short `PROBE_INIT_TIMEOUT_SEC`."""
    from probe.sdk.settings.settings import INIT_TIMEOUT_ENV

    defaults = {SNAPSHOT_ENV: "0", **({INIT_TIMEOUT_ENV: QUICK_INIT_SECONDS} if is_opening else {})}
    with _ENV_LOCK:
        held = [name for name, value in defaults.items()
                if name in _ENV_HOLDS or not os.environ.get(name)]
        for name in held:
            _ENV_HOLDS[name] = _ENV_HOLDS.get(name, 0) + 1
            os.environ[name] = defaults[name]
    try:
        yield
    finally:
        with _ENV_LOCK:
            for name in held:
                _ENV_HOLDS[name] -= 1
                if not _ENV_HOLDS[name]:
                    del _ENV_HOLDS[name]
                    os.environ.pop(name, None)


def get_capture_outputs() -> bool | None:
    """`probe.init`'s `capture_outputs` for a bridged run: False (no files, no log), or None to follow the team's
    `PROBE_CAPTURE_OUTPUTS`. Passed, not set in the env: the SDK reads it again when the run closes."""
    return None if os.environ.get(CAPTURE_OUTPUTS_ENV) else False


def get_finish_timeout() -> float | None:
    """`FINISH_TIMEOUT_SECONDS` for the bridge's closes, unless the team set `PROBE_FINISH_TIMEOUT_SEC`."""
    return None if os.environ.get(FINISH_TIMEOUT_ENV) else FINISH_TIMEOUT_SECONDS


BRIDGE = MlflowBridge()
