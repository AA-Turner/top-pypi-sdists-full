import contextlib
import os
import shlex
import subprocess
import time
import uuid
from dataclasses import dataclass
from typing import List

import structlog

from rasa.__main__ import main
from rasa.dialogue_understanding.constants import (
    RASA_RECORD_COMMANDS_AND_PROMPTS_ENV_VAR_NAME,
)
from rasa.model_manager import config
from rasa.model_manager.utils import ensure_base_directory_exists, logs_path
from rasa.tracing.genai.span_store import SPAN_HISTORY_ENV_VAR, SpanHistoryMode
from rasa.utils.provider_settings import applied_generation

structlogger = structlog.get_logger(__name__)

warm_rasa_processes: List["WarmRasaProcess"] = []

NUMBER_OF_INITIAL_PROCESSES = 1

REAP_TIMEOUT_SECONDS = 0.2

# Terminated processes that had not exited when they were last looked at.
_terminated_processes: List[subprocess.Popen] = []


@dataclass
class WarmRasaProcess:
    """Data class to store a warm Rasa process.

    A "warm" Rasa process is one where we've done the heavy lifting of
    importing key modules ahead of time (e.g. litellm). This is to avoid
    long import times when we actually want to run a command.

    This is a started process waiting for a Rasa CLI command. It's
    output is stored in a log file identified by `log_id`.

    The process keeps the environment it was started with, so
    `provider_settings_generation` records which set of provider settings
    that environment holds.
    """

    process: subprocess.Popen
    log_id: str
    provider_settings_generation: int = 0


def _create_warm_rasa_process() -> WarmRasaProcess:
    """Create a new warm Rasa process."""
    command = [
        config.RASA_PYTHON_PATH,
        "-m",
        "rasa.model_manager.warm_rasa_process",
    ]

    # Read before the environment is copied: if a new set is applied in
    # between, the process is labelled older than it is and only replaced
    # once too often, never handed out with a stale environment.
    provider_settings_generation = applied_generation()
    envs = os.environ.copy()
    envs[RASA_RECORD_COMMANDS_AND_PROMPTS_ENV_VAR_NAME] = "true"
    # Agents run as short-lived subprocesses next to each other, so the
    # Inspector's span history stays in memory instead of piling up as files.
    envs.setdefault(SPAN_HISTORY_ENV_VAR, SpanHistoryMode.MEMORY.value)

    log_id = uuid.uuid4().hex
    log_path = logs_path(log_id)

    ensure_base_directory_exists(log_path)

    # The child gets its own copy of the file descriptor, so the log can be
    # closed here once the process has started.
    try:
        with open(log_path, "w") as log_file:
            process = subprocess.Popen(
                command,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                stdin=subprocess.PIPE,
                env=envs,
            )
    except Exception:
        # Removed only after the with block has closed the file: Windows
        # cannot delete a file that is still open.
        with contextlib.suppress(OSError):
            os.remove(log_path)
        raise

    structlogger.debug(
        "model_trainer.created_warm_rasa_process",
        pid=process.pid,
        command=command,
        log_path=log_path,
    )

    return WarmRasaProcess(
        process=process,
        log_id=log_id,
        provider_settings_generation=provider_settings_generation,
    )


def _reap_terminated_process(process: subprocess.Popen) -> None:
    """Collect the exit status of a terminated process so it leaves no zombie.

    Waits only briefly, since this runs on the event loop. A process that
    takes longer to exit is remembered and collected on a later call, or the
    next time a warm process is handed out.
    """
    _collect_exited_processes()
    try:
        process.wait(timeout=REAP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        _terminated_processes.append(process)


def _collect_exited_processes() -> None:
    """Forget the terminated processes that have exited by now."""
    _terminated_processes[:] = [
        process for process in _terminated_processes if process.poll() is None
    ]


def _is_stale(warm_rasa_process: WarmRasaProcess) -> bool:
    """Tell whether provider settings changed after the process was created."""
    return warm_rasa_process.provider_settings_generation != applied_generation()


def _discard_warm_rasa_process(warm_rasa_process: WarmRasaProcess) -> None:
    """Terminate a warm process that will never be used and drop its log."""
    process = warm_rasa_process.process
    if process.poll() is None:
        process.terminate()
    if process.stdin is not None:
        with contextlib.suppress(OSError):
            process.stdin.close()
    _reap_terminated_process(process)
    # Removing can fail, on Windows while the terminated process still holds
    # the file open. The log, with whatever the process wrote during warmup,
    # then stays on disk.
    with contextlib.suppress(OSError):
        os.remove(logs_path(warm_rasa_process.log_id))
    structlogger.debug(
        "model_trainer.discarded_stale_warm_rasa_process", pid=process.pid
    )


def _replace_stale_warm_rasa_processes() -> None:
    """Replace every pooled process older than the current provider settings.

    Each replacement is created before the stale process is discarded and the
    pool is rebuilt entry by entry, so a failure part-way leaves every pooled
    process either untouched or already replaced.
    """
    for index, warm_rasa_process in enumerate(warm_rasa_processes):
        if not _is_stale(warm_rasa_process):
            continue
        warm_rasa_processes[index] = _create_warm_rasa_process()
        _discard_warm_rasa_process(warm_rasa_process)


def initialize_warm_rasa_process() -> None:
    """Initialize the warm Rasa processes."""
    global warm_rasa_processes
    for _ in range(NUMBER_OF_INITIAL_PROCESSES):
        warm_rasa_processes.append(_create_warm_rasa_process())


def shutdown_warm_rasa_processes() -> None:
    """Shutdown all warm Rasa processes."""
    global warm_rasa_processes
    for warm_rasa_process in warm_rasa_processes:
        warm_rasa_process.process.terminate()
    warm_rasa_processes = []


def start_rasa_process(cwd: str, arguments: List[str]) -> WarmRasaProcess:
    """Start a Rasa process.

    This will start a Rasa process with the given current working directory
    and arguments. The process will be a warm one, meaning that it has already
    imported all necessary modules.
    """
    warm_rasa_process = _get_warm_rasa_process()
    _pass_arguments_to_process(warm_rasa_process.process, cwd, arguments)
    return warm_rasa_process


def _get_warm_rasa_process() -> WarmRasaProcess:
    """Get a warm Rasa process.

    This will return a warm Rasa process from the pool and create a
    new one to replace it. Pooled processes started before the provider
    settings last changed are replaced first, so the returned process always
    holds the current settings.
    """
    global warm_rasa_processes

    _collect_exited_processes()
    _replace_stale_warm_rasa_processes()

    if not warm_rasa_processes:
        warm_rasa_processes = [_create_warm_rasa_process()]

    previous_warm_rasa_process = warm_rasa_processes.pop(0)

    if previous_warm_rasa_process.process.poll() is not None:
        # process has finished (for some reason...)
        # back up plan is to create a new one on the spot.
        # this should not happen, but let's be safe
        structlogger.warning(
            "model_trainer.warm_rasa_process_finished_unexpectedly",
            pid=previous_warm_rasa_process.process.pid,
        )
        previous_warm_rasa_process = _create_warm_rasa_process()

    try:
        warm_rasa_processes.append(_create_warm_rasa_process())
    except OSError as error:
        # The process taken from the pool is running and waits for a command,
        # so it is handed out anyway rather than left running unused. The
        # next call creates a process on the spot.
        structlogger.warning(
            "model_trainer.warm_rasa_process_refill_failed", error=str(error)
        )
    return previous_warm_rasa_process


def _serialize_cli_arguments(arguments: List[str]) -> str:
    """Serialize CLI arguments for the warm-process stdin protocol.

    The child parses this line with ``shlex.split``, which treats a backslash
    as an escape. Quoting keeps Windows paths and embedded spaces intact; a
    bare join strips every separator from a drive path.
    """
    return " ".join(shlex.quote(argument) for argument in arguments)


def _pass_arguments_to_process(
    process: subprocess.Popen, cwd: str, arguments: List[str]
) -> None:
    """Pass arguments to a warm Rasa process.

    The process is waiting for input on stdin. We pass the current working
    directory and the arguments to run a Rasa CLI command.
    """
    arguments_string = _serialize_cli_arguments(arguments)
    process.stdin.write(cwd.encode())  # type: ignore[union-attr]
    process.stdin.write("\n".encode())  # type: ignore[union-attr]
    process.stdin.write(arguments_string.encode())  # type: ignore[union-attr]
    process.stdin.write("\n".encode())  # type: ignore[union-attr]
    process.stdin.flush()  # type: ignore[union-attr]


def warmup() -> None:
    """Import all necessary modules to warm up the process.

    This should include all the modules that take a long time to import.
    We import them now, so that the training / deployment can later
    directly start.
    """
    start_time = time.time()
    try:
        # Only modules a running bot also needs: a bot keeps everything this
        # imports for its whole life. pandas and matplotlib used to be listed,
        # though no bot needs them. tensorflow was listed too; where it is not
        # installed the ImportError stopped warmup before rasa.validator, and
        # where it is, warmup loaded tensorflow and rasa.validator (with
        # scikit-learn) into every spare and bot.
        import litellm  # noqa: F401
        import numpy  # noqa: F401
    except ImportError as e:
        structlogger.warning(
            "model_trainer.warmup_error",
            error=str(e),
        )
        pass
    finally:
        end_time = time.time()
        structlogger.debug(
            "model_trainer.warmup_time",
            time_in_seconds=end_time - start_time,
        )


def warm_rasa_main() -> None:
    """Entry point for processes waiting for their command to run.

    The process will wait for the current working directory and the command
    to run. These will be send on stdin by the parent process. After receiving
    the input, we will kick things of starting or running a bot.

    Uses the normal Rasa CLI entry point (e.g. `rasa train --data ...`).
    """
    warmup()

    cwd = input()

    # this should be `train --data ...` or similar
    cli_arguments_str = input()
    # splits the arguments string into a list of arguments as expected by `argparse`
    arguments = shlex.split(cli_arguments_str)

    # needed to make sure the passed arguments are relative to the working directory
    os.chdir(cwd)

    main(arguments)


if __name__ == "__main__":
    warm_rasa_main()
