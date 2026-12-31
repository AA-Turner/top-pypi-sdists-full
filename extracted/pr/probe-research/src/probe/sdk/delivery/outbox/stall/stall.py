"""Tell the server a run's delivery stalled (D5): `POST /v1/runs/{run_ref}/delivery-stalled`, once
per run and cause. Best-effort; an older server's 404/405/422 is the expected answer, not an error."""

from __future__ import annotations

import hashlib
import logging
import os
import socket
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from probe.foundation.compat.compat import StrEnum
from probe.generated.api_paths import RUN_DELIVERY_STALLED

log = logging.getLogger(__name__)

#: The whole report's budget: it rides the worker loop, between two passes.
_REPORT_SECONDS = 5.0
#: An older server that has no such route, or a body it does not take: nothing to tell.
_OLDER_SERVER = frozenset({404, 405, 422})
_ERROR_CHARS = 300
#: The server keeps one report per `sender` and sums them (PR20). The SDK names its sender and loss lines only to a
#: server declaring this; an older one keeps one report per run, and two senders overwrite each other there.
SENDERS_FEATURE = "delivery_stall_senders"
#: The two fields only a server declaring `SENDERS_FEATURE` reads.
SENDER_FIELDS = ("sender", "losses")
#: A machine's outbox names itself with the id in this file of its folder (kept across worker restarts).
_SENDER_FILE = "sender_id"


class DeliveryStallCause(StrEnum):
    """Why a run's writes could not all be delivered (the server's `delivery_stalled` notice)."""

    #: The server refused a write for good (4xx); it is in failed/.
    REFUSED = "refused"
    #: The server refused the credential; writes wait for a new sign-in.
    LOGIN_REFUSED = "login_refused"
    #: No progress for the stall window while a write kept failing; it was set aside to held/.
    STALLED = "stalled"
    #: The worker kept dying with no progress.
    WORKER_CRASH_LOOP = "worker_crash_loop"
    #: Nothing answered for the outage window.
    UNREACHABLE = "unreachable"


@dataclass(frozen=True)
class StallReport:
    """The body of one report, named as the server reads it. ``sender`` names the process that sends it (a rank, a
    machine's outbox), the same on every retry; ``losses`` is what it lost, `{kind, count, detail}` per line."""

    cause: str
    held: int
    failed: int
    op_count: int
    first_error: str | None
    sender: str = ""
    losses: tuple[dict, ...] = ()

    def to_body(self) -> dict:
        """The wire body; `sender` and `losses` only when set (`gate_stall_report` takes them off for an older
        server)."""
        body = asdict(self)
        body["first_error"] = (self.first_error or "")[:_ERROR_CHARS] or None
        body["losses"] = [dict(line) for line in self.losses]
        for name in SENDER_FIELDS:
            if not body[name]:
                del body[name]
        return body


def gate_stall_report(client: Any, method: str, path: Any, body: Any) -> Any:
    """At SEND time (D33): a write's body as ``client``'s server reads it (`OP_HANDLERS["stall_gate"]`). On a stall
    report, `sender` and `losses` go only to a server declaring `SENDERS_FEATURE`; else they come off a copy (today's
    body). A failed ask raises a transient `TransportError`, so the report waits and is asked about again: sent
    without its sender to a server that keeps senders, it would stay there beside the sender's later report, counted
    twice. Every other write is returned as is, never asked about."""
    has_fields = isinstance(body, dict) and any(name in body for name in SENDER_FIELDS)
    if not has_fields or not is_stall_report(method, path):
        return body
    from probe.sdk import errors

    try:
        keeps_senders = bool(client.supports_feature(SENDERS_FEATURE))
    except Exception as exc:  # noqa: BLE001 -- cannot ask: try again later, never downgrade
        raise errors.TransportError(f"could not ask the server for {SENDERS_FEATURE}: {type(exc).__name__}") from exc
    if keeps_senders:
        return body
    return {name: value for name, value in body.items() if name not in SENDER_FIELDS}


def is_stall_report(method: str, path: Any) -> bool:
    """Whether ``method path`` is a run's `POST /v1/runs/{run}/delivery-stalled`."""
    bare = str(path or "").split("?", 1)[0].rstrip("/")
    is_post = str(method).upper() == "POST"
    return is_post and bare.startswith("/v1/runs/") and bare.endswith("/delivery-stalled")


def load_outbox_sender(directory: Path) -> str:
    """The `sender` of reports from the outbox in ``directory``: an id kept in that folder, made once, so a restarted
    worker replaces its own report instead of adding a second one. Its first value comes from this host and folder,
    so a folder that cannot keep it (a full disk, no hard links) still names the same sender each time."""
    path = Path(directory) / _SENDER_FILE
    made = _make_outbox_id(path.parent)
    try:
        return f"outbox/{_read_outbox_id(path) or made}" if path.exists() else _save_outbox_sender(path, made)
    except (OSError, ValueError):
        return f"outbox/{made}"


def _save_outbox_sender(path: Path, made: str) -> str:
    """Write ``made`` to ``path`` whole, then link it in place; of two processes saving it at once, the first id
    wins and both send it."""
    staged = path.with_name(f"{path.name}.{uuid.uuid4().hex}")
    try:
        staged.write_text(made + "\n")
        os.link(staged, path)
    except FileExistsError:
        return f"outbox/{_read_outbox_id(path) or made}"
    finally:
        staged.unlink(missing_ok=True)
    return f"outbox/{made}"


def _make_outbox_id(directory: Path) -> str:
    """An id from this host and the outbox folder: the same for every worker that drains it here."""
    where = f"{socket.gethostname()}\0{os.path.realpath(directory)}"
    return hashlib.sha256(where.encode("utf-8", "replace")).hexdigest()[:32]


def _read_outbox_id(path: Path) -> str:
    """The id kept in ``path`` (a regular file, at most 64 bytes, lowercase hex), or '' for anything else."""
    if path.is_symlink() or not path.is_file():
        return ""
    with open(path, "rb") as handle:
        found = handle.read(65).decode("ascii", "replace").strip()
    return found if 0 < len(found) <= 64 and all(char in "0123456789abcdef" for char in found) else ""


def send_stall_report(run_ref: str, report: StallReport, context: dict | None) -> bool:
    """POST the report with the credential that queued the run's writes. True when the server
    took it or cannot (an older one): either way, no second try. Never raises. Its credential and client come from
    the home: on the home's helper, within the report's own bound, so a frozen home never holds the drain (S6)."""
    from probe.foundation.durable.home_look import run_home_look
    from probe.sdk.settings.settings import config_path

    try:
        # Its bound: the credential and client, then the request's own `_REPORT_SECONDS`.
        return run_home_look(lambda: _post(run_ref, report, context), False, config_path().parent,
                             bound=2 * _REPORT_SECONDS)
    except Exception as exc:  # noqa: BLE001 -- a report never stops delivery
        log.debug("outbox: stall report for run %s not sent: %s", run_ref, type(exc).__name__)
        return False


def _post(run_ref: str, report: StallReport, context: dict | None) -> bool:
    import time

    from probe.sdk import errors
    from probe.sdk.delivery.ops.ops import delivery_client
    from probe.sdk.delivery.outbox.drain.credentials import _settings_for_op
    from probe.sdk.delivery.transport.deadlines import fresh_deadline_scope

    settings = _settings_for_op(context)
    if not (settings.token or settings.ingest_token):
        return False
    client: Any = delivery_client()(settings=settings, async_writes=False)
    try:
        with fresh_deadline_scope(time.monotonic() + _REPORT_SECONDS):
            body = gate_stall_report(client, "POST", RUN_DELIVERY_STALLED.format(run_ref=run_ref), report.to_body())
            client.transport.request("POST", RUN_DELIVERY_STALLED.format(run_ref=run_ref), json_body=body)
        return True
    except errors.RosError as exc:
        return getattr(exc, "status", None) in _OLDER_SERVER
    finally:
        try:
            client.close()
        except Exception:  # noqa: BLE001
            pass
