from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from bitfab.replay import (
    ProcessLauncher,
    ReplayItem,
    ReplayItemFinishProgress,
    ReplayItemStartProgress,
    ReplayWorkItem,
    _deserialize_inputs,
    _extract_span_data,
    _original_span_id,
    _original_trace_id,
    _with_inline_input,
    failed_replay_item,
)
from bitfab.replay_branch import DbBranchOptions
from bitfab.replay_processes import ReplayItemReporter
from bitfab.sandbox import Sandbox
from bitfab.warn_once import warn_once

REPLAY_USERDATA_KEY = "bitfab"
DEFAULT_SCENARIOS_DIR = "livekit-scenarios"
SIMULATE_STALL_TIMEOUT_SECONDS = 1800.0
MAX_SCENARIOS_PER_RUN = 250
MAX_CONCURRENT_SCENARIOS = 20
_RESULT_POLL_SECONDS = 0.5
_STOP_GRACE_SECONDS = 20.0
_EXPORT_TIMEOUT_SECONDS = 60.0
_RUN_ID = re.compile(r"^Run:\s+(SR_\w+)", re.MULTILINE)
_OUTPUT_TAIL_LINES = 20

SimulationMode = Literal["text", "audio"]
AdaptScenario = Callable[[dict[str, Any], "dict[str, Any] | None"], dict[str, Any]]


class SimulateStepFailed(Exception):
    pass


def recorded_scenario(
    args: Sequence[Any], kwargs: Mapping[str, Any]
) -> dict[str, Any] | None:
    scenario = kwargs.get("scenario", args[0] if args else None)
    if isinstance(scenario, Mapping) and "instructions" not in scenario:
        scenario = scenario.get("scenario")
    if isinstance(scenario, Mapping) and scenario.get("instructions"):
        return dict(scenario)
    return None


def recorded_job(
    args: Sequence[Any], kwargs: Mapping[str, Any]
) -> dict[str, Any] | None:
    job = kwargs.get("job", args[1] if len(args) > 1 else None)
    return dict(job) if isinstance(job, Mapping) else None


def recorded_room_sid(job: Mapping[str, Any] | None) -> str | None:
    room = job.get("room") if job is not None else None
    sid = room.get("sid") if isinstance(room, Mapping) else None
    return sid if isinstance(sid, str) and sid else None


def _decoded_userdata(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        value = json.loads(value) if value else {}
    return dict(value) if isinstance(value, Mapping) else {}


def recorded_userdata(job: Mapping[str, Any] | None) -> dict[str, Any]:
    return _decoded_userdata(job.get("replay_userdata") if job is not None else None)


def recorded_details(
    job: Mapping[str, Any] | None, started_at: str | None
) -> dict[str, str]:
    details = {
        "job_metadata": job.get("metadata") if job is not None else None,
        "started_at": started_at,
    }
    return {
        name: value
        for name, value in details.items()
        if isinstance(value, str) and value
    }


def scenario_for_replay(
    scenario: Mapping[str, Any],
    scenario_id: str,
    assignment_path: str,
    details: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    userdata = _decoded_userdata(scenario.get("userdata"))
    adapted = userdata.get(REPLAY_USERDATA_KEY)
    replayed: dict[str, Any] = {
        "id": scenario_id,
        "label": str(scenario.get("label") or "Recorded call"),
        "instructions": str(scenario.get("instructions") or ""),
        "agent_expectations": str(
            scenario.get("agentExpectations")
            or scenario.get("agent_expectations")
            or ""
        ),
        "userdata": {
            **userdata,
            REPLAY_USERDATA_KEY: {
                **(details or {}),
                **(adapted if isinstance(adapted, Mapping) else {}),
                "assignment": assignment_path,
            },
        },
    }
    tags = scenario.get("tags")
    if isinstance(tags, Mapping) and tags:
        replayed["tags"] = {str(key): str(value) for key, value in tags.items()}
    return replayed


def _output_tail(text: str) -> str:
    return "\n".join(text.strip().splitlines()[-_OUTPUT_TAIL_LINES:]).strip()


def _missing_command(command: str) -> SimulateStepFailed:
    return SimulateStepFailed(
        f"Could not run {command}: install the LiveKit CLI (lk) and sign in "
        "to the project the call was recorded in."
    )


def _run(
    argv: list[str], *, timeout: float, cwd: str | None = None
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env=dict(os.environ),
            check=False,
        )
    except FileNotFoundError as error:
        raise _missing_command(argv[0]) from error
    except subprocess.TimeoutExpired as error:
        raise SimulateStepFailed(
            f"{' '.join(argv[:4])} did not finish within {timeout:g}s."
        ) from error


def generate_scenario(lk_command: Sequence[str], room_sid: str) -> dict[str, Any]:
    argv = [
        *lk_command,
        "agent",
        "simulate",
        "scenario",
        "generate",
        "--from-session",
        room_sid,
        "--json",
    ]
    completed = _run(argv, timeout=300.0)
    if completed.returncode != 0:
        detail = _output_tail(completed.stderr or completed.stdout)
        raise SimulateStepFailed(
            f"LiveKit could not build a scenario from session {room_sid}. "
            "LiveKit builds it from the session's recorded chat history, so the "
            "call needs agent observability on in LiveKit Cloud, in the project "
            f"lk is signed in to. {detail}".strip()
        )
    try:
        generated = json.loads(completed.stdout)
    except ValueError as error:
        raise SimulateStepFailed(
            f"lk printed a scenario for session {room_sid} that is not JSON: "
            f"{_output_tail(completed.stdout)}"
        ) from error
    if not isinstance(generated, dict) or not generated.get("instructions"):
        raise SimulateStepFailed(
            f"LiveKit's scenario for session {room_sid} has no instructions for "
            "the simulated caller."
        )
    return generated


def _saved_scenario(path: Path) -> dict[str, Any] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError):
        return None
    try:
        saved = json.loads(text)
    except ValueError as error:
        raise SimulateStepFailed(
            f"The scenario saved for this call in {path} is not JSON: {error}. Fix "
            "it, or delete it to have LiveKit write a new one."
        ) from error
    if not isinstance(saved, dict) or not saved.get("instructions"):
        raise SimulateStepFailed(
            f"The scenario saved for this call in {path} has no instructions. Fix "
            "it, or delete it to have LiveKit write a new one."
        )
    return saved


def _save_scenario(path: Path, scenario: Mapping[str, Any]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        partial_path = path.with_name(f"{path.name}.{uuid.uuid4()}.partial")
        partial_path.write_text(
            json.dumps(scenario, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        partial_path.replace(path)
    except OSError as error:
        warn_once(
            f"livekit-scenario-unsaved:{path.parent}",
            f"Bitfab could not save the scenario LiveKit wrote for a real call in "
            f"{path.parent}, so the next replay of that call may run a different "
            f"one: {error}",
        )


@dataclass
class _RecordedCall:
    args: list[Any] = field(default_factory=list)
    kwargs: dict[str, Any] = field(default_factory=dict)
    started_at: str | None = None


def _recorded_call(client: Any, server_item: dict[str, Any]) -> _RecordedCall:
    if "input" in server_item:
        args, kwargs = _deserialize_inputs(
            _with_inline_input({}, server_item), dict_input_as_positional=True
        )
        return _RecordedCall(args, kwargs)
    span_id = _original_span_id(server_item)
    if span_id is None:
        return _RecordedCall()
    span = client.http_client.get_span_raw(span_id, replay_view=True)
    args, kwargs = _deserialize_inputs(
        _extract_span_data(span), dict_input_as_positional=True
    )
    return _RecordedCall(args, kwargs, span.get("startedAt"))


def _real_call_scenario(
    lk_command: Sequence[str], job: dict[str, Any] | None, saved_path: Path | None
) -> tuple[dict[str, Any], str]:
    if saved_path is not None:
        saved = _saved_scenario(saved_path)
        if saved is not None:
            return saved, str(saved.get("label") or saved_path.stem)
    room_sid = recorded_room_sid(job)
    if room_sid is None:
        raise SimulateStepFailed(
            "This call ran outside a LiveKit simulation and was recorded without "
            "its LiveKit room ID, so there is no scenario to run and LiveKit "
            "cannot build one. Calls recorded inside a LiveKit job by this SDK "
            "version or later carry the room."
            + (
                f" To replay this one, write its scenario in {saved_path}."
                if saved_path is not None
                else ""
            )
        )
    generated = generate_scenario(lk_command, room_sid)
    if saved_path is not None:
        _save_scenario(saved_path, generated)
    return generated, f"LiveKit session {room_sid}"


def _scenario_to_run(
    lk_command: Sequence[str],
    scenario: dict[str, Any] | None,
    job: dict[str, Any] | None,
    details: dict[str, str],
    saved_path: Path | None,
    adapt_scenario: AdaptScenario | None,
) -> tuple[dict[str, Any], str]:
    if scenario is not None:
        source = str(scenario.get("label") or scenario.get("id") or "scenario")
        userdata = _decoded_userdata(scenario.get("userdata"))
    else:
        scenario, source = _real_call_scenario(lk_command, job, saved_path)
        userdata = {
            **_decoded_userdata(scenario.get("userdata")),
            **recorded_userdata(job),
        }
    userdata.pop(REPLAY_USERDATA_KEY, None)
    if details:
        userdata[REPLAY_USERDATA_KEY] = dict(details)
    scenario = {**scenario, "userdata": userdata}
    if adapt_scenario is not None:
        scenario = adapt_scenario(scenario, job)
        if not isinstance(scenario, Mapping) or not scenario.get("instructions"):
            raise SimulateStepFailed(
                "adapt_scenario must return a scenario with instructions."
            )
    return dict(scenario), source


def sandbox_settings_for_job(sandboxes: Any) -> dict[str, Any] | None:
    if not sandboxes:
        return None
    if not isinstance(sandboxes, Mapping) or any(
        isinstance(setting, Sandbox) for setting in sandboxes.values()
    ):
        raise ValueError(
            "replay_calls() runs each call in a LiveKit job, a separate process "
            "that a built sandbox cannot be sent to. Name each service's mode "
            'instead, such as sandboxes={"github": "read-real-write-fake"}, or set '
            "the sandbox on the Bitfab client in your agent."
        )
    return {
        service: dict(setting) if isinstance(setting, Mapping) else setting
        for service, setting in sandboxes.items()
    }


def _process_table() -> dict[int, tuple[int, str]]:
    try:
        listed = subprocess.run(
            ["ps", "-axo", "pid=,ppid=,lstart="],
            capture_output=True,
            text=True,
            timeout=10.0,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    table: dict[int, tuple[int, str]] = {}
    for line in listed.stdout.splitlines():
        pid, parent, started = line.split(None, 2)
        table[int(pid)] = (int(parent), started.strip())
    return table


def _started_by(pid: int, table: Mapping[int, tuple[int, str]]) -> dict[int, str]:
    found: dict[int, str] = {}
    parents = {pid}
    while parents:
        children = {
            child: started
            for child, (parent, started) in table.items()
            if parent in parents and child not in found
        }
        found.update(children)
        parents = set(children)
    return found


def _stop_simulation(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    started = _started_by(process.pid, _process_table())
    try:
        with contextlib.suppress(OSError, ValueError, subprocess.TimeoutExpired):
            process.send_signal(signal.SIGINT)
            process.wait(timeout=_STOP_GRACE_SECONDS)
    finally:
        table = _process_table()
        started.update(_started_by(process.pid, table))
        for pid, started_at in started.items():
            if table.get(pid, (0, ""))[1] == started_at:
                with contextlib.suppress(OSError):
                    os.kill(pid, signal.SIGKILL)
        if process.poll() is None:
            process.kill()
            process.wait()


def _job_errors(lk_command: Sequence[str], lk_output: str) -> dict[str, str]:
    run_id = _RUN_ID.search(lk_output)
    if run_id is None:
        return {}
    try:
        exported = _run(
            [*lk_command, "agent", "simulate", "export", run_id.group(1)],
            timeout=_EXPORT_TIMEOUT_SECONDS,
        )
        jobs = json.loads(exported.stdout)["run"]["jobs"]
        return {job["scenario_id"]: job["error"] for job in jobs if job.get("error")}
    except (SimulateStepFailed, ValueError, KeyError, TypeError):
        return {}


@dataclass
class _PreparedCall:
    index: int
    server_item: dict[str, Any]
    attempt: int
    scenario: dict[str, Any]
    source: str
    started_path: Path
    result_path: Path
    reported_started: bool = False


def _finished_item(call: _PreparedCall) -> ReplayItem:
    try:
        item: ReplayItem = json.loads(call.result_path.read_text(encoding="utf-8"))
        item["trace_error"] = None
        item["replay_error"] = None
        return item
    except Exception as error:
        return failed_replay_item(
            call.server_item,
            call.attempt,
            f"The result the LiveKit job wrote could not be read: {error}",
        )


def _unfinished_reason(call: _PreparedCall, ended: str, detail: str) -> str:
    if call.started_path.exists():
        reason = f"{ended} before this call finished."
    else:
        reason = (
            f"{ended} and the LiveKit job never ran the replay. The agent's session "
            "needs instrument() from an integration with call_trace_function_key set "
            "to the replayed key."
        )
    return f"{reason} {detail}".strip()


def build_livekit_simulate_launcher(
    client: Any,
    *,
    entrypoint: str,
    lk_command: Sequence[str] = ("lk",),
    mode: SimulationMode = "text",
    mock: str = "marked",
    max_concurrency: int | None = None,
    adapt_scenario: AdaptScenario | None = None,
    scenarios_dir: str | Path | None = None,
    sandboxes: Mapping[str, Any] | None = None,
    sandbox_modes: Mapping[str, Any] | None = None,
    on_item_start: Callable[[ReplayItemStartProgress], None] | None = None,
    on_item_finish: Callable[[ReplayItemFinishProgress], None] | None = None,
    stall_timeout_seconds: float = SIMULATE_STALL_TIMEOUT_SECONDS,
) -> ProcessLauncher:
    entrypoint_path = Path(entrypoint).resolve()
    saved_scenarios = Path(scenarios_dir or DEFAULT_SCENARIOS_DIR).resolve()

    def prepare(
        workdir: Path,
        index: int,
        server_item: dict[str, Any],
        attempt: int,
        experiment_id: str | None,
        replayed_trace_id: str,
        db_branch: DbBranchOptions | bool | None,
    ) -> _PreparedCall:
        call = _recorded_call(client, server_item)
        job = recorded_job(call.args, call.kwargs)
        details = recorded_details(job, call.started_at)
        trace_id = _original_trace_id(server_item)
        scenario, source = _scenario_to_run(
            lk_command,
            recorded_scenario(call.args, call.kwargs),
            job,
            details,
            saved_scenarios / f"{trace_id}.json" if trace_id else None,
            adapt_scenario,
        )
        started_path = workdir / f"started-{index}"
        result_path = workdir / f"result-{index}.json"
        assignment_path = workdir / f"assignment-{index}.json"
        assignment_path.write_text(
            json.dumps(
                {
                    "experiment_id": experiment_id,
                    "server_item": server_item,
                    "replayed_trace_id": replayed_trace_id,
                    "attempt": attempt,
                    "mock": mock,
                    "db_branch": db_branch,
                    "sandboxes": None if sandboxes is None else dict(sandboxes),
                    "sandbox_modes": (
                        None if sandbox_modes is None else dict(sandbox_modes)
                    ),
                    "started_path": str(started_path),
                    "result_path": str(result_path),
                }
            ),
            encoding="utf-8",
        )
        replayed = scenario_for_replay(
            scenario, f"bitfab-replay-{index}-{attempt}", str(assignment_path), details
        )
        return _PreparedCall(
            index=index,
            server_item=server_item,
            attempt=attempt,
            scenario=json.loads(json.dumps(replayed)),
            source=source,
            started_path=started_path,
            result_path=result_path,
        )

    def simulate(
        workdir: Path,
        calls: list[_PreparedCall],
        progress: ReplayItemReporter,
        results: dict[int, ReplayItem],
    ) -> None:
        def report_started(call: _PreparedCall) -> None:
            if not call.reported_started:
                call.reported_started = True
                progress.started(call.server_item, call.attempt)

        def finish(call: _PreparedCall, item: ReplayItem) -> None:
            report_started(call)
            results[call.index] = item
            progress.finished(item)

        def collect() -> bool:
            progressed = False
            for call in calls:
                if call.index in results:
                    continue
                if call.result_path.exists():
                    finish(call, _finished_item(call))
                    progressed = True
                elif not call.reported_started and call.started_path.exists():
                    report_started(call)
                    progressed = True
            return progressed

        def run_lk() -> tuple[str, str]:
            first = calls[0].index
            scenarios_path = workdir / f"scenarios-{first}.yaml"
            scenarios_path.write_text(
                json.dumps(
                    {
                        "id": f"bitfab-replay-{uuid.uuid4()}",
                        "name": (
                            f"Bitfab replay of {calls[0].source}"
                            if len(calls) == 1
                            else f"Bitfab replay of {len(calls)} calls"
                        ),
                        "scenarios": [call.scenario for call in calls],
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            log_path = workdir / f"lk-{first}.log"
            argv = [
                *lk_command,
                "agent",
                "simulate",
                mode,
                *(
                    []
                    if max_concurrency is None
                    else ["--concurrency", str(max_concurrency)]
                ),
                "--scenarios",
                str(scenarios_path),
                "--yes",
                str(entrypoint_path),
            ]
            with log_path.open("wb") as log:
                try:
                    process = subprocess.Popen(
                        argv,
                        stdin=subprocess.DEVNULL,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        cwd=str(entrypoint_path.parent),
                    )
                except FileNotFoundError as error:
                    raise _missing_command(argv[0]) from error
                try:
                    ended = wait_for_lk(process)
                finally:
                    _stop_simulation(process)
            collect()
            return ended, log_path.read_text(encoding="utf-8", errors="replace")

        def wait_for_lk(process: subprocess.Popen[bytes]) -> str:
            deadline = time.monotonic() + stall_timeout_seconds
            while True:
                with contextlib.suppress(subprocess.TimeoutExpired):
                    code = process.wait(timeout=_RESULT_POLL_SECONDS)
                    return f"lk agent simulate exited {code}"
                if collect():
                    deadline = time.monotonic() + stall_timeout_seconds
                if time.monotonic() >= deadline:
                    return (
                        "lk agent simulate was stopped after "
                        f"{stall_timeout_seconds:g}s with no call starting or finishing"
                    )

        def unfinished() -> list[_PreparedCall]:
            return [call for call in calls if call.index not in results]

        try:
            ended, output = run_lk()
            if not unfinished():
                return
            job_errors = _job_errors(lk_command, output)
            tail = _output_tail(output)
            for call in unfinished():
                job_error = job_errors.get(call.scenario["id"])
                detail = (
                    f"LiveKit reported: {job_error}"
                    if job_error
                    else f"Last output:\n{tail}"
                    if tail
                    else ""
                )
                finish(
                    call,
                    failed_replay_item(
                        call.server_item,
                        call.attempt,
                        _unfinished_reason(call, ended, detail),
                    ),
                )
        except Exception as error:
            reason = (
                str(error)
                if isinstance(error, SimulateStepFailed)
                else f"The LiveKit simulation could not be run: {error}"
            )
            for call in unfinished():
                finish(call, failed_replay_item(call.server_item, call.attempt, reason))

    def launch(
        work_items: list[ReplayWorkItem],
        experiment_id: str | None,
        replayed_trace_ids: list[str],
        carried_over_items: Sequence[ReplayItem] = (),
        db_branch: DbBranchOptions | bool | None = None,
    ) -> list[ReplayItem]:
        workdir = Path(tempfile.mkdtemp(prefix="bitfab-livekit-replay-"))
        progress = ReplayItemReporter(
            carried_over_items,
            total=len(work_items) + len(carried_over_items),
            experiment_id=experiment_id,
            on_item_start=on_item_start,
            on_item_finish=on_item_finish,
        )
        results: dict[int, ReplayItem] = {}
        prepared: list[_PreparedCall] = []
        try:
            for index, (server_item, attempt) in enumerate(work_items):
                try:
                    prepared.append(
                        prepare(
                            workdir,
                            index,
                            server_item,
                            attempt,
                            experiment_id,
                            replayed_trace_ids[index],
                            db_branch,
                        )
                    )
                except Exception as error:
                    reason = (
                        str(error)
                        if isinstance(error, SimulateStepFailed)
                        else f"This call's scenario could not be prepared: {error}"
                    )
                    results[index] = failed_replay_item(server_item, attempt, reason)
                    progress.started(server_item, attempt)
                    progress.finished(results[index])
            for first in range(0, len(prepared), MAX_SCENARIOS_PER_RUN):
                simulate(
                    workdir,
                    prepared[first : first + MAX_SCENARIOS_PER_RUN],
                    progress,
                    results,
                )
            return [results[index] for index in range(len(work_items))]
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    return launch
