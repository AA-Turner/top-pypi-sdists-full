
import contextlib
import time
import urllib.request
from typing import Iterator, Optional

import urllib3

from boat_sdk import _shared
from boat_sdk._shared import TERMINAL_PROMPT_STATUSES
from boat_sdk.api.boat_api import BoatApi
from boat_sdk.exceptions import ApiException
from boat_sdk.models.command_request import CommandRequest
from boat_sdk.models.file_url_request import FileUrlRequest
from boat_sdk.models.file_write_request import FileWriteRequest


def _deadline(timeout_seconds: Optional[float]) -> Optional[float]:
    return None if timeout_seconds is None else time.time() + timeout_seconds


def _sleep_or_timeout(deadline: Optional[float], poll_interval_seconds: float) -> None:
    if deadline is not None and time.time() >= deadline:
        raise TimeoutError("Timed out waiting for sandbox state")
    time.sleep(poll_interval_seconds)


def wait_until_ready(api: BoatApi, sandbox_id: str, timeout_seconds: Optional[float] = 300, poll_interval_seconds: float = 2):
    """Wait until a sandbox can accept work (state ready/idle/running)."""
    deadline = _deadline(timeout_seconds)
    while True:
        sandbox = api.get(sandbox_id).sandbox
        if _shared.reached(sandbox, {"ready", "idle", "running"}):
            return sandbox
        _sleep_or_timeout(deadline, poll_interval_seconds)


def wait_until_idle(api: BoatApi, sandbox_id: str, timeout_seconds: Optional[float] = 600, poll_interval_seconds: float = 2):
    """Wait until a sandbox reaches idle."""
    deadline = _deadline(timeout_seconds)
    while True:
        sandbox = api.get(sandbox_id).sandbox
        if _shared.reached(sandbox, {"idle"}):
            return sandbox
        _sleep_or_timeout(deadline, poll_interval_seconds)


def wait_for_desktop(api: BoatApi, sandbox_id: str, timeout_seconds: Optional[float] = 300, poll_interval_seconds: float = 2, vnc: int = 1, public_access: bool = False):
    """Wait until the desktop endpoint returns a usable desktopUrl."""
    deadline = _deadline(timeout_seconds)
    while True:
        desktop_request = {"publicAccess": True} if public_access else {}
        desktop = api.desktop(sandbox_id, vnc=vnc, desktop_request=desktop_request)
        if _shared.desktop_ready(desktop):
            return desktop
        _sleep_or_timeout(deadline, poll_interval_seconds)


def wait_for_prompt(api: BoatApi, sandbox_id: str, prompt_id: str, timeout_seconds: Optional[float] = 1800, poll_interval_seconds: float = 2):
    """Wait for a prompt run to finish or fail and return its PromptRun."""
    deadline = _deadline(timeout_seconds)
    while True:
        run = api.prompt_run_status(sandbox_id, prompt_id).prompt_run
        if run.status in TERMINAL_PROMPT_STATUSES:
            return run
        _sleep_or_timeout(deadline, poll_interval_seconds)


def wait_for_prompt_done(api: BoatApi, sandbox_id: str, prompt_id: str, timeout_seconds: Optional[float] = 1800, poll_interval_seconds: float = 2):
    """Alias for wait_for_prompt()."""
    return wait_for_prompt(api, sandbox_id, prompt_id, timeout_seconds, poll_interval_seconds)


def _event_frames(
    api: BoatApi,
    sandbox_id: str,
    type: Optional[str] = None,
    conversation: Optional[str] = None,
    cursor: Optional[str] = None,
    prompt_id: Optional[str] = None,
    timeout_seconds: Optional[float] = None,
) -> Iterator[dict]:
    deadline = _deadline(timeout_seconds)
    position = _shared.EventFrames(cursor)

    def open_stream():
        return api.events_stream_without_preload_content(
            sandbox_id,
            cursor=position.cursor,
            type=type,
            conversation=conversation,
            prompt_id=prompt_id,
            _request_timeout=_ATTACH_TIMEOUT,
        )

    with contextlib.closing(_reconnecting_frames(open_stream)) as frames:
        for frame in frames:
            # The server sends a heartbeat every 15 s, so this check runs at least that often.
            if deadline is not None and time.time() >= deadline:
                raise TimeoutError("Timed out streaming sandbox events")
            frame, done = position.take(frame)
            if frame is not None:
                yield frame
            if done:
                return


def stream_events(
    api: BoatApi,
    sandbox_id: str,
    type: Optional[str] = None,
    conversation: Optional[str] = None,
    cursor: Optional[str] = None,
    timeout_seconds: Optional[float] = None,
) -> Iterator[dict]:
    """Yield what the agent does as it happens, until you stop the loop.

    Frames are dicts, as sent by ``GET /sandboxes/{id}/events/stream``:
    ``{"type": "text_delta", "conversationId", "promptId", "messageId", "offset", "text"}``
    is reply text as the model writes it. ``{"type": "event", "event", "cursor",
    "streamedMessageIds"}`` is one event of ``events()``; it comes again when the
    event changes, so replace the event with the same ``event["id"]``. When
    ``streamedMessageIds`` is present, ``event["data"]["content"]`` is the text of
    those text_delta messages: do not show it a second time.

    Without ``cursor`` the stream starts now. ``type`` and ``conversation`` are
    comma-separated filters. The helper reconnects after the server's 10-minute
    limit and after a network cut (for up to 60 s), hides heartbeats, and raises
    RuntimeError on an ``error`` frame.
    """
    return _event_frames(api, sandbox_id, type=type, conversation=conversation, cursor=cursor, timeout_seconds=timeout_seconds)


def stream_prompt(
    api: BoatApi,
    sandbox_id: str,
    prompt_request,
    timeout_seconds: Optional[float] = 1800,
) -> Iterator[dict]:
    """Queue a prompt (a PromptRequest or a string), then yield its reply as it is written.

    Chunks are dicts: ``{"type": "text", "text", "conversationId", "messageId"}`` is
    reply text; print every ``text`` and you have the full reply exactly once, also
    on a sandbox whose agent does not stream text. ``{"type": "event", "event"}`` is
    one event (prompt state, response, tool calls); it comes again when it changes.
    The last chunk is ``{"type": "done", "promptRun"}``.
    """
    # The stream starts after the newest event, so no event of the prompt is missed.
    newest = api.events(sandbox_id, limit=1).events or []
    cursor = _shared.event_cursor(newest[0]) if newest else None
    prompt_id = api.prompt(sandbox_id, _shared.as_prompt_request(prompt_request)).prompt_id
    chunks = _shared.PromptChunks()
    for frame in _event_frames(api, sandbox_id, cursor=cursor, prompt_id=prompt_id, timeout_seconds=timeout_seconds):
        yield from chunks.take(frame)


def stop_and_remove(api: BoatApi, sandbox_id: str, delete: bool = False):
    """Stop a sandbox, or delete it outright.

    The default stops the sandbox and keeps its snapshots, so it can be resumed or
    forked later. ``delete=True`` is irreversible: the sandbox is force-stopped
    without a final snapshot and every snapshot chain only it uses is deleted.
    """
    if delete:
        return api.delete_sandbox(sandbox_id=sandbox_id, x_ascii_confirm_delete=sandbox_id)
    return api.stop(sandbox_id)


def read_text(api: BoatApi, sandbox_id: str, path: str) -> str:
    return api.read_file(sandbox_id, path, encoding="utf8").content


def write_text(api: BoatApi, sandbox_id: str, path: str, content: str):
    return api.write_file(sandbox_id, FileWriteRequest(path=path, content=content, encoding="utf8"))


_STREAM_RETRY_SECONDS = _shared.STREAM_RETRY_SECONDS
_is_retryable = _shared.is_retryable


def exec_command(api: BoatApi, sandbox_id: str, command: str, cwd: Optional[str] = None, timeout_seconds: int = 30):
    """Run a command and return its result.

    Safe to call right after ``resume()``: a refusal that never ran the command
    (``retryable: true``, the sandbox is still restoring) is resent for up to 60 s.
    """
    deadline = time.time() + _STREAM_RETRY_SECONDS
    while True:
        try:
            return api.command(sandbox_id, CommandRequest(command=command, cwd=cwd, timeout_seconds=timeout_seconds))
        except ApiException as e:
            # The 1 s pause before the resend must also fit before the deadline.
            if not _is_retryable(e) or time.time() + 1 >= deadline:
                raise
        time.sleep(1)


def _ndjson_frames(response) -> Iterator[dict]:
    lines = _shared.NdjsonLines()
    # stream() hands over each chunk as it arrives, so a line is yielded the
    # moment the sandbox writes it, not when the command ends.
    for chunk in response.stream(4096):
        yield from lines.feed(chunk)
    yield from lines.rest()


def stream_command(api: BoatApi, sandbox_id: str, command: str, cwd: Optional[str] = None, timeout_seconds: int = 30) -> Iterator[dict]:
    """Run a command and yield its output as the command writes it.

    Frames are dicts: ``{"type": "started"}``, then ``{"type": "stdout"|"stderr",
    "data": "..."}`` per chunk, then exactly one ``{"type": "exit", "exitCode": ...,
    "timedOut": ...}`` or ``{"type": "error", "error": ..., "message": ...}``.

    Safe to call right after ``resume()``, without waiting: the API holds a command
    sent to a starting sandbox for up to 60 s instead of refusing it.
    """
    deadline = time.time() + _STREAM_RETRY_SECONDS
    while True:
        response = api.command_without_preload_content(
            sandbox_id,
            CommandRequest(command=command, cwd=cwd, timeout_seconds=timeout_seconds, stream=True),
            # (connect, read): the read timeout is the longest silence between two
            # chunks, which the command timeout plus the 60 s start wait bounds.
            _request_timeout=(10, timeout_seconds + 90),
        )
        retry = False
        try:
            if response.status != 200:
                ApiException.from_response(http_resp=response, body=None, data=None)
            started = False
            for frame in _ndjson_frames(response):
                started = started or frame.get("type") == "started"
                if _shared.never_ran(frame, started) and time.time() < deadline:
                    retry = True
                    break
                # Sent every 15 s of silence to keep the connection open: not the caller's.
                if frame.get("type") == "heartbeat":
                    continue
                yield frame
        finally:
            response.close()
        if not retry:
            return
        time.sleep(1)


# (connect, read): the read timeout is the longest silence that a live stream has.
_ATTACH_TIMEOUT = (_shared.CONNECT_TIMEOUT_SECONDS, _shared.ATTACH_READ_TIMEOUT_SECONDS)
_NETWORK_ERRORS = (urllib3.exceptions.HTTPError, OSError)


def _reconnecting_frames(open_stream) -> Iterator[dict]:
    """Yield every frame of a stream that the server ends after 10 minutes.

    ``open_stream()`` opens one connection from the caller's current position.
    When a connection ends (the server's ``reconnect`` frame, or a network cut),
    the next one opens. After the first connection, a failure is tried again for
    up to 60 s. The caller stops the loop at its last frame.
    """
    window = _shared.ReconnectWindow()
    while True:
        try:
            response = open_stream()
        except _NETWORK_ERRORS:
            if window.give_up(time.time()):
                raise
            time.sleep(2)
            continue
        empty = True
        try:
            if response.status != 200:
                ApiException.from_response(http_resp=response, body=None, data=None)
            window.connected()
            try:
                for frame in _ndjson_frames(response):
                    empty = False
                    yield frame
            except _NETWORK_ERRORS:
                # A network cut mid-stream: reconnect from the last whole frame.
                empty = True
        finally:
            response.close()
        if empty:
            # Never reconnect in a tight loop.
            time.sleep(1)


def follow_command(api: BoatApi, sandbox_id: str, process_id: int, stdout_offset: int = 0, stderr_offset: int = 0) -> Iterator[dict]:
    """Yield a detached command's output until it ends, from its start or from the offsets.

    Frames are dicts: ``{"type": "stdout"|"stderr", "data": "...", "nextOffset": ...}``
    per chunk, then exactly one ``{"type": "exit", "exitCode": ...}`` or
    ``{"type": "error", "message": ...}``. The server ends each connection after
    10 minutes; this reconnects from the same offsets, with no gap and no repeat.
    A network cut is reconnected the same way for up to 60 s. To continue after
    you stopped a loop, pass the last ``nextOffset`` of each stream.
    """
    offsets = _shared.FollowOffsets(stdout_offset, stderr_offset)

    def open_stream():
        return api.attach_command_without_preload_content(
            sandbox_id,
            process_id,
            stdout_offset=offsets.stdout,
            stderr_offset=offsets.stderr,
            _request_timeout=_ATTACH_TIMEOUT,
        )

    with contextlib.closing(_reconnecting_frames(open_stream)) as frames:
        for frame in frames:
            wanted, last = offsets.take(frame)
            if wanted:
                yield frame
            if last:
                return


def run_command(api: BoatApi, sandbox_id: str, command: str, cwd: Optional[str] = None) -> Iterator[dict]:
    """Run a command with no time limit and yield its output until it ends.

    The command runs detached, so it has no 600 s cap and survives a dropped
    connection. Frames: ``{"type": "started", "processId": ...}``, then the frames
    of ``follow_command``. Stopping the loop early leaves the command running:
    call ``stop_command(sandbox_id, process_id)`` to stop it.
    """
    deadline = time.time() + _STREAM_RETRY_SECONDS
    while True:
        try:
            started = api.command(sandbox_id, CommandRequest(command=command, cwd=cwd, detached=True)).actual_instance
            break
        except ApiException as e:
            if not _is_retryable(e) or time.time() + 1 >= deadline:
                raise
        time.sleep(1)
    yield {"type": "started", "processId": started.process_id}
    yield from follow_command(api, sandbox_id, started.process_id)


def push_dir(api: BoatApi, sandbox_id: str, local: str, remote: str = "repo") -> None:
    """Copy the local folder ``local`` into the folder ``remote`` of the sandbox.

    One archive, one signed upload, one command. ``remote`` is relative to
    ``/home/user``. In a git checkout, the files that ``.gitignore`` excludes stay
    out. The archive is built in memory.
    """
    packed = _shared.pack_dir(local)
    archive = _shared.archive_path()
    up = api.create_upload_url(sandbox_id, FileUrlRequest(path=archive))
    urllib.request.urlopen(urllib.request.Request(up.url, data=packed, method=up.method)).close()
    result = exec_command(api, sandbox_id, _shared.unpack_command(archive, remote), timeout_seconds=600).actual_instance
    _shared.check_archive_command(result, "push_dir")


def pull_dir(api: BoatApi, sandbox_id: str, remote: str, local: str) -> None:
    """Copy the folder ``remote`` of the sandbox into the local folder ``local``."""
    archive = _shared.archive_path()
    result = exec_command(api, sandbox_id, _shared.pack_command(archive, remote), timeout_seconds=600).actual_instance
    _shared.check_archive_command(result, "pull_dir")
    try:
        down = api.create_download_url(sandbox_id, FileUrlRequest(path=archive))
        with urllib.request.urlopen(down.url) as response:
            packed = response.read()
    finally:
        exec_command(api, sandbox_id, f"rm -f {archive}")
    _shared.unpack_dir(packed, local)
