from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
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
SIMULATE_TIMEOUT_SECONDS = 1800.0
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
        raise SimulateStepFailed(
            f"Could not run {argv[0]}: install the LiveKit CLI (lk) and sign in "
            "to the project the call was recorded in."
        ) from error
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


def build_livekit_simulate_launcher(
    client: Any,
    *,
    entrypoint: str,
    lk_command: Sequence[str] = ("lk",),
    mode: SimulationMode = "text",
    mock: str = "marked",
    adapt_scenario: AdaptScenario | None = None,
    scenarios_dir: str | Path | None = None,
    sandboxes: Mapping[str, Any] | None = None,
    sandbox_modes: Mapping[str, Any] | None = None,
    on_item_start: Callable[[ReplayItemStartProgress], None] | None = None,
    on_item_finish: Callable[[ReplayItemFinishProgress], None] | None = None,
    timeout_seconds: float = SIMULATE_TIMEOUT_SECONDS,
) -> ProcessLauncher:
    entrypoint_path = Path(entrypoint).resolve()
    saved_scenarios = Path(scenarios_dir or DEFAULT_SCENARIOS_DIR).resolve()

    def simulate_one(
        workdir: Path,
        index: int,
        server_item: dict[str, Any],
        attempt: int,
        experiment_id: str | None,
        replayed_trace_id: str,
        db_branch: DbBranchOptions | bool | None,
    ) -> ReplayItem:
        call = _recorded_call(client, server_item)
        job = recorded_job(call.args, call.kwargs)
        details = recorded_details(job, call.started_at)
        trace_id = _original_trace_id(server_item)
        try:
            scenario, source = _scenario_to_run(
                lk_command,
                recorded_scenario(call.args, call.kwargs),
                job,
                details,
                saved_scenarios / f"{trace_id}.json" if trace_id else None,
                adapt_scenario,
            )
        except SimulateStepFailed as error:
            return failed_replay_item(server_item, attempt, str(error))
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
                    "result_path": str(result_path),
                }
            ),
            encoding="utf-8",
        )
        scenarios_path = workdir / f"scenarios-{index}.yaml"
        scenarios_path.write_text(
            json.dumps(
                {
                    "id": f"bitfab-replay-{uuid.uuid4()}",
                    "name": f"Bitfab replay of {source}",
                    "scenarios": [
                        scenario_for_replay(
                            scenario,
                            f"bitfab-replay-{index}-{attempt}",
                            str(assignment_path),
                            details,
                        )
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        try:
            completed = _run(
                [
                    *lk_command,
                    "agent",
                    "simulate",
                    mode,
                    "--scenarios",
                    str(scenarios_path),
                    "--yes",
                    str(entrypoint_path),
                ],
                timeout=timeout_seconds,
                cwd=str(entrypoint_path.parent),
            )
        except SimulateStepFailed as error:
            return failed_replay_item(server_item, attempt, str(error))
        if result_path.exists():
            item: ReplayItem = json.loads(result_path.read_text(encoding="utf-8"))
            item["trace_error"] = None
            item["replay_error"] = None
            return item
        detail = _output_tail(f"{completed.stdout}\n{completed.stderr}")
        return failed_replay_item(
            server_item,
            attempt,
            f"lk agent simulate exited {completed.returncode} and the LiveKit job "
            "never ran the replay. The agent's session needs instrument() from an "
            "integration with call_trace_function_key set to the replayed key."
            + (f" Last output:\n{detail}" if detail else ""),
        )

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
        try:
            results: list[ReplayItem] = []
            for index, (server_item, attempt) in enumerate(work_items):
                progress.started(server_item, attempt)
                try:
                    item = simulate_one(
                        workdir,
                        index,
                        server_item,
                        attempt,
                        experiment_id,
                        replayed_trace_ids[index],
                        db_branch,
                    )
                except Exception as error:
                    item = failed_replay_item(
                        server_item,
                        attempt,
                        f"The LiveKit simulation could not be run: {error}",
                    )
                progress.finished(item)
                results.append(item)
            return results
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    return launch
