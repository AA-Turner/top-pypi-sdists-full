
"""AsyncBoat: the asyncio client. Install it with ``pip install "boat-sdk[async]"``."""
import asyncio
import contextlib
import json
import os
import re
import time
import uuid
from typing import AsyncIterator, Iterable, List, Optional

import aiohttp

from boat_sdk import _shared
from boat_sdk.aio.api.boat_api import BoatApi
from boat_sdk.aio.api_client import ApiClient
from boat_sdk.aio.configuration import Configuration
from boat_sdk.exceptions import ApiException
from boat_sdk.models.command_request import CommandRequest
from boat_sdk.models.file_url_request import FileUrlRequest

# In Python 3.11 and later, asyncio.TimeoutError is an OSError. Earlier, it is not.
_NETWORK_ERRORS = (aiohttp.ClientError, asyncio.TimeoutError, OSError)
# (connect, read): the read timeout is the longest silence that a live stream has.
_ATTACH_TIMEOUT = (float(_shared.CONNECT_TIMEOUT_SECONDS), float(_shared.ATTACH_READ_TIMEOUT_SECONDS))
_FILE_TIMEOUT = aiohttp.ClientTimeout(total=3600)


@contextlib.asynccontextmanager
async def _closing(generator):
    """contextlib.aclosing, which needs Python 3.10."""
    try:
        yield generator
    finally:
        await generator.aclose()


async def _raise_for_status(response) -> None:
    if response.status != 200:
        body = (await response.read()).decode("utf-8", "replace")
        ApiException.from_response(http_resp=response, body=body, data=None)


async def _ndjson_frames(response) -> AsyncIterator[dict]:
    lines = _shared.NdjsonLines()
    # iter_any() hands over each chunk as it arrives, so a line is yielded the
    # moment the sandbox writes it, not when the command ends.
    async for chunk in response.content.iter_any():
        for frame in lines.feed(chunk):
            yield frame
    for frame in lines.rest():
        yield frame


async def _reconnecting_frames(open_stream) -> AsyncIterator[dict]:
    """Yield every frame of a stream that the server ends after 10 minutes.

    ``open_stream()`` opens one connection from the caller's current position.
    When a connection ends (the server's ``reconnect`` frame, or a network cut),
    the next one opens. After the first connection, a failure is tried again for
    up to 60 s. The caller stops the loop at its last frame.
    """
    window = _shared.ReconnectWindow()
    while True:
        try:
            response = await open_stream()
        except _NETWORK_ERRORS:
            if window.give_up(time.monotonic()):
                raise
            await asyncio.sleep(2)
            continue
        empty = True
        try:
            await _raise_for_status(response)
            window.connected()
            try:
                async for frame in _ndjson_frames(response):
                    empty = False
                    yield frame
            except _NETWORK_ERRORS:
                # A network cut mid-stream: reconnect from the last whole frame.
                empty = True
        finally:
            # Also when the caller cancels its task or closes the loop: the connection ends now.
            response.close()
        if empty:
            # Never reconnect in a tight loop.
            await asyncio.sleep(1)


class AsyncBoat(BoatApi):
    """The boat API for asyncio. Every endpoint of ``BoatApi`` is ``await boat.<name>(...)``.

        async with AsyncBoat() as boat:
            created = await boat.create(create_sandbox_request=CreateSandboxRequest(ttl_seconds=900))
            result = await boat.exec(created.sandbox.id, "echo hi")

    ``api_key`` defaults to the ``BOAT_API_KEY`` environment variable. One client
    holds one connection pool: make one per process and share it between tasks.
    Each open stream uses one connection, so ``max_connections`` limits the streams.
    """

    def __init__(self, api_key: Optional[str] = None, host: str = "https://boat.dev/api/v1", max_connections: int = 1000) -> None:
        api_key = api_key or os.environ.get("BOAT_API_KEY")
        if not api_key:
            raise ValueError("Give api_key or set the BOAT_API_KEY environment variable.")
        configuration = Configuration(host=host, access_token=api_key)
        configuration.connection_pool_maxsize = max_connections
        super().__init__(ApiClient(configuration))
        self._refuse_without_customer_key()

    def _refuse_without_customer_key(self) -> None:
        """This client holds no customer key (https://docs.boat.dev/security/customer-held-keys).

        With the key of the account on, boat refuses a plain value, a command and a
        file call. A new machine also waits for data keys that only a client with the
        key can send. Each of these raises one ApiException that names the clients
        that hold the key, in place of a sandbox that waits or an unclear refusal.
        """
        original = self.api_client.call_api

        async def read_json(url: str, path: str, header_params, what: str):
            auth = {k: v for k, v in (header_params or {}).items() if k.lower() == "authorization"}
            answer = await original("GET", url.split("/api/")[0] + path, header_params=auth)
            raw = await answer.read()
            # A status that cannot be read is not "off": the start is refused, never left to wait
            # for keys (#2687 F3).
            if answer.status != 200:
                raise ApiException(status=answer.status, reason=f"could not read {what}; nothing was started")
            try:
                read = json.loads(raw or b"{}")
            except ValueError:
                raise ApiException(status=502, reason=f"{what} is not JSON; nothing was started")
            return read if isinstance(read, dict) else {}

        seen_on = set()

        async def key_is_on(url: str, header_params, body) -> bool:
            """Whether a key locks THIS start: a resume or fork, its sandbox's keyLocked; a create,
            the key boat will lock it to (?for=create, with the org the create names: its body,
            else X-Boat-Org). Only "on" is remembered, per read: a key can go on at any time."""
            from urllib.parse import quote, urlencode
            existing = re.search(r"/(sandboxes|boxes)/([^/?]+)/(resume|fork)$", url.split("?")[0])
            if existing:
                path = f"/api/boat/sandboxes/{quote(existing.group(2))}?include=keyLocked"
            else:
                parsed = json.loads(body) if isinstance(body, (str, bytes)) and body else body if isinstance(body, dict) else {}
                named = next((v for v in (parsed.get("org"), parsed.get("teamId")) if isinstance(v, str) and v.strip()), None) if isinstance(parsed, dict) else None
                org = named or next((v for k, v in (header_params or {}).items() if k.lower() == "x-boat-org" and v), None)
                path = "/api/boat/account/key?" + urlencode({**({"org": org} if org else {}), "for": "create"})
            if path in seen_on:
                return True
            if existing:
                read = await read_json(url, path, header_params, f"sandbox {existing.group(2)}")
                sandbox = read.get("box") or read.get("sandbox") or read
                on = sandbox.get("keyLocked") if isinstance(sandbox, dict) else None
                if not isinstance(on, bool):
                    raise ApiException(status=502, reason=f"boat did not say whether a key locks sandbox {existing.group(2)}; nothing was started")
            else:
                on = (await read_json(url, path, header_params, "the customer key status")).get("enabled") is True
            if on:
                seen_on.add(path)
            return on

        async def call_api(method, url, header_params=None, body=None, post_params=None, _request_timeout=None):
            if _shared.starts_a_machine(method, url) and await key_is_on(url, header_params, body):
                raise ApiException(status=428, reason=_shared.NO_CUSTOMER_KEY)
            response = await original(method, url, header_params=header_params, body=body, post_params=post_params, _request_timeout=_request_timeout)
            if response.status in (409, 428):
                # read() keeps the body: the caller reads the same bytes after this.
                refused = await response.read()
                if _shared.is_customer_key_refusal(response.status, refused):
                    raise ApiException(status=response.status, reason=_shared.NO_CUSTOMER_KEY, body=refused.decode("utf-8", "replace"))
            return response

        self.api_client.call_api = call_api

    async def __aenter__(self) -> "AsyncBoat":
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.close()

    async def close(self) -> None:
        await self.api_client.close()

    async def _poll(self, check, timeout_seconds: Optional[float], poll_interval_seconds: float):
        deadline = None if timeout_seconds is None else time.monotonic() + timeout_seconds
        while True:
            value = await check()
            if value is not None:
                return value
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("Timed out waiting for sandbox state")
            await asyncio.sleep(poll_interval_seconds)

    async def _wait_for_state(self, sandbox_id: str, wanted: set, timeout_seconds, poll_interval_seconds):
        async def check():
            sandbox = (await self.get(sandbox_id)).sandbox
            return sandbox if _shared.reached(sandbox, wanted) else None

        return await self._poll(check, timeout_seconds, poll_interval_seconds)

    async def wait_until_ready(self, sandbox_id: str, timeout_seconds: Optional[float] = 300, poll_interval_seconds: float = 2):
        """Wait until a sandbox can accept work (state ready/idle/running)."""
        return await self._wait_for_state(sandbox_id, {"ready", "idle", "running"}, timeout_seconds, poll_interval_seconds)

    async def wait_until_idle(self, sandbox_id: str, timeout_seconds: Optional[float] = 600, poll_interval_seconds: float = 2):
        """Wait until a sandbox reaches idle."""
        return await self._wait_for_state(sandbox_id, {"idle"}, timeout_seconds, poll_interval_seconds)

    async def wait_for_desktop(self, sandbox_id: str, timeout_seconds: Optional[float] = 300, poll_interval_seconds: float = 2, vnc: int = 1, public_access: bool = False):
        """Wait until the desktop endpoint returns a usable desktopUrl."""
        async def check():
            desktop = await self.desktop(sandbox_id, vnc=vnc, desktop_request={"publicAccess": True} if public_access else {})
            return desktop if _shared.desktop_ready(desktop) else None

        return await self._poll(check, timeout_seconds, poll_interval_seconds)

    async def wait_for_prompt(self, sandbox_id: str, prompt_id: str, timeout_seconds: Optional[float] = 1800, poll_interval_seconds: float = 2):
        """Wait for a prompt run to finish or fail and return its PromptRun."""
        async def check():
            run = (await self.prompt_run_status(sandbox_id, prompt_id)).prompt_run
            return run if run.status in _shared.TERMINAL_PROMPT_STATUSES else None

        return await self._poll(check, timeout_seconds, poll_interval_seconds)

    async def _command(self, sandbox_id: str, request: CommandRequest, **options):
        """``command()``, sent again for up to 60 s while the refusal says that the command did not run."""
        deadline = time.monotonic() + _shared.STREAM_RETRY_SECONDS
        while True:
            try:
                return (await self.command(sandbox_id, request, **options)).actual_instance
            except ApiException as e:
                # The 1 s pause before the resend must also fit before the deadline.
                if not _shared.is_retryable(e) or time.monotonic() + 1 >= deadline:
                    raise
            await asyncio.sleep(1)

    async def exec(self, sandbox_id: str, command: str, cwd: Optional[str] = None, timeout_seconds: int = 30):
        """Run a command and return its result, a ``CommandResponse`` (``exit_code``, ``stdout``, ``stderr``).

        ``timeout_seconds`` is at most 600. For a longer command, use ``run()``.
        Safe to call right after ``resume()``: a refusal that never ran the command
        (``retryable: true``, the sandbox is still restoring) is resent for up to 60 s.
        """
        request = CommandRequest(command=command, cwd=cwd, timeout_seconds=timeout_seconds)
        # The client's default limit is 300 s in total: give the command its time, plus the 60 s start wait.
        return await self._command(sandbox_id, request, _request_timeout=float(timeout_seconds + 90))

    async def stream(self, sandbox_id: str, command: str, cwd: Optional[str] = None, timeout_seconds: int = 30) -> AsyncIterator[dict]:
        """Run a command and yield its output as the command writes it.

        Frames are dicts: ``{"type": "started"}``, then ``{"type": "stdout"|"stderr",
        "data": "..."}`` per chunk, then exactly one ``{"type": "exit", "exitCode": ...,
        "timedOut": ...}`` or ``{"type": "error", "error": ..., "message": ...}``.
        ``timeout_seconds`` is at most 600. For a longer command, use ``run()``.
        """
        deadline = time.monotonic() + _shared.STREAM_RETRY_SECONDS
        request = CommandRequest(command=command, cwd=cwd, timeout_seconds=timeout_seconds, stream=True)
        while True:
            response = await self.command_without_preload_content(
                sandbox_id,
                request,
                # (connect, read): the read timeout is the longest silence between two
                # chunks, which the command timeout plus the 60 s start wait bounds.
                _request_timeout=(float(_shared.CONNECT_TIMEOUT_SECONDS), float(timeout_seconds + 90)),
            )
            retry = False
            try:
                await _raise_for_status(response)
                started = False
                async for frame in _ndjson_frames(response):
                    started = started or frame.get("type") == "started"
                    if _shared.never_ran(frame, started) and time.monotonic() < deadline:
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
            await asyncio.sleep(1)

    async def follow(self, sandbox_id: str, process_id: int, stdout_offset: int = 0, stderr_offset: int = 0) -> AsyncIterator[dict]:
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
            return self.attach_command_without_preload_content(
                sandbox_id,
                process_id,
                stdout_offset=offsets.stdout,
                stderr_offset=offsets.stderr,
                _request_timeout=_ATTACH_TIMEOUT,
            )

        async with _closing(_reconnecting_frames(open_stream)) as frames:
            async for frame in frames:
                wanted, last = offsets.take(frame)
                if wanted:
                    yield frame
                if last:
                    return

    async def run(self, sandbox_id: str, command: str, cwd: Optional[str] = None) -> AsyncIterator[dict]:
        """Run a command with no time limit and yield its output until it ends.

        The command runs detached, so it has no 600 s cap and survives a dropped
        connection. Frames: ``{"type": "started", "processId": ...}``, then the frames
        of ``follow()``. A loop that stops early, or a cancelled task, leaves the
        command running: continue with ``follow()``, or stop it with
        ``stop_command(sandbox_id, process_id)``.
        """
        started = await self._command(sandbox_id, CommandRequest(command=command, cwd=cwd, detached=True))
        yield {"type": "started", "processId": started.process_id}
        async with _closing(self.follow(sandbox_id, started.process_id)) as frames:
            async for frame in frames:
                yield frame

    async def _event_frames(self, sandbox_id: str, type=None, conversation=None, cursor=None, prompt_id=None, timeout_seconds=None) -> AsyncIterator[dict]:
        deadline = None if timeout_seconds is None else time.monotonic() + timeout_seconds
        position = _shared.EventFrames(cursor)

        def open_stream():
            return self.events_stream_without_preload_content(
                sandbox_id,
                cursor=position.cursor,
                type=type,
                conversation=conversation,
                prompt_id=prompt_id,
                _request_timeout=_ATTACH_TIMEOUT,
            )

        async with _closing(_reconnecting_frames(open_stream)) as frames:
            async for frame in frames:
                # The server sends a heartbeat every 15 s, so this check runs at least that often.
                if deadline is not None and time.monotonic() >= deadline:
                    raise TimeoutError("Timed out streaming sandbox events")
                frame, last = position.take(frame)
                if frame is not None:
                    yield frame
                if last:
                    return

    async def stream_events(self, sandbox_id: str, type: Optional[str] = None, conversation: Optional[str] = None, cursor: Optional[str] = None, timeout_seconds: Optional[float] = None) -> AsyncIterator[dict]:
        """Yield what the agent does as it happens, until you stop the loop.

        The frames and the arguments are those of ``boat_sdk.stream_events``.
        """
        async with _closing(self._event_frames(sandbox_id, type=type, conversation=conversation, cursor=cursor, timeout_seconds=timeout_seconds)) as frames:
            async for frame in frames:
                yield frame

    async def stream_prompt(self, sandbox_id: str, prompt_request, timeout_seconds: Optional[float] = 1800) -> AsyncIterator[dict]:
        """Queue a prompt (a PromptRequest or a string), then yield its reply as it is written.

        The chunks are those of ``boat_sdk.stream_prompt``: ``text``, ``event``, then ``done``.
        """
        # The stream starts after the newest event, so no event of the prompt is missed.
        newest = (await self.events(sandbox_id, limit=1)).events or []
        cursor = _shared.event_cursor(newest[0]) if newest else None
        prompt_id = (await self.prompt(sandbox_id, _shared.as_prompt_request(prompt_request))).prompt_id
        chunks = _shared.PromptChunks()
        async with _closing(self._event_frames(sandbox_id, cursor=cursor, prompt_id=prompt_id, timeout_seconds=timeout_seconds)) as frames:
            async for frame in frames:
                for chunk in chunks.take(frame):
                    yield chunk

    async def create_many(self, requests: Iterable, *, max_in_flight: int = 20, timeout_seconds: float = 600) -> List:
        """Create one sandbox per ``CreateSandboxRequest`` and return them in the same order.

        At most ``max_in_flight`` creates run at one time. The helper obeys your
        start limits: after a ``429`` or a ``503`` it waits for the time in
        ``Retry-After``, then it sends the same create again. After a ``429`` it
        sends one create at a time until a create starts. Each create has its own
        idempotency key, so a retry never makes a second sandbox.

        A create that cannot start before ``timeout_seconds`` is an error. Then the
        call raises ``CreateManyError``: its ``created`` lists the sandboxes that
        did start. Give every request a label, so that you can find them.
        """
        if max_in_flight < 1:
            raise ValueError("max_in_flight must be 1 or more")
        requests = list(requests)
        deadline = time.monotonic() + timeout_seconds
        # One list per request: a request with `count` gives more than one sandbox.
        created: list = [None] * len(requests)
        errors: dict = {}
        pending = list(enumerate(requests))[::-1]
        # `refused`: the last answer was a 429. The `RateLimit` header cannot say it
        # before: with no start left, the wallet can still pay for an extra start.
        pace = {"resume_at": 0.0, "refused": False}
        one_at_a_time = asyncio.Lock()

        async def attempt(key: str, request):
            """One create call. Returns the sandboxes, or None when the same create must be sent again."""
            await asyncio.sleep(max(0.0, pace["resume_at"] - time.monotonic()))
            if time.monotonic() >= deadline:
                raise TimeoutError("create_many: this create did not start before timeout_seconds")
            try:
                answer = await self.create_with_http_info(idempotency_key=key, create_sandbox_request=request)
            except ApiException as e:
                wait = _shared.start_wait_seconds(e)
                if wait is None or time.monotonic() + wait >= deadline:
                    raise
                pace["refused"] = pace["refused"] or e.status == 429
            except _NETWORK_ERRORS:
                # The answer is lost. The idempotency key makes the retry safe.
                wait = 2.0
                if time.monotonic() + wait >= deadline:
                    raise
            else:
                pace["refused"] = False
                # With `count` above 1 the answer lists every sandbox in `sandboxes`.
                return list(getattr(answer.data, "sandboxes", None) or [answer.data.sandbox])
            pace["resume_at"] = max(pace["resume_at"], time.monotonic() + wait)
            return None

        async def start(request):
            key = str(uuid.uuid4())
            while True:
                if pace["refused"]:
                    # One refused create costs one request, not max_in_flight requests.
                    async with one_at_a_time:
                        sandboxes = await attempt(key, request)
                else:
                    sandboxes = await attempt(key, request)
                if sandboxes is not None:
                    return sandboxes

        async def worker() -> None:
            while pending:
                index, request = pending.pop()
                try:
                    created[index] = await start(request)
                except Exception as e:
                    errors[index] = e

        await asyncio.gather(*(worker() for _ in range(min(max_in_flight, len(requests)))))
        started = [sandbox for group in created if group is not None for sandbox in group]
        if errors:
            raise _shared.CreateManyError(started, errors)
        return started

    async def _signed(self, method: str, url: str, data: Optional[bytes] = None) -> bytes:
        """Send a request to a signed file URL. It needs no Authorization header."""
        async with aiohttp.ClientSession(timeout=_FILE_TIMEOUT, trust_env=True) as session:
            async with session.request(method, url, data=data) as response:
                response.raise_for_status()
                return await response.read()

    async def push_dir(self, sandbox_id: str, local: str, remote: str = "repo") -> None:
        """Copy the local folder ``local`` into the folder ``remote`` of the sandbox.

        One archive, one signed upload, one command. ``remote`` is relative to
        ``/home/user``. In a git checkout, the files that ``.gitignore`` excludes stay
        out. The archive is built in memory, in a thread.
        """
        packed = await asyncio.to_thread(_shared.pack_dir, local)
        archive = _shared.archive_path()
        up = await self.create_upload_url(sandbox_id, FileUrlRequest(path=archive))
        await self._signed(up.method, up.url, packed)
        result = await self.exec(sandbox_id, _shared.unpack_command(archive, remote), timeout_seconds=600)
        _shared.check_archive_command(result, "push_dir")

    async def pull_dir(self, sandbox_id: str, remote: str, local: str) -> None:
        """Copy the folder ``remote`` of the sandbox into the local folder ``local``."""
        archive = _shared.archive_path()
        result = await self.exec(sandbox_id, _shared.pack_command(archive, remote), timeout_seconds=600)
        _shared.check_archive_command(result, "pull_dir")
        try:
            down = await self.create_download_url(sandbox_id, FileUrlRequest(path=archive))
            packed = await self._signed(down.method, down.url)
        finally:
            await self.exec(sandbox_id, f"rm -f {archive}")
        await asyncio.to_thread(_shared.unpack_dir, packed, local)
