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

from bitfab.livekit_redaction import LiveKitTextPart
from bitfab.livekit_verdicts import (
    LiveKitVerdict,
    graded_verdict,
    save_livekit_verdicts,
    scenario_for_livekit,
)
from bitfab.replay import (
    AdaptContext,
    ProcessLauncher,
    ReplayItem,
    ReplayItemFinishProgress,
    ReplayItemStartProgress,
    ReplayWorkItem,
    _adapt_context,
    _deserialize_inputs,
    _extract_span_data,
    _original_span_id,
    _with_inline_input,
    failed_replay_item,
)
from bitfab.replay_branch import DbBranchOptions
from bitfab.replay_processes import ReplayItemReporter
from bitfab.sandbox import Sandbox
from bitfab.tts_markup import strip_tts_markup

REPLAY_USERDATA_KEY = "bitfab"
SIMULATE_STALL_TIMEOUT_SECONDS = 1800.0
MAX_SCENARIOS_PER_RUN = 250
MAX_CONCURRENT_SCENARIOS = 20
_RESULT_POLL_SECONDS = 0.5
_STOP_GRACE_SECONDS = 20.0
_EXPORT_TIMEOUT_SECONDS = 60.0
_RUN_ID = re.compile(r"^Run:\s+(SR_\w+)", re.MULTILINE)
_OUTPUT_TAIL_LINES = 20

LIVEKIT_PROJECT_FILE = "livekit.toml"

SimulationMode = Literal["text", "audio"]
AdaptScenario = Callable[[dict[str, Any], "dict[str, Any] | None"], dict[str, Any]]
AdaptInputs = Callable[
    [list[Any], dict[str, Any], AdaptContext], tuple[list[Any], dict[str, Any]]
]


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


def _is_repository_root(folder: Path) -> bool:
    return (folder / ".git").exists()


def livekit_project_dir(entrypoint: str | Path) -> Path:
    first = Path(entrypoint).resolve().parent
    for folder in (first, *first.parents):
        if (folder / LIVEKIT_PROJECT_FILE).is_file():
            return folder
        if _is_repository_root(folder):
            break
    return first


def _scenario_adapter(
    adapt_inputs: AdaptInputs, context: AdaptContext
) -> AdaptScenario:
    def adapt(scenario: dict[str, Any], job: dict[str, Any] | None) -> dict[str, Any]:
        args, kwargs = adapt_inputs([scenario, job], {}, context)
        adapted = recorded_scenario(args, kwargs)
        if adapted is None:
            raise SimulateStepFailed(
                "adapt_inputs must return the scenario to run, with instructions, "
                "as its first argument or as scenario=."
            )
        returned_job = recorded_job(args, kwargs)
        if returned_job is not None and returned_job != job:
            raise SimulateStepFailed(
                "adapt_inputs changed the recorded job, which a call that is run again does "
                "not run with: LiveKit starts its own job. Return the job "
                "unchanged, and put what your agent needs in the scenario's "
                "userdata."
            )
        return adapted

    return adapt


CALLER_FRAMING = (
    "You called the agent. You are the person on the other end of this call: "
    "say what you called about and answer the agent's questions the way that "
    "person would."
)
CALLEE_FRAMING = (
    "The agent phoned you, and you answered. You are not calling the agent: "
    "you are the person or business it called. Answer its questions and "
    "requests the way that party would, and let the agent say why it called."
)
TRANSCRIPT_MAX_CHARS = 8000
LABEL_MAX_CHARS = 60


def is_outbound_call(output: Any) -> bool:
    return isinstance(output, Mapping) and output.get("callDirection") == "outbound"


def _spoken_text(text: str) -> str:
    return " ".join(strip_tts_markup(text).split())


def _transcript_lines(output: Any) -> list[tuple[str, str]]:
    transcript = output.get("transcript") if isinstance(output, Mapping) else None
    if not isinstance(transcript, list):
        return []
    lines = [
        (str(line["role"]), _spoken_text(line["text"]))
        for line in transcript
        if isinstance(line, Mapping)
        and line.get("role") in ("agent", "user")
        and isinstance(line.get("text"), str)
    ]
    return [(role, text) for role, text in lines if text]


def _recorded_conversation(lines: Sequence[tuple[str, str]]) -> str:
    kept: list[str] = []
    length = 0
    for role, text in lines:
        line = f"{'Agent' if role == 'agent' else 'You'}: {text}"
        if length + len(line) > TRANSCRIPT_MAX_CHARS:
            kept.append("(The rest of the call is left out.)")
            break
        kept.append(line)
        length += len(line) + 1
    return "\n".join(kept)


def _label(prefix: str, lines: Sequence[tuple[str, str]], role: str) -> str:
    opening = next((text for speaker, text in lines if speaker == role), "")
    if len(opening) > LABEL_MAX_CHARS:
        opening = opening[: LABEL_MAX_CHARS - 3].rstrip() + "..."
    return f"{prefix}: {opening}" if opening else prefix


def recorded_call_scenario(output: Any) -> dict[str, Any] | None:
    """The LiveKit scenario to run for a real call, written from its recorded output.

    The simulated person plays the caller, or with ``callDirection``
    ``"outbound"`` the party the agent phoned, with the same facts and goals
    as in the call's ``transcript`` (``Agent:`` and ``You:`` lines, cut after
    8,000 characters). Use it to see, or adapt, what ``simulate_call()`` and
    ``replay_calls()`` will run for a recorded or imported call.

    Args:
        output: A whole call's recorded output, with ``transcript`` (lines of
            ``role`` ``"agent"`` or ``"user"`` and ``text``) and optionally
            ``callDirection``.

    Returns:
        The scenario's ``label``, ``instructions``, and
        ``agent_expectations`` (always blank: a recording does not say what the
        agent should have done), or ``None`` when the other party never spoke,
        since there is then nothing to play.
    """
    lines = _transcript_lines(output)
    if not any(role == "user" for role, _ in lines):
        return None
    if is_outbound_call(output):
        label = _label("Outbound call", lines, "agent")
        framing, start = (
            CALLEE_FRAMING,
            "When the call connects, answer the way you did there.",
        )
    else:
        label = _label("Recorded call", lines, "user")
        framing, start = (
            CALLER_FRAMING,
            "When the call connects, start the way you did there.",
        )
    return {
        "label": label,
        "instructions": (
            f"{framing}\n\n"
            'This is the recorded call, where "You" is the party you play:\n'
            f"{_recorded_conversation(lines)}\n\n"
            "Play the same party, with the same facts, answers, and goals as in "
            f"the recorded call. {start} Respond to what the agent actually says "
            "rather than repeating your lines word for word."
        ),
        "agent_expectations": "",
    }


@dataclass
class _RecordedCall:
    args: list[Any] = field(default_factory=list)
    kwargs: dict[str, Any] = field(default_factory=dict)
    started_at: str | None = None
    output: Any = None
    fetched: bool = False


def _recorded_call(client: Any, server_item: dict[str, Any]) -> _RecordedCall:
    if "input" in server_item:
        args, kwargs = _deserialize_inputs(
            _with_inline_input({}, server_item), dict_input_as_positional=True
        )
        return _RecordedCall(args, kwargs)
    span_id = _original_span_id(server_item)
    if span_id is None:
        return _RecordedCall(fetched=True)
    span = client.http_client.get_span_raw(span_id, replay_view=True)
    data = _extract_span_data(span)
    args, kwargs = _deserialize_inputs(data, dict_input_as_positional=True)
    return _RecordedCall(args, kwargs, span.get("startedAt"), data["output"], True)


def _recorded_output(
    client: Any, server_item: dict[str, Any], call: _RecordedCall
) -> Callable[[], Any]:
    def output() -> Any:
        if call.fetched:
            return call.output
        span_id = _original_span_id(server_item)
        call.fetched = True
        if span_id is not None:
            span = client.http_client.get_span_raw(span_id, replay_view=True)
            call.output = _extract_span_data(span)["output"]
        return call.output

    return output


def _real_call_scenario(recorded_output: Callable[[], Any]) -> dict[str, Any]:
    scenario = recorded_call_scenario(recorded_output())
    if scenario is None:
        raise SimulateStepFailed(
            "This call ran outside a LiveKit simulation, and its recorded "
            "transcript has no line from the other party, so there is nothing to "
            "build a scenario from. Seed a scenario for the call key to test this "
            "situation instead."
        )
    return scenario


def _scenario_to_run(
    scenario: dict[str, Any] | None,
    job: dict[str, Any] | None,
    details: dict[str, str],
    adapt_scenario: AdaptScenario | None,
    recorded_output: Callable[[], Any],
) -> tuple[dict[str, Any], str]:
    if scenario is not None:
        source = str(scenario.get("label") or scenario.get("id") or "scenario")
        userdata = _decoded_userdata(scenario.get("userdata"))
    else:
        scenario = {
            **_real_call_scenario(recorded_output),
            "agent_expectations": str((job or {}).get("agent_expectations") or ""),
        }
        source = "the recorded call"
        userdata = recorded_userdata(job)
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
            "A whole-call run puts each call in a LiveKit job, a separate process "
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


def _livekit_jobs(
    lk_command: Sequence[str], project_dir: str, lk_output: str
) -> dict[str, dict[str, Any]]:
    run_id = _RUN_ID.search(lk_output)
    if run_id is None:
        return {}
    try:
        exported = _run(
            [*lk_command, "agent", "simulate", "export", run_id.group(1)],
            timeout=_EXPORT_TIMEOUT_SECONDS,
            cwd=project_dir,
        )
        jobs = json.loads(exported.stdout)["run"]["jobs"]
        return {job["scenario_id"]: job for job in jobs}
    except (SimulateStepFailed, ValueError, KeyError, TypeError):
        return {}


_JOB_FAILURE_REASONS = {
    "FAILURE_REASON_AGENT_JOIN_TIMEOUT": "The agent never joined the simulation's room."
}


def _job_did_not_complete(job: dict[str, Any]) -> bool:
    status = job.get("status")
    if status is None:
        return True
    if isinstance(status, int):
        return status in (3, 4)
    return any(word in str(status).upper() for word in ("FAILED", "CANCELLED"))


def _job_failure(job: dict[str, Any]) -> str:
    reason = _JOB_FAILURE_REASONS.get(str(job.get("failure_reason")), "")
    error = job.get("error") or ""
    return " ".join(part for part in (reason, error) if part)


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


def _livekit_verdicts(
    calls: Sequence[_PreparedCall],
    results: Mapping[int, ReplayItem],
    jobs: Mapping[str, Mapping[str, Any]],
    redact_text: Callable[[str, LiveKitTextPart], str],
) -> list[LiveKitVerdict]:
    verdicts: list[LiveKitVerdict] = []
    for call in calls:
        trace_id = call.server_item.get("originalTraceId")
        verdict = graded_verdict(jobs.get(call.scenario["id"], {}))
        expectations = redact_text(
            call.scenario["agent_expectations"].strip(), "scenario"
        ).strip()
        if not trace_id or verdict is None or not expectations:
            continue
        if results[call.index]["error"] is not None:
            continue
        reason = str(jobs[call.scenario["id"]].get("error") or "")
        verdicts.append(
            LiveKitVerdict(
                trace_id,
                expectations,
                call.attempt,
                verdict,
                redact_text(reason, "message"),
            )
        )
    return verdicts


def _finished_item(call: _PreparedCall) -> ReplayItem:
    try:
        item: ReplayItem = json.loads(call.result_path.read_text(encoding="utf-8"))
        item["trace_error"] = None
        item["runner_error"] = None
        item["replay_error"] = None
        return item
    except Exception as error:
        return failed_replay_item(
            call.server_item,
            call.attempt,
            f"The result the LiveKit job wrote could not be read: {error}",
        )


def _nobody_spoke(item: ReplayItem) -> bool:
    output = item["result"]
    return (
        item["error"] is None
        and isinstance(output, Mapping)
        and output.get("transcript") == []
        and not output.get("toolCalls")
    )


def _silent_item(item: ReplayItem, job: Mapping[str, Any]) -> ReplayItem:
    if job.get("status") not in ("STATUS_FAILED", "STATUS_CANCELLED"):
        return item
    reason = "LiveKit ended this call before anyone spoke."
    reported = job.get("error") or job.get("failure_reason")
    if reported:
        reason = f"{reason} LiveKit reported: {reported}"
    return {**item, "error": reason}


def _unfinished_reason(call: _PreparedCall, ended: str, detail: str) -> str:
    if call.started_path.exists():
        reason = f"{ended} before this call finished."
    else:
        reason = (
            f"{ended} and the LiveKit job never started the scenario run. The agent's session "
            "needs instrument() from an integration with call_trace_function_key set "
            "to the key being run."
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
    adapt_inputs: AdaptInputs | None = None,
    sandboxes: Mapping[str, Any] | None = None,
    sandbox_modes: Mapping[str, Any] | None = None,
    on_item_start: Callable[[ReplayItemStartProgress], None] | None = None,
    on_item_finish: Callable[[ReplayItemFinishProgress], None] | None = None,
    stall_timeout_seconds: float = SIMULATE_STALL_TIMEOUT_SECONDS,
    redact_text: Callable[[str, LiveKitTextPart], str] = lambda text, _part: text,
) -> ProcessLauncher:
    entrypoint_path = Path(entrypoint).resolve()
    project_dir = str(livekit_project_dir(entrypoint_path))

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
        scenario, source = _scenario_to_run(
            recorded_scenario(call.args, call.kwargs),
            job,
            details,
            adapt_scenario
            if adapt_inputs is None
            else _scenario_adapter(adapt_inputs, _adapt_context(server_item)),
            _recorded_output(client, server_item, call),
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
        experiment_id: str | None,
    ) -> None:
        def report_started(call: _PreparedCall) -> None:
            if not call.reported_started:
                call.reported_started = True
                progress.started(call.server_item, call.attempt)

        def finish(call: _PreparedCall, item: ReplayItem) -> None:
            report_started(call)
            results[call.index] = item
            progress.finished(item)

        silent: dict[int, ReplayItem] = {}

        def collect() -> bool:
            progressed = False
            for call in calls:
                if call.index in results or call.index in silent:
                    continue
                if call.result_path.exists():
                    item = _finished_item(call)
                    if _nobody_spoke(item):
                        report_started(call)
                        silent[call.index] = item
                    else:
                        finish(call, item)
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
                            f"Bitfab scenario run of {calls[0].source}"
                            if len(calls) == 1
                            else f"Bitfab scenario run of {len(calls)} calls"
                        ),
                        "scenarios": [
                            scenario_for_livekit(call.scenario) for call in calls
                        ],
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
                        cwd=project_dir,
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
            can_take_verdicts = experiment_id is not None and any(
                call.server_item.get("originalTraceId")
                and call.scenario["agent_expectations"].strip()
                for call in calls
            )
            if not unfinished() and not can_take_verdicts:
                return
            jobs = _livekit_jobs(lk_command, project_dir, output)
            tail = _output_tail(output)
            for call in unfinished():
                job = jobs.get(call.scenario["id"], {})
                if call.index in silent:
                    finish(call, _silent_item(silent[call.index], job))
                    continue
                job_error = _job_failure(job) if _job_did_not_complete(job) else ""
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
            if experiment_id is not None:
                save_livekit_verdicts(
                    client,
                    experiment_id,
                    _livekit_verdicts(calls, results, jobs, redact_text),
                )
        except Exception as error:
            reason = (
                str(error)
                if isinstance(error, SimulateStepFailed)
                else f"The LiveKit simulation could not be run: {error}"
            )
            for call in unfinished():
                finish(
                    call,
                    silent.get(call.index)
                    or failed_replay_item(call.server_item, call.attempt, reason),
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
                    experiment_id,
                )
            return [results[index] for index in range(len(work_items))]
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    return launch
