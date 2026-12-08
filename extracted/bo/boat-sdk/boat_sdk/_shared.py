
"""The parts of the helpers that do no input and no output.

boat_helpers.py (blocking) and aio/helpers.py (asyncio) both import them. The
frame, offset, retry and archive rules exist one time.
"""
import base64
import io
import json
import os
import re
import shlex
import subprocess
import tarfile
import uuid
from typing import List, Optional, Tuple

from boat_sdk.exceptions import ApiException
from boat_sdk.models.prompt_request import PromptRequest

TERMINAL_PROMPT_STATUSES = {"finished", "failed"}
# A refusal that provably never ran the command (the sandbox is still restoring
# its disk, `retryable: true`) is retried for this long.
STREAM_RETRY_SECONDS = 60
CONNECT_TIMEOUT_SECONDS = 10
# The server sends a heartbeat every 15 s, so 60 s of silence is a dead connection.
ATTACH_READ_TIMEOUT_SECONDS = 60
# After the first connection, a failed reconnect is tried again for this long.
ATTACH_RETRY_SECONDS = 60


def reached(sandbox, wanted) -> bool:
    """True when the sandbox is in one of the `wanted` states. Raises when it can never be."""
    if sandbox.state in wanted:
        return True
    if sandbox.state in {"archived", "archiving", "error"}:
        raise RuntimeError(f"Sandbox entered terminal state {sandbox.state}")
    return False


def desktop_ready(desktop) -> bool:
    return bool(getattr(desktop, "desktop_url", None)) and not getattr(desktop, "provisioning", False)


def event_cursor(event) -> str:
    raw = f"{event.timestamp}:{event.id}".encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def unseen_text(received: dict, frame: dict) -> Optional[dict]:
    """The part of a text_delta frame that was not yielded before, or None.

    After a reconnect the server sends the text so far again from offset 0.
    `offset` counts UTF-16 units, so the text is cut in that encoding.
    """
    units = (frame.get("text") or "").encode("utf-16-le")
    offset = frame.get("offset") or 0
    seen = received.get(frame.get("messageId"), 0)
    end = offset + len(units) // 2
    if end <= seen:
        return None
    received[frame.get("messageId")] = end
    if offset >= seen:
        return frame
    return {**frame, "offset": seen, "text": units[2 * (seen - offset):].decode("utf-16-le", "ignore")}


def is_retryable(e: ApiException) -> bool:
    try:
        return json.loads(e.body or "{}").get("retryable") is True
    except (ValueError, AttributeError):
        return False


def never_ran(frame: dict, started: bool) -> bool:
    """A streamed command's `error` frame that says the command did not run: send it again."""
    return not started and frame.get("type") == "error" and frame.get("retryable") is True


class NdjsonLines:
    """Cuts a byte stream into NDJSON frames. A chunk can end in the middle of a line."""

    def __init__(self) -> None:
        self._buffered = b""

    def feed(self, chunk: bytes) -> List[dict]:
        *lines, self._buffered = (self._buffered + chunk).split(b"\n")
        return [json.loads(line) for line in lines if line.strip()]

    def rest(self) -> List[dict]:
        """The last line, when the stream ends without a newline."""
        line, self._buffered = self._buffered, b""
        return [json.loads(line)] if line.strip() else []


class ReconnectWindow:
    """When to stop the reconnects of a stream that the server ends after 10 minutes.

    A failure on the very first connection is the caller's. After a good
    connection, a failed reconnect is tried again for ATTACH_RETRY_SECONDS.
    """

    def __init__(self) -> None:
        self._connected = False
        # Set at the first failure after a good connection; any good connection clears it.
        self._failing_since: Optional[float] = None

    def connected(self) -> None:
        self._connected, self._failing_since = True, None

    def give_up(self, now: float) -> bool:
        self._failing_since = self._failing_since or now
        return not self._connected or now - self._failing_since >= ATTACH_RETRY_SECONDS


class FollowOffsets:
    """The byte offsets of a followed command: where the next connection starts."""

    def __init__(self, stdout: int = 0, stderr: int = 0) -> None:
        self.stdout, self.stderr = stdout, stderr

    def take(self, frame: dict) -> Tuple[bool, bool]:
        """Returns (the caller gets this frame, it is the last frame)."""
        kind = frame.get("type")
        if kind in ("stdout", "stderr"):
            setattr(self, kind, frame.get("nextOffset", getattr(self, kind)))
            return True, False
        if kind in ("exit", "error"):
            return True, True
        # attached, heartbeat, reconnect: ours to handle, never the caller's.
        self.stdout = frame.get("stdoutOffset", self.stdout)
        self.stderr = frame.get("stderrOffset", self.stderr)
        return False, False


class EventFrames:
    """The position in an event stream: the cursor, and the text already yielded."""

    def __init__(self, cursor: Optional[str]) -> None:
        self.cursor = cursor
        # UTF-16 units of each message's text already yielded.
        self._received: dict = {}

    def take(self, frame: dict) -> Tuple[Optional[dict], bool]:
        """Returns (the frame for the caller or None, it is the last frame)."""
        kind = frame.get("type")
        if kind == "heartbeat":
            return None, False
        if kind == "reconnect":
            self.cursor = frame.get("cursor") or self.cursor
            return None, False
        if kind == "error":
            raise RuntimeError(f"{frame.get('error')}: {frame.get('message')}")
        if kind == "event":
            self.cursor = frame.get("cursor") or self.cursor
        elif kind == "text_delta":
            return unseen_text(self._received, frame), False
        return frame, kind == "done"


def as_prompt_request(prompt_request):
    if isinstance(prompt_request, str):
        # The API runs a prompt with no provider on the default harness; the
        # generated model requires one, so this skips its validation.
        return PromptRequest.model_construct(prompt=prompt_request)
    return prompt_request


class PromptChunks:
    """Turns the event frames of one prompt into the chunks of stream_prompt."""

    def __init__(self) -> None:
        # Characters of each response event's text already yielded as `text`.
        self._shown: dict = {}

    def take(self, frame: dict) -> List[dict]:
        kind = frame["type"]
        if kind == "text_delta":
            return [{"type": "text", "text": frame["text"], "conversationId": frame.get("conversationId"), "messageId": frame.get("messageId")}]
        if kind == "done":
            return [{"type": "done", "promptRun": frame.get("promptRun")}]
        if kind != "event":
            return []
        event = frame["event"]
        chunks = [{"type": "event", "event": event}]
        content = (event.get("data") or {}).get("content") if event.get("type") == "response" else None
        if isinstance(content, str):
            # The text_delta frames already carried the text of a streamed message.
            done = len(content) if frame.get("streamedMessageIds") else self._shown.get(event.get("id"), 0)
            self._shown[event.get("id")] = max(done, len(content))
            if len(content) > done:
                chunks.append({"type": "text", "text": content[done:], "conversationId": event.get("conversationId"), "messageId": event.get("id")})
        return chunks


class CreateManyError(Exception):
    """create_many did not start every sandbox.

    `created` lists the sandboxes that did start: use them or delete them.
    `errors` maps the position of each failed request to its error.
    """

    def __init__(self, created: list, errors: dict) -> None:
        first = errors[min(errors)]
        super().__init__(f"{len(errors)} of {len(errors) + len(created)} sandboxes did not start. First error: {first}")
        self.created, self.errors = created, errors


# What the API answers to a client that holds no customer key, on an account whose key is on.
_CUSTOMER_KEY_REFUSALS = {"key_required", "customer_key_on", "owned_by_your_key", "owner_relay_required"}
NO_CUSTOMER_KEY = (
    "This account has a customer-held key on, and boat_sdk.aio holds no customer key. "
    "Create, resume and fork with the blocking client and boat_sdk.customer_key.use_customer_key. "
    "Run commands and move files with the boat CLI or the TypeScript SDK. "
    "Calls that need no key (list, usage, stop, delete) work with boat_sdk.aio."
)
# Create, resume and fork: with the key on, the new machine waits for data keys from the client.
_STARTS_A_MACHINE = re.compile(r"/(sandboxes|boxes)(/[^/]+/(resume|fork))?$")


def starts_a_machine(method: str, url: str) -> bool:
    return method == "POST" and _STARTS_A_MACHINE.search(url.split("?")[0]) is not None


def is_customer_key_refusal(status: int, body: bytes) -> bool:
    """True when the API refused the call because it needs the customer key of the account."""
    if status not in (409, 428):
        return False
    try:
        answer = json.loads(body or b"{}")
    except ValueError:
        return False
    # `/api/v1` gives `error` as an object: only strings can be a refusal code.
    if not isinstance(answer, dict):
        return False
    # A command on a sandbox owned by the key: the machine itself refuses the request of boat.
    if "customer_owner_requires_client_key" in str(answer.get("message")):
        return True
    return any(isinstance(code, str) and code in _CUSTOMER_KEY_REFUSALS for code in (answer.get("code"), answer.get("error")))


def start_wait_seconds(e: ApiException) -> Optional[float]:
    """Seconds to wait before you send the same create again. None: a retry cannot help."""
    try:
        body = json.loads(e.body or "{}")
    except ValueError:
        body = {}
    if e.status == 409 and body.get("code") == "idempotency_in_progress":
        return 1.0
    if e.status not in (429, 503):
        return None
    wait = (e.headers or {}).get("Retry-After") or body.get("retryAfterSeconds") or body.get("retryAfter")
    try:
        return max(1.0, float(wait))
    except (TypeError, ValueError):
        return 5.0


def archive_path() -> str:
    """Where push_dir and pull_dir keep their archive on the sandbox, for the time of the call."""
    return f"/tmp/boat-dir-{uuid.uuid4().hex}.tgz"


def pack_dir(folder: str) -> bytes:
    """A .tar.gz of `folder`, in memory.

    When `folder` is a git checkout, the archive holds the files that git tracks and
    the new files that `.gitignore` does not exclude. If not, it holds every file.
    """
    names = None
    if os.path.exists(os.path.join(folder, ".git")):
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=folder, capture_output=True, check=True,
        ).stdout.decode().split("\0")
        names = [name for name in listed if name]
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w:gz") as tar:
        if names is None:
            tar.add(folder, arcname=".")
        for name in names or []:
            path = os.path.join(folder, name)
            # Skip a file that git tracks but that you deleted, and a submodule (a directory entry).
            if os.path.lexists(path) and (os.path.islink(path) or not os.path.isdir(path)):
                tar.add(path, arcname=name, recursive=False)
    return packed.getvalue()


def unpack_dir(packed: bytes, folder: str) -> None:
    if not hasattr(tarfile, "data_filter"):
        raise RuntimeError("pull_dir needs Python 3.9.17, 3.10.12, 3.11.4 or later")
    os.makedirs(folder, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(packed), mode="r:gz") as tar:
        # The archive comes from the sandbox. The "data" filter refuses a member that lands outside `folder`.
        tar.extractall(folder, filter="data")


def unpack_command(archive: str, remote: str) -> str:
    target = shlex.quote(remote)
    return f"mkdir -p {target} && tar xzf {archive} -C {target}; code=$?; rm -f {archive}; exit $code"


def pack_command(archive: str, remote: str) -> str:
    return f"tar czf {archive} -C {shlex.quote(remote)} ."


def check_archive_command(result, what: str) -> None:
    if result.exit_code != 0:
        raise RuntimeError(f"{what} failed on the sandbox (exit code {result.exit_code}): {result.stderr}")
