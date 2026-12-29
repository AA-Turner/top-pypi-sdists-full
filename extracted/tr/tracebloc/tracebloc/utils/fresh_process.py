"""Run one function in a new Python process, so nothing it does outlives it.

A model file is the user's code. In the notebook's own process it can change
torch for every model after it: a default device, a patched layer, a module
under another's name. :func:`call` starts a process with the notebook's import
path, folder and environment, and gives back only the bytes the function
returned. The process holds the model's memory and frees it when it ends.
"""

from __future__ import annotations

import builtins
import codecs
import importlib
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
from collections.abc import Mapping
from pathlib import Path
from typing import IO, Any, TextIO, cast

from tracebloc import exceptions

#: Printed output still in the pipe when the process ends is waited for this
#: long: a process the model file started can hold the pipe open for ever.
_LAST_OUTPUT_SECONDS = 5.0

_ANSWER = "answer"
_ERROR = "error"


class ProcessFailedError(RuntimeError):
    """The process could not start, or ended without an answer. The message is one
    line for a person."""


def call(target: str, arguments: Mapping[str, Any]) -> bytes:
    """The bytes ``target`` (``"module:function"``) returns in a new process.

    ``arguments`` are its keyword arguments and must be JSON. What it prints is
    printed here as it comes. An interrupt here ends the process.

    Raises:
        ProcessFailedError: the process could not start, was stopped, or the
            function raised.
    """
    with tempfile.TemporaryDirectory(prefix="tracebloc_process_") as raw:
        folder = Path(raw)
        request = {"target": target, "arguments": dict(arguments)}
        (folder / "request").write_text(json.dumps(request), encoding="utf-8")
        # The import path comes first, before any import that could read it.
        boot = (
            f"import sys; sys.path[:] = {[str(entry) for entry in sys.path]!r}; "
            f"from {__name__} import serve; serve({str(folder)!r})"
        )
        try:
            process = subprocess.Popen(
                # Unbuffered: a line printed just before a crash must not be lost.
                [sys.executable, "-u", "-c", boot],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except (OSError, ValueError, TypeError) as error:
            raise ProcessFailedError(f"Python could not start: {error}") from error
        code = _wait(process)
        answer, failure = folder / _ANSWER, folder / _ERROR
        if answer.is_file():
            return answer.read_bytes()
        if failure.is_file():
            raise ProcessFailedError(failure.read_text(encoding="utf-8"))
        raise ProcessFailedError(_why_it_ended(code))


def serve(folder: str) -> None:
    """The new process: run the request in ``folder`` and leave its answer there."""
    for stream in (sys.stdout, sys.stderr):
        # What _print_from reads, whatever this machine's own encoding for a pipe is.
        cast(io.TextIOWrapper, stream).reconfigure(encoding="utf-8", errors="replace")
    request = json.loads(Path(folder, "request").read_text(encoding="utf-8"))
    module, function = request["target"].split(":")
    name = _ERROR
    try:
        content: bytes = getattr(importlib.import_module(module), function)(**request["arguments"])
        name = _ANSWER
    except BaseException as error:  # noqa: BLE001 - the caller's process reports it
        content = " ".join(f"{type(error).__name__}: {error}".split()).encode()
    staged = Path(folder, name + ".part")
    staged.write_bytes(content)
    os.replace(staged, Path(folder, name))
    for stream in (sys.stdout, sys.stderr):
        stream.flush()
    # Not sys.exit: a thread the model file started must not keep this alive.
    os._exit(0)


def ended_python() -> exceptions.ModelValidationError:
    """The model's failure when its file raises ``SystemExit``."""
    return exceptions.ModelValidationError(
        "The model file ends Python while it runs (sys.exit, exit or quit). Remove that call."
    )


def rebuilt_error(name: str, message: str) -> Exception:
    """An error the process's function reported by its class name and message: that
    class when it takes a message alone, else ``ModelValidationError``."""
    kind = getattr(exceptions, name, None) or getattr(builtins, name, None)
    if isinstance(kind, type) and issubclass(kind, Exception):
        try:
            return kind(message)
        except TypeError:
            pass
    return exceptions.ModelValidationError(message)


def _wait(process: subprocess.Popen[bytes]) -> int:
    """The exit code, printing the process's output here as it comes."""
    assert process.stdout is not None and process.stderr is not None
    readers = [
        threading.Thread(target=_print_from, args=pair, daemon=True)
        for pair in ((process.stdout, sys.stdout), (process.stderr, sys.stderr))
    ]
    try:
        for reader in readers:
            reader.start()
        code = process.wait()
    except BaseException:
        process.kill()
        process.wait()
        raise
    for reader in readers:
        reader.join(_LAST_OUTPUT_SECONDS)
    return code


def _print_from(pipe: IO[bytes], shown: TextIO) -> None:
    descriptor = pipe.fileno()
    # A read can end inside a character.
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    while chunk := os.read(descriptor, 65536):
        shown.write(decoder.decode(chunk))
        shown.flush()


def _why_it_ended(code: int) -> str:
    if code == -getattr(signal, "SIGKILL", 9):
        return (
            "it was stopped before it finished, most often because the notebook "
            "ran out of memory"
        )
    if code < 0:
        return f"it crashed before it finished (signal {-code})"
    return f"it ended before it finished (exit code {code})"
